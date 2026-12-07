from app.services.duplicates import find_duplicates, norm

def test_invoice_number_normalization():
    assert norm("INV-00 1/2026") == "inv0012026"

def test_duplicate_detected_after_label_format_change():
    old={"id":"old","vendor_name":"ABC Supplies Ltd","invoice_number":"INV-001-2026","total":600,"currency":"GBP","purchase_order_number":"PO-1","sha256":"oldhash"}
    new={"id":"new","vendor_name":"ABC Supplies Limited","invoice_number":"INV 001 2026","total":600,"currency":"GBP","purchase_order_number":"PO-1","sha256":"newhash"}
    matches=find_duplicates(new,[old])
    assert matches and matches[0]["match_type"] in {"strong","possible"}

def test_same_vendor_and_amount_alone_is_not_duplicate():
    old={"id":"old","vendor_name":"ABC Supplies Ltd","invoice_number":"INV-001","total":600,"purchase_order_number":None,"sha256":"oldhash"}
    new={"id":"new","vendor_name":"ABC Supplies Ltd","invoice_number":"INV-099","total":600,"purchase_order_number":None,"sha256":"newhash"}
    assert find_duplicates(new,[old]) == []

def test_fuzzy_amount_match_requires_same_currency():
    old={"id":"old","vendor_name":"ABC Supplies Ltd","invoice_number":"INV-001-2026","total":100,"currency":"EUR","purchase_order_number":None,"sha256":"oldhash"}
    new={"id":"new","vendor_name":"ABC Supplies Limited","invoice_number":"INV-001-2027","total":100,"currency":"USD","purchase_order_number":None,"sha256":"newhash"}
    assert find_duplicates(new,[old]) == []

def test_duplicate_amount_tolerance_uses_currency_precision():
    old={"id":"old","vendor_name":"ABC Supplies Ltd","invoice_number":"INV-001-2026","total":100,"currency":"KWD","purchase_order_number":None,"sha256":"oldhash"}
    new={"id":"new","vendor_name":"ABC Supplies Limited","invoice_number":"INV-001-2027","total":100.01,"currency":"KWD","purchase_order_number":None,"sha256":"newhash"}
    assert find_duplicates(new,[old]) == []
