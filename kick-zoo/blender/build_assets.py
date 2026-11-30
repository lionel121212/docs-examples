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
def shade(color, f):
    """f < 1 darkens, f > 1 lightens towards white."""
    if f <= 1:
        return tuple(c * f for c in color[:3])
    t = min(1.0, f - 1)
    return tuple(c + (1 - c) * t for c in color[:3])


def rounded(name, center, size, color, r=0.12, **kw):
    """Chamfered box: one core box plus two crossing boxes, so edges look rounded
    instead of sharp. The first box keeps the full height (used as the main part)."""
    x, y, z = size
    d = min(size) * r
    return [box(name, center, (x - 2 * d, y - 2 * d, z), color, **kw),
            box(name + "_w", center, (x, y - 2 * d, z - 2 * d), color, **kw),
            box(name + "_d", center, (x - 2 * d, y, z - 2 * d), color, **kw)]


def eyes(head_c, head_s, color=(0.05, 0.05, 0.05), spread=0.55, h=0.12, white=True, blush=True):
    hx, hy, hz = head_c
    sx, sy, sz = head_s
    out = []
    for s in (1, -1):
        x = hx + s * sx * spread * 0.5
        if white:
            out.append(box("eyew", (x, hy - sy / 2 - 0.006, hz + sz * h), (sx * 0.22, 0.02, sz * 0.26), (1, 1, 1)))
        px, pz = x - s * sx * 0.03, hz + sz * h - 0.01
        out.append(box("eye", (px, hy - sy / 2 - 0.018, pz), (sx * 0.12, 0.02, sz * 0.16), color))
        # sparkle: tiny white highlight in the pupil's top corner
        out.append(box("eyeglint", (px + sx * 0.025, hy - sy / 2 - 0.03, pz + sz * 0.04), (sx * 0.045, 0.02, sz * 0.05), (1, 1, 1)))
        if blush:
            out.append(box("blush", (hx + s * sx * 0.36, hy - sy / 2 - 0.008, hz - sz * 0.1), (sx * 0.13, 0.02, sz * 0.07), (1.0, 0.55, 0.65)))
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

    hc = head_color or color
    b3, h3 = rounded("body", (0, 0, bz), body, color), rounded("head", head_c, head, hc)
    parts = [(b3[0], "body"), (h3[0], "head")] + [(o, "body") for o in b3[1:]] + [(o, "head") for o in h3[1:]]
    parts += [(e, "head") for e in eyes(head_c, head, blush=name not in NO_BLUSH)]
    # lighter chest / belly patch on the front and under the body
    parts.append((box("chest", (0, -bd / 2 - 0.008, bz - bh * 0.06), (bw * 0.55, 0.02, bh * 0.6), shade(color, 1.45)), "body"))
    parts.append((box("belly", (0, 0.0, leg_h - 0.006), (bw * 0.6, bd * 0.7, 0.02), shade(color, 1.35)), "body"))
    # little mouth under the face
    parts.append((box("mouth", (0, head_c[1] - hd / 2 - 0.012, head_c[2] - hh * 0.3), (hw * 0.16, 0.02, 0.022), (0.12, 0.05, 0.05)), "head"))
    if neck > 0:
        parts.append((box("neck", (0, -bd / 2 + 0.05, leg_h + bh + neck / 2), (hw * 0.6, hd * 0.6, neck + 0.1), color), "body"))
    for tag, x, y in (("fl", lx, -ly), ("fr", -lx, -ly), ("bl", lx, ly), ("br", -lx, ly)):
        lc = leg_color or color
        parts.append((box("leg", (x, y, leg_h / 2), (0.2, 0.2, leg_h + 0.02), lc), "leg." + tag))
        # chunky thigh / shoulder where the leg meets the body
        th = min(0.32, leg_h * 0.55)
        parts.append((box("thigh", (x, y, leg_h - th / 2 + 0.06), (0.26, 0.3 if tag[0] == "b" else 0.26, th), color), "leg." + tag))
        # paw with a lighter pad and three toe slits
        if name in NO_PAWS:
            continue
        parts.append((box("paw", (x, y - 0.03, 0.05), (0.26, 0.3, 0.1), shade(lc, 0.82)), "leg." + tag))
        for t in (-0.065, 0.0, 0.065):
            parts.append((box("toe", (x + t, y - 0.03 - 0.152, 0.055), (0.022, 0.012, 0.06), shade(lc, 0.45)), "leg." + tag))
    if tail:
        L, tc = tail
        parts.append((box("tail", (0, bd / 2 + L / 2, bz + bh * 0.32), (0.14, L, 0.14), tc, rot=(0.45, 0, 0)), "tail"))
        parts.append((box("tailbase", (0, bd / 2 + 0.06, bz + bh * 0.24), (0.2, 0.16, 0.2), tc, rot=(0.45, 0, 0)), "tail"))
    if wings:
        L, wc = wings
        for s_, bone in ((1, "wing.L"), (-1, "wing.R")):
            wz = leg_h + bh + 0.05
            parts.append((box("wing", (s_ * (bw / 2 + L / 2), 0, wz), (L, bd * 0.6, 0.06), wc), bone))
            parts.append((box("wingbone", (s_ * (bw / 2 + L / 2), -bd * 0.3, wz + 0.04), (L, 0.08, 0.08), shade(wc, 0.7)), bone))
            for i in range(4):  # feather tips along the back edge
                fx = s_ * (bw / 2 + L * (0.18 + i * 0.24))
                parts.append((box("feather", (fx, bd * 0.3 + 0.07, wz - 0.01), (L * 0.2, 0.16 + 0.03 * i, 0.04), shade(wc, 1.25 if i % 2 else 0.85)), bone))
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
    b3, h3 = rounded("body", (0, 0, bz), body, color), rounded("head", head_c, head, head_color or color)
    parts = [(b3[0], "body"), (h3[0], "head"),
             (box("wingL", (bw / 2 + 0.04, 0.02, bz), (0.08, bd * 0.7, bh * 0.6), wc), "wing.L"),
             (box("wingR", (-bw / 2 - 0.04, 0.02, bz), (0.08, bd * 0.7, bh * 0.6), wc), "wing.R")]
    parts += [(o, "body") for o in b3[1:]] + [(o, "head") for o in h3[1:]]
    for s_, bone in ((1, "wing.L"), (-1, "wing.R")):
        # layered feathers: a lighter inner layer and three tips hanging below
        parts.append((box("wingin", (s_ * (bw / 2 + 0.085), 0.0, bz + bh * 0.08), (0.03, bd * 0.5, bh * 0.36), shade(wc, 1.3)), bone))
        for i in range(3):
            parts.append((box("feather", (s_ * (bw / 2 + 0.04), -bd * 0.15 + i * bd * 0.18, bz - bh * 0.32), (0.07, bd * 0.15, bh * (0.18 - 0.03 * i)), shade(wc, 0.8)), bone))
    parts += [(e, "head") for e in eyes(head_c, head, blush=name not in NO_BLUSH)]
    if name not in NO_BELLY:
        parts.append((box("belly", (0, -bd / 2 - 0.008, bz - bh * 0.1), (bw * 0.6, 0.02, bh * 0.55), shade(color, 1.4)), "body"))
    for tag, x in (("fl", 0.14), ("fr", -0.14)):
        parts.append((box("leg", (x, 0, leg_h / 2), (0.08, 0.08, leg_h + 0.02), leg_color), "leg." + tag))
        parts.append((box("foot", (x, -0.07, 0.03), (0.16, 0.2, 0.06), leg_color), "leg." + tag))
        for t in (-0.05, 0.0, 0.05):  # three toes sticking out front
            parts.append((box("toe", (x + t, -0.19, 0.025), (0.035, 0.06, 0.05), shade(leg_color, 0.8)), "leg." + tag))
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
NO_BLUSH = {"Golem", "MechaRex", "Shark", "Kraken", "RoboDog", "LavaRhino", "SunBeetle"}
NO_PAWS = {"Shark", "Kraken", "Turtle"}
NO_BELLY = {"Penguin"}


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
    for i in range(14):  # fluffy mane tufts all around the face
        a = i / 14 * 2 * math.pi
        ex.append(("head", (math.cos(a) * 0.43, 0.1, math.sin(a) * 0.41), (0.2, 0.2, 0.17),
                   m if i % 2 else shade(m, 0.78), {"rot": (0, -a, 0)}))
    for sd in (1, -1):
        ex.append(("head", (sd * 0.2, 0.08, 0.26), (0.13, 0.08, 0.13), y, {"taper": 0.4}))     # ears
        ex.append(("head", (sd * 0.2, 0.035, 0.26), (0.07, 0.02, 0.08), hexc("#ffc8a0"), {}))
        for k in range(3):
            ex.append(("head", (sd * (0.06 + k * 0.025), -0.365, -0.09 - k * 0.02), (0.014, 0.012, 0.014), b, {}))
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
    for sd in (1, -1):
        ex.append(("head", (sd * 0.1, -0.475, -0.17), (0.04, 0.02, 0.07), (1, 1, 0.92), {}))     # fangs
        ex.append(("head", (sd * 0.07, -0.476, 0.0), (0.035, 0.02, 0.03), (0.15, 0.02, 0.03), {}))  # nostrils
    for i in range(4):
        ex.append(("body", (0, -0.4 + i * 0.27, 0.575), (0.5, 0.2, 0.02), hexc("#ffd98a"), {}))   # belly plates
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


# ---- far-away worlds: bigger, cooler, glowing creatures -------------------
@animal
def crystal_wolf():
    fur, dark, teal, pink = hexc("#9fe3f0"), hexc("#3b5a78"), hexc("#3ff5e6"), hexc("#d77bff")
    ex = [("head", (0, -0.3, -0.08), (0.22, 0.22, 0.16), fur, {}),
          ("head", (0, -0.42, -0.04), (0.08, 0.03, 0.06), dark, {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.13, 0.04, 0.3), (0.12, 0.08, 0.26), fur, {"taper": 0.1}))
        ex.append(("head", (s * 0.13, -0.24, 0.06), (0.09, 0.02, 0.05), teal, {"emit": 2.0}))
    for i, (h, col) in enumerate(((0.32, teal), (0.42, pink), (0.36, teal), (0.26, pink))):
        ex.append(("body", (0, -0.36 + i * 0.24, 0.98 + h / 2), (0.14, 0.14, h), col, {"taper": 0.15, "emit": 1.5}))
    ex.append(("tail", (0, 1.05, 0.95), (0.16, 0.2, 0.3), teal, {"taper": 0.1, "emit": 1.5}))
    return quadruped("CrystalWolf", (0.55, 1.15, 0.45), 0.5, (0.44, 0.48, 0.4), fur, leg_color=dark,
                     tail=(0.55, fur), extras=ex)


@animal
def golem():
    stone, dark, gem, gem2 = hexc("#8a93a6"), hexc("#5a6274"), hexc("#46c8ff"), hexc("#ff5ad1")
    ex = [("body", (0, -0.51, 1.05), (0.4, 0.04, 0.4), gem, {"emit": 2.5}),
          ("head", (0, 0.0, 0.26), (0.3, 0.3, 0.12), dark, {})]
    for s in (1, -1):
        ex.append(("body", (s * 0.72, -0.1, 1.15), (0.36, 0.5, 0.4), dark, {}))      # shoulders
        ex.append(("body", (s * 0.78, -0.2, 0.7), (0.3, 0.32, 0.6), stone, {}))      # arms
        ex.append(("body", (s * 0.78, -0.24, 0.32), (0.4, 0.42, 0.3), dark, {}))     # fists
        ex.append(("body", (s * 0.72, -0.1, 1.4), (0.14, 0.14, 0.22), gem2, {"taper": 0.2, "emit": 2.0}))
        ex.append(("head", (s * 0.11, -0.24, 0.04), (0.09, 0.02, 0.06), gem, {"emit": 3.0}))
    return quadruped("Golem", (1.1, 0.95, 0.85), 0.42, (0.5, 0.46, 0.44), stone, leg_color=dark, extras=ex)


@animal
def griffin():
    gold, white, beak, brown = hexc("#e2a84a"), hexc("#f6f3ea"), hexc("#ffb020"), hexc("#8a5a2b")
    ex = [("head", (0, -0.3, -0.08), (0.16, 0.22, 0.12), beak, {}),
          ("head", (0, -0.38, -0.16), (0.1, 0.08, 0.1), beak, {}),
          ("head", (0, 0.12, 0.24), (0.12, 0.22, 0.16), white, {"taper": 0.3}),
          ("body", (0, -0.62, 1.12), (0.62, 0.22, 0.4), white, {})]
    for s in (1, -1):
        ex.append(("wing.L" if s > 0 else "wing.R", (s * 1.25, 0.25, 1.32), (0.75, 0.5, 0.05), white, {}))
    return quadruped("Griffin", (0.75, 1.3, 0.6), 0.6, (0.46, 0.46, 0.44), gold, head_color=white, leg_color=beak,
                     tail=(0.75, gold), wings=(1.3, brown), neck=0.2,
                     extras=ex + [("tail", (0, 1.38, 1.2), (0.18, 0.18, 0.22), brown, {})])


@animal
def thunderbird():
    blue, deep, volt = hexc("#2f6bff"), hexc("#16307a"), hexc("#fff35a")
    ex = [("head", (0, -0.3, -0.04), (0.16, 0.18, 0.1), volt, {}),
          ("body", (0, -0.36, 0.62), (0.5, 0.04, 0.12), volt, {"emit": 2.0}),
          ("body", (0, -0.36, 0.9), (0.4, 0.04, 0.12), volt, {"emit": 2.0})]
    for i in range(3):
        ex.append(("head", (0, 0.05 + i * 0.1, 0.28 + i * 0.05), (0.07, 0.08, 0.3), volt, {"taper": 0.2, "emit": 2.0}))
    for s, bone in ((1, "wing.L"), (-1, "wing.R")):
        for i in range(4):
            ex.append((bone, (s * (0.55 + i * 0.32), 0.02, 1.15 - i * 0.05), (0.32, 0.55 - i * 0.06, 0.05), volt if i == 3 else blue, {"emit": 2.0} if i == 3 else {}))
    for i, col in enumerate((blue, volt, blue)):
        ex.append(("body", ((i - 1) * 0.16, 0.5, 0.75 - abs(i - 1) * 0.05), (0.12, 0.6, 0.06), col, {"rot": (0.5, 0, 0)}))
    return biped("Thunderbird", (0.75, 0.7, 0.85), 0.22, (0.55, 0.5, 0.48), blue, head_color=blue,
                 leg_color=deep, wing_color=blue, extras=ex)


@animal
def shark():
    grey, belly, fin = hexc("#5d86b0"), hexc("#f1f5fa"), hexc("#3f6690")
    ex = [("body", (0, -0.1, 0.48), (0.58, 1.3, 0.04), belly, {}),
          ("body", (0, 0.05, 1.12), (0.1, 0.42, 0.5), fin, {"taper": 0.15}),
          ("head", (0, -0.12, -0.18), (0.5, 0.42, 0.14), belly, {})]
    for i in range(5):
        ex.append(("head", (-0.16 + i * 0.08, -0.33, -0.12), (0.05, 0.02, 0.08), (1, 1, 1), {"taper": 0.1}))
    for s in (1, -1):
        ex.append(("body", (s * 0.4, -0.3, 0.6), (0.3, 0.25, 0.05), fin, {}))
    return quadruped("Shark", (0.6, 1.45, 0.6), 0.16, (0.56, 0.6, 0.48), grey, leg_color=fin,
                     tail=(0.6, grey), extras=ex + [("tail", (0, 1.35, 1.0), (0.08, 0.3, 0.6), fin, {"taper": 0.2})])


@animal
def kraken():
    purple, light, glow = hexc("#8a3cd6"), hexc("#c58bff"), hexc("#7dffea")
    ex = [("head", (0, 0.05, 0.42), (0.75, 0.7, 0.3), purple, {"taper": 0.55})]
    for s in (1, -1):
        ex.append(("head", (s * 0.22, -0.43, 0.05), (0.18, 0.03, 0.2), glow, {"emit": 2.5}))
    for i in range(6):
        a = i / 6 * 2 * math.pi
        x, y = math.cos(a) * 0.55, math.sin(a) * 0.55
        ex.append(("body", (x, y, 0.32), (0.18, 0.18, 0.5), purple, {"rot": (-y * 0.9, x * 0.9, 0)}))
        ex.append(("body", (x * 1.45, y * 1.45, 0.12), (0.14, 0.14, 0.4), light, {"rot": (-y * 1.6, x * 1.6, 0)}))
    for i in range(5):
        ex.append(("body", (-0.3 + i * 0.15, -0.5, 0.72), (0.07, 0.02, 0.07), light, {}))
    return quadruped("Kraken", (0.95, 0.95, 0.55), 0.4, (0.95, 0.85, 0.75), purple, leg_color=light,
                     neck=-0.25, extras=ex)


@animal
def sun_tiger():
    orange, black, gold, white = hexc("#ff9a1f"), hexc("#1d1208"), hexc("#ffd84a"), hexc("#fff3dc")
    ex = [("head", (0, -0.27, -0.1), (0.26, 0.16, 0.18), white, {}),
          ("head", (0, -0.36, -0.04), (0.1, 0.02, 0.06), black, {}),
          ("head", (0, 0.06, 0.0), (0.78, 0.12, 0.74), gold, {"emit": 1.6})]     # glowing sun mane
    for s in (1, -1):
        ex.append(("head", (s * 0.18, 0.0, 0.28), (0.12, 0.08, 0.14), orange, {"taper": 0.3}))
    for i in range(5):
        ex.append(("body", (0, -0.5 + i * 0.25, 1.21), (0.7, 0.07, 0.04), black, {}))
    ex.append(("tail", (0, 1.35, 1.2), (0.2, 0.2, 0.3), gold, {"taper": 0.1, "emit": 2.5}))
    return quadruped("SunTiger", (0.68, 1.35, 0.58), 0.62, (0.52, 0.5, 0.46), orange, leg_color=orange,
                     tail=(0.8, orange), extras=ex)


@animal
def phoenix():
    red, orange, gold, yellow = hexc("#ff3d1f"), hexc("#ff8a1a"), hexc("#ffcc33"), hexc("#fff27a")
    ex = [("head", (0, -0.27, -0.04), (0.14, 0.16, 0.1), gold, {})]
    for i, (col, h) in enumerate(((yellow, 0.34), (orange, 0.44), (red, 0.36))):
        ex.append(("head", (0, -0.08 + i * 0.12, 0.28 + h / 2 - 0.1), (0.08, 0.1, h), col, {"taper": 0.15, "emit": 2.0}))
    for s, bone in ((1, "wing.L"), (-1, "wing.R")):
        for i, col in enumerate((red, orange, gold, yellow)):
            ex.append((bone, (s * (0.5 + i * 0.3), 0.05, 1.05 + i * 0.12), (0.32, 0.6 - i * 0.08, 0.05), col, {"emit": 1.2 + i * 0.4}))
    for i, col in enumerate((red, orange, gold, orange, red)):
        ex.append(("body", ((i - 2) * 0.12, 0.62 + abs(i - 2) * -0.05, 0.42 - abs(i - 2) * 0.04), (0.09, 0.9, 0.05), col, {"rot": (0.35, 0, (i - 2) * 0.25), "emit": 1.5}))
    ex.append(("body", (0, -0.36, 0.72), (0.4, 0.04, 0.45), gold, {}))
    return biped("Phoenix", (0.62, 0.6, 0.72), 0.24, (0.48, 0.44, 0.42), red, head_color=orange,
                 leg_color=gold, wing_color=red, extras=ex)


@animal
def void_cat():
    black, purple, cyan = hexc("#1a1030"), hexc("#b04dff"), hexc("#29f0ff")
    ex = [("head", (0, -0.25, -0.1), (0.18, 0.08, 0.1), hexc("#2c1d4a"), {})]
    for s in (1, -1):
        ex.append(("head", (s * 0.15, 0.02, 0.27), (0.14, 0.08, 0.2), black, {"taper": 0.1}))
        ex.append(("head", (s * 0.15, -0.006, 0.26), (0.07, 0.02, 0.12), purple, {"taper": 0.1, "emit": 2.0}))
        ex.append(("head", (s * 0.12, -0.235, 0.05), (0.1, 0.02, 0.08), cyan, {"emit": 3.0}))
    for i, (x, y, z) in enumerate(((0.2, -0.3, 0.92), (-0.15, 0.1, 0.95), (0.1, 0.35, 0.9), (-0.22, -0.4, 0.7), (0.26, 0.2, 0.7))):
        ex.append(("body", (x, y, z), (0.06, 0.06, 0.06), (1, 1, 1) if i % 2 else cyan, {"emit": 3.0}))
    ex.append(("tail", (0, 0.95, 1.05), (0.14, 0.14, 0.22), purple, {"emit": 2.5}))
    return quadruped("VoidCat", (0.5, 0.95, 0.42), 0.42, (0.46, 0.4, 0.38), black,
                     tail=(0.7, black), extras=ex)


@animal
def mecha_rex():
    steel, dark, cyan, red = hexc("#9aa6ba"), hexc("#4a5366"), hexc("#28e8ff"), hexc("#ff4a3a")
    ex = [("head", (0, -0.35, -0.1), (0.62, 0.5, 0.34), steel, {}),       # long snout
          ("head", (0, -0.36, -0.32), (0.56, 0.46, 0.1), dark, {}),       # jaw
          ("head", (0, -0.06, 0.06), (0.7, 0.04, 0.1), cyan, {"emit": 3.0})]  # visor
    for i in range(6):
        ex.append(("head", (-0.24 + i * 0.096, -0.59, -0.26), (0.05, 0.03, 0.08), (1, 1, 1), {}))
    for s in (1, -1):
        ex.append(("body", (s * 0.42, -0.42, 1.0), (0.1, 0.24, 0.1), dark, {"rot": (0.6, 0, 0)}))   # tiny arms
        ex.append(("leg.fl" if s > 0 else "leg.fr", (s * 0.3, 0.05, 0.3), (0.3, 0.42, 0.42), steel, {}))  # thighs
        ex.append(("leg.fl" if s > 0 else "leg.fr", (s * 0.3, -0.08, 0.05), (0.3, 0.42, 0.1), dark, {}))   # feet
        ex.append(("body", (s * 0.2, 0.52, 1.25), (0.2, 0.2, 0.5), dark, {}))                     # rocket packs
        ex.append(("body", (s * 0.2, 0.52, 0.95), (0.14, 0.14, 0.1), hexc("#ff9a1a"), {"emit": 3.0}))
    for i in range(3):
        ex.append(("body", (0, 0.62 + i * 0.36, 0.9 - i * 0.14), (0.42 - i * 0.1, 0.42, 0.36 - i * 0.07), steel, {}))
    ex.append(("body", (0, -0.47, 0.95), (0.3, 0.04, 0.3), red, {"emit": 2.0}))                   # chest core
    for i in range(4):
        ex.append(("body", (0, -0.2 + i * 0.25, 1.65), (0.08, 0.16, 0.2), cyan, {"taper": 0.2, "emit": 2.0}))
    return biped("MechaRex", (0.8, 0.9, 1.0), 0.45, (0.6, 0.62, 0.48), steel, head_color=steel,
                 leg_color=dark, wing_color=dark, extras=ex)


# ---- more detailed animals (round 7) -------------------------------------
@animal
def puppy():
    br, w, dk, pk = hexc("#c98a4b"), hexc("#fff1de"), hexc("#6b3f1d"), hexc("#ff7a9a")
    ex = [("head", (0, -0.27, -0.08), (0.24, 0.14, 0.16), w, {}),
          ("head", (0, -0.345, -0.03), (0.1, 0.02, 0.07), (0.08, 0.05, 0.04), {}),
          ("head", (0, -0.33, -0.17), (0.07, 0.03, 0.08), pk, {}),                        # tongue
          ("head", (0.1, -0.215, 0.09), (0.12, 0.02, 0.12), w, {})]                       # eye patch
    for sd in (1, -1):
        ex.append(("head", (sd * 0.26, 0.02, -0.02), (0.08, 0.18, 0.3), dk, {}))          # floppy ears
        ex.append(("head", (sd * 0.26, 0.02, 0.15), (0.1, 0.2, 0.08), dk, {}))
    ex.append(("body", (0, -0.05, 0.62), (0.52, 0.06, 0.1), (0.9, 0.15, 0.2), {}))          # red collar
    ex.append(("body", (0, -0.1, 0.55), (0.08, 0.04, 0.08), (1, 0.85, 0.2), {"emit": 0.6}))  # gold tag
    for i, (x, y) in enumerate(((0.12, -0.1), (-0.1, 0.2), (0.08, 0.3))):
        ex.append(("body", (x, y, 0.689), (0.16, 0.18, 0.02), dk, {}))                    # spots
    return quadruped("Puppy", (0.5, 0.8, 0.42), 0.26, (0.46, 0.42, 0.4), br,
                     tail=(0.3, br), extras=ex + [("tail", (0, 0.68, 0.72), (0.12, 0.12, 0.12), w, {})])


@animal
def camel():
    tan, dk, cream = hexc("#d9a35f"), hexc("#8a5a2b"), hexc("#f3d9a8")
    ex = [("head", (0, -0.24, -0.06), (0.26, 0.2, 0.2), cream, {}),
          ("head", (0, -0.345, -0.02), (0.14, 0.02, 0.04), dk, {})]
    for sd in (1, -1):
        ex.append(("head", (sd * 0.13, 0.12, 0.2), (0.07, 0.06, 0.1), tan, {"taper": 0.4}))
        ex.append(("head", (sd * 0.07, -0.345, 0.03), (0.03, 0.02, 0.025), (0.1, 0.05, 0.02), {}))
    for y0 in (-0.22, 0.28):                                                               # two humps
        ex.append(("body", (0, y0, 1.32), (0.48, 0.38, 0.22), tan, {}))
        ex.append(("body", (0, y0, 1.48), (0.32, 0.26, 0.14), tan, {}))
        ex.append(("body", (0, y0, 1.57), (0.16, 0.14, 0.06), shade(tan, 1.2), {}))
    ex.append(("body", (0, 0.03, 1.24), (0.62, 0.32, 0.06), hexc("#e0453a"), {}))            # saddle blanket
    ex.append(("body", (0, 0.03, 1.27), (0.66, 0.08, 0.06), hexc("#ffd23f"), {}))
    for sd in (1, -1):
        for k in range(3):
            ex.append(("body", (sd * 0.33, -0.08 + k * 0.11, 1.12), (0.02, 0.05, 0.12), hexc("#ffd23f"), {}))
    return quadruped("Camel", (0.6, 1.2, 0.5), 0.78, (0.34, 0.48, 0.32), tan, leg_color=shade(tan, 0.9),
                     tail=(0.35, tan), neck=0.45, extras=ex + [("tail", (0, 0.92, 1.0), (0.1, 0.1, 0.16), dk, {})])


@animal
def lava_rhino():
    rock, dk, lava, ivory = hexc("#5b4a52"), hexc("#2f262b"), hexc("#ff6a1a"), hexc("#f2e6c8")
    ex = [("head", (0, -0.36, -0.08), (0.42, 0.22, 0.3), rock, {}),
          ("head", (0, -0.4, 0.2), (0.14, 0.14, 0.34), ivory, {"taper": 0.1}),            # big horn
          ("head", (0, -0.2, 0.22), (0.1, 0.1, 0.18), ivory, {"taper": 0.15}),
          ("head", (0, -0.475, -0.12), (0.2, 0.02, 0.05), dk, {})]
    for sd in (1, -1):
        ex.append(("head", (sd * 0.22, 0.12, 0.26), (0.09, 0.07, 0.12), rock, {"taper": 0.3}))
    for i in range(5):                                                                     # armour plates
        ex.append(("body", (0, -0.5 + i * 0.25, 1.21), (0.8, 0.12, 0.05), dk, {}))
    cracks = ((0.48, -0.3, 0.95, (0.02, 0.4, 0.05)), (0.48, 0.25, 0.8, (0.02, 0.06, 0.3)),
              (-0.48, 0.0, 0.9, (0.02, 0.5, 0.05)), (-0.48, -0.35, 0.75, (0.02, 0.06, 0.25)),
              (0.48, 0.45, 1.05, (0.02, 0.3, 0.04)), (-0.48, 0.42, 1.02, (0.02, 0.06, 0.2)))
    for x, y, z, sz in cracks:                                                             # glowing lava cracks
        ex.append(("body", (x, y, z), sz, lava, {"emit": 3.0}))
    for i in range(3):
        ex.append(("body", (0, -0.35 + i * 0.35, 1.3), (0.1, 0.1, 0.16), lava, {"taper": 0.2, "emit": 2.5}))
    return quadruped("LavaRhino", (0.95, 1.4, 0.75), 0.45, (0.55, 0.6, 0.46), rock, leg_color=dk,
                     tail=(0.3, rock), extras=ex + [("tail", (0, 0.92, 0.95), (0.1, 0.1, 0.14), lava, {"emit": 2.5})])


@animal
def astro_owl():
    navy, blue, star, gold = hexc("#3a3196"), hexc("#7d6bff"), hexc("#fff6a8"), hexc("#ffc93c")
    ex = [("head", (0, -0.27, -0.1), (0.1, 0.08, 0.1), gold, {"taper": 0.3})]                 # beak
    for sd in (1, -1):
        ex.append(("head", (sd * 0.15, -0.255, 0.05), (0.22, 0.02, 0.22), shade(blue, 1.4), {}))  # eye discs
        ex.append(("head", (sd * 0.2, 0.0, 0.31), (0.1, 0.1, 0.18), navy, {"taper": 0.2}))       # ear tufts
    ex.append(("body", (0, -0.29, 0.56), (0.3, 0.02, 0.3), star, {"emit": 2.0}))                 # glowing star badge
    ex.append(("body", (0, -0.3, 0.56), (0.42, 0.02, 0.1), star, {"emit": 2.0}))
    ex.append(("body", (0, -0.3, 0.56), (0.1, 0.02, 0.42), star, {"emit": 2.0}))
    for i, (x, y, z) in enumerate(((0.25, 0.1, 0.95), (-0.28, 0.05, 0.4), (0.3, -0.05, 0.3), (-0.22, 0.2, 0.85))):
        ex.append(("body", (x, y, z), (0.05, 0.05, 0.05), star, {"emit": 3.0}))                 # little stars
    ex.append(("head", (0, 0.0, 0.0), (0.66, 0.42, 0.06), shade(blue, 1.5), {}))                 # helmet ring
    return biped("AstroOwl", (0.6, 0.55, 0.7), 0.14, (0.58, 0.48, 0.5), navy, head_color=blue,
                 leg_color=gold, wing_color=blue, extras=ex)


@animal
def crystal_deer():
    fur, dk, cr, pk = hexc("#cfe9ff"), hexc("#4b6b8a"), hexc("#5af2ff"), hexc("#ff9ff3")
    ex = [("head", (0, -0.28, -0.08), (0.2, 0.16, 0.14), shade(fur, 1.2), {}),
          ("head", (0, -0.365, -0.04), (0.08, 0.02, 0.05), dk, {})]
    for sd in (1, -1):
        ex.append(("head", (sd * 0.2, 0.05, 0.12), (0.16, 0.06, 0.08), fur, {"taper": 0.4}))   # ears
        ex.append(("head", (sd * 0.1, 0.02, 0.38), (0.07, 0.07, 0.36), cr, {"taper": 0.4, "emit": 1.8}))  # antlers
        ex.append(("head", (sd * 0.2, 0.0, 0.5), (0.18, 0.06, 0.06), cr, {"emit": 1.8}))
        ex.append(("head", (sd * 0.28, -0.02, 0.6), (0.06, 0.06, 0.18), pk, {"taper": 0.2, "emit": 1.8}))
        ex.append(("head", (sd * 0.1, -0.06, 0.62), (0.05, 0.05, 0.16), pk, {"taper": 0.2, "emit": 1.8}))
    for i, (x, y) in enumerate(((0.14, -0.25), (-0.12, 0.0), (0.1, 0.25), (-0.15, -0.38))):
        ex.append(("body", (x, y, 1.205), (0.1, 0.1, 0.02), (1, 1, 1), {}))                   # white spots
    ex.append(("body", (0, 0.1, 1.24), (0.08, 0.08, 0.12), cr, {"taper": 0.2, "emit": 2.0}))
    return quadruped("CrystalDeer", (0.5, 1.1, 0.45), 0.75, (0.36, 0.48, 0.36), fur, leg_color=shade(fur, 0.85),
                     tail=(0.18, (1, 1, 1)), neck=0.3, extras=ex)


@animal
def sun_beetle():
    gold, dk, glow, teal = hexc("#ffb21c"), hexc("#3a2408"), hexc("#fff07a"), hexc("#18c7b5")
    ex = [("head", (0, -0.3, 0.1), (0.1, 0.12, 0.42), gold, {"taper": 0.15, "emit": 0.8}),     # horn
          ("head", (0, -0.28, 0.32), (0.18, 0.08, 0.06), glow, {"emit": 2.5})]
    ex.append(("body", (0, 0.0, 0.85), (0.92, 1.12, 0.12), gold, {}))                          # shell top
    ex.append(("body", (0, 0.0, 0.92), (0.72, 0.9, 0.06), shade(gold, 1.2), {}))
    ex.append(("body", (0, 0.05, 0.955), (0.03, 1.0, 0.02), dk, {}))                            # shell split line
    for sd in (1, -1):
        ex.append(("body", (sd * 0.22, -0.15, 0.96), (0.2, 0.2, 0.02), teal, {"emit": 1.5}))   # gem spots
        ex.append(("body", (sd * 0.22, 0.3, 0.96), (0.14, 0.14, 0.02), teal, {"emit": 1.5}))
        ex.append(("body", (sd * 0.5, 0.0, 0.3), (0.3, 0.08, 0.08), dk, {"rot": (0, sd * 0.6, 0)}))  # middle legs
        ex.append(("head", (sd * 0.13, -0.2, 0.22), (0.04, 0.04, 0.2), dk, {"rot": (0.3, -sd * 0.3, 0)}))  # feelers
    for i in range(5):
        ex.append(("body", (0, -0.4 + i * 0.2, 0.86), (0.96, 0.03, 0.03), shade(gold, 0.7), {}))
    return quadruped("SunBeetle", (0.85, 1.1, 0.4), 0.22, (0.45, 0.35, 0.3), dk, head_color=dk, leg_color=dk,
                     extras=ex)


@animal
def robo_dog():
    steel, dk, cyan, orange = hexc("#b8c3d6"), hexc("#4a5366"), hexc("#28e8ff"), hexc("#ff9a1a")
    ex = [("head", (0, -0.3, -0.1), (0.3, 0.16, 0.18), dk, {}),
          ("head", (0, -0.235, 0.06), (0.4, 0.02, 0.12), cyan, {"emit": 3.0}),                  # visor
          ("head", (0.14, 0.0, 0.34), (0.03, 0.03, 0.26), dk, {}),                                # antenna
          ("head", (0.14, 0.0, 0.48), (0.07, 0.07, 0.07), hexc("#ff3a3a"), {"emit": 3.0})]
    for sd in (1, -1):
        ex.append(("head", (sd * 0.27, 0.04, 0.12), (0.06, 0.16, 0.24), dk, {"taper": 0.3}))     # metal ears
        ex.append(("body", (sd * 0.31, -0.1, 0.72), (0.02, 0.3, 0.14), cyan, {"emit": 2.0}))      # side lights
        ex.append(("body", (sd * 0.16, 0.42, 1.0), (0.14, 0.2, 0.26), dk, {}))                    # jetpack
        ex.append(("body", (sd * 0.16, 0.42, 0.83), (0.1, 0.1, 0.08), orange, {"emit": 3.0}))
    for i in range(4):
        ex.append(("body", (0, -0.35 + i * 0.22, 0.915), (0.42, 0.04, 0.03), dk, {}))             # panel lines
    ex.append(("body", (0, -0.51, 0.66), (0.22, 0.02, 0.18), cyan, {"emit": 2.5}))                # chest core
    return quadruped("RoboDog", (0.6, 1.0, 0.5), 0.4, (0.5, 0.46, 0.42), steel, leg_color=dk,
                     tail=(0.4, dk), extras=ex + [("tail", (0, 0.82, 0.85), (0.08, 0.08, 0.08), cyan, {"emit": 3.0})])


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
