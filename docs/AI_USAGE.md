# AI usage

## AI used to build the prototype

Codex assisted with project review, implementation edits, test design, and documentation. I inspected the source changes and ran the checks listed in the verification log. Generated suggestions were treated as draft work and verified where the environment allowed.

## AI used by the application

When configured, the backend calls Groq's Chat Completions API using `qwen/qwen3.8-27b`. The model ID and API key are backend settings; the key is not exposed through the React app. The request asks for JSON Object Mode, then Pydantic validates the response shape. Text from invoices is treated as untrusted input in the extraction prompt. The current model supports text and image inputs and JSON modes according to the [official model page](https://console.groq.com/docs/model/qwen/qwen3.8-27b).

The application may send invoice text and rendered page images to Groq when an operator configures the key. Use synthetic documents for public demos. A valid JSON object is not a guarantee of accurate extraction. Deterministic arithmetic/date checks, evidence snippets, visible warnings, and a clerk review are still required.

Without a key, the app uses `demo-rules`, a small parser built for the included synthetic examples. It is not AI extraction and does not generalize to arbitrary supplier invoices. Scanned pages remain uncertain unless optional local RapidOCR or the configured vision model can read them.

## What was actually verified

- Mocked request tests inspect the endpoint, model, authorization placement, JSON mode, and image payload without making a network call.
- Mocked failure tests cover invalid credentials (HTTP 401), denied access (HTTP 403), HTTP 429, HTTP 503, malformed JSON, timeout, and fallback labeling.
- A minimal live `qwen/qwen3.8-27b` JSON request succeeded using the local backend key. Uploading a bundled synthetic invoice through the backend then received HTTP 429 and used the labelled demo fallback. This confirms key acceptance but does not verify invoice extraction accuracy. No real supplier document was sent.
- On 7 December 2026, the deployed health endpoint returned HTTP 200 and reported Groq configured for `qwen/qwen3.8-27b`. This only confirms deployment reachability and key configuration; a successful live invoice extraction has not been verified.
- Time spent: about 4.5 hours, as reported by the project owner; confirm this estimate before submission.
