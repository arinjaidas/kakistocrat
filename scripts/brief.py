"""The LinkedIn format: a one-minute brief of five pages, saved as one PDF and as pictures (1080x1350).
Page 1 the headline on the article's own picture; 2 the number; 3 the comparison, drawn to scale from zero; 4 who gains and who pays; 5 what to watch, and the link.
Usage, after a build: python3 scripts/brief.py <name> <folder>     reads data/briefs/<name>.json (see tariff.json for the fields)
Nothing is posted from here."""
import json, os, sys, html
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); os.chdir(ROOT); sys.path.insert(0, 'scripts')
from crops import ALL, lay, ink
from playwright.sync_api import sync_playwright
name, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); D = json.load(open(f'data/briefs/{name}.json')); rec = ALL[D['post']]; bg = rec['bg']; on = ink(bg); e = lambda t: html.escape(t.replace("'", '\u2019'), quote=False)
art = os.path.abspath(f'{out}/.{name}-art.png'); lay(rec, 1080, 1350, (0, 436, 1080)).save(art)
F = f'file://{ROOT}/static/fonts/'
faces = ''.join(f"@font-face{{font-family:{a};font-weight:500;src:url('{F}{f}{s}-1.woff2');unicode-range:{u}}}" for a, f in [('News', 'news-500'), ('Plex', 'plex-500')] for s, u in [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-inr', 'U+20B9')])
def mark(c): return f'<svg viewBox="200 170 620 660"><g fill="{c}"><rect x="226" y="222" width="140" height="556" rx="18"/><path d="M432 412 690 262 576 500 690 738 432 588Z" stroke="{c}" stroke-width="40" stroke-linejoin="round"/></g><g fill="{"#DE2A22" if c != "#FFFFFF" else c}"><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></g></svg>'
def page(n, body, source='', b='#FFFFFF', c='#15171A', pic=''):
    dots = ''.join(f'<i style="opacity:{1 if k == n else .28}"></i>' for k in range(1, 6))
    return f'<section style="background:{b}{f" url(file://{pic})" if pic else ""};color:{c}"><header>{mark(c)}<span>The Kakistocrat</span><em>{dots}</em></header>{body}<footer>{e("Source: " + source) if source else ""}</footer></section>'
size = lambda t: 104 if len(t) < 42 else 88 if len(t) < 62 else 76
C, N, B, W, Z = D['cover'], D['number'], D['bars'], D['sides'], D['watch']
top = max(r['value'] for r in B['rows'])
bars = ''.join(f'<div class=row><p>{e(r["label"])}</p><div class=bar><u style="width:{r["value"] / top * 700:.1f}px;background:{bg if r.get("on") else "#15171A"}"></u><strong>{e(r["show"])}</strong></div></div>' for r in B['rows'])
col = lambda t, L: f'<div><h2>{e(t)}</h2>{"".join(f"<p>{e(x)}</p>" for x in L)}</div>'
pages = [page(1, f'<div class=t><h1 style="font-size:{size(C["title"])}px">{e(C["title"])}</h1><p>{e(C["text"])}</p></div>', C.get('source', ''), bg, on, art),
    page(2, f'<div class=num><h2>{e(N["title"])}</h2><b>{e(N["show"])}</b><h3>{e(N.get("unit", ""))}</h3><p>{e(N["text"])}</p></div>', N['source']),
    page(3, f'<h2 class=h>{e(B["title"])}</h2><p class=sub>{e(B["text"])}</p><div class=bars>{bars}</div>', B['source']),
    page(4, f'<div class=sides>{col(W["gainTitle"], W["gain"])}{col(W["payTitle"], W["pay"])}</div>', W['source']),
    page(5, f'<h2 class=h>{e(Z["title"])}</h2><dl>{"".join(f"<dt>{e(a)}</dt><dd>{e(t)}</dd>" for a, t in Z["dates"])}</dl><div class=end><p>{e(Z["question"])}</p><p>Full article and sources:<br>kakistocrat.pages.dev</p></div>', '', bg, on)]
css = faces + '''*{box-sizing:border-box;margin:0}@page{size:1080px 1350px;margin:0}body{width:1080px}section{position:relative;width:1080px;height:1350px;padding:60px 72px 44px;overflow:hidden;break-after:page;font:500 38px/1.38 Plex;-webkit-print-color-adjust:exact}
header{display:flex;align-items:center;gap:14px;font:500 42px/1 News}header svg{height:42px}em{margin-left:auto;display:flex;gap:9px}i{width:13px;height:13px;border-radius:50%;background:currentColor}
h1,h2,b{font-family:News;font-weight:500;letter-spacing:-.025em;text-wrap:balance}h1{margin-top:44px;line-height:1.01}.t p{margin-top:22px;font-size:35px;line-height:1.36;text-wrap:pretty}
.num{height:1080px;display:flex;flex-direction:column;justify-content:center}.num h2{font-size:58px;line-height:1.1}.num b{font-size:430px;line-height:.92;margin:20px 0 6px -14px}.num h3{font:500 74px/1.1 News;letter-spacing:-.02em;margin-bottom:44px}.num p{max-width:860px;text-wrap:pretty}
.h{margin-top:96px;font-size:76px;line-height:1.05}.sub{margin-top:26px;text-wrap:pretty}.bars{margin-top:74px;display:grid;gap:52px}.bar{display:flex;align-items:center;gap:24px;margin-top:12px}.bar u{height:92px;display:block}.bar strong{font:500 60px/1 News;white-space:nowrap}
.sides{margin-top:104px;display:grid;gap:76px}.sides h2{font-size:64px;line-height:1.08;margin-bottom:18px}.sides p{padding:22px 0;border-top:2px solid #15171A;text-wrap:pretty}
dl{margin-top:58px;display:grid;gap:14px}dt{font:500 50px/1.1 News;margin-top:26px}dd{margin:0;text-wrap:pretty}.end{position:absolute;left:72px;right:72px;bottom:72px;display:flex;justify-content:space-between;align-items:flex-end;gap:60px}.end p:first-child{font:500 54px/1.1 News;max-width:470px}.end p:last-child{font-size:30px;text-align:right;white-space:nowrap}
footer{position:absolute;left:72px;right:72px;bottom:40px;font:500 24px/1.35 Plex}'''
f = os.path.abspath(f'{out}/.{name}.html'); open(f, 'w', encoding='utf8').write(f'<meta charset=utf-8><style>{css}</style>' + ''.join(pages))
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {})); g = b.new_page(viewport=dict(width=1080, height=1350)); g.goto('file://' + f); g.evaluate('document.fonts.ready')
    bad = g.evaluate("[...document.querySelectorAll('section')].map((s,i)=>{const r=s.getBoundingClientRect(),lim=i==0?640:i==4?1350:1270;return [...s.querySelectorAll('h1,h2,p,b,strong,dd,dt')].filter(x=>!x.closest('.end')).some(x=>{const q=x.getBoundingClientRect();return q.bottom-r.top>lim||q.right-r.left>1012})?i+1:0}).filter(Boolean)")
    for i, s in enumerate(g.query_selector_all('section')): s.screenshot(path=f'{out}/{name}-{i + 1}.png')
    g.pdf(path=f'{out}/{name}.pdf', width='1080px', height='1350px', print_background=True); b.close()
os.remove(f); os.remove(art); assert not bad, f'Words run too far on page(s) {bad}: shorten them.'
P = [Image.open(f'{out}/{name}-{i}.png') for i in range(1, 6)]; w = Image.new('RGB', (5 * 540 + 80, 675), '#888')
for i, x in enumerate(P): w.paste(x.resize((540, 675), Image.LANCZOS), (i * 560, 0))
w.save(f'{out}/{name}-all.png'); print(f'{out}/{name}.pdf')
