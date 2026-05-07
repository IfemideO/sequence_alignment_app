# database.py

import sqlite3

DB_FILE = 'alignments.db'


def init_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS alignments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL,
            algorithm   TEXT    NOT NULL,
            seq1        TEXT    NOT NULL,
            seq2        TEXT    NOT NULL,
            aligned1    TEXT    NOT NULL,
            aligned2    TEXT    NOT NULL,
            score       REAL    NOT NULL,
            identity    REAL    NOT NULL,
            timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()


def save_alignment(username, algorithm, seq1, seq2, aligned1, aligned2, score, identity):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO alignments
        (username, algorithm, seq1, seq2, aligned1, aligned2, score, identity)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (username, algorithm, seq1, seq2, aligned1, aligned2, score, identity))
    conn.commit()
    conn.close()


def get_all_records():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM alignments ORDER BY timestamp DESC')
    records = cursor.fetchall()
    conn.close()
    return records


def delete_record(record_id):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM alignments WHERE id = ?', (record_id,))
    conn.commit()
    affected = cursor.rowcount
    conn.close()
    return affected > 0