"""3D illustrations for the magazine covers, story openers and social posts, built from the site's own data.
Usage, after a build: python3 scripts/art.py <scene> <out.jpg> [width height samples] [key=value ...]
Needs: pip install bpy (Blender as a Python module) and pillow. Runs on a CPU, about two minutes a page.
Every scene is a function below. Heights that stand for a figure are to scale from zero and read from dist/api/series or passed in.
A new scene: write a function that adds objects with the helpers, returns the camera, and is named in SCENES with its paper colour."""
import json, math, os, sys
import bpy
from mathutils import Vector
from PIL import Image
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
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
        for i in range(4):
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
SCENES = {'quiz': (quiz, PINK), 'horn': (horn, GOLD), 'ten': (ten, ORANGE), 'stairs': (stairs, GOLD), 'ceiling': (ceiling, BLUE), 'table': (table, GREEN), 'growth': (growth, ORANGE), 'solar': (solar, SKY), 'tags': (tags, PINK), 'target': (target, GOLD), 'receipts': (receipts, GREEN), 'tanks': (tanks, SKY)}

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
    S.render.resolution_x, S.render.resolution_y = w, h; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.render.filepath = out + '.png'; bpy.ops.render.render(write_still=True)
    im = Image.open(out + '.png'); base = Image.new('RGBA', im.size, paper); base.alpha_composite(im); base.convert('RGB').save(out, quality=90, subsampling=0); os.remove(out + '.png'); print(name, im.size, os.path.getsize(out) // 1024, 'KB')
main()
