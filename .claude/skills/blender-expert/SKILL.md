---
name: blender-expert
description: Expert Blender work through headless bpy scripts. Use for hard-surface and vehicle modeling, lofted bodies, booleans and bevels, Principled materials, studio lighting, Cycles renders, and checking a render against a reference image. Trigger on Blender, .blend, bpy, modeling, render, or a request to make or match a 3D model.
---

# Blender expert

Build Blender scenes as scripts, run them headless, render, check, and iterate.
Every result is a `.py` file that can be rerun. Nothing is done by hand in the GUI.

## Setup

The runtime is not in the repo. In a fresh container, recreate it:

```
python3 -m venv /root/.venvs/bpy
/root/.venvs/bpy/bin/pip download bpy==5.3.0 --no-deps -d /tmp/bpy-wheel   # wheel is cp313: needs Python 3.13
/root/.venvs/bpy/bin/pip install /tmp/bpy-wheel/bpy-5.3.0-cp313-cp313-manylinux_2_28_x86_64.whl numpy pillow
```

- Runtime: `/root/.venvs/bpy/bin/python` (bpy 5.3.0, Python 3.13, Pillow, numpy).
- Helpers: `scripts/blendlib.py` (scene, primitives, lofts, modifiers, materials, lights, camera, render).
- QA: `scripts/qa_mesh.py` (scale, n-gons, non-manifold edges, loose geometry).
- Compare: `scripts/compare.py RENDER REF OUT.png` (side by side, plus diff and silhouette IoU).
- Run a build: `/root/.venvs/bpy/bin/python path/to/build.py -- arg1 arg2`
  (use `sys.argv[sys.argv.index("--")+1]` for args).
- Renders: Cycles CPU only. There is no GPU and no display. Use `set_render(preview=True)` while iterating (16 samples) and the final settings for the deliverable.

## Working in the real Blender UI (hybrid)

Blender 4.0.2 from apt runs on a virtual display, so you can work in its real interface.

- `scripts/gui/gui.sh start` starts Xvfb (:99) and Blender with `--factory-startup`.
- `gui.sh shot NAME` captures the screen. Read the PNG to see the state.
- `gui.sh click X Y`, `dclick`, `rclick`, `drag`, `scroll`, `key KEYS`, `type TEXT` act on it.
- Hover first, then click. Blender ignores a click that comes with the mouse move.
- Use the GUI for work that needs judgment (choosing a bevel, checking proportions, sculpting). Use bpy scripts for exact repeatable numbers and for batch steps. A good result usually uses both.
- Every GUI step needs a screenshot check before the next one.

## The loop (do not skip steps)

1. **Reference first.** Write down the target in numbers: real-world length, width, height, wheelbase, track, and the key proportions. Extract reference frames and look at them before modeling. The only reference we have is the reel in `/tmp/claude-0/-home-user-docs-examples/f13d1be3-1b99-55fb-985c-bf7d2c960039/scratchpad/frames/`. Its frames are 720 px and show finished renders, not modeling steps.
2. **Blockout in meters.** For vehicle bodies, prefer a guide mesh with Shrinkwrap (`blendlib.shrinkwrap_to`) over freehand lofts once the silhouette is right. Build big masses first (boxes, lofts, cylinders). Check proportions from three orthographic views before any detail.
3. **Topology.** Hard surfaces get clean quads, supporting edge loops at every crease, and a bevel instead of hand-made chamfers. Keep n-gons on flat, unsubdivided faces only.
4. **Non-destructive stack.** Mirror, then Bevel, then Weighted Normal or harden normals, then Subdivision last. Apply modifiers only when the stack is final.
5. **QA.** Run `qa_mesh.report(...)`. Fix every WARN before rendering.
6. **Materials and light.** Two or three paint materials plus rubber, glass, and chrome. Three-point light plus a dark world. Use a 50–85 mm lens for the hero shot.
7. **Render and compare.** Render a preview, run `compare.py` against the reference frame, look at the image, and fix what is visibly wrong. Record the numbers each round.
8. **Save.** Keep the `.py` build, the `.blend`, and the final PNG together in one folder.

Stop only when the render looks right at the reel's framing and the QA report is clean. If a round does not improve the render, say so and try a different fix.

## Expert defaults

- Scale: 1 Blender unit = 1 m. Model a car at real size (a roadster is about 4.2 m long, 1.8 m wide, 1.2 m high; an F1 car is about 5.6 m long, 2.0 m wide, 0.95 m high).
- Apply scale before modifiers and bevels. Unapplied scale breaks bevel widths.
- Mirror needs half the geometry on the mirror plane. A full loop mirrored doubles up and produces inverted faces. Loft a full loop without a mirror, or loft half and mirror.
- Bevel only sharp edges (limit by angle, about 30 degrees). Use a bevel width of 2–5 mm on a car, and 3 segments.
- Shade smooth with auto-smooth by angle (about 30 degrees), keeping sharp edges. Caps and panel gaps stay flat.
- Booleans: EXACT solver, always apply right after the cut, and clean up with a Weld pass.
- Glass: transmission 1.0, roughness 0.02, IOR 1.5. Chrome: metallic 1, roughness 0.1. Paint: metallic 0.6–0.9, roughness 0.2–0.35, clearcoat 1.0.
- Lights: key about 800 W, fill about 200 W, rim about 600 W, sized 2–4 m, aimed at the subject.
- Camera: focal length 35–85 mm, not 50 mm by default. Use depth of field only when it serves the shot.
- Color management: AgX (Blender's default view). Do not use Filmic on new work.

## Reference files

- `references/modeling.md`: hard-surface and vehicle modeling, lofts, booleans, bevels, topology.
- `references/materials-lighting.md`: Principled values, studio lighting, render settings, composition.
- `references/bpy-api.md`: bpy 5.x gotchas and what was verified in this environment.
- `references/practice-log.md`: what each practice build taught, with the compare numbers.
- `references/research.md`: sources, and which were opened versus seen only in search snippets.

Headless rules: render with Cycles CPU in `blender -b` or bpy. Eevee needs OpenGL, so it fails headless. Wrap in `xvfb-run` only when Blender insists on a display. Use the GUI for review and manual fixes only.

5.x API facts are not verified yet (the official docs were blocked). Check every name by running it before relying on it.

## Practice builds

Live in `practice/`. Each is a `.py` that builds one scene and renders it into the same folder:

- `practice/roadster_blockout.py`: classic roadster body, lofted from cross-sections.
- `practice/f1_chassis_blockout.py`: open-wheel F1 chassis, wings, and wheels.
- `practice/merge_hero.py`: the reel's idea, a roadster body over an F1 chassis, in grey clay then a studio render.

Rules for practice: no shortcut that skips the QA or compare steps, and every build records what changed in `references/practice-log.md`.

## Practice builds, latest
- `practice/roadster_v3.py`: SSK proportions with cycle fenders.
- `practice/roadster_v4.py`: barred grille and a bent windscreen.
- `practice/merge_stacked.py`: roadster body over the F1 chassis, with lofted sidepods.
