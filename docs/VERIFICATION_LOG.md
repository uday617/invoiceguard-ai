# Verification Log

All observed results below are from this workspace on **7 December 2026**. The samples are synthetic. Rules-parser results are not Groq accuracy results. Groq calls and UI/browser end-to-end testing are recorded separately.

## A. Rules-based extraction and sample invoice checks

The test run reads each sample PDF with PyMuPDF and calls the included deterministic parser. The sample assertions passed. The low-quality scan is expected to yield no fields in no-key mode.

| File | Scenario | Expected result | Actual observed result | Errors / limits | Verification |
|---|---|---|---|---|---|
| `01_clean_invoice.pdf` | Clean digital invoice | Extract supplier, reference, totals and line items | Northstar Office Supplies Ltd; `NS-2026-1042`; £500 subtotal; £100 VAT; £600 total; 2 line items | Parser only recognizes a limited label set; no live AI call succeeded | `test_all_seven_sample_pdfs...`; compared parser output with PDF text and recalculated £500 + £100 |
| `02_alternate_labels.pdf` | Bill Ref, Date Issued, Payment By, Particulars | Map sample aliases to canonical fields | Harbour Facilities Group; `HFG/77-2026`; £500 subtotal; £100 VAT; £600 total; 2 line items | This confirms only the synthetic layout, not general layout independence | Same sample test; compared labels and totals with PDF text |
| `03_math_mismatch.pdf` | Displayed total differs from subtotal + VAT | Flag and hold; do not silently fix | Cedar Technology Services; `CTS-3008`; extracted £660 total; reconciliation failed; API status `ON_HOLD` | The simple rule does not model discounts, freight, or special tax rules | Rules validation test plus HTTP upload flow; recalculated £500 + £100 = £600 |
| `04_duplicate_candidate.pdf` | Same supplier/reference/amount with formatting differences | Flag a candidate for human comparison | Northstar Office Supplies Limited; `NS 2026 1042`; API found a potential match to invoice 01 and held it | Name/reference similarity is not proof of supplier identity or duplicate payment | API flow uploaded invoice 01 first, then this sample; inspected duplicate response |
| `05_scanned_low_quality.pdf` | Low-quality image-only scan | Do not invent fields; warn/hold for human review without OCR/provider | No supplier, invoice number, total, or line items from rules parser; API status `NEEDS_REVIEW` | Optional RapidOCR and live vision extraction were unavailable; no-key mode cannot read this scan | Sample test confirmed no output; HTTP integration upload confirmed review status |
| `06_credit_note_ambiguous_date.pdf` | Credit note with `04/05/2026` date | Preserve raw date, identify credit note, require review | Alder Stationery PLC; `ALD-CN-2026-09`; `credit_note`; date kept as `04/05/2026`; -£100 subtotal, -£20 VAT, -£120 total | The date remains locale-ambiguous; clerk must confirm its meaning | Sample parser + validation tests; compared heading/date and checked negative arithmetic |
| `07_multipage_invoice.pdf` | Two-page invoice with continued line items | Read both pages without losing items | Meridian Catering Services; `MCS-2026-552`; 2 pages; £500 subtotal; £100 VAT; £600 total; 2 line items | Rules parser is only tested on this synthetic continuation layout; no precise PDF region highlights | Sample test checked page count, both parsed items, and totals against the source |

## B. Groq integration checks

- **Earlier live attempt:** `GROQ_API_KEY` was present in the backend environment, but the API hostname could not be resolved (`getaddrinfo failed`). Digital and scanned PDF attempts used the visibly labelled `demo-rules` fallback.
- **Live retest (7 December 2026):** the backend loaded the key from `backend/.env` (without printing it) and a minimal `qwen/qwen3.8-27b` JSON request succeeded. Uploading synthetic `01_clean_invoice.pdf` through the API returned HTTP 200 but Groq responded HTTP 429; the record correctly used `demo-rules` and displayed the free-tier rate-limit warning. This verifies key acceptance and request format, but not successful AI invoice extraction or model accuracy. Groq rate limits vary by account and time; check the account's Limits page and response reset headers before retrying.
- **Request format:** a mocked HTTP client verified the backend chat-completions endpoint, backend authorization header, configured model ID, JSON Object response format, and image payload construction. The test key is a literal test fixture, not a credential.
- **Failure cases:** mocked tests cover invalid credentials (HTTP 401), denied access (HTTP 403), HTTP 429, HTTP 503, malformed JSON, and read timeout. They verify actionable errors and demo fallback warnings. These are not live provider tests.
- **Vision batching:** mocked calls verify images are batched at three per request and full selectable text is sent once, avoiding repeated line-item extraction across batches.
- **Currency handling:** a synthetic EUR invoice using `1.234,56 €` and explicit `EUR` labels parsed to 1,234.56 / 2,469.12 / 2,938.25 and reconciled. A bare `$` is left unknown because it cannot distinguish USD from other dollar currencies. Dashboard amounts are grouped by currency, with no FX conversion. Fuzzy amount-based duplicate matching requires the same currency. Tax and amount tolerances use the currency's minor-unit precision; a KWD regression case checks three-decimal rounding.
- **Evidence review:** missing source evidence for populated key fields and model confidence marked `low` / `not_found` now add human-review warnings; demo-parser `amount_due` snippets are included when present.
- Official capabilities and account-dependent limits are linked in the README. Current documentation lists `qwen/qwen3.8-27b` as supporting text/images, vision, JSON Object Mode and JSON Schema Mode. This app requests JSON Object Mode, not JSON Schema Mode.

## C. Frontend production build

- `npm ci` from a clean isolated copy using the checked-in `frontend/package-lock.json` — **passed**; 72 packages added, 73 audited, zero vulnerabilities reported by npm.
- `npm run build` in that clean copy — **passed** with TypeScript compilation and Vite production bundling; 1,578 modules transformed.
- `npm run build` in the project frontend after restoring generated dependencies — **passed**; the same 1,578 modules were transformed.
- An initial in-place `npm ci` could not unlink native binaries locked by another Windows process. This was an environment/file-lock issue; it did not alter tracked source. The isolated install and production build succeeded.

## D. Backend HTTP integration tests

- Created a fresh `backend/.venv` with Python 3.13.17 and installed the pinned `backend/requirements.txt` dependencies — **passed**.
- `.venv\\Scripts\\python.exe -m pytest -q` — **24 passed** in the earlier fresh environment. After currency/date/evidence and review-flow fixes, `python -m pytest -q` — **32 passed**; frontend `npm run build` — **passed**. Mark reviewed now changes an ON_HOLD record to REVIEWED while retaining its duplicate/check warnings in the record. The review UI exposes, edits, adds, and removes line items, with tax amount/rate shown; Cancel restores the saved draft. Both runs produced only dependency deprecation warnings.
- `test_api_flow.py` uses FastAPI `TestClient`, a temporary in-memory SQLite database, a temporary upload folder, no-key mode, and synthetic PDFs. It covers upload, exact duplicate, formatted duplicate candidate, field correction, preservation of the original extraction snapshot, review history, selected/all CSV export, UTF-8 BOM/line-item columns, arithmetic hold, scan review, fake PDF, unsupported extension, size limit, and page limit.
- Invoice register refresh now preserves the list without auto-opening the newest invoice; switching invoices resets the detail panel to the top. CSV is one row per line item, includes invoice/review metadata, supports selected IDs or all records, and uses Excel-friendly UTF-8 BOM plus CRLF.
- This is backend HTTP integration coverage, not a browser-driven end-to-end test. The first expanded test run exposed a real route-order bug: `/api/invoices/export.csv` was captured by `/api/invoices/{invoice_id}`. The export route was moved before the dynamic route and the full suite passed afterward.
- Existing `backend/data/invoiceguard.db` and `backend/storage/` files were not used by the integration fixture. Tests use temporary isolated storage and database state.

## E. Deployment reachability (7 December 2026)

- Public GitHub repository: [uday617/invoiceguard-ai](https://github.com/uday617/invoiceguard-ai).
- Vercel frontend: [https://frontend-bice-tau-qssrywn3mj.vercel.app/](https://frontend-bice-tau-qssrywn3mj.vercel.app/) returned HTTP 200 and the page title `InvoiceGuard AI`.
- Render backend health: [https://invoiceguard-ai-agll.onrender.com/api/health](https://invoiceguard-ai-agll.onrender.com/api/health) returned HTTP 200 with `status=ok`, `ai_configured=true`, and model `qwen/qwen3.8-27b`. The API reported zero invoices at this check. This verifies configuration/reachability only, not a successful extraction.
- Render API docs: [https://invoiceguard-ai-agll.onrender.com/docs](https://invoiceguard-ai-agll.onrender.com/docs) returned HTTP 200 with the Swagger UI title `InvoiceGuard AI - Swagger UI`.
- A read-only GET to `/api/invoices` with the Vercel `Origin` returned HTTP 200, an empty register, and `Access-Control-Allow-Origin` matching the frontend. The Vercel JavaScript bundle contained the Render backend URL.
- These URL checks do not constitute a browser-based invoice upload test, end-to-end workflow test, persistent-storage test, or live AI extraction accuracy test.

## F. Screen recording

- Published Loom recording: [Invoice Extraction and Verification Workflow Prototype](https://www.loom.com/share/8154f983dce44e98b7940bd57e4262a9), duration **4 minutes 19 seconds** (provided by the project owner).
- The visual demonstration covers the dashboard, invoice upload and extraction, mathematical verification, duplicate candidate detection, and human review.
- This is a visual product demonstration, not an additional automated test or evidence of successful live AI invoice extraction.
- Editing and saving extracted fields, review history, and CSV export are implemented in the application but are not explicitly demonstrated in this recording.

## Not verified / still pending

- Full successful live AI extraction of an invoice: not verified because the synthetic upload received HTTP 429 and fell back. Retry after the account limit resets; inspect Groq's Limits page.
- Browser-level UI workflow: attempted with temporary isolated services and the local Edge browser, but the Edge app server connection was refused. No invoice was uploaded through the browser. Computer Use was then stopped by the user, so no further browser action was taken.
- Successful live AI invoice extraction accuracy: not verified; the prior synthetic invoice call received HTTP 429 and used the demo-rules fallback.
- Persistent production database/storage: not configured or tested; the demo uses local SQLite and uploaded files on a free Render service.
- Malware scanning is not implemented. Upload checks validate file extension, PDF signature/readability, configured size, page count, and image decoding only.
