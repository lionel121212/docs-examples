"""Organic forms without sculpting: a skeleton of points and edges -> Skin modifier -> smooth body.

    from organic import skin_body
    body = skin_body("Dog", verts, edges, radii, root=0, subdiv=2)

verts: [(x, y, z)], edges: [(i, j)], radii: one radius (m) per vertex (or (rx, ry)).
The Skin modifier wraps every edge in a tube sized by the radii and joins them at the
vertices; Subdivision smooths it. Good for creatures, limbs, branches, cables, blobs.
Real sculpting (brush strokes) is not possible headless; use this or subdivision modelling.
"""
import math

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


def blob(name, center, radii, seed=0, amp=0.10, freq=1.7, subdiv=3, flat_bottom=0.0):
    """Soft lumpy ball (tree canopies, bushes, moss cushions, clouds): an icosphere pushed
    out by smooth noise, scaled to radii. flat_bottom squashes what is below -flat_bottom
    (in unit-sphere terms) so clusters sit flatter underneath. Proven on KickZoo decor."""
    import bmesh
    from mathutils import Vector, noise
    from blendlib import from_bmesh, smooth

    def build(bm):
        bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
        off = Vector((seed * 7.31, seed * 3.17, seed * 5.53))
        for v in bm.verts:
            d = v.co.normalized()
            n = noise.noise(d * freq + off) + 0.5 * noise.noise(d * freq * 2.3 + off * 1.7)
            p = d * (1.0 + amp * n)
            if flat_bottom and p.z < -flat_bottom:
                p.z = -flat_bottom + (p.z + flat_bottom) * 0.35
            v.co = Vector((p.x * radii[0], p.y * radii[1], p.z * radii[2])) + Vector(center)
    o = from_bmesh(name, build)
    smooth(o, math.radians(180))
    return o


def fuse(obj, voxel=0.035, target_tris=8000, smooth_iter=6):
    """Turn overlapping parts (a cluster of blobs, a trunk with branches) into ONE clean
    surface: voxel remesh (soft fillets where parts meet, hidden insides dropped), a light
    smooth, then decimate to a triangle budget (game engines: Roblox allows 20k per mesh).
    Faceted icosphere blobs -> smooth canopy at 10k tris (KickZoo oak, glossy test clean)."""
    import bpy
    from blendlib import add_mod, apply_all_modifiers, smooth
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
