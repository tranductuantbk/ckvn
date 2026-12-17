/* Biểu đồ: TradingView Lightweight Charts (chuỗi thời gian) + Apache ECharts (biểu đồ khác) */
const CH = {
  colors: ['#38bdf8', '#f59e0b', '#a78bfa', '#22c55e', '#f43f5e', '#2dd4bf', '#e879f9', '#94a3b8'],
  live: [],   // biểu đồ đang hiển thị (huỷ khi đổi trang)

  disposeAll() {
    CH.live.forEach((c) => { try { c.remove ? c.remove() : c.dispose(); } catch (e) { /* */ } });
    CH.live = [];
  },

  base(el, extra = {}) {
    const chart = LightweightCharts.createChart(el, Object.assign({
      autoSize: true,
      layout: { background: { type: 'solid', color: 'transparent' }, textColor: '#8391ab', fontFamily: 'Consolas, monospace', fontSize: 11 },
      grid: { vertLines: { color: 'rgba(36,52,90,.35)' }, horzLines: { color: 'rgba(36,52,90,.35)' } },
      rightPriceScale: { borderColor: '#1b2742' },
      leftPriceScale: { borderColor: '#1b2742' },
      timeScale: { borderColor: '#1b2742', rightOffset: 3 },
      crosshair: { mode: 0 },
      localization: { locale: 'vi-VN' },
    }, extra));
    CH.live.push(chart);
    return chart;
  },

  /* Nhiều chuỗi trên một biểu đồ.
     defs: [{name, data:[{time,value}], color, type:'line'|'area'|'histogram', scale:'right'|'left'|'xyz', fmt:(v)=>str, lineStyle}] */
  ts(el, defs, opts = {}) {
    el.innerHTML = '';
    const legend = document.createElement('div');
    legend.className = 'chart-legend';
    el.appendChild(legend);
    const usesLeft = defs.some((d) => d.scale === 'left');
    const chart = CH.base(el, { leftPriceScale: { visible: usesLeft, borderColor: '#1b2742' } });
    const series = defs.map((d, i) => {
      const color = d.color || CH.colors[i % CH.colors.length];
      const common = { priceScaleId: d.scale || 'right', lastValueVisible: d.lastValue !== false, priceLineVisible: false,
        priceFormat: d.priceFormat || { type: 'price', precision: d.precision ?? 2, minMove: 1 / Math.pow(10, d.precision ?? 2) } };
      let s;
      if (d.type === 'area') {
        s = chart.addAreaSeries({ ...common, lineColor: color, topColor: color + '44', bottomColor: color + '05', lineWidth: 2 });
      } else if (d.type === 'histogram') {
        s = chart.addHistogramSeries({ ...common, color: color + 'aa' });
      } else {
        s = chart.addLineSeries({ ...common, color, lineWidth: d.width || 2, lineStyle: d.lineStyle || 0 });
      }
      if (d.scale && !['left', 'right'].includes(d.scale)) {
        chart.priceScale(d.scale).applyOptions({ scaleMargins: d.margins || { top: 0.75, bottom: 0 } });
      }
      s.setData((d.data || []).filter((p) => p.value !== null && p.value !== undefined));
      (d.lines || []).forEach((ln) => s.createPriceLine({ price: ln.price, color: ln.color || '#f59e0b', lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: ln.title || '' }));
      return { def: d, s, color };
    });
    const fmtV = (d, v) => (d.fmt ? d.fmt(v) : fmt.num(v, d.precision ?? 2));
    const paint = (param) => {
      legend.innerHTML = series.map(({ def, s, color }) => {
        let v;
        if (param && param.time && param.seriesData) {
          const p = param.seriesData.get(s);
          v = p ? (p.value ?? p.close) : undefined;
        } else {
          const data = def.data || [];
          v = data.length ? data[data.length - 1].value : undefined;
        }
        return `<span><b style="color:${color}">${esc(def.name)}:</b> ${v === undefined ? '—' : fmtV(def, v)}</span>`;
      }).join('') + (opts.extraLegend || '');
    };
    paint();
    chart.subscribeCrosshairMove(paint);
    chart.timeScale().fitContent();
    return { chart, series };
  },

  /* Nến + khối lượng + đường MA */
  candles(el, bars, { intraday = false, mas = [20, 50, 200] } = {}) {
    el.innerHTML = '';
    const legend = document.createElement('div');
    legend.className = 'chart-legend';
    el.appendChild(legend);
    const chart = CH.base(el, { timeScale: { borderColor: '#1b2742', timeVisible: intraday, secondsVisible: false } });
    const cs = chart.addCandlestickSeries({ upColor: '#22c55e', downColor: '#f43f5e', borderVisible: false, wickUpColor: '#22c55e', wickDownColor: '#f43f5e', priceLineVisible: true });
    cs.setData(bars.map((b) => ({ time: b.time, open: b.open, high: b.high, low: b.low, close: b.close })));
    const vs = chart.addHistogramSeries({ priceScaleId: 'vol', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false });
    chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
    vs.setData(bars.map((b) => ({ time: b.time, value: b.volume, color: b.close >= b.open ? 'rgba(34,197,94,.35)' : 'rgba(244,63,94,.35)' })));
    const maColors = ['#f59e0b', '#38bdf8', '#a78bfa'];
    const maSeries = mas.map((n, i) => {
      const s = chart.addLineSeries({ color: maColors[i], lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      const data = [];
      let sum = 0;
      bars.forEach((b, j) => {
        sum += b.close;
        if (j >= n) sum -= bars[j - n].close;
        if (j >= n - 1) data.push({ time: b.time, value: sum / n });
      });
      s.setData(data);
      return { n, s, data, color: maColors[i] };
    });
    const paint = (param) => {
      let bar = bars[bars.length - 1];
      if (param && param.time && param.seriesData && param.seriesData.get(cs)) bar = param.seriesData.get(cs);
      if (!bar) return;
      const mv = maSeries.map(({ n, s, data, color }) => {
        const p = param && param.seriesData && param.time ? param.seriesData.get(s) : data[data.length - 1];
        return `<span style="color:${color}">MA${n} ${p ? fmt.num(p.value, 2) : ''}</span>`;
      }).join('');
      legend.innerHTML = `<span>O <b>${fmt.num(bar.open)}</b> H <b>${fmt.num(bar.high)}</b> L <b>${fmt.num(bar.low)}</b> C <b>${fmt.num(bar.close)}</b></span>${mv}`;
    };
    paint();
    chart.subscribeCrosshairMove(paint);
    chart.timeScale().fitContent();
    if (!intraday && bars.length > 260) CH.setRange(chart, '1Y', bars);
    return chart;
  },

  setRange(chart, range, data) {
    if (range === 'ALL' || !data || !data.length) { chart.timeScale().fitContent(); return; }
    const days = { '1M': 31, '3M': 92, '6M': 183, '1Y': 366, '3Y': 1096, '5Y': 1827 }[range];
    const lastT = data[data.length - 1].time;
    const last = typeof lastT === 'number' ? new Date(lastT * 1000) : new Date(lastT);
    const from = new Date(last.getTime() - days * 86400000);
    const toKey = (d) => (typeof lastT === 'number' ? Math.floor(d.getTime() / 1000) : d.toISOString().slice(0, 10));
    try { chart.timeScale().setVisibleRange({ from: toKey(from), to: lastT }); } catch (e) { chart.timeScale().fitContent(); }
  },

  rangeBar(id, ranges = ['3M', '6M', '1Y', '3Y', 'ALL'], def = 'ALL') {
    return `<div class="toolbar" id="${id}">${ranges.map((r) => `<button data-r="${r}" class="${r === def ? 'on' : ''}">${r}</button>`).join('')}</div>`;
  },

  bindRange(id, chart, data) {
    const bar = document.getElementById(id);
    if (!bar) return;
    bar.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      bar.querySelectorAll('button').forEach((x) => x.classList.remove('on'));
      b.classList.add('on');
      CH.setRange(chart, b.dataset.r, data);
    }));
    const on = bar.querySelector('button.on');
    if (on) CH.setRange(chart, on.dataset.r, data);
  },

  /* ECharts với giao diện tối */
  ec(el, option) {
    const c = echarts.init(el, null, { renderer: 'canvas' });
    const baseAxis = { axisLine: { lineStyle: { color: '#24345a' } }, axisLabel: { color: '#8391ab', fontFamily: 'Consolas, monospace', fontSize: 10.5 }, splitLine: { lineStyle: { color: 'rgba(36,52,90,.35)' } } };
    const o = Object.assign({ backgroundColor: 'transparent', textStyle: { color: '#d8e1ef', fontFamily: 'Segoe UI, sans-serif' },
      tooltip: { trigger: 'axis', backgroundColor: '#111b31', borderColor: '#24345a', textStyle: { color: '#d8e1ef', fontSize: 12 } },
      grid: { left: 50, right: 20, top: 30, bottom: 30, containLabel: true } }, option);
    ['xAxis', 'yAxis'].forEach((k) => {
      if (o[k]) o[k] = (Array.isArray(o[k]) ? o[k] : [o[k]]).map((a) => Object.assign({}, baseAxis, a));
    });
    c.setOption(o);
    const ro = new ResizeObserver(() => c.resize());
    ro.observe(el);
    CH.live.push({ dispose: () => { ro.disconnect(); c.dispose(); } });
    return c;
  },
};
