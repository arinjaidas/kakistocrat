"""Swipeable posts for LinkedIn and Instagram, 1080x1350, drawn from a short script of slides.
  data/social/<name>.json  the slides, with "color" (gold, blue, green, orange, sky, pink) and "art", a picture in data/social/art/<art>.jpg made by scripts/art.py at 1080 1350
Usage: python3 scripts/social.py <name> <output folder>
Writes <name>.pdf (upload to LinkedIn as a document) and <name>-1.png, -2.png ... (Instagram, X, WhatsApp).
Slide kinds: cover {title, text}, number {value, title, text}, bars {title, text, rows: [[label, value, shown]], lead}, line {title, text, series, from, to, limit, limit_label}, text {title, text}, quiz {title, options}, answers {title, rows: [[question, answer]], source}, end {title, text, url}.
Line slides can take "floor" (a scale that does not start at zero, drawn without a fill), "scale" and "shown". Any slide can take "term": [word, meaning].
Every slide with a figure needs "source". Nothing is posted from here."""
import asyncio, html, json, os, sys
from playwright.async_api import async_playwright
from pypdf import PdfReader
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); name, out = sys.argv[1], os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True); os.chdir(ROOT)
D = json.load(open(f'data/social/{name}.json', encoding='utf8')); e = lambda s: html.escape(s, quote=False)
INK = '#14181F'; COL = {'gold': ('#F6B800', INK, '#8A5F00'), 'blue': ('#2456D6', '#FFFFFF', '#2456D6'), 'green': ('#0E7A54', '#FFFFFF', '#0E7A54'), 'orange': ('#FF6A2B', INK, '#B93A00'), 'sky': ('#79C6F0', INK, '#0B6599'), 'pink': ('#FF9DB4', INK, '#B3224F')}
PAPER, ON, DARK = COL[D['color']]; ART = 'file://' + os.path.abspath(f'data/social/art/{D["art"]}.jpg'); assert os.path.exists(ART[7:]), ART
font = lambda f: 'file://' + os.path.abspath(f'static/fonts/{f}')
UR = [('', 'U+0000-00FF,U+2000-206F,U+2212'), ('-ext', 'U+0100-02AF'), ('-inr', 'U+20B9')]
faces = ''.join(f"@font-face{{font-family:{fam};font-weight:{w};src:url('{font(f + s + '-1.woff2')}');unicode-range:{u}}}" for fam, w, f in [('News', 500, 'news-500'), ('Plex', 400, 'plex-400'), ('Plex', 500, 'plex-500'), ('Plex', 600, 'plex-600')] for s, u in UR)
MARK = '<svg viewBox="200 170 620 660" style="height:.84em;margin-right:.3em;vertical-align:-.1em"><rect x="226" y="222" width="140" height="556" rx="18" fill="currentColor"/><path d="M432 412 690 262 576 500 690 738 432 588Z" fill="currentColor" stroke="currentColor" stroke-width="40" stroke-linejoin="round"/><circle cx="752" cy="236" r="56" fill="currentColor"/><circle cx="752" cy="764" r="56" fill="currentColor"/></svg>'  # the logo, in the colour of the text
def bars(S):
    hi = max(r[1] for r in S['rows']); assert min(r[1] for r in S['rows']) >= 0; n = len(S['rows']); H = min(170, (460 if S.get('term') else 600) // n - 62); full = 862 - 34 * max(len(r[2]) for r in S['rows'])
    return '<div class="bars">' + ''.join(f'<div><span>{e(l)}</span><b style="width:{max(v / hi * full, 4):.0f}px;height:{H}px;background:{DARK if i == S.get("lead") else "#C3C9D3"}"></b><i>{e(t)}</i></div>' for i, (l, v, t) in enumerate(S['rows'])) + '</div>'
def line(S):
    J = json.load(open(f'dist/api/series/{S["series"]}.json')); q = S.get('scale', 1); p = [(d, v * q) for d, v in zip(J['d'], J['v']) if S['from'] <= d[:len(S['to'])] <= S['to']]; vs = [v for _, v in p]; W, H = 912, 480 if S.get('term') else 600; fl = S.get('floor'); lo = min(0, *vs) if fl is None else fl; assert lo <= min(vs); hi = lo + (max(vs + [S.get('limit', lo)]) - lo) * 1.36; X = lambda i: 10 + (W - 150) * i / (len(p) - 1); Y = lambda v: H - 50 - (H - 60) * (v - lo) / (hi - lo)
    mon = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(); nm = lambda d: f'{mon[int(d[5:7]) - 1]} {d[:4]}'; pts = ' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in enumerate(vs)); L = S.get('limit')
    lab = str(S.get('shown') or f'{vs[-1]:g}'); near = [v for i, v in enumerate(vs) if X(i) > W - 46 * len(lab)]; top = Y(max(near + [vs[-1]]))  # the figure clears the line beneath it
    lim = f'<line x1="0" x2="{W}" y1="{Y(L)}" y2="{Y(L)}" stroke="#DE2A22" stroke-width="5" stroke-dasharray="16 12"/><text x="0" y="{Y(L) - 18}" class="k" fill="#B81F18">{e(S["limit_label"])}</text>' if L is not None else ''
    fill = f'<line x1="0" x2="{W}" y1="{Y(0)}" y2="{Y(0)}" stroke="{INK}" stroke-width="3"/><polygon points="{X(0)},{Y(0)} {pts} {X(len(p) - 1)},{Y(0)}" fill="{DARK}" opacity=".16"/>' if fl is None else f'<text x="{X(0)}" y="{Y(vs[0]) + (54 if vs[1] > vs[0] else -24)}" class="k">{round(vs[0], 2):g}</text>'
    return f'<svg class="ln" viewBox="0 0 {W} {H}">{fill}{lim}<polyline points="{pts}" fill="none" stroke="{DARK}" stroke-width="{11 if len(p) < 60 else 7}" stroke-linejoin="round" stroke-linecap="round"/><circle cx="{X(len(p) - 1)}" cy="{Y(vs[-1])}" r="16" fill="{DARK}"/><text x="{W}" y="{top - 34}" text-anchor="end" class="n">{e(S.get("shown") or f"{vs[-1]:g}")}</text><text x="0" y="{H - 8}" class="k">{nm(p[0][0])}</text><text x="{X(len(p) - 1)}" y="{H - 8}" text-anchor="end" class="k">{nm(p[-1][0])}</text></svg>'
def slide(S, i, n):
    k = S['kind']; assert k in ('cover', 'text', 'end', 'quiz') or S.get('source'), f'slide {i + 1} has a figure and no source'
    h = f'<h2>{e(S["title"])}</h2><p>{e(S.get("text", ""))}</p>'
    mid = {'cover': lambda: f'<h1>{e(S["title"])}</h1><p>{e(S["text"])}</p>', 'number': lambda: f'<div class="v" style="font-size:{min(470, int(1640 / len(S["value"])))}px">{e(S["value"])}</div>{h}', 'bars': lambda: h + bars(S), 'line': lambda: h + line(S), 'text': lambda: h, 'quiz': lambda: f'<h2>{e(S["title"])}</h2><ol class="o">' + ''.join(f'<li>{e(o)}</li>' for o in S['options']) + '</ol>', 'answers': lambda: f'<h2>{e(S["title"])}</h2><dl>' + ''.join(f'<dt>{e(a)}</dt><dd>{e(b)}</dd>' for a, b in S['rows']) + '</dl>', 'end': lambda: f'<h1>{e(S["title"])}</h1><p>{e(S["text"])}</p><p class="u">{e(S["url"])}</p>'}[k]()
    term = f'<div class="term"><b>{e(S["term"][0])}</b>{e(S["term"][1])}</div>' if S.get('term') else ''
    left = 'Source: ' + e(S['source']) if S.get('source') else 'Arinjai Das' if k == 'cover' else ''
    return f'<section class="s-{k}"><header>{MARK}The Kakistocrat</header><main>{mid}{term}</main><footer><span>{left}</span><span>{f'{i + 1} of {n}' if k != 'end' else ''}</span></footer></section>'
page = f'''<!doctype html><meta charset="utf-8"><title>{e(D["slides"][0]["title"])}</title><style>{faces}@page{{size:1080px 1350px;margin:0}}*{{box-sizing:border-box;margin:0}}body{{width:1080px;color:{INK};-webkit-print-color-adjust:exact}}
section{{width:1080px;height:1350px;padding:64px 84px 58px;display:flex;flex-direction:column;background:#fff;break-after:page;overflow:hidden}}section:last-child{{break-after:auto}}header{{font:500 44px/1 News;letter-spacing:-.015em}}main{{flex:1;display:flex;flex-direction:column;justify-content:center;min-height:0}}
.s-cover{{background:{PAPER} url('{ART}') center/cover;color:{ON}}}.s-cover main{{justify-content:flex-start;padding-top:46px}}.s-number,.s-end{{background:{PAPER};color:{ON}}}.s-text{{background:{INK};color:#fff}}.s-end main{{justify-content:flex-start;padding-top:70px;flex:none;height:600px;margin-bottom:auto}}.s-bars main,.s-line main{{justify-content:flex-start;padding-top:64px}}
h1{{font:500 118px/.97 News;letter-spacing:-.032em;text-wrap:balance}}h2{{font:500 78px/1.05 News;letter-spacing:-.022em;text-wrap:balance}}p{{font:400 39px/1.4 Plex;margin-top:30px;text-wrap:pretty}}.s-cover p{{font:500 36px/1.36 Plex;max-width:760px}}.s-end p{{font-weight:500}}.s-text h2{{font-size:104px;line-height:1}}.s-text p{{font-size:44px;margin-top:46px}}.v{{font-family:News;font-weight:500;line-height:.9;letter-spacing:-.05em;margin:0 0 56px -12px;white-space:nowrap}}.s-end .u{{font:600 38px/1.3 Plex;margin-top:40px}}
.s-end{{background:{PAPER} url('{ART}') right bottom/78% no-repeat}}.s-end footer{{margin-top:36px}}footer{{display:flex;justify-content:space-between;gap:50px;font:500 25px/1.35 Plex}}footer span:last-child{{flex:none}}.s-quiz main,.s-answers main{{justify-content:flex-start;padding-top:80px}}.o{{list-style:upper-alpha inside;padding:0;margin-top:64px;display:grid;gap:22px}}.o li{{border:5px solid {INK};padding:26px 34px;font:600 44px/1.25 Plex}}.o li::marker{{color:{DARK}}}dl{{margin-top:44px;display:grid;gap:4px}}dt{{font:400 32px/1.35 Plex;margin-top:22px}}dd{{margin:0;font:500 54px/1.1 News;color:{DARK}}}.bars{{margin-top:56px;display:grid;gap:30px}}.bars span{{display:block;font:600 33px/1.3 Plex;margin-bottom:8px}}.bars b{{display:inline-block;vertical-align:middle}}.bars div{{white-space:nowrap}}.bars i{{font:500 62px/1 News;margin-left:22px;vertical-align:middle}}
.term{{margin-top:auto;border-top:5px solid {DARK};padding-top:20px;margin-bottom:34px;font:400 32px/1.38 Plex}}.term b{{display:block;font-weight:600}}.ln{{margin-top:50px;width:100%}}.k{{font:600 30px Plex}}.n{{font:500 84px News;letter-spacing:-.03em}}</style>{"".join(slide(S, i, len(D["slides"])) for i, S in enumerate(D["slides"]))}'''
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
