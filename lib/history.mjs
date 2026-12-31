// Look-up pages: one number, its whole record, in a plain table. Answers searches such as "RBI repo rate history".
// Every sentence and table is worked out from the data at each build, so nothing here is typed by hand.
import { esc, lineChart } from './charts.mjs';
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], M3 = MON.map(m => m.slice(0, 3));
const day = d => `${+d.slice(8, 10)} ${MON[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`, mon = d => `${MON[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
const neg = s => String(s).replace('-', '−'), f1 = v => neg(v.toFixed(1)), f2 = v => neg(v.toFixed(2)), sg = (v, n = 1) => `${v > 0 ? '+' : ''}${neg(v.toFixed(n))}`;
const pairs = s => s ? s.d.map((d, i) => [d.slice(0, 10), s.v[i]]).filter(p => p[1] != null) : [];
const mean = a => a.reduce((s, x) => s + x, 0) / a.length;
const table = (head, rows) => `<div class="tbl-wrap"><table class="xr-table pb-fit"><thead><tr>${head.map(h => `<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr><th scope="row">${esc(r[0])}</th>${r.slice(1).map(c => `<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const csv = (head, rows) => [head, ...rows].map(r => r.map(c => /[",\n]/.test(String(c ?? '')) ? `"${String(c).replace(/"/g, '""')}"` : c ?? '').join(',')).join('\n') + '\n';
const sec = (h, inner, id = '') => `<section class="xr-sec"${id ? ` id="${id}"` : ''}><h2 class="col-title">${esc(h)}</h2>${inner}</section>`;
// pts: [label under the axis, value, what a tap on the point says]
const chart = (pts, unit, dec, title) => lineChart({ labels: pts.map(p => p[0]), tips: pts.map(p => p[2] || p[0]), every: 1, series: [{ label: '', values: pts.map(p => p[1]), color: '#2556D6' }], unit, decimals: dec, title, h: 300 });

function repo(R, SD) {
  if (!R?.changes?.length) return null;
  let prev = R.start.rate; const rows = R.changes.map(([d, r]) => { const c = +(r - prev).toFixed(2); prev = r; return { d, r, c }; }), last = rows.at(-1), ups = rows.filter(x => x.c > 0).length, top = Math.max(R.start.rate, ...rows.map(x => x.r)), low = rows.reduce((a, b) => b.r < a.r ? b : a);
  const newest = [...rows].reverse();
  return { url: '/history/repo-rate/', name: 'RBI repo rate', title: 'RBI repo rate history since 2019', now: `${f2(last.r)}%`, when: `since ${day(last.d)}`,
    desc: `Every change in the RBI’s repo rate since 2019, with its date and size. The rate is ${f2(last.r)}% now, after a ${Math.abs(last.c).toFixed(2)}-point ${last.c > 0 ? 'rise' : 'cut'} on ${day(last.d)}.`,
    say: `The RBI’s repo rate is ${f2(last.r)}%. It was ${last.c > 0 ? 'raised' : 'cut'} by ${Math.abs(last.c).toFixed(2)} points on ${day(last.d)}.`,
    body: `The repo rate is what the RBI charges banks for short loans. When it changes, home loans and other loans linked to it follow. Since the start of 2019 the RBI has changed it ${rows.length} times: ${ups} rises and ${rows.length - ups} cuts. The lowest was ${f2(low.r)}%, from ${day(low.d)}. The highest was ${f2(top)}%.`,
    chart: chart(pairs(SD['india-repo']).map(([d, v]) => [d.slice(5, 7) === '01' ? d.slice(0, 4) : '', v, mon(d)]), '%', 1, 'RBI repo rate, month by month'), chartNote: 'The repo rate each month.',
    tables: [sec('Every change, newest first', table(['Date', 'Repo rate', 'Change, in points'], newest.map(x => [day(x.d), `${f2(x.r)}%`, sg(x.c, 2)])))],
    source: 'RBI monetary policy decisions.', csv: csv(['date', 'repo_rate_pct', 'change_points'], rows.map(x => [x.d, x.r, x.c])), more: [['/economy/rates/', 'Interest rates today'], ['/economy/banks/', 'Loan and deposit rates'], ['/economy/mpc/', 'How each member voted'], ['/economy/rbi-forecasts/', 'Do the RBI’s forecasts come true?']] };
}

function rupee(L, SD) {
  const pts = (L?.pts || []).filter(p => p[1]); if (pts.length < 500) return null;
  const Y = {}; for (const [d, v] of pts) (Y[d.slice(0, 4)] ||= []).push([d, v]);
  const ys = Object.keys(Y).sort(), rows = ys.map(y => ({ y, avg: mean(Y[y].map(p => p[1])), lo: Math.min(...Y[y].map(p => p[1])), hi: Math.max(...Y[y].map(p => p[1])), end: Y[y].at(-1) })), cur = rows.at(-1), old = rows.at(-11), last = pts.at(-1);
  const done = `${cur.y}-12-28` <= cur.end[0], lab = r => r === cur && !done ? `${r.y}, to ${+r.end[0].slice(8)} ${M3[+r.end[0].slice(5, 7) - 1]}` : r.y;
  const wide = { l: Math.min(...pts.map(p => p[1])) };
  return { url: '/history/rupee-dollar/', name: 'Rupee per US dollar', title: 'Dollar to rupee: average rate by year since 2005', now: `₹${f2(last[1])}`, when: `on ${day(last[0])}`,
    desc: `The average, highest and lowest price of a US dollar in rupees for every year since ${ys[0]}. In ${cur.y} it has averaged ₹${f2(cur.avg)}.`,
    say: `A US dollar cost ₹${f2(last[1])} on ${day(last[0])}. Its average for ${cur.y}${done ? '' : ' so far'} is ₹${f2(cur.avg)}.`,
    body: `${old ? `Ten years earlier, in ${old.y}, the average was ₹${f2(old.avg)}. A dollar costs ${((cur.avg / old.avg - 1) * 100).toFixed(0)}% more in rupees now. ` : ''}A higher number means a weaker rupee: imports such as oil cost more, and money sent home from abroad buys more. The lowest daily rate in this record was ₹${f2(wide.l)}.`,
    chart: chart(rows.map((r, i) => [i % 3 ? '' : r.y, +r.avg.toFixed(2), r.y]), '', 0, 'Average rupees per US dollar, by year'), chartNote: 'Average rupees per US dollar in each calendar year.',
    tables: [sec('Year by year, newest first', table(['Year', 'Average', 'Lowest', 'Highest'], [...rows].reverse().map(r => [lab(r), `₹${f2(r.avg)}`, `₹${f2(r.lo)}`, `₹${f2(r.hi)}`])) + '<p class="meta">Calendar years, from daily rates.</p>')],
    source: 'US Federal Reserve daily rates (H.10), through FRED, series DEXINUS.', csv: csv(['year', 'average', 'lowest', 'highest', 'last_day', 'last_rate'], rows.map(r => [r.y, r.avg.toFixed(4), r.lo, r.hi, ...r.end])), more: [['/external/', 'The rupee today, and the reserves'], ['/external/balance-of-payments/', 'How India pays its way'], ['/trade/', 'Who India trades with']] };
}

const grid = (P, f, avg) => { const Y = {}; for (const [d, v] of P) (Y[d.slice(0, 4)] ||= {})[+d.slice(5, 7)] = v;
  return `<div class="ip-tw"><table class="ip-t"><thead><tr><th scope="col">Year</th>${M3.map(m => `<th scope="col">${m}</th>`).join('')}${avg ? `<th scope="col">${avg}</th>` : ''}</tr></thead><tbody>${Object.keys(Y).sort().reverse().map(y => { const vs = Object.values(Y[y]); return `<tr><th scope="row">${y}</th>${M3.map((_, i) => `<td>${Y[y][i + 1] == null ? '' : f(Y[y][i + 1])}</td>`).join('')}${avg ? `<td>${vs.length === 12 ? `<b>${f(mean(vs))}</b>` : ''}</td>` : ''}</tr>`; }).join('')}</tbody></table></div>`; };

function inflation(SD) {
  const P = pairs(SD['india-cpi']); if (P.length < 60) return null;
  const F = pairs(SD['cpi-food']), last = P.at(-1), yr = P.at(-13), hi = P.reduce((a, b) => b[1] > a[1] ? b : a), lo = P.reduce((a, b) => b[1] < a[1] ? b : a), food = F.find(p => p[0] === last[0]);
  const Y = {}; for (const [d, v] of P) (Y[d.slice(0, 4)] ||= []).push(v); const full = Object.entries(Y).filter(([, v]) => v.length === 12).map(([y, v]) => [y, +mean(v).toFixed(2)]);
  return { url: '/history/inflation/', name: 'India’s inflation rate', title: 'India inflation rate by month and year since 2012', now: `${f2(last[1])}%`, when: `in ${mon(last[0])}`,
    desc: `India’s consumer price inflation for every month since ${P[0][0].slice(0, 4)}, in one table with yearly averages. It was ${f2(last[1])}% in ${mon(last[0])}.`,
    say: `Prices in India were ${f2(last[1])}% higher in ${mon(last[0])} than a year earlier.`,
    body: `${yr ? `In ${mon(yr[0])} inflation was ${f2(yr[1])}%. ` : ''}${food ? `Food prices rose ${f2(food[1])}% in the year to ${mon(last[0])}. ` : ''}Since ${P[0][0].slice(0, 4)} the highest reading was ${f2(hi[1])}%, in ${mon(hi[0])}, and the lowest ${f2(lo[1])}%, in ${mon(lo[0])}. The RBI’s target is 4%, and it aims to stay between 2% and 6%.`,
    chart: chart(full.map(([y, v], i) => [i % 2 ? '' : y, v, y]), '%', 1, 'India’s average inflation by calendar year'), chartNote: `Average of the twelve monthly rates in each full calendar year.${Y['2020']?.length < 12 ? ' 2020 is left out: no rate was published for April and May.' : ''}`,
    tables: [sec('Every month', grid(P, f2, 'Average') + '<p class="meta">% change in consumer prices on the same month a year earlier. The average is of the twelve monthly rates. From January 2026 the figures use the new basket of goods (2024 base), so they aren’t strictly comparable with earlier years.</p>')],
    source: 'Ministry of Statistics (MoSPI), Consumer Price Index, combined.', csv: csv(['month', 'inflation_pct', 'food_inflation_pct'], P.map(([d, v]) => [d.slice(0, 7), v, F.find(p => p[0] === d)?.[1] ?? ''])), more: [['/economy/prices/', 'What is driving inflation now'], ['/daily-life/', 'What things cost'], ['/economy/rbi-forecasts/', 'What the RBI expected'], ['/beat-the-rbi/', 'Guess the next number']] };
}

function gst(SD) {
  const G = pairs(SD['gst-gross']), N = pairs(SD['gst-net']); if (G.length < 24) return null;
  const YY = Object.fromEntries(pairs(SD['gst-gross-yoy'])), grew = (d, v, p) => YY[d] ?? (v / p - 1) * 100;
  const last = G.at(-1), net = N.find(p => p[0] === last[0]), was = G.at(-13), hi = G.reduce((a, b) => b[1] > a[1] ? b : a), fy = d => { const y = +d.slice(0, 4), s = +d.slice(5, 7) >= 4 ? y : y - 1; return `${s}-${String(s + 1).slice(2)}`; };
  const Y = {}; for (const [d, v] of G) { const o = Y[fy(d)] ||= { g: 0, n: 0, k: 0 }; o.g += v; o.n += N.find(p => p[0] === d)?.[1] || 0; o.k++; }
  const yrs = Object.entries(Y), cr = v => `₹${f2(v)} lakh crore`;
  return { url: '/history/gst/', name: 'GST collections', title: `GST collection ${mon(last[0])}, and every month since 2020`, now: cr(last[1]), when: `in ${mon(last[0])}`,
    desc: `GST collection was ₹${f2(last[1])} lakh crore in ${mon(last[0])}, or ₹${f2(net?.[1] ?? 0)} lakh crore after refunds. Every month since ${mon(G[0][0])}, with yearly totals.`,
    say: `GST brought in ${cr(last[1])} in ${mon(last[0])}${net ? `, or ${cr(net[1])} after refunds` : ''}.`,
    body: `That is ${Math.abs(grew(last[0], last[1], was[1])).toFixed(1)}% ${last[1] >= was[1] ? 'more' : 'less'} than in ${mon(was[0])}, before refunds. The biggest month so far was ${mon(hi[0])}, at ${cr(hi[1])}. April is usually the highest because it includes year-end payments for March.`,
    chart: chart(G.map(([d, v]) => [d.slice(5, 7) === '04' ? d.slice(0, 4) : '', v, mon(d)]), '', 1, 'GST collected each month, in lakh crore rupees'), chartNote: '₹ lakh crore collected each month, before refunds.',
    tables: [sec('By financial year', table(['April to March', 'Before refunds', 'After refunds'], [...yrs].reverse().map(([y, o]) => [o.k < 12 ? `${y}, first ${o.k} months` : y, f2(o.g), f2(o.n)])) + '<p class="meta">₹ lakh crore.</p>'),
      sec('Every month, newest first', table(['Month', 'Before refunds', 'After refunds', 'Change on the year'], [...G].reverse().map(([d, v]) => { const p = G.find(x => x[0] === `${+d.slice(0, 4) - 1}${d.slice(4)}`), n = N.find(x => x[0] === d); return [mon(d), f2(v), n ? f2(n[1]) : '', p ? `${sg(grew(d, v, p[1]))}%` : '']; })) + '<p class="meta">₹ lakh crore. The compensation cess is left out throughout, so totals before 2025-26 are lower than the figures announced at the time. The change on the year is before refunds.</p>')],
    source: 'GST Network (GSTN), monthly releases.', csv: csv(['month', 'before_refunds_lakh_crore', 'after_refunds_lakh_crore'], G.map(([d, v]) => [d.slice(0, 7), v, N.find(p => p[0] === d)?.[1] ?? ''])), more: [['/economy/gst/', 'GST by state, and from imports'], ['/economy/budget/', 'The Union Budget'], ['/states/', 'States compared']] };
}

export function histories({ SD, repo: R, inrLong }) { return [repo(R, SD), inflation(SD), gst(SD), rupee(inrLong, SD)].filter(Boolean); }
export const historyPage = (h, all, { pageHead }) => pageHead('All data', h.title, esc(h.say)) + `<div class="wrap">
 <section class="xr-sec"><p class="pb-body">${esc(h.body)}</p>${h.chart}<p class="meta">${esc(h.chartNote)}</p></section>
 ${h.tables.join('')}
 <section class="xr-sec"><h2 class="col-title">Source and download</h2><p class="pb-body">${esc(h.source)} You may copy this table; please link to this page. <a href="${h.url}data.csv" download>Download it as a CSV file</a>.</p></section>
 <section class="xr-sec"><h2 class="col-title">Go further</h2><div class="chips">${[...h.more, ...all.filter(x => x !== h).map(x => [x.url, x.title])].map(([u, t]) => `<a class="chip" href="${u}">${esc(t)}</a>`).join('')}</div></section></div>`;
export const historyHub = (all, { pageHead }) => pageHead('All data', 'Past figures', 'The numbers people look up most, with every past reading in one table.') + `<div class="wrap"><section class="xr-sec"><div class="mk-cards ec-cards">${all.map(h => `<a class="mk-card" href="${h.url}"><span class="lbl">${esc(h.name)}</span><span class="v">${esc(h.now)}</span><span class="c">${esc(h.when)}</span><span class="sub">${esc(h.title)}</span></a>`).join('')}</div></section></div>`;
