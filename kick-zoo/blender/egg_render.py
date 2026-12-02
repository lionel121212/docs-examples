# Kick Zoo shop egg: a chunky block egg on a frosting stand, rendered to a PNG
# with a transparent background for the shop UI.
#
#   python3.13 egg_render.py <out.png> [theme] [stand 0|1] [size]
#
# themes: mystery (purple/pink), rare (blue/white), secret (violet/teal), giant (orange/yellow)
import math
import random
import sys

import bpy  # noqa: I001 (bpy must load first, it provides bmesh)
import bmesh
from mathutils import Quaternion, Vector

THEMES = {
    "mystery": {"a": (0.30, 0.16, 0.78), "pale": (0.62, 0.50, 1.0), "dark": (0.16, 0.07, 0.48), "glow": (1.0, 0.35, 0.85), "cap": (1.0, 0.93, 0.97), "line": (0.10, 0.03, 0.25)},
    "rare": {"a": (0.10, 0.42, 0.95), "pale": (0.55, 0.80, 1.0), "dark": (0.04, 0.20, 0.60), "glow": (0.55, 1.0, 1.0), "cap": (0.97, 0.99, 1.0), "line": (0.02, 0.08, 0.25)},
    "secret": {"a": (0.36, 0.10, 0.62), "pale": (0.60, 0.35, 0.90), "dark": (0.17, 0.03, 0.34), "glow": (0.30, 1.0, 0.85), "cap": (0.85, 1.0, 0.96), "line": (0.08, 0.02, 0.18)},
    "giant": {"a": (1.0, 0.42, 0.06), "pale": (1.0, 0.72, 0.30), "dark": (0.70, 0.18, 0.02), "glow": (1.0, 0.95, 0.35), "cap": (1.0, 0.97, 0.88), "line": (0.30, 0.08, 0.0)},
}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else "/tmp/egg.png"
THEME = THEMES[argv[1] if len(argv) > 1 else "mystery"]
STAND = (argv[2] != "0") if len(argv) > 2 else True
SIZE = int(argv[3]) if len(argv) > 3 else 768

random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def lin(c):
    # theme colors are written like screen (sRGB) colors; Blender wants linear ones
    return tuple(x ** 2.2 for x in c)


def mat(name, color, emit=0.0, rough=0.45, spec=0.5):
    color = lin(color)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Coat Weight"].default_value = 0.25
    b.inputs["Coat Roughness"].default_value = 0.15
    if emit > 0:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def lerp(c1, c2, t):
    return tuple(c1[i] + (c2[i] - c1[i]) * t for i in range(3))


M = {
    "a": mat("Shell", THEME["a"]),
    "pale": mat("Pale", THEME["pale"]),
    "dark": mat("Dark", THEME["dark"]),
    "glow": mat("Glow", THEME["glow"], emit=1.2),
    "cap": mat("Cap", THEME["cap"], emit=0.12, rough=0.35),
    "cap2": mat("Cap2", lerp(THEME["cap"], THEME["pale"], 0.35), rough=0.35),
    "band": mat("Band", (0.98, 0.97, 1.0), rough=0.3),
    "gem": mat("Gem", THEME["glow"], emit=1.4, rough=0.1),
}
ORDER = list(M.keys())

# ---------------------------------------------------------------- the egg
H, R = 3.9, 1.78
V = 0.27  # block size


def radius(y):
    t = y / (H / 2)
    if t <= -1 or t >= 1:
        return 0.0
    return R * math.sqrt(1 - t * t) * (1 - 0.1 * t) * (1 - 0.06 * t * t)


def inside(x, y, z):
    r = radius(y)
    return x * x + z * z <= r * r


def noise(x, y, z, f, o=0.0):
    return math.sin(x * f + 1.3 + o) * math.sin(y * f * 1.7 + 0.4) * math.sin(z * f + 2.1 - o)


bm = bmesh.new()
mat_index = []
BAND_Y = -0.2
n = math.ceil(R / V) + 1
ny = math.ceil(H / 2 / V) + 1
for iy in range(-ny, ny + 1):
    y = iy * V
    for ix in range(-n, n + 1):
        for iz in range(-n, n + 1):
            x, z = ix * V, iz * V
            if not inside(x, y, z) or radius(y) < V * 0.9:
                continue
            if all(inside(x + dx, y + dy, z + dz) for dx, dy, dz in ((V, 0, 0), (-V, 0, 0), (0, V, 0), (0, -V, 0), (0, 0, V), (0, 0, -V))):
                continue
            h = random.random()
            r = math.hypot(x, z)
            out = Vector((x / r, 0, z / r)) if r > 0.01 else Vector((0, 1, 0))
            pos = Vector((x, y, z))
            size = V
            ang = math.atan2(z, x)
            cap_line = H / 2 - 0.85 + 0.18 * math.sin(ang * 5) + 0.08 * math.sin(ang * 11)
            if y > cap_line:
                key = "cap" if h > 0.3 else "cap2"
                pos += out * 0.04 + Vector((0, 0.03, 0))
            elif abs(y - BAND_Y) < 0.26:
                key = "band"
                pos += out * 0.09
            else:
                if h < 0.06:
                    key = "glow"
                elif noise(x, y, z, 1.4) > 0.18:
                    key = "pale"
                elif noise(x, y, z, 1.9, 1.1) < -0.3:
                    key = "dark"
                else:
                    key = "a"
                # a few blocks stick out to make the shell chunky
                if h > 0.72:
                    pos += out * V * 0.35
                    size = V * 1.12
            # cube
            res = bmesh.ops.create_cube(bm, size=size)
            for vert in res["verts"]:
                vert.co = vert.co + pos
            mat_index.append((len(res["verts"]), ORDER.index(key)))
bm.faces.ensure_lookup_table()
# assign material per cube: create_cube makes 6 faces per call in order
fi = 0
for _, mi in mat_index:
    for _ in range(6):
        bm.faces[fi].material_index = mi
        fi += 1
egg_mesh = bpy.data.meshes.new("EggMesh")
bm.to_mesh(egg_mesh)
bm.free()
egg = bpy.data.objects.new("Egg", egg_mesh)
scene.collection.objects.link(egg)
for k in ORDER:
    egg.data.materials.append(M[k])
bev = egg.modifiers.new("Bevel", "BEVEL")
bev.width = 0.018
bev.segments = 2
bev.limit_method = "NONE"


def add(obj_name, mesh_op, material, **kw):
    mesh_op(**kw)
    o = bpy.context.active_object
    o.name = obj_name
    o.data.materials.append(material)
    return o


# diamond gems on the band, lying flat on the shell
for k in range(4):
    a = k * math.pi / 2 + math.pi / 4
    r = radius(BAND_Y) + 0.14
    outward = Vector((math.cos(a), 0, math.sin(a)))
    rot = outward.to_track_quat("Z", "Y").to_euler()
    for name, size, depth, m, push in (("GemFrame", 0.62, 0.14, M["band"], 0.0), ("Gem", 0.44, 0.2, M["gem"], 0.05)):
        o = add(name, bpy.ops.mesh.primitive_cube_add, m, size=1, location=outward * (r + push) + Vector((0, BAND_Y, 0)))
        o.scale = (size, size, depth)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = rot.to_quaternion() @ Quaternion((0, 0, 1), math.pi / 4)
# drips under the band
for k in range(18):
    a = k * math.tau / 18 + 0.15
    ln = 0.12 + 0.22 * random.random()
    r = radius(BAND_Y - 0.25) + 0.04
    d = add("Drip", bpy.ops.mesh.primitive_cube_add, M["band"], size=1, location=(math.cos(a) * r, BAND_Y - 0.2 - ln / 2, math.sin(a) * r))
    d.scale = (0.12, ln, 0.12)
# crystal crown on top
for k, (dx, dz, h, tilt) in enumerate(((0, 0, 1.15, 0), (-0.3, 0.05, 0.8, -14), (0.3, 0.05, 0.8, 14), (0.0, -0.28, 0.7, 10), (0.05, 0.3, 0.65, -10))):
    c = add("Crystal", bpy.ops.mesh.primitive_cone_add, M["gem"], vertices=4, radius1=0.24, radius2=0.0, depth=h,
            location=(dx, H / 2 + h / 2 - 0.12, dz))
    c.rotation_euler = (math.radians(-90 + (tilt if k > 2 else 0)), math.radians(tilt if k in (1, 2) else 0), math.radians(45))

egg_parts = [o for o in scene.objects]
# egg is built Y-up; Blender is Z-up: rotate everything so +Y becomes +Z
for o in egg_parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = egg
pivot = bpy.data.objects.new("EggPivot", None)
scene.collection.objects.link(pivot)
for o in egg_parts:
    o.parent = pivot
pivot.rotation_euler = (math.radians(90), 0, math.radians(-75))
pivot.location = (0, 0, 0.35 if STAND else 0)

# ---------------------------------------------------------------- the stand
if STAND:
    base_z = -H / 2 - 0.45
    bowl = add("Bowl", bpy.ops.mesh.primitive_cylinder_add, mat("Bowl", lerp(THEME["dark"], THEME["a"], 0.5)), vertices=64, radius=2.25, depth=0.55, location=(0, 0, base_z))
    bowl.modifiers.new("b", "BEVEL").width = 0.08
    pool = add("Pool", bpy.ops.mesh.primitive_cylinder_add, mat("Pool", THEME["glow"], emit=0.7, rough=0.1), vertices=64, radius=1.85, depth=0.58, location=(0, 0, base_z + 0.02))
    rim = add("Rim", bpy.ops.mesh.primitive_torus_add, M["cap"], major_radius=2.1, minor_radius=0.26, location=(0, 0, base_z + 0.3))
    for k in range(22):
        a = k * math.tau / 22
        s = 0.2 + 0.12 * random.random()
        add("Blob", bpy.ops.mesh.primitive_uv_sphere_add, M["cap"], radius=s, location=(math.cos(a) * 2.15, math.sin(a) * 2.15, base_z + 0.42 + random.random() * 0.06))
    # a glowing swirl that rises around the egg
    curve = bpy.data.curves.new("Swirl", "CURVE")
    curve.dimensions = "3D"
    sp = curve.splines.new("BEZIER")
    pts = 9
    sp.bezier_points.add(pts - 1)
    for i, p in enumerate(sp.bezier_points):
        t = i / (pts - 1)
        a = math.radians(-70) + t * math.radians(230)
        r = 2.35 - 0.45 * t
        p.co = (math.cos(a) * r, math.sin(a) * r, base_z + 0.45 + t * 2.6)
        p.handle_left_type = p.handle_right_type = "AUTO"
    curve.bevel_depth = 0.16
    curve.bevel_resolution = 4
    taper = bpy.data.curves.new("Taper", "CURVE")
    tsp = taper.splines.new("POLY")
    tsp.points.add(1)
    tsp.points[0].co = (0, 1, 0, 1)
    tsp.points[1].co = (1, 0.15, 0, 1)
    taper_obj = bpy.data.objects.new("TaperObj", taper)
    scene.collection.objects.link(taper_obj)
    taper_obj.hide_render = True
    curve.taper_object = taper_obj
    swirl = bpy.data.objects.new("SwirlObj", curve)
    scene.collection.objects.link(swirl)
    swirl.data.materials.append(mat("SwirlMat", lerp(THEME["glow"], (1, 1, 1), 0.2), emit=0.6))

# ---------------------------------------------------------------- lights, camera, render
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.9, 0.88, 1.0, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3


def light(name, kind, loc, energy, size=3, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new(name, d)
    o.location = loc
    scene.collection.objects.link(o)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


light("Key", "AREA", (-5, -6, 6), 380, 4)
light("Fill", "AREA", (6, -4, 1), 110, 5, (0.85, 0.85, 1.0))
light("Rim", "AREA", (2, 6, 4), 300, 3)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 70
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (-4.2, -15.5, 4.6) if STAND else (-3.5, -15.5, 3.2)
target = Vector((0, 0, -0.55 if STAND else 0.1))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
cam_data.lens = 62 if STAND else 72

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x = SIZE
scene.render.resolution_y = int(SIZE * (1.18 if STAND else 1.1))
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
# cartoon outline
scene.render.use_freestyle = True
scene.render.line_thickness_mode = "ABSOLUTE"
scene.render.line_thickness = 2.4 * SIZE / 768
ls = scene.view_layers[0].freestyle_settings.linesets[0]
ls.select_by_visibility = True
ls.select_silhouette = False
ls.select_border = False
ls.select_external_contour = True
ls.select_crease = False
ls.visibility = "VISIBLE"
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new("Outline")
ls.linestyle.color = THEME["line"]
ls.linestyle.thickness = 2.4 * SIZE / 768
scene.render.filepath = OUT
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
bpy.ops.render.render(write_still=True)
print("wrote", OUT)
