import numpy as np

from racing import RacingEnv
from controller import NeuralPolicy, evaluate, rollout

env = RacingEnv()

dimension = NeuralPolicy.parameter_count  # 146

theta = np.zeros(dimension)

best_candidate = theta.copy()
best_fitness = evaluate(best_candidate, env)

sigma = 0.1
adaptation_factor = 1.5

rng = np.random.default_rng(42)

lower = -5.0
upper = 5.0

max_iterations = 1500

best_history = [best_fitness]
accepted = 0

for iteration in range(max_iterations):
    child = best_candidate + sigma * rng.normal(size=dimension)
    child = np.clip(child, lower, upper)

    child_fitness = evaluate(child, env)

    if child_fitness > best_fitness:
        best_candidate = child.copy()
        best_fitness = child_fitness

        accepted += 1

        print(
            f"Iteration {iteration + 1}: "
            f"new best = {best_fitness:.2f}"
        )

    # Numerical safeguards, not a solution to stagnation.
    sigma = np.clip(sigma, 1e-4, 2.0)

    best_history.append(best_fitness)

    if (iteration + 1) % 100 == 0:
        print(
            f"Iteration {iteration + 1} | "
            f"best = {best_fitness:.2f} | "
            f"sigma = {sigma:.5f} | "
            f"accepted = {accepted}"
        )

fitness = evaluate(best_candidate, env)
print(f"Final fitness: {fitness:.2f}")

policy = NeuralPolicy(best_candidate)
policy.save("best.npy")

result = rollout(policy, env)

for key in (
    "fitness",
    "reason",
    "progress_fraction",
    "elapsed",
    "checkpoints",
):
    print(f"{key}: {result[key]}")