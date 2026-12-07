# Composite rendered frames + overlays (captions, titles, labels, CTA, real-photo PiP) and mux with the soundtrack.
# Usage: python compose.py OUT.mp4 [--check 0,50,100]  (check = save JPEG previews of those frames only)
import numpy as np, json, sys, os, subprocess, math, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 24
DUR = 17.6
NFR = int(round(DUR * FPS))
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FS = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
FM = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf'
font = lambda p, s: ImageFont.truetype(p, s)
YEL = (255, 216, 77)

meta = json.load(open(os.path.join(HERE, 'vo_af_heart.json')))
VO_START = json.load(open(os.path.join(HERE, 'audio_meta.json')))['VO_START']
pm = json.load(open(os.path.join(HERE, 'print_meta.json')))['layer']
dm = json.load(open(os.path.join(HERE, 'desk_meta.json')))
proj, THETA = dm['proj'], dm['theta_deg']

# ---------- words -> caption chunks ----------
REPL = {"Colt's": 'CULTS3D', '3D,': None, '150': '150'}
words = []
for item, t0 in zip(meta, VO_START):
    ws = item['words']
    for j, w in enumerate(ws):
        txt = REPL.get(w['w'], w['w'])
        if txt is None:
            words[-1]['e'] = t0 + w['e']; continue
        words.append({'w': txt.upper(), 's': t0 + w['s'], 'e': t0 + w['e'], 'line': item['i']})
chunks, cur = [], []
for w in words:
    if cur and (len(cur) >= 3 or cur[-1]['line'] != w['line'] or sum(len(x['w']) + 1 for x in cur) + len(w['w']) > 17
                or cur[-1]['w'][-1] in ',.?'):
        chunks.append(cur); cur = []
    cur.append(w)
chunks.append(cur)
for i, c in enumerate(chunks):
    c_end = c[-1]['e'] + 0.25
    if i + 1 < len(chunks) and chunks[i + 1][0]['line'] == c[0]['line']:
        c_end = chunks[i + 1][0]['s']
    for w in c: w['chunk_end'] = c_end

def ease_out_back(x):
    x = min(max(x, 0), 1); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def draw_caption(img, t):
    for c in chunks:
        if c[0]['line'] == 4: continue                       # CTA line uses its own boxes
        if c[0]['s'] - 0.02 <= t < c[0]['chunk_end']:
            sc = 0.82 + 0.18 * ease_out_back((t - c[0]['s']) / 0.14)
            size = int(86 * sc)
            f = font(FB, size)
            parts = [w['w'] for w in c]
            space = f.getlength(' ')
            widths = [f.getlength(p) for p in parts]
            total = sum(widths) + space * (len(parts) - 1)
            if total > W - 120:
                size = int(size * (W - 120) / total); f = font(FB, size)
                widths = [f.getlength(p) for p in parts]; space = f.getlength(' '); total = sum(widths) + space * (len(parts) - 1)
            d = ImageDraw.Draw(img)
            x = W / 2 - total / 2; y = 1395
            started = [k for k, w in enumerate(c) if w['s'] <= t]
            cur_k = started[-1] if started else -1
            for k, (w, wd) in enumerate(zip(c, widths)):
                col = YEL if k == cur_k else (255, 255, 255)
                d.text((x, y), w['w'], font=f, fill=col, stroke_width=max(6, size // 11), stroke_fill=(0, 0, 0), anchor='lm')
                x += wd + space
            return

def pill(img, text, cx, cy, size, fg=(15, 15, 15), bg=(255, 255, 255, 242), pad=(34, 20), fnt=FB, scale=1.0, radius=None):
    if scale <= 0.01: return
    f = font(fnt, max(8, int(size * scale)))
    tw = f.getlength(text); th = f.size
    px, py = pad[0] * scale, pad[1] * scale
    box = (cx - tw / 2 - px, cy - th / 2 - py, cx + tw / 2 + px, cy + th / 2 + py)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle(box, radius or int((th + 2 * py) * 0.32), fill=bg)
    d.text((cx, cy + th * 0.02), text, font=f, fill=fg, anchor='mm')
    img.alpha_composite(lay)
    return box

def pop(t, t0, dur=0.18): return ease_out_back((t - t0) / dur) if t >= t0 else 0.0

def hblur(arr, k):
    if k < 2: return arr
    ker = np.ones(k) / k
    out = np.empty_like(arr, dtype=np.float32)
    for c in range(3):
        out[..., c] = np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 1, arr[..., c].astype(np.float32))
    return out.clip(0, 255).astype(np.uint8)

real = Image.open(os.path.join(HERE, '..', 'photos_in', 'dino_0.jpg')).convert('RGB')
def polaroid():
    ph = real.resize((290, int(290 * real.height / real.width)), Image.LANCZOS)
    card = Image.new('RGBA', (ph.width + 32, ph.height + 96), (250, 250, 248, 255))
    card.paste(ph, (16, 16))
    d = ImageDraw.Draw(card)
    d.text((card.width / 2, ph.height + 56), 'REAL PRINT', font=font(FB, 36), fill=(20, 20, 20), anchor='mm')
    sh = Image.new('RGBA', (card.width + 60, card.height + 60), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 36, card.width + 30, card.height + 36), 10, fill=(0, 0, 0, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    sh.alpha_composite(card, (30, 30))
    return sh.rotate(-5, resample=Image.BICUBIC, expand=True)
PIP = polaroid()
rng = np.random.default_rng(11)
GRAIN = [rng.normal(0, 3.2, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]

def load_frame(i):
    p = os.path.join(os.environ.get('FRAMES_DIR', os.path.join(HERE, 'frames')), f'f_{i:04d}.png')
    im = Image.open(p).convert('RGB')
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=55, threshold=2))
    return im

def frame(i):
    t = i / FPS
    base = load_frame(i)
    arr = np.asarray(base).astype(np.float32)
    g = np.kron(GRAIN[i % 6], np.ones((2, 2), np.float32))
    arr = np.clip(arr + g[..., None], 0, 255).astype(np.uint8)
    # whip transition around the printer -> desk cut
    cut = 9.2
    if abs(t - cut) < 0.13:
        k = int(90 * (1 - abs(t - cut) / 0.13)) + 1
        arr = hblur(arr, k)
    img = Image.fromarray(arr).convert('RGBA')
    d = ImageDraw.Draw(img)
    # honesty tag
    pill(img, '3D RENDER', 118, 232, 26, fg=(255, 255, 255), bg=(0, 0, 0, 120), pad=(16, 9), fnt=FS)
    # title / open loops
    if t < 4.3:
        pill(img, 'WHAT IS IT PRINTING?', W / 2, 345, 66, scale=1.0 if t < 0.05 else 1.0)
    elif t < 9.2:
        s = pop(t, 4.3)
        pill(img, 'A DINO... BUT WHY', W / 2, 330, 62, scale=s)
        pill(img, 'THAT CURLY TAIL?', W / 2, 432, 62, scale=s, bg=(255, 216, 77, 245))
    # layer counter during the timelapse
    if 2.3 <= t < 5.75:
        lay = pm.get(str(i), pm.get(i, 0))
        a = min(1.0, (t - 2.3) / 0.2, (5.75 - t) / 0.2)
        if t < 4.3:
            pill(img, f'LAYER {int(lay):03d}/150', W / 2, 470, 44, fg=(255, 255, 255), bg=(0, 0, 0, int(170 * a)), pad=(24, 14), fnt=FM)
            pill(img, '0.2 mm EACH', W / 2, 548, 30, fg=(255, 255, 255), bg=(0, 0, 0, int(140 * a)), pad=(18, 10), fnt=FS)
        else:
            pill(img, f'LAYER {int(lay):03d}/150', W / 2, 545, 44, fg=(255, 255, 255), bg=(0, 0, 0, int(170 * a)), pad=(24, 14), fnt=FM)
    if 6.0 <= t < 7.0:
        pill(img, 'NO SUPPORTS NEEDED', W / 2, 560, 46, scale=pop(t, 6.0), bg=(52, 168, 83, 245), fg=(255, 255, 255))
    # desk labels (explain how it works)
    key = str(i)
    if key in proj:
        P = proj[key]
        if 10.25 <= t < 11.9:
            s = pop(t, 10.25)
            tx, ty = P['tail']
            bx, by = 765, ty - 140
            d.line([(bx - 120, by + 30), (tx + 6, ty - 12)], fill=(255, 255, 255), width=6)
            d.ellipse((tx - 13, ty - 13, tx + 13, ty + 13), fill=YEL, outline=(0, 0, 0), width=3)
            pill(img, 'TAIL = CRADLE', bx, by, 46, scale=s, bg=(255, 216, 77, 248))
        if 11.95 <= t < 13.8:
            s = pop(t, 11.95)
            ax, ay = P['back']
            bx, by = 245, ay - 235
            d.line([(bx + 80, by + 32), (ax, ay)], fill=(255, 255, 255), width=6)
            d.ellipse((ax - 13, ay - 13, ax + 13, ay + 13), fill=YEL, outline=(0, 0, 0), width=3)
            pill(img, 'BACK = REST', bx, by, 46, scale=s, bg=(255, 216, 77, 248))
            if t >= 12.4:                                    # tilt angle at the bottom pivot
                bxp, byp = P['B']; vx, vy = P['vert']; ux, uy = P['axis']
                a = min(1.0, (t - 12.4) / 0.3)
                L1 = math.hypot(vx - bxp, vy - byp) * 0.9
                for k_ in range(0, 14, 2):
                    f0, f1 = k_ / 14, (k_ + 1) / 14
                    d.line([(bxp + (vx - bxp) * 0.9 * f0, byp + (vy - byp) * 0.9 * f0),
                            (bxp + (vx - bxp) * 0.9 * f1, byp + (vy - byp) * 0.9 * f1)], fill=(255, 255, 255), width=5)
                ang_v = math.degrees(math.atan2(vy - byp, vx - bxp)); ang_u = math.degrees(math.atan2(uy - byp, ux - bxp))
                r = L1 * 0.45
                d.arc((bxp - r, byp - r, bxp + r, byp + r), start=min(ang_u, ang_v), end=max(ang_u, ang_v), fill=YEL, width=8)
                pill(img, f'{THETA:.0f}° TILT', bxp + 150, byp - r - 10, 40, scale=a, pad=(16, 10))
    # CTA
    if t >= 14.0:
        pill(img, 'STL FILE ON CULTS3D', W / 2, 1330, 64, scale=pop(t, 14.0))
    if t >= 15.85:
        pill(img, 'LINK IN BIO', W / 2, 1455, 64, scale=pop(t, 15.85), bg=(255, 216, 77, 248))
    # real-photo PiP
    if t >= 15.3:
        k = min(1.0, (t - 15.3) / 0.35); k = 1 - (1 - k) ** 3
        x = int(-PIP.width + (40 + PIP.width) * k)
        img.alpha_composite(PIP, (x, 262))
    draw_caption(img, t)
    return img.convert('RGB')

if __name__ == '__main__':
    out = sys.argv[1]
    if '--check' in sys.argv:
        idx = [int(x) for x in sys.argv[sys.argv.index('--check') + 1].split(',')]
        for i in idx:
            frame(i).save(os.path.join(HERE, f'chk_{i:04d}.jpg'), quality=88)
        sys.exit()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', os.path.join(HERE, 'soundtrack.wav'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
           '-profile:v', 'high', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '192k', '-shortest', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFR):
        p.stdin.write(frame(i).tobytes())
        if i % 48 == 0: print('frame', i, flush=True)
    p.stdin.close(); p.wait()
    print('exit', p.returncode)
