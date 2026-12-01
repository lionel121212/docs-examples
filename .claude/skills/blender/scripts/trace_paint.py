"""Trace a paint scheme (livery, decals, colour blocking) from a reference photo onto a model.

The model must already match the reference from a matched camera (camera_match.py and an
overlay check). Then:

    from trace_paint import surface_passes, trace_livery
    passes = surface_passes([body, nose], out_dir)           # world position + normal per pixel
    trace_livery(ref_png, passes, out_dir, "body", palette, x_range=(-3.3, 2.7),
                 z_range=(0, 1.3), y_range=(-1, 1))
    # -> body_side.png, body_top.png for looks.projected_livery(mat, side, top, ...)

What it does: renders, from the scene camera at the reference's full-frame size, which
surface point every pixel sees (world position and normal; other objects occlude but are
not traced). Each reference pixel on the traced objects is classified into the nearest
palette colour (so lighting and reflections are NOT copied, only the paint layout) and
written into a side image (u = x, v = z) or a top image (u = x, v = y) by its normal.
Small holes are filled from the nearest traced pixel; surface the camera never saw gets
the default colour. Check the result images: reflections of a
bright sky on black paint can read as white; raise `min_white` or paint over them.
"""
import math
import os

import numpy as np

import bpy


_RANGE = 20.0      # positions within +-20 m of the origin


def _flat_emission_override(index_of):
    """Material that emits the world position (or normal) on traced objects, -100 elsewhere."""
    mats = {}
    for kind in ("Position", "Normal"):
        m = bpy.data.materials.new(f"TracePass_{kind}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        info = nt.nodes.new("ShaderNodeObjectInfo")
        cmp = nt.nodes.new("ShaderNodeMath")
        cmp.operation = 'GREATER_THAN'
        cmp.inputs[1].default_value = 0.5
        nt.links.new(info.outputs["Object Index"], cmp.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        nt.links.new(cmp.outputs[0], mix.inputs["Factor"])
        mix.inputs[6].default_value = (0, 0, 0, 1)     # not traced: 0 (decoded as no data)
        enc = nt.nodes.new("ShaderNodeVectorMath")      # emission clamps negatives: encode
        enc.operation = 'MULTIPLY_ADD'                  # v * 1/(2*_RANGE) + 0.5  ->  0..1
        nt.links.new(geo.outputs[kind], enc.inputs[0])
        enc.inputs[1].default_value = (0.5 / _RANGE,) * 3
        enc.inputs[2].default_value = (0.5,) * 3
        nt.links.new(enc.outputs[0], mix.inputs[7])
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(mix.outputs[2], em.inputs["Color"])
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        mats[kind] = m
    return mats


def _read_exr(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    a = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(img)
    return a


def surface_passes(objects, out_dir, size=None):
    """Render world position and normal of `objects` as seen by the scene camera.
    size: (w, h) of the reference frame (defaults to the scene's resolution).
    Returns dict(position=HxWx3, normal=HxWx3, mask=HxW). Restores the scene after."""
    sc = bpy.context.scene
    r, cy, vl = sc.render, sc.cycles, bpy.context.view_layer
    saved = (r.resolution_x, r.resolution_y, r.resolution_percentage, cy.samples,
             cy.use_denoising, r.filter_size, r.image_settings.file_format,
             r.image_settings.color_depth, r.film_transparent, vl.material_override,
             sc.view_settings.view_transform, r.use_motion_blur)
    idx_saved = {o.name: o.pass_index for o in sc.objects}
    for o in sc.objects:
        o.pass_index = 0
    for o in objects:
        o.pass_index = 1
    if size:
        r.resolution_x, r.resolution_y = size
    r.resolution_percentage = 100
    cy.samples, cy.use_denoising, r.filter_size = 1, False, 0.01
    r.image_settings.file_format = 'OPEN_EXR'
    r.image_settings.color_depth = '32'
    r.film_transparent = True
    r.use_motion_blur = False
    try:
        sc.view_settings.view_transform = 'Raw'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    os.makedirs(out_dir, exist_ok=True)
    res = {}
    for kind, mat in _flat_emission_override(None).items():
        vl.material_override = mat
        path = os.path.join(out_dir, f"trace_{kind.lower()}.exr")
        r.filepath = path
        bpy.ops.render.render(write_still=True)
        res[kind.lower()] = _read_exr(path)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, cy.samples, cy.use_denoising,
     r.filter_size, r.image_settings.file_format, r.image_settings.color_depth,
     r.film_transparent, vl.material_override, sc.view_settings.view_transform,
     r.use_motion_blur) = saved
    for o in sc.objects:
        o.pass_index = idx_saved.get(o.name, 0)
    p = res["position"]
    res["mask"] = (p[..., 3] > 0.5) & (p[..., :3].max(-1) > 1e-4)
    res["position"] = (p[..., :3] - 0.5) * 2 * _RANGE
    res["normal"] = (res["normal"][..., :3] - 0.5) * 2 * _RANGE
    print(f"[trace] {int(res['mask'].sum())} reference pixels land on the traced objects")
    return res


def _hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    v = mx
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return s, v


def classify(ref_rgb, palette, rules):
    """ref_rgb HxWx3 in 0..1. palette: {name: (r, g, b)} sRGB 0..1. rules: function
    (rgb, s, v) -> name array, or None for nearest-colour."""
    s, v = _hsv(ref_rgb)
    if rules:
        return rules(ref_rgb, s, v)
    names = list(palette)
    cols = np.array([palette[n] for n in names])
    d = ((ref_rgb[..., None, :] - cols[None, None]) ** 2).sum(-1)
    return np.array(names, dtype=object)[d.argmin(-1)]


def _fill(img, known, iters=64):
    """Nearest-neighbour hole fill by repeated dilation."""
    img, known = img.copy(), known.copy()
    for _ in range(iters):
        if known.all():
            break
        acc = np.zeros_like(img, dtype=np.float32)
        cnt = np.zeros(known.shape, np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * k[..., None]
            cnt += k
        new = (~known) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        known = known | new
    return img, known


def trace_livery(ref_png, passes, out_dir, prefix, palette, x_range, z_range, y_range,
                 px_per_m=200, default="black", rules=None, top_normal=0.6, upscale=4,
                 hole_fill=4, top_drop=(), exclude=()):
    """Write <prefix>_side.png and <prefix>_top.png. Returns their paths."""
    from PIL import Image, ImageFilter
    ref = np.asarray(Image.open(ref_png).convert("RGB")).astype(np.float32) / 255.0
    pos, nrm, mask = passes["position"], passes["normal"], passes["mask"]
    if ref.shape[:2] != pos.shape[:2]:
        raise ValueError(f"reference {ref.shape[:2]} and passes {pos.shape[:2]} differ in size")
    cls = classify(ref, palette, rules)
    Image.fromarray((np.array([palette[c] for c in cls.ravel()]).reshape(ref.shape) * 255
                     ).astype(np.uint8)).save(os.path.join(out_dir, f"{prefix}_classes.png"))
    m = mask.copy()
    for (x0, y0, x1, y1) in exclude:      # app UI, captions, watermarks over the subject
        m[y0:y1, x0:x1] = False
    # erode: silhouette edges carry background colour
    for _ in range(2):
        m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    ys, xs = np.nonzero(m)
    P, N, C = pos[ys, xs], nrm[ys, xs], cls[ys, xs]
    top = np.abs(N[:, 2]) > top_normal
    out = []
    for kind, sel, (ua, ur), (va, vr) in (
            ("side", ~top, (0, x_range), (2, z_range)),
            ("top", top, (0, x_range), (1, y_range))):
        W = int((ur[1] - ur[0]) * px_per_m)
        H = int((vr[1] - vr[0]) * px_per_m)
        img = np.zeros((H, W, 3), np.float32)
        known = np.zeros((H, W), bool)
        u = ((P[sel, ua] - ur[0]) / (ur[1] - ur[0]) * (W - 1)).round().astype(int)
        v = ((vr[1] - P[sel, va]) / (vr[1] - vr[0]) * (H - 1)).round().astype(int)
        ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
        cs = C[sel][ok]
        if kind == "top" and top_drop:    # e.g. sky reflections on top faces read as silver
            cs = np.where(np.isin(cs, list(top_drop)), default, cs)
        cols = np.array([palette[c] for c in cs], np.float32) if ok.any() else None
        if cols is not None:
            img[v[ok], u[ok]] = cols
            known[v[ok], u[ok]] = True
        filled = known.copy()
        img, filled = _fill(img, filled, iters=hole_fill)   # small holes only; the rest
                                                            # (unseen surface) stays default
        img[~filled] = palette[default]
        pil = Image.fromarray((img * 255).astype(np.uint8))
        pil = pil.filter(ImageFilter.MedianFilter(3))
        pil = pil.resize((W * upscale, H * upscale), Image.NEAREST).filter(ImageFilter.MedianFilter(5))
        path = os.path.join(out_dir, f"{prefix}_{kind}.png")
        pil.save(path)
        cover = known.mean()
        print(f"[trace] {path}: {W}x{H}, traced {cover * 100:.1f}% of the image directly")
        out.append(path)
    return out
