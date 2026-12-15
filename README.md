# InvoiceFlow — AI-Powered Invoice Automation

InvoiceFlow is a Python-based invoice processing application that uses OCR and Google Gemini AI to extract invoice information, validate financial data, store approved invoices and generate business reports.

It is designed as a portfolio MVP demonstrating practical applications of Python, AI integration, document processing, database management and business analytics.

## Features

- **PDF Processing:** Extract text from digital PDF invoices using PyMuPDF.
- **OCR:** Read scanned PDF invoices using Tesseract OCR.
- **AI Extraction:** Use Google Gemini to identify invoice details and structure them into data fields.
- **Data Validation:** Check required fields, numeric values and invoice calculations.
- **Human Review:** Review extracted information before approval.
- **Duplicate Detection:** Prevent duplicate supplier invoice records using SQLite constraints.
- **Database:** Store approved invoices locally in SQLite.
- **Analytics:** View invoice spending, VAT and supplier summaries.
- **Reports:** Generate Excel and PDF reports.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Application interface |
| Google Gemini API | AI invoice extraction |
| PyMuPDF | PDF text extraction |
| Tesseract OCR | Scanned document recognition |
| Pytesseract | Python interface for Tesseract |
| Pydantic | Data structure validation |
| SQLite | Local database |
| Pandas | Data processing |
| Plotly | Interactive charts |
| OpenPyXL | Excel reports |
| ReportLab | PDF reports |

## Project Structure

```text
AI-Invoice-Automation/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
│
├── data/
│   ├── invoices/
│   │   └── sample_invoice.pdf
│   ├── processed/
│   └── reports/
│
└── src/
    ├── ai_extractor.py
    ├── analytics.py
    ├── database.py
    ├── document_reader.py
    ├── invoice_extractor.py
    ├── report_generator.py
    └── validator.py
```

The `.env` file and database files are local configuration/data and should not be committed to GitHub.

## Installation

### 1. Requirements

Install the following:

- Python 3.11 or compatible version
- Tesseract OCR
- Git (optional, for version control)

### 2. Clone the repository

```bash
git clone https://github.com/munna54-8/invoiceflow-ai.git
cd AI-Invoice-Automation
```

Alternatively, download the project and open its folder in a terminal.

### 3. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 4. Install Python dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Install Tesseract OCR

Install the Tesseract OCR engine separately.

The current document reader configuration uses:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

If Tesseract is installed in another location, update the executable path in `src/document_reader.py`.

Verify that the executable exists before processing scanned invoices.

### 6. Configure Gemini API

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder with your own API key.

Never publish your API key or commit the `.env` file to GitHub.

### 7. Run the application

```powershell
streamlit run app.py
```

Streamlit will open the application in your browser.

## How It Works

1. Upload a PDF invoice.
2. Extract readable text using PyMuPDF.
3. If the PDF is scanned, use Tesseract OCR to recognize its text.
4. Send the extracted text to Gemini for structured invoice extraction.
5. Validate the extracted fields and financial calculations.
6. Review the invoice information.
7. Approve and save the invoice to SQLite.
8. View analytics and download Excel or PDF reports.

## Database

InvoiceFlow uses SQLite for local invoice storage.

The database is created automatically by the application when initialized.

Approved invoice records are stored in:

```text
data/invoices.db
```

Database files are excluded from Git tracking by `.gitignore`.

## Important Limitations

- The current version is designed as a single-user local MVP.
- Tesseract OCR accuracy depends on scan quality and document layout.
- AI extraction can make mistakes; human review is important.
- Gemini API access requires an API key and may incur usage costs depending on the account and current pricing.
- Invoice text is sent to Google's Gemini API for AI extraction. Do not process confidential business invoices without appropriate permission and a review of applicable data-handling requirements.
- This application is not a replacement for a certified accounting or tax system.
- Production deployment requires additional security, access control, backup and operational work.

## Future Improvements

Potential future development:

- Multiple user accounts and permissions
- Invoice editing and management
- Supplier management
- Email invoice importing
- Cloud database and automated backups
- Accounting software integrations
- Improved OCR and extraction accuracy
- Cloud deployment

## Project Purpose

This project demonstrates practical skills in:

- Python application development
- AI API integration
- OCR and document processing
- Data validation
- SQL and database management
- Business analytics
- Report generation
- Software project organization

---

**Project:** InvoiceFlow  
**Category:** AI Business Automation  
**Status:** Working MVP prototype
