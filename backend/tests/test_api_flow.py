from pathlib import Path
import csv
import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.session import Base, get_db
from app.main import app

SAMPLES = Path(__file__).resolve().parents[2] / "sample-invoices"


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))
    settings.storage_path.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "allow_demo_without_ai", True)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()


def upload(client, filename):
    path = SAMPLES / filename
    with path.open("rb") as source:
        return client.post("/api/invoices/upload", files={"file": (filename, source, "application/pdf")})


def test_upload_exact_and_normalized_duplicates_and_audit_flow(client):
    health = client.get("/api/health").json()
    assert health["status"] == "ok"
    assert health["ai_configured"] is False

    original = upload(client, "01_clean_invoice.pdf")
    assert original.status_code == 200
    original_record = original.json()
    assert original_record["extraction_provider"] == "demo-rules"
    assert original_record["review_status"] == "NEEDS_REVIEW"
    assert original_record["original_extraction"]["invoice_number"] == "NS-2026-1042"
    preview = client.get(f"/api/invoices/{original_record['id']}/file")
    assert preview.status_code == 200
    assert preview.headers["content-type"] == "application/pdf"
    assert preview.content.startswith(b"%PDF-")

    exact = upload(client, "01_clean_invoice.pdf").json()
    assert exact["review_status"] == "ON_HOLD"
    assert exact["duplicates"][0]["match_type"] == "exact_file"

    formatted = upload(client, "04_duplicate_candidate.pdf").json()
    assert formatted["review_status"] == "ON_HOLD"
    assert formatted["duplicates"]

    correction = client.patch(f"/api/invoices/{original_record['id']}", json={"invoice_number": "NS-2026-1042-CORRECTED", "note": "Test correction"})
    assert correction.status_code == 200
    corrected = correction.json()
    assert corrected["invoice_number"] == "NS-2026-1042-CORRECTED"
    assert corrected["original_extraction"]["invoice_number"] == "NS-2026-1042"
    assert corrected["review_events"][0]["action"] == "field_correction"

    reviewed = client.post(f"/api/invoices/{original_record['id']}/review", json={"decision": "mark_reviewed", "actor": "Test Clerk"})
    assert reviewed.status_code == 200
    assert reviewed.json()["review_status"] == "REVIEWED"
    assert reviewed.json()["duplicates"]
    assert reviewed.json()["review_events"][0]["action"] == "mark_reviewed"
    all_export = client.get("/api/invoices/export.csv")
    assert all_export.status_code == 200
    assert all_export.headers["content-type"].startswith("text/csv")
    assert all_export.content.startswith(b"\xef\xbb\xbf")
    selected_export = client.get("/api/invoices/export.csv", params=[("ids", original_record["id"])])
    exported_rows = list(csv.reader(io.StringIO(selected_export.content.decode("utf-8-sig"), newline="")))
    assert exported_rows[0][0:4] == ["invoice_id", "filename", "supplier", "invoice_number"]
    assert len(exported_rows) == 3  # Header plus both line items for the selected invoice.
    assert all(row[0] == original_record["id"] for row in exported_rows[1:])
    assert "line_tax_rate" in exported_rows[0]


def test_math_mismatch_and_scan_without_ai_are_held_for_human_review(client):
    mismatch = upload(client, "03_math_mismatch.pdf").json()
    assert mismatch["review_status"] == "ON_HOLD"
    assert any(check["status"] == "fail" for check in mismatch["checks"])
    reviewed_hold = client.post(f"/api/invoices/{mismatch['id']}/review", json={"decision":"mark_reviewed","actor":"Test Clerk"})
    assert reviewed_hold.status_code == 200
    assert reviewed_hold.json()["review_status"] == "REVIEWED"
    assert any(check["status"] == "fail" for check in reviewed_hold.json()["checks"])
    assert reviewed_hold.json()["review_events"][0]["action"] == "mark_reviewed"

    scan = upload(client, "05_scanned_low_quality.pdf").json()
    assert scan["review_status"] == "NEEDS_REVIEW"
    assert scan["vendor_name"] is None
    assert scan["total"] is None


def test_invalid_fake_pdf_oversize_and_page_limit_are_rejected(client, monkeypatch):
    fake = client.post("/api/invoices/upload", files={"file": ("fake.pdf", b"not a PDF", "application/pdf")})
    assert fake.status_code == 400

    malformed_pdf = client.post("/api/invoices/upload", files={"file": ("broken.pdf", b"%PDF-1.4\nnot a complete PDF", "application/pdf")})
    assert malformed_pdf.status_code == 400

    unsupported = client.post("/api/invoices/upload", files={"file": ("payload.exe", b"MZ", "application/octet-stream")})
    assert unsupported.status_code == 400

    monkeypatch.setattr(settings, "max_file_mb", 0)
    too_large = upload(client, "01_clean_invoice.pdf")
    assert too_large.status_code == 413
    monkeypatch.setattr(settings, "max_file_mb", 12)

    monkeypatch.setattr(settings, "max_pdf_pages", 1)
    too_many_pages = upload(client, "07_multipage_invoice.pdf")
    assert too_many_pages.status_code == 400
