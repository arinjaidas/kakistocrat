// Articles to read, at the foot of every data page. Each subject has a hand-picked list of WordPress post ids, best first.
// A new article whose title matches the subject's words goes to the front by itself, so the lists stay current.
// To change a page's articles, edit its ids here. The same article may sit on several pages.
import { readFileSync } from 'node:fs';
export const PICKED_TO = 1907; // newest article when the lists were picked; later ones join by title
const G = {
  growth: [[1844, 1814, 1794, 1804, 1082, 1089, 1076, 245], /\bGDP\b|\bgrew\b|economic growth/i],
  jobs: [[1833, 1122, 1808, 1108, 1092, 1468, 1116, 1071], /\bjobs?\b|unemploy|wages|labour|EPFO/i],
  prices: [[1786, 1797, 1845, 1106, 1822, 1081, 1088, 1068], /inflation|\bCPI\b|\bWPI\b|consumer prices/i],
  food: [[1825, 1828, 1406, 1095, 1524, 1077, 1527, 1098], /crop|harvest|monsoon|farm|fertiliser|food|onion|sowing/i],
  budget: [[1900, 1809, 1113, 1079, 1076, 1491, 1087, 1120], /budget|fiscal|capex|subsid|deficit maths/i],
  gst: [[1797, 1792, 1491, 1493, 1087, 1113, 1490], /\bGST\b|\bcess\b|tax cut/i],
  industry: [[1822, 1837, 1823, 1089, 1103, 1119, 1078, 1105], /factor(y|ies)|manufactur|industrial|\bPLI\b|chip/i],
  activity: [[1504, 1087, 1804, 1788, 1107, 1534, 1556, 1082], /\bUPI\b|fuel demand|payments|power demand/i],
  rates: [[1845, 1860, 1114, 1846, 1096, 1070, 1088, 1799], /repo|\bRBI.{0,30}(hike|cut|hold|pause|rate)|bond.?(market|yield)/i],
  banks: [[1799, 1791, 1847, 1070, 1481, 1788, 1479, 1853], /borrowers|loans?\b|deposit rates|lenders|bank lending/i],
  money: [[1788, 1482, 1850, 1075, 1478, 1480, 1853, 1090], /bank credit|bank lending|money supply|liquidity|co-operative bank/i],
  mpc: [[1860, 1856, 1845, 1114, 1096, 1070, 1088, 1068], /\bMPC\b|dissent|\bRBI.{0,30}(hike|cut|hold|pause|vote)/i],
  forecasts: [[1845, 1786, 1114, 1106, 1096, 1088, 1068, 1856], /forecast|projection/i],
  markets: [[1827, 1846, 1101, 1627, 1629, 1630, 1517, 1512], /share price|stock market|equity|\bIPO|\bSEBI\b|Nifty/i],
  flows: [[1846, 1827, 1109, 1072, 1512, 1101, 1518, 1816], /foreign investors|\bFPI\b|portfolio flows|mutual fund/i],
  companies: [[1827, 1101, 1788, 1837, 1823, 1479, 1090, 1093], /\bSEBI\b|buyback|compan(y|ies)|profits|shareholder/i],
  commodities: [[1843, 1603, 1406, 1094, 1408, 1085, 1604, 1102], /\boil\b|gold|\bLPG\b|commodit|fertiliser|nickel|copper|diesel/i],
  rupee: [[1782, 1816, 1841, 1115, 1072, 1109, 1512, 1795], /rupee|forex|reserves|dollar cushion|dollar window/i],
  bop: [[1816, 1109, 1097, 1789, 1782, 1072, 1843, 1834], /current.account|balance of payments|goods deficit|remittance|external deficit/i],
  trade: [[1835, 1821, 1830, 1410, 1080, 1104, 1803, 1613, 1796], /tariff|export|import|trade deal|\bFTA\b|customs/i],
  shipping: [[1085, 1541, 1795, 1603, 1102, 1821, 1605, 1534], /hormuz|shipping|sea routes|tanker|\boil\b|\bLPG\b/i],
  states: [[1493, 1490, 1500, 1489, 1430, 1428, 1829, 1117], /\bstates?\b|finance commission|devolution/i],
  statefin: [[1500, 1489, 1493, 1490, 1074, 1429, 1545, 1117], /state (capital|budget|debt)|devolution|cash transfer|finance commission/i],
  districts: [[1117, 1507, 1098, 1527, 1468, 1091, 1829, 1112], /district|rural|panchayat|village/i],
  world: [[1602, 1601, 1607, 1609, 1844, 1604, 1605, 1640], /world (growth|economy)|\bIMF\b|global/i],
  cities: [[1436, 1437, 1430, 1429, 1591, 1588, 1428, 1594], /cit(y|ies)|urban|metro/i],
  power: [[1578, 1575, 1551, 1545, 1556, 1078, 1084, 1099], /power|electricity|solar|storage|grid|hydro/i],
  tech: [[1837, 1849, 1086, 1627, 1505, 1626, 1506, 1103], /\bAI\b|data centre|chip|software|privacy rules/i],
  telecom: [[1507, 1508, 1504, 1505, 1626, 1086], /spectrum|broadband|telecom|satellite/i],
  health: [[1471, 1470, 1469, 1467, 1106], /health|hospital|medicine|pharma/i],
  consumer: [[1797, 1822, 1830, 1786, 1835, 234, 1504], /consum|household|\bGST\b/i],
  autos: [[1087, 1588, 1823, 1089, 1797, 1603], /vehicle|\bcars?\b|e-bus|\bEV\b/i],
  metals: [[1408, 1456, 1458, 1843, 1119, 1459, 1613, 1460], /steel|metal|carbon border|mineral|nickel|copper/i],
  gold: [[1843, 1094, 1097, 1816, 1109], /gold/i],
  farmin: [[1406, 1828, 1120, 1118, 1900, 1604], /fertiliser|\bDAP\b|urea|potash/i],
  crops: [[1825, 1095, 1524, 1098, 1073, 1106, 1604], /crop|harvest|wheat|rice|cotton|sugar|apple/i],
  transport: [[1093, 1107, 1534, 1539, 1541, 1535, 1591], /airline|freight|rail|port|logistics/i],
  building: [[1809, 1079, 1091, 1575, 1593, 1489, 1437], /infrastructure|capex|construction|housing|roads/i],
  textiles: [[1069, 1835, 1104, 1796, 1821, 1080], /textile|garment|cotton|tariff/i],
  chem: [[1105, 1828, 1099, 1456, 1822, 1613], /chemical|hydrogen|plastic/i],
  usa: [[1803, 1821, 1083, 1612, 1614, 1796, 1072, 1615], /America|\bUS\b|\bFed\b/i],
  europe: [[1080, 1456, 1458, 1513, 1633, 1460, 1635], /Europe|\bEU\b|\bECB\b|euro\b/i],
  china: [[1607, 1610, 1609, 1608, 1606, 1613, 1119], /China/i],
  uk: [[1104, 1830, 1515, 1080], /\bUK\b|Britain/i],
  neighbours: [[1499, 1444, 1445, 1449, 1450, 1451, 1443, 350], /Pakistan|Bangladesh|Sri Lanka|Nepal|Maldives/i],
  africa: [[1636, 1637, 1638, 1639, 1640, 1621], /Ghana|Zambia|Ethiopia|Africa|debt/i],
  ukraine: [[1617, 1618, 1619, 1620, 1616, 1111], /Ukraine|Russia/i],
  glance: [[1844, 1833, 1786, 1845, 1113, 1789, 1900, 1788], /India’s economy|this week in/i],
  contest: [[1786, 1106, 1081, 1845, 1822, 1068], /inflation/i],
  evidence: [[1804, 1082, 1122, 1106, 1808, 1535], /data|estimate|revision/i],
  calendar: [[1804, 1786, 1833, 1844, 1789, 1856], /India’s economy|this week in/i],
  timeline: [[1814, 1808, 1797, 1845, 1083, 1841], /rules|reform/i],
  ledger: [[1823, 1828, 1829, 1831, 1074, 1808, 1797], /scheme|promise|guarantee|subsid/i],
  calls: [[1845, 1786, 1602, 1076, 1804, 1856], /forecast/i],
  capexaudit: [[1809, 1079, 1089, 1489, 1113, 1900], /capex|capital spending/i],
  chinain: [[1613, 1119, 1103, 1837, 1611, 1823], /China|import/i],
  law: [[1808, 1090, 1071, 1479, 1480, 1505], /Parliament|\blaws?\b|Lok Sabha/i],
  nri: [[1816, 1115, 1841, 1109, 1072, 1814], /deposits|\bNRI\b|FCNR/i],
};
const PAGE = { '/economy/': 'glance', '/government/': 'ledger', '/government/ministries/': 'budget', '/government/parliament/': 'law', '/industry/': 'industry', '/industry/houses/': 'companies', '/daily-life/': 'consumer', '/economy/growth/': 'growth', '/economy/jobs/': 'jobs', '/economy/prices/': 'prices', '/economy/food/': 'food', '/economy/budget/': 'budget', '/economy/gst/': 'gst', '/economy/industry/': 'industry',
  '/economy/activity/': 'activity', '/economy/rates/': 'rates', '/economy/banks/': 'banks', '/economy/money/': 'money', '/economy/mpc/': 'mpc', '/economy/rbi-forecasts/': 'forecasts', '/markets/': 'markets', '/markets/flows/': 'flows',
  '/companies/': 'companies', '/commodities/': 'commodities', '/external/': 'rupee', '/external/balance-of-payments/': 'bop', '/trade/': 'trade', '/hormuz/': 'shipping', '/states/': 'states', '/states/government/': 'statefin',
  '/districts/': 'districts', '/world/': 'world', '/beat-the-rbi/': 'contest', '/quiz/': 'glance', '/explore/': 'evidence', '/charts/': 'evidence', '/api/': 'evidence', '/desk/calendar/': 'calendar', '/desk/archive/': 'glance',
  '/desk/chronology/': 'timeline', '/ledger/': 'ledger', '/forecasts/': 'calls', '/research/fy26-capex/': 'capexaudit', '/research/china-inputs/': 'chinain', '/research/fcnr-2026/': 'nri' };
const INDUSTRY = [[/financ|bank/i, 'banks'], [/information tech/i, 'tech'], [/telecom|media/i, 'telecom'], [/health|pharma/i, 'health'], [/automobile/i, 'autos'], [/power|utilit/i, 'power'], [/oil|gas|fuel/i, 'shipping'], [/metal|mining/i, 'metals'],
  [/construction|realty|cement/i, 'building'], [/capital goods/i, 'industry'], [/chemical/i, 'chem'], [/textile/i, 'textiles'], [/^services/i, 'transport'], [/consumer services/i, 'consumer'], [/consumer/i, 'consumer']];
const COUNTRY = [['ukraine', /^(ukraine|russia)$/], ['usa', /^(united-states|canada|mexico)$/], ['china', /^(china|taiwan|hong-kong)$/], ['uk', /^united-kingdom$/], ['neighbours', /^(pakistan|bangladesh|sri-lanka|nepal|bhutan|maldives|myanmar|afghanistan)$/],
  ['europe', /^(france|germany|italy|sweden|switzerland|greece|spain|netherlands|belgium|poland)$/], ['shipping', /^(iran|iraq|oman|qatar|kuwait|saudi-arabia|united-arab-emirates|israel|lebanon|syria|egypt|west-bank-and-gaza|turkiye)$/], ['africa', /^(ghana|zambia|ethiopia|nigeria|south-africa|kenya)$/]];
const SERIES = [[/^cpi-g-food/, 'food'], [/^cpi/, 'prices'], [/^fbil|gsec|g-sec|^fred-d(gs|ff)|t10yie/, 'rates'], [/fx-usdcny/, 'china'], [/fx-usdeur/, 'europe'], [/fx-usdgbp/, 'uk'], [/^fx|dtwex/, 'rupee'], [/^jobs/, 'jobs'], [/^mf-/, 'flows'], [/nifty-(auto)/, 'autos'],
  [/nifty-(psu-bank|private-bank|bank|financial)/, 'banks'], [/nifty-(energy|oil)/, 'power'], [/nifty-it$/, 'tech'], [/nifty-media/, 'telecom'], [/nifty-(health|pharma)/, 'health'], [/nifty-metal|wb-(alum|copper|iron|lead|nickel|tin|zinc|platinum|silver)/, 'metals'],
  [/nifty-(infra|realty)/, 'building'], [/nifty-(fmcg|consumer)/, 'consumer'], [/nifty-commod/, 'commodities'], [/^(nse|nifty50)/, 'markets'], [/^pw-|oil|brent|wti|dubai|hhng|lng|ngeu|ngus/, 'shipping'], [/wb-coal/, 'power'], [/wb-gold/, 'gold'], [/wb-(dap|potash|rock|tsp|urea)/, 'farmin'], [/^wb-/, 'crops']];
const MINISTRY = Object.fromEntries(JSON.parse(readFileSync('data/ministries.json', 'utf8')).ministries.map(m => [`/government/ministries/${m.slug}/`, m.read]));
export function subjectOf(path, industry) {
  if (MINISTRY[path]) return MINISTRY[path];
  if (PAGE[path]) return PAGE[path];
  const [, kind, slug] = path.split('/'); if (!slug) return null;
  const pick = (L, s) => (L.find(([re]) => re.test(s)) || [])[1];
  if (kind === 'company' || kind === 'industry') return pick(INDUSTRY, industry || '') || 'companies';
  if (kind === 'country') return (COUNTRY.find(([, re]) => re.test(slug)) || ['world'])[0];
  if (kind === 'state') return 'states';
  if (kind === 's') return pick(SERIES, slug) || 'evidence';
  return null;
}
// the articles for a page, leaving out any the page already links to
export function readingFor(path, { articles, industry, body = '', n = 6 }) {
  const key = subjectOf(path, industry); if (!key) return null;
  const [ids, re] = G[key], by = readingFor.by ||= new Map(articles.map(a => [a.id, a]));
  const used = new Set([...body.matchAll(/href="(\/a\/[^"]+)"/g)].map(m => m[1]));
  const fresh = articles.filter(a => a.id > PICKED_TO && re.test(a.title)).slice(0, 2);
  const list = [...new Set([...fresh, ...ids.map(i => by.get(i)).filter(Boolean)])].filter(a => !used.has(a.url)).slice(0, n);
  return list.length < 3 ? null : { key, list }; // a page that already links to most of them needs no second list
}
export const missingPicks = articles => { const ok = new Set(articles.map(a => a.id)); return Object.entries(G).flatMap(([k, [ids]]) => ids.filter(i => !ok.has(i)).map(i => `${k}:${i}`)); };
