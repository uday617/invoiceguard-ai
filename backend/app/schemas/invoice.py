from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class LineItem(BaseModel):
    description: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    tax_rate: float | None = None
    net_amount: float | None = None
    tax_amount: float | None = None

class FieldEvidence(BaseModel):
    field: str
    page: int | None = None
    snippet: str | None = None
    confidence: Literal["high", "medium", "low", "not_found"] = "medium"

class ExtractedInvoice(BaseModel):
    document_type: str = "invoice"
    supplier_name: str | None = None
    supplier_address: str | None = None
    supplier_tax_id: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    purchase_order_number: str | None = None
    subtotal: float | None = None
    tax_total: float | None = None
    total: float | None = None
    amount_due: float | None = None
    line_items: list[LineItem] = Field(default_factory=list)
    evidence: list[FieldEvidence] = Field(default_factory=list)
    extraction_notes: list[str] = Field(default_factory=list)

class InvoiceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vendor_name: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    purchase_order_number: str | None = None
    subtotal: float | None = None
    tax_total: float | None = None
    total: float | None = None
    amount_due: float | None = None
    document_type: str | None = None
    line_items: list[LineItem] | None = None
    note: str = "Manual correction"

class ReviewRequest(BaseModel):
    decision: Literal["mark_reviewed", "needs_review", "hold", "reject"]
    actor: str = "Demo Clerk"
    note: str = ""
