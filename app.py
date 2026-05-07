# app.py
# Flask web app for the Sequence Alignment App

from flask import Flask, render_template, request, jsonify
import os

from alignment import clean_sequence, validate_sequence, needleman_wunsch, smith_waterman
from database import init_database, save_alignment, get_all_records, delete_record

app = Flask(__name__)
init_database()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/align', methods=['POST'])
def align():
    data      = request.json
    username  = data.get('username', '').strip()
    raw1      = data.get('seq1', '').strip()
    raw2      = data.get('seq2', '').strip()
    algorithm = data.get('algorithm', 'global')

    try:
        match    = int(data.get('match',    1))
        mismatch = int(data.get('mismatch', -1))
        gap      = int(data.get('gap',      -2))
    except ValueError:
        return jsonify({'error': 'Scoring values must be integers.'}), 400

    if not username:
        return jsonify({'error': 'Username is required.'}), 400

    seq1 = clean_sequence(raw1)
    seq2 = clean_sequence(raw2)

    v1 = validate_sequence(seq1)
    v2 = validate_sequence(seq2)
    if not v1['valid']:
        return jsonify({'error': f"Sequence 1: {v1['reason']}"}), 400
    if not v2['valid']:
        return jsonify({'error': f"Sequence 2: {v2['reason']}"}), 400

    if algorithm == 'global':
        result = needleman_wunsch(seq1, seq2, match, mismatch, gap)
    else:
        result = smith_waterman(seq1, seq2, match, mismatch, gap)

    save_alignment(
        username=username,
        algorithm=result['algorithm'],
        seq1=seq1, seq2=seq2,
        aligned1=result['aligned1'],
        aligned2=result['aligned2'],
        score=result['score'],
        identity=result['stats']['identity']
    )

    # Convert matrix traceback set for JSON
    result['traceback_set'] = result['traceback']
    result.pop('traceback')

    return jsonify(result)


@app.route('/upload_sequence', methods=['POST'])
def upload_sequence():
    file = request.files.get('file')
    if not file:
        return jsonify({'error': 'No file uploaded'}), 400
    content = file.read().decode('utf-8')
    return jsonify({'content': content})


@app.route('/history')
def history():
    records = get_all_records()
    formatted = []
    for rec in records:
        id_, user, algo, s1, s2, a1, a2, score, identity, ts = rec
        formatted.append({
            'id': id_, 'username': user, 'algorithm': algo,
            'seq1': s1[:30] + '...' if len(s1) > 30 else s1,
            'seq2': s2[:30] + '...' if len(s2) > 30 else s2,
            'score': score, 'identity': identity, 'timestamp': ts
        })
    return jsonify(formatted)


@app.route('/delete/<int:record_id>', methods=['DELETE'])
def delete(record_id):
    return jsonify({'success': delete_record(record_id)})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)