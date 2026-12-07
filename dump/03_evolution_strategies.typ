#set document(title: "Research Internship — Optimization Cheatsheets", author: "Research Internship")
#set page(paper: "a4", margin: (x: 17mm, y: 15mm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.55em)
#set heading(numbering: none)
#show heading.where(level: 1): set text(fill: rgb("174b67"), size: 19pt)
#show heading.where(level: 2): set text(fill: rgb("174b67"), size: 12pt)

= Session 3 — Evolution Strategies
_Focus: fixed-step and success-adaptive (1+1)-ES_

== One parent, one offspring
Initialize and evaluate a parent $bold(x)$. Generate one child:
$ bold(y) = bold(x) + sigma bold(z), quad bold(z) tilde.op cal(N)(bold(0), I). $
Repair bounds, evaluate $bold(y)$, and retain it if $f(bold(y)) < f(bold(x))$. Otherwise retain the parent. Our implementation uses strict improvement; equal-score proposals are rejected.

The next mutation starts from the retained parent, not from a rejected child. Count the initial evaluation: budget $B$ permits $B-1$ offspring evaluations.

== Selection notation
- $(1+1)$: select between one parent and one child.
- $(mu+lambda)$: select $mu$ survivors from parents and offspring; elitist.
- $(mu,lambda)$: select $mu$ survivors from offspring only; normally $lambda >= mu$.
Population variants were introduced conceptually, not implemented in this session.

== Why fixed sigma can plateau
Far from the optimum, a given mutation scale may produce useful improvements. Near the optimum, the same scale may be too large. A plateau means no accepted improvement in that interval, not that mutation stopped or that optimality was proved.

For Sphere, $f(bold(x)) = norm(bold(x))^2$: the score is squared distance to the origin.

== Multiplicative one-fifth success rule
For adaptation factor $a>1$:
$ sigma_(t+1) = cases(a sigma_t & "on success", a^(-1/4) sigma_t & "on failure"). $
We used $a=1.5$. One success and four failures cancel multiplicatively:
$ a (a^(-1/4))^4 = 1. $
Thus 20% successes give zero average change in log step size. More successes drive it up; fewer drive it down. This classical reference rate is not universally optimal.

Frequent successes suggest room for larger moves. Repeated failures reduce the proposal scale. This is success-based adaptation, not mutation of an inherited strategy parameter; do not conflate it with all forms of ES self-adaptation.

== Our Sphere experiments
$d=10$, bounds $[-5.12,5.12]$, budget 2,000, seed 42.

#table(columns: (1fr, 1fr, 2fr), inset: 5pt,
[Fixed sigma], [Approx. final score], [Observed behavior],
[0.02], [$9 times 10^(-4)$], [Slow early progress; best fixed-step precision],
[0.2], [$3.4 times 10^(-2)$], [Fast early progress; long plateau],
[2.0], [About 5], [Large jumps; poor final precision],
)

Adaptive runs with initial sigma values 0.02, 0.2, and 2.0 reached the $10^(-16)$ plotting floor around 1,300–1,450 evaluations. Actual scores below the floor were not reported; do not claim they equal the floor or exactly zero.

== Essential diagnostics
- Acceptance rate = accepted children / evaluated children, excluding initialization.
- Keep sigma history as well as best-score history when diagnosing adaptation.
- A lower sigma bound prevents numerical collapse, not search stagnation.
- Smaller mutation steps and escaping a suboptimal basin are different issues.
- For maximization, use `child_score > parent_score` and evaluate the initial parent honestly.
