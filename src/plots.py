"""Plot helpers. Plotly helpers return a Figure (call .show()); the two
Matplotlib helpers return (figure, axes)."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .config import METHOD_LABELS, METHODS

def plot_es_history_observations(
    run,
    archive,
    candidates,
    observations,
    archive_size,
):
    if archive.shape[1] != 2:
        raise ValueError("This visualization requires 2D data.")

    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=[
            "ES best objective",
            "Later offspring against frozen history",
        ],
        horizontal_spacing=0.12,
    )

    fig.add_trace(
        go.Scatter(
            x=run["log"]["evaluation"],
            y=run["log"]["best_so_far"],
            mode="lines",
            line=dict(color="royalblue"),
            name="Best objective",
        ),
        row=1,
        col=1,
    )

    fig.add_vline(
        x=archive_size + 0.5,
        line_dash="dash",
        line_color="gray",
        annotation_text="History frozen",
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=archive[:, 0],
            y=archive[:, 1],
            mode="markers",
            marker=dict(
                size=5,
                color="gray",
                opacity=0.5,
            ),
            name="Early archive",
        ),
        row=1,
        col=2,
    )

    familiar = observations["archive_familiar"].to_numpy()

    for flag, color, label in [
        (False, "darkorange", "Later: archive-unfamiliar"),
        (True, "seagreen", "Later: archive-familiar"),
    ]:
        mask = familiar == flag

        fig.add_trace(
            go.Scatter(
                x=candidates[mask, 0],
                y=candidates[mask, 1],
                mode="markers",
                marker=dict(
                    size=5,
                    color=color,
                    opacity=0.6,
                ),
                customdata=observations.loc[
                    mask,
                    ["evaluation", "objective", "accepted"],
                ].to_numpy(),
                name=label,
                hovertemplate=(
                    "Evaluation: %{customdata[0]}<br>"
                    "Objective: %{customdata[1]:.4f}<br>"
                    "Accepted: %{customdata[2]}"
                    "<extra></extra>"
                ),
            ),
            row=1,
            col=2,
        )

    fig.update_xaxes(
        title_text="Objective evaluations",
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="Best objective — lower is better",
        row=1,
        col=1,
    )

    fig.update_xaxes(
        title_text="Normalized variable 1",
        range=[0, 1],
        constrain="domain",
        row=1,
        col=2,
    )

    fig.update_yaxes(
        title_text="Normalized variable 2",
        range=[0, 1],
        scaleanchor="x2",
        scaleratio=1,
        row=1,
        col=2,
    )

    fig.update_layout(
        title="Observation-only ES experiment",
        template="plotly_white",
        width=1250,
        height=650,
        margin=dict(b=130),
        legend=dict(
            orientation="h",
            y=-0.20,
        ),
    )

    return fig

def plot_chronological_familiarity(
    run,
    observations,
    frozen_size=50,
    window=100,
):
    later = observations.loc[
        observations["evaluation"] > frozen_size
    ].copy()

    growing_rate = (
        later["growing_familiar"]
        .astype(float)
        .rolling(window, min_periods=1)
        .mean()
    )

    frozen_rate = (
        later["frozen_familiar"]
        .astype(float)
        .rolling(window, min_periods=1)
        .mean()
    )

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=[
            "Optimization progress",
            f"Familiarity fraction — trailing {window} offspring",
        ],
    )

    fig.add_trace(
        go.Scatter(
            x=run["log"]["evaluation"],
            y=run["log"]["best_so_far"],
            mode="lines",
            line=dict(color="royalblue"),
            name="Best objective",
        ),
        row=1,
        col=1,
    )

    for values, name, color in [
        (
            growing_rate,
            "Growing history",
            "seagreen",
        ),
        (
            frozen_rate,
            "Frozen early history",
            "darkorange",
        ),
    ]:
        fig.add_trace(
            go.Scatter(
                x=later["evaluation"],
                y=values,
                mode="lines",
                line=dict(color=color),
                name=name,
                hovertemplate=(
                    "Evaluation: %{x}<br>"
                    "Familiarity: %{y:.1%}"
                    "<extra>%{fullData.name}</extra>"
                ),
            ),
            row=2,
            col=1,
        )

    fig.update_yaxes(
        title_text="Best objective",
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="Familiarity fraction",
        range=[-0.03, 1.03],
        tickformat=".0%",
        row=2,
        col=1,
    )

    fig.update_xaxes(
        title_text="Objective evaluations",
        row=2,
        col=1,
    )

    fig.update_layout(
        title="Does frozen history miss later repeated exploration?",
        template="plotly_white",
        width=1100,
        height=750,
        legend=dict(
            orientation="h",
            y=-0.15,
        ),
        margin=dict(b=120),
    )

    return fig

def plot_regional_audit(
    run,
    audit,
    min_visits,
    max_mean_improvement,
    rolling_window=100,
):
    eligible = audit.loc[audit["full_window"]].copy()
    flagged = eligible.loc[eligible["flagged"]]

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.10,
        specs=[
            [{}],
            [{"secondary_y": True}],
            [{}],
        ],
        subplot_titles=[
            "Optimization progress and hypothetical exclusions",
            "Prior statistics for the current candidate's region",
            f"Flag fraction — trailing {rolling_window} audited offspring",
        ],
    )

    fig.add_trace(
        go.Scatter(
            x=run["log"]["evaluation"],
            y=run["log"]["best_so_far"],
            mode="lines",
            line=dict(color="royalblue"),
            name="Best objective",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=flagged["evaluation"],
            y=flagged["best_so_far"],
            mode="markers",
            marker=dict(
                color="crimson",
                symbol="x",
                size=5,
            ),
            name="Would exclude",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=eligible["evaluation"],
            y=eligible["regional_visits_before"],
            mode="lines",
            line=dict(color="steelblue"),
            name="Prior regional visits",
        ),
        row=2,
        col=1,
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=eligible["evaluation"],
            y=eligible["regional_mean_gain_before"],
            mode="lines",
            line=dict(color="darkorange"),
            name="Prior gain per regional visit",
        ),
        row=2,
        col=1,
        secondary_y=True,
    )

    fig.add_hline(
        y=min_visits,
        line_dash="dot",
        line_color="steelblue",
        row=2,
        col=1,
        secondary_y=False,
    )

    fig.add_hline(
        y=max_mean_improvement,
        line_dash="dot",
        line_color="darkorange",
        row=2,
        col=1,
        secondary_y=True,
    )

    flag_fraction = (
        eligible["flagged"]
        .astype(float)
        .rolling(rolling_window, min_periods=1)
        .mean()
    )

    fig.add_trace(
        go.Scatter(
            x=eligible["evaluation"],
            y=flag_fraction,
            mode="lines",
            line=dict(color="crimson"),
            name="Flag fraction",
        ),
        row=3,
        col=1,
    )

    fig.update_yaxes(
        title_text="Best objective",
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="Visits",
        row=2,
        col=1,
        secondary_y=False,
    )

    fig.update_yaxes(
        title_text="Gain / visit",
        row=2,
        col=1,
        secondary_y=True,
    )

    fig.update_yaxes(
        title_text="Flagged",
        tickformat=".0%",
        range=[-0.03, 1.03],
        row=3,
        col=1,
    )

    fig.update_xaxes(
        title_text="Objective evaluations",
        row=3,
        col=1,
    )

    fig.update_layout(
        title="SOM regional activity × recent contribution",
        template="plotly_white",
        width=1200,
        height=1000,
        legend=dict(
            orientation="h",
            y=-0.12,
        ),
        margin=dict(b=150),
    )

    return fig

def plot_spatial_flags(points, som, audit, warmup):
    if points.shape[1] != 2:
        raise ValueError("This plot requires two-dimensional points.")

    later_points = points[warmup:]

    if len(later_points) != len(audit):
        raise ValueError("Audit and point counts must match.")

    eligible = audit["full_window"].to_numpy(dtype=bool)
    flagged = audit["flagged"].to_numpy(dtype=bool)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=points[:warmup, 0],
        y=points[:warmup, 1],
        mode="markers",
        marker=dict(
            size=6,
            color="gray",
            opacity=0.5,
        ),
        name="SOM training history",
    ))

    for mask, label, color in [
        (
            ~eligible,
            "Window incomplete",
            "lightgray",
        ),
        (
            eligible & ~flagged,
            "Not flagged",
            "seagreen",
        ),
        (
            eligible & flagged,
            "Would exclude",
            "crimson",
        ),
    ]:
        fig.add_trace(go.Scatter(
            x=later_points[mask, 0],
            y=later_points[mask, 1],
            mode="markers",
            marker=dict(
                size=5,
                color=color,
                opacity=0.55,
            ),
            name=label,
            customdata=audit.loc[
                mask,
                ["evaluation", "region", "improvement"],
            ].to_numpy(),
            hovertemplate=(
                "Evaluation: %{customdata[0]:.0f}<br>"
                "Region: N%{customdata[1]:.0f}<br>"
                "Improvement: %{customdata[2]:.5f}"
                "<extra></extra>"
            ),
        ))

    fig.add_trace(go.Scatter(
        x=som.weights[:, 0],
        y=som.weights[:, 1],
        mode="markers+text",
        marker=dict(
            size=12,
            symbol="diamond",
            color="royalblue",
            line=dict(color="white", width=1),
        ),
        text=[f"N{j}" for j in range(som.n_neurons)],
        textposition="top center",
        name="Fixed SOM prototypes",
    ))

    fig.update_xaxes(
        title_text="Normalized variable 1",
        range=[0, 1],
        constrain="domain",
    )

    fig.update_yaxes(
        title_text="Normalized variable 2",
        range=[0, 1],
        scaleanchor="x",
        scaleratio=1,
    )

    fig.update_layout(
        title="Where would the regional rule exclude candidates?",
        template="plotly_white",
        width=1000,
        height=800,
        legend=dict(
            orientation="h",
            y=-0.15,
        ),
        margin=dict(b=130),
    )

    return fig

def plot_adaptive_comparison(
    run,
    eligible_audits,
    rolling_window=100,
):
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.10,
        subplot_titles=[
            "Baseline optimization trajectory — unchanged",
            "Hypothetical flag fraction",
            "Retrained SOM: concentration of recent evaluations",
        ],
    )

    fig.add_trace(
        go.Scatter(
            x=run["log"]["evaluation"],
            y=run["log"]["best_so_far"],
            mode="lines",
            name="Best objective",
            line=dict(color="royalblue"),
        ),
        row=1,
        col=1,
    )

    colors = {
        "Global": "black",
        "Fixed SOM": "darkorange",
        "Retrained SOM": "seagreen",
    }

    for name, audit in eligible_audits.items():
        rate = (
            audit["flagged"]
            .astype(float)
            .rolling(rolling_window, min_periods=1)
            .mean()
        )

        fig.add_trace(
            go.Scatter(
                x=audit["evaluation"],
                y=rate,
                mode="lines",
                name=name,
                line=dict(color=colors[name]),
            ),
            row=2,
            col=1,
        )

    adaptive = eligible_audits["Retrained SOM"]

    fig.add_trace(
        go.Scatter(
            x=adaptive["evaluation"],
            y=adaptive["window_largest_region_share"],
            mode="lines",
            name="Largest regional share in window",
            line=dict(color="purple"),
        ),
        row=3,
        col=1,
    )

    fig.update_yaxes(
        title_text="Best objective",
        row=1,
        col=1,
    )

    for row, title in [
        (2, "Flag fraction"),
        (3, "Largest region share"),
    ]:
        fig.update_yaxes(
            title_text=title,
            tickformat=".0%",
            range=[-0.03, 1.03],
            row=row,
            col=1,
        )

    fig.update_xaxes(
        title_text="Objective evaluations",
        row=3,
        col=1,
    )

    fig.update_layout(
        title="Does an updated SOM add regional discrimination?",
        template="plotly_white",
        width=1200,
        height=950,
        legend=dict(
            orientation="h",
            y=-0.13,
        ),
        margin=dict(b=150),
    )

    return fig

def plot_visit_sensitivity(visit_summary):
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=[
            "Evidence coverage and flag fraction",
            "Observed outcomes among flagged candidates",
        ],
        specs=[[{}, {"secondary_y": True}]],
    )

    x = visit_summary.index.to_numpy()

    for column, label, color in [
        ("evidence_coverage", "Enough regional visits", "royalblue"),
        ("flag_fraction", "Flagged candidates", "darkorange"),
    ]:
        fig.add_trace(
            go.Scatter(
                x=x,
                y=visit_summary[column],
                mode="lines+markers",
                name=label,
                line=dict(color=color),
            ),
            row=1,
            col=1,
        )

    fig.add_trace(
        go.Bar(
            x=x,
            y=visit_summary["non_improving_flagged"],
            name="Non-improving flagged",
            marker_color="seagreen",
        ),
        row=1,
        col=2,
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=x,
            y=visit_summary["improving_flagged"],
            mode="lines+markers",
            name="Improving flagged",
            line=dict(color="crimson"),
        ),
        row=1,
        col=2,
        secondary_y=True,
    )

    fig.update_xaxes(
        title_text="Minimum regional visits",
        tickmode="array",
        tickvals=x,
    )

    fig.update_yaxes(
        title_text="Fraction of audited candidates",
        tickformat=".0%",
        range=[0, 1.05],
        row=1,
        col=1,
    )

    fig.update_yaxes(
        title_text="Non-improving candidates",
        rangemode="tozero",
        row=1,
        col=2,
        secondary_y=False,
    )

    fig.update_yaxes(
        title_text="Improving candidates",
        rangemode="tozero",
        dtick=1,
        row=1,
        col=2,
        secondary_y=True,
    )

    fig.update_layout(
        title="Retrained SOM: sensitivity to minimum regional visits",
        template="plotly_white",
        width=1200,
        height=500,
        legend=dict(
            orientation="h",
            y=-0.25,
        ),
        margin=dict(b=140),
    )

    return fig


def plot_baseline_vs_policy(baseline, policy, label="SOM + pheromone + deferral",
                            window=100):
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    for result, name in [(baseline, "Baseline ES"), (policy, label)]:
        log = result["evaluations"]
        axes[0].plot(log["evaluation"], log["best_so_far"], label=name)

    axes[0].set_yscale("symlog", linthresh=1e-3)
    axes[0].set_xlabel("Objective evaluations")
    axes[0].set_ylabel("Best objective")
    axes[0].set_title("Optimization under equal evaluation budgets")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    log = policy["evaluations"]
    is_deferred = log["source"].str.startswith("deferred_").astype(int)
    axes[1].plot(log["evaluation"],
                 is_deferred.rolling(window, min_periods=1).mean())
    axes[1].set_ylim(-0.02, 1.02)
    axes[1].set_xlabel("Objective evaluations")
    axes[1].set_ylabel("Deferred-service fraction")
    axes[1].set_title(f"Fraction of last {window} evaluations from queue")
    axes[1].grid(alpha=0.25)

    fig.tight_layout()
    return fig, axes


METHOD_COLORS = {
    "baseline": "tab:blue", "som": "tab:orange",
    "global": "tab:green", "random": "tab:purple",
}


def plot_method_comparison(results, summary, seeds):
    """Median/IQR trajectories and per-seed final outcomes for all methods."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    for method in METHODS:
        trajectories = np.stack([
            results[(seed, method)]["evaluations"]["best_so_far"].to_numpy()
            for seed in seeds])
        x = np.arange(1, trajectories.shape[1] + 1)
        q25, median, q75 = np.quantile(trajectories, [0.25, 0.5, 0.75], axis=0)
        axes[0].plot(x, median, label=METHOD_LABELS[method],
                     color=METHOD_COLORS[method])
        axes[0].fill_between(x, q25, q75, color=METHOD_COLORS[method],
                             alpha=0.12)

    axes[0].set_yscale("symlog", linthresh=1e-3)
    axes[0].set_xlabel("Objective evaluations")
    axes[0].set_ylabel("Best objective")
    axes[0].set_title("Median progress and interquartile range")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    for seed in seeds:
        values = [results[(seed, m)]["evaluations"]["best_so_far"].iloc[-1]
                  for m in METHODS]
        axes[1].plot(np.arange(len(METHODS)), values, color="gray",
                     alpha=0.3, linewidth=1)

    for index, method in enumerate(METHODS):
        values = summary.loc[summary["method"].eq(method), "final_best"]
        axes[1].scatter(np.full(len(values), index), values,
                        color=METHOD_COLORS[method],
                        label=METHOD_LABELS[method], zorder=3)

    axes[1].set_xticks(np.arange(len(METHODS)),
                       [METHOD_LABELS[m] for m in METHODS],
                       rotation=20, ha="right")
    axes[1].set_yscale("symlog", linthresh=1e-3)
    axes[1].set_ylabel("Final objective")
    axes[1].set_title("Final outcomes; lines connect the same ES seed")
    axes[1].grid(alpha=0.25)

    fig.tight_layout()
    return fig, axes
