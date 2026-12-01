---
name: blender-expert
description: Use when asked to model, build, render, or match something in Blender, or to write bpy scripts, including vehicles and hard-surface objects, lofted bodies, booleans, bevels, wheels and radial repeats, Principled materials, studio or clay renders, recreating a look from a reference image or video frame, or driving the Blender GUI. Also use when a glossy render shows wavy reflections, a render shows black faces or hidden objects, or a .blend will not open.
---

# Blender expert

Build every scene as a Python script (bpy), run it headless, render, check, fix, and run it again. Use the real Blender GUI to review what a render hides. A result is a script that rebuilds it, not a file someone edited by hand.

**Core principle:** never judge a model from the render you meant to make. Check it five ways: QA numbers, measurements of the shape you intended (for example, the tips really are higher than the centre), a glossy test, close-ups of small parts, and the GUI from orthographic views. Every bug in `references/practice-log.md` was invisible in the hero shot.

## Setup

Check first: `/root/.venvs/bpy/bin/python -c "import bpy; print(bpy.app.version_string)"`. If that fails, install:

```bash
python3 -m venv /root/.venvs/bpy
/root/.venvs/bpy/bin/pip download bpy==5.3.0 --no-deps -d /tmp/bpy-wheel   # cp313 wheel: needs Python 3.13
/root/.venvs/bpy/bin/pip install /tmp/bpy-wheel/bpy-*.whl numpy pillow
```

For the GUI (optional): `apt-get install -y blender xdotool python3-numpy` (Blender 4.0, with Xvfb and ImageMagick present).

- Run a build: `/root/.venvs/bpy/bin/python build.py -- OUT_DIR [--final]`. Read arguments after `--`.
- Render with Cycles on CPU. Eevee needs OpenGL and fails headless. Previews use 16 to 32 samples, and final renders use 256.
- In a build script, put the skill's scripts on the path: `sys.path.insert(0, "<skill>/scripts")`, then `from blendlib import *` and `from qa_mesh import report`.

## The loop

1. **Reference in numbers.** Get real dimensions (search for the spec sheet) and write them down: length, width, height, wheelbase. For a video reference, extract frames with `ffmpeg -i ref.mp4 -vf "fps=1,scale=720:-1" frames/f_%03d.jpg` and look at them before modeling.
2. **Blockout in meters.** Lofts for bodies, boxes and cylinders for the rest. Check the side and front orthographic views before adding any detail.
3. **QA** after every build: `report(bpy.context.scene.objects)`. Fix every WARN. QA skips rig helpers (anything hidden from render or camera) and lists them.
   **Measure** what a step was meant to do: read world-space vertices and assert it (bend: tips higher than the centre; placement: part outside the body surface). A render can hide a step that did nothing.
4. **Glossy test** for any curved body: metallic 0.9, roughness 0.18, and a strong key light. Clay hides waves and creases.
5. **Close-ups** of the cockpit, seats, wheels, and joints. Use a 35 to 40 mm lens, about 2 m away.
6. **Compare** with the reference: `python scripts/compare.py RENDER REF OUT.png --size WxH`. Crop the reference to the same aspect ratio first, and remove captions and UI. Record the numbers each round.
7. **GUI review** from orthographic views (below).
8. Fix, re-run, and log what changed and why. If a round makes things worse, revert and try a different fix.
9. **Detail pass, by zone** (once the primary forms hold): crop and enlarge each zone of the reference (front, side, cockpit, wheels, rear), list what is there, build it, and check each zone with its own close-up. Primary forms make it read; secondary details (panel lines, louvres, lamps, suspension, mirrors) make it believable; materials make it real.

## Library (`scripts/blendlib.py`)

| Need | Call |
|---|---|
| Clean scene, metric, Cycles, AgX | `new_scene()`, then `set_render(w, h, samples, preview=)` |
| Body from cross-sections | `loft_sections(name, [(x, [(y, z), ...]), ...])`. Use the same point count per loop. |
| Smooth profile through control points | `smooth_curve(t, [(t, value), ...])` (PCHIP) |
| Box, cylinder (rotation applied) | `box(name, size, loc)`, `cylinder(name, r, depth, loc, rot)` |
| Modifiers | `bevel`, `subsurf`, `mirror`, `boolean(..., transfer_material=)`, `shrinkwrap_to`, `add_mod` |
| Radial repeats (spokes, bolts) | `radial_array(obj, center, count, axis)`. The object origin must be on the centre. |
| Hide cutters, guides, and empties | `hide_helper(obj)` (render, viewport, and export) |
| Bake transforms, apply stack | `apply_transforms(obj)`, `apply_all_modifiers(obj)` |
| Add even geometry before a deform | `densify(obj, levels=4)` (Subdivision SIMPLE, applied) |
| Studio reflections | `reflection_card(name, (w, h), loc, target, strength)`: emissive, invisible to the camera |
| Bar between two points | `strut(name, p1, p2, radius)` (suspension, stalks, posts, braces) |
| Flat strips for surface detail | `detail_strips(name, (u, v), loc, count, step, facing)`: planes, one face each |
| Stick detail onto a curved body | `surface_detail(obj, target, offset, thickness)`: densify, Shrinkwrap, Solidify, applied |
| Points on a surface | `surface_points(target, points, offset, mode='NEAREST' or 'DOWN')` (BVH) |
| Tube through points | `tube_along(name, points, radius, closed)` (pipes, trim rolls, panel-line grooves) |
| Shading | `smooth(obj)` (smooth by angle, 30 degrees) |
| Materials | `material(name, color, metallic, roughness, coat, transmission, ior)`, `assign(obj, mat)` |
| Light, world, camera | `three_point(key, fill, rim, target)`, `world_color(rgb)`, `camera(loc, target, focal_mm)` |
| Output | `render(path)`, `save_blend(path)` |

QA: `scripts/qa_mesh.py`. Compare: `scripts/compare.py`. GUI driver: `bash scripts/gui/gui.sh`.

## Techniques that worked

- **Lofted body:** closed loops along X, interpolated with `smooth_curve` for half-width, bottom, and top. Put the cabin peak and the hood as control points. Keep separate parts (fenders, sidepods) as separate objects.
- **Cut with an interior:** give the cutter the interior material, use `boolean(..., transfer_material=True)`, and add a liner or seat-tub insert. Part of the cut floor can still keep the body paint.
- **Flowing (pontoon) fenders:** one loft per side, a station every 3 to 4 cm. The underside is an arch just clear of each tyre, `R + sqrt((R+clear)^2 - dx^2)`, continuing to fall past the arch end so there is no step. The top is a PCHIP crown over each wheel, dipping to the running board. The inner edge is buried in the body. See `roadster_v7.py`.
- **Integrated side volumes** (sidepods, fender bulges on one body): push the low points of each loop outward by a PCHIP width curve, fading above an edge height. One surface, so no seam. Make the fade tall (about 0.25 m on a car) and use 50+ points per loop; a short fade shows as dents in gloss.
- **Standing (cycle) fenders:** outer cylinder minus inner cylinder gives a ring, then a box cut removes the lower half, then bevel.
- **Wheel with a visible rim:** the tyre is a ring (cylinder minus the rim opening) with bevelled shoulders. The rim disc sits recessed inside it, with spokes from `radial_array`.
- **Wire wheels:** a torus tire and rim, a hub, and one spoke plus `radial_array`, in two laced sets offset by half a step. Build the spoke lean as an explicit matrix.
- **Bent panel** (windscreen, wing element): `densify` first, then Simple Deform BEND (8 to 14 degrees), applied, then tilt into place. Measure that it bent.
- **Glass and gloss that read:** a frame around glass, plus `reflection_card`s above and beside the subject.
- **Ribs, louvres, vents:** `detail_strips` placed just off the body, then `surface_detail` onto it. They follow the curvature and get real thickness.
- **Panel lines (door, hood shut lines):** build the outline in 3D, move it onto the skin with `surface_points(..., offset=-0.002)`, then `tube_along` with a radius of 3 to 4 mm in a near-black material. It reads as a groove.
- **Trim around an opening** (cockpit roll, window seal): points on an oval slightly outside the opening, `surface_points(..., mode='DOWN')`, then a closed `tube_along`.
- **Suspension:** `strut`s from pick-up points inside the body to the upright just inside the rim (upper and lower wishbones, pushrod). Keep inner ends below the local body top.
- **Pleats and grille bars:** one strip plus an Array with a constant offset.
- **Exploded "A over B" shot:** raise the top object (gap) and set it back away from the camera. Height alone makes them overlap in frame.
- **Reference look (viewport clay):** dark clay (0.13), a blue-grey world (0.16, 0.17, 0.20), no floor, and dim three-point lights.

Details: `references/modeling.md`, `references/materials-lighting.md`.

## Common mistakes (each one happened; see the practice log)

| Symptom | Cause | Fix |
|---|---|---|
| Waves in glossy reflections along a body | Per-segment smoothstep makes zero-slope plateaus at every control point | `smooth_curve` (PCHIP). Prove it with the glossy test on 4 variants. |
| An end cap renders black | Inverted normals, or a full loop under Mirror doubling faces | `from_bmesh` recalculates normals. Mirror only half-geometry. |
| A cutter or guide shows up in the viewport or GLB | `hide_render` only hides it in renders | `hide_helper(obj)` |
| A guide-mesh body shrinks or folds | Subdivision on a coarse cage pulls inward; flat end caps fold under Shrinkwrap | Taper the ends of both meshes, and check dimensions in QA. Use a dense loft if it still shrinks. |
| Boolean arch or opening cuts nothing | The body is narrower than the cutter position | Check widths in QA dims. Use separate fenders. |
| Part buried or floating (grille, helmet, seat) | Placed by guess, not from the profile | Place from `profile(x)` or the face position, and check with a close-up. |
| Old and new parts both render | A reused builder made the old version too | Remove by name after calling it, then check the QA object list. |
| Spokes do not lean | `Matrix.Shear` axis naming | Use an explicit 4x4 matrix (y += lean * z). |
| Unapplied rotation or scale WARN | Primitive rotated after creation | `apply_transforms` (built into `box` and `cylinder`). |
| Simple Deform does nothing, or only skews | The mesh has no vertices along the bend axis (an 8-vertex box) | `densify` first, then measure the result |
| Bent elements fold like paper | Tilted before bending about a world axis, angle too large | Bend first, then tilt. Use 8 to 14 degrees. |
| Rim invisible inside a tyre | The tyre is a solid cylinder; its sidewall covers the rim | Make the tyre a ring (boolean out the rim opening) |
| Seam in reflections where two parts meet | Two solids intersect (separate sidepod and tub) | Build the volume into one loft's cross-section |
| Glass reads as a dark plank | Nothing bright to reflect | Add a frame and reflection cards |
| Part vanished after a proportion change (lamps) | It was placed with fixed numbers that the new body now covers | Place parts from the profile curves, and close-up check every part after a global change |
| Surface detail breaks into fragments, with zero-area faces | Built from boxes: Shrinkwrap puts both faces on the surface and the sides collapse | Start from planes (`detail_strips`), then let Solidify add thickness |
| A bar end pokes out of the body ("antenna") | Its inner end sat above the local body top | Clamp inner ends to the profile height at that x |
| A check says a part is the wrong size, but it looks right | The wrong quantity was measured (bounding-box height is not a bar's length) | Measure the real property (distance between end caps, tips minus centre) |
| A stray bar or point far off the model ("post into the sky") | A surface lookup missed and silently kept its input point | `surface_points` raises on a miss; pass `on_miss='skip'` only where a gap is intended |
| A part floats (spoiler, lamp, mirror) | No mount was modelled; QA cannot see it, because the part itself is valid | Add struts or stalks to the nearest surface, and check the side ortho view |
| Faceted cut edge or banded walls in a close-up | 32-point loops and a 32-vertex cutter are too coarse at close range | Use 64 points per loop and `cylinder(..., vertices=64)` for the cutter, or bevel the cut edge after the boolean. |
| `.blend` from bpy 5.x fails in Blender 4.0 ("not a blend file") | Newer file format | Export GLB with `use_visible=True`, then import it in the GUI. The importer needs numpy. |
| Render far brighter than the reference | AgX with strong lights and a light world | Darken the clay and world first, then the lights. Compare after each change. |

## GUI review (Blender 4.0 on Xvfb)

```bash
bash scripts/gui/gui.sh start                        # Xvfb :99 + Blender
DISPLAY=:99 blender --factory-startup --python-expr \
  "import bpy; bpy.ops.import_scene.gltf(filepath='scene.glb')" &
bash scripts/gui/gui.sh click 798 715                # dismiss the splash
bash scripts/gui/gui.sh key KP_1                     # front ortho = side profile (X horizontal)
bash scripts/gui/gui.sh shot review                  # then Read the PNG
```

Hover before clicking, because Blender ignores a click that arrives with the mouse move. Number fields: double-click, then Ctrl+A, type, Enter. Menus accept typing to search. The default Cube, Camera, and Light come from `--factory-startup`, not from your model.

## Practice builds (worked examples)

All live in `practice/`, run headless, and pass QA. The newest builds on the older ones.

- `roadster_v8.py`: v7 plus the detail pass: hood ribs, louvres, sill vents, door lines, a cockpit roll, a split V windscreen, fog lamps, and a lamp bar. Use `--view hero|side|front|top`.
- `roadster_v7.py`: the full classic car. Lofted body, pontoon fenders, leather cockpit, wire wheels, headlamps on stalks, bumper, grille, framed windscreen. `build_roadster_v7()` returns parts by material role. Use `--view side|top|hero`.
- `f1_chassis_blockout.py`: F1. Monocoque with integrated sidepods, floor plate, cockpit with interior and halo, airbox, mirrors, suspension, curved front wing, wheels with tyre rings and spoked rims.
- `merge_final.py`: the hero shot of a classic car over an F1, in `--look clay` or `--look studio`, with `--gap` and `--setback`.
- Earlier steps, each with its lesson in the log: `roadster_blockout`, `roadster_guide` (guide mesh), `roadster_v3` to `v6`, `merge_morph` and `merge_v2` (morph, not adopted), `merge_stacked`.

## Reference files

- `references/modeling.md`: lofts, profiles, guide meshes, booleans, bevels, radial repeats, vehicles.
- `references/materials-lighting.md`: Principled values, studio and clay lighting, render settings.
- `references/bpy-api.md`: bpy 5.3 facts verified here, cross-version files, and unverified 5.x notes.
- `references/practice-log.md`: every round, with what broke, why, the fix, and the comparison numbers.
- `references/research.md`: sources, marked as opened or seen only in search snippets.
