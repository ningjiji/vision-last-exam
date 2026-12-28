"""Offline authoring audit. Does not read the grader, the answer or the test key."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.ndimage import distance_transform_edt

HERE = Path(__file__).resolve().parent
GRID = (1024, 1280)
VERTEX = np.dtype([("xyz", ">f8", (3,)), ("rgba", "u1", (4,))])


def check(ok, context):
    if not ok:
        raise ValueError(context)


def verified(root, rel, expected):
    check(not Path(rel).is_absolute() and ".." not in Path(rel).parts, rel)
    path = root / rel
    check(hashlib.sha256(path.read_bytes()).hexdigest() == expected,
          f"SHA-256 mismatch for {rel}")
    return path


def source(root, record):
    return verified(root, record["path"], record["sha256"])


def read_cloud(path):
    # This specific Nano export is an organized binary big-endian PLY.
    with path.open("rb") as stream:
        header = stream.read(1024).split(b"end_header\r\n")[0]
    check(b"format binary_big_endian 1.0" in header and
          b"element vertex 1310720" in header, path)
    offset = len(header) + len(b"end_header\r\n")
    check(path.stat().st_size == offset + np.prod(GRID) * VERTEX.itemsize, path)
    return np.memmap(path, dtype=VERTEX, offset=offset, shape=GRID, mode="r")["xyz"]


def rebuild(view, photo, root):
    left, top, right, bottom = view["crop"]
    with Image.open(source(root, view["image"])) as original:
        rgb = np.asarray(original.convert("RGB"))
    check(np.array_equal(rgb[top:bottom, left:right], photo), view["file"])
    cloud = read_cloud(source(root, view["cloud"]))
    taken = np.zeros(photo.shape[:2], dtype=bool)
    for mask in view["masks"]:
        path = source(root, mask)
        with Image.open(path) as im:
            binary = np.asarray(im.convert("L")) > 127
        visible = binary[top:bottom, left:right]
        check(binary.shape == GRID and int(binary.sum()) == mask["area"] and
              int(visible.sum()) == mask["inside"], path)
        check(not (taken & visible).any(), path)
        taken |= visible
        if not visible.any():
            continue
        x, y = mask["xy"]
        check(visible[y, x], path)
        # Keep the complete annotation for localization even in a truncated crop.
        rows, cols = np.nonzero(binary)
        roi = np.s_[max(0, rows.min()-3):rows.max()+4, max(0, cols.min()-3):cols.max()+4]
        dist = distance_transform_edt(~binary[roi])
        pts = np.asarray(cloud[roi], dtype=float)
        valid = np.isfinite(pts).all(2) & (pts != 0).any(2)
        centers = []
        for margin in (0, 1, 2):
            points = pts[valid & (dist <= margin)]
            check(len(points) > 0, path)
            centers.append(np.median((points * 1000) @ view["R"] + view["T"], axis=0))
        check(np.allclose(centers[0], mask["xyz_mm"], atol=0.00006, rtol=0), path)
        mask["centers"] = centers


def audit(part, views, raw):
    rows = []
    complete = {}
    for view in views:
        name = view["file"]
        complete[name] = 0
        seen = set()
        for mask in view["masks"]:
            check(0 <= mask["inside"] <= mask["area"] and mask["area"] > 0, name)
            if not mask["inside"]:
                check("group" not in mask, name)
                continue
            check(mask["group"] not in seen, f"Duplicate physical site within {name}")
            seen.add(mask["group"])
            complete[name] += int(mask["inside"] == mask["area"])
            rows.append(mask)
    # Assignment IDs are checked only after clustering, never used as features.
    reference = np.array([m["group"] for m in rows])
    for margin in range(3 if raw else 1):
        xyz = [m["centers"][margin] if raw else m["xyz_mm"] for m in rows]
        tree = linkage(xyz, method="ward")
        for height in (8.0, 8.25, 8.5):
            labels = fcluster(tree, height, criterion="distance")
            check(np.array_equal(labels[:, None] == labels,
                                 reference[:, None] == reference),
                  f"Group mismatch on {part}, margin {margin}, height {height}")
    lower_view = max(complete, key=complete.get)
    lower = complete[lower_view]
    fully_seen = {m["group"] for m in rows if m["inside"] == m["area"]}
    count = len(set(labels))
    print(f"{part}: {len(rows)} observations, {count} sites, "
          f"{len(fully_seen)} fully visible at least once, "
          f"single-view lower bound {lower} in {lower_view}")
    return count, lower, set(reference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=HERE.parent / "environment/assets")
    parser.add_argument("--raw", type=Path, help="Optional local 3D-ADAM dataset root")
    args = parser.parse_args()
    data = json.loads((HERE / "scans.json").read_text(encoding="utf-8"))
    parts = defaultdict(list)
    files = set()
    for view in data["views"]:
        name = view["file"]
        check(name not in files, f"Duplicate input {name}")
        files.add(name)
        path = verified(args.assets, name, view["sha256"])
        with Image.open(path) as im:
            photo = np.asarray(im.convert("RGB"))
        l, t, r, b = view["crop"]
        check(photo.shape == (b-t, r-l, 3), name)
        rot = np.array(view["R"])
        check(np.allclose(rot.T @ rot, np.eye(3)) and np.isclose(np.linalg.det(rot), 1), name)
        if args.raw:
            rebuild(view, photo, args.raw)
        parts[view["part"]].append(view)
    check(files == {p.name for p in args.assets.glob("*.png")}, "PNG inventory mismatch")
    total = lower_bound = 0
    all_ids = set()
    for part, views in parts.items():
        count, lower, ids = audit(part, views, args.raw is not None)
        check(all_ids.isdisjoint(ids), f"Shared IDs across specimens for {part}")
        all_ids |= ids
        total += count
        lower_bound += lower
    print(f"Single-view lower bound across specimens: {lower_bound}")
    print(json.dumps({"count": total}))


if __name__ == "__main__":
    main()
