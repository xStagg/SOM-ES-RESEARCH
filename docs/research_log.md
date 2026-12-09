# Research log

Dated entries: question, settings, result, decision. All results so far use 2D Rastrigin and development seeds; they are exploratory, not validated.

## Direction (updated 2026-12-09)

The (1+1)-ES track (E01-E04) is closed as a mixed result. After the supervisor meeting of 2026-12-09 the work moves to population algorithms with memory (PSO first, ACO possibly after), in higher dimensions and with larger SOM grids. See the meeting entry below.

## Experiment register

| ID | Question | Status |
|---|---|---|
| E01 | Does a 3x3 SOM index archive points exactly, and does a frozen archive recognize later repeated exploration? | Done |
| E02 | Fixed-SOM regional audit vs global control | Done |
| E03 | Retrained SOM and minimum-visit sensitivity; multi-seed check | Done |
| E04 | Pheromone deferral (SOM / global / random) vs baseline | Done, mixed |
| E05 | Retention x maximum-wait sensitivity (ES) | Paused |
| E06 | Rate- and delay-matched SOM vs random-selection control (ES) | Paused |
| E07 | Confirmation on untouched seeds (ES) | Paused |
| E08 | Re-run of the E02/E03 audits in higher dimensions and with larger grids (ES, existing code) | Planned |
| P01 | PSO: revisit rate and region concentration across dimensions (observation only) | Planned |
| P02 | SOM grid-size and dimension study against grid and k-means baselines | Planned |
| P03 | PSO with a SOM-guided action (re-seeding stagnating particles) vs controls | Planned |
| A01 | ACO (ACOR-style archive pheromone) vs SOM-region pheromone | Possible, after P01-P03 |

## Meeting with the supervisor - 2026-12-09

Relayed by Thomas, paraphrased from the supervisor's message and from the meeting:

- Switch directly to PSO, then possibly ACO.
- The idea is unlikely to work in EA-like algorithms; perhaps in more complex models.
- Try more complex (higher-dimensional) problems, where the SOM should perform best.
- Increase the size of the SOM grid.

Decisions:

- Close the ES track (E01-E04) as a mixed result; keep the code and the experiment register. E05-E07 are paused, not deleted.
- Before building PSO, run E08: the existing audits (E02/E03) at higher dimension and larger grids, because the supervisor expects the SOM to behave differently there and the code already supports it.
- Build a PSO runner with the same log format as the ES runner, so the audits, metrics and plots can be reused.

To clarify with the supervisor: what "more complex models" means (surrogate or model-assisted algorithms, or population algorithms with memory), and what outcome would count as success.

## E01 - SOM index and frozen archive

- Setting: (1+1)-ES, 2D Rastrigin, seed 42, budget 2000. Frozen archive: first 50 evaluations; 1,950 test candidates; 3x3 SOM; Chebyshev cube epsilon 0.02 in normalized coordinates.
- Result: the SOM-indexed query returned the same neighbour set as the direct scan for all 1,950 candidates, with 97,500 direct archive checks reduced to 546 (99.4% fewer); wall-clock time did not improve at this scale. Only 26 of 1,950 later offspring were familiar to the frozen archive, against 1,908 (97.8%) to the growing history.
- SOM diagnostics on the 50 archive points (current notebook): quantization error 0.0158; topographic error 0.0 (four- and eight-neighbour).
- Note: an earlier version of this entry listed quantization error 0.0271 and topographic errors 32/300 and 2/300. Those came from an earlier 300-point version that is no longer in the notebooks. The values above replace them.
- Reading: a frozen early archive recognizes almost none of the later repeated exploration; familiarity alone cannot separate productive from unproductive search.

## E02 - Fixed-SOM regional stagnation audit

- Setting: (1+1)-ES, budget 2000, seed 42, mutation scale 0.04 x range, reflected bounds. Fixed 3x3 SOM trained on the first 50 evaluations. Flag if the previous 100 offspring show at least 20 regional visits and mean regional improvement <= 0.001. Observation only: every offspring is evaluated.
- Result: 1,899 audited candidates; 1,602 flagged (84.4%); 1 flagged candidate improved (evaluation 257, 0.426450 -> 0.011912, improvement 0.414538, 6.3% of audited improvement). 95.1% of later offspring mapped to one neuron.
- Global control: 1,654 flagged; 97.3% agreement; 0 SOM-only flags; the same improving candidate flagged.
- Decision: no demonstrated SOM advantage; the rule acted mainly as a global stagnation detector.

## E03 - Retrained SOM and sensitivity

- Setting: SOM retrained every 50 evaluations on the last 200 points (39 retrainings); window points reassigned to the current map.
- Methods compared: global rule (one region), fixed SOM (E02), retrained SOM.
- Result (min 20 visits): retrained SOM 38 flags (global 1,654; fixed 1,602); 91.4% of candidates had insufficient regional evidence; evaluation 257 still flagged.
- Minimum-visit sensitivity (seed 42): min 5 -> 1,741 flags (1,740 non-improving, 1 improving); min 10 -> 1,251; min 15 -> 289; min 20 -> 38. The same improvement is flagged at every threshold.
- Ten new seeds (0-9), min 5, vs global: the SOM flags more non-improving candidates in all 10 seeds (mean +259.2), but flags more improving candidates in 5 seeds and more improvement magnitude in 6.
- Decision: more aggressive flagging, not clearly better decisions. Hard exclusion is not supported.

## E04 - Pheromone deferral with FIFO queue

- Setting: evaporating regional activity/contribution memory (retention 0.99, minimum activity 5, gain threshold 0.001); flagged candidates enter a bounded queue (capacity 100, max wait 100 steps, reserved quota every 10 evaluations). Same 2,000-evaluation budget. Random deferral is a control: each candidate is deferred with a fixed probability (about 0.72, frozen from the seed-42 SOM run) on a separate random stream, with no evidence-based release.
- Seed 42: SOM policy final best 0.032713 vs baseline 0.011912. 1,434 candidates deferred, 1,391 evaluated later, 43 pending at the end. 1,171 evaluations were released by the maximum-wait rule; 205 by a cleared flag. One deferred candidate (id 71) improved its parent by 1.424946 after waiting 42 steps.
- Four-way comparison, seeds 0-9 (development): SOM vs baseline final wins/ties/losses 5/1/4; SOM vs global 4/2/4; SOM vs random 4/1/5. Target attainment (<= 1.0 / 0.1 / 0.01): baseline 6/4/2, SOM 8/6/2, global 6/5/1, random 7/6/0 out of 10.
- Reading: mean waits are close to the 100-step limit, so the policy mostly delays and reorders evaluations. Random deferral achieves similar gains, so reordering may explain part of the effect. Deferral rates differ between methods, so the comparison is not rate-matched.
- Decision: no demonstrated SOM-specific advantage in the (1+1)-ES. ES follow-ups (E05-E07) are paused.

## Planned experiments

All settings below are proposals to be fixed before any run. Development seeds are 0-9 and 42. Untouched seeds 100-129 are reserved for confirmation and must not be used while tuning.

### E08 - Audits in higher dimensions and larger grids (ES, existing code)

- Question: does the SOM regional rule behave differently from the global rule when the dimension grows and the grid is larger?
- Design: (1+1)-ES with the same audits as E02/E03; dimension in {2, 10, 30}; grid in {3x3, 6x6, 10x10}; budget scaled with dimension (to be fixed); seeds 0-9.
- Metrics: largest-region share of later offspring; number of occupied neurons; agreement with the global rule; improving candidates flagged; flagged improvement share; SOM quantization and topographic error.
- Pre-registered reading: a regional advantage would require the largest-region share to fall well below the 95.1% seen in E02 and the SOM rule to flag fewer improving candidates than the global rule at a similar flag rate. Otherwise E08 is a further negative result.

### P01 - PSO revisit rate and region concentration

- Question: how much repeated exploration does a PSO run contain, and how is it distributed across SOM regions?
- Design: inertia-weight PSO, observation only (every particle position evaluated and logged in the same format as run_logged_es); dimension in {2, 10, 30}; Rastrigin first, then at least one more multimodal objective; seeds 0-9.
- Metrics: revisit rate using a Chebyshev cube (note that a fixed cube side becomes nearly empty in high dimensions, so also report SOM-region concentration); iterations to swarm collapse; evaluations spent after collapse.
- Controls: global stagnation rule (global best unchanged for k iterations), random flags.

### P02 - Grid size and dimension study

- Question: does a larger SOM grid improve regional discrimination in higher dimensions, and is the SOM better than simpler region partitions?
- Design: grid in {3x3, 6x6, 10x10, 15x15}; baselines: uniform grid and k-means with the same number of regions; same audit as E02/E03.
- Cost to track: SOM training time grows with neurons and training points.

### P03 - PSO with a SOM-guided action

- Question: does re-seeding stagnating particles in low-activity regions beat simpler restarts under an equal evaluation budget?
- Design: methods = PSO baseline; global-stagnation re-seeding; random re-seeding; SOM-guided re-seeding. Every method spends the same budget.
- Rationale: skipping an evaluation is risky (E02-E04 showed flagged candidates can improve); re-seeding changes where the swarm searches instead of withholding evaluations.

### A01 - ACO

- Question: how does a SOM-region pheromone with evaporation compare with an ACOR-style archive of best solutions?
- Status: only after P01-P03 give a clear picture.

## Paused ES experiments

- E05: grid of pheromone retention {0.95, 0.98, 0.99} x maximum wait {10, 30, 100}. Retention changes the steady-state activity scale (1 / (1 - retention)), so the fixed minimum-activity threshold interacts with it.
- E06: SOM-selected vs random-selected deferral at a matched rate, with identical fixed delay and no evidence-based early release.
- E07: freeze settings, run on untouched seeds.

## Open questions for the supervisor

- What does "more complex models" mean: surrogate or model-assisted algorithms, or population algorithms with memory?
- What counts as success: better final objective, fewer evaluations to a target, or an analysis of when the SOM helps?
- Which benchmark functions, dimensions and evaluation budgets are expected for PSO?
- Should the SOM stay as the region memory, or should a simpler archive be tested first?
- Expected deliverable: report, paper draft or presentation?
