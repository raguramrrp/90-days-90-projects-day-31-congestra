"""Tests for CSV and ReportLab PDF report generation."""

from __future__ import annotations

import pandas as pd

from services.report_service import export_dataframe_to_csv_bytes, generate_pdf_report


def test_csv_and_pdf_export() -> None:
    sample_df = pd.DataFrame(
        [
            {"road_name": "High Ground Road", "avg_ci": 68.4, "severity": "High"},
            {"road_name": "Trivandrum Road", "avg_ci": 42.1, "severity": "Moderate"},
        ]
    )
    csv_bytes = export_dataframe_to_csv_bytes(sample_df)
    assert b"High Ground Road" in csv_bytes

    pdf_bytes = generate_pdf_report(
        report_title="Traffic Overview Report",
        dataset_name="Tirunelveli – Palayamkottai Demo",
        date_range_str="2026-11-16 to 2026-11-30",
        summary_metrics={"Monitored Segments": 15, "Mean CI": "48.2%"},
        table_df=sample_df,
        notes="Test report",
    )
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000
