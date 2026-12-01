# Blender expert skill — design

## Intent
Give Claude a Blender skill that reaches expert-level work (hard-surface modeling, materials, lighting, rendering), built and verified by practice rather than by written notes alone. Reference reel: a classic roadster body merged onto a modern F1 chassis, grey clay/wireframe stage, then a studio/track render.

## Goals
- Procedural, reproducible Blender work via `bpy` (headless Python), so every result is a script that can be rerun.
- A verification loop: render, inspect, check the mesh, compare against a reference, iterate.
- Practice projects that exercise the skill (a roadster blockout, an F1 chassis blockout, a merge, and a studio render).

## Non-goals
- Interactive GUI control of Blender.
- Pixel-matching the reel. The reference is a quality bar, not a copy target.

## Approaches considered
1. **Knowledge-only skill** (techniques and checklists, no runtime). Cheap, but nothing is verified.
2. **Skill + headless `bpy` runtime (chosen).** The skill ships helper scripts, references, and QA tools. Practice runs real renders.
3. **Blender GUI through a desktop connector.** Needs a machine with a display. Not available in this container.

## Constraints
- Container has no display and no GPU. Rendering uses Cycles on CPU.
- `bpy` 5.3.0 is installed in `/root/.venvs/bpy` (Python 3.13 wheel, verified headless render).
- Blender's download host is not reachable through the proxy. `pip` (bpy wheel) is the install path.

## Calls I made
- The skill lives in the repo at `.claude/skills/blender-expert/` so it persists.
- Scale is in meters, modifiers are kept non-destructive, and transforms are applied before export.
- Compare-to-reference is visual, using the reel frames (720 px). It is not a metric match.

## Left to the builder
- The exact roadster and F1 proportions, taken from the reference and real-world dimensions.
