import numpy as np
import pandas as pd

from .config import METHOD_LABELS, METHODS, TARGETS


def first_target_hits(log, targets=(1.0, 0.1, 0.01, 0.001)):
    """First evaluation at which best_so_far reaches each target (or None)."""
    hits = {}
    for target in targets:
        reached = log.loc[log["best_so_far"] <= target, "evaluation"]
        hits[target] = int(reached.iloc[0]) if len(reached) else None
    return hits


def summarize_run(result, targets=TARGETS):
    log = result["evaluations"]
    gen = result["generated"]
    svc = result["services"]

    deferred = log.loc[log["source"].str.startswith("deferred_")]
    active_gen = gen.loc[gen["policy_active"]] if len(gen) else gen

    row = {
        "seed": result["seed"],
        "method": result["method"],
        "objective_evaluations": len(log),
        "final_best": float(log["best_so_far"].iloc[-1]),
        "mean_best": float(log["best_so_far"].mean()),
        "generated_offspring": len(gen),
        "initially_deferred": int(gen["flagged"].sum()) if len(gen) else 0,
        "active_deferral_rate": (
            float(active_gen["flagged"].mean()) if len(active_gen) else np.nan),
        "deferred_evaluated": len(deferred),
        "deferred_accepted": int(deferred["accepted"].sum()),
        "deferred_gain": float(deferred["improvement"].sum()),
        "mean_wait": (
            float(deferred["wait_steps"].mean()) if len(deferred) else np.nan),
        "flag_cleared_services": int(svc["reason"].eq("flag_cleared").sum()),
        "maximum_wait_services": int(svc["reason"].eq("maximum_wait").sum()),
        "pending": result["n_pending"],
        "som_fits": result["som_fits"],
        "som_fit_seconds": result["som_fit_seconds"],
        "total_seconds": result["total_seconds"],
    }
    for target in targets:
        hits = log.loc[log["best_so_far"] <= target, "evaluation"]
        row[f"hit_{target:g}"] = float(hits.iloc[0]) if len(hits) else np.nan
    return row


def calibrate_defer_probability(som_result, warmup):
    """Deferral rate of a SOM run, used to freeze the random-control rate.

    Uses candidates generated from index warmup - 1 onward, exactly as in
    the original notebook.
    """
    generated = som_result["generated"].iloc[warmup - 1:]
    probability = float(generated["flagged"].mean())
    assert 0 <= probability <= 1
    return probability


def paired_method_comparison(summary, first, reference):
    columns = ["final_best", "mean_best"]
    left = summary.loc[summary["method"].eq(first)].set_index("seed")[columns]
    right = summary.loc[summary["method"].eq(reference)].set_index("seed")[columns]
    assert left.index.equals(right.index)

    return pd.DataFrame({
        "first_final": left["final_best"],
        "reference_final": right["final_best"],
        "delta_final": left["final_best"] - right["final_best"],
        "first_mean_best": left["mean_best"],
        "reference_mean_best": right["mean_best"],
        "delta_mean_best": left["mean_best"] - right["mean_best"],
    })


def wins_ties_losses(paired, tolerance=1e-12):
    return (
        int((paired["delta_final"] < -tolerance).sum()),
        int((paired["delta_final"].abs() <= tolerance).sum()),
        int((paired["delta_final"] > tolerance).sum()),
    )


def target_attainment(summary, targets=TARGETS):
    rows = []
    for method in METHODS:
        subset = summary.loc[summary["method"].eq(method)]
        for target in targets:
            hits = subset[f"hit_{target:g}"].dropna()
            rows.append({
                "method": METHOD_LABELS[method],
                "target": target,
                "successful_runs": len(hits),
                "total_runs": len(subset),
                "success_fraction": len(hits) / len(subset),
                "median_evaluations_if_successful": (
                    float(hits.median()) if len(hits) else np.nan),
            })
    return pd.DataFrame(rows)


def deferred_service_summary(result):
    deferred = result["evaluations"].loc[
        lambda df: df["source"].str.startswith("deferred_")].copy()
    if deferred.empty:
        return deferred, None
    table = deferred.groupby("source").agg(
        evaluated=("candidate_id", "size"),
        accepted=("accepted", "sum"),
        total_improvement=("improvement", "sum"),
        mean_wait=("wait_steps", "mean"),
        max_wait=("wait_steps", "max"),
        still_flagged=("flagged_at_evaluation", "sum"),
    )
    return deferred, table


def deferred_details(result, top=20):
    deferred, _ = deferred_service_summary(result)
    details = deferred.merge(
        result["generated"][["candidate_id", "parent_at_generation",
                             "activity", "mean_gain"]].rename(columns={
            "activity": "activity_at_generation",
            "mean_gain": "mean_gain_at_generation"}),
        on="candidate_id", how="left", validate="one_to_one",
    )
    details["gain_vs_generation_parent"] = np.maximum(
        0.0, details["parent_at_generation"] - details["objective"])
    return details.sort_values("improvement", ascending=False).head(top)
