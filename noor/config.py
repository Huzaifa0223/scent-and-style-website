"""Operational constants for the Noor integration (see ``core/config.py`` for
the project-wide convention — these live beside the app so it stays
self-contained and removable)."""

from __future__ import annotations

from decimal import Decimal
from typing import Final, cast

from core.models import RateLimitScope
from core.ratelimit import RateLimitPolicy

# Public feeds: how long a browser (or any shared cache) may reuse a response.
PUBLIC_FEED_MAX_AGE_SECONDS: Final[int] = 300

# Shortest shared secret accepted for the tablet sync API. A shorter (or
# missing) token makes every private endpoint answer 401 rather than letting
# a weak secret quietly protect a stock/backup API.
SYNC_TOKEN_MIN_LENGTH: Final[int] = 32

# "~30 requests/minute per IP" — a single short window, no lockout tier:
# tablets legitimately retry, so a lockout would punish the shop's own devices.
SYNC_RATE_LIMIT_POLICY: Final = RateLimitPolicy(max_attempts=30, window_seconds=60)

# core.ratelimit keys its budget on RateLimitScope. Adding a member to that
# TextChoices would generate a ``core`` migration (choices are part of the
# field's migration state) — exactly the kind of change to an existing app
# this integration must not make. The column is a plain CharField(max_length=20)
# with no DB-level choice check, so a value outside the enum is stored fine.
# Fold this into RateLimitScope the next time ``core`` is migrated anyway.
SYNC_RATE_LIMIT_SCOPE: Final = cast(RateLimitScope, "kiosk_sync")

# POST /api/kiosk/sync/backup/ — 5 MiB, and the number of backups retained.
BACKUP_MAX_BYTES: Final[int] = 5 * 1024 * 1024
BACKUP_KEEP_NEWEST: Final[int] = 10
BACKUP_FORMAT: Final[str] = "scent-style-backup"

# CORS preflight cache lifetime for the browser (seconds).
PREFLIGHT_MAX_AGE_SECONDS: Final[int] = 600

# --- AI message understanding (noor/ai.py) --------------------------------

# Longest customer message accepted (a kiosk/phone chat line, not an essay)
# and longest rewritten query kept.
AI_MESSAGE_MAX_CHARS: Final[int] = 500
AI_QUERY_MAX_CHARS: Final[int] = 300

# Output cap per call. The answer is one short JSON object; the headroom is
# for the model's own thinking, which is billed as output.
AI_MAX_OUTPUT_TOKENS: Final[int] = 1024

# List prices, US dollars per million tokens (input, output), as published by
# Anthropic on 4 Dec 2026. Only models listed here can be used: the monthly
# budget is enforced with these numbers, so an unpriced model counts as off.
AI_PRICES_PER_MTOK_USD: Final[dict[str, tuple[Decimal, Decimal]]] = {
    "claude-haiku-5-5": (Decimal("0.10"), Decimal("0.50")),
    "claude-sonnet-5-5": (Decimal("2.00"), Decimal("10.00")),
}

# A visitor typing quickly sends a few messages a minute; 20/minute per IP
# stops a script from spending the month's budget.
AI_RATE_LIMIT_POLICY: Final = RateLimitPolicy(max_attempts=20, window_seconds=60)
AI_RATE_LIMIT_SCOPE: Final = cast(RateLimitScope, "noor_ai")
