import numpy as np


class SOM:
    def __init__(self, rows, cols, seed):
        self.rows = rows
        self.cols = cols
        self.seed = seed
        self.n_neurons = rows * cols
        self.grid = np.array(
            [(r, c) for r in range(rows) for c in range(cols)], dtype=float
        )
        diff = self.grid[:, None, :] - self.grid[None, :, :]
        self.grid_distance_squared = np.sum(diff**2, axis=2)
        self.weights = None

    def fit(self, points, epochs, alpha_start, alpha_end,
            sigma_start, sigma_end):
        points = np.asarray(points, dtype=float)
        if points.ndim != 2 or len(points) == 0:
            raise ValueError("Training points must be a nonempty matrix.")

        rng = np.random.default_rng(self.seed)
        idx = rng.choice(
            len(points), size=self.n_neurons,
            replace=len(points) < self.n_neurons,
        )
        self.weights = points[idx].copy()

        for epoch in range(epochs):
            frac = epoch / max(epochs - 1, 1)
            alpha = alpha_start * (alpha_end / alpha_start) ** frac
            sigma = sigma_start * (sigma_end / sigma_start) ** frac

            for i in rng.permutation(len(points)):
                p = points[i]
                bmu = int(np.argmin(np.sum((self.weights - p) ** 2, axis=1)))
                h = np.exp(-self.grid_distance_squared[bmu] / (2 * sigma**2))
                self.weights += alpha * h[:, None] * (p - self.weights)
        return self

    def predict(self, points):
        points = np.atleast_2d(np.asarray(points, dtype=float))
        d = np.sum(
            (points[:, None, :] - self.weights[None, :, :]) ** 2, axis=2
        )
        return np.argmin(d, axis=1)