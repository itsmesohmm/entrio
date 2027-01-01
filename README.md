# Entrio - Local AI Invoice Processing Agent

**Turn invoice PDFs into structured data, review them with AI, and send approved records directly to Google Sheets.**

Entrio is a local AI-powered invoice processing and data-entry application built with Python, CrewAI, Ollama, and Streamlit.

It automates repetitive invoice data entry by extracting important information from PDF documents while keeping a human in control of the final approval.

## Overview

Manually entering invoice information into spreadsheets can be repetitive and time-consuming. Entrio simplifies this workflow by using a locally running AI model to extract important invoice details from PDF files.

The extracted information is presented through a Streamlit interface, where users can review and edit the results before approving them for submission to Google Sheets.

## Features

- **AI-powered extraction:** Extracts invoice information from PDF documents using a local LLM.
- **Local inference:** Uses Ollama with the Qwen 3.5 4B model.
- **Human-in-the-loop review:** Allows users to review and edit extracted information before submission.
- **Duplicate detection:** Identifies duplicate invoices using file hashing and invoice details.
- **Invoice tracking:** Stores invoice records and processing status in SQLite.
- **Google Sheets integration:** Sends approved invoice records directly to Google Sheets.
- **Simple dashboard:** Provides an interface to review invoices and track processing history.

## How It Works

```text
        Invoice PDF
             |
             v
      PDF Text Extraction
             |
             v
       Local AI Model
      (Ollama + Qwen)
             |
             v
     Structured Extraction
             |
             v
      Duplicate Detection
             |
             v
       Streamlit Review
             |
        Human Approval
             |
             v
       Google Sheets
