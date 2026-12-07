# 3–5 minute demo walkthrough

## Before recording

1. Start the backend and frontend using the README steps. Confirm `/api/health` responds.
2. Choose the extraction mode honestly. If Groq is not connected, leave it in demo mode and say the parser is rules-based. If testing Groq, use only the synthetic PDFs and confirm the UI reports Groq for that invoice.
3. Use a fresh local demo database or clear it using the app's local developer setup. Keep the provided synthetic invoices unchanged.
4. Do not show or read `.env` values, API keys, local account data, or real supplier documents in the recording.

## Recording script (about 4 minutes)

**0:00–0:30 — Dashboard and mode.** Show the invoice register and health/mode indicator. State that this prototype assists review and cannot approve or pay invoices. Say whether this run uses Groq or demo rules.

**0:30–1:20 — Clean upload.** Upload `01_clean_invoice.pdf`. Open the record and compare supplier, invoice number, dates, line items, subtotal, tax, and total with the original PDF preview. Show evidence snippets and explain that the source document remains the authority.

**1:20–2:00 — Financial exception.** Upload `03_math_mismatch.pdf`. Point out £500 + £100 versus the displayed £660, show the failed reconciliation and `ON_HOLD` status, and note that the app does not silently correct the invoice.

**2:00–2:35 — Duplicate candidate.** Upload `04_duplicate_candidate.pdf` after invoice 01. Show the supplier/reference formatting difference and potential match. Explain that this is a candidate for clerk comparison, not proof of duplicate payment.

**2:35–3:00 — Messy document.** Upload `06_credit_note_ambiguous_date.pdf`. Show the credit-note type, negative values, and raw `04/05/2026` date warning; do not guess a locale.

**3:00–3:40 — Correction and audit.** Correct one field after comparing with the source, save it, and show the field-correction event and preserved original extraction snapshot. Mark it reviewed and show the review event. State again that review is not payment approval.

**3:40–4:00 — Limits.** Mention that this demo has no council ledger, user authentication, supplier master, production storage, or payment integration. Invite the reviewer to inspect the README and verification log.

## Recording and link status

No screen recording was created in this workspace and no hosted demo URL exists. After recording, add the real link to the README and submission form. Do not replace this note with a guessed URL.
