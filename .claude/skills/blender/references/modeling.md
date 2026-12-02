# Modeling (hard-surface and vehicles)

## Order of work
1. Proportions from three orthographic views (front, side, top), in meters.
2. Blockout: boxes and lofts for mass. No detail yet.
3. Silhouette check at 35-85 mm, from the camera angle of the final shot.
4. Splits and panel lines (booleans or edge loops).
5. Bevels, then smoothing, then small parts (lamps, grille, wheels).

## Lofts (bodies)
- Model cross-sections as closed loops at increasing X. Use the same number of points per loop, and place points where the curvature changes (more near the wheel arches and the nose).
- `blendlib.loft_sections` connects loops with quads and caps both ends.
- A full loop is already symmetric. Do not add a Mirror on top of it.
- For a half-loop (only y >= 0), use Mirror on Y with the mirror plane at y = 0 and clip on.

## Booleans
- Use EXACT for final geometry, FAST only for previews.
- Apply a boolean before cutting the same region again: stacked unapplied booleans break when the base changes. A single live cut (for example a cockpit with `transfer_material=True`) can stay unapplied, so the stack remains editable.
- Cut with a slightly larger cutter (0.5–1 mm bigger) to avoid coplanar faces.

## Bevels
- Limit by angle, 30 degrees. Limit by weight only when you mark edges with a bevel weight deliberately.
- Width 2–5 mm for car panels, 0.5–1 mm for trim, 0.1 mm for screws and small details.
- Segments 3 for panels, 1–2 for trim.

## Subdivision
- Subdivision is for organic shapes (tires, seats, some body surfaces). On hard-surface work, use bevels and keep the base mesh clean.
- Level 1 in the viewport, 2 for render, unless the shot is close and needs more.

## Wheels and tires
- A tire is a torus or a loft of a circle profile, then a subsurf pass.
- A rim is a disk with a spoke pattern from an array modifier and a circle.
- Set the wheel center to the hub so rotation is clean. Use the origin, not the geometry center.

## Topology checklist
- Quads on curved surfaces. Triangles only where they are invisible.
- Edge loops at every crease that the bevel will not cover.
- No overlapping duplicate geometry.
- No loose verts or zero-area faces (qa_mesh checks this).

## Roadster (classic) specifics
- Long hood, short cabin, cycle fenders that stand off the body, exposed headlamps on the front, a tall narrow grille with vertical bars, and a spare wheel or tail bulge at the back.
- Proportions: hood about 45% of the length, cabin about 25%, tail about 30%.

## Open-wheel F1 specifics
- Front wing: a narrow main plane with two or three flaps, endplates, and a nose.
- Rear wing: a tall plane with a DRS slot, endplates, and a small beam wing.
- Sidepods: slim, with an undercut inlet. Monocoque in the middle. Four wheels with a visible suspension pushrod.
- Dimensions: wheelbase about 3.6 m, track about 1.8 m, height about 0.95 m.

## Merge (the reel's idea): what worked
- A cross-section morph (blend roadster loops into F1 loops) was tried and rejected: the blend loses the classic car's width and reads as a blob (practice log rounds 5 and 7).
- What matched the reel: two complete cars, the classic one raised (gap) AND set back away from the camera (setback), so they separate in frame. See `practice/merge_final.py`.

## Guide-mesh workflow (use with care; see the practice log, rounds 6 and 7)
Source: [Master Car Creation review](https://www.carbodydesign.com/2018/09/master-car-creation-3d-course/2/) and forum practice. Vendor claims about "Class A" quality are not independently verified.

Worked on the roadster after tapering the ends of both meshes; shrank the morph body. Check dimensions in QA after every wrap, and fall back to a dense loft if it shrinks.

1. Build a coarse guide: the outer silhouette and the panel lines as a low-poly cage. Keep it quads only.
2. Duplicate the guide. Put Subdivision (levels 2) on the copy, then Shrinkwrap to the guide (`blendlib.shrinkwrap_to`). The copy follows the guide's shape without destructive edits.
3. Model the surface on the wrapped copy. Keep edge loops at every crease you want sharp.
4. Mark hard creases with `blendlib.crease_edges`, or use a bevel with a limit angle instead. Helper is tested headless; check the crease visually in the GUI before relying on it.
5. Apply the stack only at the end, after QA passes.

Topology rules from the same research:
- Quads over triangles and n-gons. Triangles pinch under subdivision.
- Shift+E crease sharpens an edge without adding loops.
- A high-subdivision base can be retopologized onto with Shrinkwrap or surface snapping.

## Profile curves (learned the hard way, practice log round 14)
- For width and height along a body, interpolate control points with a monotone cubic: `blendlib.smooth_curve` (PCHIP).
- Do not use per-segment smoothstep or linear segments. Smoothstep puts a zero slope at every control point, and those plateaus read as waves in glossy reflections. Linear segments read as creases.
- Test a body for this with glossy paint (metallic 0.9, roughness 0.18) and a strong key light before judging it in clay. Clay hides waves.

## Radial repeats (spokes, bolts, vents)
- Model one element with its object origin at the centre of rotation. Add an Array modifier: relative offset off, object offset on, offset object = an empty at the same centre, rotated 360/N about the axis. Count N. Apply when final.
- For laced spokes, make two sets and offset the second by half a step.
- When building the element with matrices, write shear as an explicit matrix. `Matrix.Shear` axis naming is easy to get wrong (practice log round 15).
