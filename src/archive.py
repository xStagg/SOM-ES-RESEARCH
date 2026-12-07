"""SOM-indexed archive familiarity queries (E01).

Direct query: Chebyshev cube check against every archived point.
Indexed query: screen SOM regions first, then check only points in matching
regions. Both must return identical neighbour sets.
"""
from time import perf_counter

import numpy as np
import pandas as pd

from .objectives import bounds_from_config, normalize


class SOMHistory:
    def __init__(self, archive, som):
        som._check_fitted()
        self.archive = som._validate_points(archive).copy()
        self.weights = som.weights.copy()
        self.grid = som.grid.copy()

        if self.archive.shape[1] != self.weights.shape[1]:
            raise ValueError("Archive and prototype dimensions must match.")

        self.d2 = np.sum(
            (self.archive[:, None, :] - self.weights[None, :, :]) ** 2, axis=2)
        self.assignments = np.argmin(self.d2, axis=1)
        self.hits = np.bincount(self.assignments, minlength=len(self.weights))


def build_regional_archive_index(history):
    archive = np.asarray(history.archive, dtype=float).copy()
    weights = np.asarray(history.weights, dtype=float).copy()

    if archive.ndim != 2 or len(archive) == 0:
        raise ValueError("Archive must have nonempty shape (N, d).")
    if (weights.ndim != 2 or len(weights) == 0
            or weights.shape[1] != archive.shape[1]):
        raise ValueError("Prototype and archive dimensions must match.")
    if not (np.all(np.isfinite(archive)) and np.all(np.isfinite(weights))):
        raise ValueError("Archive and prototypes must be finite.")

    d2 = np.sum((archive[:, None, :] - weights[None, :, :]) ** 2, axis=2)
    assignments = np.argmin(d2, axis=1)

    members = tuple(np.flatnonzero(assignments == j)
                    for j in range(len(weights)))
    hits = np.array([len(m) for m in members])
    occupied = np.flatnonzero(hits > 0)

    assigned_distances = np.max(np.abs(archive - weights[assignments]), axis=1)
    radii = np.zeros(len(weights), dtype=float)
    np.maximum.at(radii, assignments, assigned_distances)

    assert np.array_equal(np.sort(np.concatenate(members)),
                          np.arange(len(archive)))
    assert np.all(assigned_distances <= np.nextafter(radii[assignments], np.inf))

    return {
        "archive": archive, "weights": weights, "assignments": assignments,
        "members": members, "hits": hits, "radii": radii,
        "occupied_neurons": occupied,
    }


def _validate_query(candidate, archive, epsilon):
    candidate = np.asarray(candidate, dtype=float)
    if candidate.shape != (archive.shape[1],):
        raise ValueError("Candidate dimension must match the archive.")
    if not np.all(np.isfinite(candidate)):
        raise ValueError("Candidate must contain finite values.")
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and non-negative.")
    return candidate


def query_archive_direct(candidate, index, epsilon=0.08):
    archive = index["archive"]
    candidate = _validate_query(candidate, archive, epsilon)

    distances = np.max(np.abs(archive - candidate), axis=1)
    neighbors = np.flatnonzero(distances <= epsilon)
    return {
        "familiar": bool(len(neighbors)),
        "neighbor_indices": neighbors,
        "neighbor_count": int(len(neighbors)),
        "archive_points_checked": len(archive),
    }


def query_archive_indexed(candidate, index, epsilon=0.08):
    archive = index["archive"]
    candidate = _validate_query(candidate, archive, epsilon)
    occupied = index["occupied_neurons"]

    center_distances = np.max(
        np.abs(index["weights"][occupied] - candidate), axis=1)
    limits = np.nextafter(index["radii"][occupied] + epsilon, np.inf)
    matching = occupied[center_distances <= limits]

    if len(matching) == 0:
        return {
            "familiar": False,
            "neighbor_indices": np.empty(0, dtype=int),
            "neighbor_count": 0,
            "matching_neurons": matching,
            "regions_checked": len(occupied),
            "archive_points_checked": 0,
        }

    candidate_indices = np.concatenate([index["members"][j] for j in matching])
    distances = np.max(np.abs(archive[candidate_indices] - candidate), axis=1)
    neighbors = np.sort(candidate_indices[distances <= epsilon])

    return {
        "familiar": bool(len(neighbors)),
        "neighbor_indices": neighbors,
        "neighbor_count": int(len(neighbors)),
        "matching_neurons": matching,
        "regions_checked": len(occupied),
        "archive_points_checked": len(candidate_indices),
    }


def evaluate_regional_archive_index(index, candidates, epsilon=0.08):
    """Check indexed == direct and count archive-point checks."""
    candidates = np.asarray(candidates, dtype=float)
    if (candidates.ndim != 2 or len(candidates) == 0
            or candidates.shape[1] != index["archive"].shape[1]):
        raise ValueError("Candidates must have nonempty shape (N, d).")

    checks, region_counts, familiar, mismatches = [], [], [], []
    for i, candidate in enumerate(candidates):
        direct = query_archive_direct(candidate, index, epsilon)
        indexed = query_archive_indexed(candidate, index, epsilon)
        if not np.array_equal(direct["neighbor_indices"],
                              indexed["neighbor_indices"]):
            mismatches.append(i)
        checks.append(indexed["archive_points_checked"])
        region_counts.append(len(indexed["matching_neurons"]))
        familiar.append(indexed["familiar"])

    if mismatches:
        raise AssertionError(
            f"Neighbor sets differ for candidates: {mismatches[:10]}")

    checks = np.asarray(checks)
    region_counts = np.asarray(region_counts)
    familiar = np.asarray(familiar)

    baseline_total = len(candidates) * len(index["archive"])
    indexed_total = int(checks.sum())
    return {
        "candidates": len(candidates),
        "mismatches": 0,
        "archive_familiar": int(familiar.sum()),
        "no_region_candidates": int((region_counts == 0).sum()),
        "direct_total_checks": baseline_total,
        "indexed_total_checks": indexed_total,
        "mean_checks": float(checks.mean()),
        "median_checks": float(np.median(checks)),
        "p95_checks": float(np.percentile(checks, 95)),
        "max_checks": int(checks.max()),
        "reduction": 1 - indexed_total / baseline_total,
        "occupied_regions": len(index["occupied_neurons"]),
        "epsilon": epsilon,
    }


def benchmark_archive_queries(index, candidates, epsilon=0.08, repeats=7):
    candidates = np.asarray(candidates, dtype=float)
    functions = {"Direct": query_archive_direct, "Indexed": query_archive_indexed}

    for function in functions.values():
        for candidate in candidates[:min(50, len(candidates))]:
            function(candidate, index, epsilon)

    timings = {name: [] for name in functions}
    for repeat in range(repeats):
        names = list(functions)
        if repeat % 2:
            names.reverse()
        for name in names:
            start = perf_counter()
            for candidate in candidates:
                functions[name](candidate, index, epsilon)
            timings[name].append(perf_counter() - start)

    medians = {name: float(np.median(v)) for name, v in timings.items()}
    return {
        "median_batch_seconds": medians,
        "microseconds_per_candidate": {
            name: s / len(candidates) * 1e6 for name, s in medians.items()},
        "direct_over_indexed_time": medians["Direct"] / medians["Indexed"],
    }


def observe_candidates(run, index, candidates, archive_size, epsilon, config):
    """Attach indexed-archive observations to the later part of an ES log."""
    rows = []
    for candidate in candidates:
        result = query_archive_indexed(candidate, index, epsilon=epsilon)
        rows.append({
            "archive_familiar": result["familiar"],
            "archive_neighbor_count": result["neighbor_count"],
            "matching_regions": len(result["matching_neurons"]),
            "archive_points_checked": result["archive_points_checked"],
        })

    observations = pd.concat(
        [run["log"].iloc[archive_size:].reset_index(drop=True),
         pd.DataFrame(rows)], axis=1)

    for k in range(config["dimension"]):
        observations[f"x_{k}"] = run["points"][archive_size:, k]
        observations[f"normalized_x_{k}"] = candidates[:, k]
    return observations


def summarize_familiarity(observations, column="archive_familiar",
                          labels=("Unfamiliar", "Familiar"), extra=None):
    aggregations = dict(
        candidates=("evaluation", "size"),
        accepted_offspring=("accepted", "sum"),
        acceptance_rate=("accepted", "mean"),
        total_improvement=("improvement", "sum"),
    )
    aggregations.update(extra or {})
    return (observations.groupby(column).agg(**aggregations)
            .rename(index={False: labels[0], True: labels[1]}))


def replay_chronological_history(run, config, epsilon=0.02, frozen_size=50):
    """Query every offspring against ALL earlier points (never itself)."""
    lower, upper = bounds_from_config(config)
    points = normalize(run["points"], lower, upper)
    log = run["log"].reset_index(drop=True).copy()

    if len(points) != len(log):
        raise ValueError("Point and log lengths must match.")
    if not 1 <= frozen_size < len(points):
        raise ValueError("frozen_size must be between 1 and N - 1.")
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and non-negative.")
    if not np.all(np.isfinite(points)):
        raise ValueError("Normalized points must be finite.")
    if not np.array_equal(log["evaluation"].to_numpy(),
                          np.arange(1, len(points) + 1)):
        raise ValueError("Log must be in evaluation order.")

    rows = []
    for t in range(1, len(points)):
        past = points[:t]
        distances = np.max(np.abs(past - points[t]), axis=1)
        nearest = int(np.argmin(distances))
        neighbor_mask = distances <= epsilon
        after_freeze = t >= frozen_size

        rows.append({
            "growing_familiar": bool(neighbor_mask.any()),
            "growing_neighbor_count": int(neighbor_mask.sum()),
            "nearest_past_distance": float(distances[nearest]),
            "nearest_past_evaluation": nearest + 1,
            "nearest_neighbor_age": t - nearest,
            "history_size": t,
            "frozen_familiar": (
                bool(np.any(distances[:frozen_size] <= epsilon))
                if after_freeze else None),
        })

    observations = pd.concat(
        [log.iloc[1:].reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    assert np.all(observations["nearest_past_evaluation"]
                  < observations["evaluation"])
    return observations


def compare_frozen_growing(observations, frozen_size=50):
    later = observations.loc[observations["evaluation"] > frozen_size].copy()
    frozen = later["frozen_familiar"].to_numpy(dtype=bool)
    growing = later["growing_familiar"].to_numpy(dtype=bool)

    # The frozen archive is a subset of the growing one.
    assert not np.any(frozen & ~growing)

    both = int(np.sum(frozen & growing))
    growing_only = int(np.sum(~frozen & growing))
    neither = int(np.sum(~frozen & ~growing))
    assert both + growing_only + neither == len(later)

    breakdown = {
        "compared_offspring": len(later),
        "familiar_to_frozen": int(frozen.sum()),
        "familiar_to_growing": int(growing.sum()),
        "growing_familiarity": float(growing.mean()),
        "both_familiar": both,
        "growing_only": growing_only,
        "both_unfamiliar": neither,
    }
    table = summarize_familiarity(
        later, column="growing_familiar",
        labels=("Growing-history unfamiliar", "Growing-history familiar"),
        extra=dict(mean_neighbor_count=("growing_neighbor_count", "mean")))
    return breakdown, table
