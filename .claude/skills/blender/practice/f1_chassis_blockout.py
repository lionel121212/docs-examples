"""Practice 2: open-wheel F1 chassis blockout, real-world meters.

Run:
    /root/.venvs/bpy/bin/python f1_chassis_blockout.py -- OUT_DIR

Dimensions: length about 5.6 m, width 2.0 m, height 0.95 m, wheelbase 3.6 m.
Builds the monocoque (lofted), nose, sidepods, front wing, rear wing with
endplates, and four wheels. Runs QA, then renders a three-quarter view.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

import bpy
from blendlib import (subsurf, new_scene, set_render, loft_sections, bevel, smooth, material,
                      assign, box, cylinder, three_point, world_color, camera, render,
                      active, apply_transforms, mirror, apply_all_modifiers)
from qa_mesh import report

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else HERE
FINAL = "--final" in sys.argv

LENGTH = 5.6
X_FRONT = 2.8          # nose tip
X_REAR = -2.8          # rear of the car
WHEELBASE = 3.6
FRONT_AXLE_X = 1.8     # wheel centers at x = +-1.8
REAR_AXLE_X = -1.8
TRACK_HALF = 0.9       # wheel center at y = +-0.9
WHEEL_R_FRONT, WHEEL_R_REAR = 0.335, 0.36
TIRE_W = 0.36


def _superellipse(half_w, bottom, top, n=24, p=0.4):
    cz, hz = (bottom + top) / 2, (top - bottom) / 2
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append((half_w * math.copysign(abs(c) ** p, c),
                    cz + hz * math.copysign(abs(s) ** 0.5, s)))
    return pts


MONO_HALF_WIDTH = [(0.0, 0.26), (0.15, 0.36), (0.5, 0.42), (0.75, 0.30), (0.9, 0.16), (1.0, 0.08)]
MONO_TOP = [(0.0, 0.56), (0.15, 0.66), (0.55, 0.66), (0.8, 0.56), (1.0, 0.48)]
MONO_BOTTOM = 0.12


def _piecewise_smooth(t, pts):
    """Profile curve through control points. Uses PCHIP (blendlib.smooth_curve):
    per-segment smoothstep made zero-slope plateaus at every control point,
    which showed as waves in glossy reflections (see practice log round 14)."""
    from blendlib import smooth_curve
    return smooth_curve(t, pts)


def mono_profile(x):
    """(half_width, bottom_z, top_z) of the monocoque at longitudinal x."""
    t = min(max((x - X_REAR) / (X_FRONT - X_REAR), 0.0), 1.0)
    return (_piecewise_smooth(t, MONO_HALF_WIDTH), MONO_BOTTOM,
            _piecewise_smooth(t, MONO_TOP))


# Sidepods are part of the monocoque's own cross-section (one surface, no seam).
# Extra half-width added low on each loop, along X:
# The front taper runs over ~1.3 m: a 0.95 m taper left a bump in the gloss.
SIDEPOD_EXTRA = [(-2.4, 0.0), (-2.0, 0.08), (-1.4, 0.36), (-0.3, 0.40), (0.45, 0.20), (1.15, 0.0)]
# Height of the sidepod's top edge along X (low inlet at the front, taller at the rear):
SIDEPOD_TOP = [(-2.4, 0.56), (-1.6, 0.58), (-0.4, 0.52), (0.5, 0.40), (1.15, 0.34)]


def _sidepod_weight(z, pod_top):
    """1 below the sidepod's top edge, fading to 0 just above it (smooth)."""
    # A wide transition: at 0.14 m (top - 0.10 .. top + 0.04) the gloss test
    # showed dents where the lobe met the tub. 0.26 m blends it out.
    lo, hi = pod_top - 0.18, pod_top + 0.08
    if z <= lo:
        return 1.0
    if z >= hi:
        return 0.0
    k = (z - lo) / (hi - lo)
    return 1.0 - k * k * (3 - 2 * k)


def monocoque():
    """Central tub with integrated sidepods.

    Each station is the tub's superellipse loop; points low on the loop are
    pushed outward by SIDEPOD_EXTRA(x), fading out above the sidepod's top edge.
    Separate sidepod lofts intersected the tub and left a reflection seam; one
    loft has none. 48 stations x 40 points plus one Subdivision level.
    """
    from blendlib import smooth_curve
    stations = []
    n = 48
    for i in range(n):
        x = X_REAR + 0.4 + (X_FRONT - 0.05 - (X_REAR + 0.4)) * i / (n - 1)
        hw, b, t = mono_profile(x)
        extra = smooth_curve(x, SIDEPOD_EXTRA)
        pod_top = smooth_curve(x, SIDEPOD_TOP)
        pts = []
        for y, z in _superellipse(hw, b, t, n=56):
            w = _sidepod_weight(z, pod_top)
            pts.append((y + math.copysign(extra * w, y) if abs(y) > 1e-6 else y, z))
        stations.append((x, pts))
    body = loft_sections("Monocoque", stations)
    smooth(body)
    subsurf(body, levels=1, render_levels=2)
    bevel(body, width=0.012, segments=2)
    return body


def _smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def sidepod_loft(side):
    """One sidepod as a loft: a low, narrow inlet at the front, opening to full
    height at the rear. Replaces the old boxes."""
    stations = []
    for i in range(9):
        t = i / 8
        x = -2.0 + 2.4 * t
        k = _smoothstep(t)
        hw = 0.26 + 0.08 * k          # narrow inlet, fuller at the rear
        bottom = 0.14
        top = 0.36 + 0.24 * k         # low inlet, tall rear
        pts = [(side * 0.52 + y, z) for y, z in _superellipse(hw, bottom, top, n=20, p=0.5)]
        stations.append((x, pts))
    pod = loft_sections(f"Sidepod_{side}", stations)
    smooth(pod)
    bevel(pod, width=0.02, segments=2)
    return pod


def sidepods():
    """Sidepods are built into monocoque(). This now returns the parts that sit
    with them in the body colour: the floor plate. Kept under this name so older
    scripts still run; sidepod_loft() remains for reference (it left a seam)."""
    return [floor_plate()]


def _bend_up(obj, angle_deg):
    """Curve a span-wise element (long in Y) so its tips rise: Simple Deform BEND
    about X, applied. Checked: the tips end up higher than the centre."""
    from blendlib import add_mod, densify
    densify(obj, levels=4)          # an 8-vertex box would only skew, not bend
    add_mod(obj, 'SIMPLE_DEFORM', 'Bend', deform_method='BEND',
            angle=math.radians(angle_deg), deform_axis='X')
    apply_all_modifiers(obj)
    vs = [obj.matrix_world @ v.co for v in obj.data.vertices]
    centre = [v.z for v in vs if abs(v.y - obj.location.y) < 0.1]
    tips = [v.z for v in vs if abs(v.y - obj.location.y) > 0.8]
    if tips and centre and max(tips) < max(centre):      # bent the wrong way: redo
        for v in obj.data.vertices:
            v.co.z = -v.co.z
    return obj


def front_wing():
    """Main plane plus two flaps, each curving up toward the tips, and endplates."""
    parts = []
    main = box("FrontWing_Main", (0.45, 2.0, 0.03), location=(X_FRONT - 0.25, 0, 0.18))
    _bend_up(main, 8)
    parts.append(main)
    # Bend first, THEN tilt for the angle of attack: tilting first and bending
    # about world X folded the flaps like paper. Small angles: 8-14 degrees.
    for k, (dx, dz, ang) in enumerate([(0.12, 0.05, 11), (0.22, 0.10, 14)]):
        flap = box(f"FrontWing_Flap{k}", (0.20, 1.9, 0.02),
                   location=(X_FRONT - 0.25 + dx, 0, 0.18 + dz))
        _bend_up(flap, ang)
        flap.rotation_euler[1] = math.radians(-12 - 8 * k)      # angle of attack
        apply_transforms(flap)
        parts.append(flap)
    for side in (-1, 1):
        plate = box(f"FrontWing_Endplate_{side}", (0.46, 0.02, 0.30),
                    location=(X_FRONT - 0.22, side * 1.0, 0.30))
        parts.append(plate)
    for p in parts:
        bevel(p, width=0.005, segments=2)
    return parts


def floor_plate():
    """The wide flat floor under the car, the F1's biggest shape seen from above.
    A thin loft whose half-width follows smooth_curve: widest between the wheels."""
    from blendlib import smooth_curve
    HW = [(-2.2, 0.35), (-1.7, 0.70), (-0.6, 0.80), (0.6, 0.78), (1.3, 0.45), (1.6, 0.20)]
    stations = []
    for i in range(60):
        x = -2.2 + 3.8 * i / 59
        hw = smooth_curve(x, HW)
        stations.append((x, _superellipse(hw, 0.04, 0.075, n=24, p=0.15)))
    plate = loft_sections("Floor_Plate", stations)
    smooth(plate)
    return plate


def rear_wing():
    parts = []
    beam = box("RearWing_Beam", (0.35, 1.2, 0.08), location=(X_REAR + 0.2, 0, 0.88))
    main = box("RearWing_Main", (0.42, 1.5, 0.06), location=(X_REAR + 0.1, 0, 0.98))
    parts += [beam, main]
    for side in (-1, 1):
        plate = box(f"RearWing_Endplate_{side}", (0.5, 0.02, 0.55),
                    location=(X_REAR + 0.1, side * 0.75, 0.80))
        parts.append(plate)
    for p in parts:
        bevel(p, width=0.006, segments=2)
    return parts


def _f1_wheel(x, side, radius):
    """One F1 wheel: tyre ring, recessed rim, 10 spokes (radial_array), centre nut.

    A solid tyre cylinder hides any rim inside it, so the tyre is a ring:
    outer cylinder minus the rim opening. The rim disc sits recessed inside.
    """
    from mathutils import Matrix
    from blendlib import boolean, radial_array
    loc = (x, side * TRACK_HALF, radius)
    rot = (math.radians(90), 0, 0)
    rim_r = radius * 0.62

    tyre = cylinder(f"Tire_{x}_{side}", radius, TIRE_W, location=loc, rotation=rot, vertices=64)
    hole = cylinder(f"TireHole_{x}_{side}", rim_r, TIRE_W + 0.1, location=loc, rotation=rot,
                    vertices=64)
    boolean(tyre, hole, op='DIFFERENCE', solver='EXACT')
    apply_all_modifiers(tyre)
    bpy.data.objects.remove(hole, do_unlink=True)
    bevel(tyre, width=0.035, segments=4)          # rounded shoulders
    smooth(tyre)

    face_y = TIRE_W / 2 - 0.035                   # rim face, recessed from the sidewall
    rim = cylinder(f"Rim_{x}_{side}", rim_r + 0.002, 2 * face_y, location=loc, rotation=rot,
                   vertices=64)
    bevel(rim, width=0.006, segments=2)

    parts = [rim]
    for face in (-1, 1):                           # spokes on both faces
        spoke = box(f"RimSpokes_{x}_{side}_{face}", (0.035, 0.016, 1.0), location=(0, 0, 0))
        hub_r, length = 0.06, rim_r - 0.06 - 0.01
        spoke.data.transform(Matrix.Translation((0, face * (face_y + 0.008), hub_r + length / 2))
                             @ Matrix.Scale(length, 4, (0, 0, 1)))
        spoke.location = loc
        radial_array(spoke, loc, 10, axis='Y')
        parts.append(spoke)
        nut = cylinder(f"WheelNut_{x}_{side}_{face}", 0.045, 0.03,
                       location=(loc[0], loc[1] + face * (face_y + 0.015), loc[2]), rotation=rot)
        parts.append(nut)
    return tyre, parts


def wheels():
    """Returns (tyres, metal parts). Metal = rims, spokes and nuts."""
    tires, rims = [], []
    for x, radius in ((FRONT_AXLE_X, WHEEL_R_FRONT), (REAR_AXLE_X, WHEEL_R_REAR)):
        for side in (-1, 1):
            t, parts = _f1_wheel(x, side, radius)
            tires.append(t)
            rims += parts
    return tires, rims


COCKPIT_X = -0.15       # centre of the cockpit opening
HALO_Z = 0.86           # height of the halo ring


def cockpit(body):
    """Cockpit: opening with a dark interior, padded rim, headrest, helmet and visor.

    - The cutter is an oval (cylinder stretched along X). The boolean uses
      material_mode TRANSFER, so the cut walls and floor take the cutter's
      dark interior material instead of the body paint.
    - A thin oval torus sits on the edge as the padded rim (the coaming).
    - A bevelled block behind the helmet is the headrest.
    - The helmet is a sphere; the visor is the front band of a slightly larger
      sphere, kept by an INTERSECT boolean with a box.
    Returns (cutter, parts) where parts maps a material role to objects.
    """
    from blendlib import boolean
    sx = 1.9
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.24, depth=0.5,
                                        location=(COCKPIT_X, 0, 0.70))
    cutter = bpy.context.object
    cutter.name = "CockpitCutter"
    cutter.scale = (sx, 1.0, 1.0)
    apply_transforms(cutter)
    cutter.data.materials.append(material("CockpitInterior", (0.015, 0.015, 0.018, 1),
                                          roughness=0.7))
    cutter.hide_render = True
    cutter.hide_viewport = True
    mod = boolean(body, cutter, op='DIFFERENCE', solver='EXACT')
    mod.material_mode = 'TRANSFER'

    # Padded rim around the opening, at the body's top surface.
    _, _, rim_z = mono_profile(COCKPIT_X)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.24, minor_radius=0.028,
                                     major_segments=64, minor_segments=12,
                                     location=(COCKPIT_X, 0, rim_z - 0.005))
    rim = bpy.context.object
    rim.name = "CockpitRim"
    rim.scale = (sx * 0.985, 1.0, 1.0)
    apply_transforms(rim)
    smooth(rim)

    # Seat tub: a dark oval insert lining the floor and lower walls of the pocket.
    # Part of the pocket floor kept the body paint after the boolean; the tub
    # covers it, and a real cockpit has a separate seat anyway.
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.235, depth=0.16,
                                        location=(COCKPIT_X, 0, 0.53))
    tub = bpy.context.object
    tub.name = "SeatTub"
    tub.scale = (sx * 0.98, 0.98, 1.0)
    apply_transforms(tub)
    bevel(tub, width=0.02, segments=2)

    # Headrest pad behind the driver.
    head = box("Headrest", (0.12, 0.34, 0.12), location=(COCKPIT_X - 0.44, 0, rim_z + 0.02))
    bevel(head, width=0.03, segments=3)

    # Helmet and visor.
    hx, hz = COCKPIT_X - 0.22, 0.61    # mostly inside the tub; only the top shows
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.14,
                                         location=(hx, 0, hz))
    helmet = bpy.context.object
    helmet.name = "Helmet"
    smooth(helmet)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.145,
                                         location=(hx, 0, hz))
    visor = bpy.context.object
    visor.name = "Visor"
    band = box("VisorBand", (0.2, 0.3, 0.06), location=(hx + 0.11, 0, hz + 0.01))
    band.hide_render = True
    band.hide_viewport = True
    boolean(visor, band, op='INTERSECT', solver='EXACT')
    apply_all_modifiers(visor)
    bpy.data.objects.remove(band, do_unlink=True)
    smooth(visor)
    return cutter, {"helmet": [helmet], "visor": [visor], "pad": [rim, head, tub]}


def halo():
    """F1 halo: an oval ring with a front pillar and two rear mounts.

    The real halo is fixed at three points: one central pillar in front of the
    driver and two mounts on either side behind the cockpit. The ring tilts
    slightly so it sits lower at the front.
    """
    import math as _m
    bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.022,
                                     major_segments=64, minor_segments=12,
                                     location=(COCKPIT_X, 0, HALO_Z))
    ring = bpy.context.object
    ring.name = "Halo"
    ring.scale = (1.35, 1.0, 1.0)
    ring.rotation_euler[1] = _m.radians(4)   # front lower than rear
    apply_transforms(ring)
    smooth(ring)

    _, _, top_front = mono_profile(COCKPIT_X + 0.32 * 1.35)
    pillar_x = COCKPIT_X + 0.32 * 1.35
    pillar_top = HALO_Z - 0.03
    pillar = cylinder("HaloPillar", 0.028, pillar_top - top_front + 0.02,
                      location=(pillar_x, 0, (pillar_top + top_front) / 2))
    smooth(pillar)

    mounts = []
    _, _, top_rear = mono_profile(COCKPIT_X - 0.25)
    for side in (-1, 1):
        y = side * 0.27
        mount_top = HALO_Z + 0.01
        m = cylinder(f"HaloMount_{side}", 0.022, mount_top - top_rear + 0.02,
                     location=(COCKPIT_X - 0.25, y, (mount_top + top_rear) / 2))
        smooth(m)
        mounts.append(m)
    return [ring, pillar] + mounts


def assign_cockpit(parts, clay=None):
    """Materials for the cockpit parts. With clay given, use it for all but the visor."""
    mats = {
        "helmet": material("Helmet", (0.75, 0.05, 0.05, 1), roughness=0.25, coat=1.0),
        "visor": material("Visor", (0.01, 0.01, 0.012, 1), metallic=0.3, roughness=0.05,
                          coat=1.0),
        "pad": material("Pad", (0.02, 0.02, 0.022, 1), roughness=0.8),
    }
    for role, objs in parts.items():
        for o in objs:
            assign(o, clay if (clay is not None and role != "visor") else mats[role])


def suspension():
    """Upper and lower wishbones plus a pushrod at every wheel (strut bars).

    Inner pick-up points sit inside the tub; outer points meet the upright just
    inside the rim, above and below the axle. All in carbon.
    """
    from blendlib import strut
    arms = []
    for x, r in ((FRONT_AXLE_X, WHEEL_R_FRONT), (REAR_AXLE_X, WHEEL_R_REAR)):
        for s in (-1, 1):
            yo = s * (TRACK_HALF - TIRE_W / 2 - 0.02)     # upright, inside the rim
            yi = s * 0.20                                  # pick-up, inside the body
            low, up = (x, yo, r - 0.09), (x, yo, r + 0.09)
            arms += [
                strut(f"LowerArmF_{x}_{s}", (x + 0.22, yi, 0.20), low, radius=0.013),
                strut(f"LowerArmR_{x}_{s}", (x - 0.30, yi, 0.20), low, radius=0.013),
                strut(f"UpperArmF_{x}_{s}", (x + 0.18, yi, 0.42), up, radius=0.012),
                strut(f"UpperArmR_{x}_{s}", (x - 0.26, yi, 0.40), up, radius=0.012),
                # Inner end kept below the body top at this x (mono_profile), so
                # it does not poke out of the nose like an antenna.
                strut(f"Pushrod_{x}_{s}", (x, s * (abs(yo) - 0.03), r - 0.07),
                      (x - 0.12 * (1 if x > 0 else -1), s * 0.12,
                       min(0.55, mono_profile(x - 0.12 * (1 if x > 0 else -1))[2] - 0.06)),
                      radius=0.011),
            ]
    return arms


def airbox():
    """The roll-hoop air intake above the driver's head: an oval mouth facing
    forward, a dark throat, and a fairing that sweeps back down into the body."""
    import math as _m
    from mathutils import Vector
    from blendlib import strut
    mx, mz = COCKPIT_X - 0.52, 0.93
    bpy.ops.mesh.primitive_torus_add(major_radius=0.10, minor_radius=0.026,
                                     major_segments=48, minor_segments=12,
                                     location=(mx, 0, mz), rotation=(0, _m.radians(90), 0))
    mouth = bpy.context.object
    mouth.name = "AirboxMouth"
    mouth.scale = (1.0, 0.85, 1.25)
    apply_transforms(mouth)
    smooth(mouth)
    throat = cylinder("AirboxThroat", 0.095, 0.02, location=(mx - 0.02, 0, mz),
                      rotation=(0, _m.radians(90), 0), vertices=48)
    throat.scale = (1.0, 0.85, 1.25)
    apply_transforms(throat)
    # Fairing: a tapered cylinder from the mouth back and down into the engine cover.
    a, b = Vector((mx - 0.03, 0, mz)), Vector((mx - 0.95, 0, 0.60))
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=0.12, radius2=0.07, depth=d.length,
                                    location=(a + b) / 2)
    fairing = bpy.context.object
    fairing.name = "AirboxFairing"
    fairing.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()   # wide end at the mouth
    apply_transforms(fairing)
    fairing.scale = (1.0, 0.85, 1.0)
    apply_transforms(fairing)
    smooth(fairing)
    return {"paint": [fairing], "carbon": [mouth], "dark": [throat]}


def mirrors():
    """Two mirror housings on stalks, ahead of the cockpit at the sides."""
    from blendlib import strut
    parts = []
    for s in (-1, 1):
        head = box(f"MirrorHead_{s}", (0.05, 0.15, 0.07), location=(COCKPIT_X + 0.62, s * 0.52, 0.74))
        bevel(head, width=0.018, segments=3)
        parts.append(head)
        parts.append(strut(f"MirrorStalk_{s}", (COCKPIT_X + 0.55, s * 0.26, 0.60),
                           (COCKPIT_X + 0.62, s * 0.46, 0.73), radius=0.01))
    return parts


def f1_details():
    """All F1 secondary detail, grouped by material role."""
    ab = airbox()
    return {"carbon": suspension() + mirrors() + ab["carbon"],
            "paint": ab["paint"], "dark": ab["dark"]}


def main():
    new_scene()
    set_render(960, 540, samples=32 if not FINAL else 256, preview=not FINAL)

    body = monocoque()
    cutter, cockpit_parts = cockpit(body)
    halo_parts = halo()
    details = f1_details()
    pods = sidepods()
    fw = front_wing()
    rw = rear_wing()
    tires, rims = wheels()

    paint = material("F1_Clay", (0.5, 0.5, 0.52, 1), roughness=0.6)
    carbon = material("Carbon", (0.02, 0.02, 0.025, 1), roughness=0.4)
    rubber = material("Rubber", (0.02, 0.02, 0.02, 1), roughness=0.8)
    alu = material("Alu", (0.8, 0.8, 0.8, 1), metallic=1.0, roughness=0.35)
    floor = material("Floor", (0.04, 0.04, 0.045, 1), roughness=0.6)

    assign(body, paint)
    for p in pods:
        assign(p, paint)
    for w in fw + rw:
        assign(w, carbon)
    for t in tires:
        assign(t, rubber)
    for r in rims:
        assign(r, alu)
    for o in details["carbon"]:
        assign(o, carbon)
    for o in details["paint"]:
        assign(o, paint)
    for o in details["dark"]:
        assign(o, material("Throat", (0.01, 0.01, 0.012, 1), roughness=0.7))
    for h in halo_parts:
        assign(h, carbon)
    assign_cockpit(cockpit_parts)

    ground = box("Floor", (14, 14, 0.02), location=(0, 0, -0.01))
    assign(ground, floor)

    for obj in [body] + pods + fw + rw + tires + rims + halo_parts + sum(cockpit_parts.values(), []) \
            + sum(details.values(), []):
        active(obj)

    three_point(key=900, fill=250, rim=700, target=(0, 0, 0.4), size=3.0)
    world_color((0.02, 0.02, 0.025), 1.0)
    camera((8.6, -9.8, 3.4), target=(0, 0, 0.45), focal_mm=50)

    report(bpy.context.scene.objects)

    os.makedirs(OUT, exist_ok=True)
    tag = "final" if FINAL else "preview"
    render(os.path.join(OUT, f"f1_{tag}.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "f1_chassis.blend"))


if __name__ == "__main__":
    main()
