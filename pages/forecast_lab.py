"""Module 3 — Public-Friendly Forecast Lab & What-If Scenario Simulator."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import build_probability_donut, build_scenario_comparison_chart
from config.settings import CONGESTION_COLORS
from services.prediction_service import (
    build_latest_segment_features,
    get_active_model_record,
    run_forecast_for_segment,
)
from services.scenario_service import run_what_if_scenario


def render_forecast_lab_page(df: pd.DataFrame, dataset_name: str) -> None:
    """Render clean public Congestion Forecast & What-If Scenario Simulator."""
    if df.empty:
        st.warning("No traffic data available.")
        return

    active_model = get_active_model_record()
    if active_model is None:
        st.warning("Forecasting model is not initialized yet.")
        return

    tab_pred, tab_scen = st.tabs(["Congestion Forecast", "What-If Scenario Simulator"])

    segments = (
        df[["segment_code", "road_name", "area_name"]]
        .drop_duplicates()
        .sort_values("road_name")
        .to_dict(orient="records")
    )
    seg_codes = [s["segment_code"] for s in segments]
    seg_labels = {s["segment_code"]: f"{s['road_name']} ({s['area_name']})" for s in segments}

    with tab_pred:
        col_in, col_out = st.columns([1.05, 1.35], gap="medium")
        with col_in:
            with st.container(border=True):
                st.markdown("#### Check Road Conditions")
                sel_code = st.selectbox(
                    "Road Corridor",
                    options=seg_codes,
                    format_func=lambda c: seg_labels.get(c, c),
                    key="fl_seg_select",
                )
                base_feats = build_latest_segment_features(df, sel_code)

                c_h, c_d = st.columns(2)
                with c_h:
                    hour_val = st.slider("Time of Day (Hour)", 0, 23, int(base_feats.get("hour", 17)), key="fl_hour")
                with c_d:
                    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                    day_idx = st.selectbox(
                        "Day of Week",
                        options=list(range(7)),
                        index=int(base_feats.get("day_of_week", 0)),
                        format_func=lambda i: day_names[i],
                        key="fl_day",
                    )

                c_v, c_s = st.columns(2)
                with c_v:
                    vol_val = st.number_input(
                        "Traffic Volume",
                        min_value=0,
                        max_value=20000,
                        value=int(base_feats.get("traffic_volume", 350)),
                        step=25,
                        key="fl_vol",
                    )
                with c_s:
                    spd_val = st.number_input(
                        "Current Speed (km/h)",
                        min_value=0.0,
                        max_value=150.0,
                        value=float(base_feats.get("average_speed_kmh", 32.0)),
                        step=1.0,
                        key="fl_spd",
                    )

                has_weather = "rainfall_mm" in df.columns and df["rainfall_mm"].notna().any()
                if has_weather:
                    rain_val = st.slider(
                        "Rainfall (mm)",
                        0.0,
                        25.0,
                        float(base_feats.get("rainfall_mm", 0.0)),
                        0.5,
                        key="fl_rain",
                    )
                else:
                    rain_val = None

                run_clicked = st.button("Run Congestion Forecast", type="primary", use_container_width=True)

        with col_out:
            with st.container(border=True):
                st.markdown("#### Forecast Result")
                custom_inputs = dict(base_feats)
                custom_inputs["hour"] = int(hour_val)
                custom_inputs["day_of_week"] = int(day_idx)
                custom_inputs["is_weekend"] = 1 if day_idx >= 5 else 0
                custom_inputs["traffic_volume"] = int(vol_val)
                custom_inputs["average_speed_kmh"] = float(spd_val)
                if rain_val is not None:
                    custom_inputs["rainfall_mm"] = float(rain_val)

                result = run_forecast_for_segment(
                    custom_inputs,
                    model_record=active_model,
                    persist=bool(run_clicked),
                )
                if run_clicked:
                    st.success("Forecast updated.")

                pred_lvl = result["predicted_level"]
                color = CONGESTION_COLORS.get(pred_lvl, "#0F172A")
                st.markdown(
                    f"Expected Traffic (**{result['horizon_minutes']}-min forecast**): "
                    f"<span style='color:{color};font-size:1.25rem;font-weight:700;'>{pred_lvl}</span> "
                    f"· Confidence: **{result['confidence']*100:.0f}%**",
                    unsafe_allow_html=True,
                )

                p_col, d_col = st.columns([1.0, 1.2], vertical_alignment="center")
                with p_col:
                    st.plotly_chart(
                        build_probability_donut(result["probabilities"], pred_lvl),
                        use_container_width=True,
                        config={"displayModeBar": False},
                        key="fl_prob_donut",
                    )
                with d_col:
                    prob_html = ""
                    for lbl in ("Low", "Moderate", "High", "Severe"):
                        pct = round(result["probabilities"].get(lbl, 0.0) * 100.0, 1)
                        dot_color = CONGESTION_COLORS[lbl]
                        prob_html += (
                            f'<div style="display:flex;justify-content:space-between;align-items:center;'
                            f'padding:6px 10px;border-bottom:1px solid #F1F5F9;font-size:0.86rem;">'
                            f'<span><span class="legend-dot" style="background:{dot_color};"></span>{lbl}</span>'
                            f'<b>{pct:.1f}%</b></div>'
                        )
                    st.markdown(prob_html, unsafe_allow_html=True)

    with tab_scen:
        with st.container(border=True):
            st.markdown("#### What-If Traffic Scenario Simulator")
            st.caption("Test how extra traffic, rain, or rush-hour timing could affect congestion.")
            sc1, sc2, sc3, sc4 = st.columns(4)
            with sc1:
                sc_code = st.selectbox(
                    "Corridor",
                    options=seg_codes,
                    format_func=lambda c: seg_labels.get(c, c),
                    key="sc_seg",
                )
            with sc2:
                vol_pct = st.selectbox(
                    "Traffic Change",
                    options=[-20, -10, 0, 10, 20, 30],
                    index=4,
                    format_func=lambda p: f"{p:+d}%",
                    key="sc_vol_pct",
                )
            with sc3:
                sc_day = st.selectbox("Day Type", ["Keep Current", "Weekday", "Weekend"], key="sc_day")
            with sc4:
                sc_peak = st.selectbox("Time Window", ["Keep Current", "Peak (6 PM)", "Off-Peak (11 AM)"], key="sc_peak")

            has_rain = "rainfall_mm" in df.columns and df["rainfall_mm"].notna().any()
            sc_rain = st.slider("Simulated Rainfall (mm)", 0.0, 25.0, 0.0, 0.5, key="sc_rain") if has_rain else None

            if st.button("Run Scenario", type="primary", key="sc_run_btn"):
                base_f = build_latest_segment_features(df, sc_code)
                hour_ov = 18 if sc_peak == "Peak (6 PM)" else (11 if sc_peak == "Off-Peak (11 AM)" else None)
                day_ov = None if sc_day == "Keep Current" else sc_day
                sim = run_what_if_scenario(
                    model_record=active_model,
                    baseline_features=base_f,
                    scenario_name=f"{sc_code} Vol {vol_pct:+d}%",
                    volume_multiplier=1.0 + (vol_pct / 100.0),
                    rainfall_override_mm=sc_rain,
                    day_type_override=day_ov,
                    hour_override=hour_ov,
                    persist=True,
                )
                st.session_state.last_sim_result = sim

            if "last_sim_result" in st.session_state:
                sim = st.session_state.last_sim_result
                r1, r2, r3 = st.columns(3)
                r1.metric("Current Forecast", sim["baseline"]["predicted_level"])
                r2.metric(
                    "Scenario Forecast",
                    sim["scenario"]["predicted_level"],
                    delta="Level Changed" if sim["category_changed"] else "No Change",
                )
                r3.metric("Confidence", f"{sim['scenario']['confidence']*100:.0f}%")
                st.plotly_chart(
                    build_scenario_comparison_chart(
                        sim["baseline"]["probabilities"],
                        sim["scenario"]["probabilities"],
                    ),
                    use_container_width=True,
                    config={"displayModeBar": False},
                    key="sc_comp_chart",
                )
