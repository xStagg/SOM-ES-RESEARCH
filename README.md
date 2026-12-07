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

The code was recently refactored from the notebooks into `src/`. Before new experiments, the refactor must reproduce earlier results (seed 42 baseline final best 0.011912; seed 42 SOM policy 0.032713).

## Repository layout

```text
README.md
pyproject.toml, uv.lock   uv-managed environment
docs/                     research log and notes
  research_log.md
  notes/                  Typst notes, PDFs, weekly notes
notebooks/                numbered experiment notebooks
  archive/                old exploratory notebooks
reports/figures/          figures
src/                      shared code
  config.py               default settings
  objectives.py           Rastrigin, bounds, normalization, reflection
  som.py                  SOM
  pheromone.py            evaporating evidence and flag rules
  es.py                   ES runner (baseline / som / global / random)
  metrics.py              run summaries and target attainment
tests/                    pytest tests
configs/                  one config per experiment (to be filled)
results/                  run outputs (raw logs are git-ignored)
```

Notebooks:

- `01_prototype_experiment.ipynb`, `02_prototype_experiment.ipynb`: early prototypes
- `03_ES_SOM_PHEROMONE.ipynb`: audits and pheromone experiments

## Setup

The project uses [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.

```bash
git clone https://github.com/xStagg/SOM-ES-RESEARCH.git
cd SOM-ES-RESEARCH
uv sync
uv run pytest
```

In VS Code, open a notebook and select the `.venv` interpreter as the kernel. From a notebook in `notebooks/`, make `src` importable with:

```python
import sys
sys.path.insert(0, "..")

from src.config import DEFAULT_CONFIG
from src.es import run_es
```

Enable output stripping once per clone so large notebook outputs are not committed:

```bash
uv run nbstripout --install
```

## Methodology rules

1. Pre-register each experiment: hypothesis, metrics, seeds, what counts as support.
2. Separate development seeds (0-9 and 42, already inspected) from untouched confirmation seeds.
3. Always include controls (global rule, random deferral).
4. Report mechanism metrics (deferral rate, waiting times, evidence coverage, forced vs cleared releases) next to outcome metrics.
5. Change one factor at a time; keep observation-only audits separate from active policies.
6. Keep negative and inconclusive results.

## Reproducing results

Each experiment should record its config, random seeds, code version and environment. Parameters belong in config files, not edited source. Commit `uv.lock` so the environment can be rebuilt exactly.
