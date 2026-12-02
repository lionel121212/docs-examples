"""Starter for a new blender-skill build. Copy it into the project, rename it, fill in build().

Run:
    /root/.venvs/bpy/bin/python my_build.py -- OUT_DIR [--final] [--gloss] [--view NAME]

What is already wired in, so every project follows the skill's loop:
  - SKILL path on sys.path (edit SKILL if the skill lives elsewhere)
  - a clean metric Cycles scene, preview/final render settings
  - QA on every run; measure() for the checks your build must pass
  - --gloss swaps every painted surface to a glossy test material
  - named camera views (hero plus close-ups); add one per zone you detail
  - a .blend and a GLB (for GUI review) saved next to the render
  - --check runs every check at once (QA, measure, views, glossy, silhouette, role map with
    visual weight, a close-up per role) and writes OUT/check/contact_sheet.png
"""
import math
import os
import sys

SKILL = os.environ.get("BLENDER_SKILL", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import bpy
from blendlib import *            # noqa: F401,F403  (the skill's library)
from qa_mesh import report

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.dirname(os.path.abspath(__file__))
FINAL = "--final" in sys.argv
GLOSS = "--gloss" in sys.argv
VIEW = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else "hero"
CHECK = "--check" in sys.argv

# 1. Reference in numbers: write the real dimensions here before modelling.
DIMS = {"length": 1.0, "width": 0.5, "height": 0.4}


def build():
    """Model the subject. Return {material_role: [objects]}."""
    body = box("Body", (DIMS["length"], DIMS["width"], DIMS["height"]),
               location=(0, 0, DIMS["height"] / 2))
    bevel(body, width=0.004, segments=3)
    return {"paint": [body]}


def materials():
    return {"paint": material("Paint", (0.6, 0.6, 0.62, 1), roughness=0.4)}


def measure(parts):
    """Assert what each step was meant to do. A render can hide a step that did nothing.
    Return a list of failure messages (empty = pass)."""
    fails = []
    body = parts["paint"][0]
    if abs(body.dimensions.x - DIMS["length"]) > 0.01:
        fails.append(f"length {body.dimensions.x:.3f} != {DIMS['length']}")
    return fails


VIEWS = {   # name: (camera location, target, focal mm). Add one close-up per detail zone.
    "hero": ((2.6, -2.6, 1.6), (0, 0, 0.2), 50),
    "side": ((0, -4.0, 0.3), (0, 0, 0.2), 50),
    "top": ((0, -0.01, 4.0), (0, 0, 0), 45),
}


def main():
    new_scene()
    set_render(1280, 720, samples=256 if FINAL else 32)
    parts = build()
    mats = materials()
    gloss = material("GlossTest", (0.75, 0.76, 0.78, 1), metallic=0.9, roughness=0.18, coat=1.0)
    for role, objs in parts.items():
        for o in objs:
            assign(o, gloss if (GLOSS and role == "paint") else mats[role])
            active(o)

    three_point(key=800, fill=200, rim=600, target=(0, 0, 0.2), size=2.0)
    world_color((0.03, 0.03, 0.035), 1.0)
    reflection_card("CardTop", (4, 1.5), (0, 0, 3.0), target=(0, 0, 0))

    if CHECK:                       # the whole check suite, one contact sheet
        from checks import run_checks
        run_checks(parts, os.path.join(OUT, "check"), VIEWS, measure_fn=measure)
        return
    report(bpy.context.scene.objects)
    fails = measure(parts)
    print("[measure]", "PASS" if not fails else "FAIL: " + "; ".join(fails))

    loc, tgt, f = VIEWS[VIEW]
    camera(loc, target=tgt, focal_mm=f)
    os.makedirs(OUT, exist_ok=True)
    tag = ("gloss_" if GLOSS else "") + ("final" if FINAL else "preview")
    render(os.path.join(OUT, f"{VIEW}_{tag}.png"))
    save_blend(os.path.join(OUT, "scene.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "scene.glb"), export_format='GLB',
                              use_visible=True)


if __name__ == "__main__":
    main()
