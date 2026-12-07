DEFAULT_CONFIG = {
    # Optimization
    "dimension": 2,
    "lower": -5.12,
    "upper": 5.12,
    "budget": 2000,
    "es_seed": 42,
    "mutation_fraction": 0.04,

    # SOM
    "warmup": 50,
    "som_rows": 3,
    "som_cols": 3,
    "som_seed": 12,
    "som_epochs": 80,
    "som_init": "sample",        # "sample" (E04) or "uniform" (E01-E03)
    "som_schedule": "epoch",     # "epoch" (E04) or "update" (E01-E03)
    "alpha_start": 0.4,
    "alpha_end": 0.03,
    "sigma_start": 1.5,
    "sigma_end": 0.5,
    "retrain_every": 50,
    "training_history": 200,

    # Regional audit rule (E02-E03)
    "window": 100,
    "min_visits": 20,
    "max_mean_improvement": 0.001,
    "rolling_window": 100,

    # Pheromone rule (E04)
    "retention": 0.99,
    "min_activity": 5.0,
    "max_mean_gain": 0.001,

    # Deferred-candidate safeguards (E04)
    "queue_capacity": 100,
    "max_wait_steps": 100,
    "reserved_every_evaluations": 10,
}

METHODS = ("baseline", "som", "global", "random")

METHOD_LABELS = {
    "baseline": "Baseline ES",
    "som": "SOM pheromone",
    "global": "Global pheromone",
    "random": "Random deferral",
}

TARGETS = (1.0, 0.1, 0.01)


def make_config(**overrides):
    """Return DEFAULT_CONFIG with overrides; unknown keys are rejected."""
    unknown = set(overrides) - set(DEFAULT_CONFIG)
    if unknown:
        raise KeyError(f"Unknown config keys: {sorted(unknown)}")
    config = {**DEFAULT_CONFIG, **overrides}
    validate_config(config)
    return config


def validate_config(config):
    assert 0 < config["retention"] < 1
    assert config["queue_capacity"] >= 1
    assert config["max_wait_steps"] >= 1
    assert config["reserved_every_evaluations"] >= 1
    assert config["budget"] > config["warmup"]
    assert config["training_history"] >= config["warmup"]
    assert config["upper"] > config["lower"]
    assert config["som_init"] in ("sample", "uniform")
    assert config["som_schedule"] in ("epoch", "update")
    assert 1 <= config["min_visits"] <= config["window"]
