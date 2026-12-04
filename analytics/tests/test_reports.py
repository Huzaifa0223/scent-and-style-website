"""Aggregation behind the Visitors and Carts pages."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone

from analytics import reports
from analytics.models import DailyTraffic, DailyVisitor
from cart.factories import CartFactory, CartItemFactory
from cart.models import CartItem
from catalog.factories import ProductFactory
from orders.factories import OrderFactory

ZONE = ZoneInfo("Asia/Karachi")
TODAY = date(2026, 12, 4)


def test_resolve_range_presets_and_fallback() -> None:
    week = reports.resolve_range("7d", today=TODAY)
    assert (week.start, week.end, week.days) == (date(2026, 11, 28), TODAY, 7)
    assert reports.resolve_range("today", today=TODAY).days == 1
    assert reports.resolve_range("<script>", today=TODAY).key == reports.DEFAULT_RANGE_KEY


@pytest.mark.django_db
def test_traffic_report_counts_unique_visitors_across_days() -> None:
    returning = uuid.uuid4()
    yesterday = TODAY - timedelta(days=1)
    DailyVisitor.objects.create(day=yesterday, visitor_id=returning, is_new=True, source="Google")
    DailyVisitor.objects.create(day=TODAY, visitor_id=returning, is_mobile=True, source="Google")
    DailyVisitor.objects.create(day=TODAY, visitor_id=uuid.uuid4(), is_new=True, is_mobile=True)
    DailyVisitor.objects.create(day=TODAY - timedelta(days=30), visitor_id=uuid.uuid4())
    DailyTraffic.objects.create(day=TODAY, page_views=9, cart_adds=2)
    DailyTraffic.objects.create(day=yesterday, page_views=3)
    order = OrderFactory()
    order.created_at = datetime(2026, 12, 4, 23, 30, tzinfo=ZONE)  # late evening, PKT
    order.save(update_fields=["created_at"])

    report = reports.traffic_report(reports.resolve_range("7d", today=TODAY), zone=ZONE)

    assert (report.visitors, report.new_visitors, report.mobile_visitors) == (2, 2, 2)
    assert (report.page_views, report.cart_adds, report.orders) == (12, 2, 1)
    assert report.conversion_percent == Decimal("50.0")
    assert report.mobile_percent == 100
    assert len(report.days) == 7 and report.days[0].day == TODAY
    assert (report.days[0].visitors, report.days[1].visitors, report.days[2].visitors) == (2, 1, 0)
    assert [(s.source, s.visitors) for s in report.sources] == [
        ("Direct", 1),
        ("Google", 1),
    ]  # ties by name


@pytest.mark.django_db
def test_traffic_report_with_no_data_has_no_conversion() -> None:
    report = reports.traffic_report(reports.resolve_range("today", today=TODAY), zone=ZONE)
    assert report.visitors == 0 and report.conversion_percent is None


def _age_items(cart_item: CartItem, minutes: int) -> None:
    stamp = timezone.now() - timedelta(minutes=minutes)
    CartItem.objects.filter(pk=cart_item.pk).update(created_at=stamp, updated_at=stamp)


@pytest.mark.django_db
def test_cart_overview_splits_in_progress_and_abandoned() -> None:
    now = timezone.now()
    oud = ProductFactory(name="Oud Night")
    oud_variant = oud.variants.get()
    oud_variant.price = Decimal("5000.00")
    oud_variant.save(update_fields=["price", "updated_at"])

    active = CartItemFactory(variant=oud_variant, quantity=1)
    left_one = CartItemFactory(variant=oud_variant, quantity=2)
    left_two = CartItemFactory(variant=oud_variant, quantity=1)
    CartItemFactory(cart=left_two.cart, quantity=1)  # second product, same cart
    _age_items(left_one, 120)
    CartItem.objects.filter(cart=left_two.cart).update(
        updated_at=now - timedelta(minutes=90), created_at=now - timedelta(minutes=95)
    )
    CartFactory()  # emptied by checkout: not a live cart
    ancient = CartItemFactory(variant=oud_variant)
    _age_items(ancient, 60 * 24 * 60)  # outside the 7-day range

    since = now - timedelta(days=7)
    overview = reports.cart_overview(since=since, now=now)

    assert (overview.in_progress, overview.abandoned) == (1, 2)
    top = overview.top_abandoned[0]
    assert (top.product, top.carts, top.units) == (oud, 2, 3)
    assert overview.abandoned_value >= Decimal("15000.00")

    carts = reports.carts_with_items(since=since)
    abandoned = reports.filter_by_status(carts, reports.CART_ABANDONED, now=now)
    assert {c.pk for c in abandoned} == {left_one.cart_id, left_two.cart_id}
    in_progress = reports.filter_by_status(carts, reports.CART_IN_PROGRESS, now=now)
    assert [c.pk for c in in_progress] == [active.cart_id]
