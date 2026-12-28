# Collects the day's raw material for the decisions record (data/watch). It only gathers; what goes in is chosen by reading.
# Usage: python3 scripts/watch_fetch.py out.json [days]   Prints a short list per source, and says plainly which source failed.
import os, sys, re, time, html, json, datetime as dt, subprocess, tempfile, urllib.parse, concurrent.futures as cf
OUT, DAYS = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
IST = dt.timezone(dt.timedelta(hours=5, minutes=30)); NOW = dt.datetime.now(IST); FROM = (NOW - dt.timedelta(days=DAYS)).date()
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'
def get(u, t=40):
    r = subprocess.run(['curl', '-sfL', '-m', str(t), '--compressed', '-A', UA, u], capture_output=True)
    if r.returncode: raise RuntimeError(f'curl {r.returncode}')
    return r.stdout.decode('utf8', 'ignore')
txt = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<!\[CDATA\[|\]\]>', '', s)))).strip()
def day(s):
    s = s.strip()
    for n, f in ((10, '%d-%m-%Y'), (11, '%d-%b-%Y'), (10, '%Y-%m-%d'), (10, '%d/%m/%Y')):
        try: return dt.datetime.strptime(s[:n], f).date()
        except ValueError: pass
    m = re.search(r'(\d{1,2})[ -]([A-Za-z]{3})[a-z]*,?[ -](\d{4})', s)
    try: return dt.datetime.strptime(' '.join(m.groups()), '%d %b %Y').date() if m else None
    except ValueError: return None
def rss(u):
    out = []
    for i in re.findall(r'<item>([\s\S]*?)</item>', get(u, 90)):
        g = lambda t: txt((re.search(rf'<{t}[^>]*>([\s\S]*?)</{t}>', i) or ['', ''])[1])
        out.append({'title': g('title'), 'text': g('description')[:600], 'url': g('link'), 'date': day(re.sub(r'^\w{3}, ', '', g('pubDate')))})
    return out
# ---- sources
def pib_cabinet():
    out = []
    for a in re.finditer(r'href=[\'"]([^\'"]*PRID=(\d+)[^\'"]*)[\'"][^>]*>([\s\S]*?)</a>', get('https://www.pib.gov.in/EventDetail.aspx?ID=1234&reg=3&lang=1')): out.append((int(a[2]), txt(a[3])))
    out = sorted(set(x for x in out if len(x[1]) > 20), reverse=True)[:12]
    return [{'title': t, 'url': f'https://www.pib.gov.in/PressReleasePage.aspx?PRID={i}&reg=3&lang=1', 'date': None} for i, t in out]
CEREMONY = r'condole|greet|tribute|Subhashit|birthday|homage|remembers|Sanskrit|convocation|festival|shares an? (?:article|case)|Mann Ki Baat|prayers|wishes|exhibition|workshop|webinar|sports|curtain|jayanti|darshan|PARLIAMENT QUESTION'
_pib, MISSED = {}, []
def pib_days():
    # the press archive, one day at a time, so nothing released late in the evening or during a visit abroad is lost
    if _pib: return _pib
    u = 'https://www.pib.gov.in/allRel.aspx?reg=3&lang=1'; jar = tempfile.mktemp()
    c = lambda *a: subprocess.run(['curl', '-sfL', '-m', '60', '--compressed', '-A', UA, '-b', jar, '-c', jar, *a], capture_output=True).stdout.decode('utf8', 'ignore')
    s = c(u)
    for back in range(DAYS + 1):
        d = NOW.date() - dt.timedelta(days=back); f = {m[1]: html.unescape(m[2]) for m in re.finditer(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', s)}
        f.update({'ctl00$Bar1$ddlregion': '3', 'ctl00$Bar1$ddlLang': '1', 'ctl00$ContentPlaceHolder1$ddlMinistry': '0', 'ctl00$ContentPlaceHolder1$ddlday': str(d.day), 'ctl00$ContentPlaceHolder1$ddlMonth': str(d.month), 'ctl00$ContentPlaceHolder1$ddlYear': str(d.year), '__EVENTTARGET': 'ctl00$ContentPlaceHolder1$ddlday'})
        for t in range(4):
            r = c('-d', urllib.parse.urlencode(f), u); mn, L = '', []
            for m in re.finditer(r'<h3[^>]*>([\s\S]*?)</h3>|href=[\'"][^\'"]*PRID=(\d+)[^\'"]*[\'"][^>]*>([\s\S]*?)</a>', r):
                if m[1] is not None: mn = txt(m[1])
                elif len(txt(m[3])) > 20: L.append({'body': mn, 'title': txt(m[3]), 'url': f'https://www.pib.gov.in/PressReleasePage.aspx?PRID={m[2]}&reg=3&lang=1', 'date': d})
            if L or not back: break
            time.sleep(3 + 4 * t); s = c(u) or s
            f.update({m[1]: html.unescape(m[2]) for m in re.finditer(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', s) if m[1].startswith('__') and m[1] != '__EVENTTARGET'})
        if not L and back: MISSED.append(str(d))
        _pib[d] = L; s = r if 'VIEWSTATE' in r else s
    if MISSED: print('RELEASES NOT READ FOR', MISSED)
    return _pib
def pmo(): return [x for L in pib_days().values() for x in L if "Prime Minister's Office" in x['body'] and not re.search(CEREMONY, x['title'], re.I)]
def ministries(): return [x for L in pib_days().values() for x in L if "Prime Minister's Office" not in x['body'] and not re.search(CEREMONY, x['title'], re.I)]
# filings that are only paperwork
DULL = r'NAV\b|Net Asset Value|Trading Window|Newspaper|Loss of Share|Duplicate Share|Certificate under|Reg(?:ulation)?\.? ?74|Analyst|Institutional Investor|Con\. ?Call|Record Date|ESOP|ESPS|Allotment of (?:Sec|Equity)|sought clarification from .* for the quarter|Annual Impact|Prohibition of Insider|Takeover|Shareholding|IEPF|Postal Ballot|General Meeting|Scrutini|Appointment|Resignation|Cessation|Change in Director|Investor Presentation|Investor Meet|Redemption|Interest Payment|Reg\. ?5[07]|Regulation 5[07]|Superannuation|unaudited financial results|Unaudited Financial results|Movement in Price|Significant (?:increase|movement)|Allotment of Units'
KEEP = r'order|contract|acqui|stake|merger|amalgam|demerger|capacity|plant|commission|commercial production|expansion|capex|capital expenditure|joint venture|agreement|MoU|memorandum|insolven|resolution|default|rating|fund.?rais|QIP|preferential|penalt|litigation|settle|approval|USFDA|launch|closure|shut|strike|fire|buyback|Bagging|Press Release|Outcome of Board'
def nse():
    out = []
    for x in rss('https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml'):
        t = x['text']
        if re.search(DULL, t, re.I) or not re.search(KEEP, t, re.I): continue
        x['date'] = x['date'] or NOW.date(); x['text'] = re.sub(r'^.{0,80}? has informed the Exchanges? (?:regarding |about |that )?', '', t); out.append(x)
    big = {v['n'].lower(): (k, v.get('mcap', 0)) for k, v in json.load(open('data/markets/nse500_meta.json'))['companies'].items()}
    for x in out:
        n = re.sub(r'\s+(limited|ltd\.?|limi|limite)$', '', x['title'].lower()); hit = next((v for k, v in big.items() if k == n or n.startswith(k + ' ') or k.startswith(n)), None)
        x['symbol'], x['mcap'] = hit or (None, 0)
    return sorted(out, key=lambda x: -x['mcap'])
def table(u, base):
    out, seen = [], set(); s = get(u)
    for m in re.finditer(r'<tr[^>]*>([\s\S]*?)</tr>', s):
        c = txt(m[1]); d = day((re.search(r'\d{1,2}[-/ ](?:\d{2}|[A-Za-z]{3,9}),?[-/ ]\d{4}', c) or [''])[0]); a = re.search(r'href=[\'"]([^\'"#]+)[\'"]', m[1])
        if d and len(c) > 30 and c not in seen: seen.add(c); h = a[1] if a else ''; out.append({'title': c[:300], 'url': h if h.startswith('http') else base + '/' + h.lstrip('/') if h else u, 'date': d})
    return out
def prs(path):
    s = get('https://prsindia.org/' + path); out = []
    for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]*(?:Bill|Ordinance|Rules), 20\d\d)</a>([\s\S]{0,400})', s):
        out.append({'title': txt(m[2]), 'text': (re.search(r'class="status[^"]*">([^<]*)', m[3]) or ['', ''])[1], 'url': m[1] if m[1].startswith('http') else 'https://prsindia.org' + m[1], 'date': None})
    return out[:40]
def trai():
    s = get('https://www.trai.gov.in/notifications/press-release')
    return [{'title': txt(m[1]), 'date': day(m[2]), 'url': 'https://www.trai.gov.in' + m[3]} for m in re.finditer(r'views-field-title"><div class="field-content">([\s\S]*?)</div>[\s\S]*?field-content">(\d\d/\d\d/\d{4})</div>[\s\S]*?href="([^"]+)"', s)]
def cag():
    s = get('https://cag.gov.in/en/audit-report')
    return [{'title': txt(m[2])[:400], 'date': day(m[1]), 'url': (re.search(r'href="([^"]+\.pdf)"', m[2]) or ['', 'https://cag.gov.in/en/audit-report'])[1]} for m in re.finditer(r'class="dtn">([^<]+)</span>([\s\S]*?)(?=class="AuditReportlisting"|$)', s)]
SRC = {
    "prime minister's office": pmo, 'cabinet': pib_cabinet, 'ministries': ministries, 'companies': nse,
    'rbi': lambda: rss('https://www.rbi.org.in/pressreleases_rss.xml'), 'sebi': lambda: rss('https://www.sebi.gov.in/sebirss.xml'),
    'trai': trai,
    'foreign trade': lambda: table('https://www.dgft.gov.in/CP/?opt=notification', 'https://www.dgft.gov.in'), 'power regulator': lambda: table('https://cercind.gov.in/recent_orders.html', 'https://cercind.gov.in'),
    'audits': cag, 'insolvency': lambda: table('https://ibbi.gov.in/en/orders/nclt', 'https://ibbi.gov.in'),
    'bills': lambda: prs('billtrack'), 'state bills': lambda: prs('bills/states'),
}
def every(): return [x for L in pib_days().values() for x in L]
ONLY = [x for x in os.environ.get('WATCH_ONLY', '').split(',') if x]
if ONLY: SRC = {k: v for k, v in {**SRC, 'all releases': every}.items() if k in ONLY}
def run(k):
    try: r = SRC[k](); return k, [x for x in r if x['date'] is None or x['date'] >= FROM], len(r), None
    except Exception as e: return k, [], 0, f'{type(e).__name__}: {e}'[:120]
try: pib_days()
except Exception: pass
with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(run, SRC))
json.dump({'at': NOW.isoformat(), 'from': str(FROM), 'sources': {k: v for k, v, _, _ in R}, 'days not read': MISSED, 'failed': {k: e or 'nothing readable on the page' for k, _, n, e in R if e or not n}}, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
for k, v, n, e in R: print(f'{k:16} {len(v):4} of {n:4}', '' if not (e or not n) else f'FAILED {e or "nothing readable"}')
