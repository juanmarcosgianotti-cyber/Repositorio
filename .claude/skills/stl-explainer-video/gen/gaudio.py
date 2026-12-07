# Soundtrack for a recipe language: procedural ukulele groove (+ optional sleigh bells), SFX on the recipe's cuts/labels,
# the VO lines at their recipe times, ducking, then loudness-normalised to -14.5 LUFS (ffmpeg ebur128 + gain + limiter).
# Usage: VENV/bin/python gaudio.py RECIPE.json LANG      -> WORK/soundtrack_<lang>.wav
import numpy as np, soundfile as sf, json, sys, os, subprocess, re
R = json.load(open(sys.argv[1])); LANG = sys.argv[2]
RD = os.path.dirname(os.path.abspath(sys.argv[1]))
WORK = os.environ.get('WORK_DIR') or os.path.join(RD, 'work')
L = R['lang'][LANG]
SR = 48000; DUR = R['dur']; N = int(DUR * SR)
rng = np.random.default_rng(7)
t_all = np.arange(N) / SR
CUTS = [s['t'][0] for s in R['segments'][1:]]
MUS = R.get('music', {})

def env_ad(n, a, d):
    e = np.ones(n); na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / (d * SR)); return e
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= (f / fc) ** 4 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def bp(x, lo, hi): return hp(lp(x, hi), lo)
def place(buf, sig, t0, gain=1.0):
    i0 = int(t0 * SR)
    if i0 >= len(buf) or i0 + len(sig) <= 0: return
    if i0 < 0: sig = sig[-i0:]; i0 = 0
    sig = sig[: len(buf) - i0]; buf[i0:i0 + len(sig)] += gain * sig
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)

def ks(freq, dur, bright=0.6, decay=0.996):
    p = max(2, int(round(SR / freq))); n = int(dur * SR)
    y = np.zeros(n + p); y[:p] = lp(rng.uniform(-1, 1, p * 8), 2000 + 7000 * bright)[:p]
    k = p
    while k < n + p:
        prev = y[k - p:k]; nxt = 0.5 * (prev + np.r_[prev[1:], prev[-1]]) * decay
        m = min(p, n + p - k); y[k:k + m] = nxt[:m]; k += m
    out = y[:n]; out *= np.clip(np.arange(n) / (0.002 * SR), 0, 1)
    return out / (np.abs(out).max() + 1e-9)

# ---------------- music ----------------
BPM = MUS.get('bpm', 118); beat = 60 / BPM; bar = 4 * beat
CH = [[67, 60, 64, 72], [67, 62, 67, 71], [69, 60, 64, 69], [69, 60, 65, 69]]
ROOT = [48, 43, 45, 41]
uke = np.zeros(N); bass = np.zeros(N); drums = np.zeros(N); glock = np.zeros(N); bells = np.zeros(N)
PAT = [(0, 'D', 1.0), (2, 'D', 0.85), (3, 'U', 0.6), (5, 'U', 0.65), (6, 'D', 0.9), (7, 'U', 0.6)]
nbar = int(DUR / bar) + 2
for b in range(nbar):
    ch = CH[b % 4]; t0 = b * bar
    for pos, dirn, acc in PAT:
        ts = t0 + pos * beat / 2; order = ch if dirn == 'D' else ch[::-1]
        for j, m in enumerate(order):
            s = ks(mtof(m), 0.9, bright=0.55 if dirn == 'D' else 0.4, decay=0.9975)
            place(uke, s * acc * (0.9 if dirn == 'D' else 0.7), ts + j * 0.009 + rng.uniform(0, 0.003))
    for bt, dur, iv in ((0, 1.5, 0), (1.5, 0.45, 0), (2, 1.0, 7), (3.5, 0.45, 12)):
        n = int(dur * beat * SR); tb = np.arange(n) / SR; f = mtof(ROOT[b % 4] - 12 + iv)
        bs = np.tanh(1.6 * (np.sin(2 * np.pi * f * tb) + 0.25 * np.sin(4 * np.pi * f * tb))) * env_ad(n, 0.008, 0.35)
        place(bass, bs, t0 + bt * beat)
MOT = [(0, 76), (0.5, 79), (1, 81), (1.5, 79), (2.5, 76), (3, 74), (3.5, 72)]
def glk(f):
    n = int(0.9 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2.76 * f * tt) * np.exp(-tt / 0.05)) * np.exp(-tt / 0.32)
for b in range(1, nbar):
    if b % 2 == 0: continue
    for pos, m in MOT: place(glock, glk(mtof(m + (0 if b % 4 == 1 else -3))), b * bar + pos * beat)
def kick():
    n = int(0.35 * SR); tt = np.arange(n) / SR; f = 50 + 110 * np.exp(-tt / 0.03)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.13)
def clap():
    n = int(0.25 * SR); tt = np.arange(n) / SR; x = bp(rng.standard_normal(n), 900, 4500)
    e = np.exp(-tt / 0.06) + 0.6 * np.exp(-np.clip(tt - 0.011, 0, None) / 0.008) * (tt > 0.011) + 0.5 * np.exp(-np.clip(tt - 0.022, 0, None) / 0.008) * (tt > 0.022)
    return x * e
def shaker(g):
    n = int(0.07 * SR); tt = np.arange(n) / SR
    return hp(rng.standard_normal(n), 6000) * np.sin(np.pi * np.clip(tt / 0.07, 0, 1)) ** 2 * g
def jingle(g):                        # sleigh-bell cluster: detuned inharmonic partials with fast decay
    n = int(0.22 * SR); tt = np.arange(n) / SR; out = np.zeros(n)
    for _ in range(5):
        f0 = rng.uniform(2600, 4200); dt = rng.uniform(0, 0.02)
        e = np.exp(-np.clip(tt - dt, 0, None) / 0.045) * (tt >= dt)
        out += (np.sin(2 * np.pi * f0 * tt) + 0.5 * np.sin(2 * np.pi * 2.41 * f0 * tt)) * e
    return (out + hp(rng.standard_normal(n), 7000) * np.exp(-tt / 0.02) * 0.8) * g
K, C = kick(), clap()
for i in range(int(DUR / beat) + 2):
    tb = i * beat
    if i % 4 in (0, 2): place(drums, K, tb, 0.8)
    if i % 4 in (1, 3): place(drums, C, tb + 0.005, 0.35)
    for q in range(4): place(drums, shaker(0.10 if q % 2 else 0.05), tb + q * beat / 4 + 0.004)
    if MUS.get('jingle'):
        for q in range(2): place(bells, jingle(0.16 if q == 0 else 0.10), tb + q * beat / 2 + 0.003)
first_cut = CUTS[0] if CUTS else 1.0
groove = np.clip((t_all - first_cut + 0.05) / 0.08, 0, 1)
music = (uke * 0.22 + glock * 0.05 * groove + bass * 0.20 * (0.25 + 0.75 * groove) + drums * 0.30 * (0.15 + 0.85 * groove)
         + bells * 0.10 * (0.4 + 0.6 * groove))
music *= np.clip(t_all / 0.03, 0, 1) * np.clip((DUR - t_all) / 0.05, 0, 1)

# ---------------- SFX ----------------
sfx = np.zeros(N)
def whoosh(dur, f0, f1, g):
    n = int(dur * SR); tw = np.arange(n) / SR; x = rng.standard_normal(n); out = np.zeros(n); sg = 2048
    for i in range(0, n, sg):
        fc = f0 + (f1 - f0) * (i / n); blk = x[i:i + sg]
        out[i:i + sg] = bp(blk, fc * 0.6, fc * 1.6) if len(blk) > 64 else 0
    return out * np.sin(np.pi * np.clip(tw / dur, 0, 1)) ** 2 * g
def bloop(f0=900, f1=600, g=0.25):
    n = int(0.12 * SR); tp = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * tp / 0.12) / SR) * np.exp(-tp / 0.05) * g
def tick(f=3200, g=0.12):
    n = int(0.05 * SR); tp = np.arange(n) / SR
    return (hp(rng.standard_normal(n), 2000) * np.exp(-tp / 0.003) + np.sin(2 * np.pi * f * tp) * np.exp(-tp / 0.01) * 0.5) * g
def boom(g=1.0):
    n = int(0.9 * SR); tp = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(38 + 50 * np.exp(-tp / 0.12)) / SR) * np.exp(-tp / 0.35) * g
def ding(g=0.12):
    n = int(1.2 * SR); tp = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318.5 * tp) + 0.5 * np.sin(2 * np.pi * 2637 * tp) + 0.25 * np.sin(2 * np.pi * 3955 * tp)) * np.exp(-tp / 0.35) * g
def slice_(dur, g):                   # paper being sliced: bright filtered noise with a slight crackle
    n = int(dur * SR); tt = np.arange(n) / SR
    x = bp(rng.standard_normal(n), 2500, 9000) * (0.7 + 0.3 * (rng.random(n) > 0.995))
    return x * np.clip(tt / 0.03, 0, 1) * np.clip((dur - tt) / 0.06, 0, 1) * g
def stepper(dur, g):                  # printer steppers: tonal whine with quick direction changes
    n = int(dur * SR); tt = np.arange(n) / SR; f = 520 + 180 * np.sign(np.sin(2 * np.pi * 3.1 * tt)) + 60 * np.sin(2 * np.pi * 0.7 * tt)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return lp(s, 2400) * np.clip(tt / 0.05, 0, 1) * np.clip((dur - tt) / 0.08, 0, 1) * g
for k, c in enumerate(CUTS):
    place(sfx, whoosh(0.42, 600 if k % 2 == 0 else 3000, 3200 if k % 2 == 0 else 700, 0.40), c - 0.28)
    if k == 0: place(sfx, boom(0.5), c)
for s in R['segments']:
    pass
if 'print' in R['shots']:
    a, b = R['shots']['print']; place(sfx, stepper(b - a - 0.5, 0.10), a + 0.1)
    place(sfx, bloop(), a + 0.35)
for lab in L.get('labels', []): place(sfx, bloop(1000, 700), lab['t'][0])
if L.get('facts_label'): place(sfx, bloop(800, 560), L['facts_label']['t'][0])
place(sfx, bloop(900, 640, 0.2), R['segments'][-1]['t'][0] + 0.15)
place(sfx, ding(0.13), L['cta_t'] + 0.05)
for ev in R.get('sfx', []):
    if ev['kind'] == 'slice': place(sfx, slice_(ev['t'][1] - ev['t'][0], ev.get('g', 0.18)), ev['t'][0])
    elif ev['kind'] == 'tick': place(sfx, tick(ev.get('f', 2600), ev.get('g', 0.25)), ev['t'])
    elif ev['kind'] == 'whoosh': place(sfx, whoosh(ev.get('d', 0.4), ev.get('f0', 700), ev.get('f1', 2800), ev.get('g', 0.3)), ev['t'])

# ---------------- voiceover ----------------
meta = json.load(open(os.path.join(WORK, f'vo_{LANG}.json')))
vo = np.zeros(N)
for it in meta:
    a, sr = sf.read(os.path.join(WORK, f"vo_{LANG}_{it['i']}.wav"), dtype='float64')
    if a.ndim > 1: a = a.mean(1)
    a48 = np.interp(np.arange(0, len(a) / sr, 1 / SR), np.arange(len(a)) / sr, a)
    place(vo, a48 + 0.25 * hp(a48, 3000), it['t'])
vo /= np.abs(vo).max() + 1e-9; vo *= 0.80
act = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), 'same')
duck = 1 - MUS.get('duck', 0.74) * np.clip(act * 3, 0, 1)
mix_m = music / (np.abs(music).max() + 1e-9) * 0.32 * duck
mix_s = sfx / (np.abs(sfx).max() + 1e-9) * 0.50
d = int(0.012 * SR); mr = np.r_[np.zeros(d), mix_m[:-d]]
st = np.stack([vo + mix_s + mix_m, vo + mix_s + (0.6 * mix_m + 0.4 * mr)], 1)
st = np.tanh(st * 1.2) / np.tanh(1.2); st /= np.abs(st).max() / 0.93
pre = os.path.join(WORK, f'soundtrack_{LANG}_pre.wav'); out = os.path.join(WORK, f'soundtrack_{LANG}.wav')
sf.write(pre, st.astype(np.float32), SR)

def lufs(p):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
target = R.get('lufs', -14.5)
g = target - lufs(pre)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-af', f'volume={g:.2f}dB,alimiter=limit=0.95:level=disabled', out], check=True)
print('soundtrack', LANG, 'gain', round(g, 2), 'dB ->', lufs(out), 'LUFS')
