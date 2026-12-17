"""Score-based audit of region partitions against simpler detectors (P02).

Every detector gives each candidate a SCORE: the mean recent gain of the
global best over the evidence the detector uses. A low score means "this
candidate sits where nothing has improved recently". The audit asks how well
the score separates candidates that turn out to improve the global best from
those that do not (area under the ROC curve, AUC):

- 0.5: no information; above 0.5: improving candidates have higher scores;
- it does not depend on any flag threshold or flag rate, which removed the
  main confound of E08-E09 and P01.

Detectors (all judge the same candidates, from `first_audited` on):

- GLOBAL: mean gain over the last `window` evaluations (one region);
- GTIME: minus the number of evaluations since the last material gain;
- PARTICLE: mean personal-best gain of the candidate's own particle over its
  last `particle_window` evaluations;
- KNN10/25/50: mean gain of the k nearest earlier points in the window (no
  regions);
- SOM, SOMNN, KMEANS, PCAGRID, RAND with pooling radius 1, 2, 3 (see
  `partitions`): mean gain over the pooled regions of the candidate's region;
  with fewer than `min_visits` window points there, the global score is used
  (reported as lack of coverage).

Observation only: nothing is skipped or moved.
"""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from .audit import normalized_run_points
from .partitions import KINDS, build_partitions
from .pso import material_run, run_logged_pso

FAMILIES = ("GLOBAL", "GTIME", "PARTICLE", "KNN", "SOM", "SOMNN",
            "KMEANS", "PCAGRID", "RAND")


def auc_score(score, label):
    """P(score of an improving candidate > score of a non-improving one), ties 1/2."""
    label = np.asarray(label, dtype=bool)
    n_pos, n_neg = int(label.sum()), int((~label).sum())
    if n_pos < 3 or n_neg < 3:
        return np.nan
    ranks = rankdata(score)
    return float((ranks[label].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def method_family(name):
    return name.split("_")[0] if "_" in name else (
        "KNN" if name.startswith("KNN") else name)


def score_candidates(run, config, radii=(1, 2, 3), knn_ks=(10, 25, 50),
                     window=100, min_visits=5, particle_window=5,
                     first_audited=400, kinds=KINDS):
    """Scores of every detector for the candidates from `first_audited` on."""
    points = normalized_run_points(run, config)
    log = run["log"]
    gains = log["improvement"].to_numpy(dtype=float)
    pbest_gain = log["pbest_improvement"].to_numpy(dtype=float)
    particle = log["particle"].to_numpy()
    n = len(points)
    if first_audited < window or first_audited >= n:
        raise ValueError("first_audited must be in [window, budget).")
    candidates = np.arange(first_audited, n)
    m = len(candidates)

    scores, enough = {}, {}
    cumulative = np.concatenate([[0.0], np.cumsum(gains)])
    global_score = (cumulative[candidates] - cumulative[candidates - window]) / window
    scores["GLOBAL"] = global_score

    last = np.zeros(n)
    latest = 0
    for t in range(n):
        last[t] = latest
        if gains[t] > 0:
            latest = t
    scores["GTIME"] = -(candidates - last[candidates])

    by_particle = {p: np.where(particle == p)[0] for p in np.unique(particle)}
    own = np.zeros(m)
    for p, idx in by_particle.items():
        for j, t in enumerate(idx):
            if t >= first_audited:
                previous = idx[max(0, j - particle_window):j]
                own[t - first_audited] = pbest_gain[previous].mean() if len(previous) else 0.0
    scores["PARTICLE"] = own

    for k in knn_ks:
        values = np.zeros(m)
        for i, t in enumerate(candidates):
            recent = points[t - window:t]
            dist = np.sum((recent - points[t]) ** 2, axis=1)
            nearest = np.argpartition(dist, k - 1)[:k]
            values[i] = gains[t - window:t][nearest].mean()
        scores[f"KNN{k}"] = values

    names = [f"{kind}_r{r}" for kind in kinds for r in radii]
    for name in names:
        scores[name] = np.zeros(m)
        enough[name] = np.zeros(m, dtype=bool)

    t0 = config["warmup"]
    while t0 < n:
        end = min(t0 + config["retrain_every"], n)
        if end > first_audited:
            train = points[max(0, t0 - config["training_history"]):t0]
            parts = build_partitions(train, config, radii, kinds, seed=int(t0))
            assigned = {kind: parts[kind].assign(points[:end]) for kind in kinds}
            for t in range(max(t0, first_audited), end):
                i = t - first_audited
                recent_gain = gains[t - window:t]
                for kind in kinds:
                    assign = assigned[kind]
                    region = assign[t]
                    recent_regions = assign[t - window:t]
                    for r in radii:
                        selected = parts[kind].pools[r][region][recent_regions]
                        visits = int(selected.sum())
                        name = f"{kind}_r{r}"
                        if visits >= min_visits:
                            scores[name][i] = recent_gain[selected].sum() / visits
                            enough[name][i] = True
                        else:
                            scores[name][i] = global_score[i]
        t0 = end

    label = gains[candidates] > 0
    return scores, enough, label


def run_partition_sweep(base_config, dimensions, grids, seeds, budget,
                        params=None, material_gain=1e-3, cache_path=None,
                        radii=(1, 2, 3), knn_ks=(10, 25, 50), window=100,
                        min_visits=5, first_audited=400, verbose=True):
    """Resumable sweep; one row per (dimension, grid, seed, detector)."""
    cache_path = Path(cache_path) if cache_path else None
    rows = []
    if cache_path is not None and cache_path.exists():
        rows = pd.read_csv(cache_path).to_dict("records")
    finished = {(int(r["dimension"]), r["grid"], int(r["seed"])) for r in rows}

    for dimension in dimensions:
        for seed in seeds:
            config = {**base_config, "dimension": int(dimension),
                      "budget": int(budget), "es_seed": int(seed)}
            run = None
            for rows_n, cols_n in grids:
                grid = f"{rows_n}x{cols_n}"
                if (int(dimension), grid, int(seed)) in finished:
                    continue
                if run is None:
                    run = material_run(run_logged_pso(config, params), material_gain)
                started = perf_counter()
                grid_config = {**config, "som_rows": rows_n, "som_cols": cols_n}
                scores, enough, label = score_candidates(
                    run, grid_config, radii, knn_ks, window, min_visits,
                    first_audited=first_audited)
                seconds = perf_counter() - started
                for name, score in scores.items():
                    rows.append({
                        "dimension": int(dimension), "grid": grid,
                        "neurons": rows_n * cols_n, "seed": int(seed),
                        "method": name, "family": method_family(name),
                        "auc": auc_score(score, label),
                        "coverage": float(enough[name].mean()) if name in enough else 1.0,
                        "improving": int(label.sum()), "audited": len(label),
                        "final_best": float(run["best_value"]),
                        "seconds": seconds,
                    })
                if cache_path is not None:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(rows).to_csv(cache_path, index=False)
                if verbose:
                    print(f"d={dimension:>2} grid={grid:>5} seed={seed}: {seconds:.1f} s")
    return pd.DataFrame(rows)


def _bootstrap_means(matrix, n_boot, rng):
    """Seed-resampled means of every column (NaN-aware): (n_boot, n_methods)."""
    n_seeds = matrix.shape[0]
    picks = rng.integers(0, n_seeds, size=(n_boot, n_seeds))
    return np.nanmean(matrix[picks], axis=1)


def summarize_auc(results, n_boot=2000, random_state=0):
    """Mean AUC per (dimension, grid, detector) with a seed-bootstrap 95% interval."""
    rng = np.random.default_rng(random_state)
    out = []
    for (dimension, grid), part in results.groupby(["dimension", "grid"], sort=True):
        wide = part.pivot(index="seed", columns="method", values="auc")
        boots = _bootstrap_means(wide.to_numpy(), n_boot, rng)
        coverage = part.groupby("method")["coverage"].mean()
        for j, method in enumerate(wide.columns):
            out.append({
                "dimension": dimension, "grid": grid, "method": method,
                "family": method_family(method), "seeds": int(wide[method].notna().sum()),
                "auc": float(np.nanmean(wide[method])),
                "low": float(np.percentile(boots[:, j], 2.5)),
                "high": float(np.percentile(boots[:, j], 97.5)),
                "coverage": float(coverage[method]),
            })
    summary = pd.DataFrame(out)
    order = {f: i for i, f in enumerate(FAMILIES)}
    summary["_family"] = summary["family"].map(order)
    return (summary.sort_values(["dimension", "grid", "_family", "method"])
            .drop(columns="_family").reset_index(drop=True))


def compare_families(results, reference="SOM", n_boot=2000, random_state=0):
    """Reference family against every other, each at its best variant.

    delta = AUC(best reference variant) - AUC(best competitor variant); the
    95% interval resamples seeds and re-selects the best variant each time,
    so the selection advantage is the same on both sides.
    verdict: 'SOM better' if the interval is above 0, 'SOM worse' if below.
    """
    rng = np.random.default_rng(random_state)
    rows = []
    for (dimension, grid), part in results.groupby(["dimension", "grid"], sort=True):
        wide = part.pivot(index="seed", columns="method", values="auc")
        columns = list(wide.columns)
        family_of = np.array([method_family(c) for c in columns])
        means = np.nanmean(wide.to_numpy(), axis=0)
        boots = _bootstrap_means(wide.to_numpy(), n_boot, rng)

        def best(mean_vector, family):
            idx = np.where(family_of == family)[0]
            return idx[int(np.argmax(mean_vector[idx]))]

        ref_idx = best(means, reference)
        ref_boot = boots[:, family_of == reference].max(axis=1)
        for family in FAMILIES:
            if family == reference:
                continue
            comp_idx = best(means, family)
            comp_boot = boots[:, family_of == family].max(axis=1)
            delta = means[ref_idx] - means[comp_idx]
            low, high = np.percentile(ref_boot - comp_boot, [2.5, 97.5])
            rows.append({
                "dimension": dimension, "grid": grid, "competitor": family,
                "reference_variant": columns[ref_idx], "reference_auc": means[ref_idx],
                "competitor_variant": columns[comp_idx], "competitor_auc": means[comp_idx],
                "delta_auc": delta, "low": low, "high": high,
                "verdict": ("SOM better" if low > 0 else
                            "SOM worse" if high < 0 else "indistinguishable"),
            })
    return pd.DataFrame(rows)


def verdict_table(comparison):
    """Competitors by verdict for each (dimension, grid)."""
    table = comparison.pivot_table(index="competitor", columns=["dimension", "grid"],
                                   values="verdict", aggfunc="first")
    order = [f for f in FAMILIES if f in table.index]
    return table.loc[order]
