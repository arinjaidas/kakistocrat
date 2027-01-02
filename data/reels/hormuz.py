"""Your cooking gas changed route, twice. From the article india-cooking-gas-lpg-back-on-hormuz-route-january-2027.
To scale: the tank, the two sea lanes and the speed of the ships on them, the coins, three lorries in four."""
from reel import *
DARK, PALE = '#14181F', '#FFFFFF'; SEA = '#1B6FB8'; ROCK, ROCK2 = '#C98A4B', '#B5763A'; STEEL = '#93A0B5'; WOOD = '#D9A066'
def put(o, x=None, y=None, z=None, s=None, rz=None, rx=None, ry=None):
    if x is not None: o.location.x = x
    if y is not None: o.location.y = y
    if z is not None: o.location.z = z
    if s is not None: o.scale = (s, s, s)
    for i, r in enumerate((rx, ry, rz)):
        if r is not None: o.rotation_euler[i] = r
def tanker(hull=INK, name='', n=3, ink=WHITE, gas=RED, size=.5):  # a ship with gas cylinders on deck, bow to the right
    ship(0, 0, 1, hull, name, [], ink, 1.25, size)
    for i in range(n): lpg(-.85 + i * 1.02, 0, .93, .78, gas)
def kitchen():
    for i in range(11):
        for j in range(5): box(-3.1 + i * .62, 1.55, .05 + j * .62, .58, .12, .58, WHITE if (i + j) % 2 else '#E3E7EE', .02)
    box(.95, .6, 1.3, 4.3, 1.6, .18, INK, .04)
    for d in (-1.0, 2.85): box(d, .6, 0, .3, 1.4, 1.3, WOOD, .03)
    box(1.1, .5, 1.48, 2.6, 1.1, .22, STEEL, .06)
    for d in (.45, 1.75): cyl(d, .5, 1.7, .38, .07, INK, .01)
    pot = group(lambda: (cyl(1.75, .5, 1.98, .52, .62, '#DDE3EC', .08, metal=.5, rough=.3), box(2.45, .5, 2.4, .5, .14, .1, INK, .02)))
    fl = []
    for d, s in ((.45, 1.35), (1.75, .9)):
        P = group(flame, 0, 0, 0, s); P.location = (d, .5, 1.75); fl.append(P)
    gas = group(lpg, 0, 0, 0, 1.6); gas.location = (-2.05, -.55, 0)
    pipe = group(hose, [(-2.05, -.5, 2.2), (-1.35, -.3, 2.4), (-.6, -.15, 1.95), (-.2, .1, 1.62)], .07)
    c = view((.1, 0, 1.0), 8.1, 20, up=.17); x0 = c.location.copy()
    def up_(t):
        z = drop(t, -.06, 5, .36); put(gas, z=z, rz=.5 * (1 - ease(t, .1, .7))); q = .06 * math.exp(-9 * max(0, t - .42)) * (1 if t > .42 else 0); gas.scale = (1 + q, 1 + q, 1 - 1.6 * q)
        pipe.scale = (pop(t, .55, .3),) * 3; pipe.location = Vector((-.2, .1, 1.62)) * (1 - pipe.scale[0])
        for i, f in enumerate(fl): k = pop(t, .95, .25); f.scale = (1, 1, k * (1 + .14 * math.sin(t * 31 + i * 2) + .08 * math.sin(t * 53 + i)))
        pot.location.z = .012 * abs(math.sin(t * 24)) * ease(t, 1.2, 1.6); c.location = x0 + Vector((0, .9, -.1)) * ease(t, 0, 2.6)
    return c, up_
def strait():
    for s in (-1, 1):
        for k, (dx, dy, w, d, h) in enumerate(((0, 0, 3.2, 5.2, 1.3), (.35, .3, 2.7, 4.2, 2.1), (.75, .8, 2.1, 3.2, 2.9), (1.1, 1.2, 1.4, 2.0, 3.6))): box(s * (3.75 + dx), 2.6 + dy, -.2, w, d, h, (ROCK, ROCK2)[k % 2], .12, rot=s * .09 * k)
    for s in (-1, 1): box(s * 4.3, 9, -.2, 2.4, 5, 1.8, ROCK2, .15, rot=s * .2)
    boat = group(tanker, WHITE, '', 3); boat.rotation_euler.z = -math.pi / 2
    W_ = []
    for i in range(16):
        a = (-1.9, 1.5, -1.0, 2.1, -2.3, .9)[i % 6]; o = box(0, 0, 0, .9, .07, .03, '#DCEBFA', .01); o.location = (a, -5 + i * 1.15, .03); W_.append((o, a, -5 + i * 1.15))
    wake = [box(0, 0, 0, .1, 1.2, .03, '#DCEBFA', .01) for _ in range(6)]
    c = view((0, 1.2, 1.2), 9.4, 30, up=.13); x0 = c.location.copy()
    def up_(t):
        y = 9.0 - 8.7 * ease(t, -1.0, 3.5); put(boat, 0, y, .05 + .04 * math.sin(t * 5), ry=.018 * math.sin(t * 4))
        for o, a, b in W_: o.location.x = a + .12 * math.sin(t * 2.2 + b); o.scale.x = 1 + .25 * math.sin(t * 3 + b * 2)
        for i, o in enumerate(wake): s = -1 if i % 2 else 1; f = (i // 2 + (t * 1.6) % 1) / 3; o.location = (s * (.75 + f * 1.1), y + 2.2 + f * 3.4, .03); o.rotation_euler.z = s * .3; o.scale = (1 - f,) * 3
        c.location = x0 + Vector((0, -.2, .8)) * (1 - ease(t, 0, 3.2))
    return c, up_
def tank():
    Hf = 5.0; r = 2.0; gas = cyl(0, 0, 0, r, Hf, RED, .03); gas.location.z = 0
    for v in gas.data.vertices: v.co.z += Hf / 2
    top = cyl(0, 0, 0, r - .02, .05, '#F0544C', .01); tz = top.location.z
    for a in range(10): an = math.radians(18 + a * 36); cyl(2.1 * math.cos(an), 2.1 * math.sin(an), 0, .06, Hf + .1, WHITE, 0, n=12)
    for z in (0.05, Hf + .1): tor(0, 0, z, 2.1, .09, WHITE, (0, 0, 0))
    box(0, -2.65, 0, 4.9, .16, 1.55, INK, .05); num = up('749,000', 0, -2.76, 1.0, .82, WHITE); mon = up('February', 0, -2.76, .36, .42, GOLD)
    c = view((0, 0, 2.2), 10.2, 20, up=.16); x0 = c.location.copy(); last = [None]
    def up_(t):
        k = ease(t, .75, 2.35); v = 749 - 620 * k; gas.scale.z = v / 749; top.location.z = Hf * v / 749 + .03; top.rotation_euler = (.035 * math.sin(t * 9) * (k > 0) * (1 - ease(t, 2.3, 3.2)), .035 * math.cos(t * 7) * (k > 0) * (1 - ease(t, 2.3, 3.2)), 0)
        num.data.body = f'{round(v)},000'; mon.data.body = 'July' if k > .98 else 'February' if k < .02 else 'February to July'
        c.location = x0 + Vector((-1.0 + 1.6 * ease(t, 0, 3.5), 0, 0)); c.rotation_euler.z = (Vector((0, 0, 0)) - c.location).to_track_quat('-Z', 'Y').to_euler().z
    return c, up_
def lanes():  # one day is one length; both ships leave on the same day and sail at one speed, towards India on the right
    D = 7.9 / 45; X = 3.55; YG, YA = 2.3, -1.5
    for y, n in ((YG, 10), (YA, 45)): box(X - n * D / 2, y, 0, n * D, 1.5, .06, '#8FB1F2', .02); [box(X - d * D, y - .9, 0, .06, .2 if d % 10 else .36, .07, WHITE, 0) for d in range(0, n + 1, 5)]
    box(X + .62, .4, 0, .95, 5.6, .55, GREEN, .05); o = flat('INDIA', X + .62, .4, .62, WHITE); o.location.z = .57; o.rotation_euler.z = math.pi / 2; o.scale = (1.3, 1.1, 1)
    a = group(tanker, INK, '', 3); b = group(tanker, WHITE, '', 3)
    for o in (a, b): o.scale = (.52,) * 3
    up('From the Gulf:', X - 10 * D - 2.1, YG - .2, .9, .44, WHITE); up('up to 10 days', X - 10 * D - 2.1, YG - .2, .32, .44, GOLD)
    up('From America:', X - 32 * D, YA - 1.7, .32, .44, WHITE); up('up to 45 days', X - 11.5 * D, YA - 1.7, .32, .44, GOLD)
    box(-3.1, 4.4, 0, 2.5, .16, 1.15, INK, .06); day = up('Day 0', -3.1, 4.28, .58, .72, WHITE)
    c = view((.15, .5, 0), 10.3, 38, up=.17)
    def up_(t):
        d = 45 * clamp((t - .3) / 2.7); put(a, X - 10 * D + min(d, 10) * D - 1.3, YG + .1, .08 + .02 * math.sin(t * 6)); put(b, X - 45 * D + d * D - 1.3 + 1.3 * (1 - clamp(d / 10)), YA + .1, .08 + .02 * math.sin(t * 6 + 1)); day.data.body = f'Day {int(d)}'
        a.scale = (.52 * (1 + .14 * math.sin(math.pi * clamp((t - .9) / .3))),) * 3; b.scale = (.52 * (1 + .14 * math.sin(math.pi * clamp((t - 3.0) / .3))),) * 3
    return c, up_
def night():
    a = group(tanker, '#3A4456', '', 3, '#DCE3EE', RED, .62); b = group(tanker, '#6B7688', '', 0, WHITE)
    full = [group(lpg, -.85 + i * 1.02, 0, .93, .78, RED) for i in range(3)]; empty = [group(lpg, -.85 + i * 1.02, 0, .93, .78, WHITE) for i in range(3)]
    for g in full + empty: g.parent = b
    A, B = Vector((-1.5, 1.6, 0)), Vector((1.55, -2.0, 0))
    pts = [Vector(p) for p in ((-.2, 1.6, 2.1), (.35, 1.1, 3.0), (1.0, .2, 3.3), (1.5, -.9, 3.0), (1.75, -1.9, 2.2))]; segs = [group(rod, pts[i], pts[i + 1], .1, GOLD) for i in range(4)]; joints = [ball(0, 0, -.1, .1, GOLD) for _ in range(3)]; orbs = [ball(0, 0, -.19, .19, GOLD) for _ in range(4)]
    lamp = ball(0, 0, -.2, .2, glow('#FFD45A', 5)); W_ = []
    for i, (x, y) in enumerate(((-3.6, -3.0), (-2.2, -1.2), (-3.9, .2), (3.6, .9), (3.9, 2.6), (-3.3, 3.6), (.6, 4.2), (2.6, 4.0))): o = box(0, 0, 0, .9, .07, .03, '#5F7FB8', .01); o.location = (x, y, .03); W_.append((o, x))
    c = view((0, 0, 1.1), 9.6, 29, up=.13); x0 = c.location.copy()
    def up_(t):
        put(a, -11 + 9.5 * out(t, -.5, 1.2), A.y, .03 * math.sin(t * 4)); put(b, 11 - 9.45 * out(t, -.5, 1.2), B.y, .03 * math.sin(t * 4 + 1)); on = t < .9 and not .6 < t < .7; lamp.location = (a.location.x - 1.95, A.y, 2.75 if on else -5)
        for i, s in enumerate(segs): s.scale = (1 if t > 1.25 + i * .08 else .0001,) * 3
        for i, o in enumerate(joints): o.location = pts[i + 1] if t > 1.3 + i * .08 else (0, 0, -5)
        for i, o in enumerate(orbs): k = ((t - 1.6) * .8 + i * .25) % 1 * 4; j = min(3, int(k)); o.location = pts[j].lerp(pts[j + 1], k - j) if t > 1.6 else (0, 0, -5)
        for i in range(3): k = t > 2.05 + i * .42; z = 1 + .25 * math.sin(math.pi * clamp((t - 2.05 - i * .42) / .25)); full[i].scale = (z if k else .0001,) * 3; empty[i].scale = (.0001 if k else 1,) * 3
        for o, x in W_: o.location.x = x + .15 * math.sin(t * 2 + x)
        c.location = x0 + Vector((0, .8, -.15)) * ease(t, 0, 3.5)
    return c, up_
def lorries():
    T = []
    for i in range(4):
        gulf = i < 3
        def one():
            truck(0, 0, 1.12, INK if gulf else STEEL)
            for k in (-1.1, -.3, .5): lpg(k, 0, .52, .72, RED if gulf else WHITE)
            box(-.25, -.72, -.02, 2.7, .07, .56, WHITE, .02); up('Middle East' if gulf else 'elsewhere', -.25, -.78, .26, .42, INK)
        g = group(one); g.location.y = (2.3, 2.3, -1.9, -1.9)[i]; T.append((g, (2.35, -2.3)[i % 2] + .1))
    c = view((0, 0, .6), 10.9, 33, up=.15)
    def up_(t):
        for i, (g, x) in enumerate(T): a = .05 + i * .3; k = out(t, a, a + .75); g.location.x = -9 + (x + 9) * k; g.rotation_euler.y = .05 * math.sin(math.pi * clamp((t - a - .5) / .35)); g.location.z = .03 * abs(math.sin(t * 22)) * (1 - k)
    return c, up_
def coins_():
    Hc = .36; C = []
    for q, v, c in ((-1.75, 942, WHITE), (1.75, 339.4, RED)):
        m = v / 100
        for j in range(int(math.ceil(m))): f = min(1, m - j); o = cyl(0, 0, 0, 1.12, Hc * .92 * f, c, .02, metal=.1, rough=.4); o.location = (q + .03 * math.sin(j * 2.1), .25, 0); C.append((o, j * Hc + Hc * .46 * f, (.1 + j * .085) if q < 0 else (1.75 + j * .14)))
    for q, s in ((-1.75, 'you pay'), (1.75, 'oil firms lose')): box(q, -1.4, 0, 2.9, .14, .78, INK, .04); up(s, q, -1.5, .39, .4, WHITE)
    l1 = group(lambda: up('₹942', 0, 0, 0, .95, DARK)); l1.location = (-1.75, .25, 9.42 * Hc + .75); l2 = group(lambda: up('₹339', 0, 0, 0, .95, RED)); l2.location = (1.75, .25, 3.394 * Hc + .75)
    c = view((0, 0, 1.9), 7.9, 18, up=.15)
    def up_(t):
        for o, z, a in C: o.location.z = z + drop(t, a, 1.1, .2); o.scale = (max(.0001, out(t, a - .06, a + .06)),) * 3
        l1.scale = (pop(t, 1.3),) * 3; l2.scale = (pop(t, 2.5),) * 3
    return c, up_
def end():
    gas = group(lpg, 0, 0, 0, 1.75); P = []
    for i, (x, c, s, w) in enumerate(((-2.45, GREEN, 'Taxpayers?', 2.3), (0, INK, 'Oil firms?', 2.1), (2.45, GOLD, 'You, later?', 2.3))):
        def one(): person(0, 0, c, 1.75); box(0, -.75, 0, w, .1, .68, WHITE, .03); up(s, 0, -.82, .34, .37, INK)
        g = group(one); g.location = (x, -2.3, 0); P.append(g)
    gas.location = (0, .9, 0); c = view((0, -.5, 1.25), 9.3, 21, up=.15)
    def up_(t):
        b = (t * 2) % 1; put(gas, z=.28 * 4 * b * (1 - b) * ease(t, .1, .4), rz=.35 * math.sin(t * 3.1))
        for i, g in enumerate(P): g.scale = (pop(t, .5 + i * .5, .35),) * 3
    return c, up_
SCENES = [
 dict(secs=2.5, tall=.3, bg='#FF9DB4', ink=DARK, build=kitchen, words=[(.2, 'Your cooking gas changed route.', 112), (1.25, 'Twice.', 150)]),
 dict(secs=3.0, bg=SEA, ink=PALE, build=strait, words=[(.05, 'Before the war, 9\u00a0in\u00a010 imports came through Hormuz.', 92)], foot='About 90% of imported LPG. Source: Petroleum Ministry review'),
 dict(secs=3.5, bg='#FF6A2B', ink=DARK, build=tank, words=[(.05, 'Then war came.', 118), (.7, 'Gas from the Middle East,\nbarrels a day', 62)], foot='Source: Kpler ship tracking, via Construction World'),
 dict(secs=3.5, bg='#2456D6', ink=PALE, build=lanes, words=[(.05, 'So India bought more from America.', 100), (1.4, 'It’s a much longer trip.', 62)], foot='The longest of the usual trips. Sources: S&P Global, Argus'),
 dict(secs=3.5, bg='#14213A', ink=PALE, sun=1.35, sky=.5, build=night, words=[(.05, 'Then the Gulf’s gas crept back.', 100), (1.2, 'Signals off. Passed ship to ship.', 62)], foot='Source: Construction World, 23 December 2026'),
 dict(secs=3.0, bg='#0E7A54', ink=PALE, build=lorries, words=[(.05, 'By November,\n3 loads in 4', 112), (.9, 'came from the Middle East.', 62)], foot='74% of imported cooking gas. My sum from Kpler data'),
 dict(secs=4.0, bg='#F6B800', ink=DARK, build=coins_, words=[(.05, 'You still pay ₹942.', 104), (1.6, 'Oil firms lost ₹339 on each one.', 62)], foot='₹942 in Delhi; ₹339 in November. One coin is ₹100'),
 dict(secs=3.5, bg='#FF9DB4', ink=DARK, build=end, words=[(.05, 'So who\npays the rest?', 124), (1.9, 'Full story: link in bio', 62)], foot='The Kakistocrat'),
]
SOUND = [  # scene, second in it, kind, loudness
 (1, .3, 'thud', .8), (1, .55, 'clank', .35), (1, 1.0, 'whoosh', .25), (1, 1.27, 'pop', .4),
 (2, .1, 'horn', .22), (3, 0, 'thud', .5), (3, .7, 'drain', .35), (3, 2.36, 'thud', .45),
 (4, .9, 'pop', .45), (4, 3.0, 'pop', .5), (5, .6, 'tick', .5), (5, .9, 'tick', .6), (5, 1.27, 'clank', .3), (5, 2.05, 'pop', .3), (5, 2.47, 'pop', .3), (5, 2.89, 'pop', .3),
 (6, .05, 'whoosh', .3), (6, .35, 'whoosh', .3), (6, .65, 'whoosh', .3), (6, .95, 'whoosh', .3),
 (7, .3, 'coin', .16), (7, .385, 'coin', .16), (7, .47, 'coin', .16), (7, .555, 'coin', .16), (7, .64, 'coin', .16), (7, .725, 'coin', .16), (7, .81, 'coin', .16), (7, .895, 'coin', .16), (7, .98, 'coin', .16), (7, 1.065, 'coin', .16),
 (7, 1.95, 'coin', .3), (7, 2.09, 'coin', .3), (7, 2.23, 'coin', .3), (7, 2.37, 'coin', .3), (8, .5, 'pop', .4), (8, 1.0, 'pop', .4), (8, 1.5, 'pop', .4),
]
