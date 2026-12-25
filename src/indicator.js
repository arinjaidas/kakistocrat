/* Indicator panels. Each chart has a key that names every series with its latest value; click a name to hide or show it.
   Solid lines are published figures, dashed lines are IMF projections. */
(function () {
  const SEC = getComputedStyle(document.body).getPropertyValue('--sec').trim() || '#17202C';
  const C = [SEC, '#17202C', '#A32C6B', '#17708B', '#935E05', '#6552A0', '#55720F', '#7B4B2A'].filter((c, i, a) => a.findIndex(x => x.toLowerCase() === c.toLowerCase()) === i);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const ts = d => Date.parse((d.length === 4 ? d + '-12-31' : d.length === 7 ? d + '-15' : d) + 'T00:00:00Z');
  const when = d => { const [y, m, x] = d.split('-'); return x ? `${+x} ${MON[m - 1]} ${y}` : m ? `${MON[m - 1]} ${y}` : y; };
  const QTR = { '03': 'Jan–Mar', '06': 'Apr–Jun', '09': 'Jul–Sep', 12: 'Oct–Dec' };
  const cache = {}, load = id => cache[id] || (cache[id] = fetch('/api/series/' + id + '.json').then(r => r.json()));
  const num = v => v == null ? '–' : Math.abs(v) >= 1000 ? v.toLocaleString('en-IN', { maximumFractionDigits: 0 }) : v.toLocaleString('en-IN', { maximumFractionDigits: 2 });
  const unit = (v, u = '') => v == null ? '–' : /US\$ bn/.test(u) ? '$' + num(v) + 'bn' : /₹ crore/.test(u) ? '₹' + num(v) + ' cr' : /%/.test(u) ? num(v) + '%' : num(v);
  function draw(el) {
    const cfg = JSON.parse(el.dataset.cfg), box = el.closest('.ip-panel') || el.parentElement;
    Promise.all(cfg.ids.map(load)).then(S => {
      const chart = echarts.init(el), off = new Set(); let range = cfg.range || 'All';
      const rows = S.map((s, k) => { const sc = (cfg.scales || {})[s.id] || 1, act = [], proj = []; let last = null;
        s.d.forEach((d, i) => { if (s.v[i] == null) return; const p = [ts(d), s.v[i] / sc]; if (s.projectionFrom && d.slice(0, 4) >= s.projectionFrom) proj.push(p); else { act.push(p); last = [s.freq === 'annual' ? d.slice(0, 4) : d, p[1], s.freq]; } });
        if (proj.length && act.length) proj.unshift(act.at(-1));
        return { id: s.id, name: cfg.names[s.id] || s.name, u: (cfg.units || {})[s.id] || s.unit || '', act, proj, last, color: C[k % C.length], step: s.id === 'india-repo' }; });
      const tMax = Math.max(...rows.flatMap(r => [r.act.at(-1)?.[0] || 0, r.proj.at(-1)?.[0] || 0])), tAct = Math.max(...rows.map(r => r.act.at(-1)?.[0] || 0)), tMin = Math.min(...rows.map(r => r.act[0]?.[0] || Infinity));
      const key = document.createElement('div'); key.className = 'ip-key'; el.before(key);
      const paintKey = () => { key.innerHTML = rows.map((r, k) => `<button type="button" data-k="${k}" aria-pressed="${!off.has(k)}"${rows.length < 2 ? ' disabled' : ''}><i style="background:${r.color}"></i><span>${r.name}</span> <b>${unit(r.last?.[1], r.u)}</b> <em>${r.last ? r.last[2] === 'quarterly' ? QTR[r.last[0].slice(5, 7)] + ' ' + r.last[0].slice(0, 4) : when(r.last[0]) : ''}</em></button>`).join(''); };
      const gaps = a => { if (a.length < 12) return a; const g = a.slice(1).map((p, i) => p[0] - a[i][0]).sort((x, y) => x - y), med = g[g.length >> 1], out = []; a.forEach((p, i) => { if (i && p[0] - a[i - 1][0] > 4 * med) out.push([(p[0] + a[i - 1][0]) / 2, null]); out.push(p); }); return out; };
      const paint = () => {
        const yrs = { '1Y': 1, '3Y': 3, '5Y': 5, '10Y': 10 }[range], from = yrs ? tAct - yrs * 365.25 * 864e5 : tMin, series = []; let first = true;
        rows.forEach((r, k) => { if (off.has(k)) return; const bar = cfg.bar && k === 0, a = gaps(r.act.filter(p => p[0] >= from)), p = r.proj.filter(p => p[0] >= from);
          const s = { name: r.name, type: bar ? 'bar' : 'line', data: a, showSymbol: a.length < 9, symbolSize: 5, step: r.step ? 'end' : false, color: r.color, itemStyle: { color: r.color }, lineStyle: { width: k ? 1.7 : 2.4, color: r.color }, barMaxWidth: 16, z: rows.length - k + 2 };
          if (first) { const ml = [], lo = Math.min(...a.map(x => x[1] ?? Infinity), ...p.map(x => x[1]));
            if (cfg.line != null && !(cfg.line === 0 && lo > 0)) ml.push({ yAxis: cfg.line, lineStyle: { color: '#17202C', type: 'solid', width: 1, opacity: .55 }, label: { show: !!cfg.lineLabel, formatter: cfg.lineLabel || '', position: 'insideStartTop', color: '#17202C', fontSize: 12 } });
            (cfg.breaks || []).forEach(b => { if (ts(b.at) > from) ml.push({ xAxis: ts(b.at), lineStyle: { color: '#8A93A0', type: 'dotted' }, label: { formatter: b.label, position: 'insideEndTop', color: '#5A6370', fontSize: 12 } }); });
            if (ml.length) s.markLine = { silent: true, symbol: 'none', data: ml };
            if (cfg.band) s.markArea = { silent: true, itemStyle: { color: 'rgba(23,32,44,.055)' }, data: [[{ yAxis: cfg.band[0] }, { yAxis: cfg.band[1] }]] }; first = false; }
          series.push(s);
          if (p.length > 1) series.push({ ...s, markLine: undefined, markArea: undefined, name: r.name + ', IMF projection', data: bar ? p.slice(1) : p, showSymbol: false, lineStyle: { width: 1.7, type: 'dashed', color: r.color }, itemStyle: bar ? { color: 'transparent', borderColor: r.color, borderWidth: 1.2 } : { color: r.color } }); });
        chart.setOption({ grid: { left: 4, right: 14, top: 12, bottom: 4, containLabel: true }, tooltip: { trigger: 'axis', formatter: ps => { const d = new Date(ps[0].value[0]), daily = rows.some(r => r.last && r.last[0].length === 10); const seen = new Set(); return `<b>${daily ? d.getUTCDate() + ' ' : ''}${rows.every(r => r.last && (r.last[0].length === 4 || /-12-31$/.test(r.last[0]))) ? '' : (rows.every(r => r.last && r.last[2] === 'quarterly') ? QTR[String(d.getUTCMonth() + 1).padStart(2, '0')] : MON[d.getUTCMonth()]) + ' '}${d.getUTCFullYear()}</b>` + ps.filter(p => p.value[1] != null && !seen.has(p.color + p.value[0]) && seen.add(p.color + p.value[0])).map(p => `<br>${p.marker}${p.seriesName} <b>${unit(p.value[1], (rows.find(r => p.seriesName.startsWith(r.name)) || {}).u)}</b>`).join(''); } },
          xAxis: { type: 'time', min: Math.max(from, tMin), max: tMax, axisLabel: { hideOverlap: true, formatter: { year: '{yyyy}', month: '{MMM} {yy}', day: '{d} {MMM}' } }, splitNumber: Math.max(3, Math.floor(el.clientWidth / 130)) }, yAxis: { type: 'value', scale: !cfg.bar }, series }, true); };
      key.addEventListener('click', e => { const b = e.target.closest('button'); if (!b || rows.length < 2) return; const k = +b.dataset.k; off.has(k) ? off.delete(k) : off.size < rows.length - 1 && off.add(k); paintKey(); paint(); });
      box.querySelectorAll('.ip-range button').forEach(b => b.addEventListener('click', () => { box.querySelectorAll('.ip-range button').forEach(x => x.setAttribute('aria-pressed', x === b)); range = b.dataset.r; paint(); }));
      const csv = box.querySelector('.ip-csv'); if (csv) csv.addEventListener('click', () => { const dates = [...new Set(S.flatMap(s => s.d))].sort(), maps = S.map(s => new Map(s.d.map((d, i) => [d, s.v[i] == null ? null : s.v[i] / ((cfg.scales || {})[s.id] || 1)])));
        const t = ['date,' + rows.map(r => '"' + r.name.replace(/"/g, "'") + ' (' + r.u + ')"').join(','), ...dates.map(d => d + ',' + maps.map(m => m.get(d) ?? '').join(','))].join('\n'), a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/csv' })); a.download = (box.id || 'data') + '.csv'; a.click(); });
      paintKey(); paint(); addEventListener('resize', () => { chart.resize(); });
    });
  }
  const go = () => document.querySelectorAll('.ip-chart').forEach(el => { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.disconnect(); draw(el); } }), { rootMargin: '400px' }); io.observe(el); });
  if (window.echarts) go(); else addEventListener('load', go);
})();
