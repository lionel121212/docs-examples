# Domains not yet practiced: starting notes

Status of everything in this file: **UNVERIFIED**. These are starting points from general
Blender knowledge, not results from a project. The first project in a domain must test each
note it relies on, then record what held and what did not with `scripts/add_lesson.py`
(see "Learning loop" in SKILL.md). When a domain has been practiced, give it its own file
like `vehicles.md` and update the domain table in SKILL.md.

The general rules in SKILL.md (meters, QA, measure, glossy test, close-ups, compare, GUI
review, PCHIP profiles, densify before deforms, planes for surface detail) apply everywhere.

## Products and props (partly practiced)
Three skill checks touched this: a jet nacelle, a go-kart, a speedboat (log rounds 19, 22, 25).
- Real dimensions from the product's spec. Lofts with `smooth_curve` for bottles, handles,
  housings; `radial_array` for knurling, vents, bolt circles.
- Small bevels (0.5 to 2 mm) on every hard edge: perfectly sharp edges read as CG.
- Labels and decals: a plane stuck on with `surface_detail` (thickness 0) and an image
  texture. Image textures were not tested here.
- Studio: a seamless backdrop (a plane bent with a large-radius curve), `reflection_card`s.

## Architecture and interiors (practiced once: a small house, lessons journal 2026-12-01)
- VERIFIED: walls as boxes in meters (0.25 m thick, storey 2.9 m). Openings by boolean with
  the cutter hidden (`hide_helper`); a whole window row from ONE cutter with an Array.
- VERIFIED: window frames as box minus box, arrayed like the openings; glass as a thin box.
- VERIFIED, corrected: stairs as an Array of one step, offset (0, -run, -rise): outward from
  the door and down, not "X and Z". Start the first step at the plinth edge (no coplanar overlap).
- VERIFIED: a plinth from the ground up to the floor height; measure the lowest z.
- Lay out openings together (windows, door) and assert they fit; check the wall's volume
  against the expected openings (bmesh `calc_volume`).
- Interiors need light that bounces: raise Cycles max bounces, use area lights in windows
  ("portals"). Expect noise; denoise on. Check render times with a preview first.

## Organic forms, characters, sculpting (not practiced)
- Headless bpy has no brush strokes. Options to test: subdivision modelling from a low-poly
  cage (quads, then Subdivision 2 to 3); the Skin modifier on a vertex skeleton for limbs;
  metaballs for blobby forms; displacement from a texture for surface detail.
- Real sculpting needs the GUI. With the GUI driver, test whether brush strokes by `xdotool`
  drags are controllable before planning around them.
- Characters need a rig before animation: armature, bone heads/tails, automatic weights.
  None of this has been tested here.

## Animation (not practiced)
- Keyframes: `obj.location = ...; obj.keyframe_insert("location", frame=f)`.
- Blender 5.0 changed the Action API (search snippets say `Action.fcurves` was removed in
  favour of layered actions). Reading or editing F-curves from Python must be tested in
  bpy 5.3 before use; `keyframe_insert` is the safer path.
- Render frames with `scene.frame_start`, `frame_end` and `bpy.ops.render.render(animation=True)`
  into an image sequence; assemble with `ffmpeg`. Test a 10-frame preview first.

## Environments and terrain (not practiced)
- Terrain: a subdivided plane with a Displace modifier and a noise texture; check the scale
  in meters.
- Scatter (rocks, trees): Geometry Nodes "Distribute Points on Faces" + "Instance on Points".
  Building node trees from Python works through `node_group.nodes.new(...)`; verify socket
  names in bpy 5.3 before relying on them.
- Sky: no HDRI files are available offline here; use the world colour or the Sky Texture
  node (test which sky types exist in 5.3).

## Effects and simulation (not practiced)
- Particles, cloth, fluids, rigid bodies need baking. Bake headless with the matching
  `bpy.ops.ptcache` or `bpy.ops.fluid` operators; check the cache directory exists and is
  writable. Keep frame ranges short until it works.
