#set document(title: "Research Internship — Optimization Cheatsheets", author: "Research Internship")
#set page(paper: "a4", margin: (x: 17mm, y: 15mm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: none)
#show heading.where(level: 1): set text(fill: rgb("174b67"), size: 19pt)
#show heading.where(level: 2): set text(fill: rgb("174b67"), size: 12pt)

= Session 5 — ACO & Stigmergy
_Ant System on a symmetric Euclidean TSP · session in progress_

== Indirect coordination
Stigmergy: agents modify a shared environment, and these traces influence later agents. Here the shared memory is a pheromone matrix over edges. The stored best tour is for reporting; ants consult pheromones and distances, not that stored route directly.

Unlike our continuous optimizers, each ant constructs a permutation: visit each city once, then return to the start.

== Probabilistic construction
Distance $d_(i j)>0$ between distinct cities; visibility $eta_(i j)=1/d_(i j)$; pheromone $tau_(i j)$. For unvisited cities $U$:
$ P(i arrow.r j) = frac(tau_(i j)^alpha eta_(i j)^beta,
 sum_(k in U) tau_(i k)^alpha eta_(i k)^beta). $
Visited cities are excluded. Normalize nonnegative weights, then sample; do not simply select the largest probability. Positive weights with a positive sum are required.

$alpha$ controls learned pheromone influence; $beta$ controls heuristic distance influence. With equal pheromone, distances 2 and 4, and $alpha=beta=1$, probabilities are $2/3$ and $1/3$. Doubling pheromone on the longer edge makes them equal in this example.

== Tour length and pheromone update
For tour $(t_0,...,t_(n-1))$, close the cycle with $t_n=t_0$:
$ L = sum_(k=0)^(n-1) d_(t_k t_(k+1)). $
After every ant has constructed its tour, evaporate once and deposit:
$ tau_(i j) arrow.l (1-rho) tau_(i j) + sum_(a=1)^m Delta tau_(i j)^a. $
$ Delta tau_(i j)^a = cases(Q/L_a & "if ant a used the edge", 0 & "otherwise"). $
Our convention: $rho$ is the fraction evaporated, not the fraction retained. For symmetric distances, update both directions, including the closing edge. Shorter complete tours deposit more per edge. Evaporation does not guarantee avoidance of stagnation.

== NumPy geometry reminder
For `cities` with shape `(n, 2)`:
- `cities[:, None, :]`: shape `(n, 1, 2)`.
- `cities[None, :, :]`: shape `(1, n, 2)`.
- Their difference broadcasts to `(n, n, 2)`; entry `(i,j)` is `cities[i] - cities[j]`.
- A norm over the last axis gives the `(n,n)` distance matrix.
Set diagonal visibility to zero without dividing by zero. Our cities are distinct.

== Our experiment and exact verification
Cities: $(0,0)$, $(2,0)$, $(3,2)$, $(2,4)$, $(0,3)$, $(1,1.5)$.

- First sampled tour: 0 → 5 → 2 → 4 → 3 → 1 → 0; length 15.2627.
- Colony: 10 ants, 50 iterations; $alpha=1$, $beta=2$, $rho=0.3$, $Q=1$, seed 42; start city 0.
- 500 tour evaluations; best route: 0 → 1 → 2 → 3 → 4 → 5 → 0.
- Best length: approximately 12.313755208, equal to the exact optimum verified by enumerating all 120 fixed-start orderings.
- Symmetry gives 60 tours if reverse duplicates are removed. Repeated ACO evaluations need not be unique tours.

== Quality and limits
$ "gap (%)" = 100 frac(L_("ACO")-L_star,L_star). $
Use full-precision values. Here the gap is approximately zero. Exhaustive search is cheaper on this tiny instance; finding the optimum does not show that pheromone learning was necessary.

== Pending checkpoint
For $tau=1$, $rho=0.3$, $Q=1$, and two ants using the edge with tour lengths 10 and 20, compute the new pheromone. Then package ACO into a reusable function. These steps were not yet completed in our session.
