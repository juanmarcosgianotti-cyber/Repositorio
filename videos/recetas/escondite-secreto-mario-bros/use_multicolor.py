# Multicolour-without-AMS short: the assembled stash explodes into its colour parts (cap, base, 5 spots, 2 eyes),
# floats while turning, then snaps back together piece by piece and ends on the opening frame (loop).
import math, bpy, importlib.util, os
from mathutils import Vector, Matrix
_spec = importlib.util.spec_from_file_location('mush_use', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use.py'))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)

T_EXP0, T_EXP1 = 0.35, 0.95          # explode
T_EYES, T_SPOTS, T_CAP, T_CAP1 = 5.3, 5.8, 6.7, 7.7
DUR = 9.6

def sm(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def eob(x):
    x = min(max(x, 0), 1); c1, c3 = 1.4, 2.4; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def explode_amount(t, t_back0, dur_back=0.4):
    """0 assembled -> 1 exploded (overshoot out), then back to 0 snapping in from t_back0."""
    if t < T_EXP0: return 0.0
    if t < t_back0: return eob((t - T_EXP0) / (T_EXP1 - T_EXP0))
    return 1 - sm((t - t_back0) / dur_back) ** 1.5

def build_use(ctx):
    U.build_use.__globals__  # noqa
    ctx.world((0.012, 0.012, 0.02), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0)); bpy.context.active_object.data.materials.append(U.wood_mat(ctx))
    back, _, _ = ctx.mat('back', (0.02, 0.025, 0.04), 0.8)
    ctx.box('backdrop', (4, 0.01, 2), (0, 0.9, 0.5), back)
    ctx.bokeh([(-0.5, 0.25, 0.02, (1.0, 0.7, 0.3)), (-0.2, 0.42, 0.014, (1.0, 0.85, 0.6)), (0.25, 0.3, 0.024, (1.0, 0.6, 0.25)),
               (0.55, 0.5, 0.016, (1.0, 0.9, 0.7)), (0.05, 0.6, 0.012, (1.0, 0.75, 0.35)), (-0.6, 0.6, 0.018, (0.4, 0.6, 1.0))], y=0.85)
    P = ctx.R['parts']
    base, _ = ctx.part_object('base', ctx.load_stl(ctx.RD + '/' + P[0]['file']), P[0]['print_rot'], tuple(P[0]['color']))
    head, _ = ctx.part_object('head', ctx.load_stl(ctx.RD + '/' + P[1]['file']), P[1]['print_rot'], tuple(P[1]['color']))
    spots = U.spots(ctx, head, P[1])
    eyes = U.eyes(ctx, base)
    # spot directions (head-local, from the dome centre) and eye directions (base-local radial)
    sdir = []; SC = []
    for o in spots:
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
        sdir.append((c - Vector(U.SPOT_C)).normalized()); SC.append(c)
    e0 = [o.location.copy() for o in eyes]
    edir = [Vector((1.0, 0.75 if o.location.y > 0 else -0.75, 0)).normalized() for o in eyes]
    ctx.area_light('key', (-0.35, -0.5, 0.55), (0, 0, 0.10), 18.0, 0.5, (1.0, 0.93, 0.84))
    ctx.area_light('rim', (0.3, 0.45, 0.35), (0, 0, 0.10), 11.0, 0.4, (1.0, 0.75, 0.45))
    ctx.area_light('top', (0.05, -0.1, 0.6), (0, 0, 0.12), 7.0, 0.3, (1.0, 0.95, 0.9))
    ctx.area_light('fill', (0.5, -0.4, 0.15), (0, 0, 0.08), 3.0, 0.6, (0.75, 0.85, 1.0))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    root = ctx.link(bpy.data.objects.new('root', None))
    base.parent = root; head.parent = root
    ctx.anchors['cap'] = lambda: head.matrix_world @ Vector((0, 0, 0.11))
    ctx.anchors['base'] = lambda: base.matrix_world @ Vector((0, 0.0, 0.012))
    ctx.anchors['spot'] = lambda: spots[1].matrix_world @ SC[1]
    ctx.anchors['eye'] = lambda: eyes[1].matrix_world @ Vector((0, 0, 0))

    def animate(f, t):
        # whole model turns slowly; full 360 over the clip so the last frame matches the first (loop)
        root.rotation_euler = (0, 0, -math.pi / 2 + 2 * math.pi * sm(t / DUR) * 0 + math.radians(28) * math.sin(2 * math.pi * t / DUR))
        k_cap = explode_amount(t, T_CAP, T_CAP1 - T_CAP)
        k_sp = [explode_amount(t, T_SPOTS + 0.16 * i, 0.3) for i in range(len(spots))]
        k_eye = [explode_amount(t, T_EYES + 0.18 * i, 0.3) for i in range(len(eyes))]
        lift = 0.075 * k_cap
        spin = -2 * math.pi * 1.5 * (k_cap if t >= T_CAP else 0.0)     # screws on while coming down
        head.matrix_basis = Matrix.Translation((0, 0, U.HEAD_Z + lift)) @ Matrix.Rotation(spin, 4, 'Z')
        for o, d, k in zip(spots, sdir, k_sp): o.location = d * 0.032 * k
        for o, p0, d, k in zip(eyes, e0, edir, k_eye): o.location = p0 + d * 0.07 * k + Vector((0, 0, 0.035 * k))
        base.location = (0, 0, 0)
        # camera: gentle push-in while exploded, back to the opening framing at the end
        e = sm((t - T_EXP0) / 0.8) * (1 - sm((t - T_CAP1) / 1.2))
        tgt = Vector((0, 0, 0.085 + 0.03 * e))
        el, az, d = math.radians(14 + 4 * e), math.radians(-90), 0.40 + 0.17 * e
        cam.location = tgt + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
        ctx.aim(cam, tgt); cam.data.lens = 50.0; cam.data.dof.aperture_fstop = 5.6
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate
