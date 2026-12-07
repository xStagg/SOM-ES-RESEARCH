# Racing environment — bring your own ES

This is a standalone replacement for the earlier incremental files. Extract into a NEW directory. No optimizer, gradient computation, population management, mutation, or selection is included.

## Install and run
Python 3.10+ recommended.

    python -m pip install -r requirements.txt
    python -m unittest -v test_racing
    python play.py
    python play.py --demo

Arrow keys drive; R resets; Space pauses; S toggles sensors; C toggles collision clearance.
The demo is a privileged, hand-written waypoint follower, not a trained agent.

## Your ES boundary

    import numpy as np
    from racing import RacingEnv
    from controller import NeuralPolicy, evaluate

    env = RacingEnv()
    dimension = NeuralPolicy.parameter_count  # 146
    theta = np.zeros(dimension)               # placeholder, not an optimizer
    fitness = evaluate(theta, env)            # MAXIMIZE

Implement your own optimizer in a separate file. Each call resets the episode. Use a separate environment per concurrent worker; environments are mutable, not thread-safe. No GPU required by the simulator.

Save your chosen candidate:

    NeuralPolicy(theta).save("best.npy")

Replay your controller:

    python play.py --policy best.npy

Record manual or policy actions and replay them:

    python play.py --record actions.npy
    python play.py --replay actions.npy

Recording saves only the current attempt on exit; R discards the previous attempt. Replay requires the same track and configuration. A replay shorter than an episode freezes at its last recorded state.

## Contracts
reset() -> (observation, info)
step([steering, acceleration]) -> (observation, reward, terminated, truncated, info)

Observation: float32 array of six values in [0,1]: left, front-left, forward, front-right, right, speed. Rays are relative to heading at -90,-45,0,45,90 degrees and clipped at 200 px. No global position, checkpoint, or heading information is given to NeuralPolicy. This local observation is not guaranteed to be a fully Markov state.

Action: two finite values, clipped to [-1,1]. Steering positive = right. Acceleration positive = throttle, negative = brake. No reverse. One action spans four 1/120s physics steps, unless an ending occurs first. Thus control rate is 30 Hz. Graphical display is independently capped at 60 FPS.

Policy: 6 -> 16 tanh -> 2 tanh. Parameter order: W1 (6,16), b1 (16,), W2 (16,2), b2 (2,), flattened row-major. Total: 146. Fixed architecture, no training included. Biases and weights are all part of the candidate vector.

Fitness = min(signed progress, track length) - 2*elapsed seconds + 500 if finished.
Step reward = change in fitness; summed episode rewards equal final fitness. Maximize fitness. A crash ends the episode but preserves previous valid progress, less time cost. No separate crash penalty.

Task endings: crash, finished, no_progress. Time limit is a truncation. Default limit: 60 simulated seconds. Stagnation: no new 5-pixel progress milestone for 8 simulated seconds. After an ending, reset before stepping. Terminal speed is retained for diagnostics; no further integration occurs.

## Limitations and scope
Track is a union of constant-width line-segment corridors with rounded joins. Collision uses a conservative enclosing-circle clearance test, not exact rectangular collision. The same analytic road definition drives sensing and collision; rendering may differ by a pixel.
Rays sample every 2 px, then refine detected exits by binary search. Narrow gaps can be missed. Physics uses discrete steps (no continuous swept collision).
Progress projects onto the nearest centerline segment, unwraps at the start line, and requires ordered waypoint visits within 45% of road width plus a full lap of signed progress. This is intended for the provided simple, well-separated track; intersections or closely spaced segments can cause progress ambiguity. Checkpoint disks must be reachable in sequence. Custom tracks need validation and may require tuned demo-controller lookahead/speed.
The environment is deterministic, with fixed spawn and no randomization. Evaluation on one track does not establish generalization. No Gymnasium dependency, registration, spaces, or formal compliance is claimed. Headless tests do not exercise the Pygame GUI.

## Files
racing.py: geometry, physics, sensors, episode state, reset/step
controller.py: neural parameter-vector adapter, rollout/evaluate, privileged demo
play.py: graphical manual driving, policy viewing, recording/replay
 test_racing.py: headless integration tests

Your next task is solely ES: candidate initialization, mutation, selection/update, evaluation budget, logging, and comparison across seeds. Use physics_steps in rollout results when accounting for simulation cost.
