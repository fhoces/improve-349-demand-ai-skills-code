"""OLS with several absorbed fixed effects and multiway clustered standard errors (numpy only)."""
from itertools import combinations

import numpy as np


def codes(*arrays):
    """Integer codes 0..G-1 for the combination of one or more key arrays."""
    if len(arrays) == 1:
        return np.unique(np.asarray(arrays[0]), return_inverse=True)[1].ravel()
    stacked = np.column_stack([codes(a) for a in arrays])
    return np.unique(stacked, axis=0, return_inverse=True)[1].ravel()


def drop_singletons(fes):
    """Mask of rows kept after dropping, until none is left, rows alone in a cell of any fixed effect."""
    keep = np.ones(len(fes[0]), dtype=bool)
    while True:
        changed = False
        for f in fes:
            cnt = np.bincount(f[keep], minlength=f.max() + 1)
            bad = keep & (cnt[f] == 1)
            if bad.any():
                keep &= ~bad
                changed = True
        if not changed:
            return keep


def demean(M, fes, tol=1e-10, maxit=10000):
    """Partial out all fixed effects from each column of M by alternating projections."""
    M = M.astype(float).copy()
    counts = [np.bincount(f) for f in fes]
    for it in range(maxit):
        delta = 0.0
        for f, cnt in zip(fes, counts):
            for j in range(M.shape[1]):
                means = np.bincount(f, weights=M[:, j]) / cnt
                step = means[f]
                M[:, j] -= step
                delta = max(delta, np.abs(step).max())
        if delta < tol:
            return M, it + 1
    raise RuntimeError("fixed effects did not converge")


def fit(y, X, fes, clusters, tol=1e-10, small="per_term"):
    """y: (n,), X: (n,k), fes: list of int arrays (already without singletons), clusters: list of key arrays."""
    n, k = X.shape
    Z, iters = demean(np.column_stack([y, X]), [codes(f) for f in fes], tol)
    yd, Xd = Z[:, 0], Z[:, 1:]
    XtX = Xd.T @ Xd
    b = np.linalg.solve(XtX, Xd.T @ yd)
    e = yd - Xd @ b
    bread = np.linalg.inv(XtX)
    V = np.zeros((k, k))
    for r in range(1, len(clusters) + 1):
        for combo in combinations(range(len(clusters)), r):
            g = codes(*[clusters[i] for i in combo])
            G = g.max() + 1
            S = np.zeros((G, k))
            np.add.at(S, g, Xd * e[:, None])
            c = G / (G - 1) if small == "per_term" else 1.0
            V += (-1) ** (r + 1) * c * (S.T @ S)
    V = bread @ V @ bread * (n - 1) / (n - k)
    se = np.sqrt(np.where(np.diag(V) > 0, np.diag(V), np.nan))
    r2 = 1 - (e @ e) / np.sum((y - y.mean()) ** 2)
    return {"b": b, "se": se, "n": n, "r2": r2, "iters": iters}
