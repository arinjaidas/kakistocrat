"""The monthly magazine: one designed PDF of the month's articles, numbers and dates to watch.
  data/magazine/<YYYY-MM>.json   what goes in, chosen by an editor
  static/magazine/<YYYY-MM>.pdf  the issue; <YYYY-MM>.png  its cover
  data/magazine/art/<YYYY-MM>-cover.jpg and -<article id>.jpg   the pictures, made with scripts/art.py
Usage, after a build: python3 scripts/magazine.py 2026-12
Stops if a figure does not match the site's own data, or if an article was published outside the issue's dates, or if a figure or quotation added to an article is not in it."""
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

INK, MUTE = '#14181F', '#5B6270'
# each story has a paper colour, the text colour that reads on it, and a dark version for text and bars on white
COL = {'gold': ('#F6B800', INK, '#8A5F00'), 'blue': ('#2456D6', '#FFFFFF', '#2456D6'), 'green': ('#0E7A54', '#FFFFFF', '#0E7A54'), 'orange': ('#FF6A2B', INK, '#B93A00'), 'sky': ('#79C6F0', INK, '#0B6599'), 'pink': ('#FF9DB4', INK, '#B3224F')}
num = lambda v: (f'{v:,.2f}'.rstrip('0').rstrip('.') if isinstance(v, float) else inr(v)).replace('-', '−')
def inr(v):
    s = str(abs(v)); s = s if len(s) < 4 else re.sub(r'(?<=\d)(?=(\d\d)+$)', ',', s[:-3]) + ',' + s[-3:]; return ('−' if v < 0 else '') + s
fig = lambda t, d, s, src, k='': f'<figure class="chart {k}"><h4>{t}</h4><p>{d}</p>{s}<small>Source: {src}</small></figure>'
def c_inflation(S, c):
    a, r = series('india-cpi'), series('india-repo'); ds = [d for d in a if '2024-12' <= d <= ID]; W, H, L, R, T, B = 700, 270, 34, 118, 14, 26
    hi = 7; X = lambda i: L + (W - L - R) * i / (len(ds) - 1); Y = lambda v: T + (H - T - B) * (1 - v / hi)
    g_ = ''.join(f'<line x1="{L}" x2="{W - R}" y1="{Y(v)}" y2="{Y(v)}" stroke="#C9CED7"/><text x="{L - 7}" y="{Y(v) + 4}" text-anchor="end">{v}</text>' for v in (0, 2, 4, 6))
    g_ += ''.join(f'<text x="{X(i)}" y="{H - 6}" text-anchor="middle">{MON[int(d[5:]) - 1][:3]} {d[2:4]}</text>' for i, d in enumerate(ds) if d[5:] in ('12', '06'))
    line = lambda s, k: f'<polyline fill="none" stroke="{k}" stroke-width="4.5" stroke-linejoin="round" points="{" ".join(f"{X(i):.1f},{Y(s[d]):.1f}" for i, d in enumerate(ds))}"/>'
    e = len(ds) - 1; area = f'<polygon opacity=".14" fill="{c}" points="{X(0)},{Y(0)} ' + ' '.join(f'{X(i):.1f},{Y(a[d]):.1f}' for i, d in enumerate(ds)) + f' {X(e)},{Y(0)}"/>'
    return fig('Inflation has overtaken the RBI’s rate', 'Per cent. Consumer prices compared with a year earlier, and the RBI’s policy rate, to November 2026. The rate rose again to 6.00% on 4 December.', f'<svg viewBox="0 0 {W} {H}">{g_}{area}{line(r, INK)}{line(a, c)}<circle cx="{X(e)}" cy="{Y(a[ds[-1]])}" r="6" fill="{c}"/><circle cx="{X(e)}" cy="{Y(r[ds[-1]])}" r="6" fill="{INK}"/><text x="{X(e) + 13}" y="{Y(a[ds[-1]]) + 2}" class="l">Inflation {a[ds[-1]]:.2f}</text><text x="{X(e) + 13}" y="{Y(r[ds[-1]]) + 10}" class="l">RBI rate {r[ds[-1]]:.2f}</text></svg>', 'MoSPI and the RBI. The inflation basket changed in January 2026.')
def hbars(rows, c, W, x0, rh, lead=None):  # bars from zero; negatives go left of the line
    lo = min(0, min(v for _, v in rows)); hi = max(v for _, v in rows); pad = 52; k = (W - x0 - pad) / (hi - lo); z = x0 - lo * k; s = ''
    for i, (n, v) in enumerate(rows):
        y = i * rh; w = max(abs(v) * k, 2); col = INK if n == lead or v < 0 else c
        s += f'<text x="0" y="{y + 12}" class="l">{esc(n)}</text><rect x="{z if v >= 0 else z - w:.1f}" y="{y + 18}" width="{w:.1f}" height="{rh - 32}" fill="{col}"/><text x="{(z + w if v >= 0 else z) + 8:.1f}" y="{y + 18 + (rh - 32) / 2 + 5}" class="l">{num(v)}</text>'
    return f'<svg viewBox="0 0 {W} {rh * len(rows) - 6}">{s}</svg>'
def c_gdp(S, c):
    q = json.load(open('data/gdp_q.json'))['latest']; names = {'Exports of goods and services': 'Exports', 'Gross fixed capital formation': 'Investment', 'Private final consumption': 'Household spending', 'Imports of goods and services': 'Imports', 'Government final consumption': 'Government consumption'}
    rows = sorted([(names[n], v) for n, v, *_ in q['rows'] if n in names] + [('Whole economy', q['rows'][0][1])], key=lambda r: -r[1]); W, rh, x0 = 700, 34, 235; k = (W - x0 - 60) / max(v for _, v in rows); s = ''
    for i, (n, v) in enumerate(rows):
        y = i * rh + 4; w = max(abs(v) * k, 2); s += f'<text x="190" y="{y + 18}" text-anchor="end" class="l">{n}</text><rect x="{x0 if v >= 0 else x0 - w}" y="{y}" width="{w}" height="26" fill="{INK if n == "Whole economy" else c}"/><text x="{(x0 + w if v >= 0 else x0) + 8}" y="{y + 18}" class="l">{num(v)}</text>'
    return fig('Exports and investment grew fastest', f'Growth in {q["period"].replace("-", " to ")} compared with a year earlier, per cent, after removing price rises', f'<svg viewBox="0 0 {W} {rh * len(rows) + 4}">{s}</svg>', f'MoSPI, estimates of {long(q["released"])}.')
c_bars = lambda S, c: fig(S['title'], S['desc'], hbars(S['rows'], c, 330, 0, 58, S.get('lead')), S['source'], 'col')
def c_votes(S, c):
    W, rh = 700, 36; s = ''.join(f'<text x="{x}" y="14" class="l">{t}</text>' for x, t in zip((270, 490), S['cols']))
    for i, (n, *vs) in enumerate(S['rows']):
        y = 40 + i * rh; s += f'<line x1="0" x2="{W}" y1="{y - 16}" y2="{y - 16}" stroke="#C9CED7"/><text x="0" y="{y + 7}" class="l">{esc(n)}</text>'
        for x, v, no in zip((270, 490), vs, S['no']): s += f'<circle cx="{x + 10}" cy="{y + 3}" r="10" fill="{c}"/><path d="M{x + 5} {y + 3}l4 4 7-8" fill="none" stroke="#fff" stroke-width="2.4"/>' if v else f'<circle cx="{x + 10}" cy="{y + 3}" r="8.8" fill="none" stroke="{INK}" stroke-width="2.4"/><text x="{x + 30}" y="{y + 8}" class="l">{no}</text>'
    return fig(S['title'], S['desc'], f'<svg viewBox="0 0 {W} {40 + rh * len(S["rows"]) - 10}">{s}</svg>', S['source'])
def c_stack(S, c):
    W, lim = 700, S['limit']; tot = sum(v for _, v in S['rows']); assert tot <= lim; x, s, op = 0, '', (.35, .55, .78, 1)
    for i, (n, v) in enumerate(S['rows']):
        w = v / lim * W; s += f'<rect x="{x:.1f}" y="0" width="{w - 2:.1f}" height="62" fill="{c}" opacity="{op[i]}"/><text x="{x + 1:.1f}" y="84" class="l">{num(v)}</text>' + ''.join(f'<text x="{x + 1:.1f}" y="{101 + j * 15}">{q.strip()}</text>' for j, q in enumerate(n.split(','))); x += w
    s += f'<rect x="{x:.1f}" y="1" width="{W - x - 1:.1f}" height="60" fill="none" stroke="{INK}"/>'
    return fig(S['title'], S['desc'], f'<svg viewBox="0 0 {W} 120">{s}</svg>', S['source'])
def c_dots(S, c):
    sh = [(c, .38), (c, 1), (INK, 1)]; s, i = '', 0
    for (n, k), (col, o) in zip(S['rows'], sh):
        for _ in range(k): s += f'<circle cx="{12 + (i // 4) * 28}" cy="{12 + (i % 4) * 26}" r="9.5" fill="{col}" opacity="{o}"/>'; i += 1
    x = 0
    for (n, k) in S['rows']: s += f'<text x="{x + 2}" y="128" class="l">{esc(n)}</text>'; x += k / 4 * 28
    return fig(S['title'], S['desc'], f'<svg viewBox="0 0 700 134">{s}</svg>', S['source'])
KIND = {'inflation': c_inflation, 'gdp': c_gdp, 'bars': c_bars, 'votes': c_votes, 'stack': c_stack, 'dots': c_dots}
def spark(i, color):  # the last two years of a series, as a line; the scale is its own range, so only the shape is shown
    s = list(series(i).items()); s = [(d, v) for d, v in s if d[:7] <= ID]; s = s[-(100 if len(s[-1][0]) > 7 else 12 if i == 'gdp-q' else 24):]; vs = [v for _, v in s]; lo, hi = min(vs), max(vs); W, H = 300, 64; X = lambda k: 4 + (W - 12) * k / (len(s) - 1); Y = lambda v: 8 + (H - 16) * (1 - (v - lo) / ((hi - lo) or 1))
    name = lambda d: f'{MON[int(d[5:7]) - 1][:3]} {d[:4]}'
    return f'<svg viewBox="0 0 {W} {H + 16}"><polyline fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" points="{" ".join(f"{X(k):.1f},{Y(v):.1f}" for k, v in enumerate(vs))}"/><circle cx="{X(len(s) - 1):.1f}" cy="{Y(vs[-1]):.1f}" r="5" fill="{color}"/><text x="2" y="{H + 13}" fill="{color}">{name(s[0][0])}</text><text x="{W - 4}" y="{H + 13}" text-anchor="end" fill="{color}">{name(s[-1][0])}</text></svg>'

plain = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', h)))
for a in M['features']:  # every figure and quotation added around an article must be in the article
    t = plain(g(P[a['id']]['content'])); flat = re.sub(r'\s+', '', t); assert re.sub(r'\s+', '', a['quote']) in flat, a['quote']
    said = ' '.join(a['points']) + ' ' + ' '.join(str(num(r[1])) for S in [a['lead']] + a['inserts'] if S['kind'] in ('bars', 'stack') for r in S['rows'])
    for f in re.findall(r'\d[\d,]*(?:\.\d+)?', said):
        ok = {f, f.rstrip('0').rstrip('.') if '.' in f else f}; assert any(re.search(r'(?<![\d.])' + re.escape(k) + r'(?!\d)', t) for k in ok), f'{a["id"]}: {f} is not in the article'

def story(a, room=0):
    pap, on, dk = COL[a['color']]; i = a['id']; b = body(P[i])
    if 'drop_table' in a: t = re.findall(r'<div class="tw[^>]*>.*?</div>', b, re.S)[a['drop_table']]; b = b.replace(t, '', 1)  # a chart in this issue shows the same figures
    b = re.sub(r'(<h2>(?:Sources|Primary)[^<]*</h2>.*)$', r'<div class="src">\1</div>', b, flags=re.S)
    def put(b, before, x): m = next((m for m in re.finditer(r'<h2>(.*?)</h2>', b, re.S) if plain(m.group(1)).strip().startswith(before)), None); assert m, (i, before); return b[:m.start()] + x + b[m.start():]
    b = put(b, a['quote_before'], f'<blockquote>{esc(a["quote"])}</blockquote>')
    for S in a['inserts']: b = put(b, S['before'], KIND[S['kind']](S, dk))
    e = a['end']; art = 'file://' + os.path.abspath(f'data/magazine/art/{ID}-{i}.jpg')
    box = '' if room < 0 else f"""<a class="fin{" tall" if room else ""}"{f' style="height:{room:.0f}mm"' if room else ""} href="{SITE}{e["u"]}"><b{f' style="font-size:{min(80, 900 // len(e["v"]))}pt"' if room else ""}>{esc(e["v"])}</b><span><strong>{esc(e["t"][0].upper() + e["t"][1:])}</strong>{esc(e["d"])}</span></a>"""
    return f"""<section class="open" id="a{i}" style="background:{pap} url('{art}') center/cover;color:{on}"><h1>{esc(a["title"])}</h1><p class="deck">{esc(a["deck"])}</p><p class="cap">{esc(a["art_note"])}</p></section>
<article style="--c:{pap};--d:{dk};--on:{on};page:s{i}"><p class="by">Arinjai Das. Published {long(a["date"])}. {esc(a["event"])}.</p><div class="short"><h2>In short</h2><ul>{"".join(f"<li>{esc(x)}</li>" for x in a["points"])}</ul></div>{KIND[a["lead"]["kind"]](a["lead"], dk)}<div class="cols">{b}</div>{box}</article>"""

def leaf(w):
    m = re.search(r'(\d+) (\w+)', w); return f'<div class="leaf"><i>{m.group(2)}</i><b>{m.group(1)}</b><em>{"expected" if w.startswith("About") else "&nbsp;"}</em></div>'

def page(pages, room={}):
    n = lambda k: pages.get(k, ''); art = lambda k: 'file://' + os.path.abspath(f'data/magazine/art/{ID}-{k}.jpg')
    toc = ''.join(f'<li><a href="#a{a["id"]}"><i style="background:url(\'{art(a["id"])}\') 50% 78%/118%"></i><span><strong>{esc(a["title"])}</strong><em>{esc(a["deck"])}</em></span><b>{n(a["id"])}</b></a></li>' for a in M['features'])
    nums = ''.join(f'<a class="num" style="background:{COL[x["color"]][0]};color:{COL[x["color"]][1]}" href="{SITE}{x["u"]}"><b>{x["v"]}</b><strong>{esc(x["t"])}</strong><span>{esc(x["d"])}</span>{spark(x["check"][0], COL[x["color"]][1])}</a>' for x in M['numbers'])
    briefs = ''.join(f'<section><h3><a href="{a["link"]}">{esc(a["title"])}</a></h3><p>{esc(a["text"])}</p><p class="by">{long(a["date"])}. <a href="{a["link"]}">Read it on the site</a></p></section>' for a in M['briefs'])
    nxt = ''.join(f'<li>{leaf(a)}<div><strong>{b}</strong><p>{c}</p></div></li>' for a, b, c in M['next']); C = M['cover']; cc = COL[C.get('color', 'gold')]
    font = lambda f: 'file://' + os.path.abspath(f'static/fonts/{f}')
    faces = ''.join(f"@font-face{{font-family:'{fam}';font-weight:{w};font-style:{st};src:url('{font(f + sub + '-1.woff2')}');unicode-range:{ur}}}" for fam, w, st, f in [('News', '400', 'normal', 'news-400'), ('News', '500', 'normal', 'news-500'), ('Plex', '400', 'normal', 'plex-400'), ('Plex', '500', 'normal', 'plex-500'), ('Plex', '600', 'normal', 'plex-600')] for sub, ur in [('', 'U+0000-00FF,U+2000-206F,U+2122,U+2212'), ('-ext', 'U+0100-02AF'), ('-inr', 'U+20B9')]) + f"@font-face{{font-family:'News';font-weight:400;font-style:italic;src:url('{font('news-400i-1.woff2')}')}}"
    band = ''.join(f'@page s{a["id"]}{{@top-left-corner{{content:"";background:{COL[a["color"]][0]};height:7mm;vertical-align:top;margin-bottom:auto}}@top-center{{content:"";background:{COL[a["color"]][0]};width:100%;height:7mm;margin-bottom:auto}}@top-right-corner{{content:"";background:{COL[a["color"]][0]};height:7mm;margin-bottom:auto}}}}' for a in M['features'])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>The Kakistocrat, {M["month"]}</title><style>{faces}
@page{{size:A4;margin:19mm 17mm 20mm;@bottom-left{{content:"The Kakistocrat, {M["month"]}";font:500 8pt Plex;color:{MUTE}}}@bottom-right{{content:counter(page);font:600 9pt Plex;color:{INK}}}}}{band}
@page full{{margin:0;@bottom-left{{content:none}}@bottom-right{{content:none}}}}
*{{box-sizing:border-box}}html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}body{{margin:0;color:{INK};font:400 9.8pt/1.46 News,Georgia,serif;font-optical-sizing:auto}}a{{color:inherit;text-decoration-color:#9AA3B2;text-underline-offset:2px;text-decoration-thickness:.6px}}h1,h2,h3,h4,p,ul,ol,blockquote{{margin:0}}
.full,.cover,.open{{page:full;height:296.9mm;width:210mm;position:relative;overflow:hidden;break-after:page;break-inside:avoid}}
.cover{{background:{cc[0]} url('{art('cover')}') center/cover;color:{cc[1]}}}.cover .name{{position:absolute;left:12mm;right:0;top:9mm;font:500 72.5pt/1 News;letter-spacing:-.035em;white-space:nowrap}}.cover .iss{{position:absolute;left:14mm;right:14mm;top:39mm;display:flex;justify-content:space-between;font:600 11pt Plex}}
.cover h1{{position:absolute;left:13mm;top:52mm;width:122mm;font:500 60pt/.94 News;letter-spacing:-.03em}}.cover .t{{position:absolute;left:14mm;top:101mm;width:92mm;font:500 12.5pt/1.42 Plex}}.cover ul{{position:absolute;right:14mm;top:55mm;width:44mm;list-style:none;padding:0;font:600 11.5pt/1.3 Plex}}.cover li+li{{margin-top:4mm}}
.cover .cap{{position:absolute;left:14mm;bottom:11mm;width:78mm;font:500 9pt/1.4 Plex}}
.open h1{{position:absolute;left:15mm;top:15mm;width:172mm;font:500 47pt/1.0 News;letter-spacing:-.028em;text-wrap:balance}}.open{{display:block}}.open .deck{{position:absolute;left:15mm;top:78mm;width:112mm;font:500 13.5pt/1.42 Plex}}.open .cap{{position:absolute;left:15mm;bottom:11mm;width:100mm;font:500 9pt/1.4 Plex}}
.front{{break-after:page}}.front>h1{{font:500 44pt/1 News;letter-spacing:-.028em;margin-bottom:9mm}}.toc{{list-style:none;padding:0}}.toc a{{display:grid;grid-template-columns:44mm 1fr 14mm;gap:7mm;text-decoration:none;align-items:center}}.toc li+li{{margin-top:4mm}}.toc i{{display:block;height:34mm}}.toc b{{font:500 26pt/1 News;text-align:right}}.toc strong{{display:block;font:500 16pt/1.16 News;text-wrap:balance}}.toc em{{display:block;font:400 9.4pt/1.42 Plex;color:#3B424E;margin-top:1.4mm}}
.toc2{{display:flex;gap:9mm;margin-top:7mm;padding-top:4mm;border-top:1.6pt solid {INK};font:600 10pt/1.3 Plex}}.toc2 a{{text-decoration:none}}.note{{font:400 8pt/1.5 Plex;color:{MUTE};margin-top:4mm}}
.nums{{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(3,1fr);position:absolute;inset:47mm 0 0}}.full>h1{{position:absolute;left:14mm;top:15mm;font:500 44pt/1 News;letter-spacing:-.028em}}.full>.note{{position:absolute;left:14.5mm;top:33mm;margin:0;width:178mm}}.num{{display:block;text-decoration:none;padding:8mm 10mm 6mm 14mm;position:relative}}.num b{{display:block;font:500 56pt/1 News;letter-spacing:-.035em;margin-left:-.5mm}}.num strong{{display:block;font:600 11.5pt/1.3 Plex;margin-top:2mm}}.num span{{display:block;font:400 9.4pt/1.42 Plex;margin-top:.8mm;max-width:76mm}}.num svg{{position:absolute;left:14mm;bottom:6mm;width:78mm}}.num text{{font:500 10.5px Plex}}
article{{break-before:page;break-after:page}}.by{{font:500 8.6pt/1.4 Plex;color:{MUTE}}}article>.by{{margin-bottom:4mm}}.short{{background:var(--c);color:var(--on);padding:6mm 7mm 6.5mm;margin-bottom:6mm;break-inside:avoid}}.short h2{{font:500 19pt/1.1 News;letter-spacing:-.015em;margin-bottom:3mm}}.short ul{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:7mm}}.short li{{font:500 9.8pt/1.42 Plex;border-top:1.4pt solid currentColor;padding-top:2.4mm}}
.cols{{columns:2;column-gap:8mm;hyphens:auto;orphans:3;widows:3}}.cols p+p{{text-indent:4mm}}.cols h2{{font:600 11.8pt/1.28 Plex;color:var(--d);margin:5mm 0 1.6mm;break-after:avoid;hyphens:none;text-wrap:balance}}.cols h3{{font:600 9.8pt/1.35 Plex;margin:4mm 0 1mm;break-after:avoid}}.first::first-letter{{initial-letter:4;font-weight:500;padding-right:1.8mm;color:var(--d)}}.cols strong{{font-weight:500}}
blockquote{{font:500 19pt/1.14 News;letter-spacing:-.015em;color:var(--d);margin:6mm 0;break-inside:avoid;hyphens:none;text-wrap:balance}}
.cols p.small{{font:400 7.6pt/1.45 Plex;color:{MUTE};text-indent:0;margin:2.5mm 0;hyphens:none;overflow-wrap:anywhere}}.cols ul,.cols ol{{margin:1.5mm 0;padding-left:4.5mm}}.cols em{{font-style:italic}}
.tw{{margin:4mm 0;break-inside:avoid}}.tw.wide{{column-span:all}}.tw figure{{margin:0}}.tw table{{width:100%;border-collapse:collapse;font:400 8pt/1.38 Plex;hyphens:none}}.tw th,.tw td{{text-align:left;vertical-align:top;padding:1.5mm 2mm 1.5mm 0;border-bottom:.5pt solid #C6CBD4}}.tw thead th{{font-weight:600;border-bottom:1.6pt solid var(--d)}}.tw figcaption{{font:400 7.6pt Plex;color:{MUTE};margin-top:1mm}}
.chart{{margin:0 0 7mm;break-inside:avoid;border-top:1.6pt solid var(--d);padding-top:3mm}}.chart.col{{margin:5mm 0}}.chart h4{{font:600 13.5pt/1.22 Plex;letter-spacing:-.005em}}.chart.col h4{{font-size:11.8pt;hyphens:none}}.chart p{{font:400 8.8pt/1.45 Plex;color:#3B424E;margin:1mm 0 3.5mm;hyphens:none;text-indent:0}}.chart svg{{display:block;width:100%}}.chart text{{font:500 11.5px Plex;fill:{MUTE}}}.chart text.l{{font:600 13px Plex;fill:{INK}}}.chart.col text.l{{font-size:12.5px}}.chart small{{font:400 7.6pt/1.4 Plex;color:{MUTE};display:block;margin-top:2.5mm;hyphens:none}}
.fin{{display:grid;grid-template-columns:auto 1fr;gap:8mm;align-items:center;background:var(--c);color:var(--on);text-decoration:none;padding:6mm 7mm;margin-top:8mm;break-inside:avoid}}.fin b{{font:500 36pt/1 News;letter-spacing:-.03em;white-space:nowrap}}.fin span{{font:400 9.6pt/1.42 Plex}}.fin strong{{display:block;font:600 11pt/1.3 Plex}}
.fin.tall{{display:flex;flex-direction:column;justify-content:flex-end;align-items:flex-start;gap:5mm;padding:9mm 9mm 10mm}}.fin.tall b{{font-size:80pt;letter-spacing:-.04em}}.fin.tall span{{font-size:12pt;max-width:110mm}}.fin.tall strong{{font-size:16pt}}.src li,.src p{{font:400 7.6pt/1.42 Plex;hyphens:none;margin:0 0 1mm}}
.dark{{background:{INK};color:#fff}}.briefs{{position:absolute;left:14mm;right:14mm;top:44mm;display:grid;grid-template-columns:1fr 1fr;gap:10mm 10mm}}.briefs section{{border-top:3pt solid var(--k);padding-top:4mm}}.briefs section:first-child{{grid-column:1/-1}}.briefs section:first-child h3{{font-size:30pt;line-height:1.05;letter-spacing:-.02em;max-width:165mm}}.briefs h3{{font:500 19pt/1.13 News;text-wrap:balance}}.briefs h3 a{{text-decoration:none}}.briefs p{{font:400 10pt/1.5 Plex;margin-top:3mm;color:#DCE0E7;max-width:120mm}}.briefs .by{{font:500 8.6pt/1.4 Plex;color:#AEB6C2}}
.nxt{{list-style:none;padding:0;position:absolute;left:14mm;right:14mm;top:46mm}}.nxt li{{display:grid;grid-template-columns:36mm 1fr;gap:10mm;align-items:center}}.nxt li+li{{margin-top:7.5mm}}.nxt strong{{display:block;font:500 23pt/1.12 News;letter-spacing:-.015em}}.nxt p{{font:400 10.6pt/1.5 Plex;margin-top:1.4mm;max-width:112mm}}.leaf{{background:#fff;color:{INK};height:38mm;text-align:center;box-shadow:0 .6mm 0 #D5D9E0,0 1.2mm 0 #fff,0 1.8mm 0 #D5D9E0,0 5mm 7mm -1mm rgba(8,30,50,.35)}}.leaf i{{display:block;background:#DE2A22;color:#fff;font:600 9.6pt/8mm Plex}}.leaf b{{display:block;font:500 46pt/22mm News;letter-spacing:-.03em}}.leaf em{{display:block;font:500 8pt/1 Plex;color:{MUTE}}}
.last i{{position:absolute;top:138mm;height:122mm;width:42mm}}.last h2{{position:absolute;left:14mm;top:17mm;width:170mm;font:500 74pt/.94 News;letter-spacing:-.035em}}.last p{{position:absolute;left:15mm;width:120mm;font:500 13.5pt/1.45 Plex}}.last .x{{font:400 8.6pt/1.5 Plex;bottom:13mm;width:150mm}}
</style></head><body>
<section class="cover"><div class="name">The Kakistocrat</div><div class="iss"><span>{M["month"]}</span><span>Issue {M["number"]}</span></div><h1>{esc(C["title"])}</h1><p class="t">{esc(C["text"])}</p><ul>{"".join(f"<li>{esc(x)}</li>" for x in C["also"])}</ul><p class="cap">{esc(C["line"])}</p></section>
<section class="front"><h1>In this issue</h1><ol class="toc">{toc}</ol><div class="toc2"><a href="#nums">{n("nums")}&ensp;The month in six numbers</a><a href="#briefs">{n("briefs")}&ensp;Also this month</a><a href="#next">{n("next")}&ensp;What to watch next</a></div><p class="note">Articles appear as published on the site between {long(M["from"])} and {long(M["to"])}, with any corrections marked. The summaries, charts and pictures were added for this issue. Links in this file open the sources. Nothing here is investment advice.</p></section>
<section class="full" id="nums"><h1>The month in six numbers</h1><p class="note">Latest figures on {long(M["closed"])}. Recent months can be revised. Each links to its page, with the source. The lines show direction, each on its own scale.</p><div class="nums">{nums}</div></section>
{"".join(story(a, room.get(a['id'], 0)) for a in M["features"])}
<section class="full dark" id="briefs"><h1>Also this month</h1><div class="briefs">{re.sub("<section>", lambda m, k=iter(["gold", "sky", "pink", "orange", "gold", "sky", "pink"]): f'<section style="--k:{COL[next(k)][0]}">', briefs)}</div></section>
<section class="full" id="next" style="background:{COL["sky"][0]}"><h1>What to watch next</h1><ul class="nxt">{nxt}</ul></section>
<section class="full last" style="background:{COL["gold"][0]};break-after:auto"><h2>One email on Sunday</h2><p style="top:78mm">What moved in India’s economy, and what it means. Free, at <a href="https://thekakisto.wordpress.com/#subscribe">thekakisto.wordpress.com</a></p><p style="top:112mm">The data behind every chart, updated as it comes out, is at <a href="{SITE}">kakistocrat.pages.dev</a></p>{"".join(f'<i style="left:{k * 42}mm;background:url({art(a["id"])}) {x}% 74%/auto 215%"></i>' for k, (a, x) in enumerate(zip(M["features"], (88, 50, 28, 40, 50))))}<p class="x">The Kakistocrat is written and published by Arinjai Das. Corrections are listed at kakistocrat.pages.dev/corrections. Not investment advice.</p></section></body></html>"""

def spare(out, first, last):  # empty millimetres under the end box on a story's last page
    x = subprocess.run(['pdftotext', '-bbox', '-f', str(last), '-l', str(last), out, '-'], capture_output=True, text=True, check=True).stdout
    return 277 - max(float(y) for y in re.findall(r'yMax="([\d.]+)"', x) if float(y) < 780) / 72 * 25.4 - 6

async def main():
    tmp = tempfile.mkdtemp(); src, out = f'{tmp}/i.html', f'static/magazine/{ID}.pdf'; os.makedirs('static/magazine', exist_ok=True)
    from pypdf import PdfReader
    key = lambda s: re.sub(r'\W+', '', s).lower(); ids = [a['id'] for a in M['features']]
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get('KAKISTOCRAT_CHROMIUM', '/usr/bin/google-chrome')); pg = await b.new_page(); pages, room = {}, {}
        for turn in range(4):  # drop an end box that would sit alone on a page, fill the space at the end of each story, then print with the right page numbers
            open(src, 'w', encoding='utf8').write(page(pages, room)); await pg.goto('file://' + src); await pg.evaluate('document.fonts.ready')
            await pg.pdf(path=out, prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
            txt = [key(x.extract_text()) for x in PdfReader(out).pages]; find = lambda s: next(i + 1 for i, t in enumerate(txt) if i > 2 and key(s)[:44] in t)
            pages = {a['id']: find(a['title']) for a in M['features']} | {'nums': 3, 'briefs': find('Also this month'), 'next': find('What to watch next')}
            ends = [pages[i] - 1 for i in ids[1:]] + [pages['briefs'] - 1]
            if turn < 2: left = {i: spare(out, pages[i], e) for i, e in zip(ids, ends)}
            if turn == 0: room = {i: -1 for i, v in left.items() if v > 200}
            if turn == 1: room |= {i: v + 25 for i, v in left.items() if v > 45 and i not in room}; before = ends
        assert ends == before, 'filling the last pages moved the text'
        over = await pg.evaluate("[...document.querySelectorAll('.full,.cover,.open')].filter(s=>[...s.querySelectorAll('h1,h2,p,ul,strong,span')].some(e=>{const a=e.getBoundingClientRect(),b=s.getBoundingClientRect();return a.right>b.right+1||a.bottom>b.bottom+1})).map(s=>s.id||s.className).concat([...document.querySelectorAll('.fin b,.chart text,.cols')].filter(e=>e.getBoundingClientRect().right>e.closest('.fin,.chart,article').getBoundingClientRect().right+1).map(e=>e.textContent.slice(0,40)))"); assert not over, f'text runs off {over}'
        await b.close()
    subprocess.run(['pdftoppm', '-r', '110', '-f', '1', '-l', '1', '-singlefile', '-png', out, out[:-4]], check=True)
    print(out, len(txt), 'pages', os.path.getsize(out) // 1024, 'KB', pages, {k: round(v) for k, v in left.items()})
asyncio.run(main())
