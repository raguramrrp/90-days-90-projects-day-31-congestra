"""Overview KPI cards with Lucide SVG icons and data-derived sparklines (no hardcoded series)."""

from __future__ import annotations

from typing import Any

import streamlit as st


_KPI_ICONS = {
    "traffic": "<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='#D97706' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M19 17h2c.6 0 1-.4 1-1v-3c0-.9-.7-1.7-1.5-1.9C18.7 10.6 16 10 16 10s-1.3-1.4-2.2-2.3c-.5-.4-1.1-.7-1.8-.7H5c-.6 0-1.1.4-1.4.9l-1.4 2.9A3.7 3.7 0 0 0 2 12v4c0 .6.4 1 1 1h2'/><circle cx='7' cy='17' r='2'/><path d='M9 17h6'/><circle cx='17' cy='17' r='2'/></svg>",
    "hotspot": "<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='#DC2626' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M3 3v18h18'/><rect x='7' y='10' width='3' height='7'/><rect x='12' y='6' width='3' height='11'/><rect x='17' y='13' width='3' height='4'/></svg>",
    "peak": "<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='#0F766E' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='10'/><polyline points='12 6 12 12 16 14'/></svg>",
    "model": "<svg width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='#15803D' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='23 6 13.5 15.5 8.5 10.5 1 18'/><polyline points='17 6 23 6 23 12'/></svg>",
}


def _sparkline_svg(values: list[float], stroke: str, fill: str) -> str:
    """Build an inline SVG area sparkline strictly from real numeric series."""
    clean = [float(v) for v in values if v is not None]
    if len(clean) < 2:
        return ""
    vmin = min(clean)
    vmax = max(clean)
    span = vmax - vmin if vmax > vmin else 1.0
    w, h = 76, 32
    pts = []
    for i, v in enumerate(clean):
        x = (i / (len(clean) - 1)) * w
        y = h - 4 - ((v - vmin) / span) * (h - 8)
        pts.append(f"{x:.1f},{y:.1f}")
    poly = " ".join(pts)
    area = f"0,{h} {poly} {w},{h}"
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<polygon points="{area}" fill="{fill}" fill-opacity="0.35"/>'
        f'<polyline points="{poly}" stroke="{stroke}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        f"</svg>"
    )


def render_overview_kpis(
    kpis: dict[str, Any],
    hourly_ci_series: list[float],
    hotspot_ci_series: list[float],
    model_class_f1_series: list[float],
) -> None:
    """Render the 4 top KPI cards with actual calculated values and real sparklines."""
    c1, c2, c3, c4 = st.columns(4)

    acc_str = f"{kpis['model_accuracy']:.1f}%" if kpis["model_accuracy"] is not None else "Unavailable"

    cards = [
        (
            c1,
            _KPI_ICONS["traffic"],
            "#FEF3C7",
            "Current Traffic",
            kpis["current_traffic"],
            kpis["traffic_delta_text"],
            _sparkline_svg(hourly_ci_series[-10:], "#F59E0B", "#FDE68A"),
        ),
        (
            c2,
            _KPI_ICONS["hotspot"],
            "#FEE2E2",
            "Congestion Hotspots",
            str(kpis["hotspot_count"]),
            kpis["hotspot_delta_text"],
            _sparkline_svg(hotspot_ci_series[:10], "#EF4444", "#FECACA"),
        ),
        (
            c3,
            _KPI_ICONS["peak"],
            "#CCFBF1",
            "Peak Traffic Period",
            kpis["peak_period"],
            kpis["peak_subtext"],
            _sparkline_svg(hourly_ci_series, "#14B8A6", "#99F6E4"),
        ),
        (
            c4,
            _KPI_ICONS["model"],
            "#DCFCE7",
            "Model Performance",
            acc_str,
            kpis["model_subtext"],
            _sparkline_svg(model_class_f1_series, "#22C55E", "#BBF7D0"),
        ),
    ]

    for col, icon_svg, bg, label, val, delta, svg in cards:
        with col:
            st.markdown(
                f"""
                <div class="kpi-card">
                    <div class="kpi-left">
                        <div class="kpi-icon-box" style="background:{bg};">{icon_svg}</div>
                        <div>
                            <div class="kpi-label">{label}</div>
                            <div class="kpi-value">{val}</div>
                            <div class="kpi-delta">{delta}</div>
                        </div>
                    </div>
                    <div>{svg}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
