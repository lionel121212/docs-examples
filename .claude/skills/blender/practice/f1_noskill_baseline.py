# F1 car built WITHOUT the blender skill: plain bpy, primitives, eyeballed camera.
import bpy, math, sys
OUT = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 540, 1170

def mat(name, c, rough=0.4, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    return m

def cube(name, loc, scale, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale; o.data.materials.append(m); return o

def cyl(name, loc, r, d, m, rot=(math.pi / 2, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); return o

black = mat("Black", (0.02, 0.02, 0.025), 0.3)
teal = mat("Teal", (0.0, 0.5, 0.45), 0.3)
tyre = mat("Tyre", (0.02, 0.02, 0.02), 0.8)
red = mat("Red", (0.6, 0.02, 0.02), 0.5)
silver = mat("Silver", (0.6, 0.6, 0.62), 0.2, 1.0)
white = mat("White", (0.9, 0.9, 0.9), 0.4)

# body: nose, tub, sidepods, engine cover
cube("Nose", (-2.2, 0, 0.35), (0.9, 0.12, 0.1), black, rot=(0, math.radians(-6), 0))
cube("Tub", (-0.6, 0, 0.45), (0.8, 0.3, 0.2), black)
cube("Sidepods", (0.3, 0, 0.4), (0.8, 0.65, 0.18), black)
cube("PodStripe", (0.3, 0, 0.5), (0.7, 0.66, 0.05), teal)
cube("EngineCover", (0.6, 0, 0.7), (0.9, 0.15, 0.2), black)
cube("Airbox", (-0.05, 0, 0.9), (0.15, 0.1, 0.12), black)
cube("Floor", (0.2, 0, 0.08), (1.8, 0.75, 0.02), black)
# cockpit + driver
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(-0.4, 0, 0.75))
bpy.context.object.data.materials.append(white)
bpy.ops.mesh.primitive_torus_add(location=(-0.45, 0, 0.82), major_radius=0.3, minor_radius=0.025)
bpy.context.object.data.materials.append(black)
# wings
cube("FrontWing", (-2.9, 0, 0.1), (0.25, 0.95, 0.02), black)
for s in (-1, 1):
    cube("FWEnd", (-2.9, s * 0.95, 0.15), (0.25, 0.01, 0.08), black)
    cube("RWEnd", (2.3, s * 0.5, 0.75), (0.25, 0.01, 0.3), black)
cube("RearWing", (2.3, 0, 0.95), (0.22, 0.5, 0.03), black)
cube("RWFlap", (2.4, 0, 1.03), (0.12, 0.5, 0.02), black)
# wheels
for x, w in ((-1.8, 0.3), (1.8, 0.4)):
    for s in (-1, 1):
        cyl("Tyre", (x, s * 0.85, 0.36), 0.36, w, tyre)
        cyl("Band", (x, s * (0.85 + w / 2 + 0.001), 0.36), 0.32, 0.002, red)
        cyl("Rim", (x, s * (0.85 + w / 2 + 0.003), 0.36), 0.26, 0.002, silver)

# ground, wall, sky
bpy.ops.mesh.primitive_plane_add(size=200); bpy.context.object.data.materials.append(mat("Road", (0.08, 0.08, 0.09), 0.7))
cube("Wall", (0, 8, 0.6), (100, 0.2, 0.6), mat("Concrete", (0.6, 0.6, 0.6), 0.8))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.7, 0.75, 0.8, 1)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), 0, math.radians(30)))
bpy.context.object.data.energy = 3
# camera eyeballed to look like the reel: side 3/4, a little above
bpy.ops.object.camera_add(location=(0.2, -8.0, 1.8), rotation=(math.radians(80), 0, math.radians(2)))
sc.camera = bpy.context.object; sc.camera.data.lens = 45
sc.camera.data.sensor_fit = 'HORIZONTAL'
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("DONE", OUT)
