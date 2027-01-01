// The Kakistocrat — static site builder.
// Pulls articles from the WordPress.com public API (thekakisto.wordpress.com),
// merges them with the data files in /data, and writes a static site to /dist.
import { contestPage } from './lib/contest.mjs';
import { quizPage } from './lib/quiz.mjs';
import { mkdir, writeFile, readFile, cp, rm } from 'node:fs/promises';
import { execSync } from 'node:child_process';
import { existsSync, readdirSync, statSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { createHash } from 'node:crypto';
import { budgetPage } from './lib/budget.mjs';
import { mpcPage, mpcData } from './lib/mpc.mjs';
import { statesPage } from './lib/states.mjs';
import { loadMarkets } from './lib/marketsdata.mjs';
import { marketsPage, commoditiesPage } from './lib/markets.mjs';
import { workbenchPage } from './lib/workbench.mjs';
import { infographicsPage } from './lib/infographics.mjs';
import { rupeePage, rupeeData } from './lib/rupee.mjs';
import { hormuzPage } from './lib/hormuz.mjs';
import { worldPage } from './lib/world.mjs';
import { mapsPage, mapPosters } from './lib/maps.mjs';
import { externalPage } from './lib/external.mjs';
import { tradePage, tradeBlock } from './lib/trade.mjs';
import { economyPage, IIP_ORDER, iipId } from './lib/economy.mjs';
import { loadCompanies, companyPage, companiesHub, companyRows } from './lib/companies.mjs';
import { loadWatch, watchPage, releasesPage, tagged, list as wList, latest } from './lib/watch.mjs';
import { loadParliament, parliamentPage, PAR_HOME } from './lib/parliament.mjs';
import { loadMinistries, ministriesPage, ministryPage, openMap, HOME as MIN_HOME } from './lib/ministries.mjs';
import { decisions, governmentPage, lifePage, industryFront, industryPage, housesPage, industries, houses } from './lib/doors.mjs';
import { districtsPage } from './lib/districts.mjs';
import { indicatorPage as conceptPage, heatTable, dashboardPage, readings, actuals, period } from './lib/indicators.mjs';
import { appendixFiles } from './lib/appendix.mjs';
import { calendarEvents, calendarPage } from './lib/tools.mjs';
import { scoreCalls, forecastsPage as fcPage } from './lib/forecasts.mjs';
import { writeYearReview } from './lib/year-review.mjs';
import { chronologyPage } from './lib/chronology.mjs';
import { capexAuditPage, capexAuditCsv } from './lib/capex-audit.mjs';
import { chinaInputsData, chinaInputsCsv, chinaInputsPage } from './lib/china-inputs.mjs';
import { fcnrFinancingPage, fcnrCsv, financingCsv } from './lib/fcnr-financing.mjs';
import { deskSnapshot, deskPage, deskArchive, weekPage, weekOf, weekArticles, scoreboardHTML } from './lib/desk.mjs';
import { publicSeries, payTable, jobStates, gstLead, gstStates, badLoans, rbiPage, foodPage, governPage, sortJs, gstMonths } from './lib/public.mjs';
import { readingFor, missingPicks } from './lib/reading.mjs';
import { guessItems, guessPage } from './lib/guess.mjs';
import { followingPage } from './lib/following.mjs';
import { histories, historyPage, historyHub } from './lib/history.mjs';
import { cover, coverData, recordOf, hasPic, paperOf, PAPERS, assignPictures, shareImage } from './lib/pictures.mjs';
import { plain } from './lib/plain.mjs';
import { gloss } from './lib/glossary.mjs';
import { slugify, cleanCountry, mentions, correlations, seriesPage as entitySeriesPage, statePage, countryPage, explorePage, STATE_ALIAS, COUNTRY_ALIAS, SKIP_COUNTRY, SERIES_KW, rx, unusualMoves, movesHTML, autolink, storyCards } from './lib/entities.mjs';
let MK = null;

const SITE = 'thekakisto.wordpress.com';
const API = `https://public-api.wordpress.com/wp/v2/sites/${SITE}`;
const BASE_URL = process.env.SITE_URL || 'https://kakistocrat.pages.dev';
const OUT = 'dist';
const BUILT = new Date();

// Articles sit behind the same doors as the pages, with the same names and colours. WordPress categories have the same addresses.
const TOPICS = {
  'government':        { name: 'Government',        short: 'Government',        color: '#6E4FBB', blurb: 'What the Centre decides, what it costs, and whether it works: the Budget, subsidies, schemes and laws.' },
  'industry':          { name: 'Industry',          short: 'Industry',          color: '#9F1239', blurb: 'Factories, power, chips, telecom, technology and freight.' },
  'states':            { name: 'States',            short: 'States',            color: '#0E7490', blurb: 'India’s states, cities and villages: their money, their services and how they are run.' },
  'economy':           { name: 'Economy',           short: 'Economy',           color: '#C2410C', blurb: 'Growth, jobs, prices and tax receipts, and how well they are measured.' },
  'money-and-markets': { name: 'Money and markets', short: 'Money and markets', color: '#0F7953', blurb: 'The RBI, interest rates, banks, the rupee, gold and investors.' },
  'daily-life':        { name: 'Daily life',        short: 'Daily life',        color: '#A16207', blurb: 'Food, farms, health, care and savings: what economic decisions mean for a home.' },
  'world':             { name: 'World',             short: 'World',             color: '#2556D6', blurb: 'Trade deals, tariffs, oil and shipping, and the economies around India.' },
};
// Retired sections, emptied on 28 December 2026. Nothing should be filed there again, but a post that is still lands somewhere sensible.
const TOPIC_WAS = { 'rupee-and-trade': 'world', 'states-and-world': 'world', 'growth-jobs-industry': 'economy', 'money-finance': 'money-and-markets', 'trade-external-sector': 'world', 'world-geopolitics': 'world', 'public-finance': 'government', 'rural-economy-welfare': 'daily-life', 'energy-climate': 'industry' };
const TOPIC_OF = { ...TOPIC_WAS, ...Object.fromEntries(Object.keys(TOPICS).map(k => [k, k])) };
const TOPIC_ORDER = Object.keys(TOPICS);
const FEATURED_SERIES = ['the-2026-oil-shock', 'the-politics-of-public-money', 'americas-tariff-reset'];
// Editorially selected companions only. These links do not retroactively change the canonical WordPress article.
const ARTICLE_RESEARCH = {
  1814: [['/research/fcnr-2026/', 'NRI deposits and the RBI swap facility']], 1799: [['/economy/banks/', 'How far rate cuts reached borrowers']],
  1809: [['/research/fy26-capex/', 'The FY26 capital spending audit']], 1079: [['/research/fy26-capex/', 'The FY26 capital spending audit']],
  1097: [['/research/fcnr-2026/', 'NRI deposits and the RBI swap facility']], 1613: [['/research/china-inputs/', 'India’s imports from China, chapter by chapter']],
};
let HAS_CALLS = false, DESK = null, DESKS = null;
export const TAPE_S = { cpi: 'india-cpi', repo: 'india-repo', inr: 'fx-usdinr', g10: 'nse-nifty-10-yr-benchmark-g-sec', brent: 'fred-dcoilbrenteu', nifty: 'nse-nifty-50' };
const TOOLS = [
  { url: '/desk/', kicker: 'The Desk', title: 'What moved today', blurb: 'What moved, how unusual it was, where the economy stands, and what is released next.' },
  { url: '/markets/', kicker: 'Markets', title: 'Indices, heatmap, rates and currencies', blurb: 'NSE closes for 28 indices, a Nifty 50 heatmap, valuations, yield curves, currencies and crypto.' },
  { url: '/companies/', kicker: 'Companies', title: 'The Nifty 500, company by company', blurb: 'A market map of India’s 500 largest listed companies and a page for each.' },
  { url: '/commodities/', kicker: 'Commodities', title: 'Energy, metals, fertilisers and food', blurb: '35 world prices with five-year ranges and comparisons.' },
  { url: '/economy/', kicker: 'Economy', title: 'India macro dashboard', blurb: 'Every headline indicator in one table: growth, industry, inflation, rates, credit, the budget and the external accounts.' },
  { url: '/economy/prices/', kicker: 'Prices', title: 'What’s in the inflation basket', blurb: 'The CPI basket by group, what is driving inflation, and the month’s biggest movers.' },
  { url: '/economy/jobs/', kicker: 'Jobs', title: 'Jobs and pay', blurb: 'Unemployment every month, women at work, youth unemployment and what pay buys after inflation.' },
  { url: '/economy/gst/', kicker: 'GST', title: 'GST collections', blurb: 'What the tax brings in before and after refunds, at home and from imports, by state.' },
  { url: '/economy/food/', kicker: 'Food & water', title: 'Rain, reservoirs, sowing and food prices', blurb: 'The chain that ends in food inflation, on one page.' },
  { url: '/economy/banks/', kicker: 'Banks', title: 'Loan and deposit rates', blurb: 'What banks charge and pay, and how far it follows the RBI.' },
  { url: '/economy/rbi-forecasts/', kicker: 'RBI forecasts', title: 'How good are the RBI’s forecasts?', blurb: 'Every projection since 2021 against what happened.' },
  { url: '/states/government/', kicker: 'Who governs', title: 'Who governs each state, and what it owes', blurb: 'Chief ministers, time in office, state debt since, and cash transfers.' },
  { url: '/economy/budget/', kicker: 'Budget', title: 'The Union Budget, line by line', blurb: 'Receipts, spending and the deficit against the full-year plan, and where the Budget rupee comes from and goes.' },
  { url: '/external/', kicker: 'External', title: 'The rupee, the reserves and the price of dollars', blurb: 'The rupee against 14 currencies, weekly reserves, money-market rates, the rate gap, and the 2013 and 2026 FCNR(B) episodes.' },
  { url: '/trade/', kicker: 'Trade', title: 'Who India trades with, and what', blurb: 'Every partner and product since 2015 from UN Comtrade.' },
  { url: '/hormuz/', kicker: 'Shipping & oil', title: 'Hormuz and the shipping lanes', blurb: 'Daily ship counts through Hormuz, Bab el-Mandeb, Suez, the Cape and Malacca.' },
  { url: '/states/', kicker: 'States', title: 'India’s states compared', blurb: 'Income, growth, inflation and debt for every state, any two measures plotted together, and each state’s economy as a country.' },
  { url: '/districts/', kicker: 'Districts', title: 'India, district by district', blurb: '640 districts on one map: literacy, women at work, toilets, tap water, gas, the internet, stunting and anaemia.' },
  { url: '/world/', kicker: 'World', title: 'Where India ranks', blurb: 'Every economy ranked on size, income, growth, inflation and debt, the GDP race since 1990, and India among its peers.' },
  { url: '/research/fy26-capex/', kicker: 'Research', title: 'The FY26 capital spending audit', blurb: 'Original Budget, Revised Estimate and provisional accounts, source by source, in one reproducible comparison.' },
  { url: '/research/china-inputs/', kicker: 'Trade research', title: 'India’s China-origin import exposure', blurb: 'The 2025 China share of India’s goods imports, HS chapter by chapter, from UN Comtrade.' },
  { url: '/research/fcnr-2026/', kicker: 'External financing', title: 'The 2026 NRI dollar deposit bridge', blurb: 'Compare the RBI FCNR(B) swap facility with the half-year balance-of-payments financing table, without double counting bank deposits.' },
  { url: '/charts/', kicker: 'Charts', title: 'Plot anything against anything', blurb: 'Overlay up to six series, transform, zoom, share and download.' },
  { url: '/explore/', kicker: 'Explore', title: 'Everything on the site, connected', blurb: 'Search, the directory of every series, state, country and company, and the data API.' },
];
// The site's structure: seven areas, each with one flat list of pages. Every page a reader can visit is in this list,
// and the menu, page bar, footer, home directory, previous/next links and search are all drawn from it.
// A page that isn't here can't be found, so add new pages here first. [address, name, what it answers]
// Nine doors, each a question a reader has, then All data. A page has one home here; other pages link to it.
const SECTIONS = [
  { cls: 'desk', name: 'Today', url: '/desk/', blurb: 'What happened, and what happens next', tabs: [['/desk/', 'Today', 'The week’s articles, and what moved'], ['/desk/decisions/', 'Decisions', 'What was decided in India, day by day'], ['/desk/releases/', 'Every release', 'Every ministry’s releases and company filings, as they come out'], ['/desk/week/', 'This week', 'The week’s moves and releases'], ['/desk/calendar/', 'Release calendar', 'When the next numbers come out'], ['/desk/chronology/', 'Timeline', 'Every big economic decision since April 2025'], ['/desk/archive/', 'Past days', 'Every trading day so far']], match: ['/desk/'] },
  { cls: 'gov', name: 'Government', url: '/government/', blurb: 'What the state is doing, and whether it keeps its word', tabs: [['/government/', 'Overview', 'The latest decisions, and what they cost'], ['/government/ministries/', 'Ministries', 'What each one decided, and what it may spend'], ['/government/parliament/', 'Parliament', 'Bills passed and waiting, and how the votes went'], ['/economy/budget/', 'Union Budget', 'What the Centre earns, spends and borrows'], ['/research/fy26-capex/', 'Public building', 'Roads, rail and defence: planned and spent'], ['/ledger/', 'Policy Ledger', 'Government promises, checked against results']], match: ['/government/', '/economy/budget/', '/ledger/', '/research/fy26-capex/'] },
  { cls: 'industry', name: 'Industry', url: '/industry/', blurb: 'What business is building, buying and losing', tabs: [['/industry/', 'Industries', 'Twenty industries, each with its own page'], ['/industry/houses/', 'Business houses', 'Tata, Reliance, Adani and what each owns'], ['/companies/', 'Companies', 'The 500 largest listed companies'], ['/economy/industry/', 'Output', 'What factories, mines and power stations make'], ['/research/china-inputs/', 'Parts from China', 'How much Indian industry imports']], match: ['/industry/', '/companies/', '/company/', '/economy/industry/', '/research/china-inputs/'] },
  { cls: 'places', name: 'States', url: '/states/', blurb: 'What is different where you live', tabs: [['/states/', 'States compared', 'Income, growth, prices and debt'], ['/states/government/', 'Who governs', 'Chief ministers, debt and cash transfers'], ['/districts/', 'Districts', '640 districts on one map']], match: ['/states/', '/state/', '/districts/'] },
  { cls: 'economy', name: 'Economy', url: '/economy/', blurb: 'Whether the country is doing better or worse', tabs: [['/economy/', 'At a glance', 'Every headline number in one table'], ['/economy/growth/', 'Growth', 'GDP, incomes and investment'], ['/economy/jobs/', 'Jobs and pay', 'Who has work, and whether pay beats prices'], ['/economy/prices/', 'Inflation', 'What costs more, and why'], ['/economy/gst/', 'GST', 'What the tax brings in, by month and state'], ['/economy/activity/', 'Payments and fuel', 'Early signs: UPI, fuel use and lending'], ['/guess/', 'Guess the number', 'One real figure a day, six tries'], ['/beat-the-rbi/', 'Beat the RBI', 'Guess next month’s inflation before it is out'], ['/quiz/', 'Weekly quiz', 'Five questions on the numbers in the news']], match: ['/economy/', '/guess/', '/beat-the-rbi/', '/quiz/'] },
  { cls: 'money', name: 'Money and markets', url: '/markets/', blurb: 'What money costs, and where it is going', tabs: [['/economy/rates/', 'Interest rates', 'The RBI’s rate, bond yields and Treasury bills'], ['/economy/banks/', 'Loan and deposit rates', 'What banks charge and what they pay'], ['/economy/money/', 'Bank credit and cash', 'Lending, deposits and money supply'], ['/economy/mpc/', 'RBI votes', 'How each committee member voted'], ['/economy/rbi-forecasts/', 'RBI forecasts', 'How often its projections come true'], ['/markets/', 'Stock market', 'The Nifty, sectors and valuations'], ['/markets/flows/', 'Investor flows', 'What foreign and local investors buy'], ['/commodities/', 'Commodities', 'Oil, metals, fertiliser and food'], ['/external/', 'Rupee and reserves', 'The exchange rate and what defends it'], ['/external/balance-of-payments/', 'Balance of payments', 'How India pays its way']], match: ['/markets/', '/commodities/', '/economy/money/', '/economy/banks/', '/economy/rates/', '/economy/mpc/', '/economy/rbi-forecasts/', '/external/'] },
  { cls: 'life', name: 'Daily life', url: '/daily-life/', blurb: 'What it means for a home', tabs: [['/daily-life/', 'What things cost', 'Food, petrol, loans and jobs'], ['/economy/food/', 'Food, rain and water', 'Reservoirs, sowing and food prices']], match: ['/daily-life/', '/economy/food/'] },
  { cls: 'external', name: 'World', url: '/world/', blurb: 'What other countries do that reaches India', tabs: [['/world/', 'India in the world', 'Where India ranks among 197 economies'], ['/trade/', 'Trade', 'Who India buys from and sells to'], ['/hormuz/', 'Shipping and oil', 'Ships through Hormuz and other straits']], match: ['/world/', '/country/', '/trade/', '/hormuz/'] },
  { cls: 'read', name: 'Articles', url: '/archive/', blurb: 'What it all adds up to, with the evidence', tabs: [['/archive/', 'All articles', 'Search every article, or browse by section'], ['/following/', 'Stories I’m following', 'Where each big issue stands, and the next date'], ['/magazine/', 'Magazine', 'The month in one file, to read or print'], ['/series/', 'Series', 'One question followed across several articles'], ['/research/', 'Research', 'Longer studies with their data and method'], ['/forecasts/', 'Forecast Book', 'Dated calls, scored when the number arrives']], match: ['/archive/', '/following/', '/magazine/', '/topic/', '/a/', '/series/', '/research/', '/forecasts/', '/corrections/'] },
  { cls: 'explore', name: 'All data', url: '/explore/', blurb: 'Every series, to chart or download', tabs: [['/explore/', 'Every series', 'The full directory'], ['/history/', 'Past figures', 'Repo rate, inflation, GST and the rupee, in full tables'], ['/charts/', 'Compare series', 'Plot any number against any other'], ['/api/', 'Downloads', 'Free data files, no sign-up']], match: ['/explore/', '/history/', '/charts/', '/api/', '/s/'] },
];
// Always in view under the header, on every page and every screen, so nobody has to open the menu to find these. Do not hide them.
const PICKS = [['/magazine/', 'Magazine'], ['/magazine/#ten-charts', 'Ten charts'], ['/series/', 'Series'], ['/guess/', 'Game'], ['/beat-the-rbi/', 'Beat the RBI'], ['/quiz/', 'Quiz']];
const newest = dir => (existsSync(`static/${dir}`) ? readdirSync(`static/${dir}`).filter(f => /^\d{4}-\d{2}\.pdf$/.test(f)).map(f => f.slice(0, -4)).sort().at(-1) : null);
const monthName = i => `${MONTHS[+i.slice(5, 7) - 1]} ${i.slice(0, 4)}`;
const thumb = (dir, i) => existsSync(`static/${dir}/${i}-small.webp`) ? `/${dir}/${i}-small.webp` : `/${dir}/${i}.png`;
// the most specific match wins, so /desk/chronology/ belongs to Timeline and /desk/ to the Desk
const sectionOf = path => { let best = null, n = 0; for (const S of SECTIONS) for (const x of S.match) if (path.startsWith(x) && x.length > n) { best = S; n = x.length; } return best; };
const areaOf = path => sectionOf(path)?.name || '';
const tabOf = (S, path) => S && [...S.tabs].sort((a, b) => b[0].length - a[0].length).find(([u]) => path.startsWith(u) || (u === '/companies/' && path.startsWith('/company/')) || (u === '/states/' && path.startsWith('/state/')) || (u === '/world/' && path.startsWith('/country/')) || (u === '/explore/' && path.startsWith('/s/')));

// ---------------------------------------------------------------- helpers
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const strip = h => String(h ?? '').replace(/<[^>]+>/g, ' ').replace(/&nbsp;|&#160;/g, ' ').replace(/\s+/g, ' ').trim();
const decode = s => String(s ?? '').replace(/&#8217;/g, '’').replace(/&#8216;/g, '‘').replace(/&#8220;/g, '“').replace(/&#8221;/g, '”').replace(/&#8211;/g, '–').replace(/&#8212;/g, '—').replace(/&#038;|&amp;/g, '&').replace(/&#8230;|&hellip;/g, '…').replace(/&nbsp;|&#160;/g, ' ').replace(/&#039;|&#39;/g, "'").replace(/&quot;/g, '"');
const MONTHS = ['January','February','March','April','May','June','July','August','September','October','November','December'];
const longDate = iso => { const d = new Date(iso); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`; };
const shortDate = iso => { const d = new Date(iso); return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()].slice(0,3)} ${d.getUTCFullYear()}`; };
const isoOrMonth = s => { if (!s) return '—'; const p = s.split('-'); return p.length === 2 ? `${MONTHS[+p[1]-1]} ${p[0]}` : longDate(s + 'T00:00:00Z'); };
const words = h => strip(h).split(' ').filter(Boolean).length;
const mins = h => Math.max(1, Math.round(words(h) / 230));
// Pages removed on 26 December 2026. They are never written; links to them are repointed and their old addresses redirect.
const GONE = [['/research/oil-rupee-weekly/', '/hormuz/'], ['/research/oil-rupee/', '/external/'], ['/research/thali/', '/economy/prices/'], ['/research/dollar-cushion/', '/external/balance-of-payments/'], ['/research/getting-to-work/', '/economy/jobs/'],
  ['/desk/commissions/', '/research/'], ['/desk/outcomes/', '/desk/chronology/'], ['/desk/india-year-in-review/', '/desk/chronology/'], ['/economy/divergence/', '/economy/growth/'], ['/stories/five-bills/', '/hormuz/'],
  ['/series/price-of-a-thali/', '/series/'], ['/series/indias-dollar-cushion/', '/series/'], ['/series/the-china-price-shock/', '/series/'], ['/series/getting-to-work/', '/series/'], ['/s/crypto-bitcoin/', '/markets/'], ['/s/crypto-ethereum/', '/markets/'],
  // second round, later the same day: the scenario engine, calculators, Terminal and pages that repeated others
  ['/what-if/gst-pass-through/', '/economy/gst/'], ['/what-if/my-inflation/', '/economy/prices/'], ['/what-if/rupee-value/', '/economy/prices/'], ['/what-if/policy-rule/', '/economy/rates/'], ['/what-if/debt-path/', '/economy/budget/'], ['/what-if/pump-price/', '/commodities/'], ['/what-if/landed-cost/', '/trade/'], ['/what-if/', '/economy/'],
  ['/terminal/', '/markets/'], ['/tools/', '/explore/'], ['/data/', '/economy/'], ['/stories/hormuz/', '/hormuz/'], ['/states/fiscal-room/', '/states/government/'], ['/external/data/', '/api/'], ['/research/repo-transmission/', '/economy/banks/']];
GONE.push(...Object.entries(TOPIC_WAS).map(([a, b]) => [`/topic/${a}/`, `/topic/${b}/`])); // the old article topics, retired 27 December 2026
const goneTo = u => (GONE.find(([a]) => u.startsWith(a)) || [])[1];
function tidyLinks(html) {
  html = html.replace(/href="(\/[^"#?]*)([#?][^"]*)?"/g, (m, u) => { const t = goneTo(u); return t ? `href="${t}"` : m; });
  const K = globalThis.__KEEP_C; if (K) html = html.replace(/<a\b[^>]*href="\/country\/([a-z0-9-]+)\/"[^>]*>([\s\S]*?)<\/a>/g, (m, s, t) => K.has(s) ? m : `<span>${t}</span>`);
  return html;
}
// Scripts and styles get a new address only when their contents change, so returning readers keep their copy.
const VERS = new Map();
function version(f) { if (!VERS.has(f)) { const p = join(OUT, f); VERS.set(f, existsSync(p) ? createHash('sha256').update(readFileSync(p)).digest('hex').slice(0, 10) : ''); } return VERS.get(f); }
const versioned = html => html.replaceAll('https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js', '/echarts.js').replace(/(src|href)="\/([\w.-]+\.(?:js|css))(?:\?v=\d+)?"/g, (m, k, f) => version(f) ? `${k}="/${f}?v=${version(f)}"` : m);
// every figure on a data page also gets a small page of its own, for the Embed button
const FIGS = [];
async function figEmbeds(path, html) { const page = '/' + path.replace(/index\.html$/, ''); for (const m of html.matchAll(/<section class="xr-sec ip-panel fig" id="([^"]+)"[\s\S]*?<\/section>/g)) { FIGS.push(page + m[1]);
  const body = m[0].replace(/<span><button type="button" class="ip-share">[\s\S]*?<\/span>(?=<\/div><\/section>)/, `<a href="${BASE_URL}${page}#${m[1]}" target="_blank" rel="noopener">The Kakistocrat</a>`);
  await write(`embed/fig${page}${m[1]}/index.html`, `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${m[1]}, The Kakistocrat</title><meta name="robots" content="noindex"><link rel="canonical" href="${BASE_URL}${page}"><link rel="stylesheet" href="/styles.css"><script src="/chartkit.js" defer></script></head><body class="embed-fig sec-${sectionOf(page)?.cls || 'read'}"><main>${body}</main><script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js" defer></script><script src="/indicator.js" defer></script></body></html>`); } }
const TODAY_IST = new Date(BUILT.getTime() + 198e5).toISOString().slice(0, 10);
const WATCH = loadWatch(JSON.parse(await readFile('data/year-review.json', 'utf8')));
const MIN = loadMinistries(WATCH), PARL = loadParliament();
async function write(path, html) { if (goneTo('/' + path)) return; if (typeof html === 'string' && html.includes('ip-panel fig') && !path.startsWith('embed/')) await figEmbeds(path, html); if (typeof html === 'string' && path.endsWith('.html')) html = versioned(tidyLinks(html)); const CO = globalThis.__CONCEPT_OF; if (CO && typeof html === 'string' && !path.startsWith('api/series/') && path !== '_redirects') html = html.replace(/\/s\/([a-z0-9-]+)\//g, (m, id) => CO[id] || m); const f = join(OUT, path); await mkdir(dirname(f), { recursive: true }); await writeFile(f, html); }

async function getAll(path) {
  const out = [];
  for (let page = 1; page < 20; page++) {
    const url = `${API}/${path}${path.includes('?') ? '&' : '?'}per_page=100&page=${page}`;
    const r = await fetch(url, { headers: { 'User-Agent': 'kakistocrat-site-builder' } });
    if (r.status === 400) break; // past last page
    if (!r.ok) throw new Error(`${url} → ${r.status}`);
    const d = await r.json(); out.push(...d);
    if (d.length < 100) break;
  }
  return out;
}

async function loadWordPress() {
  const cacheFile = 'data/wp-cache.json';
  try {
    const [posts, cats, tags] = await Promise.all([
      getAll('posts?_fields=id,date,modified,slug,link,title,excerpt,content,categories,tags,author'),
      getAll('categories?_fields=id,name,slug,description,count'),
      getAll('tags?_fields=id,name,slug,description,count&hide_empty=true'),
    ]);
    const data = { posts, cats, tags };
    const next = JSON.stringify(data);
    const prev = existsSync(cacheFile) ? await readFile(cacheFile, 'utf8') : '';
    if (prev !== next) { await writeFile(cacheFile, next); console.log('Cache updated'); }
    console.log(`WordPress: ${posts.length} posts, ${cats.length} categories, ${tags.length} tags (live)`);
    return data;
  } catch (e) {
    if (!existsSync(cacheFile)) throw e;
    console.warn('WordPress fetch failed, using cache:', e.message);
    return JSON.parse(await readFile(cacheFile, 'utf8'));
  }
}

// ---------------------------------------------------------------- model
function model(wp) {
  const catById = Object.fromEntries(wp.cats.map(c => [c.id, c]));
  const tagById = Object.fromEntries(wp.tags.map(t => [t.id, t]));
  const seriesMap = {};
  const articles = wp.posts.map(p => {
    const cat = p.categories.map(id => catById[id]).find(c => c && TOPIC_OF[c.slug]);
    const tagObjs = p.tags.map(id => tagById[id]).filter(Boolean);
    const fmtTag = tagObjs.find(t => ['analysis', 'explainer', 'brief'].includes(t.slug));
    const seriesTags = tagObjs.filter(t => decode(t.name).startsWith('Series:'));
    let html = p.content.rendered;
    const cut = html.indexOf('kak-series-box');
    if (cut > -1) html = html.slice(0, html.lastIndexOf('<div', cut));
    html = html.replace(/<(p|div)[^>]*>\s*(?:<(?:strong|em|b)>)*\s*Actual publication date:[^<]*(?:<\/(?:strong|em|b)>)*\s*<\/\1>/gi, '').replace(/(?:<(?:strong|em|b)>)+\s*Original historical event date:\s*([^<]*?)\.?\s*(?:<\/(?:strong|em|b)>)+\s*/gi, '').replace(/Actual publication date:\s*\d{1,2} \w+ \d{4}\.?/gi, '').replace(/Original historical event date:\s*\d{1,2} \w+ \d{4}\.?/gi, '').replace(/\sstyle="[^"]*"/g, '').replace(/<p>\s*<\/p>/g, '');
    const a = {
      id: p.id, slug: p.slug, date: p.date, modified: p.modified, wpLink: p.link,
      url: `/a/${p.slug}/`,
      title: decode(strip(p.title.rendered)),
      excerpt: decode(strip(p.excerpt.rendered)).replace(/\s*Continue reading.*$/i, '').replace(/^\s*Original historical event date:.*?\b\d{4}\.\s*/i, '').replace(/^\s*Actual publication date:.*?\b\d{4}\.\s*/i, '').replace(/\s*\[…\]\s*$/, '…'),
      html, topic: cat ? TOPIC_OF[cat.slug] : 'economy',
      format: fmtTag ? (fmtTag.slug === 'analysis' ? 'Analysis' : fmtTag.slug === 'explainer' ? 'Explainer' : 'Brief') : 'Analysis',
      series: seriesTags.map(t => ({ slug: t.slug.replace(/^series-/, ''), name: decode(t.name).replace(/^Series:\s*/, ''), description: decode(strip(t.description)) })),
      minutes: mins(p.content.rendered), special: tagObjs.some(t => t.slug === 'saturday-special'),
    };
    for (const s of a.series) (seriesMap[s.slug] ||= { ...s, items: [] }).items.push(a);
    return a;
  }).sort((x, y) => y.date.localeCompare(x.date));
  for (const s of Object.values(seriesMap)) s.items.sort((x, y) => x.date.localeCompare(y.date));
  const series = Object.values(seriesMap).sort((x, y) => y.items.at(-1).date.localeCompare(x.items.at(-1).date));
  const topicDesc = {};
  return { articles, series, topicDesc };
}

function findRelated(articles, keys, n = 3) {
  const out = [];
  for (const k of keys || []) {
    const toks = k.toLowerCase().split('-').filter(t => t.length > 2);
    const hit = articles.find(a => !out.includes(a) && toks.every(t => (a.slug + ' ' + a.title.toLowerCase()).includes(t)))
      || articles.find(a => !out.includes(a) && a.slug === k);
    if (hit) out.push(hit);
    if (out.length >= n) break;
  }
  return out;
}

// ---------------------------------------------------------------- layout
const tapeVal = (ind, v) => `${ind.prefix || ''}${Number(v).toLocaleString('en-IN', { minimumFractionDigits: ind.decimals, maximumFractionDigits: ind.decimals })}${ind.unit === '%' ? '%' : ''}`;
const tickPeriod = (iso, label = '') => `<span class="p">${esc(isoOrMonth(iso))}${label ? ' · ' + esc(label) : ''}</span>`;
// The logo: a crown knocked on its side, which reads as a K. Files for other uses are in static/brand.
const LOGO = '/brand/tab.svg?v=3';
const MARK = `<svg class="mark" viewBox="200 170 620 660" aria-hidden="true"><rect x="226" y="222" width="140" height="556" rx="18" fill="currentColor"/><path d="M432 412 690 262 576 500 690 738 432 588Z" fill="currentColor" stroke="currentColor" stroke-width="40" stroke-linejoin="round"/><circle cx="752" cy="236" r="56" fill="#DE2A22"/><circle cx="752" cy="764" r="56" fill="#DE2A22"/></svg>`;
// Search engines cut titles at about 60 characters and descriptions at about 160.
const TAGLINE = 'India’s economy, explained with the official numbers';
const SUFFIX = ' · The Kakistocrat';
function seoTitle(t) { if (!t) return 'The Kakistocrat: India’s economy, with the evidence'; if ((t + SUFFIX).length <= 62) return t + SUFFIX; if (t.length <= 65) return t;
  const head = t.split(/: | \| /)[0]; if (head.length >= 24 && head.length <= 65) return (head + SUFFIX).length <= 62 ? head + SUFFIX : head; return t; }
function seoDesc(d) { d = String(d || '').replace(/\s+/g, ' ').trim(); if (d.length <= 158) return d; const cutAt = d.slice(0, 158), dot = Math.max(cutAt.lastIndexOf('. '), cutAt.lastIndexOf('? ')); if (dot > 80) return cutAt.slice(0, dot + 1); return cutAt.slice(0, 155).replace(/[\s,;:]+\S*$/, '') + '…'; }

// Page titles for search results: what people type, in under 60 characters. The page itself keeps its short name.
const SEARCH_TITLES = {
  '/guess/': 'Guess the number: a daily India economy game', '/following/': 'India’s economy: the big stories and next dates',
  '/quiz/': 'India economy quiz: five questions every week', '/history/': 'India repo rate, inflation, GST and rupee history',
  '/beat-the-rbi/': 'Beat the RBI: guess India’s next inflation number',
  '/archive/': 'Articles on India’s economy and politics', '/series/': 'Article series on India’s economy', '/research/': 'India economy research with data and method',
  '/magazine/': 'India economy magazine, free PDF every month', '/ledger/': 'India policy tracker: promises and results', '/government/ministries/': 'India’s ministries: budgets and decisions', '/government/parliament/': 'Bills in India’s Parliament: passed and pending', '/forecasts/': 'India economy forecasts, scored in public', '/desk/': 'India’s economy today: markets and latest data',
  '/desk/calendar/': 'India economic calendar: CPI, GDP, RBI dates', '/economy/': 'India’s economy in numbers: latest indicators', '/economy/growth/': 'India GDP growth rate by quarter and year',
  '/economy/jobs/': 'India unemployment rate and wages, monthly', '/economy/prices/': 'India inflation rate: CPI, food and core', '/economy/food/': 'India monsoon, reservoirs, sowing, food prices',
  '/economy/budget/': 'Union Budget 2026-27: fiscal deficit tracker', '/economy/gst/': 'GST collections by month and state', '/economy/industry/': 'India industrial production (IIP) growth',
  '/economy/activity/': 'UPI, fuel demand and India activity index', '/markets/': 'Nifty 50 today: chart, P/E and sectors', '/economy/rates/': 'RBI repo rate, bond yields and Treasury bills',
  '/economy/banks/': 'India bank loan and FD interest rates', '/economy/money/': 'India bank credit, deposits and money supply', '/economy/mpc/': 'RBI MPC votes: every member, every meeting',
  '/economy/rbi-forecasts/': 'RBI inflation forecasts against what happened', '/companies/': 'Nifty 500 companies by market value', '/markets/flows/': 'FPI and mutual fund flows into Indian shares',
  '/commodities/': 'Commodity prices: oil, gold, metals, fertiliser', '/external/': 'Rupee to dollar and India’s forex reserves', '/external/balance-of-payments/': 'India current account and balance of payments',
  '/trade/': 'India’s exports and imports by country', '/hormuz/': 'Ships through the Strait of Hormuz, daily', '/states/': 'Indian states compared: income, growth, debt',
  '/states/government/': 'Chief ministers, state debt and cash transfers', '/districts/': 'India district map: literacy, water, toilets', '/world/': 'India’s GDP rank in the world, 1990 to 2031',
  '/explore/': 'India economic data: every series', '/charts/': 'Compare any two Indian data series', '/api/': 'Free India economic data: JSON and CSV',
};
// company pages with only a price table: readers can use them, search engines are asked to leave them out
const THIN = new Set();
// data pages that lead to a full table of past figures
const PAST = { '/economy/rates/': ['/history/repo-rate/', 'Every repo rate change since 2019'], '/economy/prices/': ['/history/inflation/', 'Inflation for every month since 2012'], '/economy/gst/': ['/history/gst/', 'GST for every month since 2020'], '/external/': ['/history/rupee-dollar/', 'The dollar rate, year by year'] };
const DATA_PAGES = new Set(['/economy/growth/', '/economy/jobs/', '/economy/prices/', '/economy/food/', '/economy/budget/', '/economy/gst/', '/economy/industry/', '/economy/activity/', '/economy/rates/', '/economy/banks/', '/economy/money/', '/economy/mpc/', '/economy/rbi-forecasts/', '/markets/flows/', '/commodities/', '/external/', '/external/balance-of-payments/', '/trade/', '/hormuz/', '/states/', '/states/government/', '/districts/']);
function layout({ title, description = '', path = '/', body = '', canonical, tape, active = '', type = 'website', ogImage, jsonld, noindex }) {
  const S = sectionOf(path), area = areaOf(path), tab = tabOf(S, path), cls = S?.cls || (path === '/' ? 'home' : 'read');
  // every page head becomes the section's note: solid colour, white engraving; the tabs above it say where you are, so the old label goes
  if (body.includes('<div class="mk-top"><div class="wrap">')) body = body.replace('<div class="mk-top"><div class="wrap">', `<div class="mk-top ip-top ph-top"><div class="wrap">`);
  if (body.includes('class="mk-top ip-top')) body = body.replace(/(<div class="mk-top ip-top[\s\S]*?)<span class="kicker">(?!NSE)[\s\S]*?<\/span>(?=\s*<h1)/, '$1');
  // the heading says the same thing as the menu entry that led here
  const OWN = /^\/(government|government\/ministries|government\/parliament|industry|daily-life|industry\/houses|research\/[a-z0-9-]+|archive|series|research|ledger|forecasts|charts|explore|api|trade|hormuz)\/$|^\/desk\/|^\/economy\/(rbi-forecasts|mpc)\//;
  if (tab && tab[0] === path && !OWN.test(path)) body = body.replace(/<h1>[\s\S]*?<\/h1>/, `<h1>${esc({ '/economy/': 'India’s economy at a glance' }[path] || tab[1])}</h1>`);
  const full = seoTitle(SEARCH_TITLES[path] || title), desc = seoDesc(description), img = ogImage ? BASE_URL + ogImage : `${BASE_URL}/og/${ogSlug(path, active)}.png`;
  if (path === '/') jsonld = { '@context': 'https://schema.org', '@graph': [{ '@type': 'WebSite', name: 'The Kakistocrat', url: BASE_URL + '/', inLanguage: 'en-GB', description: desc, publisher: { '@id': BASE_URL + '/#org' } }, { '@type': 'Organization', '@id': BASE_URL + '/#org', name: 'The Kakistocrat', url: BASE_URL + '/', logo: BASE_URL + '/icons/apple-touch-icon.png', founder: { '@id': BASE_URL + '/#author' }, sameAs: [`https://${SITE}/`, 'https://www.linkedin.com/company/the-kakistocrat/', 'https://x.com/theKakistocrat', 'https://www.instagram.com/thekakistocrat/', 'https://t.me/kakistocrat_india'] }, { '@type': 'Person', '@id': BASE_URL + '/#author', name: 'Arinjai Das', url: `https://${SITE}/about/` }] };
  if (!jsonld && title) { const trail = [['Home', '/'], ...(S ? [[S.name, S.url]] : []), [title, path]].filter(([, u], i, a) => a.findIndex(x => x[1] === u) === i);
    jsonld = { '@context': 'https://schema.org', '@graph': [{ '@type': path.startsWith('/s/') ? 'Dataset' : 'WebPage', name: title, description: desc, url: BASE_URL + path, ...(path.startsWith('/s/') ? { license: 'https://data.gov.in/government-open-data-license-india', creator: { '@type': 'Organization', name: 'The Kakistocrat' } } : { isPartOf: { '@type': 'WebSite', name: 'The Kakistocrat', url: BASE_URL + '/' } }), inLanguage: 'en-GB' }, { '@type': 'BreadcrumbList', itemListElement: trail.map(([name, u], i) => ({ '@type': 'ListItem', position: i + 1, name, item: BASE_URL + u })) }] };
    if (path.startsWith('/s/')) delete jsonld['@graph'][0].license;
    if (DATA_PAGES.has(path) || /^\/(state|history)\/[^/]+\/$/.test(path)) jsonld['@graph'].push({ '@type': 'Dataset', name: SEARCH_TITLES[path] || title, description: desc.length < 50 ? desc + ' Free to download from The Kakistocrat.' : desc, url: BASE_URL + path, isAccessibleForFree: true, creator: { '@type': 'Person', name: 'Arinjai Das' }, spatialCoverage: path.startsWith('/state/') ? `${title.split(/[:,]/)[0]}, India` : 'India', ...(/^\/history\/[^/]+\/$/.test(path) ? { distribution: [{ '@type': 'DataDownload', encodingFormat: 'text/csv', contentUrl: BASE_URL + path + 'data.csv' }] } : {}), includedInDataCatalog: { '@type': 'DataCatalog', name: 'The Kakistocrat data', url: BASE_URL + '/api/' } }); }
  const at = S ? S.tabs.findIndex(t => tab && t[0] === tab[0]) : -1, long = path.startsWith('/a/');
  const chev = '<svg class="cv" width="12" height="8" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5 6 6.5 11 1.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>';
  const bar = !S || long ? '' : `<nav class="abar k-${S.cls}" aria-label="${esc(S.name)} pages"><div class="wrap"><div class="bar-l">${S.tabs.map(([u, t]) => `<a href="${u}"${tab && tab[0] === u ? ' aria-current="page"' : ''}>${esc(t)}</a>`).join('')}</div></div></nav>`;
  const prev = at > 0 ? S.tabs[at - 1] : null, next = at >= 0 && at < S.tabs.length - 1 ? S.tabs[at + 1] : null;
  const onward = S && !long && at >= 0 && S.tabs.length > 1 ? `<nav class="onward k-${S.cls}" aria-label="More in ${esc(S.name)}"><div class="wrap">${[[prev, 'Previous'], [next, 'Next']].map(([t, l]) => t ? `<a href="${t[0]}" class="${l === 'Next' ? 'nx' : 'pv'}"><span>${l}</span><b>${esc(t[1])}</b><em>${esc(t[2])}</em></a>` : '<i></i>').join('')}</div></nav>` : '';
  // every data page ends with the articles on its subject, and says so at the top
  const reading = globalThis.__ARTS && readingFor(path, { articles: globalThis.__ARTS, industry: globalThis.__CO_IND?.[path], body });
  let read = '';
  if (reading?.list.length) { const tk = TOPIC_ORDER.find(k => TOPICS[k].name === S?.name) || reading.list[0].topic, t = TOPICS[tk], nT = globalThis.__ARTS.filter(a => a.topic === tk).length;
    read = `<section class="read-on" id="articles" aria-labelledby="read-h"><div class="wrap"><h2 id="read-h">Articles on this subject</h2><div class="ro-g">${reading.list.map(a => `<a href="${a.url}"><h3>${esc(a.title)}</h3><p>${esc(a.excerpt)}</p><span>${esc(shortDate(a.date))}, ${a.minutes} min read</span></a>`).join('')}</div><p class="ro-all"><a href="/topic/${tk}/">All ${nT} articles in ${esc(t.name)}</a><a href="/archive/">Search every article</a></p></div></section>`;
    body = body.replace(/(<div class="mk-top ip-top[\s\S]*?<\/h1>(?:\s*<p class="dek[^>]*>[\s\S]*?<\/p>)?)/, `$1<p class="ro-jump"><a href="#articles">Read ${reading.list.length} articles on this subject</a>${PAST[path] ? ` <a href="${PAST[path][0]}">${PAST[path][1]}</a>` : ''}</p>`); }
  const topicStyle = TOPICS[active] ? ` style="--sec:${TOPICS[active].note || TOPICS[active].color}"` : '';
  return `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${esc(full)}</title><meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${esc(canonical || BASE_URL + path)}"><meta name="robots" content="${noindex ? 'noindex,follow' : 'max-image-preview:large'}">${path === '/' ? '<meta name="google-site-verification" content="eoMZKMwaDAD4iBjqoaAYCe31kYsCTYcRYAbV2nCENKI">' : ''}
<meta property="og:title" content="${esc(title || 'The Kakistocrat')}"><meta property="og:description" content="${esc(desc)}"><meta property="og:type" content="${type}"><meta property="og:url" content="${esc(BASE_URL + path)}"><meta property="og:image" content="${img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="${img}">

<link rel="stylesheet" href="/styles.css?v=${BUILT.getTime()}"><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#F6B801">${jsonld ? `<script type="application/ld+json">${JSON.stringify(jsonld).replace(/</g, '\\u003c')}</script>` : ''}<script src="/chartkit.js?v=${BUILT.getTime()}" defer></script><link rel="alternate" type="application/rss+xml" title="The Kakistocrat" href="/feed.xml">
<link rel="icon" href="/favicon.ico?v=3" sizes="32x32"><link rel="icon" type="image/svg+xml" href="${LOGO}" media="(prefers-color-scheme: light)"><link rel="icon" type="image/svg+xml" href="/brand/tab-dark.svg?v=3" media="(prefers-color-scheme: dark)"><link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
</head><body class="sec-${cls}"${topicStyle}>
<a class="sr skip" href="#main">Skip to content</a>
<header class="mast"><div class="wrap">
<a class="brand" href="/">${MARK}The Kakistocrat</a>
<p class="tag">${TAGLINE}</p>
<a href="/explore/" data-qs class="find" aria-label="Search"><svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true"><circle cx="6.5" cy="6.5" r="5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M10.4 10.4 15 15" stroke="currentColor" stroke-width="1.8"/></svg><span>Search</span></a>
<a class="join" href="https://${SITE}/join/">Get the Sunday email</a>
<button type="button" class="menu-btn" aria-expanded="false" aria-controls="menu" aria-label="Menu"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path class="l1" d="M3 6.5h18"/><path class="l2" d="M3 12h18"/><path class="l3" d="M3 17.5h18"/></svg><span>Menu</span></button>
</div></header>
${path === '/' ? `<p class="tag-m">${TAGLINE}</p>` : ''}
<div class="navbar"><div class="wrap">
<nav class="menu" id="menu" aria-label="Main">${SECTIONS.map(x => `<div class="ma k-${x.cls}"${x === S ? ' data-here' : ''}><a class="ma-t" href="${x.url}">${esc(x.name)}${chev}</a><div class="mp${x.tabs.length > 6 ? ' two' : ''}"><ul>${x.tabs.map(([u, t, d]) => `<li><a href="${u}"${tab && x === S && tab[0] === u ? ' aria-current="page"' : ''}><b>${esc(t)}</b><span>${esc(d)}</span></a></li>`).join('')}</ul>${x.name === 'Articles' ? `<p class="mp-t">${TOPIC_ORDER.map(t => `<a href="/topic/${t}/">${esc(TOPICS[t].name)}</a>`).join('')}</p>` : ''}</div></div>`).join('')}<a class="menu-sub" href="https://${SITE}/join/">Get the Sunday email<span>One letter a week, free</span></a></nav>
<nav class="qn" aria-label="Quick links"><div class="qn-s">${SECTIONS.map(x => `<a href="${x.url}" class="k-${x.cls}${x === S ? ' on' : ''}">${esc(x.name)}</a>`).join('')}</div><div class="qn-p">${PICKS.map(([u, t]) => `<a href="${u}"${u === path ? ' class="on" aria-current="page"' : ''}>${esc(t)}</a>`).join('')}</div></nav>
</div></div>
${bar}
<main id="main">${path === '/' ? body : gloss(body)}${read}</main>
${onward}
<footer class="foot"><div class="wrap foot-grid">
<div class="foot-id"><div><a class="brand" href="/">${MARK}The Kakistocrat</a><p>${TAGLINE}. Written by Arinjai Das.</p><p><a class="foot-join" href="https://${SITE}/join/">Get the Sunday email</a></p></div><div><p><a href="https://${SITE}/about/">About</a> <a href="https://${SITE}/contact/">Contact</a> <a href="/corrections/">Corrections</a> <a href="https://${SITE}/corrections-and-methodology/">Methods</a> <a href="/feed.xml">RSS</a></p><p>Follow: <a href="https://t.me/kakistocrat_india">Telegram</a> <a href="https://www.instagram.com/thekakistocrat/">Instagram</a> <a href="https://www.linkedin.com/company/the-kakistocrat/">LinkedIn</a> <a href="https://x.com/theKakistocrat">X</a></p><p class="meta">Data last updated ${esc(longDate(new Date(BUILT.getTime() + 330 * 60000).toISOString()))}. Articles are also published at <a href="https://${SITE}/">thekakisto.wordpress.com</a>. This site counts visits without cookies.</p></div></div>
${SECTIONS.map(a => `<div><h2><a href="${a.url}">${esc(a.name)}</a></h2><ul>${a.tabs.map(([u, t]) => `<li><a href="${u}">${esc(t)}</a></li>`).join('')}</ul></div>`).join('')}
</div></footer>
<script src="/app.js?v=${BUILT.getTime()}" defer></script><script src="/search.js?v=${BUILT.getTime()}" defer></script>
</body></html>`;
}

// What search engines are told about an article. The date is given only where WordPress's own order of posts agrees with it.
function articleLd(a, m) {
  const sure = !m.articles.some(b => b.id < a.id && b.date > a.date), at = d => `${d.slice(0, 19)}+05:30`, img = shareImage(a), url = BASE_URL + a.url;
  return { '@context': 'https://schema.org', '@graph': [{ '@type': 'Article', '@id': url + '#article', headline: a.title, description: seoDesc(a.excerpt), url, mainEntityOfPage: url, inLanguage: 'en-GB', isAccessibleForFree: true, articleSection: TOPICS[a.topic].name, ...(img ? { image: [BASE_URL + img] } : {}), ...(sure ? { datePublished: at(a.date) } : {}), dateModified: at(a.modified),
    author: { '@type': 'Person', '@id': BASE_URL + '/#author', name: 'Arinjai Das', url: `https://${SITE}/about/` }, publisher: { '@type': 'Organization', '@id': BASE_URL + '/#org', name: 'The Kakistocrat', url: BASE_URL + '/', logo: { '@type': 'ImageObject', url: BASE_URL + '/icons/apple-touch-icon.png' } } },
    { '@type': 'BreadcrumbList', itemListElement: [['Home', '/'], [TOPICS[a.topic].name, `/topic/${a.topic}/`], [a.title, a.url]].map(([name, u], i) => ({ '@type': 'ListItem', position: i + 1, name, item: BASE_URL + u })) }] };
}

// ---------------------------------------------------------------- components
const kicker = a => `<span class="kicker desk" style="--desk:${TOPICS[a.topic].color}">${esc(TOPICS[a.topic].short)}</span>`;
const fmtBadge = a => a.format === 'Analysis' ? '' : ` <span class="fmt ${a.format.toLowerCase()}">${a.format}</span>`;
const metaLine = a => `<div class="meta">${esc(shortDate(a.date))} · ${a.minutes} min</div>`;
const card = (a, size = 'h-3', dek = true) => `<a class="story" href="${a.url}">${kicker(a)}${fmtBadge(a)}<h3 class="${size}">${esc(a.title)}</h3>${dek ? `<p class="dek sm">${esc(a.excerpt)}</p>` : ''}${metaLine(a)}</a>`;
const stagesDone = item => Object.values(item.stage).filter(Boolean).length;
const pips = item => `<div class="pips" aria-label="${stagesDone(item)} of 5 stages reached">${['Announced','Notified','Funded','Implemented','Measured'].map(s => `<i class="${item.stage[s] ? 'on' : ''}"></i>`).join('')}</div>`;
const OG = new Set(existsSync('static/og') ? readdirSync('static/og').filter(f => f.endsWith('.png')).map(f => f.slice(0, -4)) : []);
const ogKey = path => (path || '/').split('/').filter(Boolean).join('-') || 'default';
// a page without its own share image borrows its topic's, then its section's
const ogSlug = (path, topic) => [ogKey(path), topic && `topic-${topic}`, { company: 'companies', country: 'world' }[(path || '').split('/')[1]], ogKey(sectionOf(path || '/')?.url)].find(k => OG.has(k)) || 'default';
// plain links, so no social network's code runs on the page
const shareRow = a => { const u = encodeURIComponent(BASE_URL + a.url), t = encodeURIComponent(a.title); return `<div class="share"><span>Share this</span><a href="https://www.linkedin.com/sharing/share-offsite/?url=${u}" target="_blank" rel="noopener">LinkedIn</a><a href="https://wa.me/?text=${t}%20${u}" target="_blank" rel="noopener">WhatsApp</a><a href="https://x.com/intent/post?text=${t}&amp;url=${u}" target="_blank" rel="noopener">X</a><button type="button" data-copy="${esc(BASE_URL + a.url)}">Copy link</button></div><script>document.querySelector('[data-copy]').addEventListener('click',e=>{const b=e.currentTarget;(navigator.clipboard?navigator.clipboard.writeText(b.dataset.copy):Promise.reject()).then(()=>{b.textContent='Copied'}).catch(()=>{prompt('Copy this link',b.dataset.copy)});setTimeout(()=>{b.textContent='Copy link'},2500)})</script>`; };
// one line at the end of an article and on the Desk; no pop-ups anywhere
const subscribeBox = (h = 'One email on Sunday', p = 'What moved in India’s economy, and what it means.') => `<section class="sub-box"><div><h2>${h}</h2><p>${p}</p></div><a href="https://${SITE}/join/">Subscribe by email</a></section>`;
const pageHead = (kick, title, p, cards = '') => `<div class="mk-top ip-top ph-top"><div class="wrap"><header class="mk-head"><div><span class="kicker">${kick}</span><h1>${esc(title)}</h1>${p ? `<p class="dek sm">${p}</p>` : ''}</div></header>${cards ? `<div class="mk-cards">${cards}</div>` : ''}</div></div>`;

// ---------------------------------------------------------------- pages
const evDate = d => new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });
// the easiest ways in for someone new, with real covers
function startHere() {
  const mag = newest('magazine'), ten = newest('ten-charts'), I = mag && existsSync(`data/magazine/${mag}.json`) ? JSON.parse(readFileSync(`data/magazine/${mag}.json`, 'utf8')) : null;
  const card = (u, img, t, d, w, h) => `<a class="sh-c" href="${u}"><img src="${img}" width="${w}" height="${h}" alt="" loading="lazy"><span><b>${esc(t)}</b><em>${esc(d)}</em></span></a>`;
  const box = (u, t, d) => `<a href="${u}"><b>${esc(t)}</b><em>${esc(d)}</em></a>`;
  return `<section class="band" aria-labelledby="new"><h2 class="h2" id="new">New here? Start with these</h2><div class="sh">${mag ? card(`/magazine/${mag}.pdf`, thumb('magazine', mag), `The ${MONTHS[+mag.slice(5) - 1]} magazine`, `${I ? I.cover.title + '. ' : ''}The month in one file.`, 910, 1287) : ''}${ten ? card(`/ten-charts/${ten}.pdf`, thumb('ten-charts', ten), 'The economy in ten charts', 'One chart a page, in plain words.', 1080, 1350) : ''}<div class="sh-2">${box('/guess/', 'Guess the number', 'A new one every day, six tries')}${box('/following/', 'Stories I’m following', 'Where each big issue stands')}${box('/beat-the-rbi/', 'Beat the RBI', 'Guess the next inflation number')}${box('/quiz/', 'Weekly quiz', 'Five questions on the news')}</div></div></section>`;
}
// The front page leads with a real story, never the Sunday email or a notice. A Saturday special leads for two days.
// To hold a story at the top: data/front.json, { "lead": 1900, "until": "2027-01-05" }.
const NOTICE = a => /^This week in India|^What to expect from The Kakistocrat|Daily Desk,/i.test(a.title);
export function frontOrder(articles, now = BUILT) {
  const real = articles.filter(a => !NOTICE(a)), F = existsSync('data/front.json') ? JSON.parse(readFileSync('data/front.json', 'utf8')) : {};
  const held = F.lead && F.until >= now.toISOString().slice(0, 10) && real.find(a => a.id === F.lead);
  const lead = held || real.find(a => a.special && now - new Date(a.date + '+05:30') < 48 * 36e5) || real[0];
  return [lead, ...real.filter(a => a !== lead)];
}
// what each release is about, for people who don't know its name
const EVENT_PLAIN = [[/^CPI/, 'inflation'], [/^WPI/, 'wholesale prices'], [/^Merchandise trade/, 'exports and imports'], [/core industries/, 'coal, steel, power and other basics'], [/^Industrial production/, 'what factories made'], [/^GST/, 'GST collected'], [/^UPI/, 'UPI payments'], [/^Union government/, 'what the government has earned and spent'], [/^Quarterly GDP/, 'how fast the economy grew']];
const eventPlain = e => { const hit = EVENT_PLAIN.find(([r]) => r.test(e.name)); if (!hit) return e.name.replace('RBI monetary policy decision', 'The RBI decides its interest rate'); const ref = (e.ref || '').replace(/ \d{4}$/, ''); return hit[1].startsWith('w') && !hit[1].startsWith('wholesale') || hit[1].startsWith('how') ? `${hit[1][0].toUpperCase()}${hit[1].slice(1)}${ref ? `, ${ref}` : ''}` : ref ? `${ref} ${hit[1]}` : hit[1][0].toUpperCase() + hit[1].slice(1); };
// a state's numbers beside India's, for the reader who picks one; the choice stays on their own device
const stateSlug = n => slugify(n);
const myStates = S => S.states.map(s => ({ n: s.name, u: `/state/${stateSlug(s.name)}/`, r: ['cpi', 'pcIncome', 'growth', 'debt'].map(k => S.indicators.find(i => i.id === k)).filter(i => i && s[i.id] != null).map(i => { const f = v => i.fmt === 'inr' ? `₹${Math.round(v).toLocaleString('en-IN')}` : `${v.toFixed(i.fmt === 'pct2' ? 2 : 1)}%`; return [i.label, f(s[i.id]), S.allIndia[i.id] == null ? '' : `India: ${f(S.allIndia[i.id])}`, i.year.replace(' (BE)', ', budget estimate')]; }) })).sort((a, b) => a.n.localeCompare(b.n));
function home(m, X = {}) {
  const say = plain(X), A = frontOrder(m.articles), [lead, ...rest] = A, three = rest.slice(0, 3), more = A.filter(a => a !== lead && !three.includes(a)).slice(0, 7);
  const P0 = paperOf(lead), nums = ['prices', 'loans', 'jobs', 'rupee'].map(say).filter(Boolean);
  // the same four stories and four figures, for the blog's front page: scripts/blog.py
  writeFile('/tmp/kak-front.json', JSON.stringify({ count: m.articles.length, nums: nums.map(({ label, big, url, say: s, what }) => ({ label, big, url, say: s, what })), top: [lead, ...three].map(a => { const r = recordOf(a); return { id: a.id, title: a.title, excerpt: a.excerpt, wp: a.wpLink, url: BASE_URL + a.url, topic: TOPICS[a.topic].name, day: longDate(a.date), bg: paperOf(a).bg, pic: hasPic(a) ? r.pic : '', alt: r.alt || '' }; }) })).catch(() => {});
  const SER = m.series.slice(0, 4), seen = new Set(), ev = (globalThis.__EVENTS || []).filter(e => e.rule !== 'weekday' && !/Weekly Statistical/.test(e.name)).slice(0, 6);
  const by = (a, f) => `${esc(TOPICS[a.topic].name)}, ${esc(f(a.date))}`;
  return `<div class="home"><h1 class="sr">The Kakistocrat: ${TAGLINE}</h1>
<section class="hero" style="--bg:${P0.bg};--fg:${P0.fg}" aria-label="Main story"><a class="hero-in" href="${lead.url}"><div class="hero-t"><h2>${esc(lead.title)}</h2><p>${esc(lead.excerpt)}</p><span class="by">${by(lead, longDate)}</span></div>${cover(lead, { eager: true, describe: true, sizes: '(max-width:900px) 100vw, 600px' })}</a></section>
<section class="band three" aria-label="More stories">${three.map(a => `<a class="st" style="--bg:${paperOf(a).bg};--fg:${paperOf(a).fg}" href="${a.url}"><span class="st-t"><h3>${esc(a.title)}</h3><span class="meta">${by(a, d => longDate(d).replace(/ \d{4}$/, ''))}</span></span>${cover(a)}</a>`).join('')}</section>
<section class="since" id="since" hidden aria-label="New since your last visit"><div class="band"></div><script type="application/json">${JSON.stringify({ a: m.articles.slice(0, 25).map(a => [a.date, a.title, a.url]), n: nums.map(n => [n.label, n.big, n.url]) }).replace(/</g, '\\u003c')}</script></section>
<section class="now" aria-labelledby="now"><div class="band"><div class="now-h"><h2 id="now">How India’s economy is doing</h2><a href="/economy/">See every number</a></div><div class="nums">${nums.map(n => `<a href="${n.url}"><b>${n.label}</b><strong>${n.big}</strong><span>${esc(n.say)}</span><em>${esc(n.what)}</em></a>`).join('')}</div>
<div class="mine" id="mine"><label for="mine-s">Your state</label><select id="mine-s"><option value="">Choose a state</option>${X.states.states.map(s => s.name).sort().map(n => `<option>${esc(n)}</option>`).join('')}</select><p class="mine-n">See its prices, income and debt here each time you visit. Your choice stays on this device.</p><div class="nums" id="mine-r" aria-live="polite"></div></div></div></section>
${startHere()}
<section class="band low"><div><h2 class="ruled">More articles</h2>${more.map(a => `<a class="li" href="${a.url}">${esc(a.title)}</a>`).join('')}<a class="go" href="/archive/">All ${m.articles.length} articles</a></div>
<div><h2 class="ruled">Coming up</h2>${ev.map(e => `<a class="dt" href="${e.url}"><time datetime="${e.date}">${esc(evDate(e.date))}</time><span>${esc(eventPlain(e))}</span></a>`).join('')}<a class="go" href="/desk/calendar/">Full calendar</a></div></section>
<section class="band ser" aria-labelledby="ser"><div class="ser-h"><h2 class="h2" id="ser">Series</h2><a class="go" href="/series/">All ${m.series.length} series</a></div><div class="ser-g">${SER.map((x, i) => `<a href="/series/${x.slug}/" style="--bg:${PAPERS[[5, 3, 0, 1][i]][0]};--fg:${PAPERS[[5, 3, 0, 1][i]][1]}"><b>${esc(x.name)}</b><span>${esc(x.description.replace(/'/g, "’"))}</span><em>${x.items.length} ${x.items.length === 1 ? 'article' : 'articles'}</em></a>`).join('')}</div></section>
</div>`;
}

// every page of an area, with what it answers
const directory = xs => `<div class="dr">${xs.map(S => `<div class="dr-a k-${S.cls}"><h3><a href="${S.url}">${esc(S.name)}</a></h3><ul>${S.tabs.map(([u, t, d]) => `<li><a href="${u}"><b>${esc(t)}</b><span>${esc(d)}</span></a></li>`).join('')}</ul></div>`).join('')}</div>`;
const RESEARCH = [['/research/fy26-capex/', 'Public capex'], ['/research/china-inputs/', 'Imports from China'], ['/research/fcnr-2026/', 'NRI deposits']];
function researchFront() {
  const R = RESEARCH, B = Object.fromEntries(TOOLS.map(t => [t.url, t.blurb]));
  Object.assign(B, { '/research/fy26-capex/': 'What the Centre planned to spend on roads, rail and defence, and what it spent.', '/research/china-inputs/': 'China’s share of what India imports, product group by product group.', '/research/fcnr-2026/': 'How much the RBI’s 2026 dollar-deposit window raised, set beside the balance of payments.', '/research/repo-transmission/': 'How much of the RBI’s rate moves reached loans and deposits.', '/stories/hormuz/': 'The closure of the strait, told with ship counts, oil, the rupee and India’s oil bill.' });
  return pageHead('Research', 'Research you can check', 'Longer studies published with their data and method.') +
  `<div class="wrap"><section class="block"><div class="calc r">${[...R, ['https://thekakisto.wordpress.com/2026/11/14/india-economic-year-in-review-2025-2026-growth-jobs-inflation-capital-flows/', 'The year in review, long read']].map(([u, t]) => `<a href="${u}"><b>${esc(t)}</b><span>${esc(B[u] || '')}</span></a>`).join('')}</div></section></div>`;
}

// Two parts a new article can carry, written in WordPress as an ordinary heading and list: "In short" and "What this means for you".
const unbox = h => h.replace(/<div class="wp-block-group[^"]*" style="background-color:#(?:F6B801|E6F1F8)[^"]*"[^>]*>((?:(?!<div)[\s\S])*?<\/ul>)\s*(?:<\/div>)/gi, '$1'); // the colour is for WordPress; here the box has its own
const boxes = h => unbox(h).replace(/<h[23][^>]*>\s*(In short|What this means for you)\s*<\/h[23]>\s*(<ul[\s\S]*?<\/ul>)/gi, (x, t, ul) => `<section class="${/short/i.test(t) ? 'short' : 'foryou'}"><h2>${t}</h2>${ul}</section>`);
function articlePage(a, m) {
  const t = TOPICS[a.topic];
  const sameTopic = m.articles.filter(x => x.topic === a.topic && x.id !== a.id).slice(0, 5);
  const researchCompanions = ARTICLE_RESEARCH[a.id] || [];
  const seriesBoxes = a.series.map(s => { const S = m.series.find(x => x.slug === s.slug); if (!S) return ''; return `<aside class="series-box"><span class="kicker">Part of a series</span><h2 style="margin:6px 0 4px;font:500 24px/1.2 var(--serif)"><a href="/series/${S.slug}/">${esc(S.name)}</a></h2><p class="dek sm">${esc(S.description)}</p><ol>${S.items.map(x => `${x.id === a.id ? `<li class="here"><span>${esc(x.title)}</span> <small>(you are reading this)</small></li>` : `<li><a href="${x.url}">${esc(x.title)}</a></li>`}`).join('')}</ol></aside>`; }).join('');
  const P0 = paperOf(a);
  return `<article><header class="hero art-hero" style="--bg:${P0.bg};--fg:${P0.fg}"><div class="hero-in"><div class="hero-t"><p class="hero-k"><a href="/topic/${a.topic}/">${esc(t.name)}</a>${a.format === 'Analysis' ? '' : `, ${a.format.toLowerCase()}`}${a.special ? ', Saturday special' : ''}</p>
 <h1>${esc(a.title)}</h1><p>${esc(a.excerpt)}</p>
 <p class="by">By <b>Arinjai Das</b>, ${esc(longDate(a.date))}. ${a.minutes} min read</p></div>${cover(a, { eager: true, describe: true, sizes: '(max-width:900px) 100vw, 600px' })}</div></header>
<div class="wrap art">
<div>
 <div class="prose">${boxes(a.linkedHtml || a.html)}</div>
 ${researchCompanions.length ? `<p class="companion">Work through the numbers: ${researchCompanions.map(([u, l]) => `<a href="${esc(u)}">${esc(l)}</a>`).join(', ')}</p>` : ''}
 ${a.dataCards || (a.places || []).length ? `<section class="story-space"><div class="ss-head"><span class="kicker">${a.dataFallback ? `Data on ${esc(TOPICS[a.topic].short.toLowerCase())}` : 'The data behind this story'}</span></div>
  ${a.dataCards ? `<div class="sd-cards">${a.dataCards}</div>` : ''}
  ${(a.places || []).length ? `<div class="ss-places"><span>Places in this story</span><div class="en-chips">${a.places.map(x => `<a href="${x.u}" class="sd-${x.type}">${esc(x.t)}</a>`).join('')}</div></div>` : ''}
 </section>` : ''}
 ${seriesBoxes}
 ${shareRow(a)}
 ${subscribeBox()}
 <p class="origin-note">Also published on <a href="${esc(a.wpLink)}" style="text-decoration:underline">thekakisto.wordpress.com</a>. Figures are as cited at the time of publication; check the linked sources for later revisions. <a href="${esc(a.wpLink)}#respond" style="text-decoration:underline">Leave a comment there</a>.</p>
</div>
<aside class="rail"><div class="sticky">
 ${(a.connected || []).length ? `<div class="module"><span class="kicker">Connected stories</span><p class="meta" style="margin:4px 0 6px">On the same subjects</p><div class="rule-list">${a.connected.map(c => `<a class="story" href="${c.b.url}"><h3 class="h-4">${esc(c.b.title)}</h3><div class="meta">${esc(c.shared.join(' · '))}</div></a>`).join('')}</div></div>` : ''}
 <div class="module"><span class="kicker desk" style="--desk:${t.color}">More in ${esc(t.short)}</span><div class="rule-list" style="margin-top:8px">${sameTopic.map(x => `<a class="story" href="${x.url}"><h3 class="h-4">${esc(x.title)}</h3><div class="meta">${esc(shortDate(x.date))}</div></a>`).join('')}</div></div>
</div></aside>
</div></article>`;
}

const rowStory = (a, when = shortDate(a.date)) => `<a class="row-story" href="${a.url}">${cover(a, { sizes: '180px' })}<div><p class="when"><b style="color:${TOPICS[a.topic].color}">${esc(TOPICS[a.topic].name)}</b> ${esc(when)}${a.format === 'Analysis' ? '' : `, ${a.format.toLowerCase()}`}</p><h3>${esc(a.title)}</h3><p>${esc(a.excerpt)}</p></div></a>`;
function listPage(items) { return items.map(a => rowStory(a)).join(''); }

function topicPage(slug, m) {
  const t = TOPICS[slug], items = m.articles.filter(a => a.topic === slug);
  const series = m.series.filter(s => s.items.some(a => a.topic === slug));
  const TD = m.topicData?.[slug];
  return pageHead(`<span style="color:${t.color}">Articles</span>`, t.name, esc(m.topicDesc[slug] || t.blurb)) +
  `<div class="wrap listing"><div data-more="25"><p class="meta">${items.length} articles</p>${listPage(items)}</div>
  <aside class="rail">${series.length ? `<div class="module"><span class="kicker">Series in this section</span><div class="rule-list" style="margin-top:8px">${series.map(s => `<a class="story" href="/series/${s.slug}/"><h3 class="h-4">${esc(s.name)}</h3><div class="meta">${s.items.length} parts</div></a>`).join('')}</div></div>` : ''}
  <div class="module"><span class="kicker">Other sections</span><div class="rule-list" style="margin-top:8px">${TOPIC_ORDER.filter(x => x !== slug).map(x => `<a class="story" href="/topic/${x}/"><span class="h-4" style="font:500 15px var(--serif)">${esc(TOPICS[x].name)}</span></a>`).join('')}</div></div></aside></div>` +
  (TD ? `<div class="wrap"><section class="topic-space" style="--desk:${t.color}"><div class="ss-head"><span class="kicker" style="color:${t.color}">The numbers behind ${esc(t.short.toLowerCase())}</span><span>${TD.tools.map(([u, n]) => `<a href="${u}">${esc(n)}</a>`).join(' ')}</span></div><div class="sd-cards tp">${TD.cards}</div>
   ${TD.subjects.length ? `<div class="ss-places"><span>Most discussed here</span><div class="en-chips">${TD.subjects.map(x => `<a href="${x.u}" class="sd-${x.type}">${esc(x.t)} <small>${x.n}</small></a>`).join('')}</div></div>` : ''}</section></div>` : '');
}

function seriesIndex(m) {
  return pageHead('Series', 'Series', 'Some questions need more than one article. Each series follows a single question across several articles, in the order they were published.') +
  `<div class="wrap"><div class="series-strip" style="margin-top:24px">${m.series.map((s, i) => { const [bg, fg] = PAPERS[i % 6]; return `<a class="series-card" style="background:${bg};color:${fg}" href="/series/${s.slug}/"><h3>${esc(s.name)}</h3><p>${esc(s.description)}</p><span class="n">${s.items.length} parts, latest ${esc(shortDate(s.items.at(-1).date))}</span></a>`; }).join('')}</div></div>`;
}
function seriesPage(s, review, all = []) {
  const i0 = all.indexOf(s), others = all.length > 1 ? [1, 2, 3, 4].map(k => all[(i0 + k) % all.length]).filter((o, k, L) => o !== s && L.indexOf(o) === k) : [];
  return pageHead('Series', s.name, esc(s.description)) + `<div class="wrap" style="max-width:900px;margin-top:20px">${s.items.map((a, i) => rowStory(a, `Part ${i + 1}, ${shortDate(a.date)}`)).join('')}
  ${others.length ? `<section class="dk-s"><h2>Other series</h2><ul class="dk-l">${others.map(o => `<li><a href="/series/${o.slug}/">${esc(o.name)}<em>${o.items.length} parts</em></a></li>`).join('')}</ul><a class="go" href="/series/">All series</a></section>` : ''}</div>`;
}

function archivePage(m) {
  const years = [...new Set(m.articles.map(a => a.date.slice(0, 4)))];
  const chips = (k, vals) => vals.map(([v, l]) => `<button class="chip" data-filter="${k}" data-value="${esc(v)}" aria-pressed="false">${esc(l)}</button>`).join('');
  return pageHead('Archive', 'Archive and search', `All ${m.articles.length} articles. Search by word, or filter by section, format and year.`) +
  `<div class="wrap" id="archive"><div class="search-box"><label class="sr" for="q">Search the archive</label><input id="q" type="search" placeholder="Search: inflation, tariff, rupee, Greece…" autocomplete="off"></div>
    <div class="filters"><span class="lbl">Section</span>${chips('topic', TOPIC_ORDER.map(t => [t, TOPICS[t].name]))}</div>
    <div class="filters"><span class="lbl">Format</span>${chips('format', [['Analysis','Analysis'],['Explainer','Explainer'],['Brief','Brief']])}<span class="lbl" style="margin-left:14px">Year</span>${chips('year', years.map(y => [y, y]))}</div>
  <p class="meta" id="count" aria-live="polite"></p><div id="results"></div></div><script>addEventListener('load', () => { if (location.hash === '#explainers') { const b = document.querySelector('[data-filter="format"][data-value="Explainer"]'); b && b.click(); } });</script>`;
}

function explainersPage(m) {
  const items = m.articles.filter(a => a.format === 'Explainer');
  return pageHead('Explainers', 'Explainers', 'Primers that build a subject from first principles, written to stay useful after the news moves on.') + `<div class="wrap" style="max-width:960px;margin-top:20px">${listPage(items)}</div>`;
}

function dataHub(tape, m) {
  return pageHead('Data', 'India macro data', `The figures on the tape, each with its source, the date it was checked, what changed and when the next release is due. ${esc(tape.note)}`) +
  `<div class="wrap"><div class="data-grid">${tape.indicators.map(i => { const d = i.latest.value - i.previous.value; return `<a class="ind-card" href="/s/${TAPE_S[i.id]}/"><span class="kicker">${esc(i.label)}</span><span class="v">${esc(tapeVal(i, i.latest.value))}</span><span class="chg" style="color:${d > 0 ? 'var(--up)' : d < 0 ? 'var(--down)' : 'var(--mute)'}">${d > 0 ? '▲' : d < 0 ? '▼' : '■'} from ${esc(tapeVal(i, i.previous.value))} · ${esc(i.previous.period)}</span><div class="spark" data-chart='${esc(JSON.stringify({ pts: i.history, spark: true, decimals: i.decimals, label: i.label }))}'></div><span class="meta">${esc(i.latest.period)} · next: ${esc(isoOrMonth(i.next.date))}</span></a>`; }).join('')}</div>
  <p class="meta" style="margin-top:18px">Tape last updated ${esc(longDate(tape.updated + 'T00:00:00Z'))}. Market levels are closing values, not live prices.</p></div>`;
}

function indicatorPage(i, m) {
  const rel = findRelated(m.articles, i.related);
  return pageHead('Data', i.label, esc(i.definition)) + `<div class="wrap listing"><div>
  <div style="display:flex;gap:28px;flex-wrap:wrap;align-items:flex-end;margin-bottom:12px"><div><div class="meta">${esc(i.latest.status)} · ${esc(i.latest.period)}</div><div style="font:600 46px/1.05 var(--mono)">${esc(tapeVal(i, i.latest.value))}</div></div><span class="stamp">Checked ${esc(longDate(i.checked + 'T00:00:00Z'))}</span></div>
  <div class="chart" data-chart='${esc(JSON.stringify({ pts: i.history, decimals: i.decimals, label: i.label + ' history' }))}'></div>
  <p class="meta" style="margin-top:6px">Chart shows the verified points listed in the sources below, not a continuous series.</p>
  <h2 class="col-title" style="margin-top:26px">Previous, latest, revised</h2>
  <table class="facts"><tr><th>Latest</th><td>${esc(tapeVal(i, i.latest.value))} · ${esc(i.latest.period)} (${esc(i.latest.status)})</td></tr>
  <tr><th>Previous</th><td>${esc(tapeVal(i, i.previous.value))} · ${esc(i.previous.period)}</td></tr>
  ${(i.revisions || []).map(r => `<tr><th>Revised · ${esc(r.period)}</th><td>${esc(tapeVal(i, r.first))} first estimate (${esc(longDate(r.firstDate + 'T00:00:00Z'))}) → ${esc(tapeVal(i, r.revised))} (${esc(longDate(r.revisedDate + 'T00:00:00Z'))})</td></tr>`).join('') || `<tr><th>Revisions</th><td>None recorded for this series</td></tr>`}
  <tr><th>Next release</th><td>${i.next ? `${esc(isoOrMonth(i.next.date))} · ${esc(i.next.what)}` : '—'}</td></tr></table>
  <h2 class="col-title" style="margin-top:26px">What changed</h2><p class="dek">${esc(i.context)}</p>
  <h2 class="col-title" style="margin-top:26px">Sources</h2><ul>${i.sources.map(s => `<li><a href="${esc(s.url)}" style="text-decoration:underline">${esc(s.name)}</a></li>`).join('')}</ul>
  </div><aside class="rail">${rel.length ? `<div class="module"><span class="kicker">Our analysis</span><div class="rule-list" style="margin-top:8px">${rel.map(a => `<a class="story" href="${a.url}"><h3 class="h-4">${esc(a.title)}</h3><div class="meta">${esc(shortDate(a.date))}</div></a>`).join('')}</div></div>` : ''}
  <div class="module"><span class="kicker">Other indicators</span><div class="rule-list" style="margin-top:8px">${window_tape_others(i)}</div></div></aside></div>`;
}
let __tapeRef = null; function window_tape_others(i) { return __tapeRef.indicators.filter(x => x.id !== i.id).map(x => `<a class="story" href="/s/${TAPE_S[x.id]}/" style="display:flex;justify-content:space-between"><span>${esc(x.label)}</span><b class="meta" style="color:var(--ink)">${esc(tapeVal(x, x.latest.value))}</b></a>`).join(''); }

function ledgerPage(ledger, m) {
  const arts = Object.fromEntries(m.articles.map(a => [a.slug, a]));
  return pageHead('Policy Ledger', 'The Policy Ledger', 'Selected policies tracked from <b>announced → notified → funded → implemented → measured</b>. Each card shows the promise, the document that established it, the outcome we are tracking and the date we will check again.') +
  `<div class="wrap"><div class="ledger-grid">${ledger.items.map(i => { const a = arts[i.article]; return `<article class="lcard" id="${i.id}"><div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start"><span class="kicker desk" style="--desk:${TOPICS[TOPIC_OF[i.topic]].color}">${esc(TOPICS[TOPIC_OF[i.topic]].short)}</span><span class="status ${esc(i.status)}">${esc(i.status)}</span></div>
  <h3>${esc(i.title)}</h3><p class="promise">${esc(i.promise)}</p>
  <div class="stages">${ledger.stages.map(s => `<div class="stage ${i.stage[s] ? 'done' : ''}" title="${esc(i.stageNotes?.[s] || '')}">${s}<span class="dt">${i.stage[s] ? esc(isoOrMonth(i.stage[s])) : 'Not yet'}</span></div>`).join('')}</div>
  <dl>${Object.entries(i.stageNotes || {}).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}
  <dt>Tracking</dt><dd>${esc(i.tracking)}</dd>
  <dt>Next check</dt><dd>${i.nextCheck ? esc(isoOrMonth(i.nextCheck)) + " · " : ""}${esc(i.nextCheckWhat)}</dd>
  <dt>Documents</dt><dd>${i.documents.map(d => `<a href="${esc(d.url)}">${esc(d.name)}</a>`).join('<br>')}</dd>
  ${a ? `<dt>Our analysis</dt><dd><a href="${a.url}">${esc(a.title)}</a></dd>` : ''}</dl></article>`; }).join('')}</div>
  <p class="meta" style="margin-top:18px">A stage is marked only when a document shows it happened. “Measured” requires published outcome data, not an announcement.</p></div>`;
}

function forecastsPage(fc) {
  const rows = fc.calls.map(c => `<tr><td>${esc(c.made)}</td><td>${esc(c.call)}</td><td>${esc(c.probability)}</td><td>${esc(c.changeMind)}</td><td>${esc(c.resolves)}</td><td>${esc(c.result || 'Open')}</td></tr>`).join('');
  return pageHead('Forecast Book', 'The Forecast Book', esc(fc.method)) + `<div class="wrap" style="max-width:1000px">
  ${rows ? `<div class="prose" style="max-width:none"><table><thead><tr><th>Made</th><th>Call</th><th>Probability</th><th>What would change it</th><th>Resolves</th><th>Result</th></tr></thead><tbody>${rows}</tbody></table></div>` :
  `<div class="module" style="margin-top:24px;max-width:720px"><h3>No calls recorded yet</h3><p>The first calls will be entered on the day they are made. Each will name a clearly defined event, a probability, the evidence that would change the view and the date it resolves. Revisions will sit beside the original call, so the record shows how the judgement moved.</p><p>Until then, every analysis on the site ends with a section on what would change its judgement.</p></div>`}
  <h2 class="col-title" style="margin-top:30px">How calls are scored</h2><div class="prose" style="margin-top:8px;font-size:16.5px"><p>Each resolved call gets a Brier score: the squared difference between the stated probability and the outcome (1 if it happened, 0 if not). A perfect call scores 0; a coin-flip scores 0.25 on average. The running average across all resolved calls is the headline measure of judgement.</p></div></div>`;
}

function shockLab(tape) {
  const brent = tape.indicators.find(i => i.id === 'brent'), inr = tape.indicators.find(i => i.id === 'inr');
  const b = brent.latest.value, r = inr.latest.value;
  const ctrl = (id, label, min, max, step, val, hint) => `<div class="ctrl"><label for="${id}">${label}<output for="${id}"></output></label><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${val}">${hint ? `<div class="hint">${hint}</div>` : ''}</div>`;
  return pageHead('Shock Lab', 'Oil and the rupee: who pays?', 'Set a starting point and a shock for crude prices and the exchange rate. The calculator shows the change in an importer’s rupee bill, how much of it comes from oil and how much from the rupee, and what happens at the pump depending on how much of the cost is passed on.') +
  `<div class="wrap lab" id="shocklab"><div class="controls">
  <h2 class="col-title">Starting point</h2>
  ${ctrl('brent0', 'Brent, $/bbl', 40, 160, 0.5, b, `Default: about $${b}, ${brent.latest.period.replace(/^Around, /, '')}`)}
  ${ctrl('inr0', 'Rupees per dollar', 70, 110, 0.01, r, `Default: ${r}, ${inr.latest.period.replace(/^Close, /, 'close on ')}`)}
  <h2 class="col-title" style="margin-top:22px">The shock</h2>
  ${ctrl('brent1', 'New Brent, $/bbl', 40, 160, 0.5, Math.round(b + 10))}
  ${ctrl('inr1', 'New rupees per dollar', 70, 110, 0.01, (r + 1).toFixed(2))}
  <h2 class="col-title" style="margin-top:22px">Who absorbs it</h2>
  ${ctrl('pass', 'Pass-through to the pump', 0, 100, 5, 100, 'Share of the change in crude cost per litre that reaches the retail price. The rest is absorbed by oil company margins or tax changes.')}
  ${ctrl('pump0', 'Starting pump price, ₹/litre', 60, 140, 1, 95, 'An assumption. Set it to your city’s price.')}
  ${ctrl('litres', 'Household fuel use, litres/month', 0, 200, 5, 40)}
  ${ctrl('barrels', 'Cargo size, barrels', 100000, 2000000, 50000, 1000000, 'A large tanker cargo is around 1–2 million barrels.')}
  <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px"><button class="btn" id="share" type="button">Copy link to this scenario</button><button class="btn ghost" id="reset" type="button">Reset</button></div>
  </div><div>
  <div class="results">
   <div class="res"><div class="lbl">Importer’s bill for the cargo</div><div class="num" id="r-cost"></div><div class="sub" id="r-cost-sub"></div></div>
   <div class="res"><div class="lbl">Crude cost per litre</div><div class="num" id="r-litre"></div><div class="sub" id="r-litre-sub"></div></div>
   <div class="res"><div class="lbl">Pump price</div><div class="num" id="r-pump"></div><div class="sub" id="r-pump-sub"></div></div>
   <div class="res"><div class="lbl">Household fuel bill</div><div class="num" id="r-house"></div><div class="sub" id="r-house-sub"></div></div>
   <div class="res"><div class="lbl">Absorbed upstream</div><div class="num" id="r-absorb"></div><div class="sub" id="r-absorb-sub"></div></div>
  </div>
  <h2 class="col-title" style="margin-top:26px">Where the change in the bill comes from</h2>
  <div class="bar" id="bar"></div><div class="legend" id="r-split"></div>
  <div class="assume"><b>Assumptions and limits</b><ul>
   <li>The importer’s bill is barrels × Brent × rupees per dollar. Freight, insurance, refining margins, hedges and payment timing are left out.</li>
   <li>The change splits exactly into an oil effect (price change at the old exchange rate), a rupee effect (exchange-rate change at the old price) and the part that comes from both moving together.</li>
   <li>Crude cost per litre divides the cost of a barrel by 158.99 litres. It ignores refining yields and product cracks, so it is a guide to scale, not a pump-price forecast.</li>
   <li>Pass-through, starting pump price and household use are your choices. Retail fuel prices in India also depend on excise duty, state VAT and oil company pricing decisions.</li>
  </ul><p>For the argument behind these mechanics, read <a href="/archive/?q=oil" style="text-decoration:underline">our oil-shock coverage</a>.</p></div>
  </div></div>`;
}


function apiPage(api) {
  return pageHead('Data API', 'Data API', 'Every dataset on this site as plain JSON. Free to use with attribution to the original source named in each file and on the page that uses it. Cross-origin requests are allowed, so you can call these from your own pages and notebooks.') +
  `<div class="wrap" style="max-width:980px"><div class="tbl-wrap"><table class="xr-table"><thead><tr><th>Endpoint</th><th>What it holds</th></tr></thead><tbody>${Object.entries(api).map(([k, v]) => `<tr><th scope="row" style="font:500 13px var(--mono)"><a href="/api/${k}.json" style="text-decoration:underline">/api/${k}.json</a></th><td style="text-align:left">${esc(v)}</td></tr>`).join('')}</tbody></table></div>
  <h2 class="col-title" style="margin-top:28px">Example</h2><pre class="code">fetch('${BASE_URL}/api/markets/indices.json')
  .then(r => r.json())
  .then(d => console.log(d.dates.at(-1), d.series['Nifty 50'].at(-1)));</pre>
  <pre class="code">import pandas as pd, requests
d = requests.get('${BASE_URL}/api/markets/fx.json').json()
inr = pd.Series(d['rates']['INR'], index=pd.to_datetime(d['dates']))</pre>
  <p class="meta">Market data refreshes every weekday evening after NSE publishes its closing files; commodity prices monthly. Index: <a href="/api/index.json" style="text-decoration:underline">/api/index.json</a>.</p></div>`;
}

function notFound() { return pageHead('404', 'Page not found', 'It may have moved. Try the <a href="/archive/" style="text-decoration:underline">archive search</a> or the <a href="/" style="text-decoration:underline">homepage</a>.'); }

// ---------------------------------------------------------------- main
async function main() {
  // On Cloudflare Pages, refresh market data before building (incremental; falls back to the committed cache on any failure).
  if (process.env.CF_PAGES && !process.env.SKIP_FETCH) {
    try { execSync('python3 -m pip install --quiet --user openpyxl matplotlib', { stdio: 'inherit', timeout: 180000 }); execSync('python3 scripts/fetch_markets.py --years 3 --quick', { stdio: 'inherit', timeout: 480000 }); }
    catch (e) { console.warn('Market data refresh skipped:', e.message); }
  }
  const [wp, tape, ledger, fc, budget, states, twocharts, exposure] = await Promise.all([loadWordPress(), ...['tape', 'ledger', 'forecasts', 'budget', 'states', 'twocharts', 'exposure'].map(f => readFile(`data/${f}.json`, 'utf8').then(JSON.parse))]);
  __tapeRef = tape; HAS_CALLS = (fc.calls || []).length > 0;
  const m = model(wp); { const P9 = assignPictures(m.articles); await writeFile('/tmp/kak-pictures.json', JSON.stringify(m.articles.map(a => ({ id: a.id, slug: a.slug, title: a.title, date: a.date, ...P9.get(a.id) })))).catch(() => {}); }
  const [review, fiscal, gdp, repoCsv, repoScript] = await Promise.all([
    ...['year-review', 'fiscal-room', 'gdp-contributions'].map(name => readFile(`data/${name}.json`, 'utf8').then(JSON.parse)),
    readFile('data/repo-transmission.csv', 'utf8'),
    readFile('scripts/repo_transmission.py', 'utf8'),
  ]);
  if (existsSync(OUT)) await rm(OUT, { recursive: true });
  await mkdir(OUT, { recursive: true });
  await writeFile(join(OUT, 'styles.css'), await readFile('src/styles.css', 'utf8') + '\n' + await readFile('src/site.css', 'utf8'));
  await cp('src/app.js', join(OUT, 'app.js'));
  await cp('src/chartkit.js', join(OUT, 'chartkit.js'));
  await cp('src/landed-cost.js', join(OUT, 'landed-cost.js'));
  await cp('src/capex-audit.css', join(OUT, 'capex-audit.css'));
  await cp('src/capex-audit.js', join(OUT, 'capex-audit.js'));
  await cp('src/china-inputs.js', join(OUT, 'china-inputs.js'));
  await cp('src/china-inputs.css', join(OUT, 'china-inputs.css'));
  await cp('src/fcnr-2026.js', join(OUT, 'fcnr-2026.js'));
  await cp('src/fcnr-2026.css', join(OUT, 'fcnr-2026.css'));
  await cp('src/markets.js', join(OUT, 'markets.js'));
  await cp('src/workbench.js', join(OUT, 'workbench.js'));
  await cp('src/infographics.js', join(OUT, 'infographics.js'));
  await cp('src/rupee.js', join(OUT, 'rupee.js'));
  await cp('src/indicator.js', join(OUT, 'indicator.js'));
  await cp('src/live.js', join(OUT, 'live.js'));
  await cp('src/hormuz.js', join(OUT, 'hormuz.js'));
  await cp('src/world.js', join(OUT, 'world.js'));
  await cp('src/maps.js', join(OUT, 'maps.js'));
  await cp('src/entity.js', join(OUT, 'entity.js'));
  await cp('src/search.js', join(OUT, 'search.js'));
  await cp('src/external.js', join(OUT, 'external.js'));
  await cp('src/trade.js', join(OUT, 'trade.js'));
  await cp('src/economy.js', join(OUT, 'economy.js'));
  await cp('src/companies.js', join(OUT, 'companies.js')); await cp('src/wire.js', join(OUT, 'wire.js'));
  await cp('src/districts.js', join(OUT, 'districts.js'));
  if (existsSync('static')) await cp('static', OUT, { recursive: true });
  // fixed addresses for the newest covers, used by the front page of the blog
  for (const d of ['magazine', 'ten-charts']) { const i = newest(d); if (i && existsSync(`static/${d}/${i}-small.webp`)) await cp(`static/${d}/${i}-small.webp`, join(OUT, d, 'latest-small.webp')); }
  MK = await loadMarkets();
  const P = (o) => layout({ tape, ...o });
  globalThis.__ARTS = m.articles; { const x = missingPicks(m.articles); if (x.length) console.warn('  picked articles not found:', x.join(' ')); }
  // ---- public data API (static JSON, CORS open)
  const api = { 'india-year-in-review': 'Dated India policy milestones, primary documents and related coverage', 'research/china-inputs': '2025 HS2 merchandise import exposure from India-reported UN Comtrade', 'research/fcnr-2026': 'RBI FCNR(B) facility snapshot dates versus balance-of-payments financing and a nonforecast net-deposit counterfactual', };
  if (MK) {
    const I = { dates: MK.dates, series: MK.series, pe: MK.pe, pb: MK.pb, dy: MK.dy };
    await write('api/markets/indices.json', JSON.stringify(I));
    if (MK.imfWorld) { for (const [ind, d] of Object.entries(MK.imfWorld.data)) await write(`api/world/${ind}.json`, JSON.stringify(d)); await write('api/world/meta.json', JSON.stringify({ indicators: MK.imfWorld.indicators, countries: MK.imfWorld.countries })); api['world/meta'] = 'IMF WEO for every country: indicator and country lists; one file per indicator at /api/world/<id>.json (1990–2031)'; }
    if (MK.portwatch) { await write('api/markets/portwatch.json', JSON.stringify(MK.portwatch)); api['markets/portwatch'] = 'Daily ship transits through Hormuz, Bab el-Mandeb, Suez, the Cape of Good Hope and Malacca by ship type, from 2023 (IMF PortWatch)'; } api['markets/indices'] = 'NSE index closes (28 indices) and Nifty 50 P/E, P/B, dividend yield, daily';
    for (const [f, d] of [['stocks', 'nse_stocks'], ['fred', 'fred'], ['fx', 'fx'], ['worldbank', 'worldbank'], ['crypto', 'crypto'], ['world', 'macro_world'], ['trade', 'trade'], ['iip', 'iip'], ['rbi_money', 'rbi_money'], ['india_monthly', 'india_monthly'], ['inr_long', 'inr_long']]) { if (existsSync(`data/markets/${d}.json`)) await write(`api/markets/${f}.json`, await readFile(`data/markets/${d}.json`, 'utf8')); }
    if (MK.rbiFx) await write('api/markets/rbi_fx.json', JSON.stringify(MK.rbiFx)); if (MK.rbiRates) await write('api/markets/rbi_rates.json', JSON.stringify(MK.rbiRates));
    Object.assign(api, { 'markets/rbi_fx': 'India’s foreign exchange reserves every week from the RBI Weekly Statistical Supplement: total, foreign currency assets, gold, SDRs and IMF reserve position, US$ million', 'markets/rbi_rates': 'Weekly money-market rates from the RBI Weekly Statistical Supplement: call money, 91- and 364-day T-bills, 10-year G-Sec, the RBI reference rupee rate, 1/3/6-month forward premia, CRR', 'markets/iip': 'Index of Industrial Production, monthly: general, sectors and use-based groups, index and year-on-year growth (MoSPI eSankhyiki API)', 'markets/rbi_money': 'Fortnightly bank deposits, credit, non-food credit and money supply (M3), outstanding in ₹ crore and growth year on year (RBI Weekly Statistical Supplement, Tables 3 and 7)', 'markets/inr_long': 'Rupees per US dollar, daily since 2005 (Federal Reserve H.10 via FRED)', 'markets/india_monthly': 'India’s monthly merchandise exports and imports, seasonally adjusted, US$ (OECD MEI via FRED)', 'markets/trade': 'India’s goods exports (X) and imports (M) by partner country, yearly from 2015, and by HS2 chapter for the latest year, US$ (UN Comtrade, reported by India)' });
    Object.assign(api, { 'markets/stocks': 'Nifty 50 constituents: close, change, market cap; NSE breadth', 'markets/fred': 'US Treasury yields, fed funds, breakeven inflation, broad dollar index, EIA oil and gas spot prices (FRED)', 'markets/fx': '15 currencies per US dollar, ECB reference rates, daily', 'markets/worldbank': '35 commodity prices, monthly, World Bank Pink Sheet', 'markets/crypto': 'Bitcoin and ether, daily USD, CoinGecko', 'markets/world': 'IMF World Economic Outlook and World Bank indicators for India and 13 peers, annual' });
  }
  for (const f of ['tape', 'ledger', 'budget', 'states', 'exposure', 'twocharts', 'forecasts', 'infographics', 'cpi_basket', 'pump', 'states_countries', 'events', 'repo_history']) { await write(`api/${f}.json`, await readFile(`data/${f}.json`, 'utf8')); }
  Object.assign(api, { tape: 'India macro tape: CPI, repo, rupee, 10-year yield, Brent, Nifty, with sources', ledger: 'Policy Ledger items and stages', budget: 'Union Budget 2026-27: estimates and April–September actuals', states: 'State indicators: income, growth, inflation, debt, interest burden', exposure: 'Import exposure: crude suppliers, DAP, China shares', twocharts: 'Two-Chart Test data', forecasts: 'Forecast Book calls' });
  // ---- series catalogue for the chart workbench
  const catalog = [], SD = {};
  const addSeries = async (id, name, group, unit, freq, source, dates, values, extra = {}) => {
    const pts = dates.map((d, i) => [d, values[i]]).filter(p => p[1] != null && Number.isFinite(p[1]));
    if (pts.length < 3) return;
    catalog.push({ id, name, group, unit, freq, source, first: pts[0][0], last: pts.at(-1)[0], n: pts.length, ...extra }); SD[id] = { d: pts.map(p => p[0]), v: pts.map(p => p[1]) };
    await write(`api/series/${id}.json`, JSON.stringify({ id, name, unit, freq, source, ...extra, ...SD[id] }));
  };
  const slug = t => t.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  if (MK) {
    for (const n of MK.names) await addSeries('nse-' + slug(n), n, n === 'India VIX' ? 'Indian markets' : /G-Sec/.test(n) ? 'Indian markets' : 'Indian equity indices', n === 'India VIX' ? 'index' : 'index points', 'daily', 'NSE', MK.dates, MK.series[n]);
    await addSeries('nifty50-pe', 'Nifty 50 price-to-earnings', 'Indian markets', 'ratio', 'daily', 'NSE', MK.dates, MK.pe);
    await addSeries('nifty50-pb', 'Nifty 50 price-to-book', 'Indian markets', 'ratio', 'daily', 'NSE', MK.dates, MK.pb);
    await addSeries('nifty50-dy', 'Nifty 50 dividend yield', 'Indian markets', '%', 'daily', 'NSE', MK.dates, MK.dy);
    for (const [k, sr] of Object.entries(MK.fred)) { const unit = /DGS|DFF|T10YIE/.test(k) ? '%' : k === 'DTWEXBGS' ? 'index' : k === 'DEXINUS' ? '₹ per $' : k === 'DHHNGSP' ? '$/mmbtu' : '$/bbl'; await addSeries('fred-' + k.toLowerCase(), sr.label, /COIL|HHNG/.test(k) ? 'Commodities (daily)' : k === 'DEXINUS' ? 'Currencies' : 'Global rates and dollar', unit, 'daily', 'FRED' + (/COIL|HHNG/.test(k) ? ' (EIA)' : ''), sr.pts.map(p => p[0]), sr.pts.map(p => p[1])); }
    const fxn = { INR: 'Indian rupee', EUR: 'Euro', GBP: 'British pound', JPY: 'Japanese yen', CNY: 'Chinese yuan', KRW: 'Korean won', IDR: 'Indonesian rupiah', MYR: 'Malaysian ringgit', PHP: 'Philippine peso', THB: 'Thai baht', SGD: 'Singapore dollar', BRL: 'Brazilian real', MXN: 'Mexican peso', ZAR: 'South African rand', TRY: 'Turkish lira' };
    for (const c of Object.keys(MK.fx.rates)) await addSeries('fx-usd' + c.toLowerCase(), `${fxn[c]} per US dollar`, 'Currencies', `${c} per $`, 'daily', 'ECB via Frankfurter', MK.fx.dates, MK.fx.rates[c]);
    for (const [id, sr] of Object.entries(MK.wb.series)) await addSeries('wb-' + id, sr.name, 'Commodities (monthly): ' + sr.group, sr.unit, 'monthly', 'World Bank Pink Sheet', MK.wb.months.map(m => m + '-01'), sr.v);
    // RBI Weekly Statistical Supplement: reserves since 1998 and money-market rates, the reference rate and forward premia
    if (MK.rbiFx?.weeks) { const W8 = Object.entries(MK.rbiFx.weeks); const d = W8.map(x => x[0]);
      for (const [k, n] of [['total', 'Foreign exchange reserves, total'], ['fca', 'Foreign currency assets'], ['gold', 'Gold reserves'], ['sdr', 'SDR holdings']]) await addSeries(`rbi-fx-${k}`, `${n} (RBI, weekly)`, 'India: external sector', 'US$ million', 'weekly', 'RBI Weekly Statistical Supplement', d, W8.map(x => x[1][k] ?? null)); }
    if (MK.rbiRates?.weeks) { const R8 = Object.entries(MK.rbiRates.weeks); const d = R8.map(x => x[0]);
      for (const [k, n, u] of [['call', 'Call money rate, weighted average', '%'], ['tb91', '91-day Treasury bill yield', '%'], ['tb364', '364-day Treasury bill yield', '%'], ['gsec10', '10-year G-Sec par yield (FBIL)', '%'], ['inr', 'Rupees per US dollar, RBI/FBIL reference', '₹ per $'], ['fwd1m', 'Forward premium on the dollar, 1 month', '% a year'], ['fwd3m', 'Forward premium on the dollar, 3 months', '% a year'], ['fwd6m', 'Forward premium on the dollar, 6 months', '% a year'], ['crr', 'Cash reserve ratio', '%']])
        await addSeries(`rbi-${k}`, n, 'India: money markets (RBI, weekly)', u, 'weekly', 'RBI Weekly Statistical Supplement', d, R8.map(x => x[1][k] ?? null)); }
    // real economy: IIP (MoSPI), bank credit, deposits and money (RBI fortnightly), monthly trade (OECD via FRED)
    for (const n of IIP_ORDER) { const sr = MK.iip?.series?.[n]; if (!sr) continue; const P8 = Object.entries(sr.pts);
      await addSeries(iipId(n), `IIP: ${n.replace('Infrastructure/construction Goods', 'Infrastructure & construction goods')}, growth`, 'India: industry (IIP, monthly)', '% y/y', 'monthly', 'MoSPI', P8.map(x => x[0]), P8.map(x => x[1].growth)); }
    if (existsSync('data/markets/fbil.json')) { const FB = JSON.parse(await readFile('data/markets/fbil.json', 'utf8')), ds = Object.keys(FB.days).sort();
      for (const [t, nm] of [['0.25', '3-month'], ['1', '1-year'], ['2', '2-year'], ['5', '5-year'], ['10', '10-year'], ['30', '30-year']]) {
        const dd = ds.filter(d => FB.days[d][t] != null); if (dd.length < 20) continue;
        await addSeries(`fbil-par-${t === '0.25' ? '3m' : t}`, `G-Sec par yield, ${nm} (FBIL, daily)`, 'India: rates', '%', 'daily', 'FBIL G-Sec Base/Par Yield', dd, dd.map(d => FB.days[d][t]), { short: `${nm[0].toUpperCase() + nm.slice(1)} G-Sec par yield` }); }
      if (SD['fbil-par-10'] && SD['fbil-par-1']) { const B = new Map(SD['fbil-par-1'].d.map((d, k) => [d, SD['fbil-par-1'].v[k]])), pts = SD['fbil-par-10'].d.map((d, k) => B.has(d) ? [d, +(SD['fbil-par-10'].v[k] - B.get(d)).toFixed(2)] : null).filter(Boolean);
        await addSeries('fbil-slope-10-1', 'Yield-curve slope: 10-year minus 1-year par yield (FBIL, daily)', 'India: rates', 'pts', 'daily', 'Derived from FBIL par yields', pts.map(x => x[0]), pts.map(x => x[1]), { short: '10-year minus 1-year' }); } }
    if (MK.rbiMoney?.fortnights) { const F8 = Object.entries(MK.rbiMoney.fortnights), d = F8.map(x => x[0]);
      // Validate parsed RBI tables. Levels: drop a point more than 8% from the median of its neighbours.
      // Growth rates: keep a published y/y only where it matches the change in that item's own published level over a year (±1.5 pts).
      const T = s => Date.parse(s) / 864e5, lv = {}, LV = ['credit', 'deposits', 'm3', 'cic', 'bccs'];
      for (const k of LV) { const a = F8.map(x => x[1][k] ?? null); lv[k] = a.map((v, i) => { if (v == null) return null; const nb = [...a.slice(Math.max(0, i - 3), i), ...a.slice(i + 1, i + 4)].filter(x => x != null).sort((x, y) => x - y); if (nb.length < 2) return v; const md = nb[nb.length >> 1]; return Math.abs(v / md - 1) > 0.08 ? null : v; }); }
      const yAgo = i => { const t = T(d[i]) - 364; let b = -1; for (let j = i - 1; j >= 0 && T(d[j]) > t - 9; j--) if (Math.abs(T(d[j]) - t) <= 8) b = j; return b; };
      const pass = (k, i) => { const v = F8[i][1][k + '_yoy'], j = yAgo(i); if (v == null || j < 0 || lv[k][i] == null || lv[k][j] == null) return false; return Math.abs((lv[k][i] / lv[k][j] - 1) * 100 - v) <= 1.5; };
      const checked = k => F8.map((x, i) => pass(k.replace('_yoy', ''), i) ? x[1][k] : null);
      for (const [k, n, u] of [['credit_yoy', 'Bank credit, year on year', '% y/y'], ['deposits_yoy', 'Bank deposits, year on year', '% y/y'], ['m3_yoy', 'Money supply (M3), year on year', '% y/y'], ['cic_yoy', 'Currency with the public, year on year', '% y/y'], ['bccs_yoy', 'Bank credit to the commercial sector, year on year', '% y/y']])
        await addSeries(`rbi-${k.replace('_yoy', '')}-yoy`, n, 'India: money and credit (RBI, fortnightly)', u, 'fortnightly', 'RBI Weekly Statistical Supplement', d, checked(k));
      for (const [k, n] of [['credit', 'Bank credit outstanding'], ['deposits', 'Bank deposits outstanding']]) await addSeries(`rbi-${k}`, n, 'India: money and credit (RBI, fortnightly)', '₹ lakh crore', 'fortnightly', 'RBI Weekly Statistical Supplement', d, lv[k].map(v => v == null ? null : +(v / 1e5).toFixed(2))); }
    for (const [k, id] of [['XTEXVA01INM667S', 'in-exports'], ['XTIMVA01INM667S', 'in-imports']]) { const sr = MK.inMonthly?.[k]; if (sr) await addSeries(id, sr.label, 'India: trade (monthly)', 'US$ bn', 'monthly', 'OECD MEI via FRED', sr.pts.map(p => p[0]), sr.pts.map(p => +(p[1] / 1e9).toFixed(2))); }
    for (const [n, c] of Object.entries(MK.portwatch?.chokepoints || {})) { const sl = n.toLowerCase().replace(/[^a-z]+/g, '-').replace(/-$/, '');
      await addSeries('pw-' + sl, `Ships through the ${n.replace(/ Strait$/, ' Strait')}, a day`, 'Shipping chokepoints', 'ships a day', 'daily', 'IMF PortWatch', c.d, c.total);
      await addSeries('pw-' + sl + '-tankers', `Tankers through the ${n}, a day`, 'Shipping chokepoints', 'tankers a day', 'daily', 'IMF PortWatch', c.d, c.tanker); }
    for (const [c, raw] of Object.entries(MK.crypto || {})) { const pts = [...new Map(raw).entries()]; await addSeries('crypto-' + c, c[0].toUpperCase() + c.slice(1) + ', US$', 'Crypto', '$', 'daily', 'CoinGecko', pts.map(p => p[0]), pts.map(p => p[1])); }
    if (MK.world) {
      const W = MK.world, projectionFrom = String(W.imfVintageYear ?? 2026);
      for (const [src, block, tag] of [['IMF World Economic Outlook', W.imf, 'imf'], ['World Bank WDI', W.wdi, 'wdi']]) for (const [code, ind] of Object.entries(block)) for (const [iso, cname] of Object.entries(W.countries)) {
        const data = ind.data[iso]; if (!data) continue; const ys = Object.keys(data).sort();
        await addSeries(`${tag}-${slug(code)}-${iso.toLowerCase()}`, `${ind.label}: ${cname}`, iso === 'IND' ? 'India: annual macro' : 'World economy: annual', ind.unit, 'annual', src + (tag === 'imf' ? ` (from ${projectionFrom}: IMF projections)` : ''), ys.map(y => y + '-12-31'), ys.map(y => data[y]), tag === 'imf' ? { projectionFrom } : {});
      }
    }
  }
  // India macro releases from the tape (CPI, repo) join the catalogue, so they chart, correlate and link like everything else
  const MON = { Jan: '01', Feb: '02', Mar: '03', Apr: '04', May: '05', Jun: '06', Jul: '07', Aug: '08', Sep: '09', Oct: '10', Nov: '11', Dec: '12' };
  // the repo rate as a full monthly step series since 2019 from the decision history
  { const RHf = JSON.parse(await readFile('data/repo_history.json', 'utf8'));
    if (existsSync('data/markets/rbi_rates.json')) { const W = JSON.parse(await readFile('data/markets/rbi_rates.json', 'utf8')).weeks, wk = Object.keys(W).sort().filter(d => W[d].repo != null);
      let cur = RHf.changes.at(-1)?.[1] ?? RHf.start.rate; const lastChange = RHf.changes.at(-1)?.[0] || RHf.start.date;
      for (const d of wk) if (d > lastChange && W[d].repo !== cur) { RHf.changes.push([d, W[d].repo]); cur = W[d].repo; RHf.autoDetected = [...(RHf.autoDetected || []), d]; }
      if (RHf.autoDetected?.length) await writeFile('data/repo_history.json', JSON.stringify(RHf, null, 1));
      const ri = tape.indicators.find(x => x.id === 'repo'), lc = RHf.changes.at(-1);
      if (ri && lc && lc[0] > (ri.latest.released || '')) { ri.previous = { value: ri.latest.value, period: ri.latest.period, status: 'Policy rate' }; ri.latest = { value: lc[1], period: `Since ${new Date(lc[0] + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })}`, released: lc[0], status: 'Policy rate (from the RBI weekly statistical supplement)' }; } }
    const RH = RHf; globalThis.__REPO = RHf; const ds = [], vs = []; let r = RH.start.rate;
    for (let t = new Date(RH.start.date + 'T00:00:00Z'); t <= BUILT; t.setUTCMonth(t.getUTCMonth() + 1)) { const me = new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() + 1, 0)).toISOString().slice(0, 10); for (const [d, x] of RH.changes) if (d <= me) r = x; ds.push(me.slice(0, 7)); vs.push(r); }
    await addSeries('india-repo', 'RBI repo rate', 'India: macro releases', '%', 'monthly', 'RBI monetary policy decisions', ds, vs); }
  // CPI: the 2012-base history from MoSPI's API (to Dec 2025) linked to the 2024-base releases from Jan 2026
  { const i = tape.indicators.find(x => x.id === 'cpi');
    const tp = i ? [...(i.history || []), { t: i.latest.period, v: i.latest.value }].map(h => { const [mo, y] = h.t.split(' '); return MON[mo] ? [`${y}-${MON[mo]}`, h.v] : null; }).filter(Boolean) : [];
    const CH = existsSync('data/markets/cpi_hist.json') ? JSON.parse(await readFile('data/markets/cpi_hist.json', 'utf8')).series : {};
    const key = (sector, re) => Object.keys(CH).find(k => { const [sc, g, sg] = k.split('|'); return sc === sector && re.test(g + '|' + sg); });
    const get = (sector, re) => { const k = key(sector, re); return k ? CH[k] : null; };
    const GEN = /^General( Index)?\|/i, uniq = pts => [...new Map(pts.map(p => [p[0], p])).values()].sort((a, b) => a[0].localeCompare(b[0]));
    const head = get('Combined', GEN), old = (head || []).filter(r => r[2] != null && r[0] >= '2012-01').map(r => [r[0], r[2]]);
    const linked = uniq([...old, ...tp]);
    const brk = { breaks: [{ at: '2026-01', label: 'New base 2024=100' }] };
    await addSeries('india-cpi', 'CPI inflation, India (headline, combined)', 'India: prices', '% y/y', 'monthly', 'MoSPI: base 2012=100 to Dec 2025, base 2024=100 from Jan 2026', linked.map(p => p[0]), linked.map(p => p[1]), { latestStatus: i?.latest.status, short: 'Headline CPI', ...brk });
    const add12 = async (id, name, short, sector, re) => { const r = (get(sector, re) || []).filter(x => x[2] != null && x[0] >= '2012-01'); if (r.length) await addSeries(id, name, 'India: prices', '% y/y', 'monthly', 'MoSPI CPI, base 2012=100 (series ended Dec 2025)', r.map(x => x[0]), r.map(x => x[2]), { short, ended: '2025-12' }); };
    await add12('cpi-rural', 'CPI inflation, rural (2012 base)', 'Rural', 'Rural', GEN);
    await add12('cpi-urban', 'CPI inflation, urban (2012 base)', 'Urban', 'Urban', GEN);
    { const oldF = (get('Combined', /Consumer Food Price/i) || []).filter(x => x[2] != null && x[0] >= '2012-01').map(x => [x[0], x[2]]), newF = (i?.foodHistory || []).map(h => { const [mo, y] = h.t.split(' '); return [`${y}-${MON[mo]}`, h.v]; }), all = uniq([...oldF, ...newF]);
      if (all.length) await addSeries('cpi-food', 'Food price inflation, India (CFPI)', 'India: prices', '% y/y', 'monthly', 'MoSPI: base 2012=100 to Dec 2025, base 2024=100 from Jan 2026', all.map(x => x[0]), all.map(x => x[1]), { short: 'Food (CFPI)', ...brk }); }
    for (const [id, short, re] of [['cpi-g-food', 'Food and beverages', /^Food and Beverages\|.*Overall/i], ['cpi-g-fuel', 'Fuel and light', /^Fuel and Light\|/i], ['cpi-g-housing', 'Housing', /^Housing\|/i], ['cpi-g-clothing', 'Clothing and footwear', /^Clothing and Footwear\|.*Overall/i], ['cpi-g-misc', 'Miscellaneous (services and goods)', /^Miscellaneous\|.*Overall/i], ['cpi-g-pan', 'Pan, tobacco and intoxicants', /^Pan, Tobacco/i]])
      await add12(id, `CPI inflation: ${short} (2012 base)`, short, 'Combined', re);
    // core: CPI excluding food and beverages and fuel and light, from the 2012-base indices and their combined weights (45.86 and 6.84)
    const gi = get('Combined', GEN), fi = get('Combined', /^Food and Beverages\|.*Overall/i), ui = get('Combined', /^Fuel and Light\|/i);
    if (gi && fi && ui) { const F = new Map(fi.map(r => [r[0], r[1]])), U = new Map(ui.map(r => [r[0], r[1]]));
      const core = gi.filter(r => F.has(r[0]) && U.has(r[0]) && r[1] != null).map(r => [r[0], (r[1] - 0.4586 * F.get(r[0]) - 0.0684 * U.get(r[0])) / (1 - 0.4586 - 0.0684)]);
      const cm = new Map(core), yoy = core.map(([d, v]) => { const pd = `${+d.slice(0, 4) - 1}${d.slice(4)}`; return cm.has(pd) ? [d, (v / cm.get(pd) - 1) * 100] : null; }).filter(Boolean).filter(x => x[0] >= '2012-01');
      if (yoy.length) await addSeries('cpi-core', 'Core CPI inflation, excluding food and fuel (derived, 2012 base)', 'India: prices', '% y/y', 'monthly', 'Derived from MoSPI 2012-base CPI indices using combined weights', yoy.map(x => x[0]), yoy.map(x => +x[1].toFixed(2)), { short: 'Core (ex food and fuel)', ended: '2025-12' }); }
  }
  // energy from PPAC via data.gov.in (monthly): crude imports and the oil bill, fuel demand, refinery output
  { const ogd = async n => existsSync(`data/ogd/${n}.json`) ? JSON.parse(await readFile(`data/ogd/${n}.json`, 'utf8')) : null;
    const MI = Object.fromEntries(MONTHS.map((m, i) => [m, String(i + 1).padStart(2, '0')]));
    const num = x => { const v = parseFloat(String(x ?? '').replace(/,/g, '')); return Number.isFinite(v) ? v : null; };
    const T = await ogd('pettrade');
    if (T) { const by = {};
      for (const r of T.rows) { const m = MI[r.Month], k = r.PRODUCTS && r.PRODUCTS.trim(); if (!m || !k) continue; const d = `${r.Year}-${m}`, o = (by[k] ||= {})[d] ||= {};
        const q = num(r['Quantity (000 Metric Tonnes)']), u = num(r['Value in Dollars (Million US dollar)']); if (q != null && o.q == null) o.q = q; if (u != null && o.u == null) o.u = u; }
      const ser = async (k, f, id, name, unit, short) => { const o = by[k]; if (!o) return; const ds = Object.keys(o).sort().filter(d => o[d][f] != null); await addSeries(id, name, 'India: energy', unit, 'monthly', 'PPAC, Ministry of Petroleum and Natural Gas, via data.gov.in', ds, ds.map(d => o[d][f]), { short }); };
      await ser('CRUDE OIL', 'q', 'oil-crude-imports', 'Crude oil imports, volume', '000 tonnes', 'Crude imports, volume');
      await ser('CRUDE OIL', 'u', 'oil-crude-bill', 'Crude oil import bill', 'US$ mn', 'Crude import bill');
      await ser('NET IMPORT', 'u', 'oil-net-imports-usd', 'Net imports of crude and petroleum products', 'US$ mn', 'Net oil imports'); }
    const C = await ogd('petcons');
    if (C) { const tot = {}; for (const r of C.rows) { const m = MI[r._month_], v = num(r.quantity_000_metric_tonnes_); if (m && v != null) tot[`${r.year}-${m}`] = (tot[`${r.year}-${m}`] || 0) + v; }
      const ds = Object.keys(tot).sort(); await addSeries('oil-consumption', 'Consumption of petroleum products, total', 'India: energy', '000 tonnes', 'monthly', 'PPAC via data.gov.in', ds, ds.map(d => +tot[d].toFixed(1)), { short: 'Fuel consumption' });
      const yoy = ds.map(d => { const p = `${+d.slice(0, 4) - 1}${d.slice(4)}`; return tot[p] ? [d, +((tot[d] / tot[p] - 1) * 100).toFixed(2)] : null; }).filter(Boolean);
      await addSeries('oil-consumption-yoy', 'Consumption of petroleum products, year on year', 'India: energy', '% y/y', 'monthly', 'Derived from PPAC data via data.gov.in', yoy.map(x => x[0]), yoy.map(x => x[1]), { short: 'Fuel demand growth' }); }
  }
  if (existsSync('data/gdp_q.json')) { const G = JSON.parse(await readFile('data/gdp_q.json', 'utf8')); await addSeries('gdp-q', 'Real GDP growth, quarterly (2022-23 base)', 'India: national accounts', '% y/y', 'quarterly', 'MoSPI quarterly estimates', G.quarters.map(q => q[0]), G.quarters.map(q => q[1]), { short: 'Real GDP growth, quarterly' }); }
  // jobs (MoSPI), GST (GSTN) and bank rates (RBI press releases): data/public, refreshed by scripts/fetch_public.py
  const PUB = {}; for (const n of ['plfs', 'gst', 'bank_rates', 'rbi_projections']) PUB[n] = existsSync(`data/public/${n}.json`) ? JSON.parse(await readFile(`data/public/${n}.json`, 'utf8')) : null;
  PUB.flash = existsSync('data/gst_flash.json') ? JSON.parse(await readFile('data/gst_flash.json', 'utf8')) : null;
  for (const x of publicSeries({ plfs: PUB.plfs, gst: PUB.gst, flash: PUB.flash, bank: PUB.bank_rates })) await addSeries(x.id, x.name, x.group, x.unit, 'monthly', x.source, x.d, x.v, { short: x.short });
  // UPI (NPCI) and FPI flows (NSDL)
  { const yoyOf = (ds, vs) => { const m = new Map(ds.map((d, k) => [d, vs[k]])); return ds.map((d, k) => { const p = `${+d.slice(0, 4) - 1}${d.slice(4)}`; return m.get(p) ? [d, +((vs[k] / m.get(p) - 1) * 100).toFixed(2)] : null; }).filter(Boolean); };
    if (existsSync('data/markets/upi.json')) { const U = JSON.parse(await readFile('data/markets/upi.json', 'utf8')).months, ds = Object.keys(U).sort();
      const vol = ds.map(d => U[d].volume_mn), val = ds.map(d => U[d].value_cr / 1e5);
      await addSeries('upi-volume', 'UPI transactions, volume', 'India: payments', 'million', 'monthly', 'NPCI UPI product statistics', ds, vol, { short: 'UPI transactions' });
      await addSeries('upi-value', 'UPI transactions, value', 'India: payments', '₹ lakh crore', 'monthly', 'NPCI UPI product statistics', ds, val.map(v => +v.toFixed(2)), { short: 'UPI value' });
      for (const [id, name, short, arr] of [['upi-volume-yoy', 'UPI volume, year on year', 'UPI volume growth', vol], ['upi-value-yoy', 'UPI value, year on year', 'UPI value growth', val]]) { const y = yoyOf(ds, arr); await addSeries(id, name, 'India: payments', '% y/y', 'monthly', 'Derived from NPCI data', y.map(x => x[0]), y.map(x => x[1]), { short }); } }
    if (existsSync('data/markets/fpi.json')) { const F = JSON.parse(await readFile('data/markets/fpi.json', 'utf8')), ms = Object.keys(F.months || {}).sort(), ds = Object.keys(F.days || {}).sort();
      await addSeries('fpi-equity', 'Net FPI investment in equity, monthly', 'India: capital flows', '₹ crore', 'monthly', 'NSDL FPI Monitor', ms, ms.map(m => F.months[m].equity), { short: 'FPI equity flows' });
      await addSeries('fpi-total', 'Net FPI investment, all instruments, monthly', 'India: capital flows', '₹ crore', 'monthly', 'NSDL FPI Monitor', ms, ms.map(m => F.months[m].total), { short: 'FPI flows, total' });
      const roll = ms.map((m, k) => k >= 11 ? [m, ms.slice(k - 11, k + 1).reduce((a, x) => a + F.months[x].equity, 0)] : null).filter(Boolean);
      await addSeries('fpi-equity-12m', 'Net FPI investment in equity, rolling 12 months', 'India: capital flows', '₹ crore', 'monthly', 'Derived from NSDL data', roll.map(x => x[0]), roll.map(x => +x[1].toFixed(0)), { short: 'FPI equity, last 12 months' });
      await addSeries('fpi-equity-daily', 'Net FPI investment in equity, daily (provisional)', 'India: capital flows', '₹ crore', 'daily', 'NSDL FPI Monitor (stock-exchange data)', ds, ds.map(d => F.days[d].Equity?.net_cr ?? null), { short: 'FPI equity, daily' }); }
    if (existsSync('data/markets/amfi.json')) { const A = JSON.parse(await readFile('data/markets/amfi.json', 'utf8')), ms = Object.keys(A.months).sort(), v = k => ms.map(m => A.months[m][k] ?? null), src = 'AMFI monthly report';
      await addSeries('mf-equity', 'Net inflows into equity-oriented mutual funds', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('equity'), { short: 'Mutual fund equity inflows' });
      await addSeries('mf-debt', 'Net inflows into debt mutual funds', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('debt'), { short: 'Debt fund inflows' });
      await addSeries('mf-hybrid', 'Net inflows into hybrid mutual funds', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('hybrid'), { short: 'Hybrid fund inflows' });
      await addSeries('mf-total', 'Net inflows into all mutual fund schemes', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('total'), { short: 'All mutual fund inflows' });
      await addSeries('mf-etf-equity', 'Net inflows into equity ETFs', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('etf_equity'), { short: 'Equity ETF inflows' });
      await addSeries('mf-etf-gold', 'Net inflows into gold ETFs', 'India: mutual funds', '₹ crore', 'monthly', src, ms, v('etf_gold'), { short: 'Gold ETF inflows' });
      await addSeries('mf-aum', 'Mutual fund assets under management, all schemes', 'India: mutual funds', '₹ lakh crore', 'monthly', src, ms, v('total_aum').map(x => x == null ? null : +(x / 1e5).toFixed(2)), { short: 'Mutual fund AUM' });
      await addSeries('mf-equity-aum', 'Equity-oriented mutual fund assets', 'India: mutual funds', '₹ lakh crore', 'monthly', src, ms, v('equity_aum').map(x => x == null ? null : +(x / 1e5).toFixed(2)), { short: 'Equity fund AUM' });
      if (SD['fpi-equity']) { const f = Object.fromEntries(SD['fpi-equity'].d.map((d, i) => [d.slice(0, 7), SD['fpi-equity'].v[i]])), both = ms.filter(m => f[m] != null);
        await addSeries('mf-vs-fpi', 'Domestic mutual fund equity inflows minus FPI equity outflows', 'India: mutual funds', '₹ crore', 'monthly', 'Derived from AMFI and NSDL', both, both.map(m => +(A.months[m].equity + f[m]).toFixed(0)), { short: 'MF plus FPI equity flows' }); } }
    // a composite of monthly activity: the equal-weight average of standardised year-on-year growth rates
    const comp = ['upi-value-yoy', 'oil-consumption-yoy', 'iip-general', 'rbi-credit-yoy'].filter(id => SD[id]);
    if (comp.length >= 3) { const mon = id => { const o = {}; SD[id].d.forEach((d, k) => { o[d.slice(0, 7)] = SD[id].v[k]; }); return o; };
      const Z = comp.map(id => { const o = mon(id), v = Object.values(o).filter(x => x != null), mu = v.reduce((a, b) => a + b, 0) / v.length, sd = Math.sqrt(v.reduce((a, b) => a + (b - mu) ** 2, 0) / v.length); return Object.fromEntries(Object.entries(o).map(([m, x]) => [m, (x - mu) / sd])); });
      const months = [...new Set(Z.flatMap(z => Object.keys(z)))].sort().filter(m => m >= '2018-01');
      const pts = months.map(m => { const xs = Z.map(z => z[m]).filter(x => x != null && Number.isFinite(x)); return xs.length >= 3 ? [m, +(xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(2)] : null; }).filter(Boolean);
      await addSeries('activity-index', 'Kakistocrat activity index (composite)', 'India: activity', 'standard deviations', 'monthly', 'Derived: average of standardised UPI value, fuel demand, IIP and bank credit growth', pts.map(p => p[0]), pts.map(p => p[1]), { short: 'Activity index' }); }
  }
  // WPI from MoSPI (2011-12=100): year-on-year inflation for the headline and major groups
  // WPI: the 2011-12 base to March 2024, the 2022-23 base (introduced June 2026, back-filled from April 2023) from April 2024, the first month with a year-on-year rate on the new base.
  if (existsSync('data/markets/wpi_hist.json')) { const W = JSON.parse(await readFile('data/markets/wpi_hist.json', 'utf8')).series, W2 = existsSync('data/markets/wpi22_hist.json') ? JSON.parse(await readFile('data/markets/wpi22_hist.json', 'utf8')).series : {};
    const pick = (S, re) => Object.keys(S).find(k => re.test(k)), CUT = '2024-04';
    const rates = k => { if (!k) return []; const m = new Map(k); return k.map(([d, v]) => { const p = `${+d.slice(0, 4) - 1}${d.slice(4)}`; return m.has(p) ? [d, +((v / m.get(p) - 1) * 100).toFixed(2)] : null; }).filter(Boolean); };
    const yoy = async (re, id, name, short) => { const k1 = pick(W, re), k2 = pick(W2, re); if (!k1 && !k2) return;
      const old = rates(W[k1]).filter(p => !k2 || p[0] < CUT), nw = k2 ? rates(W2[k2]).filter(p => p[0] >= CUT) : [], pts = [...old, ...nw];
      await addSeries(id, name, 'India: prices', '% y/y', 'monthly', k2 ? 'Office of the Economic Adviser via MoSPI: WPI base 2011-12 to March 2024, base 2022-23 from April 2024' : 'MoSPI/Office of the Economic Adviser, WPI base 2011-12=100', pts.map(p => p[0]), pts.map(p => p[1]), { short, ...(k2 ? { breaks: [{ at: CUT, label: 'New base 2022-23' }] } : {}) }); };
    await yoy(/^(Wholesale price index|all commodities)\|$/i, 'wpi', 'WPI inflation, all commodities', 'WPI, all commodities');
    await yoy(/^Primary articles\|$/i, 'wpi-primary', 'WPI inflation: primary articles', 'Primary articles');
    await yoy(/^Fuel (&|and) power\|$/i, 'wpi-fuel', 'WPI inflation: fuel and power', 'Fuel and power');
    await yoy(/^Manufactured products\|$/i, 'wpi-manufactured', 'WPI inflation: manufactured products', 'Manufactured products');
    await yoy(/food index/i, 'wpi-food', 'WPI food index inflation', 'WPI food index');
  }
  // derived rate spreads, in percentage points
  { const spread = async (id, name, short, a, b) => { if (!SD[a] || !SD[b]) return; const B = new Map(SD[b].d.map((d, k) => [d, SD[b].v[k]])); const pts = SD[a].d.map((d, k) => B.has(d) && SD[a].v[k] != null && B.get(d) != null ? [d, +(SD[a].v[k] - B.get(d)).toFixed(3)] : null).filter(Boolean); if (pts.length > 20) await addSeries(id, name, 'India: rates', 'pts', catalog.find(c => c.id === a)?.freq || 'daily', 'Derived from the two series named', pts.map(p => p[0]), pts.map(p => p[1]), { short }); };
    await spread('spread-in-us-10y', 'India 10-year G-Sec yield minus US 10-year Treasury yield (weekly)', 'India minus US 10-year', 'rbi-gsec10', 'fred-dgs10');
    if (SD['rbi-credit'] && SD['rbi-deposits']) { const D = new Map(SD['rbi-deposits'].d.map((d, k) => [d, SD['rbi-deposits'].v[k]])); const pts = SD['rbi-credit'].d.map((d, k) => D.get(d) ? [d, +(SD['rbi-credit'].v[k] / D.get(d) * 100).toFixed(2)] : null).filter(Boolean); await addSeries('rbi-cd-ratio', 'Credit-deposit ratio, scheduled commercial banks', 'India: money and credit (RBI, fortnightly)', '%', 'fortnightly', 'Derived from RBI bank credit and deposits outstanding', pts.map(p => p[0]), pts.map(p => p[1]), { short: 'Credit-deposit ratio' }); }
    await spread('spread-10y-tb91', 'Term spread: 10-year G-Sec minus 91-day T-bill (RBI, weekly)', '10-year minus 91-day', 'rbi-gsec10', 'rbi-tb91'); }
  // ---- the connected layer
  // World annual series for other countries live on the country pages and in the API, not as pages of their own
  // the tape updates itself from the data feeds: Nifty (NSE close), rupee (reference rate), Brent (FRED), 10-year G-Sec (FBIL, weekly)
  { const fmt = d => new Date(d.slice(0, 10) + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
    const CONTEXT_CHECKED = Object.fromEntries(tape.indicators.map(i => [i.id, i.checked]));
    const auto = (tid, sid, label, status, note, dec = 2) => { const N = SD[sid], i = tape.indicators.find(x => x.id === tid); if (!N || !i) return; const L = N.d.length - 1; if (N.d[L] < (i.latest.released || '')) return;
      i.previous = { value: +N.v[L - 1].toFixed(dec), period: `${label} ${fmt(N.d[L - 1])}`, status }; i.latest = { value: +N.v[L].toFixed(dec), period: `${label} ${fmt(N.d[L])}`, released: N.d[L].slice(0, 10), status }; i.checked = N.d[L].slice(0, 10); i.auto = note; };
    auto('nifty', 'nse-nifty-50', 'Close,', 'Close', 'Updated automatically from the NSE closing file');
    auto('inr', 'fx-usdinr', 'Reference,', 'Reference rate', 'Updated automatically from the daily reference rate');
    auto('brent', 'fred-dcoilbrenteu', 'Close,', 'Spot', 'Updated automatically from FRED (EIA Brent spot)');
    auto('g10', 'rbi-gsec10', 'Week to', 'FBIL par yield', 'Updated automatically from the RBI Weekly Statistical Supplement');
    auto('g10', 'fbil-par-10', 'Par yield,', 'FBIL par yield', 'Updated automatically from FBIL’s daily G-Sec par yields');
    // Automated values outlive hand-written context: take the next date from the release calendar, the history from the series,
    // and show a hand-written note only while it was checked on or after the latest reading.
    { const cal = calendarEvents(JSON.parse(await readFile('data/calendar.json', 'utf8')), new Date(Date.UTC(BUILT.getUTCFullYear(), BUILT.getUTCMonth(), BUILT.getUTCDate())), 120);
      const today = BUILT.toISOString().slice(0, 10), NEXT = { cpi: /^CPI/i, repo: /RBI|MPC|policy/i };
      const HIST = { cpi: 'india-cpi', repo: 'india-repo', inr: 'fx-usdinr', g10: 'fbil-par-10', brent: 'fred-dcoilbrenteu', nifty: 'nse-nifty-50' };
      for (const i of tape.indicators) {
        if (!i.next?.date || i.next.date < today) { const e = NEXT[i.id] && cal.find(x => NEXT[i.id].test(x.name)); i.next = e ? { date: e.date, what: `${e.name}${e.ref ? ' for ' + e.ref : ''}${e.kind === 'usual' ? ' (usual release day)' : ''}` } : null; }
        if ((i.checked || '') < (i.latest.released || '')) i.checked = i.latest.released;
        if (i.context && (CONTEXT_CHECKED[i.id] || '') < (i.latest.released || '')) i.context = '';
        const S = SD[HIST[i.id]]; if (S) { const n = S.d.length, step = Math.max(1, Math.floor(Math.min(n, S.d[n - 1].length === 7 ? 13 : 260) / 4)); const ix = [4, 3, 2, 1, 0].map(k => n - 1 - k * step).filter(k => k >= 0 && S.v[k] != null);
          i.history = ix.map(k => ({ t: new Date(S.d[k].slice(0, 7) + '-01T00:00:00Z').toLocaleDateString('en-GB', { month: 'short', year: '2-digit', timeZone: 'UTC' }), v: +S.v[k].toFixed(i.decimals ?? 2) })); }
      } }
    await write('api/tape.json', JSON.stringify(tape)); }
  const HIDDEN = catalog.filter(c => c.group === 'World economy: annual'); for (let i = catalog.length - 1; i >= 0; i--) if (catalog[i].group === 'World economy: annual') catalog.splice(i, 1);
  const byId = Object.fromEntries(catalog.map(c => [c.id, c]));
  const corr = correlations(SD, catalog);
  const UNUSUAL = unusualMoves(SD, catalog); MK && (MK.unusual = UNUSUAL, MK.movesHTML = movesHTML);
  await write('api/unusual.json', JSON.stringify(UNUSUAL)); api['unusual'] = 'The biggest recent moves across every daily and monthly series, measured against each series’ own usual change';
  // ---- the Daily Desk: today's snapshot is saved to data/desk/ (committed by the markets workflow) so every day keeps its page
  if (MK && SD['nse-nifty-50']) {
    if (!existsSync('data/desk')) await mkdir('data/desk', { recursive: true });
    const deskDay = SD['nse-nifty-50'].d.at(-1); let saved;
    saved = readdirSync('data/desk').filter(f => /^\d{4}-\d{2}-\d{2}\.json$/.test(f)).map(f => f.slice(0, 10)).filter(d => d !== deskDay).sort();
    const evs = JSON.parse(await readFile('data/events.json', 'utf8'));
    const snap = deskSnapshot({ SD, byId, unusual: UNUSUAL, tape, articles: m.articles, events: evs.events || evs, date: deskDay, prevDate: saved.filter(d => d < deskDay).at(-1) || SD['nse-nifty-50'].d.at(-2) });
    await writeFile(`data/desk/${deskDay}.json`, JSON.stringify(snap)); DESK = snap;
    if (process.env.DESK_BACKFILL) { const ds = SD['nse-nifty-50'].d, n = +process.env.DESK_BACKFILL; for (let k = ds.length - 1 - n; k < ds.length - 1; k++) if (!existsSync(`data/desk/${ds[k]}.json`)) { await writeFile(`data/desk/${ds[k]}.json`, JSON.stringify(deskSnapshot({ SD, byId, unusual: [], tape: { indicators: [] }, articles: m.articles, events: evs.events || evs, date: ds[k], prevDate: ds[k - 1] }))); saved.push(ds[k]); } saved.sort(); }
    const snaps = [...await Promise.all(saved.map(async d => JSON.parse(await readFile(`data/desk/${d}.json`, 'utf8')))), snap].sort((a, b) => b.date.localeCompare(a.date));
    // past days are recomputed from today's series, so figures that arrived late (oil, US yields) are filled in
    for (const x of snaps.slice(1)) { const l = deskSnapshot({ SD, byId, tape: null, articles: [], events: [], date: x.date }).lines; if (l.length) x.lines = l; }
    DESKS = { snaps, evs: evs.events || evs };   // pages are written below, once the release calendar is known
    await write('api/desk.json', JSON.stringify(snap)); api['desk'] = 'Today’s Daily Desk as data: closing levels and changes for the main Indian and world markets, releases, events and what is coming up';
  }
  const SC = JSON.parse(await readFile('data/states_countries.json', 'utf8'));
  const W = MK?.imfWorld;
  const ents = [
    ...Object.entries(SERIES_KW).filter(([id]) => byId[id]).map(([id, re]) => ({ key: id, re, min: /^(imf|fx-usdinr)/.test(id) ? 2 : 1 })),
    ...states.states.map(st => ({ key: 'state:' + st.name, re: rx(STATE_ALIAS[st.name] || [st.name]) })),
    ...(W ? Object.entries(W.countries).map(([iso, n]) => [iso, cleanCountry(n)]).filter(([, n]) => !SKIP_COUNTRY.has(n)).map(([iso, n]) => ({ key: 'country:' + iso, re: rx(COUNTRY_ALIAS[n] || [n]), min: (COUNTRY_ALIAS[n] || [n]).length > 1 ? 2 : 1 })) : []),
  ];
  const ment = mentions(m.articles, ents);
  ment['india-cpi'] = ment['imf-pcpipch-ind']; ment['fred-dexinus'] = ment['fx-usdinr']; ment['wb-brent'] = ment['fred-dcoilbrenteu']; ment['india-repo'] = mentions(m.articles, [{ key: 'r', re: /\brepo rate\b|\bMPC\b|\bmonetary policy\b/gi }]).r;
  const entUrl = k => k.startsWith('state:') ? `/state/${slugify(k.slice(6))}/` : k.startsWith('country:') ? `/country/${slugify(cleanCountry(W.countries[k.slice(8)]))}/` : `/s/${k}/`;
  const SHORTN = { 'imf-ngdp-rpch-ind': 'GDP growth', 'imf-pcpipch-ind': 'Inflation', 'imf-bca-ngdpd-ind': 'Current account', 'imf-ggxwdg-ngdp-ind': 'Government debt', 'imf-ggxcnl-ngdp-ind': 'Fiscal deficit', 'fx-usdinr': 'Rupee', 'fred-dcoilbrenteu': 'Brent crude', 'pw-strait-of-hormuz': 'Hormuz shipping', 'fred-dff': 'Fed funds rate', 'fx-usdcny': 'Yuan', 'fx-usdeur': 'Euro', 'india-repo': 'Repo rate', 'fred-dgs10': 'US 10-year yield' };
  const entName = k => k.startsWith('state:') ? k.slice(6) : k.startsWith('country:') ? cleanCountry(W.countries[k.slice(8)]) : SHORTN[k] || (byId[k]?.name || k).replace(/, US\$$|: India$/, '');
  // article -> data it mentions (for "Data in this story")
  m.storyData = {};
  for (const [k, hits] of Object.entries(ment)) for (const h of hits || []) (m.storyData[h.a.id] ||= []).push({ k, u: entUrl(k), t: entName(k), n: h.n, type: k.startsWith('state:') ? 'state' : k.startsWith('country:') ? 'country' : 'series' });
  for (const id in m.storyData) m.storyData[id] = [...new Map(m.storyData[id].map(x => [x.u, x])).values()].sort((a, b) => b.n - a.n).slice(0, 12);
  // articles join the data space: inline links to data pages, live cards for the series they discuss, and stories connected by shared subjects
  const REOF = Object.fromEntries(ents.map(e => [e.key, e.re]));
  REOF['india-cpi'] = SERIES_KW['imf-pcpipch-ind'];
  const ALIASK = { 'imf-pcpipch-ind': 'india-cpi', 'fred-dexinus': 'fx-usdinr', 'wb-brent': 'fred-dcoilbrenteu' };
  for (const a of m.articles) {
    const indiaN = ((a.title + ' ' + a.html).match(/\bIndia(?:n|’s|'s)?\b/g) || []).length;
    const items = (m.storyData[a.id] || []).filter(x => !ALIASK[x.k] && (!/^imf-|^india-/.test(x.k) || indiaN >= 4));
    a.storyItems = items;
    a.linkedHtml = autolink(a.html, items.filter(x => !/^imf-/.test(x.k)).map(x => x.k), REOF, entUrl);
    a.dataCards = storyCards(items, SD, byId);
    a.places = items.filter(x => x.type !== 'series');
    const mine = new Set(items.map(x => x.k));
    a.connected = m.articles.filter(b => b.id !== a.id).map(b => [b, (m.storyData[b.id] || []).filter(x => mine.has(x.k))]).filter(([, sh]) => sh.length >= 2)
      .sort((x, y) => y[1].length - x[1].length || y[0].date.localeCompare(x[0].date)).slice(0, 5).map(([b, sh]) => ({ b, shared: sh.slice(0, 3).map(x => x.t) }));
    a.whatIf = items.some(x => /^(fred-dcoilbrenteu|fx-usdinr|india-repo|wb-dubai|wb-wti)$/.test(x.k));
  }
  const TOPIC_SERIES = {
    'economy': ['india-cpi', 'iip-general', 'wpi', 'rbi-credit-yoy', 'wb-urea', 'nse-nifty-infrastructure'],
    'money-and-markets': ['india-repo', 'india-cpi', 'nse-nifty-10-yr-benchmark-g-sec', 'nse-nifty-bank', 'nse-nifty-50', 'fred-dff'],
    'world': ['in-exports', 'in-imports', 'fred-dcoilbrenteu', 'pw-strait-of-hormuz', 'fx-usdcny', 'fred-dtwexbgs'],
    'government': ['india-cpi', 'nse-nifty-10-yr-benchmark-g-sec', 'wb-urea', 'nse-nifty-infrastructure'],
    'industry': ['iip-general', 'iip-manufacturing', 'iip-electricity', 'iip-mining', 'nse-nifty-energy', 'nse-nifty-infrastructure'],
    'states': ['india-cpi', 'jobs-ur', 'nse-nifty-infrastructure'],
    'daily-life': ['cpi-food', 'jobs-ur', 'bank-loan-new', 'india-cpi', 'wb-urea'],
  };
  const TOPIC_TOOLS = { 'economy': [['/economy/growth/', 'Growth'], ['/economy/jobs/', 'Jobs and pay'], ['/economy/prices/', 'Inflation']], 'money-and-markets': [['/economy/rates/', 'Interest rates'], ['/external/', 'Rupee and reserves'], ['/markets/', 'Stock market']],
    'government': [['/government/', 'Latest decisions'], ['/government/ministries/', 'Every ministry'], ['/government/parliament/', 'Parliament'], ['/economy/budget/', 'Union Budget'], ['/ledger/', 'Policy Ledger']], 'industry': [['/industry/', 'Every industry'], ['/economy/industry/', 'Industrial output'], ['/companies/', 'Companies']],
    'states': [['/states/', 'States compared'], ['/states/government/', 'Who governs'], ['/districts/', 'Districts']], 'daily-life': [['/daily-life/', 'What things cost'], ['/economy/food/', 'Food, rain and water'], ['/economy/banks/', 'Loan and deposit rates']],
    'world': [['/trade/', 'Trade'], ['/hormuz/', 'Shipping and oil'], ['/world/', 'India in the world']] };
  // every article reaches the data: articles that name no series get their topic's main series and dashboards
  for (const a of m.articles) {
    a.topicTools = TOPIC_TOOLS[a.topic] || [];
    if (!a.dataCards) { const ids = (TOPIC_SERIES[a.topic] || []).filter(id => SD[id] && byId[id]).slice(0, 3); if (ids.length) { a.dataCards = storyCards(ids.map(k => ({ k, type: 'series' })), SD, byId, 3); a.dataFallback = true; } }
  }
  m.topicData = {};
  for (const t of TOPIC_ORDER) {
    const ids = (TOPIC_SERIES[t] || []).filter(id => SD[id]);
    const cnt = {}; for (const a of m.articles.filter(a => a.topic === t)) for (const x of a.storyItems || []) { (cnt[x.k] ||= { ...x, n: 0 }).n++; }
    m.topicData[t] = { cards: storyCards(ids.map(k => ({ k, type: 'series' })), SD, byId, 6), tools: TOPIC_TOOLS[t] || [], subjects: Object.values(cnt).filter(x => x.n >= 2).sort((a, b) => b.n - a.n).slice(0, 16) };
  }
  // network of co-mentions
  const nodeKeys = Object.entries(ment).filter(([k, h]) => h && h.length >= 2 && !/^(fred-dexinus|wb-brent|india-cpi)$/.test(k)).map(([k]) => k);
  const pair = {};
  for (const a of m.articles) { const ks = (m.storyData[a.id] || []).map(x => x.k).filter(k => nodeKeys.includes(k)); for (let i = 0; i < ks.length; i++) for (let j = i + 1; j < ks.length; j++) { const key = [ks[i], ks[j]].sort().join('|'); pair[key] = (pair[key] || 0) + 1; } }
  const net = { nodes: nodeKeys.map(k => ({ id: k, name: entName(k), value: ment[k].length, url: entUrl(k), t: k.startsWith('state:') ? 'state' : k.startsWith('country:') ? 'country' : 'series' })),
    links: Object.entries(pair).filter(([, v]) => v >= 1).map(([k, v]) => { const [a, b] = k.split('|'); return { source: a, target: b, value: v }; }) };
  const posters = mapPosters(states, SC);
  const tapeBy = Object.fromEntries(tape.indicators.map(i => [TAPE_S[i.id], i]));
  const crumbsFor = c => `<a href="/explore/">Explore</a> › <a href="/explore/#${slugify(c.group)}">${esc(c.group)}</a>`;
  const TAPE_INV = Object.fromEntries(Object.entries(TAPE_S).map(([k, v]) => [v, k]));
  // ---- concept pages: one page per economic question; series pages for India macro data redirect into them
  const SHORT = { 'fx-usdinr': 'Rupee per US dollar', 'fred-dexinus': 'Rupee per US dollar, long history (FRED)', 'rbi-fx-total': 'Foreign exchange reserves', 'rbi-fx-fca': 'Foreign currency assets', 'rbi-fx-gold': 'Gold', 'rbi-fx-sdr': 'SDRs', 'rbi-fwd1m': 'Forward premium, 1 month', 'rbi-fwd3m': 'Forward premium, 3 months', 'rbi-fwd6m': 'Forward premium, 6 months', 'imf-ngdp-rpch-ind': 'Real GDP growth', 'imf-pcpipch-ind': 'CPI inflation, annual average (IMF)', 'imf-bca-ngdpd-ind': 'Current account balance (IMF)', 'wdi-bn-cab-xoka-gd-zs-ind': 'Current account balance (World Bank)',
    'imf-ggxwdg-ngdp-ind': 'General government debt', 'imf-ggxcnl-ngdp-ind': 'General government net lending', 'imf-ngdpd-ind': 'Nominal GDP, US$', 'imf-pppgdp-ind': 'GDP at PPP', 'imf-ngdpdpc-ind': 'GDP per person, US$',
    'wdi-ne-gdi-totl-zs-ind': 'Gross capital formation', 'iip-general': 'Industrial production (IIP)', 'india-repo': 'Repo rate', 'rbi-call': 'Call money rate', 'rbi-tb91': '91-day T-bill', 'rbi-tb364': '364-day T-bill',
    'rbi-gsec10': '10-year G-Sec yield', 'rbi-crr': 'Cash reserve ratio', 'fred-dgs10': 'US 10-year Treasury', 'in-exports': 'Goods exports, seasonally adjusted', 'in-imports': 'Goods imports, seasonally adjusted', 'wdi-bx-gsr-nfsv-cd-ind': 'Service exports',
    'wdi-bx-trf-pwkr-cd-dt-ind': 'Remittances received', 'wdi-bx-klt-dinv-cd-wd-ind': 'FDI, net inflows', 'wdi-bx-pef-totl-cd-wd-ind': 'Portfolio equity, net inflows', 'wdi-dt-dod-dect-gn-zs-ind': 'External debt',
    'wdi-dt-dod-dstc-ir-zs-ind': 'Short-term debt', 'wdi-dt-tds-dect-ex-zs-ind': 'External debt service', 'wdi-ne-exp-gnfs-zs-ind': 'Exports of goods and services', 'wdi-ne-imp-gnfs-zs-ind': 'Imports of goods and services',
    'wdi-fi-res-totl-mo-ind': 'Reserves, months of imports', 'wdi-fi-res-totl-cd-ind': 'Total reserves (annual)' };
  for (const c of catalog) if (/^iip-/.test(c.id) && c.id !== 'iip-general' && !SHORT[c.id]) SHORT[c.id] = c.name.replace(/^IIP: /, '').replace(/, growth$/, '').replace(/ Goods$/, ' goods').replace('Infrastructure & construction goods', 'Infrastructure and construction');
  for (const id of ['rbi-credit-yoy', 'rbi-deposits-yoy', 'rbi-m3-yoy', 'rbi-cic-yoy', 'rbi-bccs-yoy']) if (byId[id]) SHORT[id] = byId[id].name.replace(/, year on year$/, '');
  for (const [id, sh] of Object.entries(SHORT)) if (byId[id]) byId[id].short = sh;
  const T = id => byId[id] ? id : null;
  const CONCEPTS = [
    { path: '/economy/prices/', title: 'Inflation', kicker: 'Economy · Prices', desc: 'India’s inflation every month since 2012: headline, food and core, rural and urban, and every group of goods and services in the basket.',
      dek: `Headline CPI was ${tape.indicators.find(i => i.id === 'cpi')?.latest.value}% in ${tape.indicators.find(i => i.id === 'cpi')?.latest.period}, against the RBI’s 4% target and its 2–6% band. The history runs on the 2012-base index to December 2025 and the 2024-base index from January 2026.`,
      key: ['india-cpi', 'cpi-core', 'cpi-food', 'wpi', 'imf-pcpipch-ind'],
      panels: [
        { anchor: 'headline', title: 'Headline, food and core inflation', ids: ['india-cpi', 'cpi-food', 'cpi-core'], band: [2, 6], line: 4, breaks: [{ at: '2026-01', label: 'Base 2024' }], range: '10Y', note: 'Year-on-year change. Shaded: the RBI’s 2–6% tolerance band around the 4% target. Core is this site’s calculation on the old index and stops in December 2025.' },
        { anchor: 'wpi', title: 'Wholesale prices', ids: ['wpi', 'wpi-primary', 'wpi-fuel', 'wpi-manufactured', 'wpi-food'], range: '10Y', line: 0, breaks: [{ at: '2024-04', label: 'Base 2022-23' }], note: 'Year-on-year change in the Wholesale Price Index, computed from the index: base 2011-12 to March 2024, and the new base 2022-23 (introduced in June 2026, with indices back to April 2023) from April 2024. WPI leads CPI goods inflation by a few months and has no services.' },
        { anchor: 'annual', title: 'Annual average, with IMF projections', ids: ['imf-pcpipch-ind'], line: 4, note: 'IMF World Economic Outlook, fiscal-year basis. Dashed: projections, which are excluded from every statistic on this page.' },
      ],
      method: `<ul><li><b>Headline.</b> CPI-Combined, all-India, year-on-year. MoSPI moved the base from 2012=100 to 2024=100 with the January 2026 index (released 12 February 2026), reweighted with the 2023-24 Household Consumption Expenditure Survey. Year-on-year rates on the new base start in January 2026; earlier months here are the 2012-base rates. The two are not strictly comparable: food and beverages fell from 45.9% of the basket to about 36.8%.</li>
        <li><b>Core.</b> Not an official series. Derived from the 2012-base indices by removing food and beverages (weight 45.86) and fuel and light (6.84) from the general index, then taking the year-on-year change. Analysts’ definitions differ (some also exclude petrol, diesel and gold), so levels will not match every published estimate.</li>
        <li><b>Food.</b> The Consumer Food Price Index (CFPI), which differs from the CPI “food and beverages” group: it excludes prepared meals and non-alcoholic beverages.</li>
        <li><b>Revisions.</b> Each month’s print is provisional and is revised with the next release; the latest month is marked provisional in the table.</li></ul>`,
      related: [['/states/', 'Inflation by state'], ['/commodities/', 'Food, fuel and fertiliser prices'], ['/economy/rates/', 'Policy rate and yields']] },
    { path: '/economy/growth/', title: 'Growth and output', kicker: 'Economy · Growth', desc: 'India’s GDP growth by quarter and by year since 1990, the size of the economy, income per person and investment, with IMF projections.',
      dek: 'The latest quarterly GDP estimate, annual national accounts with the IMF’s projections, and the monthly signals that arrive before GDP does.',
      key: ['gdp-q', 'imf-ngdp-rpch-ind', 'imf-ngdpd-ind', 'iip-general'],
      panels: [
        { anchor: 'quarterly', title: 'GDP growth, by quarter', ids: ['gdp-q'], bar: true, note: 'Change on the same quarter a year earlier, in constant 2022-23 prices.' },
        { anchor: 'real', title: 'GDP growth, by year', ids: ['imf-ngdp-rpch-ind'], note: 'Per cent, fiscal year. Outlined bars: IMF projections.', bar: true },
        { anchor: 'size', title: 'Size of the economy', ids: ['imf-ngdpd-ind', 'imf-pppgdp-ind'], note: 'Current US$ billions at market exchange rates, and international dollars at purchasing power parity.' },
        { anchor: 'per-person', title: 'GDP per person', ids: ['imf-ngdpdpc-ind'] },
        { anchor: 'investment', title: 'Investment', ids: ['wdi-ne-gdi-totl-zs-ind'], note: 'Gross capital formation, per cent of GDP (World Bank).' },
        { anchor: 'fuel', title: 'Monthly activity: fuel demand', ids: ['oil-consumption-yoy'], line: 0, range: 'All', note: 'Year-on-year growth in total consumption of petroleum products (PPAC). Diesel and petrol demand is among the earliest monthly signals of activity.' },
        { anchor: 'iip', title: 'Monthly activity: industrial production', ids: ['iip-general', 'iip-manufacturing'], range: '10Y', note: 'Year-on-year growth of the Index of Industrial Production. Sector and use-based detail is on <a href="/economy/industry/">Industrial production</a>.' },
      ],
      method: '<ul><li>IMF figures are on India’s fiscal year (April to March) and come from the latest World Economic Outlook database; each vintage revises history.</li><li>Industrial production uses base 2022-23=100 in current MoSPI releases; earlier months are on the 2011-12 base, and growth before 2012 is spliced by MoSPI from the 2004-05 base.</li></ul>',
      related: [['/economy/industry/', 'Industrial production'], ['/world/', 'India against other economies'], ['/states/', 'Growth by state']] },
    { path: '/economy/rates/', title: 'Interest rates and yields', kicker: 'Economy · Rates', desc: 'India’s repo rate, money-market rates, Treasury bill and 10-year G-Sec yields, the term spread and the gap over US Treasuries.',
      dek: 'The policy rate, where overnight and short-term money trades against it, the 10-year sovereign yield, and the two spreads that matter for the curve and for capital flows.',
      key: ['india-repo', 'rbi-call', 'fbil-par-10', 'spread-in-us-10y'],
      panels: [
        { anchor: 'policy', title: 'Policy rate and the money market', ids: ['india-repo', 'rbi-call', 'rbi-tb91', 'rbi-tb364'], range: '5Y', note: 'Repo rate from MPC decisions; call money (weighted average) and Treasury bill yields from the RBI Weekly Statistical Supplement.' },
        { anchor: 'gsec', title: 'The 10-year G-Sec', ids: ['rbi-gsec10', 'fred-dgs10'], range: '5Y', note: 'FBIL 10-year par yield (weekly, from the RBI supplement) against the US 10-year Treasury (daily).' },
        { anchor: 'curve', title: 'The sovereign curve, daily', ids: ['fbil-par-3m', 'fbil-par-1', 'fbil-par-5', 'fbil-par-10', 'fbil-par-30'], range: '1Y', note: 'FBIL par yields, semi-annual, for each business day. FBIL’s free public files appear about a week after the date they value.' },
        { anchor: 'slope', title: 'Curve slope', ids: ['fbil-slope-10-1'], range: 'All', line: 0, note: 'Percentage points. A falling slope means short yields are rising towards long ones, typically when policy tightens.' },
        { anchor: 'spreads', title: 'Spreads', ids: ['spread-10y-tb91', 'spread-in-us-10y'], range: '5Y', note: 'Percentage points. Term spread: 10-year minus 91-day. Cross-border: India 10-year minus US 10-year, on matching weekly dates.' },
        { anchor: 'crr', title: 'Cash reserve ratio', ids: ['rbi-crr'] },
      ],
      method: '<ul><li>The repo rate is shown as a month-end step series built from each MPC decision.</li><li>Spreads are computed on dates where both series have an observation; no interpolation.</li></ul>',
      related: [['/economy/mpc/', 'How the MPC voted'], ['/economy/prices/', 'Inflation'], ['/external/', 'Rupee, reserves and forward premia'], ['/markets/', 'Bond and equity markets']] },
    { path: '/economy/activity/', title: 'Activity tracker', kicker: 'Economy · Activity', desc: 'India’s economy month by month before GDP arrives: UPI payments, fuel demand, industrial production, bank credit and trade, with a composite activity index.',
      dek: 'GDP arrives two months after a quarter ends. These monthly signals arrive sooner: digital payments, fuel use, factory output, lending and trade. The composite puts them on one scale.',
      key: ['activity-index', 'upi-value-yoy', 'oil-consumption-yoy', 'iip-general'],
      panels: [
        { anchor: 'composite', title: 'Activity index', ids: ['activity-index'], line: 0, range: 'All', bar: true, note: 'Equal-weight average of four year-on-year growth rates, each standardised over its own history: UPI value, petroleum product consumption, the IIP and bank credit. Zero is average growth; +1 is one standard deviation above it. A month needs at least three of the four. This is the site’s own composite, not an official statistic.' },
        { anchor: 'upi', title: 'Digital payments (UPI)', ids: ['upi-value-yoy', 'upi-volume-yoy'], range: '5Y', note: 'Year-on-year growth in UPI transaction value and count (NPCI). Growth has slowed as adoption matured; value growth now tracks nominal spending more closely.' },
        { anchor: 'upi-level', title: 'UPI value', ids: ['upi-value'], range: 'All', note: '₹ lakh crore a month.' },
        { anchor: 'upi-count', title: 'UPI transactions', ids: ['upi-volume'], range: 'All', note: 'Million transactions a month.' },
        { anchor: 'fuel', title: 'Fuel demand', ids: ['oil-consumption-yoy'], line: 0, range: 'All' },
        { anchor: 'credit', title: 'Bank credit and industrial output', ids: ['rbi-credit-yoy', 'iip-general'], range: '5Y' },
      ],
      method: '<ul><li>UPI figures are NPCI’s monthly product statistics, fetched through the site’s Mumbai relay because NPCI refuses non-Indian addresses.</li><li>The composite is recomputed on every build, so adding a month can shift earlier values slightly as the standardisation updates.</li></ul>',
      related: [['/economy/growth/', 'Growth and output'], ['/economy/industry/', 'Industrial production'], ['/economy/money/', 'Money and credit']] },
    { path: '/markets/flows/', title: 'Money flows', kicker: 'Markets · Flows', desc: 'Who buys Indian equities: foreign portfolio investors from NSDL since 2002, daily, and domestic mutual funds from AMFI since 2020.',
      dek: 'Foreign portfolio investors used to set the direction of Indian markets. Since 2021 domestic mutual funds, fed by monthly SIPs, have absorbed much of what foreigners sell. Both sides, from NSDL’s FPI Monitor and AMFI’s monthly report.',
      key: ['fpi-equity', 'mf-equity', 'fpi-equity-12m', 'mf-aum'],
      panels: [
        { anchor: 'monthly', title: 'Net FPI investment in equity, monthly', ids: ['fpi-equity'], bar: true, line: 0, range: '10Y', note: '₹ crore, calendar months. Positive: net buying.' },
        { anchor: 'rolling', title: 'Rolling 12-month equity flows', ids: ['fpi-equity-12m'], line: 0, range: 'All' },
        { anchor: 'total', title: 'All instruments', ids: ['fpi-total', 'fpi-equity'], line: 0, range: '5Y', note: 'Total includes debt (general limit, VRR and FAR), hybrids, mutual funds and AIFs.' },
        { anchor: 'daily', title: 'Daily equity flows', ids: ['fpi-equity-daily'], bar: true, line: 0, range: 'All', note: 'Provisional stock-exchange data for each trading day, collected from the day this page started.' },
        { anchor: 'domestic', title: 'Foreign and domestic: who buys when the other sells', ids: ['mf-equity', 'fpi-equity'], line: 0, range: '5Y', note: '₹ crore a month. Mutual fund figure: net inflows into equity-oriented schemes (AMFI Sub Total II), which funds then invest; it is not the funds’ net purchases on the exchange.' },
        { anchor: 'net', title: 'Mutual fund inflows plus FPI flows', ids: ['mf-vs-fpi'], bar: true, line: 0, range: '5Y', note: 'Sum of the two monthly series above. Positive: domestic fund inflows more than offset foreign selling.' },
        { anchor: 'funds', title: 'Mutual fund flows by category', ids: ['mf-equity', 'mf-hybrid', 'mf-debt'], line: 0, range: '3Y', note: 'Debt flows swing with quarter-end corporate treasury withdrawals from liquid funds.' },
        { anchor: 'etf', title: 'Exchange-traded funds', ids: ['mf-etf-equity', 'mf-etf-gold'], line: 0, range: '5Y' },
        { anchor: 'aum', title: 'Assets under management', ids: ['mf-aum', 'mf-equity-aum'], range: 'All', note: '₹ lakh crore, month-end.' },
      ],
      method: '<ul><li>NSDL compiles daily figures from stock-exchange data on trade day and confirms them from custodians’ reports later; the monthly table is the confirmed series.</li><li>AMFI’s monthly report gives net inflows (sales minus redemptions) and month-end assets by scheme category. Equity: Sub Total II (equity-oriented open-ended schemes); debt: Sub Total I; hybrid: Sub Total III. ETFs and index funds are reported under other schemes and are not in those subtotals. The series here starts in March 2020, the earliest month whose report the fetcher reads cleanly.</li></ul>',
      related: [['/markets/', 'Equities'], ['/external/', 'Rupee and reserves'], ['/external/balance-of-payments/', 'Balance of payments']] },
    { path: '/economy/industry/', title: 'Industrial production', kicker: 'Economy · Industry', desc: 'India’s industrial production every month since 1994: mining, manufacturing and electricity, and what the output is used for.',
      dek: 'The Index of Industrial Production by sector and by end use, year on year, with the last thirteen months side by side. Released by MoSPI around the 28th of each month, about six weeks after the month ends.',
      key: ['iip-general', 'iip-manufacturing', 'iip-capital', 'iip-consumer-durables'],
      extraTop: `<section class="xr-sec"><h2 class="col-title">The last thirteen months</h2>${heatTable([['iip-general', 'General index'], ['iip-mining', 'Mining'], ['iip-manufacturing', 'Manufacturing'], ['iip-electricity', 'Electricity'], ['iip-primary', 'Primary goods'], ['iip-capital', 'Capital goods'], ['iip-intermediate', 'Intermediate goods'], ['iip-infrastructure-construction', 'Infrastructure and construction'], ['iip-consumer-durables', 'Consumer durables'], ['iip-consumer-non-durables', 'Consumer non-durables']].map(([id, n]) => [Object.keys(SD).find(k => k === id || k.startsWith(id)) || id, n]), SD)}<p class="meta">Green: growth; red: contraction. The latest month is a quick estimate and is revised in the next two releases.</p></section>`,
      panels: [
        { anchor: 'sectors', title: 'By sector', ids: ['iip-general', 'iip-mining', 'iip-manufacturing', 'iip-electricity'], range: '10Y', line: 0 },
        { anchor: 'use', title: 'By use', ids: ['iip-primary', 'iip-capital', 'iip-intermediate', Object.keys(SD).find(k => k.startsWith('iip-infrastructure')), 'iip-consumer-durables', 'iip-consumer-non-durables'].filter(Boolean), range: '5Y', line: 0, note: 'Capital goods and consumer durables are the swing components: the first tracks investment, the second discretionary spending.' },
      ],
      method: '<ul><li>Current MoSPI releases use base 2022-23=100; earlier months are on the 2011-12 base. Growth rates before 2012 are MoSPI’s spliced series on the 2004-05 base; the use-based groups for primary and infrastructure goods start in 2012.</li><li>2020-21 growth rates are distorted by the lockdown base; 2021-22 by its rebound.</li></ul>',
      related: [['/economy/growth/', 'Growth and output'], ['/economy/money/', 'Money and credit'], ['/companies/', 'Listed companies']] },
    { path: '/economy/jobs/', title: 'Jobs and pay', kicker: 'Economy', desc: 'India’s unemployment rate every month, the share of women and men at work, youth unemployment, average pay after inflation, and jobs state by state.',
      dek: 'Who has work, who is looking, and whether pay keeps up with prices. Monthly, from the government’s labour force survey.',
      key: ['jobs-ur', 'jobs-ur-youth', 'jobs-lfpr-female', 'jobs-wpr'], labels: { 'jobs-ur-youth': 'Unemployed, age 15–29', 'jobs-lfpr-female': 'Women in the workforce' },
      panels: [
        { anchor: 'unemployment', title: 'Unemployment', ids: ['jobs-ur', 'jobs-ur-urban', 'jobs-ur-rural'], range: 'All', note: 'Share of people in the workforce who looked for work and found none in the past week. Age 15 and over.' },
        { anchor: 'participation', title: 'Who is in the workforce', ids: ['jobs-lfpr-male', 'jobs-lfpr', 'jobs-lfpr-female'], range: 'All', note: 'Share of people aged 15 and over who are working or looking for work.' },
        { anchor: 'youth', title: 'Unemployment among the young', ids: ['jobs-ur-youth', 'jobs-ur'], range: 'All', note: 'Age 15 to 29, against everyone.' },
        { anchor: 'gender', title: 'Unemployment, women and men', ids: ['jobs-ur-female', 'jobs-ur-male'], range: 'All' },
      ],
      method: '<ul><li>Monthly figures began in April 2025, when the survey was redesigned; they are not comparable with older quarterly figures.</li><li>They are not adjusted for the seasons, so farm work moves them. Compare a month with the same month a year earlier.</li><li>A person counts as working if they worked for at least one hour in the week, including unpaid work in a family farm or shop.</li></ul>',
      related: [['/economy/growth/', 'Growth'], ['/economy/prices/', 'Inflation'], ['/districts/', 'Women at work, by district']] },
    { path: '/economy/gst/', title: 'GST collections', kicker: 'Economy', desc: 'India’s GST collections every month before and after refunds, split into sales within India and imports, with growth by state.',
      dek: 'What the goods and services tax brings in, what is paid back in refunds, and how much comes from imports. Without the compensation cess, so the years compare.',
      key: ['gst-gross-yoy', 'gst-net-yoy', 'gst-home-yoy', 'gst-imports-yoy'], labels: { 'gst-gross-yoy': 'Growth before refunds', 'gst-net-yoy': 'Growth after refunds', 'gst-home-yoy': 'Growth, sold in India', 'gst-imports-yoy': 'Growth, imports' },
      panels: [
        { anchor: 'level', title: 'Collected each month', ids: ['gst-gross', 'gst-net'], range: 'All', note: '₹ lakh crore. April is always high: it includes the year-end returns for March.' },
        { anchor: 'growth', title: 'Growth, before and after refunds', ids: ['gst-net-yoy', 'gst-gross-yoy'], line: 0, range: '3Y', note: 'Change on the same month a year earlier.' },
        { anchor: 'source', title: 'Growth, India and imports', ids: ['gst-home-yoy', 'gst-imports-yoy'], line: 0, range: '3Y', note: 'Tax on imports grows when imports, their prices or the dollar rise, so it says little about spending at home. Sales in India are after refunds.' },
        { anchor: 'refunds', title: 'Refunds', ids: ['gst-refunds'], range: 'All', note: '₹ lakh crore. Refunds move between months, which is why one month’s net growth can mislead.' },
      ],
      method: '<ul><li>The month is when the tax was paid, mostly on sales made the month before.</li><li>The compensation cess is left out throughout, so totals before 2025-26 are lower than the headline figures announced at the time.</li><li>Rates were cut in September 2025, which holds down growth for the year that follows.</li></ul>',
      related: [['/economy/budget/', 'The Union Budget'], ['/states/government/', 'State debt and cash transfers'], ['/trade/', 'Trade']] },
    { path: '/economy/banks/', title: 'Loan and deposit rates', kicker: 'Money', desc: 'What Indian banks charge on new and existing loans and pay on fixed deposits, every month since 2022, with the gap between them and the RBI’s policy rate.',
      dek: 'What banks charge, what they pay savers, and how much of the RBI’s rate changes reach either. Monthly averages across all commercial banks.',
      key: ['bank-loan-new', 'bank-dep-new', 'bank-gap', 'bank-mclr'], labels: { 'bank-gap': 'Gap, in points' },
      panels: [
        { anchor: 'new', title: 'New loans, new deposits and the RBI’s rate', ids: ['bank-loan-new', 'bank-dep-new', 'india-repo'], range: '5Y', note: 'New loans and deposits show what a borrower or saver gets today.' },
        { anchor: 'old', title: 'All existing loans and deposits', ids: ['bank-loan-old', 'bank-dep-old'], range: 'All', note: 'Everything on the books, including deposits made years ago, so these move slowly.' },
        { anchor: 'gap', title: 'The gap between them', ids: ['bank-gap'], range: 'All', note: 'New loan rate minus new deposit rate, in percentage points.' },
        { anchor: 'mclr', title: 'One-year MCLR', ids: ['bank-mclr'], range: 'All', note: 'The benchmark many older company and home loans are tied to; the middle bank’s rate.' },
      ],
      method: '<ul><li>Averages are weighted by the size of each loan or deposit, so big companies pull the loan rate down.</li><li>Later releases revise earlier months; the latest figure is used.</li></ul>',
      related: [['/economy/rates/', 'Policy and bond rates'], ['/economy/money/', 'Money and credit']] },
    { path: '/economy/money/', title: 'Money and credit', kicker: 'Economy · Money and credit', desc: 'India’s bank credit, deposits, money supply and currency in circulation, every fortnight from the RBI, with the credit-deposit ratio.',
      dek: 'How fast banks are lending and raising deposits, how much money is in the system, and how stretched balance sheets are. Fortnightly, from the RBI Weekly Statistical Supplement.',
      key: ['rbi-credit-yoy', 'rbi-deposits-yoy', 'rbi-m3-yoy', 'rbi-cd-ratio'],
      panels: [
        { anchor: 'growth', title: 'Credit and deposit growth', ids: ['rbi-credit-yoy', 'rbi-deposits-yoy', 'rbi-bccs-yoy'], range: '10Y' },
        { anchor: 'money', title: 'Money supply and currency', ids: ['rbi-m3-yoy', 'rbi-cic-yoy'], range: '10Y', note: 'The swing around 2017 is the November 2016 demonetisation: currency fell sharply that winter, so growth a year later was measured against the depleted base.' },
        { anchor: 'cd-ratio', title: 'Credit-deposit ratio', ids: ['rbi-cd-ratio'], range: 'All', note: 'Bank credit as a share of deposits. A rising ratio means lending is outrunning deposit growth, which pushes banks towards certificates of deposit and higher deposit rates.' },
        { anchor: 'levels', title: 'Outstanding credit and deposits', ids: ['rbi-credit', 'rbi-deposits'], range: 'All' },
      ],
      method: '<ul><li>The July 2023 merger of HDFC with HDFC Bank added about ₹6 lakh crore of loans to bank credit; year-on-year rates from July 2023 to June 2024 are inflated by it. RBI publishes ex-merger growth separately; these series do not adjust for it.</li><li>Growth rates are read from the RBI supplement’s tables. Each growth rate shown is the RBI’s published figure, kept only where it is within 1.5 points of the change in the RBI’s own outstanding amount over the year (in some periods, such as 2022, the two differ by about a point); a fortnight that fails the check is left blank rather than estimated.</li></ul>',
      related: [['/economy/rates/', 'Interest rates and yields'], ['/economy/prices/', 'Inflation'], ['/markets/', 'Bank shares']] },
    { path: '/external/', defer: true, title: 'Rupee and reserves', kicker: 'External · Rupee and reserves', desc: 'The rupee against the dollar since 2005, India’s foreign exchange reserves every week since 1998, and what it costs to hedge dollars.',
      dek: 'The exchange rate, the reserves the RBI holds to defend it, and the forward premium that prices the cost of hedging. The episode comparison sets the 2026 defence against the 2013 one.',
      key: ['fx-usdinr', 'rbi-fx-total', 'rbi-fwd3m', 'wdi-fi-res-totl-mo-ind'], alsoTable: ['fred-dexinus', 'rbi-fx-fca', 'rbi-fx-gold', 'rbi-fx-sdr'],
      panels: [
        { anchor: 'forwards', title: 'Forward premium on the dollar', ids: ['rbi-fwd1m', 'rbi-fwd3m', 'rbi-fwd6m'], range: '5Y', note: 'Annualised, per cent (FBIL). Roughly the interest-rate gap between India and the US; spikes mark hedging stress.' },
        { anchor: 'cover', title: 'Reserve cover', ids: ['wdi-fi-res-totl-mo-ind'], note: 'Months of imports covered by reserves (World Bank, annual).' },
      ],
      method: '<ul><li>The weekly reserves figure includes foreign currency assets, gold, SDRs and the reserve tranche position at the IMF; it is gross and does not net off the RBI’s forward book.</li></ul>',
      related: [['/external/balance-of-payments/', 'Balance of payments'], ['/economy/rates/', 'Interest rates and yields']] },
    { path: '/external/balance-of-payments/', title: 'Balance of payments', kicker: 'External · Balance of payments', desc: 'India’s current account from the IMF and the World Bank, monthly merchandise trade, services, remittances, FDI and portfolio flows, and external debt.',
      dek: 'How India pays its way: the current account, the trade in goods and services that drives it, the capital that finances it, and the debt it leaves behind.',
      key: ['imf-bca-ngdpd-ind', 'in-exports', 'wdi-bx-trf-pwkr-cd-dt-ind', 'wdi-dt-dod-dect-gn-zs-ind'],
      panels: [
        { anchor: 'current-account', title: 'Current account balance, per cent of GDP', ids: ['imf-bca-ngdpd-ind', 'wdi-bn-cab-xoka-gd-zs-ind'], line: 0, note: 'Two estimates of the same thing: the IMF’s (fiscal year, with projections dashed) and the World Bank’s (calendar year). Differences come from the year basis and GDP denominators.' },
        { anchor: 'trade', title: 'Monthly merchandise trade', ids: ['in-exports', 'in-imports'], range: '10Y', note: 'US$, seasonally adjusted (OECD via FRED). Partner and product detail is on <a href="/trade/">Trade</a>.' },
        { anchor: 'oil', title: 'The oil bill', ids: ['oil-crude-bill', 'oil-net-imports-usd'], range: 'All', note: 'US$ million a month (PPAC). Crude is roughly a quarter of India’s merchandise imports; the net figure subtracts petroleum product exports. PPAC prorates the latest months until DGCI&S data arrive.' },
        { anchor: 'oil-volume', title: 'Crude oil imports, volume', ids: ['oil-crude-imports'], range: 'All' },
        { anchor: 'openness', title: 'Trade in goods and services, per cent of GDP', ids: ['wdi-ne-exp-gnfs-zs-ind', 'wdi-ne-imp-gnfs-zs-ind'] },
        { anchor: 'invisibles', title: 'Services and remittances', ids: ['wdi-bx-gsr-nfsv-cd-ind', 'wdi-bx-trf-pwkr-cd-dt-ind'], note: 'US$, annual (World Bank).' },
        { anchor: 'capital', title: 'Capital flows', ids: ['wdi-bx-klt-dinv-cd-wd-ind', 'wdi-bx-pef-totl-cd-wd-ind'], line: 0, note: 'Net inflows, US$ (World Bank).' },
        { anchor: 'debt', title: 'External debt', ids: ['wdi-dt-dod-dect-gn-zs-ind', 'wdi-dt-dod-dstc-ir-zs-ind', 'wdi-dt-tds-dect-ex-zs-ind'], note: 'Total external debt (% of GNI), short-term debt (% of reserves) and debt service (% of exports of goods, services and primary income).' },
      ],
      method: '<ul><li>Quarterly balance-of-payments data from the RBI are not yet on the site; annual figures here come from the IMF and the World Bank, monthly trade from the OECD via FRED.</li></ul>',
      related: [['/external/', 'Rupee and reserves'], ['/trade/', 'Trade by partner'], ['/hormuz/', 'Shipping and oil']] },
  ];
  const CONCEPT_OF = {};
  for (const C of CONCEPTS) for (const p of C.panels) for (const id of p.ids) if (byId[id] && !CONCEPT_OF[id]) CONCEPT_OF[id] = `${C.path}#${p.anchor}`;
  for (const id of ['imf-ggxwdg-ngdp-ind', 'imf-ggxcnl-ngdp-ind']) if (byId[id]) CONCEPT_OF[id] = '/economy/budget/#fiscal';
  for (const id of ['iip-general', 'iip-manufacturing']) if (byId[id]) CONCEPT_OF[id] = '/economy/industry/#sectors';
  for (const c of catalog) { if (CONCEPT_OF[c.id]) continue;
    if (/^(rbi-fx-|rbi-inr|rbi-fwd)/.test(c.id)) CONCEPT_OF[c.id] = '/external/';
    else if (/^wdi-fi-res/.test(c.id)) CONCEPT_OF[c.id] = '/external/#cover';
    else if (/^(fx-usdinr|fred-dexinus)$/.test(c.id)) CONCEPT_OF[c.id] = '/external/#rp-main'; }
  const conceptUrl = id => CONCEPT_OF[id] || `/s/${id}/`;
  globalThis.__CONCEPT_OF = CONCEPT_OF;
  // release calendar
  const CAL = JSON.parse(await readFile('data/calendar.json', 'utf8')), EVENTS = calendarEvents(CAL, new Date(Date.UTC(BUILT.getUTCFullYear(), BUILT.getUTCMonth(), BUILT.getUTCDate())));
  globalThis.__EVENTS = EVENTS;
  await write('desk/calendar/index.html', P({ title: 'Release calendar', path: '/desk/calendar/', description: 'When India’s CPI, WPI, IIP, GDP, trade data, RBI policy decisions and reserves are released over the next ten weeks.', body: calendarPage(EVENTS, CAL.note) }));
  if (DESKS) { const { snaps, evs } = DESKS, S = snaps[0], link = conceptUrl, nextUp = EVENTS.filter(e => e.rule !== 'weekday' && !/Weekly Statistical/.test(e.name)).slice(0, 6);
    const R = id => SD[id] && byId[id] ? readings(byId[id], SD[id]) : null, pc = (v, d = 1) => `${v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}%`;
    const row = (id, label, fmt, href, note) => { const r = R(id); return r && { label, href: href || conceptUrl(id), v: fmt(r.last), was: r.prev == null ? '' : fmt(r.prev), per: period(r.at, byId[id].freq), note: typeof note === 'function' ? note(r.last, r) : note || '', spark: actuals(byId[id], SD[id]).v }; };
    const F = existsSync('data/food.json') ? JSON.parse(readFileSync('data/food.json', 'utf8')) : null, bn = v => `$${(v / 1000).toFixed(1)}bn`, fd = budget.items.find(i => i.id === 'fd');
    const groups = [
      { name: 'Prices', rows: [row('india-cpi', 'Inflation', v => pc(v, 2), null, v => v > 6 ? 'Above the RBI’s 2–6% limit; its target is 4%' : v > 4 ? 'Inside the RBI’s limit, above its 4% target' : 'At or below the RBI’s 4% target'), row('cpi-food', 'Food inflation', v => pc(v), null, ''), row('wpi', 'Wholesale inflation', v => pc(v), null, '')] },
      { name: 'Growth and jobs', rows: [row('gdp-q', 'Economic growth', v => pc(v), '/economy/growth/', 'Change on a year earlier, after inflation'), row('jobs-ur', 'Unemployment', v => pc(v), null, () => { const f = R('jobs-lfpr-female'); return f ? `${f.last.toFixed(0)}% of women work or are looking for work` : ''; }), row('iip-general', 'Industrial output', v => pc(v), null, 'Change on a year earlier')] },
      { name: 'Money', rows: [row('india-repo', 'RBI policy rate', v => pc(v, 2), null, () => { const c = R('india-cpi'), p = R('india-repo'); return c && p ? `${Math.abs(p.last - c.last).toFixed(1)} points ${p.last < c.last ? 'below' : 'above'} inflation` : ''; }), row('bank-loan-new', 'Average rate on new loans', v => pc(v, 2), null, () => { const d = R('bank-dep-new'); return d ? `New fixed deposits pay ${d.last.toFixed(2)}%` : ''; }), row('rbi-credit-yoy', 'Bank lending growth', v => pc(v), null, () => { const d = R('rbi-deposits-yoy'); return d ? `Deposits are growing ${d.last.toFixed(1)}%` : ''; })] },
      { name: 'Government', rows: [row('gst-net-yoy', 'GST growth, after refunds', v => pc(v), '/economy/gst/', () => { const g = R('gst-home-yoy'); return g ? `${g.last.toFixed(0)}% on things sold within India` : ''; }), fd && { label: 'Union deficit, share of year’s plan', href: '/economy/budget/', v: pc(fd.actual / fd.be * 100), was: '', per: `to ${budget.through}`, note: `${fd.prevPct}% at the same point last year`, spark: budget.fdPath.fy27 }] },
      { name: 'Outside world', rows: [row('rbi-fx-total', 'Foreign reserves', bn, null, ''), row('fx-usdinr', 'Rupees per dollar', v => `₹${v.toFixed(2)}`, null, () => { const l = S.lines.find(l => l.id === 'fx-usdinr'); return l?.ytd != null ? `The rupee is ${l.ytd > 0 ? 'down' : 'up'} ${Math.abs(l.ytd).toFixed(1)}% this year` : ''; }), row('fpi-equity', 'Foreign money in shares, month', v => `${v < 0 ? '−' : ''}₹${Math.round(Math.abs(v)).toLocaleString('en-IN')} cr`, null, '')] },
      { name: 'Food and water', rows: F ? [{ label: 'Reservoirs', href: '/economy/food/', v: `${F.reservoirs.readings.at(-1)[1].toFixed(0)}% full`, was: `${F.reservoirs.readings.at(-2)[1].toFixed(0)}%`, per: longDate(F.reservoirs.readings.at(-1)[0]), note: `${Math.round(100 - F.reservoirs.ofNormal)}% below normal for the time of year`, spark: F.reservoirs.readings.map(r => r[1]) }, { label: 'Monsoon', href: '/economy/food/', v: `${Object.values(F.monsoon.years).at(-1)}%`, was: `${Object.values(F.monsoon.years).at(-2)}%`, per: `June–September ${Object.keys(F.monsoon.years).at(-1)}`, note: 'Rainfall as a share of the long-run average', spark: Object.values(F.monsoon.years) }] : [] },
    ].map(g => ({ ...g, rows: g.rows.filter(Boolean) }));
    const D = { pageHead, snaps, SD, link };
    for (const x of snaps) await write(`desk/${x.date}/index.html`, P({ title: `The Desk, ${longDate(x.date)}`, path: `/desk/${x.date}/`, ogImage: `/img/desk/${x.date}.png`, description: `What moved in India’s markets on ${longDate(x.date)}, and how unusual it was: the Nifty, the rupee, bond yields and oil.`, body: deskPage(x, D) }));
    await write('desk/index.html', P({ title: 'The Desk: India’s economy today', path: '/desk/', ogImage: `/img/desk/${S.date}.png`, description: 'This week’s articles, what moved in India’s markets today, how unusual it was, where the economy stands on every number that matters, and what is released next.', body: deskPage(S, { ...D, today: true, events: nextUp, scoreboard: scoreboardHTML(groups) + subscribeBox(), week: weekArticles(m.articles, new Date(BUILT.getTime() + 198e5).toISOString().slice(0, 10), cover) + decisions(WATCH, TODAY_IST) }) }));
    const weeks = [...new Set(snaps.map(x => weekOf(x.date)))]; let cur = null;
    for (const w of weeks) { const X = weekPage(w, { ...D, cover, weeks, articles: m.articles, events: nextUp, current: w === weeks[0], evs, foot: subscribeBox() }), o = { title: `Week of ${longDate(w)}: ${X.title}`, description: `${X.title}. The week in India’s markets and economy: moves, releases, decisions and articles.`, body: X.html };
      await write(`desk/week/${w}/index.html`, P({ ...o, path: `/desk/week/${w}/` })); if (w === weeks[0]) await write('desk/week/index.html', P({ ...o, title: 'This week in India’s economy', path: '/desk/week/', canonical: `${BASE_URL}/desk/week/${w}/` })); }
    await write('desk/archive/index.html', P({ title: 'The Desk: every day', path: '/desk/archive/', description: 'Every trading day on the Desk, coloured by the Nifty’s move, and every week.', body: deskArchive(snaps, { pageHead, weeks }) })); }
  // the RBI's record, food and water, who governs, and corrections
  if (PUB.rbi_projections && SD['india-cpi']) { const G = SD['gdp-q'], q = G ? G.d.map((d, k) => { const y = +d.slice(0, 4), mo = +d.slice(5, 7), fy = mo > 3 ? y : y - 1; return [`${fy}-${String((fy + 1) % 100).padStart(2, '0')} Q${Math.floor(((mo + 8) % 12) / 3) + 1}`, G.v[k]]; }) : [];
    await write('api/rbi-projections.json', JSON.stringify(PUB.rbi_projections)); api['rbi-projections'] = 'Every quarterly projection of inflation and growth in the RBI’s Monetary Policy Committee resolutions, with the sentence each came from';
    await write('economy/rbi-forecasts/index.html', P({ title: 'How good are the RBI’s forecasts?', path: '/economy/rbi-forecasts/', description: 'Every RBI projection of inflation and growth since April 2021, checked against what happened, with the typical miss at each distance.', body: rbiPage(PUB.rbi_projections, SD['india-cpi'], q, { pageHead }) })); }
  if (existsSync('data/food.json') && SD['cpi-food']) await write('economy/food/index.html', P({ title: 'Food and water: rain, reservoirs, sowing and prices', path: '/economy/food/', description: 'India’s monsoon, reservoir levels, winter sowing and wholesale food prices on one page: the early warning for food inflation.', body: foodPage(JSON.parse(await readFile('data/food.json', 'utf8')), { pageHead, food: SD['cpi-food'], mandi: existsSync('data/markets/mandi.json') ? JSON.parse(await readFile('data/markets/mandi.json', 'utf8')) : null }) }));
  if (existsSync('data/state_politics.json')) { const names = new Set(states.states.map(x => x.name)); await write('states/government/index.html', P({ title: 'Who governs each state, and what it owes', path: '/states/government/', description: 'Every Indian state’s chief minister, time in office, state debt before and since, cash transfers as a share of revenue, and when the assembly is next due.', body: governPage(JSON.parse(await readFile('data/state_politics.json', 'utf8')), { pageHead, today: BUILT.toISOString().slice(0, 10), hasState: n => names.has(n.replace('&', 'and')) || names.has(n) }) + sortJs })); }
  { const C = JSON.parse(await readFile('data/corrections.json', 'utf8')).items; await write('corrections/index.html', P({ title: 'Corrections', path: '/corrections/', description: 'What The Kakistocrat got wrong, what is right, and when it was fixed.', body: pageHead('Track record', 'Corrections', 'What was wrong, what is right, and when it was fixed. Entries are never removed.') + `<div class="wrap"><div class="cor">${C.map(c => `<article><time datetime="${c.date}">${esc(longDate(c.date))}</time><div><h2><a href="${esc(c.url)}">${esc(c.where)}</a></h2>${c.was ? `<p><b>Wrong:</b> ${esc(c.was)}</p><p><b>Right:</b> ${esc(c.now)}</p>` : `<p>${esc(c.now)}</p>`}</div></article>`).join('')}</div><p class="pb-body">Seen a mistake? <a href="https://thekakisto.wordpress.com/contact/">Tell us</a>, with the page and what you think is right.</p></div>` })); }
  if (SD['india-cpi']) await write('beat-the-rbi/index.html', P({ title: 'Beat the RBI', path: '/beat-the-rbi/', description: 'Guess India’s next inflation number before it is published, and see whether you get closer than the central bank. A new round every month.', body: contestPage(JSON.parse(await readFile('data/contest.json', 'utf8')), SD['india-cpi'], { pageHead, subscribeBox, base: BASE_URL }) }));
  await write('quiz/index.html', P({ title: 'The weekly quiz', path: '/quiz/', description: 'Five questions on India’s economy every week, from the latest official figures, with each answer explained and linked to its data.', body: quizPage(JSON.parse(await readFile('data/quiz.json', 'utf8')), { pageHead, subscribeBox, base: BASE_URL }) }));
  // the monthly magazine: made by scripts/magazine.py, listed here newest first
  { const ids = existsSync('data/magazine') ? readdirSync('data/magazine').filter(f => f.endsWith('.json')).map(f => f.slice(0, -5)).filter(i => existsSync(`static/magazine/${i}.pdf`)).sort().reverse() : [], byId_ = new Map(m.articles.map(a => [a.id, a]));
    const issues = await Promise.all(ids.map(async i => JSON.parse(await readFile(`data/magazine/${i}.json`, 'utf8')))); const mb = i => Math.max(0.1, statSync(`static/magazine/${i}.pdf`).size / 1048576).toFixed(1);
    const one = (I, k) => `<section class="mag${k ? ' old' : ''}"><a class="mag-c" href="/magazine/${I.id}.pdf"><img src="/magazine/${I.id}.png" width="910" height="1287" alt="Cover of the ${esc(I.month)} issue: ${esc(I.cover.title)}"${k ? ' loading="lazy"' : ''}></a><div><h2>${esc(I.month)}: ${esc(I.cover.title)}</h2><p>${esc(I.cover.text)}</p><a class="mag-d" href="/magazine/${I.id}.pdf">Read the issue (PDF, ${mb(I.id)} MB)</a>${k ? '' : `<h3>In this issue</h3><ul>${I.features.map(f => byId_.get(f.id)).filter(Boolean).map(a => `<li><a href="${a.url}">${esc(a.title)}</a></li>`).join('')}</ul>`}</div></section>`;
    // the monthly chart pack for students: made by scripts/social.py ten-charts-<month>, kept in static/ten-charts
    const packs = existsSync('static/ten-charts') ? readdirSync('static/ten-charts').filter(f => f.endsWith('.pdf')).map(f => f.slice(0, -4)).sort().reverse() : [], pm = i => `${MONTHS[+i.slice(5, 7) - 1]} ${i.slice(0, 4)}`;
    const ten = packs.length ? `<section class="mag" id="ten-charts"><a class="mag-c" href="/ten-charts/${packs[0]}.pdf"><img src="/ten-charts/${packs[0]}.png" width="1080" height="1350" alt="Cover of India’s economy in ten charts, ${pm(packs[0])}" loading="lazy"></a><div><h2>India’s economy in ten charts</h2><p>For students and exam groups: one chart a page, with the term behind it in plain words. A new set every month, free to share.</p><a class="mag-d" href="/ten-charts/${packs[0]}.pdf">Get ${pm(packs[0])} (PDF)</a>${packs.length > 1 ? `<h3>Earlier months</h3><ul>${packs.slice(1).map(i => `<li><a href="/ten-charts/${i}.pdf">${pm(i)}</a></li>`).join('')}</ul>` : ''}</div></section>` : '';
    if (issues.length) await write('magazine/index.html', P({ title: 'The magazine', path: '/magazine/', description: 'The Kakistocrat every month as one free PDF: the main articles, the month in six numbers, and the dates to watch.', body: pageHead('Articles', 'The magazine', 'One free file at the end of each month, with the main articles, six numbers and the dates to watch.') + `<div class="wrap">${issues.map(one).join('')}${ten}${subscribeBox()}</div>` })); }
  // feeds: latest readings as RSS, the release calendar as iCalendar, and embeddable charts for every series
  { const xe = t => String(t).replace(/[<>&'"]/g, c => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' }[c]));
    const ids = ['india-cpi', 'wpi', 'iip-general', 'india-repo', 'rbi-gsec10', 'rbi-credit-yoy', 'rbi-fx-total', 'in-exports', 'in-imports', 'oil-crude-bill', 'upi-value', 'fpi-equity', 'mf-equity', 'activity-index', 'cpi-core', 'imf-ngdp-rpch-ind'].filter(id => SD[id] && byId[id]);
    const items = ids.map(id => { const mm = byId[id], r = readings(mm, SD[id]); const u = BASE_URL + ((globalThis.__CONCEPT_OF || {})[id] || `/s/${id}/`);
      return `<item><title>${xe(`${mm.short || mm.name}: ${r.last.toLocaleString('en-IN', { maximumFractionDigits: 2 })}${/%/.test(mm.unit) ? '%' : ' ' + mm.unit} (${period(r.at, mm.freq)})`)}</title><link>${xe(u)}</link><guid isPermaLink="false">${id}-${r.at}</guid><description>${xe(`Previous ${r.prev ?? '—'}; a year earlier ${r.yAgo ?? '—'}. Source: ${mm.source}.`)}</description></item>`; }).join('');
    for (const c of catalog) { const S0 = SD[c.id]; if (!S0) continue; const u0 = BASE_URL + ((globalThis.__CONCEPT_OF || {})[c.id] || `/s/${c.id}/`);
      const its = S0.d.map((d, k) => [d, S0.v[k]]).slice(-12).reverse().map(([d, v]) => `<item><title>${xe(`${c.short || c.name}: ${(+v).toLocaleString('en-IN', { maximumFractionDigits: 2 })} (${period(d, c.freq)})`)}</title><link>${xe(u0)}</link><guid isPermaLink="false">${c.id}-${d}</guid></item>`).join('');
      await write(`feeds/${c.id}.xml`, `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>${xe((c.short || c.name) + ' · The Kakistocrat')}</title><link>${xe(u0)}</link><description>${xe(`${c.name}, ${c.unit}, ${c.freq}. Source: ${c.source}.`)}</description>${its}</channel></rss>`); }
    await write('feeds/data.xml', `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>The Kakistocrat: latest Indian data</title><link>${BASE_URL}/economy/</link><description>The latest reading of each headline Indian indicator. A new item appears when a new month or week is published.</description>${items}</channel></rss>`);
    const ics = (globalThis.__EVENTS || []).map(e => { const d = e.date.replace(/-/g, ''); return ['BEGIN:VEVENT', `UID:${d}-${e.name.replace(/\W+/g, '-')}@kakistocrat.pages.dev`, `DTSTAMP:${BUILT.toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`, `DTSTART;VALUE=DATE:${d}`, `SUMMARY:${e.name}${e.ref ? ' (' + e.ref + ')' : ''}${e.time ? ' ' + e.time + ' IST' : ''}`, `DESCRIPTION:${e.body}. ${e.kind === 'official' ? 'Official date.' : 'Usual release day; may move for holidays.'}`, `URL:${BASE_URL}${e.url}`, 'END:VEVENT'].join('\r\n'); }).join('\r\n');
    await write('feeds/calendar.ics', `BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//The Kakistocrat//Release calendar//EN\r\nX-WR-CALNAME:Indian data releases (The Kakistocrat)\r\nX-WR-TIMEZONE:Asia/Kolkata\r\n${ics}\r\nEND:VCALENDAR\r\n`);
    for (const c of catalog) { const nm = c.short || c.name;
      await write(`embed/${c.id}/index.html`, `<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(nm)} · The Kakistocrat</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/styles.css"></head><body class="embed-body">
        <div class="ip-panel" id="e"><div class="mk-chart-head"><b style="font:600 14px var(--sans)">${esc(nm)}</b><div class="mk-ctrl"><span class="seg ip-range">${['1Y', '5Y', 'All'].map(r => `<button type="button" data-r="${r}"${r === 'All' ? ' aria-pressed="true"' : ''}>${r}</button>`).join('')}</span><button type="button" class="btn ghost ip-csv">CSV</button></div></div>
        <div class="ec ip-chart" data-noclick style="height:270px" data-cfg='${esc(JSON.stringify({ ids: [c.id], range: 'All', names: { [c.id]: nm } }))}'></div>
        <p class="meta" style="margin:4px 0 0">${esc(c.unit)}, ${esc(c.freq)}. Source: ${esc(c.source)}. <a href="${BASE_URL}${(globalThis.__CONCEPT_OF || {})[c.id] || '/s/' + c.id + '/'}" target="_blank" rel="noopener">The Kakistocrat →</a></p></div>
        <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js" defer></script><script src="/indicator.js" defer></script></body></html>`); }
  }
  globalThis.__CONCEPTS = CONCEPTS;
  for (const C of CONCEPTS) { if (C.defer) continue;
    const mandiHTML = await (async () => { if (C.path !== '/economy/prices/' || !existsSync('data/markets/mandi.json')) return '';
      const M = JSON.parse(await readFile('data/markets/mandi.json', 'utf8')), days = Object.keys(M.days).sort(), d = days.at(-1), p = days.at(-2); if (!d) return '';
      const nice = c => c.replace(/\(.*?\)/g, m => ' ' + m).replace(/\s+/g, ' ').replace(/^./, x => x.toUpperCase());
      const rows = Object.entries(M.days[d]).filter(([, x]) => x.markets >= 40).sort((a, b) => b[1].markets - a[1].markets).slice(0, 36);
      const st = ['onion', 'tomato', 'potato'].map(c => [c, Object.values(M.states?.[c] || {})[0] || {}]);
      const states = [...new Set(st.flatMap(([, o]) => Object.keys(o)))].sort();
      return `<section class="xr-sec" id="mandi"><h2 class="col-title">Mandi prices today</h2><p class="meta">Wholesale modal prices reported to Agmarknet on ${esc(new Date(d + 'T00:00:00Z').toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }))}, averaged across the markets that reported. ₹ per quintal (100 kg), so ₹2,500 a quintal is ₹25 a kg wholesale. Commodities reported by at least 40 markets.${p ? '' : ' Day-on-day changes appear from the next trading day, and a price history builds from here.'}</p>
        <div class="ip-tw"><table class="ip-t"><thead><tr><th>Commodity</th><th>₹/quintal</th><th>₹/kg</th><th>Markets</th>${p ? '<th>Previous day</th>' : ''}</tr></thead><tbody>${rows.map(([c, x]) => { const q = p && M.days[p][c]; return `<tr><th>${esc(nice(c))}</th><td><b>${x.price.toLocaleString('en-IN')}</b></td><td>${(x.price / 100).toFixed(1)}</td><td>${x.markets}</td>${p ? `<td>${q ? `${q.price.toLocaleString('en-IN')}<span>${x.price >= q.price ? '+' : '−'}${Math.abs((x.price / q.price - 1) * 100).toFixed(1)}%</span>` : '—'}</td>` : ''}</tr>`; }).join('')}</tbody></table></div>
        ${states.length ? `<h3 class="sub-h" style="margin-top:18px">Onion, tomato and potato by state, ₹/quintal</h3><div class="ip-tw"><table class="ip-t"><thead><tr><th>State</th>${st.map(([c]) => `<th>${nice(c)}</th>`).join('')}</tr></thead><tbody>${states.map(sn => `<tr><th>${esc(sn)}</th>${st.map(([, o]) => `<td>${o[sn] != null ? o[sn].toLocaleString('en-IN') : '—'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}
        <p class="meta">Source: Agmarknet, Department of Agriculture and Farmers Welfare, via data.gov.in. Modal price: the price at which most of the day’s trade in that market happened. Unweighted by arrivals.</p></section>`; })();
    const gdpHTML = C.path === '/economy/growth/' && existsSync('data/gdp_q.json') ? (() => { const G = JSON.parse(readFileSync('data/gdp_q.json', 'utf8')), L = G.latest;
      return `<section class="xr-sec" id="quarterly"><h2 class="col-title">Quarterly GDP: ${esc(L.quarter)}</h2><p class="meta">Released ${esc(L.released)} by MoSPI; the next estimate (${esc('the following quarter')}) is due ${esc(L.next)}. ${esc(G.note)}</p>
        <div class="ip-tw"><table class="ip-t"><thead><tr><th>Year-on-year growth, %</th>${L.cols.map(c => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>${L.rows.map(r => `<tr><th>${esc(r[0])}</th>${r.slice(1).map(v => `<td>${v == null ? '—' : `<b>${v.toFixed(1)}</b>`}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
        <p class="meta">Sources: ${G.sources.map(x => `<a href="${esc(x.url)}">${esc(x.name)}</a>`).join('; ')}. A dash: not stated in the sources used. Updated by a scheduled task after each release.</p></section>`; })() : '';
    const cpiYear = y => { const c = JSON.parse(readFileSync('data/markets/cpi_hist.json', 'utf8')), k = Object.keys(c.series).find(k => /^Combined\|General/i.test(k)), v = (c.series[k] || []).filter(r => r[0].startsWith(y) && r[1] != null).map(r => r[1]); return v.length === 12 ? v.reduce((a, b) => a + b, 0) / 12 : null; };
    const pubHTML = C.path === '/economy/jobs/' ? payTable(PUB.plfs, cpiYear) + jobStates(PUB.plfs) + sortJs : C.path === '/economy/gst/' ? gstStates(PUB.gst, PUB.flash) + sortJs : C.path === '/economy/banks/' ? badLoans : '';
    if (C.path === '/economy/gst/') C.extraTop = gstLead(PUB.gst, PUB.flash);
    const extra = pubHTML + gdpHTML + mandiHTML + (C.path === '/economy/prices/' ? infographicsPage({ pageHead, year: BUILT.getUTCFullYear(), basket: JSON.parse(await readFile('data/cpi_basket.json', 'utf8')), only: ['cpi'], head: false }) : '');
    await write(C.path.slice(1) + 'index.html', P({ title: C.title, path: C.path, description: C.desc, body: conceptPage({ ...C, extraBottom: extra }, { SD, byId }) }));
  }
  for (const c of catalog) if (!CONCEPT_OF[c.id]) await write(`s/${c.id}/index.html`, P({ jsonld: { '@context': 'https://schema.org', '@type': 'Dataset', name: c.name, description: `${c.name}${c.unit ? ', ' + c.unit : ''}, ${c.freq}. Source: ${c.source}. Updated automatically.`, url: `${BASE_URL}/s/${c.id}/`, creator: { '@type': 'Person', name: 'Arinjai Das' }, isAccessibleForFree: true, temporalCoverage: c.first && c.last ? `${c.first}/${c.last}` : undefined, distribution: [{ '@type': 'DataDownload', encodingFormat: 'application/json', contentUrl: `${BASE_URL}/api/series/${c.id}.json` }] }, title: c.name, path: `/s/${c.id}/`, ogImage: TAPE_INV[c.id] ? `/img/release/${TAPE_INV[c.id]}.png` : undefined, description: `${c.name}: ${c.unit}, ${c.freq}, ${c.first} to ${c.last}. Chart, history, what moves with it, and the articles that mention it.`, body: entitySeriesPage(c, SD[c.id], { catalog, corr, ment, byId, crumbsFor, tapeBy }) }));
  await write('desk/decisions/index.html', P({ title: 'What was decided in India, day by day', path: '/desk/decisions/', description: 'Decisions by India’s government, Parliament, regulators, courts, companies and states: what changed, who it touches, and the source of each.', body: watchPage(WATCH, { pageHead, today: TODAY_IST }) }));
  await write('desk/releases/index.html', P({ title: 'Every government release and company filing', path: '/desk/releases/', description: 'Every release by every ministry of the Government of India, with the RBI, SEBI and company filings, read every half hour. Search it or choose a ministry.', body: releasesPage({ pageHead }) }));
  await write('api/decisions.json', JSON.stringify({ built: TODAY_IST, entries: WATCH }));
  for (const st of states.states) await write(`state/${slugify(st.name)}/index.html`, P({ title: `${st.name} economy: income, growth and debt`, path: `/state/${slugify(st.name)}/`, description: `${st.name}: income, growth, inflation, debt and finances, ranked against every state, with similar states and related articles.`, body: statePage(st, { S: states, SC, ment, posters, news: latest(WATCH, `/state/${slugify(st.name)}/`) }) }));
  if (W) { const fxCodes = new Set(Object.keys(MK.fx?.rates || {}));
    { const G20 = 'ARG AUS BRA CAN CHN FRA DEU IND IDN ITA JPN KOR MEX RUS SAU ZAF TUR GBR USA BGD LKA NPL PAK BTN MMR THA VNM MYS SGP PHL ARE QAT KWT OMN IRQ IRN ISR EGY NGA'.split(' ');
      const all = Object.keys(W.countries), keep = all.filter(iso => G20.includes(iso) || ment['country:' + iso]?.length); globalThis.__KEEP_C = new Set(keep.map(iso => slugify(cleanCountry(W.countries[iso])))); globalThis.__DROP_C = all.filter(iso => !keep.includes(iso)).map(iso => slugify(cleanCountry(W.countries[iso]))); console.log(`Countries: ${keep.length} pages kept, ${globalThis.__DROP_C.length} thin pages dropped`); }
    for (const iso of Object.keys(W.countries)) { const n = cleanCountry(W.countries[iso]); if (!globalThis.__KEEP_C.has(slugify(n))) continue; await write(`country/${slugify(n)}/index.html`, P({ title: `${n}’s economy against India’s`, path: `/country/${slugify(n)}/`, description: `${n}: GDP, income per person, growth, inflation and debt, ranked among every economy, with India alongside.`, body: countryPage(iso, { W, SC, ment, year: BUILT.getUTCFullYear(), catalog, fxCodes, tradeHTML: MK?.trade ? tradeBlock(MK.trade, iso, n) : '' }) })); }
    await write('explore/index.html', P({ title: 'Explore', path: '/explore/', description: 'Every data series on India’s economy on this site, with a chart, its source and a free download for each.', body: explorePage({ keepC: globalThis.__KEEP_C, nSeries: readdirSync(join(OUT, 'api/series')).length, sections: SECTIONS, catalog, S: states, W, ment, articles: m.articles, net, unusual: UNUSUAL }) })); }
  // site-wide search index: [type, name, url, extra]
  const searchIdx = [
    ...SECTIONS.flatMap(S => S.tabs.map(([u, t, d]) => ['p', t, u, d])), ...RESEARCH.map(([u, t]) => ['p', t, u, 'Research']), ['p', 'India’s economy in ten charts', '/magazine/#ten-charts', 'One chart a page, for students and exam groups'], ['p', 'Corrections', '/corrections/', 'What was wrong, and when it was fixed'],
    ...posters.filter(p => p.id !== 'countries').map(p => ['m', `Map: ${p.kicker}`, `/states/#${p.id}`, p.title]),
    ...catalog.map(c => ['s', c.name, `/s/${c.id}/`, c.group]),
    ...MIN.open.map(x => ['p', x.short, x.url, 'Its decisions, budget and releases']),
    ...states.states.map(st => ['st', st.name, `/state/${slugify(st.name)}/`, 'State']),
    ...(W ? Object.values(W.countries).filter(n => globalThis.__KEEP_C.has(slugify(cleanCountry(n)))).map(n => ['c', cleanCountry(n), `/country/${slugify(cleanCountry(n))}/`, 'Country']) : []),
    ...m.articles.map(a => ['a', a.title, a.url, `${TOPICS[a.topic].short} · ${a.date.slice(0, 10)}`]),
    ...TOPIC_ORDER.map(t => ['p', TOPICS[t].name, `/topic/${t}/`, 'Articles']), 
  ];
  await write('api/search.json', JSON.stringify(searchIdx));
  const HUBSTATS = { series: catalog.length, states: states.states.length, countries: W ? Object.keys(W.countries).length : 0, articles: m.articles.length, links: Object.values(corr).reduce((a, b) => a + b.length, 0) / 2 + Object.values(ment).reduce((a, b) => a + (b ? b.length : 0), 0) + net.links.length };
  api['search'] = 'Site-wide search index: [type, name, url, detail]';
  await write('api/graph.json', JSON.stringify({ built: BUILT.toISOString(), nodes: { series: catalog.map(c => ({ id: c.id, name: c.name, group: c.group, url: `/s/${c.id}/` })), states: states.states.map(st => ({ name: st.name, url: `/state/${slugify(st.name)}/` })), countries: W ? Object.entries(W.countries).map(([iso, n]) => ({ iso, name: cleanCountry(n), url: `/country/${slugify(cleanCountry(n))}/` })) : [] }, articles: m.articles.map(a => ({ url: a.url, title: a.title, date: a.date.slice(0, 10), topic: a.topic, subjects: (a.storyItems || []).map(x => x.k), connected: (a.connected || []).map(c => c.b.url) })), correlations: corr, network: net }));
  api['graph'] = 'The whole data space as one graph: every series, state, country and article; which subjects each article discusses; correlations between all series; and the network of subjects discussed together';
  await write('api/catalog.json', JSON.stringify([...catalog, ...HIDDEN.map(c => ({ ...c, hidden: true }))]));
  // chart images at fixed URLs for embedding in WordPress posts (redrawn on every build)
  try { execSync(`python3 scripts/render_cards.py ${OUT}`, { stdio: 'inherit', timeout: 300000 }); } catch (e) { console.warn('Social cards skipped:', e.message); }
  if (!process.env.SKIP_IMG) { try { execSync(`python3 scripts/render_charts.py ${OUT}`, { stdio: 'inherit', timeout: 900000 }); } catch (e) { console.warn('Chart images skipped:', e.message); } }
  await write('charts/index.html', P({ title: 'Chart workbench', path: '/charts/', description: `Put any two or more series on Indian markets, prices, rates, trade and the world economy on one chart, then share or download it.`, body: workbenchPage([...catalog, ...HIDDEN.map(c => ({ ...c, group: 'World: other countries (annual)' }))], { pageHead }) }));
  api['health'] = 'Site health from the last build: broken internal links, data series that have gone stale, pages missing a title or description';
  api['catalog'] = `Catalogue of ${catalog.length + HIDDEN.length} series (${HIDDEN.length} world series marked hidden have no page but can be charted); each is at /api/series/{id}.json`;
  if (MK) { await write('api/rupee.json', JSON.stringify(rupeeData(MK, tape))); api['rupee'] = 'Rupee page bundle: 15 currencies per US dollar (daily), US rates and dollar index, India repo and 10-year yield, external-sector indicators for India and 13 peers'; }
  await write('api/index.json', JSON.stringify({ site: BASE_URL, updated: BUILT.toISOString(), endpoints: Object.fromEntries(Object.entries(api).map(([k, v]) => [`${BASE_URL}/api/${k}.json`, v])) }, null, 1));


  const reviewPaths = await writeYearReview({
    review, wp: m.articles, fiscal, gdp, repoCsv, repoScript,
    repoResults: execSync('python3 scripts/repo_transmission.py data/repo-transmission.csv', { encoding: 'utf8' }),
    pageHead, publish: P, write,
  });
  const capexAudit = JSON.parse(await readFile('data/fy26-capex-audit.json','utf8'));
  await write('api/research/fy26-capex.json', JSON.stringify(capexAudit));
  await write('research/fy26-capex/data.csv', capexAuditCsv(capexAudit));
  await write('research/fy26-capex/index.html', P({ title: 'FY2025–26 Union capex execution audit', path: '/research/fy26-capex/', description: 'Source-linked Union capital expenditure, from original Budget to provisional FY26 accounts, with interactive variance comparisons and downloadable data.', body: capexAuditPage({ data: capexAudit, pageHead }) }));
  const chinaExposure = chinaInputsData(JSON.parse(await readFile('data/markets/trade.json','utf8')));
  await write('api/research/china-inputs.json', JSON.stringify(chinaExposure));
  await write('research/china-inputs/data.csv', chinaInputsCsv(chinaExposure));
  await write('research/china-inputs/index.html', P({ title: 'India’s China-origin inputs by HS chapter', path: '/research/china-inputs/', description: 'Source-linked India-reported UN Comtrade 2025 merchandise imports from China at HS2, with distinct hypothetical supplier cost calculations.', body: chinaInputsPage({ data: chinaExposure, pageHead }) }));
  const fcnrFinancing = JSON.parse(await readFile('data/fcnr-financing-2026.json','utf8'));
  await write('api/research/fcnr-2026.json', JSON.stringify(fcnrFinancing));
  await write('research/fcnr-2026/facility.csv', fcnrCsv(fcnrFinancing));
  await write('research/fcnr-2026/bop-financing.csv', financingCsv(fcnrFinancing));
  await write('research/fcnr-2026/index.html', P({ title: '2026 NRI deposit financing: RBI facility and balance-of-payments bridge', path: '/research/fcnr-2026/', description: 'How much the RBI’s 2026 NRI deposit window raised, set against what the balance of payments records, with a stress test.', body: fcnrFinancingPage({data:fcnrFinancing,pageHead}) }));
  await write('desk/chronology/index.html', P({ title: 'Timeline of India’s economy, 2025–26', path: '/desk/chronology/', description: 'Every big economic decision and release since April 2025, in order, with the official source and our analysis.', body: chronologyPage({ review, articles: m.articles, pageHead }) }));
  reviewPaths.push('/desk/chronology/', '/research/fy26-capex/', '/research/china-inputs/', '/research/fcnr-2026/');
  await write('index.html', P({ title: '', path: '/', description: 'India’s growth, inflation, jobs, budget, rupee and markets in plain charts, updated daily, with articles that show their evidence. By Arinjai Das.', body: home(m, { SD, byId, repo: globalThis.__REPO, states }) }));
  for (const a of m.articles) await write(`a/${a.slug}/index.html`, P({ title: a.title, description: a.excerpt, path: a.url, active: a.topic, type: 'article', ogImage: shareImage(a), jsonld: articleLd(a, m), body: articlePage(a, m) }));
  for (const t of TOPIC_ORDER) await write(`topic/${t}/index.html`, P({ title: `${TOPICS[t].name}: articles`, description: TOPICS[t].blurb, path: `/topic/${t}/`, active: t, body: topicPage(t, m) }));
  await write('series/index.html', P({ title: 'Series', path: '/series/', description: 'Longer questions about India’s economy, such as the FCNR(B) scheme or trade deals, followed across several articles.', body: seriesIndex(m) }));
  for (const s of m.series) await write(`series/${s.slug}/index.html`, P({ title: s.name, path: `/series/${s.slug}/`, description: s.description, body: seriesPage(s, review, m.series) }));
  await write('archive/index.html', P({ title: 'Archive and search', path: '/archive/', description: 'Every article on India’s economy and politics, searchable by word, section, format and year.', body: archivePage(m) }));
  if (false) for (const i of tape.indicators) await write(`data/${i.id}/index.html`, P({ title: i.label, path: `/data/${i.id}/`, description: i.definition, body: indicatorPage(i, m) }));
  await write('government/index.html', P({ title: 'What India’s government decided, and what it cost', path: '/government/', description: 'The Centre’s latest decisions, the biggest sums approved, and how far the Budget has got. Each has its official source.', body: governmentPage({ W: WATCH, review, budget, ledger, articles: m.articles, pageHead, open: openMap(MIN), parl: PARL }) }));
  await write('government/ministries/index.html', P({ title: 'India’s ministries: budgets and decisions', path: MIN_HOME, description: `What each of the ${MIN.list.length} ministries and departments of India’s government may spend in ${MIN.B.year}, and their latest decisions, each with its source.`, body: ministriesPage(MIN, { pageHead }) }));
  await write('government/parliament/index.html', P({ title: 'Bills in India’s Parliament: passed and pending', path: PAR_HOME, description: 'Every government bill in India’s Parliament since June 2024: what it does, where it stands, how long it was debated, and how the counted votes went.', body: parliamentPage(PARL, { W: WATCH, today: TODAY_IST, pageHead }) }));
  for (const x of MIN.open) await write(x.url.slice(1) + 'index.html', P({ title: `${x.short[0]}${x.short.slice(1)}: decisions and budget`, path: x.url, description: `India’s ${x.short.replace(/^[A-Z](?=[a-z])/, c => c.toLowerCase())}: every recorded decision with its source, what it may spend in ${MIN.B.year}, the dates to watch, and its latest releases.`, body: ministryPage(x, { M: MIN, ledger, events: globalThis.__EVENTS || [], today: TODAY_IST, pageHead }) }));
  await write('daily-life/index.html', P({ title: 'What things cost in India now', path: '/daily-life/', description: 'Food, petrol, loans and jobs in India: what costs more than a year ago, how much of the petrol price is tax, and what banks charge and pay.', body: lifePage({ SD, pump: JSON.parse(await readFile('data/pump.json', 'utf8')), basket: JSON.parse(await readFile('data/cpi_basket.json', 'utf8')), pageHead }) }));
  await write('ledger/index.html', P({ title: 'Policy Ledger', path: '/ledger/', description: 'Indian government policies tracked from the day they were announced to what the data later showed.', body: ledgerPage(ledger, m) }));
  const FCS = scoreCalls(fc, SD, BUILT.toISOString().slice(0, 10)); await write('api/forecasts.json', JSON.stringify({ method: fc.method, calls: FCS.map(({ spark, ...c }) => c) }));
  await write('research/index.html', P({ title: 'Research you can check', path: '/research/', description: 'Longer studies of India’s economy, each published with its data, its method and the limits of what it can show.', body: researchFront() }));
  if (HAS_CALLS) await write('forecasts/index.html', P({ title: 'Forecast Book', path: '/forecasts/', description: 'Forecasts about India’s economy with a stated probability and a date, scored in public when the date arrives.', body: fcPage(fc, FCS, { pageHead }) }));
  if (existsSync('data/markets/mpc.json')) { const MR = JSON.parse(await readFile('data/markets/mpc.json', 'utf8')), MD = mpcData(MR);
    await write('economy/mpc/index.html', P({ title: 'How the RBI’s Monetary Policy Committee voted, meeting by meeting', path: '/economy/mpc/', description: `Every vote by every MPC member since October 2016, from the RBI’s minutes: ${MD.meetings.length} meetings, split decisions and each member’s dissents.`, body: mpcPage(MR, { pageHead }) }));
    await write('api/mpc.json', JSON.stringify({ source: MR.source, meetings: MD.meetings.map(m => ({ meeting: m.date, minutes_released: m.released, minutes: m.url, resolution: m.rate, decision: m.move, votes: m.votes.map(x => [x.name, x.v]), other_resolutions: m.other })) })); }
  await write('economy/budget/index.html', P({ title: 'The Union Budget 2026-27, line by line', path: '/economy/budget/', description: 'How far the Centre has got through its 2026-27 Budget: receipts, spending and the fiscal deficit against the full-year plan.', body: budgetPage(budget, { pageHead, findRelated, articles: m.articles }) + infographicsPage({ pageHead, year: BUILT.getUTCFullYear(), only: ['rupee'], head: false }) + conceptPage({ bare: true, panels: [{ anchor: 'fiscal', title: 'General government debt and deficit, per cent of GDP', ids: ['imf-ggxwdg-ngdp-ind', 'imf-ggxcnl-ngdp-ind'], line: 0, note: 'Centre plus states, IMF World Economic Outlook, fiscal year. Net lending is the overall balance (negative: deficit). Dashed: IMF projections.' }] }, { SD, byId }) }));
  const msmeHTML = await (async () => { if (!existsSync('data/ogd/msme.json')) return ''; const M = JSON.parse(await readFile('data/ogd/msme.json', 'utf8')); const st = {};
    for (const r of M.rows) { const k = r.state_name.replace(/\b\w+/g, w => w[0] + w.slice(1).toLowerCase()).replace(/\bAnd\b/g, 'and'); const a = st[k] ||= { micro: 0, small: 0, medium: 0, total: 0, districts: 0 }; for (const f of ['micro', 'small', 'medium', 'total']) a[f] += +r[f] || 0; a.districts++; }
    const rows = Object.entries(st).sort((a, b) => b[1].total - a[1].total), all = rows.reduce((s, [, a]) => s + a.total, 0);
    const top = M.rows.slice().sort((a, b) => b.total - a.total).slice(0, 10);
    return `<div class="wrap"><section class="xr-sec" id="msme"><h2 class="col-title">Small business registrations (Udyam)</h2><p class="meta">Enterprises registered on the Udyam portal, cumulative, by state, from the Ministry of MSME via data.gov.in (fetched ${esc(M.fetched.slice(0, 10))}). ${all.toLocaleString('en-IN')} enterprises in all. Registration is voluntary and counts firms, not jobs or output, so it measures formalisation as much as activity.</p>
      <div class="ip-tw"><table class="ip-t"><thead><tr><th>State</th><th>Total</th><th>Share of India</th><th>Micro</th><th>Small</th><th>Medium</th><th>Districts</th></tr></thead><tbody>${rows.map(([k, a]) => `<tr><th>${esc(k)}</th><td><b>${a.total.toLocaleString('en-IN')}</b></td><td>${(a.total / all * 100).toFixed(1)}%</td><td>${a.micro.toLocaleString('en-IN')}</td><td>${a.small.toLocaleString('en-IN')}</td><td>${a.medium.toLocaleString('en-IN')}</td><td>${a.districts}</td></tr>`).join('')}</tbody></table></div>
      <h3 class="sub-h" style="margin-top:16px">The ten districts with the most registrations</h3><p class="chips">${top.map(r => `<span class="chip">${esc(r.district_name)}, ${esc(r.state_name.toLowerCase().replace(/\b\w/g, c => c.toUpperCase()))}: ${(+r.total).toLocaleString('en-IN')}</span>`).join('')}</p></section></div>`; })();
  await write('states/index.html', P({ title: 'India’s states compared', path: '/states/', description: 'Indian states compared on income per person, growth, inflation, debt and interest burden, and each state’s economy set beside a country of the same size.', body: statesPage(states, { pageHead }) + infographicsPage({ pageHead, year: BUILT.getUTCFullYear(), sc: JSON.parse(await readFile('data/states_countries.json', 'utf8')), statePos: states.states, only: ['sc'], head: false }) + msmeHTML }));
  if (MK) {
    await write('markets/index.html', P({ title: 'Markets', path: '/markets/', description: 'The Nifty 50 and every main NSE index: closing levels, price-to-earnings ratio, sectors, top movers and how many shares rose.', body: marketsPage(MK, { pageHead }) + `<div class="wrap"><div class="live"><span><span class="dot"></span>Live</span><span>Bitcoin <b data-live="BTC-USD">…</b></span><span>Ether <b data-live="ETH-USD">…</b></span><small>Coinbase, in US$; change over 24 hours. Indian market data are end of day.</small></div><script src="/live.js" defer></script></div>` }));
    await write('commodities/index.html', P({ title: 'Commodities', path: '/commodities/', description: 'World prices of oil, gas, gold, metals, fertiliser and food, each with its change over a year and its five-year range.', body: commoditiesPage(MK, { pageHead }) }));
  }
  if (existsSync('data/districts.json')) { const DD = JSON.parse(await readFile('data/districts.json', 'utf8')); await write('api/districts.json', JSON.stringify(DD)); api['districts'] = 'District indicators keyed by Census 2011 district code (Census 2011 and NFHS-5 phase 1), with names; boundaries at /geo/india-districts.json';
    await write('districts/index.html', P({ title: 'India, district by district', path: '/districts/', description: 'An interactive map of India’s 640 districts: literacy, women at work, toilets, tap water, cooking gas, phones, the internet, child stunting and anaemia.', body: districtsPage(DD, { pageHead }) })); }
  // ---- Nifty 500 companies
  const CO = loadCompanies();
  if (CO) {
    globalThis.__CO_IND = Object.fromEntries(Object.values(CO.C).map(x => [`/company/${x.slug}/`, x.ind]));
    const coRx = x => x.n.length >= 6 ? new RegExp('\\b' + x.n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'i') : null;
    const plain = m.articles.map(a => ({ a, t: (a.title + ' ' + a.html).replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&') }));
    for (const x of Object.values(CO.C)) { const re = coRx(x); const arts = re ? plain.filter(p => re.test(p.t)).map(p => p.a) : [], news = latest(WATCH, `/company/${x.slug}/`), noindex = !arts.length && !news; if (noindex) THIN.add(`/company/${x.slug}/`);
      await write(`company/${x.slug}/index.html`, P({ title: `${x.n}: share price and market value`, path: `/company/${x.slug}/`, noindex, description: `${x.n} on the NSE: closing price, market value, returns against the Nifty, 52-week range, trading and delivery, and the biggest ${x.ind} peers.`, body: companyPage(x, { CO, SD, byId, articles: arts, news }) })); }
    searchIdx.push(...Object.values(CO.C).map(x => ['co', `${x.n} (${x.s})`, `/company/${x.slug}/`, x.ind]), ['p', 'Companies: the Nifty 500', '/companies/', 'Market map']); await write('api/search.json', JSON.stringify(searchIdx));
    { const G = JSON.parse(await readFile('data/groups.json', 'utf8')), I = industries(CO), O = { CO, G, SD, pageHead, W: WATCH };
      await write('industry/index.html', P({ title: 'Industry in India: 20 industries and the biggest companies', path: '/industry/', description: 'India’s industries one by one: what factories, mines and power stations make, the biggest companies and business houses, and what each is worth.', body: industryFront(O) }));
      await write('industry/houses/index.html', P({ title: 'India’s business houses and what they own', path: '/industry/houses/', description: 'Tata, Reliance, Adani, Bajaj, Aditya Birla and other Indian business houses: every listed company each one owns, its value and its share price over a year.', body: housesPage(O) }));
      for (const x of I) { globalThis.__CO_IND[x.url] = x.ind; await write(x.url.slice(1) + 'index.html', P({ title: `${x.name}: India’s largest companies`, path: x.url, description: `India’s largest listed companies in ${x.name.toLowerCase()}: what each is worth, how its share price has moved in a month and a year, and articles on the industry.`, body: industryPage(x, { ...O, I }) })); }
      searchIdx.push(...I.map(x => ['p', x.name, x.url, 'Industry']), ...houses(CO, G).map(h => ['p', h.name, `/industry/houses/#${h.id}`, 'Business house'])); await write('api/search.json', JSON.stringify(searchIdx));
      await write('api/industries.json', JSON.stringify({ date: CO.date, source: 'NSE', industries: I.map(x => ({ name: x.name, nse_name: x.ind, companies: x.xs.length, value_crore: x.v, share_pct: +x.share.toFixed(2) })), houses: houses(CO, G).map(h => ({ name: h.name, companies: h.xs.map(x => x.s), value_crore: h.v })) })); }
    await write('companies/index.html', P({ title: 'The Nifty 500, company by company', path: '/companies/', description: 'India’s 500 largest listed companies on one map: market value, returns over a day, a month and a year, by industry, each with its own page.', body: companiesHub(CO, { pageHead }) }));
    await write('api/companies-rows.txt', companyRows(CO).slice(25).join(''));
    await write('api/companies.json', JSON.stringify({ date: CO.date, companies: Object.values(CO.C).map(({ c, t, dp, ...x }) => x) })); api['companies'] = 'Nifty 500 companies: name, industry, ISIN, market value (₹ crore), last close, returns over a day, week, month, quarter, six months, a year and the year to date, 52-week range, turnover and delivery share (NSE)';
  }
  { const L = id => (globalThis.__CONCEPT_OF || {})[id] || `/s/${id}/`;
    const G = [['Activity', [['gdp-q', '/economy/growth/', 'Real GDP growth'], ['activity-index'], ['upi-value-yoy'], ['iip-general'], ['iip-manufacturing'], ['iip-capital'], ['oil-consumption-yoy'], ['gst-net-yoy', '/economy/gst/', 'GST growth, after refunds']]], ['Jobs', [['jobs-ur', '/economy/jobs/', 'Unemployment'], ['jobs-ur-youth', '/economy/jobs/', 'Unemployment, age 15 to 29'], ['jobs-lfpr-female', '/economy/jobs/', 'Women in the workforce']]], ['Prices', [['india-cpi'], ['cpi-core'], ['cpi-food'], ['wpi'], ['imf-pcpipch-ind']]],
      ['Money, credit and rates', [['india-repo'], ['rbi-call'], ['rbi-gsec10'], ['spread-in-us-10y'], ['rbi-credit-yoy'], ['rbi-deposits-yoy'], ['rbi-m3-yoy'], ['rbi-cd-ratio']]],
      ['Public finance', [['imf-ggxcnl-ngdp-ind'], ['imf-ggxwdg-ngdp-ind']]],
      ['External', [['imf-bca-ngdpd-ind'], ['in-exports'], ['in-imports'], ['oil-crude-bill'], ['rbi-fx-total', null, 'Foreign exchange reserves'], ['fx-usdinr', null, 'Rupee per US dollar'], ['wdi-dt-dod-dect-gn-zs-ind']]],
      ['Markets', [['fpi-equity'], ['mf-equity'], ['nse-nifty-50', null, 'Nifty 50'], ['nifty50-pe', null, 'Nifty 50 P/E'], ['nse-india-vix', null, 'India VIX'], ['fred-dcoilbrenteu', null, 'Brent crude']]]].map(([g, xs]) => [g, xs.map(([id, u, l]) => [id, u || L(id), l])]);
    await write('economy/index.html', P({ title: 'India macro dashboard', path: '/economy/', description: 'Every headline number on India’s economy in one table, from growth and inflation to the budget and the rupee, each against its own history.',
      body: `<div class="mk-top"><div class="wrap"><div class="mk-head"><div><span class="kicker">Economy</span><h1>India macro dashboard</h1><p class="dek sm">Every headline number, set against last year and the past ten. Tap one for its full page.</p></div></div></div></div>
      <div class="wrap"><section class="xr-sec">${dashboardPage(G, { SD, byId })}</section></div>` })); }
  if (MK?.trade) { const cs = {}, cn = {}; for (const iso of Object.keys(W.countries)) { cn[iso] = cleanCountry(W.countries[iso]); cs[iso] = slugify(cn[iso]); } await write('trade/index.html', P({ title: 'India’s trade: who buys, who sells, and what', path: '/trade/', description: 'India’s goods exports and imports by partner and product since 2015, from UN Comtrade, with surpluses, deficits and every partner linked to its country page.', body: tradePage(MK.trade, { pageHead, countrySlug: cs, countryName: cn }) })); }
  if (MK?.rbiFx) { const C = globalThis.__CONCEPTS.find(c => c.path === '/external/');
    const full = externalPage(MK, { pageHead, episodes: JSON.parse(await readFile('data/episodes.json', 'utf8')), rupee: rupeePage(MK, tape, { pageHead, embed: true }) });
    // keep the rupee lab, the stacked reserves with the FCNR(B) windows and the episode comparison; drop the money-market and annual sections (now on Rates and Balance of payments)
    const w1 = full.indexOf('<div class="wrap">'), w2 = full.indexOf('<div class="wrap">', w1 + 5), body = full.slice(w2 + '<div class="wrap">'.length);
    const parts = body.split('<section '), keep = [parts[0]];
    for (const pc of parts.slice(1)) { if (/id="xt-rates"|id="xt-annual"|>Use the data</.test(pc)) { const k = pc.lastIndexOf('</section>'); keep.push('<!--x-->' + pc.slice(k + 10)); } else keep.push('<section ' + pc); }
    const lab = keep.join('').replace(/<!--x-->/g, '').replace(/<\/div>\s*(<script>window.__XT)/, '$1');
    await write('external/index.html', P({ title: C.title, path: '/external/', description: C.desc, body: conceptPage({ ...C, extraTop: `<div class="xt-lab">${lab}</div>` }, { SD, byId }) })); }
  if (MK?.imfWorld) await write('world/index.html', P({ title: 'India against the world', path: '/world/', description: 'Where India ranks among every economy in the IMF World Economic Outlook: GDP, income per person, growth, inflation, debt and the current account.', body: worldPage(MK.imfWorld, { pageHead, year: BUILT.getUTCFullYear() }).replace(/<\/div><\/div><\/div>\s*<div class="wrap">/, m => m.replace(/<div class="wrap">$/, latest(WATCH, '/world/', 'Deals and decisions between countries', 10, true) + '<div class="wrap">')) + infographicsPage({ pageHead, year: BUILT.getUTCFullYear(), only: ['race', 'bub', 'debt'], head: false }) }));
  if (MK) { const AF = appendixFiles(MK, SD, byId); for (const [n, f] of Object.entries(AF)) await write(`api/csv/${n}`, f.csv); }
  if (MK?.portwatch) await write('hormuz/index.html', P({ title: 'Chokepoint watch: Hormuz and the shipping lanes', path: '/hormuz/', description: 'Daily ship transits through the Strait of Hormuz, Bab el-Mandeb, Suez, the Cape of Good Hope and Malacca, from IMF PortWatch.', body: hormuzPage(MK, { pageHead }) }));
  await write('api/index.html', P({ title: 'Data API', path: '/api/', description: 'Every dataset behind The Kakistocrat as free JSON and CSV files, with sources. No sign-up and no key.', body: apiPage(api) }));
  { const G = JSON.parse(await readFile('data/guess.json', 'utf8')), jr = async f => existsSync(f) ? JSON.parse(await readFile(f, 'utf8')) : null;
    const items = guessItems(G, { series: SD, states: JSON.parse(await readFile('data/states.json', 'utf8')), imf: await jr('data/markets/imf_world.json'), trade: await jr('data/markets/trade.json'), inrLong: await jr('data/markets/inr_long.json') });
    await write('guess/index.html', P({ title: 'Guess the number', path: '/guess/', description: 'A free daily game: guess one real figure about India’s economy in six tries, then share your result. A new number every midnight.', body: guessPage(items, G, { pageHead, subscribeBox, base: BASE_URL }) }));
    await write('following/index.html', P({ title: 'Stories I’m following', path: '/following/', description: 'The big stories in India’s economy, each on one card: the question, where it stands today, the next date, and what would change the answer.', body: followingPage(JSON.parse(await readFile('data/following.json', 'utf8')), { pageHead, articles: m.articles, series: m.series, today: new Date(BUILT.getTime() + 198e5).toISOString().slice(0, 10) }) })); }
  // look-up pages: a number's whole record in one table
  const HIST = histories({ SD, repo: JSON.parse(await readFile('data/repo_history.json', 'utf8')), inrLong: existsSync('data/markets/inr_long.json') ? JSON.parse(await readFile('data/markets/inr_long.json', 'utf8')) : null });
  await write('history/index.html', P({ title: 'Past figures', path: '/history/', description: 'The RBI’s repo rate, India’s inflation, GST collections and the dollar-rupee rate: every past reading in one table each, free to download.', body: historyHub(HIST, { pageHead }) }));
  for (const h of HIST) { await write(`${h.url.slice(1)}index.html`, P({ title: h.title, path: h.url, description: h.desc, body: historyPage(h, HIST, { pageHead }) })); await write(`${h.url.slice(1)}data.csv`, h.csv); }
  await write('404.html', P({ title: 'Page not found', path: '/404', body: notFound() }));

  const idx = m.articles.map(a => ({ title: a.title, excerpt: a.excerpt, url: a.url, date: a.date.slice(0, 10), topic: a.topic, topicName: TOPICS[a.topic].short, color: TOPICS[a.topic].color, format: a.format, series: a.series[0]?.name || '', pic: coverData(a) }));
  await write('search.json', JSON.stringify(idx)); await write('api/mystate.json', JSON.stringify(myStates(states)));
  const urls = ['/', ...SECTIONS.flatMap(S => S.tabs.map(t => t[0])), ...MIN.open.map(x => x.url), ...RESEARCH.map(t => t[0]), '/corrections/', '/research/', ...reviewPaths, '/series/', '/archive/', '/explore/', '/ledger/', ...(HAS_CALLS ? ['/forecasts/'] : []), '/desk/', '/desk/calendar/', '/desk/archive/', '/markets/', '/companies/', '/commodities/', '/terminal/', '/economy/', '/economy/activity/', '/markets/flows/', '/economy/growth/', '/economy/industry/', '/economy/money/', '/economy/prices/', '/economy/rates/', '/economy/budget/', '/external/balance-of-payments/', '/external/', '/external/data/', '/trade/', '/hormuz/', '/states/', '/districts/', '/world/', '/what-if/', '/what-if/my-inflation/', '/what-if/rupee-value/', '/what-if/policy-rule/', '/what-if/debt-path/', '/what-if/pump-price/', '/what-if/gst-pass-through/', '/charts/', '/stories/hormuz/', '/api/', '/history/', ...HIST.map(h => h.url), ...TOPIC_ORDER.map(t => `/topic/${t}/`), ...m.series.map(s => `/series/${s.slug}/`), ...catalog.map(c => `/s/${c.id}/`), ...(existsSync('data/markets/nse500_meta.json') ? Object.keys(JSON.parse(readFileSync('data/markets/nse500_meta.json', 'utf8')).companies).map(s => `/company/${s.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-')}/`).filter(u => existsSync(join(OUT, u, 'index.html'))) : []), ...states.states.map(st => `/state/${slugify(st.name)}/`), ...(existsSync(join(OUT, 'country')) ? readdirSync(join(OUT, 'country')).map(c => `/country/${c}/`) : [])];
  { const CO = globalThis.__CONCEPT_OF || {}; const seen = new Set(); for (let k = urls.length - 1; k >= 0; k--) urls[k] = urls[k].replace(/^\/s\/([a-z0-9-]+)\/$/, (m, id) => CO[id] || m).split('#')[0]; const u2 = urls.filter(u => !goneTo(u) && !seen.has(u) && seen.add(u)); urls.length = 0; urls.push(...u2.filter(u => !THIN.has(u)), ...m.articles.map(a => a.url)); }
  // lastmod only where it is known: articles carry WordPress's own time of the last change
  const MOD = Object.fromEntries(m.articles.map(a => [a.url, `${a.modified.slice(0, 19)}+05:30`]));
  const smap = us => `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${us.map(u => `<url><loc>${BASE_URL}${u}</loc>${MOD[u] ? `<lastmod>${MOD[u]}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`;
  await write('sitemap.xml', smap(urls)); await write('sitemap-articles.xml', smap(m.articles.map(a => a.url)));
  const rfc = d => new Date(d.slice(0, 19) + '+05:30').toUTCString();
  await write('feed.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>The Kakistocrat</title><link>${BASE_URL}/</link><atom:link href="${BASE_URL}/feed.xml" rel="self" type="application/rss+xml"/><description>India’s economy, with the evidence. By Arinjai Das.</description><language>en-gb</language>${m.articles.slice(0, 20).map(a => `<item><title>${esc(a.title)}</title><link>${BASE_URL}${a.url}</link><guid isPermaLink="true">${BASE_URL}${a.url}</guid><pubDate>${rfc(a.date)}</pubDate><description>${esc(a.excerpt)}</description></item>`).join('')}</channel></rss>\n`);
  await write('robots.txt', `User-agent: *\nAllow: /\nSitemap: ${BASE_URL}/sitemap.xml\nSitemap: ${BASE_URL}/sitemap-articles.xml\n`);
  const MOVED = [['/today/', '/desk/'], ['/rupee/', '/external/'], ['/maps/', '/states/'], ['/maps/districts/', '/districts/'], ['/infographics/', '/states/'], ['/tools/shock-lab/', '/what-if/'], ['/tools/pump-price/', '/what-if/pump-price/'], ['/tools/emi/', '/what-if/'], ['/tools/budget-x-ray/', '/economy/budget/'], ['/tools/india-by-state/', '/states/'], ['/tools/two-chart-test/', '/charts/'], ['/tools/exposure/', '/what-if/'], ['/chartle/', '/charts/'], ['/explainers/', '/archive/'], ...(HAS_CALLS ? [] : [['/forecasts/', '/ledger/']]), ...HIDDEN.map(c => { const iso = c.id.split('-').pop().toUpperCase(), n = W?.countries?.[iso]; return n ? [`/s/${c.id}/`, `/country/${slugify(cleanCountry(n))}/`] : null; }).filter(Boolean), ...Object.entries(TAPE_S).map(([k, v]) => [`/data/${k}/`, `/s/${v}/`])];
  for (const [id, u] of Object.entries(globalThis.__CONCEPT_OF || {})) MOVED.push([`/s/${id}/`, u]);
  for (const [a, t] of GONE) for (const M of MOVED) if (M[1].startsWith(a)) M[1] = t;
  // exact addresses first, wildcards last: Cloudflare counts every rule after the first wildcard towards a limit of 100 and drops the rest
  { const seen = new Set(), exact = [...(globalThis.__DROP_C || []).map(s => [`/country/${s}/`, '/world/']), ...MOVED].flatMap(([a, b]) => [[a, b], [a.replace(/\/$/, ''), b]]).filter(([a, b]) => a && a !== b && !seen.has(a) && seen.add(a));
    await write('_redirects', exact.map(([a, b]) => `${a} ${b} 301\n`).join('') + GONE.map(([a, t]) => `${a}* ${t} 301\n`).join('')); }
  await write('_headers', `/api/*\n  Access-Control-Allow-Origin: *\n  Cache-Control: public, max-age=900\n/wp-kit/*\n  Access-Control-Allow-Origin: https://thekakisto.wordpress.com\n  Cache-Control: no-store\n  X-Robots-Tag: noindex\n/mock-exam/*\n  X-Robots-Tag: noindex\n/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n/fonts/*\n  Cache-Control: public, max-age=31536000, immutable\n${[...VERS].filter(x => x[1]).map(([f]) => `/${f}\n  Cache-Control: public, max-age=31536000, immutable\n`).join('')}`);
  { const CO = globalThis.__CONCEPT_OF || {}, { readdir } = await import('node:fs/promises');
    for (const f of (await readdir(OUT, { recursive: true })).filter(f => f.endsWith('.html') || f === 'search.json' || f.endsWith('.json') && f.startsWith('api/') && !f.startsWith('api/series/'))) {
      const fp = join(OUT, f), h = await readFile(fp, 'utf8'), h2 = (f.endsWith('.html') ? tidyLinks(h) : h).replace(/\/s\/([a-z0-9-]+)\//g, (m, id) => CO[id] || m); if (h2 !== h) await writeFile(fp, h2); } }
  console.log(`Built ${m.articles.length} articles, ${m.series.length} series → ${OUT}/`);
  try { execSync(`node scripts/check_site.mjs ${OUT}`, { stdio: 'inherit' }); } catch (e) { console.warn('Site checks failed to run:', e.message); }
}
main().catch(e => { console.error(e); process.exit(1); });
