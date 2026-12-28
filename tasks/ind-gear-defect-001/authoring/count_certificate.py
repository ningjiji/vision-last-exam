"""Localize the count to an interval under fixed 2D projection assumptions."""
from projection_audit import cameras, read, ANGLES
from pathlib import Path
from itertools import combinations
from scipy.optimize import minimize
import numpy as np
import sys

# One view per track in increasing ID order. They are just witness indices.
# The exclusion test uses 2D positions and fixed cameras, never ID inequality.
# Search was by maximum clique on the epipolar exclusion graph.
WITNESSES = {
    "1M2_B_Hole": "37 37 11 37 05 11 11 31 31 21 21 11 37 11 05",
    "3M1_D_Hole": "28 28 17 09 17 32 32 29 09 28 32 09 09 09 09",
    "3M2_C_Cut": "10 " * 15,
    "3M2C_D_Hole": "25 25 34 20 36 36 20 20 12 12 20 12 20 25 25 20 36 36 25 25",
    "4M1_D_Cut": "24 14 14 22 26 24 16 22 24 19 24 24 16 16 14 16 14 22 24 22",
    "HelicalGear2_A_Hole": "04 " * 7,
}


def feasible_radius(A, d):
    """Return *attained* maximum error. No optimizer optimality claim needed."""
    def errors(x):
        return np.linalg.norm(A @ x[:3] - d, axis=1)

    start = np.linalg.lstsq(A.reshape(-1, 3), d.ravel(), rcond=None)[0]
    before = max(errors(start))
    if before < 1.e-6:
        return before
    # Minimize a convex upper bound for this track's largest residual.
    test = minimize(lambda x: x[3], np.r_[start, before], method="SLSQP",
                    constraints={"type": "ineq", "fun": lambda x: x[3]-errors(x)},
                    options={"ftol": 1.e-9, "maxiter": 200})
    return min(before, max(errors(test.x)))


def certificate(part, frames, labels, obs):
    visible = np.isfinite(obs[..., 0])
    W, t = cameras(obs[:, visible.sum(0) >= 2], [ANGLES[f] for f in frames])
    d = obs - t[:, None]
    # One feasible point per proposed track, evaluated on every observation.
    errors = [feasible_radius(W[v], d[v, k]) for k, v in enumerate(visible.T)]
    # No cover can use a single site for two incompatible witnesses.
    seen = [frames.index("V"+f) for f in WITNESSES[part].split()]
    if len(seen) != len(labels) or not all(visible[i, k] for k, i in enumerate(seen)):
        raise ValueError(part)
    limits = []
    for k, l in combinations(range(len(labels)), 2):
        i, j = seen[k], seen[l]
        if i == j:
            continue  # distinct instances in one photo must stay distinct
        U, _, _ = np.linalg.svd(np.vstack([W[i], W[j]]))
        a, b = U[:2, -1], U[2:, -1]
        residual = abs(a @ d[i, k] + b @ d[j, l])
        limit = residual / (np.linalg.norm(a) + np.linalg.norm(b))
        limits.append((limit, labels[k], labels[l]))
    high, k, l = min(limits, default=(np.inf, None, None))
    low = max(errors)
    print(f"{part:20s} {visible.sum():3d} observations  {len(labels):2d} witnesses  "
          f"{low:.4f} <= radius < {high:.4f}  "
          f"largest fit residual at {labels[np.argmax(errors)]}  "
          f"limiting pair {k}, {l}")
    if low >= high:
        raise ValueError(f"No certified interval at {part}")


if __name__ == "__main__":
    for case in read(Path(sys.argv[1])):
        certificate(*case)
