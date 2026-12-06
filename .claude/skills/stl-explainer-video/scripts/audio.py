# Procedural soundtrack: music bed + SFX + Kokoro voiceover, mixed to a 48 kHz stereo WAV.
import numpy as np, soundfile as sf, json, sys
SR = 48000
DUR = 17.6
N = int(DUR * SR)
rng = np.random.default_rng(3)
t_all = np.arange(N) / SR

def env_ad(n, a, d):
    e = np.ones(n)
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    e[na:] = np.exp(-np.arange(n - na) / (d * SR))
    return e

def onepole_lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y

def lp_fast(x, fc):           # FFT brick-ish low-pass (vectorised)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))

def hp_fast(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= (f / fc) ** 4 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))

def bp_fast(x, lo, hi): return hp_fast(lp_fast(x, hi), lo)

def place(buf, sig, t0, gain=1.0):
    i0 = int(t0 * SR)
    if i0 >= len(buf): return
    sig = sig[: len(buf) - i0]
    buf[i0:i0 + len(sig)] += gain * sig

# ---------------- music: 100 BPM lo-fi, Am7 - Fmaj7 - Cmaj7 - G6 ----------------
BPM = 100; beat = 60 / BPM; bar = 4 * beat
music = np.zeros(N)
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 64]]
roots = [45, 41, 48, 43]
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
for b in range(int(DUR / bar) + 1):
    ch = chords[b % 4]; t0 = b * bar
    n = int(bar * SR); tt = np.arange(n) / SR
    pad = np.zeros(n)
    for m in ch:
        for det in (-0.07, 0.07):
            f = mtof(m + det)
            pad += np.sign(np.sin(2 * np.pi * f * tt)) * 0.25 + np.sin(2 * np.pi * f * tt)
    pad = lp_fast(pad, 1400) * env_ad(n, 0.25, 6.0) * 0.05
    place(music, pad, t0)
    # bass on beats 1 and 3 (+ pickup)
    for bt, dur in ((0, 1.6), (2, 1.2), (3.5, 0.45)):
        nn = int(dur * beat * SR); tb = np.arange(nn) / SR
        f = mtof(roots[b % 4] - 12 + (7 if bt == 3.5 else 0))
        bs = (np.sin(2 * np.pi * f * tb) + 0.3 * np.sin(4 * np.pi * f * tb)) * env_ad(nn, 0.01, 0.5)
        place(music, bs * 0.16, t0 + bt * beat)
# drums
def kick():
    n = int(0.45 * SR); tt = np.arange(n) / SR
    f = 45 + 95 * np.exp(-tt / 0.035)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.16)
def snare():
    n = int(0.3 * SR); tt = np.arange(n) / SR
    nz = bp_fast(rng.standard_normal(n), 900, 6000) * np.exp(-tt / 0.09)
    return nz * 0.7 + np.sin(2 * np.pi * 190 * tt) * np.exp(-tt / 0.05) * 0.4
def hat(open_=False):
    n = int((0.18 if open_ else 0.05) * SR); tt = np.arange(n) / SR
    return hp_fast(rng.standard_normal(n), 7000) * np.exp(-tt / (0.06 if open_ else 0.015))
K, Sn = kick(), snare()
kick_times = []
nb = int(DUR / beat) + 1
for i in range(nb):
    tb = i * beat
    if i % 4 in (0, 2) and tb > 0.0:
        place(music, K, tb, 0.55); kick_times.append(tb)
    if i % 4 in (1, 3):
        place(music, Sn, tb + 0.012, 0.22)
    place(music, hat(), tb, 0.06); place(music, hat(i % 8 == 7), tb + beat / 2 + 0.018, 0.045)
# vinyl crackle
crk = np.zeros(N); idx = rng.integers(0, N, 900); crk[idx] = rng.standard_normal(900)
music += hp_fast(crk, 2500) * 0.05 + hp_fast(rng.standard_normal(N), 4000) * 0.0025
# sidechain on kicks
sc = np.ones(N)
for tk in kick_times:
    i0 = int(tk * SR); n = int(0.25 * SR)
    sc[i0:i0 + n] = np.minimum(sc[i0:i0 + n], 1 - 0.45 * np.exp(-np.arange(min(n, N - i0)) / (0.08 * SR)))
music *= sc
# music intro: drums enter with the timelapse; hook has pad only
intro = np.clip((t_all - 2.0) / 0.25, 0, 1)
music = music * (0.35 + 0.65 * intro)
music *= np.clip((DUR - t_all) / 0.6, 0, 1)        # fade out

# ---------------- SFX ----------------
sfx = np.zeros(N)
# 1) stepper "song" while the nozzle traces the outline (0-2.2 s)
loops = json.load(open('loops.json'))
n1 = int(2.2 * SR); tt = np.arange(n1) / SR
P = np.array(loops[0])
seglen = np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1); cum = np.r_[0, np.cumsum(seglen)]
s = 2.0 + 25.0 * tt
dx = np.gradient(np.interp(s, cum, np.r_[P[:, 0], P[0, 0]])) * SR
dy = np.gradient(np.interp(s, cum, np.r_[P[:, 1], P[0, 1]])) * SR
fx, fy = 28 * np.abs(dx) + 60, 28 * np.abs(dy) + 60
st = np.sign(np.sin(2 * np.pi * np.cumsum(fx) / SR)) + np.sign(np.sin(2 * np.pi * np.cumsum(fy) / SR))
st = lp_fast(st, 2500) * 0.05
fan = lp_fast(rng.standard_normal(n1), 1800) * 0.02
place(sfx, (st + fan) * np.clip(tt / 0.05, 0, 1) * np.clip((2.2 - tt) / 0.15, 0, 1), 0.0)
# 2) timelapse: rapid chirps + rising whoosh (2.2-5.6 s)
for k in range(int(3.3 * 24)):
    t0 = 2.25 + k / 24
    n = int(0.03 * SR); tc = np.arange(n) / SR; f = rng.uniform(500, 1600)
    place(sfx, np.sign(np.sin(2 * np.pi * f * tc)) * np.exp(-tc / 0.012) * 0.07, t0)
def whoosh(dur, f0, f1, g):
    n = int(dur * SR); tw = np.arange(n) / SR
    x = rng.standard_normal(n)
    out = np.zeros(n); seg_ = 2048
    for i in range(0, n, seg_):
        fc = f0 + (f1 - f0) * (i / n)
        out[i:i + seg_] = bp_fast(x[i:i + seg_], fc * 0.6, fc * 1.6) if len(x[i:i + seg_]) > 64 else 0
    e = np.sin(np.pi * np.clip(tw / dur, 0, 1)) ** 2
    return out * e * g
place(sfx, whoosh(0.55, 400, 2600, 0.32), 1.95)            # into timelapse
# 3) head lifts (servo whir), sheet flex creak, POP, settle ticks
n = int(0.6 * SR); tw = np.arange(n) / SR
place(sfx, np.sin(2 * np.pi * np.cumsum(300 + 500 * tw) / SR) * np.sin(np.pi * tw / 0.6) * 0.035, 5.9)
n = int(1.0 * SR); tw = np.arange(n) / SR
creak = bp_fast(rng.standard_normal(n), 120, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * tw)) * np.sin(np.pi * tw / 1.0) * 0.20
place(sfx, creak, 7.2)
def pop():
    n = int(0.25 * SR); tp = np.arange(n) / SR
    crack = hp_fast(rng.standard_normal(n), 1500) * np.exp(-tp / 0.006) * 1.0
    thump = np.sin(2 * np.pi * (90 + 120 * np.exp(-tp / 0.01)) * tp) * np.exp(-tp / 0.05) * 0.8
    ring = np.sin(2 * np.pi * 2300 * tp) * np.exp(-tp / 0.03) * 0.15
    return crack + thump + ring
place(sfx, pop(), 8.15, 0.55)
def tick(f=3200, g=0.12):
    n = int(0.05 * SR); tp = np.arange(n) / SR
    return (hp_fast(rng.standard_normal(n), 2000) * np.exp(-tp / 0.003) + np.sin(2 * np.pi * f * tp) * np.exp(-tp / 0.01) * 0.5) * g
place(sfx, tick(2800, 0.25), 8.43); place(sfx, tick(3100, 0.12), 8.6)
# 4) desk: transition whoosh, phone fall whoosh, CLACK landing, settle tick
place(sfx, whoosh(0.5, 2500, 500, 0.30), 8.95)
place(sfx, whoosh(0.5, 300, 1800, 0.26), 10.5)
def clack():
    n = int(0.3 * SR); tp = np.arange(n) / SR
    body = (np.sin(2 * np.pi * 2150 * tp) * np.exp(-tp / 0.02) + 0.7 * np.sin(2 * np.pi * 3450 * tp) * np.exp(-tp / 0.012))
    thud = np.sin(2 * np.pi * (110 + 80 * np.exp(-tp / 0.008)) * tp) * np.exp(-tp / 0.045)
    hit = hp_fast(rng.standard_normal(n), 1200) * np.exp(-tp / 0.004)
    return body * 0.35 + thud * 0.9 + hit * 0.6
place(sfx, clack(), 11.0, 0.6); place(sfx, tick(2600, 0.15), 11.13)
# label pops
def bloop(f0=900, f1=600, g=0.2):
    n = int(0.12 * SR); tp = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * tp / 0.12) / SR) * np.exp(-tp / 0.05) * g
place(sfx, bloop(), 10.3); place(sfx, bloop(1000, 700), 12.0)
# 5) hero: orbit whoosh, CTA bell, PiP slide
place(sfx, whoosh(0.7, 500, 1500, 0.2), 13.7)
def bell():
    n = int(1.2 * SR); tp = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318.5 * tp) + 0.5 * np.sin(2 * np.pi * 2637 * tp) + 0.25 * np.sin(2 * np.pi * 3955 * tp)) * np.exp(-tp / 0.35) * 0.09
place(sfx, bell(), 14.0)
place(sfx, whoosh(0.4, 800, 2200, 0.16), 15.25)

# ---------------- voiceover ----------------
voice = sys.argv[1] if len(sys.argv) > 1 else 'af_heart'
meta = json.load(open(f'vo_{voice}.json'))
VO_START = [0.15, 2.25, 6.0, 9.45, 14.0]
vo = np.zeros(N)
for item, t0 in zip(meta, VO_START):
    a, sr = sf.read(f"vo_{voice}_{item['i']}.wav", dtype='float64')
    if a.ndim > 1: a = a.mean(1)
    tt = np.arange(0, len(a) / sr, 1 / SR)
    a48 = np.interp(tt, np.arange(len(a)) / sr, a)
    # light "radio" polish: gentle presence lift via parallel high-pass
    a48 = a48 + 0.25 * hp_fast(a48, 3000)
    place(vo, a48, t0)
vo /= np.abs(vo).max() + 1e-9
vo *= 0.80
# duck music under voice
act = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), 'same')
duck = 1 - 0.68 * np.clip(act * 3, 0, 1)
mix_m = music / (np.abs(music).max() + 1e-9) * 0.30 * duck
mix_s = sfx / (np.abs(sfx).max() + 1e-9) * 0.55
L = vo + mix_m + mix_s
# stereo: music slightly wide (Haas), VO + SFX centred
d = int(0.012 * SR)
mr = np.r_[np.zeros(d), mix_m[:-d]]
left, right = vo + mix_s + mix_m, vo + mix_s + (0.6 * mix_m + 0.4 * mr)
st = np.stack([left, right], 1)
st = np.tanh(st * 1.15) / np.tanh(1.15)
st /= np.abs(st).max() / 0.93
sf.write('soundtrack.wav', st.astype(np.float32), SR)
np.savez_compressed('stems.npz', vo=vo.astype(np.float32), music=mix_m.astype(np.float32), sfx=mix_s.astype(np.float32))
rms_vo = np.sqrt(np.mean(st[np.abs(vo) > 0.02] ** 2))
print('soundtrack.wav', st.shape, 'VO-section RMS dBFS', round(20 * np.log10(rms_vo), 1), 'peak', round(float(np.abs(st).max()), 3))
json.dump({'VO_START': VO_START}, open('audio_meta.json', 'w'))
