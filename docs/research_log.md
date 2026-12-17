# Research log

Dated entries: question, settings, result, decision. ES results (E01-E09) use Rastrigin and development seeds; PSO results (P01, P01b) use Rastrigin in 10 and 30 dimensions (and 2 for P01) and development seeds. All are exploratory, not validated.

## Direction (updated 2026-12-17)

The (1+1)-ES track (E01-E04, E08, E09) is closed as a negative or mixed result. After the supervisor meeting of 2026-12-09 the work moved to PSO. P01 and P01b show that SOM-region rules with pooled evidence identify unproductive PSO evaluations better than the global recent-progress rule, and that this holds across PSO parameters. The global control is weak and region-free alternatives are untested, so P02 asks whether the SOM itself matters. ACO is possible afterwards.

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
| E08 | Re-run of the E02/E03 audits in higher dimensions and with larger grids (ES, existing code) | Done, negative under the pre-registered rule |
| E09 | Evidence rules on large grids: minimum visits vs window vs pooling over neighbouring neurons (ES) | Done, negative under the pre-registered rule |
| P01 | PSO: repetition, concentration and regional audit across dimensions (observation only) | Done, regional advantage in 4 of 6 cells |
| P01b | Sensitivity of P01 to PSO inertia, c1/c2, topology and swarm size | Done, advantage in 6 of 7 configurations per dimension |
| P02 | Is the SOM better than simpler region partitions and detectors? (AUC) | Ready to run (notebook 08) |
| P03 | PSO with a SOM-guided action (re-seeding stagnating particles) vs controls | Planned |
| A01 | ACO (ACOR-style archive pheromone) vs SOM-region pheromone | Possible, after P02-P03 |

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

## E08 - Audits in higher dimensions and larger SOM grids

- Date: 2026-12-09. Motivation: supervisor expected the SOM to perform best in higher dimensions and with a larger grid.
- Setting: (1+1)-ES on Rastrigin, observation only (every offspring evaluated). Dimension {2, 10, 30} with budgets {2,000, 5,000, 10,000}; SOM grid {3x3, 6x6, 10x10}; seeds 0-9 (development). Mutation step length held constant across dimensions (per-coordinate fraction x sqrt(2/d)). Audits: fixed SOM (trained on the first 50 evaluations), SOM retrained every 100 evaluations on the last 200 points, and the global rule. Rule: previous 100 offspring, at least 5 visits, mean gain <= 0.001. Differences from E03: minimum visits 5 and retraining every 100 (instead of 50).
- Pre-registered rule: a (dimension, grid) pair is a regional-advantage candidate only if (1) fixed-SOM largest region share < 50%, (2) the retrained SOM flags fewer improving candidates than the global rule, and (3) the flag-fraction gap is <= 10 points.

### Results (means over 10 seeds)

| d | Grid | Fixed largest share | Window share | Evidence coverage | Agreement with global | SOM flag rate | Global flag rate | Improving flagged, SOM / global | Improving candidates per run |
|---|---|---|---|---|---|---|---|---|---|
| 2 | 3x3 | 65.9% | 21.8% | 98.3% | 84.4% | 85.2% | 72.8% | 4.0 / 3.5 | 10.6 |
| 2 | 6x6 | 62.2% | 9.3% | 30.4% | 31.5% | 24.1% | 72.8% | 1.4 / 3.5 | 10.6 |
| 2 | 10x10 | 53.1% | 5.9% | 8.7% | 23.8% | 4.8% | 72.8% | 0.8 / 3.5 | 10.6 |
| 10 | 3x3 | 50.3% | 18.3% | 98.0% | 91.9% | 93.8% | 88.9% | 4.8 / 4.1 | 6.7 |
| 10 | 6x6 | 24.4% | 7.6% | 21.5% | 24.0% | 19.9% | 88.9% | 1.5 / 4.1 | 6.7 |
| 10 | 10x10 | 17.3% | 4.6% | 2.3% | 11.3% | 1.5% | 88.9% | 0.4 / 4.1 | 6.7 |
| 30 | 3x3 | 86.6% | 22.3% | 98.3% | 95.1% | 89.5% | 87.2% | 10.2 / 8.6 | 16.7 |
| 30 | 6x6 | 56.2% | 9.4% | 27.4% | 25.7% | 22.5% | 87.2% | 6.1 / 8.6 | 16.7 |
| 30 | 10x10 | 42.4% | 5.7% | 7.2% | 12.3% | 4.4% | 87.2% | 2.2 / 8.6 | 16.7 |

- Final best (mean): about 0.51 (d=2), 98 (d=10) and 305 (d=30); the fixed-step ES is far from the optimum in higher dimensions, and improving candidates are rare (7-17 per run).
- Concentration: the fixed-SOM largest share falls monotonically with grid size in every dimension, but not with dimension (d=10 is the most spread; d=30 with 3x3 is the most concentrated at 86.6%). The window share is nearly identical across dimensions (about 22%, 9%, 6% for the three grids) and follows grid size, which is expected since the retrained SOM is fit to the window itself.
- Evidence: coverage falls from about 98% (3x3) to 21-30% (6x6) and 2-9% (10x10). Agreement with the global rule follows the same pattern, so the low agreement at large grids is mostly abstention for lack of evidence, not independent decisions.
- Fixed SOM at 10x10 still behaves like a global detector: 85% flags and 87% agreement with the global rule at d=30, because later offspring remain concentrated in a few neurons.
- Improving candidates: at 6x6 and 10x10 the retrained SOM flags fewer improving candidates in every dimension (10/10 seeds at d=10 and d=30 with 10x10), but it also flags far fewer candidates overall. Relative to their flag rates, improvers are over-represented among the large-grid SOM flags (d=30, 10x10: about 13% of improvers in 4.4% of flags; d=10, 10x10: about 6% in 1.5%) and under-represented among global flags (d=30: about 52% of improvers in 87% of flags). These shares are computed from the summary means; with 7-17 improving events per run they indicate a direction only.

### Pre-registered check

- Condition 1 holds at d=10 (6x6, 10x10) and d=30 (10x10). Condition 2 holds at every 6x6 and 10x10 cell. Condition 3 holds only for 3x3 at d=10 and d=30 (gaps 4.9 and 2.4 points); gaps at 6x6 and 10x10 are 49-87 points.
- No cell satisfies all three conditions: no regional-advantage candidate.

### Reading

- Supported: a larger grid spreads later offspring across more regions.
- Not supported: higher dimension improving the SOM; large-grid decisions that beat the global rule. Larger grids produce fewer flags on thin evidence, not better ones.
- Likely cause (untested): the window (100 offspring) and minimum visits (5) were not scaled with the number of neurons. Evidence pooling over neighbouring neurons or a window scaled with the grid are candidate fixes.

### Limits

- Rastrigin only; development seeds only; one rule setting per grid; retraining every 100 evaluations; ES improves rarely in 10-30 dimensions, so the improving-flagged comparison rests on few events. The 10x10 maps are trained on 200 points (about two per neuron).

### Decision

- Log E08 as a negative result under the pre-registered rule. Do not adjust the rule retroactively.
- Carry the evidence-coverage question into P01/P02: scale the window with the grid or pool evidence over neighbouring neurons, and report coverage next to every flag comparison. Any such rule needs its own pre-registered criteria.

## E09 - Evidence rules: minimum visits, window size, pooling

- Date: 2026-12-09. Motivation: E08 showed that 6x6 and 10x10 grids leave most candidates without enough regional evidence (coverage 2-30%).
- Setting: (1+1)-ES on Rastrigin, observation only; dimension {10, 30} with budgets {5,000, 10,000}; grid {6x6, 10x10}; seeds 0-19 (development); mutation step length constant across dimensions; SOM retrained every 100 evaluations on the last 200 points, shared by all variants. All variants judge the same candidates (evaluation 400 onward). Variants: reference (window 100, minimum 5 visits); minimum visits 1/2/3; window 200/400; pooling over neighbouring neurons within Chebyshev grid distance 1/2/3 (visits and gains summed). Control: global recent-progress rule with the same window.
- Metrics: coverage (share of candidates with enough evidence); flag gap (difference in flag rate to the global rule); lift = P(improving | flagged) / P(improving), below 1 is better; delta lift = lift minus the global rule's lift, with a 95% interval from resampling seeds (2,000 draws).
- Pre-registered rule: a variant shows a regional advantage in a cell only if coverage >= 80%, flag gap <= 10 points, and the whole interval of delta lift is below 0. Pooling is judged better than lowering minimum visits only if its interval does not overlap the minimum-visits interval at comparable coverage.

### Results (20 seeds; coverage and delta lift with 95% interval)

| Variant | d=10, 6x6 | d=10, 10x10 | d=30, 6x6 | d=30, 10x10 |
|---|---|---|---|---|
| Reference (W100, min 5) | 19%; +0.29 [-0.15, +0.74] | 1%; +0.36 [-0.97, +3.57] | 25%; +0.42 [+0.12, +0.73] | 6%; +1.45 [+0.56, +2.55] |
| Minimum visits 1 | 94%; +0.10 [+0.02, +0.18] | 67%; +0.02 [-0.14, +0.18] | 95%; +0.03 [-0.01, +0.08] | 69%; +0.05 [-0.04, +0.11] |
| Pooling radius 1 | 100%; +0.06 [+0.00, +0.13] | 87%; +0.06 [-0.04, +0.14] | 100%; +0.01 [-0.01, +0.04] | 90%; +0.04 [-0.00, +0.09] |
| Pooling radius 2 | 100%; +0.02 [-0.04, +0.08] | 100%; +0.06 [-0.01, +0.11] | 100%; +0.02 [-0.01, +0.04] | 100%; +0.02 [-0.01, +0.05] |
| Pooling radius 3 | 100%; +0.01 [-0.04, +0.07] | 100%; +0.02 [-0.03, +0.08] | 100%; +0.01 [-0.01, +0.03] | 100%; +0.02 [-0.01, +0.04] |
| Window 400 | 99%; +0.25 [+0.12, +0.37] | 41%; +0.13 [-0.09, +0.39] | 98%; +0.30 [+0.20, +0.40] | 39%; +0.42 [+0.19, +0.62] |

- Coverage: pooling reaches at least 87% in every cell (about 100% from radius 2). Lowering the minimum to 1 visit reaches 94-95% on 6x6 but only 67-69% on 10x10. A longer window (400) reaches 98-99% on 6x6 but only 39-41% on 10x10. On 10x10, pooling is the only family that reaches 80%.
- Decision quality: no variant has a delta-lift interval entirely below 0, so no cell passes the pre-registered check. Pooling stays close to 0 (+0.01 to +0.06); the reference and thin-evidence variants are worse than the global rule when coverage is low (for example minimum 3 visits at d=30, 10x10: +0.69 [+0.25, +1.13]).
- Pooling approaches the global rule: with radius 3 it flags 91-96% of candidates (global rule: 90-93%), the flag gap falls to 1-3 points and delta lift to +0.01/+0.02. At that point the regions add no information.
- Pooling against minimum visits: where both reach 80% (6x6), the intervals overlap, so quality is indistinguishable; pooling has higher coverage and a smaller flag gap, and it is the only usable option on 10x10.
- Window length helps the global rule rather than the SOM: its lift falls from 0.91 (window 100) to 0.68 (window 400) at d=10, and from 0.88 to 0.59 at d=30; no SOM variant follows.
- Counts: 3.8 improving candidates per run at d=10 and 10.4 at d=30 after evaluation 400 (76 and 208 events over 20 seeds).

### Reading

- Supported: pooling over neighbouring neurons restores evidence coverage on large grids; lowering minimum visits or lengthening the window does not on 10x10.
- Not supported: any regional advantage over the global rule in the (1+1)-ES. Where coverage is restored, the rule behaves like the global rule; where it is not, flagged candidates are more often improving than average (hypothesis, untested: regions with enough visits are those near the current parent).
- The (1+1)-ES follows one search point, so one region is visited at a time; this likely limits what regions can add.

### Limits

- Rastrigin only; development seeds; few improving events per run; global-rule lift is itself close to 1 at window 100 because it flags about 90% of candidates.

### Decision

- Log E09 as a negative result under the pre-registered rule. The ES track is closed (E01-E04, E08, E09).
- Carry pooling (radius 1-2) into the PSO work as the default evidence rule, and report coverage next to every flag comparison.

## P01 - PSO repetition, concentration and regional audit

- Date: 2026-12-16. Motivation: a swarm visits several regions at once, unlike the (1+1)-ES.
- Setting: inertia-weight global-best PSO, observation only (every particle position evaluated); 30 particles, inertia 0.729, c1 = c2 = 1.49445, velocity clamp 20% of the range; Rastrigin; dimension {2, 10, 30}; 6,000 evaluations; grid {6x6, 10x10}; seeds 0-9 (development). "Improvement" is the gain in the swarm's global best; gains below 0.001 count as 0. The nine E09 evidence variants are audited on the same candidates (evaluation 400 onward); control: global recent-progress rule with the same window. SOM retrained every 100 evaluations on the last 200 points.
- Pre-registered reading: R1, repeated exploration is substantial if the median share of evaluations after swarm collapse (span below 0.05) is >= 30%; R2, regional advantage as in E09 (coverage >= 80%, flag gap <= 10 points, delta-lift interval entirely below 0).

### Repetition (R1)

| d | Collapsed runs | Median collapse evaluation | Median share after collapse | Revisit rate (eps 0.05): all / before / after | Median final best | Fixed largest share, 6x6 / 10x10 |
|---|---|---|---|---|---|---|
| 2 | 10/10 | 2,970 | 50.5% | 99% / 98% / 100% | 0.0 | 83.5% / 75.4% |
| 10 | 5/10 | 3,510 | 6% | 77% / 72% / 100% | 7.0 | 77.8% / 63.7% |
| 30 | 7/10 | 4,440 | 12.5% | 65% / 58% / 100% | 55.5 | 79.7% / 75.9% |

- R1 holds only at d=2, where the swarm finds the optimum and then repeats it for half the budget. At d=10 and d=30 the strict criterion is not met (half the runs at d=10 and three of ten at d=30 never collapse), yet 65-77% of evaluations have an earlier neighbour within 0.05, and the swarm is stuck in local minima. Repetition is widespread before the collapse, so R1 understates it.
- Later evaluations concentrate in few regions of a map trained on the initial swarm (largest region 64-84% of evaluations, against 17-54% for the ES in E08).

### Regional audit (R2)

- Improving candidates per run after evaluation 400: 7.5 (d=2), 54.9 (d=10), 95.7 (d=30). Global-rule flag rate (window 100): 96.7%, 69.1%, 29.3%; its lift: 0.81, 0.94, 0.95.
- Nine variants pass all three conditions, in four of six cells (delta lift with 95% interval; coverage; flag gap):

| Cell | Variant | Coverage | Flag gap | Delta lift |
|---|---|---|---|---|
| d=2, 6x6 | Minimum 1 visit | 92% | 5.1 pts | -0.10 [-0.13, -0.05] |
| d=2, 6x6 | Window 400 | 93% | 1.8 pts | -0.34 [-0.49, -0.18] |
| d=10, 6x6 | Minimum 2 visits | 80% | 3.3 pts | -0.15 [-0.23, -0.08] |
| d=10, 6x6 | Pooling radius 1 / 2 / 3 | 98-100% | 9.5 / 6.1 / 2.3 pts | -0.19 / -0.11 / -0.04 |
| d=10, 10x10 | Pooling radius 1 | 84% | 1.7 pts | -0.19 [-0.25, -0.13] |
| d=10, 10x10 | Pooling radius 3 | 100% | 8.2 pts | -0.15 [-0.19, -0.10] |
| d=30, 6x6 | Pooling radius 3 | 100% | 3.9 pts | -0.11 [-0.13, -0.10] |

- No variant passes at d=2 10x10 and d=30 10x10. At d=30 10x10, all three pooling variants have delta lift between -0.33 and -0.40 with intervals far below 0, but flag 19-27 points more than the global rule, so they fail the flag-gap condition. Flagging more candidates pushes lift towards 1, so this is not an artefact in the favourable direction; the condition is conservative here. The same holds for pooling radius 1 and 2 at d=30 6x6 (-0.38 and -0.30; gaps 26 and 12 points) and radius 2 at d=10 10x10 (-0.21; gap 10.4 points).
- The reference rule (window 100, 5 visits, no pooling) is worse than the global rule when coverage is thin (for example +1.30 [+1.05, +1.52] at d=10 10x10), as in E09.

### Reading

- First evidence of a regional advantage over the global rule, in contrast with the ES. Plausible mechanism (untested): improvements in a swarm come from particles exploring little-visited regions while others stagnate elsewhere, which a global rule cannot see.
- Caveats: the global control is weak (lift close to 1, and 1.26 at d=30 with window 400), so beating it is easy; the effect may reflect visit density rather than the SOM; 54 variant-by-cell comparisons without correction; development seeds only.

### Decision

- Carry pooling over neighbouring neurons into the PSO work. Test the SOM against simpler partitions, region-free density and stronger global controls (P02). Check robustness to PSO parameters (P01b).

## P01b - Sensitivity to PSO parameters and topology

- Date: 2026-12-17. Setting: P01 audit (6x6 grid, dimensions 10 and 30, 6,000 evaluations, seeds 0-9) on seven configurations, one factor at a time, fixed before the run and inside the order-2 stability region c1 + c2 < 24 (1 - w^2) / (7 - 5 w): STD (P01 setting); W04 (inertia 0.4); W09 (inertia 0.9, c1 = c2 = 0.85); COG (c1 = 2, c2 = 1); SOC (c1 = 1, c2 = 2); RING (ring topology, two neighbours); N60 (60 particles). A relative collapse criterion (per-coordinate RMS dispersion below 0.02) is reported next to the strict one. STD reproduces P01 exactly (same variants pass).
- Pre-registered reading: S1, parameters act in the expected direction; S2, the advantage is robust in a dimension if a pooling variant passes the P01 check in at least 5 of 7 configurations; S3, Spearman correlation between revisit rate and the best pooling delta lift (descriptive).

### Results

| Config | d=10: share after collapse / revisit / final best | d=30: share after collapse / revisit / final best |
|---|---|---|
| STD | 50% / 77% / 7.0 | 58% / 65% / 55.5 |
| W04 | 90% / 94% / 14.4 | 89% / 91% / 78.8 |
| W09 | 0% / 54% / 14.4 | 0% / 33% / 87.4 |
| COG | 0% / 67% / 8.5 | 33% / 52% / 51.5 |
| SOC | 60% / 81% / 9.0 | 47% / 59% / 67.6 |
| RING | 0% / 64% / 9.8 | 0% / 48% / 80.6 |
| N60 | 0% / 60% / 11.6 | 14% / 33% / 75.5 |

- S1: W04 collapses in all runs; W09, RING and N60 collapse much less, COG less. SOC at d=30 is slightly slower than STD (unexpected). Slower collapse lowers the revisit rate (down to 33%) but does not improve the final value; only COG matches STD (51.5 vs 55.5 at d=30). Repetition remains substantial in every configuration.
- S2: a pooling variant passes in 6 of 7 configurations at both d=10 and d=30, so the advantage is robust by the stated rule. d=10: STD P1/P2/P3; W04, W09, COG, SOC, N60 P2 and P3. d=30: P3 in STD, W09, COG, SOC, N60; P1, P2, P3 in W04. RING passes nowhere, because of the flag-gap condition only (pooling variants flag 13-57 points more than the global rule); its delta lift is the most negative (-0.38 to -0.68, intervals far below 0). Of 42 pooling-variant-by-configuration-by-dimension combinations, 41 have a delta-lift interval entirely below 0 (the exception is P1 for W04 at d=10).
- The advantage is smallest when the swarm collapses completely (W04: delta lift -0.02 to -0.05, global-rule lift as low as 0.45 at d=10), and largest when the swarm stays partly active (RING, COG, N60). This agrees with the idea that regions matter when stagnation is local, not global (reading, not tested).
- S3: Spearman rho = +0.64 (p = 0.12) at d=10 and +0.07 (p = 0.88) at d=30, with seven points; inconclusive.

### Reading and limits

- Supported: the regional advantage of P01 does not depend on one PSO setting. Not supported: that tuning removes the redundancy or improves the result within this budget.
- Limits: one factor at a time; 6x6 grid only; Rastrigin; development seeds; weak global control (lift 0.8-1.3 in most configurations); no multiple-comparison correction; in the ring topology the audit still measures gains of the global best.

### Decision

- Run P02 (SOM against simpler partitions and detectors). Baselines for P03 must include a well-tuned PSO (COG), a ring topology, random restarts and a global-rule-triggered re-seeding.

## Planned experiments

All settings below are proposals to be fixed before any run. Development seeds are 0-9 and 42. Untouched seeds 100-129 are reserved for confirmation and must not be used while tuning.

### P02 - Is the SOM better than simpler partitions and detectors? (ready to run)

- Question: does the SOM add anything over (1) per-particle or time-since-progress rules, (2) a random partition, (3) region-free local density, (4) k-means or a regular grid?
- Design: the P01 PSO (standard setting), dimension {10, 30}, 6,000 evaluations, grid {6x6, 10x10}, seeds 0-9. Each detector scores every candidate by the mean recent gain of the global best over its evidence; candidates from evaluation 400 onward, identical for all detectors. Detectors: GLOBAL (window 100), GTIME (evaluations since the last material gain), PARTICLE (own particle's last 5 personal-best gains), KNN (k = 10, 25, 50 nearest earlier points, no regions), and pooled partitions with radius 1, 2, 3: SOM (lattice pooling), SOMNN (same SOM, nearest neurons in input space), KMEANS, PCAGRID (regular grid on the two main components, lattice pooling), RAND (random centres). All partitions have the same number of regions and training points (last 200 evaluations, refit every 100); pooled radius r covers about (2r+1)^2 regions; fewer than 5 pooled visits falls back to the global score and counts as not covered.
- Metric: AUC, the probability that an improving candidate (gain of the global best >= 0.001) has a higher score than a non-improving one (ties count one half); 0.5 is no information. It needs no flag threshold, which removes the flag-rate confound of E08-E09 and P01.
- Pre-registered reading: each family is represented by its best variant; the 95% interval of the difference in AUC (best SOM variant minus best competitor variant) resamples seeds and re-selects the best variant each time. "SOM better" if the interval is above 0, "SOM worse" if below, otherwise indistinguishable. The SOM is special only if it beats KMEANS, PCAGRID and SOMNN in both dimensions on at least one grid; local density suffices if it does not beat KNN.
- Notebook: `notebooks/08_P02_partition_baselines.ipynb`; code: `src/partitions.py`, `src/partition_audit.py`, `src/partition_plots.py`.

### P03 - PSO with a SOM-guided action

- Question: does re-seeding stagnating particles in low-activity regions beat simpler restarts under an equal evaluation budget?
- Design: methods = standard PSO; well-tuned PSO (COG); ring topology; global-rule-triggered re-seeding; random restarts; SOM-guided re-seeding, with the detector chosen by P02. Every method spends the same budget.
- Rationale: skipping an evaluation is risky (E02-E04 showed flagged candidates can improve); re-seeding changes where the swarm searches instead of withholding evaluations.

### A01 - ACO

- Question: how does a SOM-region pheromone with evaporation compare with an ACOR-style archive of best solutions?
- Status: only after P02-P03 give a clear picture.

## Paused ES experiments

- E05: grid of pheromone retention {0.95, 0.98, 0.99} x maximum wait {10, 30, 100}. Retention changes the steady-state activity scale (1 / (1 - retention)), so the fixed minimum-activity threshold interacts with it.
- E06: SOM-selected vs random-selected deferral at a matched rate, with identical fixed delay and no evidence-based early release.
- E07: freeze settings, run on untouched seeds.

## Open questions for the supervisor

- What does "more complex models" mean: surrogate or model-assisted algorithms, or population algorithms with memory?
- What counts as success: better final objective, fewer evaluations to a target, or an analysis of when the SOM helps?
- Which benchmark functions, dimensions and evaluation budgets are expected for PSO?
- Should the SOM store as the region memory, or should a simpler archive be tested first?
- Expected deliverable: report, paper draft or presentation?
