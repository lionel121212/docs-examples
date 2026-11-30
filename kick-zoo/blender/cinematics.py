"""
Kick Zoo - movie-style reveal cinematics, authored in Blender.

Every cinematic is a little Blender scene: block "set pieces" (storm clouds,
lightning, lava pillars, tentacles, a portal ring...) hang off animated empties,
plus three special empties:

  cam     where the camera is
  look    what the camera looks at
  animal  where the caught animal stands (it is shown hidden below the ground
          until its big moment)

Timed events (sky goes dark, the ground shakes, flashes, the title card...) are
listed per cinematic and played by the game at the right second.

The exporter samples every empty at 15 fps and writes the result in the same
format as the animal rigs (parts + a "Play" clip), so the game plays it with
BlockRig, and adds the camera / animal tracks and the events.

Blender (x, y, z) -> Roblox (-x, z, y); the animal faces -Y (the camera side).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_assets as BA  # noqa: E402

FPS = 30
STEP = 2            # export every 2nd frame (15 fps)
CINE_SCALE = 4.0    # Blender metres -> studs

M3 = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
M3T = M3.transposed()


def hexc(h):
    return BA.hexc(h)


def _fcurves(act):
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


class Cine:
    def __init__(self, name, seconds, mapping):
        self.name = name
        self.frames = int(seconds * FPS)
        self.mapping = mapping        # animals that use this cinematic
        self.nodes = []               # empties, index + 1 = bone index
        self.pieces = []              # (node index, local center, size, color, emit, rot)
        self.events = []
        self.const = []               # (node, frame) keys that should jump, not ease
        for n in ("cam", "look", "animal"):
            self.node(n)

    # -- building ------------------------------------------------------
    def node(self, name, loc=(0, 0, 0)):
        e = bpy.data.objects.new(self.name + "_" + name, None)
        e.empty_display_size = 0.3
        e.location = loc
        e.rotation_mode = "XYZ"
        bpy.context.scene.collection.objects.link(e)
        e["kz_node"] = name
        self.nodes.append(e)
        return e

    def get(self, name):
        for e in self.nodes:
            if e["kz_node"] == name:
                return e
        raise KeyError(name)

    def box(self, node, center, size, color, emit=0.0, rot=(0, 0, 0), taper=None):
        """A block that moves with `node`; center is relative to the node."""
        idx = self.nodes.index(node)
        self.pieces.append((idx, tuple(center), tuple(size), tuple(color[:3]), emit, tuple(rot)))
        # a real mesh too, so the scene can be looked at in Blender
        bpy.context.view_layer.update()
        w = node.matrix_world @ Vector(center)
        ob = BA.box("cine_" + node.name, tuple(w), size, color, emit=emit, rot=rot, taper=taper)
        ob.parent = node
        ob.matrix_parent_inverse = node.matrix_world.inverted()
        return ob

    def key(self, node, t, loc=None, rot=None, jump=False):
        f = int(round(t * FPS))
        if loc is not None:
            node.location = loc
            node.keyframe_insert("location", frame=f)
        if rot is not None:
            node.rotation_euler = rot
            node.keyframe_insert("rotation_euler", frame=f)
        if jump:
            self.const.append((node, f))

    def event(self, t, kind, **args):
        self.events.append({"t": round(t, 3), "k": kind, "a": args})

    def finish(self):
        for node, f in self.const:
            ad = node.animation_data
            if not ad or not ad.action:
                continue
            for fc in _fcurves(ad.action):
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) == f:
                        kp.interpolation = "CONSTANT"
        # the frame before a jump must also hold still
        for node in self.nodes:
            ad = node.animation_data
            if ad and ad.action:
                for fc in _fcurves(ad.action):
                    fc.extrapolation = "CONSTANT"

    # -- exporting -----------------------------------------------------
    def export(self):
        scn = bpy.context.scene
        scn.frame_set(0)
        bpy.context.view_layer.update()
        rest = [e.matrix_world.copy() for e in self.nodes]
        frames = list(range(0, self.frames + 1, STEP))
        if frames[-1] != self.frames:
            frames.append(self.frames)

        def cf(m):
            r = M3 @ m.to_3x3().normalized() @ M3T
            t = M3 @ m.to_translation() * CINE_SCALE
            q = r.to_quaternion()
            if q.w < 0:
                q.negate()
            return [round(t.x, 3), round(t.y, 3), round(t.z, 3),
                    round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)]

        parts = []
        for idx, c, s, col, emit, rot in self.pieces:
            local = (Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot[2], 4, "Z")
                     @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
            parts.append({
                "b": idx + 1,
                "cf": cf(rest[idx] @ local),
                "s": [round(s[0] * CINE_SCALE, 3), round(s[2] * CINE_SCALE, 3), round(s[1] * CINE_SCALE, 3)],
                "c": [int(round(v * 255)) for v in col],
                "n": emit > 0,
            })
        t = {}
        track = {"cam": [], "look": [], "animal": []}
        for f in frames:
            scn.frame_set(f)
            for i, e in enumerate(self.nodes):
                m = e.matrix_world
                t.setdefault(i + 1, []).append(cf(m @ rest[i].inverted()))
                if e["kz_node"] in track:
                    track[e["kz_node"]].append(cf(m))
        ident = [0, 0, 0, 0, 0, 0, 1]
        t = {k: v for k, v in t.items() if any(max(abs(a - b) for a, b in zip(smp, ident)) > 1e-3 for smp in v)}
        scn.frame_set(0)
        return {
            "len": self.frames / FPS,
            "parts": parts,
            "clips": {"Play": {"fps": FPS / STEP, "n": len(frames), "len": self.frames / FPS, "t": t}},
            "track": track,
            "events": self.events,
            "animals": self.mapping,
        }


def ring(c, node, n, radius, z, size, colors, emit=0.0, start=0.0):
    for i in range(n):
        a = start + i / n * 2 * math.pi
        c.box(node, (math.cos(a) * radius, math.sin(a) * radius, z), size,
              colors[i % len(colors)], emit=emit, rot=(0, 0, a))


HIDE = (0, 0, -40)   # a set piece waits here, under the ground


# ------------------------------------------------------------------------
CINEMATICS = {}


def cinematic(fn):
    CINEMATICS[fn.__name__] = fn
    return fn


@cinematic
def storm():
    """The sky turns black, lightning strikes, the animal dives out of the clouds."""
    c = Cine("storm", 6.5, ["thunderbird", "griffin"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    clouds = c.node("clouds", (0, 0, 7))
    ring(c, clouds, 10, 6.5, 0, (2.6, 1.6, 1.0), [hexc("#3a3f55"), hexc("#2a2e40")])
    ring(c, clouds, 6, 3.2, 0.4, (2.2, 1.6, 0.9), [hexc("#454b63")])
    c.key(clouds, 0, loc=(0, 0, 14), rot=(0, 0, 0))
    c.key(clouds, 1.2, loc=(0, 0, 7))
    c.key(clouds, 6.5, loc=(0, 0, 7.5), rot=(0, 0, 1.6))
    bolts = []
    for i, (x, y) in enumerate(((-3, 1.5), (3.5, 2), (0, 0))):
        b = c.node("bolt%d" % i, HIDE)
        z = 6.5
        for k in range(7):
            dx = 0.35 if k % 2 == 0 else -0.35
            c.box(b, (dx, 0, z - k * 0.95 - 0.45), (0.22, 0.22, 1.1), hexc("#fff59a"), emit=4.0, rot=(0, dx * 1.2, 0))
        bolts.append((b, x, y))
    for (b, x, y), t in zip(bolts, (1.0, 1.7, 2.55)):
        c.key(b, 0, loc=HIDE)
        c.key(b, t - 0.03, loc=HIDE, jump=True)
        c.key(b, t, loc=(x, y, 0), jump=True)
        c.key(b, t + 0.25, loc=(x, y, 0), jump=True)
        c.key(b, t + 0.28, loc=HIDE, jump=True)
        c.event(t, "flash", color=[255, 255, 200])
        c.event(t, "shake", amount=0.6, time=0.4)
        c.event(t, "boom", x=-x * CINE_SCALE, z=y * CINE_SCALE, size=6)
    # the animal swoops down from the clouds with a spin
    c.key(animal, 0, loc=(0, 0, 30), rot=(0, 0, 0))
    c.key(animal, 2.0, loc=(0, 1, 9), rot=(0, 0, 0))
    c.key(animal, 2.6, loc=(0, 0, 0), rot=(0, 0, 2 * math.pi))
    c.key(animal, 6.5, loc=(0, 0, 0), rot=(0, 0, 2 * math.pi))
    # camera: low and looking up into the storm, then follows the dive, then circles
    c.key(cam, 0, loc=(0, -8, 0.6))
    c.key(look, 0, loc=(0, 0, 8))
    c.key(cam, 2.0, loc=(1.5, -7, 1.2))
    c.key(look, 2.0, loc=(0, 1, 8))
    c.key(look, 2.7, loc=(0, 0, 0.8))
    c.key(cam, 3.0, loc=(2.5, -5.5, 1.0))
    c.key(cam, 6.5, loc=(-3.5, -5.0, 1.8))
    c.key(look, 6.5, loc=(0, 0, 1.0))
    c.event(0.0, "sky", clock=0.5, tint=[150, 160, 200], bright=-0.15)
    c.event(0.2, "rain", on=True)
    c.event(2.6, "flash", color=[255, 255, 255])
    c.event(2.6, "shake", amount=1.4, time=0.8)
    c.event(2.6, "dust", size=14)
    c.event(3.0, "title")
    c.event(5.6, "rain", on=False)
    c.event(5.8, "sky", reset=True)
    return c


@cinematic
def volcano():
    """The ground cracks and glows, lava erupts, the animal climbs out of a crater."""
    c = Cine("volcano", 6.5, ["dragon", "sun_tiger", "lion"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    cracks = c.node("cracks", (0, 0, -0.6))
    for i in range(10):
        a = i / 10 * 2 * math.pi
        for k in range(3):
            r = 1.6 + k * 1.3
            c.box(cracks, (math.cos(a) * r, math.sin(a) * r, 0), (1.3, 0.25, 0.1), hexc("#ff6a1a"), emit=3.0, rot=(0, 0, a + (0.3 if k % 2 else -0.3)))
    c.key(cracks, 0, loc=(0, 0, -0.6))
    c.key(cracks, 1.0, loc=(0, 0, -0.6))
    c.key(cracks, 1.6, loc=(0, 0, 0.03))
    crater = c.node("crater", (0, 0, -1.2))
    ring(c, crater, 12, 1.8, 0.12, (0.9, 0.7, 0.3), [hexc("#3b2a26"), hexc("#55382f")])
    ring(c, crater, 8, 1.2, 0.05, (0.8, 0.5, 0.15), [hexc("#ff7a1a")], emit=3.0)
    c.key(crater, 0, loc=(0, 0, -1.2))
    c.key(crater, 1.6, loc=(0, 0, -1.2))
    c.key(crater, 2.2, loc=(0, 0, 0))
    for i in range(4):
        a = i / 4 * 2 * math.pi + 0.4
        x, y = math.cos(a) * 5, math.sin(a) * 5
        p = c.node("lava%d" % i, (x, y, -9))
        for k in range(6):
            c.box(p, (0, 0, k * 1.2), (0.9 - k * 0.08, 0.9 - k * 0.08, 1.2), hexc("#ffb22e") if k % 2 else hexc("#ff4a14"), emit=3.0)
        t0 = 2.2 + i * 0.25
        c.key(p, 0, loc=(x, y, -9))
        c.key(p, t0, loc=(x, y, -9))
        c.key(p, t0 + 0.35, loc=(x, y, 0))
        c.key(p, t0 + 1.6, loc=(x, y, 0.4))
        c.key(p, t0 + 2.2, loc=(x, y, -9))
        c.event(t0, "boom", x=-x * CINE_SCALE, z=y * CINE_SCALE, size=8)
    rocks = []
    for i in range(8):
        a = i / 8 * 2 * math.pi
        r = c.node("rock%d" % i, (0, 0, -3))
        c.box(r, (0, 0, 0), (0.5, 0.5, 0.5), hexc("#4a3a36"))
        rocks.append((r, a))
    for r, a in rocks:
        c.key(r, 0, loc=(0, 0, -3), rot=(0, 0, 0))
        c.key(r, 2.6, loc=(0, 0, -3))
        c.key(r, 3.2, loc=(math.cos(a) * 3, math.sin(a) * 3, 4), rot=(2, 1, 0))
        c.key(r, 4.0, loc=(math.cos(a) * 6, math.sin(a) * 6, -1), rot=(4, 2, 0))
    c.key(animal, 0, loc=(0, 0, -6))
    c.key(animal, 2.6, loc=(0, 0, -3))
    c.key(animal, 3.2, loc=(0, 0, 0.3))
    c.key(animal, 3.5, loc=(0, 0, 0))
    c.key(cam, 0, loc=(0, -13, 6))
    c.key(look, 0, loc=(0, 0, 0))
    c.key(cam, 2.4, loc=(1.5, -8, 3))
    c.key(cam, 3.2, loc=(1.4, -4.2, 1.1))
    c.key(look, 3.2, loc=(0, 0, 1.0))
    c.key(cam, 6.5, loc=(-2.2, -3.4, 1.3))
    c.key(look, 6.5, loc=(0, 0, 0.8))
    c.event(0.0, "sky", clock=19.5, tint=[255, 150, 120], bright=-0.05)
    c.event(0.3, "shake", amount=0.5, time=2.0)
    c.event(1.6, "shake", amount=1.0, time=0.6)
    c.event(3.2, "flash", color=[255, 140, 40])
    c.event(3.2, "shake", amount=1.6, time=0.8)
    c.event(3.2, "dust", size=16)
    c.event(3.6, "title")
    c.event(5.9, "sky", reset=True)
    return c


@cinematic
def abyss():
    """The ground splits open, water bursts up, giant tentacles rise around it."""
    c = Cine("abyss", 6.5, ["kraken", "shark"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    for s in (1, -1):
        slab = c.node("slab%d" % (s + 1), (0, 0, 0))
        for k in range(4):
            c.box(slab, (s * 1.1, -2.25 + k * 1.5, -0.25), (2.2, 1.5, 0.5), hexc("#6a5a4a") if k % 2 else hexc("#7a6a58"))
        c.key(slab, 0, loc=(0, 0, 0))
        c.key(slab, 0.8, loc=(0, 0, 0))
        c.key(slab, 1.8, loc=(s * 2.6, 0, -0.2), rot=(0, s * 0.25, 0))
        c.key(slab, 6.5, loc=(s * 2.7, 0, -0.2), rot=(0, s * 0.25, 0))
    water = c.node("water", (0, 0, -6))
    for k in range(5):
        c.box(water, (0, 0, k * 1.0), (2.6 - k * 0.3, 2.6 - k * 0.3, 1.0), hexc("#4fb4ff"), emit=0.8)
    c.key(water, 0, loc=(0, 0, -6))
    c.key(water, 1.8, loc=(0, 0, -6))
    c.key(water, 2.4, loc=(0, 0, 0))
    c.key(water, 3.4, loc=(0, 0, -0.5))
    c.key(water, 4.0, loc=(0, 0, -6))
    for i in range(8):
        a = i / 8 * 2 * math.pi
        x, y = math.cos(a) * 4.5, math.sin(a) * 4.5
        segs = []
        prev = None
        for k in range(6):
            n = c.node("t%d_%d" % (i, k), (x, y, -8))
            c.box(n, (0, 0, 0.45), (0.6 - k * 0.07, 0.6 - k * 0.07, 0.95), hexc("#8a3cd6") if k % 2 else hexc("#b06cff"))
            segs.append(n)
        t0 = 2.0 + (i % 4) * 0.2
        for k, n in enumerate(segs):
            c.key(n, 0, loc=(x, y, -8))
            c.key(n, t0, loc=(x, y, -8))
            for j, tt in enumerate((t0 + 0.5, t0 + 1.2, t0 + 1.9, t0 + 2.6, 6.5)):
                sway = math.sin(j * 1.3 + i) * 0.35 * k
                c.key(n, tt, loc=(x + math.cos(a + 1.57) * sway, y + math.sin(a + 1.57) * sway, k * 0.9))
    c.key(animal, 0, loc=(0, 0, -6))
    c.key(animal, 2.2, loc=(0, 0, -3))
    c.key(animal, 2.8, loc=(0, 0, 0.8))
    c.key(animal, 3.2, loc=(0, 0, 0))
    c.key(cam, 0, loc=(0, -9, 2.5))
    c.key(look, 0, loc=(0, 0, 0))
    c.key(cam, 2.0, loc=(0, -6, 0.3))
    c.key(look, 2.0, loc=(0, 0, 1.0))
    c.key(look, 3.0, loc=(0, 0, 2.5))
    c.key(cam, 4.0, loc=(3, -5, 0.4))
    c.key(cam, 6.5, loc=(-1, -6.5, 3.5))
    c.key(look, 6.5, loc=(0, 0, 1.0))
    c.event(0.0, "sky", clock=6.0, tint=[150, 200, 230], bright=-0.1)
    c.event(0.8, "shake", amount=1.0, time=1.0)
    c.event(2.3, "splash", size=12)
    c.event(2.8, "shake", amount=1.3, time=0.6)
    c.event(3.3, "title")
    c.event(5.9, "sky", reset=True)
    return c


@cinematic
def rebirth():
    """A burning egg floats in the dark, fire spins around it, it bursts into a phoenix."""
    c = Cine("rebirth", 7.0, ["phoenix"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    shards = []
    for i in range(10):
        a = i / 10 * 2 * math.pi
        for h in (0.6, 1.4):
            n = c.node("egg%d_%d" % (i, int(h * 10)), (0, 0, 1.2))
            c.box(n, (math.cos(a) * 0.55, math.sin(a) * 0.55, h - 1.0), (0.45, 0.2, 0.8), hexc("#ff8a1a") if (i + int(h)) % 2 else hexc("#ffcc33"), emit=2.5, rot=(0, 0, a))
            shards.append((n, a, h))
    c.box(c.node("eggcore", (0, 0, 1.2)), (0, 0, 0), (0.6, 0.6, 1.1), hexc("#fff0a0"), emit=4.0)
    core = c.get("eggcore")
    for t, z in ((0, 0.4), (1.0, 1.4), (1.5, 1.2), (2.0, 1.45), (2.5, 1.2), (3.0, 1.5)):
        c.key(core, t, loc=(0, 0, z))
    c.key(core, 3.4, loc=(0, 0, 1.5), jump=True)
    c.key(core, 3.45, loc=HIDE, jump=True)
    for n, a, h in shards:
        for t, z in ((0, 0.4), (1.0, 1.4), (1.5, 1.2), (2.0, 1.45), (2.5, 1.2), (3.0, 1.5)):
            c.key(n, t, loc=(0, 0, z), rot=(0, 0, 0))
        c.key(n, 3.4, loc=(0, 0, 1.5))
        c.key(n, 4.2, loc=(math.cos(a) * 7, math.sin(a) * 7, 1.5 + h * 3), rot=(3, 2, 1))
        c.key(n, 4.25, loc=HIDE, jump=True)
    fire = c.node("firering", (0, 0, 0))
    ring(c, fire, 14, 3.4, 0.4, (0.5, 0.5, 0.9), [hexc("#ff4a14"), hexc("#ffb22e")], emit=3.0)
    c.key(fire, 0, loc=(0, 0, -2), rot=(0, 0, 0))
    c.key(fire, 1.0, loc=(0, 0, 0))
    c.key(fire, 3.4, loc=(0, 0, 0.5), rot=(0, 0, 6))
    c.key(fire, 4.4, loc=(0, 0, 6), rot=(0, 0, 9))
    c.key(fire, 4.5, loc=HIDE, jump=True)
    c.key(animal, 0, loc=HIDE)
    c.key(animal, 3.4, loc=HIDE, jump=True)
    c.key(animal, 3.45, loc=(0, 0, 0.9), jump=True)
    c.key(animal, 4.4, loc=(0, 0, 1.8), rot=(0, 0, 0))
    c.key(animal, 5.6, loc=(0, 0, 0), rot=(0, 0, 2 * math.pi))
    c.key(animal, 7.0, loc=(0, 0, 0), rot=(0, 0, 2 * math.pi))
    c.key(cam, 0, loc=(0, -3.5, 1.4))
    c.key(look, 0, loc=(0, 0, 1.0))
    c.key(cam, 3.3, loc=(0.6, -3.0, 1.6))
    c.key(look, 3.3, loc=(0, 0, 1.4))
    c.key(cam, 4.3, loc=(0, -9, 4))
    c.key(look, 4.3, loc=(0, 0, 2))
    c.key(cam, 7.0, loc=(3, -6, 1.2))
    c.key(look, 7.0, loc=(0, 0, 1.0))
    c.event(0.0, "sky", clock=0.0, tint=[255, 190, 150], bright=-0.25)
    c.event(1.0, "pulse", color=[255, 150, 50])
    c.event(2.0, "pulse", color=[255, 150, 50])
    c.event(3.0, "shake", amount=0.5, time=0.4)
    c.event(3.4, "flash", color=[255, 200, 90])
    c.event(3.4, "shake", amount=1.5, time=0.7)
    c.event(3.4, "firepillar", size=10)
    c.event(4.6, "title")
    c.event(6.4, "sky", reset=True)
    return c


@cinematic
def portal():
    """Everything goes dark and purple, a portal opens, the animal steps out of it."""
    c = Cine("portal", 6.5, ["void_cat", "crystal_wolf"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    blocks = []
    for i in range(18):
        a = i / 18 * 2 * math.pi
        n = c.node("p%d" % i, (0, 1.5, 2.6))
        c.box(n, (0, 0, 0), (0.5, 0.35, 0.5), hexc("#b04dff") if i % 2 else hexc("#29f0ff"), emit=3.0, rot=(0, a, 0))
        blocks.append((n, a))
    for n, a in blocks:
        end = (math.cos(a) * 2.4, 1.5, 2.6 + math.sin(a) * 2.4)
        c.key(n, 0, loc=(0, 1.5, -6))
        c.key(n, 0.6, loc=(0, 1.5, 2.6), rot=(0, 0, 0))
        c.key(n, 1.6, loc=end, rot=(0, 1, 0))
        c.key(n, 5.6, loc=end, rot=(0, 3, 0))
        c.key(n, 6.3, loc=(0, 1.5, 2.6), rot=(0, 4, 0))
        c.key(n, 6.4, loc=HIDE, jump=True)
    inner = c.node("inner", (0, 1.6, 2.6))
    for k in range(4):
        c.box(inner, (0, 0, 0), (3.6 - k * 0.8, 0.1 + k * 0.02, 3.6 - k * 0.8), hexc("#1a0b33") if k % 2 == 0 else hexc("#5a2a99"), emit=0.0 if k % 2 == 0 else 1.5, rot=(0, 0.785, 0))
    c.key(inner, 0, loc=HIDE)
    c.key(inner, 1.5, loc=HIDE, jump=True)
    c.key(inner, 1.55, loc=(0, 1.6, 2.6), rot=(0, 0, 0), jump=True)
    c.key(inner, 6.0, loc=(0, 1.6, 2.6), rot=(0, 6, 0))
    c.key(inner, 6.05, loc=HIDE, jump=True)
    for i in range(10):
        n = c.node("orb%d" % i, (0, 0, 0))
        c.box(n, (0, 0, 0), (0.3, 0.3, 0.3), hexc("#ffffff") if i % 3 == 0 else hexc("#29f0ff"), emit=4.0)
        a0 = i / 10 * 2 * math.pi
        for j in range(8):
            t = 1.0 + j * 0.6
            a = a0 + j * 0.9
            r = 4 - j * 0.45
            c.key(n, t, loc=(math.cos(a) * r, 1.5 + math.sin(a) * r * 0.3, 2.6 + math.sin(a) * r))
        c.key(n, 0, loc=HIDE)
        c.key(n, 0.95, loc=HIDE, jump=True)
    c.key(animal, 0, loc=HIDE)
    c.key(animal, 2.4, loc=HIDE, jump=True)
    c.key(animal, 2.45, loc=(0, 1.8, 0), jump=True)
    c.key(animal, 3.6, loc=(0, 0, 0))
    c.key(cam, 0, loc=(0, -8, 2))
    c.key(look, 0, loc=(0, 1.5, 2.4))
    c.key(cam, 2.4, loc=(0, -5, 1.6))
    c.key(look, 2.4, loc=(0, 1.5, 1.8))
    c.key(cam, 3.6, loc=(1.6, -3.6, 0.5))
    c.key(look, 3.6, loc=(0, 0, 0.9))
    c.key(cam, 6.5, loc=(-2.2, -4.5, 1.2))
    c.key(look, 6.5, loc=(0, 0, 1))
    c.event(0.0, "sky", clock=0.0, tint=[200, 160, 255], bright=-0.3)
    c.event(0.6, "shake", amount=0.4, time=1.0)
    c.event(1.55, "flash", color=[190, 120, 255])
    c.event(2.45, "shake", amount=1.0, time=0.5)
    c.event(3.6, "dust", size=10)
    c.event(3.7, "title")
    c.event(6.0, "sky", reset=True)
    return c


@cinematic
def assemble():
    """Alarm-red sky, metal plates fly in from everywhere, then a rocket stomp shockwave."""
    c = Cine("assemble", 6.5, ["mecha_rex", "golem"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    plates = []
    for i in range(16):
        a = i / 16 * 2 * math.pi
        h = 0.4 + (i % 4) * 0.45
        n = c.node("plate%d" % i, (0, 0, 0))
        c.box(n, (0, 0, 0), (0.7, 0.18, 0.5), hexc("#9aa6ba") if i % 2 else hexc("#4a5366"))
        plates.append((n, a, h))
    for n, a, h in plates:
        far = (math.cos(a) * 14, math.sin(a) * 14, 6 + h * 3)
        near = (math.cos(a) * 0.8, math.sin(a) * 0.8, h)
        t0 = 0.6 + (plates.index((n, a, h)) % 8) * 0.12
        c.key(n, 0, loc=far, rot=(2, 1, 0))
        c.key(n, t0, loc=far, rot=(2, 1, 0))
        c.key(n, t0 + 0.9, loc=near, rot=(0, 0, a))
        c.key(n, 2.9, loc=near, rot=(0, 0, a))
        c.key(n, 3.0, loc=HIDE, jump=True)
    shock = c.node("shock", (0, 0, 0))
    ring(c, shock, 20, 1.0, 0.15, (0.5, 0.2, 0.3), [hexc("#28e8ff")], emit=3.0)
    c.key(shock, 0, loc=HIDE)
    c.key(shock, 3.9, loc=HIDE, jump=True)
    c.key(shock, 3.95, loc=(0, 0, 0), jump=True)
    waves = []
    for i in range(12):
        a = i / 12 * 2 * math.pi
        n = c.node("wave%d" % i, (0, 0, 0))
        c.box(n, (0, 0, 0.2), (1.2, 0.25, 0.4), hexc("#ff4a3a"), emit=2.5, rot=(0, 0, a + math.pi / 2))
        waves.append((n, a))
    for n, a in waves:
        c.key(n, 0, loc=HIDE)
        c.key(n, 3.9, loc=HIDE, jump=True)
        c.key(n, 3.95, loc=(math.cos(a) * 1, math.sin(a) * 1, 0), jump=True)
        c.key(n, 4.8, loc=(math.cos(a) * 9, math.sin(a) * 9, 0))
        c.key(n, 4.85, loc=HIDE, jump=True)
    c.key(shock, 4.6, loc=(0, 0, 0))
    c.key(shock, 4.65, loc=HIDE, jump=True)
    c.key(animal, 0, loc=HIDE)
    c.key(animal, 2.95, loc=HIDE, jump=True)
    c.key(animal, 3.0, loc=(0, 0, 0), jump=True)
    c.key(animal, 3.5, loc=(0, 0, 1.4))
    c.key(animal, 3.9, loc=(0, 0, 0))
    c.key(cam, 0, loc=(6, -9, 5))
    c.key(look, 0, loc=(0, 0, 1))
    c.key(cam, 2.9, loc=(2, -5, 1.2))
    c.key(look, 2.9, loc=(0, 0, 1.0))
    c.key(cam, 3.9, loc=(0.8, -4, 0.3))
    c.key(look, 3.9, loc=(0, 0, 1.3))
    c.key(cam, 6.5, loc=(-4, -5, 1.6))
    c.key(look, 6.5, loc=(0, 0, 1.0))
    c.event(0.0, "sky", clock=21.0, tint=[255, 150, 150], bright=-0.1)
    c.event(0.2, "alarm", times=6)
    for k in range(8):
        c.event(1.4 + k * 0.12, "clank")
    c.event(3.0, "flash", color=[160, 255, 255])
    c.event(3.9, "flash", color=[255, 120, 90])
    c.event(3.9, "shake", amount=1.8, time=0.8)
    c.event(3.9, "dust", size=18)
    c.event(4.2, "title")
    c.event(5.9, "sky", reset=True)
    return c


@cinematic
def rainbow():
    """Night falls with stars, rainbow arches rise, the animal floats down on a beam of light."""
    c = Cine("rainbow", 6.5, ["unicorn"])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    cols = ["#ff4646", "#ffa028", "#ffe632", "#50e65a", "#3caaff", "#825aff", "#e65aff"]
    for j, col in enumerate(cols):
        arch = c.node("arch%d" % j, (0, 3 + j * 0.0, -12))
        R = 6.0 - j * 0.45
        for k in range(11):
            a = k / 10 * math.pi
            c.box(arch, (math.cos(a) * R, 0, math.sin(a) * R), (0.7, 0.4, 0.45), hexc(col), emit=1.8, rot=(0, -a + math.pi / 2, 0))
        t0 = 0.8 + j * 0.15
        c.key(arch, 0, loc=(0, 3, -12))
        c.key(arch, t0, loc=(0, 3, -12))
        c.key(arch, t0 + 0.9, loc=(0, 3, 0))
    beam = c.node("beam", (0, 0, 30))
    for k in range(8):
        c.box(beam, (0, 0, k * 2.0), (0.9, 0.9, 2.0), hexc("#fff6c8"), emit=3.0)
    c.key(beam, 0, loc=(0, 0, 30))
    c.key(beam, 2.0, loc=(0, 0, 30))
    c.key(beam, 2.4, loc=(0, 0, 0))
    c.key(beam, 4.6, loc=(0, 0, 0))
    c.key(beam, 5.0, loc=(0, 0, 30))
    for i in range(12):
        n = c.node("star%d" % i, (0, 0, 0))
        c.box(n, (0, 0, 0), (0.25, 0.25, 0.25), hexc("#ffffff"), emit=5.0)
        a = i / 12 * 2 * math.pi
        c.key(n, 0, loc=(math.cos(a) * 9, 6 + math.sin(a) * 3, 6 + (i % 3)))
        c.key(n, 6.5, loc=(math.cos(a + 0.6) * 9, 6 + math.sin(a + 0.6) * 3, 6 + (i % 3)))
    c.key(animal, 0, loc=(0, 0, 25))
    c.key(animal, 2.4, loc=(0, 0, 12), rot=(0, 0, 0))
    c.key(animal, 4.2, loc=(0, 0, 0.4), rot=(0, 0, 2 * math.pi))
    c.key(animal, 4.6, loc=(0, 0, 0), rot=(0, 0, 2 * math.pi))
    c.key(cam, 0, loc=(0, -12, 2))
    c.key(look, 0, loc=(0, 3, 3))
    c.key(cam, 2.4, loc=(-2, -8, 1.0))
    c.key(look, 2.4, loc=(0, 0, 8))
    c.key(look, 4.3, loc=(0, 0, 1.2))
    c.key(cam, 4.6, loc=(1.8, -4.5, 0.8))
    c.key(cam, 6.5, loc=(-1.5, -5, 1.4))
    c.key(look, 6.5, loc=(0, 0, 1.2))
    c.event(0.0, "sky", clock=0.0, tint=[220, 200, 255], bright=-0.2)
    c.event(2.4, "flash", color=[255, 250, 220])
    c.event(4.4, "sparkle", size=12)
    c.event(4.6, "shake", amount=0.6, time=0.4)
    c.event(4.8, "title")
    c.event(6.0, "sky", reset=True)
    return c


@cinematic
def giant():
    """Earthquake waves roll in, the ground bulges, and the GIANT bursts out of it."""
    c = Cine("giant", 6.5, [])
    cam, look, animal = c.get("cam"), c.get("look"), c.get("animal")
    tiles = []
    for ring_i in range(4):
        R = 2.0 + ring_i * 1.6
        n_t = 8 + ring_i * 4
        for k in range(n_t):
            a = k / n_t * 2 * math.pi
            n = c.node("tile%d_%d" % (ring_i, k), (0, 0, 0))
            c.box(n, (math.cos(a) * R, math.sin(a) * R, -0.2), (1.3, 1.3, 0.5), hexc("#8a6a48") if (k + ring_i) % 2 else hexc("#6a5038"), rot=(0, 0, a))
            tiles.append((n, ring_i, a))
    for n, ri, a in tiles:
        c.key(n, 0, loc=(0, 0, -1), rot=(0, 0, 0))
        for w in range(3):
            t = 0.4 + w * 0.8 + (3 - ri) * 0.12
            c.key(n, t, loc=(0, 0, 0))
            c.key(n, t + 0.15, loc=(0, 0, 0.5 + 0.2 * w), rot=(0.2 * math.cos(a), 0.2 * math.sin(a), 0))
            c.key(n, t + 0.35, loc=(0, 0, 0), rot=(0, 0, 0))
        c.key(n, 3.0, loc=(0, 0, 0))
        c.key(n, 3.3, loc=(math.cos(a) * 1.5, math.sin(a) * 1.5, 2.5 - ri * 0.4), rot=(1.5 * math.cos(a), 1.5 * math.sin(a), 0))
        c.key(n, 4.0, loc=(math.cos(a) * 3, math.sin(a) * 3, -1.5), rot=(3 * math.cos(a), 3 * math.sin(a), 0))
    c.key(animal, 0, loc=(0, 0, -8))
    c.key(animal, 3.0, loc=(0, 0, -5))
    c.key(animal, 3.4, loc=(0, 0, 0.8))
    c.key(animal, 3.8, loc=(0, 0, 0))
    c.key(cam, 0, loc=(0, -10, 3.5))
    c.key(look, 0, loc=(0, 0, 0))
    c.key(cam, 2.8, loc=(1, -7, 1.0))
    c.key(look, 2.8, loc=(0, 0, 0.5))
    c.key(cam, 3.4, loc=(0.6, -5.5, 0.2))
    c.key(look, 3.4, loc=(0, 0, 2.2))
    c.key(cam, 6.5, loc=(-2.5, -6, 0.3))
    c.key(look, 6.5, loc=(0, 0, 1.8))
    c.event(0.0, "sky", clock=18.2, tint=[255, 220, 170], bright=-0.05)
    for w in range(3):
        c.event(0.4 + w * 0.8, "shake", amount=0.5 + w * 0.3, time=0.5)
        c.event(0.4 + w * 0.8, "thud")
    c.event(3.3, "flash", color=[255, 210, 60])
    c.event(3.3, "shake", amount=2.0, time=1.0)
    c.event(3.3, "dust", size=22)
    c.event(3.8, "title")
    c.event(5.9, "sky", reset=True)
    return c


def build_all():
    out = {}
    for name, fn in CINEMATICS.items():
        BA.reset_scene()
        c = fn()
        c.finish()
        out[name] = c.export()
    return out
