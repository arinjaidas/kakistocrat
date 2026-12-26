"""The monthly magazine: one designed PDF of the month's articles, numbers and dates to watch.
  data/magazine/<YYYY-MM>.json   what goes in, chosen by an editor
  static/magazine/<YYYY-MM>.pdf  the issue; <YYYY-MM>.png  its cover
Usage, after a build: python3 scripts/magazine.py 2026-12
Stops if a figure does not match the site's own data, or if an article was published outside the issue's dates."""
import asyncio, html, json, os, re, sys, tempfile, subprocess
from datetime import date
from playwright.async_api import async_playwright
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(ROOT)
ID = sys.argv[1]; M = json.load(open(f'data/magazine/{ID}.json', encoding='utf8')); SITE = 'https://kakistocrat.pages.dev'
MON = 'January February March April May June July August September October November December'.split()
long = lambda d: f'{int(d[8:10])} {MON[int(d[5:7]) - 1]} {d[:4]}'
esc = lambda s: html.escape(str(s), quote=False)
series = lambda i: dict(zip(*[json.load(open(f'dist/api/series/{i}.json'))[k] for k in 'dv']))
for i, d, v in [n['check'] for n in M['numbers']] + M['also_check']:
    got = series(i).get(d); assert got is not None and abs(got - v) < 0.006, f'{i} {d}: issue says {v}, data says {got}'
C = json.load(open('data/wp-cache.json', encoding='utf8'))['posts']; C = C if isinstance(C, list) else list(C.values())
P = {p['id']: p for p in C}; g = lambda x: x['rendered'] if isinstance(x, dict) else x
for a in M['features'] + M['briefs']:
    p = P[a['id']]; a['date'] = p['date'][:10]; a['link'] = p['link']; a['title'] = html.unescape(g(p['title'])).replace('\u00a0', ' ')
    assert max(M['from'], '2026-12-01') <= a['date'] <= M['to'], f"{a['id']} was published on {a['date']}, outside this issue"

def body(p):
    h = re.sub(r'<!--.*?-->', '', g(p['content']), flags=re.S)
    # the dates move to the line under the headline, which gives the event and the real publication date
    h = re.sub(r'<strong>(?:Original |Actual )?(?:[Hh]istorical )?(?:[Ee]vent|[Pp]ublication) date:[^<]*</strong>(?:[^<]*?<strong>Facts last checked:</strong>[^<]*)?\s*(?:<br\s*/?>)?', '', h)
    h = re.sub(r'<(p|h2|h3|table|figure|ul|ol)\b[^>]*>', r'<\1>', h)
    for x, y in next((a.get('swap', []) for a in M['features'] if a['id'] == p['id']), []): assert x in h, x; h = h.replace(x, y)
    out = []
    for m in re.finditer(r'<(p|h2|h3|figure|table|ul|ol)>.*?</\1>', h, re.S):
        b, tag = m.group(0), m.group(1); t = re.sub(r'<[^>]+>', '', b).strip()
        if not t: continue
        if tag == 'p':
            linked = sum(len(re.sub('<[^>]+>', '', x)) for x in re.findall(r'<a\b.*?</a>', b, re.S))
            small = linked > 0.6 * len(t) or re.match(r'<p>\s*(<em>(Scope|Legal|Research|Corrected|Shares)|<strong>Primary)', b)
            if small: b = b.replace('<p>', '<p class="small">', 1).replace(' · ', '; ')
        if tag in ('table', 'figure'):
            cols = max(len(re.findall(r'<t[hd]\b', r)) for r in re.findall(r'<tr.*?</tr>', b, re.S)); b = f'<div class="tw{" wide" if cols > 3 else ""}">{b}</div>'
        out.append(b)
    first = next(i for i, b in enumerate(out) if b.startswith('<p>')); out[first] = out[first].replace('<p>', '<p class="first">', 1)
    return ''.join(out)

INK, GOLD, BLUE, MUTE = '#14181F', '#F6B800', '#1F4E9E', '#5B6270'
def steps(w, h, pad=0):  # the policy rate since 2019, as the cover
    s = [(d, v) for d, v in series('india-repo').items() if d <= ID and d >= '2019-01']; n = len(s); lo, hi = 0, 6.6
    Y = lambda v: h * (1 - (v - lo) / (hi - lo)); X = lambda i: w * i / n
    pts = [f'0,{h}'] + [f'{X(i + k):.1f},{Y(v):.1f}' for i, (_, v) in enumerate(s) for k in (0, 1)] + [f'{w},{h}']
    yrs = ''.join(f'<text x="{X(i) + 8:.0f}" y="{h - 16}" fill="{GOLD}" font-size="19" font-weight="600">{d[:4]}</text>' for i, (d, _) in enumerate(s) if d.endswith('-01'))
    return f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none"><polygon points="{" ".join(pts)}" fill="{INK}"/>{yrs}</svg>', Y
def chart_inflation():
    a, r = series('india-cpi'), series('india-repo'); ds = [d for d in a if '2024-12' <= d]; W, H, L, R, T, B = 700, 270, 34, 118, 14, 26
    hi = 7; X = lambda i: L + (W - L - R) * i / (len(ds) - 1); Y = lambda v: T + (H - T - B) * (1 - v / hi)
    g_ = ''.join(f'<line x1="{L}" x2="{W - R}" y1="{Y(v)}" y2="{Y(v)}" stroke="#D5D9E0"/><text x="{L - 7}" y="{Y(v) + 4}" text-anchor="end">{v}</text>' for v in (0, 2, 4, 6))
    g_ += ''.join(f'<text x="{X(i)}" y="{H - 6}" text-anchor="middle">{MON[int(d[5:]) - 1][:3]} {d[2:4]}</text>' for i, d in enumerate(ds) if d[5:] in ('12', '06'))
    line = lambda s, c: f'<polyline fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round" points="{" ".join(f"{X(i):.1f},{Y(s[d]):.1f}" for i, d in enumerate(ds))}"/>'
    e = len(ds) - 1
    return fig('Inflation has overtaken the RBI’s rate', 'Per cent. Consumer prices compared with a year earlier, and the RBI’s policy rate, to November 2026. The rate rose again to 6.00% on 4 December.', f'<svg viewBox="0 0 {W} {H}">{g_}{line(r, INK)}{line(a, BLUE)}<text x="{X(e) + 9}" y="{Y(a[ds[-1]]) + 2}" class="l" fill="{BLUE}">Inflation {a[ds[-1]]:.2f}</text><text x="{X(e) + 9}" y="{Y(r[ds[-1]]) + 10}" class="l">RBI rate {r[ds[-1]]:.2f}</text></svg>', 'MoSPI and the RBI. The inflation basket changed in January 2026.')
def chart_gdp():
    q = json.load(open('data/gdp_q.json'))['latest']; assert q['released'] >= '2026-11-30'
    names = {'Exports of goods and services': 'Exports', 'Gross fixed capital formation': 'Investment', 'Private final consumption': 'Household spending', 'Imports of goods and services': 'Imports', 'Government final consumption': 'Government consumption'}
    rows = sorted([(names[n], v) for n, v, *_ in q['rows'] if n in names] + [('Whole economy (GDP)', q['rows'][0][1])], key=lambda r: -r[1])
    W, rh, x0 = 700, 24, 235; k = (W - x0 - 60) / max(v for _, v in rows); s = ''
    for i, (n, v) in enumerate(rows):
        y = i * rh + 6; c = GOLD if 'GDP' in n else INK; w = max(abs(v) * k, 2)
        s += f'<text x="190" y="{y + 13}" text-anchor="end" class="l">{n}</text><rect x="{x0 if v >= 0 else x0 - w}" y="{y}" width="{w}" height="16" fill="{c}"/><text x="{(x0 + w if v >= 0 else x0) + 8}" y="{y + 13}" class="l">{str(v).replace("-", "−")}</text>'
    return fig('Exports and investment grew fastest', 'Growth in July to September 2026 compared with a year earlier, per cent, after removing price rises', f'<svg viewBox="0 0 {W} {rh * len(rows) + 8}">{s}</svg>', 'MoSPI, estimates of 30 November 2026.')
fig = lambda t, d, s, src: f'<figure class="chart"><h4>{t}</h4><p>{d}</p>{s}<small>Source: {src}</small></figure>'
CH = {'inflation': chart_inflation, 'gdp': chart_gdp}

def page(pages):
    n = lambda k: pages.get(k, '')
    cov, _ = steps(794, 560)
    toc = ''.join(f'<li><a href="#a{a["id"]}"><b>{n(a["id"])}</b><span><strong>{esc(a["title"])}</strong><em>{esc(a["deck"])}</em></span></a></li>' for a in M['features'])
    nums = ''.join(f'<a class="num" href="{SITE}{x["u"]}"><b>{x["v"]}</b><strong>{esc(x["t"])}</strong><span>{esc(x["d"])}</span></a>' for x in M['numbers'])
    feats = ''.join(f'<article id="a{a["id"]}"><header><h1>{esc(a["title"])}</h1><p class="deck">{esc(a["deck"])}</p><p class="by">Arinjai Das. Published {long(a["date"])}. {esc(a["event"])}.</p></header>{CH[a["chart"]]() if a.get("chart") else ""}<div class="cols">{body(P[a["id"]])}</div></article>' for a in M['features'])
    briefs = ''.join(f'<section><h3><a href="{a["link"]}">{esc(a["title"])}</a></h3><p>{esc(a["text"])}</p><p class="by">Published {long(a["date"])}. <a href="{a["link"]}">Read it on the site</a></p></section>' for a in M['briefs'])
    nxt = ''.join(f'<tr><th>{a}</th><td><strong>{b}</strong><br>{c}</td></tr>' for a, b, c in M['next'])
    font = lambda f: 'file://' + os.path.abspath(f'static/fonts/{f}')
    faces = ''.join(f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:url('{font(f + sub + '-1.woff2')}');unicode-range:{ur}}}" for fam, w, st, f in [('News', '400', 'normal', 'news-400'), ('News', '500', 'normal', 'news-500'), ('Plex', '400', 'normal', 'plex-400'), ('Plex', '500', 'normal', 'plex-500'), ('Plex', '600', 'normal', 'plex-600')] for sub, ur in [('', 'U+0000-00FF,U+2000-206F,U+2122,U+2212'), ('-ext', 'U+0100-02AF'), ('-inr', 'U+20B9')]) + f"@font-face{{font-family:'News';font-weight:400;font-style:italic;src:url('{font('news-400i-1.woff2')}')}}"
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The Kakistocrat, {M["month"]}</title><style>{faces}
@page{{size:A4;margin:19mm 17mm 20mm;@bottom-left{{content:"The Kakistocrat, {M["month"]}";font:500 8pt Plex;color:{MUTE}}}@bottom-right{{content:counter(page);font:600 9pt Plex;color:{INK}}}}}
@page cover{{margin:0;@bottom-left{{content:none}}@bottom-right{{content:none}}}}
*{{box-sizing:border-box}}html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}body{{margin:0;color:{INK};font:400 9.8pt/1.46 News,Georgia,serif;font-optical-sizing:auto}}a{{color:inherit;text-decoration-color:#9AA3B2;text-underline-offset:2px;text-decoration-thickness:.6px}}h1,h2,h3,h4,p{{margin:0}}
.cover{{page:cover;height:297mm;background:{GOLD};position:relative;overflow:hidden;break-after:page}}.cover svg{{position:absolute;left:0;bottom:0;width:210mm;height:152mm;margin-bottom:-1px}}.cover text{{font-family:Plex}}
.cover .name{{position:absolute;left:15mm;right:15mm;top:11mm;font:500 65pt/1 News;letter-spacing:-.03em;white-space:nowrap}}.cover .iss{{position:absolute;left:16mm;right:16mm;top:39mm;display:flex;justify-content:space-between;font:600 11pt Plex}}
.cover h1{{position:absolute;left:15.5mm;top:55mm;width:125mm;font:500 45pt/1.0 News;letter-spacing:-.025em}}.cover .t{{position:absolute;left:16mm;top:100mm;width:88mm;font:500 12.5pt/1.42 Plex}}
.cover .now{{position:absolute;right:15mm;bottom:151mm;color:{INK};font:500 40pt/1 News;text-align:right}}.cover .now small{{display:block;font:500 10pt/1.3 Plex;margin-top:2mm}}
.front{{break-after:page}}.front>h1,.back>h1{{font:500 34pt/1.05 News;letter-spacing:-.02em;margin-bottom:8mm}}.toc{{list-style:none;margin:0;padding:0}}.toc li{{border-top:.6pt solid {INK};padding:4mm 0 5mm}}.toc a{{display:grid;grid-template-columns:18mm 1fr;text-decoration:none}}.toc b{{font:500 24pt/1 News}}.toc strong{{display:block;font:500 16pt/1.2 News}}.toc strong,.toc em{{text-wrap:balance}}.toc em{{display:block;font:400 10pt/1.45 Plex;color:#3B424E;margin-top:1.4mm;max-width:125mm}}
.toc .s strong{{font:600 11pt/1.3 Plex}}.toc .s b{{font-size:16pt}}.toc li.s{{padding:3mm 0}}.note{{font:400 8.6pt/1.5 Plex;color:{MUTE};border-top:.6pt solid {INK};padding-top:4mm}}
.nums{{display:grid;grid-template-columns:1fr 1fr;gap:0 10mm}}.num{{display:block;text-decoration:none;border-top:2.2pt solid {INK};padding:5mm 0 17mm}}.num b{{display:block;font:500 58pt/1.05 News;letter-spacing:-.03em}}.num strong{{display:block;font:600 11pt/1.35 Plex;margin-top:2mm}}.num span{{display:block;font:400 9.6pt/1.45 Plex;color:#3B424E;margin-top:1mm}}
article{{break-before:page}}article header{{margin-bottom:7mm}}article h1{{font:500 32pt/1.06 News;letter-spacing:-.022em;text-wrap:balance}}.deck{{font:400 13.5pt/1.4 News;color:#3B424E;margin-top:4mm;max-width:150mm;text-wrap:pretty}}.by{{font:500 8.6pt/1.4 Plex;color:{MUTE};margin-top:3.5mm}}
.cols{{columns:2;column-gap:8mm;hyphens:auto;orphans:3;widows:3}}.cols p+p{{text-indent:4mm}}.cols h2{{font:600 11.4pt/1.3 Plex;margin:5mm 0 1.6mm;break-after:avoid;hyphens:none;text-wrap:balance}}.cols h3{{font:600 9.8pt/1.35 Plex;margin:4mm 0 1mm;break-after:avoid}}.first::first-letter{{initial-letter:3;font-weight:500;padding-right:1.6mm}}.cols strong{{font-weight:500}}
.cols p.small{{font:400 7.6pt/1.45 Plex;color:{MUTE};text-indent:0;margin:2.5mm 0;hyphens:none;overflow-wrap:anywhere}}.cols ul,.cols ol{{margin:1.5mm 0;padding-left:4.5mm}}.cols em{{font-style:italic}}
.tw{{margin:4mm 0;break-inside:avoid}}.tw.wide{{column-span:all}}.tw figure{{margin:0}}.tw table{{width:100%;border-collapse:collapse;font:400 8pt/1.38 Plex;hyphens:none}}.tw th,.tw td{{text-align:left;vertical-align:top;padding:1.5mm 2mm 1.5mm 0;border-bottom:.5pt solid #C6CBD4}}.tw thead th{{font-weight:600;border-bottom:1.2pt solid {INK}}}.tw figcaption{{font:400 7.6pt Plex;color:{MUTE};margin-top:1mm}}
.chart{{margin:0 0 7mm;padding:5mm 6mm 4mm;background:#F1F3F6;break-inside:avoid}}.chart h4{{font:600 13pt/1.25 Plex}}.chart p{{font:400 8.8pt/1.45 Plex;color:#3B424E;margin:1mm 0 3mm}}.chart svg{{display:block;width:100%}}.chart text{{font:500 11.5px Plex;fill:{MUTE}}}.chart text.l{{font:600 13px Plex;fill:{INK}}}.chart text.l[fill="{BLUE}"]{{fill:{BLUE}}}.chart small{{font:400 7.6pt Plex;color:{MUTE};display:block;margin-top:2mm}}
.back{{break-before:page}}.briefs section{{border-top:.6pt solid {INK};padding:4mm 0 5mm;break-inside:avoid}}.briefs h3{{font:500 15pt/1.22 News}}.briefs h3 a{{text-decoration:none}}.briefs p:not(.by){{font:400 10pt/1.5 Plex;margin-top:1.8mm;max-width:145mm}}.briefs .by{{margin-top:1.8mm}}
.nxt{{width:100%;border-collapse:collapse;font:400 10.4pt/1.5 Plex}}.nxt th{{text-align:left;font:500 16pt/1.2 News;width:52mm;vertical-align:top;padding:4mm 4mm 5mm 0;border-top:.6pt solid {INK}}}.nxt td{{padding:4mm 0 5mm;border-top:.6pt solid {INK}}}.nxt strong{{font-weight:600}}.end{{margin-top:12mm;background:{GOLD};padding:7mm 8mm}}.end h2{{font:500 21pt/1.15 News}}.end p{{font:400 10.4pt/1.5 Plex;margin-top:2mm;max-width:135mm}}
</style></head><body>
<section class="cover">{cov}<div class="name">The Kakistocrat</div><div class="iss"><span>{M["month"]}</span><span>Issue {M["number"]}</span></div><h1>{esc(M["cover"]["title"])}</h1><p class="t">{esc(M["cover"]["text"])}</p><div class="now">{M["numbers"][0]["v"]}<small>The RBI’s policy rate<br>since 2019</small></div></section>
<section class="front"><h1>In this issue</h1><ol class="toc"><li class="s"><a href="#nums"><b>{n("nums")}</b><span><strong>The month in six numbers</strong></span></a></li>{toc}<li class="s"><a href="#briefs"><b>{n("briefs")}</b><span><strong>Also published this month</strong></span></a></li><li class="s"><a href="#next"><b>{n("next")}</b><span><strong>What to watch next</strong></span></a></li></ol><p class="note">Articles appear as published on the site between {long(M["from"])} and {long(M["to"])}, with any corrections marked. Links in this file open the sources. Nothing here is investment advice.</p></section>
<section class="front" id="nums"><h1>The month in six numbers</h1><div class="nums">{nums}</div><p class="note">Latest figures available on {long(M["closed"])}. Recent months can be revised. Each number links to its page on kakistocrat.pages.dev, with the full history and the source.</p></section>
{feats}
<section class="back briefs" id="briefs"><h1>Also published this month</h1>{briefs}</section>
<section class="back" id="next"><h1>What to watch next</h1><table class="nxt">{nxt}</table><div class="end"><h2>One email on Sunday</h2><p>What moved in India’s economy, and what it means. Free, at <a href="https://thekakisto.wordpress.com/#subscribe">thekakisto.wordpress.com</a>. The data behind every chart is at <a href="{SITE}">kakistocrat.pages.dev</a>.</p></div></section></body></html>'''

async def main():
    tmp = tempfile.mkdtemp(); src, out = f'{tmp}/i.html', f'static/magazine/{ID}.pdf'; os.makedirs('static/magazine', exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('KAKISTOCRAT_CHROMIUM', '/usr/bin/google-chrome')); pg = await b.new_page(); pages = {}
        for _ in range(2):  # the first pass finds the page numbers, the second prints them
            open(src, 'w', encoding='utf8').write(page(pages)); await pg.goto('file://' + src); await pg.evaluate('document.fonts.ready')
            await pg.pdf(path=out, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            from pypdf import PdfReader
            txt = [re.sub(r'\W+', '', x.extract_text()).lower() for x in PdfReader(out).pages]; key = lambda s: re.sub(r'\W+', '', s).lower()
            find = lambda s: next(i + 1 for i, t in enumerate(txt) if i > 1 and key(s)[:44] in t)
            pages = {a['id']: find(a['title']) for a in M['features']} | {'nums': 3, 'briefs': find('Also published this month'), 'next': find('What to watch next')}
        await b.close()
    subprocess.run(['pdftoppm', '-r', '110', '-f', '1', '-l', '1', '-singlefile', '-png', out, out[:-4]], check=True)
    print(out, len(txt), 'pages', os.path.getsize(out) // 1024, 'KB', pages)
asyncio.run(main())
