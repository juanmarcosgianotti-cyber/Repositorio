# Rest pose of a phone in the dino stand: minimise the phone's centre-of-mass height
# over (tilt, bottom position), with no overlap between phone and profile.
import numpy as np, json
from PIL import Image, ImageDraw
loops = [np.array(L) for L in json.load(open('loops.json'))]
outer = loops[0]                      # (x, y) mm, y = up when standing
T, L = 7.8, 147.0                     # phone thickness, length (mm)
RES = 0.05                            # mm per pixel
X0, Z0, W, H = 25.0, 0.0, 50.0, 60.0  # raster window (mm)
img = Image.new('L', (int(W / RES), int(H / RES)), 0)
pts = [((x - X0) / RES, (H - (y - Z0)) / RES) for x, y in outer]
ImageDraw.Draw(img).polygon(pts, fill=1)
occ = np.array(img, dtype=bool)
def inside(px, pz):
    i = ((H - (pz - Z0)) / RES).astype(int); j = ((px - X0) / RES).astype(int)
    ok = (i >= 0) & (i < occ.shape[0]) & (j >= 0) & (j < occ.shape[1])
    r = np.zeros(px.shape, bool); r[ok] = occ[i[ok], j[ok]]
    return r
# phone outline samples in the phone frame (s along screen normal, t along length)
s_e = np.r_[np.linspace(0, T, 40), np.full(400, T), np.linspace(T, 0, 40), np.zeros(400)]
t_e = np.r_[np.zeros(40), np.linspace(0, L, 400), np.full(40, L), np.linspace(L, 0, 400)]
best = None
def search(thetas, bxs, bzs):
    global best
    for th in thetas:
        r = np.radians(th)
        n = np.array([np.cos(r), np.sin(r)]); u = np.array([-np.sin(r), np.cos(r)])
        dx = s_e * n[0] + t_e * u[0]; dz = s_e * n[1] + t_e * u[1]
        BX, BZ = np.meshgrid(bxs, bzs, indexing='ij')
        px = BX[..., None] + dx; pz = BZ[..., None] + dz
        bad = inside(px, pz).any(-1) | (pz.min(-1) < 0)
        # polygon vertices inside the phone rectangle
        vx = outer[:, 0][None, None, :] - BX[..., None]; vz = outer[:, 1][None, None, :] - BZ[..., None]
        s = vx * n[0] + vz * n[1]; t = vx * u[0] + vz * u[1]
        bad |= ((s > 0.05) & (s < T - 0.05) & (t > 0.05) & (t < L - 0.05)).any(-1)
        com = BZ + T / 2 * n[1] + L / 2 * u[1]
        com[bad] = np.inf
        k = np.unravel_index(np.argmin(com), com.shape)
        if np.isfinite(com[k]) and (best is None or com[k] < best[0]):
            best = (float(com[k]), th, float(BX[k]), float(BZ[k]))
search(np.arange(4, 46, 1.0), np.arange(44, 62.01, 0.5), np.arange(0, 30, 0.25))
print('coarse', best)
_, th0, bx0, bz0 = best
search(np.arange(th0 - 1.5, th0 + 1.51, 0.1), np.arange(bx0 - 1.5, bx0 + 1.51, 0.1), np.arange(max(0, bz0 - 1.5), bz0 + 1.5, 0.05))
com, th, bx, bz = best
r = np.radians(th)
n = np.array([np.cos(r), np.sin(r)]); u = np.array([-np.sin(r), np.cos(r)])
B = np.array([bx, bz]); F = B + T * n
# contact report: distance of polygon vertices to the back face line and the bottom face
vx, vz = outer[:, 0] - bx, outer[:, 1] - bz
s = vx * n[0] + vz * n[1]; t = vx * u[0] + vz * u[1]
back = np.abs(s) < 0.6; bottom = (np.abs(t) < 0.6) & (s > -0.5) & (s < T + 0.5)
print(f'tilt from vertical {th:.1f} deg | back-bottom corner B=({bx:.2f},{bz:.2f}) | front-bottom F=({F[0]:.2f},{F[1]:.2f})')
print('back-face contacts (x,z):', np.round(outer[back & (t > 1)], 1)[:6].tolist())
print('bottom contacts (x,z):', np.round(outer[bottom], 1)[:6].tolist())
json.dump({'theta_deg': th, 'B': [bx, bz], 'T': T, 'L': L}, open('pose.json', 'w'))
# diagnostic drawing
D = Image.new('RGB', (900, 1100), 'white'); d = ImageDraw.Draw(D)
S = 9.0
tr = lambda x, z: (40 + x * S, 1060 - z * S)
d.polygon([tr(x, y) for x, y in outer], fill=(60, 150, 80))
for Lp in loops[1:]:
    d.polygon([tr(x, y) for x, y in Lp], fill='white')
corners = [B, B + T * n, B + T * n + 110 * u, B + 110 * u]
d.polygon([tr(*c) for c in corners], outline=(0, 0, 0), fill=(40, 40, 40))
d.line([tr(0, 0), tr(95, 0)], fill=(120, 80, 40), width=3)
D.save('pose_check.png')
