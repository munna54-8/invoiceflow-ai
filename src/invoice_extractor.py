
import re
from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel


class Invoice(BaseModel):
    invoice_number: str | None = None
    supplier: str | None = None
    invoice_date: date | None = None
    description: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    vat: Decimal | None = None
    total: Decimal | None = None
    currency: str | None = None


def extract_field(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)

    if match:
        return match.group(1).strip()

    return None


def parse_invoice_text(text):
    """
    Extract structured fields from our sample invoice format.
    """

    invoice_number = extract_field(
        r"Invoice Number:\s*(.+)",
        text
    )

    supplier = extract_field(
        r"Supplier:\s*(.+)",
        text
    )

    date_text = extract_field(
        r"Invoice Date:\s*(.+)",
        text
    )

    description = extract_field(
        r"Description:\s*(.+)",
        text
    )

    quantity_text = extract_field(
        r"Quantity:\s*([0-9.]+)",
        text
    )

    unit_price_text = extract_field(
        r"Unit Price:\s*(?:AED\s*)?([0-9,]+(?:\.[0-9]{1,2})?)",
        text
    )

    vat_text = extract_field(
        r"VAT:\s*(?:AED\s*)?([0-9,]+(?:\.[0-9]{1,2})?)",
        text
    )

    total_text = extract_field(
        r"Total:\s*(?:AED\s*)?([0-9,]+(?:\.[0-9]{1,2})?)",
        text
    )

    currency = extract_field(
        r"\b(AED|USD|EUR|GBP)\b",
        text
    )

    # Convert date text into a Python date object
    invoice_date = None

    if date_text:
        try:
            invoice_date = datetime.strptime(
                date_text,
                "%d-%m-%Y"
            ).date()
        except ValueError:
            pass

    # Convert numbers into Decimal for accurate financial values
    quantity = Decimal(quantity_text) if quantity_text else None

    unit_price = (
        Decimal(unit_price_text.replace(",", ""))
        if unit_price_text else None
    )

    vat = (
        Decimal(vat_text.replace(",", ""))
        if vat_text else None
    )

    total = (
        Decimal(total_text.replace(",", ""))
        if total_text else None
    )

    return Invoice(
        invoice_number=invoice_number,
        supplier=supplier,
        invoice_date=invoice_date,
        description=description,
        quantity=quantity,
        unit_price=unit_price,
        vat=vat,
        total=total,
        currency=currency
    )
