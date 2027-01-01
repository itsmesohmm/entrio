
from crewai import Agent, LLM, Task, Crew
from pydantic import BaseModel, Field
from pathlib import Path

from pdf_tool import read_invoice_pdf

from duplicate_checker import (
    initialize_database,
    is_file_duplicate,
    check_duplicate,
    register_pending_invoice
)


# -----------------------------
# 1. DATABASE INITIALISATION
# -----------------------------

initialize_database()


# -----------------------------
# 2. INVOICE DATA MODEL
# -----------------------------

class InvoiceData(BaseModel):

    vendor_name: str = Field(description="Name of the vendor")
    invoice_number: str = Field(description="Invoice reference number")
    invoice_date: str = Field(description="Date of invoice")
    due_date: str = Field(description="Payment due date")

    subtotal: float = Field(description="Invoice subtotal")
    gst_amount: float = Field(description="GST amount")
    total_amount: float = Field(description="Final invoice amount")

    currency: str = Field(description="Currency code")
    payment_status: str = Field(description="Payment status")


# -----------------------------
# 3. LOCAL LLM
# -----------------------------

llm = LLM(
    model="ollama/qwen3.5:4b",
    base_url="http://localhost:11434"
)


# -----------------------------
# 4. DOCUMENT AGENT
# -----------------------------

document_agent = Agent(
    role="Document Processing Specialist",

    goal="Read invoices and extract accurate information.",

    backstory=(
        "You are an intelligent document processing "
        "specialist who reads business invoices and "
        "extracts important information."
    ),

    tools=[read_invoice_pdf],
    llm=llm,
    verbose=True
)


# -----------------------------
# 5. BATCH PROCESSING
# -----------------------------

BASE_DIR = Path(__file__).resolve().parent
DOCUMENT_FOLDER = BASE_DIR / "documents"

pdf_files = sorted(DOCUMENT_FOLDER.glob("*.pdf"))

print("\n========== ENTRIO ==========")
print(f"Found {len(pdf_files)} PDF documents.")

processed = 0
duplicates = 0
failed = 0


for pdf_file in pdf_files:

    file_path = str(pdf_file.resolve())

    print(f"\nProcessing: {pdf_file.name}")

    try:

        # STEP 1: Check if the PDF already exists

        if is_file_duplicate(file_path):

            print("Exact duplicate detected. Skipping.")
            duplicates += 1
            continue


        # STEP 2: Extract invoice information using AI

        task = Task(
            description=(
                f"Read the invoice at '{file_path}' "
                "using your PDF reading tool. "

                "Extract vendor name, invoice number, "
                "invoice date, due date, subtotal, "
                "GST amount, total amount, currency "
                "and payment status. "

                "Use only information present in the document. "
                "Do not invent missing values."
            ),

            expected_output=(
                "Structured invoice information containing "
                "all the fields in the InvoiceData model."
            ),

            output_pydantic=InvoiceData,
            agent=document_agent
        )

        crew = Crew(
            agents=[document_agent],
            tasks=[task],
            verbose=True
        )

        result = crew.kickoff()

        invoice = result.pydantic

        if invoice is None:
            print("Extraction failed: no structured output.")
            failed += 1
            continue


        # STEP 3: Check for invoice duplicates

        duplicate_result = check_duplicate(
            file_path=file_path,
            vendor_name=invoice.vendor_name,
            invoice_number=invoice.invoice_number
        )

        if duplicate_result["status"] == "DUPLICATE":

            print("Invoice duplicate detected.")
            print(duplicate_result["reason"])

            duplicates += 1
            continue


        # STEP 4: Save invoice for human review

        register_pending_invoice(
            file_hash=duplicate_result["file_hash"],
            vendor_name=invoice.vendor_name,
            invoice_number=invoice.invoice_number,
            invoice_data=invoice.model_dump_json(),
            pdf_path=file_path
        )

        print("\nNEW INVOICE REGISTERED")
        print(invoice.model_dump_json(indent=2))

        processed += 1


    except Exception as error:

        print(f"Error processing {pdf_file.name}: {error}")
        failed += 1


# -----------------------------
# 6. PROCESSING SUMMARY
# -----------------------------

print("\n========== ENTRIO SUMMARY ==========")

print(f"Total PDFs found: {len(pdf_files)}")
print(f"New invoices registered: {processed}")
print(f"Duplicates skipped: {duplicates}")
print(f"Failed: {failed}")

print("====================================")
