# Composite a recipe language: rendered frames (+ optional real photos/clips) + overlays (hook, tags, layer counter,
# labels with leaders, facts, comment question, CTA, karaoke captions) -> H.264 CRF 17 + AAC 192k with soundtrack_<lang>.wav
# Usage: VENV/bin/python gcompose.py RECIPE.json LANG OUT.mp4 [--check 10,60,120]
import numpy as np, json, sys, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageSequence

R = json.load(open(sys.argv[1])); LANG = sys.argv[2]; OUTP = sys.argv[3]
RD = os.path.dirname(os.path.abspath(sys.argv[1]))
WORK = os.environ.get('WORK_DIR') or os.path.join(RD, 'work')
L = R['lang'][LANG]
W, H, FPS = 1080, 1920, R.get('fps', 24)
DUR = R['dur']; NFR = int(round(DUR * FPS))
FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FS = '/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf'
FM = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf'
FE = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
font = lambda p, s: ImageFont.truetype(p, s)
YEL = (255, 216, 77)
TAGS = {'es': {'3D RENDER': 'RENDER 3D', 'REAL PHOTO': 'IMAGEN REAL', 'REAL FOOTAGE': 'IMAGEN REAL'}}
LAYER_WORD = {'en': 'LAYER', 'es': 'CAPA'}.get(LANG, 'LAYER')
SEGS = R['segments']
CUT_F = [int(round(s['t'][0] * FPS)) for s in SEGS[1:]]
CTA_T = L['cta_t']
END_T = SEGS[-1]['t'][0]

def jload(p, d=None):
    p = os.path.join(WORK, p); return json.load(open(p)) if os.path.exists(p) else d
meta = jload(f'vo_{LANG}.json')
PM = jload('meta_print.json', {})
PROJ = {}
for s in ('use', 'hero', 'print'): PROJ.update(jload(f'proj_{s}.json', {}) or {})

# ---------- words -> caption chunks (line 0 is the on-screen hook: no caption) ----------
REPL = L.get('replace', {})
words = []
for it in meta:
    for w in it['words']:
        txt = REPL.get(w['w'].strip('.,?!¿¡'), None)
        txt = txt + w['w'][len(w['w'].rstrip('.,?!')):] if txt else w['w']
        words.append({'w': txt.upper(), 's': it['t'] + w['s'], 'e': it['t'] + w['e'], 'line': it['i']})
chunks, cur = [], []
for w in words:
    if cur and (len(cur) >= 3 or cur[-1]['line'] != w['line'] or sum(len(x['w']) + 1 for x in cur) + len(w['w']) > 17
                or cur[-1]['w'][-1] in ',.?'):
        chunks.append(cur); cur = []
    cur.append(w)
chunks.append(cur)
for i, c in enumerate(chunks):
    c_end = c[-1]['e'] + 0.25
    if i + 1 < len(chunks) and chunks[i + 1][0]['line'] == c[0]['line']: c_end = chunks[i + 1][0]['s']
    for w in c: w['chunk_end'] = c_end

def ease_out_back(x):
    x = min(max(x, 0), 1); c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop(t, t0, dur=0.18): return ease_out_back((t - t0) / dur) if t >= t0 else 0.0

def draw_caption(img, t):
    for c in chunks:
        if c[0]['line'] == 0 or c[0]['s'] >= CTA_T - 0.05: continue
        if c[0]['s'] - 0.02 <= t < min(c[0]['chunk_end'], CTA_T):
            sc = 0.82 + 0.18 * ease_out_back((t - c[0]['s']) / 0.14)
            size = int(86 * sc); f = font(FB, size)
            parts = [w['w'] for w in c]; space = f.getlength(' ')
            widths = [f.getlength(p) for p in parts]; total = sum(widths) + space * (len(parts) - 1)
            if total > W - 120:
                size = int(size * (W - 120) / total); f = font(FB, size)
                widths = [f.getlength(p) for p in parts]; space = f.getlength(' '); total = sum(widths) + space * (len(parts) - 1)
            d = ImageDraw.Draw(img); x = W / 2 - total / 2; y = 1395
            started = [k for k, w in enumerate(c) if w['s'] <= t]; cur_k = started[-1] if started else -1
            for k, (w, wd) in enumerate(zip(c, widths)):
                d.text((x, y), w['w'], font=f, fill=YEL if k == cur_k else (255, 255, 255), stroke_width=max(6, size // 11),
                       stroke_fill=(0, 0, 0), anchor='lm')
                x += wd + space
            return

def pill(img, text, cx, cy, size, fg=(15, 15, 15), bg=(255, 255, 255, 242), pad=(34, 20), fnt=FB, scale=1.0, left=None, maxw=W - 90):
    if scale <= 0.01: return None
    f = font(fnt, max(8, int(size * scale))); tw = f.getlength(text)
    if tw + 2 * pad[0] * scale > maxw:
        f = font(fnt, max(8, int(size * scale * maxw / (tw + 2 * pad[0] * scale)))); tw = f.getlength(text)
    th = f.size; px, py = pad[0] * scale, pad[1] * scale
    if left is not None: cx = left + tw / 2 + px
    cx = min(max(cx, tw / 2 + px + 30), W - tw / 2 - px - 30)
    box = (cx - tw / 2 - px, cy - th / 2 - py, cx + tw / 2 + px, cy + th / 2 + py)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle(box, int((th + 2 * py) * 0.32), fill=bg)
    d.text((cx, cy + th * 0.02), text, font=f, fill=fg, anchor='mm')
    img.alpha_composite(lay)
    return box

_emoji = {}
def emoji(img, ch, x, y, h):
    if ch not in _emoji:
        f = ImageFont.truetype(FE, 109)
        e = Image.new('RGBA', (140, 140), (0, 0, 0, 0)); ImageDraw.Draw(e).text((6, 6), ch, font=f, embedded_color=True)
        _emoji[ch] = e.crop(e.getbbox())
    e = _emoji[ch]; e = e.resize((int(e.width * h / e.height), h), Image.LANCZOS)
    img.alpha_composite(e, (int(x), int(y - h / 2)))

def leader(img, p0, p1, col=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    d.line([p0, p1], fill=(0, 0, 0), width=10); d.line([p0, p1], fill=col, width=6)
    x, y = p1; d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=YEL, outline=(0, 0, 0), width=4)

def hblur(arr, k):
    if k < 2: return arr
    ker = np.ones(k) / k; out = np.empty_like(arr, dtype=np.float32)
    for c in range(3):
        out[..., c] = np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 1, arr[..., c].astype(np.float32))
    return out.clip(0, 255).astype(np.uint8)

rng = np.random.default_rng(11)
GRAIN = [rng.normal(0, 3.0, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
yy, xx = np.mgrid[0:H, 0:W]
VIG = (1 - 0.22 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.4).clip(0.6, 1).astype(np.float32)[..., None]

_media = {}
def fit_cover(im, z=1.0, pan=(0.5, 0.5)):
    """Fill 1080x1920: blurred, darkened cover background + the image fitted to the width (keeps everything visible)."""
    im = im.convert('RGB')
    bg = im.resize((max(1, int(im.width * H / im.height)), H), Image.LANCZOS) if im.width / im.height < W / H else im.resize((W, max(1, int(im.height * W / im.width))), Image.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).resize((W, H))
    bg = Image.eval(bg.filter(ImageFilter.GaussianBlur(40)), lambda v: int(v * 0.55))
    fw = int(W * z); fh = int(im.height * fw / im.width)
    fg = im.resize((fw, fh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    bg.paste(fg, (int((W - fw) * pan[0]), int((H - fh) * pan[1])))
    return bg

def seg_of(t):
    for s in SEGS:
        if s['t'][0] <= t < s['t'][1]: return s
    return SEGS[-1]

def load_base(i):
    t = i / FPS; s = seg_of(t)
    if s['src'] == 'render':
        im = Image.open(os.path.join(WORK, 'frames', f'f_{i:04d}.png')).convert('RGB')
        return im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2.2, percent=55, threshold=2))
    k = seg(t, *s['t']) if False else (t - s['t'][0]) / (s['t'][1] - s['t'][0])
    path = os.path.join(RD, s['file'])
    if path not in _media:
        im = Image.open(path)
        _media[path] = [f.convert('RGB') for f in ImageSequence.Iterator(im)] if getattr(im, 'n_frames', 1) > 1 else [im.convert('RGB')]
    fr = _media[path]
    src = fr[min(len(fr) - 1, int((t - s['t'][0]) * s.get('clip_fps', 30)) + s.get('clip_start', 0))] if len(fr) > 1 else fr[0]
    z0, z1 = s.get('kb', [1.0, 1.08])
    return fit_cover(src, z0 + (z1 - z0) * k)

def frame(i):
    t = i / FPS
    arr = np.asarray(load_base(i)).astype(np.float32)
    g = np.kron(GRAIN[i % 6], np.ones((2, 2), np.float32))
    arr = np.clip(arr * VIG + g[..., None], 0, 255).astype(np.uint8)
    for cut in CUT_F:
        dt = (i - cut + 0.5) / FPS
        if abs(dt) < 0.14: arr = hblur(arr, int(110 * (1 - abs(dt) / 0.14)) + 1)
    if t > DUR - 0.12: arr = hblur(arr, int(110 * (t - (DUR - 0.12)) / 0.12) + 1)      # loop seam reads as one more cut
    img = Image.fromarray(arr).convert('RGBA')
    s = seg_of(t)
    tag = TAGS.get(LANG, {}).get(s.get('tag', ''), s.get('tag', ''))
    if tag: pill(img, tag, 0, 232, 26, fg=(255, 255, 255), bg=(0, 0, 0, 125), pad=(16, 9), fnt=FS, left=44)
    P = PROJ.get(str(i))
    # hook
    if t < R.get('hook_until', SEGS[0]['t'][1]) - 0.08:
        pill(img, L['hook'][0], W / 2, 340, 66)
        pill(img, L['hook'][1], W / 2, 444, 66, bg=(255, 216, 77, 248))
    # print: label + layer counter
    if 'print' in R['shots'] and PM:
        a, b = R['shots']['print']
        if a <= t < b:
            if L.get('print_label') and t >= a + 0.3: pill(img, L['print_label'], W / 2, 340, 62, scale=pop(t, a + 0.3))
            n = PM['layer'].get(str(i))
            if n is not None:
                txt = f"{LAYER_WORD} {n:>3}/{PM['layers_total']}"
                pill(img, txt, W / 2, 1180, 44, fg=(255, 255, 255), bg=(0, 0, 0, 150), fnt=FM, pad=(26, 16))
    # labels with leader lines
    for lab in L.get('labels', []):
        a, b = lab['t']
        if a <= t < b and P and lab.get('anchor') in P:
            ax, ay = P[lab['anchor']]
            bx, by = (lab.get('box') or [W / 2, max(560, min(ay - 300, 1150))])
            leader(img, (bx, by + 30), (ax, ay))
            pill(img, lab['text'], bx, by, 50, scale=pop(t, a), bg=(255, 216, 77, 248))
    fl = L.get('facts_label')
    if fl and fl['t'][0] <= t < fl['t'][1]: pill(img, fl['text'], W / 2, 340, 54, scale=pop(t, fl['t'][0]))
    # end: comment question + CTA
    if t >= END_T + 0.15:
        sq = pop(t, END_T + 0.15)
        pill(img, L['question'][0], W / 2, 340, 62, scale=sq)
        bq = pill(img, L['question'][1], W / 2 - 40, 444, 62, scale=sq, bg=(255, 216, 77, 248))
        if bq and sq > 0.6: emoji(img, '👇', bq[2] + 14, 444, int(70 * sq))
    if t >= CTA_T: pill(img, L['cta'][0], W / 2, 1330, 60, scale=pop(t, CTA_T))
    if t >= CTA_T + 0.22: pill(img, L['cta'][1], W / 2, 1452, 60, scale=pop(t, CTA_T + 0.22), bg=(255, 216, 77, 248))
    draw_caption(img, t)
    return img.convert('RGB')

if __name__ == '__main__':
    if '--check' in sys.argv:
        os.makedirs(os.path.join(WORK, 'chk'), exist_ok=True)
        for i in [int(x) for x in sys.argv[sys.argv.index('--check') + 1].split(',')]:
            frame(i).save(os.path.join(WORK, 'chk', f'{LANG}_{i:04d}.jpg'), quality=88)
        sys.exit()
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', os.path.join(WORK, f'soundtrack_{LANG}.wav'), '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
           '-profile:v', 'high', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUTP]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFR):
        p.stdin.write(frame(i).tobytes())
        if i % 48 == 0: print('frame', i, flush=True)
    p.stdin.close(); p.wait(); print('exit', p.returncode)
