"""General animation tools. RULE: animate only when the user asks; stills are the default.

    from animation import keyframe, animate_along_path, render_animation

bpy 5.x note (verified): bpy.types.Action has no `fcurves` (layered actions). These tools
never touch F-curves: they insert keys with keyframe_insert and set the interpolation for
NEW keys through the preferences beforehand.
"""
import os
import subprocess

import bpy

from blendlib import hide_helper


def _new_key_interpolation(kind):
    edit = bpy.context.preferences.edit
    old = edit.keyframe_new_interpolation_type
    edit.keyframe_new_interpolation_type = kind
    return old


def keyframe(obj, data_path, value, frame, interpolation='BEZIER'):
    """Set obj.<data_path> = value and key it at frame ('LINEAR', 'BEZIER', 'CONSTANT')."""
    old = _new_key_interpolation(interpolation)
    try:
        target, attr = obj, data_path
        if "." in data_path:                       # e.g. "data.lens"
            parts = data_path.split(".")
            for p in parts[:-1]:
                target = getattr(target, p)
            attr = parts[-1]
        setattr(target, attr, value)
        target.keyframe_insert(attr, frame=frame)
    finally:
        _new_key_interpolation(old)


def animate_along_path(obj, points, start=1, end=120, closed=False, follow=True,
                       forward='FORWARD_X', up='UP_Z', smooth=True, speed='LINEAR'):
    """Move any object along a path through 3D points from frame start to end.

    Builds a curve (NURBS through the points when smooth, else a polyline), adds a Follow
    Path constraint (use_fixed_location, so offset_factor 0..1 is the position along the
    path), and keys offset_factor 0 -> 1. follow=True turns the object to face along the
    path; set `forward` to the object's own front axis. The object's location should be
    (0, 0, 0): the constraint adds the path position to it. Returns the curve object.
    """
    curve = bpy.data.curves.new(obj.name + "_Path", 'CURVE')
    curve.dimensions = '3D'
    sp = curve.splines.new('NURBS' if smooth else 'POLY')
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1.0)
    sp.use_cyclic_u = closed
    if smooth:
        sp.use_endpoint_u = not closed
        sp.order_u = min(4, len(points))
    path = bpy.data.objects.new(obj.name + "_Path", curve)
    bpy.context.collection.objects.link(path)
    hide_helper(path)

    con = obj.constraints.new('FOLLOW_PATH')
    con.target = path
    con.use_fixed_location = True
    con.use_curve_follow = follow
    con.forward_axis = forward
    con.up_axis = up
    old = _new_key_interpolation(speed)
    try:
        con.offset_factor = 0.0
        obj.keyframe_insert(f'constraints["{con.name}"].offset_factor', frame=start)
        con.offset_factor = 1.0 if not closed else 0.999
        obj.keyframe_insert(f'constraints["{con.name}"].offset_factor', frame=end)
    finally:
        _new_key_interpolation(old)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = min(scene.frame_start, start), max(scene.frame_end, end)
    return path


def render_animation(out_dir, start=None, end=None, fps=24, mp4=True):
    """Render frames to out_dir/frame_####.png and (with ffmpeg) out_dir/anim.mp4.
    Test with a few low-sample frames first; full animations take a long time on CPU."""
    scene = bpy.context.scene
    if start is not None:
        scene.frame_start = start
    if end is not None:
        scene.frame_end = end
    scene.render.fps = fps
    os.makedirs(out_dir, exist_ok=True)
    scene.render.filepath = os.path.join(out_dir, "frame_")
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
    if not mp4:
        return out_dir
    movie = os.path.join(out_dir, "anim.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps),
                    "-start_number", str(scene.frame_start),
                    "-i", os.path.join(out_dir, "frame_%04d.png"),
                    "-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", movie],
                   check=True)
    print("ANIMATION", movie)
    return movie
