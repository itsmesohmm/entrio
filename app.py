
import streamlit as st
import json

from google_sheets import push_invoice

from duplicate_checker import (
    initialize_database,
    get_invoices,
    update_invoice_status,
    save_invoice_data,
    mark_invoice_submitted
)


# -----------------------------
# 1. DATABASE INITIALISATION
# -----------------------------

initialize_database()


# -----------------------------
# 2. PAGE CONFIGURATION
# -----------------------------

st.set_page_config(
    page_title="Entrio | Invoice Management",
    page_icon="📄",
    layout="wide"
)


# -----------------------------
# 3. HEADER
# -----------------------------

st.title("📄 Entrio")
st.caption("Local AI Document Processing Agent")

st.divider()


# -----------------------------
# 4. FETCH INVOICES
# -----------------------------

invoices = get_invoices()

pending = [i for i in invoices if i["status"] == "pending"]
approved = [i for i in invoices if i["status"] == "approved"]
rejected = [i for i in invoices if i["status"] == "rejected"]
submitted = [i for i in invoices if i["status"] == "submitted"]


# -----------------------------
# 5. DASHBOARD METRICS
# -----------------------------

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total invoices", len(invoices))
col2.metric("Pending", len(pending))
col3.metric("Submitted", len(submitted))
col4.metric("Rejected", len(rejected))

st.divider()


# -----------------------------
# 6. SIDEBAR
# -----------------------------

st.sidebar.title("Entrio")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Invoice Review", "Invoice History"]
)


# -----------------------------
# 7. DASHBOARD
# -----------------------------

if page == "Dashboard":

    st.header("Dashboard")

    st.subheader("Recent invoices")

    if not invoices:

        st.info("No invoices have been processed yet.")

    else:

        for invoice in invoices[:10]:

            st.write(
                f"**{invoice['vendor_name']}** — "
                f"{invoice['invoice_number']} "
                f"({invoice['status'].upper()})"
            )


# -----------------------------
# 8. INVOICE REVIEW
# -----------------------------

elif page == "Invoice Review":

    st.header("Invoice Review")

    st.caption(
        "Review the extracted information before sending it to Google Sheets."
    )

    if not pending:

        st.success("No pending invoices.")

    else:

        for invoice in pending:

            if not invoice["invoice_data"]:

                st.warning(
                    f"Missing invoice data for {invoice['invoice_number']}."
                )
                continue

            data = json.loads(invoice["invoice_data"])

            with st.expander(
                f"{invoice['vendor_name']} — {invoice['invoice_number']}",
                expanded=False
            ):

                st.write("### Extracted invoice information")

                col1, col2 = st.columns(2)

                with col1:

                    vendor = st.text_input(
                        "Vendor name",
                        value=data["vendor_name"],
                        key=f"vendor_{invoice['id']}"
                    )

                    number = st.text_input(
                        "Invoice number",
                        value=data["invoice_number"],
                        key=f"number_{invoice['id']}"
                    )

                    invoice_date = st.text_input(
                        "Invoice date",
                        value=data["invoice_date"],
                        key=f"date_{invoice['id']}"
                    )

                    due_date = st.text_input(
                        "Due date",
                        value=data["due_date"],
                        key=f"due_{invoice['id']}"
                    )

                with col2:

                    subtotal = st.number_input(
                        "Subtotal",
                        value=float(data["subtotal"]),
                        min_value=0.0,
                        key=f"subtotal_{invoice['id']}"
                    )

                    gst = st.number_input(
                        "GST amount",
                        value=float(data["gst_amount"]),
                        min_value=0.0,
                        key=f"gst_{invoice['id']}"
                    )

                    total = st.number_input(
                        "Total amount",
                        value=float(data["total_amount"]),
                        min_value=0.0,
                        key=f"total_{invoice['id']}"
                    )

                    currency = st.text_input(
                        "Currency",
                        value=data["currency"],
                        key=f"currency_{invoice['id']}"
                    )

                    payment_status = st.text_input(
                        "Payment status",
                        value=data["payment_status"],
                        key=f"payment_{invoice['id']}"
                    )

                st.divider()

                st.write("### Original document")
                st.caption(invoice["pdf_path"])

                # Updated invoice information

                updated_data = {
                    "vendor_name": vendor,
                    "invoice_number": number,
                    "invoice_date": invoice_date,
                    "due_date": due_date,
                    "subtotal": subtotal,
                    "gst_amount": gst,
                    "total_amount": total,
                    "currency": currency,
                    "payment_status": payment_status
                }

                save_col, approve_col, reject_col = st.columns(3)

                # SAVE CHANGES

                with save_col:

                    if st.button(
                        "Save changes",
                        key=f"save_{invoice['id']}"
                    ):

                        save_invoice_data(
                            invoice["id"],
                            json.dumps(updated_data)
                        )

                        st.success("Invoice details saved.")
                        st.rerun()

                # APPROVE AND SEND TO GOOGLE SHEETS

                with approve_col:

                    if st.button(
                        "Approve & Send",
                        key=f"approve_{invoice['id']}",
                        type="primary"
                    ):

                        try:

                            if not vendor.strip() or not number.strip():
                                raise ValueError(
                                    "Vendor name and invoice number are required."
                                )

                            save_invoice_data(
                                invoice["id"],
                                json.dumps(updated_data)
                            )

                            with st.spinner(
                                "Sending invoice to Google Sheets..."
                            ):

                                push_invoice(
                                    updated_data,
                                    invoice["pdf_path"]
                                )

                            mark_invoice_submitted(invoice["id"])

                            st.success(
                                "Invoice successfully added to Google Sheets!"
                            )

                            st.rerun()

                        except Exception as error:

                            st.error(
                                f"Submission failed: {error}"
                            )

                # REJECT INVOICE

                with reject_col:

                    if st.button(
                        "Reject invoice",
                        key=f"reject_{invoice['id']}"
                    ):

                        update_invoice_status(
                            invoice["id"],
                            "rejected"
                        )

                        st.warning("Invoice rejected.")
                        st.rerun()


# -----------------------------
# 9. INVOICE HISTORY
# -----------------------------

elif page == "Invoice History":

    st.header("Invoice History")

    if not invoices:

        st.info("No invoice history available.")

    else:

        for invoice in invoices:

            st.write(
                f"**{invoice['invoice_number']}** | "
                f"{invoice['vendor_name']} | "
                f"{invoice['status'].upper()}"
            )

            st.divider()
