"""Module 4 — Public-Friendly Historical Trend Analysis."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from components.charts import build_congestion_heatmap, build_traffic_trends_chart
from services.traffic_service import (
    add_local_time_columns,
    compute_heatmap_matrix,
    compute_hourly_trends,
)


def render_trend_analysis_page(df: pd.DataFrame) -> None:
    """Render clean public Trend Analysis: Hourly patterns, Heatmap, and Weekday vs Weekend."""
    if df.empty:
        st.warning("No traffic data available for trend analysis.")
        return

    work = add_local_time_columns(df)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with st.container(border=True):
            st.markdown("#### Hourly Congestion Pattern")
            win = st.radio("Time Window", ["Today", "7D", "30D"], index=1, horizontal=True, key="ta_trend_win")
            trends = compute_hourly_trends(df, window_mode=win)
            hourly_avg = work.groupby("hour")["congestion_index"].mean()
            peak_h = int(hourly_avg.idxmax()) if not hourly_avg.empty else 17
            st.plotly_chart(
                build_traffic_trends_chart(trends, peak_hour=peak_h),
                use_container_width=True,
                config={"displayModeBar": False},
                key="ta_hourly_chart",
            )

    with c2:
        with st.container(border=True):
            st.markdown("#### 24-Hour Congestion Heatmap (Mon–Sun)")
            hm_win = st.radio("Heatmap Window", ["24H", "7D", "30D"], index=1, horizontal=True, key="ta_hm_win")
            matrix = compute_heatmap_matrix(df, window_mode=hm_win)
            st.plotly_chart(
                build_congestion_heatmap(matrix),
                use_container_width=True,
                config={"displayModeBar": False},
                key="ta_heatmap_chart",
            )

    with st.container(border=True):
        st.markdown("#### Weekday vs Weekend Traffic Pattern")
        work["Day Type"] = work["is_weekend"].map({False: "Weekday", True: "Weekend"})
        ww = work.groupby(["hour", "Day Type"], as_index=False)["congestion_index"].mean()
        fig_ww = px.line(
            ww,
            x="hour",
            y="congestion_index",
            color="Day Type",
            color_discrete_map={"Weekday": "#135D66", "Weekend": "#F59E0B"},
            labels={"hour": "Hour of Day", "congestion_index": "Average Congestion (%)"},
        )
        fig_ww.update_layout(
            height=260,
            margin=dict(l=24, r=12, t=12, b=24),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_ww, use_container_width=True, config={"displayModeBar": False}, key="ta_ww_chart")
