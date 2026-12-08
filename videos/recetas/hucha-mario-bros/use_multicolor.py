# Multicolour-without-AMS short, money-box version: the box (cap with coin slot) explodes into its colour parts
# (cap, base, 5 spots, 2 eyes) with coins visible inside the base, snaps back together, then a coin drops into
# the slot and the clip loops. Reuses the stash's use.py helpers (same base/spots/eyes files, cap differs only by the slot).
import math, bpy, importlib.util, os
import numpy as np
from mathutils import Vector, Matrix
_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('mush_use', os.path.join(_here, '..', 'escondite-secreto-mario-bros', 'use.py'))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)

T_EXP0, T_EXP1 = 0.35, 0.95
T_EYES, T_SPOTS, T_CAP, T_CAP1 = 5.3, 5.8, 6.7, 7.7
T_COIN0, T_COIN1 = 8.0, 8.6            # coin falls into the slot
DUR = 9.6
AX_H = np.array([58.25, 0.0, 61.7])    # cap axis in the money-box cap's raw coords (bbox centre; the stash cap was offset)
SLOT_TOP = 0.0774                      # cap top in the cap part frame (m); slot runs along local y, 4.5 mm wide in x

def sm(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def eob(x):
    x = min(max(x, 0), 1); c1, c3 = 1.4, 2.4; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def explode_amount(t, t_back0, dur_back=0.4):
    if t < T_EXP0: return 0.0
    if t < t_back0: return eob((t - T_EXP0) / (T_EXP1 - T_EXP0))
    return 1 - sm((t - t_back0) / dur_back) ** 1.5

def spots_h(ctx, head_obj, cfg):
    """Same as use.spots but with the money-box cap's axis."""
    H = U._tri(ctx.RD + '/cabeza.stl'); L = U._tri(ctx.RD + '/lunares.stl')
    n0 = np.array([-0.95, 0.30, 0.0]); n0 /= np.linalg.norm(n0)
    seat, _ = U._flat_centroid(H, n0); back, _ = U._flat_centroid(L, -n0)
    Ls = L.reshape(-1, 3) - back + seat
    Rp = ctx.rotm(cfg['print_rot'])
    Th = H.reshape(-1, 3) @ Rp.T; mn, mx = Th.min(0), Th.max(0)
    ctr = np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    objs = []
    for k in range(5):
        a = math.radians(72 * k); c, s_ = math.cos(a), math.sin(a)
        Ry = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
        P = ((Ls - AX_H) @ Ry.T + AX_H) @ Rp.T
        P = (P - ctr) * 0.001
        uq, inv = np.unique(np.round(P, 8), axis=0, return_inverse=True); faces = inv.reshape(-1, 3)
        faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
        me = bpy.data.meshes.new(f'spot{k}'); me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
        try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
        except Exception: pass
        o = ctx.link(bpy.data.objects.new(f'spot{k}', me)); o.data.materials.append(ctx.pla_material(f'spot_pla{k}', (0.86, 0.85, 0.82)))
        o.parent = head_obj; objs.append(o)
    return objs

def build_use(ctx):
    ctx.world((0.012, 0.012, 0.02), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0)); bpy.context.active_object.data.materials.append(U.wood_mat(ctx))
    back, _, _ = ctx.mat('back', (0.02, 0.025, 0.04), 0.8)
    ctx.box('backdrop', (4, 0.01, 2), (0, 0.9, 0.5), back)
    ctx.bokeh([(-0.5, 0.25, 0.02, (1.0, 0.7, 0.3)), (-0.2, 0.42, 0.014, (1.0, 0.85, 0.6)), (0.25, 0.3, 0.024, (1.0, 0.6, 0.25)),
               (0.55, 0.5, 0.016, (1.0, 0.9, 0.7)), (0.05, 0.6, 0.012, (1.0, 0.75, 0.35)), (-0.6, 0.6, 0.018, (0.4, 0.6, 1.0))], y=0.85)
    P = ctx.R['parts']
    base, _ = ctx.part_object('base', ctx.load_stl(ctx.RD + '/' + P[0]['file']), P[0]['print_rot'], tuple(P[0]['color']))
    head, _ = ctx.part_object('head', ctx.load_stl(ctx.RD + '/' + P[1]['file']), P[1]['print_rot'], tuple(P[1]['color']))
    spots = spots_h(ctx, head, P[1])
    eyes = U.eyes(ctx, base)
    # coins heaped inside the base, top just under the rim (visible from above while the cap is off)
    gold, _, _ = ctx.mat('gold', (1.0, 0.72, 0.30), 0.22, 1.0)
    rng = np.random.default_rng(4)
    for i in range(16):
        rr = 0.016 * math.sqrt(rng.uniform()); a = rng.uniform(0, 2 * math.pi); z = 0.072 + 0.0022 * i + rng.uniform(0, 0.002)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.0115, depth=0.0019, location=(rr * math.cos(a), rr * math.sin(a), min(z, 0.094)),
                                            rotation=(rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), 0))
        o = bpy.context.active_object; o.data.materials.append(gold); o.parent = base
    # the coin that drops into the slot (plane = local y-z of the cap, so it lines up with the slot)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0115, depth=0.0019, location=(0, 0, 0), rotation=(0, math.pi / 2, 0))
    coin = bpy.context.active_object; coin.data.materials.append(gold)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    coin.parent = head
    ctx.area_light('key', (-0.35, -0.5, 0.55), (0, 0, 0.10), 18.0, 0.5, (1.0, 0.93, 0.84))
    ctx.area_light('rim', (0.3, 0.45, 0.35), (0, 0, 0.10), 11.0, 0.4, (1.0, 0.75, 0.45))
    ctx.area_light('top', (0.05, -0.1, 0.6), (0, 0, 0.12), 7.0, 0.3, (1.0, 0.95, 0.9))
    ctx.area_light('fill', (0.5, -0.4, 0.15), (0, 0, 0.08), 3.0, 0.6, (0.75, 0.85, 1.0))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    root = ctx.link(bpy.data.objects.new('root', None))
    base.parent = root; head.parent = root
    sdir, SC = [], []
    for o in spots:
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        sdir.append((c - Vector(U.SPOT_C)).normalized()); SC.append(c)
    e0 = [o.location.copy() for o in eyes]
    edir = [Vector((1.0, 0.75 if o.location.y > 0 else -0.75, 0)).normalized() for o in eyes]
    ctx.anchors['cap'] = lambda: head.matrix_world @ Vector((0, 0, 0.11))
    ctx.anchors['base'] = lambda: base.matrix_world @ Vector((0, 0.0, 0.012))
    ctx.anchors['spot'] = lambda: spots[1].matrix_world @ SC[1]
    ctx.anchors['eye'] = lambda: eyes[1].matrix_world @ Vector((0, 0, 0))
    ctx.anchors['coins'] = lambda: base.matrix_world @ Vector((0, 0, 0.092))

    def animate(f, t):
        root.rotation_euler = (0, 0, -math.pi / 2 + math.radians(28) * math.sin(2 * math.pi * t / DUR))
        k_cap = explode_amount(t, T_CAP, T_CAP1 - T_CAP)
        k_sp = [explode_amount(t, T_SPOTS + 0.16 * i, 0.3) for i in range(len(spots))]
        k_eye = [explode_amount(t, T_EYES + 0.18 * i, 0.3) for i in range(len(eyes))]
        spin = -2 * math.pi * 1.5 * (k_cap if t >= T_CAP else 0.0)
        head.matrix_basis = Matrix.Translation((0, 0, U.HEAD_Z + 0.075 * k_cap)) @ Matrix.Rotation(spin, 4, 'Z')
        for o, d, k in zip(spots, sdir, k_sp): o.location = d * 0.032 * k
        for o, p0, d, k in zip(eyes, e0, edir, k_eye): o.location = p0 + d * 0.07 * k + Vector((0, 0, 0.035 * k))
        # coin: hidden until it drops from above the cap, through the slot, accelerating
        if T_COIN0 - 0.25 <= t <= T_COIN1:
            u = max(0.0, (t - T_COIN0) / (T_COIN1 - T_COIN0))
            coin.location = (0, 0, SLOT_TOP + 0.075 - 0.10 * u * u); coin.hide_render = False
        else:
            coin.location = (0, 0, -0.5); coin.hide_render = True
        coin.keyframe_insert('hide_render', frame=f)
        # camera: lifts during the explode so the coins inside the base read, back to the opening framing at the end
        e = sm((t - T_EXP0) / 0.8) * (1 - sm((t - T_CAP1) / 1.2))
        tgt = Vector((0, 0, 0.085 + 0.03 * e))
        el, az, d = math.radians(14 + 16 * e), math.radians(-90), 0.40 + 0.17 * e
        cam.location = tgt + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
        ctx.aim(cam, tgt); cam.data.lens = 50.0; cam.data.dof.aperture_fstop = 5.6
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate
