
from src.document_reader import extract_text_from_pdf
from src.ai_extractor import extract_invoice_with_ai

PDF_PATH = "data/invoices/scanned_test_invoice.pdf"

print("1. Reading scanned invoice using OCR...")

invoice_text = extract_text_from_pdf(PDF_PATH)

if invoice_text.startswith(("ERROR:", "NO_TEXT_FOUND:")):
    raise RuntimeError(invoice_text)

print("\n2. OCR TEXT")
print("--------------------")
print(invoice_text)

print("\n3. Sending OCR text to Gemini...")

invoice = extract_invoice_with_ai(invoice_text)

print("\n4. GEMINI EXTRACTION RESULT")
print("--------------------")

for field, value in invoice.model_dump().items():
    print(f"{field}: {value}")

print("\n5. Pydantic validation successful.")
