import numpy as np, json
raw = open('../stl_in/dino.stl', 'rb').read()
n = np.frombuffer(raw, '<u4', 1, 80)[0]
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
T = np.frombuffer(raw, dt, n, 84)['v'].astype(np.float64)
zs = np.unique(np.round(T[..., 2], 4))
print('distinct extrusion z values:', zs[:10], len(zs))
# bottom cap triangles (all z==0)
cap = T[np.all(np.abs(T[..., 2]) < 1e-4, axis=1)]
print('cap tris', len(cap))
P = np.round(cap[..., :2], 5)
key = lambda p: (p[0], p[1])
from collections import Counter, defaultdict
cnt = Counter()
for t in P:
    for a, b in ((0, 1), (1, 2), (2, 0)):
        e = tuple(sorted([key(t[a]), key(t[b])]))
        cnt[e] += 1
bnd = [e for e, c in cnt.items() if c == 1]
adj = defaultdict(list)
for a, b in bnd:
    adj[a].append(b); adj[b].append(a)
seen = set(); loops = []
for start in adj:
    if start in seen: continue
    loop = [start]; seen.add(start); prev = None; cur = start
    while True:
        nxt = [p for p in adj[cur] if p != prev and (p not in seen or (p == start and len(loop) > 2))]
        if not nxt: break
        p = nxt[0]
        if p == start: break
        loop.append(p); seen.add(p); prev, cur = cur, p
    loops.append(np.array(loop))
def area(L):
    x, y = L[:, 0], L[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
loops.sort(key=lambda L: -abs(area(L)))
for L in loops:
    per = np.sum(np.linalg.norm(np.roll(L, -1, 0) - L, axis=1))
    print('loop pts', len(L), 'area mm2', round(area(L), 1), 'perimeter mm', round(per, 1), 'bbox', L.min(0).round(1), L.max(0).round(1))
json.dump([L.tolist() for L in loops], open('loops.json', 'w'))
# volume (closed mesh)
v0, v1, v2 = T[:, 0], T[:, 1], T[:, 2]
vol = np.sum(np.einsum('ij,ij->i', v0, np.cross(v1, v2))) / 6
print('volume cm3', round(abs(vol) / 1000, 2), '| solid PLA mass g', round(abs(vol) / 1000 * 1.24, 1))
