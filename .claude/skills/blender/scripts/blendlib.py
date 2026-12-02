"""Helpers for building Blender scenes headlessly with bpy.

Import from a build script:
    import sys; sys.path.insert(0, "/home/user/docs-examples/.claude/skills/blender/scripts")
    from blendlib import *

Everything here works without a GUI. Units are meters. Angles are radians
unless a function says otherwise.
"""
import math

import bpy
import bmesh
from mathutils import Vector


# ---------------------------------------------------------------- scene setup

def new_scene(unit_scale=1.0):
    """Empty scene in meters, Cycles on CPU, AgX view transform."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = unit_scale
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    return scene


def set_render(width=1280, height=720, samples=64, out=None, preview=False):
    s = bpy.context.scene
    s.render.resolution_x = width
    s.render.resolution_y = height
    s.render.resolution_percentage = 100
    s.cycles.samples = 16 if preview else samples
    if out:
        s.render.filepath = out
    return s


# --------------------------------------------------------------- primitives

def clear_selection():
    bpy.ops.object.select_all(action='DESELECT')


def active(obj):
    clear_selection()
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    return obj


def box(name, size, location=(0, 0, 0)):
    """Cuboid with given (x, y, z) size in meters."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = Vector(size)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def apply_transforms(obj, location=False, rotation=True, scale=True):
    """Bake rotation and scale into the mesh. Do this after placing a primitive."""
    active(obj)
    bpy.ops.object.transform_apply(location=location, rotation=rotation, scale=scale)
    return obj


def cylinder(name, radius, depth, location=(0, 0, 0), rotation=(0, 0, 0), vertices=32):
    """Cylinder with its rotation baked in (so QA stays clean)."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth,
        location=location, rotation=rotation)
    obj = bpy.context.object
    obj.name = name
    if any(abs(r) > 1e-6 for r in rotation):
        apply_transforms(obj)
    return obj


def from_bmesh(name, build_fn):
    """Build a mesh with bmesh. build_fn(bm) fills the BMesh."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    build_fn(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def loft_sections(name, sections):
    """Smooth surface through cross-sections.

    sections: list of (x, [(y, z), ...]) closed loops in the YZ plane,
    each loop with the same number of points. Good for car bodies and
    fuselages: model the profiles, then loft them.
    """
    def build(bm):
        rings = []
        for x, pts in sections:
            rings.append([bm.verts.new((x, y, z)) for y, z in pts])
        n = len(sections[0][1])
        for a, b in zip(rings[:-1], rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return from_bmesh(name, build)


# ---------------------------------------------------------------- modifiers

def add_mod(obj, mod_type, name=None, **props):
    """Add a modifier and set its properties. Returns the modifier."""
    mod = obj.modifiers.new(name or mod_type.title(), mod_type)
    for key, value in props.items():
        setattr(mod, key, value)
    return mod


def bevel(obj, width=0.004, segments=3, limit_angle=math.radians(30), harden=True):
    """Hard-surface bevel. Limit by angle; harden normals for clean shading."""
    mod = add_mod(obj, 'BEVEL', 'Bevel', width=width, segments=segments,
                  limit_method='ANGLE', angle_limit=limit_angle,
                  harden_normals=harden)
    return mod


def mirror(obj, axis='X', clip=True, merge=0.0005):
    mod = add_mod(obj, 'MIRROR', 'Mirror', use_clip=clip, merge_threshold=merge)
    mod.use_axis[0] = axis == 'X'
    mod.use_axis[1] = axis == 'Y'
    mod.use_axis[2] = axis == 'Z'
    return mod


def subsurf(obj, levels=1, render_levels=2):
    return add_mod(obj, 'SUBSURF', 'Subdivision', levels=levels,
                   render_levels=render_levels)


def boolean(obj, other, op='DIFFERENCE', solver='EXACT', transfer_material=False):
    """Boolean modifier. With transfer_material=True the faces created by the cut
    take the cutter's material (material_mode TRANSFER), e.g. a dark cockpit
    interior cut into painted bodywork. Give the cutter that material first."""
    mod = add_mod(obj, 'BOOLEAN', 'Boolean', operation=op, solver=solver,
                  object=other)
    if transfer_material:
        mod.material_mode = 'TRANSFER'
    return mod


def hide_helper(obj):
    """Hide a cutter, guide or offset empty everywhere. hide_render alone still
    shows it in the viewport and in GLB exports."""
    obj.hide_render = True
    obj.hide_viewport = True
    return obj


def radial_array(obj, center, count, axis='Z'):
    """Repeat obj count times around center, about a world axis (spokes, bolts,
    blades). The object's origin must sit on the rotation centre. Uses an Array
    modifier with an object offset (a rotated empty), applies it, removes the
    empty."""
    step = bpy.data.objects.new(obj.name + "_Step", None)
    bpy.context.collection.objects.link(step)
    step.location = center
    rot = [0.0, 0.0, 0.0]
    rot["XYZ".index(axis)] = 2 * math.pi / count
    step.rotation_euler = rot
    add_mod(obj, 'ARRAY', 'Radial', count=count, use_relative_offset=False,
            use_object_offset=True, offset_object=step)
    apply_all_modifiers(obj)
    bpy.data.objects.remove(step, do_unlink=True)
    return obj


def apply_all_modifiers(obj):
    """Apply modifiers in stack order. Use only when the stack is final."""
    active(obj)
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def smooth(obj, auto_angle=math.radians(30)):
    """Shade smooth with auto-smooth by angle (Blender 4.1+ API)."""
    active(obj)
    bpy.ops.object.shade_smooth(keep_sharp_edges=True)
    try:
        bpy.ops.object.shade_auto_smooth(angle=auto_angle)
    except (AttributeError, RuntimeError):
        pass


# ----------------------------------------------------------------- materials

def material(name, color=(0.8, 0.8, 0.8, 1), metallic=0.0, roughness=0.5,
             coat=0.0, coat_roughness=0.03, emission=None, emission_strength=0.0,
             transmission=0.0, ior=1.45):
    """Principled BSDF material. Values are linear RGB (0..1)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "Coat Weight", coat)
    _set_input(bsdf, "Coat Roughness", coat_roughness)
    _set_input(bsdf, "Transmission Weight", transmission)
    _set_input(bsdf, "IOR", ior)
    if emission is not None:
        _set_input(bsdf, "Emission Color", emission)
        _set_input(bsdf, "Emission Strength", emission_strength)
    return mat


def _set_input(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value
    else:
        print(f"[blendlib] input '{name}' not found on {node.name}; skipped")


def assign(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


# ------------------------------------------------------------ lights & camera

def three_point(key=800, fill=200, rim=600, target=(0, 0, 0), size=3.0):
    """Area-light three-point rig. Strengths in watts."""
    def area(name, loc, power):
        bpy.ops.object.light_add(type='AREA', location=loc)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.size = size
        aim(light, target)
        return light
    area("Key", (4, -4, 4), key)
    area("Fill", (-4, -3, 2), fill).data.size = size * 2
    area("Rim", (0, 5, 3), rim)


def world_color(color=(0.05, 0.05, 0.06), strength=1.0):
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return world


def camera(location, target=(0, 0, 0), focal_mm=50, sensor_mm=36, dof_distance=None, fstop=None):
    bpy.ops.object.camera_add(location=location)
    cam = bpy.context.object
    cam.name = "Camera"
    cam.data.lens = focal_mm
    cam.data.sensor_width = sensor_mm
    aim(cam, target)
    bpy.context.scene.camera = cam
    if dof_distance is not None:
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = dof_distance
        cam.data.dof.aperture_fstop = fstop or 4.0
    return cam


def aim(obj, target):
    """Point -Z (lights/cameras) or the best axis of obj at target."""
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()


# -------------------------------------------------------------------- output

def render(path, out_dir=None):
    scene = bpy.context.scene
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER_OK", path)
    return path


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("SAVED", path)
    return path


# ------------------------------------------------------------ guide mesh

def shrinkwrap_to(obj, guide, offset=0.0, wrap='NEAREST_SURFACEPOINT'):
    """Non-destructively constrain obj onto guide (guide-mesh workflow).

    Build a coarse guide (the outer silhouette and panel layout), then model
    the real surface on a copy that sits on it. offset pushes the surface out
    along the normals (e.g. the sheet thickness). Add it after Subdivision in the
    stack (evaluated later), so the wrap uses the smoothed cage.
    """
    mod = add_mod(obj, 'SHRINKWRAP', 'Shrinkwrap', target=guide,
                  wrap_method=wrap, offset=offset)
    return mod


def crease_edges(obj, edges_fn, value=1.0):
    """Mark edges with a sharpness crease (Subdivision keeps them sharp).

    edges_fn(edge) -> bool selects which edges to crease. Works on the mesh
    data, so it survives re-running a build script.
    """
    import bmesh as _bm
    mesh = obj.data
    bm = _bm.new()
    bm.from_mesh(mesh)
    layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    for e in bm.edges:
        if edges_fn(e):
            e[layer] = value
    bm.to_mesh(mesh)
    bm.free()
    return obj


# ------------------------------------------------------------- profile curves

def smooth_curve(t, pts):
    """Monotone cubic (PCHIP) interpolation through (t, value) control points.

    Use this for body profiles (width, height along the car). Per-segment
    smoothstep forces a zero slope at EVERY control point, which makes small
    plateaus that glossy paint shows as waves. PCHIP keeps the slope continuous
    and only flattens at real peaks and valleys, with no overshoot.
    """
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    n = len(pts)
    if t <= xs[0]:
        return ys[0]
    if t >= xs[-1]:
        return ys[-1]
    h = [xs[k + 1] - xs[k] for k in range(n - 1)]
    d = [(ys[k + 1] - ys[k]) / h[k] for k in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = d[0], d[-1]
    for k in range(1, n - 1):
        if d[k - 1] * d[k] <= 0:
            m[k] = 0.0
        else:
            w1 = 2 * h[k] + h[k - 1]
            w2 = h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    for k in range(n - 1):
        if xs[k] <= t <= xs[k + 1]:
            s = (t - xs[k]) / h[k]
            h00 = 2 * s**3 - 3 * s**2 + 1
            h10 = s**3 - 2 * s**2 + s
            h01 = -2 * s**3 + 3 * s**2
            h11 = s**3 - s**2
            return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]
    return ys[-1]


# ------------------------------------------------------------- studio reflections

def reflection_card(name, size, location, target=(0, 0, 0), strength=6.0, color=(1, 1, 1)):
    """A large emissive panel that shows in reflections but not to the camera.

    Glossy paint and glass only look glossy when there is something bright to
    reflect. Against a black world a windscreen reads as a dark plank. Cards
    are the studio-photography fix: big softboxes, invisible to the camera.
    """
    bpy.ops.mesh.primitive_plane_add(size=1, location=location)
    card = bpy.context.object
    card.name = name
    card.scale = (size[0], size[1], 1)
    apply_transforms(card)
    aim(card, target)              # plane normal (+Z) faces away; -Z faces the target
    mat = material(name + "_Emit", (0, 0, 0, 1), roughness=1.0,
                   emission=(*color, 1), emission_strength=strength)
    assign(card, mat)
    card.visible_camera = False
    card.visible_shadow = False
    return card


def densify(obj, levels=4):
    """Add evenly spaced geometry without rounding the shape (Subdivision,
    type SIMPLE, applied). Simple Deform BEND/TWIST/TAPER moves vertices only,
    so an 8-vertex box does not bend: it only skews. Densify first."""
    mod = add_mod(obj, 'SUBSURF', 'Densify', levels=levels, render_levels=levels,
                  subdivision_type='SIMPLE')
    active(obj)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


# --------------------------------------------------------------- detail tools

def strut(name, p1, p2, radius=0.012, vertices=12):
    """A round bar from p1 to p2 (suspension arms, stalks, pillars, braces)."""
    a, b = Vector(p1), Vector(p2)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=d.length,
                                        location=(a + b) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    apply_transforms(obj)
    return obj


def surface_detail(obj, target, offset=0.002, thickness=0.006, wrap='NEAREST_SURFACEPOINT'):
    """Stick flat detail (ribs, louvres, badges, trim strips) onto a curved body.

    Model the detail flat and roughly in place (thin planes or boxes near the
    surface), then: densify so it can bend, Shrinkwrap every vertex onto the
    target (+offset), and Solidify outward for thickness. All applied.
    Shrinkwrap alone would flatten a box onto the surface; the Solidify after it
    gives the thickness back, now following the body's curvature.
    """
    densify(obj, levels=3)
    add_mod(obj, 'SHRINKWRAP', 'Stick', target=target, wrap_method=wrap, offset=offset)
    add_mod(obj, 'SOLIDIFY', 'Thick', thickness=thickness, offset=1.0)
    apply_all_modifiers(obj)
    return obj


def tube_along(name, points, radius=0.01, resolution=12, closed=False):
    """A round tube through 3D points (pipes, panel-line grooves, wiring, trim).

    Builds a poly curve with a bevel depth, then converts it to a mesh so it can
    take modifiers and materials like any other part.
    """
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = max(2, resolution // 4)
    curve.use_fill_caps = True
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for p, co in zip(spline.points, points):
        p.co = (*co, 1.0)
    spline.use_cyclic_u = closed
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    active(obj)
    bpy.ops.object.convert(target='MESH')
    return bpy.context.object


def surface_points(target, points, offset=0.0, mode='NEAREST', on_miss='raise'):
    """Move points onto the evaluated surface of target (with its modifiers).

    mode 'NEAREST': closest surface point, pushed out along the normal by offset
    (negative sinks it in: a tube placed this way reads as a panel-line groove).
    mode 'DOWN': drop each point straight down onto the surface (for edges and
    trim that must sit on top of the body, e.g. a cockpit roll).
    Returns a list of (x, y, z) tuples, so it feeds tube_along directly.
    on_miss (mode 'DOWN' only, when a ray misses the body): 'raise' (default)
    stops with the indices that missed; 'skip' drops those points. It never
    silently returns the input point: that once built a 3 m post into the sky.
    """
    from mathutils.bvhtree import BVHTree
    deps = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(target, deps)
    mw = target.matrix_world
    inv = mw.inverted()
    out, missed = [], []
    for i, p in enumerate(points):
        local = inv @ Vector(p)
        if mode == 'DOWN':
            hit, normal, _, _ = tree.ray_cast(local + Vector((0, 0, 5)), Vector((0, 0, -1)))
            if hit is None:
                missed.append(i)
                continue
        else:
            hit, normal, _, _ = tree.find_nearest(local)
        world = mw @ (hit + normal.normalized() * offset)
        out.append((world.x, world.y, world.z))
    if missed and on_miss == 'raise':
        raise ValueError(f"surface_points: {len(missed)} point(s) missed {target.name} "
                         f"(indices {missed[:10]}...). Move them over the body or use on_miss='skip'.")
    return out


def detail_strips(name, size, location, count=1, step=(0, 0, 0), facing='Z'):
    """A row of flat strips (planes, ONE face each) for surface_detail.

    Start flat details from planes, not boxes: Shrinkwrap pushes both faces of a
    box onto the same surface and its side faces collapse to zero area (QA
    showed hundreds). size = (u, v): the strip's two dimensions in its own plane.
    facing: the axis the strip's face points along ('Z' lies on a top surface,
    'Y' stands on a side surface, 'X' faces forward). step: offset between strips.
    """
    bpy.ops.mesh.primitive_plane_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    if facing == 'Z':
        obj.scale = (size[0], size[1], 1)
    elif facing == 'Y':
        obj.rotation_euler = (math.radians(90), 0, 0)
        obj.scale = (size[0], size[1], 1)
    else:  # 'X'
        obj.rotation_euler = (0, math.radians(90), 0)
        obj.scale = (size[1], size[0], 1)
    apply_transforms(obj)
    if count > 1:
        add_mod(obj, 'ARRAY', 'Row', count=count, use_relative_offset=False,
                use_constant_offset=True, constant_offset_displace=step)
        apply_all_modifiers(obj)
    return obj


def place_on_surface(obj, ground, feet=None, policy='mean'):
    """Drop obj onto the ground surface under its feet. Returns (gap_closed, spread).

    feet: world (x, y) points that must touch (paws, wheels, legs); default: the object's
    lowest vertices. The ground height is read under every foot (surface_points DOWN).
    policy: 'max' = no foot sinks (others may hover), 'min' = no foot hovers (others
    sink), 'mean' = in between. spread = highest minus lowest ground under the feet: a
    rigid object cannot touch everywhere when it is large, so it prints a warning above
    5 cm (flatten the ground under the subject or pose the legs).
    Measuring "lowest z = 0" is not enough on terrain: a creature measured at z 0.03
    floated 0.78 m over hills that sat lower.
    """
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps).to_mesh()
    verts = [obj.matrix_world @ v.co for v in ev.vertices]
    low = min(v.z for v in verts)
    if feet is None:
        feet = [(v.x, v.y) for v in verts if v.z < low + 0.02]
    hits = [h[2] for h in surface_points(ground, [(x, y, low + 10) for x, y in feet], mode='DOWN')]
    spread = max(hits) - min(hits)
    ground_z = {'max': max(hits), 'min': min(hits), 'mean': sum(hits) / len(hits)}[policy]
    gap = low - ground_z
    obj.location.z -= gap
    obj.evaluated_get(deps).to_mesh_clear()
    if spread > 0.05:
        print(f"[place] WARN {obj.name}: ground under the feet varies by {spread:.3f} m; "
              "flatten the ground there or pose the legs")
    return gap, spread


# ------------------------------------------------------------- general lofts

def loft_rings(name, rings, closed_rings=True, cap=True):
    """Loft through rings of 3D points, any orientation (wings, blades, handles, pipes).

    rings: list of point lists, all the same length. closed_rings=False builds an open
    strip (a sheet). loft_sections is the special case of loops in YZ along X; this one
    takes any 3D points, e.g. airfoil sections in XZ stacked along Y for a wing.
    """
    def build(bm):
        vs = [[bm.verts.new(p) for p in r] for r in rings]
        n = len(rings[0])
        for a, b in zip(vs[:-1], vs[1:]):
            for i in range(n if closed_rings else n - 1):
                j = (i + 1) % n
                bm.faces.new((a[i], a[j], b[j], b[i]))
        if cap and closed_rings:
            bm.faces.new(vs[0][::-1])
            bm.faces.new(vs[-1])
    return from_bmesh(name, build)


def revolve(name, profile, segments=64, axis='Y', location=(0, 0, 0)):
    """Lathe: spin a profile of (radius, height) points around an axis (tyres, rims,
    bottles, lamps, knobs). The profile is open; the first and last points close the
    shape through the axis only if their radius is 0. Origin on the axis at location."""
    def build(bm):
        a = {'X': 0, 'Y': 1, 'Z': 2}[axis]
        def pt(r, h, ang):
            c, s = math.cos(ang), math.sin(ang)
            if a == 1:
                return (r * c, h, r * s)
            if a == 0:
                return (h, r * c, r * s)
            return (r * c, r * s, h)
        rings = [[bm.verts.new(pt(r, h, 2 * math.pi * k / segments)) for (r, h) in profile]
                 for k in range(segments)]
        m = len(profile)
        for k in range(segments):
            A, B = rings[k], rings[(k + 1) % segments]
            for i in range(m - 1):
                bm.faces.new((A[i], A[i + 1], B[i + 1], B[i]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    obj = from_bmesh(name, build)
    obj.location = location
    return obj


def sweep_profile(name, path, profile, up=(0, 0, 1), closed=False, cap=True):
    """Sweep a 2D cross-section along a 3D path (halos, rails, handles, frames, pipes with
    a flat or wing-shaped section). profile: closed list of (u, v): u across the path
    (horizontal, along cross(up, tangent)), v along the local up. Keeps the section level
    with `up`, so a flat band stays flat on top (a tube_along cannot)."""
    P = [Vector(p) for p in path]
    U = Vector(up)
    rings = []
    n = len(P)
    for i, p in enumerate(P):
        a = P[(i - 1) % n] if (closed or i > 0) else p
        b = P[(i + 1) % n] if (closed or i < n - 1) else p
        t = (b - a).normalized()
        side = U.cross(t)
        if side.length < 1e-6:
            side = Vector((0, 1, 0)).cross(t)
        side.normalize()
        lup = t.cross(side).normalized()
        rings.append([tuple(p + side * u + lup * v) for (u, v) in profile])
    if closed:
        rings.append(rings[0])
    return loft_rings(name, rings, cap=cap and not closed)


def rounded_rect(w, h, r=None, seg=4):
    """Closed (u, v) profile of a w x h rectangle with rounded corners (for sweep_profile)."""
    r = min(w, h) / 2 * 0.9 if r is None else r
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
