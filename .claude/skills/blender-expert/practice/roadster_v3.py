"""Practice 7: roadster v3, dimensions from SSK reference data, with cycle fenders.

Run:
    /root/.venvs/bpy/bin/python roadster_v3.py -- OUT_DIR [--final]

Reference (Mercedes-Benz SSK, from public spec sheets; see references/research.md):
  wheelbase about 2.95 m, length about 4.24 m, width about 1.70 m, height about 1.73 m.
Changes from roadster_blockout.py:
  - wheelbase 2.95 m (axles at x = +-1.475), was 2.5 m
  - body half-width 0.80 m (1.6 m wide), height peak 1.15 m
  - separate cycle fenders over each wheel (standing fenders, not cut arches)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, cylinder, three_point, world_color, camera, render,
                      active, apply_transforms, boolean, apply_all_modifiers)
from qa_mesh import report

import roadster_blockout as rb

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

AXLE_X = 1.475          # half the 2.95 m wheelbase
TRACK_Y = 0.78          # wheel centre, outboard of the body
WHEEL_R = 0.36
TIRE_W = 0.22

# Override the profile for the SSK proportions (rb functions read these globals).
rb.HALF_WIDTH = [(0.0, 0.46), (0.15, 0.74), (0.45, 0.80), (0.75, 0.74), (0.92, 0.62), (1.0, 0.44)]
rb.TOP = [(0.0, 0.78), (0.2, 0.92), (0.36, 1.15), (0.5, 1.06), (0.66, 0.92), (0.85, 0.86), (1.0, 0.80)]


def build_body():
    return rb.build_body()


def build_wheels():
    tires, rims = [], []
    for x in (-AXLE_X, AXLE_X):
        for side in (-1, 1):
            loc = (x, side * TRACK_Y, WHEEL_R)
            t = cylinder(f"Tire_{x}_{side}", WHEEL_R, TIRE_W, location=loc,
                         rotation=(math.radians(90), 0, 0))
            bevel(t, width=0.02, segments=2)
            r = cylinder(f"Rim_{x}_{side}", WHEEL_R * 0.66, TIRE_W * 1.02, location=loc,
                         rotation=(math.radians(90), 0, 0))
            tires.append(t)
            rims.append(r)
    return tires, rims


def build_fenders():
    """Cycle fenders: a ring over each wheel, keeping only the upper half.

    Outer cylinder minus inner cylinder gives a ring. A box removes the lower
    half, leaving the arch. Then the arch is placed outboard of the body.
    """
    fenders = []
    for x in (-AXLE_X, AXLE_X):
        for side in (-1, 1):
            y = side * (TRACK_Y + 0.03)
            outer = cylinder(f"FenderOuter_{x}_{side}", WHEEL_R + 0.09, 0.26,
                             location=(x, y, WHEEL_R),
                             rotation=(math.radians(90), 0, 0))
            inner = cylinder(f"FenderInner_{x}_{side}", WHEEL_R + 0.03, 0.30,
                             location=(x, y, WHEEL_R),
                             rotation=(math.radians(90), 0, 0))
            boolean(outer, inner, op='DIFFERENCE', solver='EXACT')
            active(outer)
            apply_all_modifiers(outer)
            bpy.data.objects.remove(inner, do_unlink=True)

            lower = box(f"FenderCut_{x}_{side}", (0.6, 0.6, 0.6),
                        location=(x, y, WHEEL_R - 0.3 + 0.0))
            boolean(outer, lower, op='DIFFERENCE', solver='EXACT')
            active(outer)
            apply_all_modifiers(outer)
            bpy.data.objects.remove(lower, do_unlink=True)

            bevel(outer, width=0.012, segments=2)
            apply_all_modifiers(outer)
            fenders.append(outer)
    return fenders


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = build_body()
    details = rb.build_details()
    for d in details:
        if d.name == "Grille":
            d.location.x = 1.84
    tires, rims = build_wheels()
    fenders = build_fenders()

    paint = material("Roadster_Clay", (0.85, 0.85, 0.87, 1), roughness=0.5)
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for f in fenders:
        assign(f, paint)
    for d in details:
        assign(d, glass_m if d.name == "Windscreen" else chrome)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, chrome)

    ground = box("Floor", (12, 12, 0.02), location=(0, 0, -0.01))
    assign(ground, material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6))

    for obj in [body] + details + tires + rims + fenders:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.6), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((9.5, -7.6, 3.2), target=(0, 0, 0.6), focal_mm=60)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v3_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v3.blend"))


if __name__ == "__main__":
    main()
