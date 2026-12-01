import hashlib
from io import BytesIO

from ocr_utils import calculate_document_hash


class FakeUpload:
    def __init__(self, name, content):
        self.name = name
        self.content = content

    def getvalue(self):
        return self.content


def test_same_file_has_same_hash():
    first = FakeUpload("document1.pdf", b"sample document content")
    second = FakeUpload("document2.pdf", b"sample document content")

    assert calculate_document_hash(first) == calculate_document_hash(second)


def test_different_files_have_different_hashes():
    first = FakeUpload("document1.pdf", b"document A")
    second = FakeUpload("document2.pdf", b"document B")

    assert calculate_document_hash(first) != calculate_document_hash(second)


def test_hash_matches_sha256_standard():
    content = b"VendorFlow test document"
    uploaded = FakeUpload("test.pdf", content)

    expected = hashlib.sha256(content).hexdigest()

    assert calculate_document_hash(uploaded) == expected
