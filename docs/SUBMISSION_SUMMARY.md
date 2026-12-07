# SmartDocs submission form notes

## GitHub repository

Pending. GitHub CLI authentication is invalid in the current environment. See [GITHUB_SETUP.md](GITHUB_SETUP.md) for safe commands to create the dedicated `invoiceguard-ai` repository after authentication.

## Demo video or live link

Pending. No recording or deployment was created. Use [DEMO_WALKTHROUGH.md](DEMO_WALKTHROUGH.md), then paste the real link here and in the README.

## Summary: key points of the README

InvoiceGuard AI accepts PDF and image invoices, extracts a draft record, checks basic arithmetic and duplicate candidates, displays evidence and the original document, and lets a clerk correct fields and record review history. It is a React/TypeScript frontend with a FastAPI backend, SQLite demo history, and optional backend-only Groq extraction. No action in the prototype approves or pays an invoice. No-key mode uses a limited rules parser, not AI.

## Assumptions

UK-style synthetic GBP examples, English documents, local SQLite and file storage, and human review. No council ledger, supplier master, PO/receipt system, or payment integration is connected. See [QUESTIONS_AND_ASSUMPTIONS.md](QUESTIONS_AND_ASSUMPTIONS.md).

## AI tools and time

Codex assisted with code review, implementation, tests, and documentation. A minimal Groq JSON request succeeded; a synthetic invoice extraction then hit HTTP 429 and fell back to demo rules. No accuracy claim is made. **Time spent: [owner to enter measured time; not tracked].**
