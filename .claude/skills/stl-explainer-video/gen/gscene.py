# Generic Blender scene for STL explainer shorts, driven by a recipe JSON (see ../SKILL.md, "Automatic pipeline").
# Shots: print (layer timelapse of the real STL on a PEI sheet), hero (turntable of the finished part),
#        use (product-specific, from the recipe's use_module: build_use(ctx) / animate_use(ctx, f, t)).
# Usage: VENV/bin/python gscene.py RECIPE.json --shot print|hero|use [--frames a-b|x,y] [--samples 12] [--pct 50] [--out DIR]
import bpy, numpy as np, json, math, sys, os, argparse, time, importlib.util, re
from mathutils import Vector, Euler, Matrix
from bpy_extras.object_utils import world_to_camera_view

ap = argparse.ArgumentParser()
ap.add_argument('recipe')
ap.add_argument('--shot', default='print')
ap.add_argument('--frames', default='')
ap.add_argument('--samples', type=int, default=12)
ap.add_argument('--pct', type=int, default=50)
ap.add_argument('--out', default='')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
R = json.load(open(A.recipe))
RD = os.path.dirname(os.path.abspath(A.recipe))
WORK = os.environ.get('WORK_DIR') or os.path.join(RD, 'work'); os.makedirs(WORK, exist_ok=True)
OUT = A.out or os.path.join(WORK, 'frames')
FPS, MM = R.get('fps', 24), 0.001
SH = R['shots']

def ranges(shot):
    v = SH[shot]
    if isinstance(v[0], (int, float)): v = [v]
    return [(int(round(a * FPS)), int(round(b * FPS)) - 1) for a, b in v]

def sm(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def smr(x):
    x = min(max(x, 0.0), 1.0); return x * x * x * (x * (6 * x - 15) + 10)
def lerp(a, b, t): return a + (b - a) * t
def seg(t, a, b): return (t - a) / (b - a)

# ---------------- render setup ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'; cy.samples = A.samples
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 4, 1, 2
try: cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'
except Exception: pass
try: cy.use_light_tree = False
except Exception: pass
cy.transmission_bounces, cy.transparent_max_bounces = 2, 10
cy.caustics_reflective = cy.caustics_refractive = False
cy.blur_glossy = 1.0
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = A.pct
sc.render.fps = FPS
sc.render.use_persistent_data = True
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.45
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
sc.render.image_settings.compression = 15
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('colour mgmt', e)

# ---------------- helpers ----------------
def link(o):
    sc.collection.objects.link(o); return o

def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, m.node_tree, b

def mixrgba(nt):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
    ins = [s for s in n.inputs if s.type == 'RGBA']; out = [s for s in n.outputs if s.type == 'RGBA'][0]
    return n, n.inputs[0], ins[0], ins[1], out

def math_node(nt, op, a=None, b=None):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def aim(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def area_light(name, loc, target, energy, size, color=(1, 1, 1), size_y=None):
    L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.color = color
    if size_y: L.shape = 'RECTANGLE'; L.size = size; L.size_y = size_y
    else: L.size = size
    o = link(bpy.data.objects.new(name, L)); o.location = loc; aim(o, target)
    return o

def world(color, strength=1.0):
    w = bpy.data.worlds.new('W'); sc.world = w
    try: w.use_nodes = True
    except Exception: pass
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength

def box(name, size, loc, m, bevel=0.0, segs=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = segs; md.limit_method = 'ANGLE'
        bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o

def cyl(name, r, depth, loc, m, verts=48, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc)
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
    return o

def emissive(name, color, strength):
    em = bpy.data.materials.new(name)
    try: em.use_nodes = True
    except Exception: pass
    nn = em.node_tree.nodes; nn.remove(nn.get('Principled BSDF'))
    e = nn.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    try: em.cycles.emission_sampling = 'NONE'
    except Exception: pass
    em.node_tree.links.new(e.outputs[0], nn.get('Material Output').inputs[0])
    return em

def bokeh(spots, y=0.5):
    for i, (x, z, s, c) in enumerate(spots):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s, location=(x, y, z), segments=16, ring_count=8)
        bpy.context.active_object.data.materials.append(emissive(f'bokeh{i}', c, 25.0))

def load_stl(path):
    raw = open(path, 'rb').read()
    n = int(np.frombuffer(raw, '<u4', 1, 80)[0]) if len(raw) >= 84 else 0
    if len(raw) == 84 + 50 * n:
        dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        return np.frombuffer(raw, dt, n, 84)['v'].astype(np.float64)
    vs = np.array([list(map(float, m.groups())) for m in re.finditer(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', raw)])
    return vs[: len(vs) // 3 * 3].reshape(-1, 3, 3)

def rotm(deg):
    return np.array(Euler([math.radians(a) for a in deg], 'XYZ').to_matrix())

# ---------------- PLA material (layer lines, optional clip-plane print with solid cap) ----------------
def pla_material(name, color):
    m, nt, b = mat(name, color, 0.34, 0.0)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], sp.inputs[0])
    sn = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Normal'], sn.inputs[0])
    top = math_node(nt, 'GREATER_THAN', sn.outputs['Z'], 0.9)
    bot = math_node(nt, 'LESS_THAN', sn.outputs['Z'], -0.9)
    side = math_node(nt, 'SUBTRACT', 1.0, math_node(nt, 'ADD', top, bot))
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    zz = math_node(nt, 'ADD', sp.outputs['Z'], math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.00003))
    ll = math_node(nt, 'POWER', math_node(nt, 'ABSOLUTE', math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', zz, math.pi / (0.2 * MM)))), 0.55)
    d45 = math_node(nt, 'MULTIPLY', math_node(nt, 'ADD', sp.outputs['X'], sp.outputs['Y']), math.pi / (0.45 * MM * math.sqrt(2)))
    tl = math_node(nt, 'ABSOLUTE', math_node(nt, 'SINE', d45))
    nb = N.new('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = 4000.0; nb.inputs['Detail'].default_value = 3.0
    Lk(tc.outputs['Object'], nb.inputs['Vector'])
    h = math_node(nt, 'MULTIPLY', side, ll)
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', top, math_node(nt, 'MULTIPLY', tl, 0.35)))
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', bot, math_node(nt, 'MULTIPLY', nb.outputs['Fac'], 1.2)))
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.55; bump.inputs['Distance'].default_value = 0.00004
    Lk(h, bump.inputs['Height']); Lk(bump.outputs['Normal'], b.inputs['Normal'])
    Lk(math_node(nt, 'ADD', 0.30, math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', bot, 0.35), math_node(nt, 'MULTIPLY', top, 0.08))), b.inputs['Roughness'])
    # cap shader for the cut face while printing: seen through the clip plane as back faces, lit as a flat top
    cap = N.new('ShaderNodeBsdfPrincipled'); cap.inputs['Roughness'].default_value = 0.42
    up = N.new('ShaderNodeCombineXYZ'); up.inputs['Z'].default_value = 1.0
    Lk(up.outputs[0], cap.inputs['Normal'])
    inf = math_node(nt, 'POWER', math_node(nt, 'ABSOLUTE', math_node(nt, 'SINE', math_node(nt, 'MULTIPLY',
                    math_node(nt, 'SUBTRACT', sp.outputs['X'], sp.outputs['Y']), math.pi / (3.2 * MM)))), 10.0)
    mx, f, ca, cb, out = mixrgba(nt)
    ca.default_value = (color[0] * 0.92, color[1] * 0.92, color[2] * 0.92, 1)
    cb.default_value = (color[0] * 0.25, color[1] * 0.25, color[2] * 0.25, 1)
    Lk(math_node(nt, 'MULTIPLY', inf, 0.85), f); Lk(out, cap.inputs['Base Color'])
    geo = N.new('ShaderNodeNewGeometry')
    m1 = N.new('ShaderNodeMixShader')
    Lk(geo.outputs['Backfacing'], m1.inputs[0]); Lk(b.outputs[0], m1.inputs[1]); Lk(cap.outputs[0], m1.inputs[2])
    cutv = N.new('ShaderNodeValue'); cutv.name = 'cut'; cutv.outputs[0].default_value = 10.0
    tr = N.new('ShaderNodeBsdfTransparent')
    m2 = N.new('ShaderNodeMixShader')
    Lk(math_node(nt, 'GREATER_THAN', sp.outputs['Z'], cutv.outputs[0]), m2.inputs[0])
    Lk(m1.outputs[0], m2.inputs[1]); Lk(tr.outputs[0], m2.inputs[2])
    Lk(m2.outputs[0], N.get('Material Output').inputs['Surface'])
    try: m.blend_method = 'HASHED'
    except Exception: pass
    return m

def part_object(name, T_mm, print_rot, color):
    """Mesh in print orientation: object z = height above the bed, origin at the XY centre of the footprint."""
    T = T_mm.reshape(-1, 3) @ rotm(print_rot).T
    mn, mx = T.min(0), T.max(0)
    T = (T - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])) * MM
    uq, inv = np.unique(np.round(T, 8), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    me = bpy.data.meshes.new(name); me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
    try: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    except Exception:
        for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new(name, me))
    o.data.materials.append(pla_material(name + '_pla', color))
    size = (mx - mn) * MM
    return o, size

def load_parts():
    parts = []
    for i, p in enumerate(R['parts']):
        T = load_stl(os.path.join(RD, p['file']))
        o, size = part_object(f'part{i}', T, p.get('print_rot', [0, 0, 0]), tuple(p.get('color', R.get('color', [0.6, 0.05, 0.05]))))
        parts.append({'obj': o, 'size': size, 'cfg': p})
    return parts

class Ctx: pass
ctx = Ctx()
for k, v in dict(R=R, RD=RD, WORK=WORK, FPS=FPS, MM=MM, sc=sc, link=link, mat=mat, mixrgba=mixrgba, math_node=math_node,
                 aim=aim, area_light=area_light, world=world, box=box, cyl=cyl, emissive=emissive, bokeh=bokeh,
                 load_stl=load_stl, rotm=rotm, part_object=part_object, pla_material=pla_material, sm=sm, smr=smr,
                 lerp=lerp, seg=seg, Vector=Vector, Euler=Euler, Matrix=Matrix, np=np, math=math, bpy=bpy).items():
    setattr(ctx, k, v)
ctx.anchors = {}            # name -> callable returning a world-space Vector, projected to screen per frame
ctx.animate = None          # optional per-frame callback(f, t) run on frame change (mesh deformation etc.)

def use_module():
    spec = importlib.util.spec_from_file_location('usemod', os.path.join(RD, R['use_module']))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

# ---------------- PRINT shot ----------------
def build_print():
    world((0.004, 0.005, 0.007), 1.0)
    parts = load_parts()
    gap = 10 * MM
    total_w = sum(p['size'][0] for p in parts) + gap * (len(parts) - 1)
    x = -total_w / 2
    for p in parts:
        p['obj'].location = (x + p['size'][0] / 2, 0, 0); x += p['size'][0] + gap
    Hmax = max(p['size'][2] for p in parts)
    Dmax = max(p['size'][1] for p in parts)
    cuts = [p['obj'].data.materials[0].node_tree.nodes['cut'].outputs[0] for p in parts]
    # textured PEI sheet on a magnetic bed
    bpy.ops.mesh.primitive_plane_add(size=1); sheet = bpy.context.active_object; sheet.scale = (0.25, 0.21, 1)
    bpy.ops.object.transform_apply(scale=True)
    so = sheet.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.0006; so.offset = -1
    m, nt, b = mat('PEI', (0.40, 0.255, 0.095), 0.46, 0.62)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 1200.0; n1.inputs['Detail'].default_value = 2.0
    Lk(tc.outputs['Object'], n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 55.0
    Lk(tc.outputs['Object'], n2.inputs['Vector'])
    mx, f, ca, cb, out = mixrgba(nt)
    ca.default_value = (0.36, 0.20, 0.05, 1); cb.default_value = (0.62, 0.40, 0.13, 1)
    Lk(math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', n1.outputs['Fac'], 0.7), math_node(nt, 'MULTIPLY', n2.outputs['Fac'], 0.3)), f)
    Lk(out, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.00006
    Lk(n1.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    sheet.data.materials.append(m)
    mag, _, _ = mat('magbed', (0.012, 0.012, 0.013), 0.55)
    box('magbase', (0.27, 0.23, 0.004), (0, 0, -0.0026), mag)
    alu, _, _ = mat('alu_black', (0.012, 0.012, 0.014), 0.32, 0.7)
    for xx in (-0.2, 0.2): box('upright', (0.02, 0.04, 0.45), (xx, 0.13, 0.18), alu, 0.001)
    back, _, _ = mat('backdrop', (0.006, 0.007, 0.009), 0.8)
    box('backdrop', (2.0, 0.01, 1.2), (0, 0.55, 0.3), back)
    bokeh([(-0.25, 0.14, 0.006, (1.0, 0.55, 0.2)), (-0.12, 0.22, 0.004, (1.0, 0.7, 0.35)), (0.06, 0.18, 0.007, (0.3, 0.6, 1.0)),
           (0.22, 0.12, 0.005, (1.0, 0.5, 0.25)), (0.3, 0.26, 0.004, (0.9, 0.8, 0.6)), (-0.32, 0.30, 0.005, (0.4, 0.9, 0.8))])
    # hot end, parked beside the part (smooth-timelapse style), origin = nozzle tip
    head = link(bpy.data.objects.new('head', None))
    brass, _, _ = mat('brass', (0.80, 0.52, 0.22), 0.22, 1.0)
    sock, _, _ = mat('sock', (0.55, 0.55, 0.56), 0.62)
    shroud, _, _ = mat('shroud', (0.018, 0.018, 0.02), 0.42)
    fanm, _, _ = mat('fan', (0.006, 0.006, 0.006), 0.55)
    hp = [cyl('tip', 0.00055, 0.0028, (0, 0, 0.0014), brass, 32, r2=0.0028), cyl('hex', 0.004, 0.003, (0, 0, 0.0043), brass, 6),
          box('sock', (0.021, 0.016, 0.010), (0, 0.002, 0.0105), sock, 0.003),
          box('shroud', (0.050, 0.044, 0.046), (0, 0.006, 0.0375), shroud, 0.006),
          cyl('fan', 0.017, 0.002, (0, -0.0162, 0.039), fanm, 48),
          box('duct_l', (0.007, 0.026, 0.012), (-0.023, -0.001, 0.0125), shroud, 0.0025),
          box('duct_r', (0.007, 0.026, 0.012), (0.023, -0.001, 0.0125), shroud, 0.0025),
          box('rail', (0.6, 0.02, 0.014), (0, 0.036, 0.055), alu, 0.001)]
    hp[4].rotation_euler = (math.radians(90), 0, 0)
    for p in hp: p.parent = head
    area_light('key', (-0.32, -0.34, 0.5), (0, 0, 0.01), 5.5, 0.3, (1.0, 0.93, 0.85))
    area_light('fill', (0.42, -0.28, 0.22), (0, 0, 0.01), 1.2, 0.4, (0.80, 0.88, 1.0))
    area_light('rim', (0.12, 0.42, 0.22), (0, 0, 0.01), 4.0, 0.35, (1.0, 0.95, 0.9), 0.12)
    area_light('top', (0, -0.05, 0.9), (0, 0, 0), 0.5, 1.0)
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    (f0, f1), = ranges('print')
    t0, t1 = f0 / FPS, (f1 + 1) / FPS
    P = R.get('print', {})
    lens = P.get('lens', 50.0)
    hfov, vfov = math.atan(18 * 9 / 16 / lens), math.atan(18 / lens)
    d = max((total_w / 2 * 1.45 + 0.01) / math.tan(hfov), (Hmax * 0.5 * 1.7 + 0.01) / math.tan(vfov), 0.16)
    d *= P.get('dist_mul', 1.0)
    az0, az1 = P.get('az', [-114.0, -76.0]); el0, el1 = P.get('el', [30.0, 22.0])
    ta, tb = t0 + 0.12, t1 - 0.55
    def h_of(t): return Hmax * (0.04 + 0.96 * sm(seg(t, ta, tb))) if t < tb else Hmax + 0.002
    layers_total = int(round(Hmax / (0.2 * MM)))
    meta = {'layers_total': layers_total, 'layer': {}, 'height_mm': round(Hmax / MM, 1)}
    for f in range(f0, f1 + 1):
        t = f / FPS; h = h_of(t); k = seg(t, t0, t1)
        for c in cuts:
            c.default_value = h + 0.00002 if t < tb else 10.0
            c.keyframe_insert('default_value', frame=f)
        park = Vector((total_w / 2 + 0.032, -Dmax * 0.15, min(h, Hmax) + 0.0003))
        head.location = park if t < tb else park + Vector((0.03, 0.08, 0.06)) * smr(seg(t, tb, tb + 0.5))
        head.keyframe_insert('location', frame=f)
        tgt = Vector((0, 0, lerp(Hmax * 0.42, Hmax * 0.5, sm(k))))
        az, el = math.radians(lerp(az0, az1, sm(k))), math.radians(lerp(el0, el1, sm(k)))
        dd = d * lerp(1.04, 0.96, sm(k))
        cam.location = tgt + Vector((dd * math.cos(el) * math.cos(az), dd * math.cos(el) * math.sin(az), dd * math.sin(el)))
        aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = 6.3
        cam.data.dof.focus_distance = (cam.location - tgt).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.dof.keyframe_insert('focus_distance', frame=f)
        meta['layer'][f] = min(layers_total, int(round(min(h, Hmax) / (0.2 * MM))))
    json.dump(meta, open(os.path.join(WORK, 'meta_print.json'), 'w'))
    return [(f0, f1)]

# ---------------- HERO shot (turntable) ----------------
def build_hero():
    Hc = R.get('hero', {})
    bgc = tuple(Hc.get('bg', [0.02, 0.03, 0.05]))
    world(tuple(c * 0.4 for c in bgc), 1.0)
    parts = load_parts()
    gap = 14 * MM
    for p in parts:   # show each part in its hero orientation: R_hero * R_print^-1 keeps the layer lines on the print axis
        Rp = Matrix(rotm(p['cfg'].get('print_rot', [0, 0, 0])).tolist())
        Rh = Matrix(rotm(p['cfg'].get('hero_rot', p['cfg'].get('print_rot', [0, 0, 0]))).tolist())
        p['R'] = (Rh @ Rp.inverted()).to_4x4()
    # bounding sizes in hero orientation
    for p in parts:
        vs = [p['R'] @ v.co for v in p['obj'].data.vertices]
        xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
        p['hb'] = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    total_w = sum(p['hb'][1] - p['hb'][0] for p in parts) + gap * (len(parts) - 1)
    Hmax = max(p['hb'][5] - p['hb'][4] for p in parts)
    piv = []
    x = -total_w / 2
    for p in parts:
        w = p['hb'][1] - p['hb'][0]
        e = link(bpy.data.objects.new('piv_' + p['obj'].name, None))
        e.location = (x + w / 2, 0, -p['hb'][4] + 0.0)
        p['obj'].parent = e
        p['obj'].matrix_parent_inverse = Matrix.Identity(4)
        p['obj'].matrix_basis = Matrix.Translation((-(p['hb'][0] + p['hb'][1]) / 2, -(p['hb'][2] + p['hb'][3]) / 2, 0)) @ p['R']
        p['pivot'] = e; piv.append(e); x += w + gap
    # floor + sweep
    fl, nt, b = mat('floor', bgc, 0.38, 0.0)
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0)); bpy.context.active_object.data.materials.append(fl)
    sw, _, _ = mat('sweep', tuple(c * 0.9 for c in bgc), 0.8)
    box('sweep', (4.0, 0.01, 2.0), (0, 0.9, 1.0), sw)
    acc = tuple(Hc.get('accent', [1.0, 0.75, 0.35]))
    bokeh([(-0.5, 0.25, 0.02, acc), (-0.2, 0.42, 0.014, (1.0, 0.85, 0.6)), (0.25, 0.3, 0.024, acc),
           (0.55, 0.5, 0.016, (1.0, 0.9, 0.7)), (0.05, 0.6, 0.012, acc), (-0.6, 0.6, 0.018, (1.0, 0.9, 0.7))], y=0.85)
    S = max(total_w, Hmax)
    area_light('key', (-0.5 * S - 0.3, -0.6 * S - 0.35, 0.5 * S + 0.45), (0, 0, Hmax / 2), 9.0, 0.45, (1.0, 0.94, 0.86))
    area_light('rim', (0.45 * S + 0.25, 0.35 * S + 0.3, 0.3 * S + 0.25), (0, 0, Hmax / 2), 7.0, 0.3, acc, 0.12)
    area_light('fill', (0.6 * S + 0.3, -0.5 * S - 0.3, 0.12), (0, 0, Hmax / 2), 1.6, 0.5, (0.8, 0.88, 1.0))
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    lens = Hc.get('lens', 60.0)
    hfov, vfov = math.atan(18 * 9 / 16 / lens), math.atan(18 / lens)
    d = max((total_w / 2 * 1.35 + 0.006) / math.tan(hfov), (Hmax / 2 * 1.9 + 0.006) / math.tan(vfov)) * Hc.get('dist_mul', 1.0)
    (f0, f1), = ranges('hero')
    t0, t1 = f0 / FPS, (f1 + 1) / FPS
    spin = Hc.get('spin_deg', 70.0); el = math.radians(Hc.get('el', 16.0)); az = math.radians(Hc.get('az', -90.0))
    if Hc.get('use_module_hooks') and R.get('use_module'):
        mod = use_module()
        if hasattr(mod, 'build_hero'): mod.build_hero(ctx, parts)
    for f in range(f0, f1 + 1):
        t = f / FPS; k = seg(t, t0, t1)
        for e in piv:
            e.rotation_euler = (0, 0, math.radians(Hc.get('rot0', 0.0) + spin * sm(k)))
            e.keyframe_insert('rotation_euler', frame=f)
        tgt = Vector((0, 0, Hmax * 0.48))
        dd = d * lerp(1.06, 0.94, sm(k))
        cam.location = tgt + Vector((dd * math.cos(el) * math.cos(az), dd * math.cos(el) * math.sin(az), dd * math.sin(el)))
        aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = 4.0
        cam.data.dof.focus_distance = (cam.location - tgt).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.dof.keyframe_insert('focus_distance', frame=f)
    ctx.parts = parts
    return [(f0, f1)]

def build_use():
    mod = use_module()
    mod.build_use(ctx)
    return ranges('use')

# ---------------- run ----------------
t_start = time.time()
rngs = {'print': build_print, 'hero': build_hero, 'use': build_use}[A.shot]()
print('build s', round(time.time() - t_start, 1), flush=True)
allf = [f for a, b in rngs for f in range(a, b + 1)]
if A.frames:
    if '-' in A.frames:
        a, b = map(int, A.frames.split('-')); fl = [f for f in range(a, b + 1)]
    else:
        fl = [int(x) for x in A.frames.split(',')]
else:
    fl = allf
if ctx.animate:
    def _h(scene, *a):
        f = scene.frame_current; ctx.animate(f, f / FPS)
    bpy.app.handlers.frame_change_pre.append(_h)
os.makedirs(OUT, exist_ok=True)
proj_path = os.path.join(WORK, f'proj_{A.shot}.json')
proj = json.load(open(proj_path)) if os.path.exists(proj_path) else {}
for f in fl:
    t1 = time.time(); sc.frame_set(f)
    if ctx.animate: ctx.animate(f, f / FPS)
    if ctx.anchors:
        dg = bpy.context.evaluated_depsgraph_get()
        pp = {}
        for name, fn in ctx.anchors.items():
            c = world_to_camera_view(sc, sc.camera, fn())
            pp[name] = [round(c.x * 1080, 1), round((1 - c.y) * 1920, 1)]
        proj[str(f)] = pp
    sc.render.filepath = os.path.join(OUT, f'f_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'frame {f} {time.time() - t1:.1f}s', flush=True)
if ctx.anchors:
    json.dump(proj, open(proj_path, 'w'))
print('done', round(time.time() - t_start, 1))
