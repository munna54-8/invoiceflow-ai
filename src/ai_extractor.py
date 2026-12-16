import streamlit as st
import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import errors

from src.invoice_extractor import Invoice

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

# Read from Streamlit Cloud secrets if not found locally.
if not API_KEY:
    try:
        API_KEY = st.secrets["GEMINI_API_KEY"]
    except Exception:
        API_KEY = None

PRIMARY_MODEL = "gemini-3.8-flash"
BACKUP_MODEL = "gemini-3.5-flash-lite"

if not API_KEY:
    raise ValueError(
    "GEMINI_API_KEY not configured. "
    "Set it in your local .env file or deployment secrets."
)

client = genai.Client(api_key=API_KEY)


def extract_invoice_with_ai(invoice_text: str) -> Invoice:

    if not invoice_text or not invoice_text.strip():
        raise ValueError("Invoice text is empty.")

    prompt = f"""
You are an invoice data extraction assistant.

Extract invoice information from the text below.

Return ONLY a JSON object with these exact fields:

{{
    "invoice_number": null,
    "supplier": null,
    "invoice_date": null,
    "description": null,
    "quantity": null,
    "unit_price": null,
    "vat": null,
    "total": null,
    "currency": null
}}

Rules:
1. Never invent missing information. Use null.
2. Dates must use YYYY-MM-DD format.
3. Numbers must be numeric, not strings.
4. Preserve the original currency.
5. Extract the actual invoice total.
6. Do not calculate or guess missing values.
7. Return JSON only.

INVOICE TEXT:
{invoice_text}
"""

    models_to_try = [PRIMARY_MODEL, BACKUP_MODEL]

    last_error = None

    for model_name in models_to_try:

        try:
            print(f"Trying AI model: {model_name}")

            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={
                    "temperature": 0,
                    "response_mime_type": "application/json"
                }
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            extracted_data = json.loads(response.text)

            invoice = Invoice.model_validate(extracted_data)

            print(f"Extraction successful using {model_name}")

            return invoice

        except errors.APIError as error:

            last_error = error

            # Only try another model for temporary service or quota errors.
            if error.code in (429, 500, 502, 503, 504):
                print(
                    f"{model_name} unavailable "
                    f"(HTTP {error.code}). Trying backup..."
                )
                continue

            raise RuntimeError(
                f"Gemini API error ({error.code}): {error.message}"
            ) from error

        except (json.JSONDecodeError, ValueError) as error:
            raise ValueError(
                f"Invoice extraction or validation failed: {error}"
            ) from error

        except Exception as error:
            raise RuntimeError(
                f"Unexpected extraction error: {error}"
            ) from error

    raise RuntimeError(
        "Both Gemini models failed. "
        "Your invoice has not been approved or saved. "
        f"Last error: {last_error}"
    )
