"""
Kick Zoo - Blender asset builder.

Builds every 3D model and every animation used by the game, then exports
them as .glb files into ../assets/.

Run with Blender (any 4.4+ / 5.x):
    blender --background --python build_assets.py
or with the `bpy` Python module:
    python build_assets.py

Conventions (Blender space): Z is up, characters face -Y (towards the camera
in Blender's front view). The glTF exporter converts to Y-up for three.js.
Animations run at 30 fps and are stored as NLA tracks, one per clip, so each
clip shows up as a named animation in the .glb.
"""
import math
import os
import sys

import bpy  # noqa: E402  (must come before bmesh/mathutils)
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets"))
FPS = 30


# ---------------------------------------------------------------- helpers ---
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mat_cache.clear()
    _sign_cache.clear()
    scn = bpy.context.scene
    scn.render.fps = FPS
    scn.frame_start = 0
    return scn


_mat_cache = {}


def mat(color, emit=0.0, rough=0.6):
    key = (tuple(round(c, 3) for c in color), emit, rough)
    if key in _mat_cache:
        return _mat_cache[key]
    m = bpy.data.materials.new("M_%02x%02x%02x" % tuple(int(c * 255) for c in color[:3]))
    m.diffuse_color = (*color[:3], 1.0)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        if emit > 0:
            bsdf.inputs["Emission Color"].default_value = (*color[:3], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
    _mat_cache[key] = m
    return m


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def box(name, center, size, color, emit=0.0, rot=(0, 0, 0), taper=None):
    """Axis-aligned box built in world coordinates (object origin at world 0)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    m = (Matrix.Translation(Vector(center))
         @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y")
         @ Matrix.Rotation(rot[0], 4, "X")
         @ Matrix.Diagonal((*size, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    if taper:  # shrink the top face (for horns, ears, flames)
        top = max(v.co.z for v in bm.verts)
        c = Vector(center)
        for v in bm.verts:
            if abs(v.co.z - top) < 1e-4:
                v.co.x = c.x + (v.co.x - c.x) * taper
                v.co.y = c.y + (v.co.y - c.y) * taper
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat(color, emit))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def make_armature(name, bones):
    """bones: list of (name, head, tail, parent_or_None)."""
    arm_data = bpy.data.armatures.new(name + "_Rig")
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    for bname, head, tail, parent in bones:
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent:
            b.parent = eb[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def attach(obj, arm, bone):
    """Rigidly parent a world-space mesh to a bone, keeping it in place."""
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = Matrix.Identity(4)


_sign_cache = {}


def fwd_sign(arm, bone):
    """+1 if a positive local-X rotation moves the bone's tail towards -Y
    (the character's front) or, for horizontal bones, upwards."""
    key = (arm.name, bone)
    if key in _sign_cache:
        return _sign_cache[key]
    pb = arm.pose.bones[bone]
    old = pb.rotation_euler.copy()
    pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    t0 = arm.matrix_world @ pb.tail
    pb.rotation_euler = (0.3, 0, 0)
    bpy.context.view_layer.update()
    t1 = arm.matrix_world @ pb.tail
    pb.rotation_euler = old
    bpy.context.view_layer.update()
    d = t1 - t0
    vertical = abs((pb.bone.tail_local - pb.bone.head_local).normalized().z) > 0.7
    s = (1 if d.y < 0 else -1) if vertical else (1 if d.z > 0 else -1)
    _sign_cache[key] = s
    return s


# Note: pose-bone loc/rot are in the bone's local axes. For the upright root/hips bones,
# local Y is world up, so jumps use loc=(0, z, 0) and turns use rot=(0, spin, 0).
class Clip:
    """Small keyframing helper: k(frame, bone, rot=(x,y,z), loc=(x,y,z))."""

    def __init__(self, arm, name):
        self.arm, self.name = arm, name
        ad = arm.animation_data_create()
        ad.action = None
        for pb in arm.pose.bones:
            pb.rotation_euler = (0, 0, 0)
            pb.location = (0, 0, 0)
            pb.scale = (1, 1, 1)

    def k(self, f, bone, rot=None, loc=None, scale=None, swing=None, side=None, twist=None):
        pb = self.arm.pose.bones[bone]
        if swing is not None or side is not None or twist is not None:
            s = fwd_sign(self.arm, bone)
            pb.rotation_euler = ((swing or 0) * s, twist or 0, side or 0)
            pb.keyframe_insert("rotation_euler", frame=f)
        if rot is not None:
            pb.rotation_euler = rot
            pb.keyframe_insert("rotation_euler", frame=f)
        if loc is not None:
            pb.location = loc
            pb.keyframe_insert("location", frame=f)
        if scale is not None:
            pb.scale = scale
            pb.keyframe_insert("scale", frame=f)

    def done(self, linear=False):
        ad = self.arm.animation_data
        act = ad.action
        act.name = self.name
        act.use_fake_user = True
        if linear:
            set_interp(act, "LINEAR")
        tr = ad.nla_tracks.new()
        tr.name = self.name
        start = int(act.frame_range[0])
        tr.strips.new(self.name, start, act)
        ad.action = None
        return act


def set_interp(act, mode):
    def fcurves(a):
        if hasattr(a, "fcurves") and len(getattr(a, "fcurves", [])):
            return list(a.fcurves)
        out = []
        for layer in getattr(a, "layers", []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out
    for fc in fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = mode


def export(path, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
        for c in o.children_recursive:
            c.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_animation_mode="NLA_TRACKS",
        export_force_sampling=True,
        export_frame_step=1,
        export_apply=False,
        export_yup=True,
    )
    print("exported", path, os.path.getsize(path), "bytes")


# ------------------------------------------------------------------ player ---
def build_player():
    reset_scene()
    skin = hexc("#f2c08a")
    jersey = hexc("#ff6b1a")
    stripe = hexc("#ffffff")
    shorts = hexc("#1d3fa8")
    sock = hexc("#ffffff")
    shoe = hexc("#1a1a1a")
    hair = hexc("#5a3216")

    arm = make_armature("Player", [
        ("root", (0, 0, 0), (0, 0, 0.4), None),
        ("hips", (0, 0, 0.9), (0, 0, 1.0), "root"),
        ("torso", (0, 0, 1.0), (0, 0, 1.7), "hips"),
        ("head", (0, 0, 1.72), (0, 0, 2.25), "torso"),
        ("arm.L", (0.6, 0, 1.62), (0.6, 0, 0.95), "torso"),
        ("arm.R", (-0.6, 0, 1.62), (-0.6, 0, 0.95), "torso"),
        ("leg.L", (0.22, 0, 0.9), (0.22, 0, 0.08), "hips"),
        ("leg.R", (-0.22, 0, 0.9), (-0.22, 0, 0.08), "hips"),
    ])

    parts = [
        # torso / jersey
        (box("torso", (0, 0, 1.3), (0.92, 0.46, 0.8), jersey), "torso"),
        (box("stripe", (0, -0.235, 1.3), (0.18, 0.02, 0.8), stripe), "torso"),
        (box("number", (0, 0.235, 1.38), (0.3, 0.02, 0.36), stripe), "torso"),
        (box("belt", (0, 0, 0.92), (0.9, 0.44, 0.08), shorts), "hips"),
        # head
        (box("head", (0, 0, 1.97), (0.52, 0.5, 0.5), skin), "head"),
        (box("hair", (0, 0.03, 2.24), (0.56, 0.56, 0.12), hair), "head"),
        (box("hairback", (0, 0.24, 2.05), (0.56, 0.08, 0.34), hair), "head"),
        (box("eye.L", (0.12, -0.255, 2.0), (0.08, 0.02, 0.11), shoe), "head"),
        (box("eye.R", (-0.12, -0.255, 2.0), (0.08, 0.02, 0.11), shoe), "head"),
        (box("mouth", (0, -0.255, 1.86), (0.18, 0.02, 0.04), hexc("#8a2b1a")), "head"),
        # arms
        (box("sleeve.L", (0.6, 0, 1.48), (0.3, 0.32, 0.3), jersey), "arm.L"),
        (box("hand.L", (0.6, 0, 1.15), (0.26, 0.28, 0.42), skin), "arm.L"),
        (box("sleeve.R", (-0.6, 0, 1.48), (0.3, 0.32, 0.3), jersey), "arm.R"),
        (box("hand.R", (-0.6, 0, 1.15), (0.26, 0.28, 0.42), skin), "arm.R"),
    ]
    for side, x in (("L", 0.22), ("R", -0.22)):
        parts += [
            (box("shorts." + side, (x, 0, 0.72), (0.4, 0.42, 0.34), shorts), "leg." + side),
            (box("knee." + side, (x, 0, 0.47), (0.32, 0.34, 0.18), skin), "leg." + side),
            (box("sock." + side, (x, 0, 0.25), (0.33, 0.35, 0.28), sock), "leg." + side),
            (box("shoe." + side, (x, -0.07, 0.06), (0.36, 0.5, 0.14), shoe), "leg." + side),
        ]
    for ob, bone in parts:
        attach(ob, arm, bone)

    # --- Idle (2 s loop): breathing, small arm sway
    c = Clip(arm, "Idle")
    for f, t in ((0, 0), (30, 1), (60, 0)):
        c.k(f, "hips", loc=(0, -0.03 * t, 0))
        c.k(f, "torso", swing=0.03 * t)
        c.k(f, "head", swing=-0.05 * t, side=0.04 * t)
        c.k(f, "arm.L", swing=0.08 * t, twist=0, side=0)
        c.k(f, "arm.R", swing=-0.08 * t)
        c.k(f, "leg.L", swing=0)
        c.k(f, "leg.R", swing=0)
    c.done()

    # --- Kick (0.9 s): wind-up, strike at frame 12, follow-through, recover
    c = Clip(arm, "Kick")
    keys = [
        #  f  hipsZ  torso  head   armL   armR   legL   legR
        (0, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
        (7, -0.08, -0.25, 0.15, 0.60, -0.70, 0.10, -1.15),   # wind-up: right leg back
        (12, -0.02, 0.15, -0.05, -0.55, 0.65, -0.15, 1.35),  # strike!
        (16, 0.05, 0.25, -0.10, -0.80, 0.90, -0.10, 1.75),   # follow-through
        (27, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    ]
    for f, hz, to, he, al, ar, ll, lr in keys:
        c.k(f, "hips", loc=(0, hz, 0))
        c.k(f, "torso", swing=to, twist=0.2 * (lr / 1.75))
        c.k(f, "head", swing=he)
        c.k(f, "arm.L", swing=al, side=-0.35 * abs(al))
        c.k(f, "arm.R", swing=ar, side=0.35 * abs(ar))
        c.k(f, "leg.L", swing=ll)
        c.k(f, "leg.R", swing=lr)
    c.done()

    # --- Cheer (1 s): jump with both arms up
    c = Clip(arm, "Cheer")
    for f, z, a, l in ((0, 0, 0, 0), (6, -0.12, 1.2, 0.2), (12, 0.55, 2.9, -0.35),
                       (18, 0.35, 2.7, -0.2), (24, -0.08, 1.5, 0.1), (30, 0, 0, 0)):
        c.k(f, "root", loc=(0, z, 0))
        c.k(f, "arm.L", swing=a, side=-0.3 * a / 2.9)
        c.k(f, "arm.R", swing=a, side=0.3 * a / 2.9)
        c.k(f, "leg.L", swing=l)
        c.k(f, "leg.R", swing=-l * 0.5)
        c.k(f, "head", swing=-0.25 * a / 2.9)
    c.done()

    # --- Run (0.6 s loop) - used for the short run-up before the kick
    c = Clip(arm, "Run")
    for f, s in ((0, 1), (9, -1), (18, 1)):
        c.k(f, "leg.L", swing=0.8 * s)
        c.k(f, "leg.R", swing=-0.8 * s)
        c.k(f, "arm.L", swing=-0.7 * s)
        c.k(f, "arm.R", swing=0.7 * s)
        c.k(f, "torso", swing=0.18)
    for f, z in ((0, 0), (4, 0.08), (9, 0), (13, 0.08), (18, 0)):
        c.k(f, "root", loc=(0, z, 0))
    c.done()

    export(os.path.join(OUT, "player.glb"), [arm])


# -------------------------------------------------------------------- ball ---
def build_ball():
    reset_scene()
    me = bpy.data.meshes.new("Ball")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.32)
    # original icosahedron vertices have 5 neighbours -> colour their fan black
    bm.verts.ensure_lookup_table()
    pent = {v for v in bm.verts if len(v.link_edges) == 5}
    for fc in bm.faces:
        fc.material_index = 1 if any(v in pent for v in fc.verts) else 0
        fc.smooth = False
    bm.to_mesh(me)
    bm.free()
    ball = bpy.data.objects.new("Ball", me)
    bpy.context.scene.collection.objects.link(ball)
    me.materials.append(mat(hexc("#f8f8f8"), rough=0.4))
    me.materials.append(mat(hexc("#151515"), rough=0.4))

    ad = ball.animation_data_create()
    ball.rotation_mode = "XYZ"
    for f, a in ((0, 0.0), (15, math.pi), (30, 2 * math.pi)):
        ball.rotation_euler = (-a, 0, 0)
        ball.keyframe_insert("rotation_euler", frame=f)
    act = ad.action
    act.name = "Spin"
    set_interp(act, "LINEAR")
    tr = ad.nla_tracks.new()
    tr.name = "Spin"
    tr.strips.new("Spin", 0, act)
    ad.action = None
    ball.rotation_euler = (0, 0, 0)
    export(os.path.join(OUT, "ball.glb"), [ball])


# ----------------------------------------------------------------- animals ---
def eyes(head_c, head_s, color=(0.05, 0.05, 0.05), spread=0.55, h=0.12, white=True):
    hx, hy, hz = head_c
    sx, sy, sz = head_s
    out = []
    for s in (1, -1):
        x = hx + s * sx * spread * 0.5
        if white:
            out.append(box("eyew", (x, hy - sy / 2 - 0.006, hz + sz * h), (sx * 0.22, 0.02, sz * 0.26), (1, 1, 1)))
        out.append(box("eye", (x - s * sx * 0.03, hy - sy / 2 - 0.018, hz + sz * h - 0.01), (sx * 0.12, 0.02, sz * 0.16), color))
    return out


def quadruped(name, body, leg_h, head, color, head_color=None, leg_color=None,
              tail=None, extras=(), wings=None, neck=0.0):
    """Generic blocky four-legged animal.
    body=(w,d,h)  head=(w,d,h)  tail=(len, color)  extras=[(bone, center, size, color, kwargs)]."""
    reset_scene()
    bw, bd, bh = body
    hw, hd, hh = head
    bz = leg_h + bh / 2
    head_c = (0, -bd / 2 - hd * 0.35, leg_h + bh + hh * 0.3 + neck)
    lx, ly = bw / 2 - 0.12, bd / 2 - 0.14

    bones = [
        ("root", (0, 0, 0), (0, 0, 0.3), None),
        ("body", (0, 0, leg_h), (0, 0, leg_h + bh), "root"),
        ("head", (0, head_c[1], head_c[2] - hh / 2), (0, head_c[1], head_c[2] + hh / 2), "body"),
    ]
    for tag, x, y in (("fl", lx, -ly), ("fr", -lx, -ly), ("bl", lx, ly), ("br", -lx, ly)):
        bones.append(("leg." + tag, (x, y, leg_h + 0.02), (x, y, 0.0), "body"))
    if tail:
        bones.append(("tail", (0, bd / 2, bz + bh * 0.2), (0, bd / 2 + tail[0], bz + bh * 0.45), "body"))
    if wings:
        bones.append(("wing.L", (bw / 2, 0, leg_h + bh), (bw / 2 + wings[0], 0, leg_h + bh + 0.1), "body"))
        bones.append(("wing.R", (-bw / 2, 0, leg_h + bh), (-bw / 2 - wings[0], 0, leg_h + bh + 0.1), "body"))
    arm = make_armature(name, bones)

    parts = [(box("body", (0, 0, bz), body, color), "body"),
             (box("head", head_c, head, head_color or color), "head")]
    parts += [(e, "head") for e in eyes(head_c, head)]
    if neck > 0:
        parts.append((box("neck", (0, -bd / 2 + 0.05, leg_h + bh + neck / 2), (hw * 0.6, hd * 0.6, neck + 0.1), color), "body"))
    for tag, x, y in (("fl", lx, -ly), ("fr", -lx, -ly), ("bl", lx, ly), ("br", -lx, ly)):
        parts.append((box("leg", (x, y, leg_h / 2), (0.2, 0.2, leg_h + 0.02), leg_color or color), "leg." + tag))
    if tail:
        L, tc = tail
        parts.append((box("tail", (0, bd / 2 + L / 2, bz + bh * 0.32), (0.14, L, 0.14), tc, rot=(0.45, 0, 0)), "tail"))
    if wings:
        L, wc = wings
        parts.append((box("wingL", (bw / 2 + L / 2, 0, leg_h + bh + 0.05), (L, bd * 0.6, 0.06), wc), "wing.L"))
        parts.append((box("wingR", (-bw / 2 - L / 2, 0, leg_h + bh + 0.05), (L, bd * 0.6, 0.06), wc), "wing.R"))
    for bone, c, s, col, kw in extras:
        c = tuple(c[i] + (head_c[i] if bone == "head" else 0) for i in range(3))
        parts.append((box("x", c, s, col, **kw), bone))
    for ob, bone in parts:
        attach(ob, arm, bone)
    animal_clips(arm, quad=True, has_tail=bool(tail), has_wings=bool(wings))
    return arm


def biped(name, body, leg_h, head, color, head_color=None, leg_color=(1, 0.6, 0.1),
          wing_color=None, extras=()):
    """Blocky bird-like two-legged animal (chick, penguin...)."""
    reset_scene()
    bw, bd, bh = body
    hw, hd, hh = head
    bz = leg_h + bh / 2
    head_c = (0, -0.03, leg_h + bh + hh / 2 - 0.04)
    bones = [
        ("root", (0, 0, 0), (0, 0, 0.3), None),
        ("body", (0, 0, leg_h), (0, 0, leg_h + bh), "root"),
        ("head", (0, head_c[1], head_c[2] - hh / 2), (0, head_c[1], head_c[2] + hh / 2), "body"),
        ("leg.fl", (0.14, 0, leg_h + 0.02), (0.14, 0, 0), "body"),
        ("leg.fr", (-0.14, 0, leg_h + 0.02), (-0.14, 0, 0), "body"),
        ("wing.L", (bw / 2, 0, bz + bh * 0.3), (bw / 2, 0, bz - bh * 0.3), "body"),
        ("wing.R", (-bw / 2, 0, bz + bh * 0.3), (-bw / 2, 0, bz - bh * 0.3), "body"),
    ]
    arm = make_armature(name, bones)
    wc = wing_color or color
    parts = [(box("body", (0, 0, bz), body, color), "body"),
             (box("head", head_c, head, head_color or color), "head"),
             (box("wingL", (bw / 2 + 0.04, 0.02, bz), (0.08, bd * 0.7, bh * 0.6), wc), "wing.L"),
             (box("wingR", (-bw / 2 - 0.04, 0.02, bz), (0.08, bd * 0.7, bh * 0.6), wc), "wing.R")]
    parts += [(e, "head") for e in eyes(head_c, head)]
    for tag, x in (("fl", 0.14), ("fr", -0.14)):
        parts.append((box("leg", (x, 0, leg_h / 2), (0.08, 0.08, leg_h + 0.02), leg_color), "leg." + tag))
        parts.append((box("foot", (x, -0.07, 0.03), (0.16, 0.2, 0.06), leg_color), "leg." + tag))
    for bone, c, s, col, kw in extras:
        c = tuple(c[i] + (head_c[i] if bone == "head" else 0) for i in range(3))
        parts.append((box("x", c, s, col, **kw), bone))
    for ob, bone in parts:
        attach(ob, arm, bone)
    animal_clips(arm, quad=False, has_tail=False, has_wings=True)
    return arm


def animal_clips(arm, quad, has_tail, has_wings):
    legs = ["leg.fl", "leg.fr", "leg.bl", "leg.br"] if quad else ["leg.fl", "leg.fr"]

    # Idle (2 s loop): breathe, look around, wag
    c = Clip(arm, "Idle")
    for f, t in ((0, 0), (15, 1), (30, 0), (45, -1), (60, 0)):
        c.k(f, "body", scale=(1 + 0.03 * abs(t), 1, 1 - 0.03 * abs(t)))
        c.k(f, "head", side=0.25 * t, swing=0.06 * abs(t))
        for lg in legs:
            c.k(f, lg, swing=0)
        if has_tail:
            c.k(f, "tail", rot=(0, 0, 0.5 * t))
        if has_wings:
            c.k(f, "wing.L", rot=(0, 0.15 * abs(t), 0))
            c.k(f, "wing.R", rot=(0, -0.15 * abs(t), 0))
    c.done()

    # Happy (1 s): squash, jump with a spin, flap, land
    c = Clip(arm, "Happy")
    keys = ((0, 0, 0, 1.0), (5, -0.05, 0, 0.8), (13, 0.9, math.pi, 1.1),
            (21, 0.1, 2 * math.pi, 1.0), (25, -0.05, 2 * math.pi, 0.85), (30, 0, 2 * math.pi, 1.0))
    for f, z, spin, sq in keys:
        c.k(f, "root", loc=(0, z, 0), rot=(0, spin, 0))
        c.k(f, "body", scale=(1 / math.sqrt(sq), 1 / math.sqrt(sq), sq))
        air = 1.0 if 0.3 < z else 0.0
        c.k(f, "head", swing=-0.35 * air, side=0)
        for i, lg in enumerate(legs):
            c.k(f, lg, swing=(0.6 if i % 2 == 0 else -0.6) * air)
        if has_tail:
            c.k(f, "tail", rot=(0, 0, 0.8 * air))
        if has_wings:
            c.k(f, "wing.L", rot=(0, 1.1 * air, 0))
            c.k(f, "wing.R", rot=(0, -1.1 * air, 0))
    # extra wing flaps mid-air
    if has_wings:
        for f, a in ((9, 0.2), (17, 0.2)):
            c.k(f, "wing.L", rot=(0, a, 0))
            c.k(f, "wing.R", rot=(0, -a, 0))
    c.done()

    # Eat (1 s): head down to the ball, chomp chomp
    c = Clip(arm, "Eat")
    for f, d in ((0, 0), (6, 1), (10, 0.7), (14, 1), (18, 0.7), (22, 1), (30, 0)):
        c.k(f, "head", swing=-0.0, rot=None)
        c.k(f, "head", swing=0.55 * d * (1 if quad else 0.8))
        c.k(f, "body", swing=0.08 * d)
        if has_tail:
            c.k(f, "tail", rot=(0, 0, 0.6 * d * (1 if f % 8 < 4 else -1)))
    c.done()


ANIMALS = {}


def animal(fn):
    ANIMALS[fn.__name__] = fn
    return fn


@animal
def chick():
    y = hexc("#ffd93b")
    return biped("Chick", (0.55, 0.5, 0.45), 0.18, (0.48, 0.44, 0.4), y, leg_color=hexc("#ff8a00"),
                 extras=[("head", (0, -0.25, -0.04), (0.14, 0.12, 0.08), hexc("#ff8a00"), {}),
                         ("head", (0, 0, 0.24), (0.08, 0.14, 0.1), y, {})])


@animal
def bunny():
    w, p = hexc("#f4f1ec"), hexc("#ffb3c7")
    ex = []
    for s in (1, -1):
        ex.append(("head", (s * 0.11, 0.02, 0.38), (0.11, 0.07, 0.42), w, {}))
        ex.append(("head", (s * 0.11, -0.012, 0.38), (0.06, 0.03, 0.32), p, {}))
    ex.append(("head", (0, -0.2, -0.06), (0.07, 0.03, 0.05), p, {}))
    return quadruped("Bunny", (0.5, 0.65, 0.42), 0.18, (0.42, 0.38, 0.36), w,
                     tail=(0.12, (1, 1, 1)), extras=ex)


@animal
def piglet():
    p, d = hexc("#ffa3b5"), hexc("#e0607a")
    ex = [("head", (0, -0.24, -0.06), (0.22, 0.1, 0.15), d, {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.16, 0, 0.24), (0.12, 0.06, 0.12), d, {"taper": 0.3}))
    return quadruped("Piglet", (0.62, 0.85, 0.5), 0.25, (0.48, 0.4, 0.42), p,
                     tail=(0.18, d), extras=ex)


@animal
def turtle():
    g, s = hexc("#62c35a"), hexc("#8a5a2b")
    ex = [("body", (0, 0, 0.42), (0.85, 0.95, 0.32), s, {}),
          ("body", (0, 0, 0.6), (0.55, 0.6, 0.08), hexc("#a8763d"), {})]
    return quadruped("Turtle", (0.7, 0.8, 0.28), 0.16, (0.32, 0.36, 0.3), g,
                     tail=(0.12, g), extras=ex)


@animal
def fox():
    o, w, b = hexc("#ff7a1a"), hexc("#fff4e6"), hexc("#2b1a10")
    ex = [("head", (0, -0.24, -0.08), (0.2, 0.18, 0.14), w, {}),
          ("head", (0, -0.335, -0.06), (0.06, 0.02, 0.05), b, {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.14, 0.02, 0.3), (0.14, 0.08, 0.24), o, {"taper": 0.15}))
    return quadruped("Fox", (0.5, 0.95, 0.42), 0.36, (0.44, 0.42, 0.38), o, leg_color=b,
                     tail=(0.55, o), extras=ex + [("tail", (0, 0.95, 0.88), (0.16, 0.16, 0.16), w, {})])


@animal
def penguin():
    k, w, o = hexc("#1f2430"), hexc("#ffffff"), hexc("#ffa000")
    return biped("Penguin", (0.6, 0.5, 0.8), 0.12, (0.5, 0.44, 0.42), k, leg_color=o, wing_color=k,
                 extras=[("body", (0, -0.255, 0.48), (0.42, 0.02, 0.64), w, {}),
                         ("head", (0, -0.235, -0.05), (0.14, 0.1, 0.08), o, {})])


@animal
def polar_bear():
    w, b = hexc("#f2f6fa"), hexc("#20242b")
    ex = [("head", (0, -0.28, -0.08), (0.28, 0.16, 0.2), hexc("#e3e9ef"), {}),
          ("head", (0, -0.365, -0.03), (0.1, 0.02, 0.07), b, {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.22, 0.02, 0.27), (0.13, 0.08, 0.12), w, {}))
    return quadruped("PolarBear", (0.95, 1.35, 0.8), 0.45, (0.62, 0.55, 0.52), w,
                     tail=(0.12, w), extras=ex)


@animal
def lion():
    y, m, b = hexc("#f2b544"), hexc("#a8521c"), hexc("#3a2410")
    ex = [("head", (0, 0.07, 0.0), (0.8, 0.22, 0.78), m, {}),
          ("head", (0, -0.29, -0.08), (0.26, 0.14, 0.18), hexc("#ffe0a0"), {}),
          ("head", (0, -0.365, -0.02), (0.1, 0.02, 0.07), b, {})]
    return quadruped("Lion", (0.75, 1.3, 0.62), 0.55, (0.56, 0.5, 0.5), y,
                     tail=(0.7, y), extras=ex + [("tail", (0, 1.32, 1.15), (0.16, 0.16, 0.2), m, {})])


@animal
def dragon():
    r, d, gold = hexc("#d8262e"), hexc("#7a0d14"), hexc("#ffcc33")
    ex = [("head", (0, -0.32, -0.08), (0.36, 0.3, 0.22), r, {}),
          ("head", (0, -0.475, -0.02), (0.12, 0.02, 0.05), d, {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.15, 0.08, 0.36), (0.09, 0.09, 0.3), gold, {"taper": 0.1}))
    for i in range(4):
        ex.append(("body", (0, -0.5 + i * 0.33, 1.42), (0.1, 0.14, 0.18), gold, {"taper": 0.2}))
    return quadruped("Dragon", (0.9, 1.5, 0.75), 0.6, (0.6, 0.58, 0.5), r, leg_color=d,
                     tail=(1.0, r), wings=(1.1, hexc("#ff7a1a")), neck=0.25, extras=ex)


@animal
def unicorn():
    w, pink, gold, blue = hexc("#ffffff"), hexc("#ff7ad9"), hexc("#ffd54a"), hexc("#7ad3ff")
    ex = [("head", (0, -0.15, 0.38), (0.12, 0.12, 0.5), gold, {"taper": 0.1, "emit": 1.2}),
          ("head", (0, -0.3, -0.12), (0.34, 0.2, 0.22), w, {})]
    for i, col in enumerate((pink, blue, pink, blue)):
        ex.append(("body", (0, -0.62 + i * 0.12, 1.42 - i * 0.08), (0.14, 0.14, 0.42), col, {}))
    return quadruped("Unicorn", (0.65, 1.3, 0.6), 0.75, (0.48, 0.6, 0.5), w, leg_color=hexc("#f6eaff"),
                     tail=(0.75, pink), neck=0.32, extras=ex)


# ------------------------------------------------------------------- props ---
def build_props():
    reset_scene()
    objs = []

    def group(name, parts):
        root = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(root)
        for p in parts:
            p.parent = root
        objs.append(root)
        return root

    trunk, leaf, leaf2 = hexc("#7a4a22"), hexc("#3fb34a"), hexc("#55cc55")
    group("Tree", [box("t", (0, 0, 0.8), (0.4, 0.4, 1.6), trunk),
                   box("l1", (0, 0, 2.1), (1.6, 1.6, 1.1), leaf),
                   box("l2", (0, 0, 2.9), (1.0, 1.0, 0.6), leaf2)])
    cac = hexc("#3c9a46")
    group("Cactus", [box("c", (0, 0, 1.0), (0.42, 0.42, 2.0), cac),
                     box("a1", (0.42, 0, 1.2), (0.45, 0.3, 0.3), cac),
                     box("a1u", (0.55, 0, 1.55), (0.3, 0.3, 0.6), cac),
                     box("a2", (-0.4, 0, 0.9), (0.4, 0.3, 0.3), cac),
                     box("a2u", (-0.5, 0, 1.2), (0.3, 0.3, 0.5), cac)])
    pine, snow = hexc("#1f6b4a"), hexc("#ffffff")
    group("Pine", [box("t", (0, 0, 0.5), (0.35, 0.35, 1.0), trunk),
                   box("p1", (0, 0, 1.4), (1.7, 1.7, 0.8), pine, taper=0.6),
                   box("s1", (0, 0, 1.85), (1.05, 1.05, 0.12), snow),
                   box("p2", (0, 0, 2.3), (1.2, 1.2, 0.8), pine, taper=0.5),
                   box("s2", (0, 0, 2.74), (0.62, 0.62, 0.12), snow),
                   box("p3", (0, 0, 3.1), (0.7, 0.7, 0.7), pine, taper=0.2)])
    rock, lava = hexc("#2a2226"), hexc("#ff5a1a")
    group("LavaRock", [box("r", (0, 0, 0.6), (1.4, 1.2, 1.2), rock, rot=(0, 0, 0.3)),
                       box("r2", (0.3, 0.2, 1.4), (0.7, 0.7, 0.8), rock, taper=0.4),
                       box("v", (0, -0.62, 0.7), (0.3, 0.04, 0.8), lava, emit=3.0)])
    crystal = hexc("#b56bff")
    group("Crystal", [box("c1", (0, 0, 1.0), (0.5, 0.5, 2.0), crystal, emit=1.5, taper=0.05),
                      box("c2", (0.4, 0.1, 0.6), (0.35, 0.35, 1.2), hexc("#7ad3ff"), emit=1.5, taper=0.05, rot=(0, 0.35, 0)),
                      box("c3", (-0.35, -0.1, 0.5), (0.3, 0.3, 1.0), hexc("#ff7ad9"), emit=1.5, taper=0.05, rot=(0, -0.4, 0))])
    group("Bush", [box("b", (0, 0, 0.35), (0.9, 0.9, 0.7), leaf2),
                   box("b2", (0.2, 0.1, 0.7), (0.5, 0.5, 0.3), leaf)])
    group("SnowRock", [box("r", (0, 0, 0.4), (1.0, 0.9, 0.8), hexc("#9aa7b8")),
                       box("s", (0, 0, 0.85), (1.02, 0.92, 0.14), snow)])
    group("Skull", [box("s", (0, 0, 0.25), (0.6, 0.4, 0.5), hexc("#f0e6d0")),
                    box("h1", (0.45, 0, 0.45), (0.5, 0.12, 0.12), hexc("#f0e6d0"), rot=(0, -0.5, 0)),
                    box("h2", (-0.45, 0, 0.45), (0.5, 0.12, 0.12), hexc("#f0e6d0"), rot=(0, 0.5, 0))])
    # Kick tee/marker the ball sits on
    group("Spot", [box("s", (0, 0, 0.01), (0.9, 0.9, 0.02), (1, 1, 1))])

    # Floating star that bobs & spins (used over a freshly unlocked animal)
    star_root = group("Star", [box("s1", (0, 0, 0), (0.5, 0.12, 0.5), hexc("#ffd54a"), emit=2.0, rot=(0, math.pi / 4, 0)),
                               box("s2", (0, 0, 0), (0.5, 0.12, 0.5), hexc("#ffd54a"), emit=2.0)])
    ad = star_root.animation_data_create()
    star_root.rotation_mode = "XYZ"
    for f, a, z in ((0, 0, 0), (15, math.pi, 0.25), (30, 2 * math.pi, 0)):
        star_root.rotation_euler = (0, 0, a)
        star_root.location = (0, 0, z)
        star_root.keyframe_insert("rotation_euler", frame=f)
        star_root.keyframe_insert("location", frame=f)
    act = ad.action
    act.name = "StarSpin"
    set_interp(act, "LINEAR")
    tr = ad.nla_tracks.new()
    tr.name = "StarSpin"
    tr.strips.new("StarSpin", 0, act)
    ad.action = None
    star_root.rotation_euler = (0, 0, 0)
    star_root.location = (0, 0, 0)

    export(os.path.join(OUT, "props.glb"), objs)


# -------------------------------------------------------------------- main ---
def main():
    build_player()
    build_ball()
    for key, fn in ANIMALS.items():
        arm = fn()
        export(os.path.join(OUT, "animals", key + ".glb"), [arm])
    build_props()


if __name__ == "__main__":
    main()
