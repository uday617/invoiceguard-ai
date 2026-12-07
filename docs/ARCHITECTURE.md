# Architecture and processing decisions

```mermaid
flowchart TD
    A[Clerk uploads PDF or image] --> B[FastAPI upload validation]
    B --> C[SHA-256 file fingerprint]
    C --> D[PyMuPDF text and page rendering]
    D --> E{Selectable text available?}
    E -->|No / weak| F[Optional local RapidOCR]
    E -->|Yes| G[Canonical invoice extraction]
    F --> G
    G --> H{Groq API key configured?}
    H -->|Yes| I[Qwen multimodal extraction / JSON]
    H -->|No| J[Limited sample-only regex fallback]
    I --> K[Pydantic schema validation]
    J --> K
    K --> L[Canonical data normalizer]
    L --> M[Decimal totals and date checks]
    L --> N[Duplicate candidate matcher]
    C --> N
    M --> O[SQLite invoice and evidence record]
    N --> O
    O --> P[Clerk review and correction]
    P --> Q[Review event audit record]
    P --> R[CSV export]
```

## Key design choices

- **Template-independent field mapping:** supplier-specific labels are interpreted semantically by the AI model and mapped to canonical fields. The regex fallback only supports a few sample labels and is intentionally disclosed as limited.
- **Hybrid document processing:** selectable PDF text is preferred; image-only pages can be sent to the vision model. RapidOCR is an optional local dependency rather than a mandatory heavy install.
- **Bounded visual batches:** Groq vision accepts at most three page images per request, so scanned pages are batched in groups of three. Digital pages contribute their full extracted text to the request.
- **JSON is not correctness:** model output is shape-validated, then independent Python rules validate arithmetic and dates. A correct schema does not prove that a value was read correctly.
- **Money arithmetic:** financial checks use `Decimal` in Python. The database stores monetary fields as floating-point for this prototype; production should migrate these to fixed-precision `NUMERIC` columns.
- **Duplicate matching:** exact SHA-256 matches are certain file duplicates. Supplier/reference matches and fuzzy reference + amount matches are candidates requiring human review. Same supplier and amount alone never triggers a duplicate flag.
- **Human authority:** review events record clerk corrections and status decisions. There is no payment endpoint, bank transfer action or external payment integration.
- **Fallback transparency:** when Groq is missing or errors, the app labels the run as demo rules and forces a review status. It never labels a fallback parse as AI extraction.

## Known technical limitations

- The demo regex parser does not generalize to arbitrary supplier documents.
- Evidence snippets are not yet linked to precise PDF bounding-box coordinates; users compare them with the embedded source preview.
- The arithmetic checker currently handles basic subtotal + tax and line-items-to-subtotal reconciliation only.
- Database money columns are `Float`, suitable only for this prototype; production needs decimal storage and migration.
- Authentication, tenant isolation, malware scanning, encryption at rest, immutable audit storage and external ledger integrations are not implemented.
