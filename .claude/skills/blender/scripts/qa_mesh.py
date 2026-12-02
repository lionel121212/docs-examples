"""Mesh quality report. Run it after every build step.

Usage (inside a scene script, or standalone on a .blend):
    from qa_mesh import report
    report(bpy.context.scene.objects)

Standalone:
    blender-venv/bin/python qa_mesh.py scene.blend

Flags problems an expert would fix before shading or rendering:
  - unapplied scale or rotation (breaks bevels, modifiers and UV scale)
  - non-manifold edges on objects meant to be closed (booleans and bevels fail)
  - loose vertices and zero-area faces
  - n-gons (fine on flat faces, bad where they will be subdivided)
  - bounding box in meters, so you can check real-world scale
"""
import sys

import bmesh
import bpy


def _analyze(obj):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    non_manifold = [e for e in bm.edges if not e.is_manifold and not e.is_boundary]
    boundary = [e for e in bm.edges if e.is_boundary]
    loose_verts = [v for v in bm.verts if not v.link_edges]
    zero_faces = [f for f in bm.faces if f.calc_area() < 1e-12]
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    info = {
        "verts": len(bm.verts),
        "faces": len(bm.faces),
        "ngons": len(ngons),
        "non_manifold_edges": len(non_manifold),
        "boundary_edges": len(boundary),
        "loose_verts": len(loose_verts),
        "zero_area_faces": len(zero_faces),
    }
    bm.free()
    return info


def report(objects, strict=False):
    problems = 0
    skipped = []
    for obj in objects:
        if obj.type != 'MESH':
            continue
        # Rig helpers (reflection cards, cutters, guides) are not part of the model:
        # they are hidden from render or from the camera, and are aimed on purpose.
        if obj.hide_render or not getattr(obj, "visible_camera", True):
            skipped.append(obj.name)
            continue
        issues = []
        s = obj.scale
        if any(abs(v - 1.0) > 1e-4 for v in s):
            issues.append(f"unapplied scale {tuple(round(v, 4) for v in s)}")
        animated = bool(obj.animation_data and obj.animation_data.action)
        if any(abs(r) > 1e-4 for r in obj.rotation_euler) and not animated:   # spinning wheels
            issues.append("unapplied rotation (apply it or keep it deliberate)")
        info = _analyze(obj)
        if info["loose_verts"]:
            issues.append(f"{info['loose_verts']} loose verts")
        if info["zero_area_faces"]:
            issues.append(f"{info['zero_area_faces']} zero-area faces")
        if info["non_manifold_edges"]:
            issues.append(f"{info['non_manifold_edges']} non-manifold edges")
        dims = tuple(round(d, 3) for d in obj.dimensions)
        mods = [m.type for m in obj.modifiers]
        print(f"[qa] {obj.name}: dims(m)={dims} verts={info['verts']} faces={info['faces']} "
              f"ngons={info['ngons']} boundary={info['boundary_edges']} mods={mods}")
        for msg in issues:
            print(f"[qa]   WARN {obj.name}: {msg}")
        problems += len(issues)
    if skipped:
        print(f"[qa] skipped helpers (hidden from render or camera): {', '.join(skipped)}")
    print(f"[qa] done, {problems} warning(s)")
    if strict and problems:
        raise SystemExit(1)
    return problems


if __name__ == "__main__":
    path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
    if path:
        bpy.ops.wm.open_mainfile(filepath=path)
    report(bpy.context.scene.objects)
