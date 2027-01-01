"""Every government bill since the June 2024 election: where it stands, and how long each House spent on it.
Dates and status: Parliament's own list (sansad.in). Committees and hours of debate: PRS Legislative Research (CC BY 4.0).
Run by scripts/fetch_public.py. Keeps what it has when a source is down. Writes data/public/parliament.json."""
import json, os, re, html, time, datetime as dt, urllib.request, urllib.parse
OUT = 'data/public/parliament.json'; SINCE = '2024-06-24'  # first sitting of the 18th Lok Sabha
UA = {'User-Agent': 'Mozilla/5.0 (compatible; kakistocrat-data/1.0; +https://kakistocrat.pages.dev)'}
API = 'https://sansad.in/api_rs/legislation/getBills?loksabha=&sessionNo=&billName=&house=&ministryName=&billType=Government&billCategory=&billStatus=&introductionDateFrom=&introductionDateTo=&passedInLsDateFrom=&passedInLsDateTo=&passedInRsDateFrom=&passedInRsDateTo=&page=%d&size=100&locale=en&sortOn=billIntroducedDate&sortBy=desc'
SIT = 'https://sansad.in/api_ls/business/AllLoksabhaAndSessionDates'; PRS = 'https://prsindia.org/'
def get(u, tries=3):
    for n in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code == 404 or n == tries - 1: raise
        except Exception:
            if n == tries - 1: raise
        time.sleep(2 * (n + 1))
def iso(s):
    s = (s or '').strip()
    if re.match(r'\d{4}-\d\d-\d\d', s): return s[:10]
    m = re.match(r'(\d\d)/(\d\d)/(\d{4})', s)
    if m: return f'{m[3]}-{m[2]}-{m[1]}'
    for f in ('%B %d, %Y', '%b %d, %Y'):
        try: return dt.datetime.strptime(s, f).date().isoformat()
        except ValueError: pass
    return None
SMALL = {'of', 'and', 'the', 'for', 'in', 'to', 'by', 'on', 'at', 'from', 'with', 'se'}
FIX = [('Tax(', 'Tax ('), ('Advancementof', 'Advancement of'), ('Co-Operative', 'Co-operative'), (': Vb—G Ram G', ''), ("Bankers'", 'Bankers’')]  # slips in the official list
def title(s):
    """Plain capitals, no leading 'The', no Hindi repeat in brackets."""
    s = re.sub(r'\s*\([^()]*[\u0900-\u097f][^()]*\)', '', s); s = re.sub(r'\s+', ' ', s).strip(' .')
    if s.upper() == s or s.startswith('THE '):
        w = re.split(r'(\s+|(?<=[(\u2014\u201c-]))', s.lower()); s = ''.join(x if x in SMALL and i else x[:1].upper() + x[1:] for i, x in enumerate(w))
    s = re.sub(r'^The ', '', s); s = re.sub(r'\bNo\. ?(\d)', r'No. \1', s); s = re.sub(r',(?=\d)', ', ', s)
    for a, b in FIX: s = s.replace(a, b)
    return s
ORD = {'twenty-ninth': '129th', 'thirtieth': '130th', 'thirty-first': '131st', 'thirty-second': '132nd', 'thirty-third': '133rd', 'thirty-fourth': '134th', 'thirty-fifth': '135th'}
def ordinals(s): return re.sub(r'\(One Hundred and ([A-Za-z-]+) Amendment\)', lambda m: f"({ORD.get(m[1].lower(), m[0])} Amendment)" if m[1].lower() in ORD else m[0], s, flags=re.I)
def key(s): return re.sub(r'[^a-z0-9]', '', re.sub(r',? ?20\d\d.*$', '', re.sub(r'^the ', '', ordinals(s).lower()))).replace('vbgramg', '')
def cells(h): return [[re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', c))).strip() for c in re.findall(r'<t[dh][\s\S]*?</t[dh]>', r)] for r in re.findall(r'<tr[\s\S]*?</tr>', h)]
def mins(s): m = re.match(r'(\d+):(\d\d)', s or ''); return int(m[1]) * 60 + int(m[2]) if m else None

def bills():
    R = []; p = 1
    while p < 9:
        rows = json.loads(get(API % p))['records']; R += rows
        if not rows or iso(rows[-1]['billIntroducedDate']) < SINCE: break
        p += 1
    B = {}
    for r in R:
        d = iso(r['billIntroducedDate'])
        if not d or d < SINCE: continue
        h = 'LS' if r['billIntroducedInHouse'].startswith('Lok') else 'RS'; i = f"{h}-{r['billNumber']}-{d[:4]}"
        file = r['billPassedInBothHousesFile'] or r['billPassedInRSFile'] or r['billPassedInLSFile'] or r['billIntroducedFile']
        n = {'id': i, 'name': ordinals(title(r['billName'])), 'house': h, 'intro': d, 'ls': iso(r['billPassedInLSDate']), 'rs': iso(r['billPassedInRSDate']), 'assent': iso(r['billAssentedDate']),
             'act': (r['actNo'] or '').strip() or None, 'ministry': re.sub(r'\s+', ' ', r['ministryName'] or '').strip().title().replace(' And ', ' and ').replace('Co-Op', 'Co-op'), 'money': r['billCategory'] == 'Money Bill', 'end': r['status'] if r['status'] in ('Withdrawn', 'Negatived', 'Lapsed') else None, 'text': urllib.parse.quote(file, safe=':/?=&%') if file else None}
        o = B.get(i)  # the list repeats a bill once it becomes law
        B[i] = {k: n[k] or o[k] for k in n} if o else n
    return list(B.values())

def parliament():
    B = bills()
    if len(B) < 50: raise RuntimeError(f'only {len(B)} bills')
    ses = []
    for l in json.loads(get(SIT)):
        for s in l['sessions'] if l['loksabha'] >= 18 else []:
            D = sorted(iso(x) for x in s['dates'])
            for p in s['sessionPeriod']:
                a, z = (iso(x) for x in p.split(' to ')); n = [x for x in D if a <= x <= z]
                if n: ses.append({'from': n[0], 'to': n[-1], 'days': len(n)})
    ses.sort(key=lambda s: s['from'])
    old = {b['id']: b for b in (json.load(open(OUT))['bills'] if os.path.exists(OUT) else [])}
    K = {}
    for b in B: K.setdefault(key(b['name']), []).append(b)
    def find(t, *dates):
        return next((b for b in K.get(key(re.sub(r'\[.*?\]', '', t)), []) if {b['intro'], b['ls'], b['rs']} & {iso(d) for d in dates if iso(d)}), None)
    year = dt.date.today().year; miss = []
    for y in range(2024, year + 1):
        for s in ('budget', 'monsoon', 'winter'):
            try: T = cells(get(f'{PRS}sessiontrack/{s}-session-{y}/bill-legislation'))
            except Exception as e: print('  PRS', s, y, repr(e)[:60]); continue
            for c in T:
                if len(c) == 6 and iso(c[2]):
                    b = find(c[0], c[2], c[4], c[5])
                    if not b: miss.append(c[0]); continue
                    one, two = ('ls', 'rs') if b['house'] == 'LS' else ('rs', 'ls')
                    for k, d in ((one, iso(c[4])), (two, iso(c[5]))):
                        if b[k] and b[k] < b['intro']: print('  date corrected from PRS:', b['name'], b[k], '->', d); b[k] = d
                elif len(c) == 9 and (mins(c[2]) is not None or mins(c[5]) is not None):
                    b = find(re.sub(r'(20\d\d.*?) \d$', r'\1', c[0]), c[1], c[4])
                    if not b: miss.append(c[0]); continue
                    b['lsMin'], b['rsMin'] = mins(c[2]), mins(c[5])
                    if re.search(r'20\d\d.* \d$', c[0]): b['together'] = True
            time.sleep(.3)
    for b in B:
        for k in ('ls', 'rs'):
            if b[k] and b[k] < b['intro']: b[k] = None
        for k in ('lsMin', 'rsMin', 'together'):
            if k not in b and k in old.get(b['id'], {}): b[k] = old[b['id']][k]
        if b['assent'] or b['end'] or (b['ls'] and b['rs']): continue
        slug = lambda n: 'billtrack/' + re.sub(r'[^a-z0-9]+', '-', 'the ' + n.lower()).strip('-')
        words = re.sub(r'\((\d+\w\w) Amendment\)', lambda m: f"(one hundred and {next((w for w, n in ORD.items() if n == m[1]), m[1])} amendment)", b['name']); t = None
        for u in dict.fromkeys((slug(words), slug(b['name']))):
            try: t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)[\s\S]*?</\1>', '', get(PRS + u))))); break
            except Exception as e: err = repr(e)[:50]
        if not t:
            print('  no PRS page:', b['name'], err)
            for k in ('committee', 'sent', 'report', 'prs'):
                if k in old.get(b['id'], {}): b[k] = old[b['id']][k]
            continue
        b['prs'] = PRS + u; D = r'([A-Z][a-z]{2} \d{1,2}, 20\d\d)'
        m = re.search(r'In Committee ((?:Standing|Joint Parliamentary|Select) Committee) ' + D, t)
        if m: b['committee'], b['sent'] = m[1], iso(m[2])
        m = re.search(r'Report (?:Standing|Joint Parliamentary|Select) Committee ' + D, t)
        if m: b['report'] = iso(m[1])
        time.sleep(.3)
    if miss: print('  on PRS but not matched:', sorted(set(miss)))
    B.sort(key=lambda b: (b['intro'], b['id']), reverse=True)
    json.dump({'checked': dt.date.today().isoformat(), 'since': SINCE, 'sessions': ses, 'bills': B}, open(OUT, 'w'), ensure_ascii=False, indent=0)
    print('Parliament:', len(B), 'bills;', sum('lsMin' in b for b in B), 'with debate time; last sitting', ses[-1]['to'])
if __name__ == '__main__': parliament()
