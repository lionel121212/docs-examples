"""One call that runs every check of the skill's loop and writes one contact sheet.

    from checks import run_checks
    run_checks(parts, out_dir, views, measure_fn=measure, hero="hero")

parts: {role: [objects]} as returned by a build (role = material group: "paint", "wheel"...).
It does, in order:
  1. QA (qa_mesh.report)                         - mesh problems
  2. measure_fn(parts) if given                   - what each step was meant to do
  3. a render of every named view                 - as built
  4. a glossy render of the hero view             - waves and dents show here, not in clay
  5. a silhouette render (black on white)         - design review: does the shape read alone?
  6. a role map + visual weight per role          - design review: does a secondary part dominate?
  7. an automatic close-up of the biggest object in every role (35 mm, framed on its bounds)
  8. contact_sheet.png with every image labelled, and a printed summary
Renders are small (640x360, 16 samples) so a full check stays quick. Materials, world and
camera are restored afterwards.
"""
import math
import os

import bpy
from mathutils import Vector

from blendlib import material, camera, render, set_render
from qa_mesh import report

ROLE_COLORS = [(0.90, 0.20, 0.20), (0.20, 0.60, 0.95), (0.95, 0.80, 0.15), (0.30, 0.80, 0.35),
               (0.75, 0.35, 0.90), (0.95, 0.55, 0.15), (0.40, 0.85, 0.85), (0.85, 0.85, 0.85)]


def _save_materials(objs):
    return {o.name: [s.material for s in o.material_slots] for o in objs}


def _restore_materials(objs, saved):
    for o in objs:
        for slot, m in zip(o.material_slots, saved.get(o.name, [])):
            slot.material = m


def _set_all(objs, mat):
    for o in objs:
        if not o.material_slots:
            o.data.materials.append(mat)
        for slot in o.material_slots:
            slot.material = mat


def _world_color(rgb, strength):
    """Flat world colour for the silhouette and role passes. A sky texture (looks.sky_world)
    drives the Background's Color through a link, which wins over default_value: unlink it
    here and remember it, so _world_restore can put it back. Lamps are hidden too, so the
    emissive role colours carry no sun highlights (a bush's leaves counted as berries)."""
    w = bpy.context.scene.world
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    links = [(l.from_socket, l.to_socket) for l in nt.links if l.to_node == bg]
    for l in [l for l in nt.links if l.to_node == bg]:
        nt.links.remove(l)
    lamps = [o for o in bpy.context.scene.objects if o.type == 'LIGHT' and not o.hide_render]
    for o in lamps:
        o.hide_render = True
    old = (tuple(bg.inputs["Color"].default_value), bg.inputs["Strength"].default_value, links, lamps)
    bg.inputs["Color"].default_value = (*rgb, 1)
    bg.inputs["Strength"].default_value = strength
    return old


def _world_restore(old):
    w = bpy.context.scene.world
    nt = w.node_tree
    bg = nt.nodes.get("Background")
    for l in [l for l in nt.links if l.to_node == bg]:
        nt.links.remove(l)
    bg.inputs["Color"].default_value = old[0]
    bg.inputs["Strength"].default_value = old[1]
    for a, b in old[2]:
        nt.links.new(a, b)
    for o in old[3]:
        o.hide_render = False


def _emit(name, rgb):
    return material(name, (0, 0, 0, 1), roughness=1.0, emission=(*rgb, 1), emission_strength=1.0)


def _bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _closeup(objs, name, out_dir):
    lo, hi = _bounds(objs)
    c = (lo + hi) / 2
    size = max((hi - lo).length, 0.05)
    dist = size * 1.6 + 0.3
    loc = c + Vector((0.55, -0.75, 0.45)).normalized() * dist
    camera(tuple(loc), target=tuple(c), focal_mm=35)
    return render(os.path.join(out_dir, f"check_closeup_{name}.png"))


def _to_srgb(c):
    """Linear -> sRGB. Materials take linear colours; the saved PNG is sRGB, so the
    expected colours must be converted before comparing pixels (a red of 0.2 linear is
    0.48 in the file; uncorrected, the body was counted as wheels)."""
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in c)


def _pixel_shares(path, colors):
    colors = {k: _to_srgb(c) for k, c in colors.items()}
    from PIL import Image
    im = Image.open(path).convert("RGB").resize((320, 180))
    px = list(im.getdata())
    counts = {k: 0 for k in colors}
    for p in px:
        best, bd = None, 1e9
        for k, c in colors.items():
            d = sum((p[i] / 255 - c[i]) ** 2 for i in range(3))
            if d < bd:
                best, bd = k, d
        if bd < 0.06:
            counts[best] += 1
    total = sum(counts.values()) or 1
    return {k: v / total for k, v in counts.items()}


def contact_sheet(images, out_path, cols=3, tile=(480, 270)):
    from PIL import Image, ImageDraw
    rows = math.ceil(len(images) / cols)
    sheet = Image.new("RGB", (cols * tile[0], rows * (tile[1] + 22)), (20, 20, 22))
    draw = ImageDraw.Draw(sheet)
    for i, (label, path) in enumerate(images):
        x, y = (i % cols) * tile[0], (i // cols) * (tile[1] + 22)
        try:
            sheet.paste(Image.open(path).convert("RGB").resize(tile), (x, y + 22))
        except Exception:
            pass
        draw.text((x + 6, y + 5), label, fill=(230, 230, 230))
    sheet.save(out_path)
    return out_path


def run_checks(parts, out_dir, views, measure_fn=None, hero="hero"):
    """Run QA, measurements and the check renders; write contact_sheet.png. Returns a dict."""
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    old_res = (scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples)
    old_cam = scene.camera
    set_render(640, 360, samples=16)
    objs = [o for group in parts.values() for o in group]
    result = {"qa_warnings": report(scene.objects)}
    fails = measure_fn(parts) if measure_fn else []
    result["measure"] = fails
    print("[check] measure:", "PASS" if not fails else "FAIL: " + "; ".join(fails))

    images = []
    for name, (loc, tgt, f) in views.items():
        camera(loc, target=tgt, focal_mm=f)
        images.append((f"view: {name}", render(os.path.join(out_dir, f"check_view_{name}.png"))))

    saved = _save_materials(objs)
    loc, tgt, f = views[hero]
    try:
        # Glossy test: every role in the same glossy paint.
        _set_all(objs, material("CheckGloss", (0.75, 0.76, 0.78, 1), metallic=0.9,
                                roughness=0.18, coat=1.0))
        camera(loc, target=tgt, focal_mm=f)
        images.append(("glossy test", render(os.path.join(out_dir, "check_gloss.png"))))

        # Silhouette: black shapes on a white world.
        _set_all(objs, _emit("CheckBlack", (0, 0, 0)))
        old_world = _world_color((1, 1, 1), 1.0)
        images.append(("silhouette", render(os.path.join(out_dir, "check_silhouette.png"))))

        # Role map: one flat colour per role on black, and pixel share per role.
        # View transform Standard: AgX tone-maps flat colours, so they would no longer
        # match the colours counted below (every share read 0% under AgX).
        vs = scene.view_settings
        old_view = (vs.view_transform, vs.look)
        vs.view_transform, vs.look = 'Standard', 'None'
        _world_color((0, 0, 0), 1.0)
        colors = {}
        for i, (role, group) in enumerate(parts.items()):
            rgb = ROLE_COLORS[i % len(ROLE_COLORS)]
            colors[role] = rgb
            _set_all(group, _emit(f"CheckRole_{role}", rgb))
        role_png = render(os.path.join(out_dir, "check_roles.png"))
        vs.view_transform, vs.look = old_view
        images.append(("role map", role_png))
        shares = _pixel_shares(role_png, colors)
        result["visual_weight"] = shares
        print("[check] visual weight (share of the subject's pixels, hero view):")
        for role, share in sorted(shares.items(), key=lambda kv: -kv[1]):
            print(f"[check]   {role:<12} {share * 100:5.1f}%")
        _world_restore(old_world)
    finally:
        _restore_materials(objs, saved)

    # Close-up of the biggest object in each role.
    for role, group in parts.items():
        if not group:
            continue
        biggest = max(group, key=lambda o: o.dimensions.length)
        images.append((f"close-up: {role}", _closeup([biggest], role, out_dir)))

    sheet = contact_sheet(images, os.path.join(out_dir, "contact_sheet.png"))
    print("[check] contact sheet:", sheet)
    scene.render.resolution_x, scene.render.resolution_y, scene.cycles.samples = old_res
    scene.camera = old_cam
    result["sheet"] = sheet
    return result
