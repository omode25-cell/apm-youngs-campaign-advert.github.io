"""Privacy-preserving aggregate PDF reports for the Oyo Youth Connect API."""
from io import BytesIO
from datetime import date
from typing import Iterable

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)


def _summary_table(rows: Iterable[tuple], heading: str) -> Table:
    data = [[heading, "Records"]]
    data.extend([[str(label), int(count)] for label, count in rows] or [["No records yet", 0]])
    table = Table(data, colWidths=[115 * mm, 30 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#163b70")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def build_summary_pdf(*, participant_total: int, feedback_total: int,
                      interests: Iterable[tuple], feedback_categories: Iterable[tuple],
                      weekly_registrations: Iterable[tuple]) -> bytes:
    """Build a PDF from aggregate database rows; never includes direct identifiers."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="Oyo Youth Community Summary",
        author="Oyo Youth Connect",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], alignment=TA_CENTER,
        textColor=colors.HexColor("#163b70"), spaceAfter=5 * mm,
    )
    story = [
        Paragraph("Oyo Youth Community Summary", title_style),
        Paragraph(f"Generated: {date.today().isoformat()}", styles["Normal"]),
        Spacer(1, 7 * mm),
        Paragraph("Participation overview", styles["Heading2"]),
        _summary_table([("Participant registrations", participant_total),
                        ("Feedback submissions", feedback_total)], "Measure"),
        Spacer(1, 7 * mm),
        Paragraph("Areas of interest", styles["Heading2"]),
        _summary_table(interests, "Interest"),
        Spacer(1, 7 * mm),
        Paragraph("Feedback categories", styles["Heading2"]),
        _summary_table(feedback_categories, "Category"),
        Spacer(1, 7 * mm),
        Paragraph("Weekly registration trend (most recent weeks)", styles["Heading2"]),
    ]
    weekly = list(weekly_registrations)
    weekly_frame = pd.DataFrame(weekly, columns=["week_start", "registrations"])
    if not weekly_frame.empty:
        weekly_frame["week_start"] = pd.to_datetime(weekly_frame["week_start"]).dt.strftime("%Y-%m-%d")
        weekly_frame["registrations"] = pd.to_numeric(weekly_frame["registrations"], errors="coerce").fillna(0).astype(int)
        trend_rows = list(weekly_frame.itertuples(index=False, name=None))
    else:
        trend_rows = []
    story.append(_summary_table(trend_rows, "Week starting"))
    story.extend([
        Spacer(1, 8 * mm),
        Paragraph(
            "Privacy note: this report contains aggregate counts only. "
            "It excludes names, email addresses, and free-text participant submissions.",
            styles["Italic"],
        ),
    ])
    doc.build(story)
    return buffer.getvalue()
