
import sqlite3
from duplicate_checker import DB_PATH

connection = sqlite3.connect(DB_PATH)

cursor = connection.execute("""
    DELETE FROM invoices
    WHERE status = 'pending'
    AND invoice_data IS NULL
""")

print(f"Removed {cursor.rowcount} incomplete invoice records.")

connection.commit()
connection.close()
