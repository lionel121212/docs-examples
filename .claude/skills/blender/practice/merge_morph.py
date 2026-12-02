"""Practice 3: the reel's idea. A classic roadster morphs into an F1 chassis.

Run:
    /root/.venvs/bpy/bin/python merge_morph.py -- OUT_DIR [--final]

Technique: morph loft. Each station is a blend of two cross-sections, one
from the roadster profile and one from the F1 monocoque profile. The
blend weight k goes from 0 at the tail (pure roadster) to 1 at the nose
(pure F1). Station x positions are blended too, so the length changes
smoothly. The F1 wings and wheels are added at their own positions.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, three_point, world_color, camera, render, active)
from qa_mesh import report

import roadster_blockout as rb
import f1_chassis_blockout as f1

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

N_STATIONS = 27
N_POINTS = 24


def smoothstep(e0, e1, x):
    k = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return k * k * (3 - 2 * k)


def lerp(a, b, k):
    return a + (b - a) * k


def f1_loop(hw, bottom, top, n=N_POINTS):
    return f1._superellipse(hw, bottom, top, n=n)


def roadster_loop(hw, bottom, top, n=N_POINTS):
    return rb.loop(hw, bottom, top, n=n)


def morph_body():
    stations = []
    for i in range(N_STATIONS):
        t = i / (N_STATIONS - 1)           # 0 at tail, 1 at nose
        k = smoothstep(0.25, 0.85, t)       # blend weight
        x_r = rb.X0 + t * rb.LENGTH          # roadster station
        x_f = f1.X_REAR + t * (f1.X_FRONT - f1.X_REAR)  # F1 station
        x = lerp(x_r, x_f, k)
        hw_r, b_r, top_r = rb.profile(x_r)
        hw_f, b_f, top_f = f1.mono_profile(x_f)
        hw = lerp(hw_r, hw_f, k)
        b = lerp(b_r, b_f, k)
        top = lerp(top_r, top_f, k)
        # Both loops use N_POINTS points starting at the same angle, so index i matches.
        pts_r = roadster_loop(hw_r, b_r, top_r)
        pts_f = f1_loop(hw_f, b_f, top_f)
        pts = [(lerp(pr[0], pf[0], k), lerp(pr[1], pf[1], k))
               for pr, pf in zip(pts_r, pts_f)]
        stations.append((x, pts))
    body = loft_sections("MorphBody", stations)
    smooth(body)
    bevel(body, width=0.010, segments=2)
    return body


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = morph_body()
    fw = f1.front_wing()
    rw = f1.rear_wing()
    tires, rims = f1.wheels()
    pods = []  # the morph replaces the sidepods; the body carries that volume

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
    render(os.path.join(OUT, f"merge_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "merge_morph.blend"))


if __name__ == "__main__":
    main()
