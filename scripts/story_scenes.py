"""3D scenes for the story posts: one long picture, 5 to 20 slides wide (as many as the story needs), that the reader swipes along.
Usage, after a build: python3 scripts/story_scenes.py <scene> <out.png> 5400 1350 18 dy=0.039   (about 5 minutes on two cores)
Writes <out.png>.png with a clear background; save that as data/stories/art/<name>.webp, then run scripts/story.py <name>.
Needs: pip install bpy pillow. Every height, count or length that stands for a figure is to scale from zero.
A new scene: write a function that adds objects with the helpers, returns the camera, and is named in SCENES. Keep the top 40% of each slide free for words.
Width of the picture = 1080 x slides (5400 for five, 8640 for eight); the camera's ortho = slides x U."""
import json, math, os, sys
import bpy
from mathutils import Vector
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
INK, WHITE, RED, GOLD, BLUE, GREEN, ORANGE, SKY, PINK = '#0C0F14', '#F4F5F7', '#DE2A22', '#F6B800', '#2456D6', '#0E7A54', '#FF6A2B', '#79C6F0', '#FF9DB4'
series = lambda i: list(zip(*[json.load(open(f'{ROOT}/dist/api/series/{i}.json'))[k] for k in 'dv']))
lin = lambda c: tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]) + (1,)
MATS = {}
def mat(c, rough=.55, glass=0, metal=0):
    k = (c, rough, glass, metal)
    if k not in MATS:
        m = bpy.data.materials.new(str(k)); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = lin(c); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if glass: b.inputs['Transmission Weight'].default_value = glass; b.inputs['IOR'].default_value = 1.12
        MATS[k] = m
    return MATS[k]
def done(o, c, bevel=0, smooth=False, **k):
    o.data.materials.clear(); o.data.materials.append(c if not isinstance(c, str) else mat(c, **k))
    if bevel: m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 3; m.limit_method = 'ANGLE'
    if smooth:
        for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
def box(x, y, z, w, d, h, c, bevel=.03, rot=0, **k):  # x, y is the middle; z is the bottom
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + h / 2), rotation=(0, 0, rot)); o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return done(o, c, min(bevel, w / 3, d / 3, h / 3), **k)
def cyl(x, y, z, r, h, c, bevel=.03, n=64, r2=None, **k):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=(x, y, z + h / 2)); return done(bpy.context.object, c, min(bevel, h / 3), smooth=True, **k)
def ball(x, y, z, r, c, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y, z + r)); o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    return done(o, c, **k)
def poly(verts, faces, c, bevel=.02, **k):
    me = bpy.data.meshes.new('p'); me.from_pydata(verts, [], faces); me.update(); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o); return done(o, c, bevel, **k)
def text(s, x, y, z, size, c, rot=(0, 0, 0), depth=.02, font='IBMPlexSans-SemiBold.ttf', align='CENTER'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth; cu.align_x = align; cu.align_y = 'CENTER'; cu.font = bpy.data.fonts.load(f'{ROOT}/static/fonts/{font}', check_existing=True)
    o = bpy.data.objects.new('t', cu); o.location = (x, y, z); o.rotation_euler = rot; bpy.context.collection.objects.link(o); cu.materials.append(mat(c)); return o
def cam(target, dist, az, el, ortho=None, lens=50, shift=(0, 0)):  # degrees; the camera looks at target
    a, e = math.radians(az), math.radians(el); d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))); t = Vector(target)
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = t + d * dist; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.clip_end = 500
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    else: c.lens = lens
    c.shift_x, c.shift_y = shift; return o
def house(x, y, z, s, wall=WHITE, roof=RED, door=INK, rot=0, panels=False):
    P = bpy.data.objects.new('h', None); bpy.context.collection.objects.link(P); parts = [box(0, 0, 0, 1.2, 1, .75, wall, .02), box(.605, -.2, 0, .03, .24, .42, door, .008), box(.605, .2, .28, .03, .26, .24, SKY, .008)]
    parts += [box(k, -.505, .28, .24, .03, .24, SKY, .008) for k in (-.3, .3)]
    e, h, t = .62, .52, .05; prof = [(-e, .72), (0, .72 + h), (e, .72), (e, .72 + t), (0, .72 + h + t * 1.3), (-e, .72 + t)]
    v = [(k, a, b) for k in (-.7, .7) for a, b in prof]; n = 6
    parts.append(poly(v, [(0, 1, 4, 5), (1, 2, 3, 4), (6, 11, 10, 7), (7, 10, 9, 8)] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], roof, .008))
    parts.append(poly([(k, a, b) for k in (-.6, .6) for a, b in [(-.5, .74), (0, .74 + h * .81), (.5, .74)]], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)], wall, 0))
    if panels:
        ang = math.atan2(h, e)
        for i in range(4 if panels is True else panels):
            for j in range(2):
                f = .27 + j * .42; o = box(-.465 + i * .31, -e * f, 0, .28, .3, .035, '#17336F', .006, rough=.18); o.location.z = .72 + h * (1 - f) + t * 1.75; o.rotation_euler = (ang, 0, 0); parts.append(o)
                for q in (-.07, .07): s_ = box(-.465 + i * .31 + q, -e * f, 0, .006, .29, .004, '#9FC4F5', 0); s_.location.z = o.location.z + .021; s_.location.y -= .012; s_.rotation_euler = (ang, 0, 0); parts.append(s_)
    for o in parts: o.parent = P
    P.location = (x, y, z); P.scale = (s, s, s); P.rotation_euler = (0, 0, rot); return P
def coins(x, y, n, r=.5, h=.085, c=GOLD, seed=3):
    for i in range(n):
        dx, dy = .03 * math.sin(i * 2.1 + seed), .03 * math.cos(i * 1.7 + seed); cyl(x + dx, y + dy, i * h, r, h * .94, c, .015, metal=.35, rough=.35)
def person(x, y, c, s=1.0, z=0):
    cyl(x, y, z, .3 * s, .85 * s, c, .05 * s, r2=.15 * s); ball(x, y, z + .8 * s, .2 * s, c)

# scenes -------------------------------------------------------------------
def stairs(A):  # the RBI's policy rate since 2019: one step for each change, height is the rate from zero
    runs = []
    for d, v in series('india-repo'):
        if '2019-01' <= d <= A.get('to', '2026-12') and (not runs or runs[-1][1] != v): runs.append((d, v))
    k, n, m = .62, len(runs), A.get('mark', '2026-10')
    for i, (d, v) in enumerate(runs): box(i * k, 0, 0, k - .012, 2.5, v * .74, RED if d >= m else WHITE, .03)
    box((n + .25) * k, 0, 0, 1.5 * k + .06, 2.5, runs[-1][1] * .74, RED, .03); house((n - .05) * k, -.1, runs[-1][1] * .74, 1.05, WHITE, INK, RED, 0)
    return cam((n * k * .56, 0, 2.2), 27, -56, 24, lens=60)
def ceiling(A):  # inflation month by month, and the RBI's 6% limit as a sheet of glass
    s = [(d, v) for d, v in series('india-cpi') if A.get('from', '2025-06') <= d <= A.get('to', '2026-11')]; k = .62
    for i, (d, v) in enumerate(s): box(i * k, 0, 0, .44, 1.0, max(v, .03) * .62, RED if v > 6 else WHITE, .025)
    n = len(s) * k; g = box(n / 2 - k / 2, 0, 6 * .62 - .03, n + .7, 2.6, .05, '#DCE9FF', .01, rough=.02, glass=.92)
    for a in (-.62, n - .02):
        for b in (-1.2, 1.2): cyl(a + .02, b, 0, .035, 6 * .62, INK, 0)
    return cam((n / 2 - .2, 0, 1.9), 24, -58, 20, ortho=n * 1.14)
def table(A):  # six members: one low chair (a smaller rise), one turned away (a softer signal)
    cyl(0, 0, 1.0, 1.9, .16, WHITE, .05); cyl(0, 0, 0, .2, 1.0, INK, 0); cyl(0, 0, 0, .95, .07, INK, .02)
    for i in range(6):
        a = math.radians(60 * i - 62); X, Y = 3.0 * math.cos(a), 3.0 * math.sin(a); low, away = i == 0, i == 2; c = GOLD if low else RED if away else INK; h = .42 if low else .82; f = -1 if away else 1
        P = bpy.data.objects.new('ch', None); bpy.context.collection.objects.link(P); parts = [box(0, 0, h, 1, 1, .13, c, .04), box(.44, 0, h + .1, .12, 1, 1.25, c, .04)] + [box(p, q, 0, .1, .1, h + .02, c, .01) for p in (-.42, .42) for q in (-.42, .42)]
        for o in parts: o.parent = P
        P.location = (X, Y, 0); P.rotation_euler = (0, 0, a + (0 if f > 0 else math.pi))
        b = math.radians(60 * i - 62); q = box(1.3 * math.cos(b), 1.3 * math.sin(b), 1.17, .42, .56, .02, '#E8ECF2' if not (low or away) else c, .004, rot=b)
    return cam((0, 0, .75), 24, -70, 38, ortho=9.0)
def growth(A):  # what grew: exports, investment, household spending, imports; the state's own consumption shrank
    k = .32; cols = [RED, WHITE, BLUE, INK, GOLD]
    n = 5; h = 15.3 * k / n
    for i in range(n):  # containers, exports 15.3
        c = cols[i]; box(-2.6, .4, i * h, 1.25, 2.3, h - .03, c, .02)
        for j in range(9): box(-2.6 + .63, -.6 + j * .25, i * h + .08, .03, .08, h - .2, c, .005); 
        for j in range(5): box(-3.1 + j * .25, -.755, i * h + .08, .08, .03, h - .2, c, .005)
    H = 10.4 * k; f = 4  # a building going up, investment 10.4
    for i in range(f + 1): box(.1, .4, i * (H - .12) / f, 1.8, 1.8, .12, WHITE, .015)
    for a in (-.78, 0, .78):
        for b in (-.78, 0, .78): box(.1 + a, .4 + b, 0, .13, .13, H - .06, '#C9D0DB', .005)
    t = 5.9; box(1.35, 1.65, 0, .16, .16, t, INK, .01); box(.35, 1.65, t - .2, 3.6, .13, .13, INK, .01); box(1.95, 1.65, t - .55, .4, .34, .36, RED, .02); cyl(-1.0, 1.65, t - 1.3, .012, 1.1, INK, 0); box(-1.0, 1.65, t - 1.6, .5, .3, .28, RED, .02)
    n = 3; h = 7.1 * k / n
    for i in range(n): r = [0, .14, -.1][i]; box(2.6, -.1, i * h, 1.15, 1.15, h - .02, '#D9A066', .03, rot=r); box(2.6, -.1, i * h + .01, .22, 1.17, h - .02, '#F3E3CC', .03, rot=r)
    box(-.9, -2.1, 0, .85, .85, 1.6 * k, GOLD, .03)
    return cam((.0, 0, 2.1), 26, -62, 24, ortho=9.6)
def solar(A):  # a home with panels, and the two sums of money as coins: 22,000 and 27,455 crore, to scale
    house(-.5, .5, 0, 2.7, WHITE, RED, INK, math.radians(-8), panels=True); cyl(-.5, .5, -.02, 2.75, .05, GREEN, .02)
    coins(1.75, -2.75, 22, .5); coins(3.05, -2.35, 27, .5, seed=8); o = ball(2.7, 3.0, 4.15, .7, GOLD, rough=.6)
    for x, y, s in ((-2.55, -.6, .8), (-2.2, 2.2, 1.1)): cyl(x, y, 0, .06, .5 * s, '#6B4A2B', 0); ball(x, y, .35 * s, .42 * s, '#1E9A5A')
    return cam((.35, 0, 1.7), 24, -62, 26, ortho=8.4)
def tags(A):  # the cheapest, average and dearest loan, on show
    for i, (w, c, h) in enumerate([('Lowest', WHITE, 4.1), ('Average', GOLD, 3.3), ('Highest', RED, 2.5)]):
        x = (i - 1) * 2.15; z = h; rz = [.10, -.05, .08][i]; pr = [(-.85, -1.25), (.85, -1.25), (.85, .75), (.4, 1.25), (-.4, 1.25), (-.85, .75)]
        v = [(a, d, b) for d in (-.05, .05) for a, b in pr]; o = poly(v, [tuple(range(6)), tuple(range(11, 5, -1))] + [(j, j + 6, (j + 1) % 6 + 6, (j + 1) % 6) for j in range(6)], c, .02); o.location = (x, 0, z); o.rotation_euler = (0, 0, rz)
        r = cyl(0, 0, 0, .13, .14, INK, .01); r.location = (x, 0, z + .95); r.rotation_euler = (math.pi / 2, 0, rz)
        f = INK if i < 2 else WHITE; P = bpy.data.objects.new('q', None); bpy.context.collection.objects.link(P); P.location = (x, 0, z); P.rotation_euler = (0, 0, rz)
        for s, zz, sz in ((w, .2, .42), ('%', -.52, 1.15)): t = text(s, 0, -.065, zz, sz, f, (math.pi / 2, 0, 0), .012); t.parent = P
        cyl(x, 0, z + 1.0, .022, 6.6 - z - 1.0, INK, 0)
    b = cyl(0, 0, 0, .09, 7.4, INK, .02); b.location = (0, 0, 6.6); b.rotation_euler = (0, math.pi / 2, 0)
    for x in (-3.4, 3.4): cyl(x, 0, 0, .09, 6.6, INK, .02); box(x, 0, 0, .5, 1.6, .14, INK, .04)
    return cam((0, 0, 3.3), 26, -68, 14, ortho=9.4)
def target(A):  # forecasts: near the middle, on either side of it
    P = []
    for i, (r, c) in enumerate([(2.6, INK), (2.05, WHITE), (1.5, BLUE), (.95, RED), (.42, GOLD)]): o = cyl(0, 0, 0, r, .3 + i * .05, c, .02); o.location = (0, 0, 2.9); o.rotation_euler = (math.pi / 2, 0, 0)
    for x in (-1.5, 1.5): o = cyl(0, 0, 0, .08, 3.7, INK, 0); o.location = (x, .75, 1.7); o.rotation_euler = (-.3, 0, 0)
    import random; R = random.Random(4)
    for x, z, c in ((.75, 3.55, RED), (-1.05, 3.2, WHITE), (.35, 1.9, WHITE), (-.65, 1.75, RED), (1.6, 2.75, WHITE)):
        d = Vector((.18 + .1 * R.random(), -1, .22 + .1 * R.random())).normalized(); q = d.to_track_quat('Z', 'Y').to_euler(); b = Vector((x, -.25, z))
        for a, L, r, r2, col in ((0, .7, .012, .03, INK), (.6, .75, .07, .07, INK), (1.3, .55, .03, .03, c)): o = cyl(0, 0, 0, r, L, col, 0, r2=r2); o.location = b + d * (a + L / 2); o.rotation_euler = q
        for g in (0, math.pi / 2): o = box(0, 0, 0, .42, .015, .5, c, 0); o.location = b + d * 1.75; o.rotation_euler = q; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y') @ __import__('mathutils').Quaternion((0, 0, 1), g)
    return cam((.1, 0, 2.6), 26, -60, 12, ortho=7.6)
def receipts(A):  # three readings of one tax number, to scale
    v = [float(x) for x in A.get('v', '27.2,16.8,8.2').split(',')]
    for i, (h, c) in enumerate(zip(v, (WHITE, SKY, RED))):
        x = (i - 1) * 1.75; H = h * .19; box(x, 0, 0, 1.3, 1.3, H, c, .03)
    return cam((0, 0, 2.1), 24, -62, 27, ortho=7.6)
def tanks(A):  # reservoirs: water as a share of what each region can hold
    v = [float(x) for x in A['v'].split(',')]; low = min(v)
    for i, p in enumerate(v):
        x = (i - (len(v) - 1) / 2) * 1.5; H = 4.2; cyl(x, 0, 0, .66, .12, INK, .02); cyl(x, 0, .12, .585, H * p / 100, RED if p == low else BLUE, .02, rough=.15); cyl(x, 0, .12, .62, H, '#EAF4FF', .01, rough=.02, glass=.96); 
        for z in (.12, H + .08): bpy.ops.mesh.primitive_torus_add(major_radius=.63, minor_radius=.03, major_segments=64, location=(x, 0, z)); done(bpy.context.object, INK)
    return cam((0, 0, 2.1), 24, -66, 20, ortho=9.0)
def ten(A):  # ten charts: nine blocks and a pencil as the tenth
    import random; R = random.Random(8); cols = [WHITE, BLUE, WHITE, GOLD, WHITE, GREEN, WHITE, SKY, WHITE]
    for i in range(9): box((i - 4.5) * .78, 0, 0, .56, 1.1, .9 + i * .22 + .5 * R.random(), cols[i], .03)
    x = 4.5 * .78; cyl(x, 0, 0, .36, .35, '#F08FA3', .04, n=48); cyl(x, 0, .35, .37, .22, '#C9D0DB', 0, metal=.6, rough=.3); cyl(x, 0, .57, .36, 3.1, RED, .02, n=6); cyl(x, 0, 3.67, .36, .72, '#E9C79B', 0, n=48, r2=.09); cyl(x, 0, 4.36, .1, .2, INK, 0, n=32, r2=.01)
    return cam((0, 0, 1.9), 24, -62, 22, ortho=9.6)
def horn(A):  # an announcement: a megaphone, and the things the site covers coming out of it
    from mathutils import Quaternion
    d = Vector((1, 0, .3)).normalized(); q = d.to_track_quat('Z', 'Y'); b = Vector((-3.1, 0, 1.55))
    for a, L, r, r2, c in ((0, .5, .42, .42, INK), (.5, 2.5, .42, 1.5, RED), (2.98, .16, 1.58, 1.58, WHITE)): o = cyl(0, 0, 0, r, L, c, .02, r2=r2); o.location = b + d * (a + L / 2); o.rotation_euler = q.to_euler()
    o = cyl(0, 0, 0, 1.34, .02, INK, 0); o.location = b + d * 3.15; o.rotation_euler = q.to_euler()
    box(-2.35, 0, 0, .34, .34, 1.75, INK, .06); box(-2.35, 0, 0, 1.3, 1.3, .14, INK, .05)
    house(1.55, -.55, 0, 1.15, WHITE, BLUE, RED, math.radians(-12))
    for i, h in enumerate((.7, 1.15, 1.7, 2.4)): box(2.0 + i * .52, 1.35, 0, .4, .7, h, GREEN if i < 3 else WHITE, .03)
    coins(3.1, -.75, 9, .42); coins(3.95, -.15, 15, .42, seed=8)
    box(2.45, -2.05, 0, .85, 1.1, .3, SKY, .03, rot=.25); box(2.47, -2.02, .3, .78, 1.0, .22, WHITE, .03, rot=-.1)
    return cam((.45, 0, 1.5), 26, -66, 20, ortho=9.0)
def quiz(A):  # a question mark among five blocks, one for each question
    t = text('?', 0, 0, 2.12, 5.4, RED, (math.pi / 2, 0, math.radians(18)), .42, 'IBMPlexSans-SemiBold.ttf'); box(0, 0, 0, 2.6, 1.7, .3, INK, .05, rot=math.radians(18))
    for i, (x, y, c) in enumerate(((-2.9, .5, WHITE), (-2.2, -1.5, BLUE), (2.2, -1.7, GOLD), (3.1, .2, WHITE), (2.5, 1.7, GREEN))): box(x, y, 0, .9, .9, .9, c, .06, rot=.3 * i)
    return cam((0, 0, 2.0), 26, -70, 18, ortho=8.8)

def ingot(x, y, z, c=GOLD, rot=0, s=1.0):
    a, b, p, q, h = .5*s, .24*s, .41*s, .16*s, .25*s
    v = [(-a,-b,0),(a,-b,0),(a,b,0),(-a,b,0),(-p,-q,h),(p,-q,h),(p,q,h),(-p,q,h)]
    o = poly(v, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], c, .02, **(dict(metal=.45, rough=.3) if c == GOLD else {})); o.location = (x, y, z); o.rotation_euler = (0, 0, rot); return o
def pile(x, y, rows, c=GOLD, s=1.0):
    for k, (nx, ny) in enumerate(rows):
        for i in range(nx):
            for j in range(ny): ingot(x + (i - (nx-1)/2)*1.04*s, y + (j - (ny-1)/2)*.52*s, k*.255*s, c, 0, s)
def gate(A):
    box(-3.0, .1, 0, 1.25, 1.25, 2.3, WHITE, .04); box(-3.0, .1, 2.3, 1.6, 1.6, .2, RED, .04); box(-3.0, -.54, 1.0, .8, .04, .75, SKY, .01); box(-2.0, -.2, 0, .3, .3, 1.35, INK, .03)
    for i in range(8): box(-1.6 + i*.55, -.2, 1.08, .55, .16, .2, RED if i % 2 == 0 else WHITE, .01)
    box(2.72, -.2, 0, .16, .16, 1.08, INK, .02); pile(.35, 1.75, [(3,4),(3,3),(3,2),(2,2),(2,1)], s=1.12)
    for x, y, r in ((3.75, .9, -.9), (3.7, -.75, -1.5), (2.7, -1.75, -2.6), (1.3, -2.0, -3.1)): ingot(x, y, 0, GOLD, r, 1.0)
    return cam((.45, 0, 1.2), 26, -68, 27, ortho=9.6)
def tenbars(A):
    for i in range(10): ingot((i % 5 - 2)*1.25, .55 - (i // 5)*1.35, 0, GOLD if i < 3 else '#C3C9D3', 0, 1.12)
    return cam((0, -.1, .1), 24, -78, 38, ortho=7.4)
def side(A):
    for i in range(3): ingot(-3.35, -.9 + i*.6, 0, GOLD, 0, .92)
    pile(1.2, 0, [(5,4),(5,3),(5,2),(5,1)], s=.86); return cam((-.25, 0, .5), 24, -64, 36, ortho=8.6)
def spend(A):
    for i in range(15): r = .05*math.sin(i*2.3); box(-1.7, .1, i*.2, 2.1, 1.15, .185, '#2E9B6E', .01, rot=r); box(-1.7, .1, i*.2+.002, .42, 1.17, .186, WHITE, .01, rot=r)
    box(1.75, 0, 0, 1.7, 1.5, .75, BLUE, .08); box(1.75, 0, .75, 1.45, 1.25, .12, WHITE, .05)
    bpy.ops.mesh.primitive_torus_add(major_radius=.42, minor_radius=.075, major_segments=96, minor_segments=24, location=(1.75, 0, 1.28), rotation=(math.pi/2, 0, .25)); o = bpy.context.object; done(o, GOLD, metal=.6, rough=.25)
    for p in o.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.17, location=(1.75, 0, 1.84)); done(bpy.context.object, SKY, rough=.05); return cam((.1, 0, 1.2), 24, -70, 22, ortho=7.4)

def pil(x, y, rows, s=1.0, r=-.42, c=GOLD):
    q, w = math.cos(r), math.sin(r)
    for k, (nx, ny) in enumerate(rows):
        for i in range(nx):
            for j in range(ny):
                u, v = (i - (nx-1)/2)*1.05*s, (j - (ny-1)/2)*.53*s; ingot(x + u*q - v*w, y + u*w + v*q, k*.255*s, c, r, s)
def world_(A):
    U = 8.6; X = [(i - 2)*U for i in range(5)]
    a = X[0]  # the gate
    box(a-3.05, .5, 0, 1.2, 1.2, 2.2, WHITE, .04); box(a-3.05, .5, 2.2, 1.55, 1.55, .2, RED, .04); box(a-3.05, -.115, 1.0, .75, .04, .7, SKY, .01); box(a-2.1, .1, 0, .28, .28, 1.3, INK, .03)
    for i in range(8): box(a-1.72 + i*.5, .1, 1.04, .5, .15, .19, RED if i % 2 == 0 else WHITE, .01)
    box(a+2.2, .1, 0, .15, .15, 1.04, INK, .02); pil(a+.35, 2.2, [(3,5),(3,4),(3,3),(2,3),(2,2),(1,2)], 1.05, -.3)
    # the way round: a dashed line on the ground through every slide
    pts = [(a+1.9, 2.3), (a+3.1, 1.9), (a+3.45, .7), (a+2.9, -.5), (a+2.95, -1.35), (a+4.3, -1.75), (X[1]-2, -1.95), (X[1], -2.0), (X[1]+2.5, -1.95), (X[1]+4.3, -1.6), (X[2]-2.6, -1.75), (X[2], -2.0), (X[2]+2.9, -2.0), (X[2]+4.3, -1.7), (X[3]-2, -1.95), (X[3], -2.0), (X[3]+2.4, -1.95), (X[3]+4.3, -1.7), (X[4]-2, -2.0), (X[4]+.6, -2.0), (X[4]+1.9, -1.35)]
    V = [Vector((x, y, 0)) for x, y in pts]; P = []
    for i in range(len(V)-1):
        p0, p1, p2, p3 = V[max(i-1, 0)], V[i], V[i+1], V[min(i+2, len(V)-1)]
        for t in [k/30 for k in range(30)]: P.append(.5*((2*p1) + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t**3))
    d = 0; nxt = 0
    for i in range(1, len(P)):
        v = P[i]-P[i-1]; d += v.length
        if d >= nxt: box(P[i].x, P[i].y, 0, .3, .09, .02, RED, .005, rot=math.atan2(v.y, v.x)); nxt = d + .52
    for x, y, r in ((a+3.42, .75, -1.2), (X[0]+U/2, -1.78, -.12), (X[1]+U/2, -1.6, .05), (X[2]+U/2, -1.7, .1), (X[3]+U/2, -1.7, .1)): ingot(x, y, .02, GOLD, r, 1.02)
    for i in range(10): ingot(X[1] + (i % 5 - 2)*1.42 - (i//5)*.0, 1.75 - (i // 5)*1.75, 0, GOLD if i < 3 else '#BFC6D1', -.36, 1.28)
    for i in range(3): ingot(X[2]-2.85, -.35 + i*.72, 0, GOLD, -.42, 1.1)
    pil(X[2]+1.0, 1.1, [(4,4),(4,4),(4,4),(2,1)], 1.1)
    coins(X[3]-2.6, .8, 10, .98, .2); coins(X[3]-.15, .8, 7, .98, .2, seed=8); q = X[3]+2.65
    box(q, .8, 0, 1.75, 1.5, .75, BLUE, .08, rot=-.25); box(q, .8, .75, 1.5, 1.25, .12, WHITE, .05, rot=-.25)
    bpy.ops.mesh.primitive_torus_add(major_radius=.46, minor_radius=.085, major_segments=96, minor_segments=24, location=(q, .8, 1.32), rotation=(math.pi/2, 0, -.25)); o = bpy.context.object; done(o, GOLD, metal=.6, rough=.25)
    for p in o.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.2, location=(q, .8, 1.95)); done(bpy.context.object, SKY, rough=.05)
    pil(X[4]-2.0, 1.2, [(4,4)]*4, .82); pil(X[4]+2.05, 1.2, [(4,4)]*3 + [(2,1)], .82)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)

def onion(x, y, z, r=.4, c='#9B2C63', rot=(0, 0, 0)):
    pr = [(0, 0), (.35, .02), (.72, .16), (.95, .42), (1.0, .72), (.9, 1.02), (.66, 1.27), (.36, 1.44), (.17, 1.6), (.12, 1.85), (.07, 2.05), (0, 2.06)]; n = 72; v, f = [], []
    for a, h in pr:
        for i in range(n): t = 2*math.pi*i/n; k = a*(1 + .028*math.cos(12*t)); v.append((k*math.cos(t), k*math.sin(t), h - .72))
    for j in range(len(pr)-1):
        for i in range(n): f.append((j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i))
    o = poly(v, f, c, 0, rough=.35)
    for p in o.data.polygons: p.use_smooth = True
    o.scale = (r, r, r*.92); o.rotation_euler = rot; o.location = (x, y, z + r*.67); return o
def potato(x, y, z, r=.4, rot=0, c='#C9985A'):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r); o = bpy.context.object
    for w in o.data.vertices: a = w.co; k = 1 + .07*math.sin(5*a.x/r + rot*3) + .05*math.cos(4*a.y/r + rot); w.co = Vector((a.x*1.28*k, a.y*.92*k, a.z*.82*k))
    for p in o.data.polygons: p.use_smooth = True
    done(o, c, rough=.75); o.rotation_euler = (0, 0, rot); o.location = (x, y, z + r*.8); return o
def tomato(x, y, z, r=.4):
    o = ball(x, y, z, r, RED, rough=.25); o.scale = (1, 1, .85); o.location.z = z + r*.85
    for i in range(5): t = i*1.257; q = box(x + .16*math.cos(t)*r*2, y + .16*math.sin(t)*r*2, z + r*1.62, r*.55, r*.16, r*.08, GREEN, .005, rot=t)
def crate(x, y, w, d, h, rot=0, c='#D9A066'):
    P = bpy.data.objects.new('cr', None); bpy.context.collection.objects.link(P); parts = [box(0, 0, 0, w, d, .06, '#B98347', .01)]
    for k in range(3):
        z = .06 + k*(h - .06)/3
        parts += [box(0, s_*d/2, z, w, .06, (h - .06)/3 - .07, c, .012) for s_ in (-1, 1)] + [box(s_*w/2, 0, z, .06, d, (h - .06)/3 - .07, c, .012) for s_ in (-1, 1)]
    parts += [box(a*(w/2 - .05), b*(d/2 - .05), 0, .11, .11, h, '#B98347', .01) for a in (-1, 1) for b in (-1, 1)]
    for o in parts: o.parent = P
    P.location = (x, y, 0); P.rotation_euler = (0, 0, rot)
def trail(pts, gap=.52, c=RED):
    V = [Vector((x, y, 0)) for x, y in pts]; P = []
    for i in range(len(V)-1):
        p0, p1, p2, p3 = V[max(i-1, 0)], V[i], V[i+1], V[min(i+2, len(V)-1)]
        for t in [k/30 for k in range(30)]: P.append(.5*((2*p1) + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t + (3*p1-p0-3*p2+p3)*t**3))
    d = 0; nxt = 0
    for i in range(1, len(P)):
        v = P[i]-P[i-1]; d += v.length
        if d >= nxt: box(P[i].x, P[i].y, 0, .3, .09, .02, c, .005, rot=math.atan2(v.y, v.x)); nxt = d + gap
def onions_(A):
    import random; R = random.Random(4); U = 8.6; X = [(i - 2)*U for i in range(5)]; a = X[0]
    crate(a-1.05, 1.6, 4.4, 2.3, 1.15, -.06)  # a full crate, and one onion rolling off
    for i in range(6):
        for j in range(3):
            x, y = a-1.05 + (i-2.5)*.7, 1.6 + (j-1)*.68; k = (i*2 + j) % 4
            if k == 0: tomato(x, y, .85, .37)
            elif k == 2: onion(x, y, .82, .37, rot=(R.uniform(-.3, .3), R.uniform(-.3, .3), 0))
            else: potato(x, y, .85, .36, R.uniform(0, 3))
    for x, y, r in ((a-1.9, 1.3, .4), (a-.6, 1.7, .9)): potato(x, y, 1.42, .38, r)
    onion(a-1.25, 1.75, 1.4, .42, rot=(.1, .2, 0)); tomato(a+.05, 1.35, 1.42, .38)
    trail([(a+1.5, 1.9), (a+2.6, 1.6), (a+3.2, .4), (a+2.7, -.7), (a+3.0, -1.5), (a+4.3, -1.8), (X[1]-2, -1.95), (X[1], -2.0), (X[1]+2.5, -1.95), (X[1]+4.3, -1.7), (X[2]-2.6, -1.85), (X[2], -2.0), (X[2]+2.9, -2.0), (X[2]+4.3, -1.75), (X[3]-2, -1.95), (X[3], -2.0), (X[3]+2.4, -1.95), (X[3]+4.3, -1.75), (X[4]-2, -1.95), (X[4]+.3, -1.95), (X[4]+1.3, -1.5)])
    onion(a+3.15, .15, 0, .46, rot=(0, 1.1, .4))
    for i in range(1, 5): onion(X[i]-U/2, -1.78, 0, .43, rot=(0, 1.2 + .3*i, .2*i))
    for q, n in ((X[1]-1.95, 0), (X[1]+1.95, 1)):  # two crates: mixed vegetables, potatoes
        crate(q, 1.2, 3.1, 2.0, 1.0, .0)
        for i in range(4):
            for j in range(3):
                x, y = q + (i-1.5)*.72, 1.2 + (j-1)*.6
                if n: potato(x, y, .72, .36, R.uniform(0, 3))
                elif (i + j) % 3 == 0: tomato(x, y, .72, .35)
                elif (i + j) % 3 == 1: potato(x, y, .72, .34, R.uniform(0, 3))
                else: onion(x, y, .7, .34)
        if n:
            for i, r in ((-1, .3), (0, 1.2), (1, 2.2)): potato(q + i*.7, 1.0, 1.24, .37, r)
            potato(q + .3, 1.35, 1.75, .36, .6)
    for i in range(31): onion(X[2] + (i % 8 - 3.5)*.94, 2.9 - (i // 8)*1.12, 0, .4, '#9B2C63' if i < 29 else '#AEB6C2')
    coins(X[3]-1.9, 1.0, 9, .95, .112); coins(X[3]+1.6, 1.0, 22, .95, .112, seed=8)
    potato(X[3]-1.9, 1.0, 9*.112, .48, .4); onion(X[3]+1.6, 1.0, 22*.112, .52)
    b = X[4]-.2  # a store: open shed with crates, some onions gone bad
    box(b, 2.6, 0, 6.6, .12, 1.95, '#D9A066', .02)
    for x in (-3.2, 3.2): box(b+x, 1.85, 0, .14, 1.5, 1.88, '#D9A066', .02)
    o = box(b, 1.95, 1.88, 7.1, 1.5, .13, RED, .02); o.rotation_euler = (math.radians(4), 0, 0)
    for q in (-1.65, 1.65):
        crate(b+q, .7, 2.8, 1.5, .85)
        for i in range(4):
            for j in range(2): onion(b+q + (i-1.5)*.64, .7 + (j-.5)*.62, .6, .34, '#4A3B40' if (i*3 + j*2 + (q > 0)) % 5 == 0 else '#9B2C63', rot=(R.uniform(-.3, .3), R.uniform(-.3, .3), 0))
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)

def tree(x, y, s=1.0, c='#1E9A5A'):
    cyl(x, y, 0, .08*s, .75*s, '#6B4A2B', 0); ball(x, y, .55*s, .55*s, c); ball(x+.22*s, y-.05, .95*s, .38*s, c)
def clock(x, y, z, r, h, m):  # a round clock facing the reader
    def disc(rr, d, c, yy): o = cyl(0, 0, 0, rr, d, c, .02); o.rotation_euler = (math.pi/2, 0, 0); o.location = (x, yy, z); return o
    disc(r, .3, INK, y); disc(r*.88, .06, WHITE, y-.16)
    for i in range(12): t = math.radians(30*i); q = box(0, 0, 0, .05*r, .03, .14*r, INK, 0); q.location = (x + .72*r*math.sin(t), y-.2, z + .72*r*math.cos(t)); q.rotation_euler = (0, t, 0)
    for deg, L, w, c in ((30*(h % 12) + m/2, .48, .1, INK), (6*m, .7, .07, RED)):
        t = math.radians(deg); q = box(0, 0, 0, w*r, .04, L*r, c, 0); q.location = (x + L*r/2*math.sin(t), y-.24, z + L*r/2*math.cos(t)); q.rotation_euler = (0, t, 0)
def flat(s_, x, y, size, c): o = text(s_, x, y, .075, size, c, depth=.004); o.scale = (1, 1.75, 1); return o
def coach(x, y, w, nose=0):
    box(x, y, .3, w-.08, 1.25, 1.55, WHITE, .1); box(x, y-.635, .62, w-.1, .03, .16, RED, .005); n = max(1, int(w/.78))
    for i in range(n):
        q = x + (i-(n-1)/2)*w/n
        if i % 2 == 1: box(q, y-.64, .42, .42, .03, 1.15, '#C9D0DB', .01); box(q, y-.66, 1.0, .3, .03, .45, INK, .01)
        else: box(q, y-.64, .98, .52, .03, .5, INK, .02)
def metro_(A):
    U = 8.6; X = [(i-2)*U for i in range(5)]; a = X[0]; t0 = X[1]-U/2; k = 3*U/70; T = lambda m: t0 + k*m
    # one minute is the same width everywhere: 20 on foot, 12 waiting, 25 on the train, 13 on foot
    for p, q, c, s_, tc in ((0, 20, WHITE, '20 min walk', INK), (20, 32, '#FF9DB4', '12 min wait', INK), (32, 57, GOLD, '25 min on the train', INK), (57, 70, WHITE, '13 min walk', INK)):
        box((T(p)+T(q))/2, -1.95, 0, T(q)-T(p)-.05, 1.15, .07, c, .01); 
        if q == 57: flat('25 min', (T(p)+X[2]+U/2)/2, -1.95, .5, tc); flat('on the train', (X[2]+U/2+T(q))/2 , -1.95, .5, tc)
        elif q == 32: flat('12 min wait', (X[1]+U/2+T(q))/2, -1.95, .5, tc)
        else: flat(s_, (T(p)+T(q))/2, -1.95, .5, tc)
    house(a-2.3, 1.5, 0, 2.0, WHITE, RED, INK, 0); tree(a-3.7, 2.6, 1.1); clock(a+1.75, 1.6, 1.75, 1.4, 8, 0); box(a+1.75, 1.75, 0, .5, .3, .5, INK, .05); person(a-.55, -.35, RED, 1.25)
    for x, y, s_ in ((T(2.5), 1.9, 1.3), (T(7), 2.5, 1.6), (T(12.2), 1.9, 1.2)): tree(x, y, s_)
    for m, c in ((3, '#8FB0F5'), (6.4, '#C2D3FA'), (9.8, RED)): person(T(m), -.35, c, 1.15)
    q = T(18.3)  # the way into the station
    for d in (-1.0, 1.0): box(q+d, 1.0, 0, .24, .5, 2.2, WHITE, .03)
    box(q, 1.0, 2.2, 2.5, .8, .45, RED, .05); text('METRO', q, .58, 2.43, .36, WHITE, (math.pi/2, 0, 0), .01); box(q, 1.4, 0, 1.8, .2, 2.2, INK, .01)
    cols = [WHITE, GOLD, GREEN, WHITE, '#FF9DB4', ORANGE, WHITE, GOLD]
    box((T(21.8)+T(31.4))/2, 1.0, 0, T(31.4)-T(21.8), 2.7, .16, '#C9D0DB', .02)
    for i in range(8): person(T(23) + (i % 4)*.82 + (i//4)*.35, 1.7-(i//4)*.95, RED if i == 6 else cols[i], 1.05, .16)
    L = (T(57)-T(32)-.3)/3
    box((T(32)+T(57))/2, 1.0, 0, T(57)-T(32), 1.9, .16, '#93A0B5', .01)
    for i in range(3): coach(T(32)+.15 + L*(i+.5), 1.0, L)
    person(T(61.3), -.3, RED, 1.15); tree(T(59.5), 2.2, 1.2); b = T(66)  # the office
    box(b, 1.7, 0, 2.6, 1.6, 4.0, WHITE, .04); box(b, .88, 0, .6, .04, .85, INK, .01)
    for i in range(4):
        for j in range(4):
            if not (j == 0 and i in (1, 2)): box(b+(i-1.5)*.58, .88, .35 + j*.92, .36, .03, .55, SKY, .01)
    z = X[4]; box(z-.75, 1.4, .32, 4.3, 1.4, 1.75, RED, .12); box(z-.75, .69, 1.1, 3.9, .03, .62, INK, .02)
    for i in range(1, 5): box(z-.75-1.95+i*.78, .67, 1.1, .07, .03, .62, RED, 0)
    for d in (-2.1, .65): o = cyl(0, 0, 0, .38, .3, INK, .03); o.rotation_euler = (math.pi/2, 0, 0); o.location = (z+d, .78, .38)
    box(z-.75, .68, .72, 4.2, .03, .12, WHITE, 0); cyl(z+2.55, .9, 0, .05, 2.6, INK, 0); box(z+2.55, .85, 2.2, 1.0, .08, .6, GOLD, .03); text('BUS', z+2.55, .78, 2.5, .33, INK, (math.pi/2, 0, 0), .01); person(z+3.25, .3, RED, 1.1)
    f = 7.4/70; l = z-3.7
    box(l+35*f, -.95, 0, 70*f, .8, .07, '#D8A100', .01); box(l+27.5*f, -2.05, 0, 55*f, .8, .07, WHITE, .01); flat('70 min now', l+35*f, -.95, .38, INK); flat('55 min with a bus', l+27.5*f, -2.05, .38, INK)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)

def up(s_, x, y, z, size, c): return text(s_, x, y, z, size, c, (math.pi/2, 0, 0), .01)
def arrow(x, y, z, r, c, down=False):
    k = -1 if down else 1; v = [(x+a*r, y+d, z+k*b*r) for d in (-.05, .05) for a, b in ((-1, -.7), (1, -.7), (0, .9))]; return poly(v, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], c, .01)
def hcyl(x, y, z, r, d, c, axis='y', **k):
    o = cyl(0, 0, 0, r, d, c, .02, **k); o.rotation_euler = (math.pi/2, 0, 0) if axis == 'y' else (0, math.pi/2, 0); o.location = (x, y, z); return o
def tor(x, y, z, R_, r, c, rot=(math.pi/2, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, major_segments=64, minor_segments=20, location=(x, y, z), rotation=rot); o = bpy.context.object; done(o, c, rough=.6)
    for p in o.data.polygons: p.use_smooth = True
    return o
def barrel(x, y, r=1.0, h=2.3):
    cyl(x, y, 0, r, h, BLUE, .06); 
    for z in (.03, h*.33, h*.66, h-.09): cyl(x, y, z, r*1.05, .1, '#1B45B3', .02)
    cyl(x+r*.45, y, h, .16, .06, INK, .01); o = up('$100', x, y-r-.02, h*.5, .62, WHITE)
def board(x, y, z, w, h, a, b):  # an exchange-counter sign
    box(x, y, z, w, .16, h, INK, .05); up(a, x, y-.1, z+h*.72, .3, '#C9D0DB'); up(b, x, y-.1, z+h*.32, .6, GOLD)
    for d in (-w*.36, w*.36): box(x+d, y+.02, 0, .1, .1, z, INK, .01)
def hundred(x, y, extra):  # ninety-four gold coins, and the extra ones in white; ten to a stack
    n = 0
    for i in range(10):
        X_, Y_ = x + (i % 5 - 2)*.72, y + .75 - (i//5)*.95
        for j in range(10):
            if n >= 94: break
            cyl(X_ + .02*math.sin(j*2.1+i), Y_ + .02*math.cos(j*1.7+i), j*.115, .33, .108, GOLD, .012, metal=.35, rough=.35); n += 1
    for j in range(extra): cyl(x + 1.44 + .02*math.sin(j*2), y - 1.25, j*.2, .42, .185, WHITE, .015)
def pump(x, y, price, s_=1.0):
    box(x, y, 0, 1.75, 1.0, .18, INK, .03); box(x, y, .18, 1.5, .85, 2.55, WHITE, .1); box(x, y-.43, 1.6, 1.2, .04, .8, INK, .03); up(price, x, y-.47, 2.0, .42, GOLD); box(x, y-.43, .5, 1.2, .03, .7, RED, .02); up('PETROL', x, y-.46, .85, .24, WHITE)
    box(x+.86, y, 1.2, .2, .3, .55, INK, .04); tor(x+1.05, y-.1, .95, .42, .05, INK, (math.pi/2, 0, 0))
def car(x, y, c, s_=1.0):
    box(x, y, .24*s_, 2.5*s_, 1.15*s_, .55*s_, c, .12*s_); box(x-.1*s_, y, .78*s_, 1.4*s_, 1.0*s_, .5*s_, c, .16*s_); box(x-.1*s_, y-.505*s_, .84*s_, 1.12*s_, .02, .32*s_, INK, .02)
    for d in (-.78, .78): hcyl(x+d*s_, y-.52*s_, .27*s_, .27*s_, .18*s_, INK); hcyl(x+d*s_, y-.62*s_, .27*s_, .13*s_, .03*s_, WHITE)
def petrol_(A):
    U = 8.6; X = [(i-2)*U for i in range(5)]
    for i, (rate, ex) in enumerate((('₹94', 0), ('₹97', 3), ('₹100', 6))):
        x = X[i]; barrel(x-2.6, .9); hundred(x+1.75, .35 if i < 2 else .35, ex) if i < 2 else None
        if i < 2: board(x+1.75, 2.9, 1.35, 2.7, 1.25, '$1 costs', rate)
    x = X[2]; hundred(x+.35, .35, 6); pump(x+3.15, 1.1, '₹106.63')
    x = X[3]  # who could carry the extra: the driver, the oil company, the government
    car(x-2.75, .9, RED, .92); 
    cyl(x, 1.3, 0, .82, 1.45, WHITE, .05); cyl(x, 1.3, 1.45, .82, .2, WHITE, .02, r2=.3); box(x, .47, .55, 1.1, .05, .5, BLUE, .02); up('OIL', x, .43, .8, .34, WHITE)
    g = x+2.75; box(g, 1.2, 0, 2.3, 1.2, .16, WHITE, .02); box(g, 1.2, 1.22, 2.3, 1.2, .16, WHITE, .02)
    for i in range(5): cyl(g + (i-2)*.45, .72, .16, .11, 1.06, WHITE, .01)
    box(g, 1.45, .16, 1.9, .6, 1.06, '#C9D0DB', .01); poly([(g+a, y, z) for y in (.6, 1.8) for a, z in ((-1.2, 1.38), (1.2, 1.38), (0, 2.0))], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], WHITE, .01)
    for q in (x-2.75, x, g):
        for j in range(6): cyl(q + .03*math.sin(j*2), -1.35, j*.13, .42, .122, WHITE, .012)
    x = X[4]; barrel(x-2.75, .9, .95, 2.2); car(x+.1, .0, RED, 1.05); pump(x+2.75, 1.0, '+₹180')
    pass
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)
def tag0(x, z, s_, y=-.0, w=1.25, c=INK, arr=None):
    box(x, y, z, w, .06, .52, WHITE, .02)
    if s_: up(s_, x + (0 if arr is None else .18), y-.04, z+.26, .34, c)
    if arr: arrow(x - (0 if not s_ else w*.3), y-.06, z+.26, .17, GREEN if arr == 'd' else RED, arr == 'd')
def gst_(A):
    HI, LO, TH, TL, TY = 2.5, .64, 2.02, .16, -.36; U = 8.6; X = [(i-2)*U for i in range(5)]
    KEEP = set(); before = set(bpy.data.objects)
    def tag(*a):
        old = set(bpy.data.objects); tag0(*a); KEEP.update(set(bpy.data.objects) - old)
    def shelf(x):
        old = set(bpy.data.objects)
        box(x, 1.0, 0, 7.7, .12, 4.0, '#E9EDF2', .02)
        for z in (.5, 2.36): box(x, .35, z, 7.7, 1.3, .14, WHITE, .02)
        for d in (-3.85, 3.85): box(x+d, .35, 0, .12, 1.42, 4.0, WHITE, .02)
        KEEP.update(set(bpy.data.objects) - old)
    S = [-2.6, 0, 2.6]
    def soap(x, z): box(x-.3, 1.0, z, .95, .5, .4, PINK, .06); box(x+.1, 1.2, z+.4, .95, .5, .4, SKY, .06)
    def biscuits(x, z):
        for i, c in enumerate((RED, BLUE, ORANGE)): box(x+(i-1)*.5, 1.15, z, .42, .5, .95, c, .03); box(x+(i-1)*.5, .89, z+.35, .3, .02, .3, WHITE, .01)
    def bottle(x, z):
        for i, c in enumerate((GREEN, '#8B5CC7', SKY)): cyl(x+(i-1)*.52, 1.1, z, .21, .72, c, .04); cyl(x+(i-1)*.52, 1.1, z+.72, .1, .2, WHITE, .02)
    def tins(x, z):
        for i in range(5): cyl(x+((i % 3)-1)*.5 + (0 if i < 3 else .25), 1.1, z + (0 if i < 3 else .47), .23, .44, (RED, GREEN, BLUE, ORANGE, PINK)[i], .02); 
    def sack(x, z): o = box(x, 1.15, z, 1.05, .6, .95, '#E6D2B0', .16); box(x, .84, z+.3, .6, .03, .35, GREEN, .01)
    def brush(x, z):
        for i, c in enumerate((RED, WHITE)): box(x-.1, 1.0+i*.3, z+i*.0, 1.25, .26, .26, c, .06); cyl(x+.62, 1.0+i*.3, z, .001, .001, c, 0)
        box(x, 1.25, z+.27, 1.2, .3, .26, BLUE, .05)
    day = [biscuits, soap, bottle, tins, sack, brush]
    def fill(x, tags, arr=None, c=INK):
        for i, f in enumerate(day): f(x+S[i % 3], HI if i < 3 else LO); tag(x+S[i % 3], TH if i < 3 else TL, tags[i], TY, 1.3, c, arr)
    shelf(X[0]); fill(X[0], ['?']*6)
    # one item, to show the arithmetic
    shelf(X[1]); x = X[1]
    for f, q, z in ((biscuits, 0, HI), (soap, 1, HI), (tins, 0, LO), (sack, 1, LO)): pass
    box(x-1.95, 1.1, HI, 1.1, .7, 1.05, RED, .05); box(x-1.95, .74, HI+.36, .75, .02, .35, WHITE, .01); box(x+1.95, 1.1, HI, 1.1, .7, 1.05, RED, .05); box(x+1.95, .74, HI+.36, .75, .02, .35, WHITE, .01)
    tag(x-1.95, TH, '₹118', TY, 1.5); tag(x+1.95, TH, '₹105', TY, 1.5, GREEN); KEEP.update([up('18% tax', x-1.95, -.1, 1.15, .5, INK), up('5% tax', x+1.95, -.1, 1.15, .5, GREEN)])
    shelf(X[2]); x = X[2]; q = S
    old = set(bpy.data.objects); car(x+S[0], 1.2, RED, .8)
    for o in set(bpy.data.objects) - old: o.location.z += HI
    k = S[1]+x; box(k, 1.3, HI+.3, 1.9, .5, .62, WHITE, .1); box(k, 1.04, HI+.38, 1.6, .03, .1, INK, .01); box(k+.65, 1.04, HI+.7, .2, .03, .08, GREEN, 0)
    tor(x+S[2], 1.2, HI+.58, .42, .17, INK); hcyl(x+S[2], 1.2, HI+.58, .26, .12, '#C9D0DB')
    b = x+S[1]  # a bicycle below
    for d in (-.55, .55): tor(b+d, 1.0, LO+.43, .38, .045, INK); hcyl(b+d, 1.0, LO+.43, .05, .1, INK)
    def rod(x1, z1, x2, z2, c): L = math.hypot(x2-x1, z2-z1); o = cyl(0, 0, 0, .035, L, c, 0); o.location = ((x1+x2)/2, 1.0, (z1+z2)/2 + .5); o.rotation_euler = (0, math.atan2(x2-x1, z2-z1), 0)
    for u in ((-.55, .57, -.2, 1.05), (-.2, 1.05, .38, 1.05), (.38, 1.05, .0, .55), (-.2, 1.05, .0, .55), (-.55, .57, .0, .55), (.55, .57, .34, 1.2)): rod(b+u[0], u[1], b+u[2], u[3], RED)
    box(b-.24, 1.0, 1.58, .28, .14, .07, INK, .02); rod(b+.2, 1.24, b+.42, 1.2, INK)
    for i in range(6):
        tag(x+S[i % 3], TH if i < 3 else TL, '', TY, .8, INK, 'd')
    box(x+S[0], 1.2, LO, 1.0, .7, 1.05, WHITE, .06); hcyl(x+S[0], .84, LO+.51, .33, .04, SKY); hcyl(x+S[0], .83, LO+.51, .24, .05, INK)
    box(x+S[2], 1.2, LO, .95, .7, 1.12, '#C9D0DB', .05); box(x+S[2], .84, LO+.71, .9, .02, .03, INK, 0); box(x+S[2]+.33, .82, LO+.81, .05, .04, .22, INK, 0)
    shelf(X[3]); fill(X[3], ['']*6, 'u'); shelf(X[4]); fill(X[4], ['?']*6, None, RED)
    for o in set(bpy.data.objects) - before - KEEP: o.location.y -= .85
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)
def chair(x, y, c=WHITE, s_=1.0):
    box(x, y, .42*s_, .72*s_, .68*s_, .1*s_, '#C9D0DB', .03); box(x, y+.32*s_, .5*s_, .72*s_, .09*s_, .72*s_, c, .03)
    for a in (-.3, .3):
        for b in (-.27, .27): box(x+a*s_, y+b*s_, 0, .07*s_, .07*s_, .44*s_, INK, .005)
def jobs_(A):
    U = 8.6; X = [(i-2)*U for i in range(5)]
    for i, who in enumerate(([16], [3, 11, 16], [3, 6, 11, 16, 18], [3, 11, 16])):
        for n in range(20):
            x, y = X[i] + (n % 10 - 4.5)*.8, 2.0 - (n//10)*2.6; chair(x, y, WHITE, .95)
            if n in who: person(x, y-.06, RED, .98, .49)
    x = X[4]; k = 0  # a hundred young women in cities: 16 in work, 6 looking, 78 in neither group
    for r in range(5):
        for c_ in range(20):
            n = r*20 + c_; col = WHITE if n < 16 else RED if n < 22 else '#5B6472'; person(x + (c_-9.5)*.395, -1.35 + r*1.0, col, .62)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)
def glow(c, e=1.0):  # a lit window: it shines its own colour
    k = ('glow', c, e)
    if k not in MATS:
        m = mat(c, .5, 0, 0).copy(); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = lin(c); b.inputs['Emission Strength'].default_value = e; MATS[k] = m
    return MATS[k]
def sun(x, y, z, r, c=GOLD):
    o = ball(x, y, z, r, glow(c, .55)); o.visible_shadow = False; return o
def mini(x, y, lit):  # one small home, as a single shape
    w, d, h, t = .115, .05, .14, .12; v = [(x+a, y+b, z) for b in (-d, d) for a, z in ((-w, 0), (w, 0), (w, h), (0, h+t), (-w, h))]
    return poly(v, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)], glow(GOLD, .9) if lit else '#5B6472', .01)
def street_(A):
    U = 8.6; X = [(i-2)*U for i in range(5)]
    x = X[0]; house(x+.9, .4, 0, 2.75, roof=RED, panels=True); sun(x-2.75, 3.0, 0, 1.15, '#FF6A2B')
    for i, full in ((1, 3), (2, 7.5)):
        x = X[i]
        for n in range(10):
            p = True if n < int(full) else 2 if n < full else False
            house(x + (n % 5 - 2)*1.6, 2.1 - (n//5)*2.9, 0, 1.08, roof=RED if p else '#A9B4C4', panels=p)
        sun(x + (-2.4 if i == 1 else 0), 4.2 if i == 1 else 3.9, .25, .8, GOLD if i == 1 else WHITE)
    x = X[3]
    for q, n in ((-1.95, 22), (1.95, 27.455)):
        for j in range(int(n)): cyl(x+q+.03*math.sin(j*2.1), .3+.03*math.cos(j*1.7), j*.128, 1.1, .12, GOLD, .015, metal=.35, rough=.35)
        if n % 1: cyl(x+q, .3, int(n)*.128, 1.1, .12*(n % 1), GOLD, .01, metal=.35, rough=.35)
    sun(x, 3.0, 0, 1.05, RED)
    x = X[4]
    for q, lit in ((6.9, {8, 31, 47, 69, 88, 104, 127, 140, 166, 183}), (2.0, {113})):
        for n in range(200): mini(x+(n % 25 - 12)*.31, q - (n//25)*.58, n in lit)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)
def bank_(A):
    U = 8.6; X = [(i-2)*U for i in range(5)]; G10, G14, G20 = '#35C98A', GOLD, '#FF4B3E'
    old = set(bpy.data.objects)
    def shift(dy):
        for o in set(bpy.data.objects) - old: o.location.y += dy
        old.update(bpy.data.objects)
    x = X[0]  # up close: the door and the sign
    box(x, 1.6, 0, 7.0, 1.2, 4.12, BLUE, .06); box(x, .95, 0, 1.7, .1, 2.0, INK, .02); box(x-.41, .88, .08, .74, .06, 1.8, glow('#FFE9A8', .7), .01); box(x+.41, .88, .08, .74, .06, 1.8, glow('#FFE9A8', .7), .01)
    for d in (-2.35, 2.35): box(x+d, .95, .5, 1.6, .1, 1.35, '#12295F', .02)
    for d in (-3.2, -1.25, 1.25, 3.2): cyl(x+d, .75, 0, .16, 2.2, WHITE, .02)
    box(x, .8, 2.2, 7.3, .5, .2, WHITE, .02); box(x, .5, 2.62, 5.6, .16, 1.35, INK, .05); up('LOANS FROM', x-1.15, .4, 3.3, .5, WHITE); o = up('10%', x+1.65, .4, 3.3, 1.0, G10); o.data.materials.clear(); o.data.materials.append(glow(G10, .9))
    person(x+2.35, .1, RED, 1.05); box(x, -.1, 0, 2.6, 1.3, .12, WHITE, .02); shift(-1.25)
    def tower(x, floors, w=.56, h=.375):
        box(x, 1.4, 0, 10*w+.5, 1.0, 10*h+.55, BLUE, .05); box(x, 1.4, 10*h+.55, 10*w+.75, 1.2, .16, WHITE, .02)
        for r in range(10):
            c = G10 if r < 2 else G14 if r < 8 else G20
            for k in range(10): box(x+(k-4.5)*w, .88, .35+r*h, w*.62, .08, h*.66, glow(c, .75) if r < floors else '#16306F', .01)
        for r, s_, c in ((.4, '10%', G10), (4.6, '14%', G14), (8.4, '20%', G20)):
            if r < floors: o = up(s_, x+3.95, .8, .5+r*h, .72, c); o.visible_shadow = False
    for i, f in ((1, 2), (2, 8), (3, 10)): tower(X[i]-.75, f)
    shift(-1.3)
    x = X[4]
    def sign(x, y, z, w, h): box(x, y, z, w, .16, h, INK, .05)
    for q in (-3.15, 3.15):
        box(x+q, 2.6, 0, 1.75, 1.0, 2.5, WHITE, .05); box(x+q, 2.6, 2.5, 1.95, 1.2, .12, '#C9D0DB', .02)
        for r in range(4):
            for k in range(3): box(x+q+(k-1)*.5, 2.08, .3+r*.4, .32, .05, .26, '#C9D0DB', .01)
        sign(x+q, 2.0, 1.95, 1.2, .5); up('?', x+q, 1.9, 2.2, .4, WHITE)
    box(x, 1.4, 0, 3.9, 1.0, 3.9, BLUE, .05); box(x, 1.4, 3.9, 4.15, 1.2, .16, WHITE, .02); sign(x, .82, .55, 3.5, 3.05)
    for j, (a, b, c) in enumerate((('Lowest', '10%', G10), ('Average', '14.4%', GOLD), ('Highest', '20%', '#FF7A70'))):
        z = 3.1 - j*.98; t = up(a, x-1.55, .72, z, .4, WHITE); t.data.align_x = 'LEFT'; t = up(b, x+1.55, .72, z, .6, c); t.data.align_x = 'RIGHT'
    shift(-.9)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=5*U)
def shirt_(x, y, z, s=1.0, c=BLUE, d=.34):  # a buttoned shirt standing at x, y, z; about 2 wide and 1.7 high at s=1
    old = set(bpy.data.objects); h = [(0, 1.5), (.24, 1.68), (.52, 1.62), (1.0, 1.02), (.7, .78), (.5, 1.0), (.5, 0)]; o = h + [(-a, b) for a, b in h[:0:-1]]; n = len(o)
    poly([(a, -d / 2, b) for a, b in o] + [(a, d / 2, b) for a, b in o], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], c, .03)
    for k in (-1, 1): poly([(0, q, 1.47) for q in (-d / 2 - .06, -d / 2 + .02)] + [(k * .27, q, 1.73) for q in (-d / 2 - .06, -d / 2 + .02)] + [(k * .21, q, 1.24) for q in (-d / 2 - .06, -d / 2 + .02)], [(0, 2, 4), (5, 3, 1), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 1, 0)], WHITE, .01)
    box(0, -d / 2 - .01, .04, .1, .03, 1.38, WHITE, .005)
    for i in range(4): b = cyl(0, 0, 0, .035, .05, INK, 0, n=16); b.rotation_euler = (math.pi / 2, 0, 0); b.location = (0, -d / 2 - .02, .2 + i * .32)
    P = bpy.data.objects.new('shirt', None); bpy.context.collection.objects.link(P)
    for q in set(bpy.data.objects) - old - {P}: q.parent = P
    P.location = (x, y, z); P.scale = (s, s, s); return P
def container(x, y, z, c, w=1.5, d=.8, h=.75):  # a shipping container with ribs on its long side
    box(x, y, z, w, d, h, c, .015)
    for i in range(int(w / .17)): box(x - w / 2 + .11 + i * (w - .22) / max(1, int(w / .17) - 1), y - d / 2 - .012, z + .07, .05, .03, h - .14, c, 0)
def ship(x, y, s=1.0, hull=INK, name='', cargo=(), ink=WHITE, cab=1.35, size=.5):  # x is the middle; the bow points right. cargo: rows of container colours, bottom row first
    old = set(bpy.data.objects); L, W_, H = 5.0, 1.3, .95; v = []
    for z, k in ((0, .9), (H, 1.0)): v += [(-L / 2 * k, -W_ / 2 * k, z), (L / 2 * k - .9, -W_ / 2 * k, z), (L / 2 * k, 0, z), (L / 2 * k - .9, W_ / 2 * k, z), (-L / 2 * k, W_ / 2 * k, z)]
    poly(v, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)], hull, .03)
    box(-L / 2 + .55, 0, H, .85, 1.0, cab, WHITE, .04); box(-L / 2 + .55, 0, H + cab, 1.0, 1.15, .1, RED if hull != RED else INK, .02)
    for i in range(3): box(-L / 2 + .3 + i * .25, -.51, H + cab - .43, .16, .02, .2, INK, 0)
    for j, row in enumerate(cargo):
        for i, c in enumerate(row): container(-.95 + i * 1.02, 0, H + j * .52, c, .98, .85, .5)
    if name: text(name, .05, -W_ / 2 - .02, .5, size, ink, (math.pi / 2, 0, 0), .01)
    P = bpy.data.objects.new('ship', None); bpy.context.collection.objects.link(P)
    for q in set(bpy.data.objects) - old - {P}: q.parent = P
    P.location = (x, y, 0); P.scale = (s, s, s); return P
def waves(x, y, n=3, w=.7, c=WHITE):
    for i in range(n): box(x + i * (w + .3), y, 0, w, .07, .03, c, .01)
def gate_(x, y, label, sub, c, built=True, w=2.6, h=2.9):  # a customs gate; one still being built stands in scaffolding
    k = c if built else '#E9EDF2'
    for d in (-w / 2, w / 2): box(x + d, y, 0, .42, .6, h, k, .03)
    box(x, y, h, w + .95, .75, 1.3, INK, .05); up(label, x, y - .4, h + .85, .85, WHITE if built else GOLD); up(sub, x, y - .4, h + .28, .4, WHITE if built else GOLD)
    if not built:
        for d in (-w / 2 - .42, -w / 2 + .42, w / 2 - .42, w / 2 + .42): cyl(x + d, y - .62, 0, .045, h + .0, ORANGE, 0, n=12)
        for z in (.6, 1.35, 2.1):
            for d in (-w / 2, w / 2): box(x + d, y - .62, z, 1.0, .1, .08, '#D9A066', 0)
    else:
        for i in range(6): e = (w - .42) / 6; box(x - w / 2 + .21 + e * (i + .5), y - .1, 1.05, e, .1, .22, RED if i % 2 else WHITE, 0).rotation_euler = (0, 0, 0)
def factory(x, y, s=1.0, c=WHITE):
    old = set(bpy.data.objects); box(0, 0, 0, 3.6, 2.0, 1.75, c, .03)
    for i in range(3):
        q = -1.8 + i * 1.2; v = [(q + a, d, z) for d in (-1.0, 1.0) for a, z in ((0, 1.75), (1.2, 1.75), (0, 2.5))]; poly(v, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], RED if False else GREEN, .02)
    for i in range(3): box(-1.2 + i * .85, -1.02, .75, .58, .05, .55, SKY, .01)
    box(1.35, -1.02, 0, .6, .05, 1.1, INK, .01); cyl(1.45, .5, 1.75, .19, 1.15, '#C9D0DB', .02); cyl(1.45, .5, 2.6, .2, .2, RED, .01)
    P = bpy.data.objects.new('f', None); bpy.context.collection.objects.link(P)
    for q in set(bpy.data.objects) - old - {P}: q.parent = P
    P.location = (x, y, 0); P.scale = (s, s, s); return P
def truck(x, y, s=1.0, c=INK):
    box(x - .35 * s, y, .32 * s, 2.7 * s, 1.1 * s, .16 * s, '#93A0B5', .02); box(x + 1.45 * s, y, .32 * s, .85 * s, 1.1 * s, 1.15 * s, c, .1 * s); box(x + 1.62 * s, y - .56 * s, .85 * s, .45 * s, .02, .4 * s, SKY, .01)
    for d in (-1.3, -.7, 1.4): hcyl(x + d * s, y - .5 * s, .27 * s, .27 * s, .2 * s, INK); hcyl(x + d * s, y - .61 * s, .27 * s, .12 * s, .03 * s, WHITE)
def tariff_(A):  # ten slides: one red shirt goes from an Indian factory to an American shop. Coins, containers and the ships' places are to scale
    U, n = 8.6, 10; X = [(i - (n - 1) / 2) * U for i in range(n)]; GREY = '#C9D0DB'
    x = X[0]; factory(x - 1.85, 1.5, 1.08); truck(x + 1.75, -.25, 1.2); shirt_(x + 1.3, -.25, .58, 1.12, RED)  # leaving the factory
    x = X[1]; ship(x - .1, .3, 1.45, WHITE, 'INDIA', [[GOLD, SKY, GREEN], [PINK, ORANGE]], INK); shirt_(x + 1.75, .3, .95 * 1.45 + .5 * 1.45, .85, RED)  # at sea
    waves(x - 2.6, 2.6, 3, .9)
    x = X[2]; gate_(x + .5, .6, '10%', 'today', WHITE, True, 3.0, 2.35); shirt_(x - 2.55, -.35, .0, 1.5, RED); box(x + 3.35, .9, 0, .9, 1.0, 1.75, WHITE, .03); box(x + 3.35, .9, 1.75, 1.1, 1.2, .16, RED, .02); box(x + 3.35, .39, .85, .6, .03, .5, SKY, .01); person(x + 2.75, -.5, INK, 1.1)
    x = X[3]; gate_(x - 1.95, .7, '17%', 'with the deal', WHITE, False, 2.3, 2.2); gate_(x + 1.95, .7, '25%', 'at most, without', WHITE, False, 2.3, 2.2); shirt_(x, -1.0, 0, .85, RED)
    for d, c in ((-3.1, GOLD), (3.1, GOLD)): person(x + d + (.55 if d < 0 else -.55), -.75, c, .85)
    x = X[4]  # the shop, and the duty in coins: one coin is one dollar, the normal duty white and the extra red
    H = .066
    for q, e in ((-2.55, 10), (0, 17), (2.55, 25)):
        for j in range(20): cyl(x + q + .025 * math.sin(j * 2.1), .2, j * H, .82, H * (.92 if j < 19 else .64), WHITE, .01)
        for j in range(e): cyl(x + q + .025 * math.sin(j * 1.7), .2, (19.7 + j) * H, .82, H * .92, RED, .01)
    x = X[5]  # the phone call
    box(x + 1.75, .5, 0, 2.5, .34, 3.95, INK, .22); box(x + 1.75, .31, .3, 2.2, .03, 3.35, WHITE, .1); up('Your buyer', x + 1.75, .27, 3.2, .34, INK); up('$100', x + 1.75, .27, 2.42, .56, '#93A0B5'); box(x + 1.75, .26, 2.4, 1.6, .02, .06, RED, 0); up('$94.88', x + 1.75, .27, 1.62, .62, RED)
    for d, c in ((-.55, RED), (.55, GREEN)): hcyl(x + 1.75 + d, .29, .78, .27, .05, c)
    factory(x - 2.05, 1.6, .92); person(x - 1.75, -.55, INK, 1.25); shirt_(x - 3.05, -.7, 0, .8, RED)
    x = X[6]  # the yard: 100 containers, one for each percent of India's exports to the US
    k = 0
    for q, m, c in ((-2.72, 53, RED), (.12, 40, WHITE), (2.82, 7, '#5B6472')):
        for i in range(m): container(x + q + (i % 4 - 1.5) * .66, 0, i // 4 * .27, c, .63, .5, .25)
    # the race: the lower the duty, the further ahead. One point is the same distance on both slides
    P_ = 1.0; Z = lambda r: X[7] + 1.35 + (17 - r) * P_
    for y, r, nm, c in ((4.7, 20, 'Vietnam', GREEN), (2.65, 18, 'Indonesia', ORANGE), (.6, 18, 'Bangladesh', '#8B5CC7'), (-1.45, 17, 'India', WHITE)): racer(Z(r), y, nm, r, c, INK if c == WHITE else WHITE, r == 17)
    for y, r, nm, c in ((2.9, 10, 'Pakistan', INK), (.6, 10, 'Sri Lanka', GOLD)): racer(Z(r), y, nm, r, c, INK if c == GOLD else WHITE)
    x = X[8]; box(x + 3.75, .6, 0, 1.1, 5.2, .35, GREY, .03)  # the American quay
    for z in range(6): box(x + 3.45, .4, .35 + z * .55, .2, .2, .55, RED, 0)
    box(x + 3.0, .4, 3.65, 2.1, .22, .24, RED, .01); box(x + 2.6, .4, 2.9, .03, .03, .75, INK, 0); container(x + 2.6, .4, 2.4, SKY, .9, .5, .5)
    x = X[9]; cyl(x + 1.1, .4, 0, .13, 4.05, INK, .02)  # the crossroads
    for z, t, c, k, d in ((3.2, '10% today', WHITE, INK, -1), (2.3, '17% deal', GREEN, WHITE, 1), (1.4, '25% no deal', RED, WHITE, 1)):
        w = 2.75; q = x + 1.1 + d * .75; v = [(q + a, y, z + h) for y in (.12, .24) for a, h in ((-w / 2, 0), (w / 2, 0), (w / 2, .72), (-w / 2, .72), (d * (w / 2 + .35), .36))]; o = [0, 1, 4, 2, 3] if d > 0 else [0, 1, 2, 3, 4]
        poly(v, [tuple(o), tuple(i + 5 for i in o[::-1])] + [(o[i], o[i] + 5, o[(i + 1) % 5] + 5, o[(i + 1) % 5]) for i in range(5)], c, .02); up(t, q, .1, z + .34, .42, k)
    shirt_(x - 2.35, .0, 0, 1.75, RED)
    trail([(X[0] + 3.2, -1.5), (X[0] + 4.3, -1.75), (X[1] - 3.8, -1.7)], c=RED)
    for i, (l, r) in enumerate(((X[1] + 3.6, X[2] - 3.4), (X[2] - 1.4, X[3] - .9), (X[3] + .9, X[4] - 3.9))): trail([(l, -1.55), ((l + r) / 2, -1.8), (r, -1.55)], c=RED)
    return cam((0, 0, 1.0), 60, -90, 30, ortho=n * U)
def racer(x, y, name, r, c, ink, lead=False):  # a small cargo ship in the race; its bow is at x + 1.3
    ship(x, y, .52, c, name, [[SKY, PINK, GREEN] if c == GOLD else [GOLD, SKY, PINK]], ink, .8, .62); up(f'{r}%', x + 1.95, y - .2, .3, .62, WHITE); waves(x - 1.95, y - .1, 1, .5)
    if lead: shirt_(x + .16, y, (.95 + .5) * .52, .32, RED)
def woman(x, y, s=1.0, z=0):  # the farm worker the story follows, always in red
    cyl(x, y, z, .36 * s, .95 * s, RED, .05 * s, r2=.15 * s); ball(x, y, z + .9 * s, .21 * s, '#9A6446'); ball(x, y + .07 * s, z + .99 * s, .22 * s, RED); ball(x, y + .28 * s, z + .93 * s, .11 * s, INK)
    for d in (-1, 1): o = box(x + d * .27 * s, y - .05 * s, z + .35 * s, .09 * s, .09 * s, .48 * s, RED, .03 * s); o.rotation_euler = (0, d * .35, 0)
def farmer(x, y, s=1.0, z=0):
    cyl(x, y, z, .3 * s, .9 * s, WHITE, .05 * s, r2=.18 * s); ball(x, y, z + .86 * s, .2 * s, '#9A6446'); cyl(x, y, z + 1.14 * s, .23 * s, .13 * s, GREEN, .04 * s)
def rod(a, b, r, c):  # a straight stick from a to b
    a, b = Vector(a), Vector(b); d = b - a; bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=r, depth=d.length, location=(a + b) / 2); o = bpy.context.object
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return done(o, c, 0, smooth=True)
def stalks(x, y, c, h=.55, n=5, seed=0):
    for i in range(n):
        a = i * 1.26 + seed; rod((x, y, 0), (x + .2 * math.cos(a), y + .14 * math.sin(a), h * (.8 + .2 * math.sin(a * 3))), .025, c)
def cracks(x, y, w, d, seed=1):  # a dry patch of ground with cracks across it
    box(x, y, 0, w, d, .09, '#B98555', .02)
    for i in range(int(w * 2.4)):
        px, py = x - w / 2 + .25 + (i * .83 + seed) % (w - .5), y - d / 2 + .2 + (i * 1.37) % (d - .4)
        for k in range(3):
            a = i * 2.3 + k * 2.1; qx, qy = px + .34 * math.cos(a), py + .24 * math.sin(a)
            if abs(qx - x) < w / 2 - .06 and abs(qy - y) < d / 2 - .06: rod((px, py, .095), (qx, qy, .095), .016, '#5A3A22')
def cloud(x, y, z, s, c):
    for dx, dz, r in ((-.6, 0, .42), (0, .18, .6), (.62, 0, .46), (.1, -.08, .5)): ball(x + dx * s, y, z + dz * s - r * s, r * s, c)
def coinpile(x, y, seed=0):  # the same pile each time: each is 3,000 crore
    for dx, dy, n in ((-.34, .15, 8), (.34, .15, 8), (0, -.32, 8)): coins(x + dx, y + dy, n, .33, .12, seed=seed)
def dry_(A):  # ten slides: a farm worker in red walks from a dried paddy field to a work site. Rain gauges, water level, calendar, price columns and wagons are to scale
    U, n = 8.6, 10; X = [(i - (n - 1) / 2) * U for i in range(n)]; GREY = '#C9D0DB'; MUD = '#8A5A34'; WATER = '#2B7FD0'
    x = X[0]; cracks(x, .2, 7.6, 3.6)
    for j in range(4):
        for i in range(9): stalks(x - 3.3 + i * .72 + (j % 2) * .3, 1.55 - j * .62, '#D9B25A' if (i + j) % 4 else '#7A5A2A', .75, 5, i + j)
    farmer(x - 1.55, -1.05, 1.75); woman(x + 1.35, -1.05, 1.75)
    sun(x + 3.1, 2.4, 1.5, .62, '#FF6A2B')
    rod((x + 1.95, -1.35, .55), (x + 2.35, -1.35, 1.2), .05, MUD)  # the sickle she didn't need
    for k in range(8): a, b = math.radians(30 + k * 22), math.radians(52 + k * 22); rod((x + 2.35 + .42 * (math.cos(a) - .87), -1.35, 1.2 + .42 * (math.sin(a) - .5)), (x + 2.35 + .42 * (math.cos(b) - .87), -1.35, 1.2 + .42 * (math.sin(b) - .5)), .045, INK)
    x = X[1]; H = 3.0 / 440.7  # two rain gauges, height is millimetres from zero
    cloud(x + 3.1, 1.2, 2.6, .75, '#8E99A8'); cloud(x - 3.25, 1.6, 2.2, .55, WHITE)
    for q, mm, c, lab, name in ((-1.55, 440.7, '#9AA6B8', '440.7 mm', 'Normal'), (1.05, 311, WATER, '311 mm', 'This season')):
        box(x + q, -.3, 0, 1.9, 1.3, .14, INK, .03); box(x + q, -.3, .14, 1.15, .85, mm * H, c, .04)
        for k in range(1, 9): box(x + q - .72, -.72, .14 + k * 50 * H - .012, .26, .06, .025, INK, 0)
        box(x + q - .86, -.72, 0, .07, .07, 3.3, INK, .01); up(lab, x + q, -.735, .14 + mm * H - .34, .34, INK if c != WATER else WHITE); up(name, x + q, -.99, .42, .33 if name == 'Normal' else .29, WHITE if c == WATER else INK)
    woman(x + 3.0, -1.15, 1.45)
    x = X[2]; Hn = 3.1  # a reservoir: the dashed line is the normal level, the water is 51 percent of it
    box(x - .55, 1.05, 0, 5.6, .3, 3.75, '#8E6A4A', .03); box(x - .55, .1, 0, 5.6, 1.5, Hn * .5089, WATER, .03)
    for d in (-3.55, 2.45): box(x + d, .45, 0, .5, 1.6, 3.75, WHITE, .05)
    for i in range(14): box(x - 3.1 + i * .39, -.68, Hn, .24, .07, .06, WHITE, 0)
    up('normal level', x - .55, .86, Hn + .32, .36, WHITE); up('held: about half', x - .55, -.68, .72, .36, WHITE)
    woman(x + 3.3, -1.1, 1.4); ball(x + 3.3, -1.1, 1.86, .26, '#C9A23A')  # an empty pot on her head
    x = X[3]  # the state's office: two doors, two equal piles
    box(x, 1.5, 0, 7.4, .9, 2.9, WHITE, .05); box(x, 1.5, 2.9, 7.8, 1.1, .2, GOLD, .03)
    up('₹6,000 crore', x, .98, 2.48, .52, INK)
    for q, lab, c in ((-1.95, 'CROPS + WATER', ORANGE), (1.95, 'RURAL WORK', RED)):
        box(x + q, 1.02, 0, 1.6, .08, 1.65, INK, .02); box(x + q, .9, 1.4, 2.9, .12, .92, c, .03); up(lab, x + q, .82, 2.03, .29, WHITE); up('₹3,000 cr', x + q, .82, 1.66, .42, WHITE)
        coinpile(x + q - .25 * (1 if q > 0 else -1), -.25, 2)
    farmer(x - 3.45, -.9, 1.2); woman(x + 3.45, -.9, 1.3)
    x = X[4]  # surveyed plots: relief is counted in land
    for j in range(2):
        for i in range(4):
            px, py = x - 2.75 + i * 1.82 , .75 - j * 1.6; hit = (i, j) == (1, 1)
            box(px, py, 0, 1.7, 1.45, .14 if hit else .09, GOLD if hit else '#9C7A4E', .02)
            for k in range(4): stalks(px - .55 + k * .37, py + .25, '#6E5322' if hit else '#C9A85A', .42, 4, k)
            for d in (-.83, .83): cyl(px + d, py - .7, 0, .04, .42, WHITE, 0, n=10)
    px, py = x - .93, -.85
    for d in (-.95, .95): cyl(px + d, py - .1, 0, .05, 1.75, INK, 0, n=12)
    box(px, py - .1, 1.55, 3.3, .14, 1.35, WHITE, .06); up('≈ ₹8,900', px, py - .2, 2.47, .6, INK); up('for one lost acre', px, py - .2, 1.9, .31, INK)
    farmer(x + 2.2, -1.55, 1.2); woman(x + 3.55, -1.6, 1.3)
    x = X[5]  # the work site: a canal being cleared
    box(x + .4, .55, 0, 8.4, .5, .5, MUD, .12); box(x + .4, -1.35, 0, 8.4, .45, .36, MUD, .12); box(x + .4, -.4, 0, 8.4, 1.4, .06, '#6B4327', .01)
    box(x + 2.9, -.4, .06, 3.3, 1.3, .06, WATER, .01)
    for k in range(3): ball(x - 2.8 + k * .75, .75, .3, .42 - k * .06, MUD)
    woman(x - .7, -.55, 1.7)
    rod((x + .2, -1.0, .72), (x - .55, -.9, 1.65), .055, '#D9A066'); box(x + .34, -1.05, .36, .5, .12, .5, GREY, .06).rotation_euler = (0, -.68, 0)
    for k, (q, yy) in enumerate(((-2.7, -.3), (1.6, .45))):
        farmer(x + q, yy, 1.1); rod((x + q + .25, yy - .2, .95), (x + q + .85, yy - .2, .15), .035, '#D9A066')
    box(x + 3.0, .9, 0, .12, .12, 2.1, INK, .01); box(x + 3.0, .86, 1.65, 2.0, .12, .85, WHITE, .04); up('₹345', x + 3.0, .78, 2.22, .46, INK); up('a day', x + 3.0, .78, 1.83, .27, INK)
    x = X[6]  # a wall calendar: nine days of thirty are paid
    box(x - .5, .9, 0, 5.3, .3, 3.95, INK, .06); box(x - .5, .72, .18, 5.0, .06, 3.1, WHITE, .02); up('ONE MONTH', x - .5, .7, 3.62, .34, WHITE)
    for k in range(30):
        col, row = k % 6, k // 6; on = k < 9
        box(x - .5 + (col - 2.5) * .78, .62, 2.7 - row * .57, .66, .12, .46, RED if on else GREY, .03)
        up(str(k + 1), x - .5 + (col - 2.5) * .78, .54, 2.93 - row * .57, .23, WHITE if on else INK)
    woman(x + 3.25, -.6, 1.75)
    x = X[7]  # the rice shop: 100 rupees a year ago, 117.21 now, columns from zero
    box(x, 1.5, 0, 7.6, .4, 3.2, '#D9A066', .03); box(x, .9, 3.2, 8.0, 1.6, .22, RED, .03)
    for i in range(12): box(x - 3.63 + i * .66, .08, 2.98, .62, .06, .24, WHITE if i % 2 else RED, .01)
    def sack(px, py, pz, s=1.0):
        cyl(px, py, pz, .42 * s, .62 * s, '#EDE3CF', .1 * s, r2=.34 * s); cyl(px, py, pz + .62 * s, .2 * s, .16 * s, '#C7B48C', .03, r2=.27 * s); up('RICE', px, py - .43 * s, pz + .3 * s, .2 * s, INK)
    for i in range(3): sack(x + 1.75 + i * .82, .35, 0, 1.15)
    for i in range(2): sack(x + 2.16 + i * .82, .4, .92, 1.15)
    H = 2.0 / 100
    for q, v, c, lab, when in ((-2.75, 100, GREY, '₹100', 'Nov 2025'), (-1.2, 117.21, RED, '₹117', 'Nov 2026')):
        box(x + q, -.55, 0, 1.15, .7, v * H, c, .03); up(lab, x + q, -.93, v * H - .4, .4, INK if c == GREY else WHITE); up(when, x + q, -.93, .3, .23, INK if c == GREY else WHITE)
    woman(x + .45, -1.15, 1.55)
    x = X[8]  # the 2016-17 goods train: 23 wagons asked, about one arrived
    for row, m in enumerate((8, 8, 7)):
        y = 2.1 - row * 1.6
        for d in (-.22, .22): box(x, y + d, 0, 8.0, .07, .07, '#93A0B5', .005)
        for i in range(m):
            px = x - 3.45 + i * .9; full = row == 2 and i == 6
            box(px, y, .24, .76, .62, .1, WHITE, .01)
            for d in (-.23, .23): hcyl(px + d, y - .33, .17, .13, .08, WHITE)
            if full:
                box(px, y, .34, .76, .62, .5, GOLD, .02)
                for k in range(3): coins(px - .24 + k * .24, y, 3, .13, .09)
            else:
                for dx, dy, w, d in ((0, .29, .76, .04), (0, -.29, .76, .04), (.36, 0, .04, .62), (-.36, 0, .04, .62)): box(px + dx, y + dy, .34, w, d, .34, '#6E7A90', .005)
    y = 2.1 - 2 * 1.6; e = x + 3.15
    box(e, y, .24, 1.3, .66, .2, INK, .02); hcyl(e - .18, y, .74, .3, .85, RED, axis='x'); box(e + .42, y, .44, .48, .66, .72, RED, .04); cyl(e - .42, y, .9, .09, .38, INK, .02); box(e + .42, y - .34, .72, .28, .02, .26, SKY, .01)
    for d in (-.4, .02, .42): hcyl(e + d, y - .36, .2, .17, .08, WHITE)
    for d in (-1.9, 1.9): box(x + d, 3.1, 0, .1, .1, 1.7, '#93A0B5', .01)
    box(x, 3.1, 1.55, 5.6, .14, 1.0, WHITE, .05); up('ASKED: 23 WAGONS', x, 3.02, 2.25, .38, INK); up('ARRIVED: ABOUT 1', x, 3.02, 1.8, .38, RED)
    woman(x - 3.55, -2.15, 1.15)
    x = X[9]  # the panchayat window: ask for work and keep the dated slip
    box(x + .9, 1.3, 0, 4.6, .8, 3.0, WHITE, .05); box(x + .9, 1.1, 3.0, 5.0, 1.4, .22, GREEN, .03); box(x + .9, .86, 1.0, 1.9, .08, 1.25, INK, .02); box(x + .9, .7, .92, 2.2, .45, .1, GOLD, .02)
    up('WORK REQUESTS', x + .9, .86, 2.62, .36, INK); farmer(x + .9, .72, .8, 1.02)
    woman(x - 1.6, -.6, 1.9)
    box(x - .2, -1.0, .8, 1.65, .06, 1.5, WHITE, .02); up('I ASKED', x - .2, -1.05, 2.05, .26, INK); up('FOR WORK', x - .2, -1.05, 1.73, .26, INK); up('Date: ____', x - .2, -1.05, 1.37, .24, RED)
    for k in range(2): box(x - .2, -1.04, .96 + k * .14, 1.2, .01, .035, GREY, 0)
    for k in range(3): box(x + 3.55, -.2, k * .2, .9 - k * .05, .6, .18, MUD, .03)
    for i in range(n - 1):  # her footsteps across each edge
        e = (X[i] + X[i + 1]) / 2
        trail([(e - .75, -2.05), (e, -2.2), (e + .75, -2.05)], c=RED if i not in (8,) else '#FF6A5E')
    for o in bpy.data.objects:
        if o.type == 'FONT': o.visible_shadow = False  # or signs read double
    return cam((0, 0, 1.0), 60, -90, 30, ortho=n * U)
def apple(x, y, z, r=.2):  # z is the bottom
    ball(x, y, z, r, RED, rough=.3); rod((x, y, z + r * 1.85), (x + r * .2, y, z + r * 2.45), r * .09, '#5A3A22')
    o = box(x + r * .42, y, z + r * 2.12, r * .55, r * .3, r * .1, '#3BAF4A', 0); o.rotation_euler = (0, -.4, 0)
def apples(x, y, s=1.0, z=0):  # the crate the story follows: slats, and red apples heaped on top
    for d in (-.5, .5): box(x, y + d * s, z, 1.7 * s, .09 * s, .24 * s, '#D9A066', .01); box(x, y + d * s, z + .34 * s, 1.7 * s, .09 * s, .24 * s, '#D9A066', .01)
    for d in (-.82, .82): box(x + d * s, y, z, .09 * s, 1.08 * s, .66 * s, '#A9733F', .01)
    box(x, y, z, 1.6 * s, 1.0 * s, .08 * s, '#A9733F', .01)
    for j, q in enumerate((-.28, .05, .32)):
        for i in range(5): apple(x + (i - 2) * .32 * s + (j % 2) * .06 * s, y + q * s, z + (.42 + .05 * j) * s, .19 * s)
    for i in range(3): apple(x + (i - 1) * .36 * s, y + .05 * s, z + .72 * s, .19 * s)
def hands(x, y, s, a, b):  # two people shaking hands
    for d, c in ((-1, a), (1, b)):
        person(x + d * .72 * s, y, c, 1.75 * s); rod((x + d * .68 * s, y - .18 * s, 1.08 * s), (x, y - .38 * s, .84 * s), .075 * s, c)
    ball(x, y - .38 * s, .74 * s, .11 * s, '#9A6446')
def deal_(A):  # ten slides: one crate of apples goes from a New Zealand orchard to an Indian fruit shop. Road lengths, calendar months and coins are to scale
    U, n = 8.6, 10; X = [(i - (n - 1) / 2) * U for i in range(n)]; GREY = '#C9D0DB'; WOOD = '#D9A066'; BROWN = '#8A5A34'
    x = X[0]; box(x - .3, .4, 0, 7.4, 3.6, .08, '#3F9B52', .03)  # the orchard
    for px, py, s in ((-2.9, 1.55, 1.15), (-.5, 1.75, 1.0), (1.9, 1.55, 1.2)):
        cyl(x + px, py, 0, .16 * s, 1.1 * s, BROWN, .02)
        for dx, dz, r in ((-.48, 1.0, .52), (.48, 1.02, .5), (0, 1.35, .68)): ball(x + px + dx * s, py, dz * s, r * s, '#1E7A46')
        for dx, dz in ((-.6, 1.4), (.15, 1.35), (.55, 1.55), (-.15, 2.05), (.25, 2.0)): apple(x + px + dx * s, py - .68 * s, dz * s, .13 * s)
    apples(x + .9, -1.0, 1.45, .08); farmer(x - 1.65, -.9, 1.75, .08); apple(x - 1.0, -1.25, 1.05, .2)
    x = X[1]  # two meeting rooms: a handshake in each
    for q, name, when, c in ((-2.05, 'CANADA', 'talks done', RED), (2.05, 'UNITED STATES', 'nearly done', BLUE)):
        box(x + q, 1.25, 0, 3.7, .2, 2.9, WHITE, .04); up(name, x + q, 1.13, 2.52, .38 if name == 'CANADA' else .33, INK); up(when, x + q, 1.13, 2.05, .3, '#5B6472')
        box(x + q, .1, 0, 3.5, 2.0, .07, WOOD, .01); hands(x + q, -.1, 1.0, INK, c)
    apples(x, -1.75, .8)
    x = X[2]  # the signing table
    box(x, .1, 1.0, 5.4, 1.7, .2, BROWN, .04)
    for d in (-2.4, 2.4): box(x + d, .1, 0, .22, 1.4, 1.0, BROWN, .02)
    box(x - .25, .75, 1.2, 3.0, .12, 2.15, WHITE, .02); up('INDIA – EU', x - .25, .66, 2.98, .4, INK); up('16 December', x - .25, .66, 2.52, .3, '#5B6472')
    for k, w in enumerate((2.3, 1.9)): box(x - .25, .67, 2.12 - k * .2, w, .01, .05, GREY, 0)
    pts = [(-1.15 + i * .075, 1.5 + .13 * math.sin(i * .95) * (1 - i / 30)) for i in range(25)]
    for (a, b), (c_, d) in zip(pts, pts[1:]): rod((x + a, .66, b), (x + c_, .66, d), .03, BLUE)
    rod((x + .66, .55, 1.55), (x + 1.45, .2, 2.75), .09, INK); rod((x + .66, .55, 1.55), (x + .52, .6, 1.34), .045, GOLD)
    person(x - 3.35, -.1, INK, 2.0); person(x + 3.35, -.1, BLUE, 2.0); apples(x + 1.45, -1.55, .85); 
    x = X[3]  # the parliament: a half ring of seats facing the crate
    for k, (r, h) in enumerate(((1.75, .35), (2.6, .75), (3.45, 1.15))):
        m = 7 + k * 3
        for i in range(m):
            a = math.radians(8 + 164 * i / (m - 1)); px, py = x + r * math.cos(a), -.75 + r * .82 * math.sin(a)
            box(px, py, 0, .46, .4, h, '#C9A45C', .03); person(px, py, (WHITE, GOLD, SKY)[(i + k) % 3], .62, h)
    apples(x, -1.35, 1.05)
    x = X[4]  # two roads from the pen to the customs barrier, length to scale: 356 days and 176 days
    D_ = 6.6 / 356
    for y, days, nm, c in ((2.1, 356, 'UK: 356 days', WHITE), (-1.85, 176, 'New Zealand: 176 days', GOLD)):
        L = days * D_; a = x - 3.55
        box(a + L / 2, y, 0, L, 1.05, .16, '#6B7386', .02)
        for i in range(int(L / .42)): box(a + .25 + i * .42, y, .16, .2, .09, .012, WHITE, 0)
        rod((a + .04, y + .1, .16), (a + .5, y - .12, 1.15), .11, c); rod((a + .04, y + .1, .16), (a - .06, y + .15, -.02), .045, RED)
        box(a + L + .1, y + .62, 0, .18, .18, 1.1, WHITE, .01)
        for i in range(5): rod((a + L + .1 + i * .035, y + .55, 1.05 + i * .22), (a + L + .1 + (i + 1) * .035, y + .55, 1.27 + i * .22), .075, RED if i % 2 else WHITE)
        w = 2.35; z = 1.15 if days == 356 else .55; q = a + .8 + w / 2
        box(q, y + .5, z, w, .1, 1.15, c, .04); up('UK' if days == 356 else 'New Zealand', q, y + .42, z + .82, .34, INK); up(f'{days} days', q, y + .42, z + .36, .46, INK)
        for d in (-w / 2 + .25, w / 2 - .25): box(q + d, y + .52, 0, .09, .09, z, '#93A0B5', .01)
    person(x + 1.6, 1.95, SKY, 1.05, .16); apples(x - 3.55 + 176 * D_ + 1.25, -1.9, .95)
    x = X[5]  # the port: the deal is in force, the gate still says 50%
    box(x, .2, 0, 8.0, 3.4, .06, '#93A0B5', .01)
    gate_(x + .8, .7, '50%', 'duty on apples', WHITE, True, 3.1, 2.1)
    ship(x - 2.5, 1.7, .62, WHITE, 'NZ', [[SKY, GOLD, GREEN]], INK, .9, .7)
    apples(x + .35, -1.05, 1.15, .06); farmer(x - 1.6, -1.0, 1.35, .06); person(x + 2.9, -.7, INK, 1.5)
    x = X[6]  # the year on a wall: the lower rate works in five months of twelve
    box(x, 1.25, 0, 7.6, .25, 3.55, WHITE, .05); up('2027', x, 1.1, 3.17, .45, INK)
    for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')):
        col, row = i % 4, i // 4; on = 3 <= i <= 7; q, z = x - 2.7 + col * 1.8, 2.15 - row * .88
        box(q, 1.05, z, 1.62, .14, .76, GREEN if on else GREY, .03); up(m, q, .96, z + .52, .26, WHITE if on else INK); up('25%' if on else '50%', q, .96, z + .2, .3, WHITE if on else INK)
    apples(x - 1.4, -1.25, 1.1); person(x + 1.5, -1.0, INK, 1.35)
    x = X[7]  # the importer's bill for one kilo: one coin is 12.50 rupees; the apple in white, the duty in red
    H = .16
    for q, duty, total, when in ((-2.1, 6, '₹225', 'today'), (.55, 3, '₹187.50', 'in April')):
        for j in range(12 + duty): cyl(x + q + .02 * math.sin(j * 2.1), .3, j * H, .82, H * .88, WHITE if j < 12 else RED, .02, metal=.15, rough=.4)
        up(total, x + q, .3, (12 + duty) * H + 1.0, .62, INK)
        box(x + q, -1.0, 0, 1.9, .12, .62, INK, .03); up(when, x + q, -1.08, .31, .32, WHITE)
    apples(x + 2.95, -.5, .95)
    x = X[8]  # the customs desk: no proof of origin, no lower rate
    box(x - .2, .2, 0, 5.2, 1.5, 1.05, BROWN, .04); box(x - .2, .2, 1.05, 5.5, 1.75, .14, WOOD, .03)
    person(x - 2.35, 1.5, INK, 2.1)
    box(x - .45, .55, 1.19, 2.7, .12, 2.0, WHITE, .02); up('PROOF OF', x - .45, .46, 2.88, .36, INK); up('ORIGIN', x - .45, .46, 2.45, .42, INK)
    for k, w in enumerate((2.0, 1.6, 1.8)): box(x - .45, .47, 2.04 - k * .2, w, .01, .045, GREY, 0)
    hcyl(x + .42, .45, 1.55, .25, .05, RED); hcyl(x + .42, .42, 1.55, .15, .02, WHITE)
    cyl(x + 1.75, -.1, 1.19, .3, .16, RED, .03); cyl(x + 1.75, -.1, 1.35, .11, .55, INK, .02); ball(x + 1.75, -.1, 1.82, .18, INK)
    apples(x + 2.7, -1.35, 1.0); farmer(x - 3.1, -1.1, 1.35)
    x = X[9]  # the fruit shop: what will the price board say
    box(x - .5, 1.4, 0, 6.2, .3, 3.0, WHITE, .04); box(x - .5, .8, 3.0, 6.7, 1.5, .18, BLUE, .03)
    for i in range(10): box(x - 3.55 + i * .68, .03, 2.78, .64, .06, .26, WHITE if i % 2 else BLUE, .01)
    box(x - 1.9, 1.2, .85, 2.4, .1, 1.15, INK, .04); up('APPLES', x - 1.9, 1.12, 1.72, .34, WHITE); up('₹ ? a kilo', x - 1.9, 1.12, 1.22, .42, GOLD)
    for k, (m, d) in enumerate(((7, 0), (6, 1), (5, 2))):
        for i in range(m): apple(x - .35 + i * .34 + d * .17, .25, 1.02 + k * .27, .17)
    box(x + .67, .25, 0, 2.7, .9, 1.02, WOOD, .03); farmer(x + 2.0, .85, 1.5)
    apples(x - 1.9, -.9, 1.15); woman(x + .6, -1.2, 1.55); 
    for i in range(n - 1):  # apples rolling over each edge
        if i == 4: continue
        e = (X[i] + X[i + 1]) / 2
        for q, y in ((-.5, -2.05), (.06, -2.2), (.62, -2.05)): apple(e + q, y, 0, .19)
    for o in bpy.data.objects:
        if o.type == 'FONT': o.visible_shadow = False
    return cam((0, 0, 1.0), 60, -90, 30, ortho=n * U)
def lpg(x, y, z, s=1.0, c=RED):  # a kitchen gas cylinder standing at z; about 1 wide and 1.65 high at s=1
    cyl(x, y, z, .36 * s, .12 * s, '#8F1712' if c == RED else '#93A0B5', .02)
    cyl(x, y, z + .1 * s, .5 * s, 1.02 * s, c, .2 * s, rough=.35)
    cyl(x, y, z + 1.08 * s, .5 * s, .22 * s, c, .03 * s, r2=.22 * s, rough=.35)
    cyl(x, y, z + 1.28 * s, .1 * s, .16 * s, GOLD, .01)
    for d in (-.23, .23): box(x + d * s, y, z + 1.22 * s, .07 * s, .12 * s, .36 * s, c, .02 * s)
    tor(x, y, z + 1.6 * s, .28 * s, .045 * s, c, (0, 0, 0))
def flame(x, y, z, s, c=BLUE, k=5):
    for i in range(k): cyl(x + (i - (k - 1) / 2) * .16 * s, y, z, .08 * s, (.3 - .04 * abs(i - (k - 1) / 2)) * s, c, 0, n=16, r2=0)
def hose(pts, r=.06, c=INK):
    for a, b in zip(pts, pts[1:]): rod(a, b, r, c)
def hormuz_(A):  # ten slides: one red cylinder, from a kitchen to the strait and back. Cylinder counts, tank levels, sea lanes and coin stacks are to scale
    U, n = 8.6, 10; X = [(i - (n - 1) / 2) * U for i in range(n)]; GREY = '#C9D0DB'; WOOD = '#D9A066'; SEA = '#1B6FB8'; ROCK = '#C98A4B'; STEEL = '#93A0B5'
    x = X[0]  # the kitchen
    for i in range(11):
        for j in range(4): box(x - 3.6 + i * .62, 1.55, .05 + j * .62, .58, .12, .58, WHITE if (i + j) % 2 else '#DDE3EC', .02)
    box(x + .75, .6, 1.3, 4.6, 1.6, .18, INK, .04)
    for d in (-1.35, 2.85): box(x + d, .6, 0, .3, 1.4, 1.3, WOOD, .03)
    box(x + .9, .5, 1.48, 2.6, 1.1, .22, STEEL, .06)
    for d in (.25, 1.55): cyl(x + d, .5, 1.7, .38, .07, INK, .01)
    flame(x + .25, .5, 1.75, 1.2); cyl(x + 1.55, .5, 1.98, .52, .62, '#DDE3EC', .08, metal=.5, rough=.3); flame(x + 1.55, .5, 1.74, .9); box(x + 2.25, .5, 2.4, .5, .14, .1, INK, .02)
    lpg(x - 2.45, -.35, 0, 1.55); hose([(x - 2.45, -.35, 2.15), (x - 1.75, -.2, 2.35), (x - .9, -.1, 1.9), (x - .4, .1, 1.62)], .07)
    x = X[1]  # the strait, and ten cylinders: six came by sea
    box(x, 1.1, 0, 8.2, 2.9, .06, SEA, .01)
    for q, w in ((-3.35, 1.5), (3.35, 1.5)):
        d = 1 if q < 0 else -1
        for k, (dx, dy_, ww, dd, h, c) in enumerate(((0, 0, 1.5, 2.4, .6, ROCK), (-.1, .15, 1.25, 2.0, 1.15, '#B5763A'), (-.25, .3, .85, 1.5, 1.7, ROCK), (-.4, .4, .45, .9, 2.25, '#B5763A'))): box(x + q + dx * d, 1.25 + dy_, 0, ww, dd, h, c, .07, rot=d * .08 * k)
    ship(x - .15, 1.15, .9, WHITE, 'HORMUZ', [[RED, RED, RED]], INK, 1.15, .52); waves(x - 2.4, 2.35, 3, .7)
    for i in range(10): lpg(x - 3.45 + i * .72 + (.45 if i >= 6 else 0), -1.35, 0, .62, RED if i < 6 else WHITE)
    for a, w, t, c in ((-3.45 + 2.5 * .72, 4.1, 'by sea', GOLD), (-3.45 + 7.5 * .72 + .45, 2.6, 'made here', WHITE)):
        box(x + a, -2.05, 0, w, .5, .06, INK, .01); flat(t, x + a, -2.05, .3, c)
    x = X[2]  # the barrier, and two tanks: 749,000 and 129,000 barrels a day to one scale
    Hf = 3.1
    for q, v, when in ((-2.0, 749, 'February'), (1.15, 129, 'July')):
        h = Hf * v / 749; cyl(x + q, .6, 0, 1.17, h, RED, .03)
        for a in range(8): an = math.radians(22 + a * 45); cyl(x + q + 1.24 * math.cos(an), .6 + 1.24 * math.sin(an), 0, .045, Hf, WHITE, 0, n=12)
        tor(x + q, .6, Hf, 1.24, .06, WHITE, (0, 0, 0)); box(x + q, -1.25, 0, 2.5, .14, .95, INK, .03); up(f'{v},000', x + q, -1.34, .62, .46, WHITE); up(when, x + q, -1.34, .22, .28, GOLD)
    box(x + 3.4, .2, 0, .36, .36, 1.5, WHITE, .02)
    for i in range(6): rod((x + 3.4 - i * .3, -.05, 1.35), (x + 3.4 - (i + 1) * .3, -.05, 1.35), .13, RED if i % 2 else WHITE)
    lpg(x + 3.35, -1.35, 0, .85)
    x = X[3]  # two sea lanes, one day to one length: 7 to 10 days, 30 to 45 days
    D_ = 6.9 / 45
    for y, lo, hi, nm, dy_ in ((1.7, 7, 10, 'From the Gulf: 7–10 days', 0), (-1.0, 30, 45, 'From America: 30–45 days', 0)):
        a = x - 3.55
        box(a + lo * D_ / 2, y, 0, lo * D_, .85, .1, WHITE, .02); box(a + (lo + hi) * D_ / 2, y, 0, (hi - lo) * D_, .85, .06, '#8FB1F2', .01)
        ship(a + hi * D_ - .75, y + 1.05, .42, INK if hi == 10 else GREEN, '', [[RED, RED, RED]], WHITE, .9)
        flat(nm, x - .2, y - .86, .36, WHITE)
        for d in range(0, hi + 1, 5): box(a + d * D_, y - .36, .1, .04, .14, .015, INK, 0)
    lpg(x + 2.7, 1.7, 0, 1.05)
    x = X[4]  # night: lights off, and the gas passed from ship to ship
    box(x, .6, 0, 8.2, 4.4, .05, '#123456', .01)
    ship(x - 1.65, 1.35, .74, '#3A4456', 'lights off', [[RED, RED]], '#C9D0DB', 1.1, .5); ship(x + 1.75, -.9, .74, '#5B6472', '', [[RED]], WHITE, 1.1)
    hose([(x - 1.2, .95, 1.5), (x - .35, .45, 2.2), (x + .55, -.1, 2.15), (x + 1.4, -.65, 1.45)], .08, GOLD)
    ball(x + 3.0, 1.8, 2.75, .34, '#F4EBC8')
    waves(x - 3.6, -1.45, 3, .8, '#8FB1F2'); waves(x + .2, 2.2, 2, .7, '#8FB1F2'); lpg(x - 3.05, -1.0, .05, .8)
    x = X[5]  # four lorries: three loads in four came from the Middle East
    for i, (q, y) in enumerate(((-2.25, 1.5), (2.0, 1.5), (-2.25, -1.5), (2.0, -1.5))):
        gulf = i < 3; truck(x + q, y, 1.0, INK if gulf else STEEL)
        for k in (-.95, -.25, .45): lpg(x + q + k, y, .48, .62, RED if gulf else WHITE)
        z, d = (1.75, .62) if y > 0 else (.02, -.66); box(x + q - .25, y + d, z, 2.3, .06, .5, WHITE, .01); up('Middle East' if gulf else 'elsewhere', x + q - .25, y + d - .04, z + .25, .33, INK)
        if y > 0: box(x + q - .25, y + d + .06, .4, .08, .05, 1.4, INK, 0)
    x = X[6]  # the strait again, with a gate and a new rule
    box(x, 1.2, 0, 8.2, 2.6, .06, SEA, .01); gate_(x + .55, .55, '24', 'month ban', WHITE, True, 3.2, 2.0)
    ship(x - 2.75, 1.75, .55, INK, '', [[SKY, GOLD]], WHITE, 1.0)
    box(x + 3.35, -.4, 0, .14, .14, 1.5, INK, .01); box(x + 3.15, -.45, 1.5, 1.75, .1, .95, INK, .03); up('from', x + 3.15, -.53, 2.18, .26, GOLD); up('1 January', x + 3.15, -.53, 1.78, .33, WHITE)
    lpg(x - 2.5, -1.15, 0, 1.2); person(x - 1.2, -1.1, INK, 1.15)
    x = X[7]  # the shop counter: what is paid, and what is lost on the same cylinder, to one scale
    H = .25  # one coin is 100 rupees
    for q, v, c, t, who in ((-1.05, 942, WHITE, '₹942', 'you pay'), (1.35, 339.4, RED, '₹339', 'lost in November')):
        m = v / 100
        for j in range(int(math.ceil(m))): f = min(1, m - j); cyl(x + q + .02 * math.sin(j * 2.1), .25, j * H, .8, H * .9 * f, c, .015, metal=.15, rough=.4)
        up(t, x + q, .25, m * H + .95, .6, WHITE); box(x + q, -1.05, 0, 2.15, .12, .55, INK, .03); up(who, x + q, -1.13, .28, .27, WHITE)
    lpg(x - 3.15, -.5, 0, 1.25); person(x + 3.25, -.35, GOLD, 1.45)
    x = X[8]  # twenty cylinders, three missing: LPG use 15% lower; a wood stove beside them
    for j in range(4):
        for i in range(5):
            q, y = x - 3.5 + i * .82, 1.7 - j * .88
            if j == 3 and i >= 2: tor(q, y, .03, .33, .035, INK, (0, 0, 0))
            else: lpg(q, y, 0, .56)
    for d in (-.55, .55): box(x + 2.65 + d, .1, 0, .5, .9, .75, '#B0603A', .12)
    box(x + 2.65, .45, 0, 1.6, .25, .75, '#B0603A', .1)
    for a, b in (((1.5, -.8, .1), (2.75, .1, .22)), ((3.8, -.8, .1), (2.55, .1, .22)), ((2.65, -1.0, .1), (2.65, .1, .3))): rod((x + a[0], a[1], a[2]), (x + b[0], b[1], b[2]), .12, '#7A4E2B')
    flame(x + 2.65, .05, .22, 2.1, ORANGE); flame(x + 2.65, -.05, .22, 1.3, GOLD, 3); cyl(x + 2.65, .1, .78, .68, .6, INK, .12)
    woman(x + 3.4, 1.4, 1.5)
    x = X[9]  # the oil company's office and the bill running out of it
    box(x - 1.75, 1.15, 0, 3.4, 1.4, 2.65, WHITE, .05); box(x - 1.75, 1.15, 2.65, 3.7, 1.6, .18, INK, .03); up('OIL COMPANY', x - 1.75, .43, 2.32, .34, INK)
    for i in range(3):
        for j in range(2): box(x - 2.8 + i * 1.05, .43, .55 + j * .72, .6, .05, .5, SKY, .01)
    pts = [(.15, .35, 1.75), (.85, .0, 1.7), (1.25, -.45, .35), (1.7, -1.0, .06)]
    box(x + 1.35, .15, 0, 2.6, .14, 2.55, WHITE, .03); up('UNPAID', x + 1.35, .06, 2.2, .36, RED); up('over', x + 1.35, .06, 1.72, .3, INK); up('₹74,000', x + 1.35, .06, 1.22, .55, INK); up('crore', x + 1.35, .06, .72, .36, INK); up('30 November', x + 1.35, .06, .28, .24, '#5B6472')
    lpg(x + 3.45, -.75, 0, 1.15); person(x - .2, -1.25, INK, 1.2); person(x - 1.2, -1.15, GOLD, 1.05); person(x - 2.2, -1.25, GREEN, 1.15)
    for i in range(n - 1):  # the red trail from slide to slide
        e = (X[i] + X[i + 1]) / 2
        trail([(e - .75, -2.35), (e, -2.5), (e + .75, -2.35)], c=WHITE if i + 1 in (2, 4, 7) else RED)
    for o in bpy.data.objects:
        if o.type == 'FONT': o.visible_shadow = False
    return cam((0, 0, 1.0), 60, -90, 30, ortho=n * U)
SCENES = {'hormuz': (hormuz_, WHITE), 'deal': (deal_, WHITE), 'dry': (dry_, WHITE), 'tariff': (tariff_, WHITE), 'street': (street_, WHITE), 'bank': (bank_, WHITE), 'petrol': (petrol_, WHITE), 'gst': (gst_, WHITE), 'jobs': (jobs_, WHITE), 'metro': (metro_, WHITE), 'onions': (onions_, WHITE), 'world': (world_, WHITE), 'gate': (gate, GREEN), 'tenbars': (tenbars, WHITE), 'side': (side, INK), 'spend': (spend, PINK), 'quiz': (quiz, PINK), 'horn': (horn, GOLD), 'ten': (ten, ORANGE), 'stairs': (stairs, GOLD), 'ceiling': (ceiling, BLUE), 'table': (table, GREEN), 'growth': (growth, ORANGE), 'solar': (solar, SKY), 'tags': (tags, PINK), 'target': (target, GOLD), 'receipts': (receipts, GREEN), 'tanks': (tanks, SKY)}

def main():
    name, out = sys.argv[1], os.path.abspath(sys.argv[2]); num = [int(a) for a in sys.argv[3:] if a.isdigit()]; A = dict(a.split('=', 1) for a in sys.argv[3:] if '=' in a); w, h, n = (num + [1240, 1754, 64])[:3] if len(num) == 3 else (*(num or [1240, 1754]), 64)
    fn, paper = SCENES[name]; paper = A.get('paper', paper); S = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    S.camera = fn(A); c = S.camera.data; c.shift_x += float(A.get('dx', 0)); c.shift_y += float(A.get('dy', 0)); z = float(A.get('zoom', 1))
    if c.type == 'ORTHO': c.ortho_scale /= z
    else: c.lens *= z
    c.sensor_fit = 'HORIZONTAL'
    bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.is_shadow_catcher = True
    for loc, e, size in (((-9, -13, 17), 2.45, 5), ): l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.angle = .09; o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    W = S.world or bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; bg = W.node_tree.nodes['Background']; q = lin(paper); bg.inputs[0].default_value = tuple(.72 + .28 * x for x in q[:3]) + (1,); bg.inputs[1].default_value = .62
    S.render.engine = 'CYCLES'; S.cycles.samples = n; S.cycles.use_denoising = True; S.cycles.max_bounces = 8; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'
    S.render.resolution_x, S.render.resolution_y = w, h; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; T = 2160 if w > 5400 else w; whole = Image.new('RGBA', (w, h))  # a long story is drawn two slides at a time, or memory runs out
    for a in range(0, w, T):
        if T < w: S.render.use_border = S.render.use_crop_to_border = True; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = a / w, min(a + T, w) / w, 0, 1
        S.render.filepath = out + '.part.png'; bpy.ops.render.render(write_still=True); whole.paste(Image.open(out + '.part.png').convert('RGBA'), (a, 0))
    whole.save(out + '.png'); os.remove(out + '.part.png')
    im = Image.open(out + '.png'); base = Image.new('RGBA', im.size, paper); base.alpha_composite(im); im.save(out); print(name, im.size, os.path.getsize(out) // 1024, 'KB')
if __name__ == '__main__': main()
