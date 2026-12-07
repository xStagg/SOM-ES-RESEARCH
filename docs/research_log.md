# Research log

Dated entries: question, settings, result, decision. All results so far use 2D Rastrigin and development seeds; they are exploratory, not validated.

## Experiment register

| ID | Question | Status |
|---|---|---|
| E01 | Does a 3x3 SOM represent the 2D data well? | Done |
| E02 | Fixed-SOM regional audit vs global control | Done |
| E03 | Retrained SOM and minimum-visit sensitivity; multi-seed check | Done |
| E04 | Pheromone deferral (SOM / global / random) vs baseline | Done, mixed |
| E05 | Retention x maximum-wait sensitivity | Planned |
| E06 | Rate- and delay-matched SOM vs random-selection control | Planned |
| E07 | Confirmation on untouched seeds | Planned |
| E08 | Other objectives and dimensions | Later |

## E01 - SOM representation diagnostics

- Setting: SOM on a 2D dataset.
- Result: quantization error 0.0271; four-neighbor topographic error 32/300 (10.7%); eight-neighbor topographic error 2/300 (0.67%).
- Reading: representation diagnostics only. They are not evidence of redundancy detection.

## E02 - Fixed-SOM regional stagnation audit

- Setting: (1+1)-ES, budget 2000, seed 42, mutation scale 0.04 x range, reflected bounds. Fixed 3x3 SOM trained on the first 50 evaluations. Flag if the previous 100 offspring show at least 20 regional visits and mean regional improvement <= 0.001. Observation only: every offspring is evaluated.
- Result: 1,899 audited candidates; 1,602 flagged (84.4%); 1 flagged candidate improved (evaluation 257, 0.426450 -> 0.011912, improvement 0.414538, 6.3% of audited improvement). 95.1% of later offspring mapped to one neuron.
- Global control: 1,654 flagged; 97.3% agreement; 0 SOM-only flags; the same improving candidate flagged.
- Decision: no demonstrated SOM advantage; the rule acted mainly as a global stagnation detector.

## E03 - Retrained SOM and sensitivity

- Setting: SOM retrained every 50 evaluations on the last 200 points (39 retrainings, 3.6 s total fit time); window points reassigned to the current map.
- Result (min 20 visits): 38 flags; 91.4% of candidates had insufficient regional evidence; evaluation 257 still flagged.
- Minimum-visit sensitivity (seed 42): min 5 -> 1,741 flags (1,740 non-improving, 1 improving); min 10 -> 1,251; min 15 -> 289; min 20 -> 38. The same improvement is flagged at every threshold.
- Ten new seeds (0-9), min 5, vs global: the SOM flags more non-improving candidates in all 10 seeds (mean +259.2), but flags more improving candidates in 5 seeds and more improvement magnitude in 6.
- Decision: more aggressive flagging, not clearly better decisions. Hard exclusion is not supported.

## E04 - Pheromone deferral with FIFO queue

- Setting: evaporating regional activity/contribution memory (retention 0.99, minimum activity 5, gain threshold 0.001); flagged candidates enter a bounded queue (capacity 100, max wait 100 steps, reserved quota every 10 evaluations). Same 2,000-evaluation budget.
- Seed 42: SOM policy final best 0.032713 vs baseline 0.011912. 1,434 candidates deferred, 1,391 evaluated later, 43 pending at the end. 1,171 evaluations were released by the maximum-wait rule; 205 by a cleared flag. One deferred candidate (id 71) improved its parent by 1.424946 after waiting 42 steps.
- Four-way comparison, seeds 0-9 (development): SOM vs baseline final wins/ties/losses 5/1/4; SOM vs global 4/2/4; SOM vs random 4/1/5. Target attainment (<= 1.0 / 0.1 / 0.01): baseline 6/4/2, SOM 8/6/2, global 6/5/1, random 7/6/0 out of 10.
- Reading: mean waits are close to the 100-step limit, so the policy mostly delays and reorders evaluations. Random deferral achieves similar gains, so reordering may explain part of the effect. Deferral rates differ between methods, so the comparison is not rate-matched.
- Decision: no demonstrated SOM-specific advantage. Next: sensitivity study (E05) and a rate- and delay-matched control (E06).

## Planned

- E05: grid of pheromone retention {0.95, 0.98, 0.99} x maximum wait {10, 30, 100}. Note that retention changes the steady-state activity scale (1 / (1 - retention)), so the fixed minimum-activity threshold interacts with it.
- E06: SOM-selected vs random-selected deferral at a matched rate, with identical fixed delay and no evidence-based early release.
- E07: freeze settings, run on untouched seeds (for example 100-129).
- E08: other objectives and dimensions.

## Open questions for the supervisor

- Target outcome: better final objective, fewer evaluations to a target, or understanding when the SOM helps?
- Which benchmark functions and dimensions are expected?
- Should the pheromone mechanism be a fixed-size FIFO or the evaporating memory tested so far?
- Expected deliverable: report, paper draft or presentation?
