"""Reconstruct the submitted poses from the selected Nano PLYs, without labels.

Run from the task root with python3 authoring/replay_poses.py --raw DATA_ROOT.
This preserves the original acquisition priors, initial offsets and rounding.
See also the separate alternative-pose experiment described in repro.md.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

from recompute import HERE, GRID, VERTEX, check, read_cloud, source, verified

# Specimen -> (reference scan number, maximum height in mm).
SETUP = {
    "1M2_B_Hole": (10, 70),
    "3M1_D_Hole": (0, 199),
    "3M2_C_Cut": (10, 45),
    "3M2C_D_Hole": (12, 45),
    "4M1_D_Cut": (4, 140),
    "HelicalGear2_A_Hole": (12, 36),
}


def support(xyz, rgb):
    """Estimate the plane and square orientation in the scanner frame."""
    red, green, blue = np.asarray(rgb, dtype=np.int16).transpose(2, 0, 1)
    inside = np.zeros(GRID, bool)
    inside[80:940, 285:995] = True
    ok = inside & (green > red + 3) & (green > blue + 2)
    x = xyz[ok & np.isfinite(xyz[:, :, 0])]
    check(len(x) >= 50, "Support not found")
    rng = np.random.default_rng(100)
    u = x[rng.integers(len(x), size=(500, 3))]
    q = np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])
    q /= np.maximum(1e-8, np.linalg.norm(q, axis=1))[:, None]
    h = np.einsum("ij,ij->i", q, u[:, 0])
    good = np.abs(q[:, 2]) > .55
    q, h = q[good], h[good]
    probe = x[rng.integers(len(x), size=1300)]
    n = (np.abs(probe @ q.T - h) < 1.5).sum(0).argmax()
    normal, d = q[n], h[n]
    for width in (1.5, .85, .7):
        xf = x[np.abs(x @ normal - d) < width]
        m = xf.mean(0)
        normal = np.linalg.eigh((xf - m).T @ (xf - m))[1][:, 0]
        if normal[2] < 0:
            normal = -normal
        d = m @ normal
    z = xf @ frame(normal)[:, :2]

    def bounds(a):
        rr = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        lo, hi = np.percentile(z @ rr, [.15, 99.85], axis=0)
        return (hi - lo).sum(), (lo + hi) @ rr.T / 2

    scores = [bounds(a) for a in np.deg2rad(np.arange(-45, 45, .5))]
    k = min(range(len(scores)), key=lambda j: scores[j][0])
    origin = np.r_[scores[k][1], d].round(3)
    normal = normal.round(4)
    return frame(normal / np.linalg.norm(normal)), origin, k * .5 - 45


def frame(normal):
    y = np.cross(normal, [1, 0, 0])
    y /= np.linalg.norm(y)
    return np.array([np.cross(y, normal), y, normal]).T


def initial(part, scan, path):
    raw = read_cloud(path)
    rgba = np.memmap(path, dtype=VERTEX, offset=raw.offset, shape=GRID, mode="r")["rgba"]
    xyz = np.array(raw, dtype=float)
    xyz[(xyz == 0).all(2)] = np.nan
    xyz *= 1000
    rot, t, phi = support(xyz, rgba[:, :, :3])
    yaw = phi + 90 * round((45 * scan - phi) / 90)
    if part == "4M1_D_Cut" and scan >= 16:
        yaw += 180
    bore = part == "HelicalGear2_A_Hole" and scan in (0, 5)
    if bore:
        yaw = 45 * scan + 3
    turn = Rotation.from_euler("z", yaw, degrees=True).as_matrix()
    pcl = (xyz @ rot - t) @ turn
    z = pcl[:, :, 2]
    keep = (z < -3.5) & (z >= -SETUP[part][1])
    # Explicit manual seeds in the original fit. Never derived from group IDs.
    if bore:
        cx, cy = (648, 456) if scan == 0 else (626, 440)
        for w in (10, 16):
            center = np.nanmedian(pcl[cy-w:cy+w, cx-w:cx+w], axis=(0, 1))
            if np.isfinite(center).all():
                break
        t[:2] += (center @ turn.T)[:2]
    if part == "4M1_D_Cut" and scan == 17:
        t[:2] += ([-2, -25, 0] @ turn.T)[:2]
    if scan == 0 and part in ("4M1_D_Cut", "1M2_B_Hole"):
        t[:2] += ([0, -4.5, 0] @ turn.T)[:2]
    pcl = (xyz @ rot - t) @ turn
    keep &= (np.abs(pcl[:, :, :2]) < 99).all(2)
    normal = np.cross(pcl[4:, 2:-2] - pcl[:-4, 2:-2],
                      pcl[2:-2, 4:] - pcl[2:-2, :-4])
    normal /= np.maximum(np.linalg.norm(normal, axis=2), 1e-7)[:, :, None]
    normals = np.pad(normal, ((2, 2), (2, 2), (0, 0)))
    keep &= np.linalg.norm(normals, axis=2) > .9
    x, n = pcl[keep], normals[keep]
    idx = np.random.default_rng(123).choice(len(x), min(len(x), 30000), replace=False)
    return x[idx], n[idx], rot @ turn, t @ turn


def refine(x, normals, y, target_normals, planar):
    """Robust point-to-plane ICP. The two difficult bracket views use yaw and XY."""
    tree = cKDTree(y)
    a, t = np.eye(3), np.zeros(3)
    for i in range(45):
        q = x @ a + t
        dst, idx = tree.query(q)
        e, m = q - y[idx], target_normals[idx]
        residual = np.sum(m * e, axis=1)
        ok = np.abs(np.sum((normals @ a) * m, axis=1)) > .73
        ok &= dst < np.clip(16 - .65 * i, 2, 18)
        if ok.sum() < 70:
            break
        eq = np.c_[np.cross(q[ok], m[ok]), m[ok]]
        weight = 1 / np.sqrt(1 + (residual[ok] / max(.6, 5 - .27 * i)) ** 2)
        v = residual[ok] * weight
        eq = eq * weight[:, None]
        if planar:
            use = np.array([2, 3, 4])
            sub = eq[:, use]
            step = np.zeros(6)
            step[use] = np.linalg.solve(sub.T @ sub + np.diag([2, .01, .01]), -sub.T @ v)
        else:
            ridge = np.diag([2, 2, 2, .01, .01, .01])
            step = np.linalg.solve(eq.T @ eq + ridge, -eq.T @ v)
        mat = Rotation.from_rotvec(step[:3]).as_matrix().T
        if np.linalg.norm(step[:3]) > .14:
            break
        t, a = t @ mat + step[3:], a @ mat
        if np.linalg.norm(step) < 1e-5:
            break
    return a, t


def fit_all(part, views, root):
    data = {v["scan"]: initial(part, v["scan"], source(root, v["cloud"])) for v in views}
    anchor = SETUP[part][0]
    y, m = data[anchor][:2]
    poses = {}
    for s, (x, n, base, shift) in data.items():
        if s == anchor:
            a, t = np.eye(3), np.zeros(3)
        else:
            planar = part == "4M1_D_Cut" and s in (0, 17)
            a, t = refine(x[:6000], n[:6000], y, m, planar)
        poses[s] = base @ a, t - shift @ a
    return poses


def inventory(data, root, index):
    """Compare sets of paths, including annotations with no retained pixels."""
    listing = None
    if index:
        catalog = json.loads(index.read_text(encoding="utf-8"))
        check(catalog["sha"] == data["revision"], "Wrong dataset revision")
        listing = {item["rfilename"] for item in catalog["siblings"]}
    records = set()
    for v in data["views"]:
        part, scan = v["part"], v["scan"]
        folder = f"{part}/MechMind-Nano"
        stem = f"{part}_Nano_{scan:03d}_"
        prefix = f"{folder}/defect_masks/{stem}"
        listed = {m["path"] for m in v["masks"]}
        files = {p.relative_to(root).as_posix()
                 for p in (root / folder / "defect_masks").glob(stem + "*.png")}
        check(len(listed) == len(v["masks"]) and files == listed, prefix)
        pair = {f"{folder}/images/{stem}image.png", f"{folder}/xyz/{stem}cloud.ply"}
        check(pair == {v["image"]["path"], v["cloud"]["path"]}, v["file"])
        if listing is not None:
            check(pair <= listing, stem)
            check({f for f in listing if f.startswith(prefix)} == listed, prefix)
        check(records.isdisjoint(listed | pair), stem)
        records.update(listed | pair)
    print("Unique source records", len(records), "revision index checked", index is not None)


def measure(v, pose, root):
    """Rebuild every center, including those with a completely invisible mask."""
    r, t = pose
    left, top, right, bottom = v["crop"]
    image = verified(HERE.parent / "environment/assets", v["file"], v["sha256"])
    with Image.open(source(root, v["image"])) as original, Image.open(image) as photo:
        check(np.array_equal(np.array(original.convert("RGB"))[top:bottom, left:right],
                             np.array(photo.convert("RGB"))), v["file"])
    cloud = read_cloud(source(root, v["cloud"]))
    for m in v["masks"]:
        with Image.open(source(root, m)) as im:
            binary = np.asarray(im.convert("L")) > 127
        inside = int(binary[top:bottom, left:right].sum())
        check(binary.shape == GRID and binary.sum() == m["area"] and
              inside == m["inside"], m["path"])
        pts = np.asarray(cloud[binary], dtype=float)
        valid = pts[np.isfinite(pts).all(1) & (pts != 0).any(1)]
        check(len(valid) > 0, m["path"])
        center = np.median((valid * 1000) @ r + t, axis=0)
        yield v["file"], center, inside > 0, m, len(valid)


def partition(labels):
    return labels[:, None] == labels[None, :]


def lower_bound(distances, names, diameter):
    # A site fits into one connected component. Co-visible instances are distinct.
    n, comp = connected_components(distances <= diameter, directed=False)
    return sum(max(Counter(names[comp == j]).values()) for j in range(n))


def audit(part, views, root):
    poses = fit_all(part, views, root)
    dr = max(np.max(np.abs(poses[v["scan"]][0] - v["R"])) for v in views)
    dt = max(np.max(np.abs(poses[v["scan"]][1] - v["T"])) for v in views)
    records = [row for v in views for row in measure(v, poses[v["scan"]], root)]
    names, centers, visible, masks, sizes = zip(*records)
    visible = np.array(visible)
    all_xyz = np.array(centers)
    xyz, names = all_xyz[visible], np.array(names)[visible]
    d = cdist(xyz, xyz)
    # Neither the graph lower bound nor the two clusterings read the submitted IDs.
    lower = lower_bound(d, names, 15.)
    labels = fcluster(linkage(xyz, method="ward"), 8.25, criterion="distance")
    full = fcluster(linkage(all_xyz, method="ward"), 8.25, criterion="distance")
    upper = len(set(labels))
    max_span = d[partition(labels)].max()
    check(all(len(set(names[labels == j])) == (labels == j).sum() for j in set(labels)),
          f"{part} contains a same-photo collision")
    check(max_span < 7 and lower == upper, f"{part} bound failed")
    # Frozen measurements enter only as comparators.
    retained = [m for m, ok in zip(masks, visible) if ok]
    ref = np.array([m["group"] for m in retained])
    err = np.max(np.abs(xyz - np.array([m["xyz_mm"] for m in retained])))
    match = lambda prediction: np.array_equal(partition(prediction), partition(ref))
    print(f"{part} | {len(views)} views | {len(records)} masks | {len(xyz)} visible | "
          f"all sites {len(set(full))} | lower {lower} upper {upper} | "
          f"diameter {max_span:.4f} mm | min valid samples {min(sizes)}")
    print(f"  max abs deltas R {dr:.3g}, T {dt:.3g} mm, center {err:.6f} mm | "
          f"partitions match: visible {match(labels)}, full then restrict {match(full[visible])}")
    check(dr < 1e-6 and dt < 1e-4 and err < 6e-5, f"Pose or median drift in {part}")
    check(match(labels) and match(full[visible]), f"Membership drift in {part}")
    return upper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--index", type=Path, help="Optional HF dataset-info JSON with siblings")
    args = parser.parse_args()
    data = json.loads((HERE / "scans.json").read_text(encoding="utf-8"))
    check(set(SETUP) == {v["part"] for v in data["views"]}, "Specimen set")
    inventory(data, args.raw, args.index)
    total = 0
    for part in SETUP:
        views = [v for v in data["views"] if v["part"] == part]
        total += audit(part, views, args.raw)
    print("Minimum feasible inventory under the stated assumptions", total)


if __name__ == "__main__":
    main()
