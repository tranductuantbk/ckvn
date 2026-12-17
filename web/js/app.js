/* Khung ứng dụng: điều hướng, đồng hồ phiên, tìm kiếm, cập nhật tự động */
const NAV = [
  { k: 'cockpit', t: 'Tổng quan', s: 'Tổng hợp 2 trụ cột' },
  { k: 'macro', t: 'Vĩ mô', s: 'Fed, lãi suất, tỷ giá, hàng hoá' },
  { k: 'regime', t: 'Chế độ thị trường', s: 'HMM · Fear&Greed · Độ rộng · EVT' },
  { k: 'pca', t: 'PCA & RMT', s: 'Cấu trúc tương quan VN30' },
  { k: 'screener', t: 'Bộ lọc cổ phiếu', s: 'Xếp hạng đa nhân tố HOSE' },
  { k: 'system', t: 'Dữ liệu & hệ thống', s: 'DuckDB · nguồn · trạng thái' },
];

const APP = {
  status: null,
  cockpit: null,
  lastCompute: null,
  route: null,
  clockOffset: 0,

  parseHash() {
    const parts = (location.hash || '#/cockpit').replace(/^#\/?/, '').split('/');
    return { page: parts[0] || 'cockpit', arg: decodeURIComponent(parts[1] || '') };
  },

  banners() {
    const s = APP.status;
    let out = '';
    if (s && s.demo) out += '<div class="demo-banner">⚠ Đang chạy với <b>DỮ LIỆU MẪU</b> (ngẫu nhiên, không phải thị trường thật). Chạy <code>python run.py</code> (không có --demo) để dùng dữ liệu thật.</div>';
    const errs = s ? Object.keys(s.errors || {}) : [];
    if (errs.length) out += `<div class="err-banner">Một số nguồn dữ liệu đang lỗi: ${errs.map(esc).join(', ')} — xem trang <a href="#/system">Dữ liệu & hệ thống</a>.</div>`;
    return out;
  },

  renderNav() {
    const { page } = APP.parseHash();
    const active = page === 'stock' ? 'screener' : page;
    document.getElementById('nav').innerHTML = NAV.map((n) => `
      <a href="#/${n.k}" class="${n.k === active ? 'active' : ''}">${icon(n.k)}
        <div><div class="nav-title">${n.t}</div><div class="nav-sub">${n.s}</div></div></a>`).join('');
  },

  async render() {
    const { page, arg } = APP.parseHash();
    APP.route = page + '/' + arg;
    APP.renderNav();
    const el = document.getElementById('content');
    const fn = PAGES[page] || PAGES.cockpit;
    CH.disposeAll();
    if (!el.innerHTML || el.dataset.route !== APP.route) el.innerHTML = loadingBox();
    el.dataset.route = APP.route;
    try {
      await fn(el, arg || undefined);
    } catch (e) {
      if (e.status === 503) {
        const s = APP.status || {};
        el.innerHTML = `<div class="loading"><div><div class="spinner"></div>Đang tải dữ liệu lần đầu (có thể mất 1–2 phút)...<br>
          <span class="accent">${esc(s.sync_step || '')}</span><br><span class="dim">Trang sẽ tự hiển thị khi xong.</span></div></div>`;
      } else {
        el.innerHTML = APP.banners() + `<div class="err-banner">Lỗi: ${esc(e.message)}</div>`;
      }
    }
  },

  async pollStatus() {
    try {
      const s = await API.get('/status');
      APP.status = s;
      APP.clockOffset = s.market.server_epoch_ms - Date.now();
      APP.paintStatus();
      if (s.last_compute && s.last_compute !== APP.lastCompute) {
        const first = APP.lastCompute === null;
        APP.lastCompute = s.last_compute;
        APP.loadSide();
        // dữ liệu mới -> vẽ lại trang hiện tại (trừ khi người dùng đang ở trang chi tiết mã)
        const { page } = APP.parseHash();
        const box = document.getElementById('content');
        if (first || page === 'cockpit' || box.querySelector('.loading')) APP.render();
      }
    } catch (e) {
      document.getElementById('conn').className = 'pill bad';
      document.getElementById('conn').textContent = 'Mất kết nối máy chủ';
    }
  },

  paintStatus() {
    const s = APP.status;
    if (!s) return;
    const m = s.market;
    const ph = document.getElementById('phase');
    ph.className = 'phase ' + m.tone;
    ph.textContent = m.label;
    const conn = document.getElementById('conn');
    if (s.demo) { conn.className = 'pill warning'; conn.textContent = 'DỮ LIỆU MẪU'; }
    else if (s.syncing) { conn.className = 'pill accent'; conn.textContent = 'Đang đồng bộ…'; }
    else if (m.is_trading) { conn.className = 'pill good'; conn.textContent = '● LIVE · ~1 phút'; }
    else { conn.className = 'pill'; conn.textContent = 'Chốt phiên · EOD'; }
    const db = s.db || { tables: {} };
    document.getElementById('side-foot').innerHTML = `
      <div><span>Dữ liệu đến</span><b>${esc(s.data_date || '—')}</b></div>
      <div><span>Tính mô hình</span><b>${esc((s.last_compute || '—').slice(11, 19))}</b></div>
      <div><span>DuckDB</span><b>${fmt.num(db.size_mb, 1)} MB</b></div>`;
  },

  tickClock() {
    const s = APP.status;
    if (!s) return;
    const now = new Date(Date.now() + APP.clockOffset);
    const vn = new Date(now.getTime() + 7 * 3600 * 1000);
    const hh = vn.toISOString().slice(11, 19);
    const target = new Date(s.market.next_event_time.replace(' ', 'T') + ':00+07:00');
    let secs = Math.max(0, Math.floor((target - now) / 1000));
    const h = String(Math.floor(secs / 3600)).padStart(2, '0'); secs %= 3600;
    const mm = String(Math.floor(secs / 60)).padStart(2, '0');
    const ss = String(secs % 60).padStart(2, '0');
    document.getElementById('clock').innerHTML = `<span><b>${hh}</b> ICT · ${esc(s.market.weekday)}</span>
      <span class="cd">${esc(s.market.next_event_label)}: <b>${h}:${mm}:${ss}</b></span>`;
  },

  async loadSide() {
    try {
      const c = await API.get('/cockpit');
      APP.cockpit = c;
      const v = c.vn30_today;
      const upPct = v.total ? (v.up / v.total) * 100 : 0;
      const downPct = v.total ? (v.down / v.total) * 100 : 0;
      const weak = v.down > v.up;
      const rg = c.regime;
      document.getElementById('side-widgets').innerHTML = `
      <div class="widget ${weak ? 'alert' : ''}">
        <div class="widget-head"><span>● VN30 HÔM NAY</span><span class="badge ${weak ? 'bad' : 'good'}">${weak ? 'BÊN BÁN' : 'BÊN MUA'}</span></div>
        <div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:8px">
          <span class="mono ${weak ? 'bad' : 'good'}" style="font-size:22px;font-weight:800">${v.up}/${v.total}</span>
          <span class="mono muted" style="font-size:11px">mã tăng · ${esc(v.date)}</span></div>
        <div class="bar"><span style="width:${upPct}%;background:var(--good)"></span><span style="width:${100 - upPct - downPct}%;background:#475569"></span><span style="width:${downPct}%;background:var(--bad)"></span></div>
        <div class="mono" style="display:flex;justify-content:space-between;font-size:11px"><span class="good">Tăng ${v.up}</span><span class="muted">Đứng ${v.flat}</span><span class="bad">Giảm ${v.down}</span></div>
        <div class="chips" style="margin-top:8px">${v.top_up.map((x) => `<span class="chip good" style="cursor:pointer" onclick="goStock('${x.code}')">${x.code} ${fmt.spct(x.chg, 1)}</span>`).join('')}
          ${v.top_down.map((x) => `<span class="chip bad" style="cursor:pointer" onclick="goStock('${x.code}')">${x.code} ${fmt.spct(x.chg, 1)}</span>`).join('')}</div>
      </div>
      <div class="widget">
        <div class="widget-head"><span>◎ CHẾ ĐỘ THỊ TRƯỜNG</span><span class="badge ${rg.tone}">${esc(rg.code)}</span></div>
        <div class="card-line" style="margin-top:8px">P(Stress) <b>${fmt.pct(rg.p, 0)}</b> · F&G <b>${fmt.num(c.fg.value, 0)}</b> · Độ rộng <b>${fmt.num(c.breadth.score, 0)}</b></div>
        <div class="card-line">Trần cổ phiếu gợi ý: <b class="accent">${c.stance.ceiling !== null ? fmt.pct(c.stance.ceiling, 0) : '—'}</b></div>
      </div>`;
    } catch (e) { /* chưa có dữ liệu */ }
  },

  async refresh() {
    await API.post('/refresh');
    document.getElementById('conn').className = 'pill accent';
    document.getElementById('conn').textContent = 'Đang đồng bộ…';
  },

  initSearch() {
    const input = document.getElementById('search');
    const box = document.getElementById('search-results');
    let items = [], sel = 0, timer = null;
    const paint = () => {
      box.innerHTML = items.map((x, i) => `<a href="#/stock/${encodeURIComponent(x.code)}" class="${i === sel ? 'sel' : ''}"><span class="code">${esc(x.code)}</span><span>${esc(x.name || '')}</span><span class="muted" style="margin-left:auto">${esc(x.floor || '')}</span></a>`).join('')
        || '<a class="muted">Không tìm thấy — nhấn Enter để mở mã này</a>';
      box.classList.toggle('show', !!input.value.trim());
    };
    input.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const q = input.value.trim();
        items = q ? await API.get('/search?q=' + encodeURIComponent(q)).catch(() => []) : [];
        sel = 0; paint();
      }, 150);
    });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown') { sel = Math.min(sel + 1, items.length - 1); paint(); e.preventDefault(); }
      if (e.key === 'ArrowUp') { sel = Math.max(sel - 1, 0); paint(); e.preventDefault(); }
      if (e.key === 'Enter') {
        const code = items[sel] ? items[sel].code : input.value.trim().toUpperCase();
        if (code) goStock(code);
        input.value = ''; box.classList.remove('show'); input.blur();
      }
      if (e.key === 'Escape') { input.value = ''; box.classList.remove('show'); input.blur(); }
    });
    input.addEventListener('blur', () => setTimeout(() => box.classList.remove('show'), 200));
    document.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); input.focus(); }
    });
  },

  init() {
    document.getElementById('toggle-side').addEventListener('click', () => document.getElementById('app').classList.toggle('collapsed'));
    document.getElementById('refresh').addEventListener('click', () => APP.refresh());
    window.addEventListener('hashchange', () => APP.render());
    APP.initSearch();
    APP.renderNav();
    APP.pollStatus().then(() => { if (!APP.lastCompute) APP.render(); });
    setInterval(() => APP.pollStatus(), 10000);
    setInterval(() => APP.tickClock(), 1000);
  },
};

APP.init();
