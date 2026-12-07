import re
from difflib import SequenceMatcher
from decimal import Decimal
from app.services.currency import currency_tolerance

def norm(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (value or "").lower())

def find_duplicates(candidate: dict, prior: list[dict]) -> list[dict]:
    found=[]
    vendor=norm(candidate.get("vendor_name")); number=norm(candidate.get("invoice_number")); po=norm(candidate.get("purchase_order_number"))
    amount=candidate.get("total")
    for old in prior:
        old_vendor=norm(old.get("vendor_name")); old_number=norm(old.get("invoice_number")); old_po=norm(old.get("purchase_order_number"))
        if candidate.get("sha256") and candidate.get("sha256")==old.get("sha256"):
            found.append({"invoice_id":old["id"],"match_type":"exact_file","score":1.0,"reason":"The exact same file was uploaded before."}); continue
        vendor_score=SequenceMatcher(None,vendor,old_vendor).ratio() if vendor and old_vendor else 0
        number_score=SequenceMatcher(None,number,old_number).ratio() if number and old_number else 0
        same_amount=False
        candidate_currency=norm(candidate.get("currency")); old_currency=norm(old.get("currency"))
        try: same_amount=bool(candidate_currency and old_currency and candidate_currency==old_currency and amount is not None and old.get("total") is not None and abs(Decimal(str(amount))-Decimal(str(old["total"]))) <= currency_tolerance(candidate.get("currency")))
        except Exception: pass
        exact_identity=bool(vendor and old_vendor and vendor==old_vendor and number and old_number and number==old_number)
        fuzzy_identity=(vendor_score>=0.80 and number_score>=0.78 and same_amount)
        po_identity=(vendor_score>=0.92 and po and old_po and po==old_po and same_amount and number_score>=0.55)
        if exact_identity or fuzzy_identity or po_identity:
            reason="Supplier and invoice reference match after normalization." if exact_identity else "Supplier, similar invoice reference and amount match; inspect for OCR or formatting differences."
            if po_identity and not exact_identity: reason="Supplier, purchase-order reference and amount match; inspect whether this is a repeated invoice."
            found.append({"invoice_id":old["id"],"match_type":"strong" if exact_identity else "possible","score":round((vendor_score+number_score)/2,3),"reason":reason})
    return found
