"""Practice 6: the reel's first frame. A classic roadster body floats above an F1 chassis.

Run:
    /root/.venvs/bpy/bin/python merge_stacked.py -- OUT_DIR [--gap 0.7] [--final]

The reel's first frame shows the roadster body above the F1 chassis, both in clay.
This build keeps the two pieces separate, which makes each one easy to check:
  - roadster body: the lofted body from roadster_blockout.py, raised by GAP metres
  - F1 chassis: monocoque, sidepods, wings, wheels from f1_chassis_blockout.py
GAP = 0 gives a single merged silhouette; a larger GAP reads as an exploded view.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, material, assign, box, three_point,
                      world_color, camera, render, active)
from qa_mesh import report

import roadster_blockout as rb
import f1_chassis_blockout as f1

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
GAP = float(sys.argv[sys.argv.index("--gap") + 1]) if "--gap" in sys.argv else 0.7


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    roadster = rb.build_body()
    roadster.location.z += GAP
    details = rb.build_details()
    for d in details:
        d.location.z += GAP
        if d.name == "Grille":
            d.location.x = 1.84

    mono = f1.monocoque()
    pods = f1.sidepods()
    fw = f1.front_wing()
    rw = f1.rear_wing()
    tires, rims = f1.wheels()

    clay = material("Clay", (0.5, 0.5, 0.52, 1), roughness=0.6)
    carbon = material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.4)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    alu = material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.35)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(roadster, material("Roadster_Clay", (0.85, 0.85, 0.87, 1), roughness=0.5))
    chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
    glass_m = material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02, transmission=1.0, ior=1.5)
    for d in details:
        assign(d, glass_m if d.name == "Windscreen" else chrome)
    assign(mono, clay)
    for p in pods:
        assign(p, clay)
    for w in fw + rw:
        assign(w, carbon)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, alu)

    ground = box("Floor", (14, 14, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    everything = [roadster, mono] + details + pods + fw + rw + tires + rims
    for obj in everything:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.6), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((8.6, -9.8, 3.4), target=(0, 0, 0.6), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"stacked_gap{GAP:.2f}_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"stacked_gap{GAP:.2f}.blend"))


if __name__ == "__main__":
    main()
