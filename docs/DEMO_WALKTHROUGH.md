# 3–5 minute demo walkthrough

## Published recording

- **Loom:** [Invoice Extraction and Verification Workflow Prototype](https://www.loom.com/share/8154f983dce44e98b7940bd57e4262a9)
- **Duration:** 4 minutes 19 seconds (provided by the project owner).
- **Shown:** dashboard, invoice upload and extraction, mathematical verification, duplicate candidate detection, and human review.
- **Not explicitly shown:** editing and saving extracted fields, review history, and CSV export. These are application features but are not covered by this video.
- The recording is a visual product demonstration, not an automated test, and does not prove successful live AI invoice extraction.

## Optional extended demo workflow

The following suggested workflow includes features beyond the published recording. Do not describe the unshown steps as part of that video.

1. Open the [live Vercel frontend](https://frontend-bice-tau-qssrywn3mj.vercel.app/) and confirm the [Render health endpoint](https://invoiceguard-ai-agll.onrender.com/api/health) responds. Render's free service may need time to wake after inactivity.
2. The health endpoint reported Groq configured at the last check, but this does not prove a successful invoice extraction. Check each invoice's extraction-provider label and any fallback warning. Use only the included synthetic PDFs.
3. The hosted register was empty when checked on 7 December 2026. Upload the provided samples as needed; do not clear or delete hosted data as part of the demo.
4. Do not show or read `.env` values, API keys, or real supplier documents in the recording.

## Suggested script (about 4 minutes; supplementary, not the published recording)

**0:00–0:30 — Dashboard and mode.** Show the invoice register and health/mode indicator. State that this prototype assists review and cannot approve or pay invoices. Say whether this run uses Groq or demo rules.

**0:30–1:20 — Clean upload.** Upload `01_clean_invoice.pdf`. Open the record and compare supplier, invoice number, dates, line items, subtotal, tax, and total with the original PDF preview. Show evidence snippets and explain that the source document remains the authority.

**1:20–2:00 — Financial exception.** Upload `03_math_mismatch.pdf`. Point out £500 + £100 versus the displayed £660, show the failed reconciliation and `ON_HOLD` status, and note that the app does not silently correct the invoice.

**2:00–2:35 — Duplicate candidate.** Upload `04_duplicate_candidate.pdf` after invoice 01. Show the supplier/reference formatting difference and potential match. Explain that this is a candidate for clerk comparison, not proof of duplicate payment.

**2:35–3:00 — Messy document.** Upload `06_credit_note_ambiguous_date.pdf`. Show the credit-note type, negative values, and raw `04/05/2026` date warning; do not guess a locale.

**3:00–3:40 — Correction and audit.** Correct one field after comparing with the source, save it, and show the field-correction event and preserved original extraction snapshot. Mark it reviewed and show the review event. State again that review is not payment approval.

**3:40–4:00 — Limits.** Mention that this demo has no council ledger, user authentication, supplier master, production storage, or payment integration. Invite the reviewer to inspect the README and verification log.

## Live application links

- Frontend: [https://frontend-bice-tau-qssrywn3mj.vercel.app/](https://frontend-bice-tau-qssrywn3mj.vercel.app/)
- Backend: [https://invoiceguard-ai-agll.onrender.com](https://invoiceguard-ai-agll.onrender.com)
- API health: [https://invoiceguard-ai-agll.onrender.com/api/health](https://invoiceguard-ai-agll.onrender.com/api/health)
- API documentation: [https://invoiceguard-ai-agll.onrender.com/docs](https://invoiceguard-ai-agll.onrender.com/docs)
