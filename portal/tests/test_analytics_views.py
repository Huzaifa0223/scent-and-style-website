"""Portal Visitors and Carts pages."""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.contrib.auth.models import User
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from analytics.models import DailyTraffic, DailyVisitor
from analytics.tracking import shop_today
from cart.factories import CartItemFactory
from cart.models import CartItem
from catalog.factories import ProductFactory


def _login_owner(client: Client) -> None:
    owner = User.objects.create_superuser(username="owner", email="o@example.com", password="x")
    client.force_login(owner)


@pytest.mark.django_db
def test_visitors_page_shows_the_numbers(client: Client) -> None:
    _login_owner(client)
    DailyVisitor.objects.create(
        day=shop_today(), visitor_id=uuid.uuid4(), is_new=True, source="Instagram"
    )
    DailyTraffic.objects.create(day=shop_today(), page_views=7, cart_adds=1)

    response = client.get("/admin-portal/analytics/visitors/?range=today")

    assert response.status_code == 200
    content = response.content.decode()
    assert "Instagram" in content
    assert ">7<" in content
    assert 'aria-current="page"' in content and "Today" in content
    # The owner looking at the portal is not a visitor.
    assert DailyTraffic.objects.get(day=shop_today()).page_views == 7


@pytest.mark.django_db
def test_carts_page_lists_abandoned_carts_with_their_products(client: Client) -> None:
    _login_owner(client)
    item = CartItemFactory(variant=ProductFactory(name="Amber Musk").variants.get(), quantity=2)
    stamp = timezone.now() - timedelta(hours=3)
    CartItem.objects.filter(pk=item.pk).update(updated_at=stamp, created_at=stamp)
    CartItemFactory(variant=ProductFactory(name="Fresh Citrus").variants.get())

    response = client.get("/admin-portal/analytics/carts/?status=abandoned")

    content = response.content.decode()
    assert response.status_code == 200
    assert "Amber Musk" in content and "Most often left behind" in content
    assert "Fresh Citrus" not in content.split("cart-list-heading")[1]  # in progress, filtered out
    assert "Abandoned" in content


@pytest.mark.django_db
def test_carts_page_query_count_is_flat(client: Client) -> None:
    _login_owner(client)
    CartItemFactory()
    client.get("/admin-portal/analytics/carts/")
    with CaptureQueriesContext(connection) as one:
        client.get("/admin-portal/analytics/carts/")
    for _ in range(5):
        CartItemFactory()
    with CaptureQueriesContext(connection) as six:
        client.get("/admin-portal/analytics/carts/")
    assert len(six) == len(one)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url", ["/admin-portal/analytics/visitors/", "/admin-portal/analytics/carts/"]
)
def test_pages_need_the_owner(client: Client, url: str) -> None:
    assert client.get(url).status_code == 302  # login redirect
    staff = User.objects.create_user(username="staff", password="x", is_staff=True)
    client.force_login(staff)
    assert client.get(url).status_code == 403
