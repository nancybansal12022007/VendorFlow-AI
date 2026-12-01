import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification import validate_vendor

BASE = {
    "vendor_name": "Northstar Technologies Pvt Ltd",
    "country": "India",
    "registration_number": "DEMO-REG-0001",
    "tax_id": "27ABCDE1234F1Z5",
    "bank_account_holder": "Northstar Technologies Private Limited",
    "bank_account_number": "000000000001",
    "ifsc_code": "DEMO0000001",
    "business_email": "accounts@northstar.example",
}
DOCS = {"Company registration document", "Tax registration certificate", "Bank proof"}

class VerificationTests(unittest.TestCase):
    def test_happy_path_approved(self):
        result = validate_vendor(BASE, DOCS, [])
        self.assertEqual(result["status"], "APPROVED")

    def test_missing_document_pending(self):
        result = validate_vendor(BASE, DOCS - {"Bank proof"}, [])
        self.assertEqual(result["status"], "PENDING")
        self.assertIn("Bank proof", result["missing_documents"])

    def test_bank_name_mismatch_pending(self):
        vendor = dict(BASE, bank_account_holder="Other Business Services Ltd")
        result = validate_vendor(vendor, DOCS, [])
        self.assertEqual(result["status"], "PENDING")
        self.assertTrue(any("Names differ" in reason for reason in result["reasons"]))

    def test_duplicate_tax_id_pending(self):
        result = validate_vendor(BASE, DOCS, [BASE])
        self.assertEqual(result["status"], "PENDING")
        self.assertTrue(result["duplicate_detected"])

    def test_invalid_tax_format_pending_not_rejected(self):
        vendor = dict(BASE, tax_id="NOT-A-GSTIN")
        result = validate_vendor(vendor, DOCS, [])
        self.assertEqual(result["status"], "PENDING")

if __name__ == "__main__":
    unittest.main()
