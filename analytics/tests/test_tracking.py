"""Visitor counting middleware and the add-to-cart counter."""

from __future__ import annotations

from collections.abc import Callable
from unittest import mock

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.db import DatabaseError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.test import Client, RequestFactory

from analytics.middleware import VisitorCounterMiddleware
from analytics.models import DailyTraffic, DailyVisitor
from analytics.tracking import shop_today
from catalog.factories import ProductFactory
from core.config import VISITOR_COOKIE_NAME, VISITOR_DAY_COOKIE_NAME

BROWSER = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36"
DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"


def _html(_request: HttpRequest) -> HttpResponse:
    return HttpResponse("<html></html>")


def _run(
    path: str = "/",
    *,
    agent: str = BROWSER,
    view: Callable[[HttpRequest], HttpResponse] = _html,
    user: User | AnonymousUser | None = None,
    cookies: dict[str, str] | None = None,
    **headers: str,
) -> HttpResponse:
    request = RequestFactory().get(path, headers={"user-agent": agent, **headers})
    request.user = user or AnonymousUser()
    request.COOKIES.update(cookies or {})
    response = VisitorCounterMiddleware(view)(request)
    assert isinstance(response, HttpResponse)
    return response


def _views_today() -> int:
    row = DailyTraffic.objects.filter(day=shop_today()).first()
    return row.page_views if row else 0


@pytest.mark.django_db
def test_first_page_counts_a_new_visitor_and_sets_cookies() -> None:
    response = _run("/products/?utm_source=instagram")

    visitor = DailyVisitor.objects.get()
    assert visitor.day == shop_today()
    assert visitor.is_new and visitor.is_mobile
    assert visitor.source == "Instagram"
    assert visitor.landing_path == "/products/"
    assert _views_today() == 1
    assert response.cookies[VISITOR_COOKIE_NAME].value == visitor.visitor_id.hex
    assert response.cookies[VISITOR_COOKIE_NAME]["httponly"]
    assert response.cookies[VISITOR_DAY_COOKIE_NAME].value == shop_today().isoformat()


@pytest.mark.django_db
def test_later_pages_the_same_day_add_views_not_visitors() -> None:
    first = _run(agent=DESKTOP)
    cookies = {name: morsel.value for name, morsel in first.cookies.items()}

    second = _run("/products/", agent=DESKTOP, cookies=cookies)

    assert DailyVisitor.objects.count() == 1
    assert DailyVisitor.objects.get().is_mobile is False
    assert _views_today() == 2
    assert not second.cookies  # nothing new to set


@pytest.mark.django_db
def test_returning_visitor_on_a_new_day_is_counted_but_not_new() -> None:
    first = _run()
    visitor_cookie = first.cookies[VISITOR_COOKIE_NAME].value

    _run(cookies={VISITOR_COOKIE_NAME: visitor_cookie, VISITOR_DAY_COOKIE_NAME: "2000-01-01"})

    # Same browser, same day row — the unique constraint keeps one row.
    assert DailyVisitor.objects.count() == 1
    DailyVisitor.objects.all().delete()
    _run(cookies={VISITOR_COOKIE_NAME: visitor_cookie, VISITOR_DAY_COOKIE_NAME: "2000-01-01"})
    assert DailyVisitor.objects.get().is_new is False


@pytest.mark.django_db
def test_a_tampered_visitor_cookie_is_replaced() -> None:
    response = _run(cookies={VISITOR_COOKIE_NAME: "not-a-uuid"})

    assert DailyVisitor.objects.get().is_new
    assert response.cookies[VISITOR_COOKIE_NAME].value != "not-a-uuid"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "agent",
    [
        "",
        "Googlebot/2.1 (+http://www.google.com/bot.html)",
        "WhatsApp/2.23.20.0 A",
        "facebookexternalhit/1.1",
        "curl/8.4.0",
        "Mozilla/5.0 HeadlessChrome/120",
    ],
)
def test_bots_and_link_previews_are_not_counted(agent: str) -> None:
    response = _run(agent=agent)

    assert not DailyVisitor.objects.exists()
    assert _views_today() == 0
    assert not response.cookies


@pytest.mark.django_db
@pytest.mark.parametrize(
    "path", ["/admin-portal/orders/", "/django-admin/", "/api/noor/products.json", "/static/x.css"]
)
def test_back_office_and_asset_paths_are_not_counted(path: str) -> None:
    _run(path)
    assert _views_today() == 0


@pytest.mark.django_db
def test_htmx_fragments_errors_and_non_html_are_not_counted() -> None:
    _run(**{"HX-Request": "true"})
    _run(view=lambda _r: HttpResponse("gone", status=404))
    _run(view=lambda _r: JsonResponse({"ok": True}))
    assert _views_today() == 0


@pytest.mark.django_db
def test_staff_browsing_is_not_counted() -> None:
    staff = User.objects.create_user(username="staff", password="x", is_staff=True)
    _run(user=staff)
    assert _views_today() == 0


@pytest.mark.django_db
def test_a_database_failure_still_serves_the_page() -> None:
    with mock.patch(
        "analytics.tracking.increment", side_effect=DatabaseError("counter table locked")
    ):
        response = _run()

    assert response.status_code == 200
    assert not response.cookies  # not counted, so not marked as counted


@pytest.mark.django_db
def test_real_storefront_page_is_counted_end_to_end(client: Client) -> None:
    response = client.get("/", headers={"user-agent": BROWSER})

    assert response.status_code == 200
    assert DailyVisitor.objects.count() == 1
    assert _views_today() == 1


@pytest.mark.django_db
def test_add_to_cart_is_counted(client: Client) -> None:
    variant = ProductFactory().variants.get()
    variant.stock_quantity = 5
    variant.save(update_fields=["stock_quantity", "updated_at"])

    client.post("/cart/add/", {"variant_id": variant.pk}, headers={"user-agent": BROWSER})
    client.post("/cart/add/", {"variant_id": 999999}, headers={"user-agent": BROWSER})

    assert DailyTraffic.objects.get(day=shop_today()).cart_adds == 1  # failed add not counted
