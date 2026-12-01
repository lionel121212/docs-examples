"""Practice 2: open-wheel F1 chassis blockout, real-world meters.

Run:
    /root/.venvs/bpy/bin/python f1_chassis_blockout.py -- OUT_DIR

Dimensions: length about 5.6 m, width 2.0 m, height 0.95 m, wheelbase 3.6 m.
Builds the monocoque (lofted), nose, sidepods, front wing, rear wing with
endplates, and four wheels. Runs QA, then renders a three-quarter view.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (subsurf, new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, cylinder, three_point, world_color, camera, render,
                      active, apply_transforms, mirror)
from qa_mesh import report

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

LENGTH = 5.6
X_FRONT = 2.8          # nose tip
X_REAR = -2.8          # rear of the car
WHEELBASE = 3.6
FRONT_AXLE_X = 1.8     # wheel centers at x = +-1.8
REAR_AXLE_X = -1.8
TRACK_HALF = 0.9       # wheel center at y = +-0.9
WHEEL_R_FRONT, WHEEL_R_REAR = 0.335, 0.36
TIRE_W = 0.36


def _superellipse(half_w, bottom, top, n=24, p=0.4):
    cz, hz = (bottom + top) / 2, (top - bottom) / 2
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append((half_w * math.copysign(abs(c) ** p, c),
                    cz + hz * math.copysign(abs(s) ** 0.5, s)))
    return pts


MONO_HALF_WIDTH = [(0.0, 0.26), (0.15, 0.36), (0.5, 0.42), (0.75, 0.30), (0.9, 0.16), (1.0, 0.08)]
MONO_TOP = [(0.0, 0.56), (0.15, 0.66), (0.55, 0.66), (0.8, 0.56), (1.0, 0.48)]
MONO_BOTTOM = 0.12


def _piecewise_smooth(t, pts):
    """Profile curve through control points. Uses PCHIP (blendlib.smooth_curve):
    per-segment smoothstep made zero-slope plateaus at every control point,
    which showed as waves in glossy reflections (see practice log round 14)."""
    from blendlib import smooth_curve
    return smooth_curve(t, pts)


def mono_profile(x):
    """(half_width, bottom_z, top_z) of the monocoque at longitudinal x."""
    t = min(max((x - X_REAR) / (X_FRONT - X_REAR), 0.0), 1.0)
    return (_piecewise_smooth(t, MONO_HALF_WIDTH), MONO_BOTTOM,
            _piecewise_smooth(t, MONO_TOP))


def monocoque():
    """Central tub: narrow waist, widening at the sidepods, tapering nose."""
    stations = []
    # 48 stations x 32 points plus one Subdivision level: at 15 stations the
    # glossy paint showed wavy reflections from the facets and profile kinks.
    n = 48
    for i in range(n):
        x = X_REAR + 0.4 + (X_FRONT - 0.05 - (X_REAR + 0.4)) * i / (n - 1)
        hw, b, t = mono_profile(x)
        stations.append((x, _superellipse(hw, b, t, n=32)))
    body = loft_sections("Monocoque", stations)
    smooth(body)
    subsurf(body, levels=1, render_levels=2)
    bevel(body, width=0.012, segments=2)
    return body


def _smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def sidepod_loft(side):
    """One sidepod as a loft: a low, narrow inlet at the front, opening to full
    height at the rear. Replaces the old boxes."""
    stations = []
    for i in range(9):
        t = i / 8
        x = -2.0 + 2.4 * t
        k = _smoothstep(t)
        hw = 0.26 + 0.08 * k          # narrow inlet, fuller at the rear
        bottom = 0.14
        top = 0.36 + 0.24 * k         # low inlet, tall rear
        pts = [(side * 0.52 + y, z) for y, z in _superellipse(hw, bottom, top, n=20, p=0.5)]
        stations.append((x, pts))
    pod = loft_sections(f"Sidepod_{side}", stations)
    smooth(pod)
    bevel(pod, width=0.02, segments=2)
    return pod


def sidepods():
    return [sidepod_loft(side) for side in (-1, 1)]


def front_wing():
    parts = []
    main = box("FrontWing_Main", (0.45, 2.0, 0.03), location=(X_FRONT - 0.25, 0, 0.20))
    parts.append(main)
    for k, (dx, dz) in enumerate([(0.10, 0.03), (0.18, 0.06)]):
        flap = box(f"FrontWing_Flap{k}", (0.22, 1.9, 0.02),
                   location=(X_FRONT - 0.25 + dx, 0, 0.20 + dz))
        parts.append(flap)
    for side in (-1, 1):
        plate = box(f"FrontWing_Endplate_{side}", (0.4, 0.02, 0.25),
                    location=(X_FRONT - 0.25, side * 1.0, 0.28))
        parts.append(plate)
    for p in parts:
        bevel(p, width=0.005, segments=2)
    return parts


def rear_wing():
    parts = []
    beam = box("RearWing_Beam", (0.35, 1.2, 0.08), location=(X_REAR + 0.2, 0, 0.88))
    main = box("RearWing_Main", (0.42, 1.5, 0.06), location=(X_REAR + 0.1, 0, 0.98))
    parts += [beam, main]
    for side in (-1, 1):
        plate = box(f"RearWing_Endplate_{side}", (0.5, 0.02, 0.55),
                    location=(X_REAR + 0.1, side * 0.75, 0.80))
        parts.append(plate)
    for p in parts:
        bevel(p, width=0.006, segments=2)
    return parts


def wheels():
    tires, rims = [], []
    for x, radius in ((FRONT_AXLE_X, WHEEL_R_FRONT), (REAR_AXLE_X, WHEEL_R_REAR)):
        for side in (-1, 1):
            loc = (x, side * TRACK_HALF, radius)
            t = cylinder(f"Tire_{x}_{side}", radius, TIRE_W, location=loc,
                         rotation=(math.radians(90), 0, 0))
            bevel(t, width=0.015, segments=2)
            r = cylinder(f"Rim_{x}_{side}", radius * 0.62, TIRE_W * 1.02, location=loc,
                         rotation=(math.radians(90), 0, 0))
            tires.append(t)
            rims.append(r)
    return tires, rims


COCKPIT_X = -0.15       # centre of the cockpit opening
HALO_Z = 0.86           # height of the halo ring


def cockpit(body):
    """Cut the cockpit opening into the monocoque and seat a helmet in it.

    The cutter is a vertical cylinder stretched along X (an elongated oval),
    cut with an EXACT boolean on top of the monocoque's modifier stack.
    """
    from blendlib import boolean
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.24, depth=0.5,
                                        location=(COCKPIT_X, 0, 0.70))
    cutter = bpy.context.object
    cutter.name = "CockpitCutter"
    cutter.scale = (1.9, 1.0, 1.0)
    apply_transforms(cutter)
    cutter.hide_render = True
    cutter.hide_viewport = True
    boolean(body, cutter, op='DIFFERENCE', solver='EXACT')

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.14,
                                         location=(COCKPIT_X - 0.2, 0, 0.66))
    helmet = bpy.context.object
    helmet.name = "Helmet"
    smooth(helmet)
    return cutter, helmet


def halo():
    """F1 halo: an oval ring over the cockpit plus a single front pillar."""
    bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.022,
                                     major_segments=48, minor_segments=12,
                                     location=(COCKPIT_X, 0, HALO_Z))
    ring = bpy.context.object
    ring.name = "Halo"
    ring.scale = (1.35, 1.0, 1.0)
    apply_transforms(ring)
    smooth(ring)

    pillar_x = COCKPIT_X + 0.32 * 1.35
    pillar = cylinder("HaloPillar", 0.028, HALO_Z - 0.62, location=(pillar_x, 0, (HALO_Z + 0.62) / 2))
    smooth(pillar)
    return [ring, pillar]


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = monocoque()
    cutter, helmet = cockpit(body)
    halo_parts = halo()
    pods = sidepods()
    fw = front_wing()
    rw = rear_wing()
    tires, rims = wheels()

    paint = material("F1_Clay", (0.5, 0.5, 0.52, 1), roughness=0.6)
    carbon = material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.4)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    alu = material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.35)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for p in pods:
        assign(p, paint)
    for w in fw + rw:
        assign(w, carbon)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, alu)
    for h in halo_parts:
        assign(h, carbon)
    assign(helmet, material("Helmet", (0.75, 0.05, 0.05, 1), roughness=0.25, coat=1.0))

    ground = box("Floor", (14, 14, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    for obj in [body] + pods + fw + rw + tires + rims + halo_parts + [helmet]:
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.4), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((8.6, -9.8, 3.4), target=(0, 0, 0.45), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"f1_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "f1_chassis.blend"))


if __name__ == "__main__":
    main()
