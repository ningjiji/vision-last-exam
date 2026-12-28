"""Fit the scanner data again by surface geometry before reading the defect measurements."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from scipy.optimize import linear_sum_assignment
from scipy.spatial.transform import Rotation
from scipy.cluster.hierarchy import linkage, fcluster

import recompute as raw

# Height gates (mm) remove the support and unrelated equipment.
# The anchor for each part differs from the original fit.
SETUP = {
    "1M2_B_Hole": (80, 13),
    "3M1_D_Hole": (200, 13),
    "3M2_C_Cut": (50, 13),
    "3M2C_D_Hole": (50, 9),
    "4M1_D_Cut": (145, 8),
    "HelicalGear2_A_Hole": (40, 9)
}


def support(points, rgb):
    """Independently estimate distance and tilt of the green support in the PLY."""
    r, g, b = np.moveaxis(rgb.astype(np.int16), 2, 0)
    keep = (g >= r + 4) & (g >= b + 3) & (points[:, :, 2] > 400)
    xyz = points[keep]
    rng = np.random.default_rng(410)
    triples = xyz[rng.integers(len(xyz), size=(800, 3))]
    normal = np.cross(triples[:, 1] - triples[:, 0], triples[:, 2] - triples[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1)[:, None], 1e-9)
    offsets = (normal * triples[:, 0]).sum(axis=1)
    sample = xyz[rng.integers(len(xyz), size=2300)]
    score = (abs(sample @ normal.T - offsets) < 1.0).sum(axis=0)
    pick = np.argmax(score * (abs(normal[:, 2]) > 0.65))
    n, d = normal[pick], offsets[pick]
    for tol in [1.25, 1., .8, .65]:
        inliers = xyz[abs(xyz @ n - d) < tol]
        n = np.linalg.eigh(np.cov(inliers.T))[1][:, 0]
        n *= np.sign(n[2])
        d = np.median(inliers @ n)
    ey = np.cross(n, [1, 0, 0])
    ey /= np.linalg.norm(ey)
    return np.column_stack((np.cross(ey, n), ey, n)), d, inliers


def yaw(angle):
    return Rotation.from_euler("z", angle, degrees=True).as_matrix()


def setup(part, scan, file):
    cloud = raw.read_cloud(file)
    colors = np.memmap(file, dtype=raw.VERTEX, mode="r", offset=cloud.offset,
                       shape=raw.GRID)["rgba"][:, :, :3]
    band = np.s_[80:940, 285:995]
    flat, plane_z, mat = support(cloud[band].astype(float) * 1000, colors[band])
    nominal = 45 * scan
    if part == "4M1_D_Cut" and scan >= 16:
        nominal += 180  # bracket was repositioned

    # Robust bounds, searching only near the nominal turn of this scan.
    def extent(delta):
        rot = flat @ yaw(nominal + delta)
        lo, hi = np.percentile(mat @ rot[:, :2], [.1, 99.9], axis=0)
        return (hi - lo).sum(), rot, (hi + lo) / 2

    _, rotation, center = min((extent(a) for a in np.arange(-11, 11.01, .5)), key=lambda a: a[0])
    if part == "HelicalGear2_A_Hole" and scan in (0, 5):
        # The bore replaces the mat center when the mat is barely visible.
        rotation = flat @ yaw(nominal + 3)
        u, v = (648, 456) if scan == 0 else (626, 440)
        points = cloud[v-16:v+17, u-16:u+17].reshape(-1, 3).astype(float) * 1000
        center = np.median(points[points[:, 2] > 400] @ rotation[:, :2], axis=0)
    translation = -np.r_[center, plane_z]
    if part == "4M1_D_Cut" and scan == 17:
        translation[1] += 22  # one side of the support is cropped

    # Extract smooth patches. Test tiles do not enter correspondence fitting.
    p = cloud[band].astype(float) * 1000 @ rotation + translation
    dx = p[1:-1, 2:] - p[1:-1, :-2]
    dy = p[2:, 1:-1] - p[:-2, 1:-1]
    normal = np.cross(dx, dy)
    norm = np.linalg.norm(normal, axis=-1)
    z = p[1:-1, 1:-1]
    valid = np.max(abs(z[:, :, :2]), axis=2) < 100
    valid &= (z[:, :, 2] < -3) & (z[:, :, 2] > -SETUP[part][0])
    valid &= (norm > .07) & (norm < 3)
    valid &= (np.linalg.norm(dx, axis=-1) < 2) & (np.linalg.norm(dy, axis=-1) < 2)
    i, j = np.where(valid)
    normal = normal[i, j] / norm[i, j, None]
    z = z[i, j]
    return z, normal, i, j, rotation, translation


def split(geometry, scan, fold):
    z, normal, i, j, rotation, translation = geometry

    # Excise a guard around test tiles so that normal differences cannot cross the split.
    def tile(i, j):
        return (i // 12 + 3 * (j // 12)) % 5 == fold

    test = tile(i, j)
    train = ~(test | tile(i+1, j) | tile(i-1, j) | tile(i, j+1) | tile(i, j-1))
    rng = np.random.default_rng(231 + scan)
    which = rng.permutation(np.flatnonzero(train))[:20000]
    held = rng.permutation(np.flatnonzero(test))[:5000]
    return z[which], normal[which], z[held], rotation, translation


def fit(x, n, y, m, r, t, steps, limit, planar=False):
    """Robust point-to-plane fit with a small translation and rotation prior."""
    tree = cKDTree(y)
    for i in range(steps):
        q = x @ r + t
        gate = max(1.75, limit * (.82 ** i))
        dist, index = tree.query(q, distance_upper_bound=gate)
        src = np.flatnonzero(dist < gate)
        dst = index[src]
        dot = ((n[src] @ r) * m[dst]).sum(axis=1)
        src, dst = src[dot > .65], dst[dot > .65]
        if len(dst) < 60:
            raise ValueError("Insufficient overlap")
        e = ((q[src] - y[dst]) * m[dst]).sum(axis=1)
        w = 1 / (1 + (e / max(.25, gate / 3))**2)
        A = np.column_stack([np.cross(q[src], m[dst]), m[dst]])
        use = [2, 3, 4] if planar else [0, 1, 2, 3, 4, 5]
        reg = np.diag([500, 500, 100, .1, .1, 1])[use][:, use]
        H = A[:, use]
        z = np.zeros(6)
        z[use] = np.linalg.solve((H.T * w) @ H + reg, -(H.T * w) @ e)
        D = Rotation.from_rotvec(z[:3]).as_matrix().T
        r, t = r @ D, t @ D + z[3:]
    return r, t


def register(part, scans, data):
    anchor = scans.index(SETUP[part][1])
    y, m = data[anchor][:2]
    poses = []
    for k, (x, n, *rest) in enumerate(data):
        r, t = np.eye(3), np.zeros(3)
        if k != anchor:
            r, t = fit(x[:3000], n[:3000], y, m, r, t, 25, 14, planar=True)
        poses.append((r, t))

    for _ in range(2):
        result = []
        for k, (x, n, *rest) in enumerate(data):
            r, t = poses[k]
            others = [i for i in range(len(data)) if i != k]
            y = np.concatenate([data[i][0] @ poses[i][0] + poses[i][1] for i in others])
            m = np.concatenate([data[i][1] @ poses[i][0] for i in others])
            r, t = fit(x[:4500], n[:4500], y, m, r, t, 12, 4)
            result.append((r, t))
        poses = result
    return poses


def exclusive_ward(centers, cameras, limit):
    """Ward merge costs, forbidding any join with two masks in one photo."""
    size = len(centers)
    member = np.eye(size, dtype=bool)
    seen = cameras[:, None] == np.unique(cameras)
    weight = np.ones(size)
    pos = centers.copy()
    while len(pos) > 1:
        w = weight[:, None]
        squared = np.sum((pos[:, None, :] - pos[None, :, :])**2, axis=2)
        cost = 2 * w * w.T / (w + w.T) * squared
        cost[seen @ seen.T] = np.inf
        i, j = np.unravel_index(np.argmin(cost), cost.shape)
        if cost[i, j] > limit**2:
            break
        pos[i] = (weight[i] * pos[i] + weight[j] * pos[j]) / (weight[i] + weight[j])
        weight[i] += weight[j]
        member[i] |= member[j]
        seen[i] |= seen[j]
        pos, weight, seen, member = (np.delete(a, j, axis=0) for a in (pos, weight, seen, member))
    return np.argmax(member, axis=0)


def injective(centers, cameras, labels):
    """Match all masks of each view simultaneously. No target count is supplied."""
    corrected = labels.copy()
    least_gap = np.inf
    for view in np.unique(cameras):
        here = cameras == view
        sites = np.unique(labels)
        prototypes = []
        for site in sites:
            others = (labels == site) & ~here
            use = others if others.any() else labels == site  # single-view fallback
            prototypes.append(centers[use].mean(axis=0))
        cost = cdist(centers[here], prototypes, metric="sqeuclidean")
        rows, cols = linear_sum_assignment(cost)
        corrected[np.flatnonzero(here)[rows]] = sites[cols]
        # Every different assignment omits at least one optimal edge.
        for i, j in zip(rows, cols):
            other = cost.copy()
            other[i, j] = np.inf
            try:
                alt = linear_sum_assignment(other)
            except ValueError:
                continue
            least_gap = min(least_gap, other[alt].sum() - cost[rows, cols].sum())
    return corrected, least_gap


def audit_clusters(centers, cameras, groups):
    result = []
    bad = set()
    tree = linkage(centers, method="ward")
    for height in (8., 8.25, 8.5):
        simple = fcluster(tree, height, criterion="distance")
        assigned, gap = injective(centers, cameras, simple)
        greedy = exclusive_ward(centers, cameras, height)
        collisions = (simple[:, None] == simple) & (cameras[:, None] == cameras)
        bad.update(map(tuple, np.argwhere(np.triu(collisions, 1))))
        stats = []
        for labels in (simple, assigned, greedy):
            changed = (labels[:, None] == labels) != (groups[:, None] == groups)
            stats.extend([len(set(labels)), np.triu(changed, 1).sum()])
        result.append([*stats, gap])
    return np.array(result), bad


def mask_points(root, views, files):
    """Re-read every source mask. Crop intersection determines membership."""
    samples, cameras, groups, names = [], [], [], []
    for i, (view, path) in enumerate(zip(views, files)):
        cloud = raw.read_cloud(path)
        l, t, r, b = view["crop"]
        for m in view["masks"]:
            with Image.open(raw.source(root, m)) as im:
                mask = np.asarray(im.convert("L")) > 127
            raw.check(mask[t:b, l:r].sum() == m["inside"], m["path"])
            if not mask[t:b, l:r].any():
                continue
            points = cloud[mask].astype(float) * 1000
            valid = np.isfinite(points).all(1) & (points != 0).any(1)
            raw.check(valid.any(), m["path"])
            samples.append(points[valid])
            cameras.append(i)
            groups.append(m["group"])
            names.append(view["file"][:3] + "#" + Path(m["path"]).stem.split("_")[-1])
    return samples, np.array(cameras), np.array(groups), names


def residuals(data, poses):
    """Held-out source samples to other views' training surfaces."""
    targets = [d[0] @ r + t for d, (r, t) in zip(data, poses)]
    errors = []
    for k, (d, (r, t)) in enumerate(zip(data, poses)):
        tree = cKDTree(np.concatenate(targets[:k] + targets[k+1:]))
        errors.append(tree.query(d[2] @ r + t)[0])
    return np.concatenate(errors)


def audit_part(root, part, views):
    files = [raw.source(root, v["cloud"]) for v in views]
    scans = [v["scan"] for v in views]
    geometry = [setup(part, scan, path) for scan, path in zip(scans, files)]
    trials = []
    for split_id in range(5):
        data = [split(g, s, split_id) for g, s in zip(geometry, scans)]
        poses = register(part, scans, data)
        trials.append((data, poses))
    # No mask, saved transform or identity was used by the fitting functions.
    samples, cameras, groups, names = mask_points(root, views, files)
    metrics, diagnostics = [], []
    for split_id, (data, poses) in enumerate(trials):
        initial = [(np.eye(3), np.zeros(3)) for v in views]
        saved = []
        for v, (_, _, _, R, T) in zip(views, data):
            A = R.T @ v["R"]
            saved.append((A, v["T"] - T @ A))
        e = [residuals(data, version) for version in (initial, saved, poses)]
        metrics.append(e)
        centers = []
        for points, index in zip(samples, cameras):
            R, T = data[index][3:]
            r, t = poses[index]
            centers.append(np.median((points @ R + T) @ r + t, axis=0))
        stats, bad = audit_clusters(np.array(centers), cameras, groups)
        diagnostics.append(stats)
        if bad:
            print("  split", split_id, "raw Ward collisions",
                  ", ".join(f"{names[i]} + {names[j]}" for i, j in sorted(bad)))
        for height, row in zip((8., 8.25, 8.5), stats):
            if any(row[i] for i in (1, 3, 5)):
                print(f"  split {split_id} h={height:g} sites/disagreements",
                      " ".join(f"{int(row[k])}/{int(row[k+1])}" for k in (0,2,4)))
    return np.concatenate(metrics, axis=1), np.array(diagnostics), len(groups)


def summarize(errors, stats):
    print("  surface N", errors.shape[1], "median / p90 mm / pct within 2 mm")
    for name, dist in zip(("initial", "saved", "refit"), errors):
        a, b = np.percentile(dist, (50, 90))
        print(f"    {name:<7} {a:6.3f} {b:6.3f} {100*np.mean(dist<=2):5.1f}")
    print("  sites across 15 trials / trials with identical partition")
    for k, method in enumerate(("Ward", "assignment", "greedy")):
        count = stats[:, :, 2*k].astype(int)
        ok = (stats[:, :, 2*k+1] == 0).sum()
        print(f"    {method:<10} {count.min()}..{count.max()} / {ok}")
    print(f"  minimum assignment cost gap {stats[:, :, 6].min():.3f} square mm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True, help="Root of the 3D-ADAM records")
    args = parser.parse_args()
    views = json.loads((raw.HERE / "scans.json").read_text(encoding="utf-8"))["views"]
    raw.check(set(v["part"] for v in views) == set(SETUP), "Unexpected specimens")
    errors, stats, n = [], [], 0
    for part in SETUP:
        print(part, flush=True)
        e, s, m = audit_part(args.raw, part, [v for v in views if v["part"] == part])
        summarize(e, s)
        errors.append(e)
        stats.append(s)
        n += m
    print(f"Pooled {len(views)} views and {n} observations")
    total = np.sum(stats, axis=0)
    total[:, :, 6] = np.min(stats, axis=0)[:, :, 6]
    summarize(np.concatenate(errors, axis=1), total)


if __name__ == "__main__":
    main()
