"""GREEN check #2 for blender-expert: a go-kart built only from SKILL.md techniques.

  - body: loft with smooth_curve profiles; side bulges integrated into the loop
    (low points pushed out by a PCHIP width curve, fading above an edge height)
  - wheels: tyre ring (cylinder minus rim opening), bevelled shoulders, recessed
    rim, 6 spokes via radial_array
  - spoiler: densify, Simple Deform BEND, then tilt; MEASURE tips > centre
  - reflection cards; glossy test material; QA
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from mathutils import Matrix
from blendlib import *
from qa_mesh import report

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp"
os.makedirs(OUT, exist_ok=True)
new_scene()
set_render(960, 540, samples=32)

# Body, 1.8 m long, with integrated side bulges.
HW = [(-0.9, 0.18), (-0.5, 0.26), (0.2, 0.24), (0.9, 0.10)]
TOP = [(-0.9, 0.30), (-0.3, 0.36), (0.4, 0.30), (0.9, 0.22)]
BULGE = [(-0.9, 0.0), (-0.6, 0.16), (0.1, 0.18), (0.6, 0.0), (0.9, 0.0)]
stations = []
for i in range(40):
    x = -0.9 + 1.8 * i / 39
    hw, top, extra = smooth_curve(x, HW), smooth_curve(x, TOP), smooth_curve(x, BULGE)
    pts = []
    for k in range(32):
        a = 2 * math.pi * k / 32
        c, s = math.cos(a), math.sin(a)
        y = hw * math.copysign(abs(c) ** 0.4, c)
        z = (0.08 + top) / 2 + (top - 0.08) / 2 * math.copysign(abs(s) ** 0.5, s)
        lo, hi = 0.16, 0.24                       # bulge fades between these heights
        w = 1.0 if z <= lo else 0.0 if z >= hi else 1 - ((z - lo) / (hi - lo)) ** 2 * (3 - 2 * (z - lo) / (hi - lo))
        pts.append((y + math.copysign(extra * w, y) if abs(y) > 1e-6 else y, z))
    stations.append((x, pts))
body = loft_sections("KartBody", stations)
smooth(body)
subsurf(body, levels=1, render_levels=2)

# Wheels: tyre ring + recessed rim + 6 spokes.
metal, tyres = [], []
for x in (-0.6, 0.6):
    for side in (-1, 1):
        loc, rot, R, W = (x, side * 0.55, 0.14), (math.radians(90), 0, 0), 0.14, 0.14
        tyre = cylinder(f"Tyre_{x}_{side}", R, W, loc, rot, vertices=48)
        hole = cylinder(f"Hole_{x}_{side}", R * 0.6, W + 0.1, loc, rot, vertices=48)
        boolean(tyre, hole); apply_all_modifiers(tyre)
        bpy.data.objects.remove(hole, do_unlink=True)
        bevel(tyre, width=0.02, segments=3); smooth(tyre)
        rim = cylinder(f"Rim_{x}_{side}", R * 0.6 + 0.002, W - 0.04, loc, rot, vertices=48)
        spoke = box(f"Spokes_{x}_{side}", (0.02, 0.01, 1.0))
        spoke.data.transform(Matrix.Translation((0, side * (W / 2 - 0.015), 0.03 + 0.025))
                             @ Matrix.Scale(0.05, 4, (0, 0, 1)))
        spoke.location = loc
        radial_array(spoke, loc, 6, axis='Y')
        tyres.append(tyre); metal += [rim, spoke]

# Spoiler: densify, bend, measure, then tilt.
sp = box("Spoiler", (0.18, 1.0, 0.015), location=(-0.95, 0, 0.55))
densify(sp, levels=4)
add_mod(sp, 'SIMPLE_DEFORM', 'Bend', deform_method='BEND', angle=math.radians(12), deform_axis='X')
apply_all_modifiers(sp)
vs = [sp.matrix_world @ v.co for v in sp.data.vertices]
centre = max(v.z for v in vs if abs(v.y) < 0.05)
tips = max(v.z for v in vs if abs(v.y) > 0.45)
print(f"MEASURE spoiler centre={centre:.3f} tips={tips:.3f} tips_up={tips > centre}")
sp.rotation_euler[1] = math.radians(-10)
apply_transforms(sp)

assign(body, material("Gloss", (0.6, 0.05, 0.05, 1), metallic=0.8, roughness=0.18, coat=1.0))
assign(sp, material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.35))
for t in tyres: assign(t, material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8))
for m in metal: assign(m, material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.25))
for o in [body, sp] + tyres + metal: active(o)

three_point(key=600, fill=150, rim=500, target=(0, 0, 0.25), size=2.0)
world_color((0.02, 0.02, 0.025), 1.0)
reflection_card("CardTop", (3, 1.2), (0, 0, 2.5), target=(0, 0, 0))
reflection_card("CardSide", (3, 1.0), (0, -2.5, 1.0), target=(0, 0, 0.2), strength=3.0)
report(bpy.context.scene.objects)
camera((2.4, -2.6, 1.3), target=(0, 0, 0.22), focal_mm=45)
render(os.path.join(OUT, "kart.png"))
