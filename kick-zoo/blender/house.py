"""
Kick Zoo - the cute house next to the zoo pen.

Run inside Blender (made with the Blender MCP on the user's PC). Builds the house
in its own scene "KickZoo_House" from boxes, then prints it as JSON in Roblox
studs/axes. That JSON becomes roblox/src/shared/HouseData.lua.

Blender (x, y, z) -> Roblox (-x, z, y), 1 m = 2.5 studs. The door faces Blender -Y
(Roblox -Z).
"""
import json
import math

import bpy
from mathutils import Matrix

sc = bpy.data.scenes.get("KickZoo_House") or bpy.data.scenes.new("KickZoo_House")
bpy.context.window.scene = sc
for o in list(sc.collection.objects):
    bpy.data.objects.remove(o, do_unlink=True)
mats = {}


def mat(hexs):
    if hexs in mats:
        return mats[hexs]
    h = hexs.lstrip('#')
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)
    m = bpy.data.materials.new("KZ_" + h)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    mats[hexs] = m
    return m


def box(name, c, s, col, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=[math.radians(r) for r in rot])
    o = bpy.context.active_object
    o.name = name
    o.scale = s
    o.data.materials.append(mat(col))
    o["kz_hex"] = col
    return o


W, D, H = 6.0, 5.0, 3.0
CREAM = '#FFF1D6'; WOOD = '#A0663A'; ROOF = '#FF6B4A'; ROOF2 = '#E0503A'
GLASS = '#9FE3FF'; WHITE = '#FFFFFF'; STONE = '#B8BCC8'
box("Foundation", (0, 0, 0.15), (W + 0.5, D + 0.5, 0.3), STONE)
box("WallFront", (0, -D / 2 + 0.1, 0.3 + H / 2), (W, 0.2, H), CREAM)
box("WallBack", (0, D / 2 - 0.1, 0.3 + H / 2), (W, 0.2, H), CREAM)
box("WallL", (-W / 2 + 0.1, 0, 0.3 + H / 2), (0.2, D - 0.4, H), CREAM)
box("WallR", (W / 2 - 0.1, 0, 0.3 + H / 2), (0.2, D - 0.4, H), CREAM)
for sx in (-1, 1):
    for sy in (-1, 1):
        box("Beam", (sx * (W / 2 - 0.05), sy * (D / 2 - 0.05), 0.3 + H / 2), (0.3, 0.3, H), WOOD)
box("TopBeamF", (0, -D / 2, 0.3 + H), (W + 0.2, 0.3, 0.25), WOOD)
box("TopBeamB", (0, D / 2, 0.3 + H), (W + 0.2, 0.3, 0.25), WOOD)
for i, (w, h) in enumerate([(5.2, 0.45), (3.8, 0.45), (2.4, 0.45), (1.0, 0.4)]):
    z = 0.3 + H + 0.12 + h / 2 + i * 0.45
    box("GableF", (0, -D / 2 + 0.1, z), (w, 0.2, h), CREAM)
    box("GableB", (0, D / 2 - 0.1, z), (w, 0.2, h), CREAM)
ang = 35
rl = (W / 2 + 0.6) / math.cos(math.radians(ang))
rz = 0.3 + H + (W / 2) * math.tan(math.radians(ang)) / 2 + 0.15
for sx, col in ((-1, ROOF), (1, ROOF2)):
    box("Roof", (sx * (W / 4 + 0.15), 0, rz), (rl, D + 0.9, 0.3), col, rot=(0, sx * ang, 0))
box("Ridge", (0, 0, 0.3 + H + (W / 2) * math.tan(math.radians(ang)) + 0.12), (0.45, D + 1.0, 0.35), WOOD)
box("Chimney", (1.6, 1.2, 0.3 + H + 1.6), (0.6, 0.6, 1.6), '#C25B4A')
box("ChimneyTop", (1.6, 1.2, 0.3 + H + 2.45), (0.8, 0.8, 0.15), '#8E3F35')
box("Door", (0, -D / 2 - 0.02, 0.3 + 1.1), (1.2, 0.12, 2.2), WOOD)
box("DoorTop", (0, -D / 2 - 0.04, 0.3 + 2.3), (1.5, 0.14, 0.2), WHITE)
box("Knob", (0.4, -D / 2 - 0.1, 0.3 + 1.1), (0.14, 0.1, 0.14), '#FFD23F')
box("Step", (0, -D / 2 - 0.5, 0.12), (1.8, 0.8, 0.24), STONE)
for sx in (-1, 1):
    x = sx * 1.9
    box("WinFrame", (x, -D / 2 - 0.03, 0.3 + 1.7), (1.2, 0.1, 1.1), WHITE)
    box("Window", (x, -D / 2 - 0.07, 0.3 + 1.7), (0.95, 0.06, 0.85), GLASS)
    box("WinBar", (x, -D / 2 - 0.1, 0.3 + 1.7), (0.08, 0.05, 0.85), WHITE)
    box("FlowerBox", (x, -D / 2 - 0.2, 0.3 + 1.05), (1.2, 0.35, 0.25), WOOD)
    for k in (-0.4, 0, 0.4):
        box("Flower", (x + k, -D / 2 - 0.2, 0.3 + 1.27), (0.22, 0.22, 0.22), '#FF5FA2' if k != 0 else '#FFD23F')
    box("SideWin", (sx * (W / 2 + 0.03), 0, 0.3 + 1.7), (0.1, 1.1, 1.0), WHITE)
    box("SideGlass", (sx * (W / 2 + 0.07), 0, 0.3 + 1.7), (0.06, 0.85, 0.8), GLASS)
for i in range(3):
    box("Path", (0, -D / 2 - 1.3 - i * 0.9, 0.04), (1.0, 0.6, 0.08), STONE)
for sx in (-1, 1):
    box("Bush", (sx * 2.4, -D / 2 - 0.7, 0.45), (1.0, 0.8, 0.9), '#4CB84A')

# export: [x, y, z, qx, qy, qz, qw, sx, sy, sz, [r, g, b]] in Roblox studs/axes
M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
S = 2.5
out = []
for o in sc.collection.objects:
    loc = o.matrix_world.to_translation()
    q = (M3 @ o.matrix_world.to_3x3().normalized() @ M3.transposed()).to_quaternion()
    sx, sy, sz = o.scale
    h = o["kz_hex"].lstrip('#')
    out.append([round(-loc.x * S, 3), round(loc.z * S, 3), round(loc.y * S, 3),
                round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4),
                round(sx * S, 3), round(sz * S, 3), round(sy * S, 3),
                [int(h[i:i + 2], 16) for i in (0, 2, 4)]])
print(json.dumps(out))
