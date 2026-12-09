"""Plots for the dimension x grid sweep (E08)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def _matrix(summary, column):
    dimensions = sorted(summary["dimension"].unique())
    grids = (summary[["neurons", "grid"]].drop_duplicates()
             .sort_values("neurons")["grid"].tolist())
    z = np.full((len(dimensions), len(grids)), np.nan)
    for i, d in enumerate(dimensions):
        for j, g in enumerate(grids):
            hit = summary[(summary["dimension"] == d) & (summary["grid"] == g)]
            if len(hit):
                z[i, j] = float(hit[column].iloc[0])
    return z, [f"d = {d}" for d in dimensions], grids


def plot_sweep_heatmaps(summary):
    """Heatmaps over dimension (rows) and SOM grid (columns)."""
    panels = [
        ("fixed_largest_share", "Fixed SOM: largest region share", ".0%", 0, 1),
        ("window_largest_share", "Retrained SOM: largest share in window", ".0%", 0, 1),
        ("retrained_agreement_global", "Retrained SOM: agreement with global", ".0%", 0, 1),
        ("evidence_coverage", "Retrained SOM: candidates with enough evidence", ".0%", 0, 1),
    ]
    fig = make_subplots(rows=2, cols=2, subplot_titles=[p[1] for p in panels],
                        horizontal_spacing=0.14, vertical_spacing=0.18)

    for k, (column, _, fmt, lo, hi) in enumerate(panels):
        z, ylabels, xlabels = _matrix(summary, column)
        fig.add_trace(
            go.Heatmap(z=z, x=xlabels, y=ylabels, zmin=lo, zmax=hi,
                       colorscale="Viridis", showscale=(k == 0),
                       text=np.round(z, 2), texttemplate="%{text:.0%}",
                       hovertemplate="%{y}, grid %{x}: %{z:.1%}<extra></extra>"),
            row=k // 2 + 1, col=k % 2 + 1)

    fig.update_layout(title="E08: regional structure by dimension and SOM grid",
                      template="plotly_white", width=1100, height=800)
    return fig


def plot_improving_flagged(summary):
    """Mean improving candidates flagged: retrained SOM against global rule."""
    labels = [f"d={d}, {g}" for d, g in zip(summary["dimension"], summary["grid"])]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=summary["global_improving_flagged"],
                         name="Global rule", marker_color="black"))
    fig.add_trace(go.Bar(x=labels, y=summary["retrained_improving_flagged"],
                         name="Retrained SOM", marker_color="seagreen"))
    fig.update_layout(
        title="Improving candidates flagged (mean over seeds)",
        yaxis_title="Improving candidates flagged", barmode="group",
        template="plotly_white", width=1100, height=500,
        legend=dict(orientation="h", y=-0.3))
    return fig
