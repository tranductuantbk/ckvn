/* Tiện ích giao diện: gọi API, định dạng số, các khối HTML dùng lại */
const API = {
  async get(path) {
    const r = await fetch('/api' + path);
    let body = null;
    try { body = await r.json(); } catch (e) { /* bỏ qua */ }
    if (!r.ok) {
      const err = new Error((body && body.detail) || ('HTTP ' + r.status));
      err.status = r.status;
      throw err;
    }
    return body.data;
  },
  async post(path) {
    const r = await fetch('/api' + path, { method: 'POST' });
    return (await r.json()).data;
  },
};

const fmt = {
  num(v, d = 2) {
    if (v === null || v === undefined || Number.isNaN(v)) return '—';
    return Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  },
  pct(v, d = 2) { return (v === null || v === undefined) ? '—' : fmt.num(v * 100, d) + '%'; },
  spct(v, d = 2) { return (v === null || v === undefined) ? '—' : (v > 0 ? '+' : '') + fmt.num(v * 100, d) + '%'; },
  snum(v, d = 2) { return (v === null || v === undefined) ? '—' : (v > 0 ? '+' : '') + fmt.num(v, d); },
  tone(v) { return v > 0 ? 'good' : (v < 0 ? 'bad' : 'muted'); },
  big(v) {
    if (v === null || v === undefined) return '—';
    const a = Math.abs(v);
    if (a >= 1e9) return fmt.num(v / 1e9, 2) + 'B';
    if (a >= 1e6) return fmt.num(v / 1e6, 2) + 'M';
    if (a >= 1e3) return fmt.num(v / 1e3, 1) + 'K';
    return fmt.num(v, 0);
  },
};

const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function card({ title, badge, tone = '', value, unit = '', lines = [], onclick }) {
  const b = badge ? `<span class="badge ${badge.tone || tone || 'muted'}">${esc(badge.text)}</span>` : '';
  const ls = lines.filter(Boolean).map((l) => `<div class="card-line">${l}</div>`).join('');
  return `<div class="card ${tone}" ${onclick ? `onclick="${onclick}" style="cursor:pointer"` : ''}>
    <div class="card-head"><div class="card-title">${esc(title)}</div>${b}</div>
    <div class="card-value">${value ?? '—'}${unit ? `<small>${esc(unit)}</small>` : ''}</div>${ls}</div>`;
}

function loadingBox(text = 'Đang tải dữ liệu...') {
  return `<div class="loading"><div><div class="spinner"></div>${esc(text)}</div></div>`;
}

function table(cols, rows, { onRow, sortKey, sortDir } = {}) {
  const head = cols.map((c) => `<th data-k="${c.k}" class="${c.l ? 'l' : ''} ${sortKey === c.k ? 'sorted' : ''}">${esc(c.t)}${sortKey === c.k ? (sortDir > 0 ? ' ▲' : ' ▼') : ''}</th>`).join('');
  const body = rows.map((r, i) => `<tr data-i="${i}">${cols.map((c) => {
    const raw = r[c.k];
    const txt = c.f ? c.f(raw, r) : esc(raw ?? '—');
    const cls = c.tone ? fmt.tone(raw) : '';
    return `<td class="${c.l ? 'l' : ''} ${cls}">${txt}</td>`;
  }).join('')}</tr>`).join('');
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

const ICONS = {
  cockpit: '<path d="M4 4h7v7H4zM13 4h7v4h-7zM13 10h7v10h-7zM4 13h7v7H4z"/>',
  macro: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  regime: '<path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7z"/><path d="M9 12l2 2 4-4"/>',
  pca: '<path d="M3 17l5-6 4 4 4-7 5 9"/>',
  screener: '<path d="M4 6h16M7 12h10M10 18h4"/>',
  system: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
};
const icon = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[k]}</svg>`;
