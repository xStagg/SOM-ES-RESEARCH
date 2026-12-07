DEFAULT_CONFIG = {
    "dimension": 2,
    "lower": -5.12,
    "upper": 5.12,
    "budget": 2000,
    "es_seed": 42,
    "mutation_fraction": 0.04,

    "warmup": 50,
    "som_rows": 3,
    "som_cols": 3,
    "som_seed": 12,
    "som_epochs": 80,
    "alpha_start": 0.4,
    "alpha_end": 0.03,
    "sigma_start": 1.5,
    "sigma_end": 0.5,
    "retrain_every": 50,
    "training_history": 200,

    "retention": 0.99,
    "min_activity": 5.0,
    "max_mean_gain": 0.001,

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


def validate_config(config):
    assert 0 < config["retention"] < 1
    assert config["queue_capacity"] >= 1
    assert config["max_wait_steps"] >= 1
    assert config["reserved_every_evaluations"] >= 1
    assert config["budget"] > config["warmup"]
    assert config["training_history"] >= config["warmup"]
    assert config["upper"] > config["lower"]