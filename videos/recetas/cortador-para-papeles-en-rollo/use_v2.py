# Version 2 of the cutter use shot (9/12): payoff first. One satisfying, continuous cut seen along the roll,
# the cut sheet lifts away, then a macro on the blade, then a wide closing pass that loops.
# Reuses the geometry and materials of use.py; only the motion and the camera change.
import importlib.util, os, math
from mathutils import Vector

_spec = importlib.util.spec_from_file_location('cut_use_v1', os.path.join(os.path.dirname(__file__), 'use.py'))
V1 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(V1)

def sm(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

A1, A2 = 0.0, 3.0        # pass 1: full-width cut, camera looks along the roll
B1, B2 = 3.0, 5.2        # macro on the blade (second pass, slower)
C1, C2 = 5.2, 8.0        # wide closing pass, loops into pass 1

def xc_of(t):
    if t < B1:  return -0.25 + 0.50 * sm((t - A1 + 0.15) / (A2 - A1 - 0.15))
    if t < C1:  return -0.12 + 0.20 * ((t - B1) / (B2 - B1))
    return -0.25 + 0.50 * sm((t - C1) / 1.9)

def pull_of(t):
    if t < B1:  return 0.09 * sm((t - 2.35) / 0.65)
    if t < C1:  return 0.0
    return 0.09 * sm((t - 7.0) / 0.7)

V1.xc_of = xc_of
V1.pull_of = pull_of

def build_use(ctx):
    V1.build_use(ctx)
    base_anim = ctx.animate
    cam = ctx.sc.camera
    def animate(f, t):
        base_anim(f, t)
        xc = xc_of(t)
        pull = pull_of(t)
        if t < B1:          # 3/4 front, following the sleeve: the slit opens behind the blade
            k = sm(t / A2)
            tgt = Vector((0.6 * xc - 0.02, 0.01 + 0.3 * pull, 0.05))
            cam.location = tgt + Vector((-0.16, -0.27, 0.17)) * (0.92 + 0.08 * k); lens, fs = 40.0, 5.0
        elif t < C1:        # close-up: blade in the slot (the shot that read well in v1)
            k = (t - B1) / (B2 - B1)
            tgt = Vector((xc - 0.048, -0.008, 0.074))
            cam.location = tgt + Vector((-0.09, -0.15, 0.07)) * (1.0 - 0.1 * k); lens, fs = 50.0, 5.0
        else:               # wide: whole straight edge, then the sheet lifts away
            k = sm((t - C1) / (C2 - C1))
            tgt = Vector((0.5 * xc - 0.02, 0.01 + 0.3 * pull, 0.06))
            cam.location = tgt + Vector((-0.18, -0.30, 0.16)) * (1.0 + 0.12 * k); lens, fs = 40.0, 4.5
        ctx.aim(cam, tgt); cam.data.lens = lens; cam.data.dof.aperture_fstop = fs
        cam.data.dof.focus_distance = (cam.location - tgt).length
    ctx.animate = animate
    ctx.anchors['blade'] = lambda: Vector((xc_of(ctx.sc.frame_current / ctx.FPS) + V1.BLADE_OFF, V1.Y_CUT, V1.Z_CUT))
