# Compose the multicolour-without-AMS short over the Blender frames. Usage: python compose.py en|es OUT.mp4 [--check t1,t2]
import numpy as np, soundfile as sf, json, sys, os, subprocess, asyncio, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
CA = '/root/.ccr/ca-bundle.crt'
if os.path.exists(CA):
    import certifi; certifi.where = lambda: CA
import edge_tts
LANG, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); FR = os.path.join(HERE, 'frames')
PROJ = json.load(open(os.path.join(HERE, 'proj_use.json'))) if os.path.exists(os.path.join(HERE, 'proj_use.json')) else {}
W, H, FPS, DUR = 1080, 1920, 24, 9.6
NFR = int(round(DUR * FPS)); SR = 48000
T_EXP0, T_EYES, T_SPOTS, T_CAP, T_CAP1 = 0.35, 5.3, 5.8, 6.7, 7.7
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FS = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
font = lambda p, s: ImageFont.truetype(p, s)
YEL, GRN = (255, 216, 77), (90, 230, 140)
T = {
 'en': dict(voice='en-US-AvaNeural',
   vo=[(0.10, "No multicolor printer?"), (1.4, "Split it by color, and print each part on its own."),
       (5.35, "Then put it together."), (6.5, "Zero purge waste. Comment color!")],
   hook=["NO MULTICOLOR", "PRINTER?"], split=["SPLIT IT", "BY COLOR"], each="1 COLOR = 1 PRINT",
   chips=dict(cap="RED ×1", spot="WHITE ×5", eye="BLACK ×2", base="BEIGE ×1"),
   build="ASSEMBLE", waste="ZERO PURGE WASTE", save="COMMENT \"COLOR\" → 30% OFF", credit="Model: HowItPrints on Cults3D", tag="3D RENDER"),
 'es': dict(voice='es-MX-DaliaNeural',
   vo=[(0.10, "¿Sin impresora multicolor?"), (1.5, "Sepáralo por color e imprime cada pieza aparte."),
       (5.35, "Después, ármalo."), (6.5, "Cero desperdicio. ¡Comenta color!")],
   hook=["¿SIN IMPRESORA", "MULTICOLOR?"], split=["SEPÁRALO", "POR COLOR"], each="1 COLOR = 1 IMPRESIÓN",
   chips=dict(cap="ROJO ×1", spot="BLANCO ×5", eye="NEGRO ×2", base="BEIGE ×1"),
   build="ARMADO", waste="CERO DESPERDICIO DE PURGA", save="COMENTA \"COLOR\" → 30% OFF", credit="Modelo: HowItPrints en Cults3D", tag="RENDER 3D"),
}[LANG]
CHIPC = dict(cap=((220, 40, 35), (255, 255, 255)), spot=((245, 245, 240), (20, 20, 20)), eye=((20, 20, 24), (255, 255, 255)),
             base=((222, 190, 140), (30, 25, 20)))
WORK = os.path.join(HERE, LANG); os.makedirs(WORK, exist_ok=True)

async def tts(i, text):
    p = os.path.join(WORK, f'vo{i}.mp3')
    if not os.path.exists(p) or os.path.getsize(p) < 2000: await edge_tts.Communicate(text, T['voice'], rate='+15%').save(p)
    w = p[:-4] + '.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', str(SR), '-ac', '1', w], check=True); return w
async def all_tts(): return await asyncio.gather(*[tts(i, t) for i, (_, t) in enumerate(T['vo'])])
VO, prev = [], 0.0
for (t0, txt), w in zip(T['vo'], asyncio.run(all_tts())):
    a, _ = sf.read(w); nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 200): nz[-1] + 2400]
    t0 = max(t0, prev + 0.08); VO.append((t0, txt, a, len(a) / SR)); prev = t0 + len(a) / SR
print('VO', [(round(v[0], 2), round(v[0] + v[3], 2)) for v in VO])
assert prev < DUR - 0.25, f'VO too long: ends {prev:.2f}'

# ---------- audio ----------
N = int(DUR * SR); t_all = np.arange(N) / SR; rng = np.random.default_rng(5)
def place(buf, sig, t0, g=1.0):
    i0 = int(t0 * SR); sig = sig[:max(0, len(buf) - i0)]; buf[i0:i0 + len(sig)] += g * sig
def lp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x))
def pluck(f, d, dec=3.0):
    tt = np.arange(int(d * SR)) / SR
    return sum(np.sin(2 * np.pi * f * h * tt) * 0.55 ** (h - 1) for h in range(1, 6)) * np.exp(-tt * dec) * np.clip(tt / 0.004, 0, 1)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
music = np.zeros(N); beat = 60 / 112
seq = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]]
k, t = 0, 0.0
while t < DUR:
    ch = seq[int(t // (4 * beat)) % 4]
    place(music, pluck(mtof(ch[k % 4] + 12), 0.9, 4.0), t, 0.45)
    if k % 4 == 0: place(music, pluck(mtof(ch[0] - 12), 1.6, 1.8), t, 0.8)
    k += 1; t += beat / 2
music *= np.clip(t_all / 0.05, 0, 1) * np.clip((DUR - t_all) / 0.15, 0, 1)
sfx = np.zeros(N)
def pop():
    n = int(0.35 * SR); tt = np.arange(n) / SR
    body = np.sin(2 * np.pi * (180 * np.exp(-tt * 18) + 60) * tt) * np.exp(-tt * 14)
    air = lp(rng.normal(0, 1, n), 5000) * np.exp(-tt * 30) * 0.5
    return body + air
def whoosh(d, f0, f1):
    n = int(d * SR); x = rng.normal(0, 1, n); y = lp(x, f1) - lp(x, f0); return y / (np.abs(y).max() + 1e-9) * np.sin(np.linspace(0, np.pi, n)) ** 2
def click(f=3200):
    n = int(0.06 * SR); tt = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * tt) * 0.6 + lp(rng.normal(0, 1, n), 9000) * 0.6) * np.exp(-tt * 120)
def thunk():
    n = int(0.25 * SR); tt = np.arange(n) / SR; return np.sin(2 * np.pi * 110 * tt) * np.exp(-tt * 25) + click(1800) [:n].sum() * 0
place(sfx, pop(), T_EXP0, 1.0); place(sfx, whoosh(0.5, 400, 4000), T_EXP0 - 0.05, 0.5)
for i in range(2): place(sfx, click(3000 + 300 * i), T_EYES + 0.18 * i + 0.3, 0.7)
for i in range(5): place(sfx, click(2600 + 180 * i), T_SPOTS + 0.16 * i + 0.3, 0.7)
for j in range(9): place(sfx, click(1500 + 60 * (j % 2)), T_CAP + 0.1 + j * 0.1, 0.35)   # thread ratchet
place(sfx, thunk(), T_CAP1, 0.9); place(sfx, click(2200), T_CAP1, 0.6)
def clink():
    n = int(0.6 * SR); tt = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) * g for f, d, g in ((2850, 9, 0.6), (4120, 12, 0.4), (5930, 16, 0.3), (7300, 22, 0.2)))
place(sfx, whoosh(0.25, 2000, 6000), 8.25, 0.25)
place(sfx, clink(), 8.42, 0.9); place(sfx, clink(), 8.55, 0.5)
vo = np.zeros(N)
for t0, _, a, _ in VO: place(vo, a, t0)
vo /= np.abs(vo).max() + 1e-9; vo *= 0.85
act = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), 'same')
mix = vo + music / (np.abs(music).max() + 1e-9) * 0.28 * (1 - 0.65 * np.clip(act * 3, 0, 1)) + sfx / (np.abs(sfx).max() + 1e-9) * 0.55
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
pre, aud = os.path.join(WORK, 'mix_pre.wav'), os.path.join(WORK, 'mix.wav')
sf.write(pre, np.stack([mix, mix], 1).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-af', 'loudnorm=I=-14.5:TP=-1.5:LRA=11', '-ar', str(SR), aud], check=True)

# ---------- visuals ----------
def eob(x):
    x = min(max(x, 0), 1); c1, c3 = 1.70158, 2.70158; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def text_block(d, lines, cy, size, fill=(255, 255, 255), sc=1.0, stroke=10):
    lh = int(size * sc * 1.12)
    for j, ln in enumerate(lines):
        f = font(FB, max(1, int(size * sc))); w = f.getlength(ln)
        if w > W - 90: f = font(FB, int(size * sc * (W - 90) / w)); w = f.getlength(ln)
        d.text(((W - w) / 2, cy + j * lh - lh * len(lines) / 2), ln, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def pill(d, text, cx, cy, size, fg=(15, 15, 15), bg=(255, 255, 255), outline=None):
    if size < 4: return
    f = font(FB, size); w = f.getlength(text); bb = f.getbbox(text); h = bb[3] - bb[1]
    box = [cx - w / 2 - 26, cy - h / 2 - 18, cx + w / 2 + 26, cy + h / 2 + 20]
    d.rounded_rectangle(box, radius=(h + 38) // 2, fill=bg, outline=outline, width=4 if outline else 0)
    d.text((cx - w / 2, cy - h / 2 - bb[1]), text, font=f, fill=fg)
def zoom_at(t):
    def sm(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
    return 1 - 0.24 * sm((t - 0.3) / 0.6) * (1 - sm((t - 6.9) / 1.0))
def base_frame(i):
    p = os.path.join(FR, f'f_{min(i, NFR - 1):04d}.png')
    im = Image.open(p).convert('RGB')
    im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im
    z = zoom_at(i / FPS)
    if z < 0.999:
        bg = im.resize((int(W * 1.1), int(H * 1.1))).crop((int(W * 0.05), int(H * 0.05), int(W * 0.05) + W, int(H * 0.05) + H)).filter(ImageFilter.GaussianBlur(30))
        fg = im.resize((int(W * z), int(H * z)), Image.LANCZOS)
        mask = Image.new('L', fg.size, 0); ImageDraw.Draw(mask).rectangle([24, 24, fg.size[0] - 24, fg.size[1] - 24], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(18))
        bg.paste(fg, ((W - fg.size[0]) // 2, (H - fg.size[1]) // 2), mask); im = bg
    return im
def zp(pt, t):
    z = zoom_at(t); return (W / 2 + (pt[0] - W / 2) * z, H / 2 + (pt[1] - H / 2) * z)
CHIP_OFF = dict(cap=(230, -40), spot=(-60, -150), eye=(120, 110), base=(-170, 150))
CHIP_T = dict(cap=1.25, spot=1.45, eye=1.65, base=1.85)
CHIP_OUT = dict(eye=T_EYES + 0.3, spot=T_SPOTS + 0.5, cap=T_CAP + 0.3, base=6.6)
def frame(i):
    t = i / FPS; im = base_frame(i); d = ImageDraw.Draw(im)
    pr = PROJ.get(str(i), {})
    # hook (also returns in the last 0.45 s so the loop is seamless)
    if t < 1.15 or t > DUR - 0.45:
        sc = 0.9 + 0.1 * eob(t / 0.18) if t < 1 else min(1, (t - (DUR - 0.45)) / 0.2)
        text_block(d, T['hook'], 330, 118, sc=max(sc, 0.05))
    if 1.15 <= t < T_EYES:
        text_block(d, T['split'], 300, 104, fill=YEL, sc=0.88 + 0.12 * eob((t - 1.15) / 0.18))
        if t > 3.0: pill(d, T['each'], W / 2, 1720, int(54 * eob((t - 3.0) / 0.2)), bg=(255, 255, 255))
    for key, (bg, fg) in CHIPC.items():
        if key in pr and CHIP_T[key] <= t < CHIP_OUT[key]:
            x, y = zp((pr[key][0], pr[key][1] + (150 if key == 'cap' else 0)), t); ox, oy = CHIP_OFF[key]; s = eob((t - CHIP_T[key]) / 0.2)
            cx, cy = min(max(x + ox, 190), W - 190), y + oy
            d.line([(x, y), (cx, cy)], fill=(255, 255, 255), width=4)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(255, 255, 255))
            pill(d, T['chips'][key], cx, cy, int(46 * s), fg=fg, bg=bg, outline=(255, 255, 255))
    if T_EYES <= t < DUR - 0.45:
        text_block(d, [T['build']], 300, 104, fill=(255, 255, 255), sc=0.88 + 0.12 * eob((t - T_EYES) / 0.18))
        if t > 6.6: pill(d, T["waste"], W / 2, 1600, int(50 * eob((t - 6.6) / 0.2)), bg=GRN)
        if t > T_CAP1 + 0.1:
            pill(d, T['save'], W / 2, 1730, int(52 * eob((t - T_CAP1 - 0.1) / 0.2)), bg=YEL)
            f = font(FS, 34); w = f.getlength(T['credit'])
            d.text(((W - w) / 2, 1820), T['credit'], font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    f = font(FS, 30); d.text((48, 120), T['tag'], font=f, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    return im
if '--check' in sys.argv:
    for ts in sys.argv[sys.argv.index('--check') + 1].split(','):
        frame(int(float(ts) * FPS)).save(os.path.join(WORK, f'chk_{ts}.jpg'), quality=85)
    sys.exit()
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
       '-i', aud, '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
       '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(NFR): p.stdin.write(np.asarray(frame(i).convert('RGB')).tobytes())
p.stdin.close(); p.wait(); print('wrote', OUT)
