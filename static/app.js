// static/app.js

// ── File upload & drag and drop ────────────────────────────
function handleUpload(event, targetId) {
  const file = event.target.files[0];
  if (file) loadFile(file, targetId);
}

function handleDrop(event, targetId) {
  event.preventDefault();
  const file = event.dataTransfer.files[0];
  if (file) loadFile(file, targetId);
}

function loadFile(file, targetId) {
  const formData = new FormData();
  formData.append('file', file);
  fetch('/upload_sequence', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      document.getElementById(targetId).value = data.content;
      const infoId = targetId === 'seq1' ? 'file1info' : 'file2info';
      document.getElementById(infoId).textContent = `✅ ${file.name}`;
    });
}

// ── Main alignment ─────────────────────────────────────────
async function runAlignment() {
  const username  = document.getElementById('username').value.trim();
  const seq1      = document.getElementById('seq1').value.trim();
  const seq2      = document.getElementById('seq2').value.trim();
  const algorithm = document.querySelector('input[name="algorithm"]:checked').value;
  const match     = document.getElementById('match').value;
  const mismatch  = document.getElementById('mismatch').value;
  const gap       = document.getElementById('gap').value;

  if (!username) { alert('Please enter your username.'); return; }
  if (!seq1)     { alert('Please enter Sequence 1.');    return; }
  if (!seq2)     { alert('Please enter Sequence 2.');    return; }

  const panel = document.getElementById('resultsPanel');
  panel.innerHTML = '<div class="placeholder">Running alignment...</div>';

  const res  = await fetch('/align', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, seq1, seq2, algorithm, match, mismatch, gap })
  });

  const data = await res.json();

  if (data.error) {
    panel.innerHTML = `<div class="result-card">
      <div class="result-body" style="color:var(--red);padding:16px">${data.error}</div>
    </div>`;
    return;
  }

  panel.innerHTML = '';
  renderInputSummary(data, seq1, seq2);
  renderMatrix(data, seq1, seq2);
  renderAlignment(data);
  renderStats(data);
}

// ── Render: Input summary + explanation ────────────────────
function renderInputSummary(data, seq1, seq2) {
  const card = makeCard(data.algorithm, '⚙️');
  card.innerHTML = `
    <div class="seq-lbl">SEQUENCE 1 (${seq1.length} bases)</div>
    <div class="seq-display" style="color:var(--green)">${seq1}</div>
    <div class="seq-lbl">SEQUENCE 2 (${seq2.length} bases)</div>
    <div class="seq-display" style="color:var(--accent)">${seq2}</div>
    <div class="explanation">${data.explanation}</div>
  `;
}

// ── Render: Scoring matrix ─────────────────────────────────
function renderMatrix(data, seq1, seq2) {
  const card = makeCard('Scoring Matrix', '📊');

  const matrix    = data.matrix;
  const tbSet     = new Set(data.traceback_set.map(p => `${p[0]},${p[1]}`));
  const maxDisplay = 15;
  const mRows     = Math.min(matrix.length,    maxDisplay + 1);
  const mCols     = Math.min(matrix[0].length, maxDisplay + 1);

  let tableHTML = `
    <p style="font-size:11px;color:var(--muted);margin-bottom:10px">
      Each cell shows the best alignment score up to that position.
      <span style="color:var(--green)">Green cells</span> = the traceback path used to find the optimal alignment.
    </p>
    <div class="matrix-wrap">
    <table class="matrix-table">
      <thead>
        <tr>
          <th></th><th></th>
          <th>-</th>
          ${Array.from({length: mCols - 1}, (_, j) =>
            `<th class="seq-header">${seq2[j] || ''}</th>`
          ).join('')}
        </tr>
      </thead>
      <tbody>
  `;

  for (let i = 0; i < mRows; i++) {
    const rowLabel = i === 0 ? '-' : seq1[i - 1];
    const labelClass = i > 0 ? 'seq1-header' : '';
    tableHTML += `<tr><th class="${labelClass}">${rowLabel}</th>`;
    for (let j = 0; j < mCols; j++) {
      const inTb = tbSet.has(`${i},${j}`);
      tableHTML += `<td class="${inTb ? 'in-traceback' : ''}">${matrix[i][j]}</td>`;
    }
    tableHTML += '</tr>';
  }

  tableHTML += '</tbody></table></div>';

  if (matrix.length > maxDisplay || matrix[0].length > maxDisplay) {
    tableHTML += `<p style="color:var(--yellow);font-size:11px;margin-top:8px">
      ⚠️ Matrix truncated to ${maxDisplay}×${maxDisplay} for display. Full matrix used for alignment.
    </p>`;
  }

  card.innerHTML = tableHTML;
}

// ── Render: Alignment result ───────────────────────────────
function renderAlignment(data) {
  const card = makeCard('Alignment Result', '🔗');
  card.innerHTML = `
    <p style="font-size:12px;color:var(--muted);margin-bottom:12px">
      | = match &nbsp;&nbsp; · = mismatch &nbsp;&nbsp; (space) = gap
    </p>
    <div class="alignment-block">
      <div class="aln-row">
        <span class="aln-label">SEQ 1</span>
        <span class="aln-seq" style="color:var(--green)">${data.aligned1}</span>
      </div>
      <div class="aln-row">
        <span class="aln-label"></span>
        <span class="aln-seq" style="color:var(--muted)">${data.match_line}</span>
      </div>
      <div class="aln-row">
        <span class="aln-label">SEQ 2</span>
        <span class="aln-seq" style="color:var(--accent)">${data.aligned2}</span>
      </div>
    </div>
  `;
}

// ── Render: Statistics ─────────────────────────────────────
function renderStats(data) {
  const card  = makeCard('Alignment Statistics', '📈');
  const stats = data.stats;

  const items = [
    ['Alignment Score',  data.score,         '#58a6ff'],
    ['Identity',         `${stats.identity}%`,'#7ee787'],
    ['Alignment Length', stats.length,        '#c9d1d9'],
    ['Matches',          stats.matches,       '#7ee787'],
    ['Mismatches',       stats.mismatches,    '#f85149'],
    ['Gaps',             stats.gaps,          '#d29922'],
  ];

  card.innerHTML = `
    <div class="stats-grid">
      ${items.map(([label, val, color]) => `
        <div class="stat-box">
          <div class="stat-val" style="color:${color}">${val}</div>
          <div class="stat-label">${label}</div>
        </div>
      `).join('')}
    </div>
  `;
}

// ── History modal ──────────────────────────────────────────
async function openHistory() {
  document.getElementById('historyModal').style.display = 'flex';
  const records = await fetch('/history').then(r => r.json());

  const rows = records.map(r => `
    <tr>
      <td>${r.id}</td>
      <td>${r.username}</td>
      <td>${r.algorithm}</td>
      <td style="font-family:monospace;color:var(--green)">${r.seq1}</td>
      <td style="font-family:monospace;color:var(--accent)">${r.seq2}</td>
      <td>${r.score}</td>
      <td>${r.identity}%</td>
      <td>${r.timestamp}</td>
      <td><button class="del-btn" onclick="deleteRecord(${r.id}, this)">Delete</button></td>
    </tr>
  `).join('');

  document.getElementById('historyContent').innerHTML = `
    <table class="history-table">
      <thead>
        <tr>
          <th>ID</th><th>Username</th><th>Algorithm</th>
          <th>Seq 1</th><th>Seq 2</th>
          <th>Score</th><th>Identity</th><th>Timestamp</th><th></th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function closeHistory() {
  document.getElementById('historyModal').style.display = 'none';
}

async function deleteRecord(id, btn) {
  if (!confirm(`Delete record ${id}?`)) return;
  await fetch(`/delete/${id}`, { method: 'DELETE' });
  btn.closest('tr').remove();
}

// ── Card helper ────────────────────────────────────────────
function makeCard(title, icon) {
  const panel = document.getElementById('resultsPanel');
  const card  = document.createElement('div');
  card.className = 'result-card';
  card.innerHTML = `
    <div class="result-header"><h3>${icon} &nbsp; ${title}</h3></div>
    <div class="result-body"></div>
  `;
  panel.appendChild(card);
  return card.querySelector('.result-body');
}