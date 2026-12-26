// India against the world: IMF WEO rankings for every country, any indicator, any year.
import { esc, figHead } from './charts.mjs';
import { slugify, cleanCountry } from './entities.mjs';

const ord = n => n + (['th', 'st', 'nd', 'rd'][(n % 100 - 20) % 10] || ['th', 'st', 'nd', 'rd'][n % 100] || 'th');
export function worldRank(W, ind, year, desc = true) {
  const d = W.data[ind] || {}; const rows = Object.entries(d).map(([iso, s]) => ({ iso, v: s[year] })).filter(r => r.v != null).sort((a, b) => desc ? b.v - a.v : a.v - b.v);
  const i = rows.findIndex(r => r.iso === 'IND'); return { rank: i + 1, of: rows.length, v: rows[i]?.v };
}

export function worldPage(W, { pageHead, year }) {
  if (!W) return pageHead('World', 'India against the world', 'Data unavailable.');
  const cards = [['NGDPD', 'GDP, US$', v => `$${(v / 1000).toFixed(2)} trn`], ['PPPGDP', 'GDP at PPP', v => `$${(v / 1000).toFixed(1)} trn`], ['LP', 'Population', v => `${(v / 1000).toFixed(2)} bn`], ['NGDP_RPCH', 'Real growth', v => `${v.toFixed(1)}%`], ['NGDPDPC', 'GDP per person', v => `$${Math.round(v).toLocaleString('en-IN')}`], ['PPPPC', 'Per person at PPP', v => `$${Math.round(v).toLocaleString('en-IN')}`]]
    .map(([id, l, fmt]) => { const r = worldRank(W, id, String(year)); return r.rank ? `<button class="mk-card wd-card" type="button" data-i="${id}"><span class="lbl">${l}</span><span class="v">${ord(r.rank)}</span><span class="c">of ${r.of} with data · ${fmt(r.v)}</span><span class="sub">IMF, ${year}</span></button>` : ''; }).join('');
  const opts = Object.entries(W.indicators).map(([k, v]) => `<option value="${k}"${k === 'NGDPD' ? ' selected' : ''}>${esc(v.label)} (${esc(v.unit)})</option>`).join('');
  return `<div class="mk-top"><div class="wrap"><div class="mk-head"><div><span class="kicker">India against the world</span><h1>Where India ranks among ${Object.keys(W.countries).length} economies</h1>
  <p class="dek sm">Every country ranked on size, income, growth, prices and debt, using IMF figures. ${year} onward is a projection; India’s years are financial years (${year} means ${year}-${String(year + 1).slice(2)}).</p></div></div>
  <div class="mk-cards">${cards}</div></div></div>
  <div class="wrap">
  <section class="xr-sec"><div class="mk-chart-head"><div class="fig-h"><h2 class="fig-t" id="wd-say">Where India ranks</h2><p class="fig-s" id="wd-title"></p></div><div class="mk-ctrl"><select id="wd-ind" aria-label="Indicator">${opts}</select>
   <input type="range" id="wd-year" min="1990" max="2031" value="${year}" aria-label="Year" style="width:180px"><b id="wd-yl" style="font:600 18px var(--mono)">${year}</b></div></div>
   <div id="wd-bars" class="ec" style="height:400px"></div>
   <p class="meta" id="wd-note"></p></section>
  <section class="xr-sec">${figHead('India’s rank, year by year', '1 is the largest or highest value')}<div id="wd-line" class="ec" style="height:270px"></div><p class="meta">Rank among countries with data that year; 1 is the largest (or the highest value). Dashed: IMF projections.</p></section>
  <section class="xr-sec"><h2 class="col-title">Sources</h2><ul class="src"><li><a href="https://www.imf.org/external/datamapper/">IMF World Economic Outlook</a> via the DataMapper API, all countries, 1990–2031. Projections from ${year}.</li></ul><p class="meta">Data at <code>/api/world/&lt;indicator&gt;.json</code>, for example <a href="/api/world/NGDPD.json" style="text-decoration:underline">/api/world/NGDPD.json</a>.</p></section>
  </div>
  <script>window.__WD=${JSON.stringify({ year, indicators: W.indicators, countries: W.countries, slugs: Object.fromEntries(Object.entries(W.countries).map(([k, n]) => [k, slugify(cleanCountry(n))])) })};</script>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js" defer></script>
  <script src="/world.js?v=${Date.now()}" defer></script>`;
}
