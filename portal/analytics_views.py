"""Merchant analytics pages: visitors and carts (added on the owner's
request, 2026-12-04). Owner-only, like inventory: the permissions below
belong to apps outside Staff's set in ``accounts/permissions.py``."""

from __future__ import annotations

from typing import Any
from zoneinfo import ZoneInfo

from django.db.models import QuerySet
from django.utils import timezone
from django.views.generic import ListView, TemplateView

from accounts.mixins import PortalPermissionRequiredMixin
from analytics import reports
from analytics.tracking import shop_today
from cart.models import Cart
from core.config import CART_ABANDONED_AFTER_MINUTES, CART_INSIGHTS_PAGE_SIZE
from store.models import StoreSettings


def _range_context(report_range: reports.ReportRange) -> dict[str, Any]:
    return {
        "report_range": report_range,
        "range_presets": [(key, label) for key, label, _days in reports.RANGE_PRESETS],
    }


class VisitorsView(PortalPermissionRequiredMixin, TemplateView):
    template_name = "portal/visitors.html"
    permission_required = ("analytics.view_dailyvisitor",)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        report_range = reports.resolve_range(self.request.GET.get("range", ""), today=shop_today())
        zone = ZoneInfo(StoreSettings.load().timezone)
        context.update(_range_context(report_range))
        context["report"] = reports.traffic_report(report_range, zone=zone)
        return context


class CartsView(PortalPermissionRequiredMixin, ListView[Cart]):
    """Carts customers filled but have not ordered from. Customers are
    anonymous until checkout, so this shows what was added, not who."""

    template_name = "portal/carts.html"
    context_object_name = "carts"
    paginate_by = CART_INSIGHTS_PAGE_SIZE
    permission_required = ("cart.view_cart",)

    def _setup(self) -> None:
        self.now = timezone.now()
        self.report_range = reports.resolve_range(
            self.request.GET.get("range", ""), today=shop_today()
        )
        zone = ZoneInfo(StoreSettings.load().timezone)
        self.since = self.report_range.bounds(zone)[0]
        valid = {key for key, _label in reports.CART_STATUS_CHOICES}
        status = self.request.GET.get("status", "")
        self.status = status if status in valid else ""

    def get_queryset(self) -> QuerySet[Cart]:
        self._setup()
        carts = reports.carts_with_items(since=self.since)
        carts = reports.filter_by_status(carts, self.status, now=self.now)
        return reports.with_cart_lines(carts)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(_range_context(self.report_range))
        context["overview"] = reports.cart_overview(since=self.since, now=self.now)
        context["abandoned_cutoff"] = reports.abandoned_cutoff(self.now)
        context["abandoned_after_minutes"] = CART_ABANDONED_AFTER_MINUTES
        context["abandoned_after_minutes_label"] = f"{CART_ABANDONED_AFTER_MINUTES} minutes"
        context["status_choices"] = reports.CART_STATUS_CHOICES
        context["current_status"] = self.status
        return context
