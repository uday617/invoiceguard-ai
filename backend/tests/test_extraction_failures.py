import asyncio
import json

import httpx
import pytest

from app.core.config import settings
from app.services import extraction


def test_no_key_uses_labeled_rules_fallback(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "allow_demo_without_ai", True)
    result, provider, warning = asyncio.run(extraction.extract_invoice("", []))
    assert provider == "demo-rules"
    assert warning and "No Groq key" in warning
    assert result.supplier_name is None


def test_malformed_provider_response_falls_back_with_warning(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")

    async def malformed(*args, **kwargs):
        raise ValueError("malformed JSON response")

    monkeypatch.setattr(extraction, "_groq_call", malformed)
    result, provider, warning = asyncio.run(extraction.extract_invoice("", [{"page": 1, "text": "", "image": b"png"}]))
    assert provider == "demo-rules"
    assert warning and "malformed JSON" in warning
    assert result.supplier_name is None


def test_rate_limit_and_timeout_failures_are_visible(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")
    pages = [{"page": 1, "text": "", "image": b"png"}]

    async def rate_limited(*args, **kwargs):
        raise RuntimeError("Groq free-tier rate limit reached.")

    monkeypatch.setattr(extraction, "_groq_call", rate_limited)
    _, provider, warning = asyncio.run(extraction.extract_invoice("", pages))
    assert provider == "demo-rules"
    assert "rate limit" in warning

    async def timed_out(*args, **kwargs):
        raise TimeoutError("simulated provider timeout")

    monkeypatch.setattr(extraction, "_groq_call", timed_out)
    _, provider, warning = asyncio.run(extraction.extract_invoice("", pages))
    assert provider == "demo-rules"
    assert "timeout" in warning


def test_vision_pages_are_batched_without_repeating_full_text(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")
    observed_text = []

    async def fake_call(text, images=None):
        observed_text.append(text)
        return {
            "document_type": "invoice",
            "supplier_name": "Synthetic Supplier",
            "line_items": [{"description": f"batch {len(observed_text)}", "net_amount": 10}],
        }

    monkeypatch.setattr(extraction, "_groq_call", fake_call)
    pages = [{"page": n, "text": "", "image": b"png"} for n in range(1, 5)]
    parsed, provider, error = asyncio.run(extraction.extract_invoice("digital text", pages))
    assert provider == "groq" and error is None
    assert observed_text == ["digital text", ""]
    assert [item.description for item in parsed.line_items] == ["batch 1", "batch 2"]


def test_groq_request_keeps_key_in_backend_and_sends_json_with_image(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")
    monkeypatch.setattr(settings, "groq_model", "qwen/qwen3.8-27b")
    seen = {}

    class Response:
        status_code = 200
        text = ""

        def json(self):
            return {"choices": [{"message": {"content": json.dumps({"supplier_name": "Fixture Ltd"})}}]}

    class Client:
        def __init__(self, **kwargs):
            seen["timeout"] = kwargs["timeout"]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, headers, json):
            seen.update({"url": url, "headers": headers, "payload": json})
            return Response()

    monkeypatch.setattr(extraction.httpx, "AsyncClient", Client)
    response = asyncio.run(extraction._groq_call("fixture text", [{"page": 1, "image": b"fixture-image"}]))
    assert response["supplier_name"] == "Fixture Ltd"
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen["headers"]["Authorization"] == "Bearer unit-test-only"
    assert seen["payload"]["model"] == "qwen/qwen3.8-27b"
    assert seen["payload"]["response_format"] == {"type": "json_object"}
    assert any(part.get("type") == "image_url" for part in seen["payload"]["messages"][1]["content"])


def test_groq_http_429_is_actionable(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")

    class Response:
        status_code = 429
        text = "rate limited"

    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, *args, **kwargs): return Response()

    monkeypatch.setattr(extraction.httpx, "AsyncClient", Client)
    with pytest.raises(RuntimeError, match="rate limit"):
        asyncio.run(extraction._groq_call("", []))


def test_groq_http_failure_and_malformed_json_are_reported(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")

    class Response:
        status_code = 503
        text = "temporarily unavailable"

    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, *args, **kwargs): return Response()

    monkeypatch.setattr(extraction.httpx, "AsyncClient", Client)
    with pytest.raises(RuntimeError, match="503"):
        asyncio.run(extraction._groq_call("", []))

    class UnauthorizedResponse(Response):
        status_code = 401
        text = '{"error":{"message":"Invalid API Key"}}'

    class UnauthorizedClient(Client):
        async def post(self, *args, **kwargs): return UnauthorizedResponse()

    monkeypatch.setattr(extraction.httpx, "AsyncClient", UnauthorizedClient)
    with pytest.raises(RuntimeError, match="HTTP 401.*GROQ_API_KEY"):
        asyncio.run(extraction._groq_call("", []))

    fallback, provider, warning = asyncio.run(extraction.extract_invoice("", [{"page": 1, "text": "", "image": b"png"}]))
    assert provider == "demo-rules"
    assert fallback.supplier_name is None
    assert warning and "HTTP 401" in warning and "demo rules" in warning

    class MalformedResponse(Response):
        status_code = 200

        def json(self):
            return {"choices": [{"message": {"content": "not json"}}]}

    class MalformedClient(Client):
        async def post(self, *args, **kwargs): return MalformedResponse()

    monkeypatch.setattr(extraction.httpx, "AsyncClient", MalformedClient)
    with pytest.raises(json.JSONDecodeError):
        asyncio.run(extraction._groq_call("", []))


def test_httpx_provider_timeout_is_reported(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "unit-test-only")

    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, *args, **kwargs): raise httpx.ReadTimeout("simulated timeout")

    monkeypatch.setattr(extraction.httpx, "AsyncClient", Client)
    with pytest.raises(httpx.ReadTimeout):
        asyncio.run(extraction._groq_call("", []))
