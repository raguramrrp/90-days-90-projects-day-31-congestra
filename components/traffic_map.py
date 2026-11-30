"""Interactive OpenStreetMap / Folium geospatial traffic map component."""

from __future__ import annotations

from typing import Any

import folium
import pandas as pd
from streamlit_folium import st_folium

from config.settings import CONGESTION_COLORS
from ml.congestion_labels import classify_congestion


def render_folium_traffic_map(
    df: pd.DataFrame,
    selected_segment_code: str | None = None,
    height: int = 330,
    map_key: str = "overview_map",
) -> str | None:
    """Render an interactive OpenStreetMap traffic map and return clicked segment_code if any."""
    if df.empty:
        return None

    latest_ts = df["observed_at"].max()
    latest_df = (
        df.sort_values("observed_at")
        .groupby("segment_code", as_index=False)
        .last()
    )

    center_lat = float(latest_df["start_lat"].mean())
    center_lon = float(latest_df["start_lon"].mean())

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles="OpenStreetMap",
        attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        control_scale=True,
        prefer_canvas=True,
    )

    for row in latest_df.to_dict(orient="records"):
        code = str(row["segment_code"])
        name = str(row["road_name"])
        ci = float(row["congestion_index"])
        level = str(row.get("congestion_level") or classify_congestion(ci))
        color = CONGESTION_COLORS.get(level, "#64748B")
        is_sel = code == selected_segment_code

        geom = row.get("geometry_geojson")
        if isinstance(geom, dict) and geom.get("type") == "LineString" and geom.get("coordinates"):
            latlon_coords = [[c[1], c[0]] for c in geom["coordinates"]]
        else:
            latlon_coords = [
                [float(row["start_lat"]), float(row["start_lon"])],
                [float(row["end_lat"]), float(row["end_lon"])],
            ]

        tooltip_html = (
            f"<b>{name}</b> ({code})<br/>"
            f"Status: <b>{level}</b> (CI: {ci:.1f}%)<br/>"
            f"Speed: {float(row['average_speed_kmh']):.1f} km/h | Vol: {int(row['traffic_volume'])}"
        )

        folium.PolyLine(
            locations=latlon_coords,
            color=color,
            weight=7 if is_sel else 4.5,
            opacity=0.95 if is_sel else 0.80,
            tooltip=tooltip_html,
        ).add_to(m)

        mid_idx = len(latlon_coords) // 2
        mid_pt = latlon_coords[mid_idx]

        if is_sel:
            folium.CircleMarker(
                location=mid_pt,
                radius=15,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.22,
                weight=2,
            ).add_to(m)
            folium.Marker(
                location=mid_pt,
                tooltip=f"{code}: {name}",
                popup=folium.Popup(
                    f"<b>{level} Congestion</b><br/>{name}<br/>CI: {ci:.0f}%",
                    max_width=220,
                ),
                icon=folium.Icon(color="red" if level in ("High", "Severe") else "cadetblue", icon="exclamation-sign"),
            ).add_to(m)
        else:
            folium.CircleMarker(
                location=mid_pt,
                radius=5,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.9,
                tooltip=f"{code}: {name} ({level})",
            ).add_to(m)

    map_state: dict[str, Any] = st_folium(
        m,
        height=height,
        use_container_width=True,
        key=map_key,
        returned_objects=["last_object_clicked_tooltip"],
    )

    clicked = (map_state or {}).get("last_object_clicked_tooltip")
    if isinstance(clicked, str):
        for code in latest_df["segment_code"].astype(str).tolist():
            if code in clicked:
                return code
    return None
