// Stories I'm following: ongoing issues, each with its question, where it stands and the next date. Entries are in data/following.json.
import { esc } from './charts.mjs';
const MON = 'January February March April May June July August September October November December'.split(' ');
const day = (d, y) => `${+d.slice(8)} ${MON[+d.slice(5, 7) - 1]}${y ? ' ' + d.slice(0, 4) : ''}`;
export function followingPage(F, { pageHead, articles, series, today }) {
  const byId = Object.fromEntries(articles.map(a => [a.id, a])), S = Object.fromEntries(series.map(s => [s.slug, s]));
  const open = F.stories.filter(s => !s.closed).map(s => ({ ...s, next: s.next.filter(n => n.date >= today).sort((a, b) => a.date.localeCompare(b.date)) })), closed = F.stories.filter(s => s.closed);
  for (const s of F.stories) { for (const id of s.articles) if (!byId[id]) console.warn(`following ${s.id}: article ${id} not found`); if (s.series && !S[s.series]) throw new Error(`following ${s.id}: no series ${s.series}`); if (!s.question || !s.stand || !s.watch || !/^\d{4}-\d\d-\d\d$/.test(s.checked)) throw new Error(`following ${s.id}: incomplete`); }
  const dates = open.flatMap(s => s.next.map(n => ({ ...n, s }))).sort((a, b) => a.date.localeCompare(b.date)).slice(0, 8);
  const links = s => [...s.articles.map(id => byId[id]).filter(Boolean).slice(0, 3).map(a => [a.url, a.title]), ...(s.series ? [[`/series/${s.series}/`, `The series: ${S[s.series].name}`]] : []), ...(s.page ? [s.page] : [])];
  const one = s => `<article class="fl" id="${s.id}"><h2>${esc(s.name)}</h2><p class="fl-q">${esc(s.question)}</p><div class="fl-g"><div><h3>Where it stands</h3><p>${esc(s.stand)}</p><p class="meta">Checked ${day(s.checked, true)}</p></div><div><h3>Next</h3>${s.next.length ? `<ul>${s.next.map(n => `<li><b>${day(n.date, n.date.slice(0, 4) !== today.slice(0, 4))}</b> ${esc(n.what)}</li>`).join('')}</ul>` : '<p>No date is set.</p>'}<h3>What would change things</h3><p>${esc(s.watch)}</p></div></div><ul class="fl-a">${links(s).map(([u, t]) => `<li><a href="${u}">${esc(t)}</a></li>`).join('')}</ul></article>`;
  return pageHead('Articles', 'Stories I’m following', 'Issues that run for months, each on one card: the question, where it stands, and the next date. A card changes only when something really happens.') + `<div class="wrap flp">
${dates.length ? `<section class="xr-sec"><h2 class="col-title">Dates to watch</h2><ol class="fl-d">${dates.map(d => `<li><time datetime="${d.date}">${day(d.date)}</time><a href="#${d.s.id}"><b>${esc(d.what)}</b><span>${esc(d.s.name)}</span></a></li>`).join('')}</ol></section>` : ''}
${open.map(one).join('')}${closed.length ? `<section class="xr-sec"><h2 class="col-title">Closed</h2>${closed.map(one).join('')}</section>` : ''}</div>`;
}
