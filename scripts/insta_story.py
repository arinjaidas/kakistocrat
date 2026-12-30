"""The daily Instagram Story: one upright picture, 1080x1920, on the article's own picture. Words and picture stay out of the top 250 and bottom 330 pixels, which Instagram covers.
Usage, after a build: python3 scripts/insta_story.py <post> <folder> "Headline" "One or two short sentences" ["Source"]
Nothing is posted from here."""
import os, sys, html
from crops import ALL, ROOT, lay, ink
from playwright.sync_api import sync_playwright
post, out, title, text = sys.argv[1:5]; source = sys.argv[5] if len(sys.argv) > 5 else ''; out = os.path.abspath(out); os.makedirs(out, exist_ok=True)
rec = ALL[int(post)]; c = ink(rec['bg']); e = lambda t: html.escape(t.replace("'", '\u2019'), quote=False); art = f'{out}/.{post}.png'; lay(rec, 1080, 1920, (0, 730, 1080)).save(art); F = f'file://{ROOT}/static/fonts/'
faces = ''.join(f"@font-face{{font-family:{a};font-weight:500;src:url('{F}{f}{s}-1.woff2');unicode-range:{u}}}" for a, f in [('News', 'news-500'), ('Plex', 'plex-500')] for s, u in [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-inr', 'U+20B9')])
M = f'<svg viewBox="200 170 620 660"><g fill="{c}"><rect x="226" y="222" width="140" height="556" rx="18"/><path d="M432 412 690 262 576 500 690 738 432 588Z" stroke="{c}" stroke-width="40" stroke-linejoin="round"/></g><g fill="{"#DE2A22" if c != "#FFFFFF" else c}"><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></g></svg>'
size = 118 if len(title) < 42 else 100 if len(title) < 62 else 86
page = f'<meta charset=utf-8><style>{faces}*{{box-sizing:border-box;margin:0}}body{{position:relative;width:1080px;height:1920px;padding:250px 76px 0;background:url(file://{art});color:{c};overflow:hidden}}b{{display:flex;align-items:center;gap:14px;font:500 46px/1 News}}svg{{height:46px}}h1{{margin-top:48px;font:500 {size}px/1 News;letter-spacing:-.028em;text-wrap:balance}}p{{margin-top:26px;font:500 41px/1.34 Plex;text-wrap:pretty}}footer{{position:absolute;left:76px;right:76px;bottom:330px;font:500 26px/1.35 Plex}}footer strong{{display:block;font:500 46px/1.2 News;margin-bottom:8px}}</style><b>{M}The Kakistocrat</b><div id=t><h1>{e(title)}</h1><p>{e(text)}</p></div><footer><strong>Full story: link in bio</strong>{e("Source: " + source) if source else ""}</footer>'
f = f'{out}/.{post}.html'; open(f, 'w', encoding='utf8').write(page)
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {})); g = b.new_page(viewport=dict(width=1080, height=1920)); g.goto('file://' + f); g.evaluate('document.fonts.ready'); bottom = g.evaluate("document.querySelector('#t').getBoundingClientRect().bottom"); g.screenshot(path=f'{out}/{post}-story.png'); b.close()
os.remove(f); os.remove(art); assert bottom < 900, f'The words reach {bottom:.0f} px and touch the picture. Keep them above 900: shorten them.'; print(f'{out}/{post}-story.png', round(bottom))
