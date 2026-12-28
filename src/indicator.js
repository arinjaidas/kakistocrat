/* Chart panels. The headline above says what happened; the chart shows it: one bold line in the section's colour,
   the rest quieter, the latest value printed at the end of each. Solid is published data, dashed is an IMF projection. */
(function () {
  const SEC = getComputedStyle(document.body).getPropertyValue('--sec').trim() || '#15171A', INK = '#15171A', SOFT = '#5A6370';
  const C = [SEC, '#15171A', '#BE2C78', '#2556D6', '#D9780A', '#6E4FBB', '#0F7953', '#0E7490'].filter((c, i, a) => a.findIndex(x => x.toLowerCase() === c.toLowerCase()) === i);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  // a year is drawn at its middle and a quarter at its middle month, so the axis label below a point is the right one
  const ts = (d, f) => f === 'quarterly' ? Date.UTC(+d.slice(0, 4), +d.slice(5, 7) - 2, 15) : Date.parse((f === 'annual' || d.length === 4 ? d.slice(0, 4) + '-07-01' : d.length === 7 ? d + '-15' : d) + 'T00:00:00Z');
  const when = d => { const [y, m, x] = d.split('-'); return x ? `${+x} ${MON[m - 1]} ${y}` : m ? `${MON[m - 1]} ${y}` : y; };
  const QTR = { '03': 'Jan–Mar', '06': 'Apr–Jun', '09': 'Jul–Sep', 12: 'Oct–Dec' };
  const cache = {}, load = id => cache[id] || (cache[id] = fetch('/api/series/' + id + '.json').then(r => r.json()));
  const num = v => v == null ? '–' : (v < 0 ? '−' : '') + Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits: Math.abs(v) >= 1000 ? 0 : Math.abs(v) >= 100 ? 1 : 2 });
  const unit = (v, u = '') => v == null ? '–' : /US\$ bn/.test(u) ? (v < 0 ? '−$' : '$') + num(Math.abs(v)) + 'bn' : /₹ crore/.test(u) ? (v < 0 ? '−₹' : '₹') + num(Math.abs(v)) + ' cr' : /%/.test(u) ? num(v) + '%' : num(v);
  const brief = (v, u = '') => /₹ crore/.test(u) && Math.abs(v) >= 1e5 ? (v < 0 ? '−' : '') + (Math.abs(v) / 1e5).toFixed(1) + ' lakh cr' : /%/.test(u) ? (v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%' : unit(v, u);
  const axisNum = (v, u = '') => /₹ crore/.test(u) && Math.abs(v) >= 1e5 ? (v < 0 ? '−' : '') + Math.abs(v) / 1e5 + ' lakh' : num(v) + (/%/.test(u) ? '%' : '');
  const tint = (c, k) => { const n = parseInt(c.slice(1), 16), m = x => Math.round(255 - (255 - x) * k); return `rgb(${m(n >> 16)},${m(n >> 8 & 255)},${m(n & 255)})`; };
  function draw(el) {
    const cfg = JSON.parse(el.dataset.cfg), box = el.closest('.ip-panel') || el.parentElement;
    Promise.all(cfg.ids.map(load)).then(S => {
      const chart = echarts.init(el), off = new Set(); let range = cfg.range || 'All';
      const rows = S.map((s, k) => { const sc = (cfg.scales || {})[s.id] || 1, act = [], proj = []; let last = null;
        s.d.forEach((d, i) => { if (s.v[i] == null) return; const p = [ts(d, s.freq), s.v[i] / sc]; if (s.projectionFrom && d.slice(0, 4) >= s.projectionFrom) proj.push(p); else { act.push(p); last = [s.freq === 'annual' ? d.slice(0, 4) : d, p[1], s.freq]; } });
        if (proj.length && act.length) proj.unshift(act.at(-1));
        return { id: s.id, name: cfg.names[s.id] || s.name, u: (cfg.units || {})[s.id] || s.unit || '', act, proj, last, color: C[k % C.length], step: /^(india-repo|rbi-crr)$/.test(s.id) }; });
      const tMax = Math.max(...rows.flatMap(r => [r.act.at(-1)?.[0] || 0, r.proj.at(-1)?.[0] || 0])), tAct = Math.max(...rows.map(r => r.act.at(-1)?.[0] || 0)), tMin = Math.min(...rows.map(r => r.act[0]?.[0] || Infinity));
      const key = document.createElement('div'); key.className = 'ip-key'; el.before(key);
      const at = r => r.last ? r.last[2] === 'quarterly' ? QTR[r.last[0].slice(5, 7)] + ' ' + r.last[0].slice(0, 4) : when(r.last[2] === 'monthly' ? r.last[0].slice(0, 7) : r.last[0]) : '';
      const paintKey = () => { key.innerHTML = rows.map((r, k) => `<button type="button" data-k="${k}" aria-pressed="${!off.has(k)}"${rows.length < 2 ? ' disabled' : ''}><i style="background:${r.color}"></i>${r.name} <b>${unit(r.last?.[1], r.u)}</b> <em>${at(r)}</em></button>`).join(''); };
      const gaps = a => { if (a.length < 12) return a; const g = a.slice(1).map((p, i) => p[0] - a[i][0]).sort((x, y) => x - y), med = g[g.length >> 1], out = []; a.forEach((p, i) => { if (i && p[0] - a[i - 1][0] > 4 * med) out.push([(p[0] + a[i - 1][0]) / 2, null]); out.push(p); }); return out; };
      // the same picture for the page and for the saved image; w is the width it is drawn at
      const option = w => {
        const yrs = { '1Y': 1, '3Y': 3, '5Y': 5, '10Y': 10 }[range], from = yrs ? tAct - yrs * 365.25 * 864e5 : tMin, series = [], u0 = rows.find((r, k) => !off.has(k)).u; let first = true, wide = 0;
        const ends = rows.length - off.size <= 4;
        rows.forEach((r, k) => { if (off.has(k)) return; const bar = cfg.bar && k === 0, a = gaps(r.act.filter(p => p[0] >= from)), p = r.proj.filter(p => p[0] >= from), tip = a.length && a.at(-1)[1] != null ? brief(a.at(-1)[1], r.u) : '';
          if (ends && !bar) wide = Math.max(wide, tip.length);
          const s = { name: r.name, type: bar ? 'bar' : 'line', data: bar ? a.map((q, i) => ({ value: q, itemStyle: { color: i === a.length - 1 ? r.color : tint(r.color, .42), borderRadius: q[1] >= 0 ? [3, 3, 0, 0] : [0, 0, 3, 3] }, label: i === a.length - 1 ? { show: true, position: q[1] >= 0 ? 'top' : 'bottom', align: 'right', offset: [r.proj.length > 1 ? 14 : 12, 0], formatter: tip, color: INK, fontSize: 16, fontWeight: 600 } : undefined })) : a,
            showSymbol: false, symbol: 'circle', step: r.step ? 'end' : false, color: r.color, itemStyle: { color: r.color }, lineStyle: { width: k ? 2.2 : 3.6, color: r.color, cap: 'round', join: 'round' }, barMaxWidth: 34, barCategoryGap: '22%', z: rows.length - k + 2 };
          if (!bar && a.length) { s.markPoint = { silent: true, symbol: 'circle', symbolSize: k ? 8 : 11, itemStyle: { color: r.color, borderColor: '#fff', borderWidth: 2 }, label: { show: false }, data: [{ coord: a.at(-1) }] };
            if (ends && !p.length) { s.endLabel = { show: true, formatter: tip, color: INK, fontSize: k ? 14 : 17, fontWeight: 600, distance: 9 }; s.labelLayout = { moveOverlap: 'shiftY' }; } }
          if (first) { const ml = [], lo = Math.min(...a.map(x => x[1] ?? Infinity), ...p.map(x => x[1]));
            if (cfg.line != null && !(cfg.line === 0 && lo > 0)) ml.push({ yAxis: cfg.line, lineStyle: { color: INK, type: 'solid', width: 1.2, opacity: .6 }, label: { show: !!cfg.lineLabel, formatter: cfg.lineLabel || '', position: 'insideStartTop', color: INK, fontSize: 13 } });
            (cfg.breaks || []).forEach(b => { if (ts(b.at) > from) ml.push({ xAxis: ts(b.at), lineStyle: { color: '#8A93A0', type: 'dotted' }, label: { formatter: b.label, position: 'insideEndTop', color: SOFT, fontSize: 12.5 } }); });
            if (ml.length) s.markLine = { silent: true, symbol: 'none', data: ml };
            if (cfg.band) s.markArea = { silent: true, itemStyle: { color: 'rgba(23,32,44,.06)' }, data: [[{ yAxis: cfg.band[0] }, { yAxis: cfg.band[1] }]] }; first = false; }
          series.push(s);
          if (p.length > 1) series.push({ ...s, markLine: undefined, markArea: undefined, markPoint: undefined, endLabel: undefined, name: r.name + ', IMF projection', data: bar ? p.slice(1) : p, lineStyle: { width: 2.2, type: [4, 5], color: r.color }, itemStyle: bar ? { color: '#fff', borderColor: r.color, borderWidth: 1.6, borderRadius: 3 } : { color: r.color } }); });
        const span = tMax - Math.max(from, tMin), years = span > 5 * 3.156e10, hasProj = rows.some((r, k) => !off.has(k) && r.proj.length > 1);
        return { animation: false, textStyle: { fontFamily: 'IBM Plex Sans, system-ui, sans-serif' }, grid: { left: 2, right: ends && wide && !hasProj ? wide * (w < 520 ? 9.4 : 9.8) + 20 : 18, top: cfg.bar ? 26 : 14, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', formatter: ps => { const d = new Date(ps[0].value[0]), daily = rows.some(r => r.last && r.last[0].length === 10); const seen = new Set(); return `<b>${daily ? d.getUTCDate() + ' ' : ''}${rows.every(r => r.last && r.last[2] === 'annual') ? '' : (rows.every(r => r.last && r.last[2] === 'quarterly') ? Object.values({ a: 'Jan–Mar', b: 'Apr–Jun', c: 'Jul–Sep', d: 'Oct–Dec' })[Math.floor(d.getUTCMonth() / 3)] : MON[d.getUTCMonth()]) + ' '}${d.getUTCFullYear()}</b>` + ps.filter(p => p.value[1] != null && !seen.has(p.seriesName.replace(', IMF projection', '') + p.value[0]) && seen.add(p.seriesName.replace(', IMF projection', '') + p.value[0])).map(p => `<br>${p.seriesName} <b>${unit(p.value[1], (rows.find(r => p.seriesName.startsWith(r.name)) || {}).u)}</b>`).join(''); } },
          xAxis: { type: 'time', min: Math.max(from, tMin), max: tMax, boundaryGap: cfg.bar ? ['1%', '1%'] : false, minInterval: years ? 365 * 864e5 : 0, axisLabel: { hideOverlap: true, color: SOFT, fontSize: 13, formatter: years ? v => { const d = new Date(+v + 864e5); return d.getUTCMonth() ? '' : String(d.getUTCFullYear()); } : { year: '{yyyy}', month: '{MMM} {yy}', day: '{d} {MMM}' } }, splitNumber: Math.max(2, Math.floor(w / 150)) },
          yAxis: { type: 'value', scale: !cfg.bar, splitNumber: 4, axisLabel: { color: SOFT, fontSize: 13, formatter: v => axisNum(v, u0) }, splitLine: { lineStyle: { color: '#E6EAED' } } }, series }; };
      const paint = () => chart.setOption(option(el.clientWidth), true);
      key.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || rows.length < 2) return; const k = +b.dataset.k; off.has(k) ? off.delete(k) : off.size < rows.length - 1 && off.add(k); paintKey(); paint(); });
      box.querySelectorAll('.ip-range button').forEach(b => b.addEventListener('click', () => { box.querySelectorAll('.ip-range button').forEach(x => x.setAttribute('aria-pressed', x === b)); range = b.dataset.r; paint(); }));
      const csv = box.querySelector('.ip-csv'); if (csv) csv.addEventListener('click', () => { const dates = [...new Set(S.flatMap(s => s.d))].sort(), maps = S.map(s => new Map(s.d.map((d, i) => [d, s.v[i] == null ? null : s.v[i] / ((cfg.scales || {})[s.id] || 1)])));
        const t = ['date,' + rows.map(r => '"' + r.name.replace(/"/g, "'") + ' (' + r.u + ')"').join(','), ...dates.map(d => d + ',' + maps.map(m => m.get(d) ?? '').join(','))].join('\n'), a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/csv' })); a.download = (box.id || 'data') + '.csv'; a.click(); });
      const look = () => ({ box, option: option(468), key: rows.filter((r, k) => !off.has(k)).map(r => [r.color, r.name]) }), sh = box.querySelector('.ip-share'); if (sh) { if (!KK.canShare()) sh.textContent = 'Share on WhatsApp'; sh.addEventListener('click', () => KK.share(look())); }
      const em = box.querySelector('.ip-emb'); if (em) em.addEventListener('click', () => { let d = box.querySelector('.emb-box'); if (d) { d.remove(); em.setAttribute('aria-expanded', 'false'); return; }
        const code = `<iframe src="https://kakistocrat.pages.dev/embed/fig${location.pathname}${box.id}/" width="100%" height="560" style="border:0" title="${box.querySelector('.fig-t').textContent.replace(/"/g, '')}" loading="lazy"></iframe>`;
        d = document.createElement('div'); d.className = 'emb-box'; d.innerHTML = '<label>Copy this into your own page. The chart keeps itself up to date.<textarea readonly rows="4"></textarea></label><button type="button">Copy</button>'; const ta = d.querySelector('textarea'), cp = d.querySelector('button'); ta.value = code; ta.addEventListener('focus', () => ta.select());
        cp.addEventListener('click', () => { (navigator.clipboard ? navigator.clipboard.writeText(code) : Promise.reject()).then(() => { cp.textContent = 'Copied'; }).catch(() => { ta.focus(); ta.select(); }); }); box.append(d); em.setAttribute('aria-expanded', 'true'); });
      const img = box.querySelector('.ip-img'); if (img) img.addEventListener('click', () => KK.card({ box, option: option(468), key: rows.filter((r, k) => !off.has(k)).map(r => [r.color, r.name]) }));
      if (rows.length < 2) key.hidden = true; paintKey(); paint(); let w0 = el.clientWidth; addEventListener('resize', () => { chart.resize(); if (el.clientWidth !== w0) { w0 = el.clientWidth; paint(); } });
    });
  }
  const go = () => document.querySelectorAll('.ip-chart').forEach(el => { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.disconnect(); draw(el); } }), { rootMargin: '400px' }); io.observe(el); });
  if (window.echarts) go(); else addEventListener('load', go);
})();
