"""Owner details added Dec 2026: opening hours, delivery days, wordmark, tile photos."""

from __future__ import annotations

import importlib
import json
import re
from datetime import time

import pytest
from django.apps import apps as global_apps
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from catalog.factories import ProductFactory, ProductImageFactory
from catalog.models import Product
from core.templatetags.wordmark import wordmark
from store.models import StoreSettings
from storefront import seo

DASH = "\u2013"  # en dash, as the site renders it
_LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def _settings(**fields: object) -> StoreSettings:
    store = StoreSettings.load()
    for key, value in fields.items():
        setattr(store, key, value)
    store.save()
    return store


def test_opening_hours_read_in_twelve_hour_style() -> None:
    store = StoreSettings(opens_at=time(10, 30), closes_at=time(21, 0))
    assert store.opening_hours_display == f"10:30 am {DASH} 9:00 pm"
    assert store.has_opening_hours
    assert StoreSettings().opening_hours_display == ""
    assert StoreSettings(opens_at=time(0, 5), closes_at=time(12, 0)).opening_hours_display == (
        f"12:05 am {DASH} 12:00 pm"
    )


def test_delivery_days_default_to_the_owners_three_to_four() -> None:
    assert StoreSettings().delivery_days_display == "3 to 4 days"
    assert StoreSettings(delivery_days_min=2, delivery_days_max=2).delivery_days_display == (
        "2 days"
    )
    assert StoreSettings(delivery_days_min=1, delivery_days_max=1).delivery_days_display == (
        "1 day"
    )


def test_clean_rejects_half_set_hours_and_inverted_delivery_range() -> None:
    with pytest.raises(ValidationError):
        StoreSettings(opens_at=time(10, 30)).clean()
    with pytest.raises(ValidationError):
        StoreSettings(delivery_days_min=5, delivery_days_max=4).clean()
    StoreSettings(opens_at=time(10, 30), closes_at=time(21, 0)).clean()


@pytest.mark.django_db
def test_hours_migration_fills_only_an_untouched_existing_row() -> None:
    migration = importlib.import_module("store.migrations.0009_set_owner_shop_hours")
    store = _settings(opens_at=None, closes_at=None)

    migration.set_hours(global_apps, None)
    store.refresh_from_db()
    assert (store.opens_at, store.closes_at) == (time(10, 30), time(21, 0))

    _settings(opens_at=time(11, 0), closes_at=time(20, 0))
    migration.set_hours(global_apps, None)
    store.refresh_from_db()
    assert (store.opens_at, store.closes_at) == (time(11, 0), time(20, 0))


@pytest.mark.django_db
def test_local_business_markup_states_only_what_is_set() -> None:
    request = RequestFactory().get("/")
    bare = seo.local_business_json_ld(
        request=request,
        store=_settings(
            address="", contact_phone="", whatsapp_number="", opens_at=None, closes_at=None
        ),
        image_url="http://testserver/shop.webp",
        logo_url="http://testserver/logo.png",
    )
    assert bare["@type"] == "Store"
    assert bare["logo"] == "http://testserver/logo.png"
    assert not {"address", "telephone", "openingHoursSpecification"} & bare.keys()

    full = seo.local_business_json_ld(
        request=request,
        store=_settings(
            address="Ground floor, Aura Square,\nF-11 Markaz, Islamabad.",
            contact_phone="0334 1172222",
            opens_at=time(10, 30),
            closes_at=time(21, 0),
        ),
        image_url="http://testserver/shop.webp",
        logo_url="http://testserver/logo.png",
    )
    assert full["address"]["streetAddress"] == (
        "Ground floor, Aura Square, F-11 Markaz, Islamabad."
    )
    assert full["telephone"] == "0334 1172222"
    hours = full["openingHoursSpecification"][0]
    assert (hours["opens"], hours["closes"]) == ("10:30", "21:00")
    assert len(hours["dayOfWeek"]) == 7


@pytest.mark.django_db
def test_home_shows_hours_and_emits_store_markup(client) -> None:  # type: ignore[no-untyped-def]
    _settings(opens_at=time(10, 30), closes_at=time(21, 0))

    html = client.get("/").content.decode()

    assert f"Every day, 10:30 am {DASH} 9:00 pm" in html
    assert f"Open every day, 10:30 am {DASH} 9:00 pm" in html  # footer
    types = [json.loads(block)["@type"] for block in _LD.findall(html)]
    assert "Store" in types


@pytest.mark.django_db
def test_home_hides_hours_when_not_set(client) -> None:  # type: ignore[no-untyped-def]
    _settings(opens_at=None, closes_at=None)

    html = client.get("/").content.decode()

    assert "Every day," not in html


@pytest.mark.django_db
def test_delivery_note_follows_the_setting(client) -> None:  # type: ignore[no-untyped-def]
    _settings(delivery_days_min=2, delivery_days_max=5)
    product = ProductFactory(status=Product.Status.PUBLISHED)

    html = client.get(product.get_absolute_url()).content.decode()

    assert "Delivery usually takes 2 to 5 days." in html


def test_wordmark_sets_the_ampersand_apart_and_escapes_the_name() -> None:
    assert str(wordmark("Scent & Style")) == (
        'Scent <span class="wordmark__amp" aria-hidden="true">&amp;</span>'
        '<span class="sr-only">and</span> Style'
    )
    assert str(wordmark("<b>Shop</b>")) == "&lt;b&gt;Shop&lt;/b&gt;"
    assert "<script>" not in str(wordmark("A & <script>"))


@pytest.mark.django_db
def test_scent_tiles_show_a_real_bottle_from_their_own_family(client) -> None:  # type: ignore[no-untyped-def]
    oud = ProductFactory(name="Oud Night", base_notes="Oud", status=Product.Status.PUBLISHED)
    image = ProductImageFactory(product=oud, is_primary=True)
    ProductFactory(name="Rose Day", heart_notes="Rose", status=Product.Status.PUBLISHED)

    facets = {row["family"].slug: row for row in client.get("/").context["scent_facets"]}

    assert facets["oud"]["image"] == image
    assert facets["floral"]["image"] is None  # its only product has no photo


def test_wordmark_ampersand_style_survives_the_tailwind_purge() -> None:
    """The class is only emitted from Python, which Tailwind does not scan, so
    the rule must live outside any @layer block to reach the built CSS."""
    from pathlib import Path

    css = (Path(__file__).resolve().parents[2] / "static/css/input.css").read_text(encoding="utf-8")
    rule_at = css.index(".wordmark__amp {")
    layers_closed = css.rfind("@layer", 0, rule_at)
    # The last @layer before the rule must already be closed: count braces between.
    segment = css[layers_closed:rule_at]
    assert segment.count("{") == segment.count("}")


@pytest.mark.django_db
def test_header_and_footer_show_the_shop_logo(client) -> None:  # type: ignore[no-untyped-def]
    html = client.get("/").content.decode()

    assert html.count("img/brand/logo-mark.png") >= 2
    assert re.search(r'<img src="[^"]*logo-mark\.png" alt="" width="40" height="40"', html)


@pytest.mark.django_db
def test_scent_tiles_prefer_different_bottles(client) -> None:  # type: ignore[no-untyped-def]
    """A newest product matching every family must not fill every tile."""
    older = ProductFactory(name="Rose Garden", heart_notes="Rose", status=Product.Status.PUBLISHED)
    older_image = ProductImageFactory(product=older, is_primary=True)
    newest = ProductFactory(
        name="Everything", base_notes="Oud, Rose", status=Product.Status.PUBLISHED
    )
    newest_image = ProductImageFactory(product=newest, is_primary=True)

    facets = {row["family"].slug: row for row in client.get("/").context["scent_facets"]}

    assert facets["oud"]["image"] == newest_image
    assert facets["floral"]["image"] == older_image
