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
