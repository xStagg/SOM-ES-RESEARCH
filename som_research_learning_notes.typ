#set document(title: "Kohonen SOMs for Evolution Strategies — Research Notes", author: "Thomas Rychlewski")
#set page(paper: "a4", margin: (x: 20mm, y: 19mm), numbering: "1")
#set text(size: 10.5pt)
#set par(justify: true, leading: 0.65em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): set text(fill: rgb("245786"))
#set table(inset: 7pt, stroke: 0.5pt + rgb("ccd5df"))

#align(center)[
  #text(23pt, weight: "bold", fill: rgb("245786"))[Kohonen Self-Organizing Maps]
  #v(5pt)
  #text(15pt)[From Search History to Evolutionary Optimization]
  #v(8pt)
  Research internship notes — Thomas Rychlewski \
  Learning checkpoint: 17 November 2026
]
#v(12pt)

= Research objective

#block(fill: rgb("edf3f9"), inset: 12pt, width: 100%)[
  *Main research question* \
  Can a SOM-based representation of the explored search space help an evolutionary algorithm recognize repeated exploration and use its objective-evaluation budget more effectively?
]

Evolution Strategies (ES) are our initial experimental setting. The working hypothesis is that a learned representation of search history may help reduce redundant exploration without preventing useful local refinement. This is a hypothesis to test, not an established benefit of the proposed method.

The objective is not merely to produce a map or detect similar vectors. We must establish whether using the representation improves optimization under a controlled objective-evaluation budget.

== Scope and decisions

- Continuous, initially single-objective optimization.
- Previously evaluated decision vectors form the initial notion of search history.
- Cube-based, coordinate-wise tolerances are our first familiarity rule.
- Standard Euclidean matching is used in the SOM examples so far.
- NumPy is used to understand and implement the mechanics.
- *All plotting and visualization code uses Plotly.*
- SOM training schedules, history-update rules, and intervention policies remain open research choices.

= End-to-end project pipeline

#block(fill: rgb("f5f7f9"), inset: 12pt, width: 100%)[
  *Stage 1 — Understand and instrument the baseline ES* \
  Generate candidates → evaluate the objective → select survivors → log history.

  *Stage 2 — Define direct familiarity signals* \
  Normalize coordinates → query the archive → measure nearest distance and local occupancy.

  *Stage 3 — Learn representative vectors* \
  Understand prototypes → implement k-means → inspect compression errors.

  *Stage 4 — Learn a structured representation with a SOM* \
  Fixed neuron grid → prototype vectors → BMU → grid influence → prototype update → repeated training.

  *Stage 5 — Observe the ES with the SOM* \
  Query history before insertion → record familiarity → evaluate normally → analyze usefulness.

  *Stage 6 — Test a feedback policy* \
  Use history information to modify selected search decisions → compare fairly with baselines.
]

Stages 1–3 have been discussed or illustrated. In Stage 4, we have reached the mechanics and visualization of *one learning update*. We have not yet completed or validated full SOM training or a SOM–ES hybrid.

= Foundations: solutions, history, and similarity

== Decision vectors and the archive

A candidate is a vector with d decision variables. Its objective value is a separate scalar.

```text
candidate x: shape (d,)
archive A:   shape (N, d)
objective:   f(x) -> scalar
```

The archive records evaluated solutions, including solutions that may no longer be in the current population. The current population and the historical archive therefore have different roles.

For minimization, improvement of the current best means that the newly evaluated value is smaller than the best value known before that evaluation.

== Coordinate scaling

Distances depend on the representation of the variables. A variable spanning 0–1000 can dominate raw Euclidean distance over a variable spanning 0–1.

Our initial proposal for bounded problems is fixed bound-based normalization:

```text
z[j] = (x[j] - lower[j]) / (upper[j] - lower[j])
```

This assigns equal geometric weight to equal fractional changes in each variable. It does not establish that all variables have equal objective sensitivity. Fixed variables require separate handling. The same transformation must be applied to candidates, archive vectors, and prototypes.

== Euclidean versus Chebyshev distance

```text
Euclidean:
    d2(x, a) = sqrt(sum_j (x[j] - a[j])**2)

Chebyshev / maximum-coordinate distance:
    d_inf(x, a) = max_j abs(x[j] - a[j])
```

Euclidean distance accumulates displacement across variables. Chebyshev distance limits the largest individual coordinate difference.

If every coordinate differs by 0.08, Euclidean distance is 0.08 times the square root of d, whereas Chebyshev distance remains 0.08. This explains their different interpretations; it does not establish that either is universally preferable.

== Cube-based familiarity

A candidate-centered hypercube with half-side epsilon contains archived vector a exactly when every coordinate satisfies its tolerance:

```text
abs(x[j] - a[j]) <= epsilon, for every j
```

This is equivalent to a Chebyshev-distance threshold. In two dimensions it is a square, in three a cube, and in d dimensions a hypercube. It is a moving query region, not necessarily a fixed partition of the search space.

Separate tolerances per variable define a hyperrectangle:

```text
max_j (abs(x[j] - a[j]) / epsilon[j]) <= 1
```

== High-dimensional caveats

The volume fraction occupied by a Euclidean ball inside its enclosing cube decreases strongly with dimension. However, replacing a ball with a cube does not eliminate high-dimensional sparsity.

A cube of half-side epsilon fully inside the normalized unit domain occupies a fraction `(2 * epsilon)**d` of that domain. This also decreases exponentially when epsilon is less than 0.5. Boundary intersection can further reduce its occupied volume.

Axis-aligned cube neighborhoods also depend on coordinate orientation. Rotated benchmark instances will therefore be useful when assessing this design choice.

= Direct archive querying

== The query function

The function developed during our work computes nearest-neighbor information and cube occupancy:

```python
def cube_history_query(candidate, archive, epsilon):
    candidate = np.asarray(candidate, dtype=float)
    archive = np.asarray(archive, dtype=float)

    if len(archive) == 0:
        return {
            "nearest_index": None,
            "nearest_distance": np.inf,
            "neighbor_count": 0,
            "familiar": False,
        }

    distances = np.max(np.abs(archive - candidate), axis=1)
    nearest_index = int(np.argmin(distances))
    inside = distances <= epsilon

    return {
        "nearest_index": nearest_index,
        "nearest_distance": float(distances[nearest_index]),
        "neighbor_count": int(np.count_nonzero(inside)),
        "familiar": bool(np.any(inside)),
    }
```

This teaching version assumes compatible array shapes and a non-negative epsilon. A production version should validate shapes and finite values.

#table(
  columns: (1.1fr, 2.4fr),
  [*Returned field*], [*Interpretation*],
  [`nearest_index`], [Index of the closest archived vector under Chebyshev distance.],
  [`nearest_distance`], [Its distance from the candidate.],
  [`neighbor_count`], [Number of archived vectors inside or on the candidate’s cube.],
  [`familiar`], [Whether at least one archived vector is inside or on the cube.],
)

A nearest point always exists for a finite nonempty archive. Familiarity requires an additional threshold. For a nonempty archive, `familiar` is equivalent to `nearest_distance <= epsilon`.

== Numerical example

```text
candidate = [0.50, 0.45]
epsilon   = 0.15

archive[0] = [0.25, 0.30] -> distance 0.25 -> outside
archive[1] = [0.42, 0.36] -> distance 0.09 -> inside
archive[2] = [0.56, 0.52] -> distance 0.07 -> inside
archive[3] = [0.66, 0.43] -> distance 0.16 -> outside
archive[4] = [0.78, 0.76] -> distance 0.31 -> outside

nearest_index = 2
nearest_distance approximately 0.07
neighbor_count = 2
familiar = True
```

== Detection is not a decision policy

Finding a familiar candidate does not automatically justify rejecting it. A familiar candidate can still improve the objective, especially during useful local refinement.

Our first experiment should be observation-only:

```text
Generate candidate
    -> query previous archive
    -> evaluate objective normally
    -> record familiarity and improvement
    -> update best value
    -> insert evaluated candidate into archive
```

Always query before inserting the candidate; otherwise it matches itself at distance zero. Generated but unevaluated candidates should be distinguished from evaluated history.

For an exact duplicate under an unchanged deterministic objective, a stored value can be reused. Near duplicates do not generally have identical fitness. Noisy objectives may require reevaluation even at the same vector.

= Prototypes and k-means

== Why learn prototypes?

An archive can contain many vectors. A smaller collection of K representatives offers a compressed description:

```text
Archive:    N vectors, each with d coordinates
Prototypes: K vectors, each with d coordinates
Usually:    K << N
```

Compression loses information. A prototype is not necessarily an evaluated solution and need not lie in a densely sampled location.

== K-means mechanics

Standard k-means alternates between two operations:

+ *Assignment:* assign each archived solution to the nearest prototype using squared Euclidean distance.
+ *Update:* replace each prototype with the arithmetic mean of its assigned solutions.

```text
labels[n] = argmin_i sum_j (archive[n,j] - centers[i,j])**2
centers[i] = mean of archive vectors assigned to i
```

Its objective, inertia, is the sum of squared distances from samples to assigned centers. Initialization matters; a single run is a teaching example, not a sufficient experimental protocol.

The mean update is tied to the squared-Euclidean objective. Replacing the assignment distance with Chebyshev distance while retaining the mean update is not automatically a valid optimizer for a corresponding maximum-norm objective.

== The empty-center example

Four evaluated points were placed at:

```text
[0.35, 0.35], [0.35, 0.65],
[0.65, 0.35], [0.65, 0.65]
```

With K = 1, their mean is `[0.50, 0.50]`. A candidate at that mean with epsilon = 0.10 has:

- No actual archived point inside its cube.
- One prototype inside its cube.

The direct and compressed queries disagree. A prototype is a representative, not evidence that its exact location was evaluated. This caveat also applies to SOM prototypes.

= SOM: structure and one learning step

== What a SOM adds

K-means learns a collection of representatives. A SOM associates its representatives with a fixed grid and couples learning through that grid’s neighborhood relationships.

The goal is to encourage nearby neurons to represent similar inputs. It does not guarantee exact preservation of distances or perfect topological organization.

== Two spaces

#table(
  columns: (1fr, 1.6fr, 1.4fr),
  [*Quantity*], [*Meaning*], [*During training*],
  [Grid position r_i], [Neuron’s fixed address, usually in a 2D lattice.], [Does not move.],
  [Prototype w_i], [Representative vector in the original d-dimensional solution space.], [Changes through learning.],
  [Input x], [Example solution presented to the map.], [Used to calculate a learning update.],
)

For a 4-by-4 map and 30-dimensional solutions, there are 16 neurons, 16 fixed grid addresses, and 16 prototype vectors of length 30. The grid is not a literal two-dimensional slice of the decision space.

== Step 1: select the best matching unit

```text
c = argmin_i ||x - w_i||_2**2
```

The winning neuron, c, is called the best matching unit (BMU). Matching uses prototype coordinates in solution space. A BMU exists even if every prototype is far away, so winning does not establish familiarity.

== Step 2: compute neighborhood influence

```text
h[c,i] = exp(-||r_i - r_c||_2**2 / (2 * sigma**2))
```

Influence now uses distances between fixed grid addresses. Sigma is a width measured in grid units. The winner has influence 1; influence decreases with grid distance. A Gaussian has no exact finite-distance cutoff in mathematical arithmetic.

For a central winner on a 3-by-3 grid and sigma = 1:

```text
0.368   0.607   0.368
0.607   1.000   0.607
0.368   0.607   0.368
```

These are learning coefficients, not prototype positions and not objective values.

== Step 3: update prototype vectors

```text
w_i_new = w_i + alpha * h[c,i] * (x - w_i)
```

Alpha controls the overall learning rate. With alpha between 0 and 1 and Gaussian influence between 0 and 1, each prototype moves partway toward the input, or stays there if it already equals the input.

Example:

```text
w_i = [0.20, 0.40]
x   = [0.80, 0.60]
alpha = 0.5
h[c,i] = 0.6

Effective rate = 0.3
w_i_new = [0.38, 0.46]
```

The winner has the largest influence coefficient, but not necessarily the longest movement arrow. Movement also depends on the original distance to the sample.

== Minimal NumPy learning kernel

```python
# weights: (K, d); grid: (K, 2); x: (d,)
bmu = np.argmin(np.sum((weights - x)**2, axis=1))

grid_d2 = np.sum((grid - grid[bmu])**2, axis=1)
influence = np.exp(-grid_d2 / (2 * sigma**2))

weights = weights + (
    alpha * influence[:, None] * (x - weights)
)
```

This implements one update, not a complete validated training procedure.

== Do not confuse the two neighborhoods

#table(
  columns: (1.2fr, 1fr, 1.7fr),
  [*Neighborhood*], [*Space*], [*Purpose*],
  [Gaussian around the BMU], [Fixed neuron grid], [Distribute learning influence between neurons.],
  [Cube around a candidate], [Decision space], [Measure proximity to archived vectors or prototypes.],
)

Choosing cubes for familiarity does not require cubes for the SOM’s grid-learning neighborhood.

= Visualizations developed so far

All current visualization code uses Plotly. The examples were designed to isolate one idea at a time:

+ *Cube archive query:* candidate, cube boundary, inside/outside points, nearest point, and returned fields.
+ *Archive compression:* many archive vectors versus a few prototypes.
+ *K-means assignment:* lines from vectors to their nearest center.
+ *K-means learning:* separate assignment and center-update states using a slider.
+ *Choice of K:* different compression resolutions for the same archive.
+ *Archive versus prototypes:* side-by-side familiarity queries, including the empty-center counterexample.
+ *Two SOM spaces:* fixed 2D neuron positions and stored 3D prototypes.
+ *BMU selection:* candidate, prototype distances, and the winning neuron.
+ *Grid influence:* a heatmap and Gaussian curve controlled by sigma.
+ *One prototype update:* fixed grid and moving prototypes, with alpha and sigma varied independently.

In the one-update animation, slider progress interpolates one fixed update. It does not represent successive training steps or repeated application of that update.

= What remains to be done

== Immediate next step: train a complete SOM

+ Present many samples, choosing a documented sampling order.
+ Repeat winner selection, grid influence, and prototype update.
+ Define learning-rate and neighborhood-width schedules.
+ Save checkpoints for Plotly visualization of learning.
+ Start with synthetic 2D data, then use actual ES archives.

We must verify the single-step computations before interpreting the full map.

== Diagnose the representation

- Quantization error: average distance from samples to their winning prototypes.
- Topographic error: frequency with which the first and second winning units are not adjacent under an explicitly chosen grid adjacency rule.
- Hit map: number of samples assigned to each neuron.
- Inspect empty or heavily occupied neurons and map distortion.
- Study initialization, grid size, training duration, and random-seed sensitivity.

A good representation score does not by itself establish better optimization performance.

== Add search-history statistics

Decide which solutions train the map and how to maintain visits, distances, and regional objective information. If prototypes move, old visit counts may no longer describe the same regions. Options to investigate include frozen-map windows or reassignment of archived solutions after retraining.

Avoid treating a shared BMU, a dense region, and a basin of attraction as equivalent concepts.

== Integrate observation-only with ES

```text
Generate offspring
    -> query existing SOM/history
    -> log geometric information
    -> evaluate objective
    -> measure improvement
    -> update archive and history under a documented schedule
```

Examine whether familiarity contains useful predictive information. For example, compare improvement frequency for familiar and unfamiliar candidates, while recognizing that descriptive association alone does not prove that rejecting candidates would help.

== Test one intervention policy

Possible policies include novelty-aware selection, bounded regeneration, or history-dependent mutation. Test one intervention at a time. If regeneration is used, include a retry limit so it cannot loop indefinitely.

Record generated proposals separately from objective evaluations. Producing more rejected proposals is not the same as acquiring more objective information.

== Benchmark the research hypothesis

Compare:

+ Unmodified ES.
+ ES with direct archive-based familiarity.
+ ES with k-means-based regional information.
+ ES with SOM-based regional information.

Keep the feedback policy as similar as possible when comparing representations. Report objective evaluations and wall-clock time separately, including representation-maintenance costs.

Use multiple seeds, dimensions, and landscape types. Include rotated instances to investigate coordinate dependence. Define a tuning protocol and evaluate on problems not used to select all settings.

Track best value at a fixed budget, evaluations to targets, success rate, variability, rejection counts, and computational overhead.

= Current checkpoint

#block(fill: rgb("edf3f9"), inset: 12pt, width: 100%)[
  *Understood and illustrated:* direct cube queries, prototype compression, k-means, the two SOM spaces, BMU selection, Gaussian grid influence, and one prototype update.

  *Next task:* implement and visualize repeated SOM training on a small synthetic dataset.

  *Not established yet:* that SOM-based familiarity predicts redundancy or improves ES evaluation efficiency.
]

= Reading pointers

These notes summarize our learning discussion and proposed experimental design; they are not a completed literature review.

- Kohonen, T. (1990), “The Self-Organizing Map,” Proceedings of the IEEE, 78(9), 1464–1480. Foundational SOM reference.
- Scikit-learn documentation, “Clustering” and “KMeans.” Reference for standard k-means behavior and initialization.
- COCO documentation, “Performance Assessment.” Reference for objective-evaluation-based optimization benchmarking.
