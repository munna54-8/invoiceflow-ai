
import os
import shutil

import pymupdf as fitz
import pytesseract
from PIL import Image
from io import BytesIO


# Find Tesseract automatically from the system PATH.
# Allow an optional custom path through an environment variable.
tesseract_path = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path


def extract_text_from_pdf(pdf_path):
    """
    Extract text from digital and scanned PDF invoices.
    """

    try:
        document = fitz.open(pdf_path)
        extracted_text = ""

        for page_number, page in enumerate(document, start=1):

            # First, try extracting existing PDF text
            page_text = page.get_text().strip()

            # If no text exists, use OCR
            if not page_text:
                if not shutil.which("tesseract") and not os.getenv("TESSERACT_CMD"):
                    return (
                        "ERROR: Tesseract OCR is not installed "
                        "or its executable path is not configured."
                    )

                pix = page.get_pixmap(dpi=300)

                image = Image.open(
                    BytesIO(pix.tobytes("png"))
                )

                page_text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                ).strip()

            extracted_text += (
                f"\n--- PAGE {page_number} ---\n"
                f"{page_text}\n"
            )

        document.close()

        if not extracted_text.strip():
            return "NO_TEXT_FOUND: Could not extract invoice text."

        return extracted_text

    except FileNotFoundError:
        return "ERROR: PDF file not found."

    except Exception as error:
        return f"ERROR: Could not read PDF: {error}"
