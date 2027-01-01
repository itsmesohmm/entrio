
import sqlite3
import hashlib
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "entrio.db"


# 1. DATABASE INITIALISATION

def initialize_database():

    connection = sqlite3.connect(DB_PATH)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_hash TEXT NOT NULL,
            vendor_name TEXT NOT NULL,
            invoice_number TEXT NOT NULL,
            status TEXT NOT NULL,
            invoice_data TEXT,
            pdf_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migrate older databases if necessary

    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(invoices)"
        )
    }

    if "invoice_data" not in columns:
        connection.execute(
            "ALTER TABLE invoices ADD COLUMN invoice_data TEXT"
        )

    if "pdf_path" not in columns:
        connection.execute(
            "ALTER TABLE invoices ADD COLUMN pdf_path TEXT"
        )

    connection.commit()
    connection.close()


# 2. FILE HASHING

def calculate_file_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# 3. EXACT FILE DUPLICATE CHECK

def is_file_duplicate(file_path):

    file_hash = calculate_file_hash(file_path)

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        SELECT id FROM invoices
        WHERE file_hash = ?
        AND status IN ('pending', 'approved', 'submitted')
    """, (file_hash,))

    result = cursor.fetchone()

    connection.close()

    return result is not None


# 4. INVOICE IDENTITY CHECK

def check_duplicate(file_path, vendor_name, invoice_number):

    file_hash = calculate_file_hash(file_path)

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    active_statuses = ("pending", "approved", "submitted")

    cursor.execute("""
        SELECT id, status
        FROM invoices
        WHERE file_hash = ?
        AND status IN (?, ?, ?)
    """, (file_hash, *active_statuses))

    file_match = cursor.fetchone()

    if file_match:
        connection.close()

        return {
            "status": "DUPLICATE",
            "reason": "Identical PDF already exists",
            "file_hash": file_hash
        }

    cursor.execute("""
        SELECT id, status
        FROM invoices
        WHERE LOWER(TRIM(vendor_name)) = LOWER(TRIM(?))
        AND LOWER(TRIM(invoice_number)) = LOWER(TRIM(?))
        AND status IN (?, ?, ?)
    """, (vendor_name, invoice_number, *active_statuses))

    invoice_match = cursor.fetchone()

    connection.close()

    if invoice_match:
        return {
            "status": "DUPLICATE",
            "reason": "Invoice from this vendor already exists",
            "file_hash": file_hash
        }

    return {
        "status": "NEW",
        "reason": "No duplicate found",
        "file_hash": file_hash
    }


# 5. REGISTER NEW INVOICE

def register_pending_invoice(
    file_hash,
    vendor_name,
    invoice_number,
    invoice_data,
    pdf_path
):

    connection = sqlite3.connect(DB_PATH)

    connection.execute("""
        INSERT INTO invoices
        (
            file_hash,
            vendor_name,
            invoice_number,
            status,
            invoice_data,
            pdf_path
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        file_hash,
        vendor_name,
        invoice_number,
        "pending",
        invoice_data,
        pdf_path
    ))

    connection.commit()
    connection.close()


# 6. RETRIEVE INVOICES

def get_invoices(status=None):

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    if status:

        rows = connection.execute(
            """
            SELECT * FROM invoices
            WHERE status = ?
            ORDER BY id DESC
            """,
            (status,)
        ).fetchall()

    else:

        rows = connection.execute(
            "SELECT * FROM invoices ORDER BY id DESC"
        ).fetchall()

    connection.close()

    return [dict(row) for row in rows]


# 7. UPDATE INVOICE STATUS

def update_invoice_status(invoice_id, new_status):

    allowed_statuses = {
        "approved",
        "rejected",
        "submitted"
    }

    if new_status not in allowed_statuses:
        raise ValueError("Invalid invoice status")

    connection = sqlite3.connect(DB_PATH)

    connection.execute("""
        UPDATE invoices
        SET status = ?
        WHERE id = ?
    """, (new_status, invoice_id))

    connection.commit()
    connection.close()


# 8. SAVE EDITED INVOICE DATA

def save_invoice_data(invoice_id, invoice_data):

    connection = sqlite3.connect(DB_PATH)

    connection.execute("""
        UPDATE invoices
        SET invoice_data = ?
        WHERE id = ?
    """, (invoice_data, invoice_id))

    connection.commit()
    connection.close()


# 9. MARK INVOICE AS SUBMITTED

def mark_invoice_submitted(invoice_id):

    update_invoice_status(invoice_id, "submitted")
