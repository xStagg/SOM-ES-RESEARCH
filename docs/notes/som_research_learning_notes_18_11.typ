#set page(paper: "a4", margin: 18mm)
#set text(font: "Libertinus Serif", size: 10.5pt)
#set par(leading: 0.55em)
#set heading(numbering: none)
#set table(stroke: 0.4pt + rgb("dddddd"), inset: 7pt)
#let blue = rgb("315a80")
#let green = rgb("26735b")
#let orange = rgb("b66b20")
#let pale = rgb("f1f5f8")
#let card(body, color: blue) = block(width: 100%, inset: 10pt, radius: 5pt, fill: pale, stroke: 0.5pt + color, body)
#let node(body) = box(inset: 8pt, radius: 4pt, stroke: 0.6pt + blue, body)

#text(size: 24pt, weight: "bold")[SOM × Search History]
#text(fill: blue)[Research learning notes · 18 November 2026]

= Research question
#card[
Can a SOM help an evolutionary algorithm recognize repeated exploration and use its evaluation budget better?
]

#align(center)[
#node[Past solutions] $arrow.r$ #node[SOM summary] $arrow.r$ #node[Candidate query]

#text(size: 9pt)[Today: representation and familiarity. No ES integration. No rejected candidates.]
]

= 1 · What the SOM remembers
#grid(columns: (1fr, 1fr), gutter: 12pt,
  card[
    *Fixed grid*

    #align(center)[
    $circle.small — circle.small — circle.small$

    $circle.small — circle.small — circle.small$

    $circle.small — circle.small — circle.small$
    ]
    Neuron addresses + neighborhood.
  ],
  card[
    *Moving prototypes*

    #align(center)[
    $w_1 quad w_2 quad w_3$

    $arrow.b$

    Archived points → representatives
    ]
    Same dimension as the solutions.
  ],
)

Training: sample → Euclidean BMU → neighborhood update.

*Key distinction:* grid distance ≠ distance between solution vectors.

= 2 · Earlier representation checks
#table(
  columns: (2fr, 1fr),
  [Quantization error], [0.0271],
  [Four-neighbor topographic error], [32 / 300 = 10.7%],
  [Eight-neighbor topographic error], [2 / 300 = 0.67%],
)
#text(size: 9pt)[Earlier inspected run. Not necessarily the later self-contained notebook run.]

#align(center)[
32 violations = 30 diagonal pairs + 2 farther pairs
]

Inspected pairs: N9–N5 and N6–N14. Both: two columns + one row apart.

#card[
Low representation error ≠ reliable redundancy detection.

A good prototype summary need not preserve archive-neighbor boundaries.
]

= 3 · First familiarity rule
#grid(columns: (1fr, 1fr), gutter: 12pt,
  card[
    *Archive*

    Any actual past point inside the candidate's tolerance cube?
  ],
  card[
    *Original SOM rule*

    Euclidean BMU inside the cube *and* hit count greater than zero?
  ],
)

#align(center)[
Prototype ● ───── Archived point ○ ─── Candidate ★

#text(size: 9pt)[The candidate can be near the archived point, but far from its prototype.]
]

#pagebreak()

#text(size: 21pt, weight: "bold")[From prototypes to regions]

= 4 · Diagnose the misses
Fixed experiment: 300 archived points · 36 neurons · 2,000 uniform test candidates in $[0,1]^2$ · $epsilon = 0.08$.

#table(
  columns: (2fr, 1fr, 1fr),
  table.header([Reason for archive-only disagreement], [Count], [Share]),
  [BMU inside cube, but zero hits], [67], [16.1%],
  [Another occupied prototype passes], [12], [2.9%],
  [No occupied prototype passes], [338], [81.1%],
)

Main obstacle: *prototype coverage*, not BMU selection.

= 5 · New feature: regional radius
Each occupied neuron stores:
#align(center)[
#node[Prototype $w_j$] #h(4pt) #node[Hits $h_j$] #h(4pt) #node[Extent $r_j$]
]

Let $A_j$ be its assigned archived points. Use Chebyshev distance:
$ d_(infinity)(x,y) = max_k abs(x_k-y_k), quad
r_j = max_(a in A_j) d_(infinity)(a,w_j). $

#align(center)[
#box(inset: 9pt, stroke: 1pt + orange, radius: 3pt)[
  Expanded region: half-width $r_j + epsilon$

  #box(inset: 9pt, stroke: 1pt + blue, radius: 3pt)[
    Assigned points: half-width $r_j$

    #align(center)[○ #h(8pt) ● $w_j$ #h(8pt) ○]
  ]
]
]

Possibly familiar if *any occupied neuron* satisfies:
$ d_(infinity)(x,w_j) <= r_j + epsilon. $

Why no archive neighbors are missed:
$ d_(infinity)(x,w_j)
<= d_(infinity)(x,a) + d_(infinity)(a,w_j)
<= epsilon + r_j. $

#text(size: 9pt)[Requires current archive assignments and radii; allow numerical boundary tolerance.]

= 6 · Results: same candidates, same tolerance
#table(
  columns: (2fr, 1fr, 1fr),
  table.header([Against direct archive], [Original], [Regional]),
  [Both familiar], [504], [921],
  [Both unfamiliar], [1,068], [891],
  [Model only], [11], [188],
  [Archive only], [417], [0],
  [Precision / Recall], [97.9% / 54.7%], [83.0% / 100%],
  [Agreement], [78.6%], [90.6%],
)

#grid(columns: (1fr, 1fr), gutter: 12pt,
  card(color: green)[
    *Outside all regions: 891*

    Definitely no archive neighbor.
  ],
  card(color: orange)[
    *Inside regions: 1,109*

    921 confirmed + 188 extra.
  ],
)

= Takeaway → next session
*Radius = possible-neighbor filter, not an evaluation-skipping rule.*

Next: screen regions → check their assigned points → compare exact answers, archive checks, and runtime.

#text(size: 9pt)[Not established: speedup, safe evaluation savings, or benefit from SOM grid topology.]
