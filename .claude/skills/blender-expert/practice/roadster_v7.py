"""Practice 12: roadster v7. Flowing pontoon fenders that sweep into the running boards.

Run:
    /root/.venvs/bpy/bin/python roadster_v7.py -- OUT_DIR [--final] [--view side|top|hero]

The reel's classic car has fenders that rise over the front wheel, sweep down
into a running board, and rise again over the rear wheel, as one shape. v3-v6
used separate cycle fenders plus boards. v7 replaces them with ONE loft per side:
  - stations every 3.5 cm along X (fine enough to follow the wheel arches)
  - bottom edge: an arch just clear of each tyre, easing down to the board
  - top edge: smooth_curve (PCHIP) through control points (crown over each wheel)
  - inner side buried in the body, outer side outboard of the tyre
Everything else (leather cockpit, wire wheels, grille, windscreen) is v6.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (new_scene, set_render, material, assign, box, three_point,
                      world_color, camera, render, active, loft_sections, smooth,
                      smooth_curve, bevel)
from qa_mesh import report

import roadster_v6 as v6
import roadster_v5 as v5
import roadster_v4 as v4
import roadster_v3 as v3
import roadster_blockout as rb

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
VIEW = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else "hero"

R = v3.WHEEL_R          # 0.36
AX = v3.AXLE_X          # 1.475
CLEAR = 0.07            # gap between tyre and fender underside
TIP = 2.12              # fender runs from -TIP to +TIP
BOARD_TOP, BOARD_BOTTOM = 0.37, 0.29
Y_IN = 0.52             # inner edge, buried in the body
Y_OUT = 0.90            # outer edge, outboard of the tyre (tyre face at ~0.845)

# Crown of the fender: high over each wheel, low along the board, dipping at the tips.
TOP = [(-TIP, 0.50), (-1.95, 0.70), (-AX, R * 2 + CLEAR + 0.10), (-1.0, 0.66),
       (-0.70, BOARD_TOP), (0.70, BOARD_TOP), (1.0, 0.66),
       (AX, R * 2 + CLEAR + 0.10), (1.95, 0.70), (TIP, 0.50)]
# Outer edge tucks in toward the tips, so the fender reads as a teardrop in plan.
OUTER = [(-TIP, 0.66), (-1.9, 0.86), (-AX, Y_OUT), (AX, Y_OUT), (1.9, 0.86), (TIP, 0.66)]


def _arch_bottom(x):
    """Underside of the fender: an arch clear of the nearer tyre, easing down
    (continuously) to the board level away from the wheels."""
    best = BOARD_BOTTOM
    for xw in (-AX, AX):
        dx = abs(x - xw)
        rr = R + CLEAR
        if dx < rr:
            z = R + math.sqrt(rr * rr - dx * dx)
        else:
            z = R - 0.6 * (dx - rr)            # keeps falling past the arch end
        best = max(best, z)
    return best


def _section(x, side, n=28):
    """Closed rounded-rectangle loop in the YZ plane at station x."""
    bottom = _arch_bottom(x)
    top = max(smooth_curve(x, TOP), bottom + 0.07)
    y_out = smooth_curve(x, OUTER)
    cy, hy = (Y_IN + y_out) / 2, (y_out - Y_IN) / 2
    cz, hz = (top + bottom) / 2, (top - bottom) / 2
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        y = cy + hy * math.copysign(abs(c) ** 0.35, c)
        z = cz + hz * math.copysign(abs(s) ** 0.6, s)
        pts.append((side * y, z))
    if side < 0:
        pts.reverse()      # keep the winding consistent on the mirrored side
    return pts


def pontoon_fenders():
    fenders = []
    n_st = int(2 * TIP / 0.035)
    for side in (-1, 1):
        stations = []
        for i in range(n_st + 1):
            x = -TIP + 2 * TIP * i / n_st
            stations.append((x, _section(x, side)))
        f = loft_sections(f"PontoonFender_{side}", stations)
        smooth(f)
        bevel(f, width=0.01, segments=2)
        fenders.append(f)
    return fenders


def framed_windscreen():
    """Glass panel plus a chrome frame, tilted and bent together.

    Without a frame the glass only shows what it reflects; against a dark world
    it read as a dark plank. The frame is a box minus a smaller box (a ring),
    built flat, then given the same tilt and Simple Deform bend as the glass.
    """
    from blendlib import boolean, apply_transforms, add_mod, apply_all_modifiers
    loc = (0.25, 0, 1.0)
    glass = box("Windscreen", (0.02, 0.96, 0.38), location=loc)
    frame = box("WindscreenFrame", (0.035, 1.04, 0.46), location=loc)
    hole = box("WindscreenFrameHole", (0.08, 0.96, 0.38), location=loc)
    boolean(frame, hole, op='DIFFERENCE', solver='EXACT')
    apply_all_modifiers(frame)
    bpy.data.objects.remove(hole, do_unlink=True)
    from blendlib import densify
    for o in (glass, frame):
        o.rotation_euler[1] = math.radians(-18)
        apply_transforms(o)
        densify(o, levels=4)        # without density the bend only skews the panel
        add_mod(o, 'SIMPLE_DEFORM', 'Bend', deform_method='BEND',
                angle=math.radians(12), deform_axis="Z")
        apply_all_modifiers(o)
    bevel(frame, width=0.004, segments=2)
    return glass, frame


def headlamps_and_bumper():
    """Two big headlamps on stalks over the fender tips, plus a front bumper bar.

    Each lamp: a chrome bucket (cylinder, bevelled) facing +X, a glass lens set
    into its front, and a stalk down to the fender crown. Placed from the
    fender profile (smooth_curve(TOP)), not by guess.
    """
    from blendlib import cylinder, bevel, smooth
    chrome, glass = [], []
    lx = 1.98
    for side in (-1, 1):
        y = side * 0.62
        crown = smooth_curve(lx, TOP)
        lz = crown + 0.30
        rot = (0, math.radians(90), 0)                      # axis along X: faces forward
        bucket = cylinder(f"LampBucket_{side}", 0.13, 0.16, location=(lx, y, lz),
                          rotation=rot, vertices=48)
        bevel(bucket, width=0.03, segments=4)
        smooth(bucket)
        lens = cylinder(f"LampLens_{side}", 0.115, 0.02, location=(lx + 0.08, y, lz),
                        rotation=rot, vertices=48)
        smooth(lens)
        stalk = cylinder(f"LampStalk_{side}", 0.02, lz - crown, location=(lx, y, (lz + crown) / 2))
        chrome += [bucket, stalk]
        glass.append(lens)
    bumper = cylinder("FrontBumper", 0.03, 1.5, location=(TIP + 0.03, 0, 0.36),
                      rotation=(math.radians(90), 0, 0), vertices=24)
    smooth(bumper)
    chrome.append(bumper)
    return chrome, glass


def build_roadster_v7():
    """v6 with pontoon fenders (instead of cycle fenders and running boards)
    and a framed windscreen."""
    car = v6.build_roadster_v6()
    old = [o for o in car["paint"] if o.name.startswith(("FenderOuter_", "RunningBoard_"))]
    old += car["glass"]
    for o in old:
        for role in car.values():
            if o in role:
                role.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    car["paint"] += pontoon_fenders()
    glass, frame = framed_windscreen()
    car["glass"] = [glass]
    car["chrome"].append(frame)
    # The v1 lamps were buried by the v3 proportions; replace them.
    for o in [o for o in car["chrome"] if o.name.startswith("Lamp_")]:
        car["chrome"].remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    lamp_chrome, lamp_glass = headlamps_and_bumper()
    car["chrome"] += lamp_chrome
    car["glass"] += lamp_glass
    return car


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)
    car = build_roadster_v7()
    mats = {
        "paint": material("Roadster_Paint", (0.10, 0.11, 0.13, 1), metallic=0.8,
                          roughness=0.28, coat=1.0, coat_roughness=0.03),
        "chrome": material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1),
        "dark": material("GrilleDark", (0.03, 0.03, 0.035, 1), roughness=0.5),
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
    from blendlib import reflection_card
    reflection_card("CardTop", (7, 2.5), (0, 0, 5.0), target=(0, 0, 0))
    reflection_card("CardSide", (6, 2.0), (0.5, -5.0, 2.5), target=(0, 0, 0.6), strength=3.0)
    if VIEW == "side":
        camera((0.0, -9.0, 0.8), target=(0, 0, 0.6), focal_mm=50)
    elif VIEW == "top":
        camera((0.0, -0.01, 9.0), target=(0, 0, 0.5), focal_mm=45)
    else:
        camera((4.6, -5.4, 4.0), target=(-0.2, 0, 0.6), focal_mm=45)

    report(bpy.context.scene.objects)
    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v7_{VIEW}_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v7.blend"))


if __name__ == "__main__":
    main()
