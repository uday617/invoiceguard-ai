from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
import re
from app.services.currency import currency_quantum, currency_tolerance

def dec(value):
    if value is None: return None
    try: return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError): return None

def validate_invoice(data: dict) -> tuple[list[dict], list[str]]:
    checks, warnings = [], []
    currency = data.get("currency")
    quantum = currency_quantum(currency)
    tolerance = currency_tolerance(currency)
    items = data.get("line_items") or []
    item_sum = Decimal("0")
    item_counted = False
    tax_failures = []
    for index, item in enumerate(items, start=1):
        net = dec(item.get("net_amount"))
        if net is None and item.get("quantity") is not None and item.get("unit_price") is not None:
            q, p = dec(item.get("quantity")), dec(item.get("unit_price"))
            if q is not None and p is not None: net = q * p
        if net is not None:
            item_sum += net
            item_counted = True
        rate, observed_tax = dec(item.get("tax_rate")), dec(item.get("tax_amount"))
        if net is not None and rate is not None and observed_tax is not None and Decimal("0") <= rate <= Decimal("100"):
            # Accept common model conventions: 0.2 or 20 both mean 20%.
            fraction = rate / Decimal("100") if rate > Decimal("1") else rate
            expected_tax = (net * fraction).quantize(quantum, rounding=ROUND_HALF_UP)
            if abs(expected_tax - observed_tax) > tolerance:
                tax_failures.append({"line": index, "expected": str(expected_tax), "observed": str(observed_tax)})
    if tax_failures:
        checks.append({"code":"LINE_ITEM_TAX_CALCULATION", "label":"Line-item tax calculation", "status":"fail", "failures":tax_failures, "message":"One or more line-item tax amounts do not match the stated tax rate."})
    elif any(dec(i.get("tax_rate")) is not None and dec(i.get("tax_amount")) is not None for i in items):
        checks.append({"code":"LINE_ITEM_TAX_CALCULATION", "label":"Line-item tax calculation", "status":"pass", "message":"Line-item tax amounts match their stated tax rates."})
    subtotal, tax, total = dec(data.get("subtotal")), dec(data.get("tax_total")), dec(data.get("total"))
    if item_counted and subtotal is not None:
        diff = abs(item_sum - subtotal)
        checks.append({"code":"LINE_ITEMS_TO_SUBTOTAL", "label":"Line items vs subtotal", "status":"pass" if diff <= tolerance else "fail", "expected":str(item_sum), "observed":str(subtotal), "message":"Line-item values reconcile with the extracted subtotal." if diff <= tolerance else "Line-item sum does not match the extracted subtotal."})
    if subtotal is not None and tax is not None and total is not None:
        expected = subtotal + tax
        diff = abs(expected - total)
        checks.append({"code":"SUBTOTAL_PLUS_TAX", "label":"Subtotal + tax vs total", "status":"pass" if diff <= tolerance else "fail", "expected":str(expected), "observed":str(total), "message":"Subtotal plus tax matches the total." if diff <= tolerance else "Total does not reconcile with subtotal plus tax (other charges/discounts may explain it)."})
    else:
        checks.append({"code":"TOTAL_RECONCILIATION", "label":"Financial totals", "status":"review", "message":"Not enough extracted values to independently reconcile subtotal, tax and total."})
    if data.get("invoice_date") and data.get("due_date"):
        try:
            d1, d2 = date.fromisoformat(data["invoice_date"]), date.fromisoformat(data["due_date"])
            checks.append({"code":"DATE_ORDER", "label":"Invoice date vs due date", "status":"pass" if d2 >= d1 else "fail", "message":"Due date is on or after invoice date." if d2 >= d1 else "Due date is earlier than invoice date."})
        except Exception:
            warnings.append("One or more dates are not normalized to YYYY-MM-DD. Confirm the date format manually.")
    elif data.get("invoice_date") or data.get("due_date"):
        warnings.append("A date is missing; confirm invoice and due dates from the source document.")
    else:
        warnings.append("Invoice and due dates were not found. Confirm the dates from the source document.")
    if data.get("invoice_number") is None: warnings.append("Invoice number was not found. Duplicate detection will be weaker.")
    if data.get("supplier_name") is None: warnings.append("Supplier name was not found. Verify supplier identity.")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency.strip(), re.I):
        warnings.append("Currency was not identified as a three-letter ISO code. Confirm the invoice currency before comparing or recording amounts.")
    evidence = data.get("evidence") or []
    if not evidence:
        warnings.append("No field-level source evidence was returned. Compare every extracted value with the original document.")
    else:
        evidence_by_field = {str(item.get("field", "")): item for item in evidence if isinstance(item, dict)}
        field_labels = {"supplier_name":"supplier", "invoice_number":"invoice number", "invoice_date":"invoice date", "due_date":"due date", "currency":"currency", "subtotal":"subtotal", "tax_total":"tax total", "total":"total", "amount_due":"amount due"}
        for field, label in field_labels.items():
            if data.get(field) is not None and field not in evidence_by_field:
                warnings.append(f"No source evidence was returned for {label}. Verify it against the original document.")
        uncertain = [str(item.get("field", "field")).replace("_", " ") for item in evidence if isinstance(item, dict) and str(item.get("confidence", "medium")).lower() in {"low", "not_found"}]
        if uncertain:
            warnings.append("Low-confidence or missing evidence needs human review: " + ", ".join(uncertain) + ".")
    if data.get("document_type") in {"credit_note", "proforma", "receipt", "unknown"}:
        warnings.append(f"Document type is '{data.get('document_type')}'. Confirm that it should enter an invoice payment workflow.")
    return checks, warnings
