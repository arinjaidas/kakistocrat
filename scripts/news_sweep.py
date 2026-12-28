# The missed-story check. Reads the news about every ministry, state, neighbour, court and big business house, joins reports of the same story,
# and lists first the stories that most outlets carry and the decisions record does not have.
# Usage: python3 scripts/news_sweep.py out.json [days]      Headlines are leads only: open a source before writing anything.
import sys, re, json, html, glob, math, time, urllib.parse, datetime as dt, subprocess, concurrent.futures as cf
OUT, DAYS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); NOW = dt.datetime.now(IST)
DO = '(approves OR approved OR notifies OR orders OR suspends OR bans OR signs OR launches OR passes OR hikes OR cuts OR imposes OR clears)'
MIN = ['Agriculture ministry', 'Fertiliser ministry', 'Pharma department NPPA', 'Civil aviation DGCA', 'Coal ministry', 'Commerce ministry DGFT', 'Anti-dumping duty India', 'Telecom department DoT', 'Consumer affairs ministry', 'Food ministry FCI', 'Cooperation ministry', 'Corporate affairs ministry', 'Culture ministry', 'Defence ministry DAC', 'North East DoNER', 'Earth sciences ministry', 'Education ministry UGC', 'MeitY IT ministry', 'Environment ministry clearance', 'External affairs ministry MEA', 'Finance ministry', 'CBDT income tax', 'CBIC customs duty', 'GST Council', 'Fisheries animal husbandry ministry', 'Food processing ministry', 'Health ministry', 'FSSAI', 'Heavy industries ministry', 'Home ministry MHA', 'Housing urban affairs ministry', 'Information broadcasting ministry', 'Jal Shakti ministry', 'Labour ministry EPFO', 'Law ministry', 'MSME ministry', 'Mines ministry', 'Minority affairs ministry', 'New renewable energy ministry', 'Panchayati raj ministry', 'Parliament bill', 'Personnel ministry DoPT', 'Petroleum ministry', 'Ports shipping ministry', 'Power ministry CERC', 'Railway Board Indian Railways', 'Road transport ministry NHAI', 'Rural development ministry', 'Science technology ministry ISRO', 'Skill development ministry', 'Social justice ministry', 'Statistics ministry MoSPI', 'Steel ministry', 'Textiles ministry', 'Tourism ministry', 'Tribal affairs ministry', 'Women child development ministry', 'Youth affairs sports ministry', 'Atomic energy department', 'Union Cabinet CCEA', 'Prime Minister Modi PMO', 'NITI Aayog', 'Election Commission of India', 'Finance Commission']
REG = ['RBI', 'SEBI', 'IRDAI', 'TRAI', 'PFRDA', 'Competition Commission CCI', 'NCLT insolvency', 'CAG audit report', 'Supreme Court', 'High Court', 'National Green Tribunal', 'Lok Sabha passes', 'Rajya Sabha passes']
STATES = ['Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Delhi', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jammu Kashmir', 'Jharkhand', 'Karnataka', 'Kerala', 'Ladakh', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha', 'Puducherry', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal']
WORLD = ['Bangladesh', 'Pakistan', 'China', 'Nepal', 'Sri Lanka', 'Bhutan', 'Myanmar', 'Maldives', 'Afghanistan', 'United States tariff', 'European Union', 'United Kingdom', 'Russia', 'Iran', 'UAE', 'Saudi Arabia', 'Qatar', 'Japan', 'Canada', 'Australia', 'Israel', 'ASEAN', 'WTO', 'BRICS', 'Quad']
BIZ = ['Tata Group', 'Reliance Industries', 'Adani', 'Aditya Birla', 'Bajaj', 'Mahindra', 'JSW', 'Vedanta', 'Larsen Toubro', 'Bharti Airtel', 'Infosys TCS Wipro', 'HDFC Bank ICICI Bank SBI', 'Maruti Hyundai', 'IndiGo Air India', 'ONGC Indian Oil', 'NTPC Coal India', 'Zomato Swiggy Flipkart']
DEAL = ['India acquisition stake crore', 'India plant investment crore', 'India layoffs closure factory', 'India merger approves', 'India IPO files crore', 'India order wins crore', 'India default insolvency crore', 'strike unions India', 'India startup funding', 'India port border trade halted', 'India export ban import curbs', 'India fuel price LPG', 'India electricity tariff']
g = lambda q: 'https://news.google.com/rss/search?q=' + urllib.parse.quote(f'{q} when:{DAYS}d') + '&hl=en-IN&gl=IN&ceid=IN:en'
JOBS = [('ministry', m, g(f'{m} {DO}')) for m in MIN] + [('regulator or court', m, g(f'India {m} {DO}')) for m in REG] + [('state', m, g(f'{m} (cabinet OR government) {DO}')) for m in STATES] + [('world', m, g(f'India {m} (trade OR trains OR border OR visa OR tariff OR agreement OR suspends OR ban OR deal)')) for m in WORLD] + [('business', m, g(f'{m} (deal OR stake OR plant OR crore OR acquires OR order OR shuts)')) for m in BIZ] + [('deals', m, g(m)) for m in DEAL]
FEED = {'The Hindu': 'https://www.thehindu.com/news/national/feeder/default.rss', 'The Hindu business': 'https://www.thehindu.com/business/feeder/default.rss', 'BusinessLine': 'https://www.thehindubusinessline.com/feeder/default.rss', 'Indian Express': 'https://indianexpress.com/section/india/feed/', 'Economic Times': 'https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms', 'ET industry': 'https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms', 'Mint': 'https://www.livemint.com/rss/news', 'Mint companies': 'https://www.livemint.com/rss/companies', 'Business Standard': 'https://www.business-standard.com/rss/home_page_top_stories.rss', 'BS economy': 'https://www.business-standard.com/rss/economy-102.rss', 'Times of India': 'https://timesofindia.indiatimes.com/rssfeedstopstories.cms', 'Hindustan Times': 'https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml', 'LiveLaw': 'https://www.livelaw.in/google_feeds.xml', 'Bar and Bench': 'https://www.barandbench.com/feed', 'Daily Star, Dhaka': 'https://www.thedailystar.net/business/rss.xml', 'Dawn, Karachi': 'https://www.dawn.com/feeds/home', 'Kathmandu Post': 'https://kathmandupost.com/rss', 'BBC India': 'https://feeds.bbci.co.uk/news/world/asia/india/rss.xml', 'Al Jazeera': 'https://www.aljazeera.com/xml/rss/all.xml'}
JOBS += [('front page', k, u) for k, u in FEED.items()]
SKIP = r'horoscope|astrolog|cricket|IPL|box office|movie|trailer|actor|actress|Bollywood|recipe|lottery|admit card|answer key|hall ticket|syllabus|share price target|stocks to (?:buy|watch)|GMP|murder|rape|stabb|killed in|accident|weather today|gold (?:price|rate) today|live updates|quiz|current affairs|UPSC|watch:|photos|recruitment|vacanc|result 20'
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<!\[CDATA\[|\]\]>', '', s or '')))).strip()
def when(s):
    for f in ('%a, %d %b %Y %H:%M:%S %z', '%a, %d %b %Y %H:%M:%S GMT', '%a, %d %b %y %H:%M:%S %z'):
        try: d = dt.datetime.strptime(s.strip(), f); return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).astimezone(IST)
        except ValueError: pass
def fetch(j):
    kind, name, u = j
    for t in range(3):
        r = subprocess.run(['curl', '-sfL', '-m', '30', '--compressed', '-A', UA, u], capture_output=True)
        if not r.returncode and b'<item' in r.stdout: break
        if not r.returncode and b'<channel' in r.stdout: return j, [], None
        time.sleep(2 + 3 * t)
    else: return j, [], f'no answer ({r.returncode})'
    out = []
    for i in re.findall(r'<item[\s\S]*?</item>', r.stdout.decode('utf8', 'ignore')):
        x = lambda t: clean((re.search(rf'<{t}[^>]*>([\s\S]*?)</{t}>', i) or ['', ''])[1])
        d, src, ti = when(x('pubDate')), x('source') or name, x('title'); ti = re.sub(r'\s[-|]\s' + re.escape(src) + '$', '', ti)
        if d and d < NOW - dt.timedelta(days=DAYS, hours=6) or len(ti) < 25 or re.search(SKIP, ti, re.I): continue
        out.append({'title': ti, 'outlet': src, 'date': d.isoformat()[:16] if d else '', 'url': x('link'), 'kind': kind, 'beat': name})
    return j, out, None
with cf.ThreadPoolExecutor(5) as ex: R = list(ex.map(fetch, JOBS))
STOP = set('the a an of in on for to and or as at by from with after over amid is are was be has have will it its his their this that new says said india indian government govt crore rs lakh more than how why what who up down first year years top big latest news against under into not no can may set plan plans'.split())
stem = lambda w: re.sub(r'(ing|ed|es|s)$', '', w) if len(w) > 4 else w
words = lambda t: {stem(w) for w in re.findall(r"[a-z0-9]+", t.lower()) if w not in STOP and len(w) > 2}
seen, items = {}, []
for _, xs, _ in R:
    for x in xs:
        k = re.sub(r'\W+', '', x['title'].lower())[:90]
        if k in seen: seen[k]['beats'].add(x['beat']); continue
        x['w'] = words(x['title']); x['beats'] = {x['beat']}; seen[k] = x; items.append(x)
df = {}
for x in items:
    for w in x['w']: df[w] = df.get(w, 0) + 1
N = len(items) or 1; idf = lambda w: math.log(N / df.get(w, .5) + 1)
def alike(a, b): u = a | b; return sum(map(idf, a & b)) / (sum(map(idf, u)) or 1)
index, groups = {}, []
for x in sorted(items, key=lambda x: x['date']):
    cand = {}
    for w in x['w']:
        if df[w] < N * .04:
            for gi in index.get(w, ()): cand[gi] = cand.get(gi, 0) + 1
    best = max(((max(alike(x['w'], y['w']) for y in groups[gi][:12]), gi) for gi, c in cand.items() if c >= 2), default=(0, None))
    if best[0] >= .3: gi = best[1]; groups[gi].append(x)
    else: gi = len(groups); groups.append([x])
    for w in x['w']: index.setdefault(w, set()).add(gi)
REC = [e for f in glob.glob('data/watch/*.json') for e in json.load(open(f))['entries']]; REC = [(words(e['what'] + ' ' + e['who'] + ' ' + e['body']), e['what']) for e in REC]
res = []
for G in groups:
    o = {x['outlet'] for x in G}; w = set().union(*(x['w'] for x in G)); core = {k for k in w if sum(k in x['w'] for x in G) >= max(1, len(G) * .4)}
    hit = max(((sum(map(idf, core & r)) / (sum(map(idf, core)) or 1), t) for r, t in REC), default=(0, ''))
    res.append({'outlets': len(o), 'reports': len(G), 'title': min(G, key=lambda x: abs(len(x['title']) - 80))['title'], 'from': G[0]['date'], 'to': G[-1]['date'], 'kinds': sorted({x['kind'] for x in G}), 'beats': sorted(set().union(*(x['beats'] for x in G)))[:6], 'maybe_recorded_as': hit[1] if hit[0] >= .5 else '', 'links': [{'outlet': x['outlet'], 'title': x['title'], 'url': x['url']} for x in G[:5]]})
res.sort(key=lambda r: (-r['outlets'], -r['reports']))
bad = {f'{k}: {n}': e for (k, n, _), _, e in R if e}
json.dump({'at': NOW.isoformat(), 'days': DAYS, 'searches': len(JOBS), 'headlines': len(items), 'failed': bad, 'stories': res}, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(f'{len(JOBS)} searches, {len(bad)} failed, {len(items)} headlines, {len(res)} stories')
if bad: print('FAILED', list(bad)[:12])
