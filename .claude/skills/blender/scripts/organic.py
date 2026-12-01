"""Organic forms without sculpting: a skeleton of points and edges -> Skin modifier -> smooth body.

    from organic import skin_body
    body = skin_body("Dog", verts, edges, radii, root=0, subdiv=2)

verts: [(x, y, z)], edges: [(i, j)], radii: one radius (m) per vertex (or (rx, ry)).
The Skin modifier wraps every edge in a tube sized by the radii and joins them at the
vertices; Subdivision smooths it. Good for creatures, limbs, branches, cables, blobs.
Real sculpting (brush strokes) is not possible headless; use this or subdivision modelling.
"""
import bpy

from blendlib import add_mod, active, smooth


def skin_body(name, verts, edges, radii, root=0, subdiv=2, apply=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, edges, [])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    skin = add_mod(obj, 'SKIN', 'Skin')
    skin.use_smooth_shade = True
    sv = mesh.skin_vertices[0].data
    for i, r in enumerate(radii):
        sv[i].radius = (r, r) if isinstance(r, (int, float)) else tuple(r)
    sv[root].use_root = True
    add_mod(obj, 'SUBSURF', 'Smooth', levels=subdiv, render_levels=subdiv)
    if apply:
        active(obj)
        for m in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    smooth(obj)
    return obj
