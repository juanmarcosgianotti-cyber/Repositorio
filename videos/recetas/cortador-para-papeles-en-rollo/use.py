# Use shot for the wrapping-paper cutter: the sleeve slides along a gift-wrap roll and the sheet is cut behind the blade.
# Loaded by gscene.py (build_use / build_hero hooks). Units: metres.
import numpy as np, math, bpy
from mathutils import Vector, Matrix, Euler

AX_C = np.array([39.34, 60.71, 41.65])      # sleeve axis centre in raw STL mm (circle fit), axis along raw +Y
R_ROLL, Z_AX = 0.033, 0.037                  # roll radius, roll/sleeve axis height
X0, X1 = -0.28, 0.28                         # roll extent
SLOT_ROT = 145.0                             # deg about X: slot (raw +Z) faces the paper exit (down/front)
BLADE_OFF = -0.055                           # blade x offset from sleeve centre (holder end trails)
Y_CUT = -0.030                               # where the paper leaves the slot
NX = 220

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
    o.data.materials.append(ctx.pla_material('sleeve_pla', color))
    return o

def strip(ctx, name, ys, zs, m):
    """Sheet strip along X with rows at (ys[j], zs[j])."""
    xs = np.linspace(X0, X1, NX)
    verts = [(x, y, z) for y, z in zip(ys, zs) for x in xs]
    faces = [(j * NX + i, (j + 1) * NX + i, (j + 1) * NX + i + 1, j * NX + i + 1) for j in range(len(ys) - 1) for i in range(NX - 1)]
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
    ya = np.linspace(0.0, Y_CUT, 6); za = np.linspace(Z_AX - R_ROLL, 0.0008, 6)
    stripA, _ = strip(ctx, 'stripA', ya, za, pm)
    yb = np.r_[np.linspace(Y_CUT - 0.0003, Y_CUT - 0.02, 8), np.linspace(Y_CUT - 0.03, -0.42, 12)]
    zb = np.full_like(yb, 0.0006)
    stripB, xs = strip(ctx, 'stripB', yb, zb, pm)
    base = np.array([v.co[:] for v in stripB.data.vertices])
    sleeve = sleeve_mesh(ctx, tuple(R['parts'][0].get('color', [0.05, 0.35, 0.12])))
    blade_m, _, _ = ctx.mat('blade', (0.85, 0.86, 0.88), 0.18, 1.0)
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
        xb = xc + BLADE_OFF
        pull = pull_of(t)
        v = base.copy()
        for j in range(len(yb)):
            depth = abs(yb[j] - Y_CUT)
            fall = max(0.0, 1 - depth / 0.03) ** 2
            row = slice(j * NX, (j + 1) * NX)
            cut = np.clip((xb - xs) / 0.012, 0, 1)                       # 1 behind the blade
            v[row, 1] += -0.007 * cut * fall - pull
            v[row, 2] += 0.006 * cut * fall * (1 - min(pull / 0.02, 1))
        for i, vert in enumerate(stripB.data.vertices): vert.co = v[i]
        stripB.data.update()
        # camera
        if t < 3.0:
            tgt = Vector((xc - 0.045, -0.035, 0.022))
            cam.location = tgt + Vector((-0.17, -0.24, 0.12)); lens, fs = 40.0, 3.5
        else:
            k = min(max((t - 9.0) / 3.0, 0), 1)
            tgt = Vector((0.5 * xc - 0.01, -0.07 - 0.4 * pull, 0.02))
            cam.location = tgt + Vector((-0.20, -0.30, 0.20)) * (1.0 + 0.15 * k); lens, fs = 40.0, 4.5
        ctx.aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate
    ctx.anchors['blade'] = lambda: Vector((xc_of(ctx.sc.frame_current / ctx.FPS) + BLADE_OFF, Y_CUT, 0.004))
    ctx.anchors['cut_edge'] = lambda: Vector((-0.1, Y_CUT - 0.004 - pull_of(ctx.sc.frame_current / ctx.FPS), 0.001))

def build_hero(ctx, parts):
    """Anchor on the blade holder (raw STL: at the y≈0 end, slot side +Z) for the hero label."""
    p = parts[0]
    T = ctx.load_stl(ctx.RD + '/cortador.stl').reshape(-1, 3) @ ctx.rotm(p['cfg']['print_rot']).T
    mn, mx = T.min(0), T.max(0)
    raw = np.array([38.0, 8.0, 80.0]) @ ctx.rotm(p['cfg']['print_rot']).T
    loc = (raw - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * 0.001
    ctx.anchors['holder'] = lambda: p['obj'].matrix_world @ Vector(loc.tolist())
