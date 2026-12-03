"""Monthly spend cap for ScentIQ's AI message understanding."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import F
from django.utils import timezone

from store.models import StoreSettings

from .ai import Rewrite
from .models import AiUsageMonth

_MICRO = Decimal(1_000_000)


def current_month() -> str:
    """``YYYY-MM`` in the shop's own time zone, so the budget resets at
    midnight on the 1st in Pakistan, not at UTC midnight."""
    zone = ZoneInfo(StoreSettings.load().timezone)
    return timezone.now().astimezone(zone).strftime("%Y-%m")


def monthly_budget_micro_usd() -> int:
    """The cap in micro-dollars. A malformed or negative setting counts as
    zero: the AI stays off rather than spending without a limit."""
    try:
        budget = Decimal(settings.NOOR_AI_MONTHLY_BUDGET_USD)
    except InvalidOperation:
        return 0
    return max(int(budget * _MICRO), 0)


def has_budget_left() -> bool:
    spent = (
        AiUsageMonth.objects.filter(month=current_month())
        .values_list("cost_micro_usd", flat=True)
        .first()
    )
    return (spent or 0) < monthly_budget_micro_usd()


def record_usage(rewrite: Rewrite) -> None:
    """Adds one call's tokens and cost atomically (``F()`` increments), so
    concurrent requests can't overwrite each other's counts."""
    month = current_month()
    AiUsageMonth.objects.get_or_create(month=month)
    AiUsageMonth.objects.filter(month=month).update(
        requests=F("requests") + 1,
        input_tokens=F("input_tokens") + rewrite.input_tokens,
        output_tokens=F("output_tokens") + rewrite.output_tokens,
        cost_micro_usd=F("cost_micro_usd") + int(rewrite.cost_usd * _MICRO),
    )
