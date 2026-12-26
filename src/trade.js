/* India's trade page charts. Data: window.__TR */
(function () {
  const T = window.__TR; if (!T) return;
  const FONT = '"IBM Plex Sans", system-ui, sans-serif', MONO = '"IBM Plex Sans", system-ui, sans-serif', INK = '#17202C', MUTE = '#555A61', RULE = '#D9DED3', G = '#5F7F14', R = '#B5367A';
  const PAL = ['#1C7C99', '#B5367A', '#5F7F14', '#B87708', '#6D5BA8', '#5E6B4E', '#1C7C99', '#8A2457', '#57534E', '#B87708', '#6D5BA8', '#5F7F14'];
  const axis = (x = {}) => ({ axisLine: { lineStyle: { color: RULE } }, axisTick: { show: false }, axisLabel: { color: MUTE, fontFamily: MONO, fontSize: 11 }, splitLine: { lineStyle: { color: '#E6EAE2' } }, ...x });
  const tip = { trigger: 'axis', backgroundColor: '#fff', borderColor: INK, borderWidth: 1, textStyle: { color: INK, fontFamily: FONT, fontSize: 12 }, valueFormatter: v => v == null ? '—' : '$' + v.toFixed(1) + 'bn' };
  const b = v => v == null ? null : +(v / 1e9).toFixed(2);
  const go = () => { if (!window.echarts) return setTimeout(go, 60);
    const mk = id => { const c = echarts.init(document.getElementById(id)); addEventListener('resize', () => c.resize()); return c; };
    mk('tr-world').setOption({ textStyle: { fontFamily: FONT }, grid: { left: 52, right: 20, top: 34, bottom: 30 }, tooltip: tip, legend: { top: 0, textStyle: { color: MUTE } },
      xAxis: axis({ type: 'category', data: T.years }), yAxis: axis({ type: 'value', axisLabel: { color: MUTE, fontFamily: MONO, fontSize: 11, formatter: '${value}bn' } }),
      series: [{ name: 'Exports', type: 'bar', data: T.years.map(y => b(T.world.X[y])), itemStyle: { color: G } }, { name: 'Imports', type: 'bar', data: T.years.map(y => b(T.world.M[y])), itemStyle: { color: R } },
        { name: 'Deficit', type: 'line', data: T.years.map(y => b((T.world.M[y] || 0) - (T.world.X[y] || 0))), lineStyle: { color: INK, width: 2 }, itemStyle: { color: INK } }] });
    const group = (id, rows) => KK.bars(document.getElementById(id), rows.slice(0, 12).map((r, i) => ({ n: r.n, v: r.v / 1e9, t: '$' + (r.v / 1e9).toFixed(1) + 'bn', c: i ? null : 'var(--sec)' })));
    group('tr-cx', T.chapters.X || []); group('tr-cm', T.chapters.M || []);
    const lines = (id, fl) => { const c = mk(id); c.setOption({ textStyle: { fontFamily: FONT }, grid: { left: 52, right: 110, top: 10, bottom: 30 }, tooltip: { ...tip, order: 'valueDesc' },
      xAxis: axis({ type: 'category', data: T.years, boundaryGap: false }), yAxis: axis({ type: 'value', axisLabel: { color: MUTE, fontFamily: MONO, fontSize: 11, formatter: '${value}bn' } }),
      series: T.top.slice(0, 8).map((p, i) => ({ name: p.name, type: 'line', showSymbol: false, data: T.years.map(y => b(p[fl][y])), lineStyle: { color: PAL[i], width: 2 }, itemStyle: { color: PAL[i] }, endLabel: { show: true, formatter: '{a}', color: PAL[i], fontSize: 11 } })) });
      c.on('click', p => { const t = T.top.find(x => x.name === p.seriesName); if (t?.slug) location.href = `/country/${t.slug}/`; }); };
    lines('tr-px', 'X'); lines('tr-pm', 'M');
    const bal = [...T.balance].sort((a, b) => a.b - b.b), cb = mk('tr-bal');
    cb.setOption({ textStyle: { fontFamily: FONT }, grid: { left: 150, right: 60, top: 10, bottom: 30 }, tooltip: { trigger: 'item', formatter: p => `${p.name}: ${p.value >= 0 ? 'surplus' : 'deficit'} of $${Math.abs(p.value).toFixed(1)}bn` },
      xAxis: axis({ type: 'value', axisLabel: { color: MUTE, fontFamily: MONO, fontSize: 11, formatter: '${value}bn' } }), yAxis: axis({ type: 'category', data: bal.map(x => x.name), axisLabel: { color: INK, fontSize: 11 } }),
      series: [{ type: 'bar', barWidth: '64%', data: bal.map(x => ({ value: b(x.b), itemStyle: { color: x.b >= 0 ? G : R } })), label: { show: true, position: 'right', fontFamily: MONO, fontSize: 10, color: MUTE, formatter: p => (p.value >= 0 ? '+' : '') + p.value.toFixed(1) } }] });
    cb.on('click', p => { const t = bal[p.dataIndex]; if (t?.slug) location.href = `/country/${t.slug}/`; });
  };
  go();
})();
