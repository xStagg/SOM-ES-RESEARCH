"""Region partitions with one interface, for the P02 baselines.

A partition assigns points to regions and says which regions are pooled with
a given region (the evidence of a region = visits and gains of the pooled
regions). Radius r pools about (2r + 1)^2 regions:

- lattice partitions (SOM, PCA grid): neurons/cells within Chebyshev grid
  distance r;
- unordered partitions (k-means, random centres) and the SOM used without
  its lattice (SOMNN): the (2r + 1)^2 nearest regions in input space.

Kinds: SOM, SOMNN, KMEANS, PCAGRID, RAND.
"""
import numpy as np

from .som import train_som

KINDS = ("SOM", "SOMNN", "KMEANS", "PCAGRID", "RAND")


class Partition:
    def __init__(self, name, assign, pools):
        self.name, self.assign, self.pools = name, assign, pools


def _lattice_pools(grid, radii):
    cheb = np.max(np.abs(grid[:, None, :] - grid[None, :, :]), axis=2)
    return {r: cheb <= r for r in radii}


def _nearest_pools(centers, radii):
    d2 = np.sum((centers[:, None, :] - centers[None, :, :]) ** 2, axis=2)
    order = np.argsort(d2, axis=1, kind="stable")      # each centre first
    rows = np.arange(len(centers))[:, None]
    pools = {}
    for r in radii:
        m = min((2 * r + 1) ** 2, len(centers))
        mask = np.zeros(d2.shape, dtype=bool)
        mask[rows, order[:, :m]] = True
        pools[r] = mask
    return pools


def _nearest_assign(centers):
    def assign(points):
        points = np.atleast_2d(points)
        d2 = np.sum((points[:, None, :] - centers[None, :, :]) ** 2, axis=2)
        return np.argmin(d2, axis=1)
    return assign


def kmeans_centers(points, k, rng, iterations=10):
    """Lloyd's algorithm with k-means++ initialisation."""
    n = len(points)
    centers = [points[rng.integers(n)]]
    d2 = np.sum((points - centers[0]) ** 2, axis=1)
    for _ in range(1, k):
        total = d2.sum()
        probs = d2 / total if total > 0 else np.full(n, 1.0 / n)
        centers.append(points[rng.choice(n, p=probs)])
        d2 = np.minimum(d2, np.sum((points - centers[-1]) ** 2, axis=1))
    centers = np.array(centers)
    for _ in range(iterations):
        labels = np.argmin(
            np.sum((points[:, None, :] - centers[None, :, :]) ** 2, axis=2), axis=1)
        for j in range(k):
            members = points[labels == j]
            if len(members):
                centers[j] = members.mean(axis=0)
    return centers


def _pca_grid(train, rows, cols):
    mean = train.mean(axis=0)
    _, _, vt = np.linalg.svd(train - mean, full_matrices=False)
    components = vt[:2]
    projected = (train - mean) @ components.T
    low = projected.min(axis=0)
    width = np.maximum(projected.max(axis=0) - low, 1e-12)
    shape = np.array([cols, rows])

    def assign(points):
        p = (np.atleast_2d(points) - mean) @ components.T
        cell = np.clip(np.floor((p - low) / width * shape).astype(int), 0, shape - 1)
        return cell[:, 1] * cols + cell[:, 0]
    return assign


def build_partitions(train, config, radii=(1, 2, 3), kinds=KINDS, seed=0):
    """Fit every partition on the same training points; same number of regions."""
    rows, cols = config["som_rows"], config["som_cols"]
    k = rows * cols
    rng = np.random.default_rng(seed)
    grid = np.array([[c, r] for r in range(rows) for c in range(cols)], dtype=float)
    parts = {}
    if "SOM" in kinds or "SOMNN" in kinds:
        som = train_som(train, config)
        if "SOM" in kinds:
            parts["SOM"] = Partition("SOM", som.predict, _lattice_pools(som.grid, radii))
        if "SOMNN" in kinds:
            parts["SOMNN"] = Partition("SOMNN", som.predict,
                                       _nearest_pools(som.weights, radii))
    if "KMEANS" in kinds:
        centers = kmeans_centers(train, k, rng)
        parts["KMEANS"] = Partition("KMEANS", _nearest_assign(centers),
                                    _nearest_pools(centers, radii))
    if "PCAGRID" in kinds:
        parts["PCAGRID"] = Partition("PCAGRID", _pca_grid(train, rows, cols),
                                     _lattice_pools(grid, radii))
    if "RAND" in kinds:
        centers = train[rng.choice(len(train), size=k, replace=len(train) < k)]
        parts["RAND"] = Partition("RAND", _nearest_assign(centers),
                                  _nearest_pools(centers, radii))
    return parts
