"""The picture system: one 3D picture per article or subject, on a clear background, used by the site, social posts, link previews and the magazine.
Usage, after a build: python3 scripts/pictures.py <name ...|all> [--draft <folder>]
Writes static/pic/<name>.webp (1400x1120) and <name>-s.webp (600 wide). --draft makes small quick ones to look at first.
Which article uses which picture, its flat background colour and its description are in data/pictures.json.
Needs: pip install bpy pillow. About a minute each on two cores. The objects come from scripts/story_scenes.py, the shared library.
A new picture: write a function below that places objects near the middle, about 7 units wide and 5 high, and returns view(). Prefer objects that exist.
Every height or count that stands for a figure is to scale from zero. No real people, no logos, no maps of borders, no words except short labels."""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story_scenes as L
from story_scenes import *
Quaternion = __import__('mathutils').Quaternion
GREY, DARK = '#C9D0DB', '#2B3442'
def view(target=(0, 0, 1.5), ortho=8.8, az=-62, el=24): return cam(target, 26, az, el, ortho=ortho)
def group(fn, loc=(0, 0, 0), rot=0, s=1.0):  # build something at the origin, then place it as one object
    old = set(bpy.data.objects); fn(); P = bpy.data.objects.new('g', None); bpy.context.collection.objects.link(P)
    for o in set(bpy.data.objects) - old:
        if o is not P and o.parent is None: o.parent = P
    P.location = loc; P.rotation_euler = (0, 0, rot); P.scale = (s, s, s); return P
def rod(a, b, r, c): a, b = Vector(a), Vector(b); d = b - a; o = cyl(0, 0, 0, r, d.length, c, 0, n=24); o.location = (a + b) / 2; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o

# objects ------------------------------------------------------------------
def bank(w=3.6, wall=WHITE, roof=RED, cols=4):
    box(0, 0, 0, w + .7, 2.5, .16, GREY, .02); box(0, 0, .16, w + .4, 2.2, .16, WHITE, .02); box(0, .25, .32, w - .3, 1.4, 1.9, wall, .02); box(0, -.47, .32, .7, .06, 1.35, INK, .01)
    for i in range(cols): x = (i - (cols - 1) / 2) * (w - .3) / (cols - 1); cyl(x, -.82, .32, .15, 1.9, WHITE, .02); box(x, -.82, 2.12, .42, .42, .1, WHITE, .01)
    box(0, 0, 2.22, w + .3, 2.05, .28, WHITE, .02); a = (w + .5) / 2; v = [(x, y, z) for y in (-1.05, 1.05) for x, z in ((-a, 2.5), (a, 2.5), (0, 3.45))]; poly(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], roof, .02)
def container(x, y, z, c, rot=0, l=2.5):
    def f():
        box(0, 0, 0, l, 1.05, 1.05, c, .02)
        for j in range(int(l / .23)): box(-l / 2 + .16 + j * .23, -.535, .1, .08, .03, .85, c, .005)
        for k in (-.25, .25): box(l / 2 + .01, k, .08, .03, .44, .9, c, .005); box(l / 2 + .03, k * .35, .1, .03, .04, .86, WHITE, 0)
    return group(f, (x, y, z), rot)
def coin(x, y, z, r, mark, c=GOLD, face=INK, tilt=.0, rot=0):  # a big coin standing on its edge, with a sign on it
    def f():
        o = cyl(0, 0, 0, r, .34, c, .05, metal=.3, rough=.35); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0, r)
        o = cyl(0, 0, 0, r * .82, .37, '#FFC933' if c == GOLD else WHITE, .02, metal=.2, rough=.4); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, 0, r)
        text(mark, 0, -.2, r, r * 1.3, face, (math.pi / 2, 0, 0), .03, font='IBMPlexSans-SemiBold.ttf')
    P = group(f, (x, y, z), rot); return P
def turbine(x, y, s=1.0, a=.4):
    cyl(x, y, 0, .11 * s, 4.2 * s, WHITE, .01, r2=.06 * s); b = box(x, y - .1, 4.14 * s, .2 * s, .46 * s, .2 * s, WHITE, .04); ball(x, y - .38 * s, 4.13 * s, .12 * s, GREY)
    for k in range(3): t = a + k * 2 * math.pi / 3; o = poly([(-.05, 0, 0), (.09, 0, .25), (.02, 0, 1.75), (-.03, 0, 1.75), (-.05, .05, 0), (.09, .05, .25), (.02, .03, 1.75), (-.03, .03, 1.75)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], WHITE, .005); o.scale = (s, s, s); o.rotation_euler = (0, t, 0); o.location = (x, y - .36 * s, 4.24 * s)
def tower(x, y, w, d, floors, c, win=SKY, roof=None):
    h = floors * .5 + .15; box(x, y, 0, w, d, h, c, .03); n, m = max(2, int(w / .42)), max(2, int(d / .42))
    for f in range(floors):
        for i in range(n): box(x + (i - (n - 1) / 2) * w / n, y - d / 2 - .005, .17 + f * .5, w / n * .55, .03, .27, win, .003)
        for j in range(m): box(x + w / 2 + .005, y + (j - (m - 1) / 2) * d / m, .17 + f * .5, .03, d / m * .55, .27, win, .003)
    if roof: box(x, y, h, w + .1, d + .1, .1, roof, .02)
def phone(x, y, z=0, s=1.0, rot=0, c=INK, screen=WHITE, items=()):
    def f():
        box(0, 0, 0, 2.0, .2, 3.7, c, .16); box(0, -.1, .2, 1.76, .03, 3.3, screen, .05); box(0, -.12, 3.3, .5, .02, .07, c, .01)
        for (a, b, w, h, col) in items: box(a, -.13, b, w, .06, h, col, .04)
    return group(f, (x, y, z), rot, s)
def sack(x, y, c='#E6D2B0', s=1.0, band=GREEN, rot=0):
    def f(): box(0, 0, 0, 1.1, .75, 1.35, c, .26); box(0, 0, 1.28, .5, .34, .3, c, .1); box(0, -.38, .45, .62, .03, .5, band, .02)
    return group(f, (x, y, 0), rot, s)
def globe(x, y, z, r, tilt=.4):
    ball(x, y, z, r, BLUE, rough=.35)
    import random; R = random.Random(5)  # invented land, so that no border is drawn
    for i in range(15):
        a, e = R.random() * 6.28, (R.random() - .5) * 2.1; d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); o = ball(0, 0, 0, r * (.2 + .22 * R.random()), GREEN if i % 4 else '#1E9A5A'); o.scale = (1, .8 + .5 * R.random(), .12); o.location = Vector((x, y, z + r)) + d * (r * .985); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
def chip(x, y, z, s, c, pins=GOLD, mark=None):
    box(x, y, z, s, s, .34, c, .04)
    for i in range(7):
        t = (i - 3) * s / 8
        for a, b, w, d in ((t, -s / 2 - .16, .14, .34), (t, s / 2 + .16, .14, .34), (-s / 2 - .16, t, .34, .14), (s / 2 + .16, t, .34, .14)): box(x + a, y + b, z + .08, w, d, .1, pins, .01, metal=.4, rough=.3)
    if mark: o = text(mark, x, y, z + .36, s * .5, WHITE, (0, 0, 0), .02); o.scale = (1, 1.3, 1)

# articles -----------------------------------------------------------------
def stairs_(A): L.stairs({'to': '2026-12', 'mark': '2026-10'}); return cam((6.1, 0, 2.2), 27, -56, 24, ortho=14.2)
def table_(A): L.table(A); return cam((.2, 0, .8), 24, -70, 38, ortho=10.4)
def growthq(A): L.growth(A); return cam((.3, 0, 2.6), 26, -62, 24, ortho=11.8)
def tags_(A): L.tags(A); return cam((.2, 0, 3.2), 26, -68, 14, ortho=10.4)
def solar_(A): L.solar(A); return cam((.75, 0, 2.15), 24, -62, 26, ortho=11.0)
def horn_(A): L.horn(A); return cam((.5, 0, 1.6), 26, -66, 20, ortho=10.0)
def sayno(A):  # three people who can say no, on a block of their own above the rest
    box(0, .7, 0, 4.6, 1.5, 1.15, WHITE, .05); box(0, .7, 1.15, 4.8, 1.7, .1, INK, .02)
    for i in range(3):
        x = (i - 1) * 1.45; person(x, .7, RED, 1.5, 1.25); o = cyl(0, 0, 0, .44, .1, RED, .02, n=8); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x + .62, .25, 2.95); o = cyl(0, 0, 0, .37, .12, WHITE, .01, n=8); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x + .62, .245, 2.95); box(x + .62, .16, 2.89, .46, .06, .12, RED, .01); cyl(x + .62, .28, 1.9, .03, .65, INK, 0)
    for i in range(7): person((i - 3) * .92, -1.35 - .35 * (i % 2), WHITE if i % 3 else GREY, 1.0)
    return view((.1, 0, 1.7), 9.0, az=-68, el=22)
def outlet(A):  # a fixed banking outlet with a counter, and a phone that does a narrower job
    def booth():
        box(0, .35, 0, 3.1, 1.6, 2.5, WHITE, .04); box(0, -.47, .95, 2.2, .06, 1.15, DARK, .01); box(0, -.6, .8, 2.5, .5, .12, GOLD, .02); box(0, -.47, .12, 2.5, .05, .6, RED, .01)
        for i in range(8): box(-1.36 + i * .389, -.85, 2.42, .389, 1.0, .12, RED if i % 2 == 0 else WHITE, .01)
        person(0, .0, BLUE, 1.0, .55)
    group(booth, (-1.35, .2, 0), .12); phone(2.05, -.35, 0, .82, -.12, INK, WHITE, ((0, 2.35, 1.3, .5, GOLD), (-.38, 1.55, .56, .56, SKY), (.38, 1.55, .56, .56, PINK), (0, .55, 1.3, .6, GREEN)))
    coins(.65, -1.75, 5, .4); person(-2.9, -1.7, GOLD, 1.05); return view((.1, 0, 1.45), 8.9)
def coop(A):  # a rural co-operative bank between a field and its members
    group(lambda: bank(2.7, WHITE, GREEN, 4), (-.3, .9, 0), .05)
    for i in range(5): box(2.75, 1.9 - i * .62, 0, 1.9, .3, .13, '#8A5A33', .04); [cyl(2.05 + j * .35, 1.9 - i * .62, .12, .09, .42, '#2FA866', 0, r2=.01) for j in range(5)]
    sack(-2.9, -.5, rot=.2); sack(-2.35, -1.45, rot=-.25, band=RED); person(-.7, -1.75, RED, 1.0); person(.35, -1.55, GOLD, 1.0); person(1.15, -2.0, BLUE, 1.0); return view((.1, 0, 1.35), 8.8)
def twolayers(A):  # two layers: a solid one with a chip on it, and a clear one above that nobody has to use
    box(0, 0, 0, 4.4, 4.4, .5, INK, .06); chip(0, 0, .5, 2.2, BLUE, mark='AI')
    for a in (-1.95, 1.95):
        for b in (-1.95, 1.95): cyl(a, b, .5, .07, 1.7, WHITE, 0)
    box(0, 0, 2.2, 4.4, 4.4, .12, '#EAF4FF', .02, rough=.02, glass=.95); return view((0, 0, 1.0), 8.6, el=30)
def twogates(A):  # one gate stands open, the other is still shut
    for x, c, op in ((-1.75, GREEN, 1), (1.75, RED, 0)):
        for d in (-1.1, 1.1): box(x + d, .2, 0, .42, .6, 3.0, WHITE, .03)
        box(x, .2, 3.0, 3.0, .8, .42, c, .04)
        if op: box(x - .98, -.6, .1, .1, 1.55, 2.6, GREY, .02); box(x + .98, -.6, .1, .1, 1.55, 2.6, GREY, .02)
        else:
            for k in (-1, 1): box(x + k * .47, .2, .1, .9, .1, 2.75, GREY, .02); box(x + k * .1, .1, 1.35, .07, .12, .34, INK, .01)
    for i in range(4): coins(-2.55 + i * .55, -2.35 + i * .62, 4 + i * 2, .36, seed=i)
    return view((.15, 0, 1.55), 8.8, az=-66)
def goldgate(A): L.gate(A); return cam((.45, 0, 1.2), 26, -68, 27, ortho=10.2)
def vault(A):  # money held ready, behind a thick door
    box(0, .4, 0, 3.6, 2.4, 3.7, INK, .1); box(0, -.82, .3, 3.0, .06, 3.1, DARK, .04)
    def door():
        o = cyl(0, 0, 0, 1.32, .34, GREY, .05, metal=.3, rough=.35); o.rotation_euler = (math.pi / 2, 0, 0); tor(0, -.26, 0, .62, .075, RED)
        for k in range(3): t = k * math.pi / 3; box(0, -.26, -.07, 1.24, .09, .14, RED, .02).rotation_euler = (0, t, 0)
        cyl(0, 0, 0, .16, .3, GOLD, .02).rotation_euler = (math.pi / 2, 0, 0)
    group(door, (0, -1.0, 1.85)); coins(-2.3, -1.6, 12, .48); coins(-1.35, -2.25, 7, .48, seed=6); coins(2.35, -1.5, 16, .48, seed=9); pile(3.0, .4, [(1, 3), (1, 2)], s=1.1); return view((.1, 0, 1.5), 8.9)
def letter(A):  # the Sunday email: an open envelope and the week inside it
    def f():
        poly([(-1.75, -.04, 1.2), (1.75, -.04, 1.2), (1.75, .04, 1.2), (-1.75, .04, 1.2), (-1.75, -.04, 3.9), (1.75, -.04, 3.9), (1.75, .04, 3.9), (-1.75, .04, 3.9)], [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], WHITE, .01)
        box(-.55, -.07, 3.25, 1.9, .03, .22, INK, .005)
        for i in range(3): box(-.1 if i < 2 else -.5, -.07, 2.85 - i * .26, 2.8 if i < 2 else 2.0, .03, .1, GREY, .005)
        box(0, .35, 0, 4.2, .1, 2.6, '#E6A800', .02); v = [(-2.1, -.3, 0), (2.1, -.3, 0), (2.1, -.3, 2.6), (0, -.36, 1.1), (-2.1, -.3, 2.6)]; w = [(a, b + .06, c) for a, b, c in v]; poly(v + w, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, i + 5, (i + 1) % 5 + 5, (i + 1) % 5) for i in range(5)], GOLD, .01)
        box(0, .02, 0, 4.2, .66, .1, GOLD, .02); [box(k * 2.07, .02, 0, .07, .66, 2.55, GOLD, .01) for k in (-1, 1)]
        o = cyl(0, 0, 0, .36, .1, RED, .03); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -.42, 1.12)
    group(f, (0, 0, 0), .16); return view((.1, 0, 1.75), 8.4, el=18)

def duty(A):  # one shirt, three extra US duties, to scale from zero: 10% today (solid red), 17% with a deal and up to 25% without one (white: not in force)
    def shirt(c=BLUE, d=.34):
        h = [(0, 1.5), (.24, 1.68), (.52, 1.62), (1.0, 1.02), (.7, .78), (.5, 1.0), (.5, 0)]; o = h + [(-x, z) for x, z in h[:0:-1]]; n = len(o)
        poly([(x, -d / 2, z) for x, z in o] + [(x, d / 2, z) for x, z in o], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], c, .03)
        for k in (-1, 1): poly([(0, y, 1.47) for y in (-d / 2 - .06, -d / 2 + .02)] + [(k * .27, y, 1.73) for y in (-d / 2 - .06, -d / 2 + .02)] + [(k * .21, y, 1.24) for y in (-d / 2 - .06, -d / 2 + .02)], [(0, 2, 4), (5, 3, 1), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)], WHITE, .01)
        box(0, -d / 2 - .01, .04, .1, .03, 1.38, WHITE, .005)
        for i in range(4): o = cyl(0, 0, 0, .035, .05, INK, 0, n=16); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (0, -d / 2 - .02, .2 + i * .32)
    for i, (r, c, ink) in enumerate(((10, RED, WHITE), (17, WHITE, INK), (25, WHITE, INK))):
        x, h = (i - 1) * 2.3, r * .125; box(x, 0, 0, 2.0, 1.5, h, c, .04); text(f'{r}%', x, -.76, .62, .74, ink, (math.pi / 2, 0, 0), .012); group(shirt, (x, 0, h), 0, 1.08)
    return view((.25, 0, 2.3), 9.0, az=-68, el=18)

# <nov1>
# articles of November 2026 ------------------------------------------------
def upright(o, x, y, z): o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x, y, z); return o
def apple(x, y, z, r=.4, c=RED): o = ball(x, y, z, r, c, rough=.3); o.scale = (1, 1, .9); cyl(x, y, z + r * 1.7, .035, r * .55, '#6B4226', 0, n=12); o = ball(x + r * .32, y, z + r * 1.85, r * .26, GREEN); o.scale = (1.5, .7, .4)
def sheet(x, y, z, w=1.8, h=2.5, lines=5, seal=None, rot=0, c=WHITE, head=INK):  # a form standing up
    def f():
        box(0, 0, 0, w, .08, h, c, .02); box(-w * .12, -.05, h * .84, w * .56, .03, h * .06, head, .005)
        for i in range(lines): box(0 if i % 3 else -w * .06, -.05, h * (.72 - i * .1), w * (.76 if i % 3 else .64), .03, h * .025, GREY, 0)
        if seal: upright(cyl(0, 0, 0, w * .16, .08, seal, .02), w * .24, -.06, h * .16)
    return group(f, (x, y, z), rot)
def wedge(x, y, z, a, b, r, h, c, out=0):  # a slice of a disc, from share a to share b of the whole
    n = max(8, int((b - a) * 90)); m = math.radians(90) - (a + b) * math.pi; x += out * math.cos(m); y += out * math.sin(m)
    p = [(x, y)] + [(x + r * math.cos(t), y + r * math.sin(t)) for t in (math.pi / 2 - 2 * math.pi * (a + (b - a) * i / n) for i in range(n + 1))][::-1]; k = len(p)
    return poly([(u, v, z) for u, v in p] + [(u, v, z + h) for u, v in p], [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)], c, .03)
def cask(x, y, z, r=.8, l=1.9, rot=0):  # a wooden cask on its side
    def f():
        for s in (-1, 1): o = cyl(0, 0, 0, r, l / 2, '#A8703F', .02, r2=r * .82); o.rotation_euler = (math.pi / 2 * s, 0, 0); o.location = (0, -s * l / 4, 0)
        for q, k in ((-.9, .87), (-.42, .96), (.42, .96), (.9, .87)): upright(cyl(0, 0, 0, r * k, .1, DARK, .01), 0, q * l / 2, 0)
        upright(cyl(0, 0, 0, r * .74, .06, '#C68E55', .01), 0, -l / 2, 0); upright(cyl(0, 0, 0, .09, .1, INK, .01), 0, -l / 2 - .03, -.1)
    return group(f, (x, y, z + r), rot)
def umbrella(x, y, z, r, c=RED, h=2.6, c2=WHITE):
    cyl(x, y, z, .06, h, INK, 0, n=20); n = 8
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; q = lambda t, s, d: (x + r * s * math.cos(t), y + r * s * math.sin(t), z + h + d)
        poly([q(a, 0, 0), q(a, .55, -.22), q(b, .55, -.22), q(a, 1, -.85), q(b, 1, -.85)], [(0, 1, 2), (1, 3, 4, 2)], c if i % 2 else c2, 0)
    ball(x, y, z + h - .02, .09, INK)
def spade(x, y, z=0, s=1.0, rot=0, lean=.18):
    def f(): cyl(0, 0, .55, .06, 1.9, '#A8703F', 0, n=20); box(0, 0, 0, .62, .1, .8, GREY, .05); box(0, 0, 2.4, .5, .12, .12, RED, .03)
    P = group(f, (x, y, z), rot, s); P.rotation_euler = (0, lean, rot); return P

def chipmatch(A):  # ten parts of a chip plant's bill: six from the company first, four from the state, to scale
    chip(-1.45, .5, .9, 2.5, BLUE, mark=None); box(-1.45, .5, 0, 3.3, 3.3, .5, WHITE, .05); box(-1.45, .5, .5, 2.6, 2.6, .4, GREY, .04); box(-1.45, .5, 1.24, 1.2, 1.2, .1, SKY, .03)
    for i in range(10): cyl(2.45 + .03 * math.sin(i * 2.3), -.1, i * .37, .85, .33, WHITE if i < 6 else GOLD, .05, metal=0 if i < 6 else .3, rough=.4)
    person(.55, -1.85, RED, 1.15); return view((.4, 0, 1.45), 8.6, el=26)
def origin(A):  # fruit at the border, and the certificate it needs
    crate(-1.1, 0, 3.2, 2.0, 1.05, .08)
    for i, (a, b, z) in enumerate([(-2.2, -.4, .6), (-1.4, -.5, .6), (-.6, -.4, .6), (.1, -.25, .6), (-2.2, .4, .6), (-1.4, .4, .6), (-.6, .5, .6), (0, .5, .62), (-1.8, 0, 1.15), (-1.0, 0, 1.15), (-.25, .1, 1.1)]): apple(a, b, z, .44, RED if i % 4 else '#8DBB3C')
    apple(-2.6, -1.9, 0, .44); apple(-1.7, -2.0, 0, .4, '#8DBB3C'); sheet(2.1, .1, 0, 2.2, 3.1, 5, RED, -.12); return view((.1, 0, 1.35), 8.4)
def tenlakh(A):  # one payment under the line, one over it, which needs a form
    for x in (-2.9, .55): cyl(x, .1, 0, .07, 2.35, WHITE, .01)
    box(-1.17, .1, 2.0, 3.6, .1, .14, RED, .02); coins(-1.75, .1, 11, .62); coins(-.35, .1, 34, .62, seed=5); sheet(2.1, .25, 0, 2.0, 2.9, 5, GOLD, -.1); person(-1.75, -1.6, GOLD, 1.1); person(1.0, -1.7, RED, 1.1); return view((-.1, 0, 1.5), 8.4)
def citygap(A):  # jobless rate of young women: 25.1% in towns, 13.9% in villages, to scale from zero
    for x, v, c, t in ((-.95, 25.1, RED, '25%'), (1.35, 13.9, WHITE, '14%')): h = v * .1; box(x, -.6, 0, 1.6, 1.5, h, c, .04); text(t, x, -1.37, .5, .7, WHITE if c == RED else INK, (math.pi / 2, 0, 0), .012); person(x, -.6, GOLD if c == RED else BLUE, 1.35, h)
    tower(-3.0, 1.0, 1.2, 1.1, 8, WHITE, BLUE); tower(-1.6, 1.7, 1.1, 1.0, 6, GOLD, WHITE); house(3.2, .6, 0, 1.5, WHITE, GREEN, INK); L.tree(2.6, 1.9, 1.3); return view((.05, 0, 1.95), 9.0, az=-68, el=20)
def retained(A):  # what must stay in a provident fund account: 25% before, 10% now, to scale
    for x, n in ((-1.35, 25), (1.35, 10)):
        cyl(x, .2, 0, 1.12, .12, INK, .02); H = 3.6
        for i in range(n): cyl(x + .03 * math.sin(i * 2.1), .2 + .03 * math.cos(i * 3), .12 + i * H / 100 * 1.0, .88, H / 100 * .86, GOLD, .008, metal=.3, rough=.4)
        cyl(x, .2, .12, 1.0, H, '#F4FAFF', .02, rough=.03, glass=.97); tor(x, .2, .12 + H, 1.0, .06, WHITE, (0, 0, 0))
        text(f'{n}%', x + .12, -1.0, 1.75, .8, INK, (math.pi / 2, 0, 0), .02)
    person(3.0, -1.0, BLUE, 1.2); coins(-3.0, -1.2, 5, .42); return view((0, 0, 1.75), 8.6, az=-70, el=20)
def casks(A):  # casks of whisky held under chain until the duty is settled
    for x, z in ((-1.95, 0), (-.25, 0), (1.45, 0), (-1.1, 1.4), (.6, 1.4)): cask(x, .4, z, .82, 2.0)
    box(-.25, .4, -.0, 5.3, .3, .12, INK, .02)
    for i in range(17): tor(-3.0 + i * .34, -.85 - .06 * math.sin(i), 1.62 - .55 * math.sin(math.pi * i / 16) , .2, .055, GREY, (math.pi / 2 if i % 2 else 0, 0, 0))
    box(-.25, -1.12, .35, .85, .3, .72, GOLD, .08); tor(-.25, -1.05, 1.05, .28, .07, WHITE); upright(cyl(0, 0, 0, .09, .06, INK, 0), -.25, -1.28, .75)
    coins(2.7, -1.2, 9, .46); coins(3.3, -.5, 19, .46, seed=5); return view((.1, 0, 1.35), 8.6)
def remedy(A):  # a complaint goes in at the top; what matters is the wage that comes out
    box(-1.1, .3, 0, 2.3, 1.5, 2.5, BLUE, .08); box(-1.1, .3, 2.5, 2.5, 1.7, .18, WHITE, .04); box(-1.1, -.47, 1.85, 1.4, .05, .16, INK, .01)
    o = sheet(-1.1, -.5, 1.9, 1.05, 1.2, 4, None); box(-1.1, -.5, .2, 1.3, .1, .6, INK, .02); box(-1.1, -.95, 0, 1.6, .9, .14, WHITE, .03); coins(-1.35, -.98, 3, .3); 
    person(1.0, -1.1, RED, 1.35); person(1.9, -.5, GOLD, 1.35); o = ball(2.5, 1.5, 0, 1.0, '#8A5A33', rough=.95); o.scale = (1.2, 1, .62); o.location.z = .1; spade(2.55, 1.3, .55, 1.0, 0, .12); return view((.1, 0, 1.45), 8.2)
def shelter(A):  # the price of a fertiliser bag, kept dry; the bag still has to reach the field
    sack(-1.55, .5, WHITE, 1.35, GREEN, .1); sack(-.25, .5, WHITE, 1.35, GREEN, -.08); sack(-.95, -.55, WHITE, 1.35, GREEN, .02); umbrella(-.85, .35, 0, 2.35, RED, 3.9)
    for i in range(5): box(2.65, 1.7 - i * .72, 0, 2.0, .36, .15, '#8A5A33', .05); [cyl(1.9 + j * .4, 1.7 - i * .72, .13, .1, .4, '#2FA866' if (i + j) % 2 else '#1E9A5A', 0, r2=.01) for j in range(5)]
    return view((.45, 0, 1.75), 8.8, el=22)
def exits(A):  # one year's IPO money: 42.4% reached companies, 57.6% went to selling shareholders, to scale
    wedge(0, 0, 0, .788, 1.212, 2.7, .6, BLUE, .16); wedge(0, 0, 0, .212, .788, 2.7, .6, WHITE, .16); text('42%', -1.0, .95, .61, .8, WHITE, (0, 0, 0), .01); text('58%', -.75, -1.6, .61, .95, INK, (0, 0, 0), .01)
    box(.75, 1.35, .6, 1.3, .8, .8, WHITE, .03); [cyl(.45 + k * .5, 1.4, 1.4, .13, .8, RED, .01) for k in (0, 1)]; person(1.0, -1.0, RED, 1.25, .6); box(1.65, -1.1, .6, .6, .22, .42, INK, .04); tor(1.65, -1.1, 1.02, .12, .03, INK)
    return view((0, 0, .75), 8.0, el=40, az=-84)
def twocrops(A):  # more potatoes than expected, fewer onions
    import random; R = random.Random(4); crate(-1.35, .2, 3.0, 2.1, 1.0, .06)
    for z, n, w in ((.6, 5, 2.4), (1.05, 4, 1.9), (1.5, 3, 1.2), (1.95, 2, .5)):
        for i in range(n):
            for j in range(3 if z < 1.5 else 2): potato(-1.35 - w / 2 + w * i / max(1, n - 1), -.45 + j * .6 + .05 * i, z, .4 + .05 * R.random(), i * 1.3 + j)
    potato(-2.9, -1.7, 0, .42, 1); potato(-2.0, -1.95, 0, .38, 2); crate(2.0, .2, 2.2, 2.0, 1.0, -.08); onion(1.6, .1, .25, .45); onion(2.45, .3, .25, .45); onion(1.3, -1.8, 0, .45); return view((.15, 0, 1.3), 8.4, el=28)
def threetargets(A):  # share of the full target reached: investment 76%, sales 64%, jobs 28%, to scale from zero
    for i, (v, c) in enumerate(((76, WHITE), (64, WHITE), (28, RED))):
        x = (i - 1) * 2.2; h = v * .034; box(x, 0, 0, 1.6, 1.4, h, c, .04); text(f'{v}%', x, -.71, .42, .56, INK if c == WHITE else WHITE, (math.pi / 2, 0, 0), .012)
        if i == 0: box(x, .1, h, 1.1, .8, .5, BLUE, .02); [cyl(x - .25 + k * .5, .1, h + .5, .1, .55, INK, .01) for k in (0, 1)]
        if i == 1: box(x - .25, 0, h, .6, .6, .55, '#D9A066', .03); box(x + .35, .1, h, .5, .5, .45, '#D9A066', .03)
        if i == 2: person(x, 0, GOLD, 1.3, h)
    for x in (-3.35, 3.35): cyl(x, .95, 0, .07, 3.6, INK, .01)
    box(0, .95, 3.4 - .06, 6.8, .1, .12, INK, .01); return view((.05, 0, 1.75), 8.8, az=-72, el=18)
# </nov1>

# <nov2>
def lens(x, y, z, r, rot=0):  # a magnifying glass, upright
    def f():
        tor(0, 0, 0, r, r * .11, INK); upright(cyl(0, 0, 0, r * .95, .05, '#EAF6FF', .01, rough=.02, glass=.96), 0, 0, 0); a = math.radians(-50); rod((r * 1.05 * math.cos(a), 0, r * 1.05 * math.sin(a)), (r * 2.3 * math.cos(a), 0, r * 2.3 * math.sin(a)), r * .14, RED)
    return group(f, (x, y, z), rot)

def squeeze(A):  # one month in the factories: input prices up 1.98%, selling prices up 0.63%, to scale: ten coins for each per cent
    box(0, 0, 0, 7.4, 1.3, .45, INK, .06); [upright(cyl(0, 0, 0, .13, .06, GREY, .01), -3.3 + i * .6, -.67, .22) for i in range(12)]
    box(0, .15, .45, 2.3, 1.7, 2.5, WHITE, .06); box(0, -.71, 1.75, 1.5, .05, .62, SKY, .02); box(-1.17, .1, .5, .05, 1.1, 1.9, DARK, 0); box(1.17, .1, .5, .05, 1.1, .9, DARK, 0)
    cyl(-.55, .4, 2.95, .2, 1.0, RED, .02); cyl(.35, .4, 2.95, .2, .7, RED, .02)
    for x, n, c in ((-2.5, 20, RED), (2.5, 6, GOLD)):
        for i in range(n): cyl(x + .02 * math.sin(i * 2), -.05, .45 + i * .115, .52, .108, c, .012)
    return view((0, 0, 1.6), 8.8)
def hurdles(A):  # extra US duty in the order of July 2025, to scale from zero: India 25%, Bangladesh and Vietnam 20%, Pakistan 19%
    for i, (v, c) in enumerate(((25, RED), (20, WHITE), (19, WHITE))):
        x = (i - 1) * 2.45; h = v * .11
        for d in (-.92, .92): box(x + d, 0, 0, .13, .13, h, INK, .01); box(x + d, -.35, 0, .16, 1.1, .1, INK, .01)
        box(x, -.02, h - .62, 2.06, .1, .62, c, .02); text(f'{v}%', x, -.085, h - .31, .5, WHITE if c == RED else INK, (math.pi / 2, 0, 0), .01)
        box(x, -2.0, 0, .85, .8, .72, '#D9A066', .03); box(x, -2.0, .005, .18, .82, .725, '#F3E3CC', .03)
    return view((0, -.5, 1.15), 9.0, az=-70, el=22)
def cushioned(A):  # a rupee resting on a cushion of deposited dollars
    box(0, .2, 0, 4.6, 2.9, 1.25, RED, .55); box(0, .2, 1.05, 3.9, 2.4, .95, WHITE, .42)
    for a in (-1, 1):
        for b in (-1, 1): ball(a * 2.2, .2 + b * 1.35, .42, .17, GOLD)
    coin(0, .2, 1.85, 1.2, '₹', rot=.08); [coins(x, y, n, .42, c=WHITE, seed=n) for x, y, n in ((-3.0, -1.0, 5), (2.75, -1.6, 7), (3.3, -.7, 12))]; return view((.1, 0, 1.75), 8.8)
def falling(A):  # a falling rupee, and three who may have to hold it up: the driver, the oil company, the government
    box(0, .3, 1.93, 5.4, 1.9, .18, WHITE, .04)
    for x, c in ((-1.8, BLUE), (0, GREEN), (1.8, ORANGE)): person(x, .1, c, 1.62)
    P = coin(0, 0, 0, 1.2, '₹'); P.rotation_euler = (0, .38, 0); P.location = (-.35, .3, 2.17)
    L.car(-2.3, -1.9, RED, .62); cyl(.2, -1.9, 0, .4, .95, INK, .03); [cyl(.2, -1.9, q, .43, .06, GREY, .01) for q in (.05, .45, .85)]; group(lambda: bank(2.2, WHITE, BLUE, 4), (2.5, -1.7, 0), 0, .5); return view((.1, 0, 1.85), 8.8)
def longbill(A):  # a tree that kept growing, and the bill for the year
    n = 26; pts = []
    for i in range(n + 1): t = i / n; pts.append((0, -.1 - 2.3 * max(0, (t - .55) / .45), 3.6 * (1 - t / .5)) if t < .5 else (0, -.12 - 2.5 * (t - .5) / .5, .05 + .12 * abs(math.sin((t - .5) * 12))))
    V = [(x, y, z) for x in (-2.1, .1) for _, y, z in pts]; k = n + 1; o = poly(V, [(i, i + 1, i + 1 + k, i + k) for i in range(n)], WHITE, 0); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .05
    for i in range(6): box(-1.35, -.16, 3.0 - i * .42, .95, .04, .12, GREY, 0); box(-.3, -.16, 3.0 - i * .42, .45, .04, .12, INK if i != 2 else RED, 0)
    box(-1, .02, 0, 2.5, .18, 3.75, INK, .04); L.tree(1.9, .5, 2.7); person(.75, -1.6, RED, 1.15); person(1.65, -1.95, GOLD, 1.15); person(2.55, -1.5, BLUE, 1.15); return view((.2, 0, 1.7), 8.6)
def shortbridge(A):  # the capital budget as a bridge: 95.4% of it was spent, so 4.6% of the length is missing, to scale
    W = 7.4; a = -W / 2; cut = a + W * .70; gap = W * .046
    for x0, x1, c in ((a, cut, WHITE), (cut + gap, W / 2, WHITE)): box((x0 + x1) / 2, 0, 1.75, x1 - x0, 1.7, .32, c, .02); box((x0 + x1) / 2, 0, 2.07, x1 - x0, 1.3, .03, INK, 0); [box((x0 + x1) / 2, s * .78, 2.07, x1 - x0, .08, .24, RED, .01) for s in (-1, 1)]
    for x in (-3.2, -1.1, 1.0, 2.9): box(x, 0, 0, .5, 1.3, 1.75, GREY, .04)
    group(lambda: L.car(0, 0, GOLD, .62), (-.6, 0, 2.1)); group(lambda: L.car(0, 0, SKY, .62), (-2.6, 0, 2.1)); coins(cut + gap / 2, -1.9, 5, .42); return view((0, 0, 1.45), 8.8, el=22)
def rulebook(A):  # the rules are written; the helmet is the person they are for
    for i, (w, c, r) in enumerate(((3.6, BLUE, .03), (3.3, WHITE, -.06))): box(-.5, .2, i * .75, w, 2.5, .7, c, .06, rot=r); box(-.42, .14, i * .75 + .1, w + .02, 2.5, .5, '#EDE7DA' if c == BLUE else GREY, .02, rot=r)
    def dome():
        n, m = 40, 10; v = [(1.12 * math.cos(e) * math.cos(t), math.cos(e) * math.sin(t), .95 * math.sin(e)) for e in (math.pi / 2 * j / m for j in range(m + 1)) for t in (2 * math.pi * i / n for i in range(n))]
        o = poly(v, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)], RED, 0, rough=.3); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
        cyl(0, -.12, 0, 1.36, .09, RED, .04, rough=.3); 
        for k in (-1, 0, 1): q = math.sqrt(1 - (k * .36 / 1.12) ** 2) + .045; o = ball(0, 0, 0, 1, '#C4221B', rough=.3); o.scale = (.07, q, .95 * q); o.location = (k * .36, 0, 0)
    group(dome, (-.55, .15, 1.45), -.15, 1.12); person(2.2, -.6, WHITE, 1.35); person(3.0, .1, BLUE, 1.35); sheet(2.6, 1.2, 0, 1.7, 2.6, 5, RED, -.12); return view((.1, 0, 1.35), 8.4)
def latefigures(A):  # a release date moved a week, so that the accounts could arrive
    def cal():
        box(0, 0, 0, 3.5, .3, 3.5, WHITE, .06); box(0, -.17, 2.75, 3.5, .06, .75, BLUE, .02); [cyl(k, -.02, 3.35, .09, .35, INK, .01) for k in (-1.0, 1.0)]
        for r in range(4):
            for c in range(7): q = r * 7 + c; box(-1.38 + c * .46, -.17, 2.2 - r * .58, .34, .05, .4, RED if q == 24 else GOLD if q == 17 else GREY, .02)
    group(cal, (-1.35, .3, 0), .1); L.clock(1.9, .6, 1.5, 1.3, 11, 50); box(1.9, .6, 0, 1.3, .7, .28, INK, .04)
    for i in range(5): box(.9 + .05 * (i % 2), -1.7, i * .1, 1.3, .95, .08, WHITE if i % 2 else GREY, .01, rot=.1 * math.sin(i * 2))
    person(2.4, -1.6, GOLD, 1.15); return view((.05, 0, 1.65), 8.4)
def inspected(A):  # a shipment under examination
    for x, y, z, r in ((-1.5, .7, 0, .06), (.2, .9, 0, -.05), (-.7, .8, 1.35, .04)): box(x, y, z, 1.45, 1.35, 1.3, '#D9A066', .03, rot=r); box(x, y, z + .005, .3, 1.37, 1.3, '#F3E3CC', .03, rot=r)
    lens(.75, -1.0, 2.35, 1.05, -.05); sheet(2.75, .5, 0, 1.6, 2.3, 5, RED, -.12); return view((.3, 0, 1.55), 8.2)
def onhold(A):  # the policy rate on pause; loan rates still moving beside it
    for x in (-2.75, -1.6): box(x, .4, .3, .75, .8, 3.2, RED, .08)
    box(-2.18, .4, 0, 2.6, 1.4, .3, WHITE, .05)
    for i, h in enumerate((1.5, 1.05, .6)): x = .35 + i * 1.35; box(x, .2, 0, 1.25, 1.5, h, WHITE, .04); house(x, .2, h, .82, GOLD if i == 1 else WHITE, INK if i == 1 else BLUE, RED if i == 1 else INK)
    coins(-.7, -1.7, 4, .42); coins(.3, -1.8, 8, .42, seed=5); return view((.1, 0, 1.6), 8.6)
def pricetwo(A):  # after the tax cut: dearer cars and machines got cheaper, groceries often did not
    box(-1.9, .1, 0, 3.4, 2.4, .5, WHITE, .05); group(lambda: L.car(0, 0, BLUE, 1.05), (-1.9, .1, .5)); L.arrow(-1.9, .35, 2.55, .62, GREEN, True)
    box(1.95, .1, 0, 3.2, 2.4, .5, WHITE, .05)
    def basket(): crate(0, 0, 2.2, 1.5, .85, 0); [f(a, b, .6, .4) for f, a, b in ((tomato, -.7, -.3), (onion, 0, -.3), (tomato, .7, -.25), (onion, -.5, .35), (tomato, .3, .35))]; box(.75, .4, .3, .5, .4, 1.1, GOLD, .04)
    group(basket, (1.95, .1, .5)); L.arrow(1.95, .6, 2.75, .62, RED); return view((0, 0, 1.6), 8.8)
# </nov2>

# <nov3>
def pipe(pts, r=.22, c=GREY):  # a run of pipe through the points
    for a, b in zip(pts, pts[1:]): rod(a, b, r, c)
    for p in pts: ball(p[0], p[1], p[2] - r * 1.12, r * 1.12, c)
def field(x, y, rows, cols, gap=.62, step=.4):
    for i in range(rows): box(x, y - i * gap, 0, cols * step + .2, .32, .14, '#8A5A33', .04); [cyl(x + (j - (cols - 1) / 2) * step, y - i * gap, .12, .1, .42, '#2FA866' if (i + j) % 2 else '#1E9A5A', 0, r2=.01) for j in range(cols)]
def cargo(x, y, z, s, rot=0): box(x, y, z, s, s, s * .92, '#D9A066', .03, rot=rot); box(x, y, z + .005, s * .2, s * 1.02, s * .92, '#F3E3CC', .03, rot=rot)

def goodsgap(A):  # October's goods trade, to scale from zero: exports $49.5 billion, imports $89.4 billion; a full container is $10 billion
    for x, v, cs in ((-1.75, 49.47, (WHITE, SKY, WHITE, SKY, WHITE)), (1.75, 89.35, (RED, GOLD, RED, GOLD, RED, GOLD, RED, GOLD, RED))):
        z = 0
        for i, c in enumerate(cs): f = min(1, v / 10 - i); P = container(x, .2, z, c, 0, 2.7); P.scale = (1, 1.25, .5 * f); z += .54 * f
    person(-.25, -1.6, GOLD, 1.0); return view((0, 0, 2.2), 8.8, el=18)
def passedon(A):  # one loan, passed on: a bank, the lender it funds, and the family that finally owes it
    group(lambda: bank(2.6, WHITE, BLUE, 4), (-2.55, .9, 0), .05, .9)
    box(.55, .6, 0, 1.6, 1.3, 1.5, WHITE, .04); box(.55, -.07, .55, 1.0, .05, .6, DARK, .01); [box(-.14 + i * .276, -.3, 1.45, .276, .8, .1, GREEN if i % 2 == 0 else WHITE, .01) for i in range(6)]
    L.car(3.0, .1, RED, .72); person(2.75, -1.25, GOLD, 1.0); coins(-1.0, -.9, 10, .4); coins(1.55, -1.3, 10, .4, seed=6); return view((.15, 0, 1.2), 8.8, el=26)
def pastsix(A):  # inflation: 5.54% in September, 6.09% in October, to scale from zero, and the RBI's 6% limit as a sheet of glass
    k = .52
    for x, v, c, t in ((-1.25, 5.54, WHITE, 'Sep'), (1.25, 6.09, RED, 'Oct')): box(x, 0, 0, 1.5, 1.4, v * k, c, .03); text(t, x, -.71, .5, .62, INK if c == WHITE else WHITE, (math.pi / 2, 0, 0), .01)
    box(0, 0, 6 * k, 6.2, 3.0, .03, '#D8ECFF', .005, rough=.02, glass=.9); [cyl(a * 3.0, b * 1.4, 0, .05, 6 * k, INK, 0) for a in (-1, 1) for b in (-1, 1)]
    onion(1.0, -.1, 6.09 * k, .42); onion(1.65, .25, 6.09 * k, .36); tomato(-1.2, -1.95, 0, .36); return view((0, 0, 1.75), 8.6, el=17)
def onebag(A):  # the one bag with a fixed price draws the queue
    cyl(-1.9, .7, 0, 1.0, .4, RED, .04); 
    group(lambda: sack(0, 0, WHITE, 1.25, GREEN), (-1.9, .7, .4), .08)
    for i in range(3): sack(.35 + i * 1.25, 1.35, '#E6D2B0', 1.0, BLUE, .06 * (i - 1))
    for i in range(7): person(-1.35 + i * .78, -.75 - .1 * i + .25 * math.sin(i), (GOLD, WHITE, BLUE)[i % 3], 1.05)
    return view((.25, 0, 1.05), 8.4)
def kepthome(A):  # used batteries and the powder from them, kept behind a closed bar
    bpy.ops.mesh.primitive_cone_add(radius1=1.45, radius2=.12, depth=1.35, vertices=64, location=(-1.7, .9, .67)); done(bpy.context.object, '#14171C', .08, True, rough=.95)
    def cell(c): cyl(0, 0, 0, .34, 1.15, c, .04); cyl(0, 0, .85, .345, .22, GOLD, .01); cyl(0, 0, 1.15, .13, .12, GREY, .02)
    for x, y, c in ((.35, 1.0, RED), (1.1, 1.25, BLUE), (1.8, .95, WHITE), (.75, .35, BLUE), (1.5, .3, RED)): group(lambda: cell(c), (x, y, 0))
    for x in (-3.2, 3.2): box(x, -1.35, 0, .4, .4, 1.5, INK, .03)
    for i in range(11): box(-2.75 + i * .55, -1.35, .95, .55, .16, .3, RED if i % 2 == 0 else WHITE, .01)
    return view((.05, 0, .95), 8.4, el=24)
def threechecks(A):  # three questions at the border: what is it, where was it made, what is it worth
    box(0, -1.35, 0, 7.6, 1.2, .35, INK, .05)
    for i in range(3): cargo(-2.5 + i * 2.5, -1.35, .35, .85)
    for i in range(3): x = -2.5 + i * 2.5; box(x, .7, 0, 1.9, 1.3, .9, WHITE, .05)
    lens(-2.65, .6, 2.0, .62); cyl(0, .7, .9, .42, .1, INK, .02); globe(0, .7, 1.0, .68); coin(2.5, .7, .9, .72, '₹', rot=0); return view((.05, 0, 1.3), 9.0, el=24)
def deskfield(A):  # most of the new work was in the fields; the desk is still the smaller part
    field(-1.3, 1.9, 5, 9, .75, .46)
    for x, y, c in ((-2.9, .75, RED), (-1.7, .05, WHITE), (-.5, .75, BLUE), (-2.3, -.75, WHITE)): person(x, y, c, 1.2); spade(x + .42, y - .05, 0, .52, 0, .1)
    def desk(): box(0, 0, .95, 1.9, .95, .1, WHITE, .03); [box(a * .85, b * .38, 0, .1, .1, .95, INK, .01) for a in (-1, 1) for b in (-1, 1)]; box(-.1, .1, 1.05, .5, .3, .05, GREY, .01); box(-.1, .12, 1.1, .95, .07, .62, INK, .02); box(-.1, .08, 1.16, .84, .02, .5, SKY, 0)
    group(desk, (2.4, -.7, 0), -.05); L.chair(2.4, .4, RED, 1.35); person(2.4, .35, GOLD, 1.15, .66); return view((.15, 0, 1.0), 8.8, el=28)
def nutrients(A):  # what fields get, in 2023-24: 10.9 parts nitrogen and 4.4 phosphate for each part of potash, to scale from zero
    for x, v, c, t in ((-2.1, 10.9, RED, 'N'), (0, 4.4, WHITE, 'P'), (2.1, 1.0, GOLD, 'K')):
        h = v * .36; box(x, .3, 0, 1.55, 1.35, h, c, .04)
        if v > 2: text(t, x, -.385, .75, 1.0, WHITE if c == RED else INK, (math.pi / 2, 0, 0), .012)
        else: text(t, x, .3, h + .01, .8, INK, (0, 0, 0), .012)
    for i in range(2): box(0, -1.35 - i * .7, 0, 6.6, .34, .14, '#8A5A33', .04); [cyl(-3.0 + j * .5, -1.35 - i * .7, .12, .11, .46, '#2FA866', 0, r2=.01) for j in range(13)]
    return view((.05, 0, 1.7), 9.0, el=22)
def brokenpipe(A):  # money pledged at one end, a village at the other, and a missing length between them
    cyl(-2.6, .5, 0, 1.05, 2.3, BLUE, .06); cyl(-2.6, .5, 2.3, 1.12, .14, WHITE, .03); [cyl(-2.6 + a, .5 + b, 2.42, .3, .1, GOLD, .02, metal=.3) for a, b in ((0, .42), (.5, -.2), (-.45, -.25))]
    pipe([(-1.6, .3, .55), (-.35, .3, .55)], .24); pipe([(.95, .3, .55), (1.75, .3, .55)], .24); [group(lambda: upright(cyl(0, 0, 0, .36, .16, RED, .02), 0, 0, 0), (x, .3, .55), math.pi / 2) for x in (-.32, .92)]
    house(2.6, .5, 0, 1.4, WHITE, RED, INK); house(3.3, -1.0, 0, 1.0, WHITE, GREEN, INK); L.tree(1.75, 1.8, 1.2); person(1.7, -1.35, GOLD, 1.0); person(2.25, -1.75, BLUE, 1.0); rod((-.15, -1.3, .24), (1.05, -1.6, .24), .24, GREY); return view((.2, 0, 1.2), 8.8, el=25)
def evening(A):  # stored power for the hours that need it
    def f():
        box(0, 0, 0, 2.2, 1.4, 3.1, INK, .14); box(0, 0, 3.1, .9, .6, .28, GREY, .04)
        for i in range(4): box(0, -.71, .32 + i * .68, 1.7, .05, .5, '#2FC57F' if i < 3 else DARK, .03)
    group(f, (-2.0, .5, 0), .08); L.clock(.65, .9, 1.35, 1.2, 7, 0); box(.65, .9, 0, 1.2, .6, .25, INK, .04)
    h = house(2.75, .2, 0, 1.35, WHITE, BLUE, INK); pipe([(-.85, -1.0, .07), (1.2, -1.3, .07), (2.1, -.55, .07)], .06, GREEN); cyl(3.55, -1.3, 0, .06, 1.5, INK, 0); ball(3.55, -1.3, 1.4, .26, '#FFE27A', rough=.2); return view((.2, 0, 1.6), 8.6)
def moonorders(A):  # orders placed, as solid boxes; the rest of the ceiling is only room for more
    ball(2.15, 1.6, 1.0, 1.35, GREY, rough=.95); o = Vector((2.15, 1.6, 2.35))
    for d, q in (((-.5, -1, .35), .3), ((.35, -1, -.1), .36), ((-.05, -1, .75), .2), ((-.75, -1, -.45), .22), ((.75, -1, .55), .18)): d = Vector(d).normalized(); tor(*(o + d * 1.33), q, .055, '#AEB7C4', d.to_track_quat('Z', 'Y').to_euler())
    k = 0
    for r in range(3):
        for i in range(4 - r):
            x = -.75 + (i - (3 - r) / 2) * 1.12; z = r * 1.0
            if k < 2: cargo(x, -.3, z, .95)
            else: box(x, -.3, z, .95, .95, .92, '#EAF4FF', .03, rough=.02, glass=.95)
            k += 1
    return view((.15, 0, 1.6), 8.6, el=20)
def fivedays(A):  # the same money, paid on the 5th instead of the 10th
    for i in range(6): x = -2.9 + i * 1.16; box(x, -.75, 0, 1.06, 1.3, .34, RED if i == 0 else WHITE, .03); text(str(5 + i), x, -1.41, .16, .4, WHITE if i == 0 else INK, (math.pi / 2, 0, 0), .008)
    for j in range(16): cyl(-2.9 + .02 * math.sin(j * 2), -.65, .34 + j * .1, .43, .094, GOLD, .012, metal=.35, rough=.35)
    tor(2.9, -.65, .36, .36, .045, GREY, (0, 0, 0))
    for x, r in ((-1.9, BLUE), (.1, GOLD), (2.1, RED)): group(lambda: bank(2.4, WHITE, r, 4), (x, 1.35, 0), 0, .68)
    return view((0, 0, 1.1), 8.8, el=27)
def twolanders(A):  # two different designs for the same job
    for x, r in ((-1.8, .0), (1.8, .0)): cyl(x, .2, 0, 1.45, .22, GREY, .05)
    def tall(): cyl(0, 0, .75, .55, 2.6, WHITE, .04); cyl(0, 0, 3.35, .55, .95, WHITE, 0, r2=.06); cyl(0, 0, 1.4, .56, .2, INK, .01); upright(cyl(0, 0, 0, .22, .1, SKY, .01), 0, -.53, 2.8); [rod((.4 * math.cos(t), .4 * math.sin(t), 1.0), (1.0 * math.cos(t), 1.0 * math.sin(t), .05), .07, INK) for t in (k * math.pi / 2 + .6 for k in range(4))]; cyl(0, 0, .45, .4, .32, INK, .02, r2=.25)
    def squat(): cyl(0, 0, .75, .95, .8, GOLD, .05, n=8, metal=.3, rough=.4); cyl(0, 0, 1.55, .7, .95, BLUE, .06); ball(0, 0, 2.05, .62, BLUE); upright(cyl(0, 0, 0, .24, .1, SKY, .01), 0, -.68, 2.05); [(rod((.7 * math.cos(t), .7 * math.sin(t), 1.1), (1.25 * math.cos(t), 1.25 * math.sin(t), .05), .07, INK), cyl(1.25 * math.cos(t), 1.25 * math.sin(t), 0, .18, .06, INK, .01)) for t in (k * math.pi / 2 + .6 for k in range(4))]; cyl(0, 0, .42, .5, .34, INK, .02, r2=.3)
    group(tall, (-1.8, .2, .22)); group(squat, (1.8, .2, .22)); return view((0, 0, 2.0), 8.6, el=18)
def satellite(A):  # a clinic beyond the cables, and the dish that reaches it
    def sat():
        box(0, 0, -.35, .75, .7, .8, GOLD, .04, metal=.3, rough=.4)
        for k in (-1, 1): rod((k * .3, 0, .05), (k * .75, 0, .05), .04, INK); [box(k * (1.05 + i * .62), 0, -.3, .57, .05, .75, BLUE, .01) for i in range(2)]
        cyl(0, -.1, -.6, .08, .3, INK, 0); cyl(0, -.1, -.78, .34, .16, WHITE, .01, r2=.1)
    P = group(sat, (-1.1, .2, 3.75), .1); P.rotation_euler = (.1, .28, .1)
    for x, y, r, c in ((-2.5, 1.7, 1.5, GREEN), (-.6, 2.4, 1.9, '#1E9A5A')): o = ball(x, y, 0, r, c, rough=.9); o.scale = (1.2, 1, .75); o.location.z = 0
    house(.95, .3, 0, 1.75, WHITE, RED, INK)
    def dish(): cyl(0, 0, 0, .07, .75, INK, 0); o = cyl(0, 0, 0, .15, .32, WHITE, .01, r2=.62); o.rotation_euler = (0, -.75, 0); o.location = (-.12, 0, .95); rod((-.1, 0, .95), (-.55, 0, 1.4), .025, INK); ball(-.55, 0, 1.33, .07, RED)
    group(dish, (3.3, -1.0, 0), .15, 1.3); person(-.1, -1.5, GOLD, 1.0); person(-.8, -1.2, BLUE, 1.0); return view((.2, 0, 2.05), 9.0, el=18)
def manysources(A):  # a refinery that can switch: three sources of ore, one of them cut off
    for i, (x, c) in enumerate(((-2.75, '#2FA3A8'), (-.95, RED), (.85, '#8E6FD8'))):
        for a, b, r in ((-.32, .1, .42), (.3, .15, .38), (0, -.3, .36), (.02, .05, .3)): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(x + a, -1.25 + b, r * .8 + (.5 if r == .3 else 0)), rotation=(a * 9, b * 7, i)); done(bpy.context.object, c, .02, rough=.35)
        pipe([(x, -.55, .35), (x, .35, .35), (x, .35, .9)], .14, GREY if i != 1 else DARK)
    for s in (-1, 1): P = box(0, 0, 0, 1.1, .12, .2, RED, .02); P.location = (-.95, -.62, .75); P.rotation_euler = (0, s * math.pi / 4, 0)
    box(-.95, .9, .6, 4.9, 1.3, .8, WHITE, .05); [cyl(-2.5 + i * 1.55, 1.0, 1.4, .55, 1.5, (WHITE, GREY, WHITE)[i], .06) for i in range(3)]; [cyl(-2.5 + i * 1.55, 1.0, 2.6, .56, .12, BLUE, .01) for i in range(3)]; pipe([(1.5, .8, 1.0), (2.6, .8, 1.0), (2.6, .2, 1.0), (2.6, .2, .5)], .14)
    for i in range(3): box(2.25 + i * .42, -.9 - i * .1, 0, .34, .5, 1.0, INK, .04); box(2.25 + i * .42, -1.16 - i * .1, .15, .24, .03, .55, '#2FC57F', .01); box(2.25 + i * .42, -.9 - i * .1, 1.0, .14, .2, .08, GREY, .01)
    return view((.1, 0, 1.25), 8.8, el=24)
def hourglass(A):  # what matters is not the size of the debt but when each payment falls due
    def f():
        for z in (0, 3.55): cyl(0, 0, z, 1.35, .24, INK, .05)
        for k in range(3): t = k * 2.094 + .5; cyl(1.15 * math.cos(t), 1.15 * math.sin(t), .24, .07, 3.31, RED, 0)
        cyl(0, 0, .28, .98, 1.55, '#F4FAFF', .04, r2=.13, rough=.02, glass=.97); cyl(0, 0, 1.9, .13, 1.6, '#F4FAFF', .04, r2=.98, rough=.02, glass=.97)
        for i in range(5): cyl(.03 * math.sin(i * 2), .02, .33 + i * .12, .74 - i * .06, .11, GOLD, .012, metal=.3, rough=.4)
        for i in range(6): cyl(.02 * math.sin(i), .02, 2.3 + i * .12, .28 + i * .065, .11, GOLD, .012, metal=.3, rough=.4)
        for i in range(3): cyl(0, 0, 1.15 + i * .33, .09, .05, GOLD, .01, metal=.3)
    group(f, (-1.35, .3, 0)); group(lambda: bank(2.6, WHITE, BLUE, 4), (1.95, .7, 0), -.03, .85); [coins(.7 + i * .95, -1.6 + .1 * i, n, .42, seed=i) for i, n in enumerate((8, 3, 12))]; return view((.1, 0, 1.75), 8.6)
def seawall(A):  # about $30 billion a year reaches poorer countries for protection against a need of about $305 billion: one panel in ten, to scale
    n, m = 90, 24; X = lambda i: -3.85 + 7.7 * i / n; Y = lambda j: -2.75 + 2.1 * j / m; Z = lambda i, j: .42 + .13 * math.sin(X(i) * 1.9 + Y(j) * 2.4) + .06 * math.sin(X(i) * 3.7 - Y(j) * 3)
    v = [(X(i), Y(j), Z(i, j)) for j in range(m + 1) for i in range(n + 1)]; k = n + 1; o = poly(v, [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(m) for i in range(n)], '#2F7FE0', 0, rough=.12); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    e = [(X(i), Y(0), Z(i, 0)) for i in range(n + 1)]; poly(e + [(x, y, 0) for x, y, _ in e], [(i, i + k, i + k + 1, i + 1) for i in range(n)], '#2F7FE0', 0, rough=.3); e = [(X(n), Y(j), Z(n, j)) for j in range(m + 1)]; q = m + 1; poly(e + [(x, y, 0) for x, y, _ in e], [(j, j + q, j + q + 1, j + 1) for j in range(m)], '#2F7FE0', 0, rough=.3)
    for i in range(10):
        x = -3.42 + i * .76
        if i == 0: box(x, -.45, 0, .7, .3, 1.5, WHITE, .03)
        else: box(x, -.45, 0, .7, .3, 1.5, '#EAF4FF', .02, rough=.02, glass=.93)
    for x, y, s, r in ((-2.5, 1.0, 1.25, RED), (-.6, 1.3, 1.35, BLUE), (1.4, 1.0, 1.25, GREEN), (3.0, 1.4, 1.15, RED)): house(x, y, 0, s, WHITE, r, INK)
    L.tree(.4, 2.2, 1.2); person(-1.55, .45, GOLD, .9); person(2.3, .4, BLUE, .9); return view((0, 0, .85), 9.8, el=27)
def leftover(A):  # a hospital stay that is covered, and the smaller costs that are not
    def bed():
        box(0, 0, .75, 3.5, 1.6, .16, GREY, .03); box(0, 0, .91, 3.4, 1.5, .34, WHITE, .12); box(.55, 0, 1.0, 2.35, 1.62, .36, BLUE, .12); box(-1.3, 0, 1.22, .65, 1.1, .24, WHITE, .1)
        for a, h in ((-1.8, 2.0), (1.8, 1.45)): box(a, 0, .3, .1, 1.65, h - .3, WHITE, .04)
        for a in (-1.6, 1.6):
            for b in (-.65, .65): box(a, b, .15, .09, .09, .62, INK, 0); upright(cyl(0, 0, 0, .15, .08, INK, .01), a, b, .15)
        o = ball(-1.12, 0, 1.36, .3, GOLD); 
    group(bed, (-.95, .7, 0), .04); cyl(-3.15, 1.4, 0, .05, 2.9, GREY, 0); box(-2.95, 1.4, 2.75, .5, .05, .05, GREY, 0); box(-2.75, 1.4, 2.1, .32, .16, .55, SKY, .06)
    person(1.7, .1, RED, 1.35); person(2.5, -.4, GREEN, 1.2); L.car(1.9, -1.9, GOLD, .55); coins(-.2, -1.6, 4, .4); coins(-1.1, -1.75, 2, .4, seed=6); return view((0, 0, 1.25), 8.4, el=24)
def lookthrough(A):  # a bank's loan, seen through the lender it funds to the family at the end
    G = '#EDF6FF'
    box(-.2, .2, 0, 5.4, 3.0, .2, BLUE, .04); box(-.2, .2, .2, 5.2, 2.8, 2.9, G, .04, rough=.02, glass=.96); a = 2.85; v = [(x - .2, y + .2, z) for y in (-1.55, 1.55) for x, z in ((-a, 3.12), (a, 3.12), (0, 4.1))]; poly(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], BLUE, .02)
    box(.1, .2, .2, 3.2, 2.0, .14, RED, .03); box(.1, .2, .34, 3.0, 1.8, 1.65, G, .03, rough=.02, glass=.96); box(.1, .2, 2.0, 3.25, 2.05, .16, RED, .03)
    person(.45, 0, GOLD, 1.15, .34); person(1.0, .1, WHITE, .8, .34); [cyl(-.65, .1, .34 + i * .1, .34, .094, GOLD, .01, metal=.35, rough=.35) for i in range(6)]
    coins(3.1, -1.0, 7, .42); return view((.05, 0, 1.75), 8.8, el=17)
def duedates(A):  # the same dollar debt: one due in 60 months, one in 3, a sheet of the calendar for each month, to scale
    for x, n, c in ((-1.75, 60, WHITE), (1.75, 3, RED)):
        for i in range(n): box(x + .02 * math.sin(i * 1.9), .2 + .02 * math.cos(i * 1.3), i * .04, 2.1, 1.7, .036, c if (i % 6 or n < 6) else SKY, 0, rot=.02 * math.sin(i))
        coin(x, .2, n * .04, .85, '$', GOLD, INK)
    person(-.0, -1.4, GREEN, 1.1); person(3.1, -1.4, WHITE, 1.1); return view((0, 0, 1.95), 8.6, el=18)
def ledger(A):  # an account of what was paid and what it kept running
    def book():
        box(0, 0, 0, 4.6, 3.1, .12, BLUE, .04)
        for s in (-1, 1):
            P = box(0, 0, 0, 2.15, 2.85, .2, WHITE, .05); P.location = (s * 1.1, 0, .22); P.rotation_euler = (0, s * .06, 0)
            for i in range(6): box(s * 1.1 - .35, 1.0 - i * .4, .335, .95, .09, .02, GREY, 0); box(s * 1.1 + .55, 1.0 - i * .4, .335, .5, .09, .02, INK if (i + s) % 4 else GREEN, 0)
    group(book, (-.75, -.2, 0), .08); coins(2.25, -1.1, 9, .44); coins(3.0, -.5, 15, .44, seed=4); cyl(2.4, 1.5, 0, .07, 1.5, INK, 0); cyl(2.75, 1.7, 0, .07, 1.5, INK, 0); cyl(2.05, 1.7, 0, .07, 1.5, INK, 0); cyl(2.4, 1.6, 1.5, .72, 1.0, WHITE, .05); cyl(2.4, 1.6, 2.5, .78, .45, GREY, .01, r2=.05); return view((.2, 0, .95), 8.0, el=36)
# </nov3>

# subjects -----------------------------------------------------------------
def prices(A):  # a week's shopping, and what it takes to pay for it
    crate(-1.2, .2, 3.0, 1.9, 1.0, .1)
    for i, (a, b) in enumerate([(-2.2, -.2), (-1.3, -.35), (-.4, -.1), (-1.9, .6), (-1.0, .65), (-.2, .6)]): (onion(a, b, .62, .44) if i % 3 == 0 else tomato(a, b, .62, .43) if i % 3 == 1 else potato(a, b, .62, .4, i))
    onion(-.9, .15, 1.2, .42); tomato(-1.7, .1, 1.15, .4)
    box(1.5, .9, 0, 1.0, .7, 1.5, WHITE, .05); box(1.5, .53, .45, .74, .04, .62, BLUE, .02); cyl(2.6, .6, 0, .42, 1.25, SKY, .04); cyl(2.6, .6, 1.25, .2, .3, WHITE, .03)
    coins(1.05, -1.55, 7, .44); coins(1.95, -1.25, 12, .44, seed=5); coins(2.85, -.95, 18, .44, seed=8); return view((.2, 0, 1.15), 8.6)
def percent(A):  # interest: a percent sign that weighs on a stack of coins
    def f():
        for x, z in ((-1.05, 2.75), (1.05, .95)): tor(x, 0, z, .62, .24, RED)
        rod((-1.35, 0, .35), (1.35, 0, 3.4), .22, RED)
    group(f, (-.7, .3, .32), .1); box(-.7, .3, 0, 4.0, 1.5, .32, WHITE, .05, rot=.1)
    coins(1.9, -1.0, 9, .5); coins(2.9, -.55, 16, .5, seed=4); house(2.3, 1.5, 0, 1.15, WHITE, INK, RED); return view((.35, 0, 1.75), 8.8)
def bankhouse(A):
    group(lambda: bank(3.6, WHITE, BLUE, 5), (-.2, .5, 0), .06); coins(-2.7, -1.5, 14, .46); coins(-1.8, -2.0, 6, .46, seed=3); person(1.5, -1.95, RED, 1.05); person(2.4, -1.6, GOLD, 1.05); return view((.1, 0, 1.5), 8.8)
def rupee(A):  # the rupee and the dollar, side by side
    coin(-1.35, .1, 0, 1.75, '₹', rot=.1); coin(1.75, .5, 0, 1.3, '$', WHITE, GREEN, rot=-.12); coins(.45, -1.9, 5, .46); coins(-2.7, -1.6, 8, .46, seed=2); coins(3.0, -.95, 3, .46, seed=7); return view((.1, 0, 1.55), 8.6, az=-70, el=20)
def oil(A):
    def b(x, y, z, c, d):
        cyl(x, y, z, .82, 1.95, c, .06)
        for q in (.03, .64, 1.28, 1.825): cyl(x, y, z + q, .86, .09, d, .02)
        cyl(x + .36, y, z + 1.95, .13, .06, INK, .01)
    b(-2.0, .5, 0, BLUE, '#1B45B3'); b(-.2, .75, 0, RED, '#B31F18'); b(-1.05, .7, 2.0, BLUE, '#1B45B3'); group(lambda: pump(0, 0, '₹', 1), (2.1, .5, 0), .05, 1.15)
    o = ball(-.6, -1.75, 0, .62, '#111418', rough=.12); o.scale = (1.5, .9, .1); o.location.z = .05; coins(.55, -1.85, 8, .42); return view((.1, 0, 1.75), 8.8)
def goldbars(A):
    pile(-.7, .3, [(4, 4), (3, 4), (3, 3), (2, 2), (1, 2)], s=1.25); coins(2.55, -.6, 15, .5); coins(1.75, -1.55, 6, .5, seed=6); tor(-2.75, -1.75, .62, .5, .1, GOLD, (1.35, .2, .4)); ball(-2.9, -1.62, 1.12, .17, '#EAF4FF', rough=.05, glass=.8); return view((.05, 0, 1.0), 8.4)
def trade(A):  # boxes stacked at a port, under a crane
    for x, y, z, c in ((-1.5, .5, 0, RED), (-1.5, .5, 1.07, WHITE), (-1.3, .5, 2.14, BLUE), (1.2, .6, 0, GOLD), (1.2, .6, 1.07, GREEN)): container(x, y, z, c)
    container(.1, -1.35, 0, WHITE, .06); t = 5.0; box(3.1, 1.6, 0, .2, .2, t, INK, .01); box(1.6, 1.6, t - .25, 4.4, .16, .16, INK, .01); cyl(.9, 1.6, t - 1.2, .014, 1.0, INK, 0); box(.9, 1.6, t - 1.75, .9, .5, .5, RED, .02); return view((.35, 0, 2.1), 9.4)
def tariff(A):  # goods held at a barrier until the duty is paid
    container(-2.0, 1.1, 0, BLUE, .1); container(-1.9, 1.15, 1.07, WHITE, .06)
    box(-2.6, -.95, 0, 1.2, 1.2, 2.2, WHITE, .04); box(-2.6, -.95, 2.2, 1.55, 1.55, .2, RED, .04); box(-2.6, -1.57, 1.0, .75, .04, .7, SKY, .01); box(-1.6, -1.25, 0, .3, .3, 1.35, INK, .03)
    for i in range(8): box(-1.2 + i * .55, -1.25, 1.08, .55, .16, .22, RED if i % 2 == 0 else WHITE, .01)
    box(3.05, -1.25, 0, .18, .18, 1.08, INK, .02)
    for x, y, z, r in ((1.0, .6, 0, .1), (2.1, .9, 0, -.12), (1.5, .75, .92, .05)): box(x, y, z, .95, .95, .9, '#D9A066', .03, rot=r); box(x, y, z + .01, .2, .97, .9, '#F3E3CC', .03, rot=r)
    return view((.15, 0, 1.3), 8.9)
def jobs(A):  # a line of people, some still waiting for a chair at work
    for i in range(4): L.chair(-2.4 + i * 1.6, 1.0, WHITE, 1.5)
    for i, c in ((0, BLUE), (1, GREEN), (3, GOLD)): person(-2.4 + i * 1.6, .9, c, 1.25, .75)
    for i in range(4): person(-1.7 + i * 1.15, -1.5 - .12 * i, RED if i < 3 else WHITE, 1.35)
    return view((.1, 0, 1.1), 8.4, az=-68, el=26)
def budget(A):  # the budget: a red folder, a tall stack coming in and a taller one going out
    def f():
        box(0, 0, 0, 3.2, .75, 2.2, RED, .12); box(0, -.39, 1.2, 3.22, .05, .1, '#A31C16', .01); box(0, -.42, 1.02, .6, .08, .5, GOLD, .03); tor(0, 0, 2.2, .5, .09, INK)
    group(f, (-1.1, .5, 0), .12); coins(1.3, -.6, 15, .55); coins(2.6, -.2, 22, .55, seed=8); coins(-2.4, -1.75, 4, .5, seed=2); return view((.1, 0, 1.2), 8.4)
def tax(A):  # a bill: the price, and the share of it that is tax
    def f():
        v = [(-1.15 + 2.3 * i / 10, 0, 4.4 + (.13 if i % 2 else 0)) for i in range(11)]; box(0, .05, .2, 2.3, .06, 4.2, WHITE, .005); poly([(a, .02, 4.38) for a in (-1.15, 1.15)] + v[::-1] + [(a, .08, 4.38) for a in (-1.15, 1.15)] + [(a, .08, c) for a, _, c in v[::-1]], [tuple(range(13)), tuple(range(25, 12, -1))], WHITE, 0)
        for i in range(4): box(-.35, 0, 3.7 - i * .42, 1.2, .04, .12, GREY, .004); box(.7, 0, 3.7 - i * .42, .5, .04, .12, INK, .004)
        box(0, -.03, 1.0, 2.0, .06, .75, RED, .02); text('TAX', 0, -.08, 1.38, .55, WHITE, (math.pi / 2, 0, 0), .01); box(0, .1, 0, 2.6, 1.0, .22, INK, .05)
    group(f, (-1.2, .4, 0), .12); coins(1.4, .1, 18, .52); coins(2.6, .35, 6, .52, seed=5, c=RED); person(1.4, -1.7, BLUE, 1.1); return view((.1, 0, 2.0), 8.8)
def farm(A):
    for i in range(6): box(-.9, 1.9 - i * .72, 0, 4.4, .36, .15, '#8A5A33', .05); [cyl(-2.8 + j * .42, 1.9 - i * .72, .13, .13, .62, '#2FA866' if (i + j) % 2 else '#1E9A5A', 0, r2=.01) for j in range(10)]
    sack(2.2, .2, s=1.15, rot=.15); sack(3.05, -.75, s=1.05, rot=-.2, band=RED); sack(2.1, -1.2, s=1.0, rot=.1, band=BLUE); L.tree(2.9, 1.9, 1.7); person(1.15, -1.95, RED, 1.05); return view((.35, 0, 1.15), 9.6, el=30)
def power(A):
    turbine(-2.3, .8, .95, .3); turbine(.1, 1.7, 1.05, .8); house(1.9, -.1, 0, 1.75, WHITE, RED, INK, math.radians(-8), panels=True)
    for x, y, s in ((-3.0, -1.0, 1.0), (-1.2, -1.2, .75), (3.3, 1.5, 1.0)): L.tree(x, y, s)
    box(-.35, -1.9, 0, 1.0, .55, .75, GREEN, .08); box(.2, -1.9, .22, .16, .3, .3, GREEN, .03); box(-.55, -2.19, .15, .5, .02, .45, WHITE, .01); return view((.15, 0, 2.5), 10.2)
def factory(A):
    box(-.4, .6, 0, 4.0, 2.0, 1.9, WHITE, .03)
    for i in range(4): x = -1.9 + i; v = [(p, y, z) for y in (-.4, 1.6) for p, z in ((x - .5, 1.9), (x + .5, 1.9), (x + .5, 2.65))]; poly(v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], RED, .01)
    for i in range(5): box(-1.95 + i * .78, -.42, .7, .5, .04, .6, SKY, .01)
    for i, h in enumerate((4.3, 3.7)): cyl(2.1 + i * .75, 1.1, 0, .28, h, INK, .02, r2=.22); cyl(2.1 + i * .75, 1.1, h * .82, .27, .3, GOLD, .01)
    for i in range(4): box(-1.9 + i * 1.15, -1.75, .32, .72, .72, .62, '#D9A066', .03)
    box(-.2, -1.75, 0, 5.2, 1.0, .3, INK, .04); return view((.2, 0, 1.75), 8.9)
def digital(A):
    phone(-.9, .4, 0, 1.12, .1, INK, WHITE, ((0, 2.5, 1.4, .5, GREEN), (0, 1.25, 1.0, 1.0, INK), (0, .5, 1.4, .4, GOLD)))
    for a in range(3):
        for b in range(3):
            if (a + b) % 2 == 0: box(-1.23 + a * .33, .4 - .22 + a * .035, 1.5 + b * .33, .22, .05, .22, WHITE, .01, rot=.1)
    coin(1.7, .2, 0, .85, '₹', rot=-.1); coins(2.9, -.6, 7, .42); coins(.75, -1.75, 4, .42, seed=6); person(-2.9, -1.2, RED, 1.15); return view((.1, 0, 1.85), 8.8)
def care(A):  # a household and the people who look after it
    house(.6, .7, 0, 2.3, WHITE, BLUE, RED, math.radians(-8)); person(-2.4, -.5, RED, 1.3); person(-1.6, -.9, GOLD, .85); person(-.6, -1.75, GREEN, 1.2); L.tree(3.1, 1.2, 1.4); cyl(.6, .7, -.02, 3.1, .05, '#8CD0A8', .02)
    box(1.9, -1.7, 0, .95, .6, .7, GREEN, .06); box(1.9, -2.02, .27, .5, .03, .16, WHITE, 0); box(1.9, -2.02, .1, .16, .031, .5, WHITE, 0); return view((.15, 0, 1.25), 8.6)
def markets(A):
    for i, (b, h, c) in enumerate(((.6, 1.0, WHITE), (.9, 1.5, WHITE), (1.3, .9, RED), (1.0, 1.6, WHITE), (1.7, 1.5, WHITE), (2.3, 1.1, RED), (2.2, 1.9, WHITE))): x = -2.9 + i * .92; box(x, .5, b, .56, .56, h, c, .03); cyl(x, .5, b - .4, .035, h + .8, INK, 0); box(x, .5, 0, .74, .74, .1, INK, .02)
    coins(-1.7, -1.6, 5, .44); coins(-.7, -1.45, 9, .44, seed=5); coins(.3, -1.3, 13, .44, seed=8); return view((.05, 0, 1.9), 8.8)
def city(A):
    tower(-2.4, 1.2, 1.3, 1.2, 6, WHITE, SKY, RED); tower(-.8, 1.5, 1.3, 1.2, 8, BLUE, WHITE); tower(.9, 1.2, 1.5, 1.2, 5, GOLD, WHITE, INK); tower(2.6, 1.3, 1.2, 1.2, 7, WHITE, SKY)
    box(0, -.55, 0, 7.0, 1.3, .3, GREY, .03); L.coach(-1.5, -.55, 2.9); L.coach(1.5, -.55, 2.9); L.tree(-3.1, -2.0, .95); person(-1.3, -2.0, RED, .95); person(-.5, -2.15, GREEN, .95); L.car(1.9, -2.1, RED, .75); return view((.05, 0, 1.7), 9.4)
def states(A):  # many governments, one country: buildings of different heights on one base
    box(0, 0, 0, 6.2, 4.4, .3, INK, .06)
    for x, y, s, r in ((-1.8, .9, .62, RED), (.2, 1.0, .8, BLUE), (2.0, .9, .52, GREEN), (-1.9, -1.1, .5, GOLD), (.05, -1.15, .56, WHITE), (1.95, -1.1, .66, ORANGE)): group(lambda: bank(2.4, WHITE, r, 4), (x, y, .3), 0, s)
    return view((0, 0, .9), 8.8, el=32)
def world(A):
    globe(-.4, .2, .75, 1.75); cyl(-.4, .2, 0, 1.0, .18, INK, .04); cyl(-.4, .2, .15, .13, .7, INK, 0)
    o = tor(-.4, .2, 2.5, 1.98, .06, GOLD, (math.pi / 2, .35, .25)); container(2.5, .3, 0, RED, .1, 1.7); container(2.5, .35, 1.07, WHITE, .02, 1.7); coins(1.75, -1.5, 8, .44); person(-2.8, -1.1, GOLD, 1.05); person(-2.15, -1.6, BLUE, 1.05); return view((.1, 0, 1.85), 8.8)
def rivals(A):  # powers across a board
    for i in range(6):
        for j in range(6): box((i - 2.5) * .95, (j - 2.5) * .95, 0, .94, .94, .28, WHITE if (i + j) % 2 else INK, .02)
    def king(x, y, c, s): cyl(x, y, .28, .4 * s, .16 * s, c, .03); cyl(x, y, .28 + .14 * s, .3 * s, 1.35 * s, c, .03, r2=.17 * s); cyl(x, y, .28 + 1.45 * s, .3 * s, .12 * s, c, .03); ball(x, y, .28 + 1.5 * s, .24 * s, c)
    for x, y, c, s in ((-1.42, -.47, RED, 1.5), (1.42, .47, BLUE, 1.5), (-.47, 1.42, GOLD, 1.0), (.47, -1.42, GREEN, 1.0), (-2.37, .47, RED, .8), (-2.37, -1.42, RED, .8), (2.37, 1.42, BLUE, .8), (2.37, -.47, BLUE, .8)): king(x, y, c, s)
    return view((0, 0, .75), 8.6, el=32)
def institution(A):
    box(0, .4, 0, 6.0, 3.0, .2, GREY, .02); box(0, .4, .2, 5.6, 2.6, .2, WHITE, .02); box(0, .5, .4, 5.0, 2.0, 1.7, WHITE, .02)
    for i in range(9): cyl(-2.4 + i * .6, -.65, .4, .11, 1.7, WHITE, .01)
    box(0, .4, 2.1, 5.4, 2.5, .26, WHITE, .02); cyl(0, .5, 2.36, 1.1, .5, WHITE, .02); o = ball(0, .5, 1.9, 1.0, RED); cyl(0, .5, 3.85, .03, .8, INK, 0); box(.3, .5, 4.35, .55, .03, .3, GOLD, 0); box(0, -.6, .4, .8, .06, 1.2, INK, .01)
    person(-1.6, -2.1, BLUE, .95); person(-.8, -2.3, GOLD, .95); person(1.5, -2.0, GREEN, .95); return view((0, 0, 1.7), 8.8)
def moon(A):
    ball(1.3, 1.0, -2.0, 2.6, GREY, rough=.9)
    for x, y, z, r in ((.2, -.55, 2.45, .34), (1.9, -.9, 2.1, .26), (1.2, -.4, 2.95, .2), (2.7, -.2, 2.2, .3)): d = (Vector((x, y, z)) - Vector((1.3, 1.0, .6))).normalized(); p = Vector((1.3, 1.0, .6)) + d * 2.59; o = tor(*p, r, .07, '#AEB7C4', d.to_track_quat('Z', 'Y').to_euler())
    def f():
        cyl(0, 0, .6, .52, 2.3, WHITE, .02); cyl(0, 0, 2.9, .52, 1.05, RED, 0, r2=.03); cyl(0, 0, .3, .3, .32, INK, .02, r2=.42); hcyl(0, -.5, 2.25, .24, .1, SKY); tor(0, -.53, 2.25, .26, .05, INK)
        for k in range(3): t = k * 2.094 + .5; o = box(0, 0, 0, .7, .08, .9, RED, .02); o.location = (.7 * math.cos(t), .7 * math.sin(t), .85); o.rotation_euler = (0, 0, t)
    group(f, (-2.0, -.6, 0), 0, 1.12); return view((.35, 0, 1.75), 9.4)
def minerals(A):  # rough stones and the battery they end up in
    for x, y, r, c, a in ((-2.3, .7, .95, '#2FA3A8', .2), (-.9, 1.2, .8, RED, .9), (-1.4, -.6, .7, GOLD, 1.7), (-2.9, -.9, .55, '#8E6FD8', 2.4), (-.2, -1.4, .5, WHITE, .5)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r); o = bpy.context.object; o.scale = (1, .85, 1.05); o.rotation_euler = (a, a * .7, a * 1.3); o.location = (x, y, r * .82); done(o, c, .02, rough=.3)
    def f():
        box(0, 0, 0, 1.7, 1.1, 2.7, INK, .12); box(0, 0, 2.7, .7, .5, .25, GREY, .04)
        for i in range(4): box(0, -.56, .3 + i * .56, 1.25, .05, .4, '#2FC57F' if i < 3 else DARK, .03)
    group(f, (1.75, .3, 0), .08); return view((-.1, 0, 1.2), 8.2)
def balance(A):  # a trade-off, weighed
    cyl(0, 0, 0, 1.1, .2, INK, .04); cyl(0, 0, .2, .13, 3.7, INK, 0); ball(0, 0, 3.8, .2, RED); rod((-2.4, 0, 3.55), (2.4, 0, 4.05), .08, INK)
    for x, z in ((-2.4, 3.55), (2.4, 4.05)):
        for k in range(3): t = k * 2.094 + .4; rod((x, 0, z), (x + .95 * math.cos(t), .95 * math.sin(t), z - 2.15), .018, INK)
        cyl(x, 0, z - 2.25, 1.02, .12, WHITE, .03)
    for i in range(7): cyl(-2.4 + .02 * math.sin(i * 2), 0, 1.42 + i * .12, .5, .11, GOLD, .015, metal=.35, rough=.35)
    house(2.4, 0, 1.92, .92, WHITE, RED, INK); return view((0, 0, 2.0), 8.8, az=-72, el=16)
def debt(A):  # a small economy under a heavy load
    ball(.9, .7, 0, 1.75, INK, rough=.35); text('%', 1.79, -.97, 2.04, 1.6, WHITE, (math.radians(66), 0, math.radians(28)), .02)
    for i in range(6): tor(-.95 - i * .36, -.35 - i * .22, .16, .2, .06, GREY, ((math.pi / 2 if i % 2 else 0), 0, .55))
    group(lambda: bank(2.0, WHITE, RED, 4), (-3.0, -.7, 0), .2, .72); coins(1.2, -1.9, 3, .42); coins(2.35, -1.55, 6, .42, seed=4); return view((-.35, 0, 1.4), 8.6)
def school(A):  # care, learning and pay
    for i, (w, c) in enumerate(((3.0, RED), (2.7, BLUE), (2.9, GOLD), (2.5, GREEN))): box(-.8 + .08 * (i % 2), .4, i * .5, w, 2.0, .46, c, .05, rot=.08 * (i - 1)); box(-.8 + .08 * (i % 2) + .05, .36, i * .5 + .06, w - .02, 2.0, .34, WHITE, .02, rot=.08 * (i - 1))
    person(-.8, .4, WHITE, 1.35, 2.0); person(1.9, -.4, RED, 1.35); person(2.75, .1, BLUE, 1.0); person(-1.7, -1.8, GOLD, 1.1); return view((0, 0, 1.6), 8.2)
def cracked(cx, cy, w, d, z, nx=4, ny=3, seed=11):  # dried earth: a thick bed of soil, broken on top into plates
    import random; R = random.Random(seed); box(cx, cy, 0, w, d, z, '#7A4A28', .07); box(cx, cy, z - .02, w - .14, d - .14, .06, '#4A2A14', .01)
    pts = [(cx - w / 2 + w * (i + .5 + R.uniform(-.3, .3)) / nx, cy - d / 2 + d * (j + .5 + R.uniform(-.3, .3)) / ny) for i in range(nx) for j in range(ny)]
    for p in pts:
        P = [(cx - w / 2 + .09, cy - d / 2 + .09), (cx + w / 2 - .09, cy - d / 2 + .09), (cx + w / 2 - .09, cy + d / 2 - .09), (cx - w / 2 + .09, cy + d / 2 - .09)]
        for q in pts:
            if q == p: continue
            nxy = (q[0] - p[0], q[1] - p[1]); L_ = math.hypot(*nxy); n = (nxy[0] / L_, nxy[1] / L_); m = ((p[0] + q[0]) / 2 - n[0] * .065, (p[1] + q[1]) / 2 - n[1] * .065)
            side = lambda a: (a[0] - m[0]) * n[0] + (a[1] - m[1]) * n[1]
            Q = []
            for i, a in enumerate(P):
                b = P[(i + 1) % len(P)]; u, v = side(a), side(b)
                if u <= 0: Q.append(a)
                if u * v < 0: t = u / (u - v); Q.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            P = Q
        k = len(P); h = z + .16 + R.uniform(-.015, .02)
        poly([(x, y, z) for x, y in P] + [(x, y, h) for x, y in P], [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)], '#D69A5C' if R.random() < .6 else '#C98B4F', .035)
def paddy(x, y, z, s=1.0, seed=1):  # a clump of paddy that dried before it filled, its tips bent over
    import random; R = random.Random(seed)
    for i in range(9):
        t = i * 2.4 + R.random(); r = .08 + .2 * R.random(); h = s * (.75 + .4 * R.random())
        d = Vector((math.cos(t), math.sin(t), 0)); P = Vector((x, y, z)) + d * .05
        pts = [P, P + d * r * .45 + Vector((0, 0, h * .65)), P + d * r + Vector((0, 0, h)), P + d * (r + .17 * s) + Vector((0, 0, h - .05 * s))]
        for u, v in zip(pts, pts[1:]): rod(u, v, .034, '#E9BE55')
        e = d * .09 + Vector((0, 0, -.3)); e.normalize(); o = ball(0, 0, 0, .075 * s, '#F4CF6A'); o.scale = (1, 1, 2.6); o.location = pts[-1] + e * .17 * s; o.rotation_euler = e.to_track_quat('Z', 'Y').to_euler()
def drought(A):  # crop relief for one lost irrigated acre (8,900 rupees) and the jobs money per farm labourer (3,125), to scale: 17 coins and 6
    cracked(-1.55, .45, 4.0, 3.2, .42)
    for i, (x, y) in enumerate([(-3.05, 1.45), (-2.05, 1.6), (-1.05, 1.5), (-.15, 1.35), (-3.0, .35), (-2.95, -.65), (-.05, -.1)]): paddy(x, y, .55, 1.0 + .12 * (i % 3), i)
    group(lambda: coins(0, 0, 17, .66, .15, seed=2), (-1.55, .05, .595))
    box(2.25, -.35, 0, 2.7, 2.3, .2, WHITE, .06)
    group(lambda: coins(0, 0, 6, .66, .15, seed=7), (1.7, -.75, .2))
    person(2.75, .25, RED, 1.6, .2); spade(3.33, .12, .2, .8, 0, .13); person(1.9, .5, GOLD, 1.35, .2); spade(1.2, .95, .2, .72, 0, -.13)
    o = ball(1.9, 1.6, 3.45, .6, '#FF9F1C', rough=.5)
    return view((.05, 0, 1.55), 9.0, el=25)
SCENES['drought'] = drought

def notyet(A):  # the deal is signed, and the customs barrier is still down: the lorry waits at the old duty
    def signed():  # the agreement on its table, two signatures, a seal and the pen
        for a in (-1.0, 1.0):
            for b in (-.55, .55): cyl(a, b, 0, .08, .9, INK, .01, n=20)
        box(0, 0, .9, 2.5, 1.5, .14, WHITE, .04)
        sheet(0, .25, 1.04, 1.7, 2.1, 4, None)
        upright(cyl(0, 0, 0, .24, .08, RED, .02), .45, .18, 1.5)
        for x in (-.55, -.02): 
            pts = [(x + i * .05, .19, 1.55 + .08 * math.sin(i * 1.9) * (1 - i / 14)) for i in range(9)]
            for u, v in zip(pts, pts[1:]): rod(u, v, .022, BLUE)
        rod((-.7, -.45, 1.11), (.55, -.3, 1.11), .075, INK); rod((.55, -.3, 1.11), (.8, -.27, 1.11), .03, GOLD)
    group(signed, (-2.3, -1.2, 0), .08)
    box(1.45, .55, 0, 4.7, 2.0, .1, DARK, .02)  # the road
    for i in range(5): box(-.45 + i * .95, .55, .1, .45, .1, .02, WHITE, 0)
    crate_ = lambda x, z: (box(x, .55, z, 1.0, 1.2, .8, '#D9A066', .03), box(x, .55, z + .005, .2, 1.22, .8, '#F3E3CC', .03))
    box(2.6, .55, .55, 2.3, 1.35, .18, INK, .03); crate_(2.0, .73); crate_(3.1, .73); group(lambda: crate(0, 0, 1.5, 1.1, .42), (2.55, .55, 1.53))
    for i, (a, b, z) in enumerate([(2.1, .2, 1.65), (2.55, .2, 1.65), (3.0, .2, 1.65), (2.1, .9, 1.65), (2.55, .9, 1.65), (3.0, .9, 1.65), (2.32, .55, 1.95), (2.8, .55, 1.95)]): apple(a, b, z, .27, RED)
    box(.95, .55, .55, .85, 1.3, 1.35, RED, .14); box(.95, -.12, 1.25, .55, .04, .5, SKY, .01); box(.51, .55, 1.25, .04, .95, .5, SKY, .01)
    for x in (.95, 2.1, 3.2):
        for y in (-.13, 1.23): upright(cyl(0, 0, 0, .36, .24, INK, .06), x, y, .46); upright(cyl(0, 0, 0, .14, .27, GREY, .02), x, y, .46)
    box(-.15, -.7, 0, .34, .34, 1.45, INK, .04)  # the barrier, down across the road
    def arm():
        for i in range(7): box(0, i * .42, 0, .18, .42, .24, RED if i % 2 == 0 else WHITE, .01)
    group(arm, (-.15, -.55, 1.22))
    box(.1, 2.2, 0, 1.2, 1.0, 2.0, WHITE, .04); box(.1, 2.2, 2.0, 1.5, 1.3, .18, RED, .04); box(.1, 1.68, .95, .75, .04, .65, SKY, .01)
    return view((.1, 0, 1.35), 9.0, az=-68, el=25)
SCENES['notyet'] = notyet

def rock(x, y, z, sx, sy, sz, seed, c='#C7A27C'):  # a rough boulder, flat faces
    import random; r = random.Random(seed); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, z)); o = bpy.context.object
    for v in o.data.vertices: v.co *= r.uniform(.72, 1.18); v.co.z = max(v.co.z, -.05)
    o.scale = (sx, sy, sz); return done(o, c, 0, rough=.85)
def gascylinder(x, y, z, s=1.0):  # a kitchen cylinder: foot ring, red body, guard ring and valve
    def f():
        cyl(0, 0, 0, .52, .16, RED, .02); cyl(0, 0, .14, .66, 1.25, RED, .26)
        cyl(0, 0, 1.36, .1, .18, '#C9A24A', .01, metal=.5); ball(0, 0, 1.46, .12, INK)
        for a in (.3, 2.4, 4.5): box(.36 * math.cos(a), .36 * math.sin(a), 1.34, .07, .16, .38, RED, .01, rot=a)
        tor(0, 0, 1.72, .38, .055, RED, (0, 0, 0))
    return group(f, (x, y, z), 0, s)
def hormuz(A):  # a gas carrier passing a narrow rocky strait, and the kitchen at the other end of the voyage
    box(.25, 1.05, 0, 7.4, 2.5, .16, '#2E7FD6', .04, rough=.25)
    for i, (a, b, k) in enumerate(((-2.6, .35, 1.0), (.2, .15, .8), (2.9, .5, 1.1), (-.9, 1.9, .9), (1.9, 1.85, .7))): box(a, b, .17, .55 * k, .05, .012, WHITE, 0)
    for i, (a, b, sx, sy, sz) in enumerate(((-2.7, 2.75, 1.1, .75, 1.35), (-1.35, 2.85, .9, .6, .85), (2.2, 2.75, .9, .65, .9), (3.35, 2.6, .85, .8, 1.6))): rock(a, b, .05, sx, sy, sz, i + 3)
    for a, b, sx, sy, sz, k in ((2.55, -.5, .8, .5, .8, 11), (3.55, -.15, .65, .5, .55, 14), (1.65, -.45, .42, .34, .34, 17)): rock(a, b, .05, sx, sy, sz, k)
    ship(.55, 1.05, 1.0, INK, cargo=())
    for i in range(3): ball(-.35 + i * .95, 1.05, .78, .45, WHITE, rough=.3)
    box(-1.75, -1.5, 0, 3.4, 1.7, .22, WHITE, .05)
    gascylinder(-2.6, -1.4, .22, 1.18)
    box(-.95, -1.5, .22, 1.7, 1.15, .34, '#B9C2CF', .08, metal=.6, rough=.3)
    for a in (-1.35, -.55):
        tor(a, -1.5, .6, .24, .045, INK, (0, 0, 0))
    for i in range(7):
        a = i * 2 * math.pi / 7; cyl(-1.35 + .17 * math.cos(a), -1.5 + .17 * math.sin(a), .56, .055, .26, '#3E8BFF', 0, n=12, r2=.005)
    cyl(-.55, -1.5, .64, .38, .42, '#C9D0DB', .06, metal=.5, rough=.3); cyl(-.55, -1.5, 1.06, .41, .06, GREY, .02, metal=.5); ball(-.55, -1.5, 1.1, .09, INK)
    for a in (-1.35, -.55): upright(cyl(0, 0, 0, .09, .1, INK, .02), a, -2.1, .38)
    pts = [(-2.6, -1.4, 2.0), (-2.15, -1.75, 2.05), (-1.9, -2.0, 1.1), (-1.75, -1.9, .45), (-1.6, -1.6, .42)]
    for u, v in zip(pts, pts[1:]): rod(u, v, .05, DARK); ball(v[0], v[1], v[2] - .05, .05, DARK)
    return view((.2, .3, 1.15), 9.7, az=-66, el=28)
SCENES['hormuz'] = hormuz

def rainyears(A):  # food inflation, to scale from zero: 65 coins under a little rain (6.5%, weak monsoons), 76 under heavy rain (7.6%, other years); one coin is 0.1%
    def drops(x, z, cols, rows):
        for i in range(cols):
            for j in range(rows):
                a = x + (i - (cols - 1) / 2) * .42 + (.14 if j % 2 else 0); b = z - j * .46
                ball(a, .35, b, .11, '#1F4FC4', rough=.2); cyl(a, .35, b + .03, .097, .26, '#1F4FC4', 0, n=20, r2=.004)
    cracked(-1.75, .45, 2.8, 2.5, .2)
    box(1.75, .45, 0, 2.8, 2.5, .2, '#1E9A5A', .03)
    for x, n, seed in ((-1.75, 65, 2), (1.75, 76, 5)):
        group(lambda n=n, seed=seed: coins(0, 0, n, .76, .036, seed=seed), (x, .45, .21))
    for i, (x, y) in enumerate(((-2.85, 1.3), (-.65, 1.35), (-2.9, .15))): paddy(x, y, .33, .85, i)
    for i, (x, y) in enumerate(((.65, 1.35), (2.85, 1.3), (2.9, .15), (.62, .2))): stalks(x, y, '#5FD07A', .75, 7, i)
    cloud(-1.75, .45, 4.55, .8, '#FFFFFF'); drops(-1.75, 3.72, 2, 1)
    cloud(1.75, .45, 4.75, 1.15, '#7F8DA6'); drops(1.75, 3.88, 5, 2)
    cyl(-3.0, -1.05, 0, .52, .95, '#E6D2B0', .16, r2=.46); tor(-3.0, -1.05, .95, .45, .09, '#D3BB92', (0, 0, 0))  # an open sack of grain
    o = ball(-3.0, -1.05, .84, .42, '#F4CF6A', rough=.9); o.scale = (1, 1, .62)
    onion(-1.75, -1.35, 0, .45); onion(-1.05, -1.0, 0, .38)
    potato(-.35, -1.5, 0, .36, .5); potato(.35, -1.15, 0, .32, 1.9)
    crate(1.75, -1.25, 1.5, 1.0, .45, .08)
    for i, (a, b, z) in enumerate(((1.28, -1.45, .2), (1.75, -1.43, .22), (2.22, -1.4, .2), (1.35, -1.05, .2), (1.85, -1.03, .24), (2.25, -1.05, .2), (1.55, -1.25, .45), (2.02, -1.22, .45))): tomato(a, b, z, .24)
    return view((0, 0, 2.15), 9.9, az=-80, el=22)
SCENES['rainyears'] = rainyears

def render(name, out, w, h, n):
    S = bpy.context.scene; L.MATS.clear()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for x in list(coll): coll.remove(x)
    S.camera = SCENES[name]({}); S.camera.data.sensor_fit = 'HORIZONTAL'
    bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.is_shadow_catcher = True
    l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.45; l.angle = .09; o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.rotation_euler = Vector((9, 13, -17)).to_track_quat('-Z', 'Y').to_euler()
    W = S.world or bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']; bg.inputs[0].default_value = (.95, .95, .95, 1); bg.inputs[1].default_value = .62
    S.render.engine = 'CYCLES'; S.cycles.samples = n; S.cycles.use_denoising = True; S.cycles.max_bounces = 8; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'
    S.render.resolution_x, S.render.resolution_y = w, h; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.render.filepath = out; bpy.ops.render.render(write_still=True)
    im = Image.open(out).convert('RGBA'); a = im.getchannel('A')  # shadows fade before the edge, so the picture can sit in a frame of any shape
    from PIL import ImageChops, ImageDraw, ImageFilter
    m = Image.new('L', im.size, 0); e = round(w * .035); ImageDraw.Draw(m).rectangle((e, e, w - e, h - e), fill=255); m = m.filter(ImageFilter.GaussianBlur(e * .42)); im.putalpha(ImageChops.multiply(a, m)); return im
if __name__ == '__main__':
    args = sys.argv[1:]; draft = args.pop(args.index('--draft') + 1) if '--draft' in args else None; names = [a for a in args if a != '--draft']; names = list(SCENES) if names == ['all'] else names
    for name in names:
        t = time.time(); tmp = f'/tmp/pic-{name}.png'
        if draft: os.makedirs(draft, exist_ok=True); render(name, tmp, 420, 336, 12).save(f'{draft}/{name}.png')
        else:
            im = render(name, tmp, 1400, 1120, 64); os.makedirs(f'{ROOT}/static/pic', exist_ok=True); im.save(f'{ROOT}/static/pic/{name}.webp', quality=84, method=6); im.resize((600, 480), Image.LANCZOS).save(f'{ROOT}/static/pic/{name}-s.webp', quality=82, method=6)
        os.remove(tmp); print(name, f'{time.time() - t:.0f}s', flush=True)
