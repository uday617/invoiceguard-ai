from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
import hashlib, json, csv, io
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.core.config import settings
from app.db.session import Base, engine, get_db
from app.models.invoice import Invoice, ReviewEvent
from app.schemas.invoice import InvoiceUpdate, ReviewRequest
from app.services.document import inspect_document, maybe_ocr, DocumentError
from app.services.extraction import extract_invoice
from app.services.validation import validate_invoice
from app.services.duplicates import find_duplicates

Base.metadata.create_all(bind=engine)
settings.storage_path.mkdir(parents=True, exist_ok=True)
app = FastAPI(title=settings.app_name, version="1.0.0", description="Evidence-backed invoice extraction and human review prototype.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def parse_json(value, fallback):
    try: return json.loads(value) if value else fallback
    except Exception: return fallback

def invoice_dict(row: Invoice, include_source=False):
    result={
        "id":row.id,"original_filename":row.original_filename,"mime_type":row.mime_type,"vendor_name":row.vendor_name,
        "invoice_number":row.invoice_number,"invoice_date":row.invoice_date,"due_date":row.due_date,"currency":row.currency,
        "purchase_order_number":row.purchase_order_number,"document_type":row.document_type,"subtotal":row.subtotal,
        "tax_total":row.tax_total,"total":row.total,"amount_due":row.amount_due,
        "line_items":parse_json(row.line_items_json,[]),"evidence":parse_json(row.evidence_json,[]),
        "original_extraction":parse_json(row.extraction_json,{}),
        "checks":parse_json(row.checks_json,[]),"duplicates":parse_json(row.duplicates_json,[]),
        "warnings":parse_json(row.warnings_json,[]),"extraction_provider":row.extraction_provider,
        "extraction_status":row.extraction_status,"review_status":row.review_status,"page_count":row.page_count,
        "created_at":row.created_at.isoformat() if row.created_at else None,"updated_at":row.updated_at.isoformat() if row.updated_at else None,
        "review_events":[{"id":e.id,"actor":e.actor,"action":e.action,"note":e.note,"created_at":e.created_at.isoformat() if e.created_at else None} for e in sorted(row.review_events,key=lambda x:x.id,reverse=True)]
    }
    if include_source: result["source_text"]=row.source_text
    return result

def status_for(checks, warnings, duplicates, extraction_error, document_type):
    if duplicates or any(c.get("status")=="fail" for c in checks): return "ON_HOLD"
    if extraction_error or warnings or any(c.get("status")!="pass" for c in checks) or document_type!="invoice": return "NEEDS_REVIEW"
    return "READY_FOR_REVIEW"

@app.get("/api/health")
def health():
    return {"status":"ok","app":settings.app_name,"ai_configured":bool(settings.groq_api_key),"ai_model":settings.groq_model if settings.groq_api_key else None,"demo_fallback":settings.allow_demo_without_ai}

@app.get("/api/invoices")
def list_invoices(db: Session=Depends(get_db)):
    rows=db.query(Invoice).order_by(desc(Invoice.created_at)).all()
    return {"items":[invoice_dict(r) for r in rows],"count":len(rows)}

@app.get("/api/invoices/export.csv")
def export_csv(ids: list[str] | None=Query(default=None), db: Session=Depends(get_db)):
    query=db.query(Invoice).order_by(desc(Invoice.created_at))
    if ids is not None:
        query=query.filter(Invoice.id.in_(set(ids)))
    rows=query.all()
    stream=io.StringIO(newline=""); writer=csv.writer(stream,lineterminator="\r\n")
    writer.writerow(["invoice_id","filename","supplier","invoice_number","invoice_date","due_date","currency","purchase_order_number","document_type","subtotal","tax_total","total","amount_due","line_description","quantity","unit_price","line_tax_rate","line_net_amount","line_tax_amount","review_status","extraction_provider","duplicate_match_count","warning_count","created_at"])
    def safe_text(value):
        text="" if value is None else str(value)
        return "'"+text if text.startswith(("=","+","-","@","\t","\r")) else text
    for row in rows:
        items=parse_json(row.line_items_json,[]) or [None]
        base=[row.id,safe_text(row.original_filename),safe_text(row.vendor_name),safe_text(row.invoice_number),safe_text(row.invoice_date),safe_text(row.due_date),safe_text(row.currency),safe_text(row.purchase_order_number),safe_text(row.document_type),row.subtotal,row.tax_total,row.total,row.amount_due]
        for item in items:
            writer.writerow(base+([safe_text(item.get("description")),item.get("quantity"),item.get("unit_price"),item.get("tax_rate"),item.get("net_amount"),item.get("tax_amount")] if item else ["","","","","",""])+[safe_text(row.review_status),safe_text(row.extraction_provider),len(parse_json(row.duplicates_json,[])),len(parse_json(row.warnings_json,[])),row.created_at.isoformat() if row.created_at else ""])
    content="\ufeff"+stream.getvalue()
    filename="invoiceguard-selected.csv" if ids is not None else "invoiceguard-export.csv"
    return StreamingResponse(iter([content]),media_type="text/csv; charset=utf-8",headers={"Content-Disposition":f"attachment; filename={filename}"})

@app.post("/api/invoices/upload")
async def upload_invoice(file: UploadFile=File(...), db: Session=Depends(get_db)):
    data=await file.read(settings.max_file_mb*1024*1024+1)
    if len(data)>settings.max_file_mb*1024*1024: raise HTTPException(413,f"File exceeds the {settings.max_file_mb} MB limit.")
    try: mime,text,pages=inspect_document(data,file.filename or "invoice",file.content_type or "",settings.max_pdf_pages)
    except DocumentError as exc: raise HTTPException(400,str(exc))
    sha=hashlib.sha256(data).hexdigest()
    invoice_id=str(uuid4()); suffix=Path(file.filename or "invoice").suffix.lower(); stored=f"{invoice_id}{suffix}"
    (settings.storage_path/stored).write_bytes(data)
    ocr_text,used_ocr=maybe_ocr(pages)
    if ocr_text: text=(text+"\n\n"+ocr_text).strip()
    try:
        extracted,provider,extraction_error=await extract_invoice(text,pages)
    except Exception as exc:
        (settings.storage_path/stored).unlink(missing_ok=True)
        raise HTTPException(502,str(exc))
    values=extracted.model_dump()
    checks,warnings=validate_invoice(values)
    if extraction_error: warnings.insert(0,extraction_error)
    if used_ocr: warnings.append("Local OCR was used for one or more scanned pages; verify OCR-sensitive values against the original.")
    prior=db.query(Invoice).all()
    duplicate_input={"id":invoice_id,"sha256":sha,"vendor_name":values.get("supplier_name"),"invoice_number":values.get("invoice_number"),"total":values.get("total"),"currency":values.get("currency"),"purchase_order_number":values.get("purchase_order_number")}
    duplicates=find_duplicates(duplicate_input,[{"id":p.id,"sha256":p.sha256,"vendor_name":p.vendor_name,"invoice_number":p.invoice_number,"total":p.total,"currency":p.currency,"purchase_order_number":p.purchase_order_number} for p in prior])
    status=status_for(checks,warnings,duplicates,extraction_error,values.get("document_type","invoice"))
    row=Invoice(id=invoice_id,original_filename=(file.filename or "invoice")[:255],stored_filename=stored,mime_type=mime,sha256=sha,
        vendor_name=values.get("supplier_name"),invoice_number=values.get("invoice_number"),invoice_date=values.get("invoice_date"),due_date=values.get("due_date"),
        currency=values.get("currency"),purchase_order_number=values.get("purchase_order_number"),document_type=values.get("document_type") or "unknown",
        subtotal=values.get("subtotal"),tax_total=values.get("tax_total"),total=values.get("total"),amount_due=values.get("amount_due"),
        line_items_json=json.dumps([x for x in values.get("line_items",[])]),evidence_json=json.dumps(values.get("evidence",[])),
        extraction_json=json.dumps(values),checks_json=json.dumps(checks),duplicates_json=json.dumps(duplicates),warnings_json=json.dumps(warnings),
        source_text=text[:100000],extraction_provider=provider,extraction_status="fallback" if extraction_error else "completed",review_status=status,page_count=len(pages))
    db.add(row); db.commit(); db.refresh(row)
    return invoice_dict(row,include_source=True)

@app.get("/api/invoices/{invoice_id}")
def get_invoice(invoice_id: str, db: Session=Depends(get_db)):
    row=db.get(Invoice,invoice_id)
    if not row: raise HTTPException(404,"Invoice not found")
    return invoice_dict(row,include_source=True)

@app.get("/api/invoices/{invoice_id}/file")
def get_invoice_file(invoice_id: str, db: Session=Depends(get_db)):
    row=db.get(Invoice,invoice_id)
    if not row: raise HTTPException(404,"Invoice not found")
    path=settings.storage_path/row.stored_filename
    if not path.exists(): raise HTTPException(404,"Stored invoice file is missing")
    return FileResponse(path,media_type=row.mime_type,filename=row.original_filename,content_disposition_type="inline")

@app.patch("/api/invoices/{invoice_id}")
def update_invoice(invoice_id: str, payload: InvoiceUpdate, db: Session=Depends(get_db)):
    row=db.get(Invoice,invoice_id)
    if not row: raise HTTPException(404,"Invoice not found")
    changes=payload.model_dump(exclude={"note"},exclude_unset=True)
    before={k:getattr(row,k,None) for k in changes if k!="line_items"}
    if "line_items" in changes:
        before["line_items"] = parse_json(row.line_items_json, [])
    for key,value in changes.items():
        if key=="line_items": row.line_items_json=json.dumps([x.model_dump() for x in value])
        elif value is not None or key in {"vendor_name","invoice_number","invoice_date","due_date","currency","purchase_order_number","subtotal","tax_total","total","amount_due"}: setattr(row,key,value)
    updated={k:(changes[k] if k!="line_items" else [x.model_dump() for x in changes[k]]) for k in changes}
    event=ReviewEvent(invoice_id=row.id,action="field_correction",before_json=json.dumps(before),after_json=json.dumps(updated),note=payload.note)
    db.add(event)
    data={"supplier_name":row.vendor_name,"invoice_number":row.invoice_number,"invoice_date":row.invoice_date,"due_date":row.due_date,"currency":row.currency,"purchase_order_number":row.purchase_order_number,"subtotal":row.subtotal,"tax_total":row.tax_total,"total":row.total,"amount_due":row.amount_due,"document_type":row.document_type,"line_items":parse_json(row.line_items_json,[])}
    checks,warnings=validate_invoice(data)
    if row.extraction_status == "fallback":
        warnings.insert(0, "This invoice used the demo/fallback extractor. Verify every value against the original document.")
    duplicates=find_duplicates({"id":row.id,"sha256":row.sha256,"vendor_name":row.vendor_name,"invoice_number":row.invoice_number,"total":row.total,"currency":row.currency,"purchase_order_number":row.purchase_order_number},[ {"id":p.id,"sha256":p.sha256,"vendor_name":p.vendor_name,"invoice_number":p.invoice_number,"total":p.total,"currency":p.currency,"purchase_order_number":p.purchase_order_number} for p in db.query(Invoice).filter(Invoice.id!=row.id).all()])
    row.checks_json=json.dumps(checks); row.warnings_json=json.dumps(warnings); row.duplicates_json=json.dumps(duplicates)
    row.review_status=status_for(checks,warnings,duplicates,row.extraction_status == "fallback",row.document_type)
    db.commit(); db.refresh(row)
    return invoice_dict(row,include_source=True)

@app.post("/api/invoices/{invoice_id}/review")
def review_invoice(invoice_id: str, payload: ReviewRequest, db: Session=Depends(get_db)):
    row=db.get(Invoice,invoice_id)
    if not row: raise HTTPException(404,"Invoice not found")
    before={"review_status":row.review_status}
    if payload.decision=="mark_reviewed": row.review_status="REVIEWED"
    elif payload.decision=="needs_review": row.review_status="NEEDS_REVIEW"
    elif payload.decision=="hold": row.review_status="ON_HOLD"
    else: row.review_status="REJECTED_BY_CLERK"
    db.add(ReviewEvent(invoice_id=row.id,actor=payload.actor,action=payload.decision,before_json=json.dumps(before),after_json=json.dumps({"review_status":row.review_status}),note=payload.note))
    db.commit(); db.refresh(row)
    return invoice_dict(row)
