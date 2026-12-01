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

# 1. Reference in numbers: a small single-storey house.
DIMS = {"length": 8.0, "width": 6.0, "height": 2.9, "wall": 0.25}
WIN_W, WIN_H, SILL = 1.2, 1.3, 0.9         # window opening, sill height
N_WIN = 3                                   # windows on the long front wall
DOOR_W, DOOR_H = 1.0, 2.1
STEP_RISE, STEP_RUN, N_STEPS = 0.17, 0.30, 3


def build():
    """Walls as boxes, openings by boolean (hidden cutters), window frames by an Array,
    steps by an Array offset in X and Z (domains.md notes under test)."""
    L, W, H, T = DIMS["length"], DIMS["width"], DIMS["height"], DIMS["wall"]
    floor_z = N_STEPS * STEP_RISE
    walls = []
    walls.append(box("WallFront", (L, T, H), location=(0, -W / 2 + T / 2, floor_z + H / 2)))
    walls.append(box("WallBack", (L, T, H), location=(0, W / 2 - T / 2, floor_z + H / 2)))
    walls.append(box("WallLeft", (T, W - 2 * T, H), location=(-L / 2 + T / 2, 0, floor_z + H / 2)))
    walls.append(box("WallRight", (T, W - 2 * T, H), location=(L / 2 - T / 2, 0, floor_z + H / 2)))
    # A plinth from the ground up to the floor: a 0.2 m slab at floor height floated
    # 0.31 m above the ground (the hero shot's shadow hid it; the close-up showed it).
    slab = box("Slab", (L + 0.4, W + 0.4, floor_z), location=(0, 0, floor_z / 2))
    roof = box("Roof", (L + 0.6, W + 0.6, 0.25), location=(0, 0, floor_z + H + 0.125))

    front = walls[0]
    # Window openings: one cutter, repeated by an Array, then one boolean.
    # Lay out openings together so they cannot overlap: windows in the left part,
    # the door on the right, a clear gap between (the first layout put the door
    # into the third window; the volume check caught it).
    step, first = 1.7, -L / 2 + 1.4
    door_x = first + (N_WIN - 1) * step + WIN_W / 2 + 0.6 + DOOR_W / 2
    assert door_x + DOOR_W / 2 < L / 2 - T - 0.2, "door does not fit after the windows"
    cut = box("WinCutter", (WIN_W, T * 3, WIN_H),
              location=(first, -W / 2 + T / 2, floor_z + SILL + WIN_H / 2))
    add_mod(cut, 'ARRAY', 'Row', count=N_WIN, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(step, 0, 0))
    apply_all_modifiers(cut)
    hide_helper(cut)
    boolean(front, cut)
    door = box("DoorCutter", (DOOR_W, T * 3, DOOR_H),
               location=(door_x, -W / 2 + T / 2, floor_z + DOOR_H / 2 - 0.01))
    hide_helper(door)
    boolean(front, door)
    apply_all_modifiers(front)

    # Window frames: box minus box (the skill's "frames for thin parts"), arrayed.
    frame = box("WinFrames", (WIN_W, 0.08, WIN_H),
                location=(first, -W / 2 + T / 2, floor_z + SILL + WIN_H / 2))
    hole = box("FrameHole", (WIN_W - 0.12, 0.3, WIN_H - 0.12), location=frame.location)
    boolean(frame, hole); apply_all_modifiers(frame)
    bpy.data.objects.remove(hole, do_unlink=True)
    add_mod(frame, 'ARRAY', 'Row', count=N_WIN, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(step, 0, 0))
    apply_all_modifiers(frame)
    glass = box("WinGlass", (WIN_W - 0.12, 0.02, WIN_H - 0.12), location=frame.location)
    glass.location = (first, -W / 2 + T / 2, floor_z + SILL + WIN_H / 2)
    add_mod(glass, 'ARRAY', 'Row', count=N_WIN, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(step, 0, 0))
    apply_all_modifiers(glass)

    # Steps up to the door: one step, Array offset in X? No: the steps run toward -Y
    # (out from the door) and down in Z, so offset (0, -run, -rise).
    step0 = box("Steps", (DOOR_W + 0.4, STEP_RUN, STEP_RISE),
                # Start at the plinth edge, not on top of it: overlapping coplanar
                # top faces rendered as a black strip in Cycles.
                location=(door.location.x, -(W / 2 + 0.2) - STEP_RUN / 2,
                          floor_z - STEP_RISE / 2))
    add_mod(step0, 'ARRAY', 'Flight', count=N_STEPS, use_relative_offset=False,
            use_constant_offset=True, constant_offset_displace=(0, -STEP_RUN, -STEP_RISE))
    apply_all_modifiers(step0)
    for o in walls + [slab, roof, frame]:
        bevel(o, width=0.01, segments=2)
    return {"paint": walls, "concrete": [slab, roof, step0], "frame": [frame], "glass": [glass]}


def materials():
    return {"paint": material("Plaster", (0.82, 0.80, 0.76, 1), roughness=0.85),
            "concrete": material("Concrete", (0.45, 0.45, 0.46, 1), roughness=0.9),
            "frame": material("FrameDark", (0.06, 0.06, 0.07, 1), roughness=0.4),
            "glass": material("Glass", (0.9, 0.95, 1.0, 1), roughness=0.02,
                              transmission=1.0, ior=1.5)}


def measure(parts):
    """Openings really cut, steps really descend, frames sit in the openings."""
    fails = []
    front = bpy.data.objects["WallFront"]
    import bmesh
    bm = bmesh.new(); bm.from_mesh(front.data)
    # A wall with N_WIN windows and a door has more than the 6 faces of a plain box.
    if len(bm.faces) <= 6:
        fails.append("front wall has no openings")
    vol = bm.calc_volume(); bm.free()
    L, H, T = DIMS["length"], DIMS["height"], DIMS["wall"]
    expected = L * H * T - N_WIN * WIN_W * WIN_H * T - DOOR_W * DOOR_H * T
    if abs(vol - expected) / expected > 0.03:
        fails.append(f"front wall volume {vol:.3f} m3, expected {expected:.3f} (openings wrong)")
    steps = parts["concrete"][2]
    zs = sorted({round((steps.matrix_world @ v.co).z, 3) for v in steps.data.vertices})
    if min(zs) > 0.02:
        fails.append(f"steps do not reach the ground (lowest z {min(zs):.3f})")
    slab = bpy.data.objects["Slab"]
    sz = min((slab.matrix_world @ v.co).z for v in slab.data.vertices)
    if sz > 0.01:
        fails.append(f"plinth floats {sz:.3f} m above the ground")
    door = bpy.data.objects["DoorCutter"]
    sx = sum((steps.matrix_world @ v.co).x for v in steps.data.vertices) / len(steps.data.vertices)
    if abs(sx - door.location.x) > 0.01:
        fails.append(f"steps centred at x={sx:.3f}, door at x={door.location.x:.3f}")
    return fails


VIEWS = {
    "hero": ((11.0, -13.0, 6.0), (0, 0, 1.6), 40),
    "door": ((4.6, -6.5, 1.6), (2.3, -3.0, 1.0), 35),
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

    bpy.ops.object.light_add(type='SUN', location=(5, -8, 10))
    sun = bpy.context.object
    sun.data.energy = 4.0
    aim(sun, (0, 0, 0))
    world_color((0.55, 0.65, 0.8), 0.8)
    assign(box("Ground", (80, 80, 0.02), location=(0, 0, -0.01)),
           material("Grass", (0.12, 0.22, 0.08, 1), roughness=0.95))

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
