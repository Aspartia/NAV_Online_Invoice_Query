# NAV Invoice Exporter (INBOUND + OUTBOUND)

NAV Invoice Exporter (INBOUND + OUTBOUND)

Exports invoice digests from the Hungarian NAV Online Számla API (v3) into a structured Excel file with three sheets:
- OUTBOUND
- INBOUND
- ALL

This project is designed for automated accounting / reporting workflows and supports long date ranges with 35-day slicing to comply with NAV API limitations.

## Features

NAV Online Számla API v3 integration
Secure SHA-512 + SHA3-512 request signing
Automatic 35-day date slicing
Pagination handling
INBOUND and OUTBOUND invoice support
Excel export (3 sheets)
Logging support
CLI interface
PowerShell automation script
Enterprise-ready structure

## Limitations
Only invoice digests are exported (not full invoice XML)

## Project Structure

nav-invoice-exporter/
├─ run.ps1
├─ requirements.txt
├─ README.md
├─ .env.example
└─ src/
   └─ nav_invoice_exporter/
      ├─ __init__.py
      ├─ cli.py
      ├─ config.py
      ├─ nav_client.py
      └─ export_excel.py

## Requirements

Python 3.10+
NAV Online Számla API technical user credentials
Windows (for optional auto-open feature)

## Setup

1) Create and activate a virtual environment: python -m venv .venv
2) Activate virtual environment:.venv\Scripts\activate
3) Install dependencies: pip install -r requirements.txt

## Configure environment variables
Create a .env file in the project root.
Then fill in:

      TECH_USER=
      TECH_PASSWORD=
      SIGNING_KEY=
      TAX_NUMBER=
      API_VERSION=3.0
      SOFTWARE_ID=
      SOFTWARE_NAME=
      SOFTWARE_OP=
      SOFTWARE_VERSION=
      SOFTWARE_DEVNAME=
      SOFTWARE_DEVCONT=


## PowerShell Execution Policy (first run only)
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned

## Run From Repository Root
.\run.ps1

## Run From Repository Root with Custom parameters:
.\run.ps1 `
  -DateFrom 2025-01-01 `
  -DateTo 2025-10-26 `
  -OutDir "F:\Reports" `
  -OpenFile `
  -LogLevel INFO

## Run CLI Alternative (Direct Python)
python -m nav_invoice_exporter.cli \
  --date-from 2025-01-01 \
  --date-to 2025-10-26 \
  --max-pages-per-slice 100 \
  --out-dir docs


## Rate Limiting
NAV enforces strict rate limits.
Default delay between requests: 6 seconds


## Security Notes
API credentials are loaded from .env
.env is excluded via .gitignore
No secrets are stored in the code
Hashing follows NAV v3 specification


## Error Handling
The application logs:
HTTP errors
NAV validation errors
Pagination issues
Empty responses

