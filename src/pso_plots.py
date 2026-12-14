"""Plots for the PSO audit (P01)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def plot_swarm_span(spans_by_dimension, collapse_tol=0.05):
    """Swarm span against evaluations, one curve per dimension (one seed)."""
    fig = go.Figure()
    for dimension, spans in spans_by_dimension.items():
        fig.add_trace(go.Scatter(x=spans["last_evaluation"], y=spans["span"],
                                 mode="lines", name=f"d = {dimension}"))
    fig.add_hline(y=collapse_tol, line_dash="dash", line_color="grey",
                  annotation_text="collapse threshold")
    fig.update_yaxes(type="log", title_text="Swarm span (normalized, log scale)")
    fig.update_xaxes(title_text="Evaluations")
    fig.update_layout(title="P01: swarm collapse (seed shown in the notebook)",
                      template="plotly_white", width=1000, height=450)
    return fig


def plot_revisit_phases(summary, eps=0.05):
    """Revisit rate before and after swarm collapse, per dimension."""
    part = summary.drop_duplicates("dimension")
    labels = [f"d = {d}" for d in part["dimension"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=part[f"revisit_{eps}_before"],
                         name="Before collapse", marker_color="#1b9e77"))
    fig.add_trace(go.Bar(x=labels, y=part[f"revisit_{eps}_after"],
                         name="After collapse", marker_color="#d95f02"))
    fig.update_layout(
        title=f"Share of evaluations with an earlier neighbour within {eps} (Chebyshev)",
        yaxis_title="Revisit rate", yaxis_tickformat=".0%", barmode="group",
        template="plotly_white", width=800, height=450,
        legend=dict(orientation="h", y=-0.2))
    return fig


def plot_concentration(summary):
    """Fixed-SOM largest-region share per dimension and grid."""
    fig = go.Figure()
    for grid, part in summary.groupby("grid", sort=False):
        fig.add_trace(go.Bar(x=[f"d = {d}" for d in part["dimension"]],
                             y=part["mean_fixed_largest_share"], name=grid))
    fig.update_layout(title="Fixed SOM: share of later evaluations in the busiest region",
                      yaxis_title="Largest region share", yaxis_tickformat=".0%",
                      barmode="group", template="plotly_white",
                      width=800, height=450, legend=dict(orientation="h", y=-0.2))
    return fig
