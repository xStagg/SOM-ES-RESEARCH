from collections import deque
from time import perf_counter

import numpy as np
import pandas as pd

from .config import METHODS, validate_config
from .objectives import bounds_from_config, normalize, rastrigin, reflect
from .pheromone import (flag_global, global_pheromone, query_regional,
                        reconstruct_pheromone)
from .som import SOM


def run_es(config, method="baseline", random_defer_probability=0.0):
    """(1+1)-ES with optional pheromone deferral.

    method: 'baseline' | 'som' | 'global' | 'random'
    The ES mutation stream and the random-deferral stream are separate.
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
    }]
    generated, services, fit_times = [], [], []

    queue = deque()
    som = None
    last_fit_count = None
    step = 0
    candidate_id = 0
    last_queue_service = 1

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
                som = SOM(config["som_rows"], config["som_cols"],
                          config["som_seed"])
                t0 = perf_counter()
                som.fit(train, config["som_epochs"],
                        config["alpha_start"], config["alpha_end"],
                        config["sigma_start"], config["sigma_end"])
                fit_times.append(perf_counter() - t0)
                last_fit_count = n_eval
            activity, contribution = reconstruct_pheromone(
                som, np.asarray(norm_points), eval_steps, improvements,
                step, config["retention"])
        elif active and method == "global":
            activity, contribution = global_pheromone(
                eval_steps, improvements, step, config["retention"])

        def is_flagged(p_norm):
            if method == "som":
                return query_regional(p_norm, som, activity, contribution,
                                      config)["flagged"]
            return flag_global(activity, contribution, config)

        if active and queue:
            oldest = queue[0]
            wait = step - oldest["deferred_step"]
            still_flagged = (
                True if method == "random"
                else is_flagged(oldest["normalized_point"])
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
                    "candidate_id": item["candidate_id"], "reason": reason,
                    "wait_steps": wait,
                    "flag_cleared_at_service": not still_flagged,
                })
                last_queue_service = len(points)
                continue

        candidate_id += 1
        candidate = reflect(
            parent + rng.normal(size=config["dimension"]) * mutation_scale,
            lower, upper)
        cand_norm = normalize(candidate, lower, upper)

        if not active:
            flagged = False
        elif method == "random":
            flagged = bool(control_rng.random() < random_defer_probability)
        else:
            flagged = is_flagged(cand_norm)

        generated.append({
            "candidate_id": candidate_id, "step": step,
            "policy_active": active, "flagged": flagged,
        })

        if flagged:
            queue.append({
                "candidate_id": candidate_id, "point": candidate.copy(),
                "normalized_point": cand_norm.copy(), "deferred_step": step,
            })
        else:
            evaluate(candidate, candidate_id, "immediate")

        assert len(queue) <= config["queue_capacity"]

    ev = pd.DataFrame(evaluations)
    gen = pd.DataFrame(generated)

    deferred_ids = set(gen.loc[gen["flagged"], "candidate_id"]) if len(gen) else set()
    done_ids = set(ev.loc[ev["source"].str.startswith("deferred_"), "candidate_id"])
    pending_ids = {q["candidate_id"] for q in queue}

    assert len(ev) == config["budget"]
    assert ev["candidate_id"].is_unique
    assert not (done_ids & pending_ids)
    assert deferred_ids == (done_ids | pending_ids)
    assert np.all(np.diff(ev["best_so_far"]) <= 1e-12)

    return {
        "method": method,
        "seed": config["es_seed"],
        "config": dict(config),
        "evaluations": ev,
        "generated": gen,
        "services": pd.DataFrame(
            services,
            columns=["candidate_id", "reason", "wait_steps",
                     "flag_cleared_at_service"]),
        "pending": len(queue),
        "som_fits": len(fit_times),
        "som_fit_seconds": float(sum(fit_times)),
        "total_seconds": perf_counter() - started,
    }