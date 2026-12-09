from pathlib import Path


def find_root(start=None):
    start = Path.cwd() if start is None else Path(start)
    for path in [start, *start.parents]:
        if (path / "pyproject.toml").exists():
            return path
    raise FileNotFoundError("pyproject.toml not found above " + str(start))


try:
    ROOT = find_root()
except FileNotFoundError:
    ROOT = Path.cwd()

FIGURES = ROOT / "reports" / "figures"
RESULTS = ROOT / "results"


def save_figure(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    if hasattr(fig, "write_html"):
        path = FIGURES / f"{name}.html"
        fig.write_html(path, include_plotlyjs="cdn")
    else:
        path = FIGURES / f"{name}.png"
        fig.savefig(path, dpi=150, bbox_inches="tight")
    return path


def save_table(frame, experiment, name):
    folder = RESULTS / experiment
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.csv"
    frame.to_csv(path)
    return path