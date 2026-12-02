# Practice log

Each entry: build, what changed, compare numbers, the lesson.

## 0. Pipeline smoke test (done)
- Sphere, plane, sun light, camera, Cycles CPU, 480x270, 32 samples.
- Result: render works headless in about 3 seconds. Pipeline confirmed.

## 1. Lofted body test (done)
- 5-section loft, bevel, Principled paint with coat, three-point light, grey floor.
- Bug found: a full loop plus a Mirror doubled the geometry and inverted the front cap (rendered black). Fix: no Mirror on a full loop. Recorded in modeling.md and bpy-api.md.
- Bug found: normals of the loft caps were inverted before `recalc_face_normals`. Fixed in blendlib.from_bmesh.

## 2. Roadster blockout, round 1 (done)
- File: `practice/roadster_blockout.py`. Real size: 4.2 m long, 1.4 m wide body (fenders not yet modeled), 0.77 m body height, cabin peak at about 1.0 m.
- Round 1 render looked like a bulbous pod. Cause: uniform cross-sections with no cabin peak. Fix: profile control points for half-width, bottom and top, with a cabin peak at 36% of the length and a long low hood. The result reads as a roadster.
- QA: 0 warnings after applying rotations in `blendlib.cylinder` and in the build.
- Round 2: removed the flat fender planks (they read as bars), moved the lamps onto the nose face at z 0.66, and made the grille thinner and inside the nose.
- Open problems, recorded for the next round:
  - No wheel arches yet. The body sits beside the wheels. Needs a boolean cut or a separate arch piece.
  - Grille still reads as a block. Needs a recess and a vertical bar pattern.
  - Windscreen is a flat slab. Needs curvature and a frame.
  - Silhouette is not compared with the reel yet. The reel frames use a different camera and background, so `compare.py` numbers would mean nothing until a matching camera and background are set up.

## 3. First GUI round: bevelled block in the real Blender UI (done)
- Ran Blender 4.0.2 with its real interface on a virtual display (Xvfb :99). Drove it with `scripts/gui/gui.sh`: clicks, typed values, key shortcuts, and screenshots I read back.
- Steps, all done in the UI: typed Scale 2.4 / 1.2 / 0.8 in Object properties, applied scale (Ctrl+A > Scale), added a Bevel modifier by searching "bevel" in Add Modifier, set Amount 0.02 m and Segments 3 by typing, rendered with F12 (EEVEE, about 9 seconds), and saved the render with Save As Image.
- Output: `out/gui/gui_bevel_block.png` in the work folder (not committed; it is a binary render).
- Lessons for the GUI path:
  - Blender ignores a click that arrives with the mouse move. Hover first, then click (`gui.sh click` now does this).
  - Double-click on a number field enters edit mode with the text selected. Use Ctrl+A, type, Enter.
  - The file browser path field did not take a double-click. Save to the default folder and move the file with a shell command, or use a single click on the path field.
  - Blender 4.0.2 (apt) is older than bpy 5.3 (pip). Scripted and GUI work do not share the same version, so check which version a script targets.

## 4. F1 chassis blockout (done, round 2)
- File: `practice/f1_chassis_blockout.py`. Monocoque (lofted from `mono_profile`), nose, sidepods, front wing on the nose (z 0.20), rear wing with endplates, four wheels with rims. QA: 0 warnings.
- Round 1 problem: the front wing sat on the ground, 0.3 m ahead of the nose. Fix: the nose now reaches x 2.75, and the wing sits at z 0.20.
- Still open: sidepods look like boxes; no halo or cockpit; the wheel rims are plain disks.

## 5. Morph: roadster to F1 (done, round 1)
- File: `practice/merge_morph.py`. This is the reel's idea. 27 stations, each a blend of a roadster loop and an F1 loop (same point count, so the indices match). The blend weight k is a smoothstep from t 0.25 to 0.85. Station x positions are blended too. Result: a continuous body from the tail to the nose, with the F1 wings and wheels attached. QA: 0 warnings. Final render: 256 samples, 34 s.
- GUI review found: a kink in the roof behind the cabin, and the body sits lower than the wheel tops. Those are the next fixes.
- Blender 4.0 cannot open .blend files saved by bpy 5.3 (header "BLENDER17-01", and a zstd-wrapped variant). Bridge: export GLB from bpy, then import it in the 4.0 GUI. The glTF importer needs numpy in the system Python (`apt install python3-numpy`).

## 6. Roadster, guide-mesh round (done)
- File: `practice/roadster_guide.py`. Guide: 7 stations x 12 points with Subdivision 2, hidden. Surface: 25 stations x 32 points, Subdivision 1, Shrinkwrap onto the guide, then bevel.
- Compared with the lofted roadster on the same camera (`scripts/compare.py`): silhouette IoU 0.97 at first, 0.955 after the nose changes. Mean abs diff 0.027 to 0.039.
- Round 1 problem: a fold at the nose. Cause: a large flat end cap on the surface wrapped onto a flat end cap on the guide. Tapering only the surface ends did not fix it. Tapering the guide ends too (end_taper 0.5 on both) removed the fold.
- Round 1 side effect: the grille stuck out of the rounder nose. Fix: move it back to x 1.84.
- GUI review found: the guide was still visible in the viewport and in the GLB export, because `hide_render` does not affect either. Fix: `hide_viewport = True` as well.
- Open: the chrome grille reads as a bar. The wheel arches are still missing. The surface is still a clay blockout.
- Helpers added and tested headless: `blendlib.shrinkwrap_to`, `blendlib.crease_edges`. Crease rendering not yet checked in the GUI.

## 7. Merge round 2: morph with guide and arches (tested, not adopted)
- File: `practice/merge_v2.py`. Tried the guide mesh on the morph body, then wheel arches with EXACT booleans, then F1 wings and wheels.
- Result: the guide shrank the morph. Subdivision on a coarse 9-station cage pulled the body inward, and Shrinkwrap carried that over. QA reported 657 zero-area faces and 7 non-manifold edges. The dense loft (27 x 32) keeps the shape. `USE_GUIDE = False` is now the default.
- Arches cut without errors, but they are not visible. The morph body is only about 0.7 m wide at the wheels, and the F1 wheels sit at 0.9 m, so the cut hits nothing. Arches need a body that is wide at the wheels.
- Lesson: a morph blends the shapes and loses the roadster's width. The reel's first frame shows the roadster body on the F1 chassis, not a blend.

## 8. Stacked merge (done)
- File: `practice/merge_stacked.py`. The roadster body (with windscreen, grille, lamps), raised by a gap, sits above the F1 chassis (monocoque, sidepods, wings, wheels). Each piece is a separate object, so QA stays per part.
- Gap 0.70 m reads as an exploded view. Gap 0.35 m reads as one car. The 0.35 m version is the current result. Final render: 256 samples.
- GUI check (Blender 4.0, via GLB): the scene loads, object names are correct, and the side view shows the stack. No hidden guide objects this time.
- Open: the roadster body still has no wheel arches. The chassis blocks the view of the body's underside. The sidepods are still boxes.

## 9. Roadster v3: SSK proportions and cycle fenders (done)
- File: `practice/roadster_v3.py`. Wheelbase 2.95 m (was 2.5 m), body 1.6 m wide (was 1.4 m), height peak 1.15 m. Source figures in `references/research.md`.
- Fenders: a ring over each wheel (outer minus inner cylinder, EXACT boolean), with the lower half cut away, then bevelled. These are separate standing fenders, not cuts in the body. QA: 0 warnings.
- The fenders read clearly in the render. The grille is still a block, the windscreen is small, and the sidepods and cockpit are not in this build.

## 10. F1 sidepods as lofts (done)
- `f1_chassis_blockout.py`: sidepods are lofts now, low and narrow at the inlet, tall at the rear, bevelled. They replace the boxes. QA: 0 warnings.
- The stacked merge (`merge_stacked.py`) uses the same sidepods. Final re-render at gap 0.35 m.
- Still open: the cockpit or halo, a shaped windscreen, and a grille that is not a bar.

## 11. Roadster v4: barred grille and curved windscreen (done)
- File: `practice/roadster_v4.py`, built on v3 (SSK proportions, cycle fenders).
- Grille: a dark recessed frame with six vertical chrome bars, placed at x 2.13 (just in front of the body's flat nose face). Before, it was buried at 2.02 and invisible.
- Windscreen: a thin glass panel bent with Simple Deform (BEND), applied. Angle 12 degrees. At 35 degrees it looked like a wedge.
- Found while building: `rb.build_details()` also creates the old grille and windscreen. They must be removed, or the old ones render too.
- Open: the cockpit and the F1 halo, and the sidepods of the stacked merge still need work.

## 12. F1 cockpit and halo (done)
- `f1_chassis_blockout.py`: cockpit opening cut with an EXACT boolean (a vertical cylinder stretched 1.9x along X), a helmet sphere in the seat, and a halo (torus stretched 1.35x along X, at z 0.86) with a front pillar. The cutter is hidden in viewport and render. QA: 0 warnings.

## 13. Final hero shot, matched to the reel (done)
- File: `practice/merge_final.py`. Complete roadster v4 stacked above the complete F1 car, as in the reel's first and last frames. Two looks from one script: `--look clay` (the reel's modelling stage) and `--look studio` (painted).
- Compared with the reel frame `f_014`, cropped to 4:5 and resized to 720x900. Mean abs diff by round:
  - 0.320: light clay, light floor, camera behind the car
  - 0.199: dark viewport-grey background, no floor, steep top-down camera (cars overlapped in frame)
  - 0.181: lower camera, dimmer lights
  - 0.171: darker clay (0.13), wider framing
- Silhouette IoU against the reel is not meaningful here: the reel frame has the caption text and Instagram buttons in it, which the silhouette counts as foreground.
- Final: gap 1.3 m, 256 samples, 1080x1350.
- GUI review (Blender 4.0 via GLB): profile reads as a classic roadster over a low F1 car. The cockpit cutter is hidden and was not exported.
- Gap to the reel, modelling: the reel's classic car has flowing pontoon fenders joined to the body, a tan interior, wire wheels, and many small parts. Its F1 is wider and lower, with detailed wings and floor. Those need more rounds; materials and camera are now close.
- Studio look (same script, `--look studio`): dark metallic roadster over a silver F1 with a red helmet, 256 samples. The glossy paint shows wavy reflections on the F1 body, which comes from the loft's low station count. A denser loft or a guide mesh would smooth them out. Final clay vs reel: mean abs diff 0.172.

## 14. Wavy reflections: diagnosed and fixed (done)
- Symptom: the glossy studio render showed waves along the F1 body. 48 stations x 32 points plus Subdivision did not remove them.
- Experiment (`/root/blender-skill-work/exp/wavy_test.py`, not committed): four monocoques side by side in glossy paint, A) bevel with harden normals, B) no bevel, C) bevel without harden, D) no smooth-by-angle. All four showed the same wave, so bevel and shading were not the cause.
- Cause: the profile curves. Per-segment smoothstep forces a zero slope at every control point. Each control point becomes a small plateau in width or height, and glossy paint shows it as a wave.
- Fix: `blendlib.smooth_curve`, a monotone cubic (PCHIP). The slope is continuous across control points, it flattens only at real peaks, and it does not overshoot. The same 4-variant test with PCHIP showed one clean highlight line.
- Applied to the F1 monocoque profile and the roadster profile. Regression: all 8 practice builds pass QA with 0 warnings.

## 15. Roadster v5: wire wheels (done)
- File: `practice/roadster_v5.py`. Tire is a torus (round vintage section). Rim is a thin torus, hub a short cylinder.
- Spokes: one spoke plus an Array modifier with an object offset. The offset object is an empty at the hub, rotated 360/24 degrees about the wheel axis. Two laced sets of 24 (48 spokes per wheel), the second offset half a step. Each set leans from the hub flange on one side to the rim on the other.
- Bug found: `Matrix.Shear('XZ', ...)` did not lean the spoke along Y (QA showed the spoke set only 9 mm deep). An explicit matrix with y += lean * z fixed it (59 mm deep).
- The object origin of the spoke stays on the axle, so rotating about it sweeps the spoke around the wheel. That is the condition that makes the Array rotation work.
- The hero scene (`merge_final.py`) now uses the wire wheels.
- Final hero frames with wire wheels: clay and studio, 256 samples. Clay vs reel: mean abs diff 0.172 (unchanged: the wheels are small in the frame).
- Remaining reflection unevenness on the F1 sits where the sidepods intersect the monocoque and around the cockpit cut, not on the open body (the isolated monocoque test is clean). Next fix: blend the sidepods into the body (one loft or a boolean union with a bevel), not two overlapping solids.

## 16. Final details: F1 cockpit (done)
- Cockpit cut with `material_mode = 'TRANSFER'` on the EXACT boolean: the cut walls take the cutter's dark interior material, not the body paint. (Checked: `material_mode` exists in bpy 5.3 with values INDEX and TRANSFER.)
- A close-up from above still showed part of the pocket floor in body paint. Fix: a dark seat-tub insert, slightly smaller than the opening, lining the floor and lower walls.
- Added: a padded rim (oval torus on the edge), a headrest, a helmet set low so only the top shows (it sat on top like a ball before), a visor (front band of a slightly larger sphere, cut with an INTERSECT boolean), and halo rear mounts (three-point mount like the real halo).
- Lesson: judge small parts from a close-up camera. The hero view hid both the white floor and the floating helmet.

## 17. Roadster v6: leather cockpit and running boards (done)
- File: `practice/roadster_v6.py`, with `build_roadster_v6()` returning parts by material role.
- Oval cockpit cut behind the windscreen (TRANSFER to tan leather), a leather tub liner, a bench seat, and a pleated seat back (one pleat plus an Array with a constant offset).
- The first seat back stuck out above the body line. Lowered and shortened it to sit in the tub, as in the reel.
- Running boards join the front and rear fenders at sill height.

## 18. Hero composition against the reel (done)
- `merge_final.py` uses roadster v6. The leather keeps its colour in the clay look, as the reel does.
- A higher camera showed the interior but made the cars overlap in frame again. Fix: set the classic car back in +Y (`--setback 1.4`), not only up. From the camera this separates the cars vertically, the way the reel does.
- Reel comparison, mean abs diff: 0.172 (before) -> 0.170 (setback) -> 0.163 (camera aimed between the cars, 58 mm). Silhouette IoU rose to 0.215, the highest so far.

## 19. Skill check: a new object built only from SKILL.md (done)
- Test object, never built before in this project: a jet-engine nacelle. Lofted body from `smooth_curve`, intake cut with `boolean(..., transfer_material=True)` and `hide_helper`, 18 fan blades from one blade plus `radial_array` about X.
- Result: it ran on the first try. QA 0 warnings, smooth glossy body, dark intake interior, correct fan.
- Gap found and added to the SKILL.md mistakes table: in the close-up, the intake lip and walls were faceted (32-point loops and a 32-vertex cutter). Use 64 points or bevel the cut edge for close-ups.
- Script kept outside the repo: `/root/blender-skill-work/exp/skill_test_nacelle.py`.

## 20. Roadster v7: pontoon fenders, headlamps, framed windscreen (done)
- File: `practice/roadster_v7.py`, with `build_roadster_v7()`.
- Pontoon fenders: ONE loft per side, a station every 3.5 cm. The underside is an arch just clear of each tyre (R + sqrt((R+clear)^2 - dx^2)), continuing down past the arch end so there is no step. The top is a PCHIP curve with a crown over each wheel and the running board between them. The inner edge is buried in the body. This replaced cycle fenders plus boards and made the car read as a 1930s roadster from the side.
- Headlamps: chrome buckets and glass lenses on stalks, placed from the fender crown curve. The v1 lamps had been buried since the v3 proportion change, and nobody noticed for five rounds. Plus a chrome front bumper.
- Windscreen: chrome frame (box minus box, same tilt and bend as the glass). Without a frame, glass against a dark world read as a dark plank.
- Reflection cards (`blendlib.reflection_card`): large emissive panels, invisible to the camera, so glossy paint and glass have something to reflect.

## 21. F1: integrated sidepods, real wheels, floor, curved wing (done)
- Sidepods are part of the monocoque's cross-section: low points on each loop are pushed out by a PCHIP width curve, fading above the sidepod's top edge. One surface, so no reflection seam. The separate sidepod lofts had intersected the tub.
- Wheels: a tyre ring (cylinder minus the rim opening), rounded shoulders, a recessed rim, 10 spokes per face (`radial_array`), a centre nut. A solid tyre cylinder hides any rim inside it.
- Floor plate: a thin loft, widest between the wheels. It gives the F1 its real silhouette from above.
- Front wing: elements curve up toward the tips with Simple Deform BEND.
- BUG FOUND: Simple Deform on an 8-vertex box only skews it. Nothing bends without vertices along the bend axis. The windscreen "bend" from v4 onward had never curved anything. Fix: `blendlib.densify` (Subdivision SIMPLE, applied) before every deform. The wing check now measures tips higher than the centre.
- Second wing lesson: tilting the flaps first and then bending about world X folded them like paper. Bend first, then tilt. Keep angles small (8 to 14 degrees).
- QA now skips rig helpers (anything hidden from render or camera: cards, cutters, guides) and lists them, so their deliberate rotation does not raise warnings.

## 22. Skill check 2: a go-kart from SKILL.md only (done)
- Used the new techniques: integrated side bulges in the loop, tyre rings with recessed spoked rims, a spoiler with `densify` + BEND + a measurement (tips 5 cm above the centre), reflection cards, glossy test.
- Ran on the first try: QA 0 warnings (cards skipped and listed), smooth gloss, rims visible.
- Gap found and added to the mistakes table: the spoiler floated with no struts. QA cannot catch that.
- Script kept outside the repo: `/root/blender-skill-work/exp/skill_test_kart.py`.

## 23. Sidepod blend dents (done)
- The final studio frame showed dents in the F1 reflections where the sidepod lobe met the tub. The weight fade was only 0.14 m tall, with 40 points per loop.
- Fix: a 0.26 m fade (top - 0.18 .. top + 0.08) and 56 points per loop. The gloss test shows one continuous reflection from the tub into the sidepod.
- Regression: all 9 older practice builds pass QA after the round 20-22 changes.
- Final frames after round 23: clay and studio hero, 256 samples. Clay vs reel: mean abs diff 0.164, silhouette IoU 0.212. GUI review (Blender 4.0, GLB, front ortho): the roadster profile shows the flowing fenders, the lamp on its stalk, the seat and the framed windscreen; the F1 shows the floor, wings and wheels; no helper objects in the export.

## 24. Detail pass, zone by zone (done)
- Cropped and enlarged the roadster and F1 regions of the reel's first frame, then listed what was there: hood ribs, hood-side louvres, sill vents, a door line, a split V windscreen, a cockpit roll, fog lamps, a lamp bar; for the F1, suspension wishbones, pushrods, a roll-hoop airbox, mirrors.
- New tools, each tested on its own before use: `strut` (end caps land exactly on the points; error 0.0), `surface_detail` (ribs followed a sphere's curvature over 15 cm), `tube_along`, `surface_points` (BVH NEAREST and DOWN), `detail_strips`.
- Bugs found:
  - The first ribs and louvres were thin boxes. Shrinkwrap put both faces on the surface, the sides collapsed, and QA showed 442 zero-area faces. The render showed broken fragments along the sill. Fix: planes, one face each (`detail_strips`).
  - The front pushrod's inner end sat above the nose top and poked out. Fix: clamp to `mono_profile(x)` height minus 6 cm.
  - A strut "length" check failed because it compared the bounding-box height. The real check (end-cap distance to the target points) passed. Measure the right quantity.
  - The sidepod front taper over 0.95 m left a bump in the gloss; 1.3 m removed it.
- File: `practice/roadster_v8.py` (`build_roadster_v8()`), plus `suspension()`, `airbox()`, `mirrors()` and `f1_details()` in `f1_chassis_blockout.py`. The hero scene uses both.

## 25. Skill check 3: a speedboat with the detail tools (done)
- Used only SKILL.md: a lofted hull, a chrome rail (`surface_points` DOWN + closed `tube_along`) with `strut` posts, side vents (`detail_strips` + `surface_detail`), and a waterline groove (`surface_points` NEAREST, sunk, + `tube_along`).
- Bug found in the library: a post shot 3 m into the sky. When a DOWN ray missed the hull, `surface_points` silently returned the input point. Fix: `on_miss='raise'` by default (it names the missed indices) or `'skip'`. With skip, the posts sit on the deck. QA 0 warnings.
- Added to the mistakes table.

## 26. The reel's final frame, 1:1 (practice/f1_w14.py)
- Target: the Mercedes F1 car on the pit straight (reel end, frame e_015), not the clay merge.
- Camera solved from the near tyres' red bands plus the far rear tyre (50 mm, rms 5.8 px).
- Body heights back-projected from the frame: the artist's car is about 15 % taller over the
  wheels than the 2022 rules (T-cam 1.21 m). Profiles follow the frame.
- Livery traced through position passes into side/top images, then redrawn as vectors.
- Pit straight from measured rows: wall 1.18 m at y 8, fence 1.5 m, building at y 22.
- Compare on the car box (0,700)-(1080,1290): 0.232 (first livery) -> 0.118 (ground and
  background calibrated) -> 0.125 after detail rounds (sharper details shift pixels; judged
  by zoomed zone stacks, not only the number).
