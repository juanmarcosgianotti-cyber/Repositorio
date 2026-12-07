# Infill/perimeter mask for the top face while printing, and the phone lock-screen image
import numpy as np, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
loops = [np.array(L) for L in json.load(open('loops.json'))]
allp = np.concatenate(loops)
x0, y0 = allp.min(0); x1, y1 = allp.max(0)
PX = 20.0                                   # px per mm
W, H = int((x1 - x0) * PX), int((y1 - y0) * PX)
tr = lambda L: [((x - x0) * PX, (y1 - y) * PX) for x, y in L]
m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
d.polygon(tr(loops[0]), fill=255)
for L in loops[1:]: d.polygon(tr(L), fill=0)
inside = np.array(m) > 127
er = inside.copy(); walls = []
for k in range(1, 25):                      # 4-neighbour erosion = city-block distance
    er = er & np.roll(er, 1, 0) & np.roll(er, -1, 0) & np.roll(er, 1, 1) & np.roll(er, -1, 1)
    if k in (8, 16): walls.append(inside & ~er)
band = inside & ~er                         # 1.2 mm = 3 perimeters
yy, xx = np.mgrid[0:H, 0:W] / PX
sp, lw = 6.0, 0.45                          # grid infill spacing / line width (mm) ~15 %
lines = ((xx + yy) % sp < lw) | ((xx - yy) % sp < lw)
plastic = band | (er & lines)
groove = np.zeros_like(inside)
for wv in walls:                            # thin grooves between perimeters
    e2 = wv & ~(np.roll(wv, 1, 0) & np.roll(wv, -1, 0) & np.roll(wv, 1, 1) & np.roll(wv, -1, 1))
    groove |= e2 & band
r = (plastic & ~groove).astype(np.uint8) * 255
g = band.astype(np.uint8) * 255
Image.fromarray(np.dstack([r, g, np.zeros_like(r)])).save('infill_mask.png')
json.dump({'x0': float(x0), 'y0': float(y0), 'x1': float(x1), 'y1': float(y1)}, open('bbox.json', 'w'))
print('mask', W, H, 'plastic fraction inside', round(plastic[inside].mean(), 3))

# ---- phone lock screen (portrait 1080 x 2220) ----
SW, SH = 1080, 2220
yv = np.linspace(0, 1, SH)[:, None]; xv = np.linspace(0, 1, SW)[None, :]
c1 = np.array([18, 120, 140]); c2 = np.array([96, 46, 160]); c3 = np.array([255, 140, 90])
base = c1 * (1 - yv[..., None]) + c2 * yv[..., None]
blob = np.exp(-(((xv - 0.78) / 0.35) ** 2 + ((yv - 0.72) / 0.22) ** 2))[..., None]
base = base * (1 - 0.55 * blob) + c3 * 0.55 * blob
blob2 = np.exp(-(((xv - 0.15) / 0.3) ** 2 + ((yv - 0.3) / 0.2) ** 2))[..., None]
base = base * (1 - 0.35 * blob2) + np.array([60, 220, 200]) * 0.35 * blob2
img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')
F = '/usr/share/fonts/truetype/'
import glob
inter = ['/usr/share/fonts/opentype/inter/InterDisplay-Black.otf']
fbold = inter[0] if inter else F + 'dejavu/DejaVuSans-Bold.ttf'
freg = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
d.text((90, 70), '10:24', font=ImageFont.truetype(freg, 44), fill=(255, 255, 255, 235))
d.rounded_rectangle((900, 82, 990, 118), 10, outline=(255, 255, 255, 220), width=4)
d.rectangle((908, 90, 968, 110), fill=(255, 255, 255, 220))
d.text((SW / 2, 330), 'Sunday, December 6', font=ImageFont.truetype(fbold, 54), fill=(255, 255, 255, 230), anchor='mm')
d.text((SW / 2, 520), '10:24', font=ImageFont.truetype(fbold, 270), fill=(255, 255, 255, 245), anchor='mm')
card = (60, 1240, SW - 60, 1480)
d.rounded_rectangle(card, 48, fill=(255, 255, 255, 70))
d.rounded_rectangle((100, 1290, 230, 1420), 30, fill=(52, 168, 83, 255))
d.polygon([(132, 1380), (165, 1312), (198, 1380)], fill=(255, 255, 255, 255))
d.text((262, 1300), 'PRINTER', font=ImageFont.truetype(fbold, 40), fill=(255, 255, 255, 230))
d.text((SW - 110, 1300), 'now', font=ImageFont.truetype(freg, 38), fill=(255, 255, 255, 200), anchor='ra')
d.text((262, 1352), 'Print complete', font=ImageFont.truetype(fbold, 50), fill=(255, 255, 255, 255))
d.text((262, 1414), 'dino_phone_stand.gcode', font=ImageFont.truetype(freg, 38), fill=(255, 255, 255, 215))
for cx in (190, SW - 190):
    d.ellipse((cx - 70, 1980, cx + 70, 2120), fill=(0, 0, 0, 90))
d.rounded_rectangle((SW / 2 - 140, 2170, SW / 2 + 140, 2184), 7, fill=(255, 255, 255, 230))
img = Image.alpha_composite(img, ov).convert('RGB')
# black rounded border = glass bezel
mask = Image.new('L', (SW, SH), 0); ImageDraw.Draw(mask).rounded_rectangle((26, 26, SW - 26, SH - 26), 120, fill=255)
out = Image.new('RGB', (SW, SH), (0, 0, 0)); out.paste(img, (0, 0), mask)
ImageDraw.Draw(out).rounded_rectangle((SW / 2 - 130, 52, SW / 2 + 130, 128), 38, fill=(0, 0, 0))
out.save('screen.png'); print('font', fbold)
