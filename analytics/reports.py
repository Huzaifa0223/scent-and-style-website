"""Read-side aggregation for the portal's Visitors and Carts pages.

Every number comes from a database aggregate (requirements §39: "computed
with database aggregation, not Python loops"); Python only fills in days
that had no traffic so the daily table has no gaps.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Final
from zoneinfo import ZoneInfo

from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Max,
    Min,
    Prefetch,
    Q,
    QuerySet,
    Sum,
)
from django.db.models.functions import TruncDate

from cart.models import Cart, CartItem
from catalog.models import Product
from core.config import ANALYTICS_TOP_ROWS, CART_ABANDONED_AFTER_MINUTES
from orders.models import Order

from .models import DailyTraffic, DailyVisitor


@dataclass(frozen=True)
class ReportRange:
    """An inclusive run of shop-local days."""

    key: str
    label: str
    start: date
    end: date

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1

    def bounds(self, zone: ZoneInfo) -> tuple[datetime, datetime]:
        """Aware datetimes for ``[start 00:00, day after end 00:00)`` in the
        shop's zone — the half-open form avoids losing the last second."""
        start = datetime.combine(self.start, time.min, tzinfo=zone)
        end = datetime.combine(self.end + timedelta(days=1), time.min, tzinfo=zone)
        return start, end


RANGE_PRESETS: Final[tuple[tuple[str, str, int], ...]] = (
    ("today", "Today", 1),
    ("7d", "Last 7 days", 7),
    ("30d", "Last 30 days", 30),
    ("90d", "Last 90 days", 90),
)
DEFAULT_RANGE_KEY: Final[str] = "7d"


def resolve_range(key: str, *, today: date) -> ReportRange:
    """Unknown keys fall back to the default instead of erroring: the value
    comes straight from a query string."""
    presets = {preset_key: (label, days) for preset_key, label, days in RANGE_PRESETS}
    if key not in presets:
        key = DEFAULT_RANGE_KEY
    label, days = presets[key]
    return ReportRange(key=key, label=label, start=today - timedelta(days=days - 1), end=today)


@dataclass(frozen=True)
class DayRow:
    day: date
    visitors: int
    new_visitors: int
    page_views: int
    cart_adds: int
    orders: int


@dataclass(frozen=True)
class SourceRow:
    source: str
    visitors: int


@dataclass(frozen=True)
class TrafficReport:
    visitors: int
    new_visitors: int
    mobile_visitors: int
    page_views: int
    cart_adds: int
    orders: int
    days: list[DayRow]
    sources: list[SourceRow]

    @property
    def conversion_percent(self) -> Decimal | None:
        """Orders per hundred visitors. ``None`` rather than 0 when there
        were no visitors, so the page can say "no data" honestly."""
        if not self.visitors:
            return None
        return (Decimal(self.orders * 100) / Decimal(self.visitors)).quantize(Decimal("0.1"))

    @property
    def mobile_percent(self) -> int | None:
        if not self.visitors:
            return None
        return round(self.mobile_visitors * 100 / self.visitors)


def traffic_report(report_range: ReportRange, *, zone: ZoneInfo) -> TrafficReport:
    """Unique visitors over the range count each browser once even if it
    came on several days; the daily table counts it once per day."""
    visitors_in_range = DailyVisitor.objects.filter(
        day__gte=report_range.start, day__lte=report_range.end
    )
    totals = visitors_in_range.aggregate(
        visitors=Count("visitor_id", distinct=True),
        new_visitors=Count("visitor_id", distinct=True, filter=Q(is_new=True)),
        mobile_visitors=Count("visitor_id", distinct=True, filter=Q(is_mobile=True)),
    )
    per_day_visitors = {
        row["day"]: row
        for row in visitors_in_range.values("day").annotate(
            visitors=Count("id"), new_visitors=Count("id", filter=Q(is_new=True))
        )
    }
    per_day_traffic = {
        row.day: row
        for row in DailyTraffic.objects.filter(
            day__gte=report_range.start, day__lte=report_range.end
        )
    }
    start, end = report_range.bounds(zone)
    per_day_orders = {
        row["day"]: row["orders"]
        for row in Order.objects.filter(created_at__gte=start, created_at__lt=end)
        .annotate(day=TruncDate("created_at", tzinfo=zone))
        .values("day")
        .annotate(orders=Count("id"))
    }
    sources = [
        SourceRow(source=row["source"] or "Direct", visitors=row["visitors"])
        for row in visitors_in_range.values("source")
        .annotate(visitors=Count("visitor_id", distinct=True))
        .order_by("-visitors", "source")[:ANALYTICS_TOP_ROWS]
    ]

    days: list[DayRow] = []
    for offset in range(report_range.days):
        day = report_range.end - timedelta(days=offset)
        visitor_row = per_day_visitors.get(day)
        traffic = per_day_traffic.get(day)
        days.append(
            DayRow(
                day=day,
                visitors=visitor_row["visitors"] if visitor_row else 0,
                new_visitors=visitor_row["new_visitors"] if visitor_row else 0,
                page_views=traffic.page_views if traffic else 0,
                cart_adds=traffic.cart_adds if traffic else 0,
                orders=per_day_orders.get(day, 0),
            )
        )

    return TrafficReport(
        visitors=totals["visitors"],
        new_visitors=totals["new_visitors"],
        mobile_visitors=totals["mobile_visitors"],
        page_views=sum(row.page_views for row in days),
        cart_adds=sum(row.cart_adds for row in days),
        orders=sum(row.orders for row in days),
        days=days,
        sources=sources,
    )


# --- Carts -----------------------------------------------------------------

CART_IN_PROGRESS: Final[str] = "in_progress"
CART_ABANDONED: Final[str] = "abandoned"
CART_STATUS_CHOICES: Final[tuple[tuple[str, str], ...]] = (
    ("", "All carts"),
    (CART_IN_PROGRESS, "In progress"),
    (CART_ABANDONED, "Abandoned"),
)


def abandoned_cutoff(now: datetime) -> datetime:
    return now - timedelta(minutes=CART_ABANDONED_AFTER_MINUTES)


def carts_with_items(*, since: datetime) -> QuerySet[Cart]:
    """Carts that still hold items, active since ``since``. Checkout empties
    the cart (``orders.services.create_order``), so every cart here is one
    that has not become an order yet. Value uses today's variant price:
    these are live carts, not order snapshots."""
    line_value = ExpressionWrapper(
        F("items__quantity") * F("items__variant__price"),
        output_field=DecimalField(max_digits=12, decimal_places=2),
    )
    return (
        Cart.objects.annotate(
            last_activity=Max("items__updated_at"),
            started_at=Min("items__created_at"),
            units=Sum("items__quantity"),
            value=Sum(line_value),
        )
        .filter(last_activity__gte=since)
        .order_by("-last_activity", "-pk")
    )


def with_cart_lines(carts: QuerySet[Cart]) -> QuerySet[Cart]:
    """Everything a cart row renders, in a fixed number of queries."""
    return carts.prefetch_related(
        Prefetch(
            "items",
            queryset=CartItem.objects.select_related("variant__product__brand")
            .prefetch_related("variant__variant_attribute_values__value")
            .order_by("id"),
        )
    )


def filter_by_status(carts: QuerySet[Cart], status: str, *, now: datetime) -> QuerySet[Cart]:
    cutoff = abandoned_cutoff(now)
    # last_activity is carts_with_items()'s own annotation, which
    # django-stubs cannot see — hence the targeted ignores.
    if status == CART_IN_PROGRESS:
        return carts.filter(last_activity__gte=cutoff)  # type: ignore[misc]
    if status == CART_ABANDONED:
        return carts.filter(last_activity__lt=cutoff)  # type: ignore[misc]
    return carts


@dataclass(frozen=True)
class AbandonedProductRow:
    product: Product
    carts: int
    units: int


@dataclass(frozen=True)
class CartOverview:
    in_progress: int
    abandoned: int
    abandoned_value: Decimal
    top_abandoned: list[AbandonedProductRow]


def cart_overview(*, since: datetime, now: datetime) -> CartOverview:
    cutoff = abandoned_cutoff(now)
    carts = carts_with_items(since=since)
    totals = carts.aggregate(
        in_progress=Count("pk", filter=Q(last_activity__gte=cutoff)),
        abandoned=Count("pk", filter=Q(last_activity__lt=cutoff)),
        abandoned_value=Sum("value", filter=Q(last_activity__lt=cutoff)),
    )
    abandoned_ids = filter_by_status(carts, CART_ABANDONED, now=now).values("pk")
    rows = list(
        CartItem.objects.filter(cart_id__in=abandoned_ids, variant__isnull=False)
        .values("variant__product")
        .annotate(carts=Count("cart", distinct=True), units=Sum("quantity"))
        .order_by("-carts", "-units", "variant__product")[:ANALYTICS_TOP_ROWS]
    )
    products = Product.objects.select_related("brand").in_bulk(
        [row["variant__product"] for row in rows]
    )
    return CartOverview(
        in_progress=totals["in_progress"],
        abandoned=totals["abandoned"],
        abandoned_value=totals["abandoned_value"] or Decimal("0.00"),
        top_abandoned=[
            AbandonedProductRow(
                product=products[row["variant__product"]], carts=row["carts"], units=row["units"]
            )
            for row in rows
            if row["variant__product"] in products
        ],
    )
