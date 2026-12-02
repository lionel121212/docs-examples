"""Practice 13: roadster v8. The detail pass: secondary details that make it read as real.

Run:
    /root/.venvs/bpy/bin/python roadster_v8.py -- OUT_DIR [--final] [--view hero|side|front|top]

Builds on v7 and adds, as in the reel's classic car:
  - hood ribs: fine strips along the hood top (surface_detail: Shrinkwrap + Solidify)
  - louvres: a vent panel on each hood side and a vent strip along each sill
  - door shut lines: a dark groove, as a tube placed on the body with surface_points
  - cockpit roll: a leather tube around the opening, dropped onto the body edge
  - split V windscreen: two framed panes and a centre post
  - fog lamps and a lamp bar between the headlamps

Every detail is placed from the body's profile or snapped to its surface, never
by guessed numbers (the v1 lamps were buried for five rounds that way).
build_roadster_v8() returns parts by material role, like v6/v7.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, material, assign, box, cylinder, three_point,
                      world_color, camera, render, active, add_mod, apply_all_modifiers,
                      apply_transforms, bevel, boolean, smooth, smooth_curve, strut,
                      surface_detail, tube_along, surface_points, reflection_card, densify,
                      detail_strips)
from qa_mesh import report

import roadster_v7 as v7
import roadster_v6 as v6
import roadster_blockout as rb

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
VIEW = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else "hero"


def _array_x(obj, count, step):
    add_mod(obj, 'ARRAY', 'Row', count=count, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(step, 0, 0))
    apply_all_modifiers(obj)
    return obj


def _array_y(obj, count, step):
    add_mod(obj, 'ARRAY', 'Row', count=count, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(0, step, 0))
    apply_all_modifiers(obj)
    return obj


def hood_ribs(body):
    """19 fine strips along the hood top, stuck to its curvature."""
    n, span = 19, 0.72
    ribs = detail_strips("HoodRibs", (1.35, 0.012), (1.22, -span / 2, 1.5),
                         count=n, step=(0, span / (n - 1), 0), facing='Z')
    return surface_detail(ribs, body, offset=0.0005, thickness=0.006)


def louvres(body):
    """A vent panel on each hood side (behind the front fender's rise) and a
    vent strip along each sill. Strips start outside the body and are stuck on."""
    parts = []
    for side in (-1, 1):
        hood = detail_strips(f"HoodLouvres_{side}", (0.012, 0.15), (0.52, side * 1.2, 0.80),
                             count=11, step=(0.045, 0, 0), facing='Y')
        parts.append(surface_detail(hood, body, offset=0.0005, thickness=0.008))
        sill = detail_strips(f"SillVents_{side}", (0.012, 0.07), (-0.62, side * 1.2, 0.47),
                             count=28, step=(0.045, 0, 0), facing='Y')
        parts.append(surface_detail(sill, body, offset=0.0005, thickness=0.006))
    return parts


def door_lines(body):
    """A closed door outline on each side, as a thin dark tube sunk into the skin."""
    lines = []
    x_front, x_rear, z_low = -0.06, -0.92, 0.44
    for side in (-1, 1):
        pts = []
        steps = 14
        for i in range(steps + 1):                       # front edge, bottom to top
            t = i / steps
            top = rb.profile(x_front)[2] - 0.09
            pts.append((x_front, side * 1.2, z_low + (top - z_low) * t))
        for i in range(1, 30):                           # top edge follows the body line
            x = x_front + (x_rear - x_front) * i / 30
            pts.append((x, side * 1.2, rb.profile(x)[2] - 0.09))
        for i in range(steps + 1):                       # rear edge, top to bottom
            t = i / steps
            top = rb.profile(x_rear)[2] - 0.09
            pts.append((x_rear, side * 1.2, top + (z_low - top) * t))
        for i in range(1, 30):                           # bottom edge
            x = x_rear + (x_front - x_rear) * i / 30
            pts.append((x, side * 1.2, z_low))
        on_skin = surface_points(body, pts, offset=-0.002, mode='NEAREST')
        lines.append(tube_along(f"DoorLine_{side}", on_skin, radius=0.0035, closed=True))
    return lines


def cockpit_roll(body):
    """Leather roll around the cockpit opening, dropped onto the body edge."""
    rx, ry = v6.COCKPIT_RX + 0.035, v6.COCKPIT_RY + 0.035
    pts = [(v6.COCKPIT_X + rx * math.cos(a), ry * math.sin(a), 3.0)
           for a in (2 * math.pi * k / 96 for k in range(96))]
    on_edge = surface_points(body, pts, offset=0.012, mode='DOWN')
    return tube_along("CockpitRoll", on_edge, radius=0.032, closed=True)


def _framed_pane(name, loc, width, height, yaw_deg, tilt_deg):
    glass = box(name, (0.02, width, height), location=loc)
    frame = box(name + "Frame", (0.03, width + 0.06, height + 0.06), location=loc)
    hole = box(name + "Hole", (0.08, width, height), location=loc)
    boolean(frame, hole)
    apply_all_modifiers(frame)
    bpy.data.objects.remove(hole, do_unlink=True)
    for o in (glass, frame):
        o.rotation_euler = (0, math.radians(tilt_deg), math.radians(yaw_deg))
        apply_transforms(o)
    bevel(frame, width=0.004, segments=2)
    return glass, frame


def v_windscreen():
    """Split V windscreen: two framed panes meeting at a centre post."""
    _, _, base = rb.profile(0.25)
    zc = base + 0.17
    glass, chrome = [], []
    for side in (-1, 1):
        g, f = _framed_pane(f"Screen_{side}", (0.22, side * 0.255, zc), 0.48, 0.34,
                            yaw_deg=side * 14, tilt_deg=-22)
        glass.append(g)
        chrome.append(f)
    chrome.append(strut("ScreenPost", (0.29, 0, base - 0.02), (0.18, 0, zc + 0.19), radius=0.014))
    return glass, chrome


def fog_lamps_and_bar():
    """Two small lamps low on the nose and a bar between the headlamps."""
    chrome, glass = [], []
    for side in (-1, 1):
        y = side * 0.32
        bucket = cylinder(f"FogBucket_{side}", 0.065, 0.09, location=(2.12, y, 0.50),
                          rotation=(0, math.radians(90), 0), vertices=40)
        bevel(bucket, width=0.015, segments=3)
        smooth(bucket)
        lens = cylinder(f"FogLens_{side}", 0.055, 0.012, location=(2.17, y, 0.50),
                        rotation=(0, math.radians(90), 0), vertices=40)
        chrome.append(bucket)
        glass.append(lens)
    crown = smooth_curve(1.98, v7.TOP)
    chrome.append(strut("LampBar", (1.98, -0.62, crown + 0.17), (1.98, 0.62, crown + 0.17),
                        radius=0.016))
    return chrome, glass


def build_roadster_v8():
    car = v7.build_roadster_v7()
    body = next(o for o in car["paint"] if o.name == "Body")

    # Swap the single windscreen for the split V screen.
    for o in [o for o in car["glass"] if o.name == "Windscreen"] + \
             [o for o in car["chrome"] if o.name == "WindscreenFrame"]:
        for role in car.values():
            if o in role:
                role.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    g, c = v_windscreen()
    car["glass"] += g
    car["chrome"] += c

    car["paint"].append(hood_ribs(body))
    car["chrome"] += louvres(body)
    car["dark"] = car.get("dark", []) + door_lines(body)
    car["leather"].append(cockpit_roll(body))
    fc, fg = fog_lamps_and_bar()
    car["chrome"] += fc
    car["glass"] += fg
    return car


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)
    car = build_roadster_v8()
    mats = {
        "paint": material("Roadster_Paint", (0.10, 0.11, 0.13, 1), metallic=0.8,
                          roughness=0.28, coat=1.0, coat_roughness=0.03),
        "chrome": material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1),
        "dark": material("Shadow", (0.01, 0.01, 0.012, 1), roughness=0.6),
        "rubber": material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8),
        "glass": material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02,
                          transmission=1.0, ior=1.5),
        "leather": v6.leather(), "seam": v6.leather_seam(),
    }
    for role, objs in car.items():
        for o in objs:
            assign(o, mats[role])
    assign(box("Floor", (60, 60, 0.02), location=(0, 0, -0.01)),
           material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6))
    for objs in car.values():
        for o in objs:
            active(o)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.6), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    reflection_card("CardTop", (7, 2.5), (0, 0, 5.0), target=(0, 0, 0))
    reflection_card("CardSide", (6, 2.0), (0.5, -5.0, 2.5), target=(0, 0, 0.6), strength=3.0)
    cams = {"side": ((0.0, -9.0, 0.8), (0, 0, 0.6), 50),
            "top": ((0.0, -0.01, 9.0), (0, 0, 0.5), 45),
            "front": ((6.5, -2.4, 1.6), (1.6, 0, 0.7), 50),
            "hero": ((4.6, -5.4, 4.0), (-0.2, 0, 0.6), 45)}
    loc, tgt, f = cams[VIEW]
    camera(loc, target=tgt, focal_mm=f)

    report(bpy.context.scene.objects)
    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v8_{VIEW}_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v8.blend"))


if __name__ == "__main__":
    main()
