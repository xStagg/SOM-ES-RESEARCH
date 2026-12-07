"""Observation-only audits of regional stagnation rules (E02-E03).

Every audit replays an already-logged ES run: no offspring is ever withheld,
so the optimization trajectory is never changed.
"""
from time import perf_counter

import numpy as np
import pandas as pd

from .objectives import bounds_from_config, normalize
from .som import train_som


def _check_log(log, n_points):
    if len(log) != n_points:
        raise ValueError("Point and log lengths must match.")
    if not np.array_equal(log["evaluation"].to_numpy(),
                          np.arange(1, len(log) + 1)):
        raise ValueError("Log must be in evaluation order.")
    improvements = log["improvement"].to_numpy(dtype=float)
    if not np.all(np.isfinite(improvements[1:])) or np.any(improvements[1:] < 0):
        raise ValueError("Offspring improvements must be finite and >= 0.")
    return improvements


def normalized_run_points(run, config):
    lower, upper = bounds_from_config(config)
    return normalize(run["points"], lower, upper)


def audit_regional_rule(run, normalized_points, assignments, n_regions,
                        config, som_weights=None):
    """Fixed-assignment audit (one region label per evaluated point).

    For candidate t only evaluations 1..t-1 inside the trailing window are
    used. Index 0 (the initial parent) is never counted as an offspring.
    """
    warmup = config["warmup"]
    window = config["window"]
    min_visits = config["min_visits"]
    gain_threshold = config["max_mean_improvement"]

    log = run["log"].reset_index(drop=True).copy()
    assignments = np.asarray(assignments)
    improvements = _check_log(log, len(assignments))

    if not 1 <= warmup < len(log):
        raise ValueError("Invalid warmup size.")
    if not 1 <= min_visits <= window:
        raise ValueError("Require 1 <= min_visits <= window.")
    if (not np.issubdtype(assignments.dtype, np.integer)
            or np.any(assignments < 0) or np.any(assignments >= n_regions)):
        raise ValueError("Invalid region assignments.")

    rows = []
    for t in range(warmup, len(log)):
        start = max(1, t - window)
        past_regions = assignments[start:t]
        past_gain = improvements[start:t]

        visits = np.bincount(past_regions, minlength=n_regions)
        gains = np.bincount(past_regions, weights=past_gain,
                            minlength=n_regions)

        region = int(assignments[t])
        count = int(visits[region])
        mean_gain = float(gains[region] / count) if count > 0 else np.nan
        full = len(past_regions) == window
        enough = full and count >= min_visits

        rows.append({
            "region": region,
            "recent_history_size": len(past_regions),
            "full_window": bool(full),
            "regional_visits_before": count,
            "regional_gain_before": float(gains[region]),
            "regional_mean_gain_before": mean_gain,
            "enough_evidence": bool(enough),
            "flagged": bool(enough and mean_gain <= gain_threshold),
        })

    result = pd.concat(
        [log.iloc[warmup:].reset_index(drop=True), pd.DataFrame(rows)], axis=1)

    if som_weights is not None:
        result["bmu_distance"] = np.linalg.norm(
            normalized_points[warmup:] - som_weights[assignments[warmup:]],
            axis=1)
    else:
        result["bmu_distance"] = np.nan
    return result


def global_assignments(n_points):
    """One region containing everything: the global recent-progress rule."""
    return np.zeros(n_points, dtype=int)


def summarize_regional_audit(audit):
    eligible = audit.loc[audit["full_window"]].copy()
    if eligible.empty:
        raise ValueError("No candidates have a full recent window.")

    table = (
        eligible.groupby("flagged")
        .agg(
            candidates=("evaluation", "size"),
            accepted_offspring=("accepted", "sum"),
            acceptance_rate=("accepted", "mean"),
            total_improvement=("improvement", "sum"),
            mean_prior_regional_visits=("regional_visits_before", "mean"),
            mean_bmu_distance=("bmu_distance", "mean"),
        )
        .rename(index={False: "Not flagged", True: "Would exclude"})
    )

    flagged = eligible["flagged"]
    total_gain = float(eligible["improvement"].sum())
    flagged_gain = float(eligible.loc[flagged, "improvement"].sum())
    first_flag = eligible.loc[flagged, "evaluation"]

    stats = {
        "audited": len(eligible),
        "flagged": int(flagged.sum()),
        "flag_fraction": float(flagged.mean()),
        "flagged_improvements": int(eligible.loc[flagged, "accepted"].sum()),
        "flagged_gain": flagged_gain,
        "flagged_gain_share": (
            flagged_gain / total_gain if total_gain > 0 else np.nan),
        "first_flag": int(first_flag.iloc[0]) if len(first_flag) else None,
    }
    return table, stats


def region_distribution(assignments, warmup, n_regions):
    training = np.bincount(assignments[:warmup], minlength=n_regions)
    later = np.bincount(assignments[warmup:], minlength=n_regions)
    table = pd.DataFrame({
        "region": np.arange(n_regions),
        "training_points": training,
        "later_offspring": later,
        "later_share": later / later.sum(),
    })
    return table.sort_values("later_offspring", ascending=False)


def flagged_improvements(audit):
    return audit.loc[
        audit["flagged"] & audit["accepted"],
        ["evaluation", "region", "objective", "parent_objective_before",
         "improvement", "regional_visits_before", "regional_gain_before",
         "regional_mean_gain_before", "bmu_distance"],
    ]


def audit_retrained_som(run, config):
    """Audit with a SOM retrained every `retrain_every` evaluations.

    Training slices end BEFORE the candidate under audit, and the whole
    trailing window is reassigned under the CURRENT map.
    """
    log = run["log"].reset_index(drop=True).copy()
    points = normalized_run_points(run, config)
    improvements = _check_log(log, len(points))

    warmup = config["warmup"]
    window = config["window"]
    min_visits = config["min_visits"]
    gain_threshold = config["max_mean_improvement"]
    retrain_every = config["retrain_every"]
    history = config["training_history"]

    if not 1 <= warmup < len(points):
        raise ValueError("Invalid warmup size.")
    if not 1 <= min_visits <= window:
        raise ValueError("Require 1 <= min_visits <= window.")
    if retrain_every < 1 or history < window:
        raise ValueError(
            "Require retrain_every >= 1 and training_history >= window.")

    rows, snapshots = [], []
    som = None
    snapshot_id = -1
    last_retrain = None

    for t in range(warmup, len(points)):
        if som is None or t - last_retrain >= retrain_every:
            train_start = max(0, t - history)
            training_points = points[train_start:t]

            t0 = perf_counter()
            som = train_som(training_points, config)
            seconds = perf_counter() - t0

            snapshot_id += 1
            last_retrain = t
            snapshots.append({
                "snapshot_id": snapshot_id,
                "first_candidate_evaluation": t + 1,
                "training_first_evaluation": train_start + 1,
                "training_last_evaluation": t,
                "training_points": len(training_points),
                "training_seconds": seconds,
            })

        start = max(1, t - window)
        past_points = points[start:t]
        past_gain = improvements[start:t]

        past_regions = som.predict(past_points)
        region = int(som.predict(points[t:t + 1])[0])

        visits = np.bincount(past_regions, minlength=som.n_neurons)
        gains = np.bincount(past_regions, weights=past_gain,
                            minlength=som.n_neurons)

        count = int(visits[region])
        mean_gain = float(gains[region] / count) if count > 0 else np.nan
        full = len(past_points) == window
        enough = full and count >= min_visits

        rows.append({
            "snapshot_id": snapshot_id,
            "region": region,
            "recent_history_size": len(past_points),
            "full_window": bool(full),
            "regional_visits_before": count,
            "regional_gain_before": float(gains[region]),
            "regional_mean_gain_before": mean_gain,
            "enough_evidence": bool(enough),
            "flagged": bool(enough and mean_gain <= gain_threshold),
            "bmu_distance": float(np.linalg.norm(points[t] - som.weights[region])),
            "window_occupied_regions": int(np.count_nonzero(visits)),
            "window_largest_region_share": float(visits.max() / len(past_points)),
        })

    audit = pd.concat(
        [log.iloc[warmup:].reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    snapshots = pd.DataFrame(snapshots)

    assert np.all(snapshots["training_last_evaluation"]
                  < snapshots["first_candidate_evaluation"])
    return audit, snapshots


def audit_global_progress(run, config, min_visits=None):
    """Global recent-progress rule computed directly from the log."""
    warmup = config["warmup"]
    window = config["window"]
    min_visits = config["min_visits"] if min_visits is None else min_visits
    threshold = config["max_mean_improvement"]

    log = run["log"].reset_index(drop=True)
    improvements = log["improvement"].to_numpy(dtype=float)

    rows = []
    for t in range(warmup, len(log)):
        past = improvements[max(1, t - window):t]
        visits = len(past)
        full = visits == window
        mean_gain = float(past.mean()) if visits else np.nan
        enough = full and visits >= min_visits
        rows.append({
            "full_window": full,
            "enough_evidence": enough,
            "flagged": bool(enough and mean_gain <= threshold),
        })
    return pd.concat(
        [log.iloc[warmup:].reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def compare_audit_methods(methods):
    """Compare named audits on identical candidates.

    `methods` must contain "Global"; other entries are compared against it.
    """
    eligible = {
        name: audit.loc[audit["full_window"]].reset_index(drop=True)
        for name, audit in methods.items()
    }
    reference = next(iter(eligible.values()))
    if reference.empty:
        raise ValueError("No full-window observations.")
    for name, audit in eligible.items():
        if not np.array_equal(audit["evaluation"], reference["evaluation"]):
            raise ValueError(f"Evaluation interval differs for {name}.")

    total_gain = float(reference["improvement"].sum())
    rows = []
    for name, audit in eligible.items():
        flags = audit["flagged"].to_numpy(dtype=bool)
        flagged_gain = float(audit.loc[flags, "improvement"].sum())
        flagged_evals = audit.loc[flags, "evaluation"]
        rows.append({
            "method": name,
            "audited_candidates": len(audit),
            "flagged": int(flags.sum()),
            "flag_fraction": float(flags.mean()),
            "flagged_improvements": int(audit.loc[flags, "accepted"].sum()),
            "flagged_gain": flagged_gain,
            "flagged_gain_share": (
                flagged_gain / total_gain if total_gain > 0 else np.nan),
            "first_flag": (
                int(flagged_evals.iloc[0]) if len(flagged_evals) else None),
        })
    summary = pd.DataFrame(rows).set_index("method")

    global_flags = eligible["Global"]["flagged"].to_numpy(dtype=bool)
    agreement_rows = []
    for name in eligible:
        if name == "Global":
            continue
        flags = eligible[name]["flagged"].to_numpy(dtype=bool)
        agreement_rows.append({
            "method": name,
            "agreement_with_global": float(np.mean(flags == global_flags)),
            "method_only_flags": int(np.sum(flags & ~global_flags)),
            "global_only_flags": int(np.sum(~flags & global_flags)),
        })
    agreement = pd.DataFrame(agreement_rows).set_index("method")

    mistakes = {
        name: audit.loc[
            audit["flagged"] & audit["accepted"],
            ["evaluation", "objective", "parent_objective_before",
             "improvement"]]
        for name, audit in eligible.items()
    }
    return summary, agreement, eligible, mistakes


def representation_summary(adaptive_audit):
    a = adaptive_audit.loc[adaptive_audit["full_window"]]
    summary = pd.Series({
        "mean_active_regions_in_window": a["window_occupied_regions"].mean(),
        "mean_largest_region_share": a["window_largest_region_share"].mean(),
        "median_largest_region_share": a["window_largest_region_share"].median(),
        "mean_candidate_bmu_distance": a["bmu_distance"].mean(),
    }, name="value")

    per_snapshot = a.groupby("snapshot_id").agg(
        candidates=("evaluation", "size"),
        mean_active_regions=("window_occupied_regions", "mean"),
        mean_largest_region_share=("window_largest_region_share", "mean"),
        mean_bmu_distance=("bmu_distance", "mean"),
        flag_fraction=("flagged", "mean"),
    )
    return summary, per_snapshot


def evidence_breakdown(adaptive_audit):
    a = adaptive_audit.loc[adaptive_audit["full_window"]]
    insufficient = ~a["enough_evidence"]
    productive = a["enough_evidence"] & ~a["flagged"]
    flagged = a["flagged"]
    return pd.DataFrame({
        "reason": ["Insufficient regional visits",
                   "Enough visits; gain above threshold",
                   "Enough visits; flagged"],
        "candidates": [int(insufficient.sum()), int(productive.sum()),
                       int(flagged.sum())],
        "fraction": [insufficient.mean(), productive.mean(), flagged.mean()],
    })


def audit_minimum_visit_thresholds(adaptive_audit,
                                   min_visit_values=(5, 10, 15, 20),
                                   gain_threshold=0.001,
                                   reference_min_visits=None):
    a = (adaptive_audit.loc[adaptive_audit["full_window"]]
         .copy().reset_index(drop=True))
    if a.empty:
        raise ValueError("No full-window candidates available.")

    thresholds = sorted(set(min_visit_values))
    if any(not isinstance(v, (int, np.integer)) or v < 1 for v in thresholds):
        raise ValueError("Minimum visits must be positive integers.")

    total_improvement = float(a["improvement"].sum())
    improving = a["improvement"].gt(0).to_numpy()

    rows, counter_tables = [], []
    decisions = a[["evaluation", "improvement"]].copy()

    for min_visits in thresholds:
        enough = a["regional_visits_before"].ge(min_visits)
        flagged = enough & a["regional_mean_gain_before"].le(gain_threshold)
        flagged_improving = flagged & improving
        flagged_non_improving = flagged & ~improving
        flagged_gain = float(a.loc[flagged, "improvement"].sum())

        rows.append({
            "min_visits": min_visits,
            "audited_candidates": len(a),
            "evidence_candidates": int(enough.sum()),
            "evidence_coverage": float(enough.mean()),
            "insufficient_evidence": int((~enough).sum()),
            "enough_evidence_not_flagged": int((enough & ~flagged).sum()),
            "flagged": int(flagged.sum()),
            "flag_fraction": float(flagged.mean()),
            "non_improving_flagged": int(flagged_non_improving.sum()),
            "improving_flagged": int(flagged_improving.sum()),
            "flagged_gain": flagged_gain,
            "flagged_gain_share": (
                flagged_gain / total_improvement
                if total_improvement > 0 else np.nan),
        })
        decisions[f"flag_min_{min_visits}"] = flagged.to_numpy()

        counter = a.loc[
            flagged_improving,
            ["evaluation", "region", "objective", "parent_objective_before",
             "improvement", "regional_visits_before",
             "regional_mean_gain_before"]].copy()
        counter.insert(0, "min_visits", min_visits)
        counter_tables.append(counter)

    summary = pd.DataFrame(rows).set_index("min_visits")
    counterexamples = pd.concat(counter_tables, ignore_index=True)

    # Lowering only the visit requirement must never remove a flag.
    for low, high in zip(thresholds[:-1], thresholds[1:]):
        assert np.all(~decisions[f"flag_min_{high}"].to_numpy()
                      | decisions[f"flag_min_{low}"].to_numpy())

    # Reproduce the original rule when its threshold is included.
    if reference_min_visits in thresholds:
        assert np.array_equal(
            decisions[f"flag_min_{reference_min_visits}"].to_numpy(),
            a["flagged"].to_numpy(dtype=bool))

    return summary, counterexamples, decisions


def summarize_validation_audit(seed, method, audit):
    a = audit.loc[audit["full_window"]].copy()
    flags = a["flagged"].to_numpy(dtype=bool)
    improving = a["improvement"].gt(0).to_numpy()

    total_gain = float(a["improvement"].sum())
    flagged_gain = float(a.loc[flags, "improvement"].sum())
    return {
        "seed": seed,
        "method": method,
        "audited_candidates": len(a),
        "observed_improving_candidates": int(improving.sum()),
        "total_observed_gain": total_gain,
        "evidence_coverage": float(a["enough_evidence"].mean()),
        "flagged": int(flags.sum()),
        "flag_fraction": float(flags.mean()),
        "non_improving_flagged": int(np.sum(flags & ~improving)),
        "improving_flagged": int(np.sum(flags & improving)),
        "flagged_gain": flagged_gain,
        "flagged_gain_share": (
            flagged_gain / total_gain if total_gain > 0 else np.nan),
    }


def validate_on_seed(run, config, global_min_visits=20,
                     som_label="Retrained SOM, min 5"):
    """Run the global and retrained-SOM audits on one ES run."""
    adaptive, snapshots = audit_retrained_som(run, config)
    global_audit = audit_global_progress(
        run, config, min_visits=global_min_visits)

    methods = {"Global": global_audit, som_label: adaptive}
    eligible = {name: a.loc[a["full_window"]].reset_index(drop=True)
                for name, a in methods.items()}
    assert np.array_equal(eligible["Global"]["evaluation"],
                          eligible[som_label]["evaluation"])

    rows = [summarize_validation_audit(run["seed"], name, a)
            for name, a in methods.items()]

    decisions = eligible["Global"][["evaluation", "objective",
                                    "improvement"]].copy()
    decisions.insert(0, "seed", run["seed"])
    decisions["global_flag"] = eligible["Global"]["flagged"].to_numpy(dtype=bool)
    decisions["som_flag"] = eligible[som_label]["flagged"].to_numpy(dtype=bool)
    return rows, decisions, snapshots


def paired_validation(results, som_label="Retrained SOM, min 5"):
    g = results.loc[results["method"].eq("Global")].set_index("seed")
    s = results.loc[results["method"].eq(som_label)].set_index("seed")
    return pd.DataFrame({
        "global_non_improving_flagged": g["non_improving_flagged"],
        "som_non_improving_flagged": s["non_improving_flagged"],
        "delta_non_improving_flagged":
            s["non_improving_flagged"] - g["non_improving_flagged"],
        "global_improving_flagged": g["improving_flagged"],
        "som_improving_flagged": s["improving_flagged"],
        "delta_improving_flagged":
            s["improving_flagged"] - g["improving_flagged"],
        "global_flagged_gain": g["flagged_gain"],
        "som_flagged_gain": s["flagged_gain"],
        "delta_flagged_gain": s["flagged_gain"] - g["flagged_gain"],
    })


def improvement_disagreements(decisions):
    d = decisions.loc[
        decisions["improvement"].gt(0)
        & (decisions["global_flag"] | decisions["som_flag"])].copy()
    d["decision"] = np.select(
        [d["global_flag"] & d["som_flag"], d["som_flag"] & ~d["global_flag"]],
        ["Both flag", "SOM only flags"],
        default="Global only flags",
    )
    return d[["seed", "evaluation", "objective", "improvement", "decision"]]
