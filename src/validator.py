
from decimal import Decimal, InvalidOperation

from src.invoice_extractor import Invoice


def validate_invoice(invoice: Invoice) -> list[str]:
    """
    Validate required invoice fields, numeric values,
    and invoice calculations.

    Returns a list of validation errors.
    An empty list means validation passed.
    """

    errors = []

    # 1. Check required text fields
    required_text_fields = {
        "invoice_number": invoice.invoice_number,
        "supplier": invoice.supplier,
        "currency": invoice.currency,
    }

    for field, value in required_text_fields.items():
        if value is None or not value.strip():
            errors.append(f"Missing required field: {field}")

    # 2. Check invoice date
    if invoice.invoice_date is None:
        errors.append("Missing required field: invoice_date")

    # 3. Check required numeric fields
    numeric_fields = {
        "quantity": invoice.quantity,
        "unit_price": invoice.unit_price,
        "vat": invoice.vat,
        "total": invoice.total,
    }

    valid_numbers = {}

    for field, value in numeric_fields.items():

        if value is None:
            errors.append(f"Missing required field: {field}")
            continue

        try:
            number = Decimal(str(value))

            if not number.is_finite():
                errors.append(
                    f"{field} must be a valid finite number."
                )
                continue

            valid_numbers[field] = number

        except (InvalidOperation, ValueError, TypeError):
            errors.append(
                f"{field} contains an invalid numeric value."
            )

    # 4. Stop if any required numeric value is missing or invalid
    if len(valid_numbers) != len(numeric_fields):
        return errors

    quantity = valid_numbers["quantity"]
    unit_price = valid_numbers["unit_price"]
    vat = valid_numbers["vat"]
    total = valid_numbers["total"]

    # 5. Check negative or zero values
    if quantity <= 0:
        errors.append("Quantity must be greater than zero.")

    if unit_price < 0:
        errors.append("Unit price cannot be negative.")

    if vat < 0:
        errors.append("VAT cannot be negative.")

    if total < 0:
        errors.append("Total cannot be negative.")

    # 6. Check invoice calculation
    subtotal = quantity * unit_price
    expected_total = subtotal + vat

    difference = abs(total - expected_total)

    if difference > Decimal("0.01"):
        errors.append(
            f"Total mismatch: expected {expected_total}, "
            f"but extracted {total}."
        )

    return errors
