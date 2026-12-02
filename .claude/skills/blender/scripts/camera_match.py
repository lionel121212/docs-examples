"""Match a camera to a reference image from point pairs (3D model point -> 2D pixel).

    from camera_match import solve_camera, apply_camera
    cam = solve_camera(pairs, (1080, 2340), guess=dict(loc=(0, -6, 1.5), target=(0, 0, 0.4)))
    apply_camera(cam)              # creates/updates the scene camera (sensor fit HORIZONTAL)

pairs: [((x, y, z), (px, py)), ...], pixels from the top-left of the FULL reference frame.
Pick points you can find on both: wheel centres, tyre tops and bottoms, the top of a mast,
wing corners. Six or more, spread over the frame. Prints the error per point (pixels): a
point with a big error is usually picked wrong or modelled in the wrong place.
Pure numpy (Nelder-Mead), no scipy needed. Works outside Blender too (apply needs bpy).
"""
import math

import numpy as np


def _look_rot(loc, target, roll):
    f = np.array(target, float) - np.array(loc, float)
    f /= np.linalg.norm(f)
    up = np.array([0, 0, 1.0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll)
    r, u = c * r + s * u, -s * r + c * u
    return np.stack([r, u, -f], axis=1)          # columns: camera X, Y, Z in world


def project(params, pts, size):
    loc, target, roll, lens = params[:3], params[3:6], params[6], params[7]
    R = _look_rot(loc, target, roll)
    w, h = size
    fpx = lens / 36.0 * w
    out = []
    for p in pts:
        q = R.T @ (np.array(p, float) - loc)
        z = -q[2]
        if z <= 1e-6:
            out.append((1e6, 1e6))
            continue
        out.append((w / 2 + fpx * q[0] / z, h / 2 - fpx * q[1] / z))
    return np.array(out)


def _nelder_mead(f, x0, step, iters=6000, tol=1e-9):
    n = len(x0)
    simplex = [np.array(x0, float)]
    for i in range(n):
        x = np.array(x0, float)
        x[i] += step[i]
        simplex.append(x)
    vals = [f(x) for x in simplex]
    for _ in range(iters):
        order = np.argsort(vals)
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol:
            break
        c = np.mean(simplex[:-1], axis=0)
        xr = c + (c - simplex[-1]); fr = f(xr)
        if fr < vals[0]:
            xe = c + 2 * (c - simplex[-1]); fe = f(xe)
            simplex[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]:
            simplex[-1], vals[-1] = xr, fr
        else:
            xc = c + 0.5 * (simplex[-1] - c); fc = f(xc)
            if fc < vals[-1]:
                simplex[-1], vals[-1] = xc, fc
            else:
                simplex = [simplex[0] + 0.5 * (s - simplex[0]) for s in simplex]
                vals = [f(s) for s in simplex]
    i = int(np.argmin(vals))
    return simplex[i], vals[i]


def solve_camera(pairs, size, guess=None, fix_lens=None, restarts=6):
    """Returns dict(loc, target, roll, lens, rms, errors)."""
    g = guess or {}
    pts3 = [p for p, _ in pairs]
    px = np.array([q for _, q in pairs], float)
    x0 = np.array([*g.get("loc", (0, -6, 1.5)), *g.get("target", (0, 0, 0.4)),
                   g.get("roll", 0.0), fix_lens or g.get("lens", 35.0)])

    def cost(x):
        if fix_lens:
            x = x.copy(); x[7] = fix_lens
        if x[7] < 8 or x[7] > 400:
            return 1e12
        d = project(x, pts3, size) - px
        return float(np.mean(np.sum(d * d, axis=1)))

    best, bv = x0, cost(x0)
    step = np.array([1.0, 1.0, 0.5, 0.3, 0.3, 0.2, 0.05, 8.0])
    for _ in range(restarts):
        x, v = _nelder_mead(cost, best, step)
        if v < bv:
            best, bv = x, v
        step = step * 0.5
    if fix_lens:
        best[7] = fix_lens
    err = np.linalg.norm(project(best, pts3, size) - px, axis=1)
    res = dict(loc=tuple(best[:3]), target=tuple(best[3:6]), roll=float(best[6]),
               lens=float(best[7]), rms=float(math.sqrt(bv)), errors=[float(e) for e in err])
    print(f"[camera_match] rms {res['rms']:.1f}px lens {res['lens']:.1f}mm loc "
          f"({', '.join(f'{v:.2f}' for v in res['loc'])}) target "
          f"({', '.join(f'{v:.2f}' for v in res['target'])}) roll {math.degrees(res['roll']):.2f}deg")
    print("[camera_match] error per point (px):", " ".join(f"{e:.1f}" for e in err))
    return res


def apply_camera(res, name="Camera"):
    import bpy
    from mathutils import Matrix
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        data = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.sensor_width = 36.0
    cam.data.lens = res["lens"]
    R = _look_rot(res["loc"], res["target"], res["roll"])
    m = Matrix([list(R[0]) + [res["loc"][0]], list(R[1]) + [res["loc"][1]],
                list(R[2]) + [res["loc"][2]], [0, 0, 0, 1]])
    cam.matrix_world = m
    return cam


def backproject(res, size, px, py, axis='y', value=0.0):
    """The 3D point where the ray through reference pixel (px, py) meets the plane
    axis = value (e.g. axis 'y', value -0.5 for a side plate). Use it to read heights,
    lengths and decal positions off the reference once the camera is matched."""
    loc = np.array(res["loc"], float)
    R = _look_rot(res["loc"], res["target"], res["roll"])
    w, h = size
    fpx = res["lens"] / 36.0 * w
    d = R @ np.array([(px - w / 2) / fpx, -(py - h / 2) / fpx, -1.0])
    k = {'x': 0, 'y': 1, 'z': 2}[axis]
    t = (value - loc[k]) / d[k]
    return tuple(loc + t * d)
