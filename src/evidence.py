"""Evidence rules for the regional audit: minimum visits, window size, pooling (E09).

One logged (1+1)-ES run and one sequence of retrained SOMs are shared by
every rule variant, so variants differ only in how evidence is counted:

- minimum visits: how many recent visits a region needs before it can be judged;
- window: how many recent offspring are looked at;
- pooling: evidence of a region = visits and gains summed over all neurons
  within Chebyshev grid distance `radius` (radius 0 = the neuron alone).

Every variant is audited on the SAME candidates (from `first_audited` on),
so flag rates and lifts are directly comparable. Observation only.
"""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .audit import normalized_run_points
from .es import run_logged_es
from .som import train_som


def default_variants():
    """Pre-registered rule variants (window, min_visits, pooling radius)."""
    rows = [("REF", "reference", 100, 5, 0)]
    rows += [(f"M{m}", "min_visits", 100, m, 0) for m in (1, 2, 3)]
    rows += [(f"W{w}", "window", w, 5, 0) for w in (200, 400)]
    rows += [(f"P{r}", "pooling", 100, 5, r) for r in (1, 2, 3)]
    return pd.DataFrame(rows, columns=["variant", "family", "window",
                                       "min_visits", "radius"])


def _fit_periods(points, config):
    """Retrained SOMs as in audit_retrained_som: (start, end, som, assignments)."""
    periods, t = [], config["warmup"]
    n = len(points)
    seconds = 0.0
    while t < n:
        start = max(0, t - config["training_history"])
        t0 = perf_counter()
        som = train_som(points[start:t], config)
        seconds += perf_counter() - t0
        end = min(t + config["retrain_every"], n)
        periods.append((t, end, som, som.predict(points[:end])))
        t = end
    return periods, seconds


def audit_variants(run, config, variants, first_audited=None):
    """Audit every variant (and the global rule per window) on one run."""
    points = normalized_run_points(run, config)
    improvements = run["log"]["improvement"].to_numpy(dtype=float)
    n = len(points)
    threshold = config["max_mean_improvement"]
    windows = sorted(set(variants["window"]))
    if first_audited is None:
        first_audited = max(max(windows), config["warmup"])
    if first_audited < max(windows):
        raise ValueError("first_audited must cover the largest window.")
    audited = n - first_audited
    if audited <= 0:
        raise ValueError("Budget too small for the largest window.")

    periods, fit_seconds = _fit_periods(points, config)
    specs = list(variants[["window", "min_visits", "radius"]].itertuples(index=False))
    flagged = np.zeros((len(specs), audited), dtype=bool)
    enough = np.zeros((len(specs), audited), dtype=bool)

    for start, end, som, assign in periods:
        cheb = np.max(np.abs(som.grid[:, None, :] - som.grid[None, :, :]), axis=2)
        masks = {r: cheb <= r for r in set(variants["radius"])}
        for t in range(max(start, first_audited), end):
            region = assign[t]
            for v, (window, min_visits, radius) in enumerate(specs):
                selected = masks[radius][region][assign[t - window:t]]
                visits = int(selected.sum())
                if visits >= min_visits:
                    enough[v, t - first_audited] = True
                    gain = improvements[t - window:t][selected].sum()
                    flagged[v, t - first_audited] = gain / visits <= threshold

    cumulative = np.concatenate([[0.0], np.cumsum(improvements)])
    candidate = np.arange(first_audited, n)
    improving = improvements[candidate] > 0

    def summary_row(rule, name, family, window, min_visits, radius, flags, ok):
        return {
            "rule": rule, "variant": name, "family": family, "window": window,
            "min_visits": min_visits, "radius": radius, "audited": audited,
            "enough": int(ok.sum()), "flagged": int(flags.sum()),
            "improving_flagged": int(np.sum(flags & improving)),
            "improving_total": int(improving.sum()),
            "flagged_gain": float(improvements[candidate][flags].sum()),
            "total_gain": float(improvements[candidate].sum()),
        }

    rows = []
    for v, row in enumerate(variants.itertuples(index=False)):
        rows.append(summary_row("som", row.variant, row.family, row.window,
                                row.min_visits, row.radius,
                                flagged[v], enough[v]))
    for window in windows:
        mean_gain = (cumulative[candidate] - cumulative[candidate - window]) / window
        flags = mean_gain <= threshold
        rows.append(summary_row("global", f"G{window}", "global", window,
                                np.nan, np.nan, flags,
                                np.ones(audited, dtype=bool)))
    return rows, fit_seconds


def run_evidence_sweep(base_config, dimensions, grids, seeds, budgets,
                       variants=None, cache_path=None, scale_mutation=True,
                       reference_dimension=2, verbose=True):
    """Resumable sweep over dimension x grid x seed; long-format results."""
    variants = default_variants() if variants is None else variants
    cache_path = Path(cache_path) if cache_path else None
    rows = []
    if cache_path is not None and cache_path.exists():
        rows = pd.read_csv(cache_path).to_dict("records")
    finished = {(int(r["dimension"]), r["grid"], int(r["seed"])) for r in rows}

    for dimension in dimensions:
        for seed in seeds:
            fraction = base_config["mutation_fraction"]
            if scale_mutation:
                fraction *= float(np.sqrt(reference_dimension / dimension))
            es_config = {**base_config, "dimension": int(dimension),
                         "budget": int(budgets[dimension]),
                         "mutation_fraction": fraction, "es_seed": int(seed)}
            run = None
            for rows_n, cols_n in grids:
                grid = f"{rows_n}x{cols_n}"
                if (int(dimension), grid, int(seed)) in finished:
                    continue
                if run is None:
                    run = run_logged_es(es_config)
                started = perf_counter()
                config = {**es_config, "som_rows": rows_n, "som_cols": cols_n}
                result_rows, fit_seconds = audit_variants(run, config, variants)
                seconds = perf_counter() - started
                for r in result_rows:
                    r.update(dimension=int(dimension), grid=grid,
                             neurons=rows_n * cols_n, seed=int(seed),
                             budget=int(budgets[dimension]),
                             final_best=float(run["best_value"]),
                             seconds=seconds)
                rows.extend(result_rows)
                if cache_path is not None:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(rows).to_csv(cache_path, index=False)
                if verbose:
                    print(f"d={dimension:>2} grid={grid:>5} seed={seed}: "
                          f"{seconds:.1f} s (SOM fits {fit_seconds:.1f} s)")
    return pd.DataFrame(rows)


def _lift(frame):
    """P(improving | flagged) relative to P(improving); below 1 is better."""
    flagged, audited = frame["flagged"].sum(), frame["audited"].sum()
    total = frame["improving_total"].sum()
    if flagged == 0 or total == 0:
        return np.nan
    return (frame["improving_flagged"].sum() / flagged) / (total / audited)


def summarize_evidence(results, n_boot=2000, random_state=0):
    """Per (dimension, grid, variant): coverage, flag rate, lift vs global, CI.

    delta_lift = lift(SOM variant) - lift(global rule with the same window),
    pooled over seeds; the 95% interval resamples seeds.
    """
    rng = np.random.default_rng(random_state)
    som = results[results["rule"] == "som"]
    glob = results[results["rule"] == "global"].copy()
    glob["window"] = glob["window"].astype(int)
    out = []
    for (dimension, grid, variant), s in som.groupby(
            ["dimension", "grid", "variant"], sort=False):
        window = int(s["window"].iloc[0])
        g = glob[(glob["dimension"] == dimension) & (glob["grid"] == grid)
                 & (glob["window"] == window)]
        s = s.sort_values("seed").reset_index(drop=True)
        g = g.sort_values("seed").reset_index(drop=True)
        assert list(s["seed"]) == list(g["seed"])

        coverage = float((s["enough"] / s["audited"]).mean())
        flag_fraction = float((s["flagged"] / s["audited"]).mean())
        flag_fraction_global = float((g["flagged"] / g["audited"]).mean())
        lift, lift_global = _lift(s), _lift(g)
        deltas = []
        for _ in range(n_boot):
            pick = rng.integers(0, len(s), len(s))
            deltas.append(_lift(s.iloc[pick]) - _lift(g.iloc[pick]))
        deltas = np.asarray(deltas)
        valid = np.isfinite(deltas)
        low, high = ((np.percentile(deltas[valid], 2.5),
                      np.percentile(deltas[valid], 97.5))
                     if valid.sum() > 0.8 * n_boot else (np.nan, np.nan))
        out.append({
            "dimension": dimension, "grid": grid, "neurons": s["neurons"].iloc[0],
            "variant": variant, "family": s["family"].iloc[0],
            "window": window, "min_visits": s["min_visits"].iloc[0],
            "radius": s["radius"].iloc[0], "seeds": len(s),
            "coverage": coverage, "flag_fraction": flag_fraction,
            "flag_fraction_global": flag_fraction_global,
            "flag_gap": abs(flag_fraction - flag_fraction_global),
            "improving_flagged": float(s["improving_flagged"].mean()),
            "improving_total": float(s["improving_total"].mean()),
            "lift": lift, "lift_global": lift_global,
            "delta_lift": lift - lift_global,
            "delta_low": low, "delta_high": high,
        })
    return pd.DataFrame(out).sort_values(["dimension", "neurons", "family", "variant"])


def evidence_check(summary, coverage_min=0.80, gap_max=0.10):
    """Pre-registered reading of E09; every condition must hold.

    1. coverage >= coverage_min (the rule judges most candidates);
    2. |flag rate - global flag rate| <= gap_max (comparable rate);
    3. delta_lift < 0 with the 95% interval entirely below 0
       (flagged candidates are less likely to improve than under the global rule).
    """
    check = summary[["dimension", "grid", "variant", "family", "coverage",
                     "flag_gap", "lift", "lift_global", "delta_lift",
                     "delta_low", "delta_high"]].copy()
    check["c1_coverage"] = check["coverage"] >= coverage_min
    check["c2_similar_rate"] = check["flag_gap"] <= gap_max
    check["c3_better_than_global"] = check["delta_high"] < 0
    check["advantage"] = (check["c1_coverage"] & check["c2_similar_rate"]
                          & check["c3_better_than_global"])
    return check
