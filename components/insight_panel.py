"""Key Insights panel rendering traceable calculations with Lucide-style SVG icons."""

from __future__ import annotations

from typing import Any

import streamlit as st


_ICON_STYLES = {
    "peak_comparison": (
        "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='#0F766E' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polyline points='23 6 13.5 15.5 8.5 10.5 1 18'/><polyline points='17 6 23 6 23 12'/></svg>",
        "#CCFBF1",
    ),
    "weather_correlation": (
        "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='#0369A1' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242'/><path d='M16 14v6'/><path d='M8 14v6'/><path d='M12 16v6'/></svg>",
        "#E0F2FE",
    ),
    "hotspot": (
        "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='#DC2626' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z'/><circle cx='12' cy='10' r='3'/></svg>",
        "#FEE2E2",
    ),
    "weekday_weekend": (
        "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='#B45309' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='4' width='18' height='18' rx='2' ry='2'/><line x1='16' y1='2' x2='16' y2='6'/><line x1='8' y1='2' x2='8' y2='6'/><line x1='3' y1='10' x2='21' y2='10'/></svg>",
        "#FEF3C7",
    ),
}

_DEFAULT_ICON = (
    "<svg width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='#135D66' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><circle cx='12' cy='12' r='10'/><line x1='12' y1='16' x2='12' y2='12'/><line x1='12' y1='8' x2='12.01' y2='8'/></svg>",
    "#F1F5F9",
)


def render_insights_list(insights: list[dict[str, Any]], max_items: int = 3) -> None:
    """Render analytical insights with their underlying calculation trace."""
    if not insights:
        st.info("No analytical insights available for the current filter selection.")
        return

    for item in insights[:max_items]:
        svg_icon, bg = _ICON_STYLES.get(item.get("category", ""), _DEFAULT_ICON)
        st.markdown(
            f"""
            <div class="insight-row">
                <div class="insight-icon" style="background:{bg};">{svg_icon}</div>
                <div>
                    <div class="insight-headline">{item['headline']}</div>
                    <div class="insight-trace">{item['trace']}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
