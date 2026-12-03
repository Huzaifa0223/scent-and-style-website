from __future__ import annotations

from django.contrib import admin
from django.http import HttpRequest

from .models import AiUsageMonth


@admin.register(AiUsageMonth)
class AiUsageMonthAdmin(admin.ModelAdmin[AiUsageMonth]):
    """Read-only: the owner checks ScentIQ's AI spend here. Rows are written
    only by the endpoint, so a hand edit could never hide real spend."""

    list_display = ("month", "requests", "input_tokens", "output_tokens", "cost_usd")
    ordering = ("-month",)

    @admin.display(description="Cost (US$)")
    def cost_usd(self, obj: AiUsageMonth) -> str:
        return f"{obj.cost_micro_usd / 1_000_000:.4f}"

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: AiUsageMonth | None = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: AiUsageMonth | None = None) -> bool:
        return False
