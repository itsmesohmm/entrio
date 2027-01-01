import pymupdf
from crewai.tools import tool

@tool("Read Invoice PDF")
def read_invoice_pdf(file_path:str)->str:
    """Read a PDF invoice and return all its extracted text."""

    document = pymupdf.open(file_path)
    extracted_text=""

    for page in document:
        extracted_text += page.get_text() + "\n"
    document.close()

    return extracted_text