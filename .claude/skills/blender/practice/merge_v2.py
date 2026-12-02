"""Practice 5: merge round 2. Guide-mesh morph body, wheel arches, F1 parts.

Run:
    /root/.venvs/bpy/bin/python merge_v2.py -- OUT_DIR [--final]

Steps:
  1. Guide: a coarse morph body (roadster to F1 cross-sections), Subdivision 2, hidden.
  2. Surface: a dense copy of the same morph, Subdivision 1, Shrinkwrap onto the guide.
     Modifiers are applied, so the mesh is real geometry before the boolean.
  3. Wheel arches: boolean cuts over each wheel (EXACT), then a light bevel.
  4. F1 front and rear wings and wheels, placed as in f1_chassis_blockout.py.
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
                      active, subsurf, shrinkwrap_to, apply_all_modifiers, boolean,
                      apply_transforms)
from qa_mesh import report

import roadster_blockout as rb
import f1_chassis_blockout as f1
import merge_morph as mm

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv


def morph_stations(n_stations, n_points, end_taper=1.0):
    """Same morph as merge_morph.py, with adjustable resolution and end taper."""
    stations = []
    for i in range(n_stations):
        t = i / (n_stations - 1)
        k = mm.smoothstep(0.25, 0.85, t)
        x_r = rb.X0 + t * rb.LENGTH
        x_f = f1.X_REAR + t * (f1.X_FRONT - f1.X_REAR)
        x = mm.lerp(x_r, x_f, k)
        hw_r, b_r, top_r = rb.profile(x_r)
        hw_f, b_f, top_f = f1.mono_profile(x_f)
        hw = mm.lerp(hw_r, hw_f, k)
        b = mm.lerp(b_r, b_f, k)
        top = mm.lerp(top_r, top_f, k)
        if i in (0, n_stations - 1):
            cz = (b + top) / 2
            hw *= end_taper
            b = cz - (cz - b) * end_taper
            top = cz + (top - cz) * end_taper
        pts_r = rb.loop(hw_r, b_r, top_r, n=n_points)
        pts_f = f1._superellipse(hw_f, b_f, top_f, n=n_points)
        pts = [(mm.lerp(pr[0], pf[0], k), mm.lerp(pr[1], pf[1], k))
               for pr, pf in zip(pts_r, pts_f)]
        if i in (0, n_stations - 1):
            pts = [(y * end_taper, cz + (z - cz) * end_taper) for y, z in pts]
        stations.append((x, pts))
    return stations


USE_GUIDE = False  # guide + shrinkwrap shrank the morph; the dense loft keeps its shape


def build_body():
    if not USE_GUIDE:
        surface = loft_sections("MorphSurface", morph_stations(27, 32))
        smooth(surface)
        subsurf(surface, levels=1, render_levels=1)
        apply_all_modifiers(surface)
        return surface
    guide = loft_sections("MorphGuide", morph_stations(9, 12, end_taper=0.5))
    guide.hide_render = True
    guide.hide_viewport = True
    subsurf(guide, levels=2, render_levels=2)

    surface = loft_sections("MorphSurface", morph_stations(27, 32, end_taper=0.5))
    smooth(surface)
    subsurf(surface, levels=1, render_levels=1)
    shrinkwrap_to(surface, guide, offset=0.0)
    apply_all_modifiers(surface)   # real geometry before booleans
    return surface


def wheel_arches(body):
    """Cut an arch over each wheel on both sides with a boolean difference."""
    cutters = []
    wheels = [(f1.FRONT_AXLE_X, f1.WHEEL_R_FRONT), (f1.REAR_AXLE_X, f1.WHEEL_R_REAR)]
    for x, r in wheels:
        for side in (-1, 1):
            cut = cylinder(f"ArchCut_{x}_{side}", r + 0.07, 0.5,
                           location=(x, side * f1.TRACK_HALF, r),
                           rotation=(math.radians(90), 0, 0))
            cutters.append(cut)
    for cut in cutters:
        boolean(body, cut, op='DIFFERENCE', solver='EXACT')
        active(body)
        apply_all_modifiers(body)
    for cut in cutters:
        bpy.data.objects.remove(cut, do_unlink=True)
    bevel(body, width=0.006, segments=2)
    apply_all_modifiers(body)
    return body


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = build_body()
    body = wheel_arches(body)
    fw = f1.front_wing()
    rw = f1.rear_wing()
    tires, rims = f1.wheels()

    clay = material("Clay", (0.5, 0.5, 0.52, 1), roughness=0.6)
    carbon = material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.4)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    alu = material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.35)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, clay)
    for w in fw + rw:
        assign(w, carbon)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, alu)

    ground = box("Floor", (14, 14, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    for obj in [body] + fw + rw + tires + rims:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.4), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((8.6, -9.8, 3.4), target=(0, 0, 0.45), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"merge_v2_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "merge_v2.blend"))


if __name__ == "__main__":
    main()
