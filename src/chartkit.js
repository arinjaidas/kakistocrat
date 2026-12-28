/* The Kakistocrat chart kit. Loaded before ECharts on every page; every chart on the site passes through it.
   House rules: a chart never captures the scroll wheel or a finger; quiet axes; short dates; the section's colour leads. */
(function () {
  const css = v => getComputedStyle(document.body).getPropertyValue(v).trim();
  const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const INK = '#15171A', SOFT = '#5A6370', LINE = '#E3E7EA';
  // older colours in page scripts, mapped to the current palette
  const MAP = { '#9aa0a8': '#A9B1BA' };
  const paint = (o, d = 0) => { if (!o || typeof o !== 'object' || d > 7) return; for (const k in o) { const v = o[k]; if (typeof v === 'string' && v[0] === '#') { const n = MAP[v.toLowerCase()]; if (n) o[k] = n; } else if (k !== 'data' || (Array.isArray(v) && v.length < 80)) paint(v, d + 1); } };
  const small = el => el.clientWidth < 520;
  // every other chart on the site gets the house look here: bold first line, rounded bars, latest value printed at the end
  function bold(o, el) {
    const S = list(o.series), sec = css('--sec') || INK, lines = S.filter(s => (!s.type || s.type === 'line') && !s.stack && !(s.data || []).every(x => x == null));
    const vf = o.tooltip && o.tooltip.valueFormatter, say = v => { v = Array.isArray(v) ? v.at(-1) : v && typeof v === 'object' ? v.value : v; if (v == null || v === '-') return ''; const t = vf ? String(vf(v)) : ''; return t && t !== '—' ? t.replace(/^-/, '−') : (+v < 0 ? '−' : '') + Math.abs(+v).toLocaleString('en-IN', { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 100 ? 1 : 2 }); };
    // names written at the line ends spread out instead of printing over each other
    const nm = S.filter(s => s.endLabel && s.endLabel.show !== false && s.type === 'line'); if (nm.length > 1) { let long = 0; nm.forEach(s => { s.labelLayout = { moveOverlap: 'shiftY', hideOverlap: false }; s.endLabel = { ...s.endLabel, fontSize: 12.5, fontWeight: 600 }; long = Math.max(long, String(s.name || '').length); }); if (o.grid && !Array.isArray(o.grid)) o.grid = { ...o.grid, right: Math.max(+o.grid.right || 0, Math.min(long * 7.4 + 12, el.clientWidth * .34)) }; }
    const named = lines.some(s => s.endLabel), few = lines.length && lines.length <= 4 && !named && !el.closest('[data-plain]') && list(o.yAxis).length < 2 && el.clientHeight >= 200; let wide = 0;
    lines.forEach((s, i) => { const w = (s.lineStyle && s.lineStyle.width) || 2, dash = s.lineStyle && s.lineStyle.type && s.lineStyle.type !== 'solid';
      if (w > 0) s.lineStyle = { cap: 'round', join: 'round', ...s.lineStyle, width: dash ? 2 : lines.length > 5 ? Math.max(1.4, w) : i ? Math.max(2.2, w) : 3.4 };
      if (s.areaStyle && w > 0 && lines.length < 3) s.areaStyle = { color: sec, opacity: .08 };
      const d = s.data || []; let k = d.length - 1; while (k >= 0 && (d[k] == null || d[k] === '-' || (Array.isArray(d[k]) && d[k][1] == null))) k--;
      if (few && !dash && k >= 0 && k === d.length - 1) { const t = say(d[k]); if (t && t.length < 14) { wide = Math.max(wide, t.length); s.endLabel = { show: true, formatter: t, color: INK, fontSize: i ? 14 : 16, fontWeight: 600, distance: 8 }; s.labelLayout = { moveOverlap: 'shiftY' }; } } });
    if (wide && o.grid && !Array.isArray(o.grid)) o.grid = { ...o.grid, right: Math.max(+o.grid.right || 0, wide * 9.4 + 14) };
    S.filter(s => s.type === 'bar' && !s.stack).forEach(s => { const flat = list(o.yAxis).some(a => a.type === 'category'); s.itemStyle = { ...s.itemStyle, borderRadius: (s.itemStyle && s.itemStyle.borderRadius) || (flat ? [0, 3, 3, 0] : [3, 3, 0, 0]) }; if (s.label && s.label.show) s.label = { ...s.label, color: INK, fontWeight: 600, fontSize: Math.max(12.5, s.label.fontSize || 0) }; });
    // pins become dots with the figure beside them
    S.forEach(s => { if (s.markPoint && s.markPoint.data && (!s.markPoint.symbol || s.markPoint.symbol === 'pin')) s.markPoint = { ...s.markPoint, symbol: 'circle', symbolSize: 9, itemStyle: { color: sec, borderColor: '#fff', borderWidth: 2 }, data: s.markPoint.data.map(d => ({ ...d, itemStyle: undefined, label: { ...(d.label || {}), color: INK, fontSize: 13, fontWeight: 600, position: d.type === 'min' ? 'bottom' : 'top' } })), label: { color: INK, fontSize: 13, fontWeight: 600, position: 'top' } }; });
    for (const a of [...list(o.xAxis), ...list(o.yAxis)]) a.axisLabel = { ...a.axisLabel, fontSize: Math.max(a.type === 'category' && list(o.yAxis).includes(a) ? 13 : 12.5, (a.axisLabel && a.axisLabel.fontSize) || 0), color: a.type === 'category' && list(o.yAxis).includes(a) ? INK : SOFT };
  }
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
    bold(o, el); o.animation = false; paint(o);
    const sec = css('--sec'), f = list(o.series)[0];
    if (sec && f && (!f.type || f.type === 'line' || f.type === 'bar')) { for (const k of ['lineStyle', 'itemStyle']) if (f[k] && /^#15171A$/i.test(f[k].color || '')) f[k] = { ...f[k], color: sec }; }
    return o;
  }
  // Horizontal bars, drawn like the site's social cards: name, thick bar, big number. rows: { n, v, t: label, c: colour, u: link }
  const PALE = '#C6CDD2', grey = c => !c || /^#(a9b1ba|9aa0a8|c9cfc3)$/i.test(c);
  function bars(el, rows) {
    let box = el.nextElementSibling; if (!box || !box.classList.contains('hb')) { box = document.createElement('div'); box.className = 'hb'; el.after(box); el.style.display = 'none'; }
    const lo = Math.min(0, ...rows.map(r => r.v)), hi = Math.max(0, ...rows.map(r => r.v)), span = hi - lo || 1, two = lo < 0 && hi > 0, z = -lo / span * 100;
    box.classList.toggle('two', two); box.innerHTML = rows.map(r => { const w = Math.abs(r.v) / span * 100, neg = r.v < 0, me = !grey(r.c), e = String(r.n).replace(/</g, '&lt;');
      return `<div class="hb-r${me && rows.some(x => grey(x.c)) ? ' me' : ''}"><span class="hb-n">${r.u ? `<a href="${r.u}">${e}</a>` : e}</span><span class="hb-t"><i style="left:${(neg ? z - w : z).toFixed(2)}%;width:${Math.max(w, .3).toFixed(2)}%;background:${grey(r.c) ? PALE : r.c};border-radius:${neg ? '4px 0 0 4px' : '0 4px 4px 0'}"></i>${two ? `<u style="left:${z}%"></u>` : ''}</span><b>${r.t}</b></div>`; }).join('');
    index().then(m => box.querySelectorAll('.hb-n').forEach(s => { if (s.firstElementChild) return; const u = m[s.textContent.replace(/^\d+\. /, '').toLowerCase()]; if (u) { const a = document.createElement('a'); a.href = u; a.textContent = s.textContent; s.replaceChildren(a); } })).catch(() => {});
    return box;
  }
  const plainBars = o => { const y = list(o.yAxis)[0], s = list(o.series); return s.length === 1 && s[0].type === 'bar' && y && y.type === 'category' && Array.isArray(y.data) && Array.isArray(s[0].data) && s[0].label && s[0].label.show; };
  function asBars(o, el) { const y = list(o.yAxis)[0], s = list(o.series)[0], f = s.label.formatter, m = MAP;
    const rows = s.data.map((d, i) => { const v = d && typeof d === 'object' ? d.value : d, n = y.data[i], t = typeof f === 'function' ? f({ value: v, name: n, dataIndex: i, data: d, seriesName: s.name }) : typeof f === 'string' ? f.replace('{c}', v) : String(v); const c = (d && d.itemStyle && d.itemStyle.color) || (s.itemStyle && s.itemStyle.color); return { n, v: +v, t: String(t).replace(/\{[a-z]\|([^}]*)\}/g, '$1').replace(/^-/, '−'), c: typeof c === 'string' ? m[c.toLowerCase()] || c : null }; });
    if (!y.inverse) rows.reverse(); bars(el, rows); }
  // the key sits above the chart as text, where it can wrap; tap a name to hide or show it
  function keyFor(o, el, c) {
    const L = list(o.legend).find(l => l && l.show !== false); if (!L || el.closest('.wb,.term') || !list(o.series).some(s => s.name)) return;
    let k = el.previousElementSibling; if (!k || !k.classList.contains('ck')) { k = document.createElement('div'); k.className = 'ip-key ck'; el.before(k); k.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', on); c.dispatchAction({ type: on ? 'legendSelect' : 'legendUnSelect', name: b.dataset.n }); }); }
    const names = L.data ? L.data.map(d => d.name || d) : [...new Set(list(o.series).map(s => s.name).filter(Boolean))], pal = o.color || (c.getModel() ? c.getModel().get('color') : 0) || [], lab = typeof L.formatter === 'function' ? L.formatter : n => n;
    k.innerHTML = names.map(n => { const i = list(o.series).findIndex(s => s.name === n), s = list(o.series)[i] || {}, cat = s.categories, col = (s.lineStyle && typeof s.lineStyle.color === 'string' && s.lineStyle.color) || (s.itemStyle && typeof s.itemStyle.color === 'string' && s.itemStyle.color) || pal[Math.max(i, 0) % (pal.length || 1)] || INK; return `<button type="button" aria-pressed="true" data-n="${n}"><i style="background:${col}"></i>${lab(n)}</button>`; }).join('');
    o.legend = { ...L, show: false }; if (o.grid && !Array.isArray(o.grid)) o.grid = { ...o.grid, top: Math.min(+o.grid.top || 14, 18) }; list(o.yAxis).forEach(a => { delete a.name; });
  }
  // Save image: the chart as a 1080 by 1350 card in the site's style, ready to post
  const draw = async function ({ box, option, key = [] }) {
    const sec = css('--sec') || INK, el = document.createElement('div'), W = 1080, H = 1350; el.style.cssText = 'position:fixed;left:-9999px;top:0;width:468px;height:380px'; document.body.append(el);
    const t = (box.querySelector('.fig-t,h2,h3') || {}).textContent || document.title, sub = (box.querySelector('.fig-s') || {}).textContent || '', c = echarts.init(el); c.setOption(option, true);
    const im = new Image(); im.src = c.getDataURL({ pixelRatio: 3, backgroundColor: '#fff' }); await im.decode(); c.dispose(); el.remove(); await document.fonts.ready;
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.fillStyle = '#F6B801'; g.fillRect(0, 0, W, 30);
    const wrap = (text, font, y, lh, max, color) => { g.font = font; g.fillStyle = color; let line = ''; const out = []; text.split(' ').forEach(w => { if (g.measureText(line + w).width > max && line) { out.push(line.trim()); line = ''; } line += w + ' '; }); out.push(line.trim()); out.forEach((l, i) => g.fillText(l, 72, y + i * lh)); return y + out.length * lh; };
    let y = wrap(t.trim(), `500 ${t.length > 80 ? 52 : 62}px Newsreader, Georgia, serif`, 132, t.length > 80 ? 60 : 70, 936, INK); y = wrap(sub.trim(), '400 29px "IBM Plex Sans", sans-serif', y - 2, 40, 936, SOFT) + 6;
    if (key.length > 1) { g.font = '500 26px "IBM Plex Sans", sans-serif'; let x = 72; key.forEach(([col, n]) => { const w = g.measureText(n).width + 74; if (x + w > 1008) { x = 72; y += 40; } g.fillStyle = col; g.fillRect(x, y - 11, 30, 7); g.fillStyle = INK; g.fillText(n, x + 42, y); x += w; }); y += 34; }
    const hh = Math.min(1215 - y, 936 * im.height / im.width), ww = Math.min(936, hh * im.width / im.height); g.drawImage(im, 72, y + (1215 - y - hh) / 2, ww, hh);
    g.fillStyle = INK; g.fillRect(72, 1240, 936, 2); g.font = '500 34px Newsreader, Georgia, serif'; g.textAlign = 'right'; g.fillText('The Kakistocrat', 1008, 1288); g.textAlign = 'left'; g.fillStyle = SOFT; g.font = '400 22px "IBM Plex Sans", sans-serif';
    const src = 'Source: ' + (box.dataset.src || 'see kakistocrat.pages.dev'); g.fillText(src.length > 58 ? src.slice(0, 57) + '…' : src, 72, 1286);
    return cv; };
  const fileName = box => 'kakistocrat-' + (box.id || 'chart') + '.png', probe = () => { try { return !!(navigator.canShare && navigator.canShare({ files: [new File([''], 'a.png', { type: 'image/png' })] }) && matchMedia('(pointer:coarse)').matches); } catch (e) { return false; } };
  window.KK = { bars, canShare: probe,
    async card(x) { const cv = await draw(x), a = document.createElement('a'); a.download = fileName(x.box); a.href = cv.toDataURL('image/png'); a.click(); return cv; },
    // a phone opens its own share sheet with the picture; a computer opens WhatsApp with the headline and the link
    async share(x) { const t = (x.box.querySelector('.fig-t,h2,h3') || {}).textContent.trim(), u = location.origin + location.pathname + (x.box.id ? '#' + x.box.id : ''), text = t + '\n' + u;
      if (probe()) { try { const cv = await draw(x), b = await new Promise(r => cv.toBlob(r, 'image/png')); await navigator.share({ files: [new File([b], fileName(x.box), { type: 'image/png' })], title: t, text }); return; } catch (e) { if (e && e.name === 'AbortError') return; } }
      window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener'); } };
  let names; const index = () => names || (names = fetch('/api/search.json').then(r => r.json()).then(s => { const m = {}; s.forEach(x => { if (/^(co|st|c|s)$/.test(x[0])) { m[x[1].toLowerCase()] = x[2]; if (x[0] === 'co') m[x[1].replace(/ \([^)]*\)$/, '').toLowerCase()] = x[2]; } }); return m; }));
  function wrap(e) {
    const init = e.init, sec = css('--sec') || INK;
    e.registerTheme('kk', { color: [sec, INK, '#BE2C78', '#2556D6', '#C2410C', '#6E4FBB', '#0F7953', '#0E7490'].filter((c, i, a) => a.findIndex(x => x.toLowerCase() === c.toLowerCase()) === i), textStyle: { fontFamily: 'IBM Plex Sans, system-ui, sans-serif' }, categoryAxis: { axisLabel: { color: SOFT } }, valueAxis: { axisLabel: { color: SOFT } }, timeAxis: { axisLabel: { color: SOFT } } });
    e.init = function (el, th, op) {
      const c = init.call(this, el, th || 'kk', op); if (!el || !el.closest) return c;
      if (!el.closest('.term')) { const set = c.setOption; c.setOption = function (o, ...r) { try { if (o && !el.closest('.ig') && plainBars(o)) { asBars(o, el); return; } if (o) { tidy(o, el); if (!list(o.series).some(s => s.type === 'graph')) keyFor(o, el, c); const y = list(o.yAxis)[0]; if (y && y.type === 'category' && Array.isArray(y.data)) { const h = y.data.length * 25 + 60; if (h > el.clientHeight) { el.style.maxHeight = 'none'; el.style.height = h + 'px'; c.resize(); } y.axisLabel = { ...y.axisLabel, interval: 0 }; } } } catch (x) { console.warn('chart kit', x); } return set.call(this, o, ...r); }; }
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
