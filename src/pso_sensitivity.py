"""Sensitivity of the P01 results to PSO parameters and topology (P01b).

P01 used one standard PSO (inertia 0.729, c1 = c2 = 1.49445, global best).
Here the same audits (E09 evidence variants) run on swarms with other
inertia, cognitive/social balance, topology and size, to check whether the
regional advantage seen in P01 depends on how fast the swarm collapses.

Observation only: every particle position is evaluated; nothing is skipped
or moved. "Improvement" is the gain in the swarm's global best (gains below
`material_gain` count as 0), as in P01.
"""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .audit import normalized_run_points
from .evidence import (audit_variants, default_variants, evidence_check,
                       summarize_evidence)
from .objectives import bounds_from_config, rastrigin
from .pso import PSO_DEFAULTS, material_run, swarm_diagnostics

# Pre-registered parameter sets; each must lie in the order-2 stability
# region  c1 + c2 < 24 (1 - w^2) / (7 - 5 w),  -1 < w < 1.
PSO_CONFIGS = {
    "STD": {},                                         # P01 setting
    "W04": {"inertia": 0.4},                           # low inertia
    "W09": {"inertia": 0.9, "c1": 0.85, "c2": 0.85},   # high inertia
    "COG": {"c1": 2.0, "c2": 1.0},                     # cognitive-heavy
    "SOC": {"c1": 1.0, "c2": 2.0},                     # social-heavy
    "RING": {"topology": "ring"},                      # local-best ring
    "N60": {"n_particles": 60},                        # larger swarm
}


def stability_bound(inertia):
    """Upper bound on c1 + c2 for order-2 stability."""
    return 24.0 * (1.0 - inertia**2) / (7.0 - 5.0 * inertia)


def full_params(overrides=None):
    params = {**PSO_DEFAULTS, "topology": "global", **(overrides or {})}
    if params["topology"] not in ("global", "ring"):
        raise ValueError("topology must be 'global' or 'ring'")
    return params


def is_stable(params):
    w, total = params["inertia"], params["c1"] + params["c2"]
    return -1.0 < w < 1.0 and 0.0 < total < stability_bound(w)


def run_logged_pso_variant(config, overrides=None):
    """PSO with global-best or ring (local-best) topology; every evaluation logged.

    With topology 'global' and default parameters it reproduces
    `run_logged_pso` exactly.
    """
    p = full_params(overrides)
    if not is_stable(p):
        raise ValueError(f"Parameters outside the stability region: {p}")
    lower, upper = bounds_from_config(config)
    v_max = p["v_max_fraction"] * (upper - lower)
    rng = np.random.default_rng(config["es_seed"])
    n, d, budget = p["n_particles"], config["dimension"], config["budget"]

    pos = rng.uniform(lower, upper, size=(n, d))
    vel = rng.uniform(-v_max, v_max, size=(n, d))
    pbest, pbest_val = pos.copy(), np.full(n, np.inf)
    state = {"gbest": pos[0].copy(), "gbest_val": np.inf}
    points, records = [], []
    index = np.arange(n)
    ring = np.stack([np.roll(index, 1), index, np.roll(index, -1)], axis=1)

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
        if p["topology"] == "ring":
            best_neighbour = ring[index, np.argmin(pbest_val[ring], axis=1)]
            guide = pbest[best_neighbour]
        else:
            guide = state["gbest"]
        vel = (p["inertia"] * vel + p["c1"] * r1 * (pbest - pos)
               + p["c2"] * r2 * (guide - pos))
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


def rms_spreads(run, config):
    """Per-coordinate RMS dispersion of the swarm (normalized), per complete iteration.

    0.29 for particles uniform in the box; less strict than the largest
    coordinate range because one stray particle moves it only a little.
    """
    points = normalized_run_points(run, config)
    size = run["params"]["n_particles"]
    rows = []
    for iteration, group in run["log"].groupby("iteration"):
        idx = group.index.to_numpy()
        if len(idx) < size:
            continue
        block = points[idx]
        rows.append({
            "iteration": int(iteration),
            "last_evaluation": int(group["evaluation"].iloc[-1]),
            "rms": float(np.sqrt(((block - block.mean(axis=0)) ** 2).mean())),
        })
    return pd.DataFrame(rows)


def swarm_diagnostics_v2(run, config, epsilons=(0.02, 0.05),
                         collapse_tol=0.05, rms_tol=0.02):
    """P01 diagnostics plus a relative collapse criterion (RMS dispersion)."""
    row = swarm_diagnostics(run, config, epsilons, collapse_tol)
    spreads = rms_spreads(run, config)
    below = spreads[spreads["rms"] < rms_tol]
    n = len(run["points"])
    collapsed = len(below) > 0
    evaluation = int(below["last_evaluation"].iloc[0]) if collapsed else np.nan
    row.update({
        "collapsed_rms": collapsed,
        "collapse_evaluation_rms": evaluation,
        "share_after_collapse_rms": (n - evaluation) / n if collapsed else 0.0,
        "final_rms": float(spreads["rms"].iloc[-1]),
    })
    return row


def run_sensitivity_sweep(base_config, dimensions, seeds, budget, grid=(6, 6),
                          configs=None, variants=None, cache_dir=None,
                          epsilons=(0.02, 0.05), collapse_tol=0.05,
                          rms_tol=0.02, material_gain=1e-3, verbose=True):
    """Resumable sweep over PSO configuration x dimension x seed (one SOM grid)."""
    configs = PSO_CONFIGS if configs is None else configs
    variants = default_variants() if variants is None else variants
    cache_dir = Path(cache_dir) if cache_dir else None
    rows_n, cols_n = grid
    grid_name = f"{rows_n}x{cols_n}"
    audit_rows, diag_rows = [], []
    if cache_dir is not None:
        if (cache_dir / "sweep_results.csv").exists():
            audit_rows = pd.read_csv(cache_dir / "sweep_results.csv").to_dict("records")
        if (cache_dir / "diagnostics.csv").exists():
            diag_rows = pd.read_csv(cache_dir / "diagnostics.csv").to_dict("records")
    key = lambda r: (r["config"], int(r["dimension"]), int(r["seed"]))
    finished = {key(r) for r in audit_rows} & {key(r) for r in diag_rows}

    for name, overrides in configs.items():
        for dimension in dimensions:
            for seed in seeds:
                if (name, int(dimension), int(seed)) in finished:
                    continue
                started = perf_counter()
                config = {**base_config, "dimension": int(dimension),
                          "budget": int(budget), "es_seed": int(seed),
                          "som_rows": rows_n, "som_cols": cols_n}
                run = run_logged_pso_variant(config, overrides)
                swarm = swarm_diagnostics_v2(run, config, epsilons,
                                             collapse_tol, rms_tol)
                result_rows, fit_seconds = audit_variants(
                    material_run(run, material_gain), config, variants)
                seconds = perf_counter() - started
                tags = dict(config=name, dimension=int(dimension),
                            grid=grid_name, neurons=rows_n * cols_n,
                            seed=int(seed), budget=int(budget))
                for r in result_rows:
                    r.update(tags, final_best=run["best_value"], seconds=seconds)
                audit_rows.extend(result_rows)
                diag_rows.append({**tags, **swarm})
                if cache_dir is not None:
                    cache_dir.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(audit_rows).to_csv(cache_dir / "sweep_results.csv", index=False)
                    pd.DataFrame(diag_rows).to_csv(cache_dir / "diagnostics.csv", index=False)
                if verbose:
                    print(f"{name:>4} d={dimension:>2} seed={seed}: "
                          f"{seconds:.1f} s (SOM fits {fit_seconds:.1f} s)")
    return pd.DataFrame(audit_rows), pd.DataFrame(diag_rows)


def summarize_configs(diagnostics):
    """Collapse and repetition per (config, dimension)."""
    grouped = diagnostics.groupby(["config", "dimension"], sort=False)
    out = grouped.agg(
        runs=("seed", "size"),
        collapsed_span=("collapsed", "sum"),
        collapsed_rms=("collapsed_rms", "sum"),
        median_share_after_span=("share_after_collapse", "median"),
        median_share_after_rms=("share_after_collapse_rms", "median"),
        mean_final_rms=("final_rms", "mean"),
        revisit_05=("revisit_0.05", "mean"),
        revisit_05_before=("revisit_0.05_before", "mean"),
        median_final_best=("final_best", "median"),
    ).reset_index()
    order = {name: i for i, name in enumerate(PSO_CONFIGS)}
    out["_order"] = out["config"].map(order)
    return (out.sort_values(["dimension", "_order"]).drop(columns="_order")
            .reset_index(drop=True))


def summarize_sensitivity(results, n_boot=2000):
    """E09-style summary per configuration, stacked with a `config` column."""
    parts = []
    for name, part in results.groupby("config", sort=False):
        summary = summarize_evidence(part, n_boot=n_boot)
        summary.insert(0, "config", name)
        parts.append(summary)
    return pd.concat(parts, ignore_index=True)


def sensitivity_check(summary, coverage_min=0.80, gap_max=0.10):
    """Pre-registered check (as P01 R2) for every configuration."""
    parts = []
    for name, part in summary.groupby("config", sort=False):
        check = evidence_check(part, coverage_min, gap_max)
        check.insert(0, "config", name)
        parts.append(check)
    return pd.concat(parts, ignore_index=True)


def robustness_table(check):
    """Per (dimension, config): how many variants pass, and pooling variants."""
    rows = []
    for (dimension, name), part in check.groupby(["dimension", "config"], sort=False):
        passed = part[part["advantage"]]
        pooled = passed[passed["family"] == "pooling"]
        rows.append({
            "dimension": dimension, "config": name,
            "variants_passing": len(passed),
            "pooling_passing": len(pooled),
            "passing_variants": ", ".join(passed["variant"]) or "none",
            "best_delta_lift": (float(passed["delta_lift"].min())
                                if len(passed) else np.nan),
        })
    return pd.DataFrame(rows)


def compare_with_p01(results, p01_results, columns=("enough", "flagged",
                                                    "improving_flagged",
                                                    "improving_total")):
    """Count mismatches between the STD configuration and P01 (same seeds)."""
    keys = ["dimension", "grid", "seed", "rule", "variant"]
    std = results[results["config"] == "STD"]
    merged = std.merge(p01_results, on=keys, suffixes=("", "_p01"))
    if merged.empty:
        return {"compared": 0, "mismatches": 0}
    bad = np.zeros(len(merged), dtype=bool)
    for column in columns:
        bad |= merged[column].to_numpy() != merged[f"{column}_p01"].to_numpy()
    return {"compared": len(merged), "mismatches": int(bad.sum())}
