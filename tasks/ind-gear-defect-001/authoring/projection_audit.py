"""Reviewer-only cross-validation on annotated *2D* landmarks.

Use the same environment as recompute.py. No cloud, depth value, registered
centroid, fitted 3D pose or answer key enters this calculation. The proposed
part and track labels, visibility, pixel locations and rough angle seeds ARE
given. This is a conditional consistency test, not a blind detector or solver.
"""
import argparse
from collections import defaultdict
from itertools import combinations
import json
import os
from pathlib import Path

for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import numpy as np
from PIL import Image
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.spatial.transform import Rotation


# Approximate z and x rotations (degrees), chosen during exploration of
# 2D track layouts and photos. Initialization and regularization only.
SEEDS = [
    ("21 13 37 05 11 31 01", [0, 90, -135, -45, 90, -135, -45], [32]*4 + [-14]*3),
    ("28 17 32 09 03 29", [0, 40, -135, -45, 90, -135], [32]*4 + [-14]*2),
    ("10 23 08 06 18 30", [0, 90, -135, -45, 90, -135], [32]*3 + [-14]*3),
    ("34 36 25 07 20 12", [0, 90, -135, 45, 180, -45], [32]*3 + [-14]*3),
    ("19 16 26 24 22 14", [0, 180, 0, 135, -135, 0], [32]*2 + [-14]*2 + [-34]*2),
    ("04 02 33 35 15 27", [0, 90, -135, 45, 180, -45], [32]*3 + [-14]*3),
]
ANGLES = {"V"+v: (z, x) for views, az, tilt in SEEDS
          for v, z, x in zip(views.split(), az, tilt)}


def read(task):
    specimens = defaultdict(dict)
    views = json.loads((task / "authoring/scans.json").read_text(encoding="utf8"))["views"]
    for view in views:
        name = Path(view["file"]).stem
        with Image.open(task / "environment/assets" / view["file"]) as image:
            size = np.array(image.size)
        pts = {}
        for m in view["masks"]:
            if not m["inside"]:
                continue
            p = np.asarray(m["xy"], float)
            if (p < 0).any() or (p >= size).any() or m["group"] in pts:
                raise ValueError((name, m["group"]))
            pts[m["group"]] = p - size / 2
        specimens[view["part"]][name] = pts
    for part, frames in specimens.items():
        groups = sorted(set().union(*frames.values()))
        obs = np.array([[points.get(g, [np.nan]*2) for g in groups]
                        for points in frames.values()])
        yield part, list(frames), groups, obs


def solve(A, y, cutoff=.001):
    return np.linalg.lstsq(A, y, rcond=cutoff)[0]


def cameras(obs, seed):
    """Fit scaled orthographic image projections on retained tracks only."""
    n = len(obs)
    valid = np.isfinite(obs[..., 0])
    i, j = np.where(valid)
    R = Rotation.from_euler("zx", seed, degrees=True)
    W = R.as_matrix()[:, :2]
    t = np.nanmean(obs, axis=1)
    xyz = np.array([solve(W[v].reshape(-1, 3), (p[v]-t[v]).ravel(), .2)
                    for p, v in zip(obs.transpose(1, 0, 2), valid.T)])
    start = np.r_[R.as_rotvec().ravel(), t.ravel(), np.ones(n), xyz.ravel()]

    def unpack(x):
        rot = x[:3*n].reshape(n, 3)
        offset = x[3*n:5*n].reshape(n, 2)
        scale = x[5*n:6*n]
        shape = x[6*n:].reshape(-1, 3)
        return rot, offset, scale, shape

    def matrices(a):
        return Rotation.from_rotvec(a.reshape(-1, 3)).as_matrix()[:, :2]

    def residual(x):
        a, offset, scale, shape = unpack(x)
        P = matrices(a) * scale[:, None, None]
        pred = (P @ shape.T).transpose(0, 2, 1) + offset[:, None]
        return np.r_[(pred[i, j]-obs[i, j]).ravel(),
                     6*(x[:3*n]-start[:3*n]), 200*(scale-1)]

    def jac(x):
        # Only the small rotation blocks need numerical differentiation.
        a, _, scale, shape = unpack(x)
        W = matrices(a)
        h = 1.e-6 * np.eye(3)
        dW = (matrices(a[:, None]+h)-matrices(a[:, None]-h)).reshape(n, 3, 2, 3) / 2.e-6
        rows = np.arange(len(i))
        J = np.zeros((len(i), 2, len(x)))
        for k in range(3):
            J[rows, :, i*3+k] = np.einsum("nab,nb->na", dW[i, k], shape[j])*scale[i, None]
            J[rows, :, 6*n+j*3+k] = W[i, :, k]*scale[i, None]
        J[rows, 0, 3*n+i*2] = 1
        J[rows, 1, 3*n+i*2+1] = 1
        J[rows, :, 5*n+i] = np.einsum("nab,nb->na", W[i], shape[j])
        prior = np.zeros((4*n, len(x)))
        prior[:3*n, :3*n] = np.eye(3*n)*6
        prior[3*n:, 5*n:6*n] = np.eye(n)*200
        return np.vstack([J.reshape(-1, len(x)), prior])

    fit = least_squares(residual, start, jac=jac, max_nfev=120, x_scale="jac", ftol=1.e-7)
    if not fit.success:
        raise RuntimeError(fit.message)
    a, t, s, _ = unpack(fit.x)
    return matrices(a)*s[:, None, None], t


def check(frames, groups, obs):
    seed = [ANGLES[f] for f in frames]
    visible = np.isfinite(obs[..., 0])
    repeats = visible.sum(axis=0) >= 2
    n, m = visible.shape
    costs = np.full((n, m, m), np.nan)
    for k in np.where(repeats)[0]:
        W, t = cameras(obs[:, repeats & (np.arange(m) != k)], seed)
        for i in np.where(visible[:, k])[0]:
            # Estimate the point using this track in all views except i.
            train = visible[:, k] & (np.arange(n) != i)
            A = W[train].reshape(-1, 3)
            y = (obs[train, k]-t[train]).ravel()
            delta = obs[i] - t[i] - W[i] @ solve(A, y, .01)
            if train.sum() == 1:
                # A single source view defines a line, not a target point.
                axis = W[i] @ np.cross(A[0], A[1])
                axis /= np.linalg.norm(axis)
                delta -= np.outer(delta @ axis, axis)
            costs[i, k] = np.linalg.norm(delta, axis=1)

    assignments = []
    for i, frame in enumerate(frames):
        rows = np.where(visible[i] & repeats)[0]
        cols = np.where(visible[i])[0]
        # Order available detections spatially, including singletons.
        cols = cols[np.argsort(obs[i, cols, 0], kind="stable")]
        block = costs[i, rows][:, cols]
        a, b = linear_sum_assignment(block)
        total = block[a, b].sum()
        # Every different assignment must omit at least one winning edge.
        others = []
        for r, c in zip(a, b):
            tmp = block.copy()
            tmp[r, c] = np.inf
            others.append(tmp[linear_sum_assignment(tmp)].sum())
        best = cols[block.argmin(axis=1)]
        assignments.append({
            "frame": frame, "runner_up_gap": float(min(others)-total),
            "targets": len(rows),
            "wrong_nearest": [[groups[k], groups[l]] for k, l in zip(rows, best) if k != l],
            "wrong_assigned": [[groups[k], groups[l]] for k, l in zip(rows, cols[b]) if k != l],
        })

    merges = []
    for k, l in combinations(range(m), 2):
        if (visible[:, k] & visible[:, l]).any():
            continue
        fit = repeats.copy()
        fit[[k, l]] = False
        W, t = cameras(obs[:, fit], seed)

        def sse(*sites):
            A = np.vstack([W[visible[:, r]].reshape(-1, 3) for r in sites])
            y = np.concatenate([(obs[visible[:, r], r]-t[visible[:, r]]).ravel() for r in sites])
            # Full least squares to minimize the residual even at small baselines.
            res = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
            return res @ res

        count = int(visible[:, [k, l]].sum())
        merges.append({"pair": [groups[k], groups[l]], "marks": count,
                       "separate_rms": float(np.sqrt((sse(k)+sse(l))/count)),
                       "merged_rms": float(np.sqrt(sse(k, l)/count))})
    return {"views": assignments, "disjoint": merges, "pairs": m*(m-1)//2}


def summary(run):
    views = [v for part in run.values() for v in part["views"]]
    pairs = [v for part in run.values() for v in part["disjoint"]]
    return {"views": len(views), "repeated_observations": sum(v["targets"] for v in views),
            "wrong_nearest": sum(len(v["wrong_nearest"]) for v in views),
            "wrong_assigned": sum(len(v["wrong_assigned"]) for v in views),
            "all_correct_views": sum(not v["wrong_assigned"] for v in views),
            "min_assignment_gap": min(v["runner_up_gap"] for v in views),
            "same_specimen_pairs": sum(part["pairs"] for part in run.values()),
            "disjoint_pairs": len(pairs),
            "max_separate_rms": max(p["separate_rms"] for p in pairs),
            "min_merged_rms": min(p["merged_rms"] for p in pairs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path, help="Task root")
    parser.add_argument("--jitter", type=int, default=0, help="Additional trials at ±1 px per axis")
    args = parser.parse_args()
    cases = list(read(args.task))
    base = {p: check(f, g, o) for p, f, g, o in cases}
    rng = np.random.default_rng(348)
    jitter = []
    for _ in range(args.jitter):
        run = {p: check(f, g, o+rng.uniform(-1, 1, o.shape)) for p, f, g, o in cases}
        trial = summary(run)
        trial["changed_assignments"] = {v["frame"]: v["wrong_assigned"]
                                        for part in run.values() for v in part["views"]
                                        if v["wrong_assigned"]}
        jitter.append(trial)
    print(json.dumps({"summary": summary(base), "parts": base, "jitter": jitter},
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
