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
SCENES = {k: v for k, v in dict(solar=solar_, tags=tags_, stairs=stairs_, table=table_, growth=growthq, horn=horn_, sayno=sayno, outlet=outlet, coop=coop, layers=twolayers, gates=twogates, goldgate=goldgate, vault=vault, letter=letter, duty=duty,
    prices=prices, percent=percent, bank=bankhouse, rupee=rupee, oil=oil, gold=goldbars, trade=trade, tariff=tariff, jobs=jobs, budget=budget, tax=tax, farm=farm, power=power, factory=factory, digital=digital, care=care, markets=markets, city=city, states=states, world=world, rivals=rivals, institution=institution, moon=moon, minerals=minerals, balance=balance, debt=debt, school=school).items()}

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
