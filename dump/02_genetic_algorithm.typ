#set document(title: "Research Internship — Optimization Cheatsheets", author: "Research Internship")
#set page(paper: "a4", margin: (x: 17mm, y: 15mm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: none)
#show heading.where(level: 1): set text(fill: rgb("174b67"), size: 19pt)
#show heading.where(level: 2): set text(fill: rgb("174b67"), size: 12pt)

= Session 2 — Real-Valued Genetic Algorithm
_Session label follows our learning sequence: GA after benchmarks._

== Representation and search cycle
An individual is a real vector $bold(x) in [l,u]^d$; a population contains $N$ individuals. Our GA combines tournament selection, arithmetic crossover, Gaussian mutation, clipping, and elitism.

#block(fill: rgb("edf4f7"), inset: 9pt, width: 100%)[
Initialize → evaluate → preserve elites → select parents → crossover → mutate → repair bounds → evaluate new children → replace → record best.
]

== Operators
*Tournament selection.* Sample a small group of population members; choose the one with the lowest objective. Repeat to obtain parents. Tournament size controls selection pressure; larger tournaments generally favor stronger exploitation.

*Arithmetic crossover.* For parents $bold(p), bold(q)$ and $a in [0,1]$:
$ bold(c)_1 = a bold(p) + (1-a) bold(q), quad
bold(c)_2 = (1-a) bold(p) + a bold(q). $
With one scalar $a$, children lie on the segment joining the parents. Crossover alone cannot introduce points outside that segment.

*Gaussian mutation.* For selected coordinates:
$ c_j arrow.l c_j + sigma z_j, quad z_j tilde.op cal(N)(0,1). $
If coordinate-wise mutation is used, apply it only where a Bernoulli mask with probability $p_m$ is true. Mutation probability and mutation magnitude are different parameters.

*Boundary repair.* $c_j arrow.l min(u,max(l,c_j))$.

*Elitism.* Copy the best $E$ individuals unchanged into the next generation. Their stored scores can be reused for a deterministic objective. Elitism protects existing good solutions; it does not guarantee discovery of the global optimum.

== Budget and memory
If initialization evaluates $N$ individuals and each of $G$ updates evaluates $N-E$ new children:
$ B_("used") = N + G(N-E). $
This assumes no unnecessary reevaluation of unchanged elites and exactly $N-E$ new children per update. Count actual calls when implementation details differ.

Store the best vector using a copy. Separate the population's current scores from historical best-so-far values.

== Our experiments
- Early Sphere run: best score approximately $5.17 times 10^(-4)$ after 3,940 evaluations.
- Saved GA-versus-random-search comparison: *Ackley*, $d=10$, bounds $[-5.12,5.12]$, 7,840 evaluations per method.
- Saved scores: GA approximately $0.018965$; random search approximately $5.397265$.
- The saved plot originally said Sphere; that label was incorrect. The initial RNG state also needed resetting for the intended initialization comparison. These historical values are not a new corrected rerun or a multi-seed result.

== Interpretation and pitfalls
- Selection exploits existing quality; mutation supplies new variation; crossover recombines parents.
- A monotone best-so-far curve does not imply every child improves.
- Too little diversity can cause premature concentration. Elitism is not a substitute for exploration.
- Compare equal objective budgets, not equal generations.
- Real-valued GAs do not require binary encodings.

== Explain it without code
Be able to identify one individual, explain tournament selection, distinguish crossover from mutation, and explain why copying elites preserves the best score.
