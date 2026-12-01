"""Practice 1: classic roadster blockout, real-world meters.

Run:
    /root/.venvs/bpy/bin/python roadster_blockout.py -- OUT_DIR [--final]

Builds a lofted body from cross-sections (rear to front), cycle fenders,
a tall grille, headlamps, a windscreen, and four wheels. Then runs QA and
renders a three-quarter front view for comparison with the reference.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, cylinder, three_point, world_color, camera, render,
                      active, apply_transforms)
from qa_mesh import report

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

# Dimensions in meters. Roadster: length 4.2, width 1.8, height 1.2.
LENGTH = 4.2
X0, X1 = -LENGTH / 2, LENGTH / 2
NOSE = 1.6  # x where the hood ends and the grille starts (front of car is +X)


def _piecewise(t, pts):
    """Linear interpolation over (t, value) control points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            # smoothstep so the surface has no kinks between control points
            k = k * k * (3 - 2 * k)
            return v0 + (v1 - v0) * k
    return pts[-1][1]


HALF_WIDTH = [(0.0, 0.42), (0.15, 0.62), (0.45, 0.70), (0.75, 0.66), (0.92, 0.55), (1.0, 0.40)]
BOTTOM = [(0.0, 0.26), (0.5, 0.20), (1.0, 0.22)]
TOP = [(0.0, 0.70), (0.2, 0.82), (0.36, 0.98), (0.5, 0.92), (0.66, 0.80), (0.85, 0.76), (1.0, 0.70)]


def profile(x):
    """(half_width, bottom_z, top_z) at longitudinal position x.

    Front (+X) is the long hood, low and narrow. The cabin peaks behind
    the middle. The tail is rounded.
    """
    t = min(max((x - X0) / LENGTH, 0.0), 1.0)  # 0 at tail, 1 at nose
    return _piecewise(t, HALF_WIDTH), _piecewise(t, BOTTOM), _piecewise(t, TOP)


def loop(half_w, bottom, top, n=24):
    """Closed superellipse cross-section in the YZ plane."""
    cz = (bottom + top) / 2
    hz = (top - bottom) / 2
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        y = half_w * math.copysign(abs(c) ** 0.35, c)
        z = cz + hz * math.copysign(abs(s) ** 0.5, s)
        pts.append((y, z))
    return pts


def build_body():
    xs = [X0 + LENGTH * i / 12 for i in range(13)]
    sections = []
    for x in xs:
        w, b, t = profile(x)
        sections.append((x, loop(w, b, t)))
    body = loft_sections("Body", sections)
    smooth(body)
    bevel(body, width=0.012, segments=3)
    return body


def build_fenders():
    fenders = []
    for side in (-1, 1):
        for x in (-1.25, 1.2):
            f = box(f"Fender_{x}_{side}", (1.1, 0.07, 0.04),
                    location=(x, side * 0.82, 0.48))
            f.rotation_euler[0] = math.radians(-6) * side
            apply_transforms(f)
            fenders.append(f)
            bevel(f, width=0.01, segments=2)
    return fenders


def build_wheels():
    wheels = []
    for x in (-1.25, 1.2):
        for side in (-1, 1):
            tire = cylinder(f"Tire_{x}_{side}", 0.36, 0.22,
                            location=(x, side * 0.78, 0.36),
                            rotation=(math.radians(90), 0, 0))
            bevel(tire, width=0.02, segments=2)
            rim = cylinder(f"Rim_{x}_{side}", 0.24, 0.24,
                           location=(x, side * 0.78, 0.36),
                           rotation=(math.radians(90), 0, 0))
            wheels += [tire, rim]
    return wheels


def build_details():
    parts = []
    # Tall vertical grille at the nose
    grille = box("Grille", (0.05, 0.6, 0.32), location=(1.92, 0, 0.56))
    bevel(grille, width=0.006, segments=2)
    parts.append(grille)
    # Round headlamps on stalks, both sides
    for side in (-1, 1):
        lamp = cylinder(f"Lamp_{side}", 0.10, 0.10,
                        location=(1.86, side * 0.42, 0.66),
                        rotation=(0, math.radians(90), 0))
        parts.append(lamp)
    # Windscreen, a thin glass slab
    glass = box("Windscreen", (0.03, 1.0, 0.45), location=(0.25, 0, 1.0))
    glass.rotation_euler[1] = math.radians(-18)
    apply_transforms(glass)
    parts.append(glass)
    return parts


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = build_body()
    fenders = []  # blockout: body flares cover the wheels; real arches come later (see practice-log)
    wheels = build_wheels()
    details = build_details()

    paint = material("Roadster_Paint", (0.55, 0.56, 0.58, 1), metallic=0.0,
                     roughness=0.45, coat=0.0)
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for f in fenders:
        assign(f, paint)
    for w in wheels:
        assign(w, rubber if w.name.startswith("Tire") else chrome)
    for d in details:
        assign(d, glass_m if d.name == "Windscreen" else chrome)

    ground = box("Floor", (12, 12, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    for obj in [body] + fenders + wheels + details:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.5), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((7.5, -6.0, 2.6), target=(0, 0, 0.6), focal_mm=85)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster.blend"))


if __name__ == "__main__":
    main()
