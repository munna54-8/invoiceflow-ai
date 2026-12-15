from src.database import get_all_invoices
from src.document_reader import extract_text_from_pdf
from src.invoice_extractor import parse_invoice_text
from src.validator import validate_invoice
from src.database import init_db, invoice_exists, save_invoice

pdf_path = "data/invoices/sample_invoice.pdf"

# Step 1: Read invoice
text = extract_text_from_pdf(pdf_path)

# Step 2: Extract invoice data
invoice = parse_invoice_text(text)

# Step 3: Validate invoice
errors = validate_invoice(invoice)

print("\nINVOICE VALIDATION")
print("------------------")

if errors:
    print("VALIDATION FAILED")

    for error in errors:
        print("-", error)

else:
    print("VALIDATION PASSED")

    # Step 4: Initialize database
    init_db()

    # Step 5: Check for duplicate
    if invoice_exists(invoice.supplier, invoice.invoice_number):
        print("\nDUPLICATE INVOICE")
        print("This invoice already exists.")

    else:
        # Step 6: Save invoice
        saved = save_invoice(invoice)

        if saved:
            print("\nDATABASE RESULT")
            print("Invoice saved successfully.")

        else:
            print("\nDATABASE RESULT")
            print("Duplicate invoice detected.")
            print("\nSAVED DATABASE RECORDS")
print("----------------------")

records = get_all_invoices()

for record in records:
    print(record)

print(f"\nTotal invoices stored: {len(records)}")
