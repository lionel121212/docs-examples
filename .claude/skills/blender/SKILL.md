---
name: blender
description: Use for any work in Blender, whenever the user asks to use the blender skill, or when a task involves 3D modelling, materials, lighting, rendering, animation or bpy scripting of any subject (products, props, vehicles, architecture, characters, environments), matching a look from a reference image or video, or driving the Blender GUI. Also use when a render shows wavy reflections, black faces, floating or missing parts, or a .blend will not open.
---

# Blender

Build every scene as a Python script (bpy), run it headless, render, check, fix, and run it
again. Use the real Blender GUI to review what a render hides. A result is a script that
rebuilds it, not a file someone edited by hand.

**Core principle:** never judge a model from the render you meant to make. Check it five
ways: QA numbers, measurements of what each step was meant to do, a glossy test, close-ups
of small parts, and the GUI from orthographic views. Every bug in the lessons journal was
invisible in the hero shot.

**This skill learns.** Every use ends with the learning loop at the bottom of this file:
what broke, why, and what fixed it go into the journal, and confirmed lessons become rules,
techniques or library functions here. Do not skip it.

## Start of every use

1. Read the domain table below. Open the domain file for the subject (`references/vehicles.md`,
   `references/domains.md`), and run `python3 scripts/add_lesson.py --candidates` to see
   lessons waiting for confirmation that might apply.
2. Copy `templates/build_template.py` into the project as the build script, and set
   `BLENDER_SKILL=<path to this skill folder>` when running it from outside the skill. Look at
   `examples/` for a worked build in the same domain.
3. Set up the runtime (next section) if it is not there.

## Setup

Check: `/root/.venvs/bpy/bin/python -c "import bpy; print(bpy.app.version_string)"`. If it fails:

```bash
python3 -m venv /root/.venvs/bpy
/root/.venvs/bpy/bin/pip download bpy==5.3.0 --no-deps -d /tmp/bpy-wheel   # cp313 wheel: needs Python 3.13
/root/.venvs/bpy/bin/pip install /tmp/bpy-wheel/bpy-*.whl numpy pillow
```

GUI (optional): `apt-get install -y blender xdotool python3-numpy` (Blender 4.0; Xvfb and
ImageMagick were present).

- Run a build: `/root/.venvs/bpy/bin/python build.py -- OUT_DIR [--final] [--gloss] [--view NAME]`.
- In a build: `sys.path.insert(0, "<skill>/scripts")`, then `from blendlib import *` and
  `from qa_mesh import report`. The template does this (`BLENDER_SKILL` env var overrides the path).
- Render with Cycles on CPU. Eevee needs OpenGL and fails headless. Previews 16 to 32 samples,
  finals 256. Long renders: run in the background.

## The loop

1. **Reference in numbers.** Real dimensions from a spec sheet (search for it). For a video,
   `ffmpeg -i ref.mp4 -vf "fps=1,scale=720:-1" frames/f_%03d.jpg`, then look at the frames.
2. **Blockout in meters.** Primary forms only. Check side, front and top orthographic views.
   **Run every check at once:** `build.py -- OUT --check` (template) or
   `run_checks(parts, out, views, measure_fn)` writes `OUT/check/contact_sheet.png` with QA,
   measurements, every view, the glossy test, a silhouette, a role map with visual weight, and
   a close-up per role. Read the sheet; do not skip it. Steps 3 to 6 below are what it covers.
3. **QA** every run: `report(bpy.context.scene.objects)`. Fix every WARN. (Rig helpers, meaning
   anything hidden from render or camera, are skipped and listed.)
4. **Measure** what each step was meant to do, from world-space vertices: a bend raised the
   tips, a part sits outside the surface, a bar ends where it should. A render can hide a step
   that did nothing. Measure the right quantity (a bounding box is not a length).
5. **Glossy test** (`--gloss` in the template) for every curved surface. Clay hides waves.
6. **Close-ups** of every small part and joint: 35 to 40 mm lens, about 2 m away.
7. **Compare** with the reference: `python scripts/compare.py RENDER REF OUT.png --size WxH`.
   Crop the reference to the same aspect, without captions or UI. Record the numbers.
8. **GUI review** from orthographic views (below).
9. **Detail pass by zone**, once the primary forms hold: crop and enlarge each zone of the
   reference, list what is there, build it, close-up check it. Primary forms make it read,
   secondary details (panel lines, vents, fixtures, mounts) make it believable, materials and
   light make it real.
10. **Design review** (from the contact sheet), before calling it done:
    - Silhouette: does the black shape alone say what the subject is? If not, the primary
      form is weak; fix that before adding detail.
    - Visual weight: the primary form should hold the largest share; a secondary role
      (seats, mounts, wheels) that takes a quarter of the subject is too heavy (a coaster's
      seats at 26% read as office chairs).
    - Compare with real photos of the subject (ask the user for references, or search),
      not only with numbers.
11. Fix, re-run, log. If a round makes things worse, revert and try something else.

## Library (`scripts/blendlib.py`)

| Need | Call |
|---|---|
| Clean scene: metric, Cycles, AgX | `new_scene()`, then `set_render(w, h, samples, preview=)` |
| Smooth profile through control points | `smooth_curve(t, [(t, value), ...])` (PCHIP) |
| Shape from cross-sections | `loft_sections(name, [(x, [(y, z), ...]), ...])`, same point count per loop |
| Box, cylinder (rotation applied) | `box(name, size, loc)`, `cylinder(name, r, depth, loc, rot, vertices)` |
| Modifiers | `bevel`, `subsurf`, `mirror`, `boolean(..., transfer_material=)`, `shrinkwrap_to`, `add_mod` |
| Even geometry before a deform | `densify(obj, levels)` (Subdivision SIMPLE, applied) |
| Radial repeats | `radial_array(obj, center, count, axis)`; the origin must be on the centre |
| Bar between two points | `strut(name, p1, p2, radius)` |
| Flat strips for surface detail | `detail_strips(name, (u, v), loc, count, step, facing)`: planes, one face each |
| Stick detail onto a curved surface | `surface_detail(obj, target, offset, thickness)` |
| Points on a surface | `surface_points(target, pts, offset, mode='NEAREST'/'DOWN', on_miss='raise'/'skip')` |
| Tube through points | `tube_along(name, points, radius, closed)` |
| Hide cutters, guides, empties | `hide_helper(obj)` (render, viewport and export) |
| Bake transforms, apply the stack | `apply_transforms(obj)`, `apply_all_modifiers(obj)` |
| Shading | `smooth(obj)` (by angle, 30 degrees) |
| Materials | `material(name, color, metallic, roughness, coat, transmission, ior, emission)`, `assign` |
| Light, world, camera | `three_point(...)`, `world_color(rgb)`, `camera(loc, target, focal_mm)` |
| Studio reflections | `reflection_card(name, (w, h), loc, target, strength)` (invisible to the camera) |
| Output | `render(path)`, `save_blend(path)` |
| Put an object down on terrain | `place_on_surface(obj, ground, feet, policy)` returns (gap, spread) |
| **checks.py** all checks, one sheet | `run_checks(parts, out_dir, views, measure_fn, hero)` |
| **looks.py** realism layer | `roughness_variation(mat)`, `edge_wear(mat, color, radius)`, `carbon_weave()`, `text_decal(text, target, loc, size, facing)`, `sky_world(elev, rot)`, `motion_blur()` |
| **export.py** | `export_model(path, objs, target='generic'/'unity'/'unreal')` (.glb .fbx .usdc .obj), `verify_export(path, count, dims)` |
| **animation.py** (only when asked) | `keyframe(obj, path, value, frame)`, `animate_along_path(obj, points, start, end, closed)`, `render_animation(out, start, end, fps)` |
| **sound.py** (with animation) | `rpm_curve(dur, [(t, rpm)])`, `engine_sound(rpm, cylinders)`, `write_wav(path, mono, pan)`, `mux_audio(video, wav, out)` |
| **organic.py** | `skin_body(name, verts, edges, radii)` (skeleton -> Skin -> smooth body), `blob(name, center, radii, seed, amp)` (lumpy ball), `fuse(obj, voxel, target_tris)` (overlapping parts -> one smooth surface within a triangle budget) |
| **environment.py** | `terrain(name, size, height)`, `scatter(surface, obj, density, seed, scale, clear=[(x, y, r)])`, `instance_count(obj)` |
| Band or frame with a flat section along a path | `sweep_profile(name, path, rounded_rect(w, h, r), up)` (stays level, unlike `tube_along`) |
| Loft any rings / lathe | `loft_rings(name, rings)` (wings: airfoils stacked along Y), `revolve(name, [(r, h)], segments, axis, location)` (tyres, bottles, lamps) |
| **camera_match.py** | `solve_camera(pairs, (w, h), guess, fix_lens)`, `apply_camera(res)`, `backproject(res, size, px, py, axis, value)` |
| **trace_paint.py** | `surface_passes(objs, out, size)`, `trace_livery(ref, passes, out, prefix, palette, x_range, z_range, y_range, rules, top_drop, exclude)` |
| Livery without UVs | `looks.projected_livery(mat, side_png, top_png, x_range, z_range, y_range)` |

Also: `scripts/qa_mesh.py` (QA), `scripts/compare.py` (reference compare), `scripts/gui/gui.sh`
(GUI driver), `scripts/add_lesson.py` (learning loop), `templates/build_template.py`.

## Techniques (general, all proven in practice)

- **Profiles, not guesses:** describe a shape as PCHIP curves along its length (width, height,
  bottom) and place every other part from those curves or by `surface_points`.
- **Lofts** for any long smooth form. 48+ stations; 32 to 56 points per loop for gloss, 64
  for close-ups. Taper end caps that will be wrapped or cut.
- **One surface, not two intersecting solids,** for bulges and side volumes: push loop points
  outward by a PCHIP width curve with a tall fade. Intersections show as seams in gloss.
- **Cut with an interior:** cutter carries the interior material, `transfer_material=True`, plus
  a liner insert (part of a cut floor can keep the outer material).
- **Clusters into one surface** (canopies, bushes, trunk + branches, moss): join the pieces,
  then `organic.fuse` (voxel remesh, smooth, decimate to a budget). Soft fillets at the joins,
  no hidden insides, and a predictable triangle count for game engines.
- **Radial repeats:** one element, origin on the axis, `radial_array`. Laced sets: two, offset
  by half a step. Build leaning elements with an explicit matrix.
- **Bends:** `densify`, then Simple Deform BEND (8 to 14 degrees), applied, then tilt. Measure.
- **Surface detail** (ribs, louvres, vents, badges): `detail_strips` just off the surface, then
  `surface_detail` onto it.
- **Grooves** (panel and shut lines): outline in 3D, `surface_points(offset=-0.002)`,
  `tube_along` 3 to 4 mm, near-black material.
- **Trim around an opening:** an oval slightly outside it, `surface_points(mode='DOWN')`,
  a closed `tube_along`.
- **Frames for thin parts:** glass and panels get a frame (box minus box) so they read from
  any angle.
- **Studio light:** three-point plus `reflection_card`s above and beside; gloss and glass need
  something bright to reflect.
- **Matching a reference look:** darken materials and world before touching lights; compare
  after each change. For "A over B" shots, raise and set back.

## Match a reference frame (a photo or a video frame, 1:1)

Proven on the reel's final F1 frame (`practice/f1_w14.py`, compare 0.232 -> 0.125).
1. **Solve the camera** with `camera_match.solve_camera` from 8+ point pairs you can find on
   both: wheel/tyre rings, a mast top, wing corners. Include points OFF the main plane (the
   far tyre): coplanar points alone give a nonsense lens. Fix the lens and compare rms.
2. **Overlay** the model's outline on the frame (transparent film, alpha edges) and fix the
   proportions to the frame. Read heights and lengths off the frame with `backproject`
   (pixel -> plane): the artist's model may not follow real specs.
3. **Trace the paint** with `trace_paint` (palette classes, not colours, so lighting is not
   baked in), then redraw the key shapes and lettering as crisp vectors at the traced
   positions; project them with `looks.projected_livery`.
4. **Rebuild the background** from measured rows (`backproject` on the wall/building
   planes) and calibrate region colours (wall, ground, body) against the frame.
5. **Motion** for tracking shots: parent car and camera to one moving empty, spin wheels at
   v/r, scenery static, Cycles motion blur.
6. **Measure every round**: `compare.py --crop` on the same box, a block error grid, and
   zoomed stacks per zone (front / middle / rear). Render only the box (render border).

## Animation: only when the user asks

Stills are the default deliverable. Build animation (keyframes, motion along a path, turntables,
rendered sequences) only when the user asks for it. When they do, use `animation.py`: it works
for any object on any path, not one subject. Render a few low-sample frames first.
- Tracking shots (vehicles): parent the subject and the camera to one moving empty, key
  it linearly one frame outside the shot (frame 0 and N+1) so motion blur works on frame 1,
  spin wheels at v/r per frame, keep the scenery static and long (speed x duration + margin),
  repeat road furniture with Array modifiers. Move the camera around the subject with a
  Track To on an empty and Bezier keys (camera, target, lens). Example: practice/f1_highway.py.
- Sound: `sound.py` synthesizes engines (check the FFT peak against rpm/60 x cylinders/2),
  `mux_audio` adds it to the MP4.

## Export

When the model must leave Blender, use `export_model` and then `verify_export` (it re-imports
into an empty scene and checks object count and size). Game engines: `target='unity'` or
`'unreal'` for FBX axes. Round trip verified for .glb, .fbx, .usdc, .obj.

## Domains

| Domain | Status | Read |
|---|---|---|
| Vehicles, hard-surface bodies | Practiced (25 rounds + a 1:1 frame match) | `references/vehicles.md`, `practice/` |
| Products, props | Partly (3 skill checks) | `references/domains.md`, `examples/product_*.py` |
| Stylised game props (toy look, for Roblox) | Practiced once (9 map props, KickZoo) | `references/domains.md` (stylised game props), `examples/props_stylized_decor.py` |
| Architecture, interiors | Practiced once (a small house) | `references/domains.md` (verified items marked), `examples/architecture_house.py` |
| Organic, characters | Practiced once (a skin-modifier creature) | `references/domains.md`, `examples/organic_environment.py` |
| Animation (only when asked) | Practiced once (path follow, keys, MP4) | `references/domains.md`, `examples/animation_path.py` |
| Environments, terrain | Practiced once (terrain + scatter) | `references/domains.md`, `examples/organic_environment.py` |
| Materials, light, export | Practiced (wear, carbon, decals, sky; 4 formats) | `examples/materials_looks.py`, `examples/export_roundtrip.py` |
| Effects, simulation | Not practiced | `references/domains.md` (unverified notes) |

In an unpracticed domain, test every note before relying on it, and record what held.

## Common mistakes (each one happened; details in the journal and practice log)

| Symptom | Cause | Fix |
|---|---|---|
| Waves in glossy reflections | Per-segment smoothstep makes zero-slope plateaus at control points | `smooth_curve` (PCHIP). Prove it with a 4-variant glossy test. |
| Dents or a seam where two volumes meet | Two intersecting solids, or a short blend | One loft with the volume in its cross-section; a tall fade, 50+ points |
| An end cap renders black | Inverted normals, or a full loop under Mirror | `from_bmesh` recalculates normals; Mirror only half-geometry |
| Cutter or guide visible in viewport or GLB | `hide_render` only hides it in renders | `hide_helper(obj)` |
| Simple Deform does nothing or only skews | No vertices along the bend axis | `densify` first, then measure |
| Bent elements fold like paper | Tilted before bending; angle too large | Bend first, then tilt; 8 to 14 degrees |
| Surface detail in fragments, zero-area faces | Built from boxes; Shrinkwrap collapses their sides | Start from planes (`detail_strips`) |
| A part buried, floating, or poking out | Placed by fixed numbers that a later change broke | Place from profile curves or `surface_points`; close-up every part after a global change; add mounts |
| A stray point or bar far off the model | A surface lookup missed and silently kept its input | `surface_points` raises on a miss; `on_miss='skip'` only on purpose |
| A boolean cuts nothing | The body is not where the cutter is | Check positions against QA dims before cutting |
| Related parts collide (a door cut into a window) | Each placed by its own formula | Lay out related parts together and assert they fit; a volume or area check catches overlaps |
| Black strip or noise where two parts meet | Overlapping coplanar faces | Butt parts edge to edge, or offset one by 1 to 2 mm |
| The model floats above the ground | A raised base with nothing under it; shadows hide the gap | Build up from the ground; measure the lowest z |
| Old and new parts both render | A reused builder created the old version too | Remove by name; check the QA object list |
| Rim or inner part invisible | An outer solid covers it | Make the outer part a ring or shell |
| Glass reads as a dark plank | Nothing bright to reflect | A frame plus `reflection_card`s |
| Check fails but the part looks right | The wrong quantity was measured | Measure the real property |
| Unapplied rotation or scale WARN | Primitive rotated after creation | `apply_transforms` (built into `box`, `cylinder`) |
| Faceted cut edges or banded walls up close | Loops or cutters too coarse | 64 vertices; bevel the cut edge |
| A guide-mesh body shrinks or folds | Subdivision of a coarse cage; flat caps under Shrinkwrap | Taper both ends; check dims; fall back to a dense loft |
| `.blend` from bpy 5.x fails in Blender 4.0 | Newer file format | Export GLB (`use_visible=True`); importer needs numpy |
| Render far brighter than the reference | AgX with strong lights and a light world | Darken materials and world first |
| `Matrix.Shear` result looks wrong | Axis naming | Write the matrix out explicitly |
| A joined part jumps away when moved (a fence falls apart) | A joined object keeps its first piece's origin; assigning `location` moves the mesh by it | Offset with `location +=`, then apply |
| Role-map shares are nonsense with a sky world | A linked sky texture overrides the flat world colour; lamps light the emissive roles | Fixed in `checks.py` (unlinks the sky, hides lamps, restores both) |
| A subject floats over terrain although "lowest z" checked out | Measured against z = 0, not the ground under it | `place_on_surface`; it reports the spread under the feet (flatten or pick a flatter spot above 5 cm) |
| Scattered objects grow through the subject | The scatter does not know where the subject stands | `scatter(..., clear=[(x, y, r)])`; count instances inside the zone |
| Edge wear lightens whole faces | Pointiness is per vertex; large faces interpolate it | `edge_wear` (Bevel-node normal mask, density independent); measure edge vs centre pixels |
| Physical sky washes the image out | Sky is in physical units | `sky_world` strength about 0.05, no extra sun lamp |
| Camera solve gives a 400 mm lens 50 m away | All points in one plane (near wheels only) | Add off-plane points (far tyre, mast top); fix the lens and compare rms |
| A position/normal pass reads 0 | Emission clamps negative colours | Encode v/(2R)+0.5 before emitting (`trace_paint` does) |
| Traced paint shows sky reflections and background as white | Raw colours include lighting; silhouettes differ | Palette classes, drop light classes on top faces, erode, exclude UI, small hole fill only |
| Dark asphalt or undertray renders mid-grey | Fresnel sky reflection at grazing angles | Specular IOR Level 0.1-0.15 on those materials |
| Inside of a cut shows the outer paint (livery in the cockpit) | The cutter had no material; cut faces took the body's | Assign the interior material to the cutter before `boolean(..., transfer_material=True)` |
| "Topology differs, disabling motion blur" | A live boolean re-evaluates per motion step | Apply booleans before rendering with motion blur |
| Colour-based pixel counts read 0% or the wrong part | AgX tone-maps flat colours, and PNGs are sRGB while materials are linear | Render masks with view transform Standard; convert expected colours to sRGB |
| An object on a smooth path is off its points; a loop starts mid-way | A NURBS curve runs inside its control points; a closed curve starts where it starts | More points or a POLY path for exact positions; check positions at frames |

## GUI review (Blender 4.0 on Xvfb)

```bash
bash scripts/gui/gui.sh start                         # Xvfb :99 + Blender
DISPLAY=:99 blender --factory-startup --python-expr \
  "import bpy; bpy.ops.import_scene.gltf(filepath='scene.glb')" &
bash scripts/gui/gui.sh click 798 715                 # dismiss the splash
bash scripts/gui/gui.sh key KP_1                      # front ortho (X horizontal)
bash scripts/gui/gui.sh shot review                   # then Read the PNG
```

Hover before clicking (Blender ignores a click that comes with the move). Number fields:
double-click, Ctrl+A, type, Enter. Menus accept typing. The default Cube, Camera and Light
come from `--factory-startup`, not from the model.

## Learning loop (required at the end of every use)

1. **Review the run.** List every time something broke, surprised you, or needed a second
   try, and every technique that worked well on first try in a new domain.
2. **Record each one** with the tool (never by hand):
   ```bash
   python3 scripts/add_lesson.py --project "<project>" --domain <domain> \
     --symptom "..." --cause "..." --fix "..." --evidence "<numbers, test, render>"
   ```
   Evidence is required: a measurement, a test result, or a before/after render. No evidence
   means it is not a lesson yet.
3. **Promote** what is confirmed (seen twice, or proven by a test): add a row to the mistakes
   table, a technique line, a library function (with a quick test), or a domain-file note.
   Re-record it with `--status promoted --promoted-to "<where>"`.
4. **Update the domain table** when a domain gets its first real project: give it its own
   reference file, like `vehicles.md`, built from what was proven.
5. **Keep project facts separate** (`--status project`): one project's numbers are not rules.
6. **Run the regression:** every file in `practice/`, `examples/` and the template must still pass
   QA after a library change.
   `for f in examples/*.py templates/*.py practice/*.py; do /root/.venvs/bpy/bin/python $f -- /tmp/regress; done`
7. **Add a worked example** when a project opens a new domain: a trimmed copy of its build in
   `examples/<domain>_<subject>.py`, using relative paths.
8. **Commit** the skill changes where the skill lives, with the lessons in the message.

## Reference files

- `scripts/`: `blendlib.py` (core), `checks.py`, `looks.py`, `export.py`, `animation.py`,
  `organic.py`, `environment.py`, `qa_mesh.py`, `compare.py`, `add_lesson.py`, `gui/gui.sh`.
- `references/lessons.md`: the journal; every use adds to it.
- `references/vehicles.md`: the vehicles domain, proven.
- `references/domains.md`: starting notes for every other domain, unverified.
- `references/modeling.md`, `references/materials-lighting.md`: general modelling and look notes.
- `references/bpy-api.md`: bpy 5.3 facts verified here, cross-version files, unverified 5.x notes.
- `references/practice-log.md`: the first project, round by round.
- `examples/`: worked builds: architecture house, products (nacelle, kart, boat), vehicle coaster,
  materials and light, export round trip, animation along a path, organic creature with
  terrain and scatter.
- `practice/`: the vehicles project's builds, round by round.
- `references/research.md`: sources, marked as opened or seen only in search snippets.
