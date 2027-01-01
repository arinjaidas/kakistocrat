// Parliament: every government bill since the June 2024 election, where it stands, how long it was debated, and the counted votes.
// data/public/parliament.json is fetched on weekdays (scripts/parliament.py); data/parliament.json holds votes and plain descriptions, by hand.
// The headline and every figure are worked out at each build. Never type one here.
import { readFileSync } from 'node:fs';
import { esc, figHead } from './charts.mjs';
import { list } from './watch.mjs';
const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const day = d => `${+d.slice(8)} ${ML[+d.slice(5, 7) - 1]}`, dayY = d => `${day(d)} ${d.slice(0, 4)}`, monY = d => `${ML[+d.slice(5, 7) - 1]} ${d.slice(0, 4)}`;
const num = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`, WORD = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'], word = n => WORD[n] || String(n), cap = s => s[0].toUpperCase() + s.slice(1);
const time = m => m < 60 ? num(m, 'minute') : `${num(Math.floor(m / 60), 'hour')}${m % 60 ? ` ${m % 60} min` : ''}`, hm = m => m == null ? '' : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')}`;
const card = (u, l, v, c) => `<a class="mk-card" href="${u}"><span class="lbl">${esc(l)}</span><span class="v">${v}</span><span class="c">${esc(c)}</span></a>`;
const ways = xs => `<section class="xr-sec"><h2 class="col-title">Go next</h2><div class="calc">${xs.map(([u, t, d]) => `<a href="${u}"><b>${esc(t)}</b><span>${esc(d)}</span></a>`).join('')}</div></section>`;
const HOUSE = { LS: 'Lok Sabha', RS: 'Rajya Sabha' };
export const PAR_HOME = '/government/parliament/';
const LIST = 'https://sansad.in/ls/legislation/bills', PRS = 'https://prsindia.org/sessiontrack';
const SRC = `Source: <a href="${LIST}">Parliament’s list of bills</a>`;

export function loadParliament() {
  const D = JSON.parse(readFileSync('data/public/parliament.json', 'utf8')), N = JSON.parse(readFileSync('data/parliament.json', 'utf8'));
  const bills = D.bills.map(b => {
    const both = b.ls && b.rs, done = !!(both || b.assent), one = !done && (b.ls ? 'LS' : b.rs ? 'RS' : null), passed = done ? [b.ls, b.rs].filter(Boolean).sort().at(-1) : null;
    return { ...b, plain: N.plain[b.id] || (/Appropriation/.test(b.name) ? 'Lets the government draw the money Parliament has voted for' : /^Finance /.test(b.name) ? 'Puts the tax changes in the Budget into law' : undefined), one, passed, stage: b.end ? 'end' : b.assent ? 'law' : done ? 'signing' : 'waiting' };
  });
  const by = new Map(bills.map(b => [b.id, b])), last = D.sessions.at(-1);
  const waiting = bills.filter(b => b.stage === 'waiting').sort((a, z) => !!z.one - !!a.one || !!z.report - !!a.report || z.intro.localeCompare(a.intro));
  const passed = bills.filter(b => b.passed).sort((a, z) => z.passed.localeCompare(a.passed));
  return { ...D, bills, last, waiting, passed, session: passed.filter(b => b.passed >= last.from && b.passed <= last.to), votes: N.votes.filter(v => by.has(v.bill)).sort((a, z) => z.date.localeCompare(a.date)) };
}
const where = b => b.one ? `Passed by the ${HOUSE[b.one]} on ${dayY(b[b.one.toLowerCase()])}. The ${HOUSE[b.one === 'LS' ? 'RS' : 'LS']} has yet to vote.`
  : b.report ? `A committee studied it and reported on ${dayY(b.report)}. Neither House has passed it.`
  : b.sent ? `With a committee since ${dayY(b.sent)}.` : 'Introduced. No committee and no vote so far.';
export const waitingList = xs => `<div class="tm dw-tm wt"><ol>${xs.map(b => `<li><time datetime="${b.intro}">${dayY(b.intro)}</time><div><h3>${esc(b.plain || b.name)}</h3><p class="wt-w">${esc(where(b))}</p>${b.plain ? `<p class="dw-by">${esc(b.name)}</p>` : ''}</div><a class="tm-s" href="${esc(b.prs || b.text || LIST)}">${b.prs ? 'Summary by PRS' : 'Text of the bill'}</a></li>`).join('')}</ol></div>`;

// hours in the Lok Sabha for the bills passed in the year to the last sitting; bills debated together are one bar
function debate(P) {
  const from = new Date(Date.parse(P.last.to) - 365 * 864e5).toISOString().slice(0, 10), B = P.passed.filter(b => b.passed > from && b.lsMin != null), g = new Map();
  for (const b of B) { const k = b.together ? `${b.ls}-${b.lsMin}` : b.id; g.set(k, [...(g.get(k) || []), b]); }
  const rows = [...g.values()].map(xs => { const b = xs.at(-1); return { n: b.name.replace(/,? Bill, \d{4}$/, '') + (xs.length > 1 ? `, and ${num(xs.length - 1, 'bill')} debated with it` : ''), v: b.lsMin, k: xs.length, u: b.text || LIST }; }).sort((a, z) => z.v - a.v);
  const S = B.filter(b => b.lsMin <= 15), rs = S.map(b => b.rsMin).filter(m => m != null).sort((a, z) => a - z);
  return { B, rows, short: S.length, rs, from: B.map(b => b.passed).sort()[0] };
}
const law = b => b.stage === 'law' ? `Law since ${dayY(b.assent)}` : 'No signing date listed yet';
const table = xs => `<div class="tbl-wrap"><table class="xr-table pb-fit pl-t"><thead><tr><th>Bill</th><th>Passed by both</th><th class="num o">Lok Sabha debate</th><th class="num o">Rajya Sabha debate</th></tr></thead><tbody>${xs.map(b => `<tr><th scope="row"><a href="${esc(b.text || LIST)}">${esc(b.plain || b.name)}</a>${b.plain ? `<small>${esc(b.name)}</small>` : ''}</th><td>${dayY(b.passed)}<small>${law(b)}</small></td><td class="num o">${hm(b.lsMin)}</td><td class="num o">${hm(b.rsMin)}</td></tr>`).join('')}</tbody></table></div>`;

export function parliamentPage(P, { W, today, pageHead }) {
  const { last: S, session, waiting, passed, votes } = P, now = today <= S.to, H = debate(P), sign = passed.filter(b => b.stage === 'signing');
  const span = S.from.slice(0, 7) === S.to.slice(0, 7) ? `${+S.from.slice(8)} to ${dayY(S.to)}` : `${day(S.from)} to ${dayY(S.to)}`;
  const head = session.length ? `Parliament passed ${num(session.length, 'bill')} in its ${now ? 'present' : 'last'} session, and ${waiting.length} are waiting` : `${waiting.length} bills are waiting in Parliament`;
  const year = H.from ? passed.filter(b => b.passed >= H.from) : passed.slice(0, 20), older = passed.filter(b => !year.includes(b)), ended = P.bills.filter(b => b.stage === 'end');
  const D = W.filter(e => e.by === 'parliament');
  const need = v => v.special ? Math.ceil((v.yes + v.no) * 2 / 3) : Math.floor((v.yes + v.no) / 2) + 1, lost = votes.find(v => v.result === 'Voted down');
  const report = waiting.filter(b => b.report).length, sent = waiting.filter(b => b.sent && !b.report && !b.one).length;
  return pageHead('Parliament', head, `The session ${now ? 'began' : 'ran'} ${now ? 'on ' + dayY(S.from) : 'from ' + span}, with ${word(S.days)} ${S.days === 1 ? 'day' : 'days'} of sittings${now ? ' so far' : ''}.${sent ? ` ${cap(word(sent))} of the waiting bills are with committees.` : ''}`,
    card('#waiting', 'Waiting', String(waiting.length), 'government bills not yet passed by both Houses') + card('#passed', 'Passed, signing date not listed', String(sign.length), 'a bill becomes law when the President signs it') + (H.B.length ? card('#debate', 'Passed in 15 minutes or less', `${H.short} of ${H.B.length}`, `bills in the Lok Sabha since ${monY(H.from)}`) : '') + card('#passed', 'Became law', String(P.bills.filter(b => b.stage === 'law').length), 'government bills since the June 2024 election')) +
  `<div class="wrap">${D.length ? `<section class="xr-sec" id="decided"><h2 class="col-title">What Parliament decided</h2>${list(D.slice(0, 8))}<p class="meta"><a href="/desk/decisions/?by=parliament">Every entry for Parliament</a></p></section>` : ''}
  ${H.rows.length > 4 ? `<section class="xr-sec" id="debate">${figHead(`${H.short} of ${H.B.length} bills passed the Lok Sabha after 15 minutes or less`, `Time the Lok Sabha spent on each bill that both Houses passed since ${monY(H.from)}`)}<div class="dw-bars pl-b">${H.rows.map(r => `<a href="${esc(r.u)}"><span>${esc(r.n)}</span><i style="width:${Math.max(.4, r.v / H.rows[0].v * 100).toFixed(1)}%"></i><b>${time(r.v)}</b></a>`).join('')}</div>${H.rs.length > 1 ? `<p class="wr-s" style="margin-top:16px">The Rajya Sabha spent between ${time(H.rs[0])} and ${time(H.rs.at(-1))} on each of those ${H.short}.</p>` : ''}<p class="meta">Work in committees is not in these bars. Budget and spending bills are left out, because their debate is not timed in this source. Source: <a href="${PRS}">PRS Legislative Research</a></p></section>` : ''}
  <section class="xr-sec" id="waiting"><h2 class="col-title">What to watch: ${num(waiting.length, 'bill')} waiting</h2><p class="wr-s">Government bills since June 2024, with the date each was introduced.${report ? ` Committees have finished with ${word(report)} of them.` : ''}</p>${waitingList(waiting)}<p class="meta">${SRC}, and <a href="https://prsindia.org/billtrack">PRS</a> for committees. Checked ${dayY(P.checked)}.</p></section>
  ${votes.length ? `<section class="xr-sec" id="votes">${figHead(lost ? `A bill with ${lost.yes} votes for and ${lost.no} against still failed` : 'How the counted votes went', 'Counted votes on whole bills since June 2024. Changing the Constitution takes two-thirds of those voting.')}<div class="tbl-wrap"><table class="xr-table pb-fit pl-t"><thead><tr><th>Bill</th><th class="num">For</th><th class="num">Against</th><th class="num">Needed</th></tr></thead><tbody>${votes.map(v => `<tr><th scope="row"><a href="${esc(v.source)}">${esc(v.what)}</a><small>${HOUSE[v.house]}, ${dayY(v.date)}. ${esc(v.result)}</small></th><td class="num">${v.yes}</td><td class="num">${v.no}</td><td class="num">${need(v)}</td></tr>`).join('')}</tbody></table></div><p class="meta">Only votes with a published official count are here; a bill can also pass by voice, with no count. Changes to the Constitution also need more than half of all members of the House. Source: Akashvani, the public broadcaster. Each name opens its report.</p></section>` : ''}
  <section class="xr-sec" id="passed"><h2 class="col-title">Passed by both Houses since ${monY(year.at(-1).passed)}</h2>${table(year)}<p class="meta">${SRC}. Debate times: <a href="${PRS}">PRS</a>; bills debated together show the same time. Each name opens the bill’s official text.</p>
  ${older.length ? `<details class="more-info"><summary>Passed earlier, since June 2024: ${num(older.length, 'bill')}</summary>${table(older)}</details>` : ''}${ended.length ? `<details class="more-info"><summary>Withdrawn or voted down: ${num(ended.length, 'bill')}</summary><div class="tbl-wrap"><table class="xr-table pb-fit pl-t"><tbody>${ended.map(b => `<tr><th scope="row"><a href="${esc(b.text || LIST)}">${esc(b.name)}</a></th><td>${b.end === 'Negatived' ? 'Voted down' : b.end}<small>Introduced ${dayY(b.intro)}</small></td></tr>`).join('')}</tbody></table></div></details>` : ''}</section>
  ${ways([['/government/ministries/', 'Ministries', 'What each one decided, and what it may spend'], ['/economy/budget/', 'Union Budget', 'How much of the year’s money has been spent so far'], ['/ledger/', 'Policy Ledger', 'Promises, checked against results'], ['/government/', 'Government', 'The latest big decisions']])}</div>`;
}
