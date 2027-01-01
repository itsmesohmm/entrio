
import gspread
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

CREDENTIALS_FILE = BASE_DIR / "credentials.json"

SPREADSHEET_ID = "1Tr-sdTzgXPdy16Vn2YnEnoHXXKyeLqnkkW46JBoTZ74"


def connect_to_sheets():

    client = gspread.service_account(
        filename=str(CREDENTIALS_FILE)
    )

    spreadsheet = client.open_by_key(SPREADSHEET_ID)

    worksheet = spreadsheet.sheet1

    return worksheet


def push_invoice(invoice, pdf_path):

    worksheet = connect_to_sheets()

    row = [
        invoice["vendor_name"],
        invoice["invoice_number"],
        invoice["invoice_date"],
        invoice["due_date"],
        invoice["subtotal"],
        invoice["gst_amount"],
        invoice["total_amount"],
        invoice["currency"],
        invoice["payment_status"],
        Path(pdf_path).name
    ]

    worksheet.append_row(
        row,
        value_input_option="USER_ENTERED"
    )

    return True
