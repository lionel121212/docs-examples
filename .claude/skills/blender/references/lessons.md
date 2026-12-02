# Lessons journal

Every use of the blender skill ends by adding what it learned here (see "Learning loop" in
SKILL.md). Write entries with `scripts/add_lesson.py`, not by hand, so they keep one format.

Status values:
- `candidate`: seen once. Keep it here until it is confirmed.
- `promoted`: confirmed (seen twice, or proven by a test), and moved into SKILL.md (mistakes
  table, techniques, or a library function) or into a domain file. Note where.
- `project`: true only for that project (its numbers, its reference). Not promoted.

The first project (classic roadster over an F1 car, 25 rounds) is recorded in full in
`practice-log.md`; its lessons are already promoted into SKILL.md and `vehicles.md`.

---

<!-- add_lesson.py appends entries below this line -->

### 2026-12-01 | house-test | architecture | Door cut into the third window
- symptom: Door cut into the third window
- cause: Each opening placed by its own formula; nothing checked they could not overlap
- fix: Lay out related openings together (windows left, door right, clear gap) and assert the door fits
- evidence: Front-wall volume 4.256 m3 vs expected 4.105 m3 = 0.6 m2 overlap (0.5 x 1.2 m); after the fix the volume check passes
- status: promoted (promoted to: SKILL.md mistakes table (parts placed independently collide))

### 2026-12-01 | house-test | rendering | Black strip where the top step met the slab
- symptom: Black strip where the top step met the slab
- cause: Overlapping coplanar top faces (step on top of the slab edge at the same height)
- fix: Butt parts edge to edge (steps start at the slab edge) or offset one by 1-2 mm
- evidence: Door close-up showed the strip; gone after the change, same camera
- status: promoted (promoted to: SKILL.md mistakes table (coplanar overlap))

### 2026-12-01 | house-test | architecture | Whole house floated 0.31 m above the ground
- symptom: Whole house floated 0.31 m above the ground
- cause: Floor raised for steps but the slab was only 0.2 m thick; the hero shot's shadow hid the gap
- fix: Plinth from the ground up to the floor height; measure the lowest z of the base
- evidence: Measured lowest z 0.31 m before; measure() passes after
- status: promoted (promoted to: SKILL.md mistakes table (model floats above ground))

### 2026-12-01 | house-test | architecture | Unverified architecture notes tested on a first project
- symptom: Unverified architecture notes tested on a first project
- cause: domains.md notes were general knowledge
- fix: Held: walls as metric boxes, openings by boolean with hide_helper, Array of one cutter for a window row, frames as box minus box, steps as an Array of one step. Correction: steps run outward from the door, so offset (0, -run, -rise), not X and Z
- evidence: house-test build: QA 0 warnings, measure() PASS (wall volume, plinth on ground, steps centred on the door)
- status: promoted (promoted to: references/domains.md architecture section)

### 2026-12-01 | house-test | general | Stairs looked shifted left of the door in the hero render
- symptom: Stairs looked shifted left of the door in the hero render
- cause: Perspective
- fix: Measured the centres instead of trusting the eye: aligned within 0.01 m
- evidence: measure() check on steps centre vs door x passed
- status: candidate

### 2026-12-01 | skill-upgrade-2026-12 | rendering | Role-map pixel shares read 0%, then wheels 92%
- symptom: Role-map pixel shares read 0%, then wheels 92%
- cause: AgX tone-maps flat emission colours; saved PNGs are sRGB while material colours are linear
- fix: Render masks with view transform Standard and compare against sRGB-converted colours
- evidence: Coaster role map: 0% for all roles -> wheels 92.6% -> plausible body 55.9%, seats 25.9%, metal 13.3%
- status: promoted (promoted to: SKILL.md mistakes table; checks.py)

### 2026-12-01 | skill-upgrade-2026-12 | materials | Edge wear lightened the whole face
- symptom: Edge wear lightened the whole face
- cause: Pointiness is per vertex; on large faces it is interpolated across the face
- fix: Bevel-node normal vs true normal mask (density independent)
- evidence: Face centre (36,72,118) -> (101,114,139) with pointiness; with the bevel mask the centre is unchanged and 820 changed pixels lie only on the cube outline
- status: promoted (promoted to: SKILL.md mistakes table; looks.edge_wear)

### 2026-12-01 | skill-upgrade-2026-12 | lighting | Physical sky washed the image out
- symptom: Physical sky washed the image out
- cause: Sky texture is in physical units
- fix: sky_world strength 0.05, no extra sun lamp
- evidence: Mean brightness 0.72 at 0.15 (washed), 0.55 at 0.05 (balanced)
- status: promoted (promoted to: SKILL.md mistakes table; looks.sky_world default)

### 2026-12-01 | skill-upgrade-2026-12 | environments | Creature floated 0.78 m over terrain though lowest z measured 0.03
- symptom: Creature floated 0.78 m over terrain though lowest z measured 0.03
- cause: Measured against z = 0, not the ground under it
- fix: place_on_surface (ground height under the feet, reports the spread); choose a flatter spot
- evidence: Gap 0.779 m closed; flattest of 8 spots spread 0.024 m; shadow meets the paws in the render
- status: promoted (promoted to: SKILL.md mistakes table; blendlib.place_on_surface)

### 2026-12-01 | skill-upgrade-2026-12 | environments | A scattered rock grew through the creature
- symptom: A scattered rock grew through the creature
- cause: Scatter placed points where the subject stands
- fix: scatter(..., clear=[(x, y, r)]) deletes points in the zone
- evidence: Rocks within 1.2 m of the subject: 0 of 147
- status: promoted (promoted to: SKILL.md mistakes table; environment.scatter)

### 2026-12-01 | skill-upgrade-2026-12 | animation | Object on a smooth loop ran at radius 2.87 instead of 3.0 and started 
- symptom: Object on a smooth loop ran at radius 2.87 instead of 3.0 and started mid-loop
- cause: A NURBS curve runs inside its control points; a closed curve has its own start
- fix: More points or a POLY path for exact positions; check positions at frames
- evidence: Positions measured at frames 1, 7, 13, 19: radius 2.86-2.87, tangent alignment ok
- status: promoted (promoted to: SKILL.md mistakes table; domains.md animation)

### 2026-12-01 | skill-upgrade-2026-12 | general | With vs without the skill, same coaster brief, one pass each
- symptom: With vs without the skill, same coaster brief, one pass each
- cause: Comparison run
- fix: Keep as a benchmark: re-run both after big skill changes
- evidence: Without: boxes, a sphere nose, seats on a closed lid, a straight bar through the seats, car wheels. With: one lofted body and nose, opening with dark interior, U bars, measured road/guide/upstop wheels, studio light
- status: project

### 2026-12-01 | f1-reel-match | vehicles | Camera solved from the near wheels alone came out as a 400 mm lens 50 
- symptom: Camera solved from the near wheels alone came out as a 400 mm lens 50 m away
- cause: All near-wheel points lie in one plane: depth and focal length are not constrained
- fix: Add an off-plane point (the far rear tyre's band) - camera_match then converged to 50 mm, rms 5.8 px
- evidence: rms 2.5 px but lens 400 (degenerate) vs 5.8 px lens 50 with the far tyre; overlay matched wheels and body
- status: promoted (promoted to: SKILL.md: match a reference frame)

### 2026-12-01 | f1-reel-match | vehicles | Body heights from the 2022 rules sat 0.15-0.25 m below the reference s
- symptom: Body heights from the 2022 rules sat 0.15-0.25 m below the reference silhouette
- cause: The reference artist's model is taller over the wheels than the rules (T-cam back-projects to 1.21 m, rules about 1.0 m)
- fix: When the goal is a frame, read heights off the frame with camera_match.backproject and model to them
- evidence: Overlay before/after: top outline gap 40 px -> under 8 px; IoU 0.50 -> 0.90
- status: promoted (promoted to: SKILL.md: match a reference frame)

### 2026-12-01 | f1-reel-match | materials | Position pass rendered all zeros
- symptom: Position pass rendered all zeros
- cause: Cycles emission clamps negative colours
- fix: Encode positions as v/(2R)+0.5 before emitting; decode after (trace_paint does this)
- evidence: Test cube: emitted y=-1 read back as 0; encoded pass decoded to the right coordinates
- status: promoted (promoted to: SKILL.md mistakes table; scripts/trace_paint.py)

### 2026-12-01 | f1-reel-match | materials | Traced livery copied sky reflections and the wall behind the car as wh
- symptom: Traced livery copied sky reflections and the wall behind the car as white paint
- cause: Raw reference colours include lighting; silhouettes differ at the edges
- fix: Classify each pixel into a palette, drop light classes on up-facing surfaces, erode the mask, exclude UI boxes, fill only small holes; then redraw key shapes as vectors at the traced positions
- evidence: Streaks and blotches gone in body_side.png; compare 0.232 -> 0.13 with clean shapes
- status: promoted (promoted to: scripts/trace_paint.py; SKILL.md)

### 2026-12-01 | f1-reel-match | lighting | Dark asphalt and a black floor rendered mid-grey (139 vs 63 in the ref
- symptom: Dark asphalt and a black floor rendered mid-grey (139 vs 63 in the reference)
- cause: Fresnel reflection of a bright sky at grazing angles, even on dark rough materials
- fix: Lower Specular IOR Level (0.1-0.15) on ground and undertray materials
- evidence: Asphalt region 139 -> 119 -> matched band; compare 0.131 -> 0.118
- status: promoted (promoted to: SKILL.md mistakes table)

### 2026-12-01 | f1-reel-match | animation | Cycles warned 'Topology differs, disabling motion blur for object Body
- symptom: Cycles warned 'Topology differs, disabling motion blur for object Body'
- cause: A live boolean modifier re-evaluates per motion step
- fix: Apply booleans (apply_all_modifiers) before motion blur
- evidence: Warning gone after applying
- status: promoted (promoted to: SKILL.md mistakes table)

### 2026-12-01 | f1-reel-match | lighting | Tracking shot: car must be sharp, background smeared
- symptom: Tracking shot: car must be sharp, background smeared
- cause: Motion blur needs relative motion
- fix: Parent car and camera to one moving empty (rig_motion), spin wheels at v/r, keep scenery static, shutter 0.5
- evidence: Background smear 0.42 m at 20 m/s as in the reference; car sharp
- status: promoted (promoted to: SKILL.md: match a reference frame)

### 2026-12-01 | f1-reel-match | general | Hard to see which parts of a model differ from a reference photo
- symptom: Hard to see which parts of a model differ from a reference photo
- cause: Side-by-side images hide small offsets
- fix: Overlay: render with a transparent film at the matched camera, draw the alpha outline on the reference; plus a block error grid (errgrid)
- evidence: Overlay showed the engine cover 0.15 m low and the rear wing 0.2 m back; both fixed
- status: promoted (promoted to: SKILL.md: match a reference frame)

### 2026-12-02 | f1-reel-match | vehicles | Front wing read as a black block below the nose in the matched frame
- symptom: Front wing read as a black block below the nose in the matched frame
- cause: Wing and endplate built at rule heights (endplate from 0.04 m); the artist's wing sits higher and thinner
- fix: Check each zone with the outline overlay and move parts until the outline sits on the reference (wing raised about 0.1 m, endplate 0.19-0.28 m)
- evidence: Overlay: wing outline 65 px (zoomed) below the reference plate before, on it after
- status: promoted (promoted to: SKILL.md: match a reference frame (overlay per zone))

### 2026-12-02 | f1-reel-match | materials | Cockpit interior showed teal livery paint
- symptom: Cockpit interior showed teal livery paint
- cause: Boolean cut faces took the body's projected livery (transfer_material with an unmaterialled cutter)
- fix: Give the cutter its own interior material before the boolean (cut faces get it via transfer_material)
- evidence: Close-up: teal walls inside the cockpit before, black after
- status: promoted (promoted to: SKILL.md mistakes table)

### 2026-12-02 | f1-reel-match | vehicles | Halo looked like a cage / wire frame
- symptom: Halo looked like a cage / wire frame
- cause: A round tube with vertical rear legs and a squared front; the real part is a wide flat band sweeping back and down
- fix: sweep_profile with a rounded-rect section along a quarter-ellipse plan and swept-back legs; place from backprojected points
- evidence: Cockpit zone stack: shape matches the reference band; close-up shows a smooth wishbone
- status: promoted (promoted to: blendlib.sweep_profile, rounded_rect; SKILL.md library)

### 2026-12-02 | f1-highway | animation | First frame of a moving shot had no motion blur
- symptom: First frame of a moving shot had no motion blur
- cause: Keys started at frame 1; motion blur samples half a frame before, where the extrapolation is constant
- fix: Key moving objects one frame outside the shot (frame 0 and N+1), linear
- evidence: Test frame 1: road streaks absent before, present after
- status: promoted (promoted to: SKILL.md: Animation section)

### 2026-12-02 | f1-highway | animation | QA warned 'unapplied rotation' on spinning wheels
- symptom: QA warned 'unapplied rotation' on spinning wheels
- cause: The rotation is the animation, not a modelling leftover
- fix: qa_mesh skips the rotation check on objects with an action
- evidence: 8 warnings -> 0 on the highway scene
- status: promoted (promoted to: scripts/qa_mesh.py)

### 2026-12-02 | f1-highway | animation | Video needed sound but no audio assets exist
- symptom: Video needed sound but no audio assets exist
- cause: Headless container, no sample library
- fix: sound.py: synthesize an engine from an rpm curve (firing frequency harmonics, soft clip, combustion noise, wind), write WAV, mux with ffmpeg AAC
- evidence: FFT peak 565 Hz = expected firing frequency 565 Hz at 11,300 rpm (6 cyl)
- status: promoted (promoted to: scripts/sound.py; SKILL.md library table)

### 2026-12-02 | kickzoo-decor | organic | Cartoon tree canopy and bush looked faceted, with creases at blob join
- symptom: Cartoon tree canopy and bush looked faceted, with creases at blob joins
- cause: Separate icosphere blobs (320 tris each) with noise: low resolution at the silhouette, hard intersections between blobs
- fix: organic.fuse: join the blobs, voxel remesh (soft fillets, no insides), light smooth, decimate to a triangle budget
- evidence: Oak hero round 1 vs round 2: facets gone; glossy test clean; canopy 10k tris within Roblox 20k per mesh
- status: promoted (promoted to: scripts/organic.py fuse/blob; SKILL.md library table + techniques)

### 2026-12-02 | kickzoo-decor | organic | Tree root flare rendered as thin flat fins with a jagged edge at the g
- symptom: Tree root flare rendered as thin flat fins with a jagged edge at the ground
- cause: Steep radius flare plus root lobes right at z=0; voxel fuse + smooth thinned the bottom ring into a skirt
- fix: Start the trunk 0.35 m underground with the ground radius, gentle flare profile, rounded lobes abs(cos)^1.5; clamp the bottom at -5 cm
- evidence: Roots close-up: fins before, round foot after (check_view_roots)
- status: promoted (promoted to: references/domains.md (stylised game props))

### 2026-12-02 | kickzoo-decor | environments | Rocks read as boxes; a moss cap from solidified upward faces looked li
- symptom: Rocks read as boxes; a moss cap from solidified upward faces looked like a slab with a jagged rim
- cause: Convex hull + chamfer keeps big flat sides; cutting faces by normal gives a ragged outline
- fix: Rock: noisy icosphere (subdiv 2), flat bottom, Decimate DISSOLVE 14 deg for big facets, bevel + subsurf 1. Moss: blob cushions dropped onto the top with surface_points(mode=DOWN), fused
- evidence: Rocks hero round 1 vs 3: soft faceted stones, moss pads read as moss
- status: promoted (promoted to: references/domains.md (stylised game props))

### 2026-12-02 | kickzoo-decor | general | In a lineup render the fence and sign fell apart: posts, rails and nai
- symptom: In a lineup render the fence and sign fell apart: posts, rails and nails apart
- cause: Moved a joined object by assigning location; a joined object keeps the origin of its first piece, so assigning moved the mesh by that origin
- fix: Offset with o.location += offset, then apply the location
- evidence: Lineup render: broken fence/sign before, intact after
- status: promoted (promoted to: SKILL.md mistakes table)

### 2026-12-02 | kickzoo-decor | rendering | run_checks role map gave nonsense visual weights (bush berries 77%)
- symptom: run_checks role map gave nonsense visual weights (bush berries 77%)
- cause: Scene used looks.sky_world: the sky texture is linked into the Background colour, so _world_color's flat colour was ignored, and the sun lamp put highlights on the emissive role colours
- fix: checks._world_color unlinks the Background input and hides lamps; _world_restore puts both back
- evidence: Bush shares 77% berries -> 91% leaf / 9% berries; rocks 76/14/9
- status: promoted (promoted to: scripts/checks.py)
