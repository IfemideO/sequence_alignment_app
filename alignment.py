# alignment.py
# All alignment logic: Needleman-Wunsch (Global) and Smith-Waterman (Local)

# ─────────────────────────────────────────────────────────────
# SEQUENCE VALIDATION
# ─────────────────────────────────────────────────────────────
VALID_BASES = set('ATGCUN')  # DNA, RNA, and ambiguous bases

def clean_sequence(raw):
    """
    Strips whitespace, FASTA headers, converts to uppercase.
    """
    lines = raw.strip().split('\n')
    cleaned = [line for line in lines if not line.strip().startswith('>')]
    return ''.join(cleaned).replace(' ', '').replace('\r', '').upper()


def validate_sequence(seq):
    """
    Checks that a sequence only contains valid characters.
    Returns dict with valid (bool), reason (str if invalid).
    """
    if not seq:
        return {'valid': False, 'reason': 'Sequence is empty.'}

    invalid_chars = []
    for base in seq:
        if base not in VALID_BASES:
            if base not in invalid_chars:
                invalid_chars.append(base)

    if invalid_chars:
        return {
            'valid': False,
            'reason': f"Invalid characters found: {', '.join(invalid_chars)}. "
                      f"Only A, T, G, C, U, N are allowed."
        }

    return {'valid': True, 'length': len(seq)}


# ─────────────────────────────────────────────────────────────
# NEEDLEMAN-WUNSCH — Global Alignment
# ─────────────────────────────────────────────────────────────
def needleman_wunsch(seq1, seq2, match=1, mismatch=-1, gap=-2):
    """
    Performs global alignment using the Needleman-Wunsch algorithm.

    Parameters:
        seq1, seq2  : the two sequences to align
        match       : score for a matching base (default +1)
        mismatch    : score for a mismatching base (default -1)
        gap         : penalty for inserting a gap (default -2)

    Returns a dict containing:
        matrix      : the full scoring matrix (2D list)
        traceback   : the path taken during traceback (list of (row, col))
        aligned1    : the aligned version of seq1 (with gaps)
        aligned2    : the aligned version of seq2 (with gaps)
        match_line  : the middle line showing | for match, . for mismatch, space for gap
        score       : the final alignment score
        stats       : identity %, gaps, mismatches
        explanation : plain-English explanation
    """
    rows = len(seq1) + 1
    cols = len(seq2) + 1

    # ── Step 1: Initialise the matrix ──────────────────────
    matrix = [[0] * cols for _ in range(rows)]

    # Fill first row and column with gap penalties
    for i in range(rows):
        matrix[i][0] = i * gap
    for j in range(cols):
        matrix[0][j] = j * gap

    # ── Step 2: Fill the matrix ────────────────────────────
    for i in range(1, rows):
        for j in range(1, cols):
            # Score for matching/mismatching the current bases
            if seq1[i - 1] == seq2[j - 1]:
                diag_score = matrix[i - 1][j - 1] + match
            else:
                diag_score = matrix[i - 1][j - 1] + mismatch

            up_score   = matrix[i - 1][j] + gap   # gap in seq2
            left_score = matrix[i][j - 1] + gap   # gap in seq1

            matrix[i][j] = max(diag_score, up_score, left_score)

    # ── Step 3: Traceback from bottom-right to top-left ────
    aligned1   = ''
    aligned2   = ''
    traceback  = []
    i, j = rows - 1, cols - 1

    while i > 0 or j > 0:
        traceback.append((i, j))
        current = matrix[i][j]

        if i > 0 and j > 0:
            if seq1[i - 1] == seq2[j - 1]:
                diag = matrix[i - 1][j - 1] + match
            else:
                diag = matrix[i - 1][j - 1] + mismatch

            if current == diag:
                aligned1 = seq1[i - 1] + aligned1
                aligned2 = seq2[j - 1] + aligned2
                i -= 1
                j -= 1
                continue

        if i > 0 and current == matrix[i - 1][j] + gap:
            aligned1 = seq1[i - 1] + aligned1
            aligned2 = '-' + aligned2
            i -= 1
        else:
            aligned1 = '-' + aligned1
            aligned2 = seq2[j - 1] + aligned2
            j -= 1

    traceback.append((0, 0))
    traceback.reverse()

    # ── Step 4: Build match line and stats ─────────────────
    match_line, stats = build_stats(aligned1, aligned2)

    explanation = (
        "The Needleman-Wunsch algorithm performs GLOBAL alignment — it aligns the full "
        "length of both sequences from end to end, inserting gaps where necessary to find "
        "the best overall match. It works in two stages: first it builds a scoring matrix "
        "by comparing every base in sequence 1 against every base in sequence 2, filling "
        "each cell with the best possible score at that point using your match, mismatch, "
        "and gap penalty values. Then it traces back through the matrix from the bottom-right "
        "corner to the top-left to reconstruct the optimal alignment path. Global alignment "
        "is best used when the two sequences are of similar length and you expect them to be "
        "related across their entire length."
    )

    return {
        'algorithm': 'Needleman-Wunsch (Global)',
        'matrix':     matrix,
        'traceback':  traceback,
        'aligned1':   aligned1,
        'aligned2':   aligned2,
        'match_line': match_line,
        'score':      matrix[rows - 1][cols - 1],
        'stats':      stats,
        'explanation': explanation
    }


# ─────────────────────────────────────────────────────────────
# SMITH-WATERMAN — Local Alignment
# ─────────────────────────────────────────────────────────────
def smith_waterman(seq1, seq2, match=1, mismatch=-1, gap=-2):
    """
    Performs local alignment using the Smith-Waterman algorithm.

    The key difference from NW: negative scores are set to 0,
    and traceback starts from the highest score in the matrix
    (not the bottom-right corner).
    """
    rows = len(seq1) + 1
    cols = len(seq2) + 1

    # ── Step 1: Initialise matrix with zeros ───────────────
    matrix = [[0] * cols for _ in range(rows)]

    max_score = 0
    max_pos   = (0, 0)

    # ── Step 2: Fill matrix (no negatives allowed) ─────────
    for i in range(1, rows):
        for j in range(1, cols):
            if seq1[i - 1] == seq2[j - 1]:
                diag_score = matrix[i - 1][j - 1] + match
            else:
                diag_score = matrix[i - 1][j - 1] + mismatch

            up_score   = matrix[i - 1][j] + gap
            left_score = matrix[i][j - 1] + gap

            # Key SW rule: take max of 0 and the three options
            matrix[i][j] = max(0, diag_score, up_score, left_score)

            if matrix[i][j] > max_score:
                max_score = matrix[i][j]
                max_pos   = (i, j)

    # ── Step 3: Traceback from highest score, stop at 0 ────
    aligned1  = ''
    aligned2  = ''
    traceback = []
    i, j = max_pos

    while i > 0 and j > 0 and matrix[i][j] > 0:
        traceback.append((i, j))
        current = matrix[i][j]

        if seq1[i - 1] == seq2[j - 1]:
            diag = matrix[i - 1][j - 1] + match
        else:
            diag = matrix[i - 1][j - 1] + mismatch

        if current == diag:
            aligned1 = seq1[i - 1] + aligned1
            aligned2 = seq2[j - 1] + aligned2
            i -= 1
            j -= 1
        elif current == matrix[i - 1][j] + gap:
            aligned1 = seq1[i - 1] + aligned1
            aligned2 = '-' + aligned2
            i -= 1
        else:
            aligned1 = '-' + aligned1
            aligned2 = seq2[j - 1] + aligned2
            j -= 1

    traceback.reverse()

    # ── Step 4: Build match line and stats ─────────────────
    match_line, stats = build_stats(aligned1, aligned2)

    explanation = (
        "The Smith-Waterman algorithm performs LOCAL alignment — instead of aligning the "
        "full sequences, it finds the best-matching region within the two sequences. "
        "It builds a scoring matrix like Needleman-Wunsch, but with two key differences: "
        "any cell that would go negative is set to 0 instead (this 'resets' poor matches), "
        "and the traceback starts from the highest-scoring cell in the entire matrix rather "
        "than the bottom-right corner, stopping as soon as it hits a 0. This means the "
        "result shows only the most similar subsequence shared between the two inputs. "
        "Local alignment is best used when sequences differ in length or you only expect "
        "similarity in a specific region — for example, finding a shared domain or motif."
    )

    return {
        'algorithm': 'Smith-Waterman (Local)',
        'matrix':     matrix,
        'traceback':  traceback,
        'aligned1':   aligned1,
        'aligned2':   aligned2,
        'match_line': match_line,
        'score':      max_score,
        'max_pos':    max_pos,
        'stats':      stats,
        'explanation': explanation
    }


# ─────────────────────────────────────────────────────────────
# SHARED HELPERS
# ─────────────────────────────────────────────────────────────
def build_stats(aligned1, aligned2):
    """
    Builds the match line and calculates alignment statistics.
    Match line: | for match, . for mismatch, space for gap.
    """
    match_line  = ''
    matches     = 0
    mismatches  = 0
    gaps        = 0
    length      = len(aligned1)

    for a, b in zip(aligned1, aligned2):
        if a == '-' or b == '-':
            match_line += ' '
            gaps += 1
        elif a == b:
            match_line += '|'
            matches += 1
        else:
            match_line += '.'
            mismatches += 1

    identity = round(matches / length * 100, 1) if length > 0 else 0.0

    stats = {
        'length':     length,
        'matches':    matches,
        'mismatches': mismatches,
        'gaps':       gaps,
        'identity':   identity
    }

    return match_line, stats