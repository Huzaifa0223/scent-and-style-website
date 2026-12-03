"""``POST /api/noor/understand/`` — ScentIQ's AI message understanding.

Request: ``{"text": "<one customer message>"}`` from the ScentIQ origin.
Success: ``200 {"query": "<short English query>"}``.
Every failure is a JSON ``{"error": code}`` the client treats the same way:
fall back to its offline understanding of the original message.

====  ======================  ================================================
503   ``ai_disabled``         no API key, or an unpriced model
503   ``ai_budget``           this month's cap is spent
503   ``ai_unavailable``      the model call failed, refused or was cut short
400   ``invalid_request``     not JSON, no text, or text too long
403   ``https_required``      plain HTTP outside DEBUG
405   ``method_not_allowed``
429   ``rate_limited``        per-IP limit (``config.AI_RATE_LIMIT_POLICY``)
====  ======================  ================================================
"""

from __future__ import annotations

import json
import logging

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from core.ratelimit import RateLimitedError, check_rate_limit, client_ip, record_attempt

from . import ai, budget
from .config import (
    AI_MESSAGE_MAX_CHARS,
    AI_RATE_LIMIT_POLICY,
    AI_RATE_LIMIT_SCOPE,
    PREFLIGHT_MAX_AGE_SECONDS,
)
from .http import add_cors, error_response, json_response

logger = logging.getLogger(__name__)

RETRY_AFTER_SECONDS = 60


def _finish(response: HttpResponse) -> HttpResponse:
    # Answers depend on the message and the budget: never cache them.
    response["Cache-Control"] = "no-store"
    return add_cors(response)


def _preflight() -> HttpResponse:
    response = HttpResponse(status=204)
    add_cors(response)
    response["Allow"] = "POST"
    response["Access-Control-Allow-Methods"] = "POST"
    response["Access-Control-Allow-Headers"] = "Content-Type"
    response["Access-Control-Max-Age"] = str(PREFLIGHT_MAX_AGE_SECONDS)
    return response


def _message_from(request: HttpRequest) -> str | None:
    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str):
        return None
    text = text.strip()
    if not text or len(text) > AI_MESSAGE_MAX_CHARS:
        return None
    return text


@csrf_exempt  # Cross-origin JSON API: no cookies or session are read or set.
def understand(request: HttpRequest) -> HttpResponse:
    if request.method == "OPTIONS":
        return _preflight()
    if request.method != "POST":
        response = error_response(405, "method_not_allowed")
        response["Allow"] = "POST"
        return _finish(response)
    if not settings.DEBUG and not request.is_secure():
        return _finish(error_response(403, "https_required"))

    ip_address = client_ip(request)
    try:
        check_rate_limit(
            scope=AI_RATE_LIMIT_SCOPE, ip_address=ip_address, policy=AI_RATE_LIMIT_POLICY
        )
    except RateLimitedError:
        response = error_response(429, "rate_limited")
        response["Retry-After"] = str(RETRY_AFTER_SECONDS)
        return _finish(response)
    record_attempt(scope=AI_RATE_LIMIT_SCOPE, ip_address=ip_address, succeeded=True)

    if not ai.is_configured():
        return _finish(error_response(503, "ai_disabled"))
    if not budget.has_budget_left():
        return _finish(error_response(503, "ai_budget"))

    message = _message_from(request)
    if message is None:
        return _finish(error_response(400, "invalid_request"))

    try:
        rewrite = ai.rewrite_message(ai.mask_personal_details(message))
    except ai.AiUnavailableError:
        return _finish(error_response(503, "ai_unavailable"))
    budget.record_usage(rewrite)
    return _finish(json_response({"query": rewrite.query}))
