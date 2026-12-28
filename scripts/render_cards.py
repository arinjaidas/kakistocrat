"""Social cards, 1200x630, redrawn every build:
  dist/img/release/<id>.png  one per tape indicator (CPI, repo, rupee, 10Y, Brent, Nifty): the latest figure, the one before, a short history
  dist/img/desk/<date>.png   one per Daily Desk day: the day's main moves
These are the og:image for the matching pages, so a link shared on release day shows the new number.
Usage: python3 scripts/render_cards.py dist"""
import json, os, sys, glob
import logging
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

OUT = sys.argv[1] if len(sys.argv) > 1 else 'dist'
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); FONTS = os.path.join(ROOT, 'static', 'fonts')
for f in os.listdir(FONTS):
    if f.endswith('.ttf'): fm.fontManager.addfont(os.path.join(FONTS, f))
import brand
SANS, MONO, SERIF = 'IBM Plex Sans', 'IBM Plex Sans', 'Newsreader'
BG, INK, MUTE, RED, GREEN, DARK = '#FFFFFF', '#15171A', '#5C626B', '#B42318', '#0F7953', '#15171A'
MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
def long_date(d): y, m, dd = d.split('-'); return f'{int(dd)} {MON[int(m) - 1]} {y}'
def load(p):
    with open(p, encoding='utf-8') as fh: return json.load(fh)

def canvas():
    fig = plt.figure(figsize=(12, 6.3), dpi=100); fig.patch.set_facecolor(BG)
    brand.band(fig, SERIF, SANS)
    return fig

def fmtv(v, ind):
    d = ind.get('decimals', 2); s = f"{v:,.{d}f}"
    return f"{ind.get('prefix', '')}{s}{ind.get('unit', '') if ind.get('unit') in ('%',) else ''}"

SER = {'cpi': 'india-cpi', 'repo': 'india-repo', 'inr': 'fx-usdinr', 'g10': 'fbil-par-10', 'brent': 'fred-dcoilbrenteu', 'nifty': 'nse-nifty-50'}  # the feed behind each figure: its line and its source are what the card shows
def release_cards(tape):
    cat = {c['id']: c for c in load(os.path.join(OUT, 'api', 'catalog.json'))}
    os.makedirs(os.path.join(OUT, 'img', 'release'), exist_ok=True)
    for ind in tape['indicators']:
        L, P = ind['latest'], ind.get('previous') or {}
        fig = canvas()
        fig.text(0.05, 0.86, ind['label'], family=SERIF, size=38, color=INK)
        fig.text(0.05, 0.78, L.get('period', ''), family=SANS, size=22, color=MUTE)
        fig.text(0.05, 0.47, fmtv(L['value'], ind), family=SERIF, size=112 if len(fmtv(L['value'], ind)) < 7 else 88, color=INK)
        if P.get('value') is not None:
            ch = L['value'] - P['value']
            txt = 'Unchanged' if not round(ch, 4) else f"{'Up' if ch > 0 else 'Down'} {abs(ch):.2f} points" if ind.get('unit') == '%' else f"{'Up' if ch > 0 else 'Down'} {abs(ch / P['value'] * 100):.1f}%" if abs(ch / P['value']) >= .0005 else 'Little changed'
            fig.text(0.05, 0.36, f"{txt} from {fmtv(P['value'], ind)}", family=SANS, size=22, color=MUTE)
        c = cat.get(SER.get(ind['id'])); src = c['source'] if c else (ind.get('sources') or [{}])[0].get('name', '')
        if src: fig.text(0.05, 0.17, f'Source: {src if len(src) <= 105 else src[:105].rsplit(" ", 1)[0]}', family=SANS, size=13, color=MUTE)
        J = load(os.path.join(OUT, 'api', 'series', c['id'] + '.json')) if c else {'d': [], 'v': []}; cut = f"{int(J['d'][-1][:4]) - 2}{J['d'][-1][4:7]}" if J['d'] else ''
        h = [{'t': f'{MON[int(d[5:7]) - 1][:3]} {d[:4]}', 'v': v} for d, v in zip(J['d'], J['v']) if d >= cut and v is not None]
        if len(h) >= 2:
            ax = fig.add_axes([0.58, 0.3, 0.37, 0.5]); ax.set_facecolor(BG)
            xs = list(range(len(h))); ys = [x['v'] for x in h]
            ax.plot(xs, ys, color=brand.BLUE, lw=4 if len(h) < 60 else 2.6, drawstyle='steps-post' if ind['id'] == 'repo' else 'default'); ax.scatter([xs[-1]], [ys[-1]], color=brand.BLUE, s=90, zorder=3)
            ax.set_xticks([0, len(h) - 1]); ax.set_xticklabels([h[0]['t'], h[-1]['t']], family=MONO, size=12, color=MUTE)
            ax.tick_params(axis='y', labelsize=12, colors=MUTE, length=0); ax.tick_params(axis='x', length=0)
            for s in ax.spines.values(): s.set_visible(False)
            ax.grid(axis='y', color=brand.RULE, lw=1)
        fig.savefig(os.path.join(OUT, 'img', 'release', f"{ind['id']}.png"), facecolor=BG); plt.close(fig)
    return len(tape['indicators'])

def desk_cards():
    os.makedirs(os.path.join(OUT, 'img', 'desk'), exist_ok=True); n = 0
    for p in sorted(glob.glob(os.path.join(ROOT, 'data', 'desk', '*.json')))[-60:]:
        S = load(p); out = os.path.join(OUT, 'img', 'desk', f"{S['date']}.png")
        L = {l['id']: l for l in S['lines']}
        fig = canvas()
        fig.text(0.05, 0.875, 'The Desk', family=SANS, size=21, color=MUTE)
        fig.text(0.05, 0.76, long_date(S['date']), family=SERIF, size=50, color=INK)
        rows = [('nse-nifty-50', 'Nifty 50'), ('nse-nifty-bank', 'Bank Nifty'), ('fx-usdinr', 'Rupee per $'), ('fred-dcoilbrenteu', 'Brent, $'), ('nse-india-vix', 'India VIX')]
        y = 0.62
        for sid, name in rows:
            l = L.get(sid)
            if not l or l.get('last') is None: continue
            v = l['last']; d1 = l.get('d1')
            fig.text(0.05, y, name, family=SANS, size=24, color=INK)
            fig.text(0.50, y, f'{v:,.0f}' if v >= 1000 else f'{v:,.2f}', family=MONO, size=24, color=INK, ha='right')
            if d1 is not None:
                good = d1 < 0 if sid in ('fx-usdinr', 'nse-india-vix') else d1 > 0
                fig.text(0.64, y, f"{'+' if d1 > 0 else '−' if d1 < 0 else ''}{abs(d1):.2f}%", family=MONO, size=24, color=GREEN if good else RED if d1 else MUTE, ha='right')
            y -= 0.085
        rel = S.get('releases') or []
        if rel:
            r = rel[0]; fig.text(0.70, 0.62, 'Just published', family=SANS, size=17, color=MUTE)
            fig.text(0.70, 0.565, f"{r['label']}", family=SANS, size=18, color=INK)
            fig.text(0.70, 0.435, f"{r['value']}{r.get('unit') or ''}", family=SERIF, size=56, color=INK)
            fig.text(0.70, 0.385, r.get('period', ''), family=SANS, size=16, color=MUTE)
        fig.savefig(out, facecolor=BG); plt.close(fig); n += 1
    return n

if __name__ == '__main__':
    T = load(next(p for p in (os.path.join(OUT, 'api', 'tape.json'), os.path.join(ROOT, 'data', 'tape.json')) if os.path.exists(p)))  # the built copy: it carries the day's figures
    a = release_cards(T); b = desk_cards()
    print(f'Cards: {a} release, {b} desk')
