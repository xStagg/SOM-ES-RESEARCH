import numpy as np
import pandas as pd

TARGETS = (1.0, 0.1, 0.01)


def summarize_run(result, targets=TARGETS):
    log = result["evaluations"]
    gen = result["generated"]
    svc = result["services"]

    deferred = log.loc[log["source"].str.startswith("deferred_")]
    active_gen = gen.loc[gen["policy_active"]] if len(gen) else gen

    row = {
        "seed": result["seed"],
        "method": result["method"],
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
        "released_flag_cleared": int(svc["flag_cleared_at_service"].sum()),
        "released_maximum_wait": int(svc["reason"].eq("maximum_wait").sum()),
        "pending": result["pending"],
        "som_fit_seconds": result["som_fit_seconds"],
        "total_seconds": result["total_seconds"],
    }

    for t in targets:
        hits = log.loc[log["best_so_far"] <= t, "evaluation"]
        row[f"hit_{t:g}"] = float(hits.iloc[0]) if len(hits) else np.nan
    return row


def paired_difference(summary, first, reference):
    cols = ["final_best", "mean_best"]
    a = summary.loc[summary["method"].eq(first)].set_index("seed")[cols]
    b = summary.loc[summary["method"].eq(reference)].set_index("seed")[cols]
    assert a.index.equals(b.index)
    return (a - b).add_prefix("delta_")