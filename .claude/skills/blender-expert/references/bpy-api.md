# bpy 5.x notes (verified in this environment)

## Environment
- Install: `pip install bpy-5.3.0-cp313-cp313-manylinux_2_28_x86_64.whl` into a venv. The wheel is tied to the Python version (cp313 means Python 3.13).
- Import works headless: `import bpy`. Print `bpy.app.version_string` to confirm.
- Cycles CPU render works. A test render of a sphere, plane, sun, and camera completed in about 3 seconds at 480x270, 32 samples.
- `bpy.ops.wm.read_factory_settings(use_empty=True)` gives a clean scene.

## Verified names
- Principled BSDF inputs: "Base Color", "Metallic", "Roughness", "Coat Weight", "Coat Roughness", "Transmission Weight", "IOR", "Emission Color", "Emission Strength". Setting a missing input prints a warning in blendlib instead of failing.
- Operators present: `object.shade_smooth`, `object.shade_auto_smooth`, `object.shade_smooth_by_angle`.
- View transform: "AgX" with look "AgX - Medium High Contrast".
- Modifier types: BEVEL, MIRROR, SUBSURF, BOOLEAN, plus the usual set.

## Gotchas
- `shade_auto_smooth` in 5.x adds a "Smooth by Angle" geometry-nodes modifier named NODES to the object (seen in QA output). That is expected, not a bug. Keep it at the top of the stack, or apply it before booleans.
- Mirror on a full loop doubles the geometry and inverts faces (seen in practice). Mirror only half geometry.
- `bmesh.new()` plus `bm.to_mesh()` needs `bm.normal_update()` and `bmesh.ops.recalc_face_normals` to get outward normals. Without the recalc, end caps can render black.
- Operators need an active object and an object-mode context. Use `active(obj)` in blendlib before operators.
- `transform_apply` needs the object selected and active.
- Eevee requires a display or an OpenGL context. Use Cycles CPU in this environment.
- `bpy.ops.render.render(write_still=True)` writes to `scene.render.filepath`.
- Use `bpy.data` for new data. Use `bpy.ops` only when there is no data API, because operators depend on context.

## Cross-version files
- bpy 5.3 writes .blend files that Blender 4.0.2 cannot read ("not a blend file"). `compress=False` does not fix it.
- Bridge: export GLB from bpy (`bpy.ops.export_scene.gltf(filepath=..., export_format='GLB')`) and import it in the 4.0 GUI with `--python-expr "bpy.ops.import_scene.gltf(filepath=...)"`. Names and transforms survive.
- The default startup Cube, Camera, and Light show up next to imported objects. They come from `--factory-startup`, not from the model.

## Blender 5.x notes (from search snippets, NOT verified)
The official 5.0 and 5.x pages were blocked from this session (docs.blender.org and developer.blender.org do not resolve). Treat these as leads to verify by running code, not as facts.
- 5.0: Principled BSDF and Metallic BSDF gained thin-film iridescence for dielectrics. Source: [Blender 5.0 Cycles notes](https://developer.blender.org/docs/release_notes/5.0/cycles/) (not opened directly).
- 5.0: six new Geometry-Nodes modifiers. Their names are not verified. Source: [CG Channel](https://www.cgchannel.com/2025/11/blender-5-0-is-out-check-out-its-5-key-features).
- 5.0: Boolean modifier options were clarified. Details not verified.
- 5.0: `bpy.types.Action` lost `fcurves` and `groups` (from the [5.0 change log](https://docs.blender.org/api/5.0/change_log.html) snippet). Our scripts do not use these.
- 5.0: creating drivers from Python makes two keyframes, not an F-Curve modifier (from the Animation notes snippet).
- 5.1: Python upgraded to 3.13. The `columns` parameter of `UILayout.template_list` is deprecated.
- Our build uses bpy 5.3.0. Check every new API name with a headless run before depending on it.

## Visibility for guides and exports
- `hide_render` hides an object only in renders. The viewport and GLB export still show it. For guide meshes, set `hide_viewport = True` and `hide_render = True`.
