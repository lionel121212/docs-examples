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

## Stylised game props (practiced once: KickZoo map decorations, 2026-12-02)
Nine toy-look props for a Roblox game (`examples/props_stylized_decor.py`): oak, pine, bush,
rocks, flower patch, mushrooms, fence, sign, arched bridge.
- VERIFIED: one flat colour per role, each role joined into ONE mesh; in the engine each
  mesh becomes a part coloured from a table (no textures needed). Export FBX per prop plus
  a layout table (centre and size per role, engine axes and units).
- VERIFIED: canopies and bushes as `organic.blob` clusters, then `organic.fuse` (voxel
  0.03 to 0.035, decimate to 6k to 10k tris). Separate blobs looked faceted.
- VERIFIED: tree trunks as a loft of rings with a PCHIP radius, bark ridges (radius x
  (1 + 0.05 sin 7th)) and root lobes (abs(cos 2.5th) ** 1.5) that fade out by 0.75 m. Start the
  trunk underground; a flare at z = 0 fused into thin fins.
- VERIFIED: pine tiers and mushroom caps as a lathe whose radius depends on the angle too
  (scalloped rims: 1 + 0.09 sin 9th). Poles merged, smooth shading, no subdivision needed.
- VERIFIED: rocks: noisy icosphere (subdiv 2), flat bottom, Decimate DISSOLVE 14 deg,
  bevel 12% + subsurf 1. Convex hull + chamfer read as boxes. Moss: blob cushions dropped
  with `surface_points(mode='DOWN')`, fused. Faces cut by normal gave ragged slabs.
- VERIFIED: wood (fences, signs, bridges) as boxes with a rounded bevel (2 to 3.5 cm,
  3 to 4 segments, applied) and nails; slight random tilt per plank. Bridge: planks on an
  arch (cos profile), side beams and handrails with `sweep_profile`.
- Budget per mesh: Roblox allows 20k tris; measure per role and fail the build above it.
- Look: AgX "Punchy" with `sky_world` + a sun lamp gives bright toy colours; a large
  green ground plane shows contact shadows.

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

## Organic forms, characters, sculpting (practiced once: a creature, 2026-12-01)
- VERIFIED: a skeleton of points and edges -> Skin modifier -> Subdivision gives a smooth body
  (`organic.skin_body`). Radii per vertex set the thickness; mark a root vertex.
- Seen: a crease where many edges meet at one vertex (the chest). Untested fix: more
  vertices along the spine, or larger radii at the junction.
- Headless bpy has no brush strokes. Sculpting needs the GUI; untested.
- Rigs (armature, weights) for character animation: untested.

## Animation (practiced once; build it ONLY when the user asks)
- VERIFIED: `animation.animate_along_path` moves any object along any curve (Follow Path,
  fixed location, offset_factor keyed 0 -> 1), facing along the path; measured on a loop:
  radius 2.86 to 2.87 for 3.0 requested (NURBS runs inside its points), tangent alignment ok.
- VERIFIED: bpy 5.3 `Action` has no `fcurves`. Insert keys with `keyframe_insert`, and set the
  interpolation of new keys in the preferences first (`animation.keyframe`).
- VERIFIED: `render_animation` writes PNG frames and an MP4 with ffmpeg.
- A closed smooth path does not start at its first point; check positions at frames.

## Environments and terrain (practiced once: terrain + scatter, 2026-12-01)
- VERIFIED: `environment.terrain` (grid + Displace by a Clouds texture, global coords).
- VERIFIED: `environment.scatter` builds a Geometry Nodes tree from Python (Distribute Points on
  Faces, Instance on Points, Object Info, Random Value; `node_group.interface` sockets).
  Density 0.15 on 900 m2 gave 149 rocks (about 135 expected).
- VERIFIED: `clear=[(x, y, r)]` keeps zones free (0 rocks within 1.2 m of the subject).
- Place subjects with `place_on_surface`; on hills, pick a spot where the spread under the
  feet is small (8 candidate spots: best 2.4 cm).
- Sky: `looks.sky_world` (types SINGLE_SCATTERING, MULTIPLE_SCATTERING, PREETHAM,
  HOSEK_WILKIE in 5.3), strength about 0.05.

## Effects and simulation (not practiced)
- Particles, cloth, fluids, rigid bodies need baking. Bake headless with the matching
  `bpy.ops.ptcache` or `bpy.ops.fluid` operators; check the cache directory exists and is
  writable. Keep frame ranges short until it works.
