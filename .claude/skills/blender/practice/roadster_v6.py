"""Practice 11: roadster v6. Open cockpit with a tan leather interior, and running boards.

Run:
    /root/.venvs/bpy/bin/python roadster_v6.py -- OUT_DIR [--final]

Builds on v5 (SSK proportions, cycle fenders, wire wheels, barred grille,
bent windscreen). Changes, both taken from the reel's classic car:
  - cockpit: an oval cut behind the windscreen (EXACT boolean, material
    TRANSFER, so the walls take the leather), a tan tub liner, and a bench
    seat back with vertical pleats (one pleat plus an Array modifier)
  - running boards: a bevelled board on each side joining the front and rear
    fenders, at sill height

build_roadster_v6() returns the parts grouped by material role, so other
scenes (merge_final.py) can reuse the whole car.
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
                      apply_transforms, bevel, boolean, smooth)
from qa_mesh import report

import roadster_v5 as v5
import roadster_v4 as v4
import roadster_v3 as v3
import roadster_blockout as rb

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

COCKPIT_X = -0.45      # behind the windscreen (x 0.25) and the cowl
COCKPIT_RX = 0.62      # oval half-length along X
COCKPIT_RY = 0.46      # oval half-width along Y


def leather():
    return material("Leather_Tan", (0.42, 0.22, 0.10, 1), roughness=0.55)


def leather_seam():
    return material("Leather_Seam", (0.22, 0.11, 0.05, 1), roughness=0.6)


def roadster_cockpit(body):
    """Cut the cockpit and fill it: tub liner, bench seat back, pleats."""
    _, _, top = rb.profile(COCKPIT_X)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=COCKPIT_RY, depth=0.6,
                                        location=(COCKPIT_X, 0, top + 0.05))
    cutter = bpy.context.object
    cutter.name = "RoadsterCockpitCutter"
    cutter.scale = (COCKPIT_RX / COCKPIT_RY, 1.0, 1.0)
    apply_transforms(cutter)
    cutter.data.materials.append(leather())
    cutter.hide_render = True
    cutter.hide_viewport = True
    mod = boolean(body, cutter, op='DIFFERENCE', solver='EXACT')
    mod.material_mode = 'TRANSFER'

    floor_z = top + 0.05 - 0.3
    # Tub liner: covers the pocket floor and lower walls in leather.
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=COCKPIT_RY * 0.97, depth=0.14,
                                        location=(COCKPIT_X, 0, floor_z + 0.07))
    tub = bpy.context.object
    tub.name = "RoadsterTub"
    tub.scale = (COCKPIT_RX / COCKPIT_RY * 0.97, 1.0, 1.0)
    apply_transforms(tub)
    bevel(tub, width=0.02, segments=2)

    # Bench seat: cushion and back, near the rear of the opening.
    seat_x = COCKPIT_X - COCKPIT_RX * 0.55
    cushion = box("SeatCushion", (0.40, COCKPIT_RY * 1.6, 0.10),
                  location=(seat_x + 0.12, 0, floor_z + 0.19))
    bevel(cushion, width=0.035, segments=3)
    # Keep the back below the body line: the reel's seat sits low in the tub.
    back = box("SeatBack", (0.12, COCKPIT_RY * 1.6, 0.28),
               location=(seat_x - 0.08, 0, floor_z + 0.20))
    back.rotation_euler[1] = math.radians(-12)
    apply_transforms(back)
    bevel(back, width=0.04, segments=3)

    # Pleats: one raised strip, repeated across the seat back with an Array.
    n = 9
    span = COCKPIT_RY * 1.5
    pleat = box("SeatPleats", (0.03, 0.012, 0.24),
                location=(seat_x - 0.02, -span / 2, floor_z + 0.20))
    pleat.rotation_euler[1] = math.radians(-12)
    apply_transforms(pleat)
    add_mod(pleat, 'ARRAY', 'Pleats', count=n, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(0, span / (n - 1), 0))
    apply_all_modifiers(pleat)
    bevel(pleat, width=0.004, segments=1)
    return cutter, {"leather": [tub, cushion, back], "seam": [pleat]}


def running_boards():
    """A board on each side between the front and rear fenders, at sill height."""
    boards = []
    front_edge = v3.AXLE_X - (v3.WHEEL_R + 0.09)
    rear_edge = -v3.AXLE_X + (v3.WHEEL_R + 0.09)
    length = front_edge - rear_edge
    for side in (-1, 1):
        b = box(f"RunningBoard_{side}", (length + 0.06, 0.24, 0.035),
                location=((front_edge + rear_edge) / 2, side * (v3.TRACK_Y + 0.02), 0.30))
        bevel(b, width=0.012, segments=3)
        boards.append(b)
    return boards


def build_roadster_v6():
    """The whole v6 car. Returns {role: [objects]} for material assignment."""
    body = rb.build_body()
    cutter, cockpit = roadster_cockpit(body)
    fenders = v3.build_fenders()
    boards = running_boards()
    tires, wheel_metal = v5.build_wire_wheels()
    for d in rb.build_details():
        if d.name in ("Grille", "Windscreen"):
            bpy.data.objects.remove(d, do_unlink=True)
    lamps = [o for o in bpy.context.scene.objects if o.name.startswith("Lamp_")]
    grille = v4.build_grille()
    windscreen = v4.build_windscreen()
    return {"paint": [body] + fenders + boards,
            "chrome": lamps + grille[1:] + wheel_metal,
            "dark": [grille[0]], "rubber": tires, "glass": [windscreen],
            "leather": cockpit["leather"], "seam": cockpit["seam"]}


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    car = build_roadster_v6()
    mats = {
        "paint": material("Roadster_Paint", (0.10, 0.11, 0.13, 1), metallic=0.8,
                          roughness=0.28, coat=1.0, coat_roughness=0.03),
        "chrome": material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1),
        "dark": material("GrilleDark", (0.03, 0.03, 0.035, 1), roughness=0.5),
        "rubber": material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8),
        "glass": material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02,
                          transmission=1.0, ior=1.5),
        "leather": leather(),
        "seam": leather_seam(),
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
    # High three-quarter from the front-left: shows the interior and the boards.
    camera((4.6, -5.4, 4.0), target=(-0.2, 0, 0.6), focal_mm=45)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"roadster_v6_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "roadster_v6.blend"))


if __name__ == "__main__":
    main()
