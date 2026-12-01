"""Practice 9: the reel's hero shot. A complete roadster stacked above a complete F1 car.

Run:
    /root/.venvs/bpy/bin/python merge_final.py -- OUT_DIR [--gap 0.95] [--look clay|studio] [--final]

The reel's first and last frames show a whole classic car floating above a whole
F1 car, both in grey clay, seen from a high three-quarter angle. This build:
  - roadster v8: body, leather cockpit and roll, pontoon fenders, wire wheels, hood ribs,
    louvres, door lines, split V windscreen, headlamps, fog lamps
  - F1: monocoque with integrated sidepods, floor, cockpit, halo, airbox, mirrors,
    suspension, curved front wing, spoked wheels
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
import roadster_v6 as v6            # leather cockpit, running boards
import roadster_v7 as v7            # pontoon fenders, framed windscreen
import roadster_v8 as v8            # detail pass: ribs, louvres, door lines, V screen
import roadster_v3 as v3
import roadster_blockout as rb
import f1_chassis_blockout as f1

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
GAP = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.95
LOOK = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else "clay"
SETBACK = float(sys.argv[sys.argv.index("--setback") + 1]) if "--setback" in sys.argv else 1.4


def build_roadster():
    """The whole roadster v6 (leather cockpit, running boards, wire wheels...),
    grouped by material role."""
    return v8.build_roadster_v8()


def build_f1():
    body = f1.monocoque()
    cutter, cockpit_parts = f1.cockpit(body)
    halo_parts = f1.halo()
    pods = f1.sidepods()
    fw = f1.front_wing()
    rw = f1.rear_wing()
    tires, rims = f1.wheels()
    det = f1.f1_details()
    return {"paint": [body] + pods + det["paint"], "carbon": fw + rw + halo_parts + det["carbon"],
            "dark": det["dark"],
            "rubber": tires, "alu": rims, "cockpit": cockpit_parts}


def materials():
    if LOOK == "clay":
        # Matched to the reel's viewport look: dark grey clay, darker rubber.
        clay = material("Clay", (0.13, 0.135, 0.145, 1), roughness=0.5)
        clay_dark = material("ClayDark", (0.06, 0.06, 0.065, 1), roughness=0.6)
        return {"paint": clay, "chrome": clay, "dark": clay_dark, "rubber": clay_dark,
                "glass": clay, "carbon": clay_dark, "alu": clay, "helmet": clay,
                "f1paint": clay,
                # The reel keeps the tan interior even at the grey clay stage.
                "leather": v6.leather(), "seam": v6.leather_seam()}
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
        "leather": v6.leather(), "seam": v6.leather_seam(),
        "f1paint": material("F1_Silver", (0.75, 0.76, 0.78, 1), metallic=0.9,
                            roughness=0.22, coat=1.0, coat_roughness=0.03),
    }


def main():
    new_scene()
    set_render(1080, 1350, samples=32 if not FINAL else 256, preview=not FINAL)

    mats = materials()
    road = build_roadster()
    # As in the reel, the classic car is both higher and set back (away from the
    # camera, +Y). The setback separates the two cars in the frame even from a
    # high camera that shows the interior.
    for objs in road.values():
        for o in objs:
            o.location.z += GAP
            o.location.y += SETBACK
    car = build_f1()

    for role, objs in road.items():
        for o in objs:
            assign(o, mats[role])
    for role, objs in car.items():
        if role == "cockpit":
            f1.assign_cockpit(objs, clay=mats["paint"] if LOOK == "clay" else None)
            continue
        key = "f1paint" if role == "paint" else role
        for o in objs:
            assign(o, mats[key])

    # The reel's clay stage has no floor: the cars float over a flat viewport-grey
    # background. The studio look keeps a dark floor for contact shadows.
    if LOOK != "clay":
        assign(box("Floor", (300, 300, 0.02), location=(0, 0, -0.01)),
               material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.7))

    for objs in list(road.values()) + [v for k, v in car.items() if k != "cockpit"] \
            + list(car["cockpit"].values()):
        for o in objs:
            active(o)

    if LOOK == "clay":
        world_color((0.16, 0.17, 0.20), 1.0)       # the reel's blue-grey viewport tone
        three_point(key=380, fill=180, rim=320, target=(0, 0, 0.9), size=4.0)
    else:
        world_color((0.02, 0.02, 0.025), 1.0)
        three_point(key=1100, fill=250, rim=900, target=(0, 0, 0.9), size=3.0)
        # Reflection cards: invisible to the camera, give paint and glass something to show.
        from blendlib import reflection_card
        reflection_card("CardTop", (9, 3), (0, 0.5, 6.0), target=(0, 0.5, 0))
        reflection_card("CardSide", (8, 2.5), (0.5, -6.0, 3.0), target=(0, 0, 0.8), strength=3.0)

    # Steeper, more top-down angle, like the reel's hero frame.
    camera((5.4, -7.6, 6.4), target=(-0.1, 0.6, 1.0), focal_mm=58)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    path = os.path.join(OUT, f"merge_final_{LOOK}_gap{GAP:.2f}_{tag}.png")
    render(path)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"merge_final_{LOOK}.blend"))


if __name__ == "__main__":
    main()
