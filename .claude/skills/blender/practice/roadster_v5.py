"""Practice 10: roadster v5. Wire wheels built with an Array modifier.

Run:
    /root/.venvs/bpy/bin/python roadster_v5.py -- OUT_DIR [--final]

Builds on v4 (SSK proportions, cycle fenders, barred grille, bent windscreen).
Change: wire wheels instead of plain disks.
  - tire: a torus (round vintage section), not a cylinder
  - rim: a thin torus; hub: a short cylinder
  - spokes: ONE spoke, then an Array modifier with an object offset. The offset
    object is an empty at the hub, rotated 360/N degrees about the wheel axis.
    That is the standard Blender way to make radial repeats. Two laced sets,
    one offset half a step and shifted to the other side of the hub.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from mathutils import Matrix
from blendlib import (new_scene, set_render, material, assign, box, three_point,
                      world_color, camera, render, active, add_mod, apply_all_modifiers,
                      apply_transforms, smooth)
from qa_mesh import report

import roadster_v4 as v4
import roadster_v3 as v3
import roadster_blockout as rb

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

N_SPOKES = 24          # per laced set; two sets = 48 spokes per wheel
RIM_R = 0.25
HUB_R = 0.055
SPOKE_R = 0.0045


def _torus(name, major, minor, location):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=64, minor_segments=16,
                                     location=location, rotation=(math.radians(90), 0, 0))
    obj = bpy.context.object
    obj.name = name
    apply_transforms(obj)
    smooth(obj)
    return obj


def _spoke_set(name, center, y_hub, y_rim, phase):
    """N spokes from hub to rim: one spoke plus an Array with a rotated empty."""
    cx, cy, cz = center
    length = RIM_R - HUB_R
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=SPOKE_R, depth=1.0,
                                        location=(cx, cy, cz))
    spoke = bpy.context.object
    spoke.name = name
    # Shape the unit cylinder (along Z, centred on the origin) into a spoke that
    # runs from the hub (z = HUB_R) to the rim (z = RIM_R) and leans in Y from
    # y_hub to y_rim, which is what laces the two sets. The object origin stays
    # on the axle, so rotating about it sweeps the spoke around the wheel.
    lean = (y_rim - y_hub) / length
    m = (Matrix.Rotation(phase, 4, 'Y')
         @ Matrix.Translation((0, y_hub, HUB_R))
         @ Matrix(((1, 0, 0, 0), (0, 1, lean, 0), (0, 0, 1, 0), (0, 0, 0, 1)))  # y += lean * z
         @ Matrix.Scale(length, 4, (0, 0, 1))
         @ Matrix.Translation((0, 0, 0.5)))
    spoke.data.transform(m)

    step = bpy.data.objects.new(name + "_Step", None)
    bpy.context.collection.objects.link(step)
    step.location = (cx, cy, cz)
    step.rotation_euler = (0, 2 * math.pi / N_SPOKES, 0)
    add_mod(spoke, 'ARRAY', 'Spokes', count=N_SPOKES, use_relative_offset=False,
            use_object_offset=True, offset_object=step)
    apply_all_modifiers(spoke)
    bpy.data.objects.remove(step, do_unlink=True)
    return spoke


def build_wire_wheels():
    """Returns (tires, metal) lists: tires in rubber, rims/hubs/spokes in chrome."""
    tires, metal = [], []
    for x in (-v3.AXLE_X, v3.AXLE_X):
        for side in (-1, 1):
            c = (x, side * v3.TRACK_Y, v3.WHEEL_R)
            tires.append(_torus(f"Tire_{x}_{side}", v3.WHEEL_R - 0.065, 0.065, c))
            metal.append(_torus(f"Rim_{x}_{side}", RIM_R, 0.014, c))
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=HUB_R, depth=0.12,
                                                location=c, rotation=(math.radians(90), 0, 0))
            hub = bpy.context.object
            hub.name = f"Hub_{x}_{side}"
            apply_transforms(hub)
            metal.append(hub)
            # Two laced sets: hub flange on one side, rim on the other.
            metal.append(_spoke_set(f"SpokesA_{x}_{side}", c, 0.04, -0.01, 0.0))
            metal.append(_spoke_set(f"SpokesB_{x}_{side}", c, -0.04, 0.01,
                                    math.pi / N_SPOKES))
    return tires, metal


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = rb.build_body()
    fenders = v3.build_fenders()
    tires, metal = build_wire_wheels()
    for d in rb.build_details():
        if d.name in ("Grille", "Windscreen"):
            bpy.data.objects.remove(d, do_unlink=True)
    lamps = [o for o in bpy.context.scene.objects if o.name.startswith("Lamp_")]
    grille = v4.build_grille()
    windscreen = v4.build_windscreen()

    paint = material("Roadster_Clay", (0.85, 0.85, 0.87, 1), roughness=0.5)
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    dark = material("GrilleDark", (0.03, 0.03, 0.035, 1), roughness=0.5)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)

    assign(body, paint)
    for f in fenders:
        assign(f, paint)
    for t in tires:
        assign(t, rubber)
    for m in metal + lamps + grille[1:]:
        assign(m, chrome)
    assign(grille[0], dark)
    assign(windscreen, glass_m)
    assign(box("Floor", (60, 60, 0.02), location=(0, 0, -0.01)),
           material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6))

    for obj in [body] + fenders + tires + metal + lamps + grille + [windscreen]:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.6), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    # Low side view: the wheels are what this round is about.
    camera((3.2, -6.4, 1.1), target=(0.4, 0, 0.5), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v5_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v5.blend"))


if __name__ == "__main__":
    main()
