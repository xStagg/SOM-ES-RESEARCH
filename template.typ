// ============================================================
// CONFIGURATION — edit these values for each cheatsheet
// ============================================================

#let sheet-title = "Optimization Fundamentals"
#let sheet-subtitle = "Session 1 — Concepts, benchmarks & implementation"
#let sheet-author = "Thomas Rychlewski"
#let sheet-date = "November 2026"

#let accent = rgb("#2457A7")
#let ink = rgb("#172033")
#let muted = rgb("#64748B")
#let border = rgb("#D8E0EB")
#let light-bg = rgb("#F2F6FC")
#let warning-bg = rgb("#FFF8E8")
#let warning-accent = rgb("#A66A00")


// ============================================================
// PAGE & TYPOGRAPHY
// ============================================================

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
  #text(size: 9.5pt, weight: "bold", fill: ink)[
    #it.body
  ]
]

#show raw: set text(
  font: "DejaVu Sans Mono",
  size: 7.5pt,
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


// ============================================================
// REUSABLE COMPONENTS
// ============================================================

// General-purpose information box.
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

// Highlight an important equation.
#let formula(title, body) = card(title, body)

// Highlight a common mistake or limitation.
#let caution(body) = card(
  "Watch out",
  body,
  tint: warning-bg,
  color: warning-accent,
)

// Compact vocabulary entry.
#let term(name, description) = block(
  above: 0.25em,
  below: 0.25em,
)[
  #text(weight: "bold")[#name:] #description
]

// Compact comparison table.
// Provide cells in row order after the header.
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


// ============================================================
// FULL-WIDTH HEADER
// ============================================================

#align(center)[
  #text(
    size: 22pt,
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
// CHEATSHEET CONTENT — replace the examples below
// ============================================================

#columns(2, gutter: 9mm)[

  = 1. Big picture

  #card("Core idea")[
    Explain the topic in two or three sentences.

    State what problem it solves, what its inputs are,
    and what it produces.
  ]

  == Problem statement

  Find a candidate vector that minimizes an objective:

  #formula("Optimization problem")[
    $
      bold(x)^* in
      op("arg min")_(bold(x) in Omega)
      f(bold(x))
    $
  ]

  = 2. Essential vocabulary

  #term(
    [Candidate],
    [One possible solution, represented by a vector.],
  )

  #term(
    [Objective],
    [The score used to evaluate a candidate.],
  )

  #term(
    [Dimension],
    [The number of decision variables.],
  )

  #term(
    [Search space],
    [The set of allowed candidate solutions.],
  )

  = 3. Notation

  #comparison(
    ([Symbol], [Meaning]),
    [$bold(x)$], [Candidate vector],
    [$d$], [Number of variables],
    [$Omega$], [Feasible search space],
    [$f(bold(x))$], [Objective value],
    [$bold(x)^*$], [Optimal candidate],
  )

  = 4. Key formula

  #formula("Sphere function")[
    $
      f(bold(x)) = sum_(i=1)^d x_i^2
    $

    At the origin:

    $
      f(bold(0)) = 0
    $
  ]

  == Interpretation

  - Input: a vector with $d$ components.
  - Output: one scalar.
  - Goal: minimize the output.

  = 5. Worked example

  Take:

  $
    bold(x) = (1, -2, 3)
  $

  Then:

  $
    f(bold(x))
      = 1^2 + (-2)^2 + 3^2
      = 14
  $

  There are three decision variables, but only one
  objective value.

  = 6. Method / algorithm

  + Initialize the candidate or population.
  + Evaluate the objective.
  + Generate or update candidates.
  + Keep useful information.
  + Repeat until the stopping condition is met.

  #caution[
    Define the stopping condition explicitly.
    An iteration count and an evaluation budget
    are not necessarily the same thing.
  ]

  = 7. Minimal implementation

  ```python
  import numpy as np

  def sphere(x):
      x = np.asarray(x, dtype=float)
      return float(np.sum(x**2))

  assert np.isclose(
      sphere([1, -2, 3]),
      14.0,
  )
  ```

  = 8. Comparison / variants

  #comparison(
    ([Method], [Main idea]),
    [Method A], [Describe its mechanism.],
    [Method B], [Describe the difference.],
    [Method C], [Describe its use case.],
  )

  = 9. Common mistakes

  #caution[
    Do not confuse a candidate solution
    $bold(x)$ with its objective value
    $f(bold(x))$.
  ]

  - Record assumptions and units.
  - Check shapes and dimensions.
  - Test a simple case before a complex one.
  - State any limitations.

  = 10. Self-check

  - Can I explain the idea without reading?
  - Can I interpret every symbol?
  - Can I solve a small example by hand?
  - Can I implement the basic version?
  - Can I identify a failure case?

  = Sources / further reading

  #text(size: 8pt, fill: muted)[
    - Lecture notes: title, section, page.
    - Documentation: relevant page or URL.
    - Paper: authors, title, year.
  ]
]