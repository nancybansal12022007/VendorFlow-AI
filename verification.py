"""Deterministic vendor onboarding checks for the VendorFlow AI demo.

This is a demonstration rules engine, not a legal, tax, banking, or KYC service.
It checks supplied values and file presence; it does not authenticate documents
or verify that a bank account/GST registration is genuine.
"""
from __future__ import annotations

import re
from typing import Any

REQUIRED_FIELDS = (
    "vendor_name", "country", "registration_number", "tax_id",
    "bank_account_holder", "bank_account_number", "ifsc_code", "business_email",
)
REQUIRED_DOCUMENTS = (
    "Company registration document", "Tax registration certificate", "Bank proof",
)

# GSTIN structure: 2-digit state code + 10-char PAN + entity number + Z + checksum char.
# This validates the shape only; it does NOT calculate/check the checksum or query GSTN.
GSTIN_PATTERN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_company_name(value: str) -> str:
    """Normalize common Indian legal suffixes and punctuation for comparison."""
    text = (value or "").upper().strip()
    text = re.sub(r"[.,&()'\-]", " ", text)
    text = re.sub(r"\bPRIVATE\s+LIMITED\b", "PVT LTD", text)
    text = re.sub(r"\bPRIVATELIMITED\b", "PVT LTD", text)
    text = re.sub(r"\bLIMITED\b", "LTD", text)
    text = re.sub(r"\bPVT\.?\s*LTD\.?\b", "PVT LTD", text)
    return " ".join(text.split())


def names_match(company: str, account_holder: str) -> bool:
    """Conservative exact match after normalizing common legal suffixes."""
    left, right = normalize_company_name(company), normalize_company_name(account_holder)
    return bool(left and right and left == right)


def validate_vendor(vendor: dict[str, Any], uploaded_documents: set[str], existing_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Return a transparent decision and a list of check results.

    Policy: any missing/uncertain/inconsistent evidence -> PENDING (human review).
    APPROVED only when every configured check passes. REJECTED is deliberately
    reserved for a confirmed disqualifying condition; this demo has no external
    authoritative source, so it does not auto-reject based on format alone.
    """
    checks: list[dict[str, str]] = []

    missing_fields = [field for field in REQUIRED_FIELDS if not str(vendor.get(field, "")).strip()]
    checks.append({
        "name": "Required information",
        "status": "FAIL" if missing_fields else "PASS",
        "detail": ("Missing: " + ", ".join(missing_fields)) if missing_fields else "All required fields are present.",
    })

    missing_docs = [doc for doc in REQUIRED_DOCUMENTS if doc not in uploaded_documents]
    checks.append({
        "name": "Required documents",
        "status": "FAIL" if missing_docs else "PASS",
        "detail": ("Missing: " + ", ".join(missing_docs)) if missing_docs else "All three required document files were supplied. File presence is checked; authenticity is not.",
    })

    country = str(vendor.get("country", "")).strip().lower()
    tax_id = str(vendor.get("tax_id", "")).strip().upper()
    if country == "india":
        tax_ok = bool(GSTIN_PATTERN.fullmatch(tax_id))
        tax_detail = "GSTIN structure matches the expected 15-character pattern; checksum and registration status are not verified." if tax_ok else "GSTIN does not match the expected 15-character structure. Confirm with the vendor / authoritative source."
    else:
        tax_ok = bool(tax_id)
        tax_detail = "Tax ID supplied; country-specific validation is not configured in this demo." if tax_ok else "Tax ID is missing."
    checks.append({"name": "Tax ID format", "status": "PASS" if tax_ok else "REVIEW", "detail": tax_detail})

    company = str(vendor.get("vendor_name", ""))
    holder = str(vendor.get("bank_account_holder", ""))
    bank_ok = names_match(company, holder)
    checks.append({
        "name": "Company / bank-holder name match",
        "status": "PASS" if bank_ok else "REVIEW",
        "detail": "Names match after legal-suffix normalization." if bank_ok else "Names differ after normalization. Obtain supporting evidence and review manually; do not auto-reject.",
    })

    email = str(vendor.get("business_email", "")).strip()
    email_ok = bool(EMAIL_PATTERN.fullmatch(email))
    checks.append({"name": "Business email format", "status": "PASS" if email_ok else "REVIEW", "detail": "Email has a basic valid format." if email_ok else "Email format appears invalid; ask the vendor to confirm it."})

    tax_duplicate = any(str(row.get("tax_id", "")).strip().upper() == tax_id and tax_id for row in existing_records)
    registration = str(vendor.get("registration_number", "")).strip().upper()
    reg_duplicate = any(str(row.get("registration_number", "")).strip().upper() == registration and registration for row in existing_records)
    duplicate = tax_duplicate or reg_duplicate
    duplicate_detail = "Possible duplicate detected: " + ", ".join(name for name, hit in (("tax ID", tax_duplicate), ("registration number", reg_duplicate)) if hit) if duplicate else "No matching tax ID or registration number found in this demo database."
    checks.append({"name": "Duplicate screening", "status": "REVIEW" if duplicate else "PASS", "detail": duplicate_detail})

    # Only complete, unambiguous, passing submissions are auto-approved.
    # This demo has no authoritative evidence to justify an automatic rejection.
    all_pass = all(item["status"] == "PASS" for item in checks)
    status = "APPROVED" if all_pass else "PENDING"
    reasons = [f"{item['name']}: {item['detail']}" for item in checks if item["status"] != "PASS"]
    if status == "APPROVED":
        explanation = "All configured demonstration checks passed. This is a workflow approval only, not independent KYC, tax, or bank verification."
    else:
        explanation = "Human review or additional information is required before onboarding can proceed. See the flagged checks below."
    return {
        "status": status,
        "explanation": explanation,
        "checks": checks,
        "missing_fields": missing_fields,
        "missing_documents": missing_docs,
        "reasons": reasons,
        "duplicate_detected": duplicate,
    }
