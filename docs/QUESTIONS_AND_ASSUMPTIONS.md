# Questions & Assumptions

## Questions I asked and questions I'd still ask

No council contact was available for this prototype, so there are no confirmed answers. I would ask:

1. Which jurisdiction, tax rules, and e-invoicing requirements apply?
2. Which currencies, languages, and invoice date conventions are in use?
3. What file types, page counts, scan quality, and handwritten content should be supported?
4. Is there an approved supplier master with legal IDs and aliases?
5. Are purchase orders, receipt records, and payment history available for matching?
6. What does council policy consider a duplicate, including credit notes, replacements, and recurring invoices?
7. Who can view, edit, hold, reject, review, and approve records?
8. Is a third-party AI provider permitted? Which DPA, data residency, retention, and security controls are required?
9. What are the records retention, deletion, audit, and legal hold requirements?
10. Must the service run in council infrastructure or an approved cloud region?
11. Which accessibility, screen-reader, and language requirements apply?
12. What volume and response time are expected?
13. Which export formats and payment-system integrations are required?
14. What evidence should a clerk see for each extracted value, and what confidence threshold is acceptable?
15. What malware scanning, encryption, identity, backup, and incident response controls are mandatory?

## Assumptions I made

- The examples are synthetic UK-style invoices in GBP and English. They do not define a tax policy.
- The schema supports ISO currency codes; this prototype does not verify currency against supplier or council records.
- Digital PDFs and scanned PDF/JPG/PNG are in scope. Handwriting and arbitrary layouts are not guaranteed.
- SQLite and local file storage are used for a single-user demo. The local register is not the council's ledger and cannot detect payments made elsewhere.
- The limited rules parser handles included samples only. Groq is optional; each run visibly identifies whether it used Groq or the demo parser.
- The clerk owns decisions. Marking a document reviewed records a review action and cannot authorize or initiate payment.
- Uploads contain synthetic documents for public demos. Real council files require security, privacy, procurement, and data-processing approval first.
- The live demo uses Render for the backend and Vercel for the frontend. Render's free service and local SQLite/file storage are for synthetic demo data only, not invoice retention.
- There are no database migrations yet. SQLAlchemy creates the current schema at startup; schema evolution needs a migration tool before real deployment.

## Known limits and risks

- A valid model response can still contain incorrect values; provider accuracy has not been measured here.
- Optional OCR can confuse similar characters, decimal separators, and ambiguous dates.
- Evidence snippets and confidence are review aids, not independent proof. PDF bounding-box highlighting is not implemented.
- Duplicate matches are candidates. Supplier aliases are not verified against legal identity.
- Arithmetic checks cover line-item subtotal reconciliation, simple subtotal + tax = total, and line-item tax-rate calculations when both rate and tax amount are present. Discounts, freight, withholding, multiple tax treatments, and jurisdictional rounding need configured rules.
- Monetary database fields use floating-point columns; production should migrate them to fixed precision.
- Authentication, tenant separation, malware scanning, production file storage, key management, immutable audit storage, and external ledger integrations are not implemented.
