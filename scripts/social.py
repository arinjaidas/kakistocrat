"""Swipeable posts for LinkedIn and Instagram, 1080x1350, drawn from a short script of slides.
  data/social/<name>.json  the slides
Usage: python3 scripts/social.py <name> <output folder>
Writes <name>.pdf (upload to LinkedIn as a document) and <name>-1.png, -2.png ... (Instagram, X, WhatsApp).
Slide kinds: cover {title, text}, number {value, title, text}, bars {title, text, rows: [[label, value, shown]], lead}, text {title, text}, end {title, text, url}.
Every slide with a figure needs "source". Nothing is posted from here."""
import asyncio, html, json, os, sys
from playwright.async_api import async_playwright
from pypdf import PdfReader
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); name, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True); os.chdir(ROOT)
D = json.load(open(f'data/social/{name}.json', encoding='utf8')); e = lambda s: html.escape(s, quote=False)
INK, GOLD, PALE = '#14181F', '#F6B800', '#F1F3F6'
font = lambda f: 'file://' + os.path.abspath(f'static/fonts/{f}')
UR = [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-ext', 'U+0100-02AF'), ('-inr', 'U+20B9')]
faces = ''.join(f"@font-face{{font-family:{fam};font-weight:{w};src:url('{font(f + s + '-1.woff2')}');unicode-range:{u}}}" for fam, w, f in [('News', 500, 'news-500'), ('Plex', 400, 'plex-400'), ('Plex', 500, 'plex-500'), ('Plex', 600, 'plex-600')] for s, u in UR)
def bars(S):
    hi = max(r[1] for r in S['rows']); assert min(r[1] for r in S['rows']) >= 0
    return '<div class="bars">' + ''.join(f'<div><span>{e(l)}</span><b style="width:{max(v / hi * 700, 4):.0f}px;background:{GOLD if i == S.get("lead") else INK}"></b><i>{e(t)}</i></div>' for i, (l, v, t) in enumerate(S['rows'])) + '</div>'
def slide(S, i, n):
    k = S['kind']; assert k in ('cover', 'text', 'end') or S.get('source'), f'slide {i + 1} has a figure and no source'
    mid = {'number': lambda: f'<div class="v" style="font-size:{min(300, int(1750 / len(S["value"])))}px">{e(S["value"])}</div><h2>{e(S["title"])}</h2><p>{e(S["text"])}</p>', 'bars': lambda: f'<h2>{e(S["title"])}</h2><p>{e(S["text"])}</p>{bars(S)}', 'end': lambda: f'<h1>{e(S["title"])}</h1><p>{e(S["text"])}</p><p class="u">{e(S["url"])}</p>'}.get(k, lambda: f'<{"h1" if k == "cover" else "h2"}>{e(S["title"])}</{"h1" if k == "cover" else "h2"}><p>{e(S["text"])}</p>')()
    return f'<section class="s-{k}"><header>The Kakistocrat</header><main>{mid}</main><footer><span>{"Source: " + e(S["source"]) if S.get("source") else "Arinjai Das" if k == "cover" else ""}</span><span>{i + 1} of {n}</span></footer></section>'
page = f'''<!doctype html><meta charset="utf-8"><title>{e(D["slides"][0]["title"])}</title><style>{faces}@page{{size:1080px 1350px;margin:0}}*{{box-sizing:border-box;margin:0}}body{{width:1080px;color:{INK};-webkit-print-color-adjust:exact}}
section{{width:1080px;height:1350px;padding:76px 84px 70px;display:flex;flex-direction:column;background:#fff;break-after:page;overflow:hidden}}section:last-child{{break-after:auto}}.s-cover,.s-end{{background:{GOLD}}}header{{font:500 44px/1 News;letter-spacing:-.015em}}main{{flex:1;display:flex;flex-direction:column;justify-content:center}}
h1{{font:500 124px/1.0 News;letter-spacing:-.03em;text-wrap:balance}}h2{{font:500 76px/1.08 News;letter-spacing:-.02em;text-wrap:balance}}p{{font:400 41px/1.42 Plex;margin-top:36px;text-wrap:pretty}}.s-cover p,.s-end p{{font-weight:500}}.v{{font:500 260px/1 News;letter-spacing:-.04em;margin:0 0 34px -8px;white-space:nowrap}}.s-end .u{{font:600 38px/1.3 Plex;margin-top:60px;padding-top:34px;border-top:4px solid {INK}}}
footer{{display:flex;justify-content:space-between;gap:50px;font:500 26px/1.35 Plex}}footer span:last-child{{flex:none}}.bars{{margin-top:60px;display:grid;gap:40px}}.bars span{{display:block;font:600 34px/1.3 Plex;margin-bottom:10px}}.bars b{{display:inline-block;height:64px;vertical-align:middle}}.bars i{{font:600 38px/1 Plex;margin-left:20px;vertical-align:middle}}</style>{"".join(slide(S, i, len(D["slides"])) for i, S in enumerate(D["slides"]))}'''
async def main():
    src = f'{out}/.{name}.html'; open(src, 'w', encoding='utf8').write(page)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('KAKISTOCRAT_CHROMIUM', '/usr/bin/google-chrome')); g = await b.new_page(viewport={'width': 1080, 'height': 1350}); await g.goto('file://' + src); await g.evaluate('document.fonts.ready')
        over = await g.evaluate("[...document.querySelectorAll('section')].map((s,i)=>{const m=s.querySelector('main');return m.scrollHeight>m.clientHeight+1||m.scrollWidth>m.clientWidth+1?i+1:0}).filter(Boolean)"); assert not over, f'text does not fit on slide {over}'
        await g.pdf(path=f'{out}/{name}.pdf', prefer_css_page_size=True, print_background=True)
        for i, s in enumerate(await g.query_selector_all('section')): await s.screenshot(path=f'{out}/{name}-{i + 1}.png')
        await b.close()
    os.remove(src); n = len(PdfReader(f'{out}/{name}.pdf').pages); assert n == len(D['slides']), n; print(name, n, 'slides')
asyncio.run(main())
