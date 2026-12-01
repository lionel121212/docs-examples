"""Practice 4: roadster body with a guide mesh (round 2 of the roadster).

Run:
    /root/.venvs/bpy/bin/python roadster_guide.py -- OUT_DIR [--final]

Workflow (guide-mesh, see references/modeling.md):
  1. GUIDE: a coarse cage of the body (few stations, few points per loop).
     Subdivision level 2 on the guide makes the target smooth.
  2. SURFACE: a dense copy of the same silhouette, with Subdivision 1 and a
     Shrinkwrap onto the guide. Edits go to the cage; the surface follows.
  3. Same wheels, details, materials, and camera as the lofted roadster,
     so the two renders can be compared directly.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, three_point, world_color, camera, render, active,
                      subsurf, shrinkwrap_to)
from qa_mesh import report

import roadster_blockout as rb

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv


def _stations(n_stations, n_points, end_taper=1.0):
    """Cross-sections along the car. end_taper < 1 shrinks the two end
    stations so the end caps are small. A large flat cap is what folds
    when it is shrinkwrapped onto a guide."""
    secs = []
    for i in range(n_stations):
        x = rb.X0 + rb.LENGTH * i / (n_stations - 1)
        hw, b, t = rb.profile(x)
        if i in (0, n_stations - 1):
            cz = (b + t) / 2
            hw, b, t = hw * end_taper, cz - (cz - b) * end_taper, cz + (t - cz) * end_taper
        secs.append((x, rb.loop(hw, b, t, n=n_points)))
    return secs


def build_guided_body():
    # 1. Guide: coarse cage. Few loops, few points.
    guide = loft_sections("BodyGuide", _stations(7, 12, end_taper=0.5))
    # Hide the guide everywhere: render, viewport and exports (GLB ignores hide_render).
    guide.hide_render = True
    guide.hide_viewport = True
    subsurf(guide, levels=2, render_levels=2)

    # 2. Surface: dense loops, projected onto the smooth guide.
    surface = loft_sections("BodySurface", _stations(25, 32, end_taper=0.5))
    smooth(surface)
    subsurf(surface, levels=1, render_levels=1)
    shrinkwrap_to(surface, guide, offset=0.0)
    bevel(surface, width=0.010, segments=2)
    return surface, guide


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body, guide = build_guided_body()
    tires, rims = [], []
    details = rb.build_details()
    # The guided nose is rounder than the loft, so pull the grille back onto it.
    for d in details:
        if d.name == "Grille":
            d.location.x = 1.84

    paint = material("Roadster_Clay", (0.55, 0.56, 0.58, 1), roughness=0.45)
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for d in details:
        assign(d, glass_m if d.name == "Windscreen" else chrome)

    # Wheels: reuse the lofted build's wheel layout exactly.
    wheels = rb.build_wheels()
    for w in wheels:
        assign(w, rubber if w.name.startswith("Tire") else chrome)

    ground = box("Floor", (12, 12, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    for obj in [body] + details + wheels:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.5), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((7.5, -6.0, 2.6), target=(0, 0, 0.6), focal_mm=85)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_guide_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_guide.blend"))


if __name__ == "__main__":
    main()
