from app.services.validation import validate_invoice

def test_total_reconciliation_passes():
    checks,warnings=validate_invoice({"document_type":"invoice","currency":"GBP","subtotal":500,"tax_total":100,"total":600,"line_items":[{"quantity":5,"unit_price":100,"net_amount":500}],"invoice_date":"2026-11-20","due_date":"2026-12-20","supplier_name":"ABC Ltd","invoice_number":"INV-1","evidence":[{"field":field,"confidence":"high"} for field in ["supplier_name","invoice_number","invoice_date","due_date","currency","subtotal","tax_total","total"]]})
    assert any(x["code"]=="SUBTOTAL_PLUS_TAX" and x["status"]=="pass" for x in checks)
    assert not warnings

def test_total_mismatch_is_flagged():
    checks,_=validate_invoice({"document_type":"invoice","subtotal":500,"tax_total":100,"total":660,"line_items":[]})
    assert any(x["code"]=="SUBTOTAL_PLUS_TAX" and x["status"]=="fail" for x in checks)

def test_non_iso_date_needs_review():
    _,warnings=validate_invoice({"invoice_date":"04/05/2026","due_date":"2026-05-30"})
    assert any("not normalized" in x for x in warnings)

def test_missing_both_dates_needs_review():
    _,warnings=validate_invoice({"document_type":"invoice","currency":"EUR","supplier_name":"Euro Office","invoice_number":"DE-15","subtotal":100,"tax_total":20,"total":120})
    assert any("Invoice and due dates were not found" in warning for warning in warnings)

def test_low_confidence_or_missing_field_evidence_is_flagged():
    data={"document_type":"invoice","currency":"EUR","supplier_name":"Euro Office","invoice_number":"DE-15","invoice_date":"2026-12-01","total":120,"amount_due":120,"evidence":[{"field":"supplier_name","confidence":"high"},{"field":"invoice_number","confidence":"low"},{"field":"invoice_date","confidence":"high"},{"field":"currency","confidence":"high"},{"field":"total","confidence":"high"}]}
    _,warnings=validate_invoice(data)
    assert any("Low-confidence" in warning and "invoice number" in warning for warning in warnings)
    assert any("No source evidence was returned for amount due" in warning for warning in warnings)

def test_three_decimal_currency_uses_three_decimal_tax_rounding():
    checks,_=validate_invoice({"currency":"KWD","line_items":[{"net_amount":0.333,"tax_rate":5,"tax_amount":0.02}]})
    tax_check=next(check for check in checks if check["code"]=="LINE_ITEM_TAX_CALCULATION")
    assert tax_check["status"]=="fail"
    assert tax_check["failures"][0]["expected"]=="0.017"
