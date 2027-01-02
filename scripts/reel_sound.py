"""Sound for a reel, made here from scratch (nobody else's music): a light plucked tune at 120 beats a minute, and small sounds where things happen.
Usage: python3 scripts/reel_sound.py <name> <folder>   reads SOUND and the scene lengths of data/reels/<name>.py, writes <folder>/sound.wav
SOUND: list of (second, kind, loudness); kinds: thud, pop, coin, whoosh, drain, horn, clank, tick."""
import ast, os, re, sys, wave
import numpy as np
R = 44100; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); name, out = sys.argv[1], sys.argv[2]; src = open(f'{ROOT}/data/reels/{name}.py', encoding='utf8').read()
secs = [float(x) for x in re.findall(r'dict\(secs=([\d.]+)', src)]; L = sum(secs); N = int(L * R); mix = np.zeros((N + R * 3, 2)); rng = np.random.default_rng(4)
def add(t, s, g=1., pan=0.): i = int(t * R); s = s[:len(mix) - i]; mix[i:i + len(s), 0] += s * g * (1 - max(0, pan)); mix[i:i + len(s), 1] += s * g * (1 + min(0, pan))
def T(d): return np.arange(int(d * R)) / R
def smooth(x, k): return np.convolve(x, np.ones(k) / k, 'same')
def pluck(f, d=.55): t = T(d); return (np.sin(2 * np.pi * f * t) + .45 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-9 * t) + .25 * np.sin(2 * np.pi * f * 4.01 * t) * np.exp(-22 * t)) * np.exp(-6.5 * t) * np.minimum(1, t * 400)
def bass(f, d=.42): t = T(d); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-5 * t) * np.minimum(1, t * 150)
def kick(): t = T(.28); return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-32 * t)))) * np.exp(-13 * t)
def hat(): t = T(.05); n = rng.normal(size=len(t)); return (n - smooth(n, 6)) * np.exp(-90 * t)
def clap(): t = T(.16); n = rng.normal(size=len(t)); return (smooth(n, 3) - smooth(n, 30)) * np.exp(-28 * t)
def fx(k):
    if k == 'thud': t = T(.5); return np.sin(2 * np.pi * (70 * t + 12 * (1 - np.exp(-25 * t)))) * np.exp(-9 * t) + .25 * smooth(rng.normal(size=len(t)), 20) * np.exp(-30 * t)
    if k == 'pop': t = T(.12); return np.sin(2 * np.pi * (380 * t + 1900 * t * t)) * np.exp(-30 * t)
    if k == 'coin': t = T(.4); return sum(np.sin(2 * np.pi * f * t) * np.exp(-d * t) for f, d in ((2350, 14), (3710, 18), (5230, 26))) * .4
    if k == 'clank': t = T(.5); return sum(np.sin(2 * np.pi * f * t) * np.exp(-d * t) for f, d in ((410, 9), (713, 12), (1170, 16))) * .4
    if k == 'tick': t = T(.03); return np.sin(2 * np.pi * 1900 * t) * np.exp(-150 * t)
    if k == 'whoosh': t = T(.45); n = rng.normal(size=len(t)); return (smooth(n, 12) - smooth(n, 70)) * np.sin(np.pi * t / .45) ** 2 * 2
    if k == 'drain': t = T(1.7); return np.sin(2 * np.pi * (330 * t - 62 * t * t)) * np.sin(np.pi * t / 1.7) * .5 + (smooth(rng.normal(size=len(t)), 25)) * np.sin(np.pi * t / 1.7) * .7
    if k == 'horn': t = T(1.2); return sum(np.sign(np.sin(2 * np.pi * f * t)) * .0 + np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) + .3 * np.sin(6 * np.pi * f * t) for f in (116.5, 155.6)) * np.minimum(1, t * 12) * np.minimum(1, (1.2 - t) * 4) * .3
m = lambda n: 440 * 2 ** ((n - 69) / 12); CH = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 55, 60, 64), (55, 59, 62, 67)]; PAT = (0, 2, 1, 3, 2, 1, 3, 2); beat = .5; night = sum(secs[:4]), sum(secs[:5])
for i in range(int(L / (beat / 2)) + 1):
    t = i * beat / 2; bar = int(t / (beat * 4)); ch = CH[bar % 4]; quiet = night[0] <= t < night[1]
    if t > L - .9: break
    if i % 2 == 0 or (i // 8) % 2: add(t, pluck(m(ch[PAT[i % 8]] + 12)), .105 if quiet else .15, .35 * (-1) ** i)
    if i % 4 == 0: add(t, bass(m(ch[0] - 12 - (12 if ch[0] > 56 else 0))), .32)
    if not quiet and t >= 1.0:
        if i % 4 == 0: add(t, kick(), .5)
        if i % 4 == 2: add(t, hat(), .1)
        if i % 8 == 4: add(t, clap(), .22)
for c in CH[0]: add(L - .55, pluck(m(c), 1.6), .14)
S = ast.literal_eval(re.search(r'^SOUND = (\[.*?\n\])', src, re.S | re.M)[1])
for sc, t, k, g in S: add(sum(secs[:sc - 1]) + t, fx(k), g)
x = mix[:N]; e = np.minimum(1, (N - np.arange(N)) / (R * .25)); x = np.tanh(x * 1.25) * e[:, None]; x *= .8 / np.abs(x).max()
w = wave.open(f'{out}/sound.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close(); print('sound', round(L, 2), 's')
