# Every official release, as it comes out: all central ministries (by day, from the government's press archive), the RBI, SEBI and TRAI,
# and company filings to the NSE that report a real event. Nothing is chosen by hand. Run by .github/workflows/wire.yml.
# Usage: python3 scripts/wire.py out.json [old.json] [days to re-read]
import sys, os, json, runpy, datetime as dt
out, old, back = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '', sys.argv[3] if len(sys.argv) > 3 else '1'
sys.argv = ['watch_fetch.py', '/tmp/wire_raw.json', back]
os.environ['WATCH_ONLY'] = 'all releases,companies,rbi,sebi,trai'
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'watch_fetch.py'), run_name='__main__')
R = json.load(open('/tmp/wire_raw.json')); NAME = {'rbi': 'Reserve Bank of India', 'sebi': 'SEBI', 'trai': 'TRAI'}
items = {}
if old and os.path.exists(old):
    for i in json.load(open(old))['items']: items[i[3]] = i
now = R['at'][:16]
for k, xs in R['sources'].items():
    for x in xs:
        body = x.get('body') or NAME.get(k) or x['title']; title = x['title'] if k != 'companies' else x.get('text', '')[:170]
        if not x.get('url') or len(title) < 12: continue
        if x['url'] not in items: items[x['url']] = [str(x['date'] or now[:10]), body, title[:240], x['url'], 'c' if k == 'companies' else 'g', now]
cut = (dt.date.today() - dt.timedelta(days=14)).isoformat()
L = sorted((i for i in items.values() if i[0] >= cut), key=lambda i: (i[0], i[5]), reverse=True)
json.dump({'at': now, 'failed': list(R['failed']), 'items': L}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(L), 'items', 'failed:', R['failed'])
if sum(i[4] == 'g' for i in L) < 20: sys.exit('Too few releases: the file is left as it was')
