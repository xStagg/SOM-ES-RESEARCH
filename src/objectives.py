import numpy as np


def rastrigin(x):
    x = np.asarray(x, dtype=float)
    return float(10 * x.size + np.sum(x**2 - 10 * np.cos(2 * np.pi * x)))


def bounds_from_config(config):
    d = config["dimension"]
    lower = np.full(d, config["lower"], dtype=float)
    upper = np.full(d, config["upper"], dtype=float)
    if np.any(upper <= lower):
        raise ValueError("Upper bounds must exceed lower bounds.")
    return lower, upper


def normalize(points, lower, upper):
    return (np.asarray(points, dtype=float) - lower) / (upper - lower)


def reflect(x, lower, upper):
    width = upper - lower
    shifted = np.mod(x - lower, 2 * width)
    return lower + np.where(shifted <= width, shifted, 2 * width - shifted)