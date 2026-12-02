"""GREEN check #3: a speedboat using only the detail tools documented in SKILL.md."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from blendlib import *
from qa_mesh import report

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp"
os.makedirs(OUT, exist_ok=True)
new_scene()
set_render(960, 540, samples=32)

# Hull: 5 m, pointed bow at +X, PCHIP width and depth.
HW = [(-2.5, 0.85), (-1.0, 0.95), (0.8, 0.85), (2.0, 0.40), (2.5, 0.05)]
KEEL = [(-2.5, 0.25), (0.0, 0.0), (2.0, 0.15), (2.5, 0.45)]
st = []
for i in range(48):
    x = -2.5 + 5.0 * i / 47
    hw, keel = smooth_curve(x, HW), smooth_curve(x, KEEL)
    pts = []
    for k in range(32):
        a = 2 * math.pi * k / 32
        c, s = math.cos(a), math.sin(a)
        y = hw * math.copysign(abs(c) ** 0.5, c)
        z = keel + 0.45 + (0.6 - keel * 0.4) * math.copysign(abs(s) ** 0.7, s) * 0.5
        pts.append((y, z))
    st.append((x, pts))
hull = loft_sections("Hull", st)
smooth(hull)

# Chrome rail around the deck edge: points just inside the outline, dropped onto the deck.
rail_pts = []
for i in range(80):
    x = -2.3 + 4.4 * i / 79
    rail_pts.append((x, smooth_curve(x, HW) * 0.85, 3.0))
rail_pts += [(p[0], -p[1], p[2]) for p in reversed(rail_pts)]
on_deck = surface_points(hull, rail_pts, offset=0.12, mode='DOWN')
rail = tube_along("Rail", on_deck, radius=0.018, closed=True)
posts = []
for j, p in enumerate(on_deck[::10]):
    base = surface_points(hull, [(p[0], p[1], 3.0)], offset=0.0, mode='DOWN', on_miss='skip')
    if base:                      # no post where the deck ends under the rail
        posts.append(strut(f"RailPost_{j}", base[0], p, radius=0.012))

# Side vents and a waterline groove.
vents = []
for side in (-1, 1):
    v = detail_strips(f"Vents_{side}", (0.03, 0.12), (-1.4, side * 2.0, 0.55),
                      count=8, step=(0.07, 0, 0), facing='Y')
    vents.append(surface_detail(v, hull, offset=0.0005, thickness=0.008))
wl = [(-2.4 + 4.6 * i / 99, 2.0, 0.40) for i in range(100)]
groove = tube_along("Waterline", surface_points(hull, wl, offset=-0.002), radius=0.006)

assign(hull, material("HullGloss", (0.85, 0.85, 0.88, 1), metallic=0.3, roughness=0.15, coat=1.0))
chrome = material("Chrome", (0.9, 0.9, 0.9, 1), metallic=1.0, roughness=0.1)
for o in [rail] + posts + vents:
    assign(o, chrome)
assign(groove, material("Groove", (0.01, 0.01, 0.012, 1), roughness=0.6))
for o in [hull, rail, groove] + posts + vents:
    active(o)
three_point(key=900, fill=250, rim=700, target=(0, 0, 0.5), size=3.0)
world_color((0.02, 0.02, 0.025), 1.0)
reflection_card("CardTop", (8, 3), (0, 0, 5.0), target=(0, 0, 0))
report(bpy.context.scene.objects)
camera((5.5, -5.5, 3.2), target=(0, 0, 0.5), focal_mm=40)
render(os.path.join(OUT, "boat.png"))
