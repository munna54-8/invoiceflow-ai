import streamlit as st
import tempfile

from pathlib import Path
from decimal import Decimal, InvalidOperation

import plotly.express as px

from src.document_reader import extract_text_from_pdf
from src.invoice_extractor import Invoice
from src.ai_extractor import extract_invoice_with_ai
from src.validator import validate_invoice

from src.database import (
    init_db,
    invoice_exists,
    save_invoice,
    get_all_invoices
)

from src.analytics import (
    load_invoice_data,
    calculate_invoice_metrics,
    get_monthly_spending,
    get_supplier_spending
)

from src.report_generator import (
    generate_excel_report,
    generate_pdf_report
)


# ==================================================
# 1. CACHED REPORT GENERATION
# ==================================================

@st.cache_data(show_spinner=False)
def cached_excel_report(df):
    return generate_excel_report(df)


@st.cache_data(show_spinner=False)
def cached_pdf_report(df, currency):
    return generate_pdf_report(df, currency)


# ==================================================
# 2. APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="InvoiceFlow | Invoice Management",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.8rem;
        padding-bottom: 3rem;
        max-width: 1380px;
    }

    h1, h2, h3 {
        color: #172B4D;
    }

    div[data-testid="stMetric"] {
        background: #F8FAFC;
        border: 1px solid #E8EDF3;
        padding: 16px 18px;
        border-radius: 12px;
    }

    div[data-testid="stMetricLabel"] {
        color: #64748B;
    }

    div[data-testid="stMetricValue"] {
        color: #172B4D;
    }

    div.stButton > button,
    div.stDownloadButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 42px;
    }

    section[data-testid="stSidebar"] {
        background: #F8FAFC;
    }

    [data-testid="stFileUploader"] {
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

init_db()
def format_compact_currency(amount, currency):
    amount = float(amount or 0)

    if abs(amount) >= 1_000_000:
        value = f"{amount / 1_000_000:.2f}M"
    elif abs(amount) >= 1_000:
        value = f"{amount / 1_000:.2f}K"
    else:
        value = f"{amount:,.2f}"

    return f"{currency} {value}"


# ==================================================
# 3. SESSION STATE
# ==================================================


defaults = {
    "invoice": None,
    "validation_errors": [],
    "validation_attempted": False,
    "invoice_saved": False,
    "processed_filename": "",
    "review_version": 0,
    "navigation": "Overview",

    # Multiple invoice upload queue
    "upload_queue": [],
    "queue_index": 0,
    "queue_results": []
}


for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def navigate_to(page_name):
    """Change the selected page through a navigation button."""
    st.session_state["navigation"] = page_name


# ==================================================
# 4. NAVIGATION
# ==================================================

pages = ["Overview", "Invoices", "Analytics", "Reports"]

with st.sidebar:
    st.markdown("## 📄 InvoiceFlow")
    st.caption("AI invoice management")
    st.divider()

    page = st.radio(
        "MENU",
        pages,
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()
    st.caption("AI Invoice Automation")
    st.caption("Version 1.1")



# ==================================================
# 5. OVERVIEW DASHBOARD
# ==================================================

if page == "Overview":

    analytics_df = load_invoice_data()

    st.title("Overview")
    st.caption("Your invoice activity and business summary.")

    if analytics_df.empty:

        st.markdown("### Manage your invoices in one place")
        st.write(
            "Upload supplier invoices and let AI extract the details. "
            "Review the information, validate it and approve it "
            "before saving."
        )

        st.divider()

        left, right = st.columns([1.35, 1])

        with left:
            st.markdown("#### Get started")
            st.write(
                "Upload a digital or scanned PDF invoice. "
                "InvoiceFlow will extract the information for your review."
            )

            st.button(
                "Upload your first invoice",
                type="primary",
                width="stretch",
                on_click=navigate_to,
                args=("Invoices",)
            )

            st.caption("Supported format: PDF")

        with right:
            st.markdown("#### How it works")
            st.markdown(
                """
                1. **Upload** your invoice PDF.
                2. **Extract** details using AI and OCR.
                3. **Review** the extracted information.
                4. **Validate** invoice details and totals.
                5. **Approve** and save the invoice.
                """
            )

    else:

        currencies = sorted(
            analytics_df["currency"].dropna().unique().tolist()
        )

        if not currencies:
            st.warning("No currency information is available.")

        else:
            selected_currency = st.selectbox(
                "Currency",
                currencies,
                key="overview_currency"
            )

            dashboard_df = analytics_df[
                analytics_df["currency"] == selected_currency
            ].copy()

            metrics = calculate_invoice_metrics(dashboard_df)

            # KPI CARDS
            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Invoices",
                metrics["invoice_count"]
            )

            col2.metric(
                "Total spending",
                format_compact_currency(
                    metrics["total_spending"],
                    selected_currency
                ),
                help=(
                    f"Exact amount: {selected_currency} "
                    f"{metrics['total_spending']:,.2f}"
                )
            )

            col3.metric(
                "Total VAT",
                format_compact_currency(
                    metrics["total_vat"],
                    selected_currency
                ),
                help=(
                    f"Exact amount: {selected_currency} "
                    f"{metrics['total_vat']:,.2f}"
                )
            )

            col4.metric(
                "Average invoice",
                format_compact_currency(
                    metrics["average_invoice_value"],
                    selected_currency
                ),
                help=(
                    f"Exact amount: {selected_currency} "
                    f"{metrics['average_invoice_value']:,.2f}"
                )
            )

            st.divider()

            # UPLOAD ACTION
            col_action, col_note = st.columns([1, 2])

            with col_action:
                st.button(
                    "Upload invoice",
                    type="primary",
                    width="stretch",
                    on_click=navigate_to,
                    args=("Invoices",)
                )

            with col_note:
                st.caption(
                    "Upload a new invoice, review the extracted details "
                    "and approve it before saving."
                )

            st.divider()

            # RECENT INVOICES
            st.subheader("Recent invoices")
            st.caption("Your five most recently approved invoices.")

            recent_df = dashboard_df.head(5).copy()

            recent_df["invoice_date"] = (
                recent_df["invoice_date"]
                .dt.strftime("%d %b %Y")
                .fillna("—")
            )

            recent_df["total"] = recent_df["total"].apply(
                lambda amount: (
                    f"{selected_currency} {float(amount):,.2f}"
                    if amount is not None and amount == amount
                    else "—"
                )
            )

            recent_df = recent_df.rename(
                columns={
                    "invoice_number": "Invoice number",
                    "supplier": "Supplier",
                    "invoice_date": "Invoice date",
                    "total": "Total amount"
                }
            )

            display_columns = [
                "Invoice number",
                "Supplier",
                "Invoice date",
                "Total amount"
            ]

            st.dataframe(
                recent_df[display_columns],
                width="stretch",
                hide_index=True
            )

            st.button(
                "View all invoices",
                on_click=navigate_to,
                args=("Invoices",)
            )



# ==================================================
# 6. INVOICES: UPLOAD, REVIEW AND REGISTER
# ==================================================

elif page == "Invoices":

    st.title("Invoices")
    st.caption(
        "Upload invoices, review AI-extracted details and manage saved records."
    )

    st.subheader("Upload a new invoice")

    st.write(
        "Choose a digital or scanned PDF invoice. "
        "Gemini will extract the invoice information for your review."
    )

    uploaded_file = st.file_uploader(
        "Choose invoice PDF",
        type=["pdf"],
        help="Upload one PDF invoice at a time."
    )

    if st.button(
        "Process invoice",
        type="primary",
        width="stretch"
    ):

        if uploaded_file is None:
            st.warning("Please upload an invoice PDF first.")

        else:
            temp_path = None

            try:
                with st.spinner(
                    "Reading the PDF and extracting invoice information..."
                ):
                    with tempfile.NamedTemporaryFile(
                        suffix=".pdf",
                        delete=False
                    ) as temp_file:
                        temp_file.write(uploaded_file.getvalue())
                        temp_path = temp_file.name

                    extracted_text = extract_text_from_pdf(temp_path)

                    if (
                        extracted_text.startswith("ERROR:")
                        or extracted_text.startswith("NO_TEXT_FOUND:")
                    ):
                        st.session_state["invoice"] = None
                        st.session_state["validation_attempted"] = False
                        st.error(extracted_text)

                    else:
                        try:
                            invoice = extract_invoice_with_ai(extracted_text)

                        except Exception as error:
                            st.session_state["invoice"] = None
                            st.session_state["validation_attempted"] = False
                            st.error(f"Gemini extraction failed: {error}")

                        else:
                            st.session_state["invoice"] = invoice
                            st.session_state["validation_errors"] = []
                            st.session_state["validation_attempted"] = False
                            st.session_state["invoice_saved"] = False
                            st.session_state["processed_filename"] = uploaded_file.name
                            st.session_state["review_version"] += 1

                            st.success(
                                "Invoice extracted successfully. "
                                "Review the information below."
                            )

            except Exception as error:
                st.error(f"Invoice processing failed: {error}")

            finally:
                if temp_path and Path(temp_path).exists():
                    Path(temp_path).unlink()

    # ----------------------------------------------
    # REVIEW EXTRACTED INVOICE
    # ----------------------------------------------

    if st.session_state["invoice"] is not None:

        invoice = st.session_state["invoice"]
        version = st.session_state["review_version"]

        st.divider()
        st.subheader("Review extracted information")
        st.caption(
            f"Source file: {st.session_state['processed_filename']}"
        )

        st.info(
            "AI extraction can make mistakes. Check every field before "
            "validating and approving this invoice."
        )

        with st.form(f"invoice_review_form_{version}"):

            col1, col2 = st.columns(2)

            with col1:
                invoice_number = st.text_input(
                    "Invoice number",
                    value=invoice.invoice_number or "",
                    key=f"invoice_number_{version}"
                )

                supplier = st.text_input(
                    "Supplier",
                    value=invoice.supplier or "",
                    key=f"supplier_{version}"
                )

                invoice_date = st.date_input(
                    "Invoice date",
                    value=invoice.invoice_date,
                    key=f"invoice_date_{version}"
                )

                description = st.text_input(
                    "Description",
                    value=invoice.description or "",
                    key=f"description_{version}"
                )

                quantity = st.text_input(
                    "Quantity",
                    value=str(invoice.quantity or ""),
                    key=f"quantity_{version}"
                )

            with col2:
                unit_price = st.text_input(
                    "Unit price",
                    value=str(invoice.unit_price or ""),
                    key=f"unit_price_{version}"
                )

                vat = st.text_input(
                    "VAT",
                    value=str(invoice.vat or ""),
                    key=f"vat_{version}"
                )

                total = st.text_input(
                    "Total",
                    value=str(invoice.total or ""),
                    key=f"total_{version}"
                )

                currencies = ["AED", "USD", "EUR", "GBP"]
                currency_index = (
                    currencies.index(invoice.currency)
                    if invoice.currency in currencies
                    else 0
                )

                currency = st.selectbox(
                    "Currency",
                    currencies,
                    index=currency_index,
                    key=f"currency_{version}"
                )

            submitted = st.form_submit_button(
                "Save changes and validate",
                type="primary",
                width="stretch"
            )

        # ------------------------------------------
        # VALIDATION
        # ------------------------------------------

        if submitted:
            try:
                def convert_decimal(value):
                    value = value.strip().replace(",", "")
                    if not value:
                        return None
                    return Decimal(value)

                edited_invoice = Invoice(
                    invoice_number=invoice_number.strip() or None,
                    supplier=supplier.strip() or None,
                    invoice_date=invoice_date,
                    description=description.strip() or None,
                    quantity=convert_decimal(quantity),
                    unit_price=convert_decimal(unit_price),
                    vat=convert_decimal(vat),
                    total=convert_decimal(total),
                    currency=currency
                )

                errors = validate_invoice(edited_invoice)

                st.session_state["invoice"] = edited_invoice
                st.session_state["validation_errors"] = errors
                st.session_state["validation_attempted"] = True
                st.session_state["invoice_saved"] = False

            except InvalidOperation:
                st.error(
                    "Invalid number. Check quantity, unit price, VAT and total."
                )

            except Exception as error:
                st.error(f"Validation error: {error}")

        # ------------------------------------------

        # ------------------------------------------
        # VALIDATION RESULTS AND APPROVAL
        # ------------------------------------------

        if st.session_state["validation_attempted"]:

            current_invoice = st.session_state["invoice"]
            errors = st.session_state["validation_errors"]

            st.divider()
            st.subheader("Validation results")

            if errors:
                st.error("Validation failed.")

                for error in errors:
                    st.write(f"- {error}")

            else:
                st.success("Validation passed.")

                if st.session_state["invoice_saved"]:
                    st.success(
                        "Invoice approved and saved successfully."
                    )

                else:
                    duplicate = invoice_exists(
                        current_invoice.supplier,
                        current_invoice.invoice_number
                    )

                    if duplicate:
                        st.warning(
                            "This invoice already exists in the database."
                        )

                    else:
                        st.warning(
                            "Review the details carefully before approval. "
                            "The invoice will be saved to your database."
                        )

                        if st.button(
                            "Approve and save invoice",
                            type="primary",
                            width="stretch"
                        ):

                            # Revalidate immediately before saving
                            final_errors = validate_invoice(
                                current_invoice
                            )

                            if final_errors:
                                st.session_state["validation_errors"] = (
                                    final_errors
                                )

                                st.error(
                                    "Approval blocked. "
                                    "The invoice failed final validation."
                                )

                                for error in final_errors:
                                    st.write(f"- {error}")

                            else:
                                # Check for duplicates again
                                duplicate = invoice_exists(
                                    current_invoice.supplier,
                                    current_invoice.invoice_number
                                )

                                if duplicate:
                                    st.warning(
                                        "Duplicate invoice detected. "
                                        "Nothing was saved."
                                    )

                                else:
                                    saved = save_invoice(current_invoice)

                                    if saved:
                                        st.session_state["invoice_saved"] = True
                                        st.success(
                                            "Invoice approved and saved successfully."
                                        )

                                        st.rerun()

                                    else:
                                        st.warning(
                                            "The invoice could not be saved. "
                                            "It may already exist."
                                        )


    # ----------------------------------------------
    # INVOICE REGISTER
    # ----------------------------------------------

    st.divider()
    st.subheader("Saved invoices")

    records = get_all_invoices()

    if not records:
        st.info(
            "No approved invoices yet. Process and approve an invoice "
            "to see it in this register."
        )

    else:
        analytics_df = load_invoice_data()

        search = st.text_input(
            "Search by invoice number or supplier",
            key="invoice_register_search"
        )

        display_df = analytics_df.copy()

        if search:
            search_mask = (
                display_df["invoice_number"]
                .astype(str)
                .str.contains(search, case=False, na=False)
                |
                display_df["supplier"]
                .astype(str)
                .str.contains(search, case=False, na=False)
            )
            display_df = display_df[search_mask]

        if "currency" in display_df.columns:
            currencies = sorted(
                display_df["currency"].dropna().unique().tolist()
            )

            if currencies:
                selected_currency = st.selectbox(
                    "Filter by currency",
                    ["All"] + currencies,
                    key="register_currency_filter"
                )

                if selected_currency != "All":
                    display_df = display_df[
                        display_df["currency"] == selected_currency
                    ]

        st.caption(f"{len(display_df)} invoice(s) displayed")

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True
        )


# ==================================================
# 7. ANALYTICS
# ==================================================

elif page == "Analytics":

    st.title("Analytics")
    st.caption(
        "Understand invoice spending, VAT and supplier activity."
    )

    analytics_df = load_invoice_data()

    if analytics_df.empty:
        st.info(
            "There is no financial data to analyse yet. "
            "Upload and approve your first invoice."
        )
        st.button(
            "＋ Upload invoice",
            type="primary",
            on_click=navigate_to,
            args=("Invoices",)
        )

    else:
        currencies = sorted(
            analytics_df["currency"].dropna().unique().tolist()
        )

        if not currencies:
            st.warning("No currency information is available.")
        else:
            selected_currency = st.selectbox(
                "Currency",
                currencies,
                key="analytics_currency"
            )

            filtered_df = analytics_df[
                analytics_df["currency"] == selected_currency
            ].copy()

            metrics = calculate_invoice_metrics(filtered_df)

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Invoices",metrics["invoice_count"])

            col2.metric("Total spending",format_compact_currency(metrics["total_spending"],selected_currency),help=f"Exact amount: {selected_currency} {metrics['total_spending']:,.2f}")

            col3.metric("Total VAT",format_compact_currency(metrics["total_vat"],selected_currency),help=f"Exact amount: {selected_currency} {metrics['total_vat']:,.2f}")

            col4.metric("Average invoice",format_compact_currency(metrics["average_invoice_value"],selected_currency),help=f"Exact amount: {selected_currency} {metrics['average_invoice_value']:,.2f}")

            st.divider()

            st.subheader("Monthly spending")

            monthly_data = get_monthly_spending(filtered_df)

            if not monthly_data.empty:
                monthly_chart = px.bar(
                monthly_data,
                x="month",
                y="total",
                text_auto=",.2f",
                title="Monthly invoice spending")

                monthly_chart.update_traces(
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "Month: %{x}<br>"
                    f"Spending: {selected_currency} "
                    "%{y:,.2f}<extra></extra>"))

                monthly_chart.update_layout(
                 height=400,
                 template="plotly_white",
                 xaxis_title="Month",
                 yaxis_title=f"Amount ({selected_currency})",
                 showlegend=False)

                monthly_chart.update_yaxes(
                 tickformat=",.0f",
                 rangemode="tozero")

                monthly_chart.update_layout(
                    xaxis_title="Month",
                    yaxis_title=f"Amount ({selected_currency})")
                monthly_chart.update_xaxes(type="category")

                st.plotly_chart(
                    monthly_chart,
                    width="stretch"
                )
            else:
                st.info("No monthly spending data available.")

            st.subheader("Supplier spending")

            supplier_data = get_supplier_spending(filtered_df)

            if not supplier_data.empty:
                supplier_chart = px.bar(
                    supplier_data,
                    x="supplier",
                    y="total",
                    title="Spending by supplier",
                    text_auto=".2s"
                )

                supplier_chart.update_layout(
                    xaxis_title="Supplier",
                    yaxis_title=f"Amount ({selected_currency})"
                )

                st.plotly_chart(
                    supplier_chart,
                    width="stretch"
                )
            else:
                st.info("No supplier spending data available.")


# ==================================================
# 8. REPORTS
# ==================================================

elif page == "Reports":

    st.title("Reports")
    st.caption(
        "Generate and download financial reports from your approved invoices."
    )

    analytics_df = load_invoice_data()

    if analytics_df.empty:
        st.info(
            "No approved invoices are available for reporting yet. "
            "Upload and approve an invoice first."
        )
        st.button(
            "＋ Upload invoice",
            type="primary",
            on_click=navigate_to,
            args=("Invoices",)
        )

    else:
        currencies = sorted(
            analytics_df["currency"].dropna().unique().tolist()
        )

        if not currencies:
            st.warning("No currency information is available.")
        else:
            selected_currency = st.selectbox(
                "Report currency",
                currencies,
                key="reports_currency"
            )

            report_df = analytics_df[
                analytics_df["currency"] == selected_currency
            ].copy()

            metrics = calculate_invoice_metrics(report_df)

            st.subheader("Report summary")

            col1, col2, col3 = st.columns(3)

            col1.metric("Invoices", metrics["invoice_count"])
            col2.metric(
                "Total spending",
                f"{selected_currency} {metrics['total_spending']:,.2f}"
            )
            col3.metric(
                "Total VAT",
                f"{selected_currency} {metrics['total_vat']:,.2f}"
            )

            st.divider()
            st.subheader("Download your reports")

            st.write(
                "Choose a format to export the approved invoice records "
                "and financial summaries."
            )

            try:
                with st.spinner("Preparing your reports..."):
                    excel_report = cached_excel_report(report_df)
                    pdf_report = cached_pdf_report(
                        report_df,
                        selected_currency
                    )

                col1, col2 = st.columns(2)

                with col1:
                    st.download_button(
                        label="Download Excel report",
                        data=excel_report,
                        file_name="invoice_financial_report.xlsx",
                        mime=(
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                        width="stretch"
                    )

                with col2:
                    st.download_button(
                        label="Download PDF report",
                        data=pdf_report,
                        file_name="invoice_financial_report.pdf",
                        mime="application/pdf",
                        width="stretch"
                    )

            except Exception as error:
                st.error(f"Could not generate reports: {error}")


# ==================================================
# 9. FOOTER
# ==================================================

st.divider()

st.caption(
    "InvoiceFlow | AI Invoice Automation | "
    "Python · Streamlit · Gemini · SQLite"
)
