#!/usr/bin/env python3
"""Fetch market and commodity data into data/markets/*.json.

Sources (all free, no keys):
  NSE archives      index closes, valuations, stock prices, market caps   (Source: NSE)
  FRED (CSV)        US Treasury yields, fed funds, broad dollar index, EIA oil and gas spot prices
  Frankfurter       ECB euro foreign exchange reference rates
  World Bank        Pink Sheet monthly commodity prices (CC BY 4.0)
  CoinGecko         crypto prices (attribution: CoinGecko)

Incremental: index history is cached and only missing trading days are fetched.
Usage: python3 scripts/fetch_markets.py [--years N]
"""
import csv, io, json, os, re, sys, time, zipfile, datetime as dt, urllib.request, urllib.error, urllib.parse

OUT = 'data/markets'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; kakistocrat-data/1.0; +https://kakistocrat.pages.dev)', 'Accept': '*/*'}
TODAY = dt.date.today()
YEARS = int(sys.argv[sys.argv.index('--years') + 1]) if '--years' in sys.argv else 3
os.makedirs(OUT, exist_ok=True)

def get(url, tries=3, timeout=30):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if k == tries - 1: raise
        except Exception:
            if k == tries - 1: raise
        time.sleep(1.5 * (k + 1))

def load(name, default):
    p = f'{OUT}/{name}.json'
    return json.load(open(p)) if os.path.exists(p) else default

def save(name, obj):
    with open(f'{OUT}/{name}.json', 'w') as f: json.dump(obj, f, separators=(',', ':'), ensure_ascii=False)

def num(s):
    s = (s or '').strip()
    if s in ('', '-', '…'): return None
    try: return float(s)
    except ValueError: return None

# ------------------------------------------------------------------ NSE indices
KEEP = ['Nifty 50', 'Nifty Next 50', 'Nifty 100', 'Nifty 500', 'NIFTY Midcap 100', 'NIFTY Smallcap 100', 'Nifty Bank', 'Nifty Financial Services',
        'Nifty IT', 'Nifty Auto', 'Nifty FMCG', 'Nifty Pharma', 'Nifty Metal', 'Nifty Realty', 'Nifty Energy', 'Nifty PSU Bank', 'Nifty Private Bank',
        'Nifty Media', 'Nifty Oil & Gas', 'Nifty Healthcare Index', 'Nifty Consumer Durables', 'Nifty Infrastructure', 'Nifty Commodities',
        'Nifty India Defence', 'Nifty CPSE', 'Nifty PSE', 'India VIX', 'Nifty 10 yr Benchmark G-Sec']
def nse_indices():
    hist = load('nse_indices', {})          # {date: {index: [close, chg%, pe, pb, dy]}}
    start = TODAY - dt.timedelta(days=365 * YEARS + 10)
    d, fetched = TODAY, 0
    while d >= start:
        key = d.isoformat()
        if d.weekday() < 5 and key not in hist:
            raw = get(f'https://archives.nseindia.com/content/indices/ind_close_all_{d:%d%m%Y}.csv')
            if raw:
                rows = {}
                for r in csv.DictReader(io.StringIO(raw.decode('utf-8', 'replace'))):
                    n = (r.get('Index Name') or '').strip()
                    m = next((k for k in KEEP if k.lower() == n.lower()), None)
                    if m: rows[m] = [num(r.get('Closing Index Value')), num(r.get('Change(%)')), num(r.get('P/E')), num(r.get('P/B')), num(r.get('Div Yield'))]
                if rows: hist[key] = rows; fetched += 1
            time.sleep(0.15)
        d -= dt.timedelta(days=1)
    hist = dict(sorted((k, v) for k, v in hist.items() if k >= start.isoformat()))
    save('nse_indices', hist)
    print(f'NSE indices: {len(hist)} days ({fetched} new), latest {max(hist) if hist else None}')
    return hist

# ------------------------------------------------------------------ NSE stocks (Nifty 50 heatmap, breadth, movers)
def nse_stocks(latest_date):
    if not latest_date: return
    d = dt.date.fromisoformat(latest_date)
    n50 = list(csv.DictReader(io.StringIO(get('https://archives.nseindia.com/content/indices/ind_nifty50list.csv').decode())))
    bhav = get(f'https://archives.nseindia.com/products/content/sec_bhavdata_full_{d:%d%m%Y}.csv')
    pr = get(f'https://archives.nseindia.com/archives/equities/bhavcopy/pr/PR{d:%d%m%y}.zip')
    px = {}
    for r in csv.DictReader(io.StringIO(bhav.decode()), skipinitialspace=True):
        if (r.get('SERIES') or '').strip() == 'EQ':
            px[r['SYMBOL'].strip()] = (num(r['PREV_CLOSE']), num(r['CLOSE_PRICE']), num(r['TURNOVER_LACS']))
    mcap = {}
    if pr:
        z = zipfile.ZipFile(io.BytesIO(pr))
        mf = next((n for n in z.namelist() if n.startswith('mcap')), None)
        if mf:
            for r in csv.DictReader(io.StringIO(z.read(mf).decode('utf-8', 'replace'))):
                r = {k.strip(): (v or '').strip() for k, v in r.items() if k}
                if r.get('Series') == 'EQ': mcap[r['Symbol']] = num(r.get('Market Cap(Rs.)'))
    stocks = []
    for s in n50:
        sym = s['Symbol'].strip()
        if sym in px:
            prev, close, tov = px[sym]
            stocks.append({'s': sym, 'n': s['Company Name'].strip().replace(' Ltd.', '').replace(' Limited', ''), 'ind': s['Industry'].strip(),
                           'c': close, 'p': prev, 'chg': round((close / prev - 1) * 100, 2) if prev else None, 'mcap': round((mcap.get(sym) or 0) / 1e7), 'tov': tov})
    adv = sum(1 for v in px.values() if v[0] and v[1] > v[0]); dec = sum(1 for v in px.values() if v[0] and v[1] < v[0])
    save('nse_stocks', {'date': latest_date, 'nifty50': stocks, 'breadth': {'advances': adv, 'declines': dec, 'unchanged': len(px) - adv - dec, 'universe': len(px)}})
    print(f'NSE stocks: {len(stocks)} Nifty 50 names, breadth {adv}/{dec}')

# ------------------------------------------------------------------ Nifty 500 companies: daily closes, turnover and delivery share from NSE bhavcopies,
# kept in monthly files (data/markets/nse500/YYYY-MM.json) so each day's refresh touches one small file. Market cap from the latest PR file.
def nse500(days=10):
    lst = list(csv.DictReader(io.StringIO(get('https://archives.nseindia.com/content/indices/ind_nifty500list.csv').decode())))
    meta = {r['Symbol'].strip(): {'n': r['Company Name'].strip().replace(' Ltd.', '').replace(' Limited', ''), 'ind': r['Industry'].strip(), 'isin': r['ISIN Code'].strip()} for r in lst if r.get('Symbol')}
    syms = set(meta); folder = os.path.join(OUT, 'nse500'); os.makedirs(folder, exist_ok=True)
    idx = json.load(open(os.path.join(OUT, 'nse_indices.json'))) if os.path.exists(os.path.join(OUT, 'nse_indices.json')) else {}
    tdays = sorted(idx)[-days:]
    have = set()
    for f in os.listdir(folder):
        if f.endswith('.json') and f[:4].isdigit(): have |= set(json.load(open(os.path.join(folder, f))))
    months = {}
    for n, d in enumerate(t for t in tdays if t not in have):
        dd = dt.date.fromisoformat(d)
        raw = get(f'https://archives.nseindia.com/products/content/sec_bhavdata_full_{dd:%d%m%Y}.csv', timeout=60)
        if not raw: continue
        rows = {}
        for r in csv.DictReader(io.StringIO(raw.decode()), skipinitialspace=True):
            sym = (r.get('SYMBOL') or '').strip()
            if sym in syms and (r.get('SERIES') or '').strip() in ('EQ', 'BE'):
                c = num(r['CLOSE_PRICE']); t = num(r['TURNOVER_LACS']); dp = num(r.get('DELIV_PER'))
                if c: rows[sym] = [c, round(t / 100, 2) if t else None, dp]   # close ₹, turnover ₹ crore, delivery %
        mk = d[:7]
        if mk not in months:
            p = os.path.join(folder, mk + '.json'); months[mk] = json.load(open(p)) if os.path.exists(p) else {}
        months[mk][d] = rows
        if n % 25 == 24: print(f'  nse500 {n + 1} days')
        time.sleep(0.3)
    for mk, m in months.items():
        with open(os.path.join(folder, mk + '.json'), 'w') as fh: json.dump(dict(sorted(m.items())), fh, separators=(',', ':'))
    # market cap and listing meta from the latest PR zip
    last = max(have | {d for m in months.values() for d in m}) if (have or months) else None
    if last:
        dd = dt.date.fromisoformat(last); pr = get(f'https://archives.nseindia.com/archives/equities/bhavcopy/pr/PR{dd:%d%m%y}.zip')
        if pr:
            z = zipfile.ZipFile(io.BytesIO(pr)); mf = next((n for n in z.namelist() if n.startswith('mcap')), None)
            if mf:
                for r in csv.DictReader(io.StringIO(z.read(mf).decode('utf-8', 'replace'))):
                    r = {k.strip(): (v or '').strip() for k, v in r.items() if k}
                    if r.get('Symbol') in meta and r.get('Series') in ('EQ', 'BE'): meta[r['Symbol']]['mcap'] = round((num(r.get('Market Cap(Rs.)')) or 0) / 1e7)
    save('nse500_meta', {'date': last, 'companies': meta})
    print(f'Nifty 500: {len(meta)} companies, {len(have) + sum(len(m) for m in months.values())} days, latest {last}')

# ------------------------------------------------------------------ FRED (public-domain series only)
FRED = {'DGS3MO': 'US 3-month Treasury', 'DGS2': 'US 2-year Treasury', 'DGS10': 'US 10-year Treasury', 'DGS30': 'US 30-year Treasury',
        'DFF': 'US federal funds rate', 'T10YIE': 'US 10-year breakeven inflation', 'DTWEXBGS': 'Broad US dollar index',
        'DCOILBRENTEU': 'Brent crude spot', 'DCOILWTICO': 'WTI crude spot', 'DHHNGSP': 'Henry Hub natural gas spot', 'DEXINUS': 'Rupees per US dollar (Fed H.10)'}
def fred():
    start = (TODAY - dt.timedelta(days=365 * max(YEARS, 5))).isoformat()
    out = {}
    for sid, label in FRED.items():
        raw = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}')
        pts = []
        for r in csv.reader(io.StringIO(raw.decode())):
            if len(r) == 2 and r[0][:2] in ('19', '20'):
                v = num(r[1])
                if v is not None: pts.append([r[0], v])
        out[sid] = {'label': label, 'pts': pts}
        time.sleep(0.3)
    save('fred', out)
    print('FRED:', {k: (v['pts'][-1] if v['pts'] else None) for k, v in out.items()})

# ------------------------------------------------------------------ FX (ECB reference rates via Frankfurter)
FX = ['INR', 'EUR', 'GBP', 'JPY', 'CNY', 'KRW', 'IDR', 'MYR', 'PHP', 'THB', 'SGD', 'BRL', 'MXN', 'ZAR', 'TRY']
def fx():
    start = (TODAY - dt.timedelta(days=365 * max(YEARS, 5))).isoformat()
    j = json.loads(get(f'https://api.frankfurter.app/{start}..?from=USD&to={",".join(FX)}'))
    pts = sorted(j['rates'].items())
    save('fx', {'base': 'USD', 'source': 'ECB euro foreign exchange reference rates, via Frankfurter', 'dates': [d for d, _ in pts], 'rates': {c: [r.get(c) for _, r in pts] for c in FX}})
    print('FX:', pts[-1][0], pts[-1][1].get('INR'))

# ------------------------------------------------------------------ World Bank Pink Sheet (monthly)
WB_URL = 'https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx'
WB_KEEP = {  # column header → (id, display name, group, unit)
    'Crude oil, Brent': ('brent', 'Brent crude', 'Energy', '$/bbl'), 'Crude oil, Dubai': ('dubai', 'Dubai crude', 'Energy', '$/bbl'),
    'Crude oil, WTI': ('wti', 'WTI crude', 'Energy', '$/bbl'), 'Coal, Australian': ('coal', 'Coal, Australia', 'Energy', '$/t'),
    'Natural gas, US': ('ngus', 'Natural gas, US', 'Energy', '$/mmbtu'), 'Natural gas, Europe': ('ngeu', 'Natural gas, Europe', 'Energy', '$/mmbtu'),
    'Liquefied natural gas, Japan': ('lng', 'LNG, Japan', 'Energy', '$/mmbtu'),
    'Gold': ('gold', 'Gold', 'Precious metals', '$/oz'), 'Silver': ('silver', 'Silver', 'Precious metals', '$/oz'), 'Platinum': ('platinum', 'Platinum', 'Precious metals', '$/oz'),
    'Copper': ('copper', 'Copper', 'Base metals', '$/t'), 'Aluminum': ('aluminium', 'Aluminium', 'Base metals', '$/t'), 'Nickel': ('nickel', 'Nickel', 'Base metals', '$/t'),
    'Zinc': ('zinc', 'Zinc', 'Base metals', '$/t'), 'Lead': ('lead', 'Lead', 'Base metals', '$/t'), 'Tin': ('tin', 'Tin', 'Base metals', '$/t'),
    'Iron ore, cfr spot': ('ironore', 'Iron ore', 'Base metals', '$/dmtu'),
    'Urea': ('urea', 'Urea', 'Fertilisers', '$/t'), 'DAP': ('dap', 'DAP', 'Fertilisers', '$/t'), 'TSP': ('tsp', 'TSP', 'Fertilisers', '$/t'),
    'Potassium chloride': ('potash', 'Potash', 'Fertilisers', '$/t'), 'Phosphate rock': ('rockphos', 'Phosphate rock', 'Fertilisers', '$/t'),
    'Wheat, US HRW': ('wheat', 'Wheat, US HRW', 'Grains', '$/t'), 'Maize': ('maize', 'Maize', 'Grains', '$/t'), 'Rice, Thai 5%': ('rice', 'Rice, Thai 5%', 'Grains', '$/t'),
    'Soybeans': ('soy', 'Soybeans', 'Grains', '$/t'),
    'Palm oil': ('palm', 'Palm oil', 'Edible oils', '$/t'), 'Soybean oil': ('soyoil', 'Soybean oil', 'Edible oils', '$/t'), 'Sunflower oil': ('sunoil', 'Sunflower oil', 'Edible oils', '$/t'),
    'Sugar, world': ('sugar', 'Sugar', 'Softs', '$/kg'), 'Coffee, Arabica': ('coffee', 'Coffee, Arabica', 'Softs', '$/kg'), 'Cocoa': ('cocoa', 'Cocoa', 'Softs', '$/kg'),
    'Tea, Kolkata': ('teakol', 'Tea, Kolkata', 'Softs', '$/kg'), 'Cotton, A Index': ('cotton', 'Cotton', 'Softs', '$/kg'), 'Rubber, RSS3': ('rubber', 'Rubber', 'Softs', '$/kg'),
}
def worldbank():
    import openpyxl
    raw = get(WB_URL, timeout=90)
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    rows = list(wb['Monthly Prices'].iter_rows(values_only=True))
    updated = str(rows[3][0])
    hdr = [str(h).replace('**', '').strip() if h else '' for h in rows[4]]
    data = [r for r in rows[6:] if r and r[0] and str(r[0])[:4].isdigit() and int(str(r[0])[:4]) >= 2010]
    months = [f'{str(r[0])[:4]}-{str(r[0])[5:7]}' for r in data]
    out = {'updated': updated.replace('Updated on ', ''), 'months': [], 'series': {}}
    last_valid = 0
    for col, name in enumerate(hdr):
        key = next((k for k in WB_KEEP if name.rstrip() == k), None)
        if not key: continue
        cid, disp, grp, unit = WB_KEEP[key]
        vals = [r[col] if isinstance(r[col], (int, float)) else None for r in data]
        while vals and vals[-1] is None and len(vals) > 1 and all(v is None for v in vals[-1:]): break
        last_valid = max(last_valid, max((i for i, v in enumerate(vals) if v is not None), default=0))
        out['series'][cid] = {'name': disp, 'group': grp, 'unit': unit, 'v': vals}
    n = last_valid + 1
    out['months'] = months[:n]
    for s in out['series'].values(): s['v'] = [round(x, 4) if x is not None else None for x in s['v'][:n]]
    save('worldbank', out)
    print('World Bank:', out['updated'], out['months'][-1], len(out['series']), 'series')

# ------------------------------------------------------------------ CoinGecko (daily history; live prices are fetched in the browser)
def crypto():
    out = {}
    for cid in ['bitcoin', 'ethereum']:
        j = json.loads(get(f'https://api.coingecko.com/api/v3/coins/{cid}/market_chart?vs_currency=usd&days=365&interval=daily'))
        out[cid] = [[dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).date().isoformat(), round(v, 2)] for t, v in j['prices']]
        time.sleep(2)
    save('crypto', out)
    print('Crypto:', {k: v[-1] for k, v in out.items()})


# ------------------------------------------------------------------ IMF WEO (annual, with projections) and World Bank WDI
PEERS = {'IND': 'India', 'CHN': 'China', 'IDN': 'Indonesia', 'VNM': 'Vietnam', 'BRA': 'Brazil', 'MEX': 'Mexico', 'ZAF': 'South Africa', 'TUR': 'Turkey', 'BGD': 'Bangladesh', 'PHL': 'Philippines', 'USA': 'United States', 'DEU': 'Germany', 'JPN': 'Japan', 'GBR': 'United Kingdom'}
IMF = {'NGDP_RPCH': ('Real GDP growth', '%'), 'PCPIPCH': ('Consumer price inflation, annual average', '%'), 'BCA_NGDPD': ('Current account balance', '% of GDP'),
       'GGXWDG_NGDP': ('General government gross debt', '% of GDP'), 'GGXCNL_NGDP': ('General government net lending (+) / borrowing (−)', '% of GDP'),
       'NGDPDPC': ('GDP per person, current prices', 'US$'), 'NGDPD': ('GDP, current prices', 'US$ billion'), 'PPPGDP': ('GDP at purchasing power parity', 'int$ billion')}
WDI = {'FI.RES.TOTL.MO': ('Reserves in months of imports', 'months'), 'BX.TRF.PWKR.CD.DT': ('Personal remittances received', 'US$'),
       'BX.KLT.DINV.CD.WD': ('Foreign direct investment, net inflows', 'US$'), 'NE.EXP.GNFS.ZS': ('Exports of goods and services', '% of GDP'),
       'NE.IMP.GNFS.ZS': ('Imports of goods and services', '% of GDP'), 'NE.GDI.TOTL.ZS': ('Gross capital formation', '% of GDP'),
       'BN.CAB.XOKA.GD.ZS': ('Current account balance (World Bank)', '% of GDP'), 'DT.DOD.DECT.GN.ZS': ('External debt stocks', '% of GNI'), 'DT.DOD.DSTC.IR.ZS': ('Short-term external debt', '% of total reserves'),
       'DT.TDS.DECT.EX.ZS': ('External debt service', '% of exports and primary income'), 'BX.PEF.TOTL.CD.WD': ('Portfolio equity, net inflows', 'US$'), 'FI.RES.TOTL.CD': ('Total reserves including gold', 'US$'),
       'BX.GSR.NFSV.CD': ('Service exports', 'US$')}
def imf_wdi():
    out = {'imf': {}, 'wdi': {}, 'countries': PEERS}
    for code, (label, unit) in IMF.items():
        j = json.loads(get(f'https://www.imf.org/external/datamapper/api/v1/{code}/{"/".join(PEERS)}'))
        vals = j.get('values', {}).get(code, {})
        out['imf'][code] = {'label': label, 'unit': unit, 'data': {c: {y: v for y, v in vals.get(c, {}).items() if int(y) >= 1990} for c in PEERS}}
        time.sleep(0.4)
    prev = json.load(open(os.path.join(OUT, 'macro_world.json'))) if os.path.exists(os.path.join(OUT, 'macro_world.json')) else {}
    # Keep the WEO labelling stable when DataMapper returns the same vintage.
    latest_year = max(out['imf']['NGDP_RPCH']['data']['IND'])
    previous_year = max(prev.get('imf', {}).get('NGDP_RPCH', {}).get('data', {}).get('IND', {}), default='')
    out['imfVintageYear'] = prev.get('imfVintageYear', 2026) if latest_year == previous_year else int(latest_year) - 5
    for code, (label, unit) in WDI.items():
        try: j = json.loads(get(f'https://api.worldbank.org/v2/country/{";".join(PEERS)}/indicator/{code}?format=json&per_page=2000&date=1990:2030', timeout=120))
        except Exception as e:
            print('  WDI', code, 'failed, keeping cached:', e)
            if code in prev.get('wdi', {}): out['wdi'][code] = prev['wdi'][code]
            continue
        data = {}
        for r in (j[1] if len(j) > 1 and j[1] else []):
            if r['value'] is not None: data.setdefault(r['countryiso3code'], {})[r['date']] = r['value']
        out['wdi'][code] = {'label': label, 'unit': unit, 'data': data}
        time.sleep(0.4)
    save('macro_world', out)
    print('IMF/WDI:', len(out['imf']), len(out['wdi']), 'India growth', {k: v for k, v in out['imf']['NGDP_RPCH']['data']['IND'].items() if k in ('2025', '2026')})


# ------------------------------------------------------------------ RBI Weekly Statistical Supplement: foreign exchange reserves (weekly since the late 1990s)
RBI = 'https://www.rbi.org.in/Scripts/'
MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
def _rbi_date(t):
    m = re.search(r'As on\s+([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})', t) or re.search(r'As on\s+(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})', t)
    if not m: return None
    a, b, y = m.groups()
    mon, day = (a, b) if a[:1].isalpha() else (b, a)
    k = MONTHS.get(mon[:3].lower())
    return f'{int(y):04d}-{k:02d}-{int(day):02d}' if k else None
def _rbi_row(t, label):
    m = re.search('(?:' + label + r')[^|]*\|\s*([-\d.,]+)\s*\|\s*([-\d.,]+)', t)
    if not m: return None
    try: return float(m.group(2).replace(',', ''))
    except ValueError: return None
def rbi_fx(limit=150):
    path = os.path.join(OUT, 'rbi_fx.json')
    cache = json.load(open(path)) if os.path.exists(path) else {'source': 'RBI Weekly Statistical Supplement, Table 2: Foreign Exchange Reserves (US$ million)', 'weeks': {}, 'seen': []}
    seen = set(cache.get('seen', []))
    idx = get(RBI + 'WSSViewDetail.aspx?TYPE=Section&PARAM1=2', timeout=90).decode('utf-8', 'replace')
    ids = re.findall(r'WSSView.aspx\?Id=(\d+)>Foreign Exchange Reserves', idx)
    todo = [i for i in ids if i not in seen][: limit or None]
    for n, i in enumerate(todo):
        try: h = get(RBI + f'WSSView.aspx?Id={i}', timeout=60).decode('utf-8', 'replace')
        except Exception as e: print('  skip', i, e); continue
        k = h.find('Foreign Exchange Reserves'); t = re.sub(r'<(td|th)[^>]*>', '|', h[k:k + 30000]); t = re.sub(r'<[^>]+>', ' ', t).replace('&nbsp;', ' ')
        t = re.sub(r'[ \t\r\n]+', ' ', t)
        d = _rbi_date(t)
        if d:
            row = {'total': _rbi_row(t, r'Total Reserves'), 'fca': _rbi_row(t, r'Foreign Currency Assets'), 'gold': _rbi_row(t, r'\|\s*1\.2\s*Gold|Gold'), 'sdr': _rbi_row(t, r'SDRs'), 'rtp': _rbi_row(t, r'Reserve (?:Tranche )?Position')}
            if row['total']: cache['weeks'][d] = row
        seen.add(i)
        if n % 50 == 49: cache['seen'] = sorted(seen); json.dump(cache, open(path, 'w')); print(f'  rbi_fx {n + 1}/{len(todo)}')
        time.sleep(0.25)
    cache['seen'] = sorted(seen); cache['weeks'] = dict(sorted(cache['weeks'].items()))
    json.dump(cache, open(path, 'w'), separators=(',', ':'))
    w = cache['weeks']; print('RBI FX reserves:', len(w), 'weeks', (min(w), max(w)) if w else '')

# RBI WSS Tables 3 and 7 (fortnightly): bank deposits and credit, and money supply. Outstanding as on the reporting fortnight; growth is year on year.
def _first_num(t, label):
    m = re.search('(?:' + label + ')', t)
    if not m: return None
    for cell in t[m.end():].split('|')[1:6]:
        c = cell.strip().replace(',', '')
        if re.fullmatch(r'-?\d+(\.\d+)?', c): return float(c)
    return None
def _wss_page(i, key):
    h = get(RBI + f'WSSView.aspx?Id={i}', timeout=60).decode('utf-8', 'replace').replace('\r', ' ').replace('\n', ' ')
    k = h.find(key); t = re.sub(r'<(td|th)[^>]*>', '|', h[k:k + 30000]); t = re.sub(r'</tr>', '\n', t); t = re.sub(r'<[^>]+>', ' ', t).replace('&nbsp;', ' ').replace('&lsquo;', "'").replace('&rsquo;', "'")
    return re.sub(r'[ \t]+', ' ', t)
def _fortnight(t):
    iss = re.search(r'Date\s*:\s*([A-Za-z]{3})\w*\.?\s+(\d{1,2}),\s*(\d{4})', t)
    m = re.search(r'Outstanding as on\s+([A-Za-z]{3})\w*\.?\s+(\d{1,2}),\s*(\d{4})', t)
    if m: return f'{int(m.group(3)):04d}-{MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}'
    if not iss: return None
    # money stock table: "| Mar. 31 | Oct. 15 |" with the year on the row above; the second date is the reporting fortnight
    ds = re.findall(r'\|\s*([A-Z][a-z]{2})\.?\s+(\d{1,2})\s*(?=\|)', t[:3000])
    if len(ds) < 2: return None
    mon, day = MONTHS[ds[1][0].lower()], int(ds[1][1]); iy, im = int(iss.group(3)), MONTHS[iss.group(1).lower()]
    return f'{iy - (1 if mon > im else 0):04d}-{mon:02d}-{day:02d}'
def _wss_row(t, label):
    """Cells of the first table row whose label cell starts with `label`, as numbers (None for blank or bracketed ex-merger cells).
    Older issues write minus signs as en dashes and use thousands separators."""
    for line in t.split('\n'):
        cells = line.split('|')
        if len(cells) < 3 or not cells[1].strip().startswith(label): continue
        out = []
        for c in cells[1:]:
            c = c.strip().replace('&ndash;', '-').replace('&minus;', '-').replace('\u2013', '-').replace('\u2212', '-').replace(',', '').replace(' ', '')
            out.append(float(c) if re.fullmatch(r'-?\d+(\.\d+)?', c) else None)
        return out
    return None
def _wss_parse(t, sec):
    """Values from one issue. Table 3: label | outstanding | fortnight | FY so far (prev, curr) | year on year (prev, curr).
    Table 7: label | 31 Mar | outstanding | then amount and % for fortnight, FY so far (prev, curr), year on year (prev, curr).
    A row is used only when it has exactly that many cells; levels are stored in ₹ crore."""
    mult = 100 if re.search(r'Billion', t[:1500]) else 1
    def cell(label, n, want, level=False):
        r = _wss_row(t, label)
        if not r or len(r) < want or (len(r) > want and any(x is not None for x in r[want:])): return None
        v = r[n]; return None if v is None else (round(v * mult, 1) if level else v)
    if sec == 3:
        return {'deposits': cell('2.1 Aggregate Deposits', 1, 7, True), 'deposits_yoy': cell('2.1a Growth', 6, 7), 'credit': cell('7 Bank Credit', 1, 7, True),
                'credit_yoy': cell('7.1a Growth', 6, 7), 'nonfood': cell('7a.2 Non-food credit', 1, 7, True)}
    return {'m3': cell('M3', 2, 13, True), 'm3_yoy': cell('M3', 12, 13), 'cic': cell('1.1 Currency with the Public', 2, 13, True), 'cic_yoy': cell('1.1 Currency with the Public', 12, 13),
            'bccs': cell('2.2 Bank Credit to Commercial Sector', 2, 13, True), 'bccs_yoy': cell('2.2 Bank Credit to Commercial Sector', 12, 13)}
def rbi_money(limit=150, since='2012-12-01', workers=1):
    path = os.path.join(OUT, 'rbi_money.json')
    cache = json.load(open(path)) if os.path.exists(path) else {'fortnights': {}, 'seen': []}
    if cache.get('parser') != 2: cache = {'fortnights': {}, 'seen': []}  # values from the old parser are not trusted
    cache['source'] = 'RBI Weekly Statistical Supplement, Table 3 (Scheduled Commercial Banks, business in India) and Table 7 (Money Stock), fortnightly; levels in ₹ crore, growth in per cent year on year'
    cache['parser'] = 2
    seen = set(cache.get('seen', []))
    for sec, key in [(3, 'Scheduled Commercial Banks - Business in India'), (7, 'Money Stock')]:
        idx = get(RBI + f'WSSViewDetail.aspx?TYPE=Section&PARAM1={sec}', timeout=90).decode('utf-8', 'replace')
        ids = [i for i in re.findall(r'WSSView.aspx\?Id=(\d+)>', idx) if f'{sec}:{i}' not in seen][: limit or None]
        def one(i):
            try: t = _wss_page(i, key)
            except Exception as e: return i, None, str(e)
            return i, _fortnight(t), _wss_parse(t, sec)
        done = 0
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max(1, workers)) as ex:
            for i, d, vals in ex.map(one, ids):
                if isinstance(vals, str): print('  skip', i, vals); continue
                seen.add(f'{sec}:{i}'); done += 1
                if d and d >= since:
                    row = cache['fortnights'].setdefault(d, {}); row.update({k: v for k, v in vals.items() if v is not None})
                if d and d < since: break
                if done % 50 == 0: cache['seen'] = sorted(seen); json.dump(cache, open(path, 'w')); print(f'  rbi_money s{sec} {done}/{len(ids)} {d}')
    cache['seen'] = sorted(seen); cache['fortnights'] = dict(sorted((k, v) for k, v in cache['fortnights'].items() if v))
    json.dump(cache, open(path, 'w'), separators=(',', ':'))
    f = cache['fortnights']; print('RBI money and credit:', len(f), 'fortnights', (min(f), max(f)) if f else '')
def _nth_num(t, label, n):
    m = re.search('(?:' + label + ')', t)
    if not m: return None
    vals = [c.strip().replace(',', '') for c in t[m.end():].split('|')[1:8]]
    vals = [float(c) for c in vals if re.fullmatch(r'-?\d+(\.\d+)?', c)]
    return vals[n] if len(vals) > n else None

# MoSPI eSankhyiki API (no key): Index of Industrial Production, monthly, general index, sectors and use-based groups.
# Growth is year on year; where two base years overlap the newest base is kept.
MOSPI = 'https://api.mospi.gov.in/api/'
def mospi_pages(path, params):
    out, page = [], 1
    while True:
        j = json.loads(get(MOSPI + path + '?' + urllib.parse.urlencode({**params, 'limit': 200, 'page': page}), timeout=90))
        out += j.get('data') or []
        if page >= (j.get('meta_data') or {}).get('totalPages', 1): return out
        page += 1; time.sleep(0.3)
def wpi_mospi():
    """WPI (2011-12=100) from MoSPI's API: the headline, major groups and groups (no items), monthly. Fetches missing years and the current year."""
    path = os.path.join(OUT, 'wpi_hist.json')
    have = json.load(open(path)) if os.path.exists(path) else {'series': {}}
    years = {k[:4] for v in have['series'].values() for k, _ in v}
    now = dt.date.today().year
    mi = {m: i + 1 for i, m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'])}
    ended = any(k >= '2026-04' for v in have['series'].values() for k, _ in v)   # the 2011-12 base ended with April 2026
    todo = [] if ended else [yr for yr in range(now, 2012, -1) if yr == now or str(yr) not in years][:4]   # current year plus up to three missing years a run, newest first
    for yr in todo:
        try: rows = mospi_pages('wpi/getWpiRecords', {'year': yr, 'Format': 'JSON'})
        except Exception as e: print('  WPI', yr, e); continue
        for r in rows:
            if r.get('subgroup') or r.get('month') not in mi: continue
            k = (r.get('majorgroup') or '') + '|' + (r.get('group') or '')
            v = num(str(r.get('index_value')))
            if v is None: continue
            d = f"{yr}-{mi[r['month']]:02d}"
            ser = dict(have['series'].get(k, [])); ser[d] = v; have['series'][k] = sorted(ser.items())
        print('  WPI', yr, len(rows), 'rows')
        have['source'] = 'MoSPI WPI (base 2011-12=100) via api.mospi.gov.in'; json.dump(have, open(path, 'w'), separators=(',', ':'))
    have['source'] = 'MoSPI WPI (base 2011-12=100) via api.mospi.gov.in'
    json.dump(have, open(path, 'w'), separators=(',', ':'))
    print('WPI history:', len(have['series']), 'series')
    # the 2022-23 base (from June 2026; indices from April 2023): same API with base_year, different field names
    p2 = os.path.join(OUT, 'wpi22_hist.json')
    h2 = json.load(open(p2)) if os.path.exists(p2) else {'series': {}}
    yrs2 = {k[:4] for v in h2['series'].values() for k, _ in v}
    last2 = max((v[-1][0] for v in h2['series'].values() if v), default='')
    due = (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime('%Y-%m')   # last month: WPI for it is released mid-month
    for yr in [y for y in range(now, 2022, -1) if (y == now and last2 < due) or str(y) not in yrs2][:4]:  # the API serves a whole year at a time (slow): only when a month is due
        try: rows = mospi_pages('wpi/getWpiRecords', {'year': yr, 'base_year': '2022-23', 'Format': 'JSON'})
        except Exception as e: print('  WPI 2022-23', yr, e); continue
        for r in rows:
            if r.get('sub_group') or r.get('item') or r.get('month') not in mi: continue
            v = num(str(r.get('index_value')))
            if v is None: continue
            k = (r.get('major_group') or '') + '|' + (r.get('group') or '')
            ser = dict(h2['series'].get(k, [])); ser[f"{yr}-{mi[r['month']]:02d}"] = v; h2['series'][k] = sorted(ser.items())
        print('  WPI 2022-23', yr, len(rows), 'rows')
    h2['source'] = 'MoSPI WPI (base 2022-23=100) via api.mospi.gov.in'
    json.dump(h2, open(p2, 'w'), separators=(',', ':'))
    print('WPI 2022-23:', len(h2['series']), 'series', max((v[-1][0] for v in h2['series'].values() if v), default=''))

def upi():
    """UPI monthly volume and value from NPCI's statistics API, through the site's Mumbai relay (NPCI refuses non-Indian IPs)."""
    path = os.path.join(OUT, 'upi.json'); have = json.load(open(path)) if os.path.exists(path) else {'months': {}}
    now = dt.date.today(); fy = now.year if now.month >= 4 else now.year - 1
    years = [f'{y}-{str(y + 1)[2:]}' for y in range(2016, fy + 1)]
    if have['months']: years = years[-2:]
    MI = {m: i + 1 for i, m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'])}
    for y in years:
        try: j = json.loads(get(f'https://kakistocrat.pages.dev/api/in/npci-upi-month?y={y}', timeout=90))
        except Exception as e: print('  UPI', y, e); continue
        for r in (j.get('data') or {}).get('results') or []:
            mo, _, yr = (r.get('month') or '').partition('-')
            if mo not in MI or not yr.isdigit(): continue
            v, c = num(str(r.get('volume_in_mn', '')).replace(',', '')), num(str(r.get('value_in_cr', '')).replace(',', ''))
            if v is None: continue
            have['months'][f'{yr}-{MI[mo]:02d}'] = {'volume_mn': v, 'value_cr': c, 'banks': num(str(r.get('no_of_banks_live_on_upi', '')))}
        time.sleep(0.5)
    have['months'] = dict(sorted(have['months'].items())); have['source'] = 'NPCI UPI product statistics (monthly)'
    json.dump(have, open(path, 'w'), separators=(',', ':'))
    print('UPI:', len(have['months']), 'months, last', list(have['months'])[-1:] )

def fpi():
    """Daily net FPI investment from NSDL's FPI Monitor (provisional exchange data for the latest day); accumulates a daily history."""
    path = os.path.join(OUT, 'fpi.json'); have = json.load(open(path)) if os.path.exists(path) else {'days': {}}
    html = get('https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx', timeout=60).decode('utf8', 'replace')
    cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c)).strip() for c in re.findall(r'<td[^>]*>([\s\S]*?)</td>', html)]
    nm = lambda x: num(x.replace(',', '').replace('(', '-').replace(')', '')) if x else None
    m = re.search(r'Daily Trends in FPI Investments on (\d{2}-\w{3}-\d{4})', html)
    if not m: print('FPI: no date found'); return
    day = dt.datetime.strptime(m.group(1), '%d-%b-%Y').date().isoformat()
    out, cur = {}, None
    for i, c in enumerate(cells):
        if c in ('Equity', 'Debt-General Limit', 'Debt-VRR', 'Debt-FAR', 'Hybrid', 'Mutual Funds', 'AIFs'): cur = c
        if c == 'Sub-total' and cur and i + 4 < len(cells):
            out[cur] = {'net_cr': nm(cells[i + 3]), 'net_usd_mn': nm(cells[i + 4])}
    if out: have['days'][day] = out
    have['days'] = dict(sorted(have['days'].items())); have['source'] = 'NSDL FPI Monitor, daily trends (provisional, stock-exchange data)'
    # monthly net investment by calendar year (ASP.NET page: one form post per year); backfill once, then the current and previous year
    u = 'https://www.fpi.nsdl.co.in/web/Reports/Yearwise.aspx?RptType=6'
    MI = {m: i + 1 for i, m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'])}
    have.setdefault('months', {})
    yrs = list(range(2002, dt.date.today().year + 1)); yrs = yrs[-2:] if len(have['months']) > 100 else yrs
    first = get(u, timeout=60).decode('utf8', 'replace')
    hidden = dict(re.findall(r'<input[^>]*type="hidden"[^>]*name="([^"]+)"[^>]*value="([^"]*)"', first))
    for y in yrs:
        try:
            body = urllib.parse.urlencode({**hidden, '__EVENTTARGET': 'ddl', '__EVENTARGUMENT': '', 'ddl': str(y), 'hdnCurr': 'INR'}).encode()
            req = urllib.request.Request(u, data=body, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36', 'Content-Type': 'application/x-www-form-urlencoded'})
            h = urllib.request.urlopen(req, timeout=60).read().decode('utf8', 'replace')
        except Exception as e: print('  FPI', y, e); continue
        cells = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c)).strip() for c in re.findall(r'<td[^>]*>([\s\S]*?)</td>', h)]
        for i, c in enumerate(cells):
            if c not in MI: continue
            row = []
            for x in cells[i + 1:]:
                if x in MI or not re.fullmatch(r'[-()\d.,]+', x or '-'): break
                row.append(nm(x))
            if len(row) < 2 or row[0] is None or row[-1] is None: continue
            rec = {'equity': row[0], 'total': row[-1], 'cols': len(row)}
            if len(row) == 12: rec.update({'debt': sum(x or 0 for x in row[1:4]), 'hybrid': row[4], 'mf': sum(x or 0 for x in row[5:10]), 'aif': row[10]})
            have['months'][f'{y}-{MI[c]:02d}'] = rec
        time.sleep(0.4)
    have['months'] = dict(sorted(have['months'].items()))
    json.dump(have, open(path, 'w'), separators=(',', ':'))
    print('FPI:', day, {k: v['net_cr'] for k, v in out.items()})

def amfi():
    """AMFI monthly report: net inflows and assets under management by fund type, from April 2019 (one .xls a month)."""
    try: import xlrd
    except ImportError: print('AMFI: xlrd missing, skipped'); return
    path = os.path.join(OUT, 'amfi.json'); have = json.load(open(path)) if os.path.exists(path) else {'months': {}}
    mon = ['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec']
    t, end = dt.date(2019, 4, 1), dt.date.today()
    todo = []
    while t < end.replace(day=1):
        k = f'{t.year}-{t.month:02d}'
        if k not in have['months'] or k >= (end - dt.timedelta(days=70)).strftime('%Y-%m'): todo.append((k, t))
        t = (t.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    LAB = {'debt': r'^Sub Total\s*-\s*I(\s|\(|$)', 'equity': r'^Sub Total\s*-\s*II(\s|\(|$)', 'hybrid': r'^Sub Total\s*-\s*III(\s|\(|$)', 'index_equity': r'^Equity Funds?$', 'etf_equity': r'^(Equity ETF|Other ETFs?)$', 'etf_gold': r'^Gold ETF$', 'total': r'^Grand Total$'}
    for k, t in todo[-90:]:
        try: b = get(f'https://portal.amfiindia.com/spages/am{mon[t.month - 1]}{t.year}repo.xls', timeout=90)
        except Exception as e: print('  AMFI', k, e); continue
        try:
            if b.startswith(b'\xd0\xcf'): sh = xlrd.open_workbook(file_contents=b).sheet_by_index(0); rows = [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]
            elif b.startswith(b'PK'): import openpyxl; ws = openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True).worksheets[0]; rows = [list(r) for r in ws.iter_rows(values_only=True)]
            else: continue
        except Exception as e: print('  AMFI', k, e); continue
        net = aum = None
        for row in rows[:8]:
            for c, h in enumerate(row):
                h = str(h or '')
                if 'Net Inflow' in h and net is None: net = c
                if 'Net Assets Under' in h and aum is None: aum = c
        if net is None: continue
        rec = {}
        for row in rows:
            lab = str(row[1] if len(row) > 1 and row[1] is not None else '').strip()
            for key, rx in LAB.items():
                if key not in rec and re.match(rx, lab, re.I):
                    try: rec[key] = round(float(row[net]), 2); rec[key + '_aum'] = round(float(row[aum]), 2) if aum is not None else None
                    except (TypeError, ValueError, IndexError): pass
        if 'total' in rec: have['months'][k] = rec
        time.sleep(0.3)
    have['months'] = dict(sorted(have['months'].items())); have['source'] = 'AMFI monthly report (net inflows and AUM, ₹ crore)'
    json.dump(have, open(path, 'w'), separators=(',', ':'))
    print('AMFI:', len(have['months']), 'months, last', list(have['months'])[-1:])

def cpi_mospi():
    """All-India CPI (2012=100) from MoSPI's API: every sector (rural/urban/combined), group and subgroup, Jan 2011 to Dec 2025.
    The 2024-base series that started in 2026 is not in the API yet; its releases are in data/tape.json."""
    path = os.path.join(OUT, 'cpi_hist.json')
    have = json.load(open(path)) if os.path.exists(path) else {}
    if have.get('last', '') >= '2025-12': print('CPI history: complete to', have['last']); return
    rows = []
    for yr in range(2011, 2026):
        try: rows += mospi_pages('cpi/getCPIIndex', {'base_year': 2012, 'year': yr, 'state_code': 99, 'Format': 'JSON'})
        except Exception as e: print('  CPI', yr, e)
    mi = {m: i + 1 for i, m in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'])}
    ser = {}
    for r in rows:
        if r.get('state') != 'All India' or r.get('month') not in mi: continue
        k = f"{r.get('sector')}|{r.get('group')}|{r.get('subgroup')}"
        d = f"{r['year']}-{mi[r['month']]:02d}"
        ser.setdefault(k, {})[d] = [num(str(r.get('index'))), num(str(r.get('inflation')))]
    out = {'source': 'MoSPI CPI (base 2012=100) via api.mospi.gov.in, All India', 'series': {k: sorted([[d, *v] for d, v in s_.items()]) for k, s_ in ser.items()}}
    out['last'] = max((v[-1][0] for v in out['series'].values()), default='')
    json.dump(out, open(path, 'w'), separators=(',', ':'))
    print('CPI history:', len(rows), 'rows,', len(out['series']), 'series, to', out['last'])

def iip():
    MON = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])}
    series = {}
    for typ in ['General', 'Sectoral', 'Use-based category']:
        for r in mospi_pages('iip/getIIPMonthly', {'type': typ}):
            if r.get('sub_category') or r.get('month') not in MON: continue
            name = {'Mining & Quarrying': 'Mining', 'Electricity & Gas Supply': 'Electricity'}.get(r['category'], r['category']).replace('Infrastructure/ Construction', 'Infrastructure/construction')
            if name in ('Basic Goods', 'Water Supply, Sewerage & Waste Management'): continue
            d = f"{int(r['year']):04d}-{MON[r['month']]:02d}-01"; by = r['base_year']
            s = series.setdefault(name, {'type': typ, 'pts': {}})
            old = s['pts'].get(d)
            if old and old['base'] >= by: continue
            try: s['pts'][d] = {'base': by, 'index': float(r['index']) if r.get('index') not in (None, '') else None, 'growth': float(r['growth_rate']) if r.get('growth_rate') not in (None, '', 'NA') else None}
            except ValueError: pass
    for s in series.values(): s['pts'] = dict(sorted(s['pts'].items()))
    if series: save('iip', {'source': 'MoSPI, Index of Industrial Production (eSankhyiki API); growth is year on year', 'series': series})
    print('IIP:', {k: list(v['pts'].items())[-1] for k, v in series.items() if k == 'General'}, len(series), 'series')

# data.gov.in (needs DATA_GOV_IN_KEY, a GitHub secret the site owner creates; skipped without it).
# Daily mandi prices: all-India average modal price, ₹ per quintal, for the vegetables that drive food inflation.
# data.gov.in only answers Indian IPs, so GitHub can't call it. A Cloudflare function (functions/api/ogd)
# refreshes each dataset whenever a page view is served from an Indian data centre and keeps it in KV;
# here we read that store and save compact files.
OGD = 'https://kakistocrat.pages.dev/api/ogd/'
def _ogd_rows(name):
    meta = json.loads(get(OGD + name, timeout=60))
    if not meta.get('fetched'): return meta, None
    rows = []
    for i in range(meta.get('pages') or 0):
        rows += json.loads(get(f'{OGD}{name}?page={i}', timeout=90)).get('records') or []
    return meta, rows
def _f(x):
    try: return float(str(x).replace(',', ''))
    except (TypeError, ValueError): return None
def _k(r, *names):
    low = {k.lower().strip('_ '): v for k, v in r.items()}
    for n in names:
        if n.lower() in low: return low[n.lower()]
def ogd():
    os.makedirs('data/ogd', exist_ok=True)
    for _ in range(16):   # each call refreshes the stalest dataset (the function runs in Mumbai, so data.gov.in answers)
        try:
            r = json.loads(get(OGD + 'refresh', timeout=120))
            print('  ogd refresh', r.get('did') or r)
            if not r.get('due'): break
        except Exception as e: print('  ogd refresh error', e); break
    got = {}
    for name in ['mandi', 'aqi', 'petcons', 'pettrade', 'crudeprod', 'refprod', 'msme']:
        try: meta, rows = _ogd_rows(name)
        except Exception as e: print('  ogd', name, 'error', e); continue
        if rows is None: print('  ogd', name, 'not fetched yet'); continue
        src = {'source': f"data.gov.in resource {meta['rid']} ({meta.get('note','')})", 'fetched': meta['fetched']}
        if name == 'mandi':   # all-India mean of modal prices per commodity per day; per-state for the CPI-sensitive ones
            path = os.path.join(OUT, 'mandi.json')
            cache = json.load(open(path)) if os.path.exists(path) else {'days': {}}
            cache['source'] = 'Agmarknet via data.gov.in; all-India mean of market modal prices, ₹/quintal'
            by, st = {}, {}
            for r in rows:
                try: d = dt.datetime.strptime(r['arrival_date'], '%d/%m/%Y').date().isoformat(); p = float(r['modal_price'])
                except (KeyError, ValueError): continue
                c = r.get('commodity', '').strip().lower()
                by.setdefault((d, c), []).append(p)
                if c in ('onion', 'tomato', 'potato'): st.setdefault((d, c, r.get('state', '')), []).append(p)
            for (d, c), v in by.items():
                if len(v) >= 5: cache['days'].setdefault(d, {})[c] = {'price': round(sum(v) / len(v)), 'markets': len(v)}
            cache['days'] = dict(sorted(cache['days'].items())[-400:])
            cache['states'] = {}
            for (d, c, s_), v in st.items(): cache['states'].setdefault(c, {}).setdefault(d, {})[s_] = round(sum(v) / len(v))
            for c in cache['states']: cache['states'][c] = dict(sorted(cache['states'][c].items())[-1:])
            json.dump(cache, open(path, 'w'), separators=(',', ':'), sort_keys=True); got[name] = len(rows); continue
        if name == 'aqi':     # one row per city: mean PM2.5 and PM10 across stations
            cities = {}
            for r in rows:
                pol = r.get('pollutant_id'); v = _f(r.get('avg_value'))
                if pol not in ('PM2.5', 'PM10') or v is None: continue
                c = cities.setdefault((r.get('state'), r.get('city')), {'state': r.get('state'), 'city': r.get('city'), 'lat': _f(r.get('latitude')), 'lon': _f(r.get('longitude')), 'PM2.5': [], 'PM10': [], 'at': r.get('last_update')})
                c[pol].append(v)
            out = [{**{k: v for k, v in c.items() if k not in ('PM2.5', 'PM10')}, 'pm25': round(sum(c['PM2.5']) / len(c['PM2.5'])) if c['PM2.5'] else None, 'pm10': round(sum(c['PM10']) / len(c['PM10'])) if c['PM10'] else None, 'stations': max(len(c['PM2.5']), len(c['PM10']))} for c in cities.values()]
            json.dump({**src, 'cities': sorted(out, key=lambda x: -(x['pm25'] or 0))}, open('data/ogd/aqi.json', 'w'), separators=(',', ':')); got[name] = len(out); continue
        if name == 'mgnrega':
            keep = ['fin_year', 'month', 'state_name', 'district_name', 'Total_Households_Worked', 'Total_Individuals_Worked', 'Persondays_of_Central_Liability_so_far', 'Women_Persondays', 'Average_Wage_rate_per_day_per_person', 'Average_days_of_employment_provided_per_Household', 'Total_Exp', 'Total_No_of_Active_Workers', 'percentage_payments_gererated_within_15_days']
            rows = [{k: r.get(k) for k in keep} for r in rows]
            MI = {m: i for i, m in enumerate(['Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'March'])}
            latest = max(rows, key=lambda r: MI.get(r['month'], -1))['month'] if rows else None
            st = {}
            for r in rows:
                k = (r['state_name'], r['month']); a = st.setdefault(k, {'state': r['state_name'], 'month': r['month'], 'hh': 0, 'pd': 0, 'exp': 0})
                a['hh'] += _f(r.get('Total_Households_Worked')) or 0; a['pd'] += _f(r.get('Persondays_of_Central_Liability_so_far')) or 0; a['exp'] += _f(r.get('Total_Exp')) or 0
            json.dump({**src, 'fin_year': rows[0]['fin_year'] if rows else None, 'latest_month': latest, 'districts': [r for r in rows if r['month'] == latest], 'states': list(st.values())}, open('data/ogd/mgnrega.json', 'w'), separators=(',', ':'))
            got[name] = len(rows); continue
        if name == 'fci':     # latest date: stock by commodity, tonnes
            last = max((r.get('Date') or '') for r in rows)
            agg = {}
            for r in rows:
                if r.get('Date') == last: agg[r.get('Commodity_name')] = agg.get(r.get('Commodity_name'), 0) + (_f(r.get('Stock')) or 0)
            path = 'data/ogd/fci.json'; cache = json.load(open(path)) if os.path.exists(path) else {'days': {}}
            cache.update(src); cache['days'][last] = {k: round(v) for k, v in agg.items()}
            json.dump(cache, open(path, 'w'), separators=(',', ':'), sort_keys=True); got[name] = len(agg); continue
        json.dump({**src, 'fields': list(rows[0].keys()) if rows else [], 'rows': rows}, open(f'data/ogd/{name}.json', 'w'), separators=(',', ':'))
        got[name] = len(rows)
    print('data.gov.in via Cloudflare relay:', got)

# India monthly activity from FRED (OECD Main Economic Indicators, seasonally adjusted, US$)
FRED_LONG = {'DEXINUS': 'inr_long'}  # long daily history for episode comparisons
FRED_IN = {'XTEXVA01INM667S': ('India merchandise exports, monthly (seasonally adjusted)', 'US$'), 'XTIMVA01INM667S': ('India merchandise imports, monthly (seasonally adjusted)', 'US$')}
def india_monthly():
    out = {}
    for sid, (label, unit) in FRED_IN.items():
        raw = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2010-01-01')
        pts = [[r[0], num(r[1])] for r in csv.reader(io.StringIO(raw.decode())) if len(r) == 2 and r[0][:2] in ('19', '20') and num(r[1]) is not None]
        if pts: out[sid] = {'label': label, 'unit': unit, 'pts': pts}
        time.sleep(0.3)
    if out: save('india_monthly', out)
    for sid, name in FRED_LONG.items():
        raw = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2005-01-01')
        pts = [[r[0], num(r[1])] for r in csv.reader(io.StringIO(raw.decode())) if len(r) == 2 and r[0][:2] in ('19', '20') and num(r[1]) is not None]
        if pts: save(name, {'source': f'FRED {sid}', 'pts': pts})
    print('India monthly (FRED):', {k: v['pts'][-1] for k, v in out.items()})

# RBI WSS Table 4 (Ratios and Rates): money-market and bond rates, the RBI/FBIL rupee reference rate and forward premia; we keep the latest week on each page
RATE_ROWS = {'call': r'Call Money Rate[^|]*', 'tb91': r'91[- ]Day Treasury Bill[^|]*', 'tb364': r'364[- ]Day Treasury Bill[^|]*', 'gsec10': r'10[- ]Year (?:G-Sec|Government Securities)[^|]*',
             'inr': r'INR[- ]US\$ Spot Rate[^|]*|Rupee[- ]US Dollar[^|]*|Reference Rate[^|]*US\$[^|]*', 'fwd1m': r'Forward Premia of US\$ 1-month', 'fwd3m': r'\|\s*3-month', 'fwd6m': r'\|\s*6-month', 'crr': r'Cash Reserve Ratio', 'repo': r'Policy Repo Rate|Repo Rate'}
def _last_num(t, label):
    m = re.search('(?:' + label + ')', t)
    if not m: return None
    vals = []
    for cell in t[m.end():].split('|')[1:40]:
        c = cell.strip().replace('&ndash;', '-').replace('&minus;', '-').replace('\u2013', '-').replace('\u2212', '-')
        if c in ('-', '--', '..', 'NA', 'n.a.'): vals.append(None); continue  # a dash marks a week with no figure: keep its column
        if re.search(r'[A-Za-z]', c): break
        if c: vals.append(c)
    if not vals or vals[-1] is None: return None
    try: return float(vals[-1].split('/')[0].replace(',', ''))
    except ValueError: return None
def fbil(days=None):
    """FBIL G-Sec par yields (the official benchmark curve), one Excel file per business day; public files appear with a lag of about a week.
    Direct from fbil.org.in, else through this site's Mumbai relay. Stores semi-annual YTM by tenor."""
    import io, datetime as dt, openpyxl
    path = os.path.join(OUT, 'fbil.json')
    cache = json.load(open(path)) if os.path.exists(path) else {'source': 'FBIL G-Sec Base/Par Yield (semi-annual YTM, % a year), Financial Benchmarks India', 'days': {}}
    today = dt.date.today(); start = today - dt.timedelta(days=days or (30 if cache['days'] else 730))
    def fetch(direct, relay, binary=False):
        for u in (direct, relay):
            try:
                b = get(u, timeout=60)
                if binary and not b.startswith(b'PK'): continue
                return b
            except Exception as e: last = e
        return None
    have = set(cache['days']); n = 0; a = start
    while a < today:
        b = min(a + dt.timedelta(days=90), today)
        lst = fetch(f'https://www.fbil.org.in/wasdm/gsec/fetchfiltered?fromDate={a}&toDate={b}&authenticated=false', f'https://kakistocrat.pages.dev/api/in/fbil-list?y={a},{b}')
        a = b + dt.timedelta(days=1)
        if not lst: print('  FBIL list unavailable'); continue
        for d in sorted({x['processRunDate'] for x in json.loads(lst)} - have):
            x = fetch(f'https://www.fbil.org.in/wasdm/gsec/downloadPublished?date={d}', f'https://kakistocrat.pages.dev/api/in/fbil-day?y={d}', binary=True)
            if not x: continue
            try: ws = openpyxl.load_workbook(io.BytesIO(x), read_only=True, data_only=True)['Par Yield']
            except Exception as e: print('  FBIL', d, e); continue
            row = {}
            for r in ws.iter_rows(values_only=True):
                r = [c for c in r if c is not None]
                if len(r) >= 2 and isinstance(r[0], (int, float)) and isinstance(r[1], (int, float)) and r[0] in (0.25, 0.5, 1, 2, 3, 5, 7, 10, 14, 20, 30, 40): row[str(r[0])] = r[1]
            if row.get('10'): cache['days'][d] = row; have.add(d); n += 1
            if n % 40 == 0: json.dump(cache, open(path, 'w'))
            time.sleep(0.3)
    cache['days'] = dict(sorted(cache['days'].items()))
    json.dump(cache, open(path, 'w'), separators=(',', ':'))
    ds = list(cache['days']); print('FBIL par yields:', len(ds), 'days', ds[0] if ds else '', '-', ds[-1] if ds else '', f'(+{n})')
# MPC votes: every set of minutes since the first meeting (October 2016), from the RBI press-release archive.
MON = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], 1)}
def _rbi_text(h):
    h = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', h); h = re.sub(r'(?i)</(tr|p|div|h\d|li)>|<br\s*/?>', '\n', h); h = re.sub(r'(?i)<t[dh][^>]*>', ' | ', h)
    h = re.sub(r'<[^>]+>', ' ', h).replace('&nbsp;', ' ').replace('&amp;', '&').replace('&#39;', "'").replace('&rsquo;', '’')
    return '\n'.join(re.sub(r'\s+', ' ', l).strip() for l in h.split('\n') if l.strip())
def mpc():
    path = os.path.join(OUT, 'mpc.json')
    cache = json.load(open(path)) if os.path.exists(path) else {'source': 'RBI, Minutes of the Monetary Policy Committee meetings (press releases under Section 45ZL of the RBI Act)', 'months': [], 'meetings': {}}
    U = RBI + 'BS_PressReleaseDisplay.aspx'
    h = get(U, timeout=60).decode('utf-8', 'replace')
    hid = dict(re.findall(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', h))
    today = dt.date.today(); recent = {f'{(today.replace(day=1) - dt.timedelta(days=31 * k)).strftime("%Y-%m")}' for k in range(3)}
    months = [f'{y}-{m:02d}' for y in range(2016, today.year + 1) for m in range(1, 13) if '2016-10' <= f'{y}-{m:02d}' <= today.strftime('%Y-%m')]
    for ym in months:
        redo = any(m.get('released', '')[:7] == ym and (not m['resolutions'] or len(m['resolutions'][0]['votes']) < 6) for m in cache['meetings'].values())
        if ym in cache['months'] and ym not in recent and not redo: continue
        y, m = ym.split('-')
        body = urllib.parse.urlencode({**hid, 'hdnYear': y, 'hdnMonth': str(int(m)), 'btn': ''}).encode()
        try: t = urllib.request.urlopen(urllib.request.Request(U, data=body, headers={**UA, 'Content-Type': 'application/x-www-form-urlencoded'}), timeout=60).read().decode('utf-8', 'replace')
        except Exception as e: print('  mpc month', ym, e); continue
        for prid, title in re.findall(r'prid=(\d+)[^>]*>([^<]{0,200})', t):
            title = re.sub(r'\s+', ' ', title).strip()
            if not re.match(r'Minutes of the Monetary Policy Committee', title): continue
            old = cache['meetings'].get(prid)
            if old and old['resolutions'] and len(old['resolutions'][0]['votes']) >= 6: continue
            try: x = _rbi_text(get(f'{U}?prid={prid}', timeout=60).decode('utf-8', 'replace'))
            except Exception as e: print('  mpc page', prid, e); continue
            rel = re.search(r'Date\s*:\s*([A-Z][a-z]{2})\.?\s*(\d{1,2}),\s*(\d{4})', x)
            released = f'{rel.group(3)}-{list(MON).index(next(k for k in MON if k.startswith(rel.group(1)))) + 1:02d}-{int(rel.group(2)):02d}' if rel else None
            tm = re.findall(r'(January|February|March|April|May|June|July|August|September|October|November|December)', title); yr = re.findall(r'(20\d\d)', title); dd = re.findall(r'\b(\d{1,2})\b', re.sub(r'20\d\d', '', title))
            met = f'{yr[-1]}-{MON[tm[-1]]:02d}-{int(dd[-1]):02d}' if tm and yr and dd else None
            res = []
            for blk in re.split(r'\n\|?\s*(?=Voting on )', x)[1:]:
                lines = blk.split('\n'); head = lines[0].strip(' |'); votes = []
                for l in lines[1:16]:
                    mm = re.match(r'\|\s*((?:Dr|Shri|Smt|Prof|Ms|Mr)\.?\s*[^|]+?)\s*\|\s*(Yes|No)\b', l)
                    if mm: votes.append([re.sub(r'^(Dr|Shri|Smt|Prof|Ms|Mr)\.?\s*', r'\1. ', re.sub(r'\s+', ' ', mm.group(1)).strip()), mm.group(2)])
                    elif votes and not l.startswith('|'): break
                if votes: res.append({'resolution': re.sub(r'^Voting on (the )?[Rr]esolution (to )?', '', head).strip(), 'votes': votes})
            nm = re.search(r'The (\w[\w -]*?) meeting of the Monetary Policy Committee', x)
            cache['meetings'][prid] = {'title': title, 'meeting': met, 'released': released, 'ordinal': nm.group(1) if nm else None, 'resolutions': res, 'url': f'{U}?prid={prid}'}
            print('  MPC', met, len(res), 'resolutions', sum(len(r['votes']) for r in res), 'votes')
            time.sleep(0.4)
        if ym not in cache['months']: cache['months'].append(ym)
        json.dump(cache, open(path, 'w')); time.sleep(0.3)
    cache['months'] = sorted(set(cache['months']))
    json.dump(cache, open(path, 'w'), separators=(',', ':'), ensure_ascii=False)
    print('MPC minutes:', len(cache['meetings']), 'meetings')
def rbi_rates(limit=150):
    path = os.path.join(OUT, 'rbi_rates.json')
    cache = json.load(open(path)) if os.path.exists(path) else {'source': 'RBI Weekly Statistical Supplement, Table 4: Ratios and Rates (latest week on each issue)', 'weeks': {}, 'seen': []}
    seen = set(cache.get('seen', []))
    idx = get(RBI + 'WSSViewDetail.aspx?TYPE=Section&PARAM1=4', timeout=90).decode('utf-8', 'replace')
    ids = re.findall(r'WSSView.aspx\?Id=(\d+)>', idx)
    todo = [i for i in ids if i not in seen][: limit or None]
    for n, i in enumerate(todo):
        try: h = get(RBI + f'WSSView.aspx?Id={i}', timeout=60).decode('utf-8', 'replace')
        except Exception as e: print('  skip', i, e); continue
        k = h.find('Ratios and Rates'); t = re.sub(r'<(td|th)[^>]*>', '|', h[k:k + 40000]); t = re.sub(r'</tr>', '\n', t); t = re.sub(r'<[^>]+>', ' ', t).replace('&nbsp;', ' ').replace('&#8377;', '₹')
        lines = [re.sub(r'[ \t\r]+', ' ', l) for l in t.split('\n')]
        d = None
        for j, l in enumerate(lines):
            if re.search(r'Week Ended', l):
                yrs = re.findall(r'(19\d\d|20\d\d)', l); ds = re.findall(r'([A-Z][a-z]{2})\.?\s*(\d{1,2})', lines[j + 1] if j + 1 < len(lines) else '')
                if yrs and ds:
                    mon, day = ds[-1]; kk = MONTHS.get(mon.lower())
                    if kk: d = f'{int(yrs[-1]):04d}-{kk:02d}-{int(day):02d}'
                break
        body = ' '.join(lines)
        if d:
            row = {key: _last_num(body, rx_) for key, rx_ in RATE_ROWS.items()}
            if any(v is not None for v in row.values()): cache['weeks'][d] = row
        seen.add(i)
        if n % 50 == 49: cache['seen'] = sorted(seen); json.dump(cache, open(path, 'w')); print(f'  rbi_rates {n + 1}/{len(todo)}')
        time.sleep(0.25)
    cache['seen'] = sorted(seen); cache['weeks'] = dict(sorted(cache['weeks'].items()))
    json.dump(cache, open(path, 'w'), separators=(',', ':'))
    w = cache['weeks']; print('RBI rates:', len(w), 'weeks', (min(w), max(w)) if w else '')

# ------------------------------------------------------------------ UN Comtrade (public preview API): India's goods trade by partner and by HS chapter
CT = 'https://comtradeapi.un.org/public/v1/preview/C/A/HS'
def comtrade():
    ref = json.loads(get('https://comtradeapi.un.org/files/v1/app/reference/partnerAreas.json', timeout=90))['results']
    iso = {r['id']: (r.get('PartnerCodeIsoAlpha3'), r['text']) for r in ref}
    hs = {r['id']: r['text'] for r in json.loads(get('https://comtradeapi.un.org/files/v1/app/reference/HS.json', timeout=120))['results'] if r.get('aggrLevel') == 2}
    this = dt.date.today().year; years = list(range(2015, this))
    out = {'source': 'UN Comtrade (reported by India), goods trade, US$', 'years': [], 'world': {'X': {}, 'M': {}}, 'partners': {}, 'chapters': {}, 'partnerChapters': {}}
    def q(**kw):
        u = CT + '?' + urllib.parse.urlencode({'reporterCode': 699, 'customsCode': 'C00', 'motCode': 0, 'partner2Code': 0, **kw})
        for k in range(3):
            try:
                j = json.loads(get(u, timeout=90)); time.sleep(1.3); return j.get('data') or []
            except Exception as e: print('  comtrade retry', kw, e); time.sleep(5)
        return []
    for y in years:
        got = False
        for fl in ('X', 'M'):
            for r in q(period=y, flowCode=fl, cmdCode='TOTAL'):
                v = r['primaryValue']; pc = r['partnerCode']
                if pc == 0: out['world'][fl][str(y)] = v; got = True; continue
                a3, name = iso.get(pc, (None, None))
                if not a3 or a3.startswith('_') or a3 in ('W00', 'X1', 'XX'): continue
                p = out['partners'].setdefault(a3, {'name': name, 'X': {}, 'M': {}}); p[fl][str(y)] = v
        if got: out['years'].append(y)
    ly = str(out['years'][-1]) if out['years'] else None
    if ly:
        for fl in ('X', 'M'):
            out['chapters'][fl] = {r['cmdCode']: r['primaryValue'] for r in q(period=ly, partnerCode=0, flowCode=fl, cmdCode='AG2')}
        out['chapterNames'] = {k: v.split(' - ', 1)[-1] for k, v in hs.items() if k in set(out['chapters'].get('X', {})) | set(out['chapters'].get('M', {}))}
        top = sorted(out['partners'], key=lambda a: -(out['partners'][a]['X'].get(ly, 0) + out['partners'][a]['M'].get(ly, 0)))[:15]
        inv = {v[0]: k for k, v in iso.items() if v[0]}
        for a in top:
            out['partnerChapters'][a] = {fl: {r['cmdCode']: r['primaryValue'] for r in q(period=ly, partnerCode=inv[a], flowCode=fl, cmdCode='AG2')} for fl in ('X', 'M')}
    save('trade', out)
    print('Comtrade:', out['years'], len(out['partners']), 'partners')

# ------------------------------------------------------------------ IMF WEO for every country (India vs the world rankings)
WORLD_IND = {'NGDPD': ('GDP', 'US$ billion'), 'PPPGDP': ('GDP at purchasing power parity', 'int$ billion'), 'NGDPDPC': ('GDP per person', 'US$'),
             'PPPPC': ('GDP per person at purchasing power parity', 'int$'), 'NGDP_RPCH': ('Real GDP growth', '%'), 'PCPIPCH': ('Inflation, average consumer prices', '%'),
             'LP': ('Population', 'million'), 'GGXWDG_NGDP': ('Government gross debt', '% of GDP'), 'GGXCNL_NGDP': ('Government net lending/borrowing', '% of GDP'),
             'BCA_NGDPD': ('Current account balance', '% of GDP')}
def imf_world():
    cj = json.loads(get('https://www.imf.org/external/datamapper/api/v1/countries'))['countries']
    data = {}
    for ind in WORLD_IND:
        j = json.loads(get(f'https://www.imf.org/external/datamapper/api/v1/{ind}', timeout=60))['values'][ind]
        data[ind] = {iso: {y: (round(v, 3) if abs(v) < 1000 else round(v, 1)) for y, v in ser.items() if v is not None and 1990 <= int(y) <= 2031} for iso, ser in j.items() if iso in cj}
        time.sleep(1)
    out = {'source': 'IMF World Economic Outlook via the DataMapper API', 'indicators': {k: {'label': a, 'unit': b} for k, (a, b) in WORLD_IND.items()},
           'countries': {iso: v['label'] for iso, v in cj.items() if any(iso in data[i] for i in data)}, 'data': data}
    save('imf_world', out)
    print('IMF world:', len(out['countries']), 'countries')


# ------------------------------------------------------------------ IMF PortWatch: daily transit calls through maritime chokepoints (AIS-based)
PW = 'https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query'
CHOKE = ['Strait of Hormuz', 'Bab el-Mandeb Strait', 'Suez Canal', 'Cape of Good Hope', 'Malacca Strait']
def portwatch():
    old = load('portwatch', {}).get('chokepoints', {}); out = {}
    for name in CHOKE:
        rows, off, err = [], 0, None
        while True:
            q = urllib.parse.urlencode({'where': f"portname='{name}' AND date >= DATE '2023-01-01'", 'outFields': 'date,n_total,n_tanker,n_container,n_dry_bulk,capacity,capacity_tanker',
                                        'orderByFields': 'date', 'resultOffset': off, 'resultRecordCount': 1000, 'f': 'json'})
            try: j = json.loads(get(f'{PW}?{q}', timeout=60))
            except Exception as e: err = repr(e); break
            if 'features' not in j: err = j.get('error') or 'no features'; break   # ArcGIS reports throttling as HTTP 200 with an error body
            feats = [f['attributes'] for f in j.get('features', [])]
            rows += feats; off += len(feats)
            if not j.get('exceededTransferLimit') or not feats: break
        # a failed or cut-short reply must not replace the saved history
        if err or not rows or (name in old and rows[-1]['date'] < old[name]['d'][-1]):
            print('  PortWatch', name, 'incomplete, keeping saved data:', err or f'{len(rows)} rows')
            if name in old: out[name] = old[name]
            time.sleep(1); continue
        out[name] = {k: [r.get(src) for r in rows] for k, src in [('d', 'date'), ('total', 'n_total'), ('tanker', 'n_tanker'), ('container', 'n_container'), ('bulk', 'n_dry_bulk'), ('cap', 'capacity'), ('capT', 'capacity_tanker')]}
        time.sleep(1)
    if out: save('portwatch', {'source': 'IMF PortWatch, Daily Chokepoint Transit Calls and Trade Volume Estimates', 'chokepoints': out})
    print('PortWatch:', {k: (v['d'][-1], v['total'][-1]) for k, v in out.items()})

if __name__ == '__main__':
    steps = [('fred', fred), ('fx', fx), ('worldbank', worldbank), ('crypto', crypto), ('imf_wdi', imf_wdi), ('portwatch', portwatch), ('imf_world', imf_world), ('rbi_fx', rbi_fx), ('rbi_rates', rbi_rates), ('fbil', fbil), ('mpc', mpc), ('rbi_money', rbi_money), ('india_monthly', india_monthly), ('iip', iip), ('cpi_mospi', cpi_mospi), ('wpi_mospi', wpi_mospi), ('upi', upi), ('fpi', fpi), ('amfi', amfi), ('ogd', ogd), ('nse500', nse500), ('comtrade', comtrade)]
    if '--quick' in sys.argv:  # Cloudflare builds: just the fast daily sources; the GitHub workflow refreshes and commits everything else
        steps = [(n, f) for n, f in steps if n in ('fred', 'fx', 'crypto', 'portwatch')] + [('nse500', lambda: nse500(days=3))]
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1]; dict(steps)[only](); sys.exit(0)
    ok = True
    try:
        h = nse_indices()
        nse_stocks(max(h) if h else None)
    except Exception as e:
        ok = False; print('NSE failed:', repr(e))
    for name, fn in steps:
        try: fn()
        except Exception as e: ok = False; print(f'{name} failed:', repr(e))
    save('meta', {'fetched': dt.datetime.now(dt.timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")})
    sys.exit(0 if ok else 0)
