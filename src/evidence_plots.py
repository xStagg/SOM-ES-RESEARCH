"""Plots for the evidence-rule comparison (E09)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

FAMILY_COLORS = {"reference": "black", "min_visits": "#d95f02",
                 "window": "#1b9e77", "pooling": "#7570b3"}


def plot_evidence_tradeoff(summary, coverage_min=0.80):
    """Coverage (x) against the lift difference to the global rule (y)."""
    dimensions = sorted(summary["dimension"].unique())
    grids = (summary[["neurons", "grid"]].drop_duplicates()
             .sort_values("neurons")["grid"].tolist())
    fig = make_subplots(
        rows=len(dimensions), cols=len(grids), shared_yaxes=False,
        subplot_titles=[f"d = {d}, grid {g}" for d in dimensions for g in grids],
        horizontal_spacing=0.08, vertical_spacing=0.14)
    shown = set()
    for i, d in enumerate(dimensions, start=1):
        for j, g in enumerate(grids, start=1):
            part = summary[(summary["dimension"] == d) & (summary["grid"] == g)]
            for family, f in part.groupby("family"):
                err_up = (f["delta_high"] - f["delta_lift"]).to_numpy()
                err_dn = (f["delta_lift"] - f["delta_low"]).to_numpy()
                fig.add_trace(go.Scatter(
                    x=f["coverage"], y=f["delta_lift"], mode="markers+text",
                    text=f["variant"], textposition="top center",
                    name=family, legendgroup=family,
                    showlegend=family not in shown,
                    marker=dict(color=FAMILY_COLORS.get(family, "grey"), size=9),
                    error_y=dict(type="data", symmetric=False,
                                 array=np.nan_to_num(err_up),
                                 arrayminus=np.nan_to_num(err_dn),
                                 thickness=1, width=2)), row=i, col=j)
                shown.add(family)
            fig.add_hline(y=0, line_dash="dash", line_color="grey", row=i, col=j)
            fig.add_vline(x=coverage_min, line_dash="dot", line_color="grey",
                          row=i, col=j)
            fig.update_xaxes(range=[0, 1.05], row=i, col=j)
    fig.update_xaxes(title_text="Evidence coverage", row=len(dimensions))
    fig.update_yaxes(title_text="Lift minus global lift (lower is better)", col=1)
    fig.update_layout(
        title="E09: coverage against decision quality, by evidence rule",
        template="plotly_white", width=1100, height=330 * len(dimensions) + 120,
        legend=dict(orientation="h", y=-0.12))
    return fig
