"""The F1 car (practice/f1_w14.py, livery) driving on a highway: a cinematic tracking shot
with engine sound. Built with the blender skill.

Run:
    /root/.venvs/bpy/bin/python highway.py -- OUT_DIR [--frame N] [--final] [--frames A B]
"""
import math
import os
import sys

SKILL = os.environ.get("BLENDER_SKILL", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(SKILL, "practice"))

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "/tmp/highway"
FINAL = "--final" in sys.argv
FRAME = int(sys.argv[sys.argv.index("--frame") + 1]) if "--frame" in sys.argv else None
sys.argv = [sys.argv[0], "--", OUT, "--look", "livery"]   # f1_w14 reads its look from argv

import bpy
from mathutils import Vector
import f1_w14 as car
from blendlib import (new_scene, set_render, box, material, assign, add_mod, cylinder,
                      hide_helper, smooth)
from looks import sky_world, motion_blur
from animation import keyframe
from qa_mesh import report

FPS = 24
SECONDS = 5
N = FPS * SECONDS
SPEED = 75.0                     # m/s, 270 km/h
ROAD_LEN = 900.0


def build_car():
    parts = car.build()
    mats = car.materials()
    for role, objs in parts.items():
        for o in objs:
            if not o.visible_camera:
                continue
            m = mats[role]
            if role == "paint":
                if o is parts["paint"][0]:
                    m = mats["body"]
                elif o.name.startswith(("FW", "RW", "Beam")):
                    m = mats["wings"]
            if role == "tyre" and o.location.y > 0:
                m = mats["tyre_far"]
            assign(o, m)
    return parts


def highway():
    """Three lanes each way, dashed lines, guardrail, concrete median, lamp posts, grass,
    trees. The car drives along -X in the middle lane of the near carriageway (y = 0)."""
    x0 = -ROAD_LEN + 100
    asphalt = material("Asphalt", (0.025, 0.028, 0.032, 1), roughness=0.7)
    car._mat_noise(asphalt, (0.045, 0.048, 0.052, 1), 25)
    asphalt.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.2
    for y0, y1 in ((-5.6, 5.6), (7.4, 18.6)):
        r = box("Road", (ROAD_LEN, y1 - y0, 0.02), (x0 + ROAD_LEN / 2, (y0 + y1) / 2, -0.01))
        assign(r, asphalt)
    white = material("Paint", (0.75, 0.75, 0.72, 1), roughness=0.5)
    for y in (-1.75, 1.75, 11.25, 14.75):            # dashed lane lines: 3 m on, 9 m off
        d = box("Dash", (3.0, 0.15, 0.004), (x0 + 2, y, 0.002))
        add_mod(d, 'ARRAY', 'Dashes', count=int(ROAD_LEN / 12), use_relative_offset=False,
                use_constant_offset=True, constant_offset_displace=(12, 0, 0))
        assign(d, white)
    for y in (-5.3, 5.3, 7.7, 18.3):                 # solid edge lines
        e = box("Edge", (ROAD_LEN, 0.2, 0.004), (x0 + ROAD_LEN / 2, y, 0.002))
        assign(e, white)
    concrete = material("Concrete", (0.5, 0.5, 0.48, 1), roughness=0.85)
    med = box("Median", (ROAD_LEN, 0.6, 0.85), (x0 + ROAD_LEN / 2, 6.5, 0.425))
    assign(med, concrete)
    steel = material("Steel", (0.55, 0.57, 0.6, 1), metallic=0.9, roughness=0.3)
    rail = box("Guardrail", (ROAD_LEN, 0.08, 0.32), (x0 + ROAD_LEN / 2, -6.6, 0.62))
    assign(rail, steel)
    post = box("RailPost", (0.1, 0.1, 0.75), (x0, -6.7, 0.375))
    add_mod(post, 'ARRAY', 'Posts', count=int(ROAD_LEN / 4), use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(4, 0, 0))
    assign(post, steel)
    pole = cylinder("LampPole", 0.09, 10.0, (x0, 6.5, 5.85))
    arm = box("LampArm", (0.12, 5.0, 0.12), (x0, 6.5, 10.7))
    head = box("LampHead", (0.7, 0.3, 0.12), (x0, 4.2, 10.6))
    for o in (pole, arm, head):
        add_mod(o, 'ARRAY', 'Lamps', count=int(ROAD_LEN / 45), use_relative_offset=False,
                use_constant_offset=True, constant_offset_displace=(45, 0, 0))
        assign(o, material("LampGrey", (0.35, 0.36, 0.38, 1), metallic=0.6, roughness=0.4))
    grass = material("Grass", (0.06, 0.12, 0.03, 1), roughness=0.95)
    car._mat_noise(grass, (0.12, 0.17, 0.05, 1), 6)
    for y0, y1 in ((-60, -5.6), (5.6, 7.4), (18.6, 70)):
        g = box("Grass", (ROAD_LEN, y1 - y0, 0.02), (x0 + ROAD_LEN / 2, (y0 + y1) / 2, -0.012))
        assign(g, grass)
    # trees: a cone on a trunk, scattered on both verges (environment.scatter)
    from environment import scatter
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=2.2, depth=7.0, location=(0, 0, 4.5))
    crown = bpy.context.object
    trunk = cylinder("Trunk", 0.25, 1.5, (0, 0, 0.75), vertices=8)
    assign(crown, material("Leaves", (0.03, 0.08, 0.025, 1), roughness=0.9))
    assign(trunk, material("Bark", (0.08, 0.05, 0.03, 1), roughness=0.9))
    bpy.ops.object.select_all(action='DESELECT')
    crown.select_set(True); trunk.select_set(True)
    bpy.context.view_layer.objects.active = crown
    bpy.ops.object.join()
    tree = crown
    tree.name = "Tree"
    for y0, y1, seed in ((-60, -14, 1), (26, 70, 2)):
        plane = box("TreeBed", (ROAD_LEN, y1 - y0, 0.01), (x0 + ROAD_LEN / 2, (y0 + y1) / 2, -0.02))
        assign(plane, grass)
        scatter(plane, tree, density=0.012, seed=seed, scale=(0.7, 1.4), name=f"Trees{seed}")


def rig(parts):
    """Car and camera ride one empty along -X; wheels spin at v/r. Linear keys."""
    r = bpy.data.objects.new("CarRig", None)
    bpy.context.collection.objects.link(r)
    for objs in parts.values():
        for o in objs:
            o.parent = r
    # keys one frame outside the shot: motion blur samples half a frame before frame 1
    keyframe(r, "location", (SPEED / FPS, 0, 0), 0, 'LINEAR')
    keyframe(r, "location", (-SPEED * N / FPS, 0, 0), N + 1, 'LINEAR')
    spin = SPEED / car.TYRE_R / FPS                  # radians per frame
    for o in parts["tyre"] + parts["rim"]:
        keyframe(o, "rotation_euler", (0, spin, 0), 0, 'LINEAR')
        keyframe(o, "rotation_euler", (0, -spin * N, 0), N + 1, 'LINEAR')
    return r


def cinematic_camera(r):
    """One continuous move around the car: low in front of the nose, sweeping along the
    near side, rising behind the rear wing. The camera rides with the car (child of the
    rig), so the road streaks with motion blur while the car stays sharp."""
    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    target.parent = r
    data = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", data)
    bpy.context.collection.objects.link(cam)
    cam.parent = r
    bpy.context.scene.camera = cam
    con = cam.constraints.new('TRACK_TO')
    con.target = target
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    data.sensor_width = 36
    data.dof.use_dof = True
    data.dof.focus_object = target
    data.dof.aperture_fstop = 2.8
    keys = [   # frame, camera (in car space), look-at, lens
        (1, (-5.2, -1.9, 0.38), (-1.2, 0, 0.45), 28),
        (34, (-3.2, -3.6, 0.55), (-0.6, 0, 0.55), 30),
        (70, (0.6, -4.2, 0.9), (0.2, 0, 0.55), 35),
        (100, (4.8, -3.0, 1.5), (0.8, 0, 0.55), 35),
        (N, (8.5, -0.9, 1.9), (1.0, 0, 0.6), 40),
    ]
    for f, loc, tgt, lens in keys:
        keyframe(cam, "location", loc, f, 'BEZIER')
        keyframe(target, "location", tgt, f, 'BEZIER')
        keyframe(cam, "data.lens", lens, f, 'BEZIER')
    return cam


def main():
    new_scene()
    sc = bpy.context.scene
    set_render(1280, 720, samples=40 if FINAL else 16)
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, N
    sc.cycles.use_adaptive_sampling = True
    parts = build_car()
    highway()
    r = rig(parts)
    cinematic_camera(r)
    sky_world(sun_elevation_deg=14, sun_rotation_deg=215, strength=0.09)
    sun = bpy.data.lights.new("Sun", 'SUN')
    sun.energy = 3.5
    sun.color = (1.0, 0.82, 0.62)                      # late afternoon
    sun.angle = math.radians(2)
    so = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(76), 0, math.radians(215))
    motion_blur(True, 0.5)
    report(sc.objects)
    os.makedirs(OUT, exist_ok=True)
    if FRAME is not None:
        sc.frame_set(FRAME)
        sc.render.filepath = os.path.join(OUT, f"test_{FRAME:03d}.png")
        bpy.ops.render.render(write_still=True)
        print("FRAME_OK", sc.render.filepath)
        return
    from animation import render_animation
    render_animation(os.path.join(OUT, "frames"), 1, N, fps=FPS, mp4=True)


if __name__ == "__main__":
    main()
