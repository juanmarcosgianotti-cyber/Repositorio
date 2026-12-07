# Use shot for the mushroom stash: the cap unscrews and lifts off, revealing rolled cash inside; at the end it screws back on.
# Loaded by gscene.py (build_use / build_hero hooks). Units: metres. Part-local frames = gscene.part_object (print_rot, XY-centred, min z = 0).
import numpy as np, math, bpy
from mathutils import Vector, Matrix, Euler

HEAD_Z = 0.0554                 # head bottom rim sits at raw y 55.4 mm on the base (same CAD assembly height)
LIFT_THREAD = 0.047             # lift needed to clear the thread
TURNS = 2.0
SPOTS = [((0, 0, 1), 24.0)] + [((math.cos(math.radians(a)) * 0.93, math.sin(math.radians(a)) * 0.93, 0.38), 23.0) for a in (-90, 0, 90, 180)]
SPOT_C = (0.0, 0.0, 0.016)      # spot-direction centre in head-local coords
EYE_H = 0.030                   # eye centre height on the base

def spotted_material(ctx, name, color):
    """PLA material with the cap's white spots, as a mask from directions out of the dome centre."""
    m = ctx.pla_material(name, color)
    nt = m.node_tree; N, Lk = nt.nodes, nt.links.new
    b = N.get('Principled BSDF')
    tc = N.new('ShaderNodeTexCoord')
    sub = N.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = SPOT_C
    Lk(tc.outputs['Object'], sub.inputs[0])
    nrm = N.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'; Lk(sub.outputs[0], nrm.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; Lk(sub.outputs[0], ln.inputs[0])
    mask = None
    for d, r in SPOTS:
        dv = np.array(d, float); dv /= np.linalg.norm(dv)
        dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; dp.inputs[1].default_value = tuple(dv)
        Lk(nrm.outputs[0], dp.inputs[0])
        s = ctx.math_node(nt, 'GREATER_THAN', dp.outputs['Value'], math.cos(math.radians(r)))
        mask = s if mask is None else ctx.math_node(nt, 'MAXIMUM', mask, s)
    outer = ctx.math_node(nt, 'GREATER_THAN', ln.outputs['Value'], 0.036)
    mask = ctx.math_node(nt, 'MULTIPLY', mask, outer)
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (*color, 1); cb.default_value = (0.86, 0.85, 0.82, 1)
    Lk(mask, f); Lk(out, b.inputs['Base Color'])
    return m

def _tri(f):
    import re
    raw = open(f, 'rb').read(); n = int(np.frombuffer(raw, '<u4', 1, 80)[0])
    if len(raw) == 84 + 50 * n:
        return np.frombuffer(raw, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), n, 84)['v'].astype(float)
    return np.array([list(map(float, m.groups())) for m in re.finditer(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', raw)]).reshape(-1, 3, 3)

def _flat_centroid(T, nrm, tol=0.995):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1); n = n / np.maximum(A[:, None], 1e-12)
    m = n @ nrm > tol
    return (T[m].mean(1) * A[m, None]).sum(0) / A[m].sum(), m.sum()

def spots(ctx, head_obj, cfg):
    """The design's own glued-on spot (Lunares.stl) on each of the cap's 5 flat circular seats (pentagon, 72 deg apart,
    seat normals tilted 17 deg up; found in cabeza.stl). Built in raw head coords, then put in the head's part frame."""
    H = _tri(ctx.RD + '/cabeza.stl'); L = _tri(ctx.RD + '/lunares.stl')
    ax = np.array([74.1, 0.0, 115.6])                                   # cap axis (raw, along +Y)
    n0 = np.array([-0.95, 0.30, 0.0]); n0 /= np.linalg.norm(n0)
    seat, _ = _flat_centroid(H, n0)
    back, _ = _flat_centroid(L, -n0)                                     # spot's flat back faces into the seat
    Ls = L.reshape(-1, 3) - back + seat
    Rp = ctx.rotm(cfg['print_rot'])
    Th = H.reshape(-1, 3) @ Rp.T; mn, mx = Th.min(0), Th.max(0)
    ctr = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    wm, _, _ = ctx.mat('spot_white', (0.86, 0.85, 0.82), 0.34)
    objs = []
    for k in range(5):
        a = math.radians(72 * k); c, s_ = math.cos(a), math.sin(a)
        Ry = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
        P = (Ls - ax) @ Ry.T + ax
        P = (P @ Rp.T - ctr) * 0.001
        uq, inv = np.unique(np.round(P, 8), axis=0, return_inverse=True); faces = inv.reshape(-1, 3)
        faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
        me = bpy.data.meshes.new(f'spot{k}'); me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
        try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
        except Exception: pass
        o = ctx.link(bpy.data.objects.new(f'spot{k}', me)); o.data.materials.append(ctx.pla_material(f'spot_pla{k}', (0.86, 0.85, 0.82)))
        o.parent = head_obj; objs.append(o)
    return objs

def eyes(ctx, parent):
    """Black eye inserts seated in the base's own eye pockets: raw +X face (part-local +x), two vertical slots
    at +-10.5 mm arc, raw y 31-45 mm (measured from base.stl)."""
    em, _, _ = ctx.mat('eye_black', (0.008, 0.008, 0.01), 0.22)
    objs = []
    for s in (-1, 1):
        a = s * 10.5 / 36.6
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0,
                                             location=(0.0360 * math.cos(a), 0.0360 * math.sin(a), 0.038))
        o = bpy.context.active_object; o.scale = (0.0012, 0.0019, 0.0069); o.rotation_euler = (0, 0, a)
        bpy.ops.object.shade_smooth(); o.data.materials.append(em); o.parent = parent; objs.append(o)
    return objs

def bill_mat(ctx):
    m, nt, b = ctx.mat('bill', (0.12, 0.28, 0.10), 0.75)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 60.0; w.wave_type = 'RINGS'
    w.inputs['Distortion'].default_value = 4.0
    Lk(tc.outputs['Object'], w.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.20, 0.38, 0.14, 1); cb.default_value = (0.05, 0.13, 0.05, 1)
    Lk(ctx.math_node(nt, 'MULTIPLY', w.outputs['Fac'], nz.outputs['Fac']), f); Lk(out, b.inputs['Base Color'])
    return m

def wood_mat(ctx):
    m, nt, b = ctx.mat('wood', (0.25, 0.12, 0.05), 0.45)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3, 40, 3)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6.0; nz.inputs['Detail'].default_value = 8.0
    nz.inputs['Distortion'].default_value = 2.0
    Lk(mp.outputs['Vector'], nz.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.14, 0.06, 0.025, 1); cb.default_value = (0.32, 0.16, 0.07, 1)
    Lk(nz.outputs['Fac'], f); Lk(out, b.inputs['Base Color'])
    return m

def head_pose(t):
    """(lift m, spin rad, side m, tilt rad) of the cap over time."""
    def unscrew(u):            # u 0 closed -> 1 free of the thread
        u = min(max(u, 0), 1); s = u * u * (3 - 2 * u)
        return LIFT_THREAD * s, -2 * math.pi * TURNS * s
    def away(u):               # u 0 just free -> 1 set aside
        u = min(max(u, 0), 1); s = u * u * (3 - 2 * u)
        return 0.030 * math.sin(math.pi * s) + 0.004 * s, 0.088 * s, math.radians(-14) * s
    if t < 9.0:
        l, r = unscrew((t - 0.35) / 1.45)
        a, sx, tl = away((t - 1.85) / 1.0)
    else:
        a, sx, tl = away(1 - (t - 9.0) / 0.9)
        l, r = unscrew(1 - (t - 9.95) / 1.35)
    return l + a, r, sx, tl

def build_use(ctx):
    R = ctx.R
    ctx.world((0.012, 0.012, 0.02), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0)); bpy.context.active_object.data.materials.append(wood_mat(ctx))
    back, _, _ = ctx.mat('back', (0.02, 0.025, 0.04), 0.8)
    ctx.box('backdrop', (4, 0.01, 2), (0, 0.9, 0.5), back)
    ctx.bokeh([(-0.5, 0.25, 0.02, (1.0, 0.7, 0.3)), (-0.2, 0.42, 0.014, (1.0, 0.85, 0.6)), (0.25, 0.3, 0.024, (1.0, 0.6, 0.25)),
               (0.55, 0.5, 0.016, (1.0, 0.9, 0.7)), (0.05, 0.6, 0.012, (1.0, 0.75, 0.35)), (-0.6, 0.6, 0.018, (0.4, 0.6, 1.0))], y=0.85)
    P = R['parts']
    base, _ = ctx.part_object('base', ctx.load_stl(ctx.RD + '/' + P[0]['file']), P[0]['print_rot'], tuple(P[0]['color']))
    head, _ = ctx.part_object('head', ctx.load_stl(ctx.RD + '/' + P[1]['file']), P[1]['print_rot'], tuple(P[1]['color']))
    spots(ctx, head, P[1])
    base.rotation_euler = (0, 0, -math.pi / 2)        # eye side (local +x) faces the camera (-y)
    eyes(ctx, base)
    # stash inside: three rolled bills with a rubber band, standing in the base
    bm = bill_mat(ctx)
    band, _, _ = ctx.mat('band', (0.55, 0.05, 0.03), 0.5)
    for i, (x, y, h, rz) in enumerate([(-0.0085, 0.004, 0.090, 0.3), (0.0075, 0.006, 0.087, 1.7), (0.0, -0.009, 0.092, 2.9)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.0078, depth=h - 0.006, location=(x, y, 0.006 + (h - 0.006) / 2),
                                            rotation=(0.04 * math.sin(i * 2.1), 0.04 * math.cos(i * 1.3), rz))
        o = bpy.context.active_object; bpy.ops.object.shade_smooth(); o.data.materials.append(bm)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.0080, minor_radius=0.0009, location=(x, y, h - 0.025))
        bpy.context.active_object.data.materials.append(band)
    # coins: a few resting on top of the rolls (read as treasure from above) and some on the table
    gold0, _, _ = ctx.mat('gold_in', (1.0, 0.72, 0.30), 0.22, 1.0)
    for i, (x, y, z, rx, ry) in enumerate([(-0.006, 0.002, 0.0935, 0.35, 0.1), (0.007, 0.004, 0.0905, -0.25, 0.3), (0.0, -0.008, 0.0955, 0.1, -0.4)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0105, depth=0.0018, location=(x, y, z), rotation=(rx, ry, 0))
        bpy.context.active_object.data.materials.append(gold0)
    # coins on the table
    gold, _, _ = ctx.mat('gold', (1.0, 0.72, 0.30), 0.22, 1.0)
    for i, (x, y, z) in enumerate([(0.075, -0.035, 0.001), (0.076, -0.034, 0.003), (0.074, -0.036, 0.005), (0.058, -0.06, 0.001)]):
        ctx.cyl(f'coin{i}', 0.0115, 0.002, (x, y, z), gold, 48)
    # lights
    ctx.area_light('key', (-0.35, -0.45, 0.5), (0, 0, 0.07), 16.0, 0.5, (1.0, 0.93, 0.84))
    ctx.area_light('rim', (0.3, 0.45, 0.3), (0, 0, 0.08), 10.0, 0.4, (1.0, 0.75, 0.45))
    ctx.area_light('top', (0.05, -0.1, 0.55), (0, 0, 0.09), 6.0, 0.3, (1.0, 0.95, 0.9))
    ctx.area_light('fill', (0.5, -0.4, 0.15), (0, 0, 0.06), 2.5, 0.6, (0.75, 0.85, 1.0))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36

    def animate(f, t):
        lift, spin, sx, tilt = head_pose(t)
        head.matrix_world = Matrix.Translation((sx, 0, HEAD_Z + lift)) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(spin, 4, 'Z')
        if t < 9.0:
            k = min(t / 3.0, 1.0); s = k * k * (3 - 2 * k)
            el, az, d = math.radians(16 + 24 * s), math.radians(-100 + 15 * s), 0.40 - 0.07 * s
            tgt = Vector((0.02 * s, 0, 0.075 + 0.01 * s))
        else:
            k = min((t - 9.0) / 3.0, 1.0); s = k * k * (3 - 2 * k)
            el, az, d = math.radians(40 - 22 * s), math.radians(-85 - 20 * s), 0.33 + 0.07 * s
            tgt = Vector((0.02 * (1 - s), 0, 0.085 - 0.01 * s))
        cam.location = tgt + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
        ctx.aim(cam, tgt); cam.data.lens = 45.0; cam.data.dof.aperture_fstop = 5.0
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate

def build_hero(ctx, parts):
    """Glued-on spots on the cap seats, eye inserts in the base pockets, label anchor on the thread."""
    base, head = parts[0]['obj'], parts[1]['obj']
    spots(ctx, head, parts[1]['cfg'])
    eyes(ctx, base)
    ctx.anchors['thread'] = lambda: base.matrix_world @ Vector((0.026, 0.0, 0.078))
