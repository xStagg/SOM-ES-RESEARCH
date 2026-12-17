"""Plots for the PSO sensitivity study (P01b)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def plot_config_overview(diag_summary):
    """Repetition and collapse by PSO configuration, one panel per dimension."""
    dimensions = sorted(diag_summary["dimension"].unique())
    fig = make_subplots(rows=1, cols=len(dimensions),
                        subplot_titles=[f"d = {d}" for d in dimensions],
                        shared_yaxes=True, horizontal_spacing=0.06)
    for j, d in enumerate(dimensions, start=1):
        part = diag_summary[diag_summary["dimension"] == d]
        fig.add_trace(go.Bar(x=part["config"], y=part["revisit_05"],
                             name="Revisit rate (eps 0.05)",
                             marker_color="#7570b3", legendgroup="rev",
                             showlegend=(j == 1)), row=1, col=j)
        fig.add_trace(go.Bar(x=part["config"], y=part["median_share_after_rms"],
                             name="Share after collapse (RMS, median)",
                             marker_color="#d95f02", legendgroup="share",
                             showlegend=(j == 1)), row=1, col=j)
    fig.update_yaxes(tickformat=".0%", range=[0, 1.02], col=1)
    fig.update_layout(title="P01b: repetition and collapse by PSO configuration",
                      barmode="group", template="plotly_white",
                      width=1100, height=450,
                      legend=dict(orientation="h", y=-0.2))
    return fig


def plot_config_delta(summary, variants=("P1", "P2", "P3")):
    """Delta lift (lower is better) of the pooling variants per configuration."""
    dimensions = sorted(summary["dimension"].unique())
    colors = {"P1": "#1b9e77", "P2": "#d95f02", "P3": "#7570b3"}
    fig = make_subplots(rows=1, cols=len(dimensions),
                        subplot_titles=[f"d = {d}" for d in dimensions],
                        shared_yaxes=True, horizontal_spacing=0.06)
    for j, d in enumerate(dimensions, start=1):
        for variant in variants:
            part = summary[(summary["dimension"] == d)
                           & (summary["variant"] == variant)]
            fig.add_trace(go.Scatter(
                x=part["config"], y=part["delta_lift"], mode="markers",
                name=f"Pooling {variant}", legendgroup=variant,
                showlegend=(j == 1), marker=dict(color=colors[variant], size=9),
                error_y=dict(type="data", symmetric=False,
                             array=np.nan_to_num((part["delta_high"] - part["delta_lift"]).to_numpy()),
                             arrayminus=np.nan_to_num((part["delta_lift"] - part["delta_low"]).to_numpy()),
                             thickness=1, width=3)), row=1, col=j)
        fig.add_hline(y=0, line_dash="dash", line_color="grey", row=1, col=j)
    fig.update_yaxes(title_text="Lift minus global lift (lower is better)", col=1)
    fig.update_layout(title="P01b: regional advantage across PSO configurations",
                      template="plotly_white", width=1100, height=450,
                      legend=dict(orientation="h", y=-0.2))
    return fig
