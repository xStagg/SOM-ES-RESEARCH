"""Sweeps of the regional audits over dimension, SOM grid and seed (E08).

Each configuration runs one logged (1+1)-ES, then three observation-only
audits on the same log: a fixed SOM trained on the warmup, a SOM retrained
every `retrain_every` evaluations, and the global recent-progress rule.
Nothing here changes the optimization trajectory.
"""
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .audit import (audit_global_progress, audit_regional_rule,
                    audit_retrained_som, normalized_run_points)
from .es import run_logged_es
from .som import train_som


def _eligible(audit):
    return audit.loc[audit["full_window"]].reset_index(drop=True)


def _flag_stats(prefix, audit):
    flags = audit["flagged"].to_numpy(dtype=bool)
    improving = audit["improvement"].gt(0).to_numpy()
    total_gain = float(audit["improvement"].sum())
    flagged_gain = float(audit.loc[flags, "improvement"].sum())
    return {
        f"{prefix}_flagged": int(flags.sum()),
        f"{prefix}_flag_fraction": float(flags.mean()),
        f"{prefix}_improving_flagged": int(np.sum(flags & improving)),
        f"{prefix}_non_improving_flagged": int(np.sum(flags & ~improving)),
        f"{prefix}_flagged_gain_share": (
            flagged_gain / total_gain if total_gain > 0 else np.nan),
    }


def audit_one_configuration(config):
    """ES run plus fixed, retrained and global audits for one configuration."""
    started = perf_counter()
    run = run_logged_es(config)
    points = normalized_run_points(run, config)
    warmup = config["warmup"]

    # Fixed SOM trained on the warmup only (the E02 design).
    fixed_som = train_som(points[:warmup], config)
    assignments = fixed_som.predict(points)
    later = np.bincount(assignments[warmup:], minlength=fixed_som.n_neurons)
    fixed_audit = audit_regional_rule(
        run, points, assignments, fixed_som.n_neurons, config,
        som_weights=fixed_som.weights)

    adaptive_audit, snapshots = audit_retrained_som(run, config)
    global_audit = audit_global_progress(run, config)

    fixed, adaptive, glob = map(
        _eligible, (fixed_audit, adaptive_audit, global_audit))
    assert (np.array_equal(fixed["evaluation"], glob["evaluation"])
            and np.array_equal(adaptive["evaluation"], glob["evaluation"]))

    g_flags = glob["flagged"].to_numpy(dtype=bool)
    f_flags = fixed["flagged"].to_numpy(dtype=bool)
    r_flags = adaptive["flagged"].to_numpy(dtype=bool)

    diagnostics = fixed_som.diagnostics(points[:warmup])

    row = {
        "final_best": float(run["best_value"]),
        "audited_candidates": len(glob),
        "improving_candidates": int(glob["improvement"].gt(0).sum()),
        # Fixed SOM representation
        "fixed_largest_share": float(later.max() / later.sum()),
        "fixed_occupied_regions": int(np.count_nonzero(later)),
        "fixed_quantization_error": diagnostics["quantization_error"],
        "fixed_topographic_error_4": diagnostics["topographic_error_4"],
        # Retrained SOM representation
        "window_largest_share": float(adaptive["window_largest_region_share"].mean()),
        "window_occupied_regions": float(adaptive["window_occupied_regions"].mean()),
        "evidence_coverage": float(adaptive["enough_evidence"].mean()),
        "mean_bmu_distance": float(adaptive["bmu_distance"].mean()),
        "retrainings": len(snapshots),
        "retrain_seconds": float(snapshots["training_seconds"].sum()),
        # Agreement with the global rule
        "fixed_agreement_global": float(np.mean(f_flags == g_flags)),
        "retrained_agreement_global": float(np.mean(r_flags == g_flags)),
        "retrained_only_flags": int(np.sum(r_flags & ~g_flags)),
        "global_only_flags": int(np.sum(~r_flags & g_flags)),
    }
    row.update(_flag_stats("global", glob))
    row.update(_flag_stats("fixed", fixed))
    row.update(_flag_stats("retrained", adaptive))
    row["seconds"] = perf_counter() - started
    return row


def run_sweep(base_config, dimensions, grids, seeds, budgets,
              cache_path=None, scale_mutation=True, reference_dimension=2,
              verbose=True):
    """Run audit_one_configuration over a grid; resumable through a CSV cache.

    scale_mutation keeps the mutation step LENGTH constant across dimensions:
    the per-coordinate fraction is multiplied by sqrt(reference_dimension / d),
    so dimension is not confounded with a longer step.
    """
    cache_path = Path(cache_path) if cache_path else None
    rows = []
    if cache_path is not None and cache_path.exists():
        rows = pd.read_csv(cache_path).to_dict("records")
    finished = {(int(r["dimension"]), r["grid"], int(r["seed"])) for r in rows}

    for dimension in dimensions:
        for rows_n, cols_n in grids:
            grid = f"{rows_n}x{cols_n}"
            for seed in seeds:
                if (dimension, grid, int(seed)) in finished:
                    continue
                fraction = base_config["mutation_fraction"]
                if scale_mutation:
                    fraction *= float(np.sqrt(reference_dimension / dimension))
                config = {
                    **base_config, "dimension": int(dimension),
                    "budget": int(budgets[dimension]),
                    "mutation_fraction": fraction,
                    "som_rows": rows_n, "som_cols": cols_n,
                    "es_seed": int(seed),
                }
                row = audit_one_configuration(config)
                row.update(dimension=int(dimension), grid=grid,
                           mutation_fraction=fraction,
                           neurons=rows_n * cols_n, seed=int(seed),
                           budget=int(budgets[dimension]))
                rows.append(row)

                if cache_path is not None:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(rows).to_csv(cache_path, index=False)
                if verbose:
                    print(f"d={dimension:>2} grid={grid:>5} seed={seed}: "
                          f"{row['seconds']:.1f} s")

    results = pd.DataFrame(rows)
    front = ["dimension", "grid", "neurons", "seed", "budget"]
    return results[front + [c for c in results.columns if c not in front]]


def summarize_sweep(results):
    """Mean over seeds for every (dimension, grid)."""
    mean_columns = [
        "fixed_largest_share", "fixed_occupied_regions",
        "fixed_quantization_error", "fixed_topographic_error_4",
        "window_largest_share", "window_occupied_regions",
        "evidence_coverage", "fixed_agreement_global",
        "retrained_agreement_global", "global_flag_fraction",
        "fixed_flag_fraction", "retrained_flag_fraction",
        "global_improving_flagged", "fixed_improving_flagged",
        "retrained_improving_flagged", "improving_candidates",
        "final_best",
    ]
    grouped = results.groupby(["dimension", "neurons", "grid"], sort=True)
    summary = grouped[mean_columns].mean()
    summary.insert(0, "seeds", grouped.size())
    return summary.reset_index().sort_values(["dimension", "neurons"])


def advantage_check(results, share_max=0.5, flag_gap_max=0.10):
    """Pre-registered reading of E08, one row per (dimension, grid).

    A regional advantage is a candidate only if ALL hold, averaged over seeds:
      1. the fixed SOM spreads later offspring: largest region share < share_max;
      2. the retrained SOM flags fewer improving candidates than the global rule;
      3. at a similar flag rate: |retrained - global flag fraction| <= flag_gap_max.
    The seed counts show how consistent condition 2 is. In high dimensions a
    fixed-step ES improves rarely, so read condition 2 together with the mean
    number of improving candidates (a handful of events is weak evidence).
    """
    rows = []
    for (dimension, neurons, grid), g in results.groupby(
            ["dimension", "neurons", "grid"], sort=True):
        share = float(g["fixed_largest_share"].mean())
        som_imp = float(g["retrained_improving_flagged"].mean())
        glob_imp = float(g["global_improving_flagged"].mean())
        gap = float(abs(g["retrained_flag_fraction"].mean()
                        - g["global_flag_fraction"].mean()))
        fewer = int((g["retrained_improving_flagged"]
                     < g["global_improving_flagged"]).sum())
        more = int((g["retrained_improving_flagged"]
                    > g["global_improving_flagged"]).sum())
        c1, c2, c3 = share < share_max, som_imp < glob_imp, gap <= flag_gap_max
        rows.append({
            "dimension": dimension, "grid": grid, "neurons": neurons,
            "fixed_largest_share": share,
            "retrained_improving_flagged": som_imp,
            "global_improving_flagged": glob_imp,
            "flag_fraction_gap": gap,
            "seeds_fewer_improving": fewer, "seeds_more_improving": more,
            "improving_candidates": float(g["improving_candidates"].mean()),
            "seeds": len(g),
            "c1_spread": c1, "c2_fewer_improving": c2, "c3_similar_rate": c3,
            "regional_advantage_candidate": bool(c1 and c2 and c3),
        })
    return pd.DataFrame(rows).sort_values(["dimension", "neurons"])
