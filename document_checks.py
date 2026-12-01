import re
import unicodedata


def normalize_name(value):
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = value.lower()
    value = re.sub(r"[^a-z0-9]", "", value)

    for suffix in ("privatelimited", "pvtltd", "limited", "ltd"):
        if value.endswith(suffix):
            value = value[:-len(suffix)]

    return value


def normalize_code(value):
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())


def compare_documents(vendor, ocr_results):
    checks = []

    def add_check(name, expected, extracted):
        if not extracted:
            status = "REVIEW"
            detail = "Information could not be reliably extracted."
        elif expected == extracted:
            status = "MATCH"
            detail = "Extracted information matches the application."
        else:
            status = "MISMATCH"
            detail = f"Application: {expected} | Document: {extracted}"

        checks.append({
            "name": name,
            "status": status,
            "detail": detail
        })

    documents = {
        name.lower(): data.get("text", "")
        for name, data in ocr_results.items()
        if data.get("status") == "SUCCESS"
    }

    def find_document(keyword):
        for name, text in documents.items():
            if keyword in name:
                return text
        return ""

    company_text = find_document("company registration")
    tax_text = find_document("tax registration")
    bank_text = find_document("bank proof")

    # Company name
    company_match = re.search(
        r"Company\s*:\s*(.+)",
        company_text,
        re.IGNORECASE
    )
    company_extracted = company_match.group(1).strip() if company_match else ""

    add_check(
        "Company name",
        normalize_name(vendor.get("vendor_name", "")),
        normalize_name(company_extracted)
    )

    # GSTIN
    gstin_match = re.search(
        r"(?:GSTIN|tax identifier)\s*:\s*([A-Z0-9]{15})",
        tax_text,
        re.IGNORECASE
    )
    gstin_extracted = gstin_match.group(1).upper() if gstin_match else ""

    add_check(
        "GSTIN",
        str(vendor.get("tax_id", "")).strip().upper(),
        gstin_extracted
    )

    # Registration number
    registration_match = re.search(
        r"(?:Demo\s+)?reference\s*:\s*([A-Z0-9-]+)",
        company_text,
        re.IGNORECASE
    )
    registration_extracted = (
        registration_match.group(1).strip().upper()
        if registration_match else ""
    )

    add_check(
        "Registration number",
        str(vendor.get("registration_number", "")).strip().upper(),
        registration_extracted
    )

    # Bank account holder
    bank_match = re.search(
        r"Account holder\s*:\s*(.+)",
        bank_text,
        re.IGNORECASE
    )
    bank_extracted = bank_match.group(1).strip() if bank_match else ""

    add_check(
        "Bank account holder",
        normalize_name(vendor.get("bank_account_holder", "")),
        normalize_name(bank_extracted)
    )

    # Bank account number
    account_match = re.search(
        r"(?:Account number|Account no\.?|A/c no\.?)\s*:\s*([A-Z0-9-]+)",
        bank_text,
        re.IGNORECASE
    )
    account_extracted = (
        normalize_code(account_match.group(1))
        if account_match else ""
    )

    add_check(
        "Bank account number",
        normalize_code(vendor.get("bank_account_number", "")),
        account_extracted
    )

    # IFSC code
    ifsc_match = re.search(
        r"IFSC\s*:\s*([A-Z0-9]{11})",
        bank_text,
        re.IGNORECASE
    )
    ifsc_extracted = ifsc_match.group(1).upper() if ifsc_match else ""

    add_check(
        "IFSC code",
        normalize_code(vendor.get("ifsc_code", "")),
        ifsc_extracted
    )

    return checks
