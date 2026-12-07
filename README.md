# The Invoice That Almost Got Paid: Uday Singh Gurjar

## The problem, in my words

Accounts teams retype supplier invoices from inconsistent PDFs and scans. A transcription mistake or missed repeat invoice can cause an incorrect or duplicate payment. InvoiceGuard AI extracts a reviewable draft, runs explicit checks, and keeps the clerk in control. It never approves or pays an invoice.

## Questions I asked (and the answers), and questions I'd still ask

I did not have access to a council contact, so none of these answers are confirmed. The questions and working assumptions are in [Questions & Assumptions](docs/QUESTIONS_AND_ASSUMPTIONS.md). Before using real council documents, I would need answers about jurisdiction and tax rules, the supplier and payment ledgers, duplicate policy, data residency, retention, security, access roles, accessibility, throughput, and approved AI providers.

## Assumptions I made

The samples are synthetic UK-style GBP invoices. The AI prompt requests ISO currency codes; the UI stores those codes and warns when a code is missing or malformed. The demo parser handles common EUR comma-decimal notation and a limited set of explicit currency codes; ambiguous symbols are left unidentified and flagged. The dashboard groups amounts by currency and does not convert or add unlike currencies. The app accepts PDF/JPG/PNG, stores the demo register in local SQLite and local files, and requires clerks to review uncertain or held records. It has no council ledger, supplier master, purchase-order system, authentication, or payment integration. Groq is optional. Without a key, the app uses a limited rules parser for the included examples and labels that mode clearly. No real supplier documents should be sent to the optional provider without council approval.

## What I built and how to run it

The frontend is React, TypeScript, and Vite. The API is FastAPI with Pydantic and SQLAlchemy. PyMuPDF reads selectable PDF text and renders pages; optional RapidOCR can add local OCR. When configured, the backend can send text and up to three scan images per Groq request to `qwen/qwen3.8-27b`, then validates the JSON with Pydantic. The current Groq model page lists text and image input, vision, JSON Object Mode, and JSON Schema Mode. This application requests JSON Object Mode and validates the result locally; valid JSON does not guarantee correct extraction. See [model capabilities](https://console.groq.com/docs/model/qwen/qwen3.8-27b), [vision input](https://console.groq.com/docs/vision), [structured outputs](https://console.groq.com/docs/structured-outputs), and [rate limits](https://console.groq.com/docs/rate-limits). Rate limits and free-tier availability depend on the account and can change; check the current console before a demo.

### Local setup

Requirements: Python 3.11+, Node.js 20+, and npm.

Backend (PowerShell):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit backend/.env only if you have an approved Groq key.
python run.py
```

The API is at `http://127.0.0.1:8000`; interactive API docs are at `/docs`.

Frontend (second terminal):

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The UI is at `http://localhost:5173`. Set `GROQ_API_KEY` only in `backend/.env` or the backend host's secret settings. Never put it in a `VITE_*` variable, frontend file, command history, log, or commit. Locally, `backend/.env` takes priority over Windows user environment variables; restart the backend after changing it. The top bar says **Groq key set** when a value is present; this does not verify the key. A rejected key (401) or rate limit (429) is shown on that invoice and the app uses the limited demo parser. Without a key, the top bar says **Demo extraction mode** and each record identifies **Demo rule-based extraction**.

Optional OCR: install `rapidocr-onnxruntime` in the backend virtual environment. Without OCR or Groq, image-only scans remain unfilled and need clerk review.

Docker Compose is an optional local demo: create `backend/.env` from its example, then run `docker compose up --build` from the project root. The Compose frontend defaults to `http://localhost:8000`; change its `VITE_API_URL` build argument if the browser cannot reach the API there. SQLite and uploads use local storage.

### Deployment

- **GitHub repository:** [uday617/invoiceguard-ai](https://github.com/uday617/invoiceguard-ai) (public)
- **Live frontend:** [InvoiceGuard AI on Vercel](https://frontend-bice-tau-qssrywn3mj.vercel.app/)
- **Live backend:** [InvoiceGuard AI API on Render](https://invoiceguard-ai-agll.onrender.com)
- **Backend health:** [API health endpoint](https://invoiceguard-ai-agll.onrender.com/api/health)
- **API documentation:** [Swagger UI](https://invoiceguard-ai-agll.onrender.com/docs)

The frontend is hosted on Vercel and its built bundle points to the Render backend. The backend CORS response allows the deployed Vercel origin. On 7 December 2026, the frontend, backend health endpoint, and API docs returned HTTP 200; the health endpoint reported Groq configured for `qwen/qwen3.8-27b`. This confirms service reachability and configuration only, not successful invoice extraction or model accuracy.

This is demo hosting only. The Render service uses local SQLite and file storage without persistent storage, and the free instance may spin down. Database records and uploaded files can disappear after restart, spin-down, or redeploy. The register was empty when checked on 7 December 2026. Re-upload synthetic examples during a demo. Do not use this deployment for council or other sensitive documents. See [Render's free-service limits](https://render.com/docs/free) and [Vercel deployment documentation](https://vercel.com/docs/deployments/overview).

## How I checked it works

The current verification record is in [docs/VERIFICATION_LOG.md](docs/VERIFICATION_LOG.md). It separates rules-parser/sample checks, mocked Groq request and failure checks, the frontend production build, backend HTTP integration tests, live-provider checks, and deployment reachability checks. The backend suite passed 32 tests and `npm run build` succeeded. A minimal live Groq JSON request succeeded with the local backend key; the synthetic invoice upload then reached Groq but hit the account's HTTP 429 limit and used the labelled demo fallback. No live invoice extraction or accuracy claim is made. The HTTP integration tests use an isolated test database and synthetic PDFs; they are not a browser end-to-end test.

Run checks from the project root:

```powershell
cd backend
python -m pytest -q
cd ..\frontend
npm run build
```

## How I used AI tools

Codex assisted with code review, implementation changes, test design, and documentation editing. I reviewed the resulting changes and ran the checks listed in the verification log. The application optionally calls Groq only from the backend when an operator configures a key. See [docs/AI_USAGE.md](docs/AI_USAGE.md). Time spent: **about 4.5 hours**.

## What I'd do next with more time

I would validate field accuracy against a larger independently labelled invoice set; add supplier, PO, receipt, and paid-ledger matching; implement council-specific tax and rounding rules; use fixed-precision money storage and database migrations; add authentication, roles, tenant separation, malware scanning, secure object storage, retention controls, and immutable audit storage; and test with the council's approved providers and deployment environment.

## Demo: link to a 3–5 minute video

- **Loom recording (4 minutes 19 seconds):** [Invoice Extraction and Verification Workflow Prototype](https://www.loom.com/share/8154f983dce44e98b7940bd57e4262a9)
- **Live frontend:** [InvoiceGuard AI on Vercel](https://frontend-bice-tau-qssrywn3mj.vercel.app/)
- **Live backend:** [InvoiceGuard AI API on Render](https://invoiceguard-ai-agll.onrender.com)
- [Backend health](https://invoiceguard-ai-agll.onrender.com/api/health) · [API documentation](https://invoiceguard-ai-agll.onrender.com/docs)

The recording shows the dashboard, invoice upload and extraction, mathematical verification, duplicate candidate detection, and human review. Field editing/saving, review history, and CSV export are implemented but are not explicitly shown in this recording. The approximately 4.5-hour time estimate is owner-reported; please confirm it before submission.
