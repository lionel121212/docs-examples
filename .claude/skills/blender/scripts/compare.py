"""Side-by-side comparison of a render against a reference image.

Usage:
    /root/.venvs/bpy/bin/python compare.py RENDER REFERENCE OUT.png [--size 960x540] [--crop x0,y0,x1,y1]

--crop: render the reference's full frame (same aspect, any size), then compare only a box
of it (pixels of the reference frame), e.g. the subject without the app UI around it.

Writes OUT.png with the render on the left and the reference on the right,
and prints simple numbers:
  - mean absolute difference (0 = identical, 1 = opposite), after resize
  - silhouette IoU: how much of the object's outline matches
    (foreground = pixels darker or lighter than the background estimate)

The numbers are a rough signal. Look at the image before trusting them.
A low silhouette IoU with a good-looking render usually means the camera
or the proportions are off, not the shading.
"""
import sys

import numpy as np
from PIL import Image


def load(path, size):
    img = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
    return np.asarray(img).astype(np.float32) / 255.0


def silhouette(arr):
    # Background estimate from the corners; foreground = far from it.
    corners = np.concatenate([arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    dist = np.linalg.norm(arr - bg, axis=2)
    return dist > 0.12


def main():
    args = sys.argv[1:]
    if len(args) < 3:
        print(__doc__)
        raise SystemExit(2)
    render_path, ref_path, out_path = args[0], args[1], args[2]
    w, h = 960, 540
    if "--size" in args:
        w, h = map(int, args[args.index("--size") + 1].split("x"))
    if "--crop" in args:            # same box cut from both FULL frames (render resized to ref)
        x0, y0, x1, y1 = map(int, args[args.index("--crop") + 1].split(","))
        ref_full = Image.open(ref_path).convert("RGB")
        ren_full = Image.open(render_path).convert("RGB").resize(ref_full.size, Image.LANCZOS)
        crop = lambda im: np.asarray(im.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
                                     ).astype(np.float32) / 255.0
        a, b = crop(ren_full), crop(ref_full)
    else:
        a = load(render_path, (w, h))
        b = load(ref_path, (w, h))

    mad = float(np.mean(np.abs(a - b)))
    sa, sb = silhouette(a), silhouette(b)
    inter = np.logical_and(sa, sb).sum()
    union = np.logical_or(sa, sb).sum()
    iou = float(inter / union) if union else 0.0

    print(f"[compare] mean_abs_diff={mad:.4f}  silhouette_iou={iou:.3f}")

    canvas = np.concatenate([a, np.ones((h, 8, 3), np.float32), b], axis=1)
    Image.fromarray((canvas * 255).astype(np.uint8)).save(out_path)
    print("[compare] wrote", out_path)


if __name__ == "__main__":
    main()
