
import database


def test_saved_document_fingerprint_is_detected(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_vendorflow.db"
    )

    database.init_db()

    vendor = {
        "vendor_name": "Test Vendor",
        "country": "India",
        "registration_number": "TEST-REG-001",
        "tax_id": "29ABCDE1234F1Z5",
        "bank_account_holder": "Test Vendor",
        "bank_account_number": "123456789012",
        "ifsc_code": "TEST0000001",
        "business_email": "test@example.com",
    }

    result = {
        "status": "APPROVED",
        "explanation": "Test application",
        "checks": [],
    }

    application_id = database.save_application(
        vendor,
        result,
        ["Registration document"],
        "2026-11-29T12:00:00+05:30",
    )

    fingerprints = {
        "abc123testhash": "Registration document"
    }

    database.save_document_fingerprints(
        application_id,
        fingerprints,
    )

    duplicates = database.find_duplicate_document_hashes(
        fingerprints
    )

    assert "abc123testhash" in duplicates
    assert duplicates["abc123testhash"]["application_id"] == application_id
    assert duplicates["abc123testhash"]["document_name"] == "Registration document"


def test_new_fingerprint_is_not_flagged(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "test_vendorflow.db"
    )

    database.init_db()

    duplicates = database.find_duplicate_document_hashes({
        "newfilehash123": "Tax document"
    })

    assert duplicates == {}
