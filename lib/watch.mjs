// The decisions record: data/watch/YYYY-MM.json, one entry per decision, shown on every page named in its tags.
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { esc } from './charts.mjs';
const ML = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const WHO = [['centre', 'The Centre'], ['parliament', 'Parliament'], ['regulator', 'Regulators'], ['court', 'Courts'], ['company', 'Companies'], ['state', 'States'], ['world', 'World']];
const day = d => `${+d.slice(8)} ${ML[+d.slice(5, 7) - 1]}`;
const STATES = ['Andhra Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Delhi', 'Gujarat', 'Haryana', 'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Odisha', 'Punjab', 'Rajasthan', 'Tamil Nadu', 'Telangana', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal'];
const OLD = { gov: 'centre', law: 'parliament', rbi: 'regulator', world: 'world' }, OLDN = { gov: 'The Centre', law: 'Parliament', rbi: 'The RBI', world: 'Trade and the world' };
const head = e => e.title || String(e.detail || '').split(/(?<=[a-z0-9%])[.:] /)[0].replace(/\.$/, '');
export function loadWatch(review, dir = 'data/watch') {
  const W = !existsSync(dir) ? [] : readdirSync(dir).filter(f => /^\d{4}-\d\d\.json$/.test(f)).flatMap(f => JSON.parse(readFileSync(`${dir}/${f}`, 'utf8')).entries);
  // the timeline's own decisions join in, unless the record already has the same source
  const have = new Set(W.map(e => (e.source.match(/PRID=(\d+)/) || [0, e.source])[1]));
  const gone = new Set(W.flatMap(e => e.replaces || [])); // a timeline entry that a fuller one here stands for
  const T = (review?.events || []).filter(e => OLD[e.by] && !gone.has(e.id) && /^\d{4}-\d\d-\d\d$/.test(e.date || '') && !have.has((String(e.source).match(/PRID=(\d+)/) || [0, e.source])[1]))
    .map(e => ({ id: 'timeline-' + e.id, date: e.date, by: OLD[e.by], body: OLDN[e.by], what: head(e), source: e.source, sourceName: 'Source', tags: STATES.filter(n => head(e).includes(n)).map(n => `/state/${n.toLowerCase().replace(/ /g, '-')}/`) }));
  return [...W, ...T].sort((a, b) => b.date.localeCompare(a.date));
}
const NOW = new Date(Date.now() + 198e5).toISOString().slice(0, 4), dayN = d => day(d) + (d.slice(0, 4) === NOW ? '' : ' ' + d.slice(0, 4)); // the year is shown when it is not this one
export const row = (e, { date = true } = {}) => `<li id="d-${esc(e.id)}" data-by="${e.by}">${date ? `<time datetime="${e.date}">${dayN(e.date)}</time>` : ''}<div><h3>${esc(e.what)}</h3>${e.who ? `<p class="wt-w"><b>Who it affects:</b> ${esc(e.who)}</p>` : ''}<p class="dw-by">${esc(e.body)}${e.stage ? `<b>${esc(e.stage)}</b>` : ''}${e.claim ? '<i>Its own claim</i>' : ''}</p></div><a class="tm-s" href="${esc(e.source)}">${esc(e.sourceName === 'Source' ? 'Source' : e.sourceName)}</a></li>`;
export const list = (xs, o) => `<div class="tm dw-tm wt${o?.date === false ? ' nd' : ''}"><ol>${xs.map(e => row(e, o)).join('')}</ol></div>`;
// the decisions that matter most, marked by hand with big: true, from the last 31 days
export const bigs = (W, today, n = 10) => W.filter(e => e.big && Date.parse(today) - Date.parse(e.date) < 32 * 864e5).slice(0, n);
export const bigGrid = xs => `<div class="wt-big">${xs.map(e => `<a href="/desk/decisions/#d-${esc(e.id)}"><b>${esc(e.what)}</b><span>${day(e.date)}, ${esc(e.stage.toLowerCase())}</span></a>`).join('')}</div>`;
// the few that lead a page: newest first, no more than `max` from one kind of body
export function top(W, n = 6, max = 2) { const c = {}, out = []; for (const e of W) { if ((c[e.by] || 0) >= max) continue; c[e.by] = (c[e.by] || 0) + 1; out.push(e); if (out.length === n) break; } return out; }
export const tagged = (W, path, n = 8) => W.filter(e => e.tags.includes(path)).slice(0, n);
// a ready section for any page: its own newest entries, or nothing when it has none
export function latest(W, path, title = 'Latest decisions', n = 6, wrap = false) { const xs = tagged(W, path, n), o = wrap ? ['<div class="wrap">', '</div>'] : ['', '']; return xs.length ? `${o[0]}<section class="xr-sec"><h2 class="col-title">${title}</h2>${list(xs)}<p class="meta"><a href="/desk/decisions/">Every decision in India</a></p></section>${o[1]}` : ''; }
// the entry that leads a set: the biggest sum on its newest day, or else the first
export const lead = xs => { const d = xs.filter(e => e.date === xs[0]?.date); return [...d].sort((a, b) => (b.crore || 0) - (a.crore || 0))[0]; };
// everything, unsorted: src/wire.js fills it from the "wire" branch, so it stays fresh without a new build
export const releasesPage = ({ pageHead }) => pageHead('Every release', 'Everything the government put out', 'Every release by every ministry, the RBI, SEBI and the telecom regulator, and company filings that report an event. Read every half hour. Nothing here is chosen or checked; the ones that matter are under Decisions.') +
  `<div class="wrap wr" data-wire><div class="wr-f"><label for="wr-m">From<select id="wr-m"><option value="">Everyone</option></select></label><label for="wr-q">Search<input id="wr-q" type="search" placeholder="Railway, tariff, steel, Gujarat"></label></div><p class="meta" id="wr-n" aria-live="polite"></p><div id="wr-out"><p>Loading the list.</p></div><button class="more-btn" id="wr-more" type="button" hidden>Show more</button><p class="meta">Titles are the government’s and the companies’ own words. <a href="/desk/decisions/">What was decided, in plain words</a></p></div><script src="/wire.js" defer></script>`;
export function watchPage(W, { pageHead, today }) {
  const days = [...new Set(W.map(e => e.date))].slice(0, 45), S = W.filter(e => days.includes(e.date)), soon = W.filter(e => e.starts && e.starts >= today).sort((a, b) => a.starts.localeCompare(b.starts)).slice(0, 8), used = WHO.filter(([k]) => S.some(e => e.by === k));
  return pageHead('Decisions', 'What was decided in India', 'Governments, Parliament, regulators, courts, companies and states. Each entry says what changed, who it touches and how far it has got, with its source.') +
  `<div class="wrap wt-p">${(x => x.length ? `<section class="xr-sec"><h2 class="col-title">The biggest decisions of the past month</h2>${bigGrid(x)}</section>` : '')(bigs(W, today, 12))}${soon.length ? `<section class="xr-sec"><h2 class="col-title">Starts soon</h2><div class="tm dw-tm"><ol>${soon.map(e => `<li><time datetime="${e.starts}">${day(e.starts)}</time><div><h3>${esc(e.what)}</h3></div><a class="tm-s" href="${esc(e.source)}">${esc(e.sourceName)}</a></li>`).join('')}</ol></div></section>` : ''}
  <div class="filters" role="group" aria-label="Filter by who decided"><button class="chip" data-by="" aria-pressed="true">Everyone</button>${used.map(([k, n]) => `<button class="chip" data-by="${k}" aria-pressed="false">${n} ${S.filter(e => e.by === k).length}</button>`).join('')}</div>
  ${days.map(d => `<section class="wt-d"><h2>${day(d)}${d.slice(0, 4) === today.slice(0, 4) ? '' : ' ' + d.slice(0, 4)}</h2>${list(S.filter(e => e.date === d), { date: false })}</section>`).join('')}
  <p class="meta"><a href="/desk/chronology/">Every big decision since April 2025</a> <a href="/api/decisions.json">The whole record as a file</a></p></div>
  <script>(function(){var B=[].slice.call(document.querySelectorAll('.wt-p .chip'));function go(s){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.by===s)});document.querySelectorAll('.wt-d').forEach(function(d){var n=0;d.querySelectorAll('li').forEach(function(r){r.hidden=!!s&&r.dataset.by!==s;if(!r.hidden)n++});d.hidden=!n});history.replaceState(null,'',s?'?by='+s:location.pathname+location.hash)}B.forEach(function(b){b.onclick=function(){go(b.dataset.by)}});var q=new URLSearchParams(location.search).get('by');if(q&&B.some(function(b){return b.dataset.by===q}))go(q)})();</script>`;
}
