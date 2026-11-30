"""CSV and branded ReportLab PDF report generation using filtered application data."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def export_dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def generate_pdf_report(
    report_title: str,
    dataset_name: str,
    date_range_str: str,
    summary_metrics: dict[str, Any],
    table_df: pd.DataFrame,
    notes: str = "",
) -> bytes:
    """Generate a branded CONGESTRA PDF report with metrics, data table, and source notes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CongestraTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#123C42"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "CongestraSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "CongestraSection",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#135D66"),
        spaceBefore=10,
        spaceAfter=6,
    )

    elements = []
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(Paragraph(f"CONGESTRA — {report_title}", title_style))
    elements.append(
        Paragraph(
            f"<b>Dataset:</b> {dataset_name} &nbsp;|&nbsp; "
            f"<b>Window:</b> {date_range_str} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {generated_at}",
            subtitle_style,
        )
    )

    # Summary metrics table
    if summary_metrics:
        elements.append(Paragraph("Key Summary Metrics", section_style))
        metric_rows = [["Metric", "Value"]]
        for k, v in summary_metrics.items():
            metric_rows.append([str(k), str(v)])
        m_table = Table(metric_rows, colWidths=[75 * mm, 100 * mm])
        m_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123C42")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(m_table)
        elements.append(Spacer(1, 8))

    # Data table (capped to top 25 rows for clean PDF layout)
    if table_df is not None and not table_df.empty:
        elements.append(Paragraph("Detailed Records (Top 25 Rows)", section_style))
        trimmed = table_df.head(25).copy()
        cols = list(trimmed.columns)[:7]
        trimmed = trimmed[cols]
        data_rows = [[str(c) for c in cols]]
        for _, row in trimmed.iterrows():
            data_rows.append([str(row[c])[:28] for c in cols])

        col_width = (176 * mm) / max(1, len(cols))
        d_table = Table(data_rows, colWidths=[col_width] * len(cols))
        d_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#135D66")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(d_table)
        elements.append(Spacer(1, 8))

    if notes:
        elements.append(Paragraph("Methodology & Data Source Notes", section_style))
        elements.append(Paragraph(notes, subtitle_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
