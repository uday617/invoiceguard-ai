from pathlib import Path

from app.services.document import inspect_document
from app.services.extraction import rule_extract
from app.services.validation import validate_invoice

SAMPLES = Path(__file__).resolve().parents[2] / "sample-invoices"


def read_sample(name: str):
    data = (SAMPLES / name).read_bytes()
    return inspect_document(data, name, "application/pdf", 20)


def test_all_seven_sample_pdfs_are_readable_and_rule_results_are_observable():
    expected = {
        "01_clean_invoice.pdf": ("Northstar Office Supplies Ltd", "NS-2026-1042", 600.0, 2),
        "02_alternate_labels.pdf": ("Harbour Facilities Group", "HFG/77-2026", 600.0, 2),
        "03_math_mismatch.pdf": ("Cedar Technology Services", "CTS-3008", 660.0, 2),
        "04_duplicate_candidate.pdf": ("Northstar Office Supplies Limited", "NS 2026 1042", 600.0, 2),
        "06_credit_note_ambiguous_date.pdf": ("Alder Stationery PLC", "ALD-CN-2026-09", -120.0, 1),
        "07_multipage_invoice.pdf": ("Meridian Catering Services", "MCS-2026-552", 600.0, 2),
    }
    for filename, (supplier, number, total, line_count) in expected.items():
        mime, text, pages = read_sample(filename)
        parsed = rule_extract(text)
        assert mime == "application/pdf"
        assert len(pages) == (2 if filename.startswith("07") else 1)
        assert (parsed.supplier_name, parsed.invoice_number, parsed.total, len(parsed.line_items)) == (
            supplier, number, total, line_count
        )


def test_scan_without_ocr_text_does_not_invent_invoice_fields():
    _, text, pages = read_sample("05_scanned_low_quality.pdf")
    parsed = rule_extract(text)
    assert len(pages) == 1
    assert parsed.supplier_name is None
    assert parsed.invoice_number is None
    assert parsed.total is None
    assert parsed.line_items == []


def test_sample_mismatch_and_ambiguous_date_are_flagged():
    _, mismatch_text, _ = read_sample("03_math_mismatch.pdf")
    mismatch = rule_extract(mismatch_text)
    checks, _ = validate_invoice(mismatch.model_dump())
    assert any(c["code"] == "SUBTOTAL_PLUS_TAX" and c["status"] == "fail" for c in checks)

    _, credit_text, _ = read_sample("06_credit_note_ambiguous_date.pdf")
    credit = rule_extract(credit_text)
    _, warnings = validate_invoice(credit.model_dump())
    assert credit.document_type == "credit_note"
    assert credit.invoice_date == "04/05/2026"
    assert any("not normalized" in warning for warning in warnings)


def test_line_item_vat_rate_mismatch_is_a_failure():
    checks, _ = validate_invoice({
        "line_items": [{"net_amount": 100, "tax_rate": 20, "tax_amount": 25}],
    })
    tax_check = next(c for c in checks if c["code"] == "LINE_ITEM_TAX_CALCULATION")
    assert tax_check["status"] == "fail"
    assert tax_check["failures"][0] == {"line": 1, "expected": "20.00", "observed": "25"}


def test_missing_core_fields_remain_visible_as_warnings():
    _, warnings = validate_invoice({"document_type": "invoice"})
    assert any("Invoice number" in warning for warning in warnings)
    assert any("Supplier name" in warning for warning in warnings)


def test_demo_parser_reads_eur_code_and_european_decimal_amounts():
    text = "\n".join([
        "Supplier: Euro Office GmbH", "Invoice No: DE-15", "Currency: EUR", "Description",
        "Notebook", "2", "1.234,56 €", "2.469,12 €", "Subtotal EUR 2.469,12",
        "VAT EUR 469,13", "Total EUR 2.938,25",
    ])
    parsed = rule_extract(text)
    assert parsed.currency == "EUR"
    assert (parsed.subtotal, parsed.tax_total, parsed.total) == (2469.12, 469.13, 2938.25)
    assert parsed.line_items[0].unit_price == 1234.56
    assert parsed.line_items[0].net_amount == 2469.12
    checks, warnings = validate_invoice(parsed.model_dump())
    assert any(check["code"] == "SUBTOTAL_PLUS_TAX" and check["status"] == "pass" for check in checks)
    assert not any("Currency was not identified" in warning for warning in warnings)


def test_bare_dollar_symbol_is_not_guessed_as_usd():
    parsed = rule_extract("Supplier: Dollar Vendor\nInvoice No: D-100\nTotal: $10.00")
    assert parsed.currency is None
    assert parsed.total == 10.0
    _, warnings = validate_invoice(parsed.model_dump())
    assert any("Currency was not identified" in warning for warning in warnings)


def test_demo_parser_keeps_amount_due_source_evidence():
    parsed = rule_extract("Supplier: Example Ltd\nInvoice No: EX-1\nCurrency: EUR\nTotal: EUR 120,00\nAmount Due: EUR 120,00")
    assert parsed.amount_due == 120.0
    assert any(item.field == "amount_due" and "Amount Due" in (item.snippet or "") for item in parsed.evidence)
