"""Story posts of 5 to 20 slides, 1080x1350: one continuous 3D picture that the reader swipes along, with a cause on one slide and its effect on the next.
  data/stories/<name>.json      the words: article, backgrounds and ink (one per slide; 5 to 20 slides, as many as the story needs), slides [{title, text, next, foot, labels: [[x%, y%, figure, name]]}]
  data/stories/art/<name>.webp  the picture, 1080 x the number of slides wide and 1350 high, with a clear background, made by scripts/story_scenes.py
Usage: python3 scripts/story.py <name> <output folder>
Writes <name>-1.png and so on (Instagram), <name>.pdf (LinkedIn document) and <name>-all.png (to look at). Nothing is posted from here.
Add --colours to see which colours the first slide may have, before drawing. Add --old to redraw an earlier story as it was."""
import asyncio, html, json, os, re, sys
from playwright.async_api import async_playwright
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); name, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True); os.chdir(ROOT)
D = json.load(open(f'data/stories/{name}.json', encoding='utf8')); S = D['slides']; e = html.escape; N = len(S); assert 5 <= N <= 20 and N == len(D['backgrounds']) == len(D['ink'])
# The first slides stand side by side on Instagram: no colour twice within five posts, and gold at most once in eight. Order: static/ig/index.html, newest first.
def firsts():
    names = [n for n in re.findall(r'src="/ig/([\w-]+)\.jpg"', open('static/ig/index.html', encoding='utf8').read()) if n != name and os.path.exists(f'data/stories/{n}.json')]
    return [json.load(open(f'data/stories/{n}.json', encoding='utf8'))['backgrounds'][0].upper() for n in names]
PALETTE = {'#79C6F0': 'sky', '#FF9DB4': 'pink', '#2456D6': 'blue', '#0E7A54': 'green', '#FF6A2B': 'orange', '#C7B5F5': 'lilac', '#14181F': 'ink', '#F6B800': 'gold'}
last, first = firsts(), D['backgrounds'][0].upper(); free = [f'{v} {k}' for k, v in PALETTE.items() if k not in last[:7 if v == 'gold' else 4]]
if '--colours' in sys.argv: print('Free for the first slide:', ', '.join(free)); sys.exit()
if '--old' not in sys.argv: assert first not in last[:7 if first == '#F6B800' else 4], f'the first slide is {PALETTE.get(first, first)}, like a recent post; free: {", ".join(free)}'
F = f'file://{ROOT}/static/fonts/'
faces = ''.join(f"@font-face{{font-family:{a};font-weight:{w};src:url('{F}{f}{s}-1.woff2');unicode-range:{u}}}" for a, w, f in [('News', 500, 'news-500'), ('Plex', 500, 'plex-500')] for s, u in [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-inr', 'U+20B9')])
MARK = '<svg viewBox="200 170 620 660"><g fill="currentColor"><rect x="226" y="222" width="140" height="556" rx="18"/><path d="M432 412 690 262 576 500 690 738 432 588Z" stroke="currentColor" stroke-width="40" stroke-linejoin="round"/><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></g></svg>'
CSS = '''*{box-sizing:border-box;margin:0}body{width:1080px}section{position:relative;width:1080px;height:1350px;padding:62px 76px 46px;display:flex;flex-direction:column}header{display:flex;justify-content:space-between;align-items:center}header b{font:500 42px/1 News;display:flex;align-items:center;gap:14px}header svg{height:42px}header i{display:flex;gap:{GAP}px}u{width:{BAR}px;height:7px;background:currentColor;opacity:.28}u.on{opacity:1}h1{font:500 110px/.97 News;letter-spacing:-.03em;margin-top:52px;text-wrap:balance}p{font:500 37px/1.34 Plex;margin-top:24px;max-width:920px;text-wrap:pretty}.nx{margin-top:auto;font:500 54px/1.1 News;letter-spacing:-.015em}footer{font:500 25px/1.3 Plex;margin-top:14px;min-height:33px}.lb{position:absolute;transform:translateX(-50%);display:flex;align-items:baseline;gap:14px;white-space:nowrap}.lb b{font:500 66px/1 News;letter-spacing:-.03em}.lb span{font:500 32px/1 Plex}'''
CSS = CSS.replace('{GAP}', '10' if N < 9 else '5').replace('{BAR}', '44' if N < 7 else '30' if N < 10 else str(260 // N)); strip = os.path.join(out, f'.{name}-strip.png')
def section(i, s):
    labels = ''.join(f'<div class="lb" style="left:{x}%;top:{y}%"><b>{e(a)}</b><span>{e(t)}</span></div>' for x, y, a, t in s.get('labels', []))
    bars = ''.join(f'<u class="{"on" if j <= i else ""}"></u>' for j in range(N))
    return f'''<section style="background:url('file://{strip}') -{i * 1080}px 0/{N * 1080}px 1350px;color:{D['ink'][i]}"><header><b>{MARK}The Kakistocrat</b><i>{bars}</i></header><h1>{e(s['title'])}</h1><p>{e(s['text'])}</p>{labels}<div class="nx">{e(s['next'])}</div><footer>{e(s['foot'])}</footer></section>'''
async def main():
    im = Image.open(f'data/stories/art/{name}.webp').convert('RGBA'); assert im.size == (N * 1080, 1350); base = Image.new('RGBA', im.size)
    for i, c in enumerate(D['backgrounds']): base.paste(Image.new('RGBA', (1080, 1350), c), (i * 1080, 0))
    base.alpha_composite(im); base.convert('RGB').save(strip); page = os.path.join(out, f'.{name}.html')
    open(page, 'w', encoding='utf8').write(f'<meta charset=utf-8><style>{faces}{CSS}</style>' + ''.join(section(i, s) for i, s in enumerate(S)))
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('CHROME') or None); g = await b.new_page(viewport=dict(width=1080, height=1350)); await g.goto('file://' + page); await g.evaluate('document.fonts.ready')
        over = await g.evaluate("[...document.querySelectorAll('section')].some(s=>s.scrollHeight>1350||s.scrollWidth>1080)"); assert not over, 'words run off a slide'
        for i, x in enumerate(await g.query_selector_all('section')): await x.screenshot(path=f'{out}/{name}-{i + 1}.png')
        await b.close()
    P = [Image.open(f'{out}/{name}-{i + 1}.png').convert('RGB') for i in range(N)]; P[0].save(f'{out}/{name}.pdf', save_all=True, append_images=P[1:], resolution=96, quality=92)
    W = Image.new('RGB', (3200, 800 * -(-N // 5)), '#fff'); [W.paste(x.resize((640, 800)), (i % 5 * 640, i // 5 * 800)) for i, x in enumerate(P)]; W.save(f'{out}/{name}-all.png'); os.remove(strip); os.remove(page); print(name, 'ok')
asyncio.run(main())
