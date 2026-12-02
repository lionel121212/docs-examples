"""Practice 10: a modern (2022+ ground-effect) F1 car in the reel's final look:
black and teal livery, red-wall soft tyres, on a pit straight with motion blur.

Run:
    /root/.venvs/bpy/bin/python f1_w14.py -- OUT_DIR [--view side|ref|rear|top|front|cockpit]
        [--look clay|livery] [--gloss] [--final] [--scene] [--check]

Coordinates: metres, ground z = 0, nose toward -X, car centred on y = 0,
front axle x = -1.8, rear axle x = +1.8 (wheelbase 3.6 m).
Reference numbers (2022 rules): length about 5.5 m, width 2.0 m, height 0.95 m,
18-inch rims, tyre diameter 0.72 m, front tyre 0.305 m wide, rear 0.405 m.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.environ.get("BLENDER_SKILL", os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import bpy
from mathutils import Vector
from blendlib import *            # noqa: F401,F403
from blendlib import smooth_curve as sc
from qa_mesh import report

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else HERE
FINAL = "--final" in sys.argv
GLOSS = "--gloss" in sys.argv
CHECK = "--check" in sys.argv
SCENE = "--scene" in sys.argv
OVERLAY = "--overlay" in sys.argv
TRACE = "--trace" in sys.argv
LIVERY_DIR = os.environ.get("W14_LIVERY", "/root/blender-skill-work/out/w14/livery")
UI_BOXES = [(940, 985, 1045, 1095), (925, 1100, 1050, 1165), (950, 1195, 1040, 1290)]
PALETTE = {"black": (0.035, 0.04, 0.045), "teal": (0.0, 0.62, 0.58),
           "white": (0.92, 0.93, 0.94), "silver": (0.62, 0.66, 0.68)}
REF = os.environ.get("W14_REF", "/root/blender-skill-work/ref/e_015.png")
REF_SIZE = (1080, 2340)
REF_CROP = (0, 700, 1080, 1290)          # the car, wall and track; no app UI except icons
# solved with camera_match.py from the near tyres' red rings (rms 6 px)
REF_CAM = dict(loc=(1.50, -8.42, 1.71), target=(0.04, 0.01, 0.0), roll=math.radians(3.5),
               lens=50.0)                # + far rear tyre ring; rms 5.8 px
VIEW = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else "side"
LOOK = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else "clay"

FA, RA = -1.8, 1.8                 # axle x
TYRE_R = 0.36
NOSE, TAIL = -3.15, 2.30
DIMS = {"length": 5.75, "width": 2.0, "height": 1.2, "wheelbase": 3.6}
# Heights follow the reference frame (back-projected silhouette, see practice-log round 26),
# which is about 15 % taller over the wheels than the 2022 rules.


# ------------------------------------------------------------------ body profiles
# Three volumes, smooth-unioned in every cross-section, so the body is ONE surface:
#   tub   - nose, monocoque, gearbox (wide, low)
#   spine - airbox and engine cover (narrow, tall)
#   pod   - sidepods (wide, with an undercut from the superellipse's lower half)

TUB_HW = [(NOSE, .07), (-2.6, .10), (-1.8, .15), (-1.2, .22), (-0.75, .29), (-0.2, .30),
          (0.5, .29), (1.1, .25), (1.6, .19), (2.0, .15), (TAIL, .11)]
TUB_BOT = [(NOSE, .10), (-2.6, .12), (-1.8, .15), (-1.25, .12), (-0.8, .08), (TAIL, .08)]
TUB_TOP = [(NOSE, .23), (-2.9, .35), (-2.64, .44), (-2.39, .52), (-1.5, .69), (-1.0, .76),
           (-0.8, .79), (-0.35, .80), (0.4, .76), (1.0, .66), (1.6, .57), (2.0, .49), (TAIL, .42)]
SPINE_HW = [(-0.30, 0.0), (-0.12, .11), (0.15, .14), (0.6, .14), (1.2, .12), (1.65, .09),
            (1.8, .07), (2.25, 0.0)]
SPINE_TOP = [(-0.30, .78), (-0.05, .98), (0.2, 1.11), (0.45, 1.11), (0.9, 1.07), (1.4, 1.01),
             (1.62, .95), (1.74, .74), (2.05, .62), (2.25, .56)]
POD_HW = [(-0.80, 0.0), (-0.62, .50), (-0.35, .66), (0.2, .70), (0.7, .62), (1.1, .46),
          (1.45, .30), (1.75, 0.0)]
POD_TOP = [(-0.8, .66), (-0.45, .76), (-0.2, .80), (0.25, .80), (0.65, .76), (1.07, .69),
           (1.4, .62), (1.75, .52)]
POD_BOT = [(-0.8, .30), (0.3, .24), (1.0, .21), (1.75, .19)]


def _sup(y, z, hw, c, hh, n):
    return (abs(y / hw) ** n + abs((z - c) / hh) ** n) ** (1.0 / n)


def section(x, npts=72, k=11.0):
    """One closed cross-section loop (y, z) at station x."""
    hw, bot, top = sc(x, TUB_HW), sc(x, TUB_BOT), sc(x, TUB_TOP)
    n_tub = sc(x, [(NOSE, 4.5), (-2.2, 4.0), (-1.6, 2.6)])    # flat-sided nose, round tub
    shapes = [(hw, (top + bot) / 2, (top - bot) / 2, n_tub)]
    shw = sc(x, SPINE_HW) if SPINE_HW[0][0] < x < SPINE_HW[-1][0] else 0.0
    if shw > 0.01:
        stop = sc(x, SPINE_TOP)
        sbot = bot + 0.15
        shapes.append((shw, (stop + sbot) / 2, (stop - sbot) / 2, 3.2))
    phw = sc(x, POD_HW) if POD_HW[0][0] < x < POD_HW[-1][0] else 0.0
    if phw > 0.01:
        ptop, pbot = sc(x, POD_TOP), sc(x, POD_BOT)
        shapes.append((phw, (ptop + pbot) / 2, (ptop - pbot) / 2, 2.8))
    zc = (top + bot) / 2

    def field(y, z):
        s = sum(math.exp(-k * _sup(y, z, *sh)) for sh in shapes)
        return -math.log(s) / k

    pts = []
    for i in range(npts):
        a = 2 * math.pi * i / npts                # 0 = straight up, going to -y first
        dy, dz = -math.sin(a), math.cos(a)
        lo, hi = 0.0, 2.0
        for _ in range(36):
            mid = (lo + hi) / 2
            if field(dy * mid, zc + dz * mid) < 1.0:
                lo = mid
            else:
                hi = mid
        pts.append((dy * lo, zc + dz * lo))
    return pts


def body():
    xs = []
    n = 120
    for i in range(n + 1):
        t = i / n
        xs.append(NOSE + (TAIL - NOSE) * (0.5 - 0.5 * math.cos(math.pi * t)))  # denser at the ends
    secs = [(x, section(x)) for x in xs]
    # taper the end caps to a point-ish so they do not show a flat plate
    b = loft_sections("Body", secs)
    assign(b, material("BodyPaintSlot", (0.03, 0.035, 0.04, 1)))   # slot 0, replaced later
    smooth(b)
    return b


# ------------------------------------------------------------------ cockpit, airbox

def cockpit(b):
    """Cockpit opening (boolean with an interior), headrest, helmet, steering wheel."""
    def ring(z):
        pts = []
        for i in range(40):
            a = 2 * math.pi * i / 40
            pts.append((-0.42 + 0.40 * math.cos(a) * (1.0 if math.cos(a) < 0 else 0.95),
                        0.235 * math.sin(a), z))
        return pts
    cut_mat = material("Interior", (0.01, 0.01, 0.01, 1), roughness=0.7)
    cut = loft_rings("CockpitCut", [ring(0.60), ring(1.5)])
    assign(cut, cut_mat)            # cut faces keep a dark interior, not the livery
    boolean(b, cut, transfer_material=True)
    hide_helper(cut)
    helmet = revolve("Helmet", [(0, -0.14), (0.07, -0.135), (0.115, -0.10), (0.135, -0.03),
                                (0.135, 0.03), (0.115, 0.09), (0.07, 0.125), (0, 0.13)],
                     segments=40, axis='Z', location=(-0.15, 0, 0.85))
    helmet.scale = (1.15, 0.95, 1.0)
    apply_transforms(helmet, scale=True)
    smooth(helmet)
    visor = box("Visor", (0.04, 0.19, 0.055), (-0.30, 0, 0.875))
    bevel(visor, 0.015, 4)
    head = box("Headrest", (0.22, 0.46, 0.12), (0.0, 0, 0.78))
    bevel(head, 0.04, 4)
    wheel = box("SteeringWheel", (0.04, 0.27, 0.13), (-0.66, 0, 0.76))
    bevel(wheel, 0.03, 3)
    return {"helmet": [helmet], "visor": [visor], "interior": [head, wheel]}


def airbox(b):
    """Roll hoop above the driver's head: a rounded block with a dark intake facing forward,
    the T-camera on top (reference: top of the T-cam at z 1.21)."""
    def ring(x, hw, zb, zt):
        pts = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            pts.append((x, hw * math.sin(a), (zb + zt) / 2 + (zt - zb) / 2 * math.cos(a)
                        * (1.0 if math.cos(a) > 0 else 0.9)))
        return pts
    hoop = loft_rings("RollHoop", [ring(0.12, 0.06, 0.98, 1.06), ring(0.18, 0.09, 0.97, 1.10),
                                   ring(0.36, 0.09, 0.97, 1.10), ring(0.46, 0.05, 0.97, 1.06)])
    smooth(hoop)
    intake = revolve("Intake", [(0, 0), (0.06, 0), (0.06, 0.02), (0, 0.02)], segments=28,
                     axis='X', location=(0.115, 0, 1.06))
    intake.scale = (1, 0.8, 0.9)
    apply_transforms(intake, scale=True)
    tcam = box("TCam", (0.17, 0.13, 0.07), (0.27, 0, 1.18))
    bevel(tcam, 0.012, 3)
    post = box("TCamPost", (0.08, 0.05, 0.06), (0.27, 0, 1.12))
    return {"opening": [intake], "black": [tcam, post], "body": [hoop]}


def halo():
    """Halo as the reference shows it: a wide flat band (not a round tube) from the rear
    legs on the cockpit sides, over the driver, to the front, plus the central pillar.
    Points from camera_match.backproject: front top (-0.80, 0.97), rear top (-0.18, 1.0),
    pillar base (-0.96, 0.78)."""
    side = []
    for i in range(25):                          # rear top -> front: a quarter ellipse in plan
        th = math.pi / 2 * i / 24
        x = -0.18 - 0.62 * math.sin(th)
        y = 0.30 * math.cos(th)
        z = 1.00 - 0.03 * math.sin(th)
        side.append((x, y, z))
    leg = [(0.10, 0.31, 0.79), (0.04, 0.31, 0.85), (-0.03, 0.305, 0.92), (-0.10, 0.30, 0.97)]
    left = [(x, -y, z) for (x, y, z) in leg] + [(x, -y, z) for (x, y, z) in side]
    right = [(x, y, z) for (x, y, z) in reversed(side)] + list(reversed(leg))
    path = left + right[1:]
    band = sweep_profile("Halo", path, rounded_rect(0.09, 0.06, 0.024))
    pillar = sweep_profile("HaloPillar", [(-0.79, 0, 0.975), (-0.86, 0, 0.90), (-0.92, 0, 0.83),
                                          (-0.96, 0, 0.77)],
                           rounded_rect(0.055, 0.05, 0.02), up=(0, 1, 0))
    smooth(band)
    smooth(pillar)
    return [band, pillar]


def cockpit_rim(b):
    """Rounded padded rim around the cockpit opening (the reference's bright edge)."""
    pts = []
    for i in range(48):
        a = 2 * math.pi * i / 48
        pts.append((-0.42 + 0.43 * math.cos(a), 0.258 * math.sin(a), 1.5))
    on = surface_points(b, pts, offset=0.004, mode='DOWN', on_miss='skip')
    rim = tube_along("CockpitRim", on, radius=0.012, closed=True)
    smooth(rim)
    return rim


def pod_inlets(b):
    """Sidepod mouths: a rounded cutter at each pod front, dark interior."""
    parts = []
    for s in (-1, 1):
        angs = [2 * math.pi * i / 24 for i in range(24)]

        def oval(x):
            c = [math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)) for a in angs]
            return [(x, s * (0.53 + 0.16 * cc), 0.655 + 0.045 * math.copysign(
                abs(math.sin(a)) ** 0.5, math.sin(a))) for a, cc in zip(angs, c)]
        cut = loft_rings("PodInlet", [oval(-0.95), oval(-0.52)])
        assign(cut, material("Interior", (0.01, 0.01, 0.01, 1), roughness=0.7))
        boolean(b, cut, transfer_material=True)
        hide_helper(cut)
        parts.append(cut)
    return parts


# ------------------------------------------------------------------ floor

def floor():
    """Floor plate with an upturned edge; ground clearance 3 cm."""
    plan = [(-1.15, .26), (-0.9, .45), (-0.7, .58), (0.9, .58), (1.25, .52), (1.45, .48),
            (2.2, .44)]
    rings = []
    for i in range(61):
        x = -1.15 + (2.2 + 1.15) * i / 60
        hw = sc(x, plan)
        z0 = 0.03 + 0.10 * max(0, (x - 1.55) / 0.65) ** 1.5          # diffuser kick-up
        rings.append([(x, -hw, z0), (x, hw, z0), (x, hw, z0 + 0.025), (x, -hw, z0 + 0.025)])
    f = loft_rings("Floor", rings)
    edge = []
    for s in (-1, 1):
        pts = [(x, s * (sc(x, plan) - 0.01), 0.06 + 0.03 * math.sin(math.pi * (x + 0.75) / 1.65))
               for x in [-0.75 + 1.65 * i / 30 for i in range(31)]]
        e = tube_along("FloorEdge", pts, radius=0.012, resolution=8)
        edge.append(e)
    return [f] + edge


# ------------------------------------------------------------------ wings

def _airfoil(chord, thick, camber, n=14):
    """Closed thin cambered airfoil in (x, z), leading edge at x=0."""
    up, lo = [], []
    for i in range(n + 1):
        t = (1 - math.cos(math.pi * i / n)) / 2
        yt = 5 * thick * (0.2969 * math.sqrt(t) - 0.126 * t - 0.3516 * t**2 + 0.2843 * t**3
                          - 0.1036 * t**4)
        yc = camber * 4 * t * (1 - t)
        up.append((t * chord, yc + yt * chord))
        lo.append((t * chord, yc - yt * chord))
    return up + lo[-2:0:-1]


def wing_element(name, half_span, chord_fn, x_fn, z_fn, pitch_fn, thick=0.10, camber=0.06,
                 stations=41):
    """A wing element across y = -half_span..half_span. *_fn take |y| and return the
    chord, leading-edge x, leading-edge z and pitch (radians, nose down positive)."""
    rings = []
    for i in range(stations):
        y = -half_span + 2 * half_span * i / (stations - 1)
        ay = abs(y)
        c, x0, z0, p = chord_fn(ay), x_fn(ay), z_fn(ay), pitch_fn(ay)
        ring = []
        for (px, pz) in _airfoil(c, thick, camber * c):
            rx = px * math.cos(p) + pz * math.sin(p)
            rz = -px * math.sin(p) + pz * math.cos(p)
            ring.append((x0 + rx, y, z0 + rz))
        rings.append(ring)
    w = loft_rings(name, rings)
    smooth(w)
    return w


def front_wing():
    parts = []
    hs = 0.97
    # four elements: main plane low in the middle, flaps rising toward the tips
    spec = [  # chord, x_le centre, z centre, rise at tip, x shift at tip, pitch
        (0.28, -3.12, 0.12, 0.08, 0.25, -0.05),
        (0.15, -2.88, 0.15, 0.10, 0.30, 0.25),
        (0.12, -2.77, 0.175, 0.10, 0.34, 0.45),
        (0.10, -2.68, 0.20, 0.08, 0.38, 0.65),
    ]
    for k, (c, x0, z0, rise, xs, pitch) in enumerate(spec):
        def zf(ay, z0=z0, rise=rise):
            return z0 + rise * sc(ay, [(0.0, 0.0), (0.25, 0.0), (0.6, 0.45), (0.97, 1.0)])
        def xf(ay, x0=x0, xs=xs):
            return x0 + xs * sc(ay, [(0.0, 0.0), (0.3, 0.05), (0.97, 1.0)])
        def cf(ay, c=c):
            return c * sc(ay, [(0.0, 1.0), (0.5, 0.95), (0.97, 0.80)])
        parts.append(wing_element(f"FW{k}", hs, cf, xf, zf, lambda ay, p=pitch: p))
    for s in (-1, 1):                                # endplates
        ep = loft_rings("FWEndplate", [
            [(x, s * hs, z) for (x, z) in [(-2.98, 0.19), (-2.30, 0.19), (-2.27, 0.235), (-2.40, 0.275), (-2.85, 0.265), (-2.98, 0.235)]],
            [(x, s * (hs + 0.012), z) for (x, z) in [(-2.98, 0.19), (-2.30, 0.19), (-2.27, 0.235), (-2.40, 0.275), (-2.85, 0.265), (-2.98, 0.235)]]])
        parts.append(ep)
    return parts


def rear_wing():
    parts = []
    hs = 0.50
    curve = [(0.0, 0.0), (0.30, 0.0), (0.42, -0.05), (0.50, -0.22)]   # tips roll down
    main = wing_element("RWMain", hs, lambda ay: 0.36, lambda ay: 2.00,
                        lambda ay: 0.93 + sc(ay, curve), lambda ay: 0.12, thick=0.12, camber=0.08)
    flap = wing_element("RWFlap", hs - 0.02, lambda ay: 0.22, lambda ay: 2.32,
                        lambda ay: 1.01 + sc(ay, curve) * 0.9, lambda ay: 0.55, thick=0.10,
                        camber=0.06)
    parts += [main, flap]
    for s in (-1, 1):                                # endplates, rounded top
        outline = [(2.25, 0.40), (2.55, 0.40), (2.58, 0.75), (2.52, 1.04), (2.36, 1.10),
                   (2.05, 1.12), (1.90, 1.02), (1.97, 0.80), (2.12, 0.58)]
        ep = loft_rings("RWEndplate", [[(x, s * hs, z) for x, z in outline],
                                       [(x, s * (hs + 0.014), z) for x, z in outline]])
        parts.append(ep)
    beam = wing_element("BeamWing", 0.40, lambda ay: 0.20, lambda ay: 2.12,
                        lambda ay: 0.33 + 0.04 * (ay / 0.4) ** 2, lambda ay: 0.2,
                        thick=0.12, camber=0.07)
    pylon = loft_rings("RWPylon", [[(x, -0.01, z) for x, z in
                                    [(2.00, 0.40), (2.20, 0.42), (2.28, 0.95), (2.12, 0.97)]],
                                   [(x, 0.01, z) for x, z in
                                    [(2.00, 0.40), (2.20, 0.42), (2.28, 0.95), (2.12, 0.97)]]])
    light = box("RainLight", (0.03, 0.12, 0.05), (2.40, 0, 0.40))
    bevel(light, 0.008, 2)
    parts += [beam, pylon]
    return parts, light


# ------------------------------------------------------------------ wheels

def tyre_profile(width, r_out=TYRE_R, r_bead=0.235):
    hw = width / 2
    pts = [(r_bead, -hw * 0.86)]
    for i in range(9):                              # sidewall bulge to shoulder
        t = i / 8
        r = r_bead + (r_out - 0.035 - r_bead) * t
        y = -hw * (0.86 + 0.14 * math.sin(math.pi * t * 0.9))
        pts.append((r, y))
    for i in range(1, 7):                           # shoulder
        a = math.pi / 2 * i / 6
        pts.append((r_out - 0.035 + 0.035 * math.sin(a), -hw + 0.035 * (1 - math.cos(a))))
    tread = [(r_out, -hw + 0.035 + (2 * hw - 0.07) * i / 6) for i in range(1, 6)]
    other = [(r, -y) for (r, y) in reversed(pts)]
    prof = pts + tread + other
    return prof + [prof[0]]                  # closed: the bead seat joins the two sides


def wheel(x, side, width):
    y = side * (1.0 - width / 2)
    t = revolve("Tyre", tyre_profile(width), segments=72, axis='Y', location=(x, y, TYRE_R))
    smooth(t)
    hw = width / 2
    cover = revolve("WheelCover", [(0.0, side * (hw - 0.03)), (0.20, side * (hw - 0.04)),
                                   (0.236, side * (hw - 0.07)), (0.236, -side * (hw - 0.07)),
                                   (0.0, -side * (hw - 0.03))],
                    segments=48, axis='Y', location=(x, y, TYRE_R))
    smooth(cover)
    nut = cylinder("WheelNut", 0.015, 0.01, (x, y + side * (hw - 0.025), TYRE_R),
                   (math.pi / 2, 0, 0), 20)
    return t, cover, nut


def wheels():
    out = {"tyre": [], "rim": [], "nut": []}
    for x, w in ((FA, 0.305), (RA, 0.405)):
        for s in (-1, 1):
            t, c, n = wheel(x, s, w)
            out["tyre"].append(t)
            out["rim"].append(c)
            out["nut"].append(n)
    return out


# ------------------------------------------------------------------ suspension, mirrors

def suspension():
    arms = []
    for s in (-1, 1):
        up = (FA, s * 0.70, 0.50)
        lo = (FA, s * 0.72, 0.20)
        arms += [strut("FUpperA", (FA - 0.30, s * 0.17, 0.45), up, 0.021),
                 strut("FUpperB", (FA + 0.25, s * 0.20, 0.47), up, 0.021),
                 strut("FLowerA", (FA - 0.35, s * 0.12, 0.17), lo, 0.021),
                 strut("FLowerB", (FA + 0.30, s * 0.18, 0.15), lo, 0.021),
                 strut("FPushrod", (FA + 0.05, s * 0.66, 0.21), (FA + 0.35, s * 0.18, 0.50), 0.018),
                 strut("FTrack", (FA - 0.12, s * 0.15, 0.30), (FA - 0.12, s * 0.70, 0.32), 0.011)]
        ru, rl = (RA, s * 0.65, 0.50), (RA, s * 0.66, 0.18)
        arms += [strut("RUpperA", (RA - 0.40, s * 0.20, 0.42), ru, 0.021),
                 strut("RUpperB", (RA + 0.10, s * 0.14, 0.45), ru, 0.021),
                 strut("RLowerA", (RA - 0.45, s * 0.22, 0.15), rl, 0.021),
                 strut("RLowerB", (RA + 0.10, s * 0.14, 0.16), rl, 0.021),
                 strut("RPullrod", (RA - 0.05, s * 0.60, 0.48), (RA - 0.35, s * 0.18, 0.18), 0.018),
                 strut("RToe", (RA + 0.15, s * 0.16, 0.30), (RA + 0.12, s * 0.64, 0.30), 0.011)]
    return arms


def mirrors():
    """Mirror housings on short stalks beside the cockpit front (reference: x -0.52, z 0.83)."""
    parts = []
    for s in (-1, 1):
        h = box("Mirror", (0.07, 0.15, 0.05), (-0.52, s * 0.46, 0.80))
        bevel(h, 0.02, 4)
        glass = box("MirrorGlass", (0.004, 0.13, 0.035), (-0.485, s * 0.46, 0.80))
        parts += [h, glass, strut("MirrorStalk", (-0.54, s * 0.34, 0.75), (-0.53, s * 0.41, 0.79),
                                  0.012)]
    return parts


# ------------------------------------------------------------------ build

def build():
    b = body()
    cp = cockpit(b)
    rim = cockpit_rim(b)
    ab = airbox(b)
    pod_inlets(b)
    apply_all_modifiers(b)          # baked: a live boolean breaks motion blur (topology per frame)
    rw, light = rear_wing()
    fl = floor()
    wh = wheels()
    parts = {
        "paint": [b] + front_wing() + rw + fl[:1],
        "hoop": ab["body"],
        "black": suspension() + mirrors() + ab["black"] + cp["interior"] + fl[1:],
        "halo": halo() + [rim],
        "helmet": cp["helmet"], "visor": cp["visor"], "opening": ab["opening"],
        "tyre": wh["tyre"], "rim": wh["rim"], "nut": wh["nut"], "light": [light],
    }
    return parts


def materials():
    if LOOK == "clay":
        clay = material("Clay", (0.30, 0.30, 0.31, 1), roughness=0.55)
        dark = material("ClayDark", (0.05, 0.05, 0.05, 1), roughness=0.6)
        return {"paint": clay, "hoop": clay, "black": clay, "halo": clay, "helmet": clay, "visor": dark, "opening": dark,
                "tyre": material("ClayTyre", (0.08, 0.08, 0.08, 1), roughness=0.8),
                "rim": clay, "nut": clay, "light": dark, "interior": dark}
    from looks import projected_livery, roughness_variation
    lv = dict(x_range=(-3.3, 2.7), z_range=(0.0, 1.3), y_range=(-1.0, 1.0))

    def paint(name, prefix):
        m = material(name, (0.03, 0.035, 0.04, 1),
                     roughness=float(os.environ.get("W14_ROUGH", 0.15)), coat=1.0, coat_roughness=0.04)
        side = os.path.join(LIVERY_DIR, f"{prefix}_side.png")
        if os.path.exists(side):
            projected_livery(m, side, os.path.join(LIVERY_DIR, f"{prefix}_top.png"), **lv,
                             top_from=0.82, top_to=0.95)
        roughness_variation(m, scale=8, amount=0.05)
        return m

    tyre = material("Tyre", (0.025, 0.025, 0.027, 1), roughness=0.72)
    _tyre_band(tyre, -1)
    tyre_r = material("TyreFar", (0.025, 0.025, 0.027, 1), roughness=0.72)
    _tyre_band(tyre_r, 1)
    body = paint("Livery", "body")
    rim = material("RimCover", (0.03, 0.031, 0.035, 1), metallic=0.6, roughness=0.3)
    _radial_bands(rim, [(0.205, 0.24, (0.22, 0.23, 0.25, 1)), (0.024, 0.042, (0.40, 0.30, 0.08, 1))],
                  (0.03, 0.031, 0.035, 1))
    carbon = material("Carbon", (0.004, 0.0045, 0.005, 1), roughness=0.95)
    carbon.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.1
    return {"body": body, "hoop": body,
            "halo": material("HaloMat", (0.05, 0.055, 0.06, 1), metallic=0.3, roughness=0.12,
                             coat=1.0), "wings": paint("WingLivery", "wings"),
            "paint": carbon,
            "black": material("BlackGloss", (0.015, 0.016, 0.018, 1), roughness=0.12, coat=0.8),
            "helmet": material("Helmet", (0.8, 0.82, 0.84, 1), roughness=0.2, coat=1.0),
            "visor": material("Visor", (0.01, 0.01, 0.012, 1), metallic=0.6, roughness=0.08),
            "opening": material("Opening", (0.0, 0.0, 0.0, 1), roughness=0.9),
            "tyre": tyre, "tyre_far": tyre_r,
            "rim": rim,
            "nut": material("Nut", (0.2, 0.9, 0.2, 1), roughness=0.3, emission=(0.3, 1.0, 0.2, 1),
                            emission_strength=0.6),
            "light": material("RainLightMat", (0.3, 0.0, 0.0, 1), roughness=0.3),
            "interior": material("Interior", (0.01, 0.01, 0.01, 1), roughness=0.7)}


def _radial_bands(mat, bands, base):
    """Colour rings on a part spun around its local Y axis: bands = [(r0, r1, rgba), ...]."""
    nt = mat.node_tree
    n, L = nt.nodes, nt.links.new
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs["Vector"])
    comb = n.new("ShaderNodeCombineXYZ")
    L(sep.outputs["X"], comb.inputs["X"])
    L(sep.outputs["Z"], comb.inputs["Y"])
    ln = n.new("ShaderNodeVectorMath")
    ln.operation = 'LENGTH'
    L(comb.outputs["Vector"], ln.inputs[0])
    col = None
    for (r0, r1, rgba) in bands:
        lo = n.new("ShaderNodeMath"); lo.operation = 'GREATER_THAN'; lo.inputs[1].default_value = r0
        hi = n.new("ShaderNodeMath"); hi.operation = 'LESS_THAN'; hi.inputs[1].default_value = r1
        L(ln.outputs["Value"], lo.inputs[0]); L(ln.outputs["Value"], hi.inputs[0])
        m = n.new("ShaderNodeMath"); m.operation = 'MULTIPLY'
        L(lo.outputs[0], m.inputs[0]); L(hi.outputs[0], m.inputs[1])
        mix = n.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L(m.outputs[0], mix.inputs["Factor"])
        if col is None:
            mix.inputs[6].default_value = base
        else:
            L(col, mix.inputs[6])
        mix.inputs[7].default_value = rgba
        col = mix.outputs[2]
    L(col, nt.nodes["Principled BSDF"].inputs["Base Color"])


def _tyre_band(mat, side=0):
    """Red band on both sidewalls: radius 0.30..0.33 m in object space (origin = hub)."""
    nt = mat.node_tree
    n, L = nt.nodes, nt.links.new
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs["Vector"])
    comb = n.new("ShaderNodeCombineXYZ")
    L(sep.outputs["X"], comb.inputs["X"])
    L(sep.outputs["Z"], comb.inputs["Y"])
    ln = n.new("ShaderNodeVectorMath")
    ln.operation = 'LENGTH'
    L(comb.outputs["Vector"], ln.inputs[0])
    lo = n.new("ShaderNodeMath"); lo.operation = 'GREATER_THAN'; lo.inputs[1].default_value = 0.296
    hi = n.new("ShaderNodeMath"); hi.operation = 'LESS_THAN'; hi.inputs[1].default_value = 0.332
    L(ln.outputs["Value"], lo.inputs[0]); L(ln.outputs["Value"], hi.inputs[0])
    band = n.new("ShaderNodeMath"); band.operation = 'MULTIPLY'
    L(lo.outputs[0], band.inputs[0]); L(hi.outputs[0], band.inputs[1])
    if side:                                  # outer sidewall only (local y on the car's side)
        sy = n.new("ShaderNodeMath"); sy.operation = 'MULTIPLY'; sy.inputs[1].default_value = side
        L(sep.outputs["Y"], sy.inputs[0])
        pos = n.new("ShaderNodeMath"); pos.operation = 'GREATER_THAN'; pos.inputs[1].default_value = 0.0
        L(sy.outputs[0], pos.inputs[0])
        b2 = n.new("ShaderNodeMath"); b2.operation = 'MULTIPLY'
        L(band.outputs[0], b2.inputs[0]); L(pos.outputs[0], b2.inputs[1])
        band = b2
    mix = n.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    L(band.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value = (0.025, 0.025, 0.027, 1)
    mix.inputs[7].default_value = (0.42, 0.012, 0.012, 1)
    L(mix.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])


def measure(parts):
    fails = []
    b = parts["paint"][0]
    allp = [o for objs in parts.values() for o in objs if o.visible_camera]
    xs, ys, zs = [], [], []
    deps = bpy.context.evaluated_depsgraph_get()
    for o in allp:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    L, W, H = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    print(f"[measure] length {L:.2f} width {W:.2f} height {H:.2f} lowest z {min(zs):.3f}")
    if abs(L - DIMS["length"]) > 0.15:
        fails.append(f"length {L:.2f}")
    if abs(W - DIMS["width"]) > 0.05:
        fails.append(f"width {W:.2f}")
    if abs(max(zs) - DIMS["height"]) > 0.08:
        fails.append(f"height {max(zs):.2f}")
    if min(zs) < -0.001:
        fails.append(f"below ground {min(zs):.3f}")
    if b.data.polygons and len(b.data.polygons) < 1000:
        fails.append("body boolean failed")
    return fails


VIEWS = {
    "side": ((0.2, -8.5, 0.9), (0.2, 0, 0.45), 45),
    "ref": ((0.9, -6.2, 1.55), (0.15, 0, 0.42), 35),
    "front": ((-6.5, -4.5, 1.6), (-0.4, 0, 0.4), 45),
    "rear": ((6.0, -3.5, 1.8), (0.8, 0, 0.5), 45),
    "top": ((0, -0.01, 9.0), (0, 0, 0), 40),
    "cockpit": ((-1.2, -2.2, 1.7), (-0.3, 0, 0.85), 45),
}


def livery_rules(rgb, s, v):
    """Reference pixel -> paint class. Hue from the RGB; thresholds tuned on e_015."""
    import numpy as np
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b), 2 * r - g - b)) % 360
    out = np.full(s.shape, "black", dtype=object)
    out[(s < 0.30) & (v > 0.55)] = "silver"
    out[(s < 0.22) & (v > 0.78)] = "white"
    out[(hue > 150) & (hue < 200) & (s > 0.38) & (v > 0.32)] = "teal"
    return out


def draw_wing_livery():
    """The wings' decals are drawn, not traced: traced endplates picked up the wall behind
    them wherever the silhouettes differ. Positions from camera_match.backproject."""
    from PIL import Image, ImageDraw, ImageFont
    ppm, x0, z1 = 1000, -3.3, 1.3
    W, H = int(6.0 * ppm), int(1.3 * ppm)
    im = Image.new("RGB", (W, H), tuple(int(c * 255) for c in PALETTE["black"]))
    d = ImageDraw.Draw(im)
    bold = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
    black = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"

    def text(t, x, z, h, font=bold, fill=(235, 238, 240)):
        f = ImageFont.truetype(font, int(h * ppm))
        d.text(((x - x0) * ppm, (z1 - z) * ppm), t, font=f, fill=fill, anchor="mm")
    text("Snapdragon", 2.40, 0.955, 0.075)
    d.ellipse([((2.155 - x0) * ppm, (z1 - 0.99) * ppm), ((2.215 - x0) * ppm, (z1 - 0.93) * ppm)],
              fill=(235, 238, 240))
    text("CROWDSTRIKE", 2.375, 0.84, 0.05, font=black, fill=(200, 205, 210))
    os.makedirs(LIVERY_DIR, exist_ok=True)
    im.save(os.path.join(LIVERY_DIR, "wings_side.png"))
    Image.new("RGB", (64, 64), tuple(int(c * 255) for c in PALETTE["black"])).save(
        os.path.join(LIVERY_DIR, "wings_top.png"))


def draw_body_livery():
    """Clean the traced body livery and redraw its main elements as crisp shapes.
    Every position below was read off the traced texture (gridded in metres) or from
    camera_match.backproject; the trace sets the layout, the drawing sets the quality."""
    from PIL import Image, ImageDraw, ImageFont
    path = os.path.join(LIVERY_DIR, "body_side.png")
    im = Image.open(path).convert("RGB")
    W, H = im.size
    ppm = W / 6.0
    x0, z1 = -3.3, 1.3
    P = lambda x, z: ((x - x0) * ppm, (z1 - z) * ppm)
    col = {k: tuple(int(c * 255) for c in v) for k, v in PALETTE.items()}
    d = ImageDraw.Draw(im)

    def erase(xa, za, xb, zb):
        d.rectangle([P(xa, zb), P(xb, za)], fill=col["black"])
    # traced blobs that are not paint: helmet/halo/cockpit, suspension highlights,
    # the front-wing decal that landed on the nose, and the whole swoosh area (redrawn)
    for box_ in [(-0.15, 0.76, 0.32, 1.15), (-0.85, 0.66, -0.6, 0.78), (-1.95, 0.44, -1.55, 0.6),
                 (-3.25, 0.08, -2.7, 0.24), (-1.62, 0.15, -1.5, 0.25), (-0.5, 0.36, 1.6, 0.82),
                 (-1.6, 0.55, -0.8, 0.72), (1.4, 0.76, 1.6, 0.92), (1.62, 0.78, 1.75, 0.9),
                 (0.25, 0.95, 0.75, 1.06), (-2.85, 0.28, -2.5, 0.43), (-1.45, 0.15, -0.55, 0.40)]:
        erase(*box_)
    F = lambda name, h: ImageFont.truetype(name, max(8, int(h * ppm)))
    inter_b = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
    inter_x = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    # teal swoosh with silver speed stripes (sidepod)
    swoosh = [(-0.45, 0.62), (-0.36, 0.69), (0.0, 0.79), (0.45, 0.77), (0.9, 0.715), (1.2, 0.61),
              (1.50, 0.47), (1.21, 0.455), (0.6, 0.49), (-0.02, 0.535), (-0.25, 0.58)]
    d.polygon([P(*q) for q in swoosh], fill=col["teal"])
    for k in range(5):        # wide silver bars, dark gaps, teal showing at the ends
        xt = 0.02 + 0.19 * k
        top = 0.775 - 0.018 * k
        bot = 0.53 - 0.012 * k
        w = 0.15
        sh = 0.20
        d.polygon([P(*q) for q in [(xt - 0.025, top + 0.01), (xt, top + 0.01), (xt + sh, bot - 0.01),
                                    (xt + sh - 0.025, bot - 0.01)]], fill=col["black"])
        d.polygon([P(*q) for q in [(xt, top), (xt + w, top), (xt + w + sh, bot), (xt + sh, bot)]],
                  fill=(150, 176, 184))
        d.polygon([P(*q) for q in [(xt + 0.025, top - 0.015), (xt + w - 0.03, top - 0.015),
                                    (xt + w + sh * 0.55 - 0.03, top - (top - bot) * 0.55),
                                    (xt + sh * 0.55 + 0.02, top - (top - bot) * 0.55)]],
                  fill=(184, 200, 207))
    # nose: teal line along the upper edge, AMG panel
    pts = [(x, sc(x, TUB_TOP) - 0.045) for x in [-2.95 + 0.05 * i for i in range(42)]]
    d.line([P(*q) for q in pts], fill=col["teal"], width=int(0.02 * ppm))
    band = [(x, sc(x, TUB_TOP) - 0.02) for x in [-1.95 + 0.05 * i for i in range(27)]]
    band += [(x, sc(x, TUB_TOP) - 0.02 - 0.06 * sc(x, [(-1.95, 0.2), (-1.4, 1.0), (-0.7, 0.6)]))
             for x in [-0.65 - 0.05 * i for i in range(27)]]
    d.polygon([P(*q) for q in band], fill=col["teal"])
    d.polygon([P(*q) for q in [(-1.50, 0.585), (-0.95, 0.62), (-0.95, 0.66), (-1.45, 0.635)]],
              fill=(95, 105, 112))
    d.text(P(-1.2, 0.625), "AMG", font=F(inter_x, 0.04), fill=(40, 44, 48), anchor="mm")
    # sponsor wordmarks
    pet = Image.new("L", (int(1.2 * ppm), int(0.25 * ppm)), 0)      # wide, heavy wordmark
    ImageDraw.Draw(pet).text((pet.size[0] / 2, pet.size[1] / 2), "PETRONAS",
                             font=F(inter_x, 0.13), fill=255, anchor="mm")
    pet = pet.crop(pet.getbbox()).resize((int(0.80 * ppm), int(0.105 * ppm)), Image.LANCZOS)
    cx_, cz_ = P(0.42, 0.43)
    im.paste(Image.new("RGB", pet.size, col["white"]),
             (int(cx_ - pet.size[0] / 2), int(cz_ - pet.size[1] / 2)), pet)
    sf = F(inter_x, 0.11)                      # Signify: circled S + "ignify", 0.6 m long
    d.ellipse([P(-1.30, 0.30), P(-1.19, 0.19)], outline=col["white"], width=int(0.015 * ppm))
    d.text(P(-1.245, 0.245), "S", font=F(inter_x, 0.075), fill=col["white"], anchor="mm")
    d.text(P(-1.175, 0.245), "ignify", font=sf, fill=col["white"], anchor="lm")
    d.polygon([P(*q) for q in [(-1.15, 0.33), (-0.97, 0.37), (-0.79, 0.33), (-0.97, 0.35)]],
              fill=col["white"])
    d.text(P(-2.68, 0.34), "IWC", font=F(serif, 0.075), fill=col["white"], anchor="mm")
    d.text(P(-2.84, 0.185), "Microsoft", font=F(inter_b, 0.042), fill=col["white"], anchor="mm")
    for i, c in enumerate([(242, 80, 34), (127, 186, 0), (0, 164, 239), (255, 185, 0)]):
        cx, cz = -3.0 + 0.019 * (i % 2), 0.2 - 0.019 * (i // 2)
        d.rectangle([P(cx, cz), P(cx + 0.017, cz - 0.017)], fill=c)

    d.text(P(0.52, 1.0), "Microsoft", font=F(inter_b, 0.075), fill=col["white"], anchor="mm")
    for i, c in enumerate([(242, 80, 34), (127, 186, 0), (0, 164, 239), (255, 185, 0)]):
        cx, cz = 0.20 + 0.034 * (i % 2), 1.035 - 0.034 * (i // 2)
        d.rectangle([P(cx, cz), P(cx + 0.03, cz - 0.03)], fill=c)
    d.rectangle([P(-0.02, 0.875), P(0.95, 0.80)], fill=col["black"])          # traced residue
    shear = Image.new("L", (int(0.6 * ppm), int(0.1 * ppm)), 0)
    ImageDraw.Draw(shear).text((shear.size[0] / 2, shear.size[1] / 2), "ICLERAM",
                               font=F(inter_x, 0.05), fill=255, anchor="mm")
    shear = shear.transform(shear.size, Image.AFFINE, (1, 0.25, -0.25 * shear.size[1] / 2, 0, 1, 0))
    px_, pz_ = P(0.55, 0.925)
    im.paste(Image.new("RGB", shear.size, col["white"]),
             (int(px_ - shear.size[0] / 2), int(pz_ - shear.size[1] / 2)), shear)
    d.text(P(0.49, 0.822), "TeamViewer", font=F(inter_b, 0.07), fill=col["white"], anchor="mm")
    d.rounded_rectangle([P(0.10, 0.85), P(0.15, 0.795)], radius=6, outline=col["white"],
                        width=int(0.008 * ppm))
    # three-pointed stars, larger toward the front, fading back
    erase(0.78, 0.72, 1.66, 0.99)
    erase(1.25, 0.60, 1.66, 0.72)                 # traced stars; redrawn as a clean pattern
    stars = []
    for row in range(6):                     # staggered rows inside the reference's band
        cz = 0.95 - 0.055 * row
        for k in range(8):
            cx = 0.84 + 0.11 * k + (0.055 if row % 2 else 0.0)
            top = 0.96 - 0.14 * (cx - 0.84) / 0.66
            bot = 0.70 - 0.07 * (cx - 0.84) / 0.66
            if bot < cz < top and cx < 1.55:
                stars.append((cx, cz))
    for (cx, cz) in stars:
        r = 0.052 - 0.022 * (cx - 0.84) / 0.7
        for a in (90, 210, 330):
            t = math.radians(a)
            tip = (cx + r * math.cos(t), cz + r * math.sin(t))
            l = (cx + 0.13 * r * math.cos(t + math.pi / 2), cz + 0.13 * r * math.sin(t + math.pi / 2))
            rr = (cx + 0.13 * r * math.cos(t - math.pi / 2), cz + 0.13 * r * math.sin(t - math.pi / 2))
            d.polygon([P(*tip), P(*l), P(*rr)], fill=(205, 210, 214))
        d.ellipse([P(cx - 0.12 * r, cz + 0.12 * r), P(cx + 0.12 * r, cz - 0.12 * r)], fill=(205, 210, 214))
    d.text(P(1.50, 0.865), "63", font=F(inter_x, 0.13), fill=col["black"], anchor="mm",
           stroke_width=int(0.008 * ppm), stroke_fill=col["teal"])
    im.save(path)
    # top: nose and chassis top carry a silver spine between teal bands (the reference's
    # bright nose top); the rest of the top stays black
    tp = os.path.join(LIVERY_DIR, "body_top.png")
    ti = Image.open(tp).convert("RGB")
    TW, TH = ti.size
    tppm = TW / 6.0
    Q = lambda x, y: ((x - x0) * tppm, (1.0 - y) * tppm)
    td = ImageDraw.Draw(ti)
    for sgn in (-1, 1):
        band = [(x, sgn * (0.035 + 0.07 * sc(x, [(-3.1, 0.2), (-0.7, 1.0)])))
                for x in [-3.1 + 0.05 * i for i in range(49)]]
        outer = [(x, y + sgn * (0.03 + 0.05 * sc(x, [(-3.1, 0.0), (-1.8, 0.6), (-0.7, 1.0)])))
                 for x, y in band]
        td.polygon([Q(*q) for q in band + outer[::-1]], fill=col["teal"])
    td.polygon([Q(*q) for q in [(-3.1, -0.03), (-0.7, -0.07), (-0.7, 0.07), (-3.1, 0.03)]],
               fill=(150, 160, 166))
    tv = Image.new("L", (int(0.9 * tppm), int(0.2 * tppm)), 0)   # TeamViewer on the pod top
    ImageDraw.Draw(tv).text((tv.size[0] / 2, tv.size[1] / 2), "TeamViewer",
                            font=F(inter_b, 0.075 * tppm / ppm), fill=255, anchor="mm")
    tv = tv.crop(tv.getbbox()).transpose(Image.FLIP_TOP_BOTTOM)
    tx, ty = Q(0.47, -0.60)
    ti.paste(Image.new("RGB", tv.size, col["white"]), (int(tx - tv.size[0] / 2),
                                                       int(ty - tv.size[1] / 2)), tv)
    ti.save(tp)


def trace(parts):
    """Trace the livery of e_015 onto the body (side + top) and the wings (separately)."""
    from camera_match import apply_camera
    from trace_paint import surface_passes, trace_livery
    apply_camera(REF_CAM)
    draw_wing_livery()
    groups = {"body": parts["paint"][:1]}
    for name, objs in groups.items():
        passes = surface_passes(objs, LIVERY_DIR, size=REF_SIZE)
        trace_livery(REF, passes, LIVERY_DIR, name, PALETTE, x_range=(-3.3, 2.7),
                     z_range=(0.0, 1.3), y_range=(-1.0, 1.0), rules=livery_rules,
                     top_drop=("silver", "white"), exclude=UI_BOXES)
    draw_body_livery()


# ------------------------------------------------------------------ the pit straight

SPEED = 20.0          # m/s; with shutter 0.5 at 24 fps the background smears 0.42 m


def _mat_noise(mat, color2, scale, fac_scale=1.0, detail=8.0):
    nt = mat.node_tree
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    nt.links.new(n.outputs["Factor"], mix.inputs["Factor"])
    bs = nt.nodes["Principled BSDF"]
    mix.inputs[6].default_value = bs.inputs["Base Color"].default_value[:]
    mix.inputs[7].default_value = color2
    nt.links.new(mix.outputs[2], bs.inputs["Base Color"])


def track_scene():
    """Asphalt, white line, grass, concrete wall with debris fence, pit building, sky.
    Placed from the matched camera: wall base at y = 8 lands on the reference's wall base."""
    from looks import sky_world
    sky_world(sun_elevation_deg=55, sun_rotation_deg=150,
              strength=float(os.environ.get("W14_SKY", 0.065)))
    gk = float(os.environ.get("W14_GLOSSY_SKY", 0))
    if gk > 0:      # reflections see a brighter, overcast sky; lighting stays the same
        w = bpy.context.scene.world
        nt = w.node_tree
        bg = nt.nodes["Background"]
        sky_out = bg.inputs["Color"].links[0].from_socket
        lp = nt.nodes.new("ShaderNodeLightPath")
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
        nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs["Factor"])
        nt.links.new(sky_out, mx.inputs[6])
        mx.inputs[7].default_value = (0.8 * gk, 0.85 * gk, 0.9 * gk, 1)
        nt.links.new(mx.outputs[2], bg.inputs["Color"])
    asphalt = material("Asphalt", (0.018, 0.026, 0.038, 1), roughness=0.82)
    _mat_noise(asphalt, (0.032, 0.04, 0.052, 1), 40)
    asphalt.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.15
    t = box("Track", (300, 14.2, 0.02), (0, -1.0, -0.01))
    assign(t, asphalt)
    line = box("EdgeLine", (300, 0.35, 0.004), (0, 5.88, 0.002))
    assign(line, material("LineWhite", (0.8, 0.8, 0.8, 1), roughness=0.5))
    grass = box("Grass", (300, 1.95, 0.02), (0, 7.03, 0.001))
    g = material("GrassMat", (0.08, 0.13, 0.035, 1), roughness=0.9)
    _mat_noise(g, (0.12, 0.17, 0.05, 1), 20)
    assign(grass, g)
    wall = box("Wall", (300, 0.35, 1.18), (0, 8.15, 0.59))
    wm = material("Concrete", (0.55, 0.56, 0.58, 1), roughness=0.8)
    _mat_noise(wm, (0.48, 0.49, 0.51, 1), 3)
    assign(wall, wm)
    # debris fence: posts + a mesh panel (horizontal bands)
    fence_m = material("Fence", (0.3, 0.32, 0.35, 1), metallic=0.3, roughness=0.5)
    panel = box("FencePanel", (300, 0.02, 1.55), (0, 8.3, 1.18 + 0.775))
    pm = material("FenceMesh", (0.17, 0.185, 0.21, 1), metallic=0.4, roughness=0.5)
    nt = pm.node_tree
    # horizontal slats, 5 cm pitch (the reference shows them through the motion blur)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sepz = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sepz.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 2 * math.pi / 0.05
    nt.links.new(sepz.outputs["Z"], mul.inputs[0])
    sine = nt.nodes.new("ShaderNodeMath"); sine.operation = 'SINE'
    nt.links.new(mul.outputs[0], sine.inputs[0])
    gap = nt.nodes.new("ShaderNodeMath"); gap.operation = 'LESS_THAN'
    gap.inputs[1].default_value = -0.1                    # the gaps between slats see through
    nt.links.new(sine.outputs[0], gap.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gap.outputs[0], ms.inputs["Fac"])
    nt.links.new(nt.nodes["Principled BSDF"].outputs[0], ms.inputs[1])
    nt.links.new(tr.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    assign(panel, pm)
    for i in range(-40, 41):
        post = box("FencePost", (0.10, 0.10, 1.60), (-0.4 + 2.0 * i, 8.3, 1.18 + 0.80))
        assign(post, fence_m)
    # pit building, 22 m back
    Y = 22.0
    dark = material("Garage", (0.015, 0.017, 0.02, 1), roughness=0.8)
    lightgrey = material("Facade", (0.45, 0.47, 0.5, 1), roughness=0.6)
    white = material("Roof", (0.75, 0.76, 0.78, 1), roughness=0.5)
    orange = material("Orange", (0.42, 0.05, 0.01, 1), roughness=0.6)
    # heights and spacing read off the reference with camera_match.backproject at y = 22
    b1 = box("PitGarages", (200, 6, 6.1), (0, Y + 3.5, 3.05)); assign(b1, dark)
    canopy = material("Canopy", (0.42, 0.44, 0.47, 1), roughness=0.6)
    nt = canopy.node_tree
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs["Scale"].default_value = 6
    tcn = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tcn.outputs["Object"], wv.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'
    nt.links.new(wv.outputs["Fac"], mx.inputs["Factor"])
    mx.inputs[6].default_value = (0.30, 0.32, 0.35, 1); mx.inputs[7].default_value = (0.55, 0.57, 0.6, 1)
    nt.links.new(mx.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
    b2 = box("PitCanopy", (200, 3.0, 1.8), (0, Y + 1.5, 7.0)); assign(b2, canopy)
    b3 = box("PitUpper", (200, 6, 2.25), (0, Y + 4.0, 9.03)); assign(b3, dark)
    b4 = box("PitRoof", (200, 8.0, 0.75), (0, Y + 3.7, 10.53)); assign(b4, white)
    for i in range(-30, 31):
        c = box("Column", (0.45, 0.45, 2.25), (-0.75 + 2.87 * i, Y + 1.2, 9.03)); assign(c, white)
    o1 = box("OrangePanel", (3.4, 0.3, 4.2), (-14.27, Y - 0.15, 5.9)); assign(o1, orange)
    ledge = box("CanopyLedge", (6.0, 2.0, 0.12), (-13.2, Y - 1.0, 3.74))
    assign(ledge, material("Ledge", (0.16, 0.17, 0.19, 1), roughness=0.6))
    o2 = box("OrangeBooth", (0.8, 0.3, 1.45), (-7.0, 8.12, 1.92)); assign(o2, orange)
    cs = float(os.environ.get("W14_CARD", 0))
    if cs > 0:                     # overcast sky panel above the car: reflections only
        c = reflection_card("SkyCard", (14, 8), (0, 0, 7), target=(0, 0, 0), strength=cs,
                            color=(0.9, 0.95, 1.0))
        c.visible_diffuse = False             # glossy reflections only, no extra light
    sun = bpy.data.lights.new("Sun", 'SUN')
    sun.energy = float(os.environ.get("W14_SUN", 2.5))
    sun.angle = math.radians(8)
    so = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (math.radians(35), 0, math.radians(200))


def rig_motion(parts):
    """Car and camera move together along -X; the scene stays: background motion blur.
    Wheels spin to match the speed."""
    from looks import motion_blur
    from animation import keyframe
    rig = bpy.data.objects.new("CarRig", None)
    bpy.context.collection.objects.link(rig)
    for objs in parts.values():
        for o in objs:
            o.parent = rig
    fps = bpy.context.scene.render.fps
    for f in (0, 2):
        keyframe(rig, "location", (-SPEED * (f - 1) / fps, 0, 0), f, 'LINEAR')
    spin = SPEED / TYRE_R / fps
    for o in parts["tyre"] + parts["rim"] + parts["nut"]:
        if o.name.startswith("WheelNut"):
            continue
        for f in (0, 2):
            keyframe(o, "rotation_euler", (0, -spin * (f - 1), 0), f, 'LINEAR')
    bpy.context.scene.frame_set(1)
    motion_blur(True, 0.5)
    return rig


def overlay(render_path, out_path):
    """The reference with the render's outline (and a ghost of it) on top: a blueprint check."""
    import numpy as np
    from PIL import Image, ImageFilter
    ref = Image.open(REF).convert("RGB")
    ren = Image.open(render_path).convert("RGBA").resize(ref.size, Image.LANCZOS)
    alpha = ren.split()[3]
    edge = alpha.point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.FIND_EDGES)
    edge = edge.filter(ImageFilter.MaxFilter(3))
    out = Image.blend(ref, Image.composite(ren.convert("RGB"), ref, alpha), 0.5)
    ea = np.asarray(edge) > 0
    o = np.asarray(out).copy()
    o[ea] = (255, 0, 255)
    Image.fromarray(o).crop(REF_CROP).save(out_path)
    print("OVERLAY", out_path)


def main():
    new_scene()
    set_render(1280, 720, samples=160 if FINAL else 32)
    parts = build()
    mats = materials()
    gloss = material("GlossTest", (0.75, 0.76, 0.78, 1), metallic=0.9, roughness=0.18, coat=1.0)
    for role, objs in parts.items():
        for o in objs:
            if not o.visible_camera:
                continue
            m = mats[role]
            if LOOK == "livery" and role == "paint":
                if o is parts["paint"][0]:
                    m = mats["body"]
                elif o.name.startswith(("FW", "RW", "Beam")):
                    m = mats["wings"]
            if role == "tyre" and "tyre_far" in mats and o.location.y > 0:
                m = mats["tyre_far"]
            assign(o, gloss if (GLOSS and role == "paint") else m)
    # interior material for boolean faces
    for o in parts["paint"][:1]:
        o.data.materials.append(mats["interior"] if "interior" in mats else mats["black"])
    if SCENE:
        track_scene()
        rig_motion(parts)
    else:
        three_point(key=900, fill=250, rim=700, target=(0, 0, 0.4), size=3.0)
        world_color((0.18, 0.19, 0.21), 1.0)
        reflection_card("CardTop", (6, 2.5), (0, 0, 4.0), target=(0, 0, 0))
        bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
        g = bpy.context.object
        g.name = "Ground"
        assign(g, material("GroundMat", (0.25, 0.25, 0.26, 1), roughness=0.7))

    if TRACE:
        trace(parts)
        return
    if CHECK:
        from checks import run_checks
        run_checks(parts, os.path.join(OUT, "check"), VIEWS, measure_fn=measure)
        return
    report(bpy.context.scene.objects)
    fails = measure(parts)
    print("[measure]", "PASS" if not fails else "FAIL: " + "; ".join(fails))
    os.makedirs(OUT, exist_ok=True)
    tag = ("gloss_" if GLOSS else "") + LOOK + ("_final" if FINAL else "")
    path = os.path.join(OUT, f"w14_{VIEW}_{tag}.png")
    if VIEW == "ref":
        from camera_match import apply_camera
        cam = apply_camera(REF_CAM)
        if SCENE:
            cam.parent = bpy.data.objects["CarRig"]
            cam.matrix_parent_inverse = bpy.data.objects["CarRig"].matrix_world.inverted()
        sc_ = bpy.context.scene
        sc_.render.resolution_x, sc_.render.resolution_y = REF_SIZE
        sc_.render.resolution_percentage = 100 if FINAL else 50
        x0_, y0_, x1_, y1_ = REF_CROP              # render only the compared box
        sc_.render.use_border, sc_.render.use_crop_to_border = True, False
        sc_.render.border_min_x, sc_.render.border_max_x = x0_ / REF_SIZE[0], x1_ / REF_SIZE[0]
        sc_.render.border_min_y = 1 - y1_ / REF_SIZE[1]
        sc_.render.border_max_y = 1 - y0_ / REF_SIZE[1]
        if OVERLAY:
            sc_.render.film_transparent = True
            for nm in ("Ground", "Track"):
                if nm in bpy.data.objects:
                    bpy.data.objects[nm].hide_render = True
    else:
        loc, tgt, f = VIEWS[VIEW]
        camera(loc, target=tgt, focal_mm=f)
    render(path)
    if VIEW == "ref" and OVERLAY:
        overlay(path, os.path.join(OUT, "w14_overlay.png"))
    elif VIEW == "ref":
        import subprocess
        subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "compare.py"), path, REF,
                        os.path.join(OUT, f"compare_{tag}.png"), "--size", "1080x590",
                        "--crop", ",".join(map(str, REF_CROP))])
    save_blend(os.path.join(OUT, "w14.blend"))


if __name__ == "__main__":
    main()
