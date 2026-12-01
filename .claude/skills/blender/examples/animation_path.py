import math
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from mathutils import Vector
from blendlib import *
from animation import animate_along_path, render_animation, keyframe
new_scene(); set_render(480, 270, samples=8)
# Any object along any path: an arrow-like box along a closed loop with a hill.
obj = box("Mover", (0.6, 0.25, 0.2), location=(0, 0, 0))
assign(obj, material("M", (0.8, 0.2, 0.1, 1), roughness=0.4))
R = 3.0
pts = [(R * math.cos(a), R * math.sin(a), 0.3 + 0.8 * max(0, math.sin(a))) for a in
       (2 * math.pi * k / 12 for k in range(12))]
animate_along_path(obj, pts, start=1, end=24, closed=True, follow=True, forward='FORWARD_X')
scene = bpy.context.scene
samples = []
for f in (1, 7, 13, 19):
    scene.frame_set(f)
    p = obj.matrix_world.translation.copy()
    fwd = obj.matrix_world.to_3x3() @ Vector((1, 0, 0))
    samples.append((f, p, fwd))
    print(f"FRAME {f}: pos ({p.x:.2f}, {p.y:.2f}, {p.z:.2f}) radius {Vector((p.x, p.y)).length:.2f}")
# Measure: it moves, stays near the loop radius, and faces along the path (tangent).
moved = (samples[0][1] - samples[2][1]).length
radial_ok = all(abs(Vector((p.x, p.y)).length - R) < 0.6 for _, p, _ in samples)
tangent_ok = all(abs(Vector((p.x, p.y)).normalized().dot(Vector((d.x, d.y)).normalized())) < 0.35
                 for _, p, d in samples)
print("MEASURE moved", round(moved, 2), "| on loop", radial_ok, "| faces along path", tangent_ok)
keyframe(obj, "scale", (1, 1, 1), 1); keyframe(obj, "scale", (1.5, 1.5, 1.5), 24)
scene.frame_set(24); print("KEYFRAME scale at 24", tuple(round(v, 2) for v in obj.scale))
three_point(target=(0, 0, 0.5)); world_color((0.05, 0.05, 0.06))
assign(box("Floor", (12, 12, 0.02), location=(0, 0, -0.01)), material("F", (0.3, 0.3, 0.3, 1)))
camera((7, -7, 6), target=(0, 0, 0.3), focal_mm=35)
render_animation((sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/blender_out") + "/anim", start=1, end=8, fps=12)
