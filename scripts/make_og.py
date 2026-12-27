# Draws the 1200x630 share image for every page in the site's menus, from the built site itself.
# Run after a build whenever a page is added or renamed: python3 scripts/make_og.py dist static/og
# Title, description and colour come from the page, so a card can't drift from what it links to.
import asyncio, html, io, os, re, sys
from PIL import Image
from playwright.async_api import async_playwright
DIST, OUT = sys.argv[1], sys.argv[2]
ONLY = set(sys.argv[3:])
read = lambda p: open(p, encoding='utf8').read()
page = lambda u: os.path.join(DIST, u.strip('/'), 'index.html')
css = read(f'{DIST}/styles.css')
SEC = dict(re.findall(r'body\.sec-([a-z]+)\{--sec:(#[0-9A-Fa-f]{6})', css))
NOTE = read(f'{DIST}/note.svg')
nav = re.compile(r'<nav class="(?:menu|abar|foot-nav)"[\s\S]*?</nav>')
urls, todo = ['/'], ['/']
while todo:
    h = read(page(todo.pop()))
    for block in nav.findall(h):
        for u in re.findall(r'href="(/[^"#?]*)"', block):
            if u not in urls and os.path.exists(page(u)): urls.append(u); todo.append(u)
urls += [f'/topic/{t}/' for t in ('economy', 'money-and-markets', 'rupee-and-trade', 'states-and-world')]
slug = lambda u: u.strip('/').replace('/', '-') or 'default'
TPL = '''<html><head><style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,500&family=IBM+Plex+Sans:wght@500;600&display=block');
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:ACC;color:#fff;position:relative;overflow:hidden}
.n{position:absolute;right:-40px;top:-5px;height:640px;opacity:.5;-webkit-mask-image:linear-gradient(90deg,transparent 45%,#000 80%)}
.in{position:absolute;inset:64px 72px 56px;display:flex;flex-direction:column}
h1{margin:0;max-width:980px;font:500 SIZEpx/1.04 Newsreader,Georgia,serif;letter-spacing:-.015em;text-wrap:balance}
p{margin:28px 0 0;max-width:820px;font:500 32px/1.36 'IBM Plex Sans',sans-serif}
.b{margin-top:auto;display:flex;justify-content:space-between;align-items:baseline;font:600 26px 'IBM Plex Sans',sans-serif}
.b b{font:500 38px Newsreader,Georgia,serif}
</style></head><body><div class="n">NOTE</div><div class="in"><h1>TITLE</h1><p>DESC</p><div class="b"><b><svg viewBox="200 170 620 660" style="height:.84em;margin-right:.3em;vertical-align:-.1em"><rect x="226" y="222" width="140" height="556" rx="18" fill="#fff"/><path d="M432 412 690 262 576 500 690 738 432 588Z" fill="#fff" stroke="#fff" stroke-width="40" stroke-linejoin="round"/><circle cx="752" cy="236" r="56" fill="#fff"/><circle cx="752" cy="764" r="56" fill="#fff"/></svg>The Kakistocrat</b><span>kakistocrat.pages.dev</span></div></div></body></html>'''
def first(d):  # whole sentences only, so the card never ends mid-thought
    out = ''
    for s in re.split(r'(?<=[.?!])\s+(?=[A-Z])', d.strip()):
        if out and len(out) + len(s) > 118: break
        out = f'{out} {s}'.strip()
    return out if len(out) <= 165 and not out.endswith('…') else ''
def card(u):
    h = read(page(u)); m = lambda r: html.unescape((re.search(r, h) or [0, ''])[1])
    t, d = m(r'property="og:title" content="([^"]*)"'), m(r'name="description" content="([^"]*)"')
    own = re.search(r'<body class="sec-([a-z]+)"(?: style="--sec:(#[0-9A-Fa-f]{6}))?', h)
    if u == '/': t, d = 'India’s economy, with the evidence', 'Articles, a daily desk and live data on growth, prices, jobs, money, markets and the states.'
    if u == '/desk/': t = 'The Desk: what moved in India today'
    if u == '/desk/week/': t, d = 'This week in India’s economy', 'What moved, what came out and what is next, filled in through the week.'
    if u == '/archive/': t, d = 'All articles', 'India’s economy and the politics around it, argued from the evidence.'
    return t, first(d), (own and (own[2] or SEC.get(own[1]))) or ('#A32C6B' if u == '/' else '#17202C')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME') or None); pg = await b.new_page(viewport={'width': 1200, 'height': 630})
        for u in urls:
            if ONLY and u not in ONLY: continue
            t, d, acc = card(u); size = 96 if len(t) < 26 else 80 if len(t) < 46 else 66
            await pg.set_content(TPL.replace('NOTE', NOTE, 1).replace('ACC', acc).replace('SIZE', str(size)).replace('TITLE', html.escape(t)).replace('DESC', html.escape(d)), wait_until='networkidle')
            await pg.evaluate('document.fonts.ready')
            over = await pg.evaluate("document.querySelector('p').getBoundingClientRect().bottom > document.querySelector('.b').getBoundingClientRect().top - 12")
            if over: print('TOO LONG', u, t)
            im = Image.open(io.BytesIO(await pg.screenshot())).convert('RGB').quantize(96, dither=Image.Dither.NONE)
            im.save(f'{OUT}/{slug(u)}.png')
            print(slug(u), acc, '|', t, '|', d)
        await b.close()
asyncio.run(main())
