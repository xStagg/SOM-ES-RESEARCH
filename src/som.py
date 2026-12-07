import numpy as np


class SOM:
    """Self-organizing map on a rectangular grid.

    init:     "sample"  - prototypes start at randomly chosen training points
              "uniform" - prototypes start uniformly inside the data bounding box
    schedule: "epoch"   - alpha and sigma decay once per epoch
              "update"  - alpha and sigma decay after every single update
    """

    def __init__(self, rows=3, cols=3, seed=12, init="sample",
                 schedule="epoch", record_history=False):
        if (not isinstance(rows, int) or not isinstance(cols, int)
                or rows < 1 or cols < 1):
            raise ValueError("rows and cols must be positive integers.")
        if init not in ("sample", "uniform"):
            raise ValueError("init must be 'sample' or 'uniform'.")
        if schedule not in ("epoch", "update"):
            raise ValueError("schedule must be 'epoch' or 'update'.")

        self.rows = rows
        self.cols = cols
        self.seed = seed
        self.init = init
        self.schedule = schedule
        self.record_history = record_history

        self.grid = np.array(
            [[column, row] for row in range(rows) for column in range(cols)],
            dtype=float,
        )
        self.n_neurons = len(self.grid)
        self.grid_distances_squared = np.sum(
            (self.grid[:, None, :] - self.grid[None, :, :]) ** 2, axis=2
        )
        self.weights = None
        self.history = []

    @staticmethod
    def _validate_points(points):
        points = np.asarray(points, dtype=float)
        if points.ndim != 2 or min(points.shape) == 0:
            raise ValueError("points must have nonempty shape (N, d).")
        if not np.all(np.isfinite(points)):
            raise ValueError("points must contain finite values.")
        return points

    def _check_fitted(self):
        if self.weights is None:
            raise RuntimeError("Train the SOM before using it.")

    def squared_distances(self, points, weights=None):
        self._check_fitted()
        points = self._validate_points(points)
        if weights is None:
            weights = self.weights
        if points.shape[1] != weights.shape[1]:
            raise ValueError("Sample and prototype dimensions must match.")
        return np.sum((points[:, None, :] - weights[None, :, :]) ** 2, axis=2)

    def predict(self, points):
        points = np.atleast_2d(np.asarray(points, dtype=float))
        return np.argmin(self.squared_distances(points), axis=1)

    def diagnostics(self, points, weights=None):
        d2 = self.squared_distances(points, weights)
        if self.n_neurons < 2:
            raise ValueError("Topographic error requires two neurons.")

        nearest = np.argsort(d2, axis=1, kind="stable")[:, :2]
        first, second = nearest[:, 0], nearest[:, 1]
        distances = np.sqrt(d2[np.arange(len(d2)), first])
        offsets = np.abs(self.grid[first] - self.grid[second])

        adjacent_4 = offsets.sum(axis=1) == 1
        adjacent_8 = offsets.max(axis=1) == 1
        return {
            "quantization_error": float(distances.mean()),
            "topographic_error_4": float((~adjacent_4).mean()),
            "topographic_error_8": float((~adjacent_8).mean()),
            "first_bmu": first,
            "second_bmu": second,
            "violations_4": ~adjacent_4,
            "violations_8": ~adjacent_8,
        }

    def fit(self, points, epochs=80, alpha_start=0.4, alpha_end=0.03,
            sigma_start=1.5, sigma_end=0.5):
        """Train from scratch; calling fit again reinitializes the SOM."""
        points = self._validate_points(points)
        if not isinstance(epochs, int) or epochs < 1:
            raise ValueError("epochs must be a positive integer.")
        if not 0 < alpha_end <= alpha_start <= 1:
            raise ValueError("Require 0 < alpha_end <= alpha_start <= 1.")
        if not 0 < sigma_end <= sigma_start:
            raise ValueError("Require 0 < sigma_end <= sigma_start.")

        rng = np.random.default_rng(self.seed)

        if self.init == "sample":
            idx = rng.choice(len(points), size=self.n_neurons,
                             replace=len(points) < self.n_neurons)
            self.weights = points[idx].copy()
        else:
            self.weights = rng.uniform(
                low=points.min(axis=0), high=points.max(axis=0),
                size=(self.n_neurons, points.shape[1]),
            )

        self.history = []
        if self.record_history:
            self._save_state(points, 0)

        total_updates = epochs * len(points)
        update = 0

        for epoch in range(1, epochs + 1):
            if self.schedule == "epoch":
                frac = (epoch - 1) / max(epochs - 1, 1)
                alpha = alpha_start * (alpha_end / alpha_start) ** frac
                sigma = sigma_start * (sigma_end / sigma_start) ** frac

            for index in rng.permutation(len(points)):
                sample = points[index]

                if self.schedule == "update":
                    frac = update / max(total_updates - 1, 1)
                    alpha = alpha_start * (alpha_end / alpha_start) ** frac
                    sigma = sigma_start * (sigma_end / sigma_start) ** frac

                bmu = int(np.argmin(np.sum((self.weights - sample) ** 2, axis=1)))
                influence = np.exp(
                    -self.grid_distances_squared[bmu] / (2 * sigma**2)
                )
                self.weights += alpha * influence[:, None] * (sample - self.weights)
                update += 1

            if self.record_history:
                self._save_state(points, epoch, float(alpha), float(sigma))

        return self

    def _save_state(self, points, epoch, alpha=None, sigma=None):
        m = self.diagnostics(points)
        self.history.append({
            "epoch": epoch, "weights": self.weights.copy(),
            "alpha": alpha, "sigma": sigma,
            "quantization_error": m["quantization_error"],
            "topographic_error_4": m["topographic_error_4"],
            "topographic_error_8": m["topographic_error_8"],
        })


def train_som(points, config, record_history=False):
    """Fit a SOM using the SOM-related entries of a config dictionary."""
    som = SOM(
        rows=config["som_rows"], cols=config["som_cols"],
        seed=config["som_seed"], init=config["som_init"],
        schedule=config["som_schedule"], record_history=record_history,
    )
    return som.fit(
        points, epochs=config["som_epochs"],
        alpha_start=config["alpha_start"], alpha_end=config["alpha_end"],
        sigma_start=config["sigma_start"], sigma_end=config["sigma_end"],
    )
