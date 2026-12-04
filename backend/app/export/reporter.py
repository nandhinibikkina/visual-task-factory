"""CSV and PDF report generation for evaluation results."""
from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_csv_report(rows: List[Dict[str, Any]]) -> str:
    output = io.StringIO()
    fieldnames = [
        "evaluation_run_id",
        "image_id",
        "image_title",
        "category",
        "difficulty",
        "reasoning_type",
        "question_id",
        "question_text",
        "provider",
        "model_name",
        "reference_answer",
        "model_answer",
        "is_exact_match",
        "is_numerical_match",
        "is_correct",
        "accuracy_score",
        "explanation",
        "error_analysis",
        "created_at",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in fieldnames})
    return output.getvalue()


def generate_pdf_report(rows: List[Dict[str, Any]], summary: Dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "ReportSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    cell_style = ParagraphStyle(
        "Cell",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#1E293B"),
    )

    elements: List[Any] = []
    elements.append(Paragraph("Visual Task Factory — AI Model Evaluation Report", title_style))
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(
        Paragraph(
            f"Generated: {ts} | Total Evaluated Questions: {summary.get('total_questions', 0)} | "
            f"Overall Accuracy: {summary.get('overall_accuracy', 0.0):.2f}% | "
            f"Exact Match: {summary.get('exact_match_accuracy', 0.0):.2f}%",
            sub_style,
        )
    )

    # Summary KPI table
    kpi_data = [
        ["Metric", "Value"],
        ["Total Evaluated", str(summary.get("total_questions", 0))],
        ["Correct Answers", str(summary.get("correct_count", 0))],
        ["Overall Accuracy", f"{summary.get('overall_accuracy', 0.0):.2f}%"],
        ["Exact Match Accuracy", f"{summary.get('exact_match_accuracy', 0.0):.2f}%"],
        [
            "Numerical Accuracy",
            f"{summary['numerical_accuracy']:.2f}%"
            if summary.get("numerical_accuracy") is not None
            else "N/A",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[2.4 * inch, 1.8 * inch], hAlign="LEFT")
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 16))

    # Detailed Results Table
    table_data: List[List[Any]] = [
        [
            "Image / Category",
            "Question",
            "Model",
            "Reference",
            "Model Answer",
            "Status",
            "Error / Explanation",
        ]
    ]
    for r in rows:
        status_txt = "PASS" if r.get("is_correct") else "FAIL"
        err_or_exp = r.get("error_analysis") or r.get("explanation") or ""
        table_data.append(
            [
                Paragraph(f"<b>{r.get('image_id', '')}</b><br/>{r.get('category', '')} ({r.get('difficulty', '')})", cell_style),
                Paragraph(str(r.get("question_text", ""))[:180], cell_style),
                Paragraph(f"{r.get('provider', '')}<br/>{r.get('model_name', '')}", cell_style),
                Paragraph(str(r.get("reference_answer", "")), cell_style),
                Paragraph(str(r.get("model_answer", "")), cell_style),
                Paragraph(f"<b>{status_txt}</b> ({r.get('accuracy_score', 0):.0f}%)", cell_style),
                Paragraph(str(err_or_exp)[:180], cell_style),
            ]
        )

    col_widths = [1.25 * inch, 2.35 * inch, 1.1 * inch, 1.0 * inch, 1.0 * inch, 0.85 * inch, 2.45 * inch]
    results_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    results_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(results_table)
    doc.build(elements)
    return buffer.getvalue()
