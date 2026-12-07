from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base

def utcnow():
    return datetime.now(timezone.utc)

class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(100))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    vendor_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    invoice_number: Mapped[str | None] = mapped_column(String(150), nullable=True, index=True)
    invoice_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(40), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    purchase_order_number: Mapped[str | None] = mapped_column(String(150), nullable=True)
    document_type: Mapped[str] = mapped_column(String(40), default="invoice")
    subtotal: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax_total: Mapped[float | None] = mapped_column(Float, nullable=True)
    total: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount_due: Mapped[float | None] = mapped_column(Float, nullable=True)
    line_items_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    extraction_json: Mapped[str] = mapped_column(Text, default="{}")
    checks_json: Mapped[str] = mapped_column(Text, default="[]")
    duplicates_json: Mapped[str] = mapped_column(Text, default="[]")
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    source_text: Mapped[str] = mapped_column(Text, default="")
    extraction_provider: Mapped[str] = mapped_column(String(80), default="demo-rules")
    extraction_status: Mapped[str] = mapped_column(String(40), default="completed")
    review_status: Mapped[str] = mapped_column(String(40), default="NEEDS_REVIEW")
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    review_events = relationship("ReviewEvent", back_populates="invoice", cascade="all, delete-orphan")

class ReviewEvent(Base):
    __tablename__ = "review_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    invoice_id: Mapped[str] = mapped_column(ForeignKey("invoices.id"), index=True)
    actor: Mapped[str] = mapped_column(String(120), default="Demo Clerk")
    action: Mapped[str] = mapped_column(String(80))
    before_json: Mapped[str] = mapped_column(Text, default="{}")
    after_json: Mapped[str] = mapped_column(Text, default="{}")
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    invoice = relationship("Invoice", back_populates="review_events")
