"""Top header bar and welcome status sub-header using st.html (no Markdown code-block bugs)."""

from __future__ import annotations

from typing import Any

import streamlit as st


_WEATHER_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 2v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="M20 12h2"/>'
    '<path d="m19.07 4.93-1.41 1.41"/><path d="M15.947 12.65a4 4 0 0 0-5.925-4.128"/>'
    '<path d="M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z"/></svg>'
)

_USER_SVG = (
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>'
)


def render_top_header(
    weather_ctx: dict[str, Any],
    selected_city: str,
    last_updated: str,
    is_synthetic: bool,
    dataset_name: str,
    page_title: str = "Welcome to CONGESTRA",
    page_subtitle: str = "Predict. Analyze. Plan for a smoother commute.",
) -> str:
    """Render top search bar, weather context, profile icon, and clean location pill."""
    col_search, col_weather, col_avatar = st.columns([4.5, 2.3, 0.5], vertical_alignment="center")

    with col_search:
        search_query = st.text_input(
            "Search",
            value=st.session_state.get("global_search", ""),
            placeholder="Search roads, areas or insights...",
            label_visibility="collapsed",
            key="global_search_input",
        )
        st.session_state.global_search = search_query

    with col_weather:
        if weather_ctx.get("available"):
            temp = int(round(float(weather_ctx["temperature_c"])))
            cond = weather_ctx["condition"]
            city = weather_ctx["city"]
            st.html(
                f'<div class="congestra-weather-pill" style="width:100%;justify-content:center;">'
                f'{_WEATHER_SVG}'
                f'<div><span style="font-weight:700;color:#0F172A;">{temp}°C</span>'
                f'<span style="color:#64748B;font-size:0.76rem;margin-left:6px;">{cond} &nbsp;|&nbsp; {city}</span></div>'
                f'</div>'
            )
        else:
            st.html(
                f'<div class="congestra-weather-pill" style="width:100%;justify-content:center;">'
                f'<span style="color:#64748B;font-size:0.78rem;">{selected_city}</span>'
                f'</div>'
            )

    with col_avatar:
        st.html(
            f'<div style="width:36px;height:36px;border-radius:50%;background:#135D66;color:#FFFFFF;'
            f'display:flex;align-items:center;justify-content:center;margin-left:auto;">{_USER_SVG}</div>'
        )

    sub_left, sub_right = st.columns([3.5, 2.0], vertical_alignment="center")
    with sub_left:
        st.html(
            f'<div style="display:flex;align-items:center;gap:12px;margin:2px 0 8px 0;">'
            f'<svg width="30" height="28" viewBox="0 0 30 28" fill="none" xmlns="http://www.w3.org/2000/svg">'
            f'<rect x="2" y="10" width="3" height="8" rx="1.5" fill="#135D66"/>'
            f'<rect x="8" y="6" width="3" height="16" rx="1.5" fill="#135D66"/>'
            f'<rect x="14" y="2" width="3" height="24" rx="1.5" fill="#135D66"/>'
            f'<rect x="20" y="7" width="3" height="14" rx="1.5" fill="#135D66"/>'
            f'<rect x="26" y="11" width="3" height="6" rx="1.5" fill="#135D66"/>'
            f'</svg>'
            f'<div><div style="font-size:1.32rem;font-weight:700;color:#0F172A;line-height:1.15;">{page_title}</div>'
            f'<div style="font-size:0.82rem;color:#64748B;margin-top:2px;">{page_subtitle}</div></div></div>'
        )

    with sub_right:
        st.html(
            f'<div style="display:flex;justify-content:flex-end;margin-bottom:8px;">'
            f'<div class="congestra-status-pill">'
            f'<span class="status-dot-demo"></span>'
            f'<span style="font-weight:600;color:#0F172A;">{selected_city}</span>'
            f'<span style="color:#CBD5E1;">|</span>'
            f'<span>Updated: {last_updated}</span>'
            f'</div></div>'
        )

    return search_query
