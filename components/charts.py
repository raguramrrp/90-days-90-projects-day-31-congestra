"""Plotly chart builders styled to match CONGESTRA's clean teal/semantic palette."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from config.settings import CONGESTION_COLORS, CONGESTION_LEVELS
from utils.formatters import format_hour_label


def build_probability_donut(probabilities: dict[str, float], predicted_level: str) -> go.Figure:
    """Create the Congestion Probability donut ring with centered dominant percentage."""
    labels = ["Low", "Moderate", "High", "Severe"]
    values = [round(probabilities.get(lbl, 0.0) * 100.0, 1) for lbl in labels]
    colors = [CONGESTION_COLORS[lbl] for lbl in labels]
    dominant_pct = round(probabilities.get(predicted_level, max(probabilities.values(), default=0.0)) * 100.0)

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.68,
                marker=dict(colors=colors, line=dict(color="#FFFFFF", width=2)),
                textinfo="none",
                hovertemplate="%{label}: %{value:.1f}%<extra></extra>",
                sort=False,
            )
        ]
    )
    fig.update_layout(
        showlegend=False,
        margin=dict(l=4, r=4, t=4, b=4),
        height=138,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        annotations=[
            dict(
                text=f"<b>{dominant_pct}%</b>",
                x=0.5,
                y=0.5,
                font=dict(size=22, color="#0F172A", family="Inter"),
                showarrow=False,
            )
        ],
    )
    return fig


def build_next_hour_forecast_chart(traj_df: pd.DataFrame) -> go.Figure:
    """Plot actual recent observed Congestion Index and the ML forecast point."""
    fig = go.Figure()
    if not traj_df.empty and "kind" in traj_df.columns:
        obs = traj_df[traj_df["kind"] == "Observed"]
        fc = traj_df[traj_df["kind"] == "Model Forecast"]
        if not obs.empty:
            fig.add_trace(
                go.Scatter(
                    x=obs["slot"],
                    y=obs["value"],
                    name="Observed",
                    mode="lines+markers",
                    line=dict(color="#135D66", width=2.2),
                    marker=dict(size=5, color="#135D66"),
                    fill="tozeroy",
                    fillcolor="rgba(19, 93, 102, 0.10)",
                    hovertemplate="Observed %{x}: CI %{y:.1f}%<extra></extra>",
                )
            )
        if not fc.empty and not obs.empty:
            bridge_x = [obs["slot"].iloc[-1], fc["slot"].iloc[0]]
            bridge_y = [obs["value"].iloc[-1], fc["value"].iloc[0]]
            fig.add_trace(
                go.Scatter(
                    x=bridge_x,
                    y=bridge_y,
                    name="Forecast",
                    mode="lines+markers",
                    line=dict(color="#EF4444", width=2.2, dash="dot"),
                    marker=dict(size=7, symbol="diamond", color="#EF4444"),
                    hovertemplate="%{x}: Expected CI %{y:.1f}%<extra></extra>",
                )
            )
    fig.update_layout(
        height=122,
        margin=dict(l=26, r=8, t=8, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False, tickfont=dict(size=9, color="#64748B")),
        yaxis=dict(showgrid=True, gridcolor="#F1F5F9", range=[0, 100], tickfont=dict(size=9, color="#64748B")),
        showlegend=False,
    )
    return fig


def build_traffic_trends_chart(
    trends_df: pd.DataFrame,
    peak_hour: int = 17,
    metric: str = "Congestion Index (%)",
) -> go.Figure:
    """Create the Traffic Trends chart for Congestion Index, Speed, or Volume without inventing prior data."""
    fig = go.Figure()
    if not trends_df.empty:
        x_labels = [format_hour_label(h) for h in trends_df["hour"]]
        if metric == "Traffic Volume":
            y_col = "avg_volume"
            y_title = "Volume"
            y_range = None
        elif metric == "Average Speed (km/h)":
            y_col = "avg_speed_kmh"
            y_title = "km/h"
            y_range = None
        else:
            y_col = "current_ci"
            y_title = "CI %"
            y_range = [0, 100]

        if metric == "Congestion Index (%)" and trends_df["previous_ci"].notna().any():
            fig.add_trace(
                go.Scatter(
                    x=x_labels,
                    y=trends_df["previous_ci"],
                    name="Prior Period",
                    mode="lines",
                    line=dict(color="#CBD5E1", width=2),
                    hovertemplate="Prior %{x}: %{y:.1f}%<extra></extra>",
                )
            )

        fig.add_trace(
            go.Scatter(
                x=x_labels,
                y=trends_df[y_col],
                name=metric,
                mode="lines",
                line=dict(color="#135D66", width=2.5),
                fill="tozeroy",
                fillcolor="rgba(19, 93, 102, 0.10)",
                hovertemplate="%{x}: %{y:.1f}<extra></extra>",
            )
        )
        peak_idx = int(peak_hour) % 24
        fig.add_vline(
            x=peak_idx,
            line_dash="dot",
            line_color="#135D66",
            line_width=1.4,
            annotation_text="Peak",
            annotation_position="top",
            annotation_font=dict(size=10, color="#0F172A"),
        )

    fig.update_layout(
        height=210,
        margin=dict(l=34, r=10, t=24, b=26),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
        xaxis=dict(
            showgrid=False,
            tickmode="array",
            tickvals=["12 AM", "6 AM", "12 PM", "6 PM", "11 PM"],
            ticktext=["12AM", "6AM", "12PM", "6PM", "12AM"],
            tickfont=dict(size=10, color="#64748B"),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#F1F5F9",
            range=y_range if not trends_df.empty else [0, 100],
            tickfont=dict(size=10, color="#64748B"),
        ),
    )
    return fig


def build_congestion_heatmap(matrix_df: pd.DataFrame) -> go.Figure:
    """Create the 7x24 Mon..Sun x Hour Congestion Heatmap."""
    z_vals = matrix_df.values if not matrix_df.empty else [[0] * 24] * 7
    y_labels = list(matrix_df.index) if not matrix_df.empty else ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    x_labels = [format_hour_label(h) for h in range(24)]

    colorscale = [
        [0.0, "#22C55E"],
        [0.35, "#EAB308"],
        [0.65, "#F97316"],
        [1.0, "#EF4444"],
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z_vals,
            x=x_labels,
            y=y_labels,
            colorscale=colorscale,
            zmin=0,
            zmax=85,
            xgap=2,
            ygap=2,
            showscale=False,
            hovertemplate="%{y} %{x}: CI %{z:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        height=205,
        margin=dict(l=34, r=8, t=12, b=26),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            tickmode="array",
            tickvals=["12 AM", "6 AM", "12 PM", "6 PM", "11 PM"],
            ticktext=["12AM", "6AM", "12PM", "6PM", "12AM"],
            tickfont=dict(size=10, color="#64748B"),
        ),
        yaxis=dict(autorange="reversed", tickfont=dict(size=10, color="#475569")),
    )
    return fig


def build_distribution_bar_chart(dist_df: pd.DataFrame) -> go.Figure:
    """Bar chart of observations across congestion categories."""
    colors = [CONGESTION_COLORS.get(lvl, "#64748B") for lvl in dist_df["congestion_level"]]
    fig = go.Figure(
        go.Bar(
            x=dist_df["congestion_level"],
            y=dist_df["count"],
            marker_color=colors,
            text=dist_df["count"],
            textposition="auto",
        )
    )
    fig.update_layout(
        height=240,
        margin=dict(l=24, r=12, t=18, b=28),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(showgrid=True, gridcolor="#F1F5F9"),
    )
    return fig


def build_category_bar_chart(cat_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of average Congestion Index by road category."""
    fig = go.Figure(
        go.Bar(
            x=cat_df["avg_ci"],
            y=cat_df["road_category"],
            orientation="h",
            marker_color="#135D66",
            text=cat_df["avg_ci"].apply(lambda v: f"{v:.1f}%"),
            textposition="auto",
        )
    )
    fig.update_layout(
        height=240,
        margin=dict(l=24, r=16, t=18, b=28),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridcolor="#F1F5F9", range=[0, 100], title="Avg Congestion Index (%)"),
        yaxis=dict(autorange="reversed"),
    )
    return fig


def build_confusion_matrix_chart(cm: list[list[int]], labels: list[str] | None = None) -> go.Figure:
    """Confusion matrix heatmap for model evaluation."""
    lbls = labels or list(CONGESTION_LEVELS)
    fig = go.Figure(
        go.Heatmap(
            z=cm,
            x=lbls,
            y=lbls,
            colorscale=[[0.0, "#F0FDFA"], [1.0, "#135D66"]],
            text=cm,
            texttemplate="%{text}",
            showscale=False,
        )
    )
    fig.update_layout(
        height=270,
        margin=dict(l=40, r=16, t=20, b=40),
        xaxis=dict(title="Predicted"),
        yaxis=dict(title="Actual", autorange="reversed"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def build_feature_contribution_chart(contrib_df: pd.DataFrame) -> go.Figure:
    """Diverging bar chart for local prediction feature contributions."""
    top = contrib_df.head(8).iloc[::-1]
    bar_colors = ["#EF4444" if v >= 0 else "#22C55E" for v in top["contribution"]]
    fig = go.Figure(
        go.Bar(
            x=top["contribution"],
            y=top["feature"],
            orientation="h",
            marker_color=bar_colors,
            text=top["contribution"].apply(lambda v: f"{v:+.3f}"),
            textposition="outside",
        )
    )
    fig.update_layout(
        height=260,
        margin=dict(l=20, r=40, t=14, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=True, gridcolor="#F1F5F9", zeroline=True, zerolinecolor="#94A3B8"),
    )
    return fig


def build_scenario_comparison_chart(base_probs: dict[str, float], scen_probs: dict[str, float]) -> go.Figure:
    """Grouped bar chart comparing baseline vs hypothetical scenario probabilities."""
    levels = list(CONGESTION_LEVELS)
    fig = go.Figure(
        data=[
            go.Bar(
                name="Baseline",
                x=levels,
                y=[round(base_probs.get(l, 0.0) * 100, 1) for l in levels],
                marker_color="#94A3B8",
            ),
            go.Bar(
                name="Scenario",
                x=levels,
                y=[round(scen_probs.get(l, 0.0) * 100, 1) for l in levels],
                marker_color="#135D66",
            ),
        ]
    )
    fig.update_layout(
        barmode="group",
        height=250,
        margin=dict(l=24, r=12, t=20, b=28),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(title="Probability (%)", range=[0, 105], showgrid=True, gridcolor="#F1F5F9"),
        legend=dict(orientation="h", y=1.12, x=0),
    )
    return fig
