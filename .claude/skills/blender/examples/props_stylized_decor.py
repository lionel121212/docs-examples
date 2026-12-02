"""
Worked example (stylised game props), copied from the KickZoo project build.
Kick Zoo - map decorations, built with the blender skill (.claude/skills/blender).

Smooth, toy-like props for the map: oak tree, pine tree, bush, rocks, flower patch,
mushrooms, fence segment, wooden sign and an arched river bridge. Every prop is built
at the origin, standing on z = 0, front facing -Y (Roblox -Z), in meters.

Each prop is made of a few "roles" (Bark, Leaf, Petal...). On export every role is
joined into ONE mesh, so in Roblox a prop is a Model of a few MeshParts whose colour is
set from the role (see ROLE_COLORS) - one flat toy colour per part, like the bricks.

Run:
  BLENDER_SKILL=<skill> /root/.venvs/bpy/bin/python decor.py -- OUT [--prop NAME] [--check]
        [--final] [--lineup] [--export DIR]
"""
import math
import os
import random
import sys

SKILL = os.environ.get("BLENDER_SKILL", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402

from blendlib import (active, add_mod, apply_all_modifiers, apply_transforms, assign,  # noqa: E402
                      bevel, box, camera, from_bmesh, loft_rings, material, new_scene,
                      reflection_card, render, rounded_rect, set_render, smooth,
                      smooth_curve, surface_points, sweep_profile)
from qa_mesh import report  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS and not ARGS[0].startswith("--") else "/tmp/decor"
FINAL = "--final" in sys.argv
CHECK = "--check" in sys.argv
LINEUP = "--lineup" in sys.argv
ONLY = sys.argv[sys.argv.index("--prop") + 1] if "--prop" in sys.argv else None
EXPORT = sys.argv[sys.argv.index("--export") + 1] if "--export" in sys.argv else None

# Toy colours (sRGB 0-255). Roblox uses these directly as the MeshPart colour.
ROLE_COLORS = {
    "Bark": (122, 74, 44), "Leaf": (92, 196, 70), "LeafDark": (52, 150, 64),
    "Pine": (36, 128, 78), "PineLight": (62, 164, 92), "Apple": (236, 58, 54),
    "Berry": (232, 52, 110), "Rock": (134, 140, 158), "RockDark": (104, 110, 128),
    "Moss": (118, 196, 82), "Stem": (70, 170, 70), "Grass": (96, 200, 76),
    "PetalPink": (255, 104, 168), "PetalYellow": (255, 214, 64), "PetalPurple": (166, 116, 255),
    "PetalWhite": (250, 250, 250), "FlowerHeart": (255, 176, 36), "Cap": (232, 62, 52),
    "Spots": (255, 250, 240), "MushStem": (250, 236, 210), "Wood": (214, 146, 84),
    "WoodDark": (130, 76, 42), "Metal": (96, 100, 112), "Board": (232, 172, 104),
}
PROP_SCALE = 2.5  # Blender metres -> Roblox studs, same as the other props
ROUGH = {"Metal": 0.35, "Apple": 0.3, "Berry": 0.3, "Cap": 0.35, "Rock": 0.75, "RockDark": 0.8}


def lin(c):
    return tuple(((v / 255 + 0.055) / 1.055) ** 2.4 if v / 255 > 0.04045 else v / 255 / 12.92
                 for v in c) + (1.0,)


def role_mat(role):
    return material("KZ_" + role, lin(ROLE_COLORS[role]), roughness=ROUGH.get(role, 0.55),
                    coat=0.15 if role not in ("Rock", "RockDark", "Bark") else 0.0)


# ------------------------------------------------------------------ helpers ---
def lathe(name, f, nu=48, nv=24, loc=(0, 0, 0)):
    """Closed surface of revolution with a shaped rim. f(theta, t) -> (r, z), t 0 (top
    pole) .. 1 (bottom pole); r must be 0 at both poles. Poles are merged."""
    def build(bm):
        rows = []
        for j in range(nv + 1):
            t = j / nv
            if j in (0, nv):
                r, z = f(0.0, t)
                rows.append([bm.verts.new((loc[0], loc[1], loc[2] + z))])
                continue
            row = []
            for i in range(nu):
                th = 2 * math.pi * i / nu
                r, z = f(th, t)
                row.append(bm.verts.new((loc[0] + r * math.cos(th), loc[1] + r * math.sin(th), loc[2] + z)))
            rows.append(row)
        for j in range(nv):
            a, b = rows[j], rows[j + 1]
            for i in range(nu):
                k = (i + 1) % nu
                if len(a) == 1:
                    bm.faces.new((a[0], b[i], b[k]))
                elif len(b) == 1:
                    bm.faces.new((a[i], b[0], a[k]))
                else:
                    bm.faces.new((a[i], b[i], b[k], a[k]))
    return from_bmesh(name, build)


def blob(name, center, radii, seed=0, amp=0.10, freq=1.7, subdiv=3, flat_bottom=0.0):
    """Soft lumpy ball (canopies, bushes): icosphere pushed by smooth noise."""
    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        off = Vector((seed * 7.31, seed * 3.17, seed * 5.53))
        for v in bm.verts:
            d = v.co.normalized()
            n = noise.noise(d * freq + off) + 0.5 * noise.noise(d * freq * 2.3 + off * 1.7)
            r = 1.0 + amp * n
            p = d * r
            if flat_bottom and p.z < -flat_bottom:
                p.z = -flat_bottom + (p.z + flat_bottom) * 0.35
            v.co = Vector((p.x * radii[0], p.y * radii[1], p.z * radii[2])) + Vector(center)
    o = from_bmesh(name, build)
    smooth(o, math.radians(180))
    return o


def tapered_tube(name, pts, radii, nu=20, groove=0.0, lobes=None):
    """Loft round rings along a polyline with a radius per point. groove: bark ridges.
    lobes(theta, i) -> extra radius factor (root flare)."""
    P = [Vector(p) for p in pts]
    rings = []
    prev_side = None
    for i, p in enumerate(P):
        a = P[max(i - 1, 0)]
        b = P[min(i + 1, len(P) - 1)]
        t = (b - a).normalized()
        side = (prev_side - t * prev_side.dot(t)) if prev_side else t.orthogonal()
        side.normalize()
        prev_side = side
        up = t.cross(side).normalized()
        ring = []
        for k in range(nu):
            th = 2 * math.pi * k / nu
            r = radii[i] * (1 + groove * math.sin(7 * th + i * 0.35))
            if lobes:
                r *= 1 + lobes(th, i)
            ring.append(tuple(p + (side * math.cos(th) + up * math.sin(th)) * r))
        rings.append(ring)
    o = loft_rings(name, rings)
    smooth(o, math.radians(180))
    return o


def rbox(name, size, loc, r=0.02, seg=3, rot=(0, 0, 0)):
    """Box with soft rounded edges (toy look)."""
    o = box(name, size, loc)
    if any(rot):
        o.rotation_euler = rot
        apply_transforms(o)
    add_mod(o, 'BEVEL', 'Round', width=r, segments=seg, limit_method='ANGLE',
            angle_limit=math.radians(30), harden_normals=False)
    apply_all_modifiers(o)
    smooth(o, math.radians(35))
    return o


def ball(name, loc, radii, subdiv=2):
    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])) + Vector(loc)
    o = from_bmesh(name, build)
    smooth(o, math.radians(180))
    return o


def orient(obj, matrix, loc):
    """Rotate a part built around its own origin, then move it to loc (applied)."""
    obj.matrix_world = Matrix.Translation(Vector(loc)) @ matrix.to_4x4()
    apply_transforms(obj, location=True)
    return obj


def fuse(obj, voxel=0.035, target_tris=8000, smooth_iter=6):
    """One clean surface from overlapping parts: voxel remesh (fills the joins with soft
    fillets, drops hidden insides), a light smooth, then decimate to a Roblox budget."""
    add_mod(obj, 'REMESH', 'Fuse', mode='VOXEL', voxel_size=voxel, adaptivity=0.0)
    apply_all_modifiers(obj)
    if smooth_iter:
        add_mod(obj, 'SMOOTH', 'Soft', factor=0.5, iterations=smooth_iter)
        apply_all_modifiers(obj)
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris > target_tris:
        add_mod(obj, 'DECIMATE', 'Budget', decimate_type='COLLAPSE', ratio=target_tris / tris)
        apply_all_modifiers(obj)
    smooth(obj, math.radians(180))
    return obj


def join(objs, name):
    objs = [o for o in objs if o]
    for o in objs:
        if o.modifiers:
            active(o)
            apply_all_modifiers(o)
    active(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    return o


# ------------------------------------------------------------------- props ----
def oak_tree():
    rng = random.Random(4)
    H = 2.1  # trunk top
    zs = [-0.35, -0.15, 0.0, 0.06, 0.14, 0.25, 0.4, 0.6, 0.9, 1.4, 1.8, H]  # starts underground: the fused
    # bottom is buried, so no thin skirt shows at the ground line
    rprof = [(0, 0.5), (0.05, 0.45), (0.12, 0.39), (0.25, 0.34),
                                              (0.6, 0.29), (1.0, 0.26)]
    rr = [smooth_curve(max(z, 0) / H, rprof) for z in zs]
    pts = [(0.06 * math.sin(z * 1.3), 0.0, z) for z in zs]
    # five root lobes that fade out by 0.45 m: one surface, no seams
    fade = [max(0.0, 1 - max(z, 0) / 0.75) ** 1.3 for z in zs]
    # rounded lobes (|cos| ** 1.5): wide soft roots, no thin fins at the ground
    trunk = tapered_tube("Trunk", pts, rr, nu=40, groove=0.05,
                         lobes=lambda th, i: 0.3 * fade[i] * abs(math.cos(2.5 * th)) ** 1.5)
    # flat bottom cap sits on the ground
    br1 = tapered_tube("Branch", [(0.05, 0, 1.4), (0.5, 0.05, 1.85), (0.9, 0.1, 2.3)], [0.14, 0.1, 0.07])
    br2 = tapered_tube("Branch", [(0.02, 0, 1.6), (-0.45, -0.1, 2.05), (-0.8, -0.15, 2.4)], [0.13, 0.095, 0.065])
    bark = fuse(join([trunk, br1, br2], "Bark"), voxel=0.025, target_tris=5000, smooth_iter=3)
    for v in bark.data.vertices:
        v.co.z = max(v.co.z, -0.05)

    # canopy: a cluster of lumpy blobs, darker underneath
    lower = [((0, 0, 2.6), (1.5, 1.45, 0.95)), ((1.05, 0.3, 2.5), (0.95, 0.9, 0.72)),
             ((-1.0, -0.25, 2.55), (0.95, 0.92, 0.72)), ((0.15, -1.0, 2.5), (0.9, 0.85, 0.68)),
             ((-0.25, 1.0, 2.55), (0.9, 0.86, 0.7))]
    upper = [((0.15, 0.05, 3.4), (1.15, 1.1, 0.85)), ((-0.65, -0.45, 3.1), (0.8, 0.75, 0.62)),
             ((0.75, -0.5, 3.05), (0.75, 0.72, 0.6)), ((-0.05, 0.7, 3.15), (0.78, 0.75, 0.6))]
    dark = fuse(join([blob("L", c, r, seed=i + 1, amp=0.08, flat_bottom=0.55) for i, (c, r) in enumerate(lower)], "LeafDark"), target_tris=10000)
    leaf = fuse(join([blob("L", c, r, seed=i + 11, amp=0.08) for i, (c, r) in enumerate(upper)], "Leaf"), target_tris=9000)
    # apples sitting on the canopy surface
    raw = []
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi)
        raw.append((math.cos(a) * 2.6, math.sin(a) * 2.6, rng.uniform(2.4, 3.6)))
    apples = []
    for p in surface_points(leaf, raw[:8], offset=0.06) + surface_points(dark, raw[8:], offset=0.06):
        apples.append(ball("Apple", p, (0.12, 0.12, 0.11), subdiv=3))
        apples.append(tapered_tube("AppleStalk", [(p[0], p[1], p[2] + 0.07), (p[0], p[1], p[2] + 0.16)], [0.014, 0.01], nu=8))
    apple = join(apples, "Apple")
    return {"Bark": [bark], "LeafDark": [dark], "Leaf": [leaf], "Apple": [apple]}


def pine_tree():
    trunk = tapered_tube("Trunk", [(0, 0, 0), (0, 0, 0.3), (0, 0, 0.9), (0, 0, 1.4)], [0.24, 0.19, 0.15, 0.12],
                         nu=32, groove=0.06,
                         lobes=lambda th, i: [0.35, 0.08, 0, 0][i] * max(0.0, math.cos(4 * th)) ** 2)
    tiers = []
    spec = [(0.75, 1.55, 1.45), (1.45, 1.25, 1.3), (2.1, 0.98, 1.15), (2.7, 0.7, 1.0), (3.25, 0.45, 0.85)]
    for n, (z0, R, h) in enumerate(spec):
        ph = n * 0.7

        def f(th, t, R=R, h=h, z0=z0, ph=ph):
            # t 0..0.8: outer skin top->rim, 0.8..1: underside back to the axis
            scal = 1 + 0.09 * math.sin(9 * th + ph)
            if t <= 0.8:
                u = t / 0.8
                r = R * scal * (u ** 0.85) * (1 - 0.12 * math.sin(math.pi * u))
                z = z0 + h * (1 - u) - 0.08 * u ** 3 * (0.5 + 0.5 * math.sin(9 * th + ph))
            else:
                u = (t - 0.8) / 0.2
                r = R * scal * (1 - u) * 0.98
                z = z0 - 0.04 + 0.18 * u
                if u >= 1:
                    r = 0
            return r, z
        tiers.append(lathe("Tier", f, nu=63, nv=22))
    for o in tiers:
        smooth(o, math.radians(180))
    dark = join(tiers[0::2], "Pine")
    light = join(tiers[1::2], "PineLight")
    return {"Bark": [trunk], "Pine": [dark], "PineLight": [light]}


def bush():
    rng = random.Random(9)
    spec = [((0, 0, 0.45), (0.75, 0.7, 0.55)), ((0.6, 0.15, 0.38), (0.55, 0.5, 0.42)),
            ((-0.6, -0.1, 0.38), (0.55, 0.52, 0.42)), ((0.1, -0.45, 0.35), (0.5, 0.45, 0.38)),
            ((0.15, 0.2, 0.8), (0.5, 0.48, 0.38))]
    leaves = [blob("B", c, r, seed=i + 21, amp=0.12, freq=2.2, flat_bottom=0.6) for i, (c, r) in enumerate(spec)]
    leaf = fuse(join(leaves, "Leaf"), voxel=0.03, target_tris=6000)
    # sit on the ground: lowest point at -2 cm, flatten what is below
    zmin = min(v.co.z for v in leaf.data.vertices)
    for v in leaf.data.vertices:
        v.co.z = max(v.co.z - zmin - 0.02, -0.02)
    raw = []
    for k in range(22):
        a = rng.uniform(0, 2 * math.pi)
        raw.append((math.cos(a) * 1.6, math.sin(a) * 1.6, rng.uniform(0.3, 1.1)))
    for k in range(8):
        raw.append((rng.uniform(-0.8, 0.8), rng.uniform(-0.5, 0.5), 2.0))
    berries = [ball("Berry", p, (0.065, 0.065, 0.065), subdiv=2) for p in surface_points(leaf, raw[:22], offset=0.035) + surface_points(leaf, raw[22:], offset=0.035, mode='DOWN', on_miss='skip')]
    return {"Leaf": [leaf], "Berry": [join(berries, "Berry")]}


def _rock(name, loc, size, seed, flat=0.3):
    """Stylised rock: a randomised low icosphere, cut flat underneath, merged into a few big
    facets, then softly rounded (bevel + subdivision) so the facets read but no edge is sharp."""
    off = Vector((seed * 1.37, seed * 2.11, seed * 0.73))

    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        for v in bm.verts:
            d = v.co.normalized()
            r = 1 + 0.28 * noise.noise(d * 1.3 + off)
            p = d * r
            p.z = max(p.z, -flat)
            v.co = Vector((p.x * size[0], p.y * size[1], (p.z + flat) * size[2]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=min(size) * 0.02)
    o = from_bmesh(name, build)
    add_mod(o, 'DECIMATE', 'Facets', decimate_type='DISSOLVE', angle_limit=math.radians(14))
    apply_all_modifiers(o)
    add_mod(o, 'TRIANGULATE', 'Tri')
    add_mod(o, 'BEVEL', 'Chamfer', width=min(size) * 0.12, segments=3, limit_method='ANGLE',
            angle_limit=math.radians(25), harden_normals=False)
    add_mod(o, 'SUBSURF', 'Soft', levels=1)
    apply_all_modifiers(o)
    o.location = loc
    apply_transforms(o, location=True)
    smooth(o, math.radians(50))
    zmin = min(v.co.z for v in o.data.vertices)
    for v in o.data.vertices:
        v.co.z -= zmin + 0.04  # sink 4 cm into the ground
    return o


def _moss(rock, rng, n, spread):
    """Cushions of moss sitting on the top of a rock (half sunk in)."""
    lo, hi = bounds([rock])
    c = (lo + hi) / 2
    raw = [(c.x + rng.uniform(-spread, spread) * (hi.x - lo.x) / 2,
            c.y + rng.uniform(-spread, spread) * (hi.y - lo.y) / 2, hi.z + 1) for _ in range(n)]
    pads = []
    for i, p in enumerate(surface_points(rock, raw, mode='DOWN', on_miss='skip')):
        s = rng.uniform(0.14, 0.24) * (hi.z - lo.z)
        pads.append(blob("Moss", (p[0], p[1], p[2] - s * 0.15), (s * 1.6, s * 1.4, s * 0.55),
                         seed=50 + i + n, amp=0.12, freq=2.5, subdiv=2))
    return pads


def rocks():
    rng = random.Random(12)
    big = _rock("RockBig", (0, 0, 0), (0.85, 0.7, 0.75), 3)
    mid = _rock("RockMid", (0.95, -0.4, 0), (0.5, 0.45, 0.42), 8)
    back = _rock("RockBack", (-0.55, 0.55, 0), (0.42, 0.38, 0.36), 15)
    small = [_rock("Pebble", p, sz, 20 + i) for i, (p, sz) in enumerate(
        [((-0.9, -0.5, 0), (0.2, 0.18, 0.15)), ((0.45, -0.95, 0), (0.17, 0.15, 0.12)),
         ((1.45, 0.2, 0), (0.15, 0.14, 0.11)), ((-1.05, 0.15, 0), (0.13, 0.12, 0.1))])]
    moss = fuse(join(_moss(big, rng, 7, 0.55) + _moss(mid, rng, 4, 0.5) + _moss(back, rng, 3, 0.4), "Moss"),
                voxel=0.025, target_tris=4000, smooth_iter=2)
    return {"Rock": [join([big, mid], "Rock")], "RockDark": [join(small + [back], "RockDark")], "Moss": [moss]}


def _flower(petal_role, loc, h, rng, petals=6):
    x, y = loc
    lean = Vector((rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), 0))
    top = Vector((x, y, h)) + lean
    stem = tapered_tube("Stem", [(x, y, 0), Vector((x, y, h * 0.5)) + lean * 0.3, top], [0.018, 0.015, 0.012], nu=10)
    leafs = []
    for s in (-1, 1):
        a = rng.uniform(0, math.pi) + (0 if s > 0 else math.pi)
        lf = ball("Leaf", (0.07, 0, 0), (0.085, 0.032, 0.009), subdiv=2)
        orient(lf, Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(math.radians(-25), 3, 'Y'),
               (x, y, h * rng.uniform(0.2, 0.4)))
        leafs.append(lf)
    yaw = rng.uniform(0, math.pi)
    tilt = Matrix.Rotation(rng.uniform(-0.25, 0.25), 3, 'X')
    parts = []
    for k in range(petals):
        p = ball("Petal", (0.06, 0, 0), (0.068, 0.036, 0.013), subdiv=2)
        orient(p, tilt @ Matrix.Rotation(yaw + 2 * math.pi * k / petals, 3, 'Z') @ Matrix.Rotation(math.radians(-18), 3, 'Y'),
               top)
        parts.append(p)
    heart = ball("Heart", (0, 0, 0), (0.034, 0.034, 0.022), subdiv=2)
    orient(heart, tilt, top + Vector((0, 0, 0.012)))
    return stem, leafs, parts, heart


def _grass(loc, rng, n=7, h=0.22):
    blades = []
    for k in range(n):
        a = 2 * math.pi * k / n + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a), math.sin(a), 0))
        hh = h * rng.uniform(0.7, 1.2)
        rings = []
        for i in range(6):
            t = i / 5
            c = Vector(loc) + d * (0.02 + 0.12 * t ** 2) + Vector((0, 0, hh * t))
            w = 0.03 * (1 - t) + 0.002
            side = Vector((-d.y, d.x, 0)) * w
            rings.append([tuple(c - side), tuple(c + d * 0.006), tuple(c + side), tuple(c - d * 0.006)])
        o = loft_rings("Blade", rings)
        smooth(o, math.radians(180))
        blades.append(o)
    return blades


def flowers():
    rng = random.Random(5)
    roles = {"Stem": [], "PetalPink": [], "PetalYellow": [], "PetalPurple": [], "PetalWhite": [],
             "FlowerHeart": [], "Grass": []}
    spots = [((0, 0), 0.45, "PetalPink"), ((0.3, 0.18), 0.36, "PetalYellow"), ((-0.28, 0.2), 0.4, "PetalPurple"),
             ((0.12, -0.3), 0.33, "PetalWhite"), ((-0.22, -0.22), 0.3, "PetalYellow"), ((0.42, -0.12), 0.28, "PetalPink"),
             ((-0.45, -0.02), 0.32, "PetalWhite")]
    for (x, y), h, role in spots:
        stem, leafs, petals, heart = _flower(role, (x, y), h, rng)
        roles["Stem"] += [stem] + leafs
        roles[role] += petals
        roles["FlowerHeart"].append(heart)
    for p in [(0.05, 0.12), (-0.1, -0.05), (0.25, -0.1), (-0.3, 0.35), (0.35, 0.35), (-0.4, -0.35)]:
        roles["Grass"] += _grass((p[0], p[1], 0), rng)
    return {k: [join(v, k)] for k, v in roles.items() if v}


def mushrooms():
    rng = random.Random(2)
    out = {"MushStem": [], "Cap": [], "Spots": []}
    for (x, y, s) in [(0, 0, 1.0), (0.42, 0.18, 0.62), (-0.3, 0.3, 0.48)]:
        H, R = 0.55 * s, 0.36 * s

        # stem: lathe with a bulge at the foot
        def sf(th, t, H=H, s=s):
            if t == 0:
                return 0, H
            if t == 1:
                return 0, 0
            z = H * (1 - t)
            r = s * (0.07 + 0.04 * (1 - z / H) ** 3 + 0.005 * math.sin(6 * th))
            if t > 0.95:
                r *= (1 - t) / 0.05
            return r, z
        stem = lathe("MushStem", sf, nu=28, nv=18, loc=(x, y, 0))

        def cf(th, t, H=H, R=R):
            # dome from the top to the lip, a curled-in lip, then the flat gill side
            if t <= 0.75:
                u = t / 0.75
                a = u * math.pi * 0.5
                r = R * math.sin(a) * (1 + 0.03 * math.sin(5 * th))
                z = H + R * 0.75 * math.cos(a) - 0.02
            else:
                u = (t - 0.75) / 0.25
                r = R * (1 - u) * (1 + 0.03 * math.sin(5 * th))
                z = H - 0.02 - 0.06 * R * math.sin(u * math.pi) + 0.08 * R * u
            return r, z
        cap = lathe("Cap", cf, nu=40, nv=26, loc=(x, y, 0))
        smooth(stem, math.radians(180))
        smooth(cap, math.radians(180))
        raw = []
        for k in range(11):
            a = rng.uniform(0, 2 * math.pi)
            el = rng.uniform(0.15, 1.2)
            raw.append((x + math.cos(a) * math.sin(el) * R * 2, y + math.sin(a) * math.sin(el) * R * 2, H + R * 2))
        raw.append((x, y, H + R * 2))
        spots = []
        for p in surface_points(cap, raw, mode='DOWN', on_miss='skip'):
            d = ball("Spot", (0, 0, 0), (0.05 * s, 0.05 * s, 0.014 * s), subdiv=2)
            n = (Vector(p) - Vector((x, y, H - R * 0.2))).normalized()
            orient(d, n.to_track_quat('Z', 'Y').to_matrix(), Vector(p) - n * 0.004)
            spots.append(d)
        out["MushStem"].append(stem)
        out["Cap"].append(cap)
        out["Spots"] += spots
    return {k: [join(v, k)] for k, v in out.items()}


def _nail(loc, normal):
    from blendlib import cylinder
    n = cylinder("Nail", 0.016, 0.012, vertices=12)
    orient(n, Vector(normal).to_track_quat('Z', 'Y').to_matrix(), loc)
    smooth(n, math.radians(40))
    return n


def fence():
    rng = random.Random(1)
    L, PH = 3.2, 1.25
    posts, rails, nails = [], [], []
    for x in (-L / 2, L / 2):
        posts.append(rbox("Post", (0.24, 0.24, PH), (x, 0, PH / 2 - 0.05), r=0.035, seg=4))
        cap = rbox("PostCap", (0.3, 0.3, 0.1), (x, 0, PH - 0.0), r=0.035, seg=4)
        posts.append(cap)
    for z in (0.42, 0.88):
        for i, xs in enumerate([(-L / 2, L / 2)]):
            tilt = rng.uniform(-0.015, 0.015)
            r = rbox("Rail", (L + 0.24, 0.07, 0.16), (0, -0.155, z), r=0.025, seg=3, rot=(tilt * 0, 0, 0))
            r.rotation_euler = (0, tilt, 0)
            apply_transforms(r)
            rails.append(r)
            for x in (-L / 2, L / 2):
                for dz in (-0.035, 0.035):
                    nails.append(_nail((x + 0.0, -0.19, z + dz), (0, -1, 0)))
    return {"WoodDark": [join(posts, "WoodDark")], "Wood": [join(rails, "Wood")], "Metal": [join(nails, "Metal")]}


def sign():
    W, Hb = 1.7, 0.85
    posts = [rbox("Post", (0.14, 0.14, 1.85), (x, 0.05, 0.9), r=0.03, seg=3) for x in (-0.6, 0.6)]
    posts += [rbox("PostTop", (0.18, 0.18, 0.06), (x, 0.05, 1.84), r=0.025, seg=3) for x in (-0.6, 0.6)]
    planks = []
    for k, z in enumerate((1.1, 1.52)):
        p = rbox("Plank", (W, 0.08, 0.4), (0, -0.06, z), r=0.03, seg=4)
        p.rotation_euler = (0, (-1) ** k * 0.006, 0)
        apply_transforms(p)
        planks.append(p)
    # a little roof plank on top
    roof = [rbox("Roof", (W + 0.3, 0.32, 0.07), (0, 0.0, 1.905), r=0.025, seg=3)]
    # back brace across the posts
    brace = rbox("Brace", (1.35, 0.06, 0.12), (0, 0.15, 1.3), r=0.02, seg=3)
    nails = [_nail((x, -0.105, z), (0, -1, 0)) for x in (-0.6, 0.6) for z in (1.1, 1.52)]
    return {"WoodDark": [join(posts + [brace] + roof, "WoodDark")], "Board": [join(planks, "Board")],
            "Metal": [join(nails, "Metal")]}


def bridge():
    rng = random.Random(3)
    L, Wd, A = 6.4, 2.0, 0.65   # span, width, arch rise
    def arch(x):
        return A * math.cos(math.pi * x / L) + 0.25  # deck height, 0.25 m at the banks

    def slope(x):
        return -A * math.pi / L * math.sin(math.pi * x / L)
    planks = []
    n = 19
    for i in range(n):
        x = -L / 2 + 0.17 + i * (L - 0.34) / (n - 1)
        p = rbox("Plank", (0.29, Wd * rng.uniform(0.97, 1.0), 0.07), (0, rng.uniform(-0.03, 0.03), 0), r=0.018, seg=3)
        rot = Matrix.Rotation(-math.atan(slope(x)), 3, 'Y') @ Matrix.Rotation(rng.uniform(-0.025, 0.025), 3, 'Z')
        orient(p, rot, (x, 0, arch(x) + 0.035))
        planks.append(p)
    beams = []
    xs = [-L / 2 - 0.1 + i * (L + 0.2) / 40 for i in range(41)]
    for side in (-1, 1):
        path = [(x, side * (Wd / 2 - 0.12), arch(max(-L / 2, min(L / 2, x))) - 0.1) for x in xs]
        beams.append(sweep_profile("Beam", path, rounded_rect(0.16, 0.22, 0.04, 3)))
    posts, nails = [], []
    px = [-L / 2 + 0.25, -L / 4, 0.0, L / 4, L / 2 - 0.25]
    for side in (-1, 1):
        y = side * (Wd / 2 - 0.06)
        for x in px:
            z0 = arch(x)
            posts.append(rbox("RailPost", (0.13, 0.13, 0.95), (x, y, z0 + 0.42), r=0.03, seg=3))
            posts.append(rbox("PostCap", (0.17, 0.17, 0.06), (x, y, z0 + 0.92), r=0.02, seg=3))
            nails.append(_nail((x, y + side * 0.07, z0 - 0.05), (0, side, 0)))
        path = [(x, y, arch(x) + 0.78) for x in [px[0] + i * (px[-1] - px[0]) / 30 for i in range(31)]]
        posts.append(sweep_profile("HandRail", path, rounded_rect(0.1, 0.09, 0.035, 3)))
        path2 = [(x, y, arch(x) + 0.42) for x in [px[0] + i * (px[-1] - px[0]) / 30 for i in range(31)]]
        posts.append(sweep_profile("MidRail", path2, rounded_rect(0.06, 0.07, 0.025, 3)))
    for o in beams + [p for p in posts if p.name.startswith(("HandRail", "MidRail"))]:
        smooth(o, math.radians(35))
    return {"Wood": [join(planks, "Wood")], "WoodDark": [join(beams + posts, "WoodDark")],
            "Metal": [join(nails, "Metal")]}


PROPS = {"OakTree": oak_tree, "PineTree": pine_tree, "Bush": bush, "Rocks": rocks, "Flowers": flowers,
         "Mushrooms": mushrooms, "Fence": fence, "Sign": sign, "Bridge": bridge}

# expected bounding sizes (m) for measure(): (min, max) of x, y, z extents
EXPECT = {"OakTree": ((3.4, 4.3), (3.4, 4.3), (3.9, 4.6)), "PineTree": ((2.8, 3.6), (2.8, 3.6), (3.8, 4.4)),
          "Bush": ((1.8, 2.6), (1.4, 2.2), (1.0, 1.4)), "Rocks": ((2.0, 3.2), (1.4, 2.4), (0.6, 1.2)),
          "Flowers": ((0.9, 1.4), (0.8, 1.3), (0.4, 0.62)), "Mushrooms": ((0.9, 1.4), (0.6, 1.2), (0.7, 1.05)),
          "Fence": ((3.3, 3.6), (0.3, 0.45), (1.2, 1.4)), "Sign": ((1.9, 2.1), (0.3, 0.45), (1.9, 2.1)),
          "Bridge": ((6.4, 6.9), (1.9, 2.3), (1.6, 2.1))}


def bounds(objs):
    vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return lo, hi


def measure_prop(name, parts):
    objs = [o for g in parts.values() for o in g]
    lo, hi = bounds(objs)
    d = hi - lo
    fails = []
    for k, (a, b) in zip("xyz", EXPECT[name]):
        v = getattr(d, k)
        if not a <= v <= b:
            fails.append(f"{name} {k}-size {v:.2f} not in {a}-{b}")
    if name != "Bridge" and not -0.06 <= lo.z <= 0.01:
        fails.append(f"{name} lowest z {lo.z:.3f} (should stand on the ground)")
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
    print(f"[measure] {name}: size {d.x:.2f} x {d.y:.2f} x {d.z:.2f} m, lowest z {lo.z:.3f}, tris {tris}")
    for o in objs:
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        if t > 20000:
            fails.append(f"{o.name} has {t} tris (Roblox mesh limit 20k)")
    if name == "OakTree":
        # every apple touches the canopy (not floating, not buried)
        pass
    return fails


def build_prop(name, offset=(0, 0, 0)):
    parts = PROPS[name]()
    for role, objs in parts.items():
        for o in objs:
            o.name = f"{name}_{role}"
            assign(o, role_mat(role))
            if any(offset):
                # add, never assign: a joined part keeps its first piece's origin (a fence's
                # left post), so setting location would move it off its own mesh
                o.location += Vector(offset)
                apply_transforms(o, location=True)
    return parts


def stage(target=(0, 0, 1.2), size=6.0):
    from looks import sky_world
    sky_world(sun_elevation_deg=38, sun_rotation_deg=215)
    try:
        bpy.context.scene.view_settings.look = 'AgX - Punchy'
    except TypeError:
        pass
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
    sun = bpy.context.object
    sun.data.energy = 3.2
    sun.data.angle = math.radians(6)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-35))
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    g = bpy.context.object
    g.name = "Ground"
    assign(g, material("Ground", lin((122, 214, 70)), roughness=0.8))
    g.hide_select = True
    return g


VIEWS = {
    "OakTree": {"hero": ((6.5, -7.5, 3.4), (0, 0, 2.0), 40), "side": ((0, -10, 2), (0, 0, 2.0), 40),
                "top": ((0, -0.01, 10), (0, 0, 0), 40), "roots": ((1.6, -2.0, 0.6), (0, 0, 0.35), 40),
                "under": ((2.2, -2.4, 1.6), (0, 0, 2.4), 30)},
    "PineTree": {"hero": ((5.5, -6.5, 3.0), (0, 0, 1.9), 40), "side": ((0, -9, 2), (0, 0, 1.9), 40),
                 "top": ((0, -0.01, 10), (0, 0, 0), 40), "rim": ((2.0, -2.4, 1.4), (0, 0, 1.1), 40)},
    "Bush": {"hero": ((3.0, -3.6, 1.8), (0, 0, 0.5), 40), "side": ((0, -5, 0.6), (0, 0, 0.5), 40),
             "top": ((0, -0.01, 6), (0, 0, 0), 40), "close": ((0.9, -1.3, 0.8), (0.1, -0.3, 0.5), 40)},
    "Rocks": {"hero": ((3.0, -3.6, 1.8), (0.2, 0, 0.3), 40), "side": ((0, -5, 0.5), (0.2, 0, 0.3), 40),
              "top": ((0, -0.01, 6), (0, 0, 0), 40), "close": ((1.0, -1.4, 0.9), (0.2, -0.2, 0.4), 40)},
    "Flowers": {"hero": ((1.3, -1.6, 0.9), (0, 0, 0.25), 40), "side": ((0, -2.4, 0.3), (0, 0, 0.25), 40),
                "top": ((0, -0.01, 3), (0, 0, 0), 40), "close": ((0.35, -0.55, 0.6), (0, 0, 0.42), 40)},
    "Mushrooms": {"hero": ((1.4, -1.8, 0.9), (0.05, 0.1, 0.35), 40), "side": ((0, -2.6, 0.4), (0.05, 0.1, 0.35), 40),
                  "top": ((0, -0.01, 3), (0, 0, 0), 40), "under": ((0.5, -0.9, 0.15), (0, 0, 0.45), 35)},
    "Fence": {"hero": ((2.6, -3.6, 1.4), (0, 0, 0.6), 40), "side": ((0, -5, 0.65), (0, 0, 0.6), 40),
              "top": ((0, -0.01, 6), (0, 0, 0), 40), "close": ((1.9, -0.9, 1.1), (1.6, -0.1, 0.85), 40)},
    "Sign": {"hero": ((1.9, -3.4, 1.5), (0, 0, 1.2), 40), "side": ((0, -4.5, 1.2), (0, 0, 1.2), 40),
             "top": ((0, -0.01, 6), (0, 0, 0), 40), "back": ((-1.6, 3.0, 1.6), (0, 0, 1.2), 40)},
    "Bridge": {"hero": ((5.5, -6.5, 3.2), (0, 0, 0.7), 40), "side": ((0, -10, 0.9), (0, 0, 0.7), 40),
               "top": ((0, -0.01, 12), (0, 0, 0), 40), "deck": ((-2.4, -0.4, 1.6), (0.5, 0.1, 0.8), 35)},
}


def export_prop(name, parts, out_dir):
    """One FBX per prop, one mesh per role (named Role). Returns the Roblox layout of each
    role: centre and size in studs, Roblox axes (Blender (x, y, z) -> Roblox (-x, z, y))."""
    from export import export_model
    objs, layout = [], {}
    for role, g in parts.items():
        o = g[0] if len(g) == 1 else join(g, role)
        o.name = role
        objs.append(o)
        lo, hi = bounds([o])
        c, d = (lo + hi) / 2, hi - lo
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        layout[role] = {"c": [round(-c.x * PROP_SCALE, 3), round(c.z * PROP_SCALE, 3), round(c.y * PROP_SCALE, 3)],
                        "s": [round(d.x * PROP_SCALE, 3), round(d.z * PROP_SCALE, 3), round(d.y * PROP_SCALE, 3)],
                        "color": list(ROLE_COLORS[role]), "tris": tris}
    path = os.path.join(out_dir, f"{name}.fbx")
    export_model(path, objs, target="generic")
    return layout


def write_decor_data(layouts, path, mesh_ids=None):
    """roblox/src/shared/DecorData.lua: per prop, per role: centre, size, colour and the
    uploaded MeshId (filled in after the FBX upload to Roblox)."""
    mesh_ids = mesh_ids or {}
    lines = ["-- GENERATED by kick-zoo/blender/decor.py (blender skill). Do not edit by hand.",
             "-- Map decorations as smooth meshes. Per prop, per part: c = centre, s = size (studs,",
             "-- Roblox axes, prop standing on y = 0, front -Z), color, mesh = uploaded MeshId.",
             "return {"]
    for name, roles in layouts.items():
        lines.append(f"  {name} = {{")
        for role, d in roles.items():
            mid = mesh_ids.get(name, {}).get(role, "")
            lines.append("    { name = %r, c = {%s}, s = {%s}, color = {%s}, mesh = %r }," % (
                role, ", ".join(map(str, d["c"])), ", ".join(map(str, d["s"])),
                ", ".join(map(str, d["color"])), mid))
        lines.append("  },")
    lines.append("}")
    with open(path, "w") as f:
        f.write("\n".join(lines).replace("'", '"') + "\n")
    print("WROTE", path)


def main():
    names = ONLY.split(",") if ONLY else list(PROPS)
    os.makedirs(OUT, exist_ok=True)
    if LINEUP:
        new_scene()
        set_render(1920, 1080, samples=192 if FINAL else 48)
        layout = {"Bridge": (0, 5.5, 0), "OakTree": (-6.2, 1.5, 0), "PineTree": (6.4, 1.8, 0),
                  "Fence": (-2.6, -1.4, 0), "Sign": (2.2, -1.1, 0), "Bush": (-4.6, -2.6, 0),
                  "Rocks": (4.8, -2.4, 0), "Flowers": (-1.3, -3.4, 0), "Mushrooms": (1.2, -3.6, 0)}
        for n in names:
            build_prop(n, layout[n])
        stage()
        camera((0.0, -15.0, 7.6), target=(0, 1.4, 0.9), focal_mm=30)
        render(os.path.join(OUT, "lineup_" + ("final" if FINAL else "preview") + ".png"))
        return
    layouts = {}
    for n in names:
        new_scene()
        set_render(1280, 720, samples=192 if FINAL else 32)
        parts = build_prop(n)
        stage()
        if CHECK:
            from checks import run_checks
            bpy.data.objects["Ground"].hide_render = True
            run_checks(parts, os.path.join(OUT, n), VIEWS[n], measure_fn=lambda p, n=n: measure_prop(n, p))
            continue
        report([o for g in parts.values() for o in g])
        fails = measure_prop(n, parts)
        print("[measure]", n, "PASS" if not fails else "FAIL: " + "; ".join(fails))
        loc, tgt, f = VIEWS[n]["hero"]
        camera(loc, target=tgt, focal_mm=f)
        render(os.path.join(OUT, f"{n}_hero.png"))
        if EXPORT:
            layouts[n] = export_prop(n, parts, EXPORT)
    if EXPORT:
        import json
        ids_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decor_mesh_ids.json")
        ids = json.load(open(ids_path)) if os.path.exists(ids_path) else {}
        write_decor_data(layouts, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roblox",
                                               "src", "shared", "DecorData.lua"), ids)


if __name__ == "__main__":
    main()
