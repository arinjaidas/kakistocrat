"""Makes a reel: 1080 x 1920, 30 pictures a second, real 3D movement with the objects of story_scenes.py, captions inside Instagram's safe area.
Usage: python3 scripts/reel.py <name> <folder> still 0.5 1.5     a few frames to look at, at those fractions of every scene (add scene=2 for one scene)
       python3 scripts/reel.py <name> <folder> film [scene=2]    each scene as <folder>/s<number>.mp4, without sound
A reel is a module in data/reels/<name>.py with SCENES: a list of dicts (secs, bg, ink, build, words, foot). build() makes the objects and returns (camera, update), update(t) moves them, t in seconds.
words: list of (from second, text, size). Anything that stands for a figure is to scale from zero. Nothing is posted from here."""
import importlib.util, math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story_scenes as ss
from story_scenes import *
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1080, 1920, 30
def clamp(a): return max(0., min(1., a))
def ease(t, a, b): k = clamp((t - a) / (b - a)); return k * k * (3 - 2 * k)
def out(t, a, b): return 1 - (1 - clamp((t - a) / (b - a))) ** 3
def pop(t, a, d=.35):  # grows from nothing, a little too far, then settles
    k = clamp((t - a) / d); return 0.0001 if k <= 0 else 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2
def drop(t, a, h, d=.38):  # height of something falling from h and bouncing once
    k = t - a
    if k < 0: return h
    if k < d: return h * (1 - (k / d) ** 2)
    k = (k - d) / (d * .7); return h * .09 * 4 * k * (1 - k) if k < 1 else 0
def group(fn, *a, **k):  # everything fn makes, held together so that it can be moved
    old = set(bpy.data.objects); fn(*a, **k); P = bpy.data.objects.new('g', None); bpy.context.collection.objects.link(P)
    for q in set(bpy.data.objects) - old - {P}:
        if q.parent is None: q.parent = P
    return P
def setup(bg, sun=2.45, sky=.62, samples=5):
    S = bpy.context.scene; bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.is_shadow_catcher = True
    l = bpy.data.lights.new('s', 'SUN'); l.energy = sun; l.angle = .09; o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.rotation_euler = Vector((9, 13, -17)).to_track_quat('-Z', 'Y').to_euler()
    w = S.world or bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; q = lin(bg); b.inputs[0].default_value = tuple(.72 + .28 * x for x in q[:3]) + (1,); b.inputs[1].default_value = sky
    S.render.engine = 'CYCLES'; C = S.cycles; C.samples = samples; C.use_adaptive_sampling = True; C.adaptive_threshold = .05; C.use_denoising = True; C.denoising_quality = 'FAST'; C.max_bounces = 3; C.diffuse_bounces = 2; C.glossy_bounces = 1; C.caustics_reflective = C.caustics_refractive = False
    S.render.use_persistent_data = True; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'; S.render.resolution_x, S.render.resolution_y = W, H; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.render.image_settings.compression = 0
def view(target, width, el=24, az=-90, up=.1, lens=60):  # the camera; width: how much of the scene fits across
    c = cam(target, width * lens / 36, az, el, lens=lens, shift=(0, up)); c.data.sensor_fit = 'HORIZONTAL'; return c
_f = {}
def font(size, kind='News'):
    k = (size, kind)
    if k not in _f:
        _f[k] = ImageFont.truetype(f"{ROOT}/static/fonts/{'Newsreader' if kind == 'News' else 'IBMPlexSans-SemiBold'}.ttf", size)
        if kind == 'News': _f[k].set_variation_by_axes([72, 500] if [a['name'] for a in _f[k].get_variation_axes()][0] not in (b'Weight', 'Weight') else [500, 72])
    return _f[k]
def wrap(d, s, f, w):
    rows = []
    for part in s.split('\n'):
        row = ''
        for x in part.split(' '):
            if row and d.textlength(row + ' ' + x, font=f) > w: rows.append(row); row = x
            else: row = (row + ' ' + x).strip()
        rows.append(row)
    return rows
def caption(im, sc, t):  # words come up one after the other; the top 230 and bottom 400 pixels belong to Instagram
    lay = Image.new('RGBA', im.size); d = ImageDraw.Draw(lay); y = 262
    for at, s, size in sc['words']:
        f = font(size); rows = wrap(d, s, f, 920); n = 0
        for r in rows:
            x = 76
            for w in r.split(' '):
                k = out(t, at + n * .055, at + n * .055 + .2); n += 1
                if k > 0: d.text((x, y + (1 - k) * 34), w, font=f, fill=sc['ink'] + f'{int(255 * k):02x}')
                x += d.textlength(w + ' ', font=f)
            y += int(size * 1.0)
        y += int(size * .3)
    if sc.get('foot'): d.text((76, 1534), sc['foot'], font=font(29, 'Plex'), fill=sc['ink'] + 'd0')
    im.alpha_composite(lay); return im
def load(name):
    sp = importlib.util.spec_from_file_location('reel_' + name, f'{ROOT}/data/reels/{name}.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m.SCENES
def frame(sc, upd, t, tmp):
    upd(t); R = bpy.context.scene.render; R.filepath = tmp; top = 0 if t < sc.get('tall', 0) else sc.get('top', 640); low = sc.get('low', 1520)  # only the part with objects is drawn in 3D, at three quarters of the size; the words are drawn at full size
    R.resolution_percentage = 75; R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = 0, 1, 1 - low / H, 1 - top / H; bpy.ops.render.render(write_still=True)
    base = Image.new('RGBA', (W, H), sc['bg']); a = np.array(Image.open(tmp).convert('RGBA').resize((W, low - top), Image.LANCZOS)); n = low - top; r = np.clip(np.minimum(np.arange(n) / 90, (n - 1 - np.arange(n)) / 150), 0, 1)[:, None]; only = a[..., :3].max(2) < 12  # shadows fade out before the edge of the drawn part, so that no line shows
    a[..., 3] = np.where(only & (a[..., 3] < 250), a[..., 3] * r, a[..., 3]); base.alpha_composite(Image.fromarray(a), (0, top)); return caption(base, sc, t).convert('RGB')
def main():
    name, folder, mode = sys.argv[1], os.path.abspath(sys.argv[2]), sys.argv[3]; os.makedirs(folder, exist_ok=True); only = [int(a[6:]) for a in sys.argv if a.startswith('scene=')]; at = [float(a) for a in sys.argv[4:] if '=' not in a] or [.6]; tmp = f'{folder}/.frame{os.getpid()}.png'
    for i, sc in enumerate(load(name), 1):
        if only and i not in only: continue
        bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear(); camera, upd = sc['build'](); bpy.context.scene.camera = camera; setup(sc['bg'], sc.get('sun', 2.45), sc.get('sky', .62))
        for o in bpy.data.objects:
            if o.type == 'FONT': o.visible_shadow = False
        N = round(sc['secs'] * FPS)
        if mode == 'still':
            for a in at: frame(sc, upd, a * sc['secs'], tmp).save(f'{folder}/s{i}-{a}.jpg', quality=92)
            continue
        part = f'{folder}/.s{i}.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-video_track_timescale', '30000', part], stdin=subprocess.PIPE)
        for k in range(N): p.stdin.write(frame(sc, upd, k / FPS, tmp).tobytes()); print(i, k + 1, N, flush=True) if k % 15 == 14 else None
        p.stdin.close(); assert p.wait() == 0; os.replace(part, f'{folder}/s{i}.mp4'); print('scene', i, 'done', flush=True)
    if os.path.exists(tmp): os.remove(tmp)
if __name__ == '__main__': sys.modules['reel'] = sys.modules['__main__']; main()
