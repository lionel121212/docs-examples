"""Pack every assets/**/*.glb into one assets/packed.json (base64) for hosts that
don't serve .glb files. The game uses it when window.KZ_PACKED is set."""
import base64
import glob
import json
import os

root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"))
out = {}
for path in sorted(glob.glob(os.path.join(root, "**", "*.glb"), recursive=True)):
    rel = os.path.relpath(path, os.path.dirname(root)).replace(os.sep, "/")
    with open(path, "rb") as f:
        out[rel] = base64.b64encode(f.read()).decode("ascii")
dest = os.path.join(root, "packed.json")
with open(dest, "w") as f:
    json.dump(out, f)
print(f"packed {len(out)} files -> {dest} ({os.path.getsize(dest)} bytes)")
