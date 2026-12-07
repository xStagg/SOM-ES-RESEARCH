import numpy as np


def reconstruct_pheromone(som, normalized_points, evaluation_steps,
                          improvements, current_step, retention):
    """Exponentially weighted regional activity and contribution under the
    CURRENT SOM. Neuron IDs are never carried across retrainings."""
    regions = som.predict(normalized_points)
    ages = current_step - np.asarray(evaluation_steps, dtype=int)
    if np.any(ages < 0):
        raise ValueError("Future evidence encountered.")

    weights = retention ** ages
    activity = np.bincount(regions, weights=weights, minlength=som.n_neurons)
    contribution = np.bincount(
        regions,
        weights=weights * np.asarray(improvements),
        minlength=som.n_neurons,
    )
    return activity, contribution


def global_pheromone(evaluation_steps, improvements, current_step, retention):
    ages = current_step - np.asarray(evaluation_steps, dtype=int)
    if np.any(ages < 0):
        raise ValueError("Future evidence encountered.")
    weights = retention ** ages
    return float(weights.sum()), float(weights @ np.asarray(improvements))


def query_regional(point, som, activity, contribution, config):
    region = int(som.predict(point)[0])
    a = float(activity[region])
    mean_gain = float(contribution[region] / a) if a > 0 else np.nan
    enough = a >= config["min_activity"]
    return {
        "region": region,
        "activity": a,
        "mean_gain": mean_gain,
        "enough_evidence": bool(enough),
        "flagged": bool(enough and mean_gain <= config["max_mean_gain"]),
        "bmu_distance": float(np.linalg.norm(point - som.weights[region])),
    }


def flag_global(activity, contribution, config):
    if activity < config["min_activity"] or activity <= 0:
        return False
    return bool(contribution / activity <= config["max_mean_gain"])