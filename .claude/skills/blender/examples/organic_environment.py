import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from blendlib import *
from organic import skin_body
from environment import terrain, scatter, instance_count
new_scene(); set_render(1280, 720, samples=32)
# 1. A quadruped from a skeleton (organic domain).
V = [(0, 0, 0.55), (0.35, 0, 0.58), (-0.35, 0, 0.55),          # 0 chest, 1 neck base, 2 hips
     (0.55, 0, 0.78), (0.72, 0, 0.80),                          # 3 neck, 4 head
     (0.85, 0, 0.74),                                           # 5 snout
     (-0.62, 0, 0.66),                                          # 6 tail
     (0.25, 0.12, 0.30), (0.25, 0.12, 0.02), (0.25, -0.12, 0.30), (0.25, -0.12, 0.02),   # front legs
     (-0.30, 0.12, 0.30), (-0.30, 0.12, 0.02), (-0.30, -0.12, 0.30), (-0.30, -0.12, 0.02)]  # hind legs
E = [(0, 1), (0, 2), (1, 3), (3, 4), (4, 5), (2, 6),
     (1, 7), (7, 8), (1, 9), (9, 10), (2, 11), (11, 12), (2, 13), (13, 14)]
R = [0.17, 0.14, 0.16, 0.08, 0.11, 0.05, 0.03, 0.06, 0.045, 0.06, 0.045, 0.07, 0.05, 0.07, 0.05]
dog = skin_body("Dog", V, E, R, root=0, subdiv=2)
dog.location = (0, 0, 0)
assign(dog, material("Fur", (0.45, 0.30, 0.18, 1), roughness=0.8))
deps = bpy.context.evaluated_depsgraph_get()
ev = dog.evaluated_get(deps).to_mesh()
zs = [v.co.z for v in ev.vertices]
print(f"ORGANIC dog: verts {len(ev.vertices)}, height {max(zs) - min(zs):.2f} m, lowest z {min(zs):.3f}")
# 2. Terrain + scattered rocks (environment domain), away from the dog.
ground = terrain("Ground", size=30, height=1.2, noise_scale=0.6)
ground.location = (0, 0, -0.6)
assign(ground, material("Grass", (0.12, 0.22, 0.08, 1), roughness=0.95))
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.25, location=(0, 0, 0))
rock = bpy.context.object; rock.name = "Rock"; rock.scale = (1.3, 1.0, 0.7)
assign(rock, material("Stone", (0.35, 0.34, 0.33, 1), roughness=0.9))
# (scatter moved below, after the dog's spot is known)
n = 0
print(f"ENV scatter: {n} rocks on {30*30} m2 (density 0.15 -> about {int(0.15*900)} expected)")
best = None
for sx, sy in [(0, 0), (2, 1), (-2, 2), (3, -2), (-3, -1), (1, 3), (-1, -3), (4, 2)]:
    dog.location = (sx, sy, 0)
    bpy.context.view_layer.update()
    feet = [(sx + 0.25, sy + 0.12), (sx + 0.25, sy - 0.12), (sx - 0.30, sy + 0.12), (sx - 0.30, sy - 0.12)]
    zs_ = [h[2] for h in surface_points(ground, [(x, y, 5) for x, y in feet], mode='DOWN')]
    sp = max(zs_) - min(zs_)
    if best is None or sp < best[0]:
        best = (sp, sx, sy)
print(f"SPOT flattest of 8 spots: ({best[1]}, {best[2]}), spread {best[0]:.3f} m")
dog.location = (best[1], best[2], 0)
bpy.context.view_layer.update()
gap, spread = place_on_surface(dog, ground)
deps = bpy.context.evaluated_depsgraph_get()
low = min((dog.matrix_world @ v.co).z for v in dog.evaluated_get(deps).to_mesh().vertices)
under = surface_points(ground, [(best[1] + 0.25, best[2] + 0.12, 5), (best[1] - 0.30, best[2] - 0.12, 5)], mode='DOWN')
print(f"PLACE moved {gap:.3f} m, spread under the feet {spread:.3f} m; lowest z {low:.3f}, "
      f"ground under two paws {under[0][2]:.3f} / {under[1][2]:.3f}")
scatter(ground, rock, density=0.15, seed=4, scale=(0.5, 1.6), clear=[(best[1], best[2], 1.2)])
n = instance_count(ground)
deps = bpy.context.evaluated_depsgraph_get()
near = [i for i in deps.object_instances if i.is_instance and i.parent and i.parent.original == ground
        and ((i.matrix_world.translation.x - best[1]) ** 2 + (i.matrix_world.translation.y - best[2]) ** 2) ** 0.5 < 1.2]
print(f"CLEAR rocks within 1.2 m of the dog: {len(near)} (of {n} total)")
from looks import sky_world
sky_world(sun_elevation_deg=25, sun_rotation_deg=210)
active(dog)
camera((best[1] + 3.2, best[2] - 3.4, dog.location.z + 1.6), target=(best[1], best[2], dog.location.z + 0.4), focal_mm=35)
render((sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/blender_out") + "/organic_env.png")
