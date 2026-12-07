import pytest
from app.services.document import inspect_document, DocumentError

def test_reject_fake_pdf():
    with pytest.raises(DocumentError):
        inspect_document(b"not a pdf", "invoice.pdf", "application/pdf", 10)

def test_reject_unsupported_extension():
    with pytest.raises(DocumentError):
        inspect_document(b"abc", "invoice.docx", "application/octet-stream", 10)
