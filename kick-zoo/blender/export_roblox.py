"""
Kick Zoo - Blender -> Roblox exporter.

Runs the same Blender scene builders as build_assets.py, then writes the result
as Luau ModuleScripts for the Roblox game:

  roblox/src/shared/ModelData.lua  - every animal / prop as a list of Parts
                                     (bone, rest CFrame, size, color) plus all
                                     Blender animation clips sampled per bone.
  roblox/src/shared/AnimData.lua   - the avatar clips (Kick, Cheer) authored in
                                     Blender on an R15-named rig, exported as
                                     Motor6D.Transform keyframes, and the ball Spin.

Run:  blender --background --python export_roblox.py   (or: python export_roblox.py with bpy)

Axis conversion: Blender is Z-up with characters facing -Y and their right
side at -X. Roblox is Y-up, characters face -Z, right side is +X.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion, Vector  # noqa: E402

import build_assets as BA  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "roblox", "src", "shared"))
ANIMAL_SCALE = 3.2   # Blender metres -> studs for animals
PROP_SCALE = 2.5     # Blender metres -> studs for props
SAMPLE_STEP = 2      # sample every 2nd frame (15 fps) for animal clips

# Blender (x, y, z) -> Roblox (-x, z, y)
M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
M3T = M3.transposed()


# --- record what each box() call built, so parts can be rebuilt in Roblox ---
_orig_box = BA.box


def box_meta(name, center, size, color, emit=0.0, rot=(0, 0, 0), taper=None):
    ob = _orig_box(name, center, size, color, emit=emit, rot=rot, taper=taper)
    ob["kz_center"] = list(center)
    ob["kz_size"] = list(size)
    ob["kz_rot"] = list(rot)
    ob["kz_taper"] = taper if taper else 1.0
    ob["kz_color"] = list(color[:3])
    ob["kz_emit"] = emit
    return ob


BA.box = box_meta
_exported = {}
BA.export = lambda path, objs: _exported.__setitem__(os.path.basename(path), objs)


# ------------------------------------------------------------ conversions ---
def conv_rot(m3):
    return M3 @ m3 @ M3T


def conv_mat(m4, scale):
    r = conv_rot(m4.to_3x3().normalized())
    t = M3 @ m4.to_translation() * scale
    return r, t


def cf7(r, t):
    q = r.to_quaternion()
    if q.w < 0:
        q.negate()
    return [round(t.x, 3), round(t.y, 3), round(t.z, 3),
            round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)]


def part_rest(ob):
    c = Vector(ob["kz_center"])
    rx, ry, rz = ob["kz_rot"]
    rot = Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
    return Matrix.Translation(c) @ rot


def part_size(ob, scale):
    sx, sy, sz = ob["kz_size"]
    tp = ob["kz_taper"]
    k = (1 + tp) / 2  # tapered boxes become their average footprint
    # Roblox size axes: (x, y, z) = Blender (x, z, y)
    return [round(sx * k * scale, 3), round(sz * scale, 3), round(sy * k * scale, 3)]


def part_entry(ob, bone_index, rest_world, scale):
    r, t = conv_mat(rest_world, scale)
    col = ob["kz_color"]
    return {
        "b": bone_index,
        "cf": cf7(r, t),
        "s": part_size(ob, scale),
        "c": [int(round(v * 255)) for v in col],
        "n": ob["kz_emit"] > 0,
    }


def tracks_of(idb):
    ad = idb.animation_data
    return [] if not ad else list(ad.nla_tracks)


def activate(idb, act):
    ad = idb.animation_data
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None and len(getattr(act, "slots", [])):
        ad.action_slot = act.slots[0]


def deactivate(idb):
    ad = idb.animation_data
    ad.action = None
    for tr in ad.nla_tracks:
        tr.mute = False


# ---------------------------------------------------------------- animals ---
def export_rig(arm, scale):
    scn = bpy.context.scene
    bones = [pb.name for pb in arm.pose.bones]
    parts = []
    for ob in arm.children_recursive:
        if ob.type != "MESH" or "kz_center" not in ob:
            continue
        parts.append(part_entry(ob, bones.index(ob.parent_bone) + 1, part_rest(ob), scale))

    clips = {}
    for tr in tracks_of(arm):
        act = tr.strips[0].action
        activate(arm, act)
        f0, f1 = (int(v) for v in act.frame_range)
        frames = list(range(f0, f1 + 1, SAMPLE_STEP))
        if frames[-1] != f1:
            frames.append(f1)
        per_bone = {}
        for f in frames:
            scn.frame_set(f)
            for i, pb in enumerate(arm.pose.bones):
                delta = pb.matrix @ pb.bone.matrix_local.inverted()
                r, t = conv_mat(delta, scale)
                per_bone.setdefault(i + 1, []).append(cf7(r, t))
        ident = [0, 0, 0, 0, 0, 0, 1]
        per_bone = {k: v for k, v in per_bone.items() if any(
            max(abs(a - b) for a, b in zip(s, ident)) > 1e-3 for s in v)}
        clips[tr.name] = {"fps": 30 / SAMPLE_STEP, "n": len(frames), "len": (f1 - f0) / 30, "t": per_bone}
        deactivate(arm)
    scn.frame_set(0)
    return {"bones": bones, "parts": parts, "clips": clips}


def export_props():
    BA.build_props()
    props = {}
    for root in _exported["props.glb"]:
        if root.name in ("Star", "Spot"):
            continue
        parts = [part_entry(ob, 0, part_rest(ob), PROP_SCALE) for ob in root.children if "kz_center" in ob]
        props[root.name] = {"bones": [], "parts": parts, "clips": {}}
    props["Treadmill"] = build_treadmill()
    return props


ACCENT = (1.0, 0.0, 1.0)  # placeholder colour, replaced in Roblox by the treadmill tier colour


def build_treadmill():
    """Treadmill: the runner faces -Y (Roblox -Z), the console is in front."""
    BA.reset_scene()
    box = BA.box
    dark, grey, black = BA.hexc("#2b2f3a"), BA.hexc("#9aa3b5"), BA.hexc("#111318")
    obs = [
        box("base", (0, 0, 0.15), (2.2, 4.2, 0.3), grey),
        box("side.L", (1.02, 0, 0.33), (0.16, 4.2, 0.12), ACCENT),
        box("side.R", (-1.02, 0, 0.33), (0.16, 4.2, 0.12), ACCENT),
        box("belt", (0, 0.05, 0.32), (1.8, 3.8, 0.06), dark),
        box("roller.F", (0, -1.95, 0.3), (1.9, 0.25, 0.25), black),
        box("roller.B", (0, 2.0, 0.3), (1.9, 0.25, 0.25), black),
        box("post.L", (0.95, -1.85, 1.1), (0.14, 0.14, 1.6), grey, rot=(0.2, 0, 0)),
        box("post.R", (-0.95, -1.85, 1.1), (0.14, 0.14, 1.6), grey, rot=(0.2, 0, 0)),
        box("rail.L", (0.95, -1.1, 1.45), (0.12, 1.5, 0.12), ACCENT),
        box("rail.R", (-0.95, -1.1, 1.45), (0.12, 1.5, 0.12), ACCENT),
        box("console", (0, -2.0, 1.9), (2.0, 0.35, 0.55), ACCENT, rot=(-0.35, 0, 0)),
        box("screen", (0, -1.83, 1.95), (1.2, 0.04, 0.32), (0.25, 0.9, 1.0), emit=2.0, rot=(-0.35, 0, 0)),
    ]
    return {"bones": [], "parts": [part_entry(ob, 0, part_rest(ob), PROP_SCALE) for ob in obs], "clips": {}}


# ---------------------------------------------------------- R15 avatar rig ---
R15 = [
    # Motor6D name, head, tail, parent   (studs, Blender axes, facing -Y)
    ("Root", (0, 0, 2.0), (0, 0, 2.4), None),
    ("Waist", (0, 0, 2.4), (0, 0, 4.0), "Root"),
    ("Neck", (0, 0, 4.0), (0, 0, 5.0), "Waist"),
    ("LeftShoulder", (1.5, 0, 3.8), (1.5, 0, 2.8), "Waist"),
    ("LeftElbow", (1.5, 0, 2.8), (1.5, 0, 2.0), "LeftShoulder"),
    ("LeftWrist", (1.5, 0, 2.0), (1.5, 0, 1.7), "LeftElbow"),
    ("RightShoulder", (-1.5, 0, 3.8), (-1.5, 0, 2.8), "Waist"),
    ("RightElbow", (-1.5, 0, 2.8), (-1.5, 0, 2.0), "RightShoulder"),
    ("RightWrist", (-1.5, 0, 2.0), (-1.5, 0, 1.7), "RightElbow"),
    ("LeftHip", (0.5, 0, 2.0), (0.5, 0, 1.0), "Root"),
    ("LeftKnee", (0.5, 0, 1.0), (0.5, 0, 0.2), "LeftHip"),
    ("LeftAnkle", (0.5, 0, 0.2), (0.5, 0, 0.0), "LeftKnee"),
    ("RightHip", (-0.5, 0, 2.0), (-0.5, 0, 1.0), "Root"),
    ("RightKnee", (-0.5, 0, 1.0), (-0.5, 0, 0.2), "RightHip"),
    ("RightAnkle", (-0.5, 0, 0.2), (-0.5, 0, 0.0), "RightKnee"),
]


def build_r15():
    BA.reset_scene()
    arm = BA.make_armature("R15", R15)
    # simple block body so the rig can be previewed in Blender
    body = [("Root", (0, 0, 2.2), (2, 1, 0.4)), ("Waist", (0, 0, 3.2), (2, 1, 1.6)),
            ("Neck", (0, 0, 4.6), (1.2, 1.2, 1.2)),
            ("LeftShoulder", (1.5, 0, 3.3), (1, 1, 1)), ("LeftElbow", (1.5, 0, 2.4), (1, 1, 0.8)),
            ("RightShoulder", (-1.5, 0, 3.3), (1, 1, 1)), ("RightElbow", (-1.5, 0, 2.4), (1, 1, 0.8)),
            ("LeftHip", (0.5, 0, 1.5), (1, 1, 1)), ("LeftKnee", (0.5, 0, 0.6), (1, 1, 0.8)),
            ("RightHip", (-0.5, 0, 1.5), (1, 1, 1)), ("RightKnee", (-0.5, 0, 0.6), (1, 1, 0.8)),
            ("RightAnkle", (-0.5, -0.15, 0.1), (1, 1.3, 0.2)), ("LeftAnkle", (0.5, -0.15, 0.1), (1, 1.3, 0.2))]
    for bone, c, s in body:
        BA.attach(BA.box(bone + "_mesh", c, s, (0.9, 0.5, 0.2)), arm, bone)

    # Kick (0.9 s): wind-up, strike on frame 12, follow-through, recover
    c = BA.Clip(arm, "Kick")
    keys = [
        # f  rootZ  waist  neck  lSh   rSh   lEl   rEl   lHip  lKnee rHip  rKnee
        (0, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
        (7, -0.25, -0.25, 0.20, 0.70, -0.70, 0.40, 0.30, 0.15, -0.35, -0.95, -1.55),
        (12, -0.10, 0.20, -0.10, -0.60, 0.75, 0.30, 0.40, -0.10, -0.15, 1.25, -0.15),
        (16, 0.05, 0.30, -0.15, -0.85, 1.00, 0.30, 0.40, -0.10, -0.10, 1.70, 0.00),
        (27, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    ]
    for f, rz, wa, ne, lsh, rsh, lel, rel, lhip, lkn, rhip, rkn in keys:
        c.k(f, "Root", loc=(0, rz, 0))  # bone-local Y is world up for the vertical root bone
        c.k(f, "Waist", swing=wa, twist=0.25 * rhip / 1.7)
        c.k(f, "Neck", swing=ne)
        c.k(f, "LeftShoulder", swing=lsh)
        c.k(f, "RightShoulder", swing=rsh)
        c.k(f, "LeftElbow", swing=lel)
        c.k(f, "RightElbow", swing=rel)
        c.k(f, "LeftHip", swing=lhip)
        c.k(f, "LeftKnee", swing=lkn)
        c.k(f, "RightHip", swing=rhip)
        c.k(f, "RightKnee", swing=rkn)
        c.k(f, "RightAnkle", swing=0.3 * rhip / 1.7)
    c.done()

    # PowerKick (1.5 s): crouch wind-up, jump with a full spin in the air,
    # big flying kick on frame 24, land in a crouch, fist pump.
    c = BA.Clip(arm, "PowerKick")
    TAU = 2 * math.pi
    keys = [
        # f  rootZ spin   waist neck  lSh   rSh   lEl  rEl  lHip  lKnee rHip  rKnee
        (0, 0.0, 0.0, 0.00, 0.00, 0.0, 0.0, 0.0, 0.0, 0.00, 0.00, 0.00, 0.00),
        (7, -0.7, -0.35, 0.35, 0.15, 0.9, -1.0, 0.6, 0.4, 0.70, -1.30, -0.90, -1.70),
        (11, -0.8, -0.45, 0.40, 0.20, 1.1, -1.2, 0.7, 0.5, 0.80, -1.50, -1.10, -1.90),
        (15, 2.6, 0.6, -0.10, -0.10, 2.6, 2.6, 0.4, 0.4, 1.10, -1.80, 0.70, -1.90),
        (19, 3.6, TAU * 0.6, 0.20, 0.00, 0.6, 0.6, 1.4, 1.4, 1.20, -2.00, 1.00, -2.00),
        (22, 3.4, TAU * 0.92, -0.30, 0.10, -0.8, 1.2, 0.3, 0.3, -0.30, -0.80, 0.40, -1.80),
        (24, 3.0, TAU, -0.45, 0.20, -1.2, 1.6, 0.3, 0.2, -0.50, -0.50, 2.30, 0.00),
        (28, 2.0, TAU, -0.40, 0.20, -1.0, 1.4, 0.3, 0.2, -0.40, -0.60, 2.50, 0.05),
        (33, -0.9, TAU, 0.35, -0.10, 0.5, 0.5, 0.6, 0.6, 0.90, -1.60, 0.90, -1.60),
        (38, 0.0, TAU, 0.00, -0.20, 0.0, 2.9, 0.2, 0.7, 0.00, 0.00, 0.00, 0.00),
        (44, 0.0, TAU, 0.00, 0.00, 0.0, 0.0, 0.0, 0.0, 0.00, 0.00, 0.00, 0.00),
    ]
    for f, rz, spin, wa, ne, lsh, rsh, lel, rel, lhip, lkn, rhip, rkn in keys:
        c.k(f, "Root", loc=(0, rz, 0), rot=(0, spin, 0))
        c.k(f, "Waist", swing=wa)
        c.k(f, "Neck", swing=ne)
        c.k(f, "LeftShoulder", swing=lsh, side=0.5 if f in (7, 11, 33) else 0)
        c.k(f, "RightShoulder", swing=rsh, side=-0.5 if f in (7, 11, 33) else 0)
        c.k(f, "LeftElbow", swing=lel)
        c.k(f, "RightElbow", swing=rel)
        c.k(f, "LeftHip", swing=lhip)
        c.k(f, "LeftKnee", swing=lkn)
        c.k(f, "RightHip", swing=rhip)
        c.k(f, "RightKnee", swing=rkn)
        c.k(f, "RightAnkle", swing=0.35 * max(rhip, 0) / 2.3)
    c.done()

    # WeakKick (0.6 s): a small tap with the right foot, strike on frame 7
    c = BA.Clip(arm, "WeakKick")
    for f, rhip, rkn, lsh, rsh, wa in ((0, 0, 0, 0, 0, 0), (4, -0.45, -0.7, 0.25, -0.25, -0.05),
                                       (7, 0.65, -0.1, -0.2, 0.2, 0.08), (11, 0.75, -0.05, -0.25, 0.25, 0.1),
                                       (17, 0, 0, 0, 0, 0)):
        c.k(f, "RightHip", swing=rhip)
        c.k(f, "RightKnee", swing=rkn)
        c.k(f, "LeftShoulder", swing=lsh)
        c.k(f, "RightShoulder", swing=rsh)
        c.k(f, "Waist", swing=wa)
    c.done()

    # FlipKick (1.6 s): the MAX kick. Crouch, jump high, a full 360 flip in the air
    # with an overhead kick on frame 28, land and pose.
    c = BA.Clip(arm, "FlipKick")
    keys = [
        # f  rootZ pitch  waist  lSh   rSh   lHip  lKnee rHip  rKnee
        (0, 0.0, 0.0, 0.00, 0.0, 0.0, 0.00, 0.00, 0.00, 0.00),
        (8, -0.9, 0.25, 0.30, -0.9, -0.9, 0.90, -1.60, 0.90, -1.60),
        (14, 3.2, -0.5, -0.20, 2.8, 2.8, 0.30, -0.30, 0.20, -0.20),
        (20, 5.2, -1.9, 0.30, 1.6, 1.6, 1.30, -2.00, 1.00, -1.90),
        (25, 5.6, -3.0, -0.20, -0.6, -0.6, 0.20, -1.20, 1.60, -1.20),
        (28, 5.4, -3.7, -0.40, -1.4, -1.4, -0.40, -0.80, 2.60, 0.00),
        (33, 4.0, -5.2, 0.20, 0.8, 0.8, 1.20, -1.80, 1.40, -1.80),
        (39, -0.9, -2 * math.pi, 0.35, 0.6, 0.6, 0.90, -1.60, 0.90, -1.60),
        (44, 0.0, -2 * math.pi, 0.00, 2.9, 2.9, 0.00, 0.00, 0.00, 0.00),
        (48, 0.0, -2 * math.pi, 0.00, 0.0, 0.0, 0.00, 0.00, 0.00, 0.00),
    ]
    for f, rz, pitch, wa, lsh, rsh, lhip, lkn, rhip, rkn in keys:
        c.k(f, "Root", loc=(0, rz, 0), rot=(pitch, 0, 0))
        c.k(f, "Waist", swing=wa)
        c.k(f, "LeftShoulder", swing=lsh, side=0.4 if f in (14, 44) else 0)
        c.k(f, "RightShoulder", swing=rsh, side=-0.4 if f in (14, 44) else 0)
        c.k(f, "LeftHip", swing=lhip)
        c.k(f, "LeftKnee", swing=lkn)
        c.k(f, "RightHip", swing=rhip)
        c.k(f, "RightKnee", swing=rkn)
        c.k(f, "RightAnkle", swing=0.3 * max(rhip, 0) / 2.6)
    c.done()

    # Run (0.67 s loop): treadmill running, legs and arms swing opposite
    c = BA.Clip(arm, "Run")
    for f, s in ((0, 1), (10, -1), (20, 1)):
        c.k(f, "LeftHip", swing=0.85 * s)
        c.k(f, "RightHip", swing=-0.85 * s)
        c.k(f, "LeftKnee", swing=-0.25 if s > 0 else -1.3)
        c.k(f, "RightKnee", swing=-1.3 if s > 0 else -0.25)
        c.k(f, "LeftShoulder", swing=-0.75 * s)
        c.k(f, "RightShoulder", swing=0.75 * s)
        c.k(f, "LeftElbow", swing=1.0)
        c.k(f, "RightElbow", swing=1.0)
        c.k(f, "Waist", swing=0.15, twist=0.12 * s)
        c.k(f, "Neck", swing=-0.1)
    for f, z in ((0, 0), (5, 0.25), (10, 0), (15, 0.25), (20, 0)):
        c.k(f, "Root", loc=(0, z, 0))
    c.done()

    # Cheer (1 s): crouch, jump with both arms up, land
    c = BA.Clip(arm, "Cheer")
    for f, z, a, kn in ((0, 0, 0, 0), (6, -0.5, 1.0, -0.8), (12, 1.4, 2.9, -0.3),
                        (18, 1.0, 2.8, -0.5), (24, -0.3, 1.4, -0.6), (30, 0, 0, 0)):
        c.k(f, "Root", loc=(0, z, 0))
        c.k(f, "LeftShoulder", swing=a)
        c.k(f, "RightShoulder", swing=a)
        c.k(f, "LeftElbow", swing=0.3 * a / 2.9)
        c.k(f, "RightElbow", swing=0.3 * a / 2.9)
        c.k(f, "LeftHip", swing=-kn * 0.6)
        c.k(f, "RightHip", swing=-kn * 0.6)
        c.k(f, "LeftKnee", swing=kn)
        c.k(f, "RightKnee", swing=kn)
        c.k(f, "Neck", swing=-0.3 * a / 2.9)
    c.done()
    return arm


def export_avatar_clips(arm):
    scn = bpy.context.scene
    clips = {}
    for tr in tracks_of(arm):
        act = tr.strips[0].action
        activate(arm, act)
        f0, f1 = (int(v) for v in act.frame_range)
        joints = {}
        for f in range(f0, f1 + 1):
            scn.frame_set(f)
            for pb in arm.pose.bones:
                rot_w = (pb.matrix @ pb.bone.matrix_local.inverted()).to_3x3().normalized()
                if pb.parent:
                    par_w = (pb.parent.matrix @ pb.parent.bone.matrix_local.inverted()).to_3x3().normalized()
                    rel = par_w.inverted() @ rot_w
                else:
                    rel = rot_w
                if pb.parent is None:
                    t = M3 @ (pb.head - pb.bone.head_local)
                else:
                    t = Vector((0, 0, 0))
                joints.setdefault(pb.name, []).append(cf7(conv_rot(rel), t))
        ident = [0, 0, 0, 0, 0, 0, 1]
        joints = {k: v for k, v in joints.items() if any(
            max(abs(a - b) for a, b in zip(s, ident)) > 1e-3 for s in v)}
        clips[tr.name] = {"fps": 30, "n": f1 - f0 + 1, "len": (f1 - f0) / 30, "j": joints}
        deactivate(arm)
    return clips


def export_ball_spin():
    BA.build_ball()
    ball = _exported["ball.glb"][0]
    scn = bpy.context.scene
    tr = tracks_of(ball)[0]
    act = tr.strips[0].action
    activate(ball, act)
    f0, f1 = (int(v) for v in act.frame_range)
    keys = []
    for f in range(f0, f1 + 1):
        scn.frame_set(f)
        r = conv_rot(ball.matrix_world.to_3x3().normalized())
        keys.append(cf7(r, Vector((0, 0, 0))))
    deactivate(ball)
    return {"fps": 30, "n": len(keys), "len": (f1 - f0) / 30, "k": keys}


# ------------------------------------------------------------- Luau writer ---
def lua(v, ind=0):
    pad = "  " * ind
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return repr(round(v, 4)) if isinstance(v, float) else str(v)
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, list):
        if all(isinstance(x, (int, float)) for x in v):
            return "{" + ",".join(lua(x) for x in v) + "}"
        return "{\n" + "".join(pad + "  " + lua(x, ind + 1) + ",\n" for x in v) + pad + "}"
    if isinstance(v, dict):
        items = []
        for k, x in v.items():
            key = "[%d]" % k if isinstance(k, int) else ("%s" % k if str(k).isidentifier() else "[%s]" % lua(str(k)))
            items.append(pad + "  " + key + " = " + lua(x, ind + 1) + ",\n")
        return "{\n" + "".join(items) + pad + "}"
    raise TypeError(type(v))


def write_module(path, header, data):
    with open(path, "w") as f:
        f.write("-- GENERATED by kick-zoo/blender/export_roblox.py from the Blender scenes. Do not edit by hand.\n")
        f.write("-- " + header + "\n")
        f.write("return " + lua(data) + "\n")
    print("wrote", path, os.path.getsize(path), "bytes")


def main():
    os.makedirs(OUT, exist_ok=True)
    models = {"animals": {}, "props": {}}
    for key, fn in BA.ANIMALS.items():
        arm = fn()
        models["animals"][key] = export_rig(arm, ANIMAL_SCALE)
    models["props"] = export_props()
    write_module(os.path.join(OUT, "ModelData.lua"),
                 "Parts: b=bone index (0 = model root), cf={x,y,z,qx,qy,qz,qw} rest CFrame, s=size, c=RGB, n=neon. "
                 "Clips: t[bone] = per-sample delta CFrames (part CFrame = model * delta * rest).",
                 models)

    avatar = export_avatar_clips(build_r15())
    anim = {"avatar": avatar, "ballSpin": export_ball_spin(), "kickContact": 12 / 30, "powerKickContact": 24 / 30,
            "contacts": {"WeakKick": 7 / 30, "Kick": 12 / 30, "PowerKick": 24 / 30, "FlipKick": 28 / 30}}
    write_module(os.path.join(OUT, "AnimData.lua"),
                 "avatar[clip].j[Motor6D name] = per-frame Motor6D.Transform {x,y,z,qx,qy,qz,qw} (R15).",
                 anim)

    # sanity check: at the strike frame the right hip must swing the leg forward (-Z in Roblox)
    q = avatar["Kick"]["j"]["RightHip"][12]
    rot = Quaternion((q[6], q[3], q[4], q[5])).to_matrix()
    foot = rot @ Vector((0, -1, 0))
    print("RightHip @strike: foot direction (Roblox axes) =", [round(v, 2) for v in foot])
    assert foot.z < -0.5, "kick goes the wrong way"
    q = avatar["PowerKick"]["j"]["RightHip"][24]
    foot = Quaternion((q[6], q[3], q[4], q[5])).to_matrix() @ Vector((0, -1, 0))
    print("PowerKick RightHip @strike:", [round(v, 2) for v in foot])
    assert foot.z < -0.3, "power kick goes the wrong way"


if __name__ == "__main__":
    main()
