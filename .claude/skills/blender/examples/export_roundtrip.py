import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import bpy
from blendlib import *
from export import export_model, verify_export
OUT = (sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/blender_out") + "/export"
results = {}
for fmt in (".glb", ".fbx", ".usdc", ".obj"):
    new_scene()
    a = box("Body", (2.0, 1.0, 0.5), location=(0, 0, 0.25)); bevel(a, width=0.02)
    b = cylinder("Pin", 0.1, 0.8, location=(0.6, 0, 0.9))
    assign(a, material("Red", (0.6, 0.05, 0.05, 1))); assign(b, material("Grey", (0.5, 0.5, 0.5, 1)))
    export_model(OUT + "/test" + fmt, [a, b], target="unity")
    # Whole assembly: x 2.0, y 1.0, z from 0 to 1.3
    results[fmt] = verify_export(OUT + "/test" + fmt, expected_count=2, expected_dims=(2.0, 1.0, 1.3))
print("SUMMARY", {k: ("PASS" if not v else v) for k, v in results.items()})
