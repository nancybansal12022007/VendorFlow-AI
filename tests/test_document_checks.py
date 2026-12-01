from document_checks import compare_documents


def sample_vendor():
    return {
        "vendor_name": "BluePeak Digital Solutions Pvt Ltd",
        "tax_id": "29ABCDE1234F1Z5",
        "registration_number": "DEMO-REG-0002",
        "bank_account_holder": "BluePeak Digital Solutions Private Limited",
        "bank_account_number": "000000000002",
        "ifsc_code": "DEMO0000002",
    }


def sample_ocr():
    return {
        "Company Registration Document": {
            "status": "SUCCESS",
            "text": (
                "Company: BluePeak Digital Solutions Pvt Ltd\n"
                "Demo reference: DEMO-REG-0002"
            ),
        },
        "Tax Registration Certificate": {
            "status": "SUCCESS",
            "text": "Demo tax identifier: 29ABCDE1234F1Z5",
        },
        "Bank Proof": {
            "status": "SUCCESS",
            "text": (
                "Account holder: BluePeak Digital Solutions Private Limited\n"
                "Account number: 000000000002\n"
                "IFSC: DEMO0000002"
            ),
        },
    }


def get_check(checks, name):
    return next(check for check in checks if check["name"] == name)


def test_all_documents_match():
    checks = compare_documents(sample_vendor(), sample_ocr())

    assert len(checks) == 6
    assert all(check["status"] == "MATCH" for check in checks)


def test_incorrect_gstin_is_flagged():
    vendor = sample_vendor()
    vendor["tax_id"] = "27ABCDE1234F1Z5"

    checks = compare_documents(vendor, sample_ocr())

    assert get_check(checks, "GSTIN")["status"] == "MISMATCH"


def test_incorrect_registration_number_is_flagged():
    vendor = sample_vendor()
    vendor["registration_number"] = "WRONG-REG-0001"

    checks = compare_documents(vendor, sample_ocr())

    assert get_check(checks, "Registration number")["status"] == "MISMATCH"


def test_missing_ocr_information_requires_review():
    ocr = sample_ocr()
    ocr["Tax Registration Certificate"]["text"] = ""

    checks = compare_documents(sample_vendor(), ocr)

    assert get_check(checks, "GSTIN")["status"] == "REVIEW"


def test_unavailable_document_requires_review():
    ocr = sample_ocr()
    ocr["Bank Proof"]["status"] = "FAILED"

    checks = compare_documents(sample_vendor(), ocr)

    assert get_check(checks, "Bank account holder")["status"] == "REVIEW"
    assert get_check(checks, "Bank account number")["status"] == "REVIEW"
    assert get_check(checks, "IFSC code")["status"] == "REVIEW"


def test_incorrect_bank_account_number_is_flagged():
    vendor = sample_vendor()
    vendor["bank_account_number"] = "000000000099"

    checks = compare_documents(vendor, sample_ocr())

    assert get_check(checks, "Bank account number")["status"] == "MISMATCH"


def test_incorrect_ifsc_is_flagged():
    vendor = sample_vendor()
    vendor["ifsc_code"] = "ABCD0000001"

    checks = compare_documents(vendor, sample_ocr())

    assert get_check(checks, "IFSC code")["status"] == "MISMATCH"


def test_missing_bank_account_number_requires_review():
    ocr = sample_ocr()
    ocr["Bank Proof"]["text"] = (
        "Account holder: BluePeak Digital Solutions Private Limited\n"
        "IFSC: DEMO0000002"
    )

    checks = compare_documents(sample_vendor(), ocr)

    assert get_check(checks, "Bank account number")["status"] == "REVIEW"
