import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from blendlib import *
from looks import *
new_scene(); set_render(1280, 720, samples=48)
# 1 painted block with worn edges + uneven gloss
a = box("Worn", (1.0, 1.0, 1.0), location=(-1.4, 0, 0.5)); bevel(a, width=0.04, segments=4)
pm = material("PaintWorn", (0.05, 0.12, 0.35, 1), roughness=0.3, coat=0.5)
edge_wear(pm, (0.75, 0.75, 0.78, 1), radius=0.03, amount=0.8); roughness_variation(pm, 10, 0.15)
assign(a, pm)
# 2 carbon panel
b = box("CarbonPanel", (1.0, 0.05, 1.0), location=(0.0, 0, 0.5)); bevel(b, width=0.01)
assign(b, carbon_weave())
# 3 lettering on a curved wall
bpy.ops.mesh.primitive_cylinder_add(radius=0.6, depth=1.0, vertices=96, location=(1.6, 0, 0.5))
cyl = bpy.context.object; cyl.name = "Drum"; smooth(cyl)
assign(cyl, material("Drum", (0.8, 0.8, 0.8, 1), roughness=0.4))
txt = text_decal("BLENDER", cyl, (1.6, -0.75, 0.5), size=0.16, facing='-Y', depth=0.004)
assign(txt, material("Lettering", (0.7, 0.05, 0.05, 1), roughness=0.3))
ys = [ (txt.matrix_world @ v.co).y for v in txt.data.vertices]
print("DECAL y range", round(min(ys), 3), round(max(ys), 3), "(curved onto the drum if > a few mm)")
assign(box("Floor", (12, 12, 0.02), location=(0, 0, -0.01)), material("F", (0.4, 0.4, 0.4, 1)))
sky_world(sun_elevation_deg=30, sun_rotation_deg=200, strength=float(sys.argv[sys.argv.index("--sky")+1]) if "--sky" in sys.argv else 1.0)
bpy.ops.object.light_add(type='SUN', location=(0, 0, 5)); sun = bpy.context.object
sun.data.energy = 0.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
for o in (a, b, cyl, txt): active(o)
camera((0.2, -4.6, 1.6), target=(0.1, 0, 0.5), focal_mm=40)
render((sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/blender_out") + "/looks.png")
