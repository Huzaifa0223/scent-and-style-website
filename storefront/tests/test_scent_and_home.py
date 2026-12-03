"""Shop-by-scent filter and the Dec 2026 homepage sections."""

from __future__ import annotations

import pytest
from django.db import connection
from django.http import QueryDict
from django.test.utils import CaptureQueriesContext

from catalog.factories import CategoryFactory, ProductFactory
from catalog.models import Product
from core.config import SCENT_FAMILIES
from store.models import StoreSettings
from storefront.filtering import ListingFilters, filters_from_query_params, scent_facet_counts


def _published(**kwargs: object) -> Product:
    return ProductFactory(status=Product.Status.PUBLISHED, **kwargs)


@pytest.mark.django_db
def test_scent_param_accepts_known_families_and_drops_anything_else() -> None:
    assert filters_from_query_params(QueryDict("scent=OUD")).scent_slug == "oud"
    assert filters_from_query_params(QueryDict("scent=lavender")).scent_slug == ""
    assert filters_from_query_params(QueryDict("")).scent_slug == ""


def test_every_scent_family_has_a_tile_style() -> None:
    """A family added to core.config without CSS would render as a blank tile."""
    from pathlib import Path

    css = (Path(__file__).resolve().parents[2] / "static/css/input.css").read_text(encoding="utf-8")
    for family in SCENT_FAMILIES:
        assert f".scent-tile--{family.slug}" in css


@pytest.mark.django_db
def test_scent_filter_matches_notes_and_scent_family_but_not_other_products(client) -> None:  # type: ignore[no-untyped-def]
    oud_by_notes = _published(name="Night Amber", base_notes="Oud, Musk")
    oud_by_family = _published(name="Royal Wood", scent_family="Woody Oriental")
    fresh = _published(name="Sea Breeze", top_notes="Bergamot", scent_family="Aquatic")

    response = client.get("/products/?scent=oud")

    names = {product.name for product in response.context["products"]}
    assert names == {oud_by_notes.name, oud_by_family.name}
    assert fresh.name not in names
    assert response.context["current_scent"].slug == "oud"
    assert response.context["active_filter_count"] == 1
    assert "Oud &amp; Woody fragrances" in response.content.decode()


@pytest.mark.django_db
def test_scent_facet_counts_one_query_and_skip_empty_families() -> None:
    _published(name="Rose Garden", heart_notes="Rose, Jasmine")
    _published(name="Vanilla Sky", base_notes="Vanilla, Tonka")
    base = Product.objects.filter(status=Product.Status.PUBLISHED)

    with CaptureQueriesContext(connection) as captured:
        rows = scent_facet_counts(base, ListingFilters())

    assert len(captured) == 1
    assert {row["family"].slug: row["count"] for row in rows} == {"sweet": 1, "floral": 1}


@pytest.mark.django_db
def test_scent_facets_respect_the_other_active_filters() -> None:
    category = CategoryFactory()
    _published(name="Oud A", base_notes="Oud", category=category)
    _published(name="Oud B", base_notes="Oud")
    base = Product.objects.filter(status=Product.Status.PUBLISHED)

    rows = scent_facet_counts(base, ListingFilters(category_slug=category.slug))

    assert [(row["family"].slug, row["count"]) for row in rows] == [("oud", 1)]


@pytest.mark.django_db
def test_home_shows_scent_tiles_only_for_families_with_products(client) -> None:  # type: ignore[no-untyped-def]
    _published(name="Oud Royale", base_notes="Oud")

    html = client.get("/").content.decode()

    assert 'href="/products/?scent=oud"' in html
    assert "?scent=floral" not in html


@pytest.mark.django_db
def test_home_hides_scent_section_when_no_product_matches(client) -> None:  # type: ignore[no-untyped-def]
    _published(name="Plain Product")

    html = client.get("/").content.decode()

    assert "Shop by scent" not in html


@pytest.mark.django_db
def test_home_hero_uses_the_real_shop_photo_with_size_and_alt(client) -> None:  # type: ignore[no-untyped-def]
    html = client.get("/").content.decode()

    assert "img/home/shop-front-1280.webp" in html
    assert 'width="1280"' in html and 'height="714"' in html
    assert "Discover original branded perfumes" in html
    assert 'rel="preload" as="image"' in html
    assert 'href="#visit-us"' in html and 'id="visit-us"' in html


@pytest.mark.django_db
def test_visit_section_reads_address_and_phone_from_store_settings(client) -> None:  # type: ignore[no-untyped-def]
    settings_obj = StoreSettings.load()
    settings_obj.address = "Ground floor, Aura Square, F-11 Markaz, Islamabad."
    settings_obj.contact_phone = "0334 1172222"
    settings_obj.save()

    html = client.get("/").content.decode()

    assert "Aura Square, F-11 Markaz, Islamabad." in html
    assert 'href="tel:03341172222"' in html
    assert "google.com/maps/search/?api=1&amp;query=" in html


@pytest.mark.django_db
def test_gift_band_links_the_gift_category_when_one_exists(client) -> None:  # type: ignore[no-untyped-def]
    CategoryFactory(name="Gift Sets", slug="gift-sets")

    html = client.get("/").content.decode()

    assert 'href="/category/gift-sets/"' in html
    assert "/products/?price_max=10000" in html


@pytest.mark.django_db
def test_home_renames_the_unproven_bestseller_heading(client) -> None:  # type: ignore[no-untyped-def]
    """Blueprint §2.2: no bestseller claim without sales data."""
    html = client.get("/").content.decode()

    assert "Featured fragrances" in html
    assert "best-selling" not in html.lower()


@pytest.mark.django_db
def test_gift_band_finds_the_gift_category_by_name_when_the_slug_says_nothing(client) -> None:  # type: ignore[no-untyped-def]
    CategoryFactory(name="Gift Sets", slug="category-0")

    html = client.get("/").content.decode()

    assert 'href="/category/category-0/"' in html
