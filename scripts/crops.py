"""Every other shape of an article's picture, made from its one master (see scripts/pictures.py) and its record in data/pictures.json.
Usage, after a build: python3 scripts/crops.py            the link previews, for every picture and colour in use, and static/pic/wide/<post>.jpg for WordPress
                      python3 scripts/crops.py <post> <folder>   for one article: wide (WordPress and link previews, 1600x840), post (1080x1350), square (1080x1080) and page (A4, 1240x1754)
                      python3 scripts/crops.py card <post> <folder> "Headline" "One or two sentences" ["Source"]   a single-image post, 1080x1350, for Instagram and LinkedIn
Nothing is posted from here."""
import json, os, sys, html
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); os.chdir(ROOT)
ALL = {a['id']: a for a in json.load(open('/tmp/kak-pictures.json'))}
ink = lambda bg: '#FFFFFF' if bg.upper() in ('#2556D6', '#0F7953', '#15171A') else '#15171A'
def lay(rec, w, h, box, out=None, mark=False):  # box: x, y, width the picture takes; it keeps its shape
    im = Image.open(f'static/pic/{rec["pic"]}').convert('RGBA'); x, y, pw = box; ph = round(pw * im.height / im.width); base = Image.new('RGBA', (w, h), rec['bg']); base.alpha_composite(Image.new('RGBA', (w, h)))
    lay_ = Image.new('RGBA', (w, h)); lay_.paste(im.resize((pw, ph), Image.LANCZOS), (x, y)); base.alpha_composite(lay_)
    if mark: base.alpha_composite(logo(ink(rec['bg']), mark), (round(w * .045), round(h * .075)))
    base = base.convert('RGB')
    if out: base.save(out, quality=86, subsampling=0, optimize=False)
    return base
def logo(c, s):  # the knocked-over crown, drawn at four times its size and reduced
    from PIL import ImageDraw
    k = s * 4 / 660; im = Image.new('RGBA', (round(620 * k), s * 4)); d = ImageDraw.Draw(im); q = lambda x, y: ((x - 200) * k, (y - 170) * k)
    d.rounded_rectangle((*q(226, 222), *q(366, 778)), 18 * k, fill=c); P = [q(432, 412), q(690, 262), q(576, 500), q(690, 738), q(432, 588)]; d.polygon(P, fill=c); d.line(P + P[:2], fill=c, width=round(40 * k), joint='curve')
    for y in (236, 764): X, Y = q(752, y); d.ellipse((X - 56 * k, Y - 56 * k, X + 56 * k, Y + 56 * k), fill='#DE2A22')
    return im.resize((im.width // 4, s), Image.LANCZOS)
def shapes(rec, folder, name):
    os.makedirs(folder, exist_ok=True)
    lay(rec, 1600, 840, (275, 0, 1050), f'{folder}/{name}-wide.jpg'); lay(rec, 1080, 1350, (0, 380, 1080), f'{folder}/{name}-post.jpg'); lay(rec, 1080, 1080, (0, 108, 1080), f'{folder}/{name}-square.jpg'); lay(rec, 1240, 1754, (0, 640, 1240), f'{folder}/{name}-page.jpg')
def card(rec, folder, name, title, text, source=''):
    from playwright.sync_api import sync_playwright
    os.makedirs(folder, exist_ok=True); art = os.path.abspath(f'{folder}/.{name}.png'); lay(rec, 1080, 1350, (0, 436, 1080)).save(art); F = f'file://{ROOT}/static/fonts/'; e = html.escape; c = ink(rec['bg'])
    faces = ''.join(f"@font-face{{font-family:{a};font-weight:{w};src:url('{F}{f}{s}-1.woff2');unicode-range:{u}}}" for a, w, f in [('News', 500, 'news-500'), ('Plex', 500, 'plex-500')] for s, u in [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-inr', 'U+20B9')])
    M = f'<svg viewBox="200 170 620 660"><g fill="{c}"><rect x="226" y="222" width="140" height="556" rx="18"/><path d="M432 412 690 262 576 500 690 738 432 588Z" stroke="{c}" stroke-width="40" stroke-linejoin="round"/></g><g fill="{"#DE2A22" if c != "#FFFFFF" else c}"><circle cx="752" cy="236" r="56"/><circle cx="752" cy="764" r="56"/></g></svg>'
    size = 104 if len(title) < 42 else 88 if len(title) < 62 else 76
    page = f'<meta charset=utf-8><style>{faces}*{{box-sizing:border-box;margin:0}}body{{position:relative;width:1080px;height:1350px;padding:60px 72px 44px;background:url(file://{art});color:{c};overflow:hidden}}b{{display:flex;align-items:center;gap:14px;font:500 42px/1 News}}svg{{height:42px}}h1{{margin-top:44px;font:500 {size}px/1.01 News;letter-spacing:-.028em;text-wrap:balance}}p{{margin-top:22px;font:500 35px/1.36 Plex;text-wrap:pretty}}footer{{position:absolute;left:72px;right:72px;bottom:40px;font:500 24px/1.35 Plex}}</style><b>{M}The Kakistocrat</b><div id=t><h1>{e(title)}</h1><p>{e(text)}</p></div><footer>{e("Source: " + source if source else "")}</footer>'
    f = os.path.abspath(f'{folder}/.{name}.html'); open(f, 'w', encoding='utf8').write(page)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get('CHROME') or '/usr/bin/google-chrome'); g = b.new_page(viewport=dict(width=1080, height=1350)); g.goto('file://' + f); g.evaluate('document.fonts.ready'); bottom = g.evaluate("document.querySelector('#t').getBoundingClientRect().bottom"); g.screenshot(path=f'{folder}/{name}-card.png'); b.close()
    os.remove(f); os.remove(art); assert bottom < 640, f'The words reach {bottom:.0f} px and touch the picture. Keep them above 640: shorten them.'; print(f'{folder}/{name}-card.png')
if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        os.makedirs('static/pic/share', exist_ok=True); want = {(r['pic'], r['bg']): r for r in ALL.values() if r.get('pic') and os.path.exists(f'static/pic/{r["pic"]}')}; keep = set()
        for (p, bg), r in want.items():
            f = f'{p[:-5]}-{bg[1:].lower()}.jpg'; keep.add(f)
            if not os.path.exists(f'static/pic/share/{f}') or os.path.getmtime(f'static/pic/share/{f}') < os.path.getmtime(f'static/pic/{p}'): lay(r, 1200, 630, (206, 0, 788), f'static/pic/share/{f}', mark=52)
        os.makedirs('static/pic/wide', exist_ok=True); own = json.load(open('data/pictures.json'))['posts']  # the WordPress picture of each article with one of its own
        for i, r in own.items():
            f = f'static/pic/wide/{i}.jpg'
            if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(f'static/pic/{r["pic"]}'): lay(r, 1600, 840, (275, 0, 1050), f)
        for f in set(os.listdir('static/pic/share')) - keep: os.remove(f'static/pic/share/{f}')
        print(len(keep), 'link previews')
    elif a[0] == 'card': r = ALL[int(a[1])]; card(r, a[2], a[1], a[3], a[4], a[5] if len(a) > 5 else '')
    else: r = ALL[int(a[0])]; shapes(r, a[1], a[0]); print('ok', r['title'])
