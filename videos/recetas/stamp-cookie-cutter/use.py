# Use shot for the stamp cookie cutter: the cutter cuts the dough, the gingerbread stamp (with handle) drops inside,
# presses, both lift and the embossed cookie is revealed. Loaded by gscene.py (build_use). Units: metres.
import numpy as np, math, bpy
from PIL import Image, ImageDraw, ImageFilter
from mathutils import Vector, Euler

MM = 0.001
DOUGH_H = 0.005                       # dough thickness (listing: roll ~5 mm)
CK_W, CK_H = 0.035, 0.050             # cookie footprint (listing: 35 x 50 mm)
RES = 0.00025                         # cookie heightfield resolution
DEPTH = 0.0011                        # imprint depth of the stamp lines

# timeline inside the use shot (seconds, absolute video time)
T0 = 2.2                              # shot starts (real photo hook before it)
T_CUT0, T_CUT1 = 2.3, 3.05            # cutter descends into the dough
T_ST0, T_ST1 = 3.25, 4.05             # stamp descends inside the cutter
T_PR0, T_PR1 = 4.05, 4.45             # press
T_UP0, T_UP1 = 4.75, 5.45             # stamp + cutter lift away
T_END = 7.6

def sm(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

def tris(ctx, f):
    return ctx.load_stl(ctx.RD + '/' + f)

def mesh_obj(ctx, name, T, m, smooth=35):
    T = T.reshape(-1, 3)
    uq, inv = np.unique(np.round(T, 8), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    me = bpy.data.meshes.new(name); me.from_pydata(uq.tolist(), [], F.tolist()); me.validate(); me.update()
    try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    except Exception: pass
    o = ctx.link(bpy.data.objects.new(name, me)); o.data.materials.append(m)
    return o

def flip_x(T):
    """Turn a part upside down (rotate 180 deg about Y): (x, y, z) -> (-x, y, -z)."""
    T = T.copy(); T[..., 0] *= -1; T[..., 2] *= -1
    return T

def emboss_mask(T):
    """Rasterise the stamp's raised lines (top faces at z = 5 mm) into a mask over the cookie footprint, mirrored
    because the stamp presses face-down."""
    nx, ny = int(CK_W / RES), int(CK_H / RES)
    im = Image.new('L', (nx, ny), 0); d = ImageDraw.Draw(im)
    top = T[(np.abs(T[:, :, 2] - 5.0) < 0.02).all(1)]
    for tr in top:
        pts = [((-p[0] * MM + CK_W / 2) / RES, (CK_H / 2 - p[1] * MM) / RES) for p in tr]
        d.polygon(pts, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    return np.asarray(im, np.float32)[::-1] / 255.0          # row 0 = -y

def scallop_inside(x, y):
    """Postage-stamp outline: rectangle with semicircular bites along the edges."""
    r = 0.0016; p = 0.005
    hx, hy = CK_W / 2, CK_H / 2
    if abs(x) > hx or abs(y) > hy: return False
    for ex, coord, half in ((hx, y, hy), (hy, x, hx)):
        pass
    def bite(edge_d, along, half):
        if edge_d > r: return False
        k = round((along + half) / p); c = -half + k * p
        return (along - c) ** 2 + edge_d ** 2 < r * r
    return not (bite(hx - abs(x), y, hy) or bite(hy - abs(y), x, hx))

def dough_mat(ctx, name='dough'):
    m, nt, b = ctx.mat(name, (0.78, 0.55, 0.30), 0.8)
    N, Lk = nt.nodes, nt.links.new
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0; nz.inputs['Detail'].default_value = 6.0
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.18; bp.inputs['Distance'].default_value = 0.0003
    Lk(nz.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    try: b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (0.004, 0.002, 0.001)
    except Exception: pass
    return m

def flour_mat(ctx):
    m, nt, b = ctx.mat('board', (0.42, 0.26, 0.13), 0.7)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.5, 30, 2.5)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    wd = N.new('ShaderNodeTexNoise'); wd.inputs['Scale'].default_value = 5.0; wd.inputs['Detail'].default_value = 8.0
    wd.inputs['Distortion'].default_value = 2.0; Lk(mp.outputs['Vector'], wd.inputs['Vector'])
    fl = N.new('ShaderNodeTexNoise'); fl.inputs['Scale'].default_value = 60.0; fl.inputs['Detail'].default_value = 10.0
    Lk(tc.outputs['Object'], fl.inputs['Vector'])
    mx, f, ca, cb, out = ctx.mixrgba(nt)
    ca.default_value = (0.30, 0.17, 0.08, 1); cb.default_value = (0.52, 0.33, 0.17, 1); Lk(wd.outputs['Fac'], f)
    mx2, f2, ca2, cb2, out2 = ctx.mixrgba(nt)
    Lk(out, ca2); cb2.default_value = (0.92, 0.90, 0.86, 1)
    Lk(ctx.math_node(nt, 'MULTIPLY', ctx.math_node(nt, 'GREATER_THAN', fl.outputs['Fac'], 0.56), 0.85), f2)
    Lk(out2, b.inputs['Base Color'])
    return m

def build_use(ctx):
    ctx.world((0.012, 0.009, 0.007), 1.0)
    # board + backdrop + warm bokeh
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(0, 0, -0.0002)); bpy.context.active_object.data.materials.append(flour_mat(ctx))
    back, _, _ = ctx.mat('back', (0.035, 0.022, 0.015), 0.8)
    ctx.box('backdrop', (3, 0.01, 1.5), (0, 0.55, 0.4), back)
    ctx.bokeh([(-0.3, 0.12, 0.012, (1.0, 0.55, 0.2)), (-0.12, 0.2, 0.01, (1.0, 0.15, 0.1)), (0.05, 0.15, 0.013, (1.0, 0.8, 0.4)),
               (0.2, 0.22, 0.011, (0.2, 1.0, 0.3)), (0.33, 0.14, 0.012, (1.0, 0.6, 0.25)), (-0.42, 0.25, 0.012, (0.2, 1.0, 0.35))], y=0.5)
    dm = dough_mat(ctx)
    # rolled dough slab with a hole where the cookie is (gap = the cut)
    G = 0.0006
    hx, hy = CK_W / 2 + G, CK_H / 2 + G
    sx, sy = 0.075, 0.07
    rings = [(-sx, -sy, sx, sy), (-hx, -hy, hx, hy)]
    V = []
    for (a, b_, c, d) in rings:
        for z in (0.0, DOUGH_H):
            V += [(a, b_, z), (c, b_, z), (c, d, z), (a, d, z)]
    o_b, o_t, i_b, i_t = 0, 4, 8, 12
    F = []
    for k in range(4):
        n = (k + 1) % 4
        F += [(o_t + k, o_t + n, i_t + n, i_t + k)]                     # top ring
        F += [(o_b + k, o_b + n, o_t + n, o_t + k)]                     # outer wall
        F += [(i_b + n, i_b + k, i_t + k, i_t + n)]                     # inner wall
    me = bpy.data.meshes.new('slab'); me.from_pydata(V, [], F); me.update()
    slab = ctx.link(bpy.data.objects.new('slab', me)); slab.data.materials.append(dm)
    bev = slab.modifiers.new('bev', 'BEVEL'); bev.width = 0.0012; bev.segments = 4
    # plain dough lid over the cut until the cutter goes in
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, DOUGH_H - 0.00002))
    lid = bpy.context.active_object; lid.scale = (CK_W + 2 * G + 0.002, CK_H + 2 * G + 0.002, 1); lid.data.materials.append(dm)
    # cookie heightfield
    Tst = tris(ctx, 'sello_jengibre.stl')
    mask = emboss_mask(Tst)
    ny, nx = mask.shape
    xs = np.linspace(-CK_W / 2, CK_W / 2, nx); ys = np.linspace(-CK_H / 2, CK_H / 2, ny)
    inside = np.array([[scallop_inside(x, y) for x in xs] for y in ys])
    idx = -np.ones((ny, nx), int); vid = 0; verts = []
    for j in range(ny):
        for i in range(nx):
            if inside[j, i]: idx[j, i] = vid; verts.append((xs[i], ys[j], DOUGH_H)); vid += 1
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = (idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i])
            if min(q) >= 0: faces.append(q)
    # side wall: extrude boundary down by solidify
    me = bpy.data.meshes.new('cookie'); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    cookie = ctx.link(bpy.data.objects.new('cookie', me)); cookie.data.materials.append(dm)
    sol = cookie.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = DOUGH_H; sol.offset = -1
    vmask = np.array([mask[j, i] for j in range(ny) for i in range(nx) if inside[j, i]], np.float32)
    base = np.array(verts, np.float32)
    # cutter (upside down: cutting edge z=15 at the bottom), stamp face-down with handle on its back
    pc = tuple(ctx.R['parts'][0].get('color', [0.33, 0.68, 0.92]))
    pla = ctx.pla_material('cutter_pla', pc)
    Tc = flip_x(tris(ctx, 'cortador_estampilla.stl') * MM); Tc[..., 2] -= Tc[..., 2].min()
    cutter = mesh_obj(ctx, 'cutter', Tc, pla)
    Ts = flip_x(Tst * MM); Ts[..., 2] -= Ts[..., 2].min()                 # relief at z 0..1.5 mm, back at 5 mm
    stamp = mesh_obj(ctx, 'stamp', Ts, pla)
    Th = tris(ctx, 'mango.stl') * MM; Th[..., 2] += 0.005 - 0.0005        # handle base snaps into the back recess
    handle = mesh_obj(ctx, 'handle', Th, pla); handle.parent = stamp
    # lights + camera
    ctx.area_light('key', (-0.22, -0.28, 0.32), (0, 0, 0.004), 2.2, 0.35, (1.0, 0.90, 0.78))
    ctx.area_light('rim', (0.2, 0.3, 0.16), (0, 0, 0.004), 1.6, 0.3, (1.0, 0.72, 0.42))
    ctx.area_light('graze', (0.3, -0.05, 0.05), (0, 0, 0.004), 1.4, 0.12, (1.0, 0.88, 0.75))
    cam = ctx.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); ctx.sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36; cam.data.lens = 50
    ctx.anchors['cookie'] = lambda: Vector((0, 0, DOUGH_H))
    ctx.anchors['stamp'] = lambda: stamp.matrix_world.translation + Vector((0, 0, 0.03))

    def animate(f, t):
        # cutter: down into the dough, stays while stamping, lifts
        cd = sm((t - T_CUT0) / (T_CUT1 - T_CUT0)); up = sm((t - T_UP0) / (T_UP1 - T_UP0))
        zc = 0.045 * (1 - cd) + 0.0 + 0.07 * up                               # edge touches the board when cd = 1
        lid.hide_render = t > T_CUT1 - 0.12
        cutter.location = (0.0, 0.0, zc); cutter.rotation_euler = (0, 0, math.radians(-6) * (1 - cd))
        # stamp: drops in, presses DEPTH, lifts (a beat after the press)
        sd = sm((t - T_ST0) / (T_ST1 - T_ST0)); pr = sm((t - T_PR0) / (T_PR1 - T_PR0))
        zs = DOUGH_H + 0.06 * (1 - sd) - DEPTH * pr + 0.09 * up
        stamp.location = (0.0, 0.0, zs); stamp.rotation_euler = (0, 0, math.radians(12) * (1 - sd))
        # imprint follows the press and stays
        v = base.copy(); v[:, 2] -= DEPTH * pr * vmask
        cookie.data.vertices.foreach_set('co', v.ravel()); cookie.data.update()
        # camera: 3/4 view, slow push; after the lift it rises to look down on the cookie
        k = sm((t - 5.2) / 1.6)
        el = 38 + 30 * k; az = -32 + 18 * k; d = 0.21 - 0.065 * k - 0.012 * sm((t - T0) / 3.0)
        tz = 0.012 * (1 - k) + 0.004 * k
        ea, aa = math.radians(el), math.radians(az)
        cam.location = (d * math.cos(ea) * math.sin(aa), -d * math.cos(ea) * math.cos(aa), tz + d * math.sin(ea))
        ctx.aim(cam, Vector((0, 0.0, tz)))
        cam.data.dof.focus_distance = d; cam.data.dof.aperture_fstop = 3.2
    ctx.animate = animate
