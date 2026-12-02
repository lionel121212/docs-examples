# Domain: vehicles and hard-surface bodies

Practiced: yes (the first project: a 1930s roadster over a modern F1 car, 25 rounds,
`practice/` and `references/practice-log.md`). Everything here was built, rendered and
checked. Read SKILL.md first; this file adds what is specific to cars and similar bodies.

## Proportions first
- Get the real numbers from a spec sheet before modelling (search for them). Classic roadster
  (SSK): wheelbase about 2.95 m, length 4.24 m, width 1.70 m. Modern F1: length about 5.6 m,
  width 2.0 m, height 0.95 m, wheelbase 3.6 m.
- Express the body as profile curves along the length: half-width, bottom and top as
  `smooth_curve` control points (t from tail to nose). Put the cabin peak and the hood as
  control points. Every other part is placed from these curves.

## Body techniques
- **Lofted body:** closed loops along X, one per station, same point count. 48+ stations,
  32 to 56 points per loop for glossy paint; 64 for close-ups.
- **Integrated side volumes** (sidepods, fender bulges on one body): push the low points of
  each loop outward by a PCHIP width curve, fading above an edge height. Fade about 0.25 m
  tall; taper over 1.3 m or more along the length. One surface, so no reflection seam.
- **Flowing (pontoon) fenders:** one loft per side, a station every 3 to 4 cm. Underside:
  an arch just clear of each tyre, `R + sqrt((R+clear)^2 - dx^2)`, still falling past the arch
  end so there is no step. Top: a PCHIP crown over each wheel, dipping to the running board.
  Inner edge buried in the body. (`practice/roadster_v7.py`)
- **Standing (cycle) fenders:** outer cylinder minus inner cylinder (a ring), box cut removes
  the lower half, then bevel.
- **Floor plate** (F1): a thin flat loft, widest between the wheels. It is the car's main
  silhouette from above.

## Wheels
- **Tyre with a visible rim:** the tyre is a ring (cylinder minus the rim opening) with
  bevelled shoulders; the rim disc sits recessed inside; spokes by `radial_array`; centre nut.
  A solid tyre cylinder hides any rim.
- **Wire wheels:** torus tyre and rim, hub, one spoke plus `radial_array`, two laced sets
  offset by half a step. Build the spoke lean as an explicit matrix.

## Openings and interiors
- **Cockpit:** oval cutter with the interior material, `boolean(..., transfer_material=True)`,
  plus a tub liner insert (part of the cut floor can keep the body paint), a seat, a padded
  rim or leather roll (`surface_points` DOWN + closed `tube_along`).
- **Helmet:** set low so only the top shows; visor = front band of a slightly larger sphere,
  cut with an INTERSECT boolean.

## Details that made it believable (zone by zone)
- Front: grille (dark recess + chrome bars from an Array), headlamps on stalks placed from
  the fender crown curve, fog lamps, a lamp bar (`strut`), a bumper.
- Hood: fine ribs and louvres (`detail_strips` + `surface_detail`).
- Sides: door shut line (`surface_points` sunk -2 mm + `tube_along`, 3.5 mm, near-black),
  sill vents, running boards.
- Glass: split V windscreen, each pane framed (box minus box), a centre post.
- F1: halo (oval torus, front pillar, two rear mounts), roll-hoop airbox, mirrors on stalks,
  suspension (`strut` wishbones and pushrods from inside the tub to the upright inside the
  rim; inner ends clamped below the local body top), curved multi-element front wing
  (`densify`, BEND 8 to 14 degrees, then tilt).

## Shots
- **Exploded "A over B":** raise the top car (gap) and set it back away from the camera
  (setback); height alone makes them overlap in frame. (`practice/merge_final.py`)
- **Viewport-clay look** (as in modelling reels): dark clay 0.13, blue-grey world
  (0.16, 0.17, 0.20), no floor, dim three-point light. Leather keeps its colour.
- **Studio look:** dark world, three-point light, `reflection_card`s above and beside.

## Worked examples (`practice/`)
- `roadster_v8.py`: the full classic car with the detail pass. `--view hero|side|front|top`.
  `build_roadster_v8()` returns parts by material role.
- `f1_chassis_blockout.py`: the F1 with integrated sidepods, floor, cockpit, halo, airbox,
  mirrors, suspension, curved wing, spoked wheels. `f1_details()` returns the detail parts.
- `merge_final.py`: hero shot, `--look clay|studio`, `--gap`, `--setback`.
- Earlier steps, each with its lesson in the log: `roadster_blockout`, `roadster_guide`
  (guide mesh), `roadster_v3` to `v7`, `merge_morph` and `merge_v2` (morph, rejected),
  `merge_stacked`.
