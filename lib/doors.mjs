// Front pages of Government, Industry and Daily life, plus a page for each industry and one for the business houses.
// Every figure and headline is worked out from the data at each build. Never type one by hand.
import { esc, figHead } from './charts.mjs';
import { csym } from './companies.mjs';
import { top, list, latest, lead, bigs, bigGrid } from './watch.mjs';
import { waitingList, PAR_HOME } from './parliament.mjs';
const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const day = d => `${+d.slice(8)} ${ML[+d.slice(5, 7) - 1]}`, dayY = d => `${day(d)} ${d.slice(0, 4)}`, monY = d => `${ML[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
const p1 = v => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(1).replace(/\.0$/, '')}%`;
const chg = v => v == null ? '<td class="num">new</td>' : `<td class="num ${v > 0 ? 'up' : v < 0 ? 'dn' : ''}">${v > 0 ? '+' : ''}${f1(v)}</td>`;
const lakh = v => `₹${(v / 1e5).toFixed(v >= 1e6 ? 1 : 2)} lakh crore`, f1 = v => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;
const last = s => { if (!s) return null; for (let i = s.v.length - 1; i >= 0; i--) if (s.v[i] != null) return { v: s.v[i], d: s.d[i], prev: s.v.slice(0, i).filter(x => x != null).at(-1) }; return null; };
const card = (u, l, v, c) => `<a class="mk-card" href="${u}"><span class="lbl">${esc(l)}</span><span class="v">${v}</span><span class="c">${esc(c)}</span></a>`;
const bars = rows => { const m = Math.max(...rows.map(r => r.v)); return `<div class="dw-bars">${rows.map(r => `<a href="${esc(r.u)}"><span>${esc(r.n)}</span><i style="width:${Math.max(.8, r.v / m * 100).toFixed(1)}%"></i><b>${esc(r.t)}</b></a>`).join('')}</div>`; };
const ways = xs => `<section class="xr-sec"><h2 class="col-title">Go next</h2><div class="calc">${xs.map(([u, t, d]) => `<a href="${u}"><b>${esc(t)}</b><span>${esc(d)}</span></a>`).join('')}</div></section>`;
const rupees = t => { const m = String(t).match(/₹([\d,.]+) (lakh )?crore/); return m ? +m[1].replace(/,/g, '') * (m[2] ? 1e5 : 1) : null; };
const fh = (a, b) => figHead(a, b).replace(/&amp;amp;/g, '&amp;');
const evT = e => e.title || String(e.detail || '').split(/(?<=[a-z0-9%])[.:] /)[0].replace(/\.$/, '');

// the newest decisions, whoever made them, for the Today page; no more than two from one body so no subject takes over
export const decisions = (W, today) => `${(x => x.length ? `<section class="dk-s"><h2>The biggest decisions of the past month</h2>${bigGrid(x)}</section>` : '')(bigs(W, today, 12))}<section class="dk-s"><h2>Latest decisions</h2><p class="dk-i">What was decided, by whom, with the source.</p>${list(top(W, 6))}<p class="meta"><a href="/desk/decisions/">Every decision, day by day</a> <a href="/desk/chronology/">Timeline since April 2025</a></p></section>`;
export function governmentPage({ W, review, budget, ledger, articles, pageHead, open = {}, parl }) {
  const by = new Map(articles.map(a => [a.id, a])), ev = review.events.filter(e => /^(gov|law)$/.test(e.by) && /^\d{4}-\d\d-\d\d$/.test(e.date || '')).sort((a, b) => b.date.localeCompare(a.date));
  const it = Object.fromEntries(budget.items.map(i => [i.id, i])), used = i => p1(i.actual / i.be * 100), n = budget.monthsElapsed, thro = `April to ${budget.through}`;
  const since = new Date(Date.parse(ev[0].date) - 365 * 864e5).toISOString().slice(0, 10), big = ev.filter(e => e.date >= since && /^The Cabinet/.test(evT(e)) && rupees(evT(e))).map(e => ({ n: evT(e).replace(/^The Cabinet \w+ /, '').replace(/^\w/, c => c.toUpperCase()).replace(/,? ?₹[\d,.]+ (lakh )?crore/, '').replace(/ with a guarantee$/, ' (a guarantee)').replace(/ of central support$| over ten years$/, '').replace(/^Up to to steady/, 'Steadying'), u: e.source, v: rupees(evT(e)), t: rupees(evT(e)) >= 1e5 ? lakh(rupees(evT(e))) : `₹${rupees(evT(e)).toLocaleString('en-IN')} crore` })).sort((a, b) => b.v - a.v).slice(0, 12);
  const L = ledger.items.filter(i => i.nextCheck).sort((a, b) => a.nextCheck.localeCompare(b.nextCheck)).slice(0, 5);
  const G = W.filter(e => /^(centre|parliament|regulator)$/.test(e.by)), first = lead(G.filter(e => e.big)) || lead(G);
  return pageHead('Government', first.what, `${dayY(first.date)}. ${first.who ? 'Who it affects: ' + first.who : 'The latest big decision.'}`,
    card('/economy/budget/', 'Budget spent', used(it.expenditure), `${thro}, with ${p1(n / 12 * 100)} of the year gone`) + card('/economy/budget/', 'Spent on building', used(it.capex), 'of the year’s plan for roads, rail and defence') + card('/economy/budget/', 'Borrowing used', used(it.fd), 'of the year’s deficit limit') + card('/ledger/', 'Promises followed', String(ledger.items.length), 'checked against what happened')) +
  `<div class="wrap"><section class="xr-sec"><h2 class="col-title">Latest decisions</h2>${list(top(G, 10, 6))}<p class="meta"><a href="/desk/decisions/">Every decision, day by day</a> &nbsp;&nbsp; <a href="/desk/chronology/?series=by-gov">Timeline since April 2025</a></p></section>
  <section class="xr-sec"><h2 class="col-title">Every ministry and department</h2><p class="wr-s">What each one put out in the past two weeks. <a href="/government/ministries/">What each one decided, and what it may spend</a></p><div class="wr-min" data-wire-min data-open="${esc(JSON.stringify(open))}"><p><a href="/desk/releases/">Every release</a></p></div><script src="/wire.js" defer></script></section>
  <section class="xr-sec"><h2 class="col-title">Waiting in Parliament</h2><p class="wr-s">${parl.waiting.length} government bills are not yet passed by both Houses. These have gone furthest.</p>${waitingList(parl.waiting.slice(0, 3))}<p class="meta"><a href="${PAR_HOME}">Every bill, and how the votes went</a></p></section>
  <section class="xr-sec">${fh(`Where the Cabinet has promised the most money`, `The biggest sums I have recorded since ${monY(since)}. Most are spread over several years.`)}${bars(big)}<p class="meta">Source: Press Information Bureau. Each bar opens the official release.</p></section>
  ${L.length ? `<section class="xr-sec"><h2 class="col-title">Promises to be checked next</h2><div class="tm dw-tm"><ol>${L.map(i => `<li><time datetime="${i.nextCheck}">${day(i.nextCheck)}</time><div><h3>${esc(i.title)}</h3><p><a href="/ledger/#${esc(i.id)}">What was promised, and how far it has got</a></p></div></li>`).join('')}</ol></div></section>` : ''}
  ${ways([['/government/ministries/', 'Ministries', 'What each one decided, and what it may spend'], [PAR_HOME, 'Parliament', 'Bills passed and waiting, and how the votes went'], ['/ledger/', 'Policy Ledger', 'Promises, checked against results'], ['/states/government/', 'Who governs the states', 'Chief ministers, debt and cash transfers'], ['/economy/mpc/', 'How the RBI votes', 'Every member, every meeting']])}</div>`;
}

export const IND_NAME = { 'Financial Services': 'Finance', 'Capital Goods': 'Machinery and equipment', 'Automobile and Auto Components': 'Vehicles and parts', 'Oil Gas & Consumable Fuels': 'Oil, gas and fuel', 'Fast Moving Consumer Goods': 'Food and household goods', 'Metals & Mining': 'Metals and mining', 'Consumer Services': 'Shops, hotels and travel', 'Telecommunication': 'Telecom', 'Consumer Durables': 'Appliances and jewellery', 'Services': 'Ports, airlines and other services', 'Construction Materials': 'Cement and materials', 'Realty': 'Property', 'Media Entertainment & Publication': 'Media', 'Diversified': 'Mixed groups', 'Information Technology': 'Information technology' };
export const indName = x => IND_NAME[x] || x, indUrl = x => `/industry/${csym(x)}/`;
export function industries(CO) {
  const all = Object.values(CO.C), tot = all.reduce((a, x) => a + (x.mcap || 0), 0), g = {};
  for (const x of all) (g[x.ind] ||= []).push(x);
  return Object.entries(g).map(([ind, xs]) => { xs.sort((a, b) => (b.mcap || 0) - (a.mcap || 0)); const v = xs.reduce((a, x) => a + (x.mcap || 0), 0), r = xs.map(x => x.r.y1).filter(x => x != null).sort((a, b) => a - b); return { ind, name: indName(ind), url: indUrl(ind), xs, v, share: v / tot * 100, up: r.filter(x => x > 0).length, n1: r.length, med: r.length ? r[r.length >> 1] : null }; }).sort((a, b) => b.v - a.v);
}
export const houses = (CO, G) => G.groups.map(g => { const xs = g.in.map(s => CO.C[s]).filter(x => x?.mcap).sort((a, b) => b.mcap - a.mcap); return { ...g, xs, v: xs.reduce((a, x) => a + x.mcap, 0) }; }).filter(g => g.xs.length).sort((a, b) => b.v - a.v);
const TWICE = 'Where one listed company owns part of another, the shared part is counted twice.';

export function industryFront({ CO, G, SD, W, pageHead }) {
  const I = industries(CO), H = houses(CO, G), g = last(SD['iip-general']), f = ['iip-manufacturing', 'iip-mining', 'iip-electricity'].map(k => last(SD[k]));
  const move = (a, b) => `${a.v >= 0 ? 'grew' : 'shrank'} ${p1(Math.abs(a.v))}`;
  const lead = `Industrial output ${move(g)} in ${ML[+g.d.slice(5, 7) - 1]}`;
  return pageHead('Industry', lead, `Compared with the same month a year before. Manufacturing ${move(f[0])}, mining ${move(f[1])} and electricity ${move(f[2])}.`,
    card('/companies/', 'Companies followed', String(Object.keys(CO.C).length), 'the largest on the stock exchange') + card(I[0].url, 'Biggest industry', esc(I[0].name), `${p1(I[0].share)} of their total value`) + card('/industry/houses/', 'Biggest business house', esc(H[0].name), `${H[0].xs.length} companies worth ${lakh(H[0].v)}`)) +
  `<div class="wrap"><section class="xr-sec">${fh(`Every industry has its own page`, `Share of the total value of India’s 500 largest listed companies, ${dayY(CO.date)}`)}<div class="dw-tiles">${I.map(x => `<a href="${x.url}"><b>${f1(x.share)}</b><span>${esc(x.name)}</span><em>${x.xs.length === 1 ? '1 company' : x.xs.length + ' companies'}</em></a>`).join('')}</div></section>
  <section class="xr-sec"><h2 class="col-title">What companies did</h2>${list(W.filter(e => e.by === 'company').slice(0, 8))}<p class="meta"><a href="/desk/decisions/?by=company">Every company entry</a></p></section>
  <section class="xr-sec">${fh(`${esc(H[0].name)} is the biggest business house, ahead of ${esc(H[1].name)}`, `Value of each house’s companies among the 500 largest, ₹ lakh crore, ${dayY(CO.date)}`)}${bars(H.map(h => ({ n: h.name, u: `/industry/houses/#${h.id}`, v: h.v, t: (h.v / 1e5).toFixed(1) })))}<p class="meta">${TWICE} Data: NSE.</p></section>
  ${ways([['/companies/', 'Companies', 'Find any of the 500 largest'], ['/economy/industry/', 'Industrial output', 'What factories, mines and power stations make'], ['/research/china-inputs/', 'Parts from China', 'How much Indian industry imports'], ['/markets/', 'Stock market', 'The Nifty, sectors and valuations']])}</div>`;
}
const table = xs => `<div class="tbl-wrap"><table class="xr-table pb-fit"><thead><tr><th>Company</th><th class="num">₹ lakh crore</th><th class="num">Month</th><th class="num">Year</th></tr></thead><tbody>${xs.map(x => `<tr><th scope="row"><a href="/company/${x.slug}/">${esc(x.n)}</a></th><td class="num">${x.mcap ? (x.mcap / 1e5).toFixed(2) : 'n/a'}</td>${chg(x.r.m1)}${chg(x.r.y1)}</tr>`).join('')}</tbody></table></div>`;
export function industryPage(x, { I, CO, W, pageHead }) {
  const at = I.indexOf(x), near = [I[at - 1], I[at + 1]].filter(Boolean), top = x.xs[0];
  const h = x.n1 < 3 ? x.name : x.up * 2 > x.n1 ? `${x.name}: ${x.up} of ${x.n1} share prices are up in a year` : `${x.name}: only ${x.up} of ${x.n1} share prices are up in a year`;
  return pageHead(x.name, h, `${x.xs.length === 1 ? 'One of' : x.xs.length + ' of'} India’s 500 largest listed companies ${x.xs.length === 1 ? 'is' : 'are'} in this industry. ${x.xs.length === 1 ? 'It is' : 'Together they are'} worth ${lakh(x.v)}, ${p1(x.share)} of the total.`,
    card(`/company/${top.slug}/`, 'Biggest company', esc(top.n), lakh(top.mcap)) + (x.med == null || x.n1 < 3 ? '' : card('/companies/', 'Typical share price', `${x.med > 0 ? '+' : ''}${p1(x.med)}`, 'change in a year for the middle company'))) +
  `<div class="wrap">${latest(W, x.url)}<section class="xr-sec"><h2 class="col-title">The companies</h2>${table(x.xs)}<p class="meta">Market value and share prices at the close on ${dayY(CO.date)}. “New” means less than a year of prices. Data: NSE. This is information, not investment advice.</p></section>
  ${ways([...near.map(y => [y.url, y.name, `${p1(y.share)} of the value of the 500 largest`]), ['/industry/houses/', 'Business houses', 'Tata, Reliance, Adani and others'], ['/industry/', 'All industries', 'The whole of Industry at a glance']])}</div>`;
}
export function housesPage({ CO, G, pageHead }) {
  const H = houses(CO, G);
  return pageHead('Business houses', `${H.length} business houses, and what each one owns`, `Only companies among the 500 largest on the stock exchange are counted. ${TWICE}`) +
  `<div class="wrap">${H.map(h => `<section class="xr-sec" id="${h.id}">${fh(`${esc(h.name)}`, `${h.xs.length} companies worth ${lakh(h.v)}`)}${table(h.xs)}</section>`).join('')}<p class="meta">Closing prices on ${dayY(CO.date)}. Data: NSE. This is information, not investment advice.</p>
  ${ways([['/industry/', 'All industries', 'The whole of Industry at a glance'], ['/companies/', 'Companies', 'Find any of the 500 largest']])}</div>`;
}

export function lifePage({ SD, pump, basket, pageHead }) {
  const f = last(SD['cpi-food']), c = last(SD['india-cpi']), u = last(SD['jobs-ur']), l = last(SD['bank-loan-new']), d = last(SD['bank-dep-new']);
  // the shopping basket, by what each part adds to a household's bill; from the same monthly release as the headline
  const D = [...basket.divisions].filter(x => x.weight >= 3).sort((a, b) => b.inflation - a.inflation), NM = { 'Food and beverages': 'Food and drink', 'Housing, water, electricity, gas and other fuels': 'Rent, power, gas and water', 'Personal care, social protection and miscellaneous goods and services': 'Personal care and other goods', 'Restaurants and accommodation services': 'Eating out and hotels', 'Furnishings, household equipment and routine household maintenance': 'Furniture and household goods', 'Information and communication': 'Phones and internet', 'Education services': 'Education', 'Clothing and footwear': 'Clothes and shoes' };
  const tax = pump.excise + pump.vat;
  return pageHead('Daily life', f.v > c.v ? `Food costs ${p1(f.v)} more than a year ago` : `Prices are up ${p1(c.v)} in a year`, `${monY(c.d)}. All prices together rose ${p1(c.v)}.`,
    card('/economy/food/', 'Food', f1(f.v), `dearer than a year before, ${monY(f.d)}`) + card('#petrol', 'Petrol in Delhi', `₹${pump.rsp.toFixed(2)}`, 'a litre') + card('/economy/banks/', 'A new bank loan', p1(l.v), `average rate, ${monY(l.d)}`) + card('/economy/jobs/', 'Out of work', p1(u.v), `of people who want a job, ${monY(u.d)}`)) +
  `<div class="wrap"><section class="xr-sec">${fh(`${esc(NM[D[0].name] || D[0].name)} went up the most`, `Change in prices over a year, ${basket.month}`)}${D.at(-1).inflation > 0 ? bars(D.map(x => ({ n: NM[x.name] || x.name, u: '/economy/prices/', v: x.inflation, t: f1(x.inflation) }))) : `<div class="tbl-wrap"><table class="xr-table pb-fit"><tbody>${D.map(x => `<tr><th>${esc(NM[x.name] || x.name)}</th>${chg(x.inflation)}</tr>`).join('')}</tbody></table></div>`}<p class="meta">The larger parts of a household’s spending. Source: statistics ministry, consumer price index.</p></section>
  <section class="xr-sec" id="petrol">${fh(`₹${tax.toFixed(2)} of a ₹${pump.rsp.toFixed(2)} litre of petrol is tax`, `Delhi, price in force since ${dayY(pump.effective)}, ₹ a litre`)}${bars([{ n: 'Fuel, transport and oil company', v: pump.chargedToDealersExVat - pump.excise }, { n: 'State tax (VAT)', v: pump.vat }, { n: 'Central excise duty', v: pump.excise }, { n: 'Petrol pump', v: pump.dealerCommission }].map(r => ({ ...r, u: '/commodities/', t: `₹${r.v.toFixed(2)}` })))}<p class="meta">Source: <a href="${esc(pump.sources[0].url)}">fuel ministry price data, as reported</a></p></section>
  <section class="xr-sec">${fh(`Banks charge ${p1(l.v)} on new loans and pay ${p1(d.v)} on new deposits`, `Average rates, ${monY(l.d)}`)}${bars([{ n: 'A new loan', u: '/economy/banks/', v: l.v, t: p1(l.v) }, { n: 'A new fixed deposit', u: '/economy/banks/', v: d.v, t: p1(d.v) }])}<p class="meta">Source: RBI.</p></section>
  ${ways([['/economy/food/', 'Food, rain and water', 'Reservoirs, sowing and food prices'], ['/economy/prices/', 'Inflation', 'What costs more, and why'], ['/economy/jobs/', 'Jobs and pay', 'Who has work, and whether pay beats prices'], ['/states/', 'Your state', 'Income, prices and debt where you live']])}</div>`;
}
