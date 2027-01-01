
import gspread

client = gspread.service_account(
    filename="credentials.json"
)

spreadsheet = client.open_by_key(
    "1Tr-sdTzgXPdy16Vn2YnEnoHXXKyeLqnkkW46JBoTZ74"
)

print("Google authentication successful!")
print("Spreadsheet:", spreadsheet.title)
print("Connection successful!")
