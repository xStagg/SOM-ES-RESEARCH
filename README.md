# SOM-ES-RESEARCH

Research internship project (AGH University, supervised by Prof. Aleksander Byrski).

## Research question

Can a Self-Organizing Map (SOM) representation of the explored search space help an evolutionary algorithm recognize repeated exploration and use its objective-evaluation budget more effectively?

The optimizer under study is a (1+1) Evolution Strategy (ES) on the 2D Rastrigin function (bounds [-5.12, 5.12]). How the SOM should influence the search is still open: rejection, exclusion and deferral rules are experimental hypotheses, not settled design choices. A pheromone-style evaporating memory with a bounded FIFO queue (suggested by the supervisor) is being tested.

## Status

See [docs/research_log.md](docs/research_log.md) for dated entries and the experiment register (E01-E08).

Current summary (development seeds only, 2D Rastrigin):

- A SOM-based regional stagnation rule flags many unproductive candidates, but a simple global control behaves almost the same.
- Retraining the SOM spreads the search across regions; the flag rate then depends strongly on the minimum-visit threshold.
- Pheromone-guided deferral with a FIFO queue can let a flagged candidate be evaluated later and still improve the search, but results across seeds are mixed and no consistent advantage over global or random-deferral controls has been shown.
- No evaluation savings have been demonstrated. Every method uses the same 2,000-evaluation budget.

## Repository layout

The repository is being reorganized. Current and target layout:

```text
README.md
docs/            research log, notes, meeting notes
notebooks/       experiment notebooks (numbered)
reports/figures/ figures
src/             shared code (planned)
configs/         one config per experiment (planned)
results/         run outputs (raw logs are git-ignored)
```

Notebooks currently in the repository root:

- `1st_prototype_experiment.ipynb`, `2nd_prototype_experiment.ipynb`: early prototypes
- `ES_SOM_PHEROMONE.ipynb`: audits and pheromone experiments
- `study.ipynb`: exploratory notebook

## Methodology rules

1. Pre-register each experiment: hypothesis, metrics, seeds, what counts as support.
2. Separate development seeds (0-9 and 42, already inspected) from untouched confirmation seeds.
3. Always include controls (global rule, random deferral).
4. Report mechanism metrics (deferral rate, waiting times, evidence coverage, forced vs cleared releases) next to outcome metrics.
5. Change one factor at a time; keep observation-only audits separate from active policies.
6. Keep negative and inconclusive results.

## Reproducing results

Each experiment should record its config, random seeds, code version and environment. Parameters belong in config files, not edited source. Clear notebook outputs before committing (for example with `nbstripout`).
