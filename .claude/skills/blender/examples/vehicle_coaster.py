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

# 1. Reference in numbers. Wheel layout from Wikipedia (road / guide / upstop wheels);
# sizes from one forum post (unverified): gauge 45.5 in, road 9 in, guide 6.5 in, upstop 4 in.
GAUGE = 1.156                    # rail centre to rail centre
RAIL_R = 0.051                   # rail tube radius (the rail itself is NOT modelled)
RT = 0.30                        # height of the rail top (where the road wheels touch)
ROAD_R, GUIDE_R, UP_R = 0.114, 0.083, 0.051
WHEEL_W = 0.05
N_CARS = 4
CAR_L = 2.10                     # one car, bumper to bumper
GAP = 0.28                       # between cars (couplings span it)
NOSE = 0.85                      # extra length of the front car's nose
AXLES = (-0.72, 0.72)            # wheel assemblies, car-local x

# Car body profile, t from 0 (rear) to 1 (front), in meters.
HALF_W = [(0.0, 0.66), (0.08, 0.76), (0.5, 0.80), (0.92, 0.76), (1.0, 0.66)]
BODY_BOTTOM = 0.50
TOP = [(0.0, 1.02), (0.12, 1.08), (0.5, 1.10), (0.88, 1.08), (1.0, 1.02)]
# Front car: the profile continues into a nose that drops and narrows.
NOSE_HW = [(0.0, 0.76), (0.45, 0.62), (0.8, 0.42), (1.0, 0.20)]
NOSE_TOP = [(0.0, 1.08), (0.4, 1.00), (0.8, 0.84), (1.0, 0.70)]
NOSE_BOT = [(0.0, 0.50), (0.6, 0.53), (1.0, 0.60)]


def _loop(hw, bottom, top, n=48):
    cz, hz = (bottom + top) / 2, (top - bottom) / 2
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        c, si = math.cos(a), math.sin(a)
        pts.append((hw * math.copysign(abs(c) ** 0.35, c), cz + hz * math.copysign(abs(si) ** 0.45, si)))
    return pts


def car_body(name, x0, front):
    """Fibreglass tub as a loft; the front car carries on into its nose (one surface)."""
    st = []
    for i in range(56):
        t = i / 55
        x = x0 - CAR_L / 2 + CAR_L * t
        hw, top = smooth_curve(t, HALF_W), smooth_curve(t, TOP)
        if front:   # the front car's front half blends into the nose profile
            hw = smooth_curve(t, HALF_W[:3] + [(1.0, 0.76)])
            top = smooth_curve(t, TOP[:3] + [(1.0, 1.08)])
        st.append((x, _loop(hw, BODY_BOTTOM, top)))
    if front:
        for i in range(1, 30):
            u = i / 29
            x = x0 + CAR_L / 2 + NOSE * u
            st.append((x, _loop(smooth_curve(u, NOSE_HW), smooth_curve(u, NOSE_BOT),
                                smooth_curve(u, NOSE_TOP))))
    body = loft_sections(name, st)
    smooth(body)
    return body


def seating(body, x0):
    """Oval opening over both rows (dark interior by material transfer), a tub liner,
    4 bucket seats, and a yellow lap bar per row."""
    rx, ry, ztop = 0.86, 0.62, 1.10
    cut = cylinder(f"{body.name}_SeatCut", ry, 0.9, location=(x0, 0, ztop + 0.10), vertices=64)
    cut.scale = (rx / ry, 1, 1)
    apply_transforms(cut)
    cut.data.materials.append(material("Interior", (0.03, 0.03, 0.035, 1), roughness=0.7))
    hide_helper(cut)
    boolean(body, cut, transfer_material=True)
    floor_z = ztop + 0.10 - 0.45
    liner = cylinder(f"{body.name}_Liner", ry * 0.97, 0.12, location=(x0, 0, floor_z + 0.06), vertices=64)
    liner.scale = (rx / ry * 0.97, 1, 1)
    apply_transforms(liner)
    seats, bars = [], []
    for row, dx in enumerate((-0.40, 0.42)):        # rear row, front row
        for side in (-1, 1):
            sy = side * 0.30
            cush = box(f"{body.name}_Cushion_{row}_{side}", (0.40, 0.46, 0.09),
                       location=(x0 + dx, sy, floor_z + 0.16))
            bevel(cush, width=0.03, segments=3)
            back = box(f"{body.name}_Back_{row}_{side}", (0.09, 0.46, 0.52),
                       location=(x0 + dx - 0.22, sy, floor_z + 0.44))
            back.rotation_euler[1] = math.radians(-10)
            apply_transforms(back)
            bevel(back, width=0.035, segments=3)
            seats += [cush, back]
        # Lap bar: a U over both laps, ends anchored low in the tub sides.
        lz, lx = floor_z + 0.43, x0 + dx + 0.20
        pts = [(lx - 0.05, -0.56, floor_z + 0.20), (lx, -0.52, lz), (lx + 0.03, -0.25, lz + 0.03),
               (lx + 0.03, 0.25, lz + 0.03), (lx, 0.52, lz), (lx - 0.05, 0.56, floor_z + 0.20)]
        bars.append(tube_along(f"{body.name}_LapBar_{row}", pts, radius=0.022))
    return liner, seats, bars


def wheel_assembly(tag, x, side):
    """Road wheel on the rail top, guide wheel outside the rail, upstop under it, a yoke."""
    y = side * GAUGE / 2
    rail_c = RT - RAIL_R                                  # rail centre height
    road = cylinder(f"Road_{tag}", ROAD_R, WHEEL_W, location=(x, y, RT + ROAD_R),
                    rotation=(math.radians(90), 0, 0), vertices=48)
    guide = cylinder(f"Guide_{tag}", GUIDE_R, WHEEL_W, vertices=48,
                     location=(x, y + side * (RAIL_R + GUIDE_R), rail_c))
    up = cylinder(f"Upstop_{tag}", UP_R, WHEEL_W, vertices=48,
                  location=(x, y, rail_c - RAIL_R - UP_R), rotation=(math.radians(90), 0, 0))
    for w in (road, guide, up):
        bevel(w, width=0.008, segments=2)
    hubs = []
    for w, axis in ((road, 'Y'), (up, 'Y'), (guide, 'Z')):
        rot = (math.radians(90), 0, 0) if axis == 'Y' else (0, 0, 0)
        hubs.append(cylinder(f"Hub_{w.name}", w.dimensions.z * 0.0 + (ROAD_R if w is road else UP_R if w is up else GUIDE_R) * 0.45,
                             WHEEL_W + 0.012, location=w.location, rotation=rot, vertices=24))
    # Yoke: an outboard plate (YZ) carrying all three axles, and a top plate to the chassis.
    yo = side * (GAUGE / 2 + RAIL_R + 2 * GUIDE_R + 0.03)
    plate = box(f"Yoke_{tag}", (0.30, 0.03, RT + 2 * ROAD_R - (rail_c - RAIL_R - 2 * UP_R) + 0.06),
                location=(x, yo, (RT + 2 * ROAD_R + rail_c - RAIL_R - 2 * UP_R) / 2))
    top = box(f"YokeTop_{tag}", (0.30, abs(yo - y) + 0.10, 0.04),
              location=(x, (yo + y) / 2, RT + 2 * ROAD_R + 0.04))
    for b in (plate, top):
        bevel(b, width=0.006, segments=2)
    axles = [strut(f"Axle_{tag}_road", (x, yo, RT + ROAD_R), (x, y - side * 0.04, RT + ROAD_R), 0.018),
             strut(f"Axle_{tag}_up", (x, yo, rail_c - RAIL_R - UP_R),
                   (x, y - side * 0.04, rail_c - RAIL_R - UP_R), 0.016)]
    return [road, guide, up], hubs + [plate, top] + axles


def chassis(tag, x0):
    """Two longitudinal beams under the tub and a cross beam at each axle."""
    beams = []
    for side in (-1, 1):
        beams.append(box(f"Beam_{tag}_{side}", (CAR_L - 0.3, 0.08, 0.10),
                         location=(x0, side * 0.42, BODY_BOTTOM - 0.02)))
    for ax in AXLES:
        beams.append(box(f"Cross_{tag}_{ax}", (0.10, GAUGE + 0.10, 0.08),
                         location=(x0 + ax, 0, RT + 2 * ROAD_R + 0.08)))
    for b in beams:
        bevel(b, width=0.006, segments=2)
    return beams


def car_x(i):
    """Centre x of car i (0 = front car at +x)."""
    return -i * (CAR_L + GAP)


def build():
    parts = {"paint": [], "interior": [], "seat": [], "bar": [], "wheel": [], "metal": []}
    for i in range(N_CARS):
        x0 = car_x(i)
        body = car_body(f"Car{i}", x0, front=(i == 0))
        liner, seats, bars = seating(body, x0)
        parts["paint"].append(body)
        parts["interior"].append(liner)
        parts["seat"] += seats
        parts["bar"] += bars
        parts["metal"] += chassis(f"c{i}", x0)
        for ax in AXLES:
            for side in (-1, 1):
                wheels, metal = wheel_assembly(f"c{i}_{ax}_{side}", x0 + ax, side)
                parts["wheel"] += wheels
                parts["metal"] += metal
        if i > 0:   # coupling bar to the car in front, across the gap
            a = (x0 + CAR_L / 2 - 0.25, 0, BODY_BOTTOM - 0.02)
            b = (car_x(i - 1) - CAR_L / 2 + 0.25, 0, BODY_BOTTOM - 0.02)
            parts["metal"].append(strut(f"Coupling_{i}", a, b, radius=0.035))
    return parts


def materials():
    return {"paint": material("Fibreglass", (0.55, 0.03, 0.04, 1), metallic=0.2, roughness=0.18,
                              coat=1.0, coat_roughness=0.03),
            "interior": material("InteriorTub", (0.03, 0.03, 0.035, 1), roughness=0.7),
            "seat": material("Vinyl", (0.04, 0.04, 0.05, 1), roughness=0.45),
            "bar": material("BarYellow", (0.85, 0.62, 0.02, 1), roughness=0.3, coat=0.5),
            "wheel": material("Polyurethane", (0.35, 0.10, 0.02, 1), roughness=0.55),
            "metal": material("Steel", (0.55, 0.56, 0.58, 1), metallic=1.0, roughness=0.35)}


def measure(parts):
    """What each step was meant to do."""
    fails = []
    def wz(o, f):
        return f((o.matrix_world @ v.co).z for v in o.data.vertices)
    def wy(o, f):
        return f((o.matrix_world @ v.co).y for v in o.data.vertices)
    for w in parts["wheel"]:
        side = 1 if w.location.y > 0 else -1
        if w.name.startswith("Road_") and abs(wz(w, min) - RT) > 0.002:
            fails.append(f"{w.name} bottom {wz(w, min):.3f}, rail top {RT}")
        if w.name.startswith("Upstop_") and abs(wz(w, max) - (RT - 2 * RAIL_R)) > 0.002:
            fails.append(f"{w.name} top {wz(w, max):.3f}, rail bottom {RT - 2 * RAIL_R:.3f}")
        if w.name.startswith("Guide_"):
            inner = wy(w, min) if side > 0 else wy(w, max)
            gap = abs(inner - side * GAUGE / 2) - RAIL_R
            if abs(gap) > 0.002:
                fails.append(f"{w.name} gap to rail {gap:.4f}")
    # Seats inside the tub; lap bars above the cushions.
    for c in parts["seat"]:
        if wy(c, max) > 0.80 or wy(c, min) < -0.80:
            fails.append(f"{c.name} sticks out of the body")
    for b in parts["bar"]:
        cush_top = max(wz(c, max) for c in parts["seat"] if "Cushion" in c.name)
        if wz(b, max) < cush_top + 0.15:
            fails.append(f"{b.name} sits too low over the laps")
    # Couplings must span the gap between cars.
    for c in [m for m in parts["metal"] if m.name.startswith("Coupling_")]:
        xs = [(c.matrix_world @ v.co).x for v in c.data.vertices]
        if max(xs) - min(xs) < GAP + 0.4:
            fails.append(f"{c.name} does not reach both cars")
    return fails


VIEWS = {
    "hero": ((7.5, -8.5, 4.2), (-3.4, 0, 0.6), 40),
    "side": ((-3.4, -14, 0.8), (-3.4, 0, 0.6), 50),
    "front": ((6.0, -2.6, 1.6), (1.2, 0, 0.7), 40),
    "wheels": ((0.0, -2.4, 0.35), (0.72, -0.6, 0.30), 40),
    "seats": ((1.2, -1.6, 2.6), (0.0, 0, 0.8), 35),
}


def main():
    new_scene()
    set_render(1600, 900, samples=256 if FINAL else 32)
    parts = build()
    mats = materials()
    gloss = material("GlossTest", (0.75, 0.76, 0.78, 1), metallic=0.9, roughness=0.18, coat=1.0)
    for role, objs in parts.items():
        for o in objs:
            assign(o, gloss if (GLOSS and role == "paint") else mats[role])
            active(o)

    three_point(key=1400, fill=350, rim=1000, target=(-3.4, 0, 0.6), size=4.0)
    world_color((0.035, 0.035, 0.04), 1.0)
    reflection_card("CardTop", (14, 3), (-3.4, 0, 5.0), target=(-3.4, 0, 0))
    reflection_card("CardSide", (12, 2.5), (-3.4, -6.0, 2.4), target=(-3.4, 0, 0.6), strength=3.0)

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
