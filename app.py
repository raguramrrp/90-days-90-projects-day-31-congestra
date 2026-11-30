"""CONGESTRA — Predictive Traffic Analytics (Main Streamlit Entrypoint)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from components.header import render_top_header
from components.sidebar import render_sidebar
from config.settings import ASSETS_DIR
from database.repository import list_datasets, list_model_versions, load_traffic_dataframe
from pages.forecast_lab import render_forecast_lab_page
from pages.overview import render_overview_page
from pages.traffic_map import render_traffic_map_page
from pages.trend_analysis import render_trend_analysis_page
from services.hotspot_service import detect_hotspots
from services.insight_service import generate_analytical_insights
from services.traffic_service import (
    compute_overview_kpis,
    ensure_app_initialized,
    get_weather_context,
)


st.set_page_config(
    page_title="CONGESTRA — Predictive Traffic Analytics",
    page_icon="CONGESTRA",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _inject_styles() -> None:
    css_path = Path(ASSETS_DIR) / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def main() -> None:
    """Initialize state, load active dataset, and route to the selected CONGESTRA module."""
    _inject_styles()

    if "app_initialized" not in st.session_state:
        with st.spinner("Loading CONGESTRA traffic network..."):
            ensure_app_initialized()
        st.session_state.app_initialized = True

    qp_page = st.query_params.get("page")
    if qp_page in ("Overview", "Traffic Map", "Forecast Lab", "Trend Analysis") and "qp_applied" not in st.session_state:
        st.session_state.active_page = qp_page
        st.session_state.qp_applied = True

    active_page = render_sidebar()

    datasets = list_datasets()
    if not datasets:
        st.error("No datasets available in the database.")
        return

    if "active_dataset" not in st.session_state or st.session_state.active_dataset not in datasets:
        st.session_state.active_dataset = datasets[0]

    dataset_name = st.session_state.active_dataset
    df = load_traffic_dataframe(dataset_name=dataset_name)
    models_df = list_model_versions()
    weather_ctx = get_weather_context(df)
    city = weather_ctx.get("city", "Tirunelveli (Palayamkottai)") if weather_ctx.get("available") else (
        str(df["city"].iloc[0]) if not df.empty else "Tirunelveli (Palayamkottai)"
    )

    hotspots_df = detect_hotspots(df)
    kpis = compute_overview_kpis(df, hotspots_df, models_df)

    page_titles = {
        "Overview": ("Welcome to CONGESTRA", "Predict. Analyze. Plan for a smoother commute."),
        "Traffic Map": ("Tirunelveli – Palayamkottai Traffic Map", "Explore live-style corridor speeds, congestion levels, and forecasts."),
        "Forecast Lab": ("Forecast Lab & Scenario Simulator", "Check expected road congestion and test what-if traffic changes."),
        "Trend Analysis": ("Traffic Trends & Peak Hours", "Explore hourly, daily, and weekday vs. weekend congestion patterns."),
    }
    title, subtitle = page_titles.get(active_page, page_titles["Overview"])

    search_query = render_top_header(
        weather_ctx=weather_ctx,
        selected_city=city,
        last_updated=kpis["last_updated"],
        is_synthetic=kpis["is_synthetic"],
        dataset_name=dataset_name,
        page_title=title,
        page_subtitle=subtitle,
    )

    filtered_df = df
    if search_query and search_query.strip():
        q = search_query.strip().lower()
        mask = (
            df["road_name"].str.lower().str.contains(q, na=False)
            | df["area_name"].str.lower().str.contains(q, na=False)
            | df["segment_code"].str.lower().str.contains(q, na=False)
            | df["road_category"].str.lower().str.contains(q, na=False)
        )
        filtered_df = df[mask].copy()
        if filtered_df.empty:
            st.warning(f"No road segments matched '{search_query}'. Showing all roads.")
            filtered_df = df

    filtered_hotspots = detect_hotspots(filtered_df)
    filtered_kpis = compute_overview_kpis(filtered_df, filtered_hotspots, models_df)
    insights = generate_analytical_insights(filtered_df, filtered_hotspots)

    if active_page == "Overview":
        render_overview_page(filtered_df, filtered_kpis, filtered_hotspots, insights)
    elif active_page == "Traffic Map":
        render_traffic_map_page(filtered_df)
    elif active_page == "Forecast Lab":
        render_forecast_lab_page(filtered_df, dataset_name)
    elif active_page == "Trend Analysis":
        render_trend_analysis_page(filtered_df)


if __name__ == "__main__":
    main()
