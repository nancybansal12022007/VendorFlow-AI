# VendorFlow AI



**AI-assisted vendor onboarding and document verification**



VendorFlow AI is a Python and Streamlit prototype that helps collect vendor information, extract text from uploaded documents, compare important details, and flag potential verification issues for manual review.



## Features



\- Vendor application submission through a Streamlit interface.

\- PDF text extraction using PyMuPDF.

\- OCR fallback using Tesseract OCR.

\- Comparison of vendor details against uploaded documents.

\- Detection of missing or mismatched information.

\- SHA-256 document fingerprinting.

\- Duplicate document detection across applications.

\- Pending-review workflow for potential issues.

\- SQLite-based application history and audit trail.

\- CSV export and JSON verification results.



## Technology Stack



\- Python

\- Streamlit

\- SQLite

\- PyMuPDF

\- Tesseract OCR

\- pytesseract

\- Pillow

\- pandas

\- pytest



## Project Structure



```text

VendorFlow-AI/

â”œâ”€â”€ app.py

â”œâ”€â”€ database.py

â”œâ”€â”€ verification.py

â”œâ”€â”€ ocr_utils.py

â”œâ”€â”€ document_checks.py

â”œâ”€â”€ requirements.txt

â”œâ”€â”€ packages.txt

â”œâ”€â”€ README.md

â”œâ”€â”€ .gitignore

â”œâ”€â”€ tests/

â””â”€â”€ sample_data/

```



## Installation on Windows



1\. Install Python 3.12 or later.

2\. Install Tesseract OCR.

3\. Open PowerShell in the project directory.

4\. Create and activate a virtual environment:



```powershell

python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

```



5\. Install the Python dependencies:



```powershell

python -m pip install -r requirements.txt

```



6\. If Tesseract is not on your PATH, add its installation directory:



```powershell

$env:Path += ";C:\\Program Files\\Tesseract-OCR"

```



## Run the Application



```powershell

streamlit run app.py

```



Open the local address shown in the terminal, usually:



```text

http://localhost:8501

```



## Run Tests



```powershell

python -m pytest -v

```



## Verification Workflow



1\. Enter vendor information.

2\. Upload the required documents.

3\. Extract document text using PDF text extraction or OCR.

4\. Compare extracted information with submitted vendor details.

5\. Calculate SHA-256 fingerprints for uploaded files.

6\. Check for previously submitted identical documents.

7\. Flag potential issues for manual review.

8\. Save application and verification results in SQLite.



## Important Limitations



\- OCR extraction does not establish document authenticity.

\- Matching document information does not prove that a vendor is legitimate.

\- SHA-256 detects identical file contents, not altered versions of the same document.

\- GSTIN checks validate structure only; they do not provide official government verification.

\- Verification rules are prototype-level and may require manual review.

\- The application is not a production-grade compliance or KYC system.

\- Use fictional or synthetic information for demonstrations.

\- The SQLite database on a cloud deployment may not persist through restarts or redeployments.



## Project Status



Prototype with automated tests and a demonstrated document-verification and duplicate-screening workflow.



**VendorFlow AI â€” Simplifying vendor onboarding through automated document screening.**


