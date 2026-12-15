
from io import BytesIO

import pandas as pd

from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def generate_excel_report(df):
    """
    Generate an Excel workbook containing:
    1. Invoice register
    2. Supplier spending
    3. Monthly spending
    """

    output = BytesIO()

    if df.empty:
        raise ValueError("No invoice data available for export.")

    report_df = df.copy()

    # Prepare summary data
    supplier_summary = (
        report_df.groupby("supplier", dropna=False)["total"]
        .sum()
        .reset_index()
        .sort_values("total", ascending=False)
    )

    valid_dates = report_df.dropna(subset=["invoice_date"]).copy()

    monthly_summary = (
        valid_dates.groupby(
            valid_dates["invoice_date"].dt.to_period("M")
        )["total"]
        .sum()
        .reset_index()
    )

    monthly_summary["month"] = (
        monthly_summary["invoice_date"].astype(str)
    )

    monthly_summary = monthly_summary[
        ["month", "total"]
    ]

    # Create Excel workbook
    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        report_df.to_excel(
            writer,
            sheet_name="Invoice Register",
            index=False
        )

        supplier_summary.to_excel(
            writer,
            sheet_name="Supplier Summary",
            index=False
        )

        monthly_summary.to_excel(
            writer,
            sheet_name="Monthly Summary",
            index=False
        )

        # Format each worksheet
        for worksheet in writer.sheets.values():

            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            # Header formatting
            for cell in worksheet[1]:

                cell.font = Font(
                    bold=True,
                    color="FFFFFF"
                )

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="1F4E78"
                )

                cell.alignment = Alignment(
                    horizontal="center"
                )

            # Adjust column widths
            for column_cells in worksheet.columns:

                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                column_letter = get_column_letter(
                    column_cells[0].column
                )

                worksheet.column_dimensions[
                    column_letter
                ].width = min(max_length + 3, 35)

    output.seek(0)

    return output.getvalue()


def generate_pdf_report(df, currency="AED"):
    """
    Generate a PDF financial report for one currency.
    """

    if df.empty:
        raise ValueError("No invoice data available for export.")

    output = BytesIO()

    total_invoices = len(df)
    total_spending = df["total"].sum()
    total_vat = df["vat"].sum()
    average_invoice = df["total"].mean()

    supplier_summary = (
        df.groupby("supplier", dropna=False)["total"]
        .sum()
        .reset_index()
        .sort_values("total", ascending=False)
    )

    # PDF document configuration
    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1F4E78"),
        fontSize=20
    )

    story = []

    # Report title
    story.append(
        Paragraph(
            "AI Invoice Automation - Financial Report",
            title_style
        )
    )

    story.append(Spacer(1, 8 * mm))

    story.append(
        Paragraph(
            f"Currency: {currency}",
            styles["Normal"]
        )
    )

    story.append(Spacer(1, 5 * mm))

    # Financial summary
    story.append(
        Paragraph(
            "Business Overview",
            styles["Heading2"]
        )
    )

    summary_data = [
        ["Metric", "Value"],
        ["Total Invoices", str(total_invoices)],
        [
            "Total Spending",
            f"{currency} {total_spending:,.2f}"
        ],
        [
            "Total VAT",
            f"{currency} {total_vat:,.2f}"
        ],
        [
            "Average Invoice",
            f"{currency} {average_invoice:,.2f}"
        ]
    ]

    summary_table = Table(
        summary_data,
        colWidths=[65 * mm, 65 * mm]
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.append(summary_table)
    story.append(Spacer(1, 8 * mm))

    # Invoice details
    story.append(
        Paragraph(
            "Invoice Register",
            styles["Heading2"]
        )
    )

    invoice_columns = [
        "invoice_number",
        "supplier",
        "invoice_date",
        "description",
        "total",
        "vat"
    ]

    available_columns = [
        column for column in invoice_columns
        if column in df.columns
    ]

    invoice_data = [
        [
            "Invoice Number",
            "Supplier",
            "Date",
            "Description",
            "Total",
            "VAT"
        ]
    ]

    for _, row in df.iterrows():

        invoice_data.append([
            str(row.get("invoice_number", "")),
            str(row.get("supplier", "")),
            str(row.get("invoice_date", ""))[:10],
            str(row.get("description", "")),
            f"{currency} {row.get('total', 0):,.2f}",
            f"{currency} {row.get('vat', 0):,.2f}"
        ])

    invoice_table = Table(
        invoice_data,
        repeatRows=1
    )

    invoice_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )

    story.append(invoice_table)
    story.append(Spacer(1, 8 * mm))

    # Supplier summary
    story.append(
        Paragraph(
            "Supplier Spending",
            styles["Heading2"]
        )
    )

    supplier_data = [
        ["Supplier", "Total Spending"]
    ]

    for _, row in supplier_summary.iterrows():

        supplier_data.append([
            str(row["supplier"]),
            f"{currency} {row['total']:,.2f}"
        ])

    supplier_table = Table(
        supplier_data,
        repeatRows=1
    )

    supplier_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )

    story.append(supplier_table)

    document.build(story)

    output.seek(0)

    return output.getvalue()
