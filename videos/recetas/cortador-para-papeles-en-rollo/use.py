# Use shot for the wrapping-paper cutter: the sleeve slides along a gift-wrap roll and the sheet is cut behind the blade.
# Loaded by gscene.py (build_use / build_hero hooks). Units: metres.
import numpy as np, math, bpy
from mathutils import Vector, Matrix, Euler

AX_C = np.array([39.34, 60.71, 41.65])      # sleeve axis centre in raw STL mm (circle fit), axis along raw +Y
R_ROLL, Z_AX = 0.033, 0.037                  # roll radius, roll/sleeve axis height
X0, X1 = -0.28, 0.28                         # roll extent
SLOT_ROT = 0.0                               # deg about X: slot (raw +Z) + blade face the camera (front, a bit down)
BLADE_OFF = -0.0482                          # blade edge x offset from sleeve centre (raw y 12.46)
BLADE_A, BLADE_L, BLADE_W, BLADE_T = 24.0, 0.062, 0.012, 0.0006   # snap-off blade: tilt, length, width, thickness
NX = 220

def _slot_geom():
    """The sheet leaves the roll radially through the holder's thin slit (raw x 42); the blade edge cuts it at the
    blade's radius. Returns world (y, z) of: point on the roll, cut point, and the outward unit direction."""
    Rm = np.array(Euler((math.radians(SLOT_ROT), 0, 0), 'XYZ').to_matrix()) @ np.array(Euler((0, 0, math.radians(-90)), 'XYZ').to_matrix())
    w = lambda raw: ((np.array(raw, float) - AX_C) @ Rm.T * 0.001 + np.array([0, 0, Z_AX]))[1:]
    d = np.array([42.0 - AX_C[0], 79.74 - AX_C[2]]); d /= np.linalg.norm(d)
    at = lambda r: w((AX_C[0] + d[0] * r, 10.0, AX_C[2] + d[1] * r))
    T, P = at(R_ROLL * 1000), at(np.hypot(42.0 - AX_C[0], 79.74 - AX_C[2]))
    return T, P
TANG, PCUT = _slot_geom()
Y_CUT, Z_CUT = float(PCUT[0]), float(PCUT[1])

def xc_of(t):
    if t < 3.0:  return -0.20 + 0.20 * (t / 3.0)                     # shot A: steady glide
    if t < 9.0:  return 0.0
    u = min(max((t - 9.0) / 1.45, 0), 1)
    return 0.0 + 0.235 * (u * u * (3 - 2 * u))                        # shot B: finish the cut

def pull_of(t):
    u = min(max((t - 10.55) / 0.9, 0), 1)
    return 0.075 * (u * u * (3 - 2 * u))

def paper_mat(ctx, name):
    m, nt, b = ctx.mat(name, (0.55, 0.02, 0.03), 0.55)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (38, 38, 38)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0
    Lk(mp.outputs['Vector'], vo.inputs['Vector'])
    dots = ctx.math_node(nt, 'LESS_THAN', vo.outputs['Distance'], 0.16)
    st = N.new('ShaderNodeTexWave'); st.inputs['Scale'].default_value = 0.9; st.wave_type = 'BANDS'
    Lk(mp.outputs['Vector'], st.inputs['Vector'])
    band = ctx.math_node(nt, 'GREATER_THAN', st.outputs['Fac'], 0.93)
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.50, 0.015, 0.025, 1); cb.default_value = (0.95, 0.70, 0.25, 1)
    Lk(ctx.math_node(nt, 'MAXIMUM', dots, band), f)
    geo = N.new('ShaderNodeNewGeometry')
    mx2, f2, ca2, cb2, out2 = ctx.mixrgba(nt)
    Lk(out, ca2); cb2.default_value = (0.92, 0.90, 0.86, 1)
    Lk(geo.outputs['Backfacing'], f2); Lk(out2, b.inputs['Base Color'])
    met = ctx.math_node(nt, 'MULTIPLY', ctx.math_node(nt, 'MAXIMUM', dots, band), ctx.math_node(nt, 'SUBTRACT', 1.0, geo.outputs['Backfacing']))
    Lk(ctx.math_node(nt, 'MULTIPLY', met, 0.85), b.inputs['Metallic'])
    return m

def wood_mat(ctx):
    m, nt, b = ctx.mat('wood', (0.25, 0.12, 0.05), 0.5)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3, 40, 3)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 8.0
    nz.inputs['Distortion'].default_value = 2.0
    Lk(mp.outputs['Vector'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.16, 0.07, 0.03, 1); cb.default_value = (0.36, 0.18, 0.08, 1)
    Lk(nz.outputs['Fac'], f); Lk(out, b.inputs['Base Color'])
    return m

def sleeve_mesh(ctx, color):
    T = ctx.load_stl(ctx.RD + '/cortador.stl').reshape(-1, 3) - AX_C
    Rm = np.array(Euler((math.radians(SLOT_ROT), 0, 0), 'XYZ').to_matrix()) @ np.array(Euler((0, 0, math.radians(-90)), 'XYZ').to_matrix())
    T = (T @ Rm.T) * 0.001
    uq, inv = np.unique(np.round(T, 8), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    me = bpy.data.meshes.new('sleeve'); me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
    try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    except Exception: pass
    o = ctx.link(bpy.data.objects.new('sleeve', me))
    m = ctx.pla_material('sleeve_pla', color)
    nt = m.node_tree; out = nt.nodes.get('Material Output'); src = out.inputs['Surface'].links[0].from_socket
    g = nt.nodes.new('ShaderNodeValue'); g.name = 'ghost'; g.outputs[0].default_value = 0.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(g.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    o.data.materials.append(m)
    return o

def ghost_of(t):
    """X-ray the sleeve while it cuts, so the blade inside is visible."""
    def ramp(a, b): return min(max((t - a) / (b - a), 0), 1)
    if t < 9.0: g = ramp(0.5, 1.1) * (1 - ramp(2.55, 2.95))
    else:       g = ramp(9.0, 9.35) * (1 - ramp(10.3, 10.7))
    return 0.0 * g   # X-ray disabled: the top-down camera already shows the blade

def _rot_mats():
    Rm = np.array(Euler((math.radians(SLOT_ROT), 0, 0), 'XYZ').to_matrix()) @ np.array(Euler((0, 0, math.radians(-90)), 'XYZ').to_matrix())
    return Rm

def blade_geom():
    """Snap-off blade (9.5 x 0.5 mm) in RAW STL mm, as the owner specified: lying flat in the holder's rectangular side
    pocket (z 79.44-80.04, y 2.71-12.71, x 38 -> open side at x 55), crossing the thin paper slit (x 40.5-43.5) with
    the sharp edge at y 12.46 facing +Y (the slot / sliding direction). The dull end sticks out of the side hole."""
    z0, z1, y0, y1 = 79.49, 79.99, 2.96, 12.46
    xa, xb, sl = 38.2, 66.0, 5.0                                  # inner end, outer end, slant of the snapped ends
    prof = [(xa, y0), (xb, y0), (xb + sl, y1), (xa + sl, y1)]     # (x, y); y1 edge = sharp edge
    V = [(x, y, z) for z in (z0, z1) for x, y in prof]
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    G, GF = [], []
    for k in range(1, 4):                                         # score lines on the part outside the holder
        xk = 55.0 + 4.0 * k
        for z in (z0 - 0.03, z1 + 0.03):
            q = [(xk, y0 + 0.4, z), (xk + 0.35, y0 + 0.4, z), (xk + 0.35 + sl * 0.92, y1 - 0.4, z), (xk + sl * 0.92, y1 - 0.4, z)]
            bi = len(G); G += q; GF.append((bi, bi + 1, bi + 2, bi + 3) if z > z1 else (bi + 3, bi + 2, bi + 1, bi))
    return np.array(V), F, np.array(G), GF, np.array([62.0, 7.7, 79.7])

def raw_to_sleeve(P):
    return (np.asarray(P, float) - AX_C) @ _rot_mats().T * 0.001

def make_blade(ctx, xf, parent=None):
    """xf: maps raw STL mm -> target object-local coordinates."""
    V, F, G, GF, mid = blade_geom()
    bm_, _, _ = ctx.mat('blade_steel', (0.92, 0.93, 0.95), 0.28, 0.55)
    gm, _, _ = ctx.mat('blade_score', (0.12, 0.12, 0.13), 0.5, 0.3)
    for nm, vv, ff, m in (('blade', V, F, bm_), ('blade_score', G, GF, gm)):
        me = bpy.data.meshes.new(nm); me.from_pydata(xf(vv).tolist(), [], ff); me.validate(); me.update()
        o = ctx.link(bpy.data.objects.new(nm, me)); o.data.materials.append(m)
        if parent is not None: o.parent = parent
    return xf(mid[None])[0]

def strip(ctx, name, ys, zs, m, flip=False):
    """Sheet strip along X with rows at (ys[j], zs[j])."""
    xs = np.linspace(X0, X1, NX)
    verts = [(x, y, z) for y, z in zip(ys, zs) for x in xs]
    faces = [(j * NX + i, (j + 1) * NX + i, (j + 1) * NX + i + 1, j * NX + i + 1) for j in range(len(ys) - 1) for i in range(NX - 1)]
    if flip: faces = [f[::-1] for f in faces]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = ctx.link(bpy.data.objects.new(name, me)); o.data.materials.append(m)
    return o, xs

def build_use(ctx):
    R = ctx.R
    ctx.world((0.01, 0.008, 0.006), 1.0)
    pm = paper_mat(ctx, 'paper')
    # table
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.0002)); bpy.context.active_object.data.materials.append(wood_mat(ctx))
    back, _, _ = ctx.mat('back', (0.03, 0.025, 0.02), 0.8)
    ctx.box('backdrop', (4, 0.01, 2), (0, 1.2, 0.5), back)
    ctx.bokeh([(-0.6, 0.25, 0.02, (1.0, 0.55, 0.2)), (-0.3, 0.4, 0.016, (1.0, 0.15, 0.1)), (0.0, 0.3, 0.022, (1.0, 0.8, 0.4)),
               (0.35, 0.45, 0.018, (0.2, 1.0, 0.3)), (0.7, 0.3, 0.02, (1.0, 0.6, 0.25)), (0.5, 0.15, 0.014, (1.0, 0.85, 0.5)),
               (-0.9, 0.5, 0.02, (0.2, 1.0, 0.35)), (1.0, 0.55, 0.02, (1.0, 0.2, 0.15))], y=1.1)
    # roll + cardboard core
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R_ROLL, depth=X1 - X0, location=(0, 0, Z_AX), rotation=(0, math.radians(90), 0))
    roll = bpy.context.active_object; bpy.ops.object.shade_smooth(); roll.data.materials.append(pm)
    core, _, _ = ctx.mat('core', (0.45, 0.30, 0.16), 0.8)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.019, depth=0.002, location=(s * (X1 - X0) / 2 + s * 0.0005, 0, Z_AX), rotation=(0, math.radians(90), 0))
        bpy.context.active_object.data.materials.append(core)
    # paper: strip A (roll bottom -> slot), strip B (slot -> camera, the piece being cut)
    ya = np.linspace(TANG[0], Y_CUT, 6); za = np.linspace(TANG[1], Z_CUT, 6)
    stripA, _ = strip(ctx, 'stripA', ya, za, pm, flip=True)
    dv = (PCUT - TANG) / np.linalg.norm(PCUT - TANG)
    q1 = PCUT + dv * 0.028; q3 = np.array([q1[0] + 0.11, 0.0006]); q2 = q1 + dv * 0.035 + np.array([0.02, 0.0])
    u = np.linspace(0, 1, 14)[:, None]
    bez = (1 - u) ** 2 * q1 + 2 * (1 - u) * u * q2 + u ** 2 * q3
    pts = np.r_[[PCUT + dv * 0.0003], bez, [[y, 0.0006] for y in np.linspace(q3[0] + 0.02, 0.45, 10)]]
    yb, zb = pts[:, 0], pts[:, 1]
    stripB, xs = strip(ctx, 'stripB', yb, zb, pm, flip=True)
    base = np.array([v.co[:] for v in stripB.data.vertices])
    sleeve = sleeve_mesh(ctx, tuple(R['parts'][0].get('color', [0.05, 0.35, 0.12])))
    make_blade(ctx, raw_to_sleeve, parent=sleeve)
    gnode = sleeve.data.materials[0].node_tree.nodes['ghost']
    # lights
    ctx.area_light('key', (-0.35, -0.45, 0.45), (0, -0.05, 0.03), 14.0, 0.5, (1.0, 0.93, 0.84))
    ctx.area_light('rim', (0.3, 0.45, 0.25), (0, 0, 0.03), 9.0, 0.4, (1.0, 0.75, 0.45))
    ctx.area_light('fill', (0.5, -0.4, 0.15), (0, -0.05, 0.02), 2.5, 0.6, (0.75, 0.85, 1.0))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    lo = Vector((BLADE_OFF, 0, 0))
    def animate(f, t):
        xc = xc_of(t)
        sleeve.location = (xc, 0, Z_AX)
        gnode.outputs[0].default_value = ghost_of(t)
        xb = xc + BLADE_OFF
        pull = pull_of(t)
        v = base.copy()
        for j in range(len(yb)):
            depth = float(np.hypot(yb[j] - Y_CUT, zb[j] - Z_CUT))
            fall = max(0.0, 1 - depth / 0.03) ** 2
            row = slice(j * NX, (j + 1) * NX)
            cut = np.clip((xb - xs) / 0.008, 0, 1)                       # 1 behind the blade
            v[row, 1] += 0.010 * cut * fall + pull
            v[row, 2] += 0.009 * cut * fall * (1 - min(pull / 0.02, 1))
        for i, vert in enumerate(stripB.data.vertices): vert.co = v[i]
        stripB.data.update()
        # camera
        if t < 3.0:
            k = min(t / 3.0, 1.0)
            tgt = Vector((xc - 0.048, -0.008, 0.074))
            cam.location = tgt + Vector((-0.09, -0.15, 0.07)) * (1.2 - 0.3 * k); lens, fs = 50.0, 5.0
        else:
            k = min(max((t - 9.0) / 3.0, 0), 1)
            tgt = Vector((0.5 * xc - 0.02, 0.01 + 0.3 * pull, 0.06))
            cam.location = tgt + Vector((-0.18, -0.30, 0.16)) * (1.0 + 0.15 * k); lens, fs = 40.0, 4.5
        ctx.aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate
    ctx.anchors['blade'] = lambda: Vector((xc_of(ctx.sc.frame_current / ctx.FPS) + BLADE_OFF, Y_CUT, Z_CUT))
    ctx.anchors['cut_edge'] = lambda: Vector((-0.1, Y_CUT - 0.004 - pull_of(ctx.sc.frame_current / ctx.FPS), 0.001))

def build_hero(ctx, parts):
    """Real snap-off blade on the part (built in raw STL coords via the use-shot transform) + label anchor on it."""
    p = parts[0]
    Rp = ctx.rotm(p['cfg']['print_rot'])
    T = ctx.load_stl(ctx.RD + '/cortador.stl').reshape(-1, 3) @ Rp.T
    mn, mx = T.min(0), T.max(0)
    ctr = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    def xf(raw):
        return (np.asarray(raw, float) @ Rp.T - ctr) * 0.001   # raw STL mm -> part-object local m
    mid = make_blade(ctx, xf, parent=p['obj'])
    ctx.anchors['holder'] = lambda: p['obj'].matrix_world @ Vector(mid.tolist())
