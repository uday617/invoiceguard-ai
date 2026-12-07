# SmartDocs submission form notes

## GitHub repository

Published public repository: [https://github.com/uday617/invoiceguard-ai](https://github.com/uday617/invoiceguard-ai).

## Demo video or live link

Recording available: [Invoice Extraction and Verification Workflow Prototype (Loom, 4:19)](https://www.loom.com/share/8154f983dce44e98b7940bd57e4262a9). Live frontend: [https://frontend-bice-tau-qssrywn3mj.vercel.app/](https://frontend-bice-tau-qssrywn3mj.vercel.app/). Live backend: [https://invoiceguard-ai-agll.onrender.com](https://invoiceguard-ai-agll.onrender.com). [Health](https://invoiceguard-ai-agll.onrender.com/api/health) and [API docs](https://invoiceguard-ai-agll.onrender.com/docs) are available. See [DEMO_WALKTHROUGH.md](DEMO_WALKTHROUGH.md) for the difference between recorded coverage and other implemented features.

## Summary: key points of the README

InvoiceGuard AI accepts PDF and image invoices, extracts a draft record, checks basic arithmetic and duplicate candidates, displays evidence and the original document, and lets a clerk correct fields and record review history. It is a React/TypeScript frontend with a FastAPI backend, SQLite demo history, and optional backend-only Groq extraction. No action in the prototype approves or pays an invoice. No-key mode uses a limited rules parser, not AI.

## Assumptions

UK-style synthetic GBP examples, English documents, local SQLite and file storage, and human review. No council ledger, supplier master, PO/receipt system, or payment integration is connected. See [QUESTIONS_AND_ASSUMPTIONS.md](QUESTIONS_AND_ASSUMPTIONS.md).

## AI tools and time

Codex assisted with code review, implementation, tests, and documentation. The deployed health endpoint reports Groq configured, but the earlier synthetic invoice extraction hit HTTP 429 and fell back to demo rules. No accuracy claim is made. Time spent: about 4.5 hours, as reported by the project owner; confirm this estimate before submission.
