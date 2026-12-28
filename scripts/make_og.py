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
fonts = os.path.abspath(f'{DIST}/fonts')
FACES = ''.join(f"@font-face{{font-family:{a};font-weight:{w};src:url('file://{fonts}/{n}{x}-1.woff2');unicode-range:{u}}}" for a, w, n in [('News', 500, 'news-500'), ('Plex', 500, 'plex-500'), ('Plex', 600, 'plex-600')] for x, u in [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-ext', 'U+0100-02AF'), ('-inr', 'U+20B9')])
nav = re.compile(r'<nav class="(?:menu|qn|abar|foot-nav)"[\s\S]*?</nav>')
urls, todo = ['/'], ['/']
while todo:
    h = read(page(todo.pop()))
    for block in nav.findall(h):
        for u in re.findall(r'href="(/[^"#?]*)"', block):
            if u not in urls and os.path.exists(page(u)): urls.append(u); todo.append(u)
urls += [f'/topic/{t}/' for t in ('government', 'industry', 'states', 'economy', 'money-and-markets', 'daily-life', 'world')]
slug = lambda u: u.strip('/').replace('/', '-') or 'default'
TPL = '''<meta charset="utf-8"><style>FACES
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:ACC;color:FG;position:relative;overflow:hidden}
.in{padding:58px 68px 0}h1{margin:0;max-width:1060px;font:500 SIZEpx/1.02 News;letter-spacing:-.026em;text-wrap:balance}
p{margin:26px 0 0;max-width:900px;font:500 34px/1.34 Plex;text-wrap:pretty}
.b{position:absolute;left:0;right:0;bottom:0;height:112px;padding:0 68px;background:BAR;color:#15171A;display:flex;justify-content:space-between;align-items:center;font:600 27px Plex}
.b b{font:500 45px News;letter-spacing:-.02em;display:flex;align-items:center;gap:16px}.b svg{height:46px}
</style><div class="in"><h1>TITLE</h1><p>DESC</p></div><div class="b"><b><svg viewBox="200 170 620 660"><g fill="#15171A"><rect x="226" y="222" width="140" height="556" rx="18"/><path d="M432 412 690 262 576 500 690 738 432 588Z" stroke="#15171A" stroke-width="40" stroke-linejoin="round"/></g><g fill="#DE2A22"><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></g></svg>The Kakistocrat</b><span>kakistocrat.pages.dev</span></div>'''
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
    if u == '/': t, d = 'India’s economy, explained with the official numbers', 'Articles, a daily desk and live data on growth, prices, jobs, money, markets and the states.'
    if u == '/desk/': t = 'The Desk: what moved in India today'
    if u == '/desk/week/': t, d = 'This week in India’s economy', 'What moved, what came out and what is next, filled in through the week.'
    if u == '/archive/': t, d = 'All articles', 'India’s economy and the politics around it, explained with the official numbers.'
    return t, first(d), (own and (own[2] or SEC.get(own[1]))) or ('#F6B801' if u == '/' else '#15171A')
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME') or '/usr/bin/google-chrome'); pg = await b.new_page(viewport={'width': 1200, 'height': 630})
        for u in urls:
            if ONLY and u not in ONLY: continue
            t, d, acc = card(u); size = 112 if len(t) < 22 else 92 if len(t) < 46 else 76; home = acc.upper() == '#F6B801'
            f = os.path.abspath(f'{OUT}/.card.html'); open(f, 'w', encoding='utf8').write(TPL.replace('FACES', FACES, 1).replace('ACC', acc).replace('FG', '#15171A' if home else '#fff').replace('BAR', '#fff' if home else '#F6B801').replace('SIZE', str(size)).replace('TITLE', html.escape(t)).replace('DESC', html.escape(d))); await pg.goto('file://' + f)
            await pg.evaluate('document.fonts.ready')
            over = await pg.evaluate("document.querySelector('p').getBoundingClientRect().bottom > document.querySelector('.b').getBoundingClientRect().top - 12")
            if over: print('TOO LONG', u, t)
            im = Image.open(io.BytesIO(await pg.screenshot())).convert('RGB').quantize(96, dither=Image.Dither.NONE)
            im.save(f'{OUT}/{slug(u)}.png')
            print(slug(u), acc, '|', t, '|', d)
        await b.close(); os.path.exists(f) and os.remove(f)
asyncio.run(main())
