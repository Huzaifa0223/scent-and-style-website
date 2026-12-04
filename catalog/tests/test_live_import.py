"""Dev-only live catalogue import (``manage.py import_live_catalog``).

No test touches the network: the importer gets a fake ``fetch`` serving a
small feed, homepage and brands page. Images are generated with Pillow.
"""

from __future__ import annotations

import io
import json
from collections.abc import Callable
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from PIL import Image

from catalog.factories import ProductFactory
from catalog.live_import import (
    PREVIEW_STOCK_QUANTITY,
    LiveCatalogImporter,
    parse_brands,
    parse_categories,
    parse_featured_slugs,
    parse_products,
)
from catalog.models import Brand, Category, Product

BASE = "https://example.test"

FEED = {
    "items": [
        {
            "slug": "9pm",
            "name": "9pm",
            "brand": "Afnan",
            "category": "Perfumes",
            "price": 12000,
            "inStock": True,
            "orderLeadDays": 1,
            "description": "Eau de Parfum (EDP)  Size : 100ml",
            "image": f"{BASE}/media/products/card/9pm.jpg",
            "notes": {"top": ["Bergamot", "Lavandin"], "heart": [], "base": ["Vanilla"]},
        },
        {
            "slug": "veloce",
            "name": "Veloce",
            "brand": "Reef",
            "category": "Perfumes",
            "price": 10600,
            "inStock": False,
            "orderLeadDays": 7,
            "description": "",
            "image": "",
            "notes": {},
        },
        {"slug": "no-price", "name": "Broken", "brand": "X", "category": "Perfumes"},
        {"slug": "", "name": "No slug", "price": 1},
    ]
}

HOME = """
<a href="/category/perfumes/" class="tile"><img src="/media/categories/perfumes.png" alt="">
  <span>Perfumes</span></a>
<h2>Quietly best-selling</h2>
<a href="/product/veloce/">Veloce</a><a href="/product/veloce/">again</a>
<h2>New arrivals</h2>
<a href="/product/9pm/">9pm</a>
"""

BRANDS = """
<a href="/products/?brand=afnan" aria-label="Shop Afnan">
  <img src="/media/brands/afnan.png" alt="Afnan" /></a>
<a href="/products/?brand=ref" aria-label="Shop Reef">
  <img src="/media/brands/reef.jpg" alt="Reef" /></a>
"""


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (120, 120), (200, 160, 80)).save(buffer, format="PNG")
    return buffer.getvalue()


def _fake_fetch(requested: list[str]) -> Callable[[str], bytes]:
    image = _png()

    def fetch(url: str) -> bytes:
        requested.append(url)
        if url.endswith("/api/noor/products.json"):
            return json.dumps(FEED).encode()
        if url == f"{BASE}/":
            return HOME.encode()
        if url.endswith("/brands/"):
            return BRANDS.encode()
        if url.startswith(f"{BASE}/media/"):
            return image
        raise OSError(f"unexpected {url}")

    return fetch


def test_parse_products_skips_rows_without_slug_name_or_price() -> None:
    rows = parse_products(FEED)

    assert [r.slug for r in rows] == ["9pm", "veloce"]
    nine = rows[0]
    assert nine.price == Decimal("12000")
    assert (nine.top_notes, nine.heart_notes, nine.base_notes) == (
        "Bergamot, Lavandin",
        "",
        "Vanilla",
    )
    assert rows[1].in_stock is False and rows[1].order_lead_days == 7


def test_parse_live_pages() -> None:
    assert parse_featured_slugs(HOME) == ["veloce"]
    assert parse_featured_slugs("<p>nothing</p>") == []
    assert [(b.slug, b.name) for b in parse_brands(BRANDS)] == [("afnan", "Afnan"), ("ref", "Reef")]
    tiles = parse_categories(HOME)
    assert [(c.slug, c.name, c.image_url) for c in tiles] == [
        ("perfumes", "Perfumes", "/media/categories/perfumes.png")
    ]


@pytest.mark.django_db
def test_import_copies_products_brands_photos_and_featured() -> None:
    local_only = ProductFactory(name="Placeholder", status=Product.Status.PUBLISHED)
    requested: list[str] = []

    report = LiveCatalogImporter(base_url=BASE, fetch=_fake_fetch(requested)).run()

    assert (report.created, report.updated, report.images) == (2, 0, 1)
    nine = Product.objects.get(slug="9pm")
    assert nine.brand is not None and nine.brand.slug == "afnan"
    assert nine.top_notes == "Bergamot, Lavandin"
    variant = nine.variants.get()
    assert variant.price == Decimal("12000")
    assert variant.stock_quantity == PREVIEW_STOCK_QUANTITY
    assert nine.images.filter(is_primary=True).exists()

    veloce = Product.objects.get(slug="veloce")
    assert veloce.brand is not None and veloce.brand.slug == "ref"  # live slug, not slugify("Reef")
    assert veloce.variants.get().stock_quantity == 0
    assert veloce.variants.get().order_lead_days == 7
    assert veloce.is_featured and not nine.is_featured

    assert Brand.objects.get(slug="afnan").logo
    assert Category.objects.get(slug="perfumes").image

    local_only.refresh_from_db()
    assert local_only.status == Product.Status.DRAFT  # unpublished, not deleted
    assert report.unpublished == 1
    assert all(url.startswith(BASE) for url in requested)


@pytest.mark.django_db
def test_running_again_updates_instead_of_duplicating() -> None:
    LiveCatalogImporter(base_url=BASE, fetch=_fake_fetch([])).run()
    report = LiveCatalogImporter(base_url=BASE, fetch=_fake_fetch([])).run()

    assert (report.created, report.updated, report.images) == (0, 2, 0)
    assert Product.objects.filter(slug="9pm").count() == 1
    assert Product.objects.get(slug="9pm").images.count() == 1


@pytest.mark.django_db
@override_settings(DEBUG=False)
def test_command_refuses_to_run_without_debug() -> None:
    with pytest.raises(CommandError, match="only runs with DEBUG on"):
        call_command("import_live_catalog")


@pytest.mark.django_db
def test_local_categories_take_the_live_slug_and_extras_are_hidden() -> None:
    from catalog.factories import CategoryFactory

    renamed = CategoryFactory(name="Perfumes", slug="perfume")
    extra = CategoryFactory(name="Watches", slug="category-2")

    LiveCatalogImporter(base_url=BASE, fetch=_fake_fetch([])).run()

    renamed.refresh_from_db()
    extra.refresh_from_db()
    assert renamed.slug == "perfumes"
    assert Product.objects.get(slug="9pm").category == renamed
    assert extra.is_published is False
    assert Category.objects.filter(name="Perfumes").count() == 1


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_command_also_needs_the_explicit_opt_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ALLOW_LIVE_CATALOG_IMPORT", raising=False)
    with pytest.raises(CommandError, match="ALLOW_LIVE_CATALOG_IMPORT=1"):
        call_command("import_live_catalog")
