"""POST /api/noor/understand/ — ScentIQ's AI message understanding.

No test talks to the real API: ``noor.ai._client`` is replaced by a fake that
records the request and returns a canned response.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from django.test import Client, override_settings

from noor import ai, budget
from noor.models import AiUsageMonth

URL = "/api/noor/understand/"
ORIGIN = "https://scentiq.scentandstyle.pk"


class FakeMessages:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


def _response(
    query: str = "alternative to Dior Sauvage, sweet, under 8000",
    *,
    stop_reason: str = "end_turn",
    input_tokens: int = 1000,
    output_tokens: int = 200,
) -> SimpleNamespace:
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=[SimpleNamespace(type="text", text=json.dumps({"query": query}))],
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens),
    )


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeMessages:
    messages = FakeMessages(response=_response())
    monkeypatch.setattr(ai, "_client", lambda: SimpleNamespace(messages=messages))
    return messages


def _post(client: Client, body: Any, **extra: Any) -> Any:
    raw = body if isinstance(body, str) else json.dumps(body)
    return client.post(URL, raw, content_type="application/json", secure=True, **extra)


ENABLED = {"ANTHROPIC_API_KEY": "test-key", "NOOR_AI_MODEL": "claude-haiku-5-5"}


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_rewrites_the_message_and_records_the_cost(client: Client, fake: FakeMessages) -> None:
    response = _post(client, {"text": "mujhe Sauvage jaisa kuch meetha chahiye 8 hazar tak"})

    assert response.status_code == 200
    assert response.json() == {"query": "alternative to Dior Sauvage, sweet, under 8000"}
    assert response["Access-Control-Allow-Origin"] == ORIGIN
    assert response["Cache-Control"] == "no-store"

    call = fake.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["output_config"]["effort"] == "low"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert "temperature" not in call

    usage = AiUsageMonth.objects.get()
    assert (usage.requests, usage.input_tokens, usage.output_tokens) == (1, 1000, 200)
    # 1000 x $0.10/M + 200 x $0.50/M = $0.0002 = 200 micro-dollars.
    assert usage.cost_micro_usd == 200


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_phone_numbers_and_emails_never_leave_the_server(
    client: Client, fake: FakeMessages
) -> None:
    _post(client, {"text": "call me 0334 1172222 or a.b@mail.com, need oud"})

    sent = fake.calls[0]["messages"][0]["content"]
    assert "1172222" not in sent and "@" not in sent
    assert "need oud" in sent


@pytest.mark.django_db
@override_settings(ANTHROPIC_API_KEY="")
def test_off_without_an_api_key(client: Client, fake: FakeMessages) -> None:
    response = _post(client, {"text": "fresh perfume"})

    assert (response.status_code, response.json()) == (503, {"error": "ai_disabled"})
    assert fake.calls == []


@pytest.mark.django_db
@override_settings(ANTHROPIC_API_KEY="k", NOOR_AI_MODEL="some-unpriced-model")
def test_off_for_a_model_without_a_known_price(client: Client, fake: FakeMessages) -> None:
    assert _post(client, {"text": "fresh"}).json() == {"error": "ai_disabled"}
    assert fake.calls == []


@pytest.mark.django_db
@override_settings(**ENABLED, NOOR_AI_MONTHLY_BUDGET_USD="1.00")
def test_stops_when_the_monthly_budget_is_spent(client: Client, fake: FakeMessages) -> None:
    AiUsageMonth.objects.create(month=budget.current_month(), cost_micro_usd=1_000_000)

    response = _post(client, {"text": "fresh"})

    assert (response.status_code, response.json()) == (503, {"error": "ai_budget"})
    assert fake.calls == []


@pytest.mark.django_db
@override_settings(**ENABLED, NOOR_AI_MONTHLY_BUDGET_USD="not-a-number")
def test_a_malformed_budget_means_off_not_unlimited(client: Client, fake: FakeMessages) -> None:
    assert _post(client, {"text": "fresh"}).json() == {"error": "ai_budget"}


@pytest.mark.django_db
@override_settings(**ENABLED)
@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_a_refused_or_truncated_answer_is_not_used(
    client: Client, fake: FakeMessages, stop_reason: str
) -> None:
    fake.response = _response(stop_reason=stop_reason)

    response = _post(client, {"text": "fresh"})

    assert (response.status_code, response.json()) == (503, {"error": "ai_unavailable"})
    assert not AiUsageMonth.objects.exists()


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_an_api_failure_falls_back(client: Client, fake: FakeMessages) -> None:
    fake.error = anthropic.APIConnectionError(
        request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    )

    assert _post(client, {"text": "fresh"}).json() == {"error": "ai_unavailable"}


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_malformed_model_output_is_rejected(client: Client, fake: FakeMessages) -> None:
    fake.response = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text="not json")],
        usage=SimpleNamespace(input_tokens=1, output_tokens=1),
    )

    assert _post(client, {"text": "fresh"}).json() == {"error": "ai_unavailable"}


@pytest.mark.django_db
@override_settings(**ENABLED)
@pytest.mark.parametrize(
    "body", ["not json", {"text": ""}, {"text": 5}, {"nope": "x"}, {"text": "x" * 501}, []]
)
def test_rejects_bad_requests(client: Client, fake: FakeMessages, body: Any) -> None:
    assert _post(client, body).json() == {"error": "invalid_request"}
    assert fake.calls == []


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_preflight_allows_post_from_scentiq_only(client: Client) -> None:
    response = client.options(URL, secure=True)

    assert response.status_code == 204
    assert response["Access-Control-Allow-Origin"] == ORIGIN
    assert response["Access-Control-Allow-Methods"] == "POST"
    assert response["Access-Control-Allow-Headers"] == "Content-Type"


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_get_is_not_allowed_and_plain_http_is_refused(client: Client) -> None:
    assert client.get(URL, secure=True).status_code == 405
    plain = client.post(URL, '{"text": "x"}', content_type="application/json")
    assert (plain.status_code, plain.json()) == (403, {"error": "https_required"})


@pytest.mark.django_db
@override_settings(**ENABLED)
def test_rate_limited_per_visitor(client: Client, fake: FakeMessages) -> None:
    for _ in range(20):
        assert _post(client, {"text": "fresh"}).status_code == 200

    response = _post(client, {"text": "fresh"})

    assert response.status_code == 429
    assert response["Retry-After"] == "60"


@pytest.mark.django_db
def test_the_budget_month_follows_pakistan_time(monkeypatch: pytest.MonkeyPatch) -> None:
    # 20:00 UTC on 31 Dec is already 1 Jan in Karachi (UTC+5).
    monkeypatch.setattr(budget.timezone, "now", lambda: datetime(2026, 12, 31, 20, 0, tzinfo=UTC))
    assert budget.current_month() == "2027-01"


def test_masking_keeps_short_numbers_like_prices() -> None:
    assert ai.mask_personal_details("under 8000, call 03341172222") == "under 8000, call"
