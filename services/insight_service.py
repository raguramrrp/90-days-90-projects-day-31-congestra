"""Rule-based analytical insight engine for public traffic summaries."""

from __future__ import annotations

from typing import Any

import pandas as pd

from services.traffic_service import add_local_time_columns


def generate_analytical_insights(
    df: pd.DataFrame,
    hotspots_df: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Compute clear, plain-English traffic insights from actual dataset calculations."""
    if df.empty:
        return []

    work = add_local_time_columns(df)
    insights: list[dict[str, Any]] = []

    morning = work[work["hour"].between(8, 10)]
    evening = work[work["hour"].between(17, 19)]
    if not morning.empty and not evening.empty:
        m_ci = float(morning["congestion_index"].mean())
        e_ci = float(evening["congestion_index"].mean())
        if m_ci > 0:
            diff_pct = ((e_ci - m_ci) / m_ci) * 100.0
            direction = "higher" if diff_pct >= 0 else "lower"
            insights.append(
                {
                    "category": "peak_comparison",
                    "headline": f"Congestion is {abs(diff_pct):.0f}% {direction} during evening peak hours.",
                    "trace": f"Evening (5–7 PM) avg {e_ci:.1f}% vs Morning (8–10 AM) avg {m_ci:.1f}%.",
                }
            )

    if "rainfall_mm" in work.columns and work["rainfall_mm"].notna().any():
        rainy = work[work["rainfall_mm"] > 0.5]
        dry = work[work["rainfall_mm"] <= 0.5]
        if len(rainy) >= 10 and len(dry) >= 10 and dry["congestion_index"].mean() > 0:
            r_ci = float(rainy["congestion_index"].mean())
            d_ci = float(dry["congestion_index"].mean())
            diff_pct = ((r_ci - d_ci) / d_ci) * 100.0
            insights.append(
                {
                    "category": "weather_correlation",
                    "headline": f"Rainy conditions show ~{abs(diff_pct):.0f}% {'higher' if diff_pct >= 0 else 'lower'} congestion.",
                    "trace": f"Rainy intervals avg {r_ci:.1f}% vs Dry intervals avg {d_ci:.1f}%.",
                }
            )

    if not hotspots_df.empty:
        top = hotspots_df.iloc[0]
        insights.append(
            {
                "category": "hotspot",
                "headline": f"{top['road_name']} ({top['area_name']}) is the busiest corridor.",
                "trace": f"Average congestion {top['avg_congestion_index']}% during peak hours.",
            }
        )

    wkday = work[~work["is_weekend"]]
    wkend = work[work["is_weekend"]]
    if not wkday.empty and not wkend.empty and wkend["congestion_index"].mean() > 0:
        wd_ci = float(wkday["congestion_index"].mean())
        we_ci = float(wkend["congestion_index"].mean())
        diff_pct = ((wd_ci - we_ci) / we_ci) * 100.0
        insights.append(
            {
                "category": "weekday_weekend",
                "headline": f"Weekday traffic is {abs(diff_pct):.0f}% {'busier' if diff_pct >= 0 else 'lighter'} than weekends.",
                "trace": f"Weekday avg {wd_ci:.1f}% vs Weekend avg {we_ci:.1f}%.",
            }
        )

    return insights
