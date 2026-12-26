// The headline above each chart, written from its latest numbers so it stays true as the data moves.
// Each entry returns one plain sentence, or nothing, in which case the chart keeps its plain title.
import { readings, actuals } from './indicators.mjs';

const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const Q = { '03': 'January to March', '06': 'April to June', '09': 'July to September', 12: 'October to December' };
export const pct = (v, d) => `${Math.abs(v).toFixed(d ?? (Math.abs(v) >= 10 ? 0 : 1)).replace(/\.0+$/, '')}%`;
export const inr = v => Math.round(Math.abs(v)).toLocaleString('en-IN');
const fy = y => `${y}-${String((+y + 1) % 100).padStart(2, '0')}`;
export function when(at, freq, { year = false } = {}) { const [y, m, d] = at.split('-'), old = year || +y < new Date().getFullYear() ? ' ' + y : '';
  return freq === 'annual' || !m ? `in ${y}` : freq === 'quarterly' ? `in ${Q[m] || ML[m - 1]}${old}` : freq === 'monthly' || !d ? `in ${ML[m - 1]}${old}` : `on ${+d} ${ML[m - 1]}${old}`; }
// "the highest since March 2022": only when the last such reading was at least a year ago
export function extreme(d, v, freq, words = ['highest', 'lowest']) {
  const n = v.length, last = v[n - 1]; if (n < 14) return '';
  for (const [k, w] of [[1, words[0]], [-1, words[1]]]) { let i = n - 2; while (i >= 0 && (v[i] - last) * k < 0) i--;
    const months = (Date.parse(d[n - 1].padEnd(10, '-01').slice(0, 10)) - Date.parse(d[Math.max(i, 0)].padEnd(10, '-01').slice(0, 10))) / 2.63e9;
    if (months < 11.5 || (freq === 'annual' && months < 47)) continue;
    const [y, m] = d[Math.max(i, 0)].split('-');
    return i < 0 ? `, the ${w} since these figures began in ${y}` : `, the ${w} since ${freq === 'annual' ? y : `${ML[m - 1]} ${y}`}`; }
  return '';
}
const move = r => r.prev == null || Math.abs(r.last - r.prev) < 0.045 ? 'held at' : r.last > r.prev ? 'rose to' : 'fell to';

export function finder({ SD, byId }) {
  const R = id => { if (!SD[id] || !byId[id]) throw 0; const r = readings(byId[id], SD[id]); if (!r) throw 0; const A = actuals(byId[id], SD[id]), f = byId[id].freq; return { ...r, f, on: when(r.at, f), ext: extreme(A.d, A.v, f), slow: extreme(A.d, A.v, f, ['fastest', 'slowest']), A }; };
  const grew = (v, d) => v >= 0 ? `grew ${pct(v, d)}` : `shrank ${pct(v, d)}`;
  const flow = (v, up, dn) => `${v >= 0 ? up : dn} ₹${inr(v)} crore`;
  const F = {
    'gdp-q': () => { const r = R('gdp-q'); return `The economy ${grew(r.last, 1)} ${r.on}${r.ext}`; },
    'imf-ngdp-rpch-ind': () => { const r = R('imf-ngdp-rpch-ind'); return `Over the whole of ${fy(r.at.slice(0, 4))}, growth was ${pct(r.last)}`; },
    'imf-ngdpd-ind': () => { const r = R('imf-ngdpd-ind'); return `India’s economy was worth $${(r.last / (r.last > 1e5 ? 1e6 : 1000)).toFixed(1)} trillion in ${fy(r.at.slice(0, 4))}`; },
    'imf-ngdpdpc-ind': () => { const r = R('imf-ngdpdpc-ind'); return `Output per person reached $${inr(r.last)} in ${fy(r.at.slice(0, 4))}`; },
    'wdi-ne-gdi-totl-zs-ind': () => { const r = R('wdi-ne-gdi-totl-zs-ind'); return `Investment was worth ${pct(r.last)} of GDP ${r.on}`; },
    'oil-consumption-yoy': () => { const r = R('oil-consumption-yoy'); return `India used ${pct(r.last)} ${r.last < 0 ? 'less' : 'more'} fuel ${r.on} than a year before`; },
    'iip-general+iip-manufacturing': () => { const r = R('iip-general'); return `Industrial output ${grew(r.last)} ${r.on}${r.slow}`; },
    'iip-general+iip-mining': () => { const S = [['iip-mining', 'mining'], ['iip-manufacturing', 'manufacturing'], ['iip-electricity', 'electricity']].filter(([i]) => SD[i]).map(([i, n]) => [n, R(i).last]).sort((a, b) => b[1] - a[1]), r = R('iip-general'); return `Output ${grew(r.last)} ${r.on}, led by ${S[0][0]}`; },
    'iip-primary': () => { const S = [['iip-primary', 'Primary goods'], ['iip-capital', 'Capital goods'], ['iip-intermediate', 'Intermediate goods'], ['iip-infrastructure', 'Building materials'], ['iip-durables', 'Consumer durables'], ['iip-nondurables', 'Everyday consumer goods']].filter(([i]) => SD[i]).map(([i, n]) => [n, R(i).last]).sort((a, b) => b[1] - a[1]); return `${S[0][0]} grew fastest, by ${pct(S[0][1])}. ${S.at(-1)[0]} ${grew(S.at(-1)[1])}`; },
    'jobs-ur': () => { const r = R('jobs-ur'), u = R('jobs-ur-urban'); return `Unemployment ${move(r)} ${pct(r.last, 1)} ${r.on}. In towns and cities it is ${pct(u.last, 1)}`; },
    'jobs-lfpr-male': () => `${pct(R('jobs-lfpr-female').last, 0)} of women work or want to. For men it is ${pct(R('jobs-lfpr-male').last, 0)}`,
    'jobs-ur-youth': () => `${pct(R('jobs-ur-youth').last)} of young people in the workforce have no job, against ${pct(R('jobs-ur').last)} overall`,
    'jobs-ur-female': () => { const a = R('jobs-ur-female').last, b = R('jobs-ur-male').last; return Math.abs(a - b) < 0.35 ? 'Women and men are almost equally likely to be out of work' : `Unemployment is higher for ${a > b ? 'women' : 'men'}: ${pct(Math.max(a, b), 1)} against ${pct(Math.min(a, b), 1)}`; },
    'india-cpi': () => { const r = R('india-cpi'), f = R('cpi-food'); return `Prices ${r.last >= 0 ? 'rose' : 'fell'} ${pct(r.last, 1)} in the year to ${r.on.slice(3)}. Food ${f.last >= 0 ? 'rose' : 'fell'} ${pct(f.last, 1)}`; },
    wpi: () => { const r = R('wpi'), f = R('wpi-fuel'); return `Wholesale prices ${r.last >= 0 ? 'rose' : 'fell'} ${pct(r.last)} in a year, and fuel ${f.last >= 0 ? 'rose' : 'fell'} ${pct(f.last)}`; },
    'imf-pcpipch-ind': () => { const r = R('imf-pcpipch-ind'); return `Inflation averaged ${pct(r.last)} in ${fy(r.at.slice(0, 4))}${r.next ? `. The IMF expects ${pct(r.next[1])} next` : ''}`; },
    'gst-gross': () => { const r = R('gst-gross'); return `GST brought in ₹${r.last.toFixed(2)} lakh crore ${r.on}, or ₹${R('gst-net').last.toFixed(2)} lakh crore after refunds`; },
    'gst-net-yoy': () => { const r = R('gst-gross-yoy'), n = R('gst-net-yoy'); return `GST ${grew(r.last)} in a year, and ${pct(n.last)} after refunds`.replace(/and (\S+) after/, n.last < 0 ? 'and shrank $1 after' : 'and $1 after'); },
    'gst-home-yoy': () => `GST on sales in India ${grew(R('gst-home-yoy').last)}. On imports it ${grew(R('gst-imports-yoy').last)}`,
    'gst-refunds': () => { const r = R('gst-refunds'); return `₹${inr(r.last * 1e5)} crore was paid back ${r.on}`; },
    'activity-index': () => { const v = R('activity-index').last; return `Monthly signals say the economy is running ${Math.abs(v) < 0.25 ? 'close to' : v > 0 ? 'above' : 'below'} its usual pace`; },
    'upi-value-yoy': () => { const r = R('upi-value-yoy'); return `UPI payments ${grew(r.last)} in the year to ${r.on.slice(3)}${r.slow}`; },
    'upi-value': () => { const r = R('upi-value'); return `Indians paid ₹${r.last.toFixed(0)} lakh crore by UPI ${r.on}`; },
    'upi-volume': () => { const r = R('upi-volume'); return `UPI handled ${(r.last / 1000).toFixed(1)} billion payments ${r.on}`; },
    'rbi-credit-yoy+iip-general': () => `Bank lending is growing ${pct(R('rbi-credit-yoy').last)} a year, and industrial output ${pct(R('iip-general').last)}`,
    'india-repo': () => { const { A } = R('india-repo'); let i = A.v.length - 2; while (i > 0 && A.v[i] === A.v.at(-1)) i--; const at = A.d[i + 1]; return `The RBI ${A.v.at(-1) > A.v[i] ? 'raised' : 'cut'} its rate to ${pct(A.v.at(-1), 2).replace(/(\.\d)0%/, '$1%')} ${when(at, 'monthly')}`; },
    'rbi-gsec10': () => `India pays ${pct(R('rbi-gsec10').last, 2)} to borrow for ten years. The US pays ${pct(R('fred-dgs10').last, 2)}`,
    'fbil-par-3m': () => `Lending to the government pays ${pct(R('fbil-par-30').last, 1)} for 30 years, and ${pct(R('fbil-par-3m').last, 1)} for three months`,
    'fbil-slope-10-1': () => { const v = R('fbil-slope-10-1').last; return `Ten-year bonds pay ${Math.abs(v).toFixed(2)} points ${v >= 0 ? 'more' : 'less'} than one-year bonds`; },
    'spread-10y-tb91': () => { const v = R('spread-in-us-10y').last; return `Indian ten-year bonds pay ${Math.abs(v).toFixed(2)} points ${v >= 0 ? 'more' : 'less'} than American ones`; },
    'rbi-crr': () => `Banks must keep ${pct(R('rbi-crr').last)} of deposits with the RBI`,
    'bank-loan-new': () => `New loans cost ${pct(R('bank-loan-new').last, 2)}. New deposits pay ${pct(R('bank-dep-new').last, 2)}`,
    'bank-loan-old': () => `Across everything on the books, borrowers pay ${pct(R('bank-loan-old').last, 1)} and savers earn ${pct(R('bank-dep-old').last, 1)}`,
    'bank-gap': () => { const r = R('bank-gap'); return `Banks keep ${r.last.toFixed(1)} points between new loans and new deposits${r.ext}`; },
    'bank-mclr': () => { const r = R('bank-mclr'); return `The benchmark for many older loans ${move(r)} ${pct(r.last, 2)} ${r.on}`; },
    'rbi-credit-yoy': () => { const a = R('rbi-credit-yoy').last, b = R('rbi-deposits-yoy').last; return `Bank lending ${grew(a)} in a year. Deposits ${grew(b)}`; },
    'rbi-m3-yoy': () => { const r = R('rbi-m3-yoy'); return `The money supply ${grew(r.last)} in a year${r.slow}`; },
    'rbi-cd-ratio': () => { const r = R('rbi-cd-ratio'); return `For every ₹100 of deposits, banks have lent ₹${r.last.toFixed(0)}${r.ext}`; },
    'rbi-credit': () => `Banks have lent ₹${inr(R('rbi-credit').last)} lakh crore and hold ₹${inr(R('rbi-deposits').last)} lakh crore of deposits`,
    'fpi-equity': () => { const r = R('fpi-equity'); return `Foreign investors ${flow(r.last, 'bought', 'sold')} of Indian shares ${r.on}, net`; },
    'fpi-equity-12m': () => { const v = R('fpi-equity-12m').last; return `Over the last 12 months they ${v >= 0 ? 'bought' : 'sold'} ₹${inr(v)} crore more than they ${v >= 0 ? 'sold' : 'bought'}`; },
    'fpi-total': () => { const r = R('fpi-total'); return `With bonds and other holdings, foreign investors ${flow(r.last, 'brought in', 'took out')} ${r.on}`; },
    'fpi-equity-daily': () => { const r = R('fpi-equity-daily'); return `${r.on.replace(/^o/, 'O')}, foreign investors ${flow(r.last, 'bought', 'sold')} of shares`; },
    'mf-equity+fpi-equity': () => { const r = R('mf-equity'); return `Equity funds ${flow(r.last, 'took in', 'lost')} ${r.on}. Foreign investors ${flow(R('fpi-equity').last, 'bought', 'sold')}`; },
    'mf-vs-fpi': () => { const r = R('mf-vs-fpi'); return `Together, funds and foreign investors ${flow(r.last, 'put in', 'pulled out')} ${r.on}`; },
    'mf-equity+mf-hybrid': () => { const r = R('mf-debt'); return `Debt funds ${flow(r.last, 'took in', 'lost')} ${r.on}. Equity funds ${flow(R('mf-equity').last, 'took in', 'lost')}`; },
    'mf-etf-equity': () => { const r = R('mf-etf-gold'); return `Gold funds ${flow(r.last, 'took in', 'lost')} ${r.on}`; },
    'mf-aum': () => `Mutual funds manage ₹${R('mf-aum').last.toFixed(0)} lakh crore, ₹${R('mf-equity-aum').last.toFixed(0)} lakh crore of it in equity funds`,
    'imf-bca-ngdpd-ind': () => { const r = R('imf-bca-ngdpd-ind'); return `India ran a current account ${r.last < 0 ? 'deficit' : 'surplus'} of ${pct(r.last)} of GDP in ${fy(r.at.slice(0, 4))}`; },
    'in-exports': () => { const m = R('in-imports'); return `India bought $${m.last.toFixed(0)}bn of goods from abroad ${m.on} and sold $${R('in-exports').last.toFixed(0)}bn`; },
    'oil-crude-bill': () => { const r = R('oil-crude-bill'); return `Crude oil imports cost $${(r.last / 1000).toFixed(1)}bn ${r.on}${r.ext}`; },
    'oil-crude-imports': () => { const r = R('oil-crude-imports'); return `India imported ${(r.last / 1000).toFixed(1)} million tonnes of crude ${r.on}`; },
    'wdi-ne-exp-gnfs-zs-ind': () => { const r = R('wdi-ne-exp-gnfs-zs-ind'); return `Exports were worth ${pct(r.last)} of GDP ${r.on}, and imports ${pct(R('wdi-ne-imp-gnfs-zs-ind').last)}`; },
    'wdi-bx-gsr-nfsv-cd-ind': () => { const r = R('wdi-bx-gsr-nfsv-cd-ind'); return `Services sold abroad earned $${r.last.toFixed(0)}bn ${r.on}. Indians overseas sent home $${R('wdi-bx-trf-pwkr-cd-dt-ind').last.toFixed(0)}bn`; },
    'wdi-bx-klt-dinv-cd-wd-ind': () => { const r = R('wdi-bx-klt-dinv-cd-wd-ind'), p = R('wdi-bx-pef-totl-cd-wd-ind').last; return `Foreign companies invested $${r.last.toFixed(0)}bn ${r.on}. Share investors ${p < 0 ? 'withdrew' : 'added'} $${Math.abs(p).toFixed(0)}bn`; },
    'wdi-dt-dod-dect-gn-zs-ind': () => { const r = R('wdi-dt-dod-dect-gn-zs-ind'); return `India’s debt to the rest of the world is ${pct(r.last)} of its national income`; },
    'rbi-fwd1m': () => `Fixing a dollar rate three months ahead costs ${pct(R('rbi-fwd3m').last)} a year`,
    'wdi-fi-res-totl-mo-ind': () => { const r = R('wdi-fi-res-totl-mo-ind'); return `Reserves would pay for ${r.last.toFixed(1)} months of imports`; },
  };
  return ids => { for (const k of [ids.slice(0, 2).join('+'), ids[0]]) if (F[k]) { try { const s = F[k](); if (s && !/NaN|undefined|Infinity/.test(s)) return s; } catch (e) { if (e !== 0) console.warn('finding', k, e.message); } } return ''; };
}
