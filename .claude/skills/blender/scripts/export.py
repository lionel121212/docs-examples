"""Export a model and prove it survived the trip.

    from export import export_model, verify_export
    export_model("out/car.fbx", objects, target="unity")
    verify_export("out/car.fbx", expected_count=len(objects), expected_dims=(4.2, 1.6, 1.15))

Formats by extension: .glb/.gltf, .fbx, .usd/.usda/.usdc, .obj (all verified to write in
bpy 5.3). Modifiers are applied in the exported mesh; the scene is not changed.

target sets the axes for game engines (Blender is Z-up, 1 unit = 1 m):
  generic - each format's own default (glTF is always Y-up by spec; the exporter converts)
  unity   - FBX: forward -Z, up Y, scale applied (FBX_SCALE_ALL)
  unreal  - FBX: forward X, up Z (Unreal is Z-up), scale applied
Round trip verified for all four formats (2 objects, size in meters) in bpy 5.3.
"""
import os

import bpy
from mathutils import Vector


def _select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    if objects:
        bpy.context.view_layer.objects.active = objects[0]


def export_model(path, objects=None, target="generic"):
    """Export objects (default: every visible mesh) to path. Returns the path."""
    objects = objects or [o for o in bpy.context.scene.objects
                          if o.type == 'MESH' and not o.hide_render and o.visible_get()]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    _select(objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True,
                                  export_format='GLB' if ext == ".glb" else 'GLTF_SEPARATE')
    elif ext == ".fbx":
        axes = {"generic": ("-Z", "Y"), "unity": ("-Z", "Y"), "unreal": ("X", "Z")}[target]
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, use_mesh_modifiers=True,
                                 apply_scale_options='FBX_SCALE_ALL',
                                 axis_forward=axes[0], axis_up=axes[1])
    elif ext in (".usd", ".usda", ".usdc"):
        bpy.ops.wm.usd_export(filepath=path, selected_objects_only=True,
                              export_materials=True, use_instancing=False)
    elif ext == ".obj":
        bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True,
                              apply_modifiers=True)
    else:
        raise ValueError(f"export_model: unknown format {ext}")
    print("EXPORTED", path)
    return path


def _import(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext in (".usd", ".usda", ".usdc"):
        bpy.ops.wm.usd_import(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)


def verify_export(path, expected_count=None, expected_dims=None, tol=0.01):
    """Re-import path into an empty scene and check object count and overall size.

    Sizes are compared sorted (largest first), so an axis swap between formats does not
    fail the check, but a wrong scale (cm vs m) or a missing part does. Returns a list
    of failure messages; it reloads an empty scene, so call it after saving your work.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _import(path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    fails = []
    if expected_count is not None and len(meshes) != expected_count:
        fails.append(f"{os.path.basename(path)}: {len(meshes)} meshes, expected {expected_count}")
    if expected_dims is not None and meshes:
        pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
        dims = sorted([max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)],
                      reverse=True)
        want = sorted(expected_dims, reverse=True)
        if any(abs(a - b) > tol * max(1.0, b) for a, b in zip(dims, want)):
            fails.append(f"{os.path.basename(path)}: size {tuple(round(d, 3) for d in dims)}, "
                         f"expected {tuple(round(d, 3) for d in want)}")
    print("VERIFY", os.path.basename(path), "PASS" if not fails else "FAIL: " + "; ".join(fails))
    return fails
