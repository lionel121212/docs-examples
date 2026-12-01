"""Materials and lighting that make a model look real (the third detail layer).

    from looks import roughness_variation, edge_wear, carbon_weave, text_decal, sky_world, motion_blur

All work on materials made by blendlib.material() (a Principled BSDF called "Principled BSDF").
Socket names verified in bpy 5.3: Noise/Wave/Checker texture outputs are "Factor" and "Color"
(older Blender used "Fac"); the sky types are SINGLE_SCATTERING, MULTIPLE_SCATTERING,
PREETHAM, HOSEK_WILKIE (the old "NISHITA" name is gone).
"""
import math

import bpy

from blendlib import box, apply_transforms, surface_detail, material, assign, active


def _bsdf(mat):
    return mat.node_tree.nodes["Principled BSDF"]


def _out(node, *names):
    for n in names:
        if n in node.outputs:
            return node.outputs[n]
    return node.outputs[0]


def roughness_variation(mat, scale=12.0, amount=0.08):
    """Uneven gloss: noise around the material's roughness (+-amount). Perfectly even
    roughness is one of the clearest 'CG' tells."""
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    base = bsdf.inputs["Roughness"].default_value
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["To Min"].default_value = max(0.0, base - amount)
    rng.inputs["To Max"].default_value = min(1.0, base + amount)
    nt.links.new(_out(noise, "Factor", "Fac"), rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    return mat


def edge_wear(mat, wear_color=(0.6, 0.6, 0.62, 1), radius=0.02, gain=6.0, amount=0.8):
    """Lighter colour on edges, like worn paint, at render time.

    Edge mask = 1 - dot(Bevel-node normal, true normal): the Bevel shader node rounds
    the normal within `radius` of an edge, so the two normals differ only near edges.
    This does not depend on mesh density. (Pointiness did: on a box with large faces it
    is interpolated across each face and lightened the whole face, measured centre and
    edge pixels within 1 level of each other.)
    """
    nt = mat.node_tree
    bsdf = _bsdf(mat)
    base_col = tuple(bsdf.inputs["Base Color"].default_value)
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.inputs["Radius"].default_value = radius
    bev.samples = 8
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = 'DOT_PRODUCT'
    nt.links.new(bev.outputs["Normal"], dot.inputs[0])
    nt.links.new(geo.outputs["True Normal"], dot.inputs[1])
    rng = nt.nodes.new("ShaderNodeMapRange")           # dot 1 (flat) -> 0, lower -> amount
    rng.inputs["From Min"].default_value = 1.0
    rng.inputs["From Max"].default_value = 1.0 - 1.0 / gain
    rng.inputs["To Max"].default_value = amount
    nt.links.new(dot.outputs["Value"], rng.inputs["Value"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    mix.inputs["A"].default_value = base_col
    mix.inputs["B"].default_value = wear_color
    nt.links.new(rng.outputs["Result"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def carbon_weave(name="Carbon", scale=120.0):
    """Dark carbon fibre: a fine checker of two near-blacks, clear coat on top."""
    mat = material(name, (0.02, 0.02, 0.022, 1), roughness=0.35, coat=1.0, coat_roughness=0.05)
    nt = mat.node_tree
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = scale
    chk.inputs["Color1"].default_value = (0.012, 0.012, 0.014, 1)
    chk.inputs["Color2"].default_value = (0.045, 0.045, 0.05, 1)
    nt.links.new(_out(chk, "Color"), _bsdf(mat).inputs["Base Color"])
    return mat


def text_decal(text, target, location, size=0.1, facing='-Y', depth=0.0015, name=None):
    """Raised lettering stuck onto a surface: a text object -> mesh -> surface_detail.

    facing: the direction the lettering's face looks ('-Y' = toward a camera in front of
    a side wall at -Y, '+Z' = up). Place `location` just off the surface. Returns the mesh.
    """
    bpy.ops.object.text_add(location=location)
    t = bpy.context.object
    t.name = name or f"Decal_{text[:12]}"
    t.data.body = text
    t.data.size = size
    t.data.align_x = 'CENTER'
    t.data.align_y = 'CENTER'
    rot = {'-Y': (math.radians(90), 0, 0), '+Y': (math.radians(90), 0, math.radians(180)),
           '+Z': (0, 0, 0), '+X': (math.radians(90), 0, math.radians(90)),
           '-X': (math.radians(90), 0, math.radians(-90))}[facing]
    t.rotation_euler = rot
    active(t)
    bpy.ops.object.convert(target='MESH')
    m = bpy.context.object
    apply_transforms(m)
    return surface_detail(m, target, offset=0.0005, thickness=depth)


def sky_world(sun_elevation_deg=35.0, sun_rotation_deg=40.0, sky_type="MULTIPLE_SCATTERING",
              strength=0.05):
    """Physical sky as the world (no HDRI files needed). Returns the world.

    The sky is in physical units: strength 1.0 washed a test scene out to white (mean
    brightness 0.72 even at 0.15). 0.05 gave a balanced image (mean 0.55) with no extra
    sun lamp; the sky has its own sun and casts shadows."""
    scene = bpy.context.scene
    w = scene.world or bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = sky_type
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elevation_deg)
        sky.sun_rotation = math.radians(sun_rotation_deg)
    bg = nt.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    return w


def motion_blur(on=True, shutter=0.5):
    """Cycles motion blur (needs animation: moving objects or camera)."""
    r = bpy.context.scene.render
    r.use_motion_blur = on
    r.motion_blur_shutter = shutter


def projected_livery(mat, side_image, top_image=None, x_range=(-3, 3), z_range=(0, 1),
                     y_range=(-1, 1), top_from=0.55, top_to=0.8):
    """Paint a livery (stripes, logos, numbers) onto a body without UVs.

    side_image is projected along Y (u = x, v = z in object space), top_image along Z
    (u = x, v = y); they are mixed by how much the surface faces up (|normal.z| from
    top_from to top_to). Draw the images in metres with PIL: u = (x - x0) / (x1 - x0).
    The object must not be rotated (object space = world axes). Both sides of the body
    get the same side image, so lettering reads mirrored on the +Y side.
    Returns the colour node (for further mixing).
    """
    nt = mat.node_tree
    n, L = nt.nodes, nt.links.new
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs["Vector"])

    def lin(src, lo, hi):
        m = n.new("ShaderNodeMath")
        m.operation = 'MULTIPLY_ADD'
        L(src, m.inputs[0])
        m.inputs[1].default_value = 1.0 / (hi - lo)
        m.inputs[2].default_value = -lo / (hi - lo)
        return m.outputs[0]

    def tex(path, u, v):
        c = n.new("ShaderNodeCombineXYZ")
        L(u, c.inputs["X"])
        L(v, c.inputs["Y"])
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path, check_existing=True)
        t.extension = 'EXTEND'
        t.interpolation = 'Cubic'
        L(c.outputs["Vector"], t.inputs["Vector"])
        return t.outputs["Color"]

    u = lin(sep.outputs["X"], *x_range)
    col = tex(side_image, u, lin(sep.outputs["Z"], *z_range))
    if top_image:
        top = tex(top_image, u, lin(sep.outputs["Y"], *y_range))
        geo = n.new("ShaderNodeNewGeometry")
        sn = n.new("ShaderNodeSeparateXYZ")
        L(geo.outputs["Normal"], sn.inputs["Vector"])
        ab = n.new("ShaderNodeMath")
        ab.operation = 'ABSOLUTE'
        L(sn.outputs["Z"], ab.inputs[0])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = top_from
        mr.inputs["From Max"].default_value = top_to
        L(ab.outputs[0], mr.inputs["Value"])
        mix = n.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        L(mr.outputs["Result"], mix.inputs["Factor"])
        L(col, mix.inputs[6])
        L(top, mix.inputs[7])
        col = mix.outputs[2]
    L(col, _bsdf(mat).inputs["Base Color"])
    return col
