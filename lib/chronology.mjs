// The timeline: one line per decision or release, newest first, grouped by month. Built from data/year-review.json.
// Each event needs a plain "title"; without one, the first sentence of "detail" is used. "detail" itself is a working note and is not shown.
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const key = e => e.date || (String(e.when || '').match(/\d{4}-\d{2}(?:-\d{2})?/) || [''])[0];
const head = e => e.title || String(e.detail || '').split(/(?<=[a-z0-9%])[.:] /)[0].replace(/\.$/, '');
const fmt = (d, o) => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { timeZone: 'UTC', ...o });
// "by" on each event says who acted. Keep them balanced: a week with only one kind in it has been scanned too narrowly.
const BY = [['gov', 'Government'], ['law', 'Parliament and laws'], ['rbi', 'RBI'], ['world', 'Trade and the world'], ['data', 'New figures']];
export function chronologyPage({ review, articles, pageHead }) {
  const byId = new Map(articles.map(a => [a.id, a])), ev = [...review.events].sort((a, b) => key(b).localeCompare(key(a)));
  const months = [...new Set(ev.map(e => key(e).slice(0, 7)))];
  const row = e => { const S = review.series.filter(s => s.events.includes(e.id)).map(s => s.id), k = key(e);
    const arts = (e.articles || []).map(a => { const x = byId.get(a.id); return x ? `<a href="${esc(x.url)}">${esc(x.title)}</a>` : ''; }).filter(Boolean).slice(0, 2);
    return `<li id="milestone-${esc(e.id)}" data-s="${esc([...S, 'by-' + e.by].join(' '))}"><time datetime="${esc(k)}">${k.length === 10 ? fmt(k, { day: 'numeric', month: 'short' }) : fmt(k.slice(0, 7) + '-01', { month: 'short' })}</time><div><h3>${esc(head(e))}</h3>${arts.length ? `<p>${arts.join('')}</p>` : ''}</div><a class="tm-s" href="${esc(e.source)}">Source</a></li>`; };
  return pageHead('Timeline', 'India’s economy, decision by decision', `${ev.length} decisions and releases since April 2025, newest first. Each has its official source, and my analysis where I wrote one.`) +
  `<div class="wrap tm"><div class="filters" role="group" aria-label="Filter by who acted"><span class="lbl">By</span><button class="chip" data-s="" aria-pressed="true">Everyone</button>${BY.map(([k, n]) => `<button class="chip" data-s="by-${k}" aria-pressed="false">${n} ${ev.filter(e => e.by === k).length}</button>`).join('')}</div><div class="filters" role="group" aria-label="Filter by storyline"><span class="lbl">Storyline</span>${review.series.map(s => `<button class="chip" data-s="${esc(s.id)}" aria-pressed="false">${esc(s.title)}</button>`).join('')}</div>
  ${months.map(mo => `<section><h2>${fmt(mo + '-01', { month: 'long', year: 'numeric' })}</h2><ol>${ev.filter(e => key(e).startsWith(mo)).map(row).join('')}</ol></section>`).join('')}</div>
  <script>(function(){var B=[].slice.call(document.querySelectorAll('.tm .chip')),R=[].slice.call(document.querySelectorAll('.tm li'));function go(s){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.s===s)});R.forEach(function(r){r.hidden=!!s&&r.dataset.s.split(' ').indexOf(s)<0});document.querySelectorAll('.tm section').forEach(function(x){x.hidden=!x.querySelector('li:not([hidden])')});history.replaceState(null,'',s?'?series='+s:location.pathname)}B.forEach(function(b){b.onclick=function(){go(b.dataset.s)}});var q=new URLSearchParams(location.search).get('series');if(q)go(q)})();</script>`;
}
