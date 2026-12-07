# Use shot for the meat claws: two printed claws dig into a smoked pork shoulder and pull it apart;
# meat strands stretch between the two chunks and snap, shreds pile up on the board.
# Loaded by gscene.py (build_use / build_hero hooks). Units: metres.
import numpy as np, math, bpy, bmesh
from mathutils import Vector, Matrix, Euler, noise

RAW_TIP = np.array([1.82, 13.4, 60.0])     # raw STL mm: tines point to -X (tips x≈1.8), thickness raw Y (0–27), width raw Z (0–120)
A_X, A_Y, H = 0.078, 0.064, 0.060          # roast half-length (pull axis X), half-depth (Y), height
NS, NP = 110, 380                          # strands between the chunks, loose shreds on the board
CLAW_IN, CLAW_Z = 0.030, 0.012             # claw distance from the cut face, tine-tip height (inside the meat)
rng = np.random.default_rng(7)

def ease(u):
    u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)

def gap_of(t):
    if t < 3.0: return 0.008 + 0.074 * ease((t + 0.35) / 3.2)      # already moving on frame 0
    return 0.082 + 0.058 * ease((t - 9.0) / 1.6)

def shred_of(t):
    if t < 3.0: return 0.12 + 0.38 * ease(t / 3.0)
    return 0.5 + 0.5 * ease((t - 9.0) / 1.5)

def ry(a):
    return Matrix.Rotation(a, 4, 'Y')

def half_matrix(side, g):
    tilt = min(0.24, 2.6 * max(g - 0.008, 0.0))
    return Matrix.Translation((side * g / 2, 0, 0)) @ ry(side * tilt)

# ---------------- materials ----------------
def bark_mat(ctx):
    m, nt, b = ctx.mat('bark', (0.10, 0.035, 0.012), 0.42)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 38.0; nz.inputs['Detail'].default_value = 14.0
    nz.inputs['Roughness'].default_value = 0.72
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.006, 0.0018, 0.001, 1); cb.default_value = (0.13, 0.032, 0.010, 1)
    Lk(nz.outputs['Fac'], f); Lk(out, b.inputs['Base Color'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 240.0
    Lk(tc.outputs['Object'], vo.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.01
    Lk(ctx.math_node(nt, 'ADD', nz.outputs['Fac'], ctx.math_node(nt, 'MULTIPLY', vo.outputs['Distance'], 0.22)), bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    for k, v in (('Coat Weight', 0.3), ('Coat Roughness', 0.25)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    return m

def fiber_mat(ctx, name, light):
    m, nt, b = ctx.mat(name, light, 0.58)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 140, 140)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6.0
    Lk(mp.outputs['Vector'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (light[0] * 0.45, light[1] * 0.38, light[2] * 0.35, 1); cb.default_value = (*light, 1)
    Lk(nz.outputs['Fac'], f); Lk(out, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.7; bp.inputs['Distance'].default_value = 0.002
    Lk(nz.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    for k, v in (('Subsurface Weight', 0.08), ('Subsurface Scale', 0.003), ('Coat Weight', 0.12)):
        try: b.inputs[k].default_value = v
        except Exception: pass
    return m

def wood_mat(ctx):
    m, nt, b = ctx.mat('board', (0.25, 0.12, 0.05), 0.55)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 3, 3)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 8.0
    nz.inputs['Distortion'].default_value = 2.0
    Lk(mp.outputs['Vector'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.10, 0.042, 0.016, 1); cb.default_value = (0.27, 0.13, 0.05, 1)
    Lk(nz.outputs['Fac'], f); Lk(out, b.inputs['Base Color'])
    return m

# ---------------- geometry ----------------
def half_mesh(ctx, side, m_bark, m_in):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=36, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * A_X, y * A_Y, z * H))
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    if side < 0: bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
    else: bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=bm.edges[:], sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    # lumpy bark: push dome vertices along their normal with smooth noise (not the cut face / bottom)
    bm.normal_update()
    for v in bm.verts:
        if abs(v.co.x) > 1e-4 and v.co.z > 1e-4:
            n = noise.noise(Vector(v.co) * 32.0) * 0.007 + noise.noise(Vector(v.co) * 95.0) * 0.002
            v.co += v.normal * n
    me = bpy.data.meshes.new(f'meat{side}'); bm.to_mesh(me); bm.free()
    me.materials.append(m_bark); me.materials.append(m_in)
    for p in me.polygons:
        if abs(p.normal.x) > 0.9 and abs(p.center.x) < 2e-3: p.material_index = 1
        elif p.normal.z < -0.9: p.material_index = 1
    try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50))
    except Exception: pass
    o = ctx.link(bpy.data.objects.new(f'meat{side}', me))
    return o

def claw_obj(ctx, side, color):
    T = ctx.load_stl(ctx.RD + '/garras.stl').reshape(-1, 3) - RAW_TIP
    M = np.array([[0, side, 0], [0, 0, side], [1, 0, 0]], float)   # raw X -> world Z (tines down), raw Y -> side*X, raw Z -> side*Y
    T = (T @ M.T) * 0.001
    uq, inv = np.unique(np.round(T, 8), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    me = bpy.data.meshes.new(f'claw{side}'); me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
    try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    o = ctx.link(bpy.data.objects.new(f'claw{side}', me))
    o.data.materials.append(ctx.pla_material(f'claw_pla{side}', color))
    return o

def curves(ctx, name, n, npts, bevel, m):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.use_fill_caps = True; cu.resolution_u = 5
    for _ in range(n):
        sp = cu.splines.new('NURBS'); sp.points.add(npts - 1); sp.order_u = 3; sp.use_endpoint_u = True
    o = ctx.link(bpy.data.objects.new(name, cu)); o.data.materials.append(m)
    return o

# ---------------- scene ----------------
def build_use(ctx):
    ctx.world((0.012, 0.008, 0.005), 1.0)
    m_bark = bark_mat(ctx)
    m_in = fiber_mat(ctx, 'meat_in', (0.50, 0.24, 0.15))
    m_str = fiber_mat(ctx, 'strand', (0.58, 0.30, 0.19))
    # board on a dark table
    ctx.box('board', (0.46, 0.32, 0.022), (0, -0.01, -0.011), wood_mat(ctx), bevel=0.004)
    tab, _, _ = ctx.mat('table', (0.025, 0.02, 0.018), 0.7)
    ctx.box('table', (3, 3, 0.02), (0, 0, -0.032), tab)
    back, _, _ = ctx.mat('back', (0.035, 0.025, 0.02), 0.85)
    ctx.box('backdrop', (4, 0.01, 2), (0, 1.1, 0.5), back)
    ctx.bokeh([(-0.6, 0.22, 0.03, (1.0, 0.55, 0.2)), (-0.25, 0.35, 0.016, (1.0, 0.7, 0.35)), (0.1, 0.28, 0.022, (1.0, 0.45, 0.15)),
               (0.42, 0.42, 0.018, (1.0, 0.8, 0.5)), (0.75, 0.26, 0.02, (1.0, 0.55, 0.25)), (-0.95, 0.45, 0.02, (1.0, 0.65, 0.3))], y=1.0)
    halves = {s: half_mesh(ctx, s, m_bark, m_in) for s in (-1, 1)}
    color = tuple(ctx.R['parts'][0].get('color', [0.02, 0.02, 0.02]))
    claws = {s: claw_obj(ctx, s, color) for s in (-1, 1)}
    # strands: anchors on the cut face (y, z) inside the half-ellipse
    an = []
    while len(an) < NS:
        y, z = rng.uniform(-1, 1) * A_Y * 0.9, rng.uniform(0.07, 0.92) * H
        if (y / A_Y) ** 2 + (z / H) ** 2 < 0.8: an.append((y, z))
    an = np.array(an)
    brk = rng.uniform(0.022, 0.13, NS)                         # gap at which each strand snaps
    rad = rng.uniform(0.7, 2.3, NS)
    jit = rng.normal(0, 0.0016, (NS, 4, 2))
    sag = rng.uniform(0.15, 0.45, NS)
    strL = curves(ctx, 'strandsL', NS, 4, 0.0011, m_str)
    strR = curves(ctx, 'strandsR', NS, 4, 0.0011, m_str)
    # loose shreds on the board (most light, some with bark)
    m_dark = bark_mat(ctx)
    nd = NP // 5
    shL = curves(ctx, 'shreds', NP - nd, 4, 0.0012, m_str)
    shD = curves(ctx, 'shreds_bark', nd, 4, 0.0013, m_dark)
    sp_u = rng.uniform(0, 1, NP); sp_y = rng.normal(-0.01, 0.03, NP); sp_h = rng.uniform(0.0, 1.0, NP)
    sp_len = rng.uniform(0.010, 0.028, NP); sp_ang = rng.uniform(0, math.pi, NP); sp_curl = rng.normal(0, 0.004, NP)
    sp_r = rng.uniform(0.8, 2.1, NP)
    order = np.argsort(rng.uniform(0, 1, NP))                   # reveal order
    # lights
    ctx.area_light('key', (-0.32, -0.42, 0.48), (0, -0.02, 0.03), 16.0, 0.5, (1.0, 0.9, 0.78))
    ctx.area_light('rim', (0.35, 0.42, 0.30), (0, 0, 0.04), 12.0, 0.4, (1.0, 0.62, 0.32))
    ctx.area_light('fill', (0.5, -0.4, 0.16), (0, -0.05, 0.02), 2.8, 0.6, (0.75, 0.85, 1.0))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36

    def set_curve(o, i, pts, r):
        sp = o.data.splines[i]
        for k, p in enumerate(pts):
            sp.points[k].co = (p[0], p[1], p[2], 1.0); sp.points[k].radius = r

    def animate(f, t):
        g = gap_of(t)
        Ms = {s: half_matrix(s, g) for s in (-1, 1)}
        for s in (-1, 1):
            halves[s].matrix_world = Ms[s]
            lean = s * 0.10 * ease((g - 0.008) / 0.07)
            claws[s].matrix_world = Ms[s] @ Matrix.Translation((s * CLAW_IN, 0, CLAW_Z)) @ ry(lean)
        # strands
        for i in range(NS):
            y, z = an[i]
            L = Ms[-1] @ Vector((-0.0005, y, z)); Rr = Ms[1] @ Vector((0.0005, y, z))
            d = (Rr - L).length
            if g < brk[i]:
                Mid = (L + Rr) / 2 + Vector((0, 0, -sag[i] * d * 0.35))
                r = rad[i] * max(0.45, min(1.0, math.sqrt(0.02 / max(d, 0.02))))
                a = [L, L.lerp(Mid, 0.45) + Vector((0, 0, -sag[i] * d * 0.12)), L.lerp(Mid, 0.8), Mid]
                b = [Mid, Mid.lerp(Rr, 0.2), Mid.lerp(Rr, 0.55) + Vector((0, 0, -sag[i] * d * 0.12)), Rr]
            else:
                k = ease((g - brk[i]) / 0.012)                # spring back into short hanging stubs
                stubL = L + Vector((0.006 + 0.004 * (1 - k), 0, -0.004 * k))
                stubR = Rr + Vector((-0.006 - 0.004 * (1 - k), 0, -0.004 * k))
                Mid = (L + Rr) / 2
                eL, eR = Mid.lerp(stubL, k), Mid.lerp(stubR, k)
                r = rad[i] * 0.8
                a = [L, L.lerp(eL, 0.35), L.lerp(eL, 0.7), eL]
                b = [eR, eR.lerp(Rr, 0.3), eR.lerp(Rr, 0.65), Rr]
            J = [Vector((0, jit[i, q, 0], jit[i, q, 1])) for q in range(4)]
            a = [a[0], a[1] + J[1], a[2] + J[2], a[3] + J[3]]; b = [b[0] + J[3], b[1] + J[2], b[2] + J[1], b[3]]
            set_curve(strL, i, a, r); set_curve(strR, i, b, r)
        # shreds pile in the gap and spilling forward
        shown = int(shred_of(t) * NP)
        for j in range(NP):
            o, i = (shL, j) if j < NP - nd else (shD, j - (NP - nd))
            if order[j] >= shown:
                set_curve(o, i, [Vector((0, 0, -0.05))] * 4, 0.001); continue
            cx = (sp_u[j] - 0.5) * (g * 0.95 + 0.03)
            cy = sp_y[j] - 0.025 * (1 - abs(sp_u[j] - 0.5) * 2)
            cz = 0.0012 + 0.016 * sp_h[j] * max(0.0, 1 - abs(sp_u[j] - 0.5) * 1.6) * min(1.0, g / 0.06)
            dx, dy = math.cos(sp_ang[j]) * sp_len[j] / 2, math.sin(sp_ang[j]) * sp_len[j] / 2
            c = Vector((cx, cy, cz)); e = Vector((dx, dy, 0))
            nrm = Vector((-dy, dx, 0)).normalized() * sp_curl[j]
            pts = [c - e, c - e * 0.33 + nrm, c + e * 0.33 - nrm * 0.5, c + e + Vector((0, 0, 0.002))]
            set_curve(o, i, pts, sp_r[j])
        for o in (strL, strR, shL, shD): o.data.update_tag()
        # camera
        if t < 3.0:
            k = ease(t / 3.0)
            tgt = Vector((0.0, -0.005, 0.030))
            cam.location = tgt + Vector((-0.09, -0.27, 0.15)) * (1.0 - 0.08 * k); lens, fs = 30.0, 4.0
        else:
            k = ease((t - 9.0) / 1.6)
            tgt = Vector((0.0, -0.02, 0.022))
            cam.location = tgt + Vector((0.10, -0.29, 0.25)) * (1.0 + 0.06 * k); lens, fs = 30.0, 5.6
        ctx.aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate

def build_hero(ctx, parts):
    """Anchor on the handle bar (raw STL ≈ x 90, mid thickness, mid width) for the hero label."""
    p = parts[0]
    Rp = ctx.rotm(p['cfg']['print_rot'])
    T = ctx.load_stl(ctx.RD + '/garras.stl').reshape(-1, 3) @ Rp.T
    mn, mx = T.min(0), T.max(0)
    raw = np.array([92.0, 13.4, 60.0]) @ Rp.T
    loc = (raw - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * 0.001
    ctx.anchors['grip'] = lambda: p['obj'].matrix_world @ Vector(loc.tolist())
