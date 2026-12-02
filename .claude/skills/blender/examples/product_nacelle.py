"""GREEN check for the blender-expert skill: a new object built only from SKILL.md.

Jet-engine nacelle with a fan:
  - body: loft along X, half-width/bottom/top from smooth_curve (PCHIP)
  - intake: boolean cut with transfer_material (dark interior) + hide_helper
  - fan: one blade + radial_array about the X axis (origin on the axis)
  - glossy test material, QA report, hero + close-up renders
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

# Body: 3.2 m long nacelle, round section, fattest a third of the way back.
RADIUS = [(0.0, 0.62), (0.15, 0.70), (0.4, 0.72), (0.8, 0.58), (1.0, 0.42)]
stations = []
for i in range(40):
    t = i / 39
    x = 1.6 - 3.2 * t                      # intake at +X
    r = smooth_curve(t, RADIUS)
    pts = [(r * math.cos(a), 1.0 + r * math.sin(a))
           for a in (2 * math.pi * k / 32 for k in range(32))]
    stations.append((x, pts))
body = loft_sections("Nacelle", stations)
smooth(body)

# Intake: cut a deep round pocket into the front, dark inside.
cutter = cylinder("IntakeCutter", 0.52, 1.2, location=(1.6, 0, 1.0),
                  rotation=(0, math.radians(90), 0))
cutter.data.materials.append(material("Intake", (0.01, 0.01, 0.012, 1), roughness=0.6))
hide_helper(cutter)
boolean(body, cutter, transfer_material=True)

# Fan: one blade with its origin on the engine axis, then radial_array about X.
blade = box("FanBlade", (0.03, 0.12, 0.46), location=(0, 0, 0))
blade.data.transform(Matrix.Translation((0, 0, 0.26)) @ Matrix.Rotation(math.radians(25), 4, 'Z'))
blade.location = (1.2, 0, 1.0)
radial_array(blade, (1.2, 0, 1.0), 18, axis='X')
hub = cylinder("Spinner", 0.12, 0.2, location=(1.25, 0, 1.0), rotation=(0, math.radians(90), 0))

gloss = material("GlossTest", (0.75, 0.76, 0.78, 1), metallic=0.9, roughness=0.18, coat=1.0)
metal = material("Fan", (0.6, 0.6, 0.62, 1), metallic=1.0, roughness=0.3)
assign(body, gloss)
assign(blade, metal)
assign(hub, metal)
for o in (body, blade, hub):
    active(o)

three_point(key=1100, fill=250, rim=900, target=(0, 0, 1.0), size=3.0)
world_color((0.02, 0.02, 0.025), 1.0)

report(bpy.context.scene.objects)
camera((5.0, -4.2, 2.2), target=(0.2, 0, 1.0), focal_mm=45)
render(os.path.join(OUT, "nacelle_hero.png"))
camera((3.4, -0.9, 1.25), target=(1.2, 0, 1.0), focal_mm=40)
render(os.path.join(OUT, "nacelle_closeup.png"))
