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
