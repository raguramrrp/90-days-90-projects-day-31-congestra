"""Formatting helpers for CONGESTRA UI and reports."""

from __future__ import annotations


def format_hour_label(hour: int) -> str:
    """Format 24-hour integer (0..23) as 12-hour label like '5 PM' or '12 AM'."""
    h = int(hour) % 24
    if h == 0:
        return "12 AM"
    if h < 12:
        return f"{h} AM"
    if h == 12:
        return "12 PM"
    return f"{h - 12} PM"


def format_peak_window(peak_hour: int) -> str:
    """Format a 2-hour peak window starting at peak_hour."""
    return f"{format_hour_label(peak_hour)} – {format_hour_label((peak_hour + 2) % 24)}"
