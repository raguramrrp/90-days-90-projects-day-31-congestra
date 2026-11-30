"""Module 2 — Public Geospatial Traffic Map Explorer."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from components.charts import build_probability_donut
from components.traffic_map import render_folium_traffic_map
from config.settings import CONGESTION_COLORS, CONGESTION_LEVELS
from services.prediction_service import (
    build_latest_segment_features,
    get_active_model_record,
    run_forecast_for_segment,
)


def render_traffic_map_page(df: pd.DataFrame) -> None:
    """Render Module 2: Clean OpenStreetMap traffic explorer for the public."""
    if df.empty:
        st.warning("No traffic data available for map visualization.")
        return

    if st.session_state.get("hotspot_mode"):
        st.info("Showing busy & congested corridors (Hotspot View). Adjust filters below to include all roads.")

    with st.container(border=True):
        f1, f2, f3 = st.columns(3)
        with f1:
            default_lvls = st.session_state.get("map_filter_levels", list(CONGESTION_LEVELS))
            sel_levels = st.multiselect(
                "Congestion Level",
                options=list(CONGESTION_LEVELS),
                default=default_lvls,
                key="map_filter_levels",
            )
        with f2:
            road_types = sorted(df["road_category"].dropna().unique().tolist())
            sel_types = st.multiselect(
                "Road Type",
                options=road_types,
                default=road_types,
                key="map_filter_types",
            )
        with f3:
            areas = sorted(df["area_name"].dropna().unique().tolist())
            sel_areas = st.multiselect(
                "Area / Locality",
                options=areas,
                default=areas,
                key="map_filter_areas",
            )

    filtered = df[
        df["congestion_level"].isin(sel_levels)
        & df["road_category"].isin(sel_types)
        & df["area_name"].isin(sel_areas)
    ].copy()

    if filtered.empty:
        st.info("No road segments match the selected filters. Adjust filters above.")
        return

    available_segments = (
        filtered[["segment_code", "road_name"]]
        .drop_duplicates()
        .sort_values("road_name")
        .to_dict(orient="records")
    )
    codes = [s["segment_code"] for s in available_segments]
    if st.session_state.get("selected_segment_code") not in codes:
        st.session_state.selected_segment_code = codes[0]

    col_map, col_detail = st.columns([1.85, 1.1], gap="medium")

    with col_map:
        with st.container(border=True):
            clicked = render_folium_traffic_map(
                filtered,
                selected_segment_code=st.session_state.selected_segment_code,
                height=520,
                map_key="full_traffic_map",
            )
            if clicked and clicked != st.session_state.selected_segment_code:
                st.session_state.selected_segment_code = clicked
                st.rerun()

    with col_detail:
        with st.container(border=True):
            sel_code = st.session_state.selected_segment_code
            label_map = {s["segment_code"]: s["road_name"] for s in available_segments}
            chosen = st.selectbox(
                "Select Road",
                options=codes,
                index=codes.index(sel_code),
                format_func=lambda c: label_map.get(c, c),
                key="map_road_selector",
            )
            if chosen != sel_code:
                st.session_state.selected_segment_code = chosen
                st.rerun()

            seg_hist = filtered[filtered["segment_code"] == sel_code].sort_values("observed_at")
            latest = seg_hist.iloc[-1]

            st.markdown(f"### {latest['road_name']}")
            st.caption(f"{latest['area_name']} · {latest['road_category']}")

            m1, m2, m3 = st.columns(3)
            m1.metric("Avg Speed", f"{latest['average_speed_kmh']:.1f} km/h")
            m2.metric("Volume", f"{int(latest['traffic_volume']):,}")
            m3.metric("Status", str(latest["congestion_level"]))

            feats = build_latest_segment_features(filtered, sel_code)
            active_model = get_active_model_record()
            if feats and active_model:
                forecast = run_forecast_for_segment(feats, model_record=active_model, persist=False)
                st.markdown(
                    f"**Next {forecast['horizon_minutes']}-min Forecast:** "
                    f"<span style='color:{CONGESTION_COLORS.get(forecast['predicted_level'], '#0F172A')};font-weight:700;'>"
                    f"{forecast['predicted_level']}</span> ({forecast['confidence']*100:.0f}% confidence)",
                    unsafe_allow_html=True,
                )
                st.plotly_chart(
                    build_probability_donut(forecast["probabilities"], forecast["predicted_level"]),
                    use_container_width=True,
                    config={"displayModeBar": False},
                    key="map_prob_donut",
                )

            tail = seg_hist.tail(48)
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=tail["observed_at"],
                    y=tail["average_speed_kmh"],
                    name="Speed (km/h)",
                    line=dict(color="#135D66", width=2.2),
                    fill="tozeroy",
                    fillcolor="rgba(19, 93, 102, 0.10)",
                )
            )
            fig.update_layout(
                title="Recent Speed Trend (km/h)",
                height=210,
                margin=dict(l=24, r=12, t=32, b=24),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key="map_hist_trend")
