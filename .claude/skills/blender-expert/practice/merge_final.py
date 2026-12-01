"""Practice 9: the reel's hero shot. A complete roadster stacked above a complete F1 car.

Run:
    /root/.venvs/bpy/bin/python merge_final.py -- OUT_DIR [--gap 0.95] [--look clay|studio] [--final]

The reel's first and last frames show a whole classic car floating above a whole
F1 car, both in grey clay, seen from a high three-quarter angle. This build:
  - roadster v5: body, cycle fenders, wire wheels, barred grille, bent windscreen, lamps
  - F1: monocoque with cockpit and halo, lofted sidepods, wings, wheels
  - the roadster is raised by GAP so its wheels clear the F1 halo
Looks:
  clay   - uniform grey clay on a grey backdrop (the reel's modelling-stage look)
  studio - painted materials, dark backdrop, three-point light
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, material, assign, box, three_point,
                      world_color, camera, render, active)
from qa_mesh import report

import roadster_v4 as v4            # also applies the v3 (SSK) profile to roadster_blockout
import roadster_v5 as v5            # wire wheels
import roadster_v3 as v3
import roadster_blockout as rb
import f1_chassis_blockout as f1

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
GAP = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.95
LOOK = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else "clay"


def build_roadster():
    """All roadster v4 parts, returned grouped by material role."""
    body = rb.build_body()
    fenders = v3.build_fenders()
    tires, wheel_metal = v5.build_wire_wheels()
    for d in rb.build_details():
        if d.name in ("Grille", "Windscreen"):
            bpy.data.objects.remove(d, do_unlink=True)
    lamps = [o for o in bpy.context.scene.objects if o.name.startswith("Lamp_")]
    grille = v4.build_grille()
    windscreen = v4.build_windscreen()
    return {"paint": [body] + fenders, "chrome": lamps + grille[1:] + wheel_metal,
            "dark": [grille[0]], "rubber": tires, "glass": [windscreen]}


def build_f1():
    body = f1.monocoque()
    cutter, helmet = f1.cockpit(body)
    halo_parts = f1.halo()
    pods = f1.sidepods()
    fw = f1.front_wing()
    rw = f1.rear_wing()
    tires, rims = f1.wheels()
    return {"paint": [body] + pods, "carbon": fw + rw + halo_parts,
            "rubber": tires, "alu": rims, "helmet": [helmet]}


def materials():
    if LOOK == "clay":
        # Matched to the reel's viewport look: dark grey clay, darker rubber.
        clay = material("Clay", (0.13, 0.135, 0.145, 1), roughness=0.5)
        clay_dark = material("ClayDark", (0.06, 0.06, 0.065, 1), roughness=0.6)
        return {"paint": clay, "chrome": clay, "dark": clay_dark, "rubber": clay_dark,
                "glass": clay, "carbon": clay_dark, "alu": clay, "helmet": clay,
                "f1paint": clay}
    return {
        "paint": material("Roadster_Paint", (0.10, 0.11, 0.13, 1), metallic=0.8,
                          roughness=0.28, coat=1.0, coat_roughness=0.03),
        "chrome": material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1),
        "dark": material("GrilleDark", (0.03, 0.03, 0.035, 1), roughness=0.5),
        "rubber": material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8),
        "glass": material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02,
                          transmission=1.0, ior=1.5),
        "carbon": material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.4),
        "alu": material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.35),
        "helmet": material("Helmet", (0.75, 0.05, 0.05, 1), roughness=0.25, coat=1.0),
        "f1paint": material("F1_Silver", (0.75, 0.76, 0.78, 1), metallic=0.9,
                            roughness=0.22, coat=1.0, coat_roughness=0.03),
    }


def main():
    new_scene()
    set_render(1080, 1350, samples=32 if not FINAL else 256, preview=not FINAL)

    mats = materials()
    road = build_roadster()
    for objs in road.values():
        for o in objs:
            o.location.z += GAP
    car = build_f1()

    for role, objs in road.items():
        for o in objs:
            assign(o, mats[role])
    for role, objs in car.items():
        key = "f1paint" if role == "paint" else role
        for o in objs:
            assign(o, mats[key])

    # The reel's clay stage has no floor: the cars float over a flat viewport-grey
    # background. The studio look keeps a dark floor for contact shadows.
    if LOOK != "clay":
        assign(box("Floor", (300, 300, 0.02), location=(0, 0, -0.01)),
               material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.7))

    for objs in list(road.values()) + list(car.values()):
        for o in objs:
            active(o)

    if LOOK == "clay":
        world_color((0.16, 0.17, 0.20), 1.0)       # the reel's blue-grey viewport tone
        three_point(key=380, fill=180, rim=320, target=(0, 0, 0.9), size=4.0)
    else:
        world_color((0.02, 0.02, 0.025), 1.0)
        three_point(key=1100, fill=250, rim=900, target=(0, 0, 0.9), size=3.0)

    # Steeper, more top-down angle, like the reel's hero frame.
    camera((5.6, -8.0, 5.0), target=(-0.1, 0, 0.9), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    path = os.path.join(OUT, f"merge_final_{LOOK}_gap{GAP:.2f}_{tag}.png")
    render(path)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"merge_final_{LOOK}.blend"))


if __name__ == "__main__":
    main()
