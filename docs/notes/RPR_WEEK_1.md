# WEEK 1 — Research Progress Report
## SOM-based search history for Evolution Strategies

**Researcher:** Thomas  
**Supervisor:** Professor Byrski  
**Report date:** 20 November 2026  
**Reporting scope:** Work discussed and experiments recorded during the first reported week; detailed SOM/history experiments documented on 18–19 November 2026.

---

## Executive summary

This week, I investigated how a Self-Organizing Map (SOM) could represent previously explored solutions and support familiarity queries for an Evolution Strategy (ES).

The work progressed from inspecting a SOM on synthetic two-dimensional data to building an exact regional archive index and testing it on ES-generated solutions. The main outcomes were:

- A prototype-only familiarity rule had high precision relative to a direct archive criterion, but missed many archive neighbors.
- Diagnosing the disagreements showed that insufficient coverage by occupied prototypes was the dominant immediate limitation.
- Adding a maximum assigned-sample distance to each occupied neuron produced a conservative regional filter: it retained every archive neighbor but also admitted empty space.
- Exact checks within matching regions reproduced all direct-query neighbor sets in the tested batches.
- On the synthetic archive, archive-point comparisons decreased by 93.4%, with a measured 1.22× query speedup.
- On a small frozen archive from an ES run, comparisons decreased by 99.8%, but the indexed query was slower.
- The ES experiment exposed the limitation of a frozen early archive: repeated exploration in a later region remained unfamiliar to that old snapshot.

The current implementation is a **SOM-derived history-query component**, not yet an ES controlled by a SOM. No objective evaluations were skipped, and no improvement in objective-evaluation efficiency has been demonstrated.

## 1. Research objective and scope

### 1.1 Guiding question

> Can a SOM-based representation of the explored search space help an evolutionary algorithm recognize repeated exploration and use its objective-evaluation budget more effectively?

The initial optimizer is an Evolution Strategy. The mechanism through which the SOM might eventually affect search remains open. Rejection, resampling, or mutation adaptation are possible hypotheses, not agreed or validated policies.

### 1.2 Working approach

I separated the investigation into progressively more realistic stages:

```text
Understand the SOM representation
              ↓
Define and test a familiarity signal
              ↓
Diagnose approximation errors
              ↓
Add regional extent and exact verification
              ↓
Test queries on ES-generated history
              ↓
Next: online observation before intervention
```

The early experiments used squares in two dimensions, generalized as coordinate-wise cubes in higher dimensions. This corresponds to Chebyshev distance rather than Euclidean-ball neighborhoods.

### 1.3 Important terminology

| Term | Meaning in this report |
|---|---|
| Prototype | A SOM neuron's representative vector in solution space |
| BMU | Best-matching unit; selected using Euclidean distance |
| Hit count | Number of archived samples assigned to a neuron in a snapshot |
| Archive-familiar | At least one archived point satisfies the chosen cube tolerance |
| Possibly familiar | A regional screening test passes; an actual archive neighbor is not guaranteed |
| Exact indexed query | Regional screening followed by checks against actual archived points |
| Objective-evaluation efficiency | Optimization progress achieved using a given number of objective calls; not equivalent to archive-query speed |

## 2. SOM implementation and representation learning

### 2.1 Initial data and training

I trained and inspected a SOM using 300 synthetic two-dimensional points distributed across three groups. The notebook used a rectangular neuron grid, including a 6×6 configuration in the synthetic implementation.

The training process was:

1. Select a training sample.
2. Find the prototype closest to it in Euclidean distance.
3. Compute neighborhood influence using distances on the fixed neuron grid.
4. Move the winning prototype and neighboring prototypes toward the sample.
5. Decrease learning rate and neighborhood width during training.

Two distinct spaces are involved:

```text
Neuron grid                         Solution space
Fixed neuron addresses              Learned prototype vectors
Grid neighborhood                   Euclidean sample matching
             \                     /
                 SOM training
```

### 2.2 Visualizations

I implemented interactive Plotly views for:

- The fixed neuron grid and prototype positions in solution space.
- Prototype movement across training epochs.
- Quantization error over training.
- Hit counts and mean sample-to-prototype distances.
- First and second BMUs for individual samples.
- Candidate-centered tolerance squares.
- Direct-archive and SOM-query agreement categories.
- Archive-check workloads and ES trajectories.

These visualizations helped distinguish a geometrically plausible map from a useful familiarity detector.

### 2.3 Earlier representation diagnostics

An initially inspected run produced:

| Diagnostic | Result |
|---|---:|
| Mean quantization error | 0.0271 |
| Four-neighbor topographic violations | 32/300 = 10.7% |
| Eight-neighbor topographic violations | 2/300 = 0.67% |

Of the 32 four-neighbor violations, 30 involved diagonal neighbors. Only two remained violations when diagonal adjacency was allowed.

I inspected the remaining pairs:

| Sample | First BMU | Second BMU | Sample-to-prototype distances | Grid displacement |
|---|---|---|---|---|
| 198 | N9 | N5 | 0.0292; 0.0447 | Two columns, one row |
| 199 | N6 | N14 | 0.0464; 0.0682 | Two columns, one row |

These diagnostics belong to the earlier inspected run. They should not automatically be attributed to every subsequent retrained SOM.

### 2.4 Learning outcome

Quantization error, topographic error, and familiarity accuracy answer different questions:

- Quantization error concerns approximation of samples by prototypes.
- Topographic error concerns neighborhood preservation.
- Familiarity accuracy concerns agreement with a separately defined archive rule.

Good representation diagnostics do not establish that a prototype-based rule detects unnecessary evaluations.

## 3. First familiarity experiment

### 3.1 Direct archive criterion

For candidate $x$, archive $A$, and tolerance $\varepsilon$, I defined:

$F_A(x)=\left[\min_{a\in A}\|x-a\|_\infty\leq\varepsilon\right]$,

where:

$\|x-a\|_\infty=\max_k |x_k-a_k|$.

This answers exactly whether an archived point lies inside the candidate-centered cube. It does not establish whether evaluating the candidate would be useful.

### 3.2 Original SOM criterion

The Euclidean BMU was selected as:

$b(x)=\operatorname*{arg\,min}_j\|x-w_j\|_2$.

The original familiarity rule was:

```math
F_{\mathrm{BMU}}(x)=
\left[\|x-w_{b(x)}\|_\infty\leq\varepsilon\right]
\land\left[h_{b(x)}>0\right].
```

This uses Euclidean distance to choose a representative, then Chebyshev distance to apply the cube tolerance.

### 3.3 Experimental setup

- Archive: 300 synthetic points.
- Test set: 2,000 uniformly sampled candidates in the unit square.
- Cube tolerance: $\varepsilon=0.08$.
- Archive and SOM held fixed while querying.

### 3.4 Results

| Outcome | Count |
|---|---:|
| Both familiar | 504 |
| Both unfamiliar | 1,068 |
| SOM familiar only | 11 |
| Archive familiar only | 417 |
| Total | 2,000 |

Using the archive criterion as the reference:

| Metric | Value | Interpretation |
|---|---:|---|
| Precision | 97.9% | 504 of 515 SOM-familiar predictions had an archive neighbor |
| Recall | 54.7% | 504 of 921 archive-familiar candidates were recognized |
| Agreement | 78.6% | 1,572 of 2,000 flags agreed |

The original rule was conservative relative to the archive criterion, but missed substantial archive coverage.

## 4. Diagnosing missed familiarity

### 4.1 Diagnostic categories

For each of the 417 archive-only cases, I checked the selected BMU, occupancy, and all occupied prototypes.

| Immediate cause | Count | Share |
|---|---:|---:|
| Selected BMU passes the cube test but has zero hits | 67 | 16.1% |
| Selected BMU fails; another occupied prototype passes | 12 | 2.9% |
| No occupied prototype passes | 338 | 81.1% |

The categories describe immediate obstacles in the query rule, not a complete causal diagnosis of SOM training. Percentages may sum to 100.1% because of rounding.

### 4.2 Interpretation

The dominant issue was prototype coverage. A candidate can lie near an actual archived point but outside the tolerance cube of its representative prototype.

```text
Prototype ● ───────── Archived point ○ ─── Candidate ★
                                  near each other
            prototype may still be too far away
```

Checking every occupied prototype instead of only the BMU would recover the 12 BMU-selection cases, but would not resolve the dominant category.

The wording “no occupied prototype passes” is important: it does not exclude an unoccupied prototype being nearby.

### 4.3 Learning outcome

The same numerical tolerance applied to actual samples and representative prototypes defines different geometric sets. Compression does not preserve archive-neighbor boundaries automatically.

## 5. Regional-radius feature

### 5.1 Regional summary

For each occupied neuron $j$, let $A_j$ be its assigned archive points. I stored:

- Prototype $w_j$.
- Hit count $h_j$.
- Maximum assigned-sample Chebyshev distance $r_j$.

$r_j=\max_{a\in A_j}\|a-w_j\|_\infty$.

In two dimensions, $r_j$ is the half-width of a prototype-centered square enclosing all assigned points. The term “radius” does not imply a Euclidean disk.

### 5.2 Regional screening rule

A candidate is possibly familiar when at least one occupied neuron satisfies:

$\|x-w_j\|_\infty\leq r_j+\varepsilon$.

Unlike the initial rule, this checks all occupied neurons.

### 5.3 Covering guarantee

If an archive neighbor $a\in A_j$ satisfies $\|x-a\|_\infty\leq\varepsilon$, then:

```math
\|x-w_j\|_\infty
\leq\|x-a\|_\infty+\|a-w_j\|_\infty
\leq\varepsilon+r_j.
```

Therefore, with consistent snapshots and appropriate treatment of numerical boundaries, the screening rule cannot exclude a genuine archive neighbor.

The reverse implication does not hold. Expanded regions contain empty space, so passing the test means “possibly familiar,” not “confirmed familiar.”

### 5.4 Implementation detail learned

The regional radii were computed with:

```python
radii = np.zeros(len(weights), dtype=float)
np.maximum.at(radii, assignments, assigned_distances)
```

This groups distances by assigned neuron and retains the maximum per neuron. Conceptually:

```python
for neuron, distance in zip(assignments, assigned_distances):
    radii[neuron] = max(radii[neuron], distance)
```

Hit counts remain necessary because a zero radius can mean either an empty neuron or assigned points exactly at the prototype.

### 5.5 Results on the unchanged test set

| Outcome / metric | Original rule | Regional rule |
|---|---:|---:|
| Both familiar | 504 | 921 |
| Both unfamiliar | 1,068 | 891 |
| Model familiar only | 11 | 188 |
| Archive familiar only | 417 | 0 |
| Precision | 97.9% | 83.0% |
| Recall | 54.7% | 100.0% |
| Agreement | 78.6% | 90.6% |

All 417 missed archive neighbors were recovered, while the model-only count increased by 177. The 100% recall is a consequence of the covering construction, not evidence of perfect learned classification.

## 6. Exact two-stage archive querying

### 6.1 Index construction

I added neuron-to-archive membership lists and built a consistent snapshot containing:

- Archived vectors.
- Prototype vectors.
- Euclidean BMU assignments.
- Membership lists and hit counts.
- Regional radii.
- Occupied-neuron indices.

Assignments and radii were recomputed during index construction. The index must be rebuilt or correctly maintained if its underlying history or prototypes change.

### 6.2 Direct versus indexed query

```text
DIRECT                               INDEXED
Candidate                            Candidate
    ↓                                    ↓
Check every archived vector          Screen occupied regions
    ↓                                    ↓
Return exact neighbors               Gather points in matching regions
                                         ↓
                                     Apply the same exact cube test
                                         ↓
                                     Return exact neighbors
```

Both implementations return all neighbor indices, not just a familiarity flag. Equality of complete neighbor sets provides a stronger correctness check than comparing booleans alone.

The workload measurements count all points in matching regions; the implementation does not stop after finding the first neighbor.

### 6.3 Synthetic experiment: correctness and workload

| Measurement | Result |
|---|---:|
| Test candidates | 2,000 |
| Archive size | 300 |
| Neighbor-set mismatches | 0 |
| Direct archive-point checks | 600,000 |
| Indexed archive-point checks | 39,647 |
| Mean indexed checks per candidate | 19.8 |
| Median indexed checks per candidate | 5 |
| 95th percentile | 89 |
| Maximum | 100 |
| Archive-check reduction | 93.4% |
| Additional prototype-center checks per candidate | 31 |

Complete candidate breakdown:

```text
2,000 candidates
├── 891 match no region → unfamiliar immediately
└── 1,109 match regions
    ├── 921 contain an actual archive neighbor
    └── 188 contain no actual archive neighbor
```

### 6.4 Synthetic experiment: runtime

| Query | Median batch time | Approximate time per candidate |
|---|---:|---:|
| Direct | 25.7 ms | 12.8 µs |
| Indexed | 21.0 ms | 10.5 µs |

The measured ratio of direct to indexed time was 1.22×, corresponding to approximately 18% less query time.

The benchmark used repeated batches, warm-up queries, and alternating execution order. Training and index construction were excluded. Both methods performed query validation and collected complete neighbor sets.

### 6.5 Interpretation

The large comparison reduction produced a much smaller runtime improvement. Regional screening, array gathering, Python-level bookkeeping, and output handling add work. Their individual contributions were not profiled.

This experiment supports the usefulness of regional pruning for this particular workload. It does not establish a general speedup, especially across archive sizes, dimensions, or implementations.

## 7. Baseline ES and chronological history

### 7.1 Implemented optimizer

I implemented a logged, observation-only optimization experiment:

| Component | Setting |
|---|---|
| Objective | Two-dimensional Rastrigin, minimization |
| Search domain | $[-5.12,5.12]^2$ |
| ES variant | $(1+1)$-ES |
| Mutation strength | Fixed; 0.04 times the coordinate range |
| Selection | Accept strictly improving offspring |
| Boundary handling | Coordinate reflection |
| Budget | 2,000 evaluations, including the initial parent |
| Logged solutions | Every evaluated point, including rejected offspring |
| Example ES seed | 42 |

The objective implementation was:

$f(x)=10d+\sum_{k=1}^{d}\left[x_k^2-10\cos(2\pi x_k)\right]$.

The ES operated in original coordinates. History queries used normalization based on fixed problem bounds:

$z_k=\frac{x_k-l_k}{u_k-l_k}$.

This avoids defining the query coordinate system using later observed samples.

### 7.2 Logged fields

The log contained evaluation number, generation, candidate vector, objective value, parent value before selection, acceptance flag, positive improvement over the parent, and best-so-far objective.

No familiarity information affected the run. Every offspring was evaluated normally.

### 7.3 Early convergence and revised snapshot

The initial plan used the first 300 evaluations as a frozen archive. The ES improved rapidly, so I moved the cutoff to the first 50 evaluations to observe more of the subsequent search.

I also identified the need to distinguish reaching an explicit objective target from a curve simply becoming visually flat. Exact target-hitting values were not supplied in the reported results; the plot should not be used to claim an exact zero objective.

## 8. Frozen-history ES experiment

### 8.1 Setup

- Frozen archive: evaluations 1–50.
- Test candidates: evaluations 51–2000, giving 1,950 offspring.
- Normalized tolerance: $\varepsilon=0.02$.
- Equivalent tolerance in each original coordinate: 0.2048.
- SOM fitted only to the frozen archive.
- Later offspring queried offline against that snapshot.

The actual reported index contained 27 occupied prototype centers. This cannot come from the suggested 3×3 map. The map/index configuration must be checked and recorded before formal reproduction or comparison.

### 8.2 Correctness and workload

| Measurement | Result |
|---|---:|
| Neighbor-set mismatches | 0 |
| Archive-familiar candidates | 26 |
| Candidates matching no region | 1,920 |
| Matching a region but without an archive neighbor | 4 |
| Direct archive-point checks | 97,500 |
| Indexed archive-point checks | 210 |
| Mean indexed checks | Approximately 0.1 |
| Median / 95th percentile | 0 / 0 |
| Maximum indexed checks | 16 |
| Archive-check reduction | 99.8% |
| Additional prototype-center checks per candidate | 27 |

The counts cover all candidates:

$1920+26+4=1950$.

### 8.3 Runtime

| Query | Median batch time | Time per candidate |
|---|---:|---:|
| Direct | 10.9 ms | 5.6 µs |
| Indexed | 12.9 ms | 6.6 µs |

The direct/indexed time ratio was 0.85×: the indexed method was slower. Eliminating almost all archive comparisons did not compensate for the additional screening work on a 50-point archive.

### 8.4 Familiarity and immediate improvement

| Group | Candidates | Accepted offspring | Acceptance rate | Total positive objective improvement |
|---|---:|---:|---:|---:|
| Archive-unfamiliar | 1,924 | 7 | 0.364% | 10.768677 |
| Archive-familiar | 26 | 1 | 3.846% | 0.985386 |

A familiar candidate produced an accepted improvement. Thus, rejecting every archive-familiar candidate would have removed at least one immediate improvement along the recorded trajectory.

This is not a counterfactual optimization experiment: changing a decision would also change later parents and offspring. The acceptance-rate difference is descriptive, not evidence of a causal advantage of familiarity. The groups are unequal and occur at different stages.

## 9. Main limitation exposed: stale history

The spatial plot showed that the early archive and the dense cloud of later offspring occupied different regions. The frozen archive did not acquire the later search region.

```text
Early search region
        ↓
Freeze first 50 evaluations
        ↓
ES moves to another region
        ↓
Many later offspring revisit that region
        ↓
Still unfamiliar to the frozen early archive
```

The index correctly answered:

> Is the candidate close to one of the first 50 evaluated points?

It did not answer:

> Is the candidate close to any point evaluated before it?

This distinction explains why most later points were archive-unfamiliar despite visibly concentrated later exploration. A growing-history replay is needed to measure chronological familiarity directly.

## 10. Where the SOM currently intervenes

### 10.1 Implemented pipeline

```text
Baseline ES — no SOM influence
  Generate → Evaluate → Select → Log
                                  ↓
Offline analysis
  Early history → Train SOM → Assign archive points
                                  ↓
                     Build regional index
                                  ↓
                      Query later offspring
```

The SOM contributes learned prototypes and assignments used to organize archive queries. It does not currently participate in offspring generation, selection, or evaluation decisions.

### 10.2 Important distinction about topology

The grid neighborhood affects SOM training, but the current query rule does not explicitly consult neighboring neurons. It uses prototype positions, assignments, radii, and stored member points.

No experiment this week established that SOM topology provides an advantage over another partitioning method. The covering guarantee comes from the regional radii and the triangle inequality, not from topology preservation.

## 11. What I learned

### Representation and geometry

- Grid adjacency and geometric proximity are different concepts.
- Prototype compression changes tolerance-boundary coverage.
- The archive rule is exact relative to its definition, but its definition is not a proof of evaluation redundancy.
- Occupancy, representative distance, and regional extent carry different information.

### Query design

- A prototype-only decision can miss genuine archive neighbors.
- Regional extent can provide a conservative possible-neighbor filter.
- Screening plus exact member checks can preserve complete neighbor sets.
- The history must be current if the goal is to recognize evolving repeated exploration.

### Experimental methodology

- Correctness, comparison counts, and runtime must be measured separately.
- Training, index construction, and update costs must eventually be included in overall accounting.
- Frozen history is useful for controlled testing but can become irrelevant as the ES moves.
- A candidate must be queried before inserting it into its own history.
- Familiar candidates can improve the objective.
- One seed and one low-dimensional objective cannot support general claims.

### Implementation

- Constructed consistent snapshots and neuron-to-archive membership lists.
- Used grouped maximum accumulation to compute regional radii.
- Verified complete neighbor-index sets with assertions.
- Logged rejected as well as accepted offspring to represent all consumed evaluations.
- Used fixed-bound normalization and interactive Plotly diagnostics.

## 12. Deliverables and current status

| Deliverable | Status |
|---|---|
| Synthetic SOM training and diagnostics | Implemented |
| Interactive representation and query plots | Implemented |
| Prototype familiarity rule | Implemented and diagnosed |
| Regional-radius possible-neighbor filter | Implemented and tested |
| Exact regional archive index | Implemented and verified on reported batches |
| Workload and query-time benchmarks | Completed for two reported settings |
| Logged baseline ES | Implemented |
| Frozen-history ES analysis | Completed for the reported run |
| Notebook explanations and Typst learning notes | Prepared |
| Growing-history chronological replay | Proposed, not yet reported as completed |
| Online updating SOM observer | Not yet implemented |
| SOM-guided ES intervention | Not yet implemented |
| Objective-evaluation savings | Not demonstrated |

## 13. Proposed next steps

### 13.1 Consolidate reproducibility

- Record the actual map configuration behind the 27 occupied neurons.
- Preserve seeds, bounds, tolerance, archive cutoff, map size, and training settings.
- Keep synthetic and ES datasets under distinct variable names.
- Record exact objective target-hitting evaluations.

### 13.2 Establish chronological familiarity

Replay the existing ES log using the exact archive criterion. For each evaluated offspring, query only earlier evaluations, record the result, then insert the offspring.

This reference experiment requires no SOM. Its purpose is to establish the repeated-exploration signal that a SOM-based observer should approximate.

### 13.3 Connect an online observer

```text
Generate offspring
        ↓
Query history of previous evaluations only
        ↓
Record familiarity signal
        ↓
Evaluate normally
        ↓
Select
        ↓
Update history and representation
```

An online observer must define how prototypes, memberships, and radii stay consistent. Moving prototypes while retaining old assignments or radii can invalidate the existing covering summary; maintenance must be explicit.

### 13.4 Evaluate before intervening

Compare chronological archive familiarity with the SOM signal, immediate improvements, query cost, and maintenance cost. Then repeat across seeds and selected problem settings.

Only after this observation stage should a policy be specified and tested against an unchanged baseline under equal objective-evaluation budgets.

## 14. Questions for discussion with the tutor

1. Is a conservative regional summary the intended role of the SOM, or should the map's topology be used more explicitly?
2. Should history contain all evaluated points, a recent window, or a bounded representative subset?
3. Which update schedule should be explored first: periodic retraining or incremental updates?
4. Which benchmarks, dimensions, and budgets are most relevant for the internship?
5. What evidence should justify an intervention: proximity, visit frequency, lack of improvement, or a combination?
6. How should a SOM-based summary be compared with simpler alternatives?

## Conclusion

This week established a working progression from SOM visualization to exact regional archive queries and an observation-only ES experiment. The experiments clarified that prototype proximity alone does not preserve archive familiarity, regional extent can support exact screening, and reduced comparisons do not necessarily mean faster queries.

The main research gap is now explicit: the representation must follow the search before it can help characterize repeated exploration. The next milestone is chronological observation with a maintained history, not immediate rejection of familiar offspring.

---

*Evidence basis: notebook implementations, numerical outputs, and visual inspections shared during the week. This report summarizes exploratory results; it is not a multi-seed benchmark study. No unreported experiments or objective-evaluation savings are claimed.*
