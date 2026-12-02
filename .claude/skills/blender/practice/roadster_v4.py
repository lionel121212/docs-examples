"""Practice 8: roadster v4. Barred grille and a curved windscreen.

Run:
    /root/.venvs/bpy/bin/python roadster_v4.py -- OUT_DIR [--final]

Builds on roadster_v3 (SSK proportions, cycle fenders). Changes:
  - grille: a recessed frame with six vertical chrome bars, not one solid block
  - windscreen: a thin panel bent with a Simple Deform (BEND) modifier, applied
  - the rest is taken from roadster_v3 unchanged
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, material, assign, box, three_point,
                      world_color, camera, render, active, add_mod, apply_all_modifiers,
                      bevel)
from qa_mesh import report

import roadster_v3 as v3
import roadster_blockout as rb

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

GRILLE_X = 2.13
GRILLE_Z = 0.56
GRILLE_W = 0.56
GRILLE_H = 0.30


def build_grille():
    """A dark recessed panel with six vertical chrome bars."""
    parts = []
    frame = box("GrilleFrame", (0.04, GRILLE_W + 0.06, GRILLE_H + 0.06),
                location=(GRILLE_X, 0, GRILLE_Z))
    bevel(frame, width=0.006, segments=2)
    parts.append(frame)
    n = 6
    for i in range(n):
        y = -GRILLE_W / 2 + (i + 0.5) * GRILLE_W / n
        bar = box(f"GrilleBar_{i}", (0.03, 0.012, GRILLE_H),
                  location=(GRILLE_X + 0.02, y, GRILLE_Z))
        bevel(bar, width=0.003, segments=1)
        parts.append(bar)
    return parts


def build_windscreen():
    """Thin glass panel, bent about its vertical axis so it curves toward the driver."""
    ws = box("Windscreen", (0.02, 1.0, 0.42), location=(0.25, 0, 1.0))
    ws.rotation_euler[1] = math.radians(-18)
    active(ws)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    add_mod(ws, 'SIMPLE_DEFORM', 'Bend', deform_method='BEND',
            angle=math.radians(12), deform_axis="Z")
    apply_all_modifiers(ws)
    return ws


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = rb.build_body()
    fenders = v3.build_fenders()
    tires, rims = v3.build_wheels()
    # rb.build_details() also creates the old grille and windscreen; remove them
    # so only the v4 versions exist in the scene.
    for d in rb.build_details():
        if d.name in ("Grille", "Windscreen"):
            bpy.data.objects.remove(d, do_unlink=True)
    details = [d for d in bpy.context.scene.objects if d.name.startswith(("Lamp_", "Windscreen_"))]
    grille = build_grille()
    windscreen = build_windscreen()

    paint = material("Roadster_Clay", (0.85, 0.85, 0.87, 1), roughness=0.5)
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    dark = material("GrilleDark", (0.03, 0.03, 0.035, 1), roughness=0.5)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for f in fenders:
        assign(f, paint)
    for d in details:
        assign(d, chrome)
    assign(grille[0], dark)
    for g in grille[1:]:
        assign(g, chrome)
    assign(windscreen, glass_m)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, chrome)
    assign(box("Floor", (12, 12, 0.02), location=(0, 0, -0.01)), floor)

    everything = [body] + fenders + tires + rims + details + grille + [windscreen]
    for obj in everything:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.6), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((9.5, -7.6, 3.2), target=(0, 0, 0.6), focal_mm=60)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v4_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v4.blend"))


if __name__ == "__main__":
    main()
