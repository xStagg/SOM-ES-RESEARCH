import numpy as np
import pytest

from src.config import DEFAULT_CONFIG, METHODS
from src.es import run_es
from src.objectives import bounds_from_config, reflect


def small_config(seed=0, budget=300):
    c = dict(DEFAULT_CONFIG)
    c.update(es_seed=seed, budget=budget, som_epochs=10)
    return c


def test_reflect_stays_in_bounds():
    lo, hi = bounds_from_config(DEFAULT_CONFIG)
    x = np.random.default_rng(0).uniform(-30, 30, size=(1000, 2))
    y = np.array([reflect(p, lo, hi) for p in x])
    assert np.all(y >= lo) and np.all(y <= hi)


def test_baseline_is_deterministic():
    a = run_es(small_config(), "baseline")
    b = run_es(small_config(), "baseline")
    assert np.array_equal(a["evaluations"]["best_so_far"],
                          b["evaluations"]["best_so_far"])


@pytest.mark.parametrize("method", METHODS)
def test_budget_and_queue_invariants(method):
    r = run_es(small_config(), method, random_defer_probability=0.5)
    assert len(r["evaluations"]) == 300
    assert r["evaluations"]["candidate_id"].is_unique


def test_policies_match_baseline_before_warmup():
    base = run_es(small_config(), "baseline")["evaluations"]
    som = run_es(small_config(), "som")["evaluations"]
    w = DEFAULT_CONFIG["warmup"]
    assert np.array_equal(base["best_so_far"][:w], som["best_so_far"][:w])