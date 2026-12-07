#set document(title: "Research Internship — Optimization Cheatsheets", author: "Research Internship")
#set page(paper: "a4", margin: (x: 17mm, y: 15mm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: none)
#show heading.where(level: 1): set text(fill: rgb("174b67"), size: 19pt)
#show heading.where(level: 2): set text(fill: rgb("174b67"), size: 12pt)

= Session 4 — Particle Swarm Optimization
_Synchronous global-best PSO · continuous minimization_

== Particle state
For particle $i$: position $bold(x)_i$, velocity $bold(v)_i$, personal-best position $bold(p)_i$. The swarm shares global-best position $bold(g)$. Compare objective values, not coordinates, when updating memories.

== Update equations
$ bold(v)_i^(t+1) = w bold(v)_i^t
+ c_1 bold(r)_1 dot.o (bold(p)_i-bold(x)_i^t)
+ c_2 bold(r)_2 dot.o (bold(g)-bold(x)_i^t). $
$ bold(x)_i^(t+1) = bold(x)_i^t + bold(v)_i^(t+1). $
Here the circ symbol denotes *elementwise multiplication*, not a scalar circ product. Draw independent uniform random values in $[0,1)$ for every particle, coordinate, and update.

- $w$: inertia, retaining previous velocity.
- $c_1$: attraction to personal-best memory.
- $c_2$: attraction to global-best memory.
- Current positions may worsen; stored personal/global best values cannot worsen under strict minimization updates.

== Our implementation choices
+ Uniform initial positions; zero initial velocities.
+ Evaluate initial positions; copy them into personal-best memories.
+ Update all velocities using the same current global best.
+ Move all particles; clip bounds and zero velocity components that crossed a boundary.
+ Evaluate positions; update personal bests, then global best; record history.

For $N=20$ and $B=2000$: $20+99 times 20=2000$ evaluations. A full-swarm implementation leaves a remainder unused if it cannot afford another complete update.

== Parameter-removal experiment
Sphere, $d=10$, seed 42, 2,000 evaluations; baseline $w=0.7$, $c_1=c_2=1.5$.

#table(columns: (1fr, 1fr, 2fr), inset: 5pt,
[Configuration], [Final score], [Interpretation for this run],
[Baseline], [$3.488438 times 10^(-5)$], [Strong improvement],
[$c_1=0$], [$2.220960 times 10^(-5)$], [Social attraction and inertia still work],
[$c_2=0$], [40.97547], [Frozen under our initialization],
[$w=0$], [3.432087], [Movement without momentum; lower precision],
)

With $c_2=0$, both initial velocity and personal displacement are zero, so every particle stays still forever. This conclusion depends on zero initial velocities. Setting $w=0$ does not remove the attraction terms.

== Sphere versus Rastrigin
Same baseline configuration and budget:
- Sphere: initial 40.97547; final $3.488438 times 10^(-5)$.
- Rastrigin: initial 147.7423; final 10.76853.
Rastrigin's final vector had coordinates near nonzero integers as well as zero, consistent with low-scoring nonzero valleys. Neither a plateau nor the returned vector proves local optimality or swarm convergence.

== Debugging and interpretation
A repeated identical result after parameter changes can mean a parameter cell overwrote settings or the evaluation counter was not reset. Use the reusable function with an internal RNG and explicit parameters.

A best-so-far curve shows discoveries, not the swarm's diversity. Single-seed rankings do not establish general algorithm superiority.
