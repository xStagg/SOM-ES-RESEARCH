"""Plots for the partition baselines (P02)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

FAMILY_COLORS = {
    "GLOBAL": "#444444", "GTIME": "#777777", "PARTICLE": "#999999",
    "KNN": "#e7298a", "SOM": "#1b9e77", "SOMNN": "#66a61e",
    "KMEANS": "#d95f02", "PCAGRID": "#7570b3", "RAND": "#a6761d",
}


def plot_auc_by_method(summary):
    """Mean AUC with 95% interval per detector, one panel per (dimension, grid)."""
    cells = summary[["dimension", "grid"]].drop_duplicates().to_numpy().tolist()
    dimensions = sorted({c[0] for c in cells})
    grids = sorted({c[1] for c in cells}, key=lambda g: int(g.split("x")[0]))
    fig = make_subplots(rows=len(dimensions), cols=len(grids),
                        subplot_titles=[f"d = {d}, grid {g}" for d in dimensions for g in grids],
                        horizontal_spacing=0.1, vertical_spacing=0.12)
    for i, d in enumerate(dimensions, start=1):
        for j, g in enumerate(grids, start=1):
            part = summary[(summary["dimension"] == d) & (summary["grid"] == g)]
            for family, f in part.groupby("family", sort=False):
                fig.add_trace(go.Scatter(
                    x=f["auc"], y=f["method"], mode="markers", name=family,
                    legendgroup=family, showlegend=(i == 1 and j == 1),
                    marker=dict(color=FAMILY_COLORS.get(family, "grey"), size=8),
                    error_x=dict(type="data", symmetric=False,
                                 array=(f["high"] - f["auc"]).to_numpy(),
                                 arrayminus=(f["auc"] - f["low"]).to_numpy(),
                                 thickness=1, width=2)), row=i, col=j)
            fig.add_vline(x=0.5, line_dash="dash", line_color="grey", row=i, col=j)
    fig.update_xaxes(title_text="AUC (0.5 = no information)", row=len(dimensions))
    fig.update_layout(title="P02: how well each detector separates improving candidates",
                      template="plotly_white", width=1200,
                      height=380 * len(dimensions) + 120,
                      legend=dict(orientation="h", y=-0.08))
    return fig


def plot_som_vs_competitors(comparison):
    """AUC difference (best SOM variant minus best competitor variant), with interval."""
    cells = comparison[["dimension", "grid"]].drop_duplicates().to_numpy().tolist()
    fig = go.Figure()
    for dimension, grid in cells:
        part = comparison[(comparison["dimension"] == dimension)
                          & (comparison["grid"] == grid)]
        fig.add_trace(go.Scatter(
            x=part["competitor"], y=part["delta_auc"], mode="markers",
            name=f"d = {dimension}, {grid}",
            error_y=dict(type="data", symmetric=False,
                         array=(part["high"] - part["delta_auc"]).to_numpy(),
                         arrayminus=(part["delta_auc"] - part["low"]).to_numpy(),
                         thickness=1, width=3),
            marker=dict(size=9)))
    fig.add_hline(y=0, line_dash="dash", line_color="grey")
    fig.update_layout(title="P02: SOM against each competitor (above 0 = SOM better)",
                      yaxis_title="AUC(best SOM variant) - AUC(best competitor variant)",
                      template="plotly_white", width=1100, height=500,
                      legend=dict(orientation="h", y=-0.2))
    return fig
