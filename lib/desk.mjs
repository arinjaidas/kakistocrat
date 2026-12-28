// The Desk, version 4. Four pages from one saved snapshot per trading day (data/desk/<date>.json):
// Today (what moved, how unusual that was, where the economy stands, what is next), each past day, each week, and the year at a glance.
// Every sentence is assembled from the numbers; nothing here is opinion.
import { paperOf } from './pictures.mjs';
import { esc } from './charts.mjs';

const LINES = [
  ['nse-nifty-50', 'Nifty 50', 'India'], ['nse-nifty-bank', 'Bank Nifty', 'India'], ['nse-nifty-midcap-100', 'Nifty Midcap 100', 'India'], ['nse-india-vix', 'India VIX', 'India'],
  ['nifty50-pe', 'Nifty 50 P/E', 'India'], ['fx-usdinr', 'Rupee per dollar', 'Money'], ['fred-dcoilbrenteu', 'Brent crude', 'World'],
  ['fred-dgs10', 'US 10-year Treasury', 'World'], ['fred-dtwexbgs', 'Broad dollar index', 'World'], ['fx-usdcny', 'Yuan per dollar', 'World'], ['crypto-bitcoin', 'Bitcoin', 'World'],
  ['pw-strait-of-hormuz', 'Ships through Hormuz', 'World'], ['rbi-fx-total', 'India’s FX reserves', 'Money'], ['rbi-call', 'Call money rate', 'Money'], ['rbi-fwd3m', '3-month forward premium', 'Money'], ['fbil-par-10', '10-year bond yield', 'Money'],
];
const MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const longDate = d => { const [y, m, dd] = d.split('-'); return `${+dd} ${MON[+m - 1]} ${y}`; };
const dm = d => `${+d.slice(8, 10)} ${MON[+d.slice(5, 7) - 1].slice(0, 3)}`;
const wd = d => ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][new Date(d + 'T00:00:00Z').getUTCDay()];
const isRate = c => /%/.test(c.unit || '') || c.rate;

export function deskSnapshot({ SD, byId, unusual, tape, articles, events, date, prevDate }) {
  const at = (id, back) => { const s = SD[id]; if (!s) return null; let i = s.d.length - 1; while (i >= 0 && s.d[i] > date) i--; const j = i - back; return j >= 0 && i >= 0 ? s.v[j] : null; };
  const lastDate = id => { const s = SD[id]; if (!s) return null; let i = s.d.length - 1; while (i >= 0 && s.d[i] > date) i--; return s.d[i]; };
  const ytd = id => { const s = SD[id]; if (!s) return null; const y0 = s.d.findLastIndex(d => d < date.slice(0, 4) + '-01-01'); return y0 >= 0 ? s.v[y0] : null; };
  const lines = LINES.filter(([id]) => byId[id] && SD[id]).map(([id, label, sec]) => {
    const c = byId[id], wk = c.freq === 'weekly' ? 1 : 5, mo = c.freq === 'weekly' ? 4 : 21, last = at(id, 0), rate = isRate(c);
    const ch = (b) => b == null || last == null ? null : rate ? +(last - b).toFixed(3) : +((last / b - 1) * 100).toFixed(2);
    const s = SD[id]; let i = s.d.length - 1; while (i >= 0 && s.d[i] > date) i--;
    return { id, label, sec, unit: c.unit, freq: c.freq, rate, date: lastDate(id), last, d1: ch(at(id, 1)), w1: ch(at(id, wk)), m1: ch(at(id, mo)), ytd: ch(ytd(id)), spark: s.v.slice(Math.max(0, i - 65), i + 1) };
  });
  const fresh = tape?.indicators?.filter(t => t.latest?.released && t.latest.released > (prevDate || '0') && t.latest.released <= date) || [];
  const releases = fresh.map(t => ({ id: t.id, label: t.label, period: t.latest.period, value: t.latest.value, prev: t.previous?.value, unit: t.unit, released: t.latest.released, context: t.context || '' }));
  const ahead = (tape?.indicators || []).filter(t => t.next?.date && t.next.date > date && !/trading session/i.test(t.next.what)).map(t => ({ date: t.next.date, what: t.next.what })).sort((a, b) => a.date.localeCompare(b.date)).slice(0, 6);
  const arts = articles.filter(a => a.date.slice(0, 10) <= date && a.date.slice(0, 10) > (prevDate || date)).slice(0, 8).map(a => ({ title: a.title, url: a.url, date: a.date.slice(0, 10) }));
  const ev = (events || []).filter(e => e.date > (prevDate || date) && e.date <= date).map(e => ({ date: e.date, label: e.label }));
  const moves = (unusual || []).filter(u => u.date > (prevDate || '0') || u.date === date).slice(0, 6);
  return { date, prevDate, lines, releases, ahead, articles: arts, events: ev, moves };
}

// ---------------------------------------------------------------- the markets shown, in reading order
const SHOW = [['nse-nifty-50', 'Nifty 50', '50 biggest companies'], ['nse-nifty-bank', 'Bank Nifty', 'Banks'], ['nse-nifty-midcap-100', 'Midcap 100', 'Mid-sized companies'], ['fx-usdinr', 'Dollar in rupees', 'Up means a weaker rupee'], ['fbil-par-10', '10-year bond yield', 'What India pays to borrow'], ['fred-dcoilbrenteu', 'Brent crude', 'Dollars a barrel'], ['fred-dgs10', 'US 10-year yield', 'The world’s benchmark rate'], ['fx-usdcny', 'Dollar in yuan', 'China’s currency']];
const PRICE = /^nse-|brent/;
const num = (v, l) => v == null ? '—' : /%/.test(l.unit || '') ? v.toFixed(2) + '%' : v >= 1000 ? Math.round(v).toLocaleString('en-IN') : v.toFixed(2);
const chg = (v, l) => v == null ? '—' : Math.abs(v) < (l.rate ? .005 : .05) ? (l.rate ? '0.00 pts' : '0.0%') : l.rate ? `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(2)} pts` : `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0)}%`;
const cls = (v, id) => !PRICE.test(id) || Math.abs(v || 0) < 0.05 ? '' : v > 0 ? 'up' : 'dn';

// today's move against the last 250 daily moves of the same series
function usual(id, date, SD, rate, step = 1) {
  const s = SD[id]; if (!s) return null; const i = s.d.findLastIndex(d => d <= date); if (i < 60) return null;
  const mv = []; for (let k = Math.max(step, i - 250); k <= i; k++) { const a = s.v[k - step], b = s.v[k]; if (a != null && b != null) mv.push(rate ? b - a : (b / a - 1) * 100); }
  const now = mv.pop(), n = mv.length; if (n < 50) return null; const sd = Math.sqrt(mv.reduce((t, x) => t + x * x, 0) / n);
  return { now, mv, sd, z: sd ? now / sd : 0, share: mv.filter(x => Math.abs(x) < Math.abs(now)).length / n };
}
function strip(u) { // one faint tick per trading day of the past year; the marker is today
  const W = 260, H = 30, m = 3.2, x = z => W / 2 + Math.max(-m, Math.min(m, z)) / m * (W / 2 - 7);
  return `<svg class="dk-strip" viewBox="0 0 ${W} ${H}" role="img" aria-label="Bigger than ${Math.round(u.share * 100)}% of the past year’s daily moves"><line x1="${W / 2}" x2="${W / 2}" y1="1" y2="${H - 1}" class="z"/><path d="${u.mv.map(v => `M${x(v / u.sd).toFixed(1)},8V22`).join('')}" class="t"/><path d="M${x(u.z).toFixed(1)},2V28" class="n"/><circle cx="${x(u.z).toFixed(1)}" cy="15" r="5.5" class="n"/></svg>`;
}
const sizeWord = p => p >= .97 ? 'One of the year’s biggest' : p >= .85 ? 'A big day' : p >= .5 ? 'Ordinary' : 'Barely moved';

// The headline: what the Nifty did, then whatever else stands out most.
const V = v => Math.abs(v) >= 10 ? Math.abs(v).toFixed(0) : Math.abs(v).toFixed(1);
const PHRASE = { 'fx-usdinr': v => `the rupee ${v > 0 ? 'lost' : 'gained'} ${V(v)}% in a week`, 'fred-dcoilbrenteu': v => `oil is ${v > 0 ? 'up' : 'down'} ${V(v)}% in a week`, 'nse-nifty-bank': v => `banks are ${v > 0 ? 'up' : 'down'} ${V(v)}% in a week`, 'nse-nifty-midcap-100': v => `mid-sized companies are ${v > 0 ? 'up' : 'down'} ${V(v)}% in a week`, 'fbil-par-10': v => `India’s 10-year yield is ${v > 0 ? 'up' : 'down'} ${Math.abs(v).toFixed(2)} points in a week`, 'fred-dgs10': v => `US yields are ${v > 0 ? 'up' : 'down'} ${Math.abs(v).toFixed(2)} points in a week` };
export function headline(S, SD, noun = 'Nifty') {
  const L = Object.fromEntries(S.lines.map(l => [l.id, l])), n = L['nse-nifty-50'], a = n?.d1 == null ? 'Markets were closed' : Math.abs(n.d1) < 0.15 ? `The ${noun} barely moved` : `The ${noun} ${n.d1 > 0 ? 'rose' : 'fell'} ${V(n.d1)}%`;
  const c = Object.keys(PHRASE).map(id => { const l = L[id]; if (!l || l.w1 == null) return null; const u = usual(id, S.date, SD, l.rate, 5); return u && Math.abs(u.z) >= 1.2 ? { id, z: Math.abs(u.z), v: l.w1 } : null; }).filter(Boolean).sort((p, q) => q.z - p.z)[0];
  const same = c && n?.d1 != null && Math.sign(c.v) === Math.sign(n.d1);
  return c ? `${a} ${same ? 'and' : 'and'} ${PHRASE[c.id](c.v)}` : n?.w1 != null && Math.abs(n.w1) >= 0.5 ? `${a}, and is ${n.w1 > 0 ? 'up' : 'down'} ${V(n.w1)}% on the week` : a;
}
function markets(S, SD, link) {
  const L = Object.fromEntries(S.lines.map(l => [l.id, l]));
  const rows = SHOW.filter(([id]) => L[id]?.last != null).map(([id, name, sub]) => { const l = L[id], u = usual(id, S.date, SD, l.rate), late = l.date && l.date < S.date;
    return `<tr><th scope="row"><a href="${link(id)}">${name}</a><small>${late ? `As of ${dm(l.date)}` : sub}</small></th><td class="v">${num(l.last, l)}</td><td class="${cls(l.d1, id)}"><b>${chg(l.d1, l)}</b></td><td class="s">${u ? strip(u) : ''}</td><td class="w">${u ? sizeWord(u.share) : ''}<small>${u ? `bigger than ${Math.round(u.share * 100)}% of days` : ''}</small></td><td class="o ${cls(l.w1, id)}">${chg(l.w1, l)}</td><td class="o ${cls(l.ytd, id)}">${chg(l.ytd, l)}</td></tr>`; }).join('');
  return `<section class="dk-s"><h2>How big was the day?</h2><p class="dk-i">Each line is one trading day of the past year: left is a fall, right is a rise. The dot is the latest.</p><div class="tbl-wrap"><table class="dk-m"><thead><tr><th></th><th>Close</th><th>Day</th><th>Against the past year</th><th></th><th class="o">Week</th><th class="o">This year</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
}
function days(snaps, cur) { // the last 30 sessions as bars, each a link
  const x = snaps.slice(0, 30).reverse().map(s => ({ d: s.date, v: s.lines.find(l => l.id === 'nse-nifty-50')?.d1 ?? 0 })), m = Math.max(1, ...x.map(k => Math.abs(k.v)));
  return `<section class="dk-s"><h2>The last ${x.length} sessions</h2><div class="dk-days">${x.map(k => `<a href="/desk/${k.d}/" class="${k.v >= 0 ? 'p' : 'q'}"${k.d === cur ? ' aria-current="page"' : ''} title="${esc(longDate(k.d))}: Nifty ${chg(k.v, {})}"><i style="height:${Math.max(3, Math.abs(k.v) / m * 46).toFixed(0)}px"></i><span class="sr">${esc(longDate(k.d))}, ${chg(k.v, {})}</span></a>`).join('')}</div><p class="meta">The Nifty 50’s daily change. Choose a bar to open that day, or see <a href="/desk/archive/">every day</a>.</p></section>`;
}
const rel = r => !/^(inr|nifty|brent|g10)$/.test(r.id);
const released = rs => rs.map(r => `<li><a href="${{ cpi: '/economy/prices/', repo: '/economy/rates/' }[r.id] || '/economy/'}">${esc(r.label)}<em>${esc(String(r.period).replace(/^(Close|Around), /, ''))}</em></a><b>${Number(r.value).toFixed(2)}${esc(r.unit)}${r.prev != null ? `<em>was ${Number(r.prev).toFixed(2)}${esc(r.unit)}</em>` : ''}</b></li>`).join('');
const list = (h, items, more = '') => items ? `<section class="dk-s"><h2>${h}</h2><ul class="dk-l">${items}</ul>${more}</section>` : '';
const arts = A => A.map(a => `<li><a href="${esc(a.url)}">${esc(a.title)}<em>${esc(dm(a.date))}</em></a></li>`).join('');

// every article of the week, newest first; the Saturday special leads once it is out.
// While the new week has fewer than three, last week's are listed below it.
const mondayOf = d => { const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() - (t.getUTCDay() + 6) % 7); return t.toISOString().slice(0, 10); };
const plus = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10);
export function weekArticles(articles, now, cover = () => '') {
  const rank = a => a.special ? 2 : a.minutes < 3 ? 0 : 1; // the Sunday email and short notices go last
  const w = mondayOf(now), pick = a => articles.filter(x => x.date.slice(0, 10) >= a && x.date.slice(0, 10) <= plus(a, 6)).sort((x, y) => rank(y) - rank(x) || y.date.localeCompare(x.date));
  const cur = pick(w), last = pick(plus(w, -7));
  const when = a => `${wd(a.date.slice(0, 10))}, ${dm(a.date.slice(0, 10))}`, label = a => a.special ? 'Saturday special' : a.format === 'Explainer' ? 'Explainer' : a.series?.[0]?.name || '';
  const meta = a => `<em>${[label(a), when(a), `${a.minutes} min read`].filter(Boolean).map(esc).join(', ')}</em>`;
  const block = (h, L, from) => { if (!L.length) return ''; const [a, ...rest] = L;
    return `<section class="dk-s dk-art"><h2>${h}</h2><p class="dk-i">${dm(from)} to ${dm(plus(from, 6))}</p><div class="dk-aw${rest.length ? '' : ' one'}"><a class="dk-lead" style="--bg:${paperOf(a).bg};--fg:${paperOf(a).fg}" href="${esc(a.url)}"><span class="dk-lt"><b>${esc(a.title)}</b><span>${esc(a.excerpt || '')}</span>${meta(a)}</span>${cover(a)}</a>${rest.length ? `<div>${rest.map(x => `<a class="dk-a" href="${esc(x.url)}">${cover(x)}<span><b>${esc(x.title)}</b>${meta(x)}</span></a>`).join('')}</div>` : ''}</div></section>`; };
  return block('This week’s articles', cur, w) + (cur.length < 3 ? block('Last week’s articles', last, plus(w, -7)) : '');
}

export function deskPage(S, { pageHead, snaps, SD, link, today, events = [], scoreboard = '', week = '' }) {
  const i = snaps.findIndex(x => x.date === S.date), prev = snaps[i + 1], next = snaps[i - 1], R = S.releases.filter(rel);
  const right = today
    ? list('Next up', events.map(e => `<li><a href="${esc(e.url || '/desk/calendar/')}">${esc(e.name)}${e.ref ? `<em>${esc(e.ref)}</em>` : ''}</a><b>${esc(dm(e.date))}</b></li>`).join(''), '<a class="go" href="/desk/calendar/">Full calendar</a>') + list('Just released', released(R))
    : list('Released that day', released(R)) + list('On the record', S.events.map(e => `<li><span>${esc(e.label)}<em>${esc(longDate(e.date))}</em></span></li>`).join('')) + list('Published', arts(S.articles));
  return pageHead(`${wd(S.date)}, ${longDate(S.date)}`, headline(S, SD), today ? 'The week’s articles, what moved in the markets, and where India’s economy stands.' : 'What moved that day, and how unusual it was.') + `<div class="wrap dk4">
  ${today ? '' : `<nav class="dk-nav">${prev ? `<a href="/desk/${prev.date}/">Previous: ${esc(longDate(prev.date))}</a>` : '<span></span>'}${next ? `<a href="/desk/${next.date}/">Next: ${esc(longDate(next.date))}</a>` : ''}</nav>`}
  ${today ? week : ''}<div class="dk-two${right ? '' : ' one'}"><div>${markets(S, SD, link)}${days(today ? snaps : snaps.slice(Math.max(0, i - 8)), S.date)}</div>${right ? `<aside>${right}</aside>` : ''}</div>${scoreboard}</div>`;
}

// ---------------------------------------------------------------- where the economy stands
// rows: { group, label, href, v, was, per, note, tone, spark } built in build.mjs from the site's own series
export function scoreboardHTML(groups) {
  const sp = v => { const s = v.slice(-36), lo = Math.min(...s), hi = Math.max(...s), W = 120, H = 30; return `<svg viewBox="0 0 ${W} ${H}" aria-hidden="true"><path d="${s.map((x, i) => `${i ? 'L' : 'M'}${(3 + i / Math.max(1, s.length - 1) * (W - 10)).toFixed(1)},${(H - 5 - (hi === lo ? .5 : (x - lo) / (hi - lo)) * (H - 10)).toFixed(1)}`).join('')}"/><circle cx="${W - 7}" cy="${(H - 5 - (hi === lo ? .5 : (s.at(-1) - lo) / (hi - lo)) * (H - 10)).toFixed(1)}" r="2.8"/></svg>`; };
  return `<section class="dk-s dk-board"><h2>Where India stands</h2><p class="dk-i">The latest reading of each number that matters, what it was before, and what to hold it against.</p><div class="dk-g">${groups.filter(g => g.rows.length).map(g => `<div><h3>${esc(g.name)}</h3>${g.rows.map(r => `<a href="${r.href}"><span class="n">${esc(r.label)}<em>${esc(r.per)}</em></span><span class="v">${esc(r.v)}<em>${r.was ? `was ${esc(r.was)}` : ''}</em></span><span class="g">${sp(r.spark)}</span><span class="x">${esc(r.note || '')}</span></a>`).join('')}</div>`).join('')}</div></section>`;
}

// ---------------------------------------------------------------- weeks
export const weekOf = d => { const t = new Date(d + 'T00:00:00Z'), n = (t.getUTCDay() + 6) % 7; t.setUTCDate(t.getUTCDate() - n); return t.toISOString().slice(0, 10); };
const addDays = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10);
export function weekPage(w, ctx) {
  const { weeks, snaps, SD, pageHead, articles, link, events, current, evs } = ctx, end = addDays(w, 6), S = snaps.filter(s => s.date >= w && s.date <= end), L = S[0], first = S.at(-1), i = weeks.indexOf(w);
  const before = id => { const s = SD[id]; if (!s) return null; const k = s.d.findLastIndex(d => d < w); return k >= 0 ? s.v[k] : null; };
  const rows = SHOW.map(([id, name]) => { const l = L.lines.find(x => x.id === id); if (!l || l.last == null || before(id) == null || (l.date || '') < w) return null; const b = before(id), v = l.rate ? l.last - b : (l.last / b - 1) * 100, u = usual(id, L.date, SD, l.rate, 5); return { id, name, l, v, sd: u?.sd || 0, mv: u?.mv || [], share: u ? u.mv.filter(x => Math.abs(x) < Math.abs(v)).length / u.mv.length : null }; }).filter(Boolean);
  const n = rows.find(r => r.id === 'nse-nifty-50'), big = rows.filter(r => r.id !== 'nse-nifty-50' && r.sd).sort((a, b) => Math.abs(b.v / b.sd) - Math.abs(a.v / a.sd))[0];
  const word = { 'fx-usdinr': v => `the rupee ${v > 0 ? 'lost' : 'gained'} ${V(v)}%`, 'fred-dcoilbrenteu': v => `oil ${v > 0 ? 'rose' : 'fell'} ${V(v)}%`, 'nse-nifty-bank': v => `banks ${v > 0 ? 'rose' : 'fell'} ${V(v)}%`, 'nse-nifty-midcap-100': v => `mid-sized companies ${v > 0 ? 'rose' : 'fell'} ${V(v)}%`, 'fbil-par-10': v => `India’s 10-year yield ${v > 0 ? 'rose' : 'fell'} ${Math.abs(v).toFixed(2)} points`, 'fred-dgs10': v => `US yields ${v > 0 ? 'rose' : 'fell'} ${Math.abs(v).toFixed(2)} points`, 'fx-usdcny': v => `the yuan ${v > 0 ? 'lost' : 'gained'} ${V(v)}%` };
  const title = n ? `The Nifty ${Math.abs(n.v) < 0.3 ? 'ended the week where it began' : `${n.v > 0 ? 'gained' : 'lost'} ${V(n.v)}%`}${big && Math.abs(big.v / big.sd) >= 0.8 ? ` and ${word[big.id](big.v)}` : ''}` : 'The week';
  const seen = new Set(), R = S.flatMap(s => s.releases).filter(r => rel(r) && !seen.has(r.id + r.period) && seen.add(r.id + r.period)), A = articles.filter(a => a.date.slice(0, 10) >= w && a.date.slice(0, 10) <= end), E = (evs || []).filter(e => e.date >= w && e.date <= end);
  const m = Math.max(...rows.map(r => r.sd ? Math.abs(r.v / r.sd) : 0), 2);
  const bars = rows.map(r => { const z = r.sd ? r.v / r.sd / m * 50 : 0; return `<a href="${link(r.id)}"><span>${r.name}</span><i><b class="${cls(r.v, r.id) || 'nu'}" style="${z >= 0 ? `left:50%;width:${z.toFixed(1)}%` : `left:${(50 + z).toFixed(1)}%;width:${(-z).toFixed(1)}%`}"></b></i><strong>${chg(+r.v.toFixed(2), r.l)}</strong><em>${r.share != null ? sizeWord(r.share).replace('A big day', 'A big week').replace('year’s biggest', 'year’s biggest weeks') : ''}</em></a>`; }).join('');
  return { title, html: pageHead(`Week of ${longDate(w)}`, title, current ? 'What moved this week, what came out, and what is next. It fills in through the week.' : `${longDate(first.date)} to ${longDate(L.date)}.`) + `<div class="wrap dk4"><nav class="dk-nav">${weeks[i + 1] ? `<a href="/desk/week/${weeks[i + 1]}/">Previous week</a>` : '<span></span>'}${weeks[i - 1] ? `<a href="/desk/week/${weeks[i - 1]}/">Next week</a>` : ''}</nav>
  <div class="dk-two"><div><section class="dk-s"><h2>The week’s moves</h2><p class="dk-i">Bars show how large each move was for that market, so an unusual week stands out whatever is being measured.</p><div class="dk-wb">${bars}</div></section>
  ${E.length ? `<section class="dk-s"><h2>On the record</h2><ul class="dk-l">${E.map(e => `<li><span>${esc(e.label)}<em>${esc(longDate(e.date))}</em></span></li>`).join('')}</ul></section>` : ''}
  ${A.length ? `<section class="dk-s"><h2>This week’s articles</h2>${A.map(a => `<a class="dk-a dk-ar" href="${esc(a.url)}">${ctx.cover ? ctx.cover(a) : ''}<span><b>${esc(a.title)}</b><span>${esc(a.excerpt || '')}</span></span></a>`).join('')}</section>` : ''}</div>
  <aside>${list('Released', released(R))}${current ? list('Next up', events.map(e => `<li><a href="${esc(e.url || '/desk/calendar/')}">${esc(e.name)}${e.ref ? `<em>${esc(e.ref)}</em>` : ''}</a><b>${esc(dm(e.date))}</b></li>`).join('')) : ''}${list('Day by day', S.map(s => `<li><a href="/desk/${s.date}/">${esc(wd(s.date))}</a><b>${chg(s.lines.find(l => l.id === 'nse-nifty-50')?.d1, {})}</b></li>`).reverse().join(''))}</aside></div>${ctx.foot || ''}</div>` };
}

// ---------------------------------------------------------------- every day: one square per session, by month
export function deskArchive(snaps, { pageHead, weeks }) {
  const M = {}; for (const s of snaps) (M[s.date.slice(0, 7)] ||= {})[+s.date.slice(8)] = s.lines.find(l => l.id === 'nse-nifty-50')?.d1 ?? 0;
  const tint = v => { const a = Math.min(1, Math.abs(v) / 1.6) * .82 + .1; return `background:rgba(${v >= 0 ? '15,121,83' : '180,35,24'},${a.toFixed(2)});color:${a > .74 ? '#fff' : '#15171A'}`; };
  const cal = ([m, D]) => { const y = +m.slice(0, 4), k = +m.slice(5) - 1, n = new Date(Date.UTC(y, k + 1, 0)).getUTCDate(); let c = ''; for (let d = 1; d <= n; d++) { const w = new Date(Date.UTC(y, k, d)).getUTCDay(); if (w === 0 || w === 6) continue; const id = `${m}-${String(d).padStart(2, '0')}`, st = `grid-column:${w}`; c += D[d] != null ? `<a href="/desk/${id}/" style="${st};${tint(D[d])}" title="${esc(longDate(id))}"><b>${d}</b>${chg(D[d], {})}</a>` : `<span style="${st}"><b>${d}</b></span>`; } return `<section><h2>${MON[k]} ${y}</h2><div class="dk-c">${['Mon', 'Tue', 'Wed', 'Thu', 'Fri'].map(x => `<em>${x}</em>`).join('')}${c}</div></section>`; };
  return pageHead('The Desk', 'Every day', 'One square per trading day, coloured by the Nifty’s move. Green is a rise, red a fall. Open any day to see what moved.') + `<div class="wrap dk4"><div class="dk-cal">${Object.entries(M).sort().reverse().map(cal).join('')}</div><section class="dk-s"><h2>By week</h2><ul class="dk-wk">${weeks.map(w => `<li><a href="/desk/week/${w}/">Week of ${esc(longDate(w))}</a></li>`).join('')}</ul></section></div>`;
}
