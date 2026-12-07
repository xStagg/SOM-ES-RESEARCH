from collections import deque
from time import perf_counter

import numpy as np
import pandas as pd

from .config import METHODS, validate_config
from .objectives import bounds_from_config, normalize, rastrigin, reflect
from .pheromone import (global_pheromone, query_global, query_regional,
                        reconstruct_pheromone)
from .som import train_som

NO_STATUS = {
    "region": -1, "activity": np.nan, "mean_gain": np.nan,
    "enough_evidence": False, "flagged": False, "bmu_distance": np.nan,
}


def run_logged_es(config):
    """Plain (1+1)-ES that evaluates every offspring and logs everything.

    Used for observation-only audits (E01-E03). The trajectory is identical
    to run_es(config, "baseline").
    """
    lower, upper = bounds_from_config(config)
    rng = np.random.default_rng(config["es_seed"])
    scale = config["mutation_fraction"] * (upper - lower)

    parent = rng.uniform(lower, upper)
    parent_value = rastrigin(parent)
    points = [parent.copy()]
    records = [{
        "evaluation": 1, "generation": 0, "kind": "initial",
        "objective": parent_value, "parent_objective_before": np.nan,
        "improvement": 0.0, "accepted": False, "best_so_far": parent_value,
    }]

    for evaluation in range(2, config["budget"] + 1):
        child = reflect(parent + rng.normal(size=len(parent)) * scale,
                        lower, upper)
        value = rastrigin(child)
        if not np.isfinite(value):
            raise ValueError("Objective returned a non-finite value.")

        before = parent_value
        accepted = value < before
        if accepted:
            parent, parent_value = child.copy(), value

        points.append(child.copy())
        records.append({
            "evaluation": evaluation, "generation": evaluation - 1,
            "kind": "offspring", "objective": value,
            "parent_objective_before": before,
            "improvement": max(before - value, 0.0),
            "accepted": bool(accepted), "best_so_far": parent_value,
        })

    return {
        "points": np.asarray(points),
        "log": pd.DataFrame(records),
        "best_point": parent.copy(),
        "best_value": parent_value,
        "seed": config["es_seed"],
        "config": dict(config),
    }


def run_es(config, method="baseline", random_defer_probability=0.0):
    """(1+1)-ES with optional pheromone-guided deferral.

    method: "baseline" | "som" | "global" | "random"
    The mutation stream and the random-deferral stream are separate.
    Every method spends the same evaluation budget.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    validate_config(config)

    lower, upper = bounds_from_config(config)
    rng = np.random.default_rng(config["es_seed"])
    control_rng = np.random.default_rng(
        np.random.SeedSequence([int(config["es_seed"]), 91073])
    )
    mutation_scale = config["mutation_fraction"] * (upper - lower)

    parent = rng.uniform(lower, upper)
    parent_value = rastrigin(parent)

    points = [parent.copy()]
    norm_points = [normalize(parent, lower, upper)]
    eval_steps = [0]
    improvements = [0.0]

    evaluations = [{
        "evaluation": 1, "step": 0, "candidate_id": 0, "source": "initial",
        "objective": parent_value, "parent_before": np.nan,
        "improvement": 0.0, "accepted": False, "best_so_far": parent_value,
        "wait_steps": 0, "flagged_at_evaluation": False,
        "queue_size_after": 0,
    }]
    generated, services, training_log = [], [], []

    queue = deque()
    som = None
    last_fit_count = None
    last_queue_service = 1
    step = 0
    candidate_id = 0

    def evaluate(point, identifier, source, wait=0, flagged=False):
        nonlocal parent, parent_value
        before = parent_value
        value = rastrigin(point)
        gain = max(0.0, before - value)
        accepted = value < before
        if accepted:
            parent, parent_value = point.copy(), value

        points.append(point.copy())
        norm_points.append(normalize(point, lower, upper))
        eval_steps.append(step)
        improvements.append(gain)
        evaluations.append({
            "evaluation": len(points), "step": step,
            "candidate_id": identifier, "source": source,
            "objective": value, "parent_before": before,
            "improvement": gain, "accepted": accepted,
            "best_so_far": parent_value, "wait_steps": wait,
            "flagged_at_evaluation": flagged,
            "queue_size_after": len(queue),
        })

    started = perf_counter()

    while len(points) < config["budget"]:
        step += 1
        n_eval = len(points)
        active = method != "baseline" and n_eval >= config["warmup"]
        activity = contribution = None

        if active and method == "som":
            if som is None or n_eval - last_fit_count >= config["retrain_every"]:
                train = np.asarray(norm_points)[-config["training_history"]:]
                t0 = perf_counter()
                som = train_som(train, config)
                training_log.append({
                    "step": step, "evaluations_available": n_eval,
                    "training_points": len(train),
                    "training_seconds": perf_counter() - t0,
                })
                last_fit_count = n_eval
            activity, contribution = reconstruct_pheromone(
                som, np.asarray(norm_points), eval_steps, improvements,
                step, config["retention"])
        elif active and method == "global":
            activity, contribution = global_pheromone(
                eval_steps, improvements, step, config["retention"])

        def status_of(point_norm):
            if method == "som":
                return query_regional(point_norm, som, activity,
                                      contribution, config)
            if method == "global":
                return query_global(activity, contribution, config)
            return dict(NO_STATUS)

        if active and queue:
            oldest = queue[0]
            wait = step - oldest["deferred_step"]
            still_flagged = (
                True if method == "random"
                else status_of(oldest["normalized_point"])["flagged"]
            )

            if wait >= config["max_wait_steps"]:
                reason = "maximum_wait"
            elif len(queue) >= config["queue_capacity"]:
                reason = "queue_capacity"
            elif n_eval - last_queue_service >= config["reserved_every_evaluations"]:
                reason = "reserved_quota"
            elif not still_flagged:
                reason = "flag_cleared"
            else:
                reason = None

            if reason is not None:
                item = queue.popleft()
                evaluate(item["point"], item["candidate_id"],
                         f"deferred_{reason}", wait, still_flagged)
                services.append({
                    "step": step, "candidate_id": item["candidate_id"],
                    "reason": reason, "wait_steps": wait,
                    "still_flagged": still_flagged,
                })
                last_queue_service = len(points)
                continue

        candidate_id += 1
        candidate = reflect(
            parent + rng.normal(size=config["dimension"]) * mutation_scale,
            lower, upper)
        cand_norm = normalize(candidate, lower, upper)

        if not active:
            status = dict(NO_STATUS)
        elif method == "random":
            status = dict(NO_STATUS)
            status["flagged"] = bool(
                control_rng.random() < random_defer_probability)
        else:
            status = status_of(cand_norm)

        generated.append({
            "candidate_id": candidate_id, "step": step,
            "policy_active": active, "parent_at_generation": parent_value,
            **status,
        })

        if status["flagged"]:
            queue.append({
                "candidate_id": candidate_id, "point": candidate.copy(),
                "normalized_point": cand_norm.copy(), "deferred_step": step,
                "parent_at_generation": parent_value,
            })
        else:
            evaluate(candidate, candidate_id, "immediate")

        assert len(queue) <= config["queue_capacity"]

    elapsed = perf_counter() - started

    ev = pd.DataFrame(evaluations)
    gen = pd.DataFrame(generated)
    pending = pd.DataFrame(
        [{"candidate_id": q["candidate_id"], "deferred_step": q["deferred_step"],
          "wait_at_end": step - q["deferred_step"],
          "parent_at_generation": q["parent_at_generation"]} for q in queue],
        columns=["candidate_id", "deferred_step", "wait_at_end",
                 "parent_at_generation"],
    )
    training = pd.DataFrame(
        training_log,
        columns=["step", "evaluations_available", "training_points",
                 "training_seconds"],
    )

    deferred_ids = set(gen.loc[gen["flagged"], "candidate_id"])
    done_ids = set(ev.loc[ev["source"].str.startswith("deferred_"),
                          "candidate_id"])
    pending_ids = set(pending["candidate_id"])

    assert len(ev) == config["budget"]
    assert ev["candidate_id"].is_unique
    assert not (done_ids & pending_ids)
    assert deferred_ids == (done_ids | pending_ids)
    assert np.all(np.diff(ev["best_so_far"]) <= 1e-12)

    return {
        "method": method,
        "seed": config["es_seed"],
        "config": dict(config),
        "points": np.asarray(points),
        "evaluations": ev,
        "generated": gen,
        "services": pd.DataFrame(
            services,
            columns=["step", "candidate_id", "reason", "wait_steps",
                     "still_flagged"]),
        "pending": pending,
        "n_pending": len(pending),
        "training": training,
        "som_fits": len(training),
        "som_fit_seconds": float(training["training_seconds"].sum()),
        "total_seconds": elapsed,
        "decision_steps": step,
    }
