# Blender (bpy module) scene for the dino phone-stand short.
# Usage: venv/bin/python scene.py --shot print|desk|avatar [--frames 0-275 | 40,150] [--samples 64] [--pct 100]
import bpy, bmesh, numpy as np, json, math, sys, os, argparse, time
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, '..', 'stl_in', 'dino.stl')
FPS, MM = 24, 0.001
ap = argparse.ArgumentParser()
ap.add_argument('--shot', default='print')
ap.add_argument('--frames', default='')
ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--pct', type=int, default=100)
ap.add_argument('--out', default=os.path.join(HERE, 'frames'))
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

# ---------------- timeline (seconds) ----------------
S1, S2, S3, S4, S5 = (0.0, 2.2), (2.2, 5.9), (5.9, 9.2), (9.2, 13.8), (13.8, 17.6)
TOTAL = int(round(S5[1] * FPS))
PRINT_RANGE = (0, int(round(S3[1] * FPS)) - 1)
DESK_RANGE = (int(round(S4[0] * FPS)), TOTAL - 1)
H_HOOK = 10 * MM
T_POP, T_LAND = 8.15, 11.0

def sm(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def smr(x):
    x = min(max(x, 0.0), 1.0); return x * x * x * (x * (x * 6 - 15) + 10)
def lerp(a, b, t): return a + (b - a) * t
def seg(t, a, b): return (t - a) / (b - a)

# ---------------- data ----------------
loops = [np.array(L) for L in json.load(open(os.path.join(HERE, 'loops.json')))]
BB = json.load(open(os.path.join(HERE, 'bbox.json')))
XC, YC = (BB['x0'] + BB['x1']) / 2, (BB['y0'] + BB['y1']) / 2      # mm, profile centre
PW, PH = BB['x1'] - BB['x0'], BB['y1'] - BB['y0']
POSE = json.load(open(os.path.join(HERE, 'pose.json')))
TH = math.radians(POSE['theta_deg'])
BX, BZ = POSE['B']
U = Vector((-math.sin(TH), 0, math.cos(TH))); NRM = Vector((math.cos(TH), 0, math.sin(TH)))

# ---------------- scene setup ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.samples = A.samples
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.05
cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 3, 1, 2
try:
    cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'
except Exception as e: print('fastgi', e)
try: cy.use_light_tree = False
except Exception: pass
cy.transmission_bounces, cy.transparent_max_bounces = 2, 2
cy.caustics_reflective = cy.caustics_refractive = False
cy.blur_glossy = 1.0
sc.render.resolution_x, sc.render.resolution_y = (1080, 1080) if A.shot == 'avatar' else (1080, 1920)
sc.render.resolution_percentage = A.pct
sc.render.fps = FPS
sc.render.use_persistent_data = True
sc.render.use_motion_blur = A.shot != 'avatar'
sc.render.motion_blur_shutter = 0.45
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '8'
sc.render.image_settings.compression = 15
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print('colour mgmt', e)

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
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m, m.node_tree, b

def mixrgba(nt):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
    ins = [s for s in n.inputs if s.type == 'RGBA']
    out = [s for s in n.outputs if s.type == 'RGBA'][0]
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
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc)
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o

# ---------------- PLA part ----------------
def pla_material(color):
    m, nt, b = mat('PLA', color, 0.34, 0.0)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'], sp.inputs[0])
    sn = N.new('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Normal'], sn.inputs[0])
    top = math_node(nt, 'GREATER_THAN', sn.outputs['Z'], 0.9)
    bot = math_node(nt, 'LESS_THAN', sn.outputs['Z'], -0.9)
    side = math_node(nt, 'SUBTRACT', 1.0, math_node(nt, 'ADD', top, bot))
    # layer lines (0.2 mm) with slight wobble
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    zz = math_node(nt, 'ADD', sp.outputs['Z'], math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.00003))
    ll = math_node(nt, 'POWER', math_node(nt, 'ABSOLUTE', math_node(nt, 'SINE', math_node(nt, 'MULTIPLY', zz, math.pi / (0.2 * MM)))), 0.55)
    # top surface: 45 deg lines (finished) or infill mask (printing)
    d45 = math_node(nt, 'MULTIPLY', math_node(nt, 'ADD', sp.outputs['X'], sp.outputs['Y']), math.pi / (0.45 * MM * math.sqrt(2)))
    tl = math_node(nt, 'ABSOLUTE', math_node(nt, 'SINE', d45))
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    mp.inputs['Scale'].default_value = (1 / (PW * MM), 1 / (PH * MM), 1)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    im = N.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(os.path.join(HERE, 'infill_mask.png'))
    im.image.colorspace_settings.name = 'Non-Color'
    im.interpolation = 'Linear'; im.extension = 'CLIP'
    Lk(mp.outputs['Vector'], im.inputs['Vector'])
    ims = N.new('ShaderNodeSeparateColor'); Lk(im.outputs['Color'], ims.inputs[0])
    plastic = ims.outputs[0]
    pv = N.new('ShaderNodeValue'); pv.name = 'printing'; pv.outputs[0].default_value = 0.0
    top_p = math_node(nt, 'MULTIPLY', top, pv.outputs[0])
    top_d = math_node(nt, 'MULTIPLY', top, math_node(nt, 'SUBTRACT', 1.0, pv.outputs[0]))
    # bottom: textured-PEI imprint
    nb = N.new('ShaderNodeTexNoise'); nb.inputs['Scale'].default_value = 4000.0; nb.inputs['Detail'].default_value = 3.0
    Lk(tc.outputs['Object'], nb.inputs['Vector'])
    h = math_node(nt, 'MULTIPLY', side, ll)
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', top_d, math_node(nt, 'MULTIPLY', tl, 0.35)))
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', top_p, math_node(nt, 'MULTIPLY', plastic, 3.0)))
    h = math_node(nt, 'ADD', h, math_node(nt, 'MULTIPLY', bot, math_node(nt, 'MULTIPLY', nb.outputs['Fac'], 1.2)))
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.00004
    Lk(h, bump.inputs['Height'])
    Lk(bump.outputs['Normal'], b.inputs['Normal'])
    # colour: deep gaps of the infill are dark
    mx, f, ca, cb, out = mixrgba(nt)
    ca.default_value = (*color, 1); cb.default_value = (color[0] * 0.12, color[1] * 0.12, color[2] * 0.12, 1)
    Lk(math_node(nt, 'MULTIPLY', top_p, math_node(nt, 'SUBTRACT', 1.0, plastic)), f)
    Lk(out, b.inputs['Base Color'])
    rgh = math_node(nt, 'ADD', 0.30, math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', bot, 0.35), math_node(nt, 'MULTIPLY', top, 0.08)))
    Lk(rgh, b.inputs['Roughness'])
    return m

def load_part(color):
    raw = open(STL, 'rb').read()
    n = np.frombuffer(raw, '<u4', 1, 80)[0]
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    T = np.frombuffer(raw, dt, n, 84)['v'].astype(np.float64)
    T = (T - np.array([XC, YC, 0.0])) * MM
    v = T.reshape(-1, 3)
    uq, inv = np.unique(np.round(v, 8), axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    me = bpy.data.meshes.new('dino')
    me.from_pydata(uq.tolist(), [], faces.tolist()); me.validate(); me.update()
    try:
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    except Exception as e:
        print('smooth', e)
        for p in me.polygons: p.use_smooth = True
    o = link(bpy.data.objects.new('dino', me))
    o.data.materials.append(pla_material(color))
    return o

GREEN = (0.030, 0.30, 0.075)

# ---------------- printer scene ----------------
def inset_path(L, d):
    L = np.asarray(L, float)
    t = np.roll(L, -1, 0) - np.roll(L, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    nrm = np.c_[-t[:, 1], t[:, 0]]           # left normal = inward for CCW
    return L + nrm * d

def build_print():
    world((0.004, 0.005, 0.007), 1.0)
    part = load_part(GREEN)
    pv = part.data.materials[0].node_tree.nodes['printing'].outputs[0]
    # textured PEI spring-steel sheet
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=4, size=1)
    sheet = bpy.context.active_object; sheet.name = 'sheet'; sheet.scale = (0.25, 0.21, 1)
    bpy.ops.object.transform_apply(scale=True)
    so = sheet.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.0006; so.offset = -1
    bend = sheet.modifiers.new('bend', 'SIMPLE_DEFORM'); bend.deform_method = 'BEND'; bend.deform_axis = 'Y'; bend.angle = 0
    m, nt, b = mat('PEI', (0.40, 0.255, 0.095), 0.46, 0.62)
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mpn = N.new('ShaderNodeMapping')
    mpn.inputs['Scale'].default_value = (0.25, 0.21, 0.0006)
    Lk(tc.outputs['Generated'], mpn.inputs['Vector'])
    n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 5000.0; n1.inputs['Detail'].default_value = 2.0
    Lk(mpn.outputs['Vector'], n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 220.0
    Lk(mpn.outputs['Vector'], n2.inputs['Vector'])
    mx, f, ca, cb, out = mixrgba(nt)
    ca.default_value = (0.36, 0.20, 0.05, 1); cb.default_value = (0.62, 0.40, 0.13, 1)
    Lk(math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', n1.outputs['Fac'], 0.7), math_node(nt, 'MULTIPLY', n2.outputs['Fac'], 0.3)), f)
    Lk(out, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; bp.inputs['Distance'].default_value = 0.00006
    Lk(n1.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    sheet.data.materials.append(m)
    mag, _, _ = mat('magbed', (0.012, 0.012, 0.013), 0.55)
    box('magbase', (0.27, 0.23, 0.004), (0, 0, -0.0006 - 0.002), mag)
    alu, _, _ = mat('alu_black', (0.012, 0.012, 0.014), 0.32, 0.7)
    for x in (-0.2, 0.2):
        box('upright', (0.02, 0.04, 0.45), (x, 0.13, 0.18), alu, 0.001)
    back, _, _ = mat('backdrop', (0.006, 0.007, 0.009), 0.8)
    box('backdrop', (2.0, 0.01, 1.2), (0, 0.55, 0.3), back)
    for i, (x, z, s, c) in enumerate([(-0.25, 0.14, 0.006, (1.0, 0.55, 0.2)), (-0.12, 0.22, 0.004, (1.0, 0.7, 0.35)),
                                      (0.06, 0.18, 0.007, (0.3, 0.6, 1.0)), (0.22, 0.12, 0.005, (1.0, 0.5, 0.25)),
                                      (0.3, 0.26, 0.004, (0.9, 0.8, 0.6)), (-0.32, 0.30, 0.005, (0.4, 0.9, 0.8))]):
        em = bpy.data.materials.new(f'bokeh{i}')
        try: em.use_nodes = True
        except Exception: pass
        nn = em.node_tree.nodes; nn.remove(nn.get('Principled BSDF'))
        e = nn.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = 25.0
        try: em.cycles.emission_sampling = 'NONE'
        except Exception: pass
        em.node_tree.links.new(e.outputs[0], nn.get('Material Output').inputs[0])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s, location=(x, 0.5, z), segments=16, ring_count=8)
        bpy.context.active_object.data.materials.append(em)
    # hot end (origin = nozzle tip)
    head = link(bpy.data.objects.new('head', None))
    brass, _, _ = mat('brass', (0.80, 0.52, 0.22), 0.22, 1.0)
    alum, _, _ = mat('alu', (0.85, 0.85, 0.86), 0.35, 1.0)
    sock, _, _ = mat('sock', (0.55, 0.55, 0.56), 0.62)
    shroud, _, _ = mat('shroud', (0.018, 0.018, 0.02), 0.42)
    fanm, _, _ = mat('fan', (0.006, 0.006, 0.006), 0.55)
    alu = bpy.data.materials['alu_black']
    parts = [cyl('tip', 0.00055, 0.0028, (0, 0, 0.0014), brass, 32, r2=0.0028),
             cyl('hex', 0.004, 0.003, (0, 0, 0.0043), brass, 6),
             box('sock', (0.021, 0.016, 0.010), (0, 0.002, 0.0105), sock, 0.003),
             box('shroud', (0.050, 0.044, 0.046), (0, 0.006, 0.0375), shroud, 0.006),
             cyl('fan', 0.017, 0.002, (0, -0.0162, 0.039), fanm, 48),
             box('duct_l', (0.007, 0.026, 0.012), (-0.023, -0.001, 0.0125), shroud, 0.0025),
             box('duct_r', (0.007, 0.026, 0.012), (0.023, -0.001, 0.0125), shroud, 0.0025),
             box('rail', (0.6, 0.02, 0.014), (0, 0.036, 0.055), alu, 0.001)]
    parts[4].rotation_euler = (math.radians(90), 0, 0)
    for p in parts:
        p.parent = head
    # fresh extrusion bead for the hook shot
    path = inset_path(loops[0], 0.225)
    k0 = int(np.argmin(np.linalg.norm(path - np.array([46.0, 5.6]), axis=1)))
    fwd = np.roll(path, -k0, 0); rev = np.roll(path[::-1], -(len(path) - 1 - k0), 0)
    path = fwd if fwd[3, 0] > fwd[0, 0] else rev
    path = np.vstack([path, path[:1]])
    seglen = np.linalg.norm(np.diff(path, axis=0), axis=1); cum = np.r_[0, np.cumsum(seglen)]
    world_path = (path - np.array([XC, YC])) * MM
    cu = bpy.data.curves.new('bead', 'CURVE'); cu.dimensions = '3D'
    sp_ = cu.splines.new('POLY'); sp_.points.add(len(world_path) - 1)
    for i, (x, y) in enumerate(world_path):
        sp_.points[i].co = (x, y, 0, 1)
    cu.bevel_depth = 0.00023; cu.bevel_resolution = 3
    cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = 'SPLINE'
    bead = link(bpy.data.objects.new('bead', cu)); bead.location = (0, 0, H_HOOK + 0.0001); bead.scale = (1, 1, 0.45)
    bm_, _, _ = mat('bead', GREEN, 0.18); bead.data.materials.append(bm_)
    # lights
    area_light('key', (-0.32, -0.34, 0.5), (0, 0, 0.01), 5.5, 0.3, (1.0, 0.93, 0.85))
    area_light('fill', (0.42, -0.28, 0.22), (0, 0, 0.01), 1.2, 0.4, (0.80, 0.88, 1.0))
    area_light('rim', (0.12, 0.42, 0.22), (0, 0, 0.01), 4.0, 0.35, (1.0, 0.95, 0.9), 0.12)
    area_light('top', (0, -0.05, 0.9), (0, 0, 0), 0.5, 1.0)
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    # ---- animation ----
    rng = np.random.default_rng(7)
    L_TOTAL = cum[-1]
    s0 = 2.0
    def nozzle_s1(t):
        s = s0 + 25.0 * t
        x = np.interp(s, cum, world_path[:, 0]); y = np.interp(s, cum, world_path[:, 1])
        return np.array([x, y]), s
    def h_of(t):
        if t < S2[0] + 0.15: return H_HOOK
        return lerp(H_HOOK, 30 * MM, smr(seg(t, S2[0] + 0.15, S2[1] - 0.45)))
    frames = range(PRINT_RANGE[0], PRINT_RANGE[1] + 1)
    noz = {}
    for f in frames:
        t = f / FPS
        if t < S1[1]:
            p, _ = nozzle_s1(t)
        elif t < S2[1] - 0.4:
            k = sm(seg(t, S1[1], S1[1] + 0.35))
            a = noz[int(round(S1[1] * FPS)) - 1]
            p = np.array([lerp(a[0], 0.075, k), lerp(a[1], 0.085, k)])
        else:
            p = noz[f - 1][:2] if (f - 1) in noz else np.zeros(2)
        noz[f] = np.array([p[0], p[1]])
    # smooth camera target in the hook
    tgt_s1 = {f: noz[f] for f in frames if f / FPS < S1[1] + 0.5}
    ks = sorted(tgt_s1)
    sm_t = {}
    for f in ks:
        w = [tgt_s1[g] for g in range(f - 6, f + 7) if g in tgt_s1]
        sm_t[f] = np.mean(w, axis=0)
    def cam_pose(az, el, d, tgt):
        az, el = math.radians(az), math.radians(el)
        return Vector(tgt) + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
    hook_off = Vector((-0.072, -0.108, 0.072)); d0 = hook_off.length
    az0 = math.degrees(math.atan2(hook_off.y, hook_off.x)); el0 = math.degrees(math.asin(hook_off.z / d0))
    end2 = dict(az=-108.0, el=57.0, d=0.37, lens=52.0)
    end3 = dict(az=-100.0, el=34.0, d=0.30, lens=62.0)
    for f in frames:
        t = f / FPS
        h = h_of(t)
        pv.default_value = 1.0 if h < 29.4 * MM else 0.0
        pv.keyframe_insert('default_value', frame=f)
        # head
        if t < S2[1] - 0.4:
            hz = h + 0.0002 + 0.03 * sm(seg(t, S1[1], S1[1] + 0.35))
            hp = Vector((noz[f][0], noz[f][1], hz))
        else:
            last = Vector((noz[f][0], noz[f][1], 30 * MM + 0.0002))
            k = smr(seg(t, S3[0], S3[0] + 0.7))
            hp = last + Vector((0.03 * k, 0.12 * k, 0.09 * k))
        head.location = hp; head.keyframe_insert('location', frame=f)
        # bead
        bead.hide_render = not (t < S1[1]); bead.keyframe_insert('hide_render', frame=f)
        if t < S1[1]:
            _, s = nozzle_s1(t)
            cu.bevel_factor_start = (s0) / L_TOTAL
            cu.bevel_factor_end = max(s - 0.6, s0 + 0.01) / L_TOTAL
            cu.keyframe_insert('bevel_factor_start', frame=f); cu.keyframe_insert('bevel_factor_end', frame=f)
        # sheet + part (peel)
        lift = 0.03 * smr(seg(t, 7.0, 7.5))
        ang = -math.radians(24) * smr(seg(t, 7.45, 8.05))
        bend.angle = ang; sheet.keyframe_insert('modifiers["bend"].angle', frame=f)
        sheet.location = (0, 0, lift); sheet.keyframe_insert('location', frame=f)
        pop, rot = 0.0, 0.0
        if t >= T_POP:
            u = t - T_POP
            if u < 0.09: pop = 0.0045 * sm(u / 0.09)
            elif u < 0.36: pop = 0.0045 * (1 - sm((u - 0.09) / 0.27))
            elif u < 0.52: pop = 0.0009 * math.sin(math.pi * (u - 0.36) / 0.16)
            rot = math.radians(4.0) * (pop / 0.0045)
        part.location = (0, 0, h - 30 * MM + lift + pop)
        part.rotation_euler = (0, rot, 0)
        part.keyframe_insert('location', frame=f); part.keyframe_insert('rotation_euler', frame=f)
        # camera
        if t < S1[1]:
            tg = Vector((sm_t[f][0], sm_t[f][1], h - 0.002))
            cam.location = tg + hook_off; lens = 78.0; fs = 5.6; tgt = tg
        elif t < S2[1]:
            k = smr(seg(t, S2[0], S2[1] - 0.3))
            tg0 = Vector((sm_t[max(ks)][0], sm_t[max(ks)][1], H_HOOK)) if False else None
            a = sm_t[int(round(S1[1] * FPS)) - 1]
            kt = smr(seg(t, S2[0], S2[0] + 1.3))
            tgt = Vector((lerp(a[0], 0.0, kt), lerp(a[1], 0.004, kt), lerp(H_HOOK, 0.026, kt)))
            cam.location = cam_pose(lerp(az0, end2['az'], k), lerp(el0, end2['el'], k), lerp(d0, end2['d'], k), tgt)
            lens = lerp(78.0, end2['lens'], k); fs = lerp(5.6, 8.0, k)
        else:
            k = smr(seg(t, S3[0], S3[0] + 1.0))
            tgt = Vector((0.0, lerp(0.004, 0.0, k), lerp(0.026, 0.017, k) + lift))
            cam.location = cam_pose(lerp(end2['az'], end3['az'], k), lerp(end2['el'], end3['el'], k), lerp(end2['d'], end3['d'], k), tgt)
            lens = lerp(end2['lens'], end3['lens'], k); fs = lerp(8.0, 4.5, k)
            if T_POP <= t < T_POP + 0.2:        # tiny camera kick on the pop
                cam.location += Vector((0, 0, 0.0012 * math.sin(math.pi * (t - T_POP) / 0.2)))
        aim(cam, tgt)
        cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
        cam.data.dof.keyframe_insert('aperture_fstop', frame=f); cam.data.dof.keyframe_insert('focus_distance', frame=f)
    sc.frame_start, sc.frame_end = PRINT_RANGE
    json.dump({'layer': {f: round(h_of(f / FPS) / (0.2 * MM)) for f in frames}}, open(os.path.join(HERE, 'print_meta.json'), 'w'))

# ---------------- desk scene ----------------
def phone_object():
    W, L, T, R, e = 71.5 * MM, 147 * MM, 7.8 * MM, 9.5 * MM, 1.7 * MM
    bm = bmesh.new()
    pts = []
    for cyy, czz, a0 in [(W / 2 - R, L - R, 0), (-W / 2 + R, L - R, 90), (-W / 2 + R, R, 180), (W / 2 - R, R, 270)]:
        for k in range(12):
            a = math.radians(a0 + 90 * k / 11)
            pts.append((cyy + R * math.cos(a), czz + R * math.sin(a)))
    vs = [bm.verts.new((0.0, y, z)) for y, z in pts]
    fc = bm.faces.new(vs)
    ex = bmesh.ops.extrude_face_region(bm, geom=[fc])
    bmesh.ops.translate(bm, verts=[g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)], vec=(T, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    edges = [ed for ed in bm.edges if abs(ed.verts[0].co.x - ed.verts[1].co.x) < 1e-9]
    bmesh.ops.bevel(bm, geom=edges, offset=e, offset_type='OFFSET', segments=4, profile=0.5, affect='EDGES')
    bm.normal_update()
    uv = bm.loops.layers.uv.new('UV')
    for f in bm.faces:
        nx = f.normal.x
        f.material_index = 2 if nx > 0.99 else (1 if nx < -0.99 else 0)
        f.smooth = abs(nx) < 0.99
        for lp in f.loops:
            lp[uv].uv = ((lp.vert.co.y + W / 2) / W, lp.vert.co.z / L)
    me = bpy.data.meshes.new('phone'); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new('phone', me))
    frame, _, _ = mat('frame', (0.50, 0.51, 0.53), 0.26, 1.0)
    backm, _, _ = mat('back', (0.025, 0.04, 0.085), 0.38, 0.0, **{'Coat Weight': 0.6})
    scr, nt, b = mat('screen', (0.004, 0.004, 0.005), 0.05, 0.0, **{'Coat Weight': 1.0, 'Coat Roughness': 0.03})
    im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(HERE, 'screen.png'))
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UV'
    nt.links.new(uvn.outputs['UV'], im.inputs['Vector'])
    nt.links.new(im.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 2.2
    for m_ in (frame, backm, scr): o.data.materials.append(m_)
    # camera island on the back
    isl, _, _ = mat('island', (0.03, 0.035, 0.05), 0.25, 0.0, **{'Coat Weight': 1.0})
    lensm, _, _ = mat('lensglass', (0.003, 0.003, 0.004), 0.05, 0.0, **{'Coat Weight': 1.0})
    il = box('island', (0.0016, 0.03, 0.03), (-0.0008, W / 2 - 0.02, L - 0.02), isl, 0.0006)
    il.parent = o
    for dy, dz in ((0.007, 0.007), (-0.007, -0.007), (0.007, -0.007)):
        c = cyl('lens', 0.0045, 0.0012, (-0.0018, W / 2 - 0.02 + dy, L - 0.02 + dz), lensm, 32)
        c.rotation_euler = (0, math.radians(90), 0); c.parent = o
    return o

def build_desk():
    world((0.045, 0.05, 0.06), 1.0)
    part = load_part(GREEN)
    part.rotation_euler = (math.radians(90), 0, 0)    # stand it up: z (extrusion) becomes depth
    part.location = (0, 0, YC * MM)                     # profile y=0 on the desk
    # desk (oak) + wall + props
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, 0)); desk = bpy.context.active_object
    m, nt, b = mat('oak', (0.4, 0.25, 0.12), 0.42, 0.0, **{'Coat Weight': 0.25, 'Coat Roughness': 0.15})
    N, Lk = nt.nodes, nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 28.0, 3.0)
    Lk(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = 1.6; wv.inputs['Distortion'].default_value = 13.0
    wv.inputs['Detail'].default_value = 4.0; wv.inputs['Detail Scale'].default_value = 1.4
    Lk(mp.outputs['Vector'], wv.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40.0
    Lk(tc.outputs['Object'], nz.inputs['Vector'])
    mx, f, ca, cb, out = mixrgba(nt)
    ca.default_value = (0.21, 0.11, 0.045, 1); cb.default_value = (0.46, 0.29, 0.14, 1)
    Lk(math_node(nt, 'ADD', math_node(nt, 'MULTIPLY', wv.outputs['Fac'], 0.75), math_node(nt, 'MULTIPLY', nz.outputs['Fac'], 0.25)), f)
    Lk(out, b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12
    Lk(wv.outputs['Fac'], bp.inputs['Height']); Lk(bp.outputs['Normal'], b.inputs['Normal'])
    desk.data.materials.append(m)
    wall, _, _ = mat('wall', (0.52, 0.49, 0.45), 0.95)
    box('wall', (3, 0.02, 2), (0, 0.75, 1.0), wall)
    mug, _, _ = mat('mug', (0.85, 0.83, 0.80), 0.18, 0.0, **{'Coat Weight': 0.5})
    cyl('mug', 0.04, 0.095, (-0.19, 0.32, 0.0475), mug, 64)
    note, _, _ = mat('notebook', (0.03, 0.06, 0.12), 0.6)
    nb = box('notebook', (0.15, 0.21, 0.012), (0.2, 0.36, 0.006), note, 0.002); nb.rotation_euler = (0, 0, math.radians(-12))
    for i, (x, z, s, c) in enumerate([(-0.45, 0.42, 0.008, (1.0, 0.75, 0.4)), (-0.28, 0.48, 0.007, (1.0, 0.8, 0.5)),
                                      (-0.1, 0.45, 0.008, (1.0, 0.72, 0.4)), (0.12, 0.5, 0.007, (1.0, 0.78, 0.45)),
                                      (0.3, 0.44, 0.008, (1.0, 0.74, 0.42)), (0.48, 0.49, 0.007, (1.0, 0.8, 0.5))]):
        em = bpy.data.materials.new(f'bulb{i}')
        try: em.use_nodes = True
        except Exception: pass
        nn = em.node_tree.nodes; nn.remove(nn.get('Principled BSDF'))
        e = nn.new('ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = 30.0
        try: em.cycles.emission_sampling = 'NONE'
        except Exception: pass
        em.node_tree.links.new(e.outputs[0], nn.get('Material Output').inputs[0])
        bpy.ops.mesh.primitive_uv_sphere_add(radius=s, location=(x, 0.72, z), segments=16, ring_count=8)
        bpy.context.active_object.data.materials.append(em)
    area_light('window', (-0.9, -0.45, 0.65), (0, 0, 0.06), 18, 0.9, (1.0, 0.93, 0.84))
    area_light('fill', (0.8, -0.7, 0.35), (0, 0, 0.06), 3.0, 0.6, (0.82, 0.88, 1.0))
    area_light('rim', (0.35, 0.55, 0.45), (0, 0, 0.06), 6.0, 0.4, (1.0, 0.95, 0.9))
    phone = phone_object()
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.data.dof.use_dof = True; cam.data.sensor_width = 36
    B_world = Vector(((BX - XC) * MM, 0.0, BZ * MM))
    def cam_pose(az, el, d, tgt):
        az, el = math.radians(az), math.radians(el)
        return Vector(tgt) + Vector((d * math.cos(el) * math.cos(az), d * math.cos(el) * math.sin(az), d * math.sin(el)))
    anchors = {
        'tail': Vector((((BX + 59.9) / 2 - XC) * MM, -0.015, 5.0 * MM)),
        'back': Vector(((40.0 - XC) * MM, -0.015, 38.3 * MM)),
        'B': B_world + Vector((0, -0.0362, 0)),
        'vert': B_world + Vector((0, -0.0362, 0.075)),
        'axis': B_world + Vector((0, -0.0362, 0)) + U * 0.075,
        'screen': B_world + NRM * 7.8 * MM + U * 0.075,
    }
    frames = range(DESK_RANGE[0], DESK_RANGE[1] + 1)
    t_d0 = T_LAND - 0.55
    for f in frames:
        t = f / FPS
        # phone drop along its own axis, tiny bounce and settle
        if t < t_d0 - 0.1:
            D, dth = 0.6, 0.0
        elif t < T_LAND:
            s = sm(seg(t, t_d0 - 0.1, T_LAND)) if t < t_d0 else seg(t, t_d0, T_LAND)
            D = 0.17 * (1 - min(max(seg(t, t_d0, T_LAND), 0), 1) ** 2) if t >= t_d0 else 0.17 + 0.4 * (1 - sm(seg(t, t_d0 - 0.1, t_d0)))
            dth = 0.0
        else:
            u = t - T_LAND
            D = 0.0016 * math.sin(math.pi * u / 0.11) if u < 0.11 else 0.0
            dth = -math.radians(1.6) * math.sin(math.pi * u / 0.22) * math.exp(-u * 6) if u < 0.44 else 0.0
        phone.location = B_world + U * D
        phone.rotation_euler = (0, -(TH + dth), 0)
        phone.keyframe_insert('location', frame=f); phone.keyframe_insert('rotation_euler', frame=f)
        # camera
        if t < S4[1]:
            k = sm(seg(t, S4[0], S4[1]))
            tgt = Vector((0.008, 0.0, 0.031))
            cam.location = cam_pose(-90.0 + 4 * k, lerp(9.0, 11.0, k), lerp(0.45, 0.42, k), tgt)
            lens, fs = 50.0, 6.3
        else:
            k = smr(seg(t, S5[0], S5[1] - 0.2))
            tgt = Vector((lerp(0.008, 0.012, k) - 0.0118 * k, -0.0092 * k, lerp(0.031, 0.036, k)))
            cam.location = cam_pose(lerp(-86.0, -52.0, k), lerp(11.0, 16.0, k), lerp(0.42, 0.48, k), tgt)
            lens, fs = lerp(50.0, 55.0, k), lerp(6.3, 5.0, k)
        aim(cam, tgt)
        cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
        cam.data.keyframe_insert('lens', frame=f)
        cam.data.dof.keyframe_insert('aperture_fstop', frame=f); cam.data.dof.keyframe_insert('focus_distance', frame=f)
    sc.frame_start, sc.frame_end = DESK_RANGE
    proj = {}
    for f in frames:
        sc.frame_set(f)
        proj[f] = {}
        for k, p in anchors.items():
            v = world_to_camera_view(sc, cam, p)
            proj[f][k] = [round(v.x * 1080, 2), round((1 - v.y) * 1920, 2)]
    json.dump({'proj': proj, 'theta_deg': POSE['theta_deg']}, open(os.path.join(HERE, 'desk_meta.json'), 'w'))

def build_avatar():
    world((0.9, 0.5, 0.0), 0.35)
    part = load_part(GREEN)
    part.rotation_euler = (math.radians(90), 0, math.radians(-28))
    part.location = (0, 0, YC * MM)
    bpy.ops.mesh.primitive_plane_add(size=4); fl = bpy.context.active_object
    m, _, _ = mat('sweep', (0.9, 0.48, 0.0), 0.75); fl.data.materials.append(m)
    box('wall', (4, 0.02, 3), (0, 0.5, 1.5), m)
    area_light('key', (-0.5, -0.6, 0.6), (0, 0, 0.04), 6, 0.8, (1, 0.97, 0.92))
    area_light('rim', (0.4, 0.4, 0.4), (0, 0, 0.04), 5, 0.4)
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    cam.location = (0.012, -0.215, 0.062); aim(cam, (0.0, 0, 0.037)); cam.data.lens = 60
    sc.frame_start = sc.frame_end = 0

# ---------------- run ----------------
t0 = time.time()
{'print': build_print, 'desk': build_desk, 'avatar': build_avatar}[A.shot]()
print('build s', round(time.time() - t0, 1))
os.makedirs(A.out, exist_ok=True)
if A.frames:
    if '-' in A.frames:
        a, b = map(int, A.frames.split('-')); fl = list(range(a, b + 1))
    else:
        fl = [int(x) for x in A.frames.split(',')]
else:
    fl = list(range(sc.frame_start, sc.frame_end + 1))
contiguous = fl == list(range(fl[0], fl[-1] + 1)) and len(fl) > 3
if contiguous:
    sc.frame_start, sc.frame_end = fl[0], fl[-1]
    sc.render.filepath = os.path.join(A.out, 'f_####')
    bpy.ops.render.render(animation=True)
else:
    for f in fl:
        t1 = time.time(); sc.frame_set(f)
        sc.render.filepath = os.path.join(A.out, f'f_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print(f'frame {f} {time.time() - t1:.1f}s', flush=True)
print('done', round(time.time() - t0, 1))
