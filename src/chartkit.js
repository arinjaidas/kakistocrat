/* The Kakistocrat chart kit. Loaded before ECharts on every page; every chart on the site passes through it.
   House rules: a chart never captures the scroll wheel or a finger; quiet axes; short dates; the section's colour leads. */
(function () {
  const css = v => getComputedStyle(document.body).getPropertyValue(v).trim();
  const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const INK = '#17202C', SOFT = '#5A6370', LINE = '#E3E7EA';
  // older colours in page scripts, mapped to the current palette
  const MAP = { '#b5367a': '#A32C6B', '#5f7f14': '#55720F', '#b87708': '#935E05', '#1c7c99': '#17708B', '#6d5ba8': '#6552A0', '#5e6b4e': '#56634A', '#9aa0a8': '#A9B1BA', '#d4a017': '#C08A1E' };
  const paint = (o, d = 0) => { if (!o || typeof o !== 'object' || d > 7) return; for (const k in o) { const v = o[k]; if (typeof v === 'string' && v[0] === '#') { const n = MAP[v.toLowerCase()]; if (n) o[k] = n; } else if (k !== 'data' || (Array.isArray(v) && v.length < 80)) paint(v, d + 1); } };
  const list = x => Array.isArray(x) ? x : x ? [x] : [];
  const shortDate = (n, span) => v => { v = String(v); const p = v.split('-'); if (p.length < 2 || !/^\d{4}$/.test(p[0])) return v; const m = M[+p[1] - 1]; return span < 100 && p[2] ? `${+p[2]} ${m}` : `${m} ${p[0].slice(2)}`; };
  function tidy(o, el) {
    const own = el.closest('.wb');
    if (o.dataZoom) { const z = list(o.dataZoom).filter(x => x.type !== 'inside'); // 'inside' is what hijacks the wheel
      if (own) o.dataZoom = z; else { const s = z.find(x => x.start || x.startValue); o.dataZoom = s ? [{ type: 'slider', show: false, start: s.start, end: 100 }] : []; if (o.grid && !Array.isArray(o.grid)) o.grid = { ...o.grid, bottom: 30 }; } }
    list(o.series).forEach(s => { if (s.roam) s.roam = false; });
    for (const ax of list(o.xAxis)) { if (ax.type === 'category' && Array.isArray(ax.data) && /^\d{4}-\d{2}/.test(ax.data[0] || '')) { const n = ax.data.length, daily = String(ax.data[0]).length === 10; const f = shortDate(n, daily ? n : 1e4); ax.axisLabel = { ...ax.axisLabel, formatter: f, hideOverlap: true, interval: Math.max(0, Math.ceil(n / Math.max(3, Math.floor(el.clientWidth / 95))) - 1) }; }
      ax.axisLine = { lineStyle: { color: '#C3C9CF' } }; ax.axisTick = { show: false }; if (ax.type === 'category' || ax.type === 'time') ax.splitLine = { show: false }; }
    for (const ay of list(o.yAxis)) if (ay.type !== 'category') { ay.axisLine = { show: false }; ay.axisTick = { show: false }; ay.splitNumber = ay.splitNumber || 4; ay.splitLine = ay.splitLine && ay.splitLine.show === false ? ay.splitLine : { lineStyle: { color: LINE } }; }
    if (o.legend) list(o.legend).forEach(l => { if (l.show === false) return; l.icon = 'roundRect'; l.itemWidth = 14; l.itemHeight = 3; l.itemGap = 16; if (l.left == null && l.right == null) l.left = 0; l.textStyle = { ...l.textStyle, color: INK, fontSize: 12.5 }; });
    if (o.tooltip) o.tooltip = { ...o.tooltip, backgroundColor: '#fff', borderColor: '#C3C9CF', borderWidth: 1, padding: [8, 11], transitionDuration: 0, confine: true, extraCssText: 'box-shadow:0 6px 24px rgba(23,32,44,.14);border-radius:0', textStyle: { color: INK, fontSize: 13, fontFamily: 'IBM Plex Sans, system-ui, sans-serif' }, axisPointer: { type: 'line', lineStyle: { color: INK, width: 1, type: 'solid', opacity: .45 } } };
    o.animation = false; paint(o);
    const sec = css('--sec'), f = list(o.series)[0];
    if (sec && f && (!f.type || f.type === 'line' || f.type === 'bar')) { for (const k of ['lineStyle', 'itemStyle']) if (f[k] && /^#17202c$/i.test(f[k].color || '')) f[k] = { ...f[k], color: sec }; }
    return o;
  }
  let names; const index = () => names || (names = fetch('/api/search.json').then(r => r.json()).then(s => { const m = {}; s.forEach(x => { if (/^(co|st|c|s)$/.test(x[0])) { m[x[1].toLowerCase()] = x[2]; if (x[0] === 'co') m[x[1].replace(/ \([^)]*\)$/, '').toLowerCase()] = x[2]; } }); return m; }));
  function wrap(e) {
    const init = e.init, sec = css('--sec') || INK;
    e.registerTheme('kk', { color: [sec, INK, '#A32C6B', '#17708B', '#935E05', '#6552A0', '#55720F', '#7B4B2A'].filter((c, i, a) => a.findIndex(x => x.toLowerCase() === c.toLowerCase()) === i), textStyle: { fontFamily: 'IBM Plex Sans, system-ui, sans-serif' }, categoryAxis: { axisLabel: { color: SOFT } }, valueAxis: { axisLabel: { color: SOFT } }, timeAxis: { axisLabel: { color: SOFT } } });
    e.init = function (el, th, op) {
      const c = init.call(this, el, th || 'kk', op); if (!el || !el.closest) return c;
      if (!el.closest('.term')) { const set = c.setOption; c.setOption = function (o, ...r) { try { if (o) tidy(o, el); } catch (x) { console.warn('chart kit', x); } return set.call(this, o, ...r); }; }
      if (!el.closest('.wb,.term,#en-chart,#co-chart,#ds-map,[data-noclick]')) c.on('click', p => { if (p.componentType !== 'series') return;
        if (p.data && p.data.s && /^[A-Z0-9&-]+$/.test(p.data.s)) { location.href = '/company/' + p.data.s.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-') + '/'; return; }
        const keys = [p.data && p.data.name, p.name, p.seriesName]; if (p.seriesType === 'heatmap') { const y = (c.getOption().yAxis || [])[0]; if (y && y.data && p.value) keys.unshift(y.data[p.value[1]]); }
        index().then(m => { const k = keys.find(k => k && m[String(k).toLowerCase()]); if (k) location.href = m[String(k).toLowerCase()]; }); });
      return c; };
  }
  let lib; Object.defineProperty(window, 'echarts', { configurable: true, get: () => lib, set: v => { lib = v; Promise.resolve().then(() => { if (v && v.init && !v.__k) { v.__k = 1; wrap(v); } }); } });
  // cards that open a page
  document.addEventListener('click', ev => { const t = ev.target.closest && ev.target.closest('[data-href]'); if (!t) return; const a = ev.target.closest('a,button,select,input'); if (a && t.contains(a)) return; location.href = t.dataset.href; });
  addEventListener('load', () => { if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {}); try { if (Date.now() - (+localStorage.getItem('ogdPing') || 0) < 18e5) return; localStorage.setItem('ogdPing', Date.now()); } catch (e) {} setTimeout(() => fetch('/api/ogd/refresh', { keepalive: true }).catch(() => {}), 4000); });
})();
