// ============================================================
// SESSION 1 — OPTIMIZATION & BENCHMARK FUNCTIONS
// ============================================================

// -------------------- Configuration --------------------------

#let sheet-title = "Optimization & Benchmark Functions"
#let sheet-subtitle = "Session 1 — Foundations, landscapes & NumPy"
#let sheet-author = "Thomas Rychlewski"
#let sheet-date = "November 2026"

#let accent = rgb("#2457A7")
#let ink = rgb("#172033")
#let muted = rgb("#64748B")
#let border = rgb("#D8E0EB")
#let light-bg = rgb("#F2F6FC")
#let warning-bg = rgb("#FFF8E8")
#let warning-accent = rgb("#A66A00")

// -------------------- Page & typography ----------------------

#set document(
  title: sheet-title,
  author: sheet-author,
)

#set page(
  paper: "a4",
  margin: (
    top: 13mm,
    bottom: 15mm,
    left: 13mm,
    right: 13mm,
  ),
  footer: context [
    #set text(size: 8pt, fill: muted)
    #sheet-author
    #h(1fr)
    #sheet-date
    #h(1fr)
    #counter(page).display("1")
  ],
)

#set text(
  font: "Libertinus Serif",
  size: 9pt,
  fill: ink,
  lang: "en",
)

#set par(
  justify: false,
  leading: 0.45em,
  spacing: 0.6em,
)

#set list(
  indent: 1em,
  body-indent: 0.4em,
  spacing: 0.3em,
)

#set enum(
  indent: 1.2em,
  body-indent: 0.4em,
  spacing: 0.3em,
)

#set heading(numbering: none)

#show heading.where(level: 1): it => block(
  width: 100%,
  above: 1em,
  below: 0.5em,
  breakable: false,
)[
  #text(size: 11pt, weight: "bold", fill: accent)[
    #it.body
  ]
  #v(0.2em)
  #line(length: 100%, stroke: 0.5pt + border)
]

#show heading.where(level: 2): it => block(
  above: 0.7em,
  below: 0.3em,
  breakable: false,
)[
  #text(size: 9.5pt, weight: "bold")[#it.body]
]

#show raw: set text(
  font: "DejaVu Sans Mono",
  size: 7.3pt,
)

#show raw.where(block: true): it => block(
  width: 100%,
  fill: light-bg,
  stroke: 0.4pt + border,
  radius: 3pt,
  inset: 7pt,
  above: 0.6em,
  below: 0.6em,
)[
  #it
]

// -------------------- Reusable components --------------------

#let card(title, body, tint: light-bg, color: accent) = block(
  width: 100%,
  fill: tint,
  stroke: 0.5pt + color,
  radius: 3pt,
  inset: 8pt,
  above: 0.6em,
  below: 0.6em,
  breakable: false,
)[
  #text(weight: "bold", fill: color)[#title]
  #v(0.35em)
  #body
]

#let formula(title, body) = card(title, body)

#let caution(body) = card(
  "Watch out",
  body,
  tint: warning-bg,
  color: warning-accent,
)

#let term(name, description) = block(
  above: 0.25em,
  below: 0.25em,
)[
  #text(weight: "bold")[#name:] #description
]

#let comparison(headers, ..cells) = {
  set text(size: 8pt)

  table(
    columns: headers.len(),
    inset: 5pt,
    align: left + top,
    stroke: 0.4pt + border,
    table.header(
      ..headers.map(
        label => table.cell(
          fill: light-bg,
          text(weight: "bold", fill: accent, label),
        )
      )
    ),
    ..cells.pos(),
  )
}

// -------------------- Full-width header ----------------------

#align(center)[
  #text(
    size: 21pt,
    weight: "bold",
    fill: accent,
  )[#sheet-title]

  #v(0.3em)
  #text(size: 10pt, fill: muted)[#sheet-subtitle]
]

#v(0.6em)
#line(length: 100%, stroke: 1pt + accent)
#v(0.5em)

// ============================================================
// CONTENT
// ============================================================

#columns(2, gutter: 9mm)[

  = 1. Why benchmark functions?

  #card("The central idea")[
    The function defines the challenge.
    The optimizer is the method being tested.

    Different functions create different search
    landscapes, revealing different strengths
    and weaknesses.
  ]

  A benchmark is a controlled replacement for a real
  objective such as prediction error, energy usage,
  or production cost.

  We know its optimum, so we can measure how well
  an algorithm searches.

  == The optimization loop

  + The optimizer proposes a candidate $bold(x)$.
  + The function returns its score $f(bold(x))$.
  + The optimizer uses the available information.
  + It proposes more candidates.
  + The process stops when the budget is exhausted.

  #caution[
    We know the answer to assess the optimizer.
    The optimizer must discover good candidates
    through its search procedure, not by being
    given the known optimum.
  ]

  = 2. Mathematical formulation

  #formula("Single-objective minimization")[
    $
      bold(x)^* in
      op("arg min")_(bold(x) in Omega)
      f(bold(x))
    $

    $
      bold(x) = (x_1, dots, x_d)
      quad
      f: Omega -> RR
    $
  ]

  #comparison(
    ([Symbol], [Meaning]),
    [$bold(x)$], [One candidate solution],
    [$d$], [Number of decision variables],
    [$Omega$], [Feasible search space],
    [$f(bold(x))$], [Objective value to minimize],
    [$bold(x)^*$], [Globally optimal candidate],
    [$f^*$], [Optimal objective value],
  )

  == Example

  For Sphere:

  $
    bold(x) = (1, -2, 3)
  $

  $
    f(bold(x)) = 1^2 + (-2)^2 + 3^2 = 14
  $

  Three decision variables, one scalar objective.

  = 3. Essential vocabulary

  #term(
    [Global minimum],
    [A point whose objective value is no greater
    than that of any feasible point.],
  )

  #term(
    [Local minimum],
    [A point whose value is no greater than that
    of nearby feasible points.],
  )

  #term(
    [Unimodal / multimodal],
    [A landscape with one minimum basin /
    multiple local minima, in this benchmark context.],
  )

  #term(
    [Exploration],
    [Searching different regions of the space.],
  )

  #term(
    [Exploitation],
    [Refining candidates in a promising region.],
  )

  #term(
    [Function evaluation],
    [Computing the objective for one candidate.],
  )

  #term(
    [Iteration / generation],
    [One algorithmic cycle, which can include
    several function evaluations.],
  )

  = 4. Optimizers versus benchmarks

  #comparison(
    ([Role], [Examples]),
    [Search algorithm],
    [Random search, ES, GA, PSO],
    [Test problem],
    [Sphere, Rastrigin, Griewank, Ackley],
    [Ranking method],
    [TOPSIS],
    [Representation method],
    [SOM],
  )

  In our preparation plan:
  - Compare random search, ES, GA, and PSO on
    continuous benchmark functions.
  - Study ACO separately on a small graph problem.
  - Study TOPSIS and SOM as additional mechanisms,
    not standalone optimizers in these first tests.

  = 5. Benchmark overview

  For all four standard versions presented here:

  $
    bold(x)^* = bold(0)
    quad "and" quad
    f^* = 0
  $

  #comparison(
    ([Function], [Landscape / purpose]),
    [Sphere],
    [One smooth bowl; basic correctness check.],
    [Rastrigin],
    [Regular local minima; multimodal search.],
    [Griewank],
    [Many minima and coupled variables.],
    [Ackley],
    [Flat outer region, ripples, central basin.],
  )

  The bounds below are conventional benchmark
  domains. Record the exact bounds used in every
  experiment.

  = 6. Sphere — De Jong F1

  #formula("Definition")[
    $
      f(bold(x)) = sum_(i=1)^d x_i^2
    $

    $
      x_i in [-5.12, 5.12]
    $
  ]

  - Smooth, convex, and unimodal.
  - All squared terms are nonnegative.
  - The origin gives the global minimum.
  - Useful for checking a basic implementation.

  #caution[
    Success on Sphere does not establish that
    an optimizer handles multiple local minima.
    “De Jong” names several functions;
    here we mean F1, not F5.
  ]

  = 7. Rastrigin

  #formula("Definition")[
    $
      f(bold(x)) =
      10d + sum_(i=1)^d (
        x_i^2 - 10 cos(2 pi x_i)
      )
    $

    $
      x_i in [-5.12, 5.12]
    $
  ]

  - Quadratic growth with periodic oscillations.
  - Many regularly distributed local minima.
  - Useful for observing premature concentration
    around a suboptimal region.

  At the origin, each cosine is $1$:

  $
    f(bold(0)) = 10d - 10d = 0
  $

  = 8. Griewank

  #formula("Definition")[
    $
      f(bold(x)) =
      1 + sum_(i=1)^d frac(x_i^2, 4000)
      - product_(i=1)^d cos(
        frac(x_i, sqrt(i))
      )
    $

    $
      x_i in [-600, 600]
    $
  ]

  - Many widespread local minima.
  - The product term couples the coordinates.
  - Inspect both the full landscape and a zoomed
    region to see its structure.

  #caution[
    The index in $sqrt(i)$ starts at $1$.
    NumPy array indices start at $0$, so create
    the mathematical indices explicitly.
  ]

  = 9. Ackley

  #formula("Definition")[
    $
      f(bold(x)) =
      -20 exp(
        -0.2 sqrt(
          frac(1, d) sum_(i=1)^d x_i^2
        )
      )
    $

    $
      - exp(
        frac(1, d) sum_(i=1)^d cos(2 pi x_i)
      ) + 20 + e
    $

    $
      x_i in [-32.768, 32.768]
    $
  ]

  - Relatively flat outer region.
  - Central basin with many local minima.
  - Standard parameters:
    $a = 20$, $b = 0.2$, $c = 2 pi$.

  = 10. NumPy implementations

  Convention:
  - Input: one non-empty array of shape `(d,)`.
  - Output: one scalar.
  - Bounds are managed separately.

  ```python
  import numpy as np

  def as_vector(x):
      x = np.asarray(x, dtype=float)
      if x.ndim != 1 or x.size == 0:
          raise ValueError(
              "Expected a non-empty 1D vector."
          )
      return x

  def sphere(x):
      x = as_vector(x)
      return float(np.sum(x**2))

  def rastrigin(x):
      x = as_vector(x)
      return float(
          10 * x.size
          + np.sum(
              x**2
              - 10 * np.cos(2 * np.pi * x)
          )
      )
  ```

  ```python
  def griewank(x):
      x = as_vector(x)
      i = np.arange(1, x.size + 1)
      return float(
          1 + np.sum(x**2) / 4000
          - np.prod(np.cos(x / np.sqrt(i)))
      )

  def ackley(x):
      x = as_vector(x)
      return float(
          -20 * np.exp(
              -0.2 * np.sqrt(np.mean(x**2))
          )
          - np.exp(
              np.mean(np.cos(2 * np.pi * x))
          )
          + 20 + np.e
      )
  ```

  = 11. Correctness tests

  Check a manually computed value, then check
  the known optimum in several dimensions.

  ```python
  assert np.isclose(
      sphere([1, -2, 3]), 14.0
  )

  functions = [
      sphere,
      rastrigin,
      griewank,
      ackley,
  ]

  for f in functions:
      for d in (2, 10, 30):
          value = f(np.zeros(d))
          assert np.isclose(
              value, 0.0, atol=1e-10
          )

  print("All tests passed.")
  ```

  #caution[
    Use a numerical tolerance rather than exact
    equality for floating-point checks.
    Passing the optimum test alone does not prove
    that the entire implementation is correct.
  ]

  = 12. Visualize a 2D landscape

  For $d = 2$:
  - Horizontal coordinate: $x_1$.
  - Vertical coordinate: $x_2$.
  - Color: objective value $f(x_1, x_2)$.

  ```python
  import matplotlib.pyplot as plt

  axis = np.linspace(-5.12, 5.12, 150)
  X, Y = np.meshgrid(axis, axis)

  Z = np.array([
      rastrigin([x, y])
      for x, y in zip(
          X.ravel(), Y.ravel()
      )
  ]).reshape(X.shape)

  fig, ax = plt.subplots(figsize=(6, 5))
  plot = ax.contourf(
      X, Y, Z,
      levels=40,
      cmap="viridis",
  )

  ax.scatter(
      0, 0, color="red", marker="x"
  )
  ax.set(
      xlabel="x1",
      ylabel="x2",
      title="Rastrigin — 2D",
  )
  fig.colorbar(
      plot, ax=ax, label="Objective"
  )
  plt.show()
  ```

  A 2D plot illustrates the landscape, but later
  experiments should also test higher dimensions.

  = 13. Fair experiment checklist

  Record these settings before comparing methods:

  #comparison(
    ([Setting], [What to record]),
    [Problem],
    [Exact function and formula],
    [Dimension],
    [Number of decision variables],
    [Bounds],
    [Allowed interval per variable],
    [Budget],
    [Total objective evaluations],
    [Randomness],
    [Seeds and independent runs],
    [Parameters],
    [Population size, mutation, etc.],
    [Boundary handling],
    [Policy for out-of-bounds candidates],
    [Results],
    [Best score, history, runtime],
  )

  #card("Suggested comparison rule")[
    Give algorithms the same objective-evaluation
    budget, not merely the same iteration count.

    Count initialization evaluations as well.
  ]

  == Best-so-far history

  After $t$ evaluated candidates:

  $
    b_t = min_(1 <= k <= t) f(bold(x)_k)
  $

  For minimization, this history should never
  increase. Plot it against evaluation count.

  Because these benchmarks have $f^* = 0$,
  the objective gap $b_t - f^*$ is simply $b_t$.

  = 14. Common mistakes

  - *Dimension ≠ number of objectives:* a
    30-dimensional candidate still returns one
    scalar here.
  - *Candidate ≠ score:* $bold(x)$ is a vector;
    $f(bold(x))$ is a scalar.
  - *Iteration ≠ evaluation:* one generation can
    evaluate many candidates.
  - *One run ≠ reliable conclusion:* repeat
    stochastic experiments.
  - *One benchmark ≠ universal evidence:* test
    different landscapes.
  - *Raw scores across functions:* a score on one
    function is not directly equivalent to the
    same score on another.

  = 15. Self-check

  + What does an objective function receive
    and return?
  + How does a local minimum differ from a
    global minimum?
  + Why use functions with known optima?
  + Why is Sphere insufficient on its own?
  + Why compare evaluation budgets?
  + What changes when $d$ grows from $2$ to $30$?

  #card("Quick answers")[
    A candidate vector goes in; a scalar score
    comes out.

    Known optima make assessment possible.
    Different landscapes test different behavior.

    Increasing dimension adds decision variables,
    not objectives.
  ]

  = 16. Session deliverables

  - Four benchmark implementations.
  - Tests at known optima.
  - One manually verified nonzero input.
  - 2D contour plots.
  - Evaluations in dimensions 10 and 30.
  - A short explanation of why the landscapes
    differ.

  Next step: use random search on Sphere, then
  replace it with an evolution strategy, GA,
  and PSO while keeping the problem fixed.

  = Sources

  #text(size: 7.5pt, fill: muted)[
    Simon Fraser University,
    _Virtual Library of Simulation Experiments:
    Optimization Test Problems_.

    #link(
      "https://www.sfu.ca/~ssurjano/spheref.html"
    )[Sphere]
    ·
    #link(
      "https://www.sfu.ca/~ssurjano/rastr.html"
    )[Rastrigin]
    ·
    #link(
      "https://www.sfu.ca/~ssurjano/griewank.html"
    )[Griewank]
    ·
    #link(
      "https://www.sfu.ca/~ssurjano/ackley.html"
    )[Ackley]

    #v(0.4em)

    #link(
      "http://www.geatbx.com/docu/fcnindex-01.html"
    )[GEATbx — Example Functions]
  ]
]