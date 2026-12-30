// A page for each ministry with at least ten decisions in the record, and one page that lists every ministry with its money.
// A ministry's page opens by itself when its tenth decision is recorded. Which decision belongs to which ministry: data/ministries.json.
// Money: data/ministry_budget.json, from the Budget's own book (scripts/ministry_budget.py). Never type a figure or headline by hand.
import { readFileSync } from 'node:fs';
import { esc, figHead } from './charts.mjs';
import { list, lead } from './watch.mjs';
const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const day = d => `${+d.slice(8)} ${ML[+d.slice(5, 7) - 1]}`, dayY = d => `${day(d)} ${d.slice(0, 4)}`, monY = d => `${ML[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
const rs = v => v >= 1e5 ? `₹${(v / 1e5).toFixed(v >= 1e6 ? 1 : 2)} lakh crore` : `₹${Math.round(v).toLocaleString('en-IN')} crore`;
const pct = v => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0).replace(/\.0$/, '')}%`;
const cap = s => s[0].toUpperCase() + s.slice(1);
const card = (u, l, v, c) => `<a class="mk-card" href="${u}"><span class="lbl">${esc(l)}</span><span class="v">${v}</span><span class="c">${esc(c)}</span></a>`;
const bars = rows => { const m = Math.max(...rows.map(r => r.v)); return `<div class="dw-bars">${rows.map(r => `<a href="${esc(r.u)}"><span>${esc(r.n)}</span><i style="width:${Math.max(.8, r.v / m * 100).toFixed(1)}%"></i><b>${esc(r.t)}</b></a>`).join('')}</div>`; };
const ways = xs => `<section class="xr-sec"><h2 class="col-title">Go next</h2><div class="calc">${xs.map(([u, t, d]) => `<a href="${u}"><b>${esc(t)}</b><span>${esc(d)}</span></a>`).join('')}</div></section>`;
export const HOME = '/government/ministries/';

export function loadMinistries(W) {
  const F = JSON.parse(readFileSync('data/ministries.json', 'utf8')), B = JSON.parse(readFileSync('data/ministry_budget.json', 'utf8')), by = new Map(B.ministries.map(b => [b.name, b]));
  const list = F.ministries.map(m => {
    const b = by.get(m.budget), re = m.body && new RegExp(m.body), ids = new Set(m.ids || []);
    if (!b) throw new Error('No budget line for ' + m.name);
    const xs = W.filter(e => e.ministry ? e.ministry.includes(m.slug) : ids.has(e.id) || re?.test(e.body));
    return { ...m, b, xs, open: xs.length >= F.atLeast, url: `${HOME}${m.slug}/` };
  }).sort((a, z) => z.b.total - a.b.total);
  return { list, open: list.filter(m => m.open), B };
}
// the ministry pages that are open, for the live grid of releases: { name in the press archive: address }
export const openMap = M => Object.fromEntries(M.open.flatMap(m => m.wire.map(w => [w, m.url])));
const place = m => m.open ? m.url : `/desk/releases/?from=${encodeURIComponent(m.wire[0])}`;

export function ministriesPage(M, { pageHead }) {
  const { list: L, open, B } = M, n = 5, top = L.slice(0, n), sum = top.reduce((a, m) => a + m.b.total, 0), fin = L.find(m => m.slug === 'finance'), debt = fin.b.departments.find(d => d.name === 'Interest Payments');
  const T = [...open].sort((a, z) => z.xs.length - a.xs.length), rest = L.filter(m => !m.open && m.xs.length).map(m => ({ ...m.xs[0], body: cap(m.short) })).sort((a, z) => z.date.localeCompare(a.date));
  const other = B.ministries.find(b => /^THE PRESIDENT/.test(b.name));
  return pageHead('Ministries', `Five ministries get ${pct(sum / B.total * 100)} of the Budget`, `${cap(top.slice(0, -1).map(m => m.name.toLowerCase()).join(', '))} and ${top.at(-1).name.toLowerCase()}, out of ${L.length} ministries and departments. The finance ministry’s share includes ${rs(debt.now)} of interest on old debt.`,
    T.slice(0, 4).map(m => card(m.url, m.short, rs(m.b.total), `${m.xs.length} decisions, with its budget and releases`)).join('')) +
  `<div class="wrap">${rest.length ? `<section class="xr-sec"><h2 class="col-title">The latest from other ministries</h2><p class="wr-s">The newest recorded decision of each.</p>${list(rest.slice(0, 10))}<p class="meta"><a href="/desk/decisions/">Every decision, day by day</a></p></section>` : ''}
  <section class="xr-sec">${figHead('What every ministry may spend', `Budget for ${B.year}, and the change from what each was expected to spend in ${B.before}`)}<div class="tbl-wrap"><table class="xr-table pb-fit mn-t"><thead><tr><th>Ministry</th><th class="num">₹ crore</th><th class="num">Change</th><th class="num o">Decisions</th></tr></thead><tbody>${L.map(m => { const c = (m.b.total / m.b.revised - 1) * 100; return `<tr><th scope="row"><a href="${esc(place(m))}">${esc(m.name)}</a></th><td class="num">${Math.round(m.b.total).toLocaleString('en-IN')}</td><td class="num">${Math.abs(c) < .05 ? '0%' : (c > 0 ? '+' : '') + pct(c)}</td><td class="num o">${m.xs.length || ''}</td></tr>`; }).join('')}<tr><th scope="row">President, Parliament and public service commission</th><td class="num">${Math.round(other.total).toLocaleString('en-IN')}</td><td class="num">${(c => (c > 0 ? '+' : '') + pct(c))((other.total / other.revised - 1) * 100)}</td><td class="num o"></td></tr><tr><th scope="row"><b>All</b></th><td class="num"><b>${Math.round(B.total).toLocaleString('en-IN')}</b></td><td class="num"><b>+${pct((B.total / B.ministries.reduce((a, b) => a + b.revised, 0) - 1) * 100)}</b></td><td class="num o"></td></tr></tbody></table></div>
  <p class="meta">After money the ministry gets back. A name opens the ministry’s own page, or its releases. Source: <a href="${esc(B.source)}">${esc(B.sourceName)}</a></p></section>
  ${ways([['/economy/budget/', 'Union Budget', 'How much of the year’s money has been spent so far'], ['/desk/releases/', 'Every release', 'What each ministry put out in the past two weeks'], ['/ledger/', 'Policy Ledger', 'Promises, checked against results'], ['/government/', 'Government', 'The latest big decisions']])}</div>`;
}

// what the money goes on: by department for the largest ministries, by scheme for the others
function money(m, B) {
  const say = m.say || {}, nm = x => say[x] || x.replace(/^(Department|Ministry) of /, ''), byDept = m.b.departments.length > 4;
  const rows = (byDept ? m.b.departments : m.b.departments.flatMap(d => d.items || [])).filter(x => x.now >= 1).sort((a, z) => z.now - a.now).slice(0, 8); if (rows.length < 3) return '';
  const [a, b] = rows, tie = Math.round(a.now) === Math.round(b.now), low = s => /^[A-Z][a-z]/.test(s) && !/^(Ayush|Panchayati|Northeast)/.test(s) ? s[0].toLowerCase() + s.slice(1) : s;
  const say1 = tie ? `${nm(a.name)} and ${low(nm(b.name))} get the most, ${rs(a.now)} each` : a.now / m.b.total > .4 ? `${nm(a.name)}: ${pct(a.now / m.b.total * 100)} of the ${low(m.short)}’s money` : `${nm(a.name)} gets the most, ${rs(a.now)}`;
  return `<section class="xr-sec" id="money">${figHead(say1, `${byDept ? 'What each part of the ministry may spend' : 'The largest items in its budget'}, ${B.year}`)}${bars(rows.map(r => ({ n: nm(r.name), u: B.source, v: r.now, t: rs(r.now) })))}<p class="meta">Source: <a href="${esc(B.source)}">${esc(B.sourceName)}</a>. <a href="${HOME}">What every ministry may spend</a></p></section>`;
}
export function ministryPage(m, { M, ledger, events, today, pageHead }) {
  const { B } = M, x = lead(m.xs.filter(e => e.big)) || m.xs[0], c = (m.b.total / m.b.revised - 1) * 100, first = m.xs.at(-1).date;
  const limit = new Date(Date.parse(today) + 62 * 864e5).toISOString().slice(0, 10), seen = new Set();
  const soon = [
    ...m.xs.filter(e => e.starts > today).map(e => ({ d: e.starts, t: 'Starts: ' + e.what, u: e.source, s: e.sourceName })),
    ...events.filter(e => (m.calendar || []).includes(e.body) && e.date > today && e.date <= limit && !seen.has(e.name) && seen.add(e.name)).map(e => ({ d: e.date, t: `${e.name}${e.ref ? ` for ${e.ref}` : ''}`, u: e.url, s: 'The figures so far', usual: e.kind === 'usual' })),
    ...ledger.items.filter(i => (m.promises || []).includes(i.id) && i.nextCheck > today).map(i => ({ d: i.nextCheck, t: `A promise to check: ${i.title}`, u: `/ledger/#${i.id}`, s: 'What was promised' }))].sort((a, z) => a.d.localeCompare(z.d));
  const next = soon[0];
  return pageHead(m.name, `${cap(m.short)}: ${x.what}`, `${dayY(x.date)}. ${x.who ? 'Who it affects: ' + esc(x.who) : 'The latest big decision.'}`,
    card('#money', `Budget, ${B.year}`, rs(m.b.total), `${pct(m.b.total / B.total * 100)} of everything the Centre may spend`) + card('#money', 'Change in a year', `${c > 0 ? '+' : ''}${pct(c)}`, `against what it was expected to spend in ${B.before}`) + card('#decided', 'Decisions recorded', String(m.xs.length), `since ${monY(first)}`) + (next ? card('#watch', 'Next date', day(next.d), next.t.replace(/^(Starts|A promise to check): .*/, (_, k) => k === 'Starts' ? 'a decision starts' : 'a promise to check')) : '')) +
  `<div class="wrap"><section class="xr-sec" id="decided"><h2 class="col-title">What was decided</h2>${list(m.xs.slice(0, 20))}<p class="meta"><a href="/desk/decisions/">Every decision in India, day by day</a></p></section>
  ${money(m, B)}
  ${soon.length ? `<section class="xr-sec" id="watch"><h2 class="col-title">What to watch</h2><div class="tm dw-tm"><ol>${soon.slice(0, 8).map(e => `<li><time datetime="${e.d}">${e.d.slice(0, 4) === today.slice(0, 4) ? day(e.d) : dayY(e.d)}</time><div><h3>${esc(e.t)}</h3>${e.usual ? '<p>The usual day; it can move.</p>' : ''}</div><a class="tm-s" href="${esc(e.u)}">${esc(e.s)}</a></li>`).join('')}</ol></div></section>` : ''}
  <section class="xr-sec"><h2 class="col-title">Its latest releases</h2><p class="wr-s">Everything it put out, in its own words, newest first.</p><div class="wr" data-wire-from="${esc(JSON.stringify(m.wire))}"><p><a href="/desk/releases/?from=${encodeURIComponent(m.wire[0])}">Read them all</a></p></div><script src="/wire.js" defer></script></section>
  ${ways([...(m.next || []), ...M.open.filter(o => o !== m).slice(0, 2).map(o => [o.url, cap(o.short), `${o.xs.length} decisions and a budget of ${rs(o.b.total)}`]), [HOME, 'All ministries', 'What each one decided, and what it may spend']])}</div>`;
}
