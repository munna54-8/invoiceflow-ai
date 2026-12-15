
import sqlite3
from pathlib import Path

# Locate the project root and database file
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "invoices.db"


def init_db():
    """
    Create the invoices table if it does not already exist.
    """

    with sqlite3.connect(DB_PATH) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS invoices (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                invoice_number TEXT NOT NULL COLLATE NOCASE,
                supplier TEXT NOT NULL COLLATE NOCASE,

                invoice_date TEXT,
                description TEXT,

                quantity TEXT,
                unit_price TEXT,
                vat TEXT,
                total TEXT,

                currency TEXT NOT NULL,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (supplier, invoice_number)
            )
        """)


def invoice_exists(supplier, invoice_number):
    """
    Check whether this supplier and invoice number
    already exist in the database.
    """

    with sqlite3.connect(DB_PATH) as connection:

        result = connection.execute("""
            SELECT id
            FROM invoices
            WHERE supplier = ?
            AND invoice_number = ?
        """, (supplier, invoice_number)).fetchone()

    return result is not None


def save_invoice(invoice):
    """
    Save a validated invoice.

    Returns False if it is already in the database.
    Returns True if it is successfully saved.
    """

    try:

        with sqlite3.connect(DB_PATH) as connection:

            connection.execute("""
                INSERT INTO invoices (
                    invoice_number,
                    supplier,
                    invoice_date,
                    description,
                    quantity,
                    unit_price,
                    vat,
                    total,
                    currency
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                invoice.invoice_number,
                invoice.supplier,
                invoice.invoice_date.isoformat()
                    if invoice.invoice_date else None,
                invoice.description,
                str(invoice.quantity)
                    if invoice.quantity is not None else None,
                str(invoice.unit_price)
                    if invoice.unit_price is not None else None,
                str(invoice.vat)
                    if invoice.vat is not None else None,
                str(invoice.total)
                    if invoice.total is not None else None,
                invoice.currency
            ))

        return True

    except sqlite3.IntegrityError:
        return False

def get_all_invoices():
    """
    Retrieve all saved invoices from the database.
    """

    with sqlite3.connect(DB_PATH) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT *
            FROM invoices
            ORDER BY id
        """).fetchall()

    return [dict(row) for row in rows]

