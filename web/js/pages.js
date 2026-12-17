/* Các trang của VN Quant Desk */
const PAGES = {};
const toneOf = (t) => (t === 'good' || t === 'bad' || t === 'warning' ? t : '');
const goStock = (code) => { location.hash = '#/stock/' + encodeURIComponent(code); };

function sscoreList(items, empty) {
  if (!items || !items.length) return `<div class="muted" style="font-size:12px">${empty}</div>`;
  return `<div class="mini-list">${items.map((x) => `
    <div class="mini" onclick="goStock('${esc(x.code)}')">
      <div class="t"><span>${esc(x.code)}</span><span class="${x.s < 0 ? 'bad' : 'good'}">${fmt.snum(x.s, 2)}σ</span></div>
      <div class="s">${esc(x.sector || '—')}</div>
      <div class="b"><span>t½ ${fmt.num(x.half_life, 1)}p</span><span class="${fmt.tone(x.ret1d)}">${fmt.spct(x.ret1d)}</span></div>
    </div>`).join('')}</div>`;
}

/* ============================== TỔNG QUAN ============================== */
PAGES.cockpit = async (el) => {
  const c = await API.get('/cockpit');
  const h = c.headline, st = c.stance, rg = c.regime, fg = c.fg, br = c.breadth, tl = c.tail || {}, pc = c.pca || {};
  const m = c.macro_cards || {}, lq = c.liquidity || {}, val = c.valuation || {}, gs = c.global_stress;
  const db = APP.status && APP.status.db;
  const chip = (txt, tone) => `<span class="chip ${toneOf(tone)}">${txt}</span>`;

  el.innerHTML = `
  ${APP.banners()}
  <div class="panel stance">
    <div class="stance-top">
      <span class="panel-title">Tư thế thị trường định lượng <span class="muted">(quy tắc cố định, không dùng AI)</span></span>
      <span class="stance-label ${toneOf(st.tone)}">${esc(st.label).toUpperCase()}</span>
    </div>
    <div class="stance-meta">
      <span>Trần tỷ trọng cổ phiếu gợi ý: <b class="accent">${st.ceiling !== null ? fmt.pct(st.ceiling, 0) : '—'}</b></span>
      <span>Điểm tổng hợp: <b>${fmt.num(st.score, 2)}</b></span>
      <span>VN-Index: <b>${fmt.num(h.vnindex)}</b> <span class="${fmt.tone(h.vnindex_pct)}">(${fmt.spct(h.vnindex_pct)})</span></span>
      <span>Dữ liệu đến: <b>${esc(c.data_date)}</b></span>
      ${db ? `<span>DuckDB: <b>${Object.keys(db.tables).length} bảng</b> (${fmt.num(db.size_mb, 1)} MB)</span>` : ''}
    </div>
    <div class="chips">
      ${chip(`Stress ${esc(rg.code)} · P=${fmt.pct(rg.p, 0)}`, rg.tone)}
      ${gs ? chip(`Toàn cầu ${esc(gs.code)}`, gs.tone) : ''}
      ${chip(`Độ rộng ${esc(br.code)} (${fmt.num(br.score, 1)}/100)`, br.tone)}
      ${chip(`Fear & Greed ${esc(fg.code)} (${fmt.num(fg.value, 1)})`, fg.tone)}
      ${tl.code ? chip(`Đuôi ${esc(tl.code)} · ξ=${fmt.num(tl.xi, 2)}`, tl.tone) : ''}
      ${pc.code ? chip(`PCA ${esc(pc.code)}`, pc.tone) : ''}
    </div>
    <div style="display:flex;gap:8px">
      <button class="btn primary" onclick="location.hash='#/screener'">${icon('screener')} Bộ lọc cổ phiếu</button>
      <button class="btn" onclick="APP.render()">↻ Làm mới</button>
    </div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <span class="panel-title">VN-Index & VN30 — bối cảnh thị trường</span>
      <span class="pill ${APP.status && APP.status.market.is_trading ? 'good' : 'warning'}">${esc(APP.status ? APP.status.market.label : '')}</span>
    </div>
    <div class="panel-head">
      <div class="toolbar" id="idx-tf">
        <button data-tf="1m">1m</button><button data-tf="5m">5m</button><button data-tf="15m">15m</button>
        <button data-tf="1D" class="on">1D</button>
      </div>
      <span class="sep"></span>
      ${CH.rangeBar('idx-range', ['3M', '6M', '1Y', '3Y', 'ALL'], '1Y')}
      <div class="spacer"></div>
      <span class="mono muted" style="font-size:11.5px">VN-Index <b style="color:#38bdf8">${fmt.num(h.vnindex)}</b> <span class="${fmt.tone(h.vnindex_chg)}">${fmt.snum(h.vnindex_chg)} (${fmt.spct(h.vnindex_pct)})</span>
      · VN30 <b style="color:#f59e0b">${fmt.num(h.vn30)}</b> <span class="${fmt.tone(h.vn30_chg)}">${fmt.snum(h.vn30_chg)} (${fmt.spct(h.vn30_pct)})</span></span>
    </div>
    <div class="chart lg" id="idx-chart"></div>
  </div>

  <div class="section-title">Trụ cột 1 · Vĩ mô & thanh khoản <a href="#/macro" style="font-size:11px;margin-left:auto">Mở trang Vĩ mô →</a></div>
  <div class="grid g3">
    ${m.netliq ? card({ title: 'Thanh khoản ròng Fed', tone: m.netliq.chg >= 0 ? 'good' : 'bad', badge: { text: m.netliq.chg >= 0 ? 'BƠM RÒNG' : 'HÚT RÒNG', tone: m.netliq.chg >= 0 ? 'good' : 'bad' },
      value: '$' + fmt.num(m.netliq.value, 2) + 'T', lines: [`Z-score 52 tuần: <b>${fmt.num(m.netliq.z_1y, 2)}</b> · Δ tuần: <b>${fmt.snum(m.netliq.chg * 1000, 0)} tỷ</b>`, `Fed tài sản − TGA − Reverse Repo · ${esc(m.netliq.date)}`] }) : ''}
    ${m.vix ? card({ title: 'Điều kiện toàn cầu', tone: toneOf(gs && gs.tone), badge: gs ? { text: gs.label.toUpperCase(), tone: gs.tone } : null,
      value: fmt.num(gs ? gs.pct : null, 0), unit: '/100 phân vị', lines: [`VIX <b>${fmt.num(m.vix.value, 1)}</b> (P${fmt.num(m.vix.pct_1y, 0)}) · HY <b>${m.hy ? fmt.num(m.hy.value, 2) + '%' : '—'}</b>`, `US10Y <b>${m.us10y ? fmt.num(m.us10y.value, 2) + '%' : '—'}</b> · DXY <b>${m.dxy ? fmt.num(m.dxy.value, 1) : '—'}</b>`] }) : ''}
    ${m.usdvnd ? card({ title: 'Tỷ giá USD/VND', tone: 'accent', badge: { text: 'P' + fmt.num(m.usdvnd.pct_1y, 0) + ' 1 năm', tone: m.usdvnd.pct_1y > 85 ? 'bad' : 'muted' },
      value: fmt.num(m.usdvnd.value, 0), unit: 'VND', lines: [`Thay đổi: <b class="${fmt.tone(-m.usdvnd.chg)}">${fmt.snum(m.usdvnd.chg, 0)}</b> · Z 1 năm: <b>${fmt.num(m.usdvnd.z_1y, 2)}</b>`, `Nguồn Yahoo Finance · ${esc(m.usdvnd.date)}`] }) : ''}
    ${card({ title: 'Định giá VN-Index', tone: 'accent', badge: { text: val.pe ? (val.pe < 11 ? 'RẺ' : (val.pe > 16 ? 'ĐẮT' : 'HỢP LÝ')) : 'N/A', tone: val.pe ? (val.pe < 11 ? 'good' : (val.pe > 16 ? 'bad' : 'warning')) : 'muted' },
      value: val.pe ? fmt.num(val.pe, 1) + 'x' : '—', unit: 'P/E', lines: [`P/B: <b>${val.pb ? fmt.num(val.pb, 2) + 'x' : '—'}</b>`, 'Nguồn VNDirect (trailing)'] })}
    ${lq.hose_value && lq.hose_value.last ? card({ title: 'Giá trị khớp lệnh HOSE', tone: lq.hose_value.pct_1y > 60 ? 'good' : (lq.hose_value.pct_1y < 25 ? 'bad' : 'warning'), badge: { text: 'P' + fmt.num(lq.hose_value.pct_1y, 0), tone: 'muted' },
      value: fmt.num(lq.hose_value.last, 0), unit: 'tỷ VND', lines: [`MA20: <b>${fmt.num(lq.hose_value.ma20, 0)} tỷ</b> (P${fmt.num(lq.hose_value.ma20_pct_1y, 0)})`, `So với MA20: <b>${fmt.num(lq.hose_value.ratio_ma20, 2)}x</b>`] }) : ''}
    ${lq.vn30 && lq.vn30.last ? card({ title: 'Thanh khoản VN30', tone: lq.vn30.pct_1y > 60 ? 'good' : (lq.vn30.pct_1y < 25 ? 'bad' : 'warning'), badge: { text: 'VOL P' + fmt.num(lq.vn30.pct_1y, 0), tone: 'muted' },
      value: fmt.big(lq.vn30.last), unit: 'CP', lines: [`MA20: <b>${fmt.big(lq.vn30.ma20)}</b> (P${fmt.num(lq.vn30.ma20_pct_1y, 0)})`, `So với MA20: <b>${fmt.num(lq.vn30.ratio_ma20, 2)}x</b>`] }) : ''}
  </div>

  <div class="section-title">Trụ cột 2 · Chế độ thị trường & rủi ro <a href="#/regime" style="font-size:11px;margin-left:auto">Mở trang Chế độ →</a></div>
  <div class="grid g3">
    ${card({ title: 'Căng thẳng hệ thống (HMM)', tone: toneOf(rg.tone), badge: { text: rg.code, tone: rg.tone }, value: fmt.pct(rg.p, 1), unit: 'P(Stress)',
      lines: [`SSI: <b>${fmt.num(rg.ssi, 3)}</b> · Ngưỡng HMM: <b>${fmt.num(rg.boundary, 3)}</b>`, `${esc(rg.label)} · EVR ${fmt.pct(rg.evr, 0)}`], onclick: "location.hash='#/regime/stress'" })}
    ${card({ title: 'Fear & Greed', tone: toneOf(fg.tone), badge: { text: fg.code, tone: fg.tone }, value: fmt.num(fg.value, 1), unit: '/100',
      lines: [`${esc(fg.label)} · Đồng thuận: <b>${fmt.pct(fg.agree, 0)}</b>`, '7 thành phần: động lượng, độ rộng, biến động, VIX...'], onclick: "location.hash='#/regime/fg'" })}
    ${card({ title: 'Độ rộng thị trường', tone: toneOf(br.tone), badge: { text: br.code, tone: br.tone }, value: fmt.num(br.score, 1), unit: '/100',
      lines: [`>MA50: <b>${fmt.pct(br.above50, 1)}</b> · >MA200: <b>${fmt.pct(br.above200, 1)}</b>`, `Tăng ${br.adv} · Giảm ${br.dec} · NH-NL ${fmt.spct(br.nhnl)}`], onclick: "location.hash='#/regime/breadth'" })}
    ${card({ title: 'Rủi ro đuôi (EVT)', tone: toneOf(tl.tone), badge: { text: tl.code || 'N/A', tone: tl.tone }, value: fmt.pct(tl.es99, 2), unit: 'ES 99%',
      lines: [`VaR99: <b>${fmt.pct(tl.var99, 2)}</b> · ξ = <b>${fmt.num(tl.xi, 2)}</b>`, `Biến động ngày (20p): <b>${fmt.pct(tl.vol20, 2)}</b>`], onclick: "location.hash='#/regime/tail'" })}
    ${card({ title: 'Cấu trúc tương quan VN30', tone: toneOf(pc.tone), badge: { text: pc.code || 'N/A', tone: pc.tone }, value: fmt.pct(pc.lambda1_share, 1), unit: 'λ₁ / N',
      lines: [`Absorption ratio: <b>${fmt.pct(pc.ar_now, 1)}</b> (z ${fmt.num(pc.ar_z, 2)})`, `${pc.n_signal ?? '—'} yếu tố vượt ngưỡng Marchenko-Pastur`], onclick: "location.hash='#/pca'" })}
    ${card({ title: 'Lớp phủ rủi ro', tone: toneOf(st.tone), badge: { text: st.code, tone: st.tone }, value: st.ceiling !== null ? fmt.pct(st.ceiling, 0) : '—', unit: 'trần cổ phiếu',
      lines: ['40% (1−P Stress) + 30% Độ rộng + 30% F&G', `Điểm: <b>${fmt.num(st.score, 2)}</b> · ${esc(st.label)}`] })}
  </div>

  <div class="grid g2" style="margin-top:16px">
    <div class="panel"><div class="panel-head"><span class="panel-title">Quá bán cục bộ (S-score ≤ −2σ)</span></div>
      <div class="panel-sub">Lệch khỏi xu hướng chung của thị trường · bấm mã để xem chi tiết</div>${sscoreList(c.oversold, 'Không có mã nào ≤ −2σ hôm nay.')}</div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Quá mua cục bộ (S-score ≥ +2σ)</span></div>
      <div class="panel-sub">t½: số phiên ước tính để quay về trung bình</div>${sscoreList(c.overbought, 'Không có mã nào ≥ +2σ hôm nay.')}</div>
  </div>
  <div class="note">Mọi chỉ báo được tính tự động từ dữ liệu công khai, chỉ phục vụ nghiên cứu cá nhân, không phải khuyến nghị đầu tư.
  Cập nhật lúc ${esc(c.generated_at)} · tính trong ${fmt.num(c.compute_sec, 1)}s.</div>`;

  let tf = '1D';
  const load = async () => {
    const box = document.getElementById('idx-chart');
    if (!box) return;
    try {
      const [a, b] = await Promise.all([API.get('/index/VNINDEX?tf=' + tf), API.get('/index/VN30?tf=' + tf)]);
      if (!a.bars.length) { box.innerHTML = loadingBox(a.note || 'Chưa có dữ liệu trong phiên'); return; }
      const toS = (bars) => bars.map((x) => ({ time: x.time, value: x.close }));
      const da = toS(a.bars);
      const { chart } = CH.ts(box, [
        { name: 'VN-Index', data: da, type: 'area', color: '#38bdf8' },
        { name: 'VN30', data: toS(b.bars), color: '#f59e0b', scale: 'left' },
      ]);
      chart.applyOptions({ timeScale: { timeVisible: tf !== '1D' } });
      if (tf === '1D') CH.bindRange('idx-range', chart, da);
    } catch (e) { box.innerHTML = loadingBox('Lỗi tải biểu đồ: ' + e.message); }
  };
  document.querySelectorAll('#idx-tf button').forEach((btn) => btn.addEventListener('click', () => {
    document.querySelectorAll('#idx-tf button').forEach((x) => x.classList.remove('on'));
    btn.classList.add('on');
    tf = btn.dataset.tf;
    document.getElementById('idx-range').style.visibility = tf === '1D' ? 'visible' : 'hidden';
    load();
  }));
  await load();
};

/* ================================ VĨ MÔ ================================ */
PAGES.macro = async (el) => {
  const d = await API.get('/macro');
  const k = d.cards || {};
  const mc = (key, title, unit, nd = 2, invert = false, prefix = '') => {
    const x = k[key];
    if (!x) return '';
    const up = invert ? x.chg < 0 : x.chg > 0;
    return card({ title, tone: x.chg === 0 ? '' : (up ? 'good' : 'bad'), badge: { text: 'P' + fmt.num(x.pct_1y, 0) + ' 1Y', tone: 'muted' },
      value: prefix + fmt.num(x.value, nd), unit, lines: [`Thay đổi: <b class="${up ? 'good' : 'bad'}">${fmt.snum(x.chg, nd)}</b> · Z: <b>${fmt.num(x.z_1y, 2)}</b>`, `Ngày ${esc(x.date)}`] });
  };
  el.innerHTML = `${APP.banners()}
  <div class="page-head"><h1>Vĩ mô & thanh khoản toàn cầu</h1>
  <p>Thanh khoản Fed, lãi suất, rủi ro tín dụng, tỷ giá và hàng hoá — nguồn FRED (Fed St. Louis) và Yahoo Finance, miễn phí.</p></div>
  <div class="grid g5">
    ${mc('netliq', 'Thanh khoản ròng Fed', 'nghìn tỷ USD', 3, false, '$')}
    ${mc('vix', 'VIX', '', 2, true)}${mc('hy', 'HY spread', '%', 2, true)}
    ${mc('us10y', 'Lợi suất Mỹ 10 năm', '%', 2, true)}${mc('us2y', 'Lợi suất Mỹ 2 năm', '%', 2, true)}
    ${mc('usdvnd', 'USD/VND', 'VND', 0, true)}${mc('dxy', 'Chỉ số USD (DXY)', '', 2, true)}
    ${mc('gold', 'Vàng', 'USD/oz', 1)}${mc('brent', 'Dầu Brent', 'USD', 2)}${mc('spx', 'S&P 500', '', 1)}
  </div>
  <div class="grid g2" style="margin-top:16px">
    <div class="panel"><div class="panel-head"><span class="panel-title">Thanh khoản ròng Fed vs S&P 500</span><div class="spacer"></div>${CH.rangeBar('r-liq', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="panel-sub">Net liquidity = Tổng tài sản Fed − TGA − ON RRP (nghìn tỷ USD)</div><div class="chart md" id="c-liq"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Căng thẳng toàn cầu: VIX & HY spread</span><div class="spacer"></div>${CH.rangeBar('r-vix', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="panel-sub">VIX tăng / chênh lệch High Yield nới rộng = khẩu vị rủi ro giảm</div><div class="chart md" id="c-vix"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Tỷ giá USD/VND & DXY</span><div class="spacer"></div>${CH.rangeBar('r-fx', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="panel-sub">Áp lực tỷ giá thường đi cùng dòng vốn ngoại rút ra</div><div class="chart md" id="c-fx"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Lợi suất TPCP Mỹ 10Y – 2Y</span><div class="spacer"></div>${CH.rangeBar('r-yc', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="panel-sub">Cột: chênh lệch 10Y−2Y (đường cong lợi suất)</div><div class="chart md" id="c-yc"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Vàng & dầu Brent</span><div class="spacer"></div>${CH.rangeBar('r-cm', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="chart md" id="c-cm"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Thành phần thanh khoản Fed</span><div class="spacer"></div>${CH.rangeBar('r-fed', ['1Y', '3Y', '5Y', 'ALL'], '3Y')}</div>
      <div class="chart md" id="c-fed"></div></div>
  </div>`;
  const $ = (id) => document.getElementById(id);
  let r = CH.ts($('c-liq'), [{ name: 'Net Liquidity ($T)', data: d.netliq, type: 'area', precision: 3 }, { name: 'S&P 500', data: d.spx, scale: 'left', color: '#f59e0b' }]);
  CH.bindRange('r-liq', r.chart, d.netliq);
  r = CH.ts($('c-vix'), [{ name: 'VIX', data: d.vix, color: '#f43f5e' }, { name: 'HY spread %', data: d.hy, scale: 'left', color: '#a78bfa' }]);
  CH.bindRange('r-vix', r.chart, d.vix);
  r = CH.ts($('c-fx'), [{ name: 'USD/VND', data: d.usdvnd, type: 'area', precision: 0 }, { name: 'DXY', data: d.dxy, scale: 'left', color: '#f59e0b' }]);
  CH.bindRange('r-fx', r.chart, d.usdvnd);
  const map2 = Object.fromEntries((d.us2y || []).map((p) => [p.time, p.value]));
  const spread = (d.us10y || []).filter((p) => map2[p.time] !== undefined).map((p) => ({ time: p.time, value: +(p.value - map2[p.time]).toFixed(2), color: p.value - map2[p.time] >= 0 ? 'rgba(34,197,94,.5)' : 'rgba(244,63,94,.5)' }));
  r = CH.ts($('c-yc'), [{ name: '10Y %', data: d.us10y }, { name: '2Y %', data: d.us2y, color: '#f59e0b' }, { name: '10Y−2Y', data: spread, type: 'histogram', scale: 'spr', color: '#22c55e', margins: { top: 0.7, bottom: 0 } }]);
  CH.bindRange('r-yc', r.chart, d.us10y);
  r = CH.ts($('c-cm'), [{ name: 'Vàng', data: d.gold, color: '#fbbf24', precision: 1 }, { name: 'Brent', data: d.brent, scale: 'left', color: '#94a3b8' }]);
  CH.bindRange('r-cm', r.chart, d.gold);
  r = CH.ts($('c-fed'), [{ name: 'Tài sản Fed ($T)', data: d.walcl, precision: 3 }, { name: 'TGA ($T)', data: d.tga, scale: 'left', color: '#f59e0b', precision: 3 }, { name: 'ON RRP ($T)', data: d.rrp, scale: 'left', color: '#a78bfa', precision: 3 }]);
  CH.bindRange('r-fed', r.chart, d.walcl);
};

/* ============================ CHẾ ĐỘ THỊ TRƯỜNG ============================ */
PAGES.regime = async (el, tab = 'stress') => {
  const d = await API.get('/regime');
  const c = await API.get('/cockpit');
  const tabs = [['stress', 'Căng thẳng hệ thống (HMM)'], ['fg', 'Fear & Greed'], ['breadth', 'Độ rộng thị trường'], ['tail', 'Rủi ro đuôi (EVT)']];
  const head = `${APP.banners()}<div class="page-head"><h1>Chế độ thị trường & rủi ro</h1>
    <p>Các mô hình định lượng chạy trên dữ liệu cuối ngày của toàn sàn HOSE, VN-Index và rổ VN30.</p></div>
    <div class="tabs">${tabs.map(([k, t]) => `<a href="#/regime/${k}" class="${k === tab ? 'on' : ''}">${t}</a>`).join('')}</div>`;
  const $ = (id) => document.getElementById(id);
  const rg = c.regime;

  if (tab === 'stress') {
    const hm = d.hmm || {};
    const cn = d.components_now || {};
    el.innerHTML = head + `
    <div class="grid g4">
      ${card({ title: 'Chế độ hiện tại', tone: toneOf(rg.tone), badge: { text: rg.code, tone: rg.tone }, value: esc(rg.label), lines: [`HMM hội tụ: <b>${hm.converged ? 'Có' : 'Không'}</b> · Tách cụm <b>${fmt.num(hm.separation, 2)}σ</b>`] })}
      ${card({ title: 'P(Stress | dữ liệu đến hôm nay)', tone: rg.p > 0.6 ? 'bad' : (rg.p > 0.4 ? 'warning' : 'good'), value: fmt.pct(rg.p, 1), lines: ['Bộ lọc tiến Hamilton – không dùng dữ liệu tương lai'] })}
      ${card({ title: 'Chỉ số căng thẳng SSI', tone: 'accent', value: fmt.num(rg.ssi, 3), unit: '(0–1)', lines: [`Ngưỡng chuyển chế độ: <b>${fmt.num(hm.boundary, 3)}</b>`, `EVR thành phần chính: <b>${fmt.pct(rg.evr, 0)}</b>`] })}
      ${card({ title: 'Độ bền trạng thái', tone: '', value: fmt.num(hm.duration && hm.duration[1], 0), unit: 'phiên (Stress)', lines: [`Êm: <b>${fmt.num(hm.duration && hm.duration[0], 0)} phiên</b>`, `μ Êm ${fmt.num(hm.mu && hm.mu[0], 3)} · μ Stress ${fmt.num(hm.mu && hm.mu[1], 3)}`] })}
    </div>
    <div class="panel" style="margin-top:16px"><div class="panel-head"><span class="panel-title">SSI (4 trụ đồng pha) vs VN30 & MA200</span><div class="spacer"></div>${CH.rangeBar('r-ssi', ['1Y', '3Y', 'ALL'], 'ALL')}</div>
      <div class="panel-sub">Đường đứt vàng: ngưỡng chuyển chế độ HMM · đỏ: vùng khủng hoảng (0.80)</div><div class="chart" id="c-ssi"></div></div>
    <div class="grid g2">
      <div class="panel"><div class="panel-head"><span class="panel-title">Xác suất P(Stress) theo thời gian</span></div><div class="chart md" id="c-p"></div></div>
      <div class="panel"><div class="panel-head"><span class="panel-title">4 thành phần SSI hiện tại (phân vị)</span></div><div class="chart md" id="c-comp"></div></div>
    </div>
    <div class="grid g2">
      <div class="panel"><div class="panel-head"><span class="panel-title">Các giai đoạn căng thẳng đã phát hiện</span></div>
        ${table([{ k: 'start', t: 'Bắt đầu', l: 1 }, { k: 'end', t: 'Kết thúc', l: 1 }, { k: 'days', t: 'Số phiên' }, { k: 'ssi_max', t: 'SSI max', f: (v) => fmt.num(v, 3) }, { k: 'index_change', t: 'VN30 trong kỳ', f: (v) => fmt.spct(v), tone: 1 }, { k: 'ongoing', t: 'Trạng thái', f: (v) => (v ? '<span class="bad">Đang diễn ra</span>' : 'Đã kết thúc') }], d.periods || [])}</div>
      <div class="panel"><div class="panel-head"><span class="panel-title">Lợi suất VN30 tương lai theo vùng xác suất Stress</span></div>
        ${table([{ k: 'bucket', t: 'Vùng P(Stress)', l: 1 }, { k: 'share', t: 'Tỷ trọng', f: (v) => fmt.pct(v, 1) }, { k: 'f21_mean', t: 'TB 21 phiên', f: (v) => fmt.spct(v), tone: 1 }, { k: 'f21_p10', t: 'P10 21 phiên', f: (v) => fmt.spct(v), tone: 1 }, { k: 'f63_mean', t: 'TB 63 phiên', f: (v) => fmt.spct(v), tone: 1 }, { k: 'f63_win', t: 'Tỷ lệ thắng 63p', f: (v) => fmt.pct(v, 0) }], d.forward || [])}
        <div class="note">Thống kê quá khứ, không đảm bảo lặp lại.</div></div>
    </div>`;
    const lines = [];
    if (hm.boundary) lines.push({ price: hm.boundary, color: '#fbbf24', title: 'HMM' });
    lines.push({ price: 0.8, color: '#f43f5e', title: 'Khủng hoảng' });
    const r = CH.ts($('c-ssi'), [{ name: 'SSI', data: d.ssi, color: '#f43f5e', precision: 3, scale: 'left', lines }, { name: 'VN30', data: d.vn30, color: '#38bdf8' }, { name: 'MA200', data: d.ma200, color: '#94a3b8', lineStyle: 2, width: 1 }]);
    CH.bindRange('r-ssi', r.chart, d.ssi);
    CH.ts($('c-p'), [{ name: 'P(Stress)', data: d.p_stress.map((p) => ({ time: p.time, value: p.value * 100 })), type: 'area', color: '#f43f5e', fmt: (v) => fmt.num(v, 1) + '%' }]);
    const names = d.component_names || {};
    CH.ec($('c-comp'), {
      tooltip: { trigger: 'item' }, grid: { left: 10, right: 40, top: 10, bottom: 10, containLabel: true },
      xAxis: { type: 'value', max: 1, axisLabel: { formatter: (v) => v * 100 + '%' } },
      yAxis: { type: 'category', data: Object.keys(cn).map((k) => names[k] || k) },
      series: [{ type: 'bar', data: Object.values(cn).map((v) => ({ value: v, itemStyle: { color: v > 0.8 ? '#f43f5e' : (v > 0.5 ? '#f59e0b' : '#22c55e') } })), label: { show: true, position: 'right', color: '#d8e1ef', formatter: (p) => fmt.pct(p.value, 0) } }],
    });
  } else if (tab === 'fg') {
    const fg = c.fg;
    const names = d.fg_names || {};
    el.innerHTML = head + `
    <div class="grid g2">
      <div class="panel"><div class="panel-head"><span class="panel-title">Fear & Greed hôm nay</span><span class="badge ${fg.tone}">${esc(fg.code)}</span></div><div class="chart md" id="c-gauge"></div></div>
      <div class="panel"><div class="panel-head"><span class="panel-title">7 thành phần (phân vị 0–100)</span></div><div class="chart md" id="c-fgc"></div></div>
    </div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Lịch sử Fear & Greed vs VN-Index</span><div class="spacer"></div>${CH.rangeBar('r-fg', ['1Y', '3Y', 'ALL'], '3Y')}</div>
      <div class="panel-sub">Dưới 25: cực kỳ sợ hãi · trên 75: cực kỳ tham lam</div><div class="chart" id="c-fg"></div></div>`;
    CH.ec($('c-gauge'), {
      tooltip: { show: false },
      series: [{ type: 'gauge', startAngle: 200, endAngle: -20, min: 0, max: 100, radius: '95%', center: ['50%', '60%'],
        axisLine: { lineStyle: { width: 18, color: [[0.25, '#f43f5e'], [0.45, '#fb923c'], [0.55, '#94a3b8'], [0.75, '#4ade80'], [1, '#22c55e']] } },
        pointer: { width: 5, itemStyle: { color: '#d8e1ef' } }, axisTick: { show: false }, splitLine: { length: 18, lineStyle: { color: '#0d1426', width: 2 } },
        axisLabel: { color: '#8391ab', distance: 24, fontSize: 10 },
        detail: { valueAnimation: true, formatter: (v) => fmt.num(v, 1) + '\n' + fg.label, color: '#d8e1ef', fontSize: 22, fontFamily: 'Consolas', offsetCenter: [0, '35%'], lineHeight: 28 },
        data: [{ value: fg.value }] }],
    });
    const comp = fg.components || {};
    const keys = Object.keys(comp).filter((k) => comp[k] !== null);
    CH.ec($('c-fgc'), {
      tooltip: { trigger: 'item' }, grid: { left: 10, right: 40, top: 10, bottom: 10, containLabel: true },
      xAxis: { type: 'value', max: 100 }, yAxis: { type: 'category', data: keys.map((k) => names[k] || k) },
      series: [{ type: 'bar', data: keys.map((k) => ({ value: comp[k], itemStyle: { color: comp[k] < 45 ? '#f43f5e' : (comp[k] > 55 ? '#22c55e' : '#94a3b8') } })), label: { show: true, position: 'right', color: '#d8e1ef', formatter: (p) => fmt.num(p.value, 0) },
        markLine: { symbol: 'none', data: [{ xAxis: 50 }], lineStyle: { color: '#f59e0b', type: 'dashed' }, label: { show: false } } }],
    });
    const r = CH.ts($('c-fg'), [{ name: 'Fear & Greed', data: d.fg, color: '#a78bfa', scale: 'left', precision: 1, lines: [{ price: 25, color: '#f43f5e', title: 'Sợ hãi' }, { price: 75, color: '#22c55e', title: 'Tham lam' }] }, { name: 'VN-Index', data: d.vnindex, color: '#38bdf8' }]);
    CH.bindRange('r-fg', r.chart, d.fg);
  } else if (tab === 'breadth') {
    const br = c.breadth;
    el.innerHTML = head + `
    <div class="grid g4">
      ${card({ title: 'Điểm độ rộng', tone: toneOf(br.tone), badge: { text: br.code, tone: br.tone }, value: fmt.num(br.score, 1), unit: '/100', lines: [esc(br.label), `${br.n} mã đủ thanh khoản (≥1 tỷ/phiên)`] })}
      ${card({ title: 'Trên MA50', tone: br.above50 > 0.5 ? 'good' : 'bad', value: fmt.pct(br.above50, 1), lines: ['Xu hướng ngắn – trung hạn'] })}
      ${card({ title: 'Trên MA200', tone: br.above200 > 0.5 ? 'good' : 'bad', value: fmt.pct(br.above200, 1), lines: ['Xu hướng dài hạn'] })}
      ${card({ title: 'Tăng / Giảm hôm nay', tone: br.adv >= br.dec ? 'good' : 'bad', value: `${br.adv} / ${br.dec}`, lines: [`Đứng giá: ${br.unch} · Đỉnh mới − Đáy mới 52 tuần: <b>${fmt.spct(br.nhnl)}</b>`] })}
    </div>
    <div class="panel" style="margin-top:16px"><div class="panel-head"><span class="panel-title">Tỷ lệ cổ phiếu trên MA50 / MA200</span><div class="spacer"></div>${CH.rangeBar('r-br', ['1Y', '3Y', 'ALL'], '3Y')}</div><div class="chart" id="c-br"></div></div>
    <div class="grid g2">
      <div class="panel"><div class="panel-head"><span class="panel-title">Đường Tăng − Giảm (A/D line) vs VN-Index</span></div><div class="chart md" id="c-ad"></div></div>
      <div class="panel"><div class="panel-head"><span class="panel-title">Đỉnh mới − Đáy mới 52 tuần (% số mã)</span></div><div class="chart md" id="c-nh"></div></div>
    </div>`;
    const pct = (arr) => (arr || []).map((p) => ({ time: p.time, value: +(p.value * 100).toFixed(2) }));
    const r = CH.ts($('c-br'), [{ name: '% > MA50', data: pct(d.breadth.above50), color: '#38bdf8', fmt: (v) => fmt.num(v, 1) + '%', lines: [{ price: 50, color: '#94a3b8', title: '50%' }] }, { name: '% > MA200', data: pct(d.breadth.above200), color: '#f59e0b', fmt: (v) => fmt.num(v, 1) + '%' }, { name: 'Điểm', data: d.breadth.score, color: '#a78bfa', width: 1, lineStyle: 2 }]);
    CH.bindRange('r-br', r.chart, d.breadth.above50);
    CH.ts($('c-ad'), [{ name: 'A/D line', data: d.breadth.ad_line, color: '#22c55e', precision: 0 }, { name: 'VN-Index', data: d.vnindex, color: '#38bdf8', scale: 'left' }]);
    CH.ts($('c-nh'), [{ name: 'NH − NL', data: pct(d.breadth.nhnl).map((p) => ({ ...p, color: p.value >= 0 ? 'rgba(34,197,94,.6)' : 'rgba(244,63,94,.6)' })), type: 'histogram', fmt: (v) => fmt.num(v, 1) + '%' }]);
  } else if (tab === 'tail') {
    const t = d.tail || {};
    el.innerHTML = head + `
    <div class="grid g4">
      ${card({ title: 'VaR 99% (GPD)', tone: toneOf(t.tone), badge: { text: t.code || 'N/A', tone: t.tone }, value: fmt.pct(t.var99, 2), lines: ['Mức lỗ 1 ngày chỉ bị vượt 1% số phiên', `Lịch sử: <b>${fmt.pct(t.hist_var99, 2)}</b>`] })}
      ${card({ title: 'Expected Shortfall 99%', tone: 'bad', value: fmt.pct(t.es99, 2), lines: ['Lỗ trung bình khi đã vượt VaR', `Lịch sử: <b>${fmt.pct(t.hist_es99, 2)}</b>`] })}
      ${card({ title: 'Chỉ số đuôi ξ', tone: toneOf(t.tone), value: fmt.num(t.xi, 3), lines: [esc(t.label || ''), `β = ${fmt.num(t.beta, 4)} · ${t.n_exceed || 0}/${t.n || 0} phiên vượt ngưỡng`] })}
      ${card({ title: 'Biến động ngày (20 phiên)', tone: 'accent', value: fmt.pct(t.vol20, 2), lines: [`Năm hoá: <b>${fmt.pct((t.vol20 || 0) * Math.sqrt(252), 1)}</b>`] })}
    </div>
    <div class="grid g2" style="margin-top:16px">
      <div class="panel"><div class="panel-head"><span class="panel-title">Phân phối lợi suất VN-Index (3 năm) vs phân phối chuẩn</span></div><div class="chart md" id="c-hist"></div></div>
      <div class="panel"><div class="panel-head"><span class="panel-title">Mức sụt giảm từ đỉnh 1 năm</span></div><div class="chart md" id="c-dd"></div></div>
    </div>
    <div class="panel"><div class="panel-head"><span class="panel-title">10 phiên giảm mạnh nhất trong lịch sử dữ liệu</span></div>
      <div class="chips">${(t.worst_days || []).map((w) => `<span class="chip bad">${fmt.pct(w, 2)}</span>`).join('')}</div>
      <div class="note">EVT (Peaks-Over-Threshold): khớp phân phối Pareto tổng quát cho các phiên lỗ vượt ngưỡng 95%. ξ > 0.3 cho thấy rủi ro sập mạnh cao hơn giả định phân phối chuẩn.</div></div>`;
    if (t.hist) {
      CH.ec($('c-hist'), {
        legend: { textStyle: { color: '#8391ab' }, top: 0 },
        xAxis: { type: 'category', data: t.hist.x.map((x) => (x * 100).toFixed(1) + '%') },
        yAxis: { type: 'value' },
        series: [{ name: 'Thực tế', type: 'bar', data: t.hist.count, itemStyle: { color: '#38bdf8aa' } },
          { name: 'Chuẩn', type: 'line', data: t.hist.normal.map((v) => +v.toFixed(2)), smooth: true, symbol: 'none', lineStyle: { color: '#f59e0b' } }],
      });
    }
    CH.ts($('c-dd'), [{ name: 'Drawdown', data: d.drawdown.map((p) => ({ time: p.time, value: p.value * 100 })), type: 'area', color: '#f43f5e', fmt: (v) => fmt.num(v, 1) + '%' }]);
  }
};

/* ============================== PCA & RMT ============================== */
PAGES.pca = async (el) => {
  const p = await API.get('/pca');
  if (!p) { el.innerHTML = loadingBox('Chưa đủ dữ liệu cho PCA'); return; }
  el.innerHTML = `${APP.banners()}<div class="page-head"><h1>PCA & Lý thuyết ma trận ngẫu nhiên (RMT)</h1>
    <p>Phân tích cấu trúc tương quan của ${p.n} cổ phiếu VN30 trong ${p.window} phiên gần nhất. Giá trị riêng vượt ngưỡng Marchenko-Pastur là "tín hiệu", còn lại là nhiễu.</p></div>
  <div class="grid g4">
    ${card({ title: 'Yếu tố thị trường λ₁ / N', tone: toneOf(p.tone), badge: { text: p.code, tone: p.tone }, value: fmt.pct(p.lambda1_share, 1), lines: [esc(p.label)] })}
    ${card({ title: 'Absorption ratio (3 PC)', tone: 'accent', value: fmt.pct(p.ar_now, 1), lines: [`Z-score: <b>${fmt.num(p.ar_z, 2)}</b> · Δ 5 điểm: <b>${fmt.spct(p.ar_delta5)}</b>`] })}
    ${card({ title: 'Số yếu tố có ý nghĩa', tone: '', value: p.n_signal, unit: `/ ${p.n}`, lines: [`Ngưỡng MP λ₊ = <b>${fmt.num(p.mp_max, 2)}</b> (q = N/T = ${fmt.num(p.n / p.t, 2)})`] })}
    ${card({ title: 'Giá trị riêng lớn nhất', tone: '', value: fmt.num(p.eigen[0], 2), lines: [`λ₂ = <b>${fmt.num(p.eigen[1], 2)}</b> · λ₃ = <b>${fmt.num(p.eigen[2], 2)}</b>`] })}
  </div>
  <div class="grid g2" style="margin-top:16px">
    <div class="panel"><div class="panel-head"><span class="panel-title">Phổ giá trị riêng vs ngưỡng Marchenko-Pastur</span></div><div class="chart md" id="c-eig"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Absorption ratio theo thời gian</span></div>
      <div class="panel-sub">Tăng = cổ phiếu đồng pha hơn, thị trường mong manh hơn</div><div class="chart md" id="c-ar"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Tải trọng PC1 (yếu tố thị trường) & PC2</span></div><div class="chart lg" id="c-load"></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Ma trận tương quan VN30</span></div><div class="chart lg" id="c-heat"></div></div>
  </div>`;
  const $ = (id) => document.getElementById(id);
  CH.ec($('c-eig'), {
    xAxis: { type: 'category', data: p.eigen.map((_, i) => 'λ' + (i + 1)) }, yAxis: { type: 'value', name: '' },
    series: [{ type: 'bar', data: p.eigen.map((v) => ({ value: +v.toFixed(3), itemStyle: { color: v > p.mp_max ? '#38bdf8' : '#334155' } })),
      markLine: { symbol: 'none', data: [{ yAxis: p.mp_max, name: 'λ₊ MP' }], lineStyle: { color: '#f59e0b', type: 'dashed' }, label: { color: '#f59e0b', formatter: 'MP λ₊ ' + fmt.num(p.mp_max, 2) } } }],
  });
  CH.ts($('c-ar'), [{ name: 'Absorption ratio', data: p.ar_series.map((x) => ({ time: x.time, value: x.value * 100 })), type: 'area', fmt: (v) => fmt.num(v, 1) + '%' }, { name: 'λ₁/N', data: p.l1_series.map((x) => ({ time: x.time, value: x.value * 100 })), color: '#f59e0b', fmt: (v) => fmt.num(v, 1) + '%' }]);
  const L = [...p.loadings].sort((a, b) => b.pc1 - a.pc1);
  CH.ec($('c-load'), {
    legend: { textStyle: { color: '#8391ab' }, top: 0 }, grid: { left: 10, right: 20, top: 30, bottom: 10, containLabel: true },
    yAxis: { type: 'category', data: L.map((x) => x.code), inverse: true }, xAxis: { type: 'value' },
    series: [{ name: 'PC1', type: 'bar', data: L.map((x) => +x.pc1.toFixed(3)), itemStyle: { color: '#38bdf8' } },
      { name: 'PC2', type: 'bar', data: L.map((x) => +x.pc2.toFixed(3)), itemStyle: { color: '#f59e0b' } }],
  });
  const cm = p.corr, data = [];
  cm.matrix.forEach((row, i) => row.forEach((v, j) => data.push([j, i, +v.toFixed(2)])));
  CH.ec($('c-heat'), {
    tooltip: { position: 'top', formatter: (q) => `${cm.codes[q.value[1]]} × ${cm.codes[q.value[0]]}: ${q.value[2]}` },
    grid: { left: 10, right: 10, top: 10, bottom: 60, containLabel: true },
    xAxis: { type: 'category', data: cm.codes, axisLabel: { rotate: 90, fontSize: 9 } }, yAxis: { type: 'category', data: cm.codes, axisLabel: { fontSize: 9 } },
    visualMap: { min: -0.2, max: 1, calculable: false, orient: 'horizontal', left: 'center', bottom: 0, itemHeight: 200, textStyle: { color: '#8391ab' }, inRange: { color: ['#1e3a8a', '#0d1426', '#f59e0b', '#f43f5e'] } },
    series: [{ type: 'heatmap', data, emphasis: { itemStyle: { borderColor: '#fff' } } }],
  });
};

/* ============================ BỘ LỌC CỔ PHIẾU ============================ */
PAGES.screener = async (el) => {
  const d = await API.get('/screener');
  const S = PAGES.screener.state || (PAGES.screener.state = { q: '', sector: '', vn30: false, minVal: 3, sortKey: 'score', sortDir: -1 });
  const cols = [
    { k: 'code', t: 'Mã', f: (v, r) => `<b class="accent">${esc(v)}</b>${r.vn30 ? ' <span class="badge accent">VN30</span>' : ''}` },
    { k: 'sector', t: 'Ngành', l: 1, f: (v) => `<span class="muted">${esc(v || '—')}</span>` },
    { k: 'price', t: 'Giá', f: (v) => fmt.num(v, 2) },
    { k: 'chg1d', t: '%1 phiên', f: (v) => fmt.spct(v), tone: 1 },
    { k: 'chg1w', t: '%1 tuần', f: (v) => fmt.spct(v), tone: 1 },
    { k: 'chg1m', t: '%1 tháng', f: (v) => fmt.spct(v), tone: 1 },
    { k: 'chg3m', t: '%3 tháng', f: (v) => fmt.spct(v), tone: 1 },
    { k: 'chg1y', t: '%1 năm', f: (v) => fmt.spct(v), tone: 1 },
    { k: 'rsi14', t: 'RSI14', f: (v) => `<span class="${v > 70 ? 'bad' : (v < 30 ? 'good' : '')}">${fmt.num(v, 0)}</span>` },
    { k: 'dist_ma200', t: 'vs MA200', f: (v) => fmt.spct(v, 1), tone: 1 },
    { k: 'from_high52', t: 'Từ đỉnh 52T', f: (v) => fmt.spct(v, 1) },
    { k: 'vol20', t: 'Biến động', f: (v) => fmt.pct(v, 0) },
    { k: 'beta', t: 'Beta', f: (v) => fmt.num(v, 2) },
    { k: 'value_ma20', t: 'GTGD (tỷ)', f: (v) => fmt.num(v, 1) },
    { k: 'vol_ratio', t: 'KL 5/20', f: (v) => `<span class="${v > 1.5 ? 'warning' : ''}">${fmt.num(v, 2)}</span>` },
    { k: 's_score', t: 'S-score', f: (v) => (v === null || v === undefined ? '—' : `<span class="${v <= -2 ? 'good' : (v >= 2 ? 'bad' : '')}">${fmt.snum(v, 2)}</span>`) },
    { k: 'score', t: 'Điểm', f: (v) => `<b>${fmt.num(v, 0)}</b>` },
  ];
  el.innerHTML = `${APP.banners()}<div class="page-head"><h1>Bộ lọc cổ phiếu</h1>
    <p>${d.rows.length} cổ phiếu HOSE có GTGD trung bình 20 phiên ≥ ${d.min_value_bn} tỷ. Điểm = 30% động lượng 3 tháng + 20% 1 tháng + 20% vị trí so với MA200 + 15% thanh khoản + 15% biến động thấp (xếp hạng phân vị).</p></div>
    <div class="filters">
      <input id="f-q" placeholder="Lọc theo mã / tên..." value="${esc(S.q)}">
      <select id="f-sec"><option value="">Tất cả ngành</option>${d.sectors.map((s) => `<option ${s === S.sector ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select>
      <label><input type="checkbox" id="f-vn30" ${S.vn30 ? 'checked' : ''}> Chỉ VN30</label>
      <label>GTGD tối thiểu <input id="f-val" type="number" min="0" step="1" value="${S.minVal}" style="width:70px"> tỷ</label>
      <span class="muted mono" id="f-count" style="font-size:12px"></span>
    </div>
    <div id="tbl"></div>`;
  const draw = () => {
    let rows = d.rows.filter((r) => (!S.q || r.code.includes(S.q.toUpperCase()) || (r.name || '').toUpperCase().includes(S.q.toUpperCase()))
      && (!S.sector || r.sector === S.sector) && (!S.vn30 || r.vn30) && (r.value_ma20 >= S.minVal));
    rows = rows.sort((a, b) => {
      const x = a[S.sortKey], y = b[S.sortKey];
      if (x === null || x === undefined) return 1;
      if (y === null || y === undefined) return -1;
      return (x > y ? 1 : x < y ? -1 : 0) * S.sortDir;
    });
    document.getElementById('f-count').textContent = rows.length + ' mã';
    const box = document.getElementById('tbl');
    box.innerHTML = table(cols, rows, { sortKey: S.sortKey, sortDir: S.sortDir });
    box.querySelectorAll('th').forEach((th) => th.addEventListener('click', () => {
      const k = th.dataset.k;
      if (S.sortKey === k) S.sortDir *= -1; else { S.sortKey = k; S.sortDir = -1; }
      draw();
    }));
    box.querySelectorAll('tbody tr').forEach((tr) => tr.addEventListener('click', () => goStock(rows[+tr.dataset.i].code)));
  };
  const bind = (id, ev, fn) => document.getElementById(id).addEventListener(ev, (e) => { fn(e.target); draw(); });
  bind('f-q', 'input', (t) => { S.q = t.value.trim(); });
  bind('f-sec', 'change', (t) => { S.sector = t.value; });
  bind('f-vn30', 'change', (t) => { S.vn30 = t.checked; });
  bind('f-val', 'input', (t) => { S.minVal = +t.value || 0; });
  draw();
};

/* ============================== CHI TIẾT MÃ ============================== */
PAGES.stock = async (el, code) => {
  code = (code || '').toUpperCase();
  let tf = '1D';
  el.innerHTML = loadingBox('Đang tải ' + code + '...');
  const first = await API.get('/stock/' + encodeURIComponent(code) + '?tf=1D');
  const info = first.info, m = first.metrics;
  const bars = first.bars, last = bars[bars.length - 1], prev = bars[bars.length - 2] || last;
  const chg = last.close / prev.close - 1;
  const kv = m ? [
    ['%1 tuần', fmt.spct(m.chg1w)], ['%1 tháng', fmt.spct(m.chg1m)], ['%3 tháng', fmt.spct(m.chg3m)], ['%1 năm', fmt.spct(m.chg1y)],
    ['RSI14', fmt.num(m.rsi14, 1)], ['So với MA50', fmt.spct(m.dist_ma50)], ['So với MA200', fmt.spct(m.dist_ma200)], ['Từ đỉnh 52 tuần', fmt.spct(m.from_high52)],
    ['Biến động năm hoá', fmt.pct(m.vol20, 1)], ['Beta (120 phiên)', fmt.num(m.beta, 2)], ['GTGD TB20', fmt.num(m.value_ma20, 1) + ' tỷ'],
    ['KL 5 / 20 phiên', fmt.num(m.vol_ratio, 2)], ['S-score', fmt.snum(m.s_score, 2)], ['Điểm tổng hợp', fmt.num(m.score, 0)],
  ] : [];
  el.innerHTML = `${APP.banners()}
  <div class="panel">
    <div class="panel-head">
      <button class="btn" onclick="history.back()">← Quay lại</button>
      <span style="font-family:var(--mono);font-size:22px;font-weight:800" class="accent">${esc(code)}</span>
      <span>${esc(info.name || '')}</span>
      ${info.sector ? `<span class="badge muted">${esc(info.sector)}</span>` : ''}${info.floor ? `<span class="badge accent">${esc(info.floor)}</span>` : ''}
      <div class="spacer"></div>
      <span class="mono" style="font-size:20px;font-weight:700">${fmt.num(last.close, 2)}</span>
      <span class="mono ${fmt.tone(chg)}">${fmt.snum(last.close - prev.close, 2)} (${fmt.spct(chg)})</span>
    </div>
    <div class="panel-head">
      <div class="toolbar" id="s-tf"><button data-tf="5m">5m</button><button data-tf="15m">15m</button><button data-tf="1h">1h</button><button data-tf="1D" class="on">1D</button></div>
      <span class="sep"></span>${CH.rangeBar('s-range', ['3M', '6M', '1Y', '3Y', 'ALL'], '1Y')}
      <div class="spacer"></div><span class="muted mono" style="font-size:11px">Giá điều chỉnh (nghìn đồng) · nguồn VNDirect</span>
    </div>
    <div class="chart lg" id="s-chart"></div>
  </div>
  ${m ? `<div class="panel"><div class="panel-head"><span class="panel-title">Chỉ số định lượng</span></div><div class="grid g4">${kv.map(([k, v]) => `<div class="kv"><div>${k}</div><div>${v}</div></div>`).join('')}</div></div>`
    : '<div class="note">Mã này chưa nằm trong bộ lọc (thanh khoản thấp hoặc không thuộc HOSE) nên chỉ hiển thị biểu đồ.</div>'}`;
  const draw = (b) => {
    const chart = CH.candles(document.getElementById('s-chart'), b, { intraday: tf !== '1D', mas: tf === '1D' ? [20, 50, 200] : [20] });
    if (tf === '1D') CH.bindRange('s-range', chart, b);
  };
  draw(bars);
  document.querySelectorAll('#s-tf button').forEach((btn) => btn.addEventListener('click', async () => {
    document.querySelectorAll('#s-tf button').forEach((x) => x.classList.remove('on'));
    btn.classList.add('on');
    tf = btn.dataset.tf;
    document.getElementById('s-range').style.visibility = tf === '1D' ? 'visible' : 'hidden';
    try {
      const r = await API.get('/stock/' + encodeURIComponent(code) + '?tf=' + tf);
      if (!r.bars.length) { document.getElementById('s-chart').innerHTML = loadingBox('Không có dữ liệu khung ' + tf); return; }
      draw(r.bars);
    } catch (e) { document.getElementById('s-chart').innerHTML = loadingBox('Lỗi: ' + e.message); }
  }));
};

/* ============================ DỮ LIỆU & HỆ THỐNG ============================ */
PAGES.system = async (el) => {
  const s = await API.get('/status');
  const errs = Object.entries(s.errors || {});
  const tables = Object.entries((s.db && s.db.tables) || {});
  el.innerHTML = `${APP.banners()}<div class="page-head"><h1>Dữ liệu & hệ thống</h1><p>Trạng thái đồng bộ, cơ sở dữ liệu DuckDB và các nguồn dữ liệu miễn phí đang dùng.</p></div>
  <div class="grid g3">
    <div class="panel"><div class="panel-head"><span class="panel-title">Trạng thái</span></div><div class="kv">
      <div>Phiên bản</div><div>${esc(s.version)}${s.demo ? ' · DỮ LIỆU MẪU' : ''}</div>
      <div>Dữ liệu đến ngày</div><div>${esc(s.data_date || '—')}</div>
      <div>Đồng bộ đầy đủ</div><div>${esc(s.last_full_sync || '—')}</div>
      <div>Cập nhật trong phiên</div><div>${esc(s.last_live_sync || '—')}</div>
      <div>Tính mô hình</div><div>${esc(s.last_compute || '—')}</div>
      <div>Đang đồng bộ</div><div>${s.syncing ? esc(s.sync_step || 'Có') : 'Không'}</div>
    </div><div style="margin-top:12px"><button class="btn primary" onclick="APP.refresh()">↻ Tải lại toàn bộ dữ liệu</button></div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">DuckDB · ${fmt.num(s.db && s.db.size_mb, 1)} MB</span></div><div class="kv">
      ${tables.map(([t, n]) => `<div>${esc(t)}</div><div>${fmt.num(n, 0)} dòng</div>`).join('')}</div>
      <div class="note">File: data/${s.demo ? 'demo' : 'market'}.duckdb — có thể mở bằng DuckDB CLI hoặc Python để tự phân tích.</div></div>
    <div class="panel"><div class="panel-head"><span class="panel-title">Lỗi gần nhất</span></div>
      ${errs.length ? errs.map(([k, v]) => `<div class="err-banner"><b>${esc(k)}</b><br>${esc(v)}</div>`).join('') : '<div class="muted">Không có lỗi.</div>'}</div>
  </div>
  <div class="panel"><div class="panel-head"><span class="panel-title">Nguồn dữ liệu miễn phí</span></div>
    ${table([{ k: 'src', t: 'Nguồn', l: 1 }, { k: 'what', t: 'Dữ liệu', l: 1 }, { k: 'freq', t: 'Tần suất', l: 1 }], [
      { src: 'VNDirect dchart API', what: 'Nến VN-Index, VN30, HNX, UPCOM, cổ phiếu (ngày & phút)', freq: 'Trong phiên ~1 phút' },
      { src: 'VNDirect finfo API', what: 'Giá điều chỉnh toàn sàn HOSE, danh sách mã, ngành ICB, rổ VN30, P/E–P/B', freq: 'Trong phiên ~1 phút / cuối ngày' },
      { src: 'FRED (Fed St. Louis)', what: 'Tài sản Fed, TGA, ON RRP, VIX, HY spread, lợi suất 2Y/10Y', freq: 'Ngày / tuần' },
      { src: 'Yahoo Finance', what: 'USD/VND, DXY, vàng, dầu Brent, S&P 500', freq: 'Ngày' },
    ])}
    <div class="note">Đây là các API công khai, không chính thức, có thể thay đổi hoặc giới hạn truy cập bất cứ lúc nào. Nếu một nguồn lỗi, các phần khác vẫn chạy bình thường.</div></div>`;
};
