"""Official releases that need parsing: RBI press releases (bank lending and deposit rates, monetary policy projections)
and the labour force survey (MoSPI API). Each part keeps what it already has, so a source being down changes nothing."""
import io, re, json, os, sys, time, html, datetime as dt, urllib.request, urllib.parse
OUT = 'data/public'; os.makedirs(OUT, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 (compatible; kakistocrat-data/1.0; +https://kakistocrat.pages.dev)'}
MONTH = ['January','February','March','April','May','June','July','August','September','October','November','December']
def get(u, body=None, tries=3, timeout=60, binary=False):
    for n in range(tries):
        try: b = urllib.request.urlopen(urllib.request.Request(u, data=body, headers=UA), timeout=timeout).read(); return b if binary else b.decode('utf-8', 'replace')
        except Exception:
            if n == tries - 1: raise
            time.sleep(2 * (n + 1))
def load(n, d):
    p = f'{OUT}/{n}.json'; return json.load(open(p)) if os.path.exists(p) else d
def save(n, o): json.dump(o, open(f'{OUT}/{n}.json', 'w'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)

PR = 'https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx'
def text(h):
    k = h.find('tablebg'); h = h[k:] if k > 0 else h
    h = re.sub(r'<(script|style)[\s\S]*?</\1>', ' ', h)
    h = re.sub(r'<(td|th)[^>]*>', '|', h); h = re.sub(r'</tr>|</p>|</li>|<br ?/?>', '\n', h)
    x = html.unescape(re.sub(r'<[^>]+>', ' ', h)); x = re.sub(r'[ \t\r\xa0]+', ' ', x)
    i = x.find('All Months'); return x[:i] if i > 0 else x
MI = {m: i + 1 for i, m in enumerate(MONTH)}
def parse_rates(x):
    """Weighted average lending and deposit rates and the median one-year MCLR, from the Highlights of the monthly release."""
    x = re.sub(r'\s+', ' ', x); out = {}
    KEYS = [('loans_old', r'(?:WALR|\(WALR\)) on outstanding rupee loans'), ('loans_new', r'WALR\)? on fresh rupee loans'), ('mclr', r'MCLR\)? of SCBs'),
            ('dep_old', r'WADTDR\)? on outstanding rupee term deposits'), ('dep_new', r'WADTDR\)? on fresh rupee term deposits')]
    for k, rx in KEYS:
        m = re.search(rx + r'(.{0,260})', x)
        if not m: continue
        seg = re.split(r'\.\s|Deposit Rates', m.group(1))[0]   # one sentence only
        for v, mo, y in re.findall(r'(\d{1,2}\.\d{1,2}) per cent (?:in|during|for) (January|February|March|April|May|June|July|August|September|October|November|December),? (20\d\d)', seg):
            out.setdefault(k, {})[f'{y}-{MI[mo]:02d}'] = float(v)
    return out

QX = r'Q([1-4])(?::\s?|\s+of\s+)?(20\d\d-\d\d)?'
def parse_policy(x):
    """Quarterly projections of CPI inflation and real GDP growth stated in an MPC resolution. Point projections only; ranges are skipped."""
    x = re.sub(r'\s+', ' ', x); out = {'cpi': {}, 'gdp': {}}; said = {'cpi': [], 'gdp': []}
    for s in re.split(r'(?<=[a-z)\d])\. (?=[A-Z1-9])', x):
        if not re.search(r'project(ed|ion)', s) or not re.search(r'Q[1-4]', s): continue
        if re.search(r'was projected|were projected|turned out|estimated real|earlier projected|had been projected|overshot|undershot', s): continue
        g, i = re.search(r'GDP growth', s), re.search(r'[Ii]nflation', s)
        k = 'gdp' if g and (not i or g.start() < i.start()) else 'cpi' if i else ('gdp' if re.search(r'it is projected', s) and said['gdp'] else None)
        if not k: continue
        got = {}
        m = re.search(QX + r' and (?:for )?' + QX + r' (?:is|are) (?:projected at|revised (?:upwards|downwards) to) (-?\d+\.\d) per cent and (-?\d+\.\d) per cent', s)
        e = re.search(QX + r' and Q([1-4]) at (-?\d+\.\d) per cent each', s)
        if m: y = m.group(2); got[f'{y} Q{m.group(1)}'] = float(m.group(5)); got[f'{m.group(4) or y} Q{m.group(3)}'] = float(m.group(6))
        else:
            year = None
            tok = [(t.start(), 'y', t.group(0)) for t in re.finditer(r'20\d\d-\d\d', s)] + [(t.start(), 'q', t) for t in re.finditer(QX, s)]
            vals = [(t.start(), t.end(), float(t.group(1))) for t in re.finditer(r'(?<![\d.-])(-?\d+\.\d) per cent(?! to)', s) if not re.search(r'(to|-)\s?$', s[max(0, t.start() - 4):t.start()])]
            used = set()
            for t in re.finditer(QX, s):
                yr = t.group(2)
                if not yr:
                    before = re.findall(r'20\d\d-\d\d', s[:t.start()]); yr = before[-1] if before else (re.findall(r'20\d\d-\d\d', s) or [None])[0]
                if not yr: continue
                aft = re.match(r'\s*(?:is |are )?(?:now )?(?:,\s*it is )?(?:projected )?(?:at|to be|to) (-?\d+\.\d) per cent', s[t.end():]); bef = re.search(r'(-?\d+\.\d) per cent (?:in|for) $', s[:t.start()])
                v = aft or bef
                if v: got.setdefault(f'{yr} Q{t.group(1)}', float(v.group(1)))
        if e and got: yr = list(got)[-1][:7]; got.update({f'{yr} Q{e.group(1)}': float(e.group(4)), f'{yr} Q{e.group(3)}': float(e.group(4))})
        if got: out[k].update(got); said[k].append(s.strip()[-420:])
    return out, said

def rbi_releases(since='2016-10'):
    """Reads each month's RBI press releases once and keeps only the parsed figures and the sentences they came from."""
    R = load('bank_rates', {'months': {}, 'releases': {}}); F = load('rbi_projections', {'meetings': {}}); seen = load('rbi_seen', {'months': [], 'docs': []})
    h = get(PR); hid = dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', h))
    t = dt.date.today(); recent = {t.strftime('%Y-%m'), (t.replace(day=1) - dt.timedelta(days=1)).strftime('%Y-%m')}
    for y in range(int(since[:4]), t.year + 1):
        for m in range(1, 13):
            ym = f'{y}-{m:02d}'
            if ym < since or ym > t.strftime('%Y-%m') or (ym in seen['months'] and ym not in recent): continue
            try: L = get(PR, urllib.parse.urlencode({**hid, 'hdnYear': y, 'hdnMonth': m, 'btn': ''}).encode())
            except Exception as e: print('  list', ym, e); continue
            ok = True
            for pid, s in dict(re.findall(r'prid=(\d+)[^>]*>([^<]{0,240})', L)).items():
                s = re.sub(r'\s+', ' ', html.unescape(s)).strip()
                if pid in seen['docs'] or not re.search(r'^Lending and Deposit Rates|Resolution of the Monetary Policy Committee', s) or 'Minutes' in s: continue
                try: x = text(get(f'{PR}?prid={pid}'))
                except Exception as e: print('  doc', pid, e); ok = False; continue
                take(pid, ym, s, x, R, F); seen['docs'].append(pid); time.sleep(.6)
            if ok and ym not in seen['months']: seen['months'].append(ym)
            time.sleep(.3)
    finish(R, F, seen)
def take(pid, ym, title, x, R, F):
    if title.startswith('Lending'):
        got = parse_rates(x)
        if got: R['releases'][pid] = ym
        for k, d in got.items():
            for mo, v in d.items(): R['months'].setdefault(mo, {})[k] = v   # releases are read oldest first, so revisions win
    else:
        p, said = parse_policy(x); d = re.search(r'Date\s*:\s*([A-Z][a-z]{2})\w*\.? (\d{1,2}), (20\d\d)', x)
        if p['cpi'] or p['gdp']:
            date = f'{d.group(3)}-{[a[:3] for a in MONTH].index(d.group(1)) + 1:02d}-{int(d.group(2)):02d}' if d else ym
            F['meetings'][date] = {'id': pid, 'cpi': p['cpi'], 'gdp': p['gdp'], 'said': said}
def finish(R, F, seen):
    R['source'] = 'RBI, Lending and Deposit Rates of Scheduled Commercial Banks (monthly press release)'; F['source'] = 'RBI, resolutions of the Monetary Policy Committee'
    save('bank_rates', R); save('rbi_projections', F); save('rbi_seen', seen)
    print('Bank rates:', len(R['months']), 'months to', max(R['months'], default=''), '| RBI projections:', len(F['meetings']), 'meetings to', max(F['meetings'], default=''))

def plfs():
    def pull(q):
        out, p = [], 1
        while True:
            j = json.loads(get('https://api.mospi.gov.in/api/plfs/getData?' + urllib.parse.urlencode({**q, 'limit': 200, 'page': p, 'Format': 'JSON'}), timeout=90))
            out += j.get('data') or []
            if p >= (j.get('meta_data') or {}).get('totalPages', 1): return out
            p += 1; time.sleep(.2)
    c = load('plfs', {'monthly': {}})
    for code, k in ((1, 'lfpr'), (2, 'wpr'), (3, 'ur')):
        rows = pull({'frequency_code': 3, 'indicator_code': code})
        for r in rows:
            if r['month'] not in MONTH: continue
            key = '|'.join([k, r['AgeGroup'], r['gender'], r['sector']])
            c['monthly'].setdefault(key, {})[f"{r['year']}-{MONTH.index(r['month']) + 1:02d}"] = float(r['value'])
        print('  plfs', k, len(rows))
    # yearly: pay by kind of work, and state rates on usual status (calendar years)
    pay, st = {}, {}
    for code, k in ((6, 'salary'), (7, 'casual'), (8, 'self')):
        for r in pull({'frequency_code': 1, 'indicator_code': code, 'state_code': 99}):
            y = re.search(r'20\d\d$', r['year'])
            if r['state'] == 'All India' and r['year_type'] == 'Calendar Year' and y and r['value'] not in (None, ''): pay.setdefault('|'.join([k, r['gender'], r['sector']]), {})[y.group(0)] = float(r['value'])
    try:
        for code, k in ((1, 'lfpr'), (3, 'ur')):
            for r in pull({'frequency_code': 1, 'indicator_code': code, 'year_type_code': 2, 'age_code': 1, 'sector_code': 3}):
                y = re.search(r'20\d\d$', r['year'])
                if r['state'] == 'All India' or not y or r['year_type'] != 'Calendar Year' or r['sector'] != 'rural + urban' or r.get('AgeGroup') != '15 years and above' or r.get('weekly_status') != 'PS+SS' or r.get('religion') not in (None, 'all') or r.get('socialGroup') not in (None, 'all') or r.get('General_Education') not in (None, 'all'): continue
                st.setdefault(r['state'], {}).setdefault(f"{k}|{r['gender']}", {})[y.group(0)] = float(r['value'])
    except Exception as e: print('  plfs states', e)
    if pay: c['pay'] = pay
    if st: c['states'] = st
    c['source'] = 'MoSPI, Periodic Labour Force Survey, current weekly status (api.mospi.gov.in)'; save('plfs', c)
    s = c['monthly'].get('ur|15 years and above|person|rural + urban') or {}
    print('PLFS', len(c['monthly']), 'series', max((max(v) for v in c['monthly'].values()), default=''), s and list(s.items())[-2:])

def gst():
    """Monthly GST from GSTN's yearly workbooks (fixed addresses): collections and refunds, all India and by state, in ₹ crore, without the compensation cess."""
    import openpyxl
    c = load('gst', {'months': {}, 'states': {}}); t = dt.date.today(); fy = t.year if t.month > 3 else t.year - 1
    for y in range(2020, fy + 1):   # refunds and imports are split out from 2020-21
        done = sum(k in c['months'] for k in [f'{y}-{m:02d}' for m in range(4, 13)] + [f'{y + 1}-{m:02d}' for m in range(1, 4)])
        if done >= 12 and y < fy - 1: continue
        try: wb = openpyxl.load_workbook(io.BytesIO(get(f'https://tutorial.gst.gov.in/offlineutilities/gst_statistics/statewise_GST_collection_{y}-{(y + 1) % 100:02d}.xlsx', binary=True)), data_only=True)
        except Exception as e: print('  gst', y, repr(e)[:120]); continue
        def grid(ws):
            R = [list(r) for r in ws.iter_rows(values_only=True)]
            h = next(i for i, r in enumerate(R) if any(isinstance(x, dt.datetime) for x in r)); cols = {}; mo = None
            for j in range(len(R[h])):
                if isinstance(R[h][j], dt.datetime): mo = R[h][j].strftime('%Y-%m')
                lab = str(R[h + 1][j] or '').strip().upper()
                if mo and lab in ('CGST', 'SGST', 'IGST'): cols.setdefault(mo, []).append(j)
            return R[h + 2:], cols
        def tot(row, js): return round(sum(row[j] for j in js if isinstance(row[j], (int, float))))
        rows, cols = grid(wb.worksheets[0]); part = None
        for r in rows:
            a = str(r[0] or '').strip()
            if a.startswith('A.'): part = 'c'
            elif a.startswith('B.'): part = 'r'
            k = 'dom' if part == 'c' and a == 'Domestic' else 'imp' if part == 'c' and a == 'Imports' else 'rdom' if part == 'r' and a.startswith('Domestic') else 'rexp' if part == 'r' and a.startswith('Export') else None
            if k:
                for mo, js in cols.items():
                    v = tot(r, js)
                    if v: c['months'].setdefault(mo, {})[k] = v
        rows, cols = grid(wb.worksheets[1])
        for r in rows:
            n = str(r[1] or '').strip()
            if not n or not str(r[0] or '').strip().isdigit(): continue
            for mo, js in cols.items():
                v = tot(r, js)
                if v: c['states'].setdefault(n, {})[mo] = v
        print('  gst', y, len(c['months']), 'months'); time.sleep(.4)
    c['source'] = 'Goods and Services Tax Network, state-wise GST collection workbooks (tutorial.gst.gov.in)'; save('gst', c)
    print('GST:', len(c['months']), 'months to', max(c['months'], default=''), len(c['states']), 'states')

def bills():
    import parliament; parliament.parliament()

if __name__ == '__main__':
    for f in (sys.argv[1:] or ['plfs', 'gst', 'rbi_releases', 'bills']):
        try: globals()[f]()
        except Exception as e: print(f, 'failed:', repr(e))
