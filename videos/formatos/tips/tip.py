# Value-first "print tip" short: why threads should be printed upright. Usage: python tip.py en|es OUT.mp4 [--check t1,t2]
import numpy as np, soundfile as sf, json, sys, os, subprocess, asyncio, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
CA = '/root/.ccr/ca-bundle.crt'
if os.path.exists(CA):
    import certifi; certifi.where = lambda: CA
import edge_tts
LANG, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
FR = '/tmp/claude-0/s/038967855621/scratchpad/gen/mushroom/frames'
W, H, FPS, DUR = 1080, 1920, 24, 13.0
NFR = int(DUR * FPS); SR = 48000
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FS = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
font = lambda p, s: ImageFont.truetype(p, s)
YEL, RED, GRN = (255, 216, 77), (255, 92, 92), (90, 230, 140)
T = {
 'en': dict(voice='en-US-AvaNeural',
   vo=[(0.10, "Printed threads that won't screw on?"), (2.45, "Print them standing up."),
       (4.85, "On their side, the layers turn the circle into steps."), (7.75, "Upright, every layer is a perfect circle."),
       (10.35, "Save this for your next print.")],
   hook=["PRINTED THREADS", "WON'T SCREW ON?"], up="STANDING UP", side="ON ITS SIDE", layer="1 LAYER",
   save=["SAVE THIS FOR", "YOUR NEXT PRINT"], credit="Model: HowItPrints on Cults3D", tag="3D RENDER", gap="GAPS = JAMS", note="layer height exaggerated"),
 'es': dict(voice='es-MX-DaliaNeural',
   vo=[(0.10, "¿Tus roscas impresas no cierran?"), (2.45, "Imprímelas paradas."),
       (4.85, "Acostadas, las capas convierten el círculo en escalones."), (7.75, "Paradas, cada capa es un círculo perfecto."),
       (10.35, "Guárdalo para tu próxima impresión.")],
   hook=["¿TUS ROSCAS IMPRESAS", "NO CIERRAN?"], up="PARADA", side="ACOSTADA", layer="1 CAPA",
   save=["GUÁRDALO PARA TU", "PRÓXIMA IMPRESIÓN"], credit="Modelo: HowItPrints en Cults3D", tag="RENDER 3D", gap="HUECOS = SE TRABA", note="altura de capa exagerada"),
}[LANG]
WORK = os.path.join(HERE, LANG); os.makedirs(WORK, exist_ok=True)

# ---------- voice ----------
async def tts(i, text):
    p = os.path.join(WORK, f'vo{i}.mp3')
    if not os.path.exists(p) or os.path.getsize(p) < 2000: await edge_tts.Communicate(text, T['voice'], rate='+8%').save(p)
    w = p[:-4] + '.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', str(SR), '-ac', '1', w], check=True)
    return w
async def all_tts(): return await asyncio.gather(*[tts(i, t) for i, (_, t) in enumerate(T['vo'])])
wavs = asyncio.run(all_tts())
VO = []; prev_end = 0.0
for (t0, txt), w in zip(T['vo'], wavs):
    a, _ = sf.read(w); nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 200): nz[-1] + 2400]
    t0 = max(t0, prev_end + 0.12); VO.append((t0, txt, a, len(a) / SR)); prev_end = t0 + len(a) / SR
C1, C2 = VO[1][0] - 0.05, VO[2][0] - 0.05          # hook -> print, print -> diagram
D_R = VO[3][0]                                      # right panel starts with line 4
C3 = VO[4][0] - 0.15                                # diagram -> save
DUR = round(prev_end + 0.9, 2); NFR = int(DUR * FPS)
print('timing', [round(v[0], 2) for v in VO], 'DUR', DUR)
# ---------- audio ----------
N = int(DUR * SR); t_all = np.arange(N) / SR; rng = np.random.default_rng(3)
def place(buf, sig, t0, g=1.0):
    i0 = int(t0 * SR); sig = sig[:max(0, len(buf) - i0)]; buf[i0:i0 + len(sig)] += g * sig
def pluck(f, d, dec=3.5):
    tt = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * h * tt) * 0.6 ** (h - 1) for h in range(1, 6))
    return s * np.exp(-tt * dec) * np.clip(tt / 0.004, 0, 1)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
music = np.zeros(N); beat = 60 / 96
chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 66]]
k = 0; t = 0.0
while t < DUR:
    ch = chords[int(t // (4 * beat)) % 4]
    place(music, pluck(mtof(ch[k % 4] + 12), 1.2), t, 0.5); k += 1
    if k % 2 == 0: place(music, pluck(mtof(ch[0] - 12), 2.0, 1.5), t, 0.7)
    t += beat / 2
music *= np.clip(t_all / 0.3, 0, 1) * np.clip((DUR - t_all) / 0.8, 0, 1)
sfx = np.zeros(N)
def whoosh(d, f0, f1):
    n = int(d * SR); x = rng.normal(0, 1, n); X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    fc = np.geomspace(f0, f1, len(fr)); X *= np.exp(-((fr - (f0 + f1) / 2) / ((f0 + f1) / 2)) ** 2); y = np.fft.irfft(X, n)
    return y / (np.abs(y).max() + 1e-9) * np.sin(np.linspace(0, np.pi, n)) ** 2
def tick(f=2200): tt = np.arange(int(0.05 * SR)) / SR; return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 90)
for c in (C1, C2, C3): place(sfx, whoosh(0.4, 600, 3000), c - 0.25, 0.5)
for j in range(14): place(sfx, tick(1500 + 40 * j), C2 + 0.2 + j * 0.17, 0.25)   # layers stacking
place(sfx, tick(2600), C2 + 2.6, 0.35); place(sfx, tick(2600), D_R + 1.7, 0.35); place(sfx, tick(3000), C3 + 0.3, 0.4)
vo = np.zeros(N)
for t0, _, a, _ in VO: place(vo, a, t0)
vo /= np.abs(vo).max() + 1e-9; vo *= 0.85
act = np.convolve((np.abs(vo) > 0.02).astype(float), np.ones(int(0.15 * SR)) / int(0.15 * SR), 'same')
mix = vo + music / (np.abs(music).max() + 1e-9) * 0.30 * (1 - 0.7 * np.clip(act * 3, 0, 1)) + sfx / (np.abs(sfx).max() + 1e-9) * 0.35
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
pre = os.path.join(WORK, 'mix_pre.wav'); aud = os.path.join(WORK, 'mix.wav')
sf.write(pre, np.stack([mix, mix], 1).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', pre, '-af', 'loudnorm=I=-14.5:TP=-1.5:LRA=11', '-ar', str(SR), aud], check=True)

# ---------- visuals ----------
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eob(x):
    x = min(max(x, 0), 1); c1, c3 = 1.70158, 2.70158; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def text_block(d, lines, cy, size, fill=(255, 255, 255), sc=1.0, stroke=10):
    f = font(FB, int(size * sc)); lh = int(size * sc * 1.12)
    for j, ln in enumerate(lines):
        w = f.getlength(ln)
        if w > W - 90: f2 = font(FB, int(size * sc * (W - 90) / w)); w = f2.getlength(ln)
        else: f2 = f
        d.text(((W - w) / 2, cy + j * lh - lh * len(lines) / 2), ln, font=f2, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
def pill(d, text, cx, cy, size, fg=(15, 15, 15), bg=(255, 255, 255)):
    f = font(FB, size); w = f.getlength(text); bb = f.getbbox(text); h = bb[3] - bb[1]
    d.rounded_rectangle([cx - w / 2 - 30, cy - h / 2 - 20, cx + w / 2 + 30, cy + h / 2 + 22], radius=(h + 40) // 2, fill=bg)
    d.text((cx - w / 2, cy - h / 2 - bb[1]), text, font=f, fill=fg)
def render_frame(idx, zoom=1.0, cy_off=0, bright=1.0):
    im = Image.open(os.path.join(FR, f'f_{idx:04d}.png')).convert('RGB')
    if bright != 1.0: im = ImageEnhance.Brightness(im).enhance(bright)
    if zoom != 1.0:
        S = (int(W * zoom), int(H * zoom)); im = im.resize(S, Image.LANCZOS)
        x0 = (S[0] - W) // 2; y0 = (S[1] - H) // 2 + cy_off; im = im.crop((x0, y0, x0 + W, y0 + H))
    return im
def caption(d, t):
    for k, (t0, txt, a, dur) in enumerate(VO):
        if k == 0 or k == 4: continue
        if t0 - 0.02 <= t < t0 + dur + 0.15:
            f = font(FB, 64); words = txt.upper().split(); lines, cur = [], ''
            for w in words:
                if f.getlength((cur + ' ' + w).strip()) > W - 160: lines.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            lines.append(cur)
            sc = 0.85 + 0.15 * eob((t - t0) / 0.15)
            text_block(d, lines, 1560, 64, fill=(255, 255, 255), sc=sc, stroke=8)

def diagram(t):
    # two panels: circle sliced by horizontal layers (on its side) vs a single smooth layer traced (upright)
    im = Image.new('RGB', (W, H), (18, 20, 28)); d = ImageDraw.Draw(im)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=(24, 27, 37))
    R = 215; cxL, cxR, cyc = W * 0.26, W * 0.74, 900
    nL = 9; h = 2 * R / nL
    # left
    pL = ease((t - C2 - 0.05) / 2.4)
    show = int(round(pL * nL))
    d.text((cxL - font(FB, 60).getlength(T['side']) / 2, 560), T['side'], font=font(FB, 60), fill=(255, 255, 255))
    if show == nL: d.ellipse([cxL - R, cyc - R, cxL + R, cyc + R], fill=(200, 60, 60))
    d.ellipse([cxL - R, cyc - R, cxL + R, cyc + R], outline=(110, 115, 135), width=3)
    for j in range(show):
        y1 = cyc + R - j * h; y0 = y1 - h; ym = (y0 + y1) / 2
        yf = y0 if abs(y0 - cyc) > abs(y1 - cyc) else y1; half = math.sqrt(max(0, R * R - (yf - cyc) ** 2)) if (y0 - cyc) * (y1 - cyc) > 0 else R
        if half > 3: d.rectangle([cxL - half, y0 + 1, cxL + half, y1 - 1], fill=(235, 196, 120) if j % 2 else (210, 170, 100))
    if t > C2 + 2.5:
        a = ease((t - C2 - 2.5) / 0.4)
        r = 44 * eob((t - C2 - 2.5) / 0.3); col = RED
        d.ellipse([cxL - r, 1170 - r, cxL + r, 1170 + r], fill=col)
        d.line([(cxL - 18 * a, 1152), (cxL + 18 * a, 1188)], fill=(255, 255, 255), width=10)
        d.line([(cxL + 18 * a, 1152), (cxL - 18 * a, 1188)], fill=(255, 255, 255), width=10)
        g = T['gap']; d.text((cxL - font(FS, 40).getlength(g) / 2, 1240), g, font=font(FS, 40), fill=(255, 140, 140))
    # right: top view of one layer, nozzle traces a smooth circle
    d.text((cxR - font(FB, 60).getlength(T['up']) / 2, 560), T['up'], font=font(FB, 60), fill=(255, 255, 255))
    d.ellipse([cxR - R, cyc - R, cxR + R, cyc + R], outline=(110, 115, 135), width=3)
    pR = ease((t - D_R) / 1.6)
    if pR > 0:
        ang = 360 * pR
        d.arc([cxR - R, cyc - R, cxR + R, cyc + R], -90, -90 + ang, fill=(235, 196, 120), width=34)
        a = math.radians(-90 + ang); nx, ny = cxR + R * math.cos(a), cyc + R * math.sin(a)
        d.polygon([(nx - 22, ny - 60), (nx + 22, ny - 60), (nx, ny - 8)], fill=(200, 205, 215))
        lw = font(FS, 40).getlength(T['layer']); d.text((cxR - lw / 2, cyc - 22), T['layer'], font=font(FS, 40), fill=(200, 205, 215))
    if t > D_R + 1.65:
        a = ease((t - D_R - 1.65) / 0.4); r = 44 * eob((t - D_R - 1.65) / 0.3)
        d.ellipse([cxR - r, 1170 - r, cxR + r, 1170 + r], fill=GRN)
        d.line([(cxR - 20 * a, 1170), (cxR - 4 * a, 1188)], fill=(255, 255, 255), width=10)
        d.line([(cxR - 4 * a, 1188), (cxR + 22 * a, 1150)], fill=(255, 255, 255), width=10)
    nt = T['note']; d.text(((W - font(FS, 30).getlength(nt)) / 2, 1320), nt, font=font(FS, 30), fill=(120, 125, 145))
    return im

def frame(i):
    t = i / FPS
    if t < C1:      # hook: open base, threads visible
        im = render_frame(216 + min(23, int(t * 10)), zoom=1.18 + 0.06 * t / C1, cy_off=120, bright=1.08); tag = True
    elif t < C2:    # printing upright
        im = render_frame(100 + int((t - C1) / (C2 - C1) * 44), zoom=1.12, cy_off=40, bright=1.15); tag = True
    elif t < C3:
        im = diagram(t); tag = False
    else:            # closed stash
        im = render_frame(min(287, 258 + int((t - C3) / (DUR - C3) * 29)), zoom=1.0 + 0.04 * (t - C3) / (DUR - C3)); tag = True
    d = ImageDraw.Draw(im)
    if t < C1:
        text_block(d, T['hook'], 420, 104, sc=0.9 + 0.1 * eob(t / 0.2))
    if C1 + 0.2 < t < C2:
        sc = eob((t - C1 - 0.2) / 0.2); pill(d, T['up'] + '  ✓'.replace('✓', ''), W / 2, 330, int(64 * max(sc, 0.01)), bg=GRN)
    if t >= C3:
        text_block(d, T['save'], 420, 96, fill=YEL, sc=0.9 + 0.1 * eob((t - C3 - 0.15) / 0.2))
        f = font(FS, 40); w = f.getlength(T['credit'])
        d.text(((W - w) / 2, 1700), T['credit'], font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    caption(d, t)
    if tag:
        f = font(FS, 30); d.text((48, 120), T['tag'], font=f, fill=(255, 255, 255, 200), stroke_width=3, stroke_fill=(0, 0, 0))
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
