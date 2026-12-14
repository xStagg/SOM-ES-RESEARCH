"""Particle swarm runner, swarm diagnostics and audit sweep (P01, observation only).

The PSO evaluates every particle position; nothing is skipped or moved by
the SOM. The log has the same columns the audits need as the ES log
(`evaluation`, `improvement`), where `improvement` is the gain in the swarm's
global best produced by that evaluation. Evaluations are logged in the order
they are made (particles of an iteration one after the other).

P01 asks how much repeated exploration a swarm contains, where it happens,
and whether SOM regions (with the evidence rules of E09) identify it better
than the global recent-progress rule.
"""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .audit import normalized_run_points
from .evidence import audit_variants, default_variants
from .objectives import bounds_from_config, rastrigin
from .som import train_som

PSO_DEFAULTS = {
    "n_particles": 30, "inertia": 0.729, "c1": 1.49445, "c2": 1.49445,
    "v_max_fraction": 0.2,
}


def run_logged_pso(config, params=None):
    """Inertia-weight global-best PSO on Rastrigin; every evaluation is logged."""
    p = {**PSO_DEFAULTS, **(params or {})}
    lower, upper = bounds_from_config(config)
    v_max = p["v_max_fraction"] * (upper - lower)
    rng = np.random.default_rng(config["es_seed"])
    n, d, budget = p["n_particles"], config["dimension"], config["budget"]

    pos = rng.uniform(lower, upper, size=(n, d))
    vel = rng.uniform(-v_max, v_max, size=(n, d))
    pbest, pbest_val = pos.copy(), np.full(n, np.inf)
    state = {"gbest": pos[0].copy(), "gbest_val": np.inf}
    points, records = [], []

    def evaluate(i, iteration):
        value = rastrigin(pos[i])
        g_before, p_before = state["gbest_val"], pbest_val[i]
        records.append({
            "evaluation": len(points) + 1, "iteration": iteration,
            "particle": i, "objective": value,
            "improvement": max(g_before - value, 0.0) if np.isfinite(g_before) else 0.0,
            "pbest_improvement": max(p_before - value, 0.0) if np.isfinite(p_before) else 0.0,
            "best_so_far": min(value, g_before),
        })
        points.append(pos[i].copy())
        if value < p_before:
            pbest[i], pbest_val[i] = pos[i].copy(), value
        if value < g_before:
            state["gbest"], state["gbest_val"] = pos[i].copy(), value

    for i in range(min(n, budget)):
        evaluate(i, 0)
    iteration = 0
    while len(points) < budget:
        iteration += 1
        r1, r2 = rng.random((n, d)), rng.random((n, d))
        vel = (p["inertia"] * vel + p["c1"] * r1 * (pbest - pos)
               + p["c2"] * r2 * (state["gbest"] - pos))
        vel = np.clip(vel, -v_max, v_max)
        pos = pos + vel
        outside = (pos < lower) | (pos > upper)
        pos = np.clip(pos, lower, upper)
        vel[outside] = 0.0
        for i in range(n):
            if len(points) >= budget:
                break
            evaluate(i, iteration)

    return {
        "points": np.asarray(points), "log": pd.DataFrame(records),
        "best_value": float(state["gbest_val"]), "best_point": state["gbest"],
        "seed": config["es_seed"], "config": dict(config), "params": p,
    }


def material_run(run, material_gain):
    """Copy of the run whose log ignores global-best gains below material_gain."""
    log = run["log"].copy()
    log["improvement_raw"] = log["improvement"]
    log["improvement"] = np.where(log["improvement"] >= material_gain,
                                  log["improvement"], 0.0)
    return {**run, "log": log}


def swarm_spans(run, config):
    """Chebyshev span of the swarm (normalized coordinates) per complete iteration."""
    points = normalized_run_points(run, config)
    log = run["log"]
    size = run["params"]["n_particles"]
    rows = []
    for iteration, group in log.groupby("iteration"):
        index = group.index.to_numpy()
        if len(index) < size:
            continue
        block = points[index]
        rows.append({"iteration": int(iteration),
                     "last_evaluation": int(group["evaluation"].iloc[-1]),
                     "span": float((block.max(axis=0) - block.min(axis=0)).max())})
    return pd.DataFrame(rows)


def has_earlier_neighbour(points, eps, chunk=500):
    """True where an EARLIER evaluation lies within Chebyshev distance eps."""
    n = len(points)
    flags = np.zeros(n, dtype=bool)
    for a in range(0, n, chunk):
        b = min(a + chunk, n)
        block = points[a:b]
        if a > 0:
            dist, _ = cKDTree(points[:a]).query(
                block, k=1, p=np.inf, distance_upper_bound=eps)
            flags[a:b] |= np.isfinite(dist)
        close = np.abs(block[:, None, :] - block[None, :, :]).max(axis=2) <= eps
        flags[a:b] |= np.tril(close, k=-1).any(axis=1)
    return flags


def swarm_diagnostics(run, config, epsilons=(0.02, 0.05), collapse_tol=0.05):
    """Grid-independent diagnostics: collapse and revisit rates by phase."""
    points = normalized_run_points(run, config)
    n = len(points)
    spans = swarm_spans(run, config)
    below = spans[spans["span"] < collapse_tol]
    collapsed = len(below) > 0
    collapse_eval = int(below["last_evaluation"].iloc[0]) if collapsed else np.nan

    row = {
        "final_best": run["best_value"],
        "collapsed": collapsed,
        "collapse_iteration": int(below["iteration"].iloc[0]) if collapsed else np.nan,
        "collapse_evaluation": collapse_eval,
        "share_after_collapse": (n - collapse_eval) / n if collapsed else 0.0,
        "final_span": float(spans["span"].iloc[-1]),
    }
    after = (np.arange(1, n + 1) > collapse_eval) if collapsed else np.zeros(n, bool)
    for eps in epsilons:
        flags = has_earlier_neighbour(points, eps)
        row[f"revisit_{eps}"] = float(flags.mean())
        row[f"revisit_{eps}_before"] = float(flags[~after].mean()) if (~after).any() else np.nan
        row[f"revisit_{eps}_after"] = float(flags[after].mean()) if after.any() else np.nan
    return row


def concentration(run, config):
    """Fixed-SOM concentration (trained on the first `warmup` evaluations)."""
    points = normalized_run_points(run, config)
    warmup = config["warmup"]
    som = train_som(points[:warmup], config)
    assign = som.predict(points)
    later = np.bincount(assign[warmup:], minlength=som.n_neurons)
    return {"fixed_largest_share": float(later.max() / later.sum()),
            "fixed_occupied_regions": int(np.count_nonzero(later))}


def run_pso_sweep(base_config, dimensions, grids, seeds, budgets,
                  variants=None, params=None, cache_dir=None,
                  epsilons=(0.02, 0.05), collapse_tol=0.05,
                  material_gain=1e-3, verbose=True):
    """Resumable sweep. Returns (audit rows in E09 format, diagnostics).

    A converging swarm keeps producing numerically tiny improvements of the
    global best. For the audits, gains below `material_gain` are set to 0,
    so that "improving candidate" means a material improvement.
    """
    variants = default_variants() if variants is None else variants
    cache_dir = Path(cache_dir) if cache_dir else None
    audit_rows, diag_rows = [], []
    if cache_dir is not None:
        if (cache_dir / "sweep_results.csv").exists():
            audit_rows = pd.read_csv(cache_dir / "sweep_results.csv").to_dict("records")
        if (cache_dir / "diagnostics.csv").exists():
            diag_rows = pd.read_csv(cache_dir / "diagnostics.csv").to_dict("records")
    finished = ({(int(r["dimension"]), r["grid"], int(r["seed"])) for r in audit_rows}
                & {(int(r["dimension"]), r["grid"], int(r["seed"])) for r in diag_rows})

    for dimension in dimensions:
        for seed in seeds:
            pso_config = {**base_config, "dimension": int(dimension),
                          "budget": int(budgets[dimension]), "es_seed": int(seed)}
            run, swarm = None, None
            for rows_n, cols_n in grids:
                grid = f"{rows_n}x{cols_n}"
                if (int(dimension), grid, int(seed)) in finished:
                    continue
                if run is None:
                    run = run_logged_pso(pso_config, params)
                    swarm = swarm_diagnostics(run, pso_config, epsilons, collapse_tol)
                started = perf_counter()
                config = {**pso_config, "som_rows": rows_n, "som_cols": cols_n}
                audit_run = material_run(run, material_gain)
                result_rows, fit_seconds = audit_variants(audit_run, config, variants)
                extra = concentration(run, config)
                seconds = perf_counter() - started
                tags = dict(dimension=int(dimension), grid=grid,
                            neurons=rows_n * cols_n, seed=int(seed),
                            budget=int(budgets[dimension]))
                for r in result_rows:
                    r.update(tags, final_best=run["best_value"], seconds=seconds)
                audit_rows.extend(result_rows)
                diag_rows.append({**tags, **swarm, **extra})
                if cache_dir is not None:
                    cache_dir.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(audit_rows).to_csv(cache_dir / "sweep_results.csv", index=False)
                    pd.DataFrame(diag_rows).to_csv(cache_dir / "diagnostics.csv", index=False)
                if verbose:
                    print(f"d={dimension:>2} grid={grid:>5} seed={seed}: "
                          f"{seconds:.1f} s (SOM fits {fit_seconds:.1f} s)")
    return pd.DataFrame(audit_rows), pd.DataFrame(diag_rows)


def summarize_diagnostics(diagnostics, epsilons=(0.02, 0.05)):
    """Medians and means per (dimension, grid) of swarm and concentration metrics."""
    columns = {
        "runs": ("seed", "size"),
        "collapsed_runs": ("collapsed", "sum"),
        "median_collapse_evaluation": ("collapse_evaluation", "median"),
        "median_share_after_collapse": ("share_after_collapse", "median"),
        "mean_final_span": ("final_span", "mean"),
        "mean_fixed_largest_share": ("fixed_largest_share", "mean"),
        "mean_fixed_occupied_regions": ("fixed_occupied_regions", "mean"),
        "median_final_best": ("final_best", "median"),
    }
    for eps in epsilons:
        for phase in ("", "_before", "_after"):
            columns[f"revisit_{eps}{phase}"] = (f"revisit_{eps}{phase}", "mean")
    grouped = diagnostics.groupby(["dimension", "neurons", "grid"], sort=True)
    return grouped.agg(**columns).reset_index()


def repetition_check(summary, share_min=0.30):
    """Pre-registered reading R1: repeated exploration is substantial if the
    median share of evaluations spent after swarm collapse is >= share_min."""
    out = summary[["dimension", "grid", "runs", "collapsed_runs",
                   "median_collapse_evaluation",
                   "median_share_after_collapse"]].copy()
    out["substantial_repetition"] = out["median_share_after_collapse"] >= share_min
    return out
