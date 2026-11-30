"""Module 1 — Public Overview Dashboard matching the CONGESTRA reference layout."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from components.charts import (
    build_congestion_heatmap,
    build_next_hour_forecast_chart,
    build_probability_donut,
    build_traffic_trends_chart,
)
from components.insight_panel import render_insights_list
from components.kpi_cards import render_overview_kpis
from components.traffic_map import render_folium_traffic_map
from config.settings import CONGESTION_COLORS
from database.repository import list_model_versions
from services.prediction_service import (
    build_latest_segment_features,
    compute_road_trend_and_forecast,
    get_active_model_record,
    run_forecast_for_segment,
)
from services.traffic_service import compute_heatmap_matrix, compute_hourly_trends


_MAP_PIN_SVG = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='#135D66' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z'/><circle cx='12' cy='10' r='3'/></svg>"
_TREND_SVG = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='#135D66' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='23 6 13.5 15.5 8.5 10.5 1 18'/><polyline points='17 6 23 6 23 12'/></svg>"
_HEATMAP_SVG = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='#EF4444' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='3' width='7' height='7'/><rect x='14' y='3' width='7' height='7'/><rect x='14' y='14' width='7' height='7'/><rect x='3' y='14' width='7' height='7'/></svg>"
_INSIGHT_SVG = "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='#F59E0B' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='10'/><line x1='12' y1='16' x2='12' y2='12'/><line x1='12' y1='8' x2='12.01' y2='8'/></svg>"


def _risk_badge_class(level: str) -> str:
    return {
        "Low": "risk-low",
        "Moderate": "risk-moderate",
        "High": "risk-high",
        "Severe": "risk-severe",
    }.get(level, "risk-moderate")


def render_overview_page(
    df: pd.DataFrame,
    kpis: dict[str, Any],
    hotspots_df: pd.DataFrame,
    insights: list[dict[str, Any]],
) -> None:
    """Render the clean public Overview dashboard."""
    if df.empty:
        st.warning("No traffic records match your current search.")
        return

    hourly_all = compute_hourly_trends(df, window_mode="7D")
    hourly_ci_series = hourly_all["current_ci"].dropna().tolist()
    hotspot_ci_series = hotspots_df["avg_congestion_index"].tolist() if not hotspots_df.empty else []

    models_df = list_model_versions()
    model_f1_series: list[float] = []
    if not models_df.empty:
        active = models_df[models_df["status"] == "active"]
        row = active.iloc[0] if not active.empty else models_df.iloc[0]
        cw = (row.get("metrics_json") or {}).get("class_wise", {})
        model_f1_series = [float(cw[k]["f1_score"]) for k in ("Low", "Moderate", "High", "Severe") if k in cw]

    render_overview_kpis(kpis, hourly_ci_series, hotspot_ci_series, model_f1_series)

    available_segments = (
        df[["segment_code", "road_name", "road_category"]]
        .drop_duplicates()
        .sort_values("road_name")
        .to_dict(orient="records")
    )
    codes = [s["segment_code"] for s in available_segments]
    if st.session_state.get("selected_segment_code") not in codes:
        st.session_state.selected_segment_code = codes[0]

    # Row 2: Map (~66%) + Selected Road Segment (~34%)
    col_map, col_sel = st.columns([2.05, 1.05], gap="medium")

    with col_map:
        with st.container(border=True):
            h_left, h_mid, h_right = st.columns([1.6, 2.4, 1.1], vertical_alignment="center")
            with h_left:
                st.html(f"<div class='congestra-card-title'>{_MAP_PIN_SVG} Traffic Map</div>")
            with h_mid:
                st.html(
                    '<div class="legend-inline">'
                    '<span><span class="legend-dot" style="background:#22C55E;"></span>Low</span>'
                    '<span><span class="legend-dot" style="background:#F59E0B;"></span>Moderate</span>'
                    '<span><span class="legend-dot" style="background:#F97316;"></span>High</span>'
                    '<span><span class="legend-dot" style="background:#EF4444;"></span>Severe</span>'
                    '</div>'
                )
            with h_right:
                if st.button("View Full Map →", key="ov_full_map", use_container_width=True):
                    st.session_state.active_page = "Traffic Map"
                    st.session_state.hotspot_mode = False
                    st.rerun()

            clicked_code = render_folium_traffic_map(
                df,
                selected_segment_code=st.session_state.selected_segment_code,
                height=395,
                map_key="overview_folium_map",
            )
            if clicked_code and clicked_code != st.session_state.selected_segment_code:
                st.session_state.selected_segment_code = clicked_code
                st.rerun()

    with col_sel:
        with st.container(border=True):
            sel_code = st.session_state.selected_segment_code
            label_map = {s["segment_code"]: s["road_name"] for s in available_segments}
            chosen = st.selectbox(
                "Selected Road Segment",
                options=codes,
                index=codes.index(sel_code),
                format_func=lambda c: label_map.get(c, c),
                key="ov_road_select",
                label_visibility="collapsed",
            )
            if chosen != sel_code:
                st.session_state.selected_segment_code = chosen
                st.rerun()

            feats = build_latest_segment_features(df, sel_code)
            active_model = get_active_model_record()

            if feats and active_model:
                forecast = run_forecast_for_segment(feats, model_record=active_model, persist=False)
                pred_lvl = forecast["predicted_level"]
                probs = forecast["probabilities"]
                horizon_min = forecast.get("horizon_minutes", 15)
                traj_df = compute_road_trend_and_forecast(df, sel_code, model_record=active_model)
                forecast_ready = True
            else:
                pred_lvl = "Unavailable"
                probs = {}
                horizon_min = None
                traj_df = compute_road_trend_and_forecast(df, sel_code, model_record=None)
                forecast_ready = False

            badge_cls = _risk_badge_class(pred_lvl)
            risk_text = f"{pred_lvl} Risk" if pred_lvl != "Unavailable" else "Unavailable"
            st.html(
                f'<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;">'
                f'<span style="font-size:0.84rem;font-weight:600;color:#475569;">Selected Road</span>'
                f'<span class="risk-badge {badge_cls}">{risk_text}</span></div>'
                f'<div style="font-size:1.14rem;font-weight:700;color:#0F172A;margin-bottom:2px;">{feats.get("road_name", sel_code)}</div>'
                f'<div style="font-size:0.76rem;color:#64748B;margin-bottom:8px;">'
                f'{feats.get("road_category", "Road")} &middot; Avg Speed: {feats.get("average_speed_kmh", 0):.1f} km/h</div>'
            )

            if forecast_ready:
                st.html(
                    f'<div style="font-size:0.76rem;color:#64748B;margin-bottom:4px;">Congestion Probability ({horizon_min} min forecast)</div>'
                )
                g_col, l_col = st.columns([1.05, 1.0], vertical_alignment="center")
                with g_col:
                    st.plotly_chart(
                        build_probability_donut(probs, pred_lvl),
                        use_container_width=True,
                        config={"displayModeBar": False},
                        key="ov_prob_donut",
                    )
                with l_col:
                    prob_html = ""
                    for lbl in ("Low", "Moderate", "High", "Severe"):
                        pct = round(probs.get(lbl, 0.0) * 100.0)
                        dot_color = CONGESTION_COLORS[lbl]
                        prob_html += (
                            f'<div style="display:flex;justify-content:space-between;font-size:0.79rem;margin-bottom:4px;">'
                            f'<span><span class="legend-dot" style="background:{dot_color};"></span>{lbl}</span>'
                            f'<b>{pct}%</b></div>'
                        )
                    st.html(prob_html)
            else:
                st.info("Forecast unavailable.")

            st.html(
                '<div style="font-size:0.78rem;font-weight:600;color:#334155;margin-top:4px;">Recent &amp; Forecast Trend</div>'
            )
            st.plotly_chart(
                build_next_hour_forecast_chart(traj_df),
                use_container_width=True,
                config={"displayModeBar": False},
                key="ov_next_hour_chart",
            )

    # Row 3: Traffic Trends | Congestion Heatmap | Key Insights
    col_tr, col_hm, col_in = st.columns([1.05, 1.15, 0.95], gap="medium")

    with col_tr:
        with st.container(border=True):
            t_hdr, t_btn = st.columns([1.2, 1.4], vertical_alignment="center")
            with t_hdr:
                st.html(f"<div class='congestra-card-title'>{_TREND_SVG} Traffic Trends</div>")
            with t_btn:
                trend_win = st.radio(
                    "Window",
                    ["Today", "7D", "30D"],
                    horizontal=True,
                    label_visibility="collapsed",
                    key="ov_trend_window",
                )
            trends_df = compute_hourly_trends(df, window_mode=trend_win)
            st.plotly_chart(
                build_traffic_trends_chart(
                    trends_df,
                    peak_hour=int(kpis.get("peak_hour", 17)),
                    metric="Congestion Index (%)",
                ),
                use_container_width=True,
                config={"displayModeBar": False},
                key="ov_trends_chart",
            )

    with col_hm:
        with st.container(border=True):
            h_hdr, h_btn = st.columns([1.3, 1.3], vertical_alignment="center")
            with h_hdr:
                st.html(f"<div class='congestra-card-title'>{_HEATMAP_SVG} Congestion Heatmap</div>")
            with h_btn:
                hm_win = st.radio(
                    "Heatmap Window",
                    ["24H", "7D", "30D"],
                    index=1,
                    horizontal=True,
                    label_visibility="collapsed",
                    key="ov_hm_window",
                )
            hm_matrix = compute_heatmap_matrix(df, window_mode=hm_win)
            st.plotly_chart(
                build_congestion_heatmap(hm_matrix),
                use_container_width=True,
                config={"displayModeBar": False},
                key="ov_heatmap_chart",
            )
            st.html(
                '<div style="display:flex;align-items:center;justify-content:center;gap:8px;font-size:0.72rem;color:#64748B;margin-top:-6px;">'
                '<span>Low</span>'
                '<div style="width:140px;height:7px;border-radius:4px;background:linear-gradient(90deg,#22C55E,#EAB308,#F97316,#EF4444);"></div>'
                '<span>Severe</span></div>'
            )

    with col_in:
        with st.container(border=True):
            i_hdr, i_btn = st.columns([1.5, 1.0], vertical_alignment="center")
            with i_hdr:
                st.html(f"<div class='congestra-card-title'>{_INSIGHT_SVG} Key Insights</div>")
            with i_btn:
                if st.button("View Details →", key="ov_view_insights", use_container_width=True):
                    st.session_state.active_page = "Trend Analysis"
                    st.rerun()
            render_insights_list(insights, max_items=3)
