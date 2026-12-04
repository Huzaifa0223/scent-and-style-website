"""Product page additions (Dec 2026): note chips, scent character, phone buy bar."""

from __future__ import annotations

import re

import pytest

from catalog.factories import ProductFactory
from catalog.models import Product
from core.config import SCENT_FAMILIES_BY_SLUG
from storefront.filtering import scent_families_for
from storefront.views import split_notes


def test_split_notes_keeps_typed_order_and_drops_blanks_and_repeats() -> None:
    assert split_notes("Rose, Oud; Musk\nrose,, Amber.") == ["Rose", "Oud", "Musk", "Amber"]
    assert split_notes("") == []


def test_scent_families_for_uses_the_same_keywords_as_the_listing_filter() -> None:
    families = scent_families_for("Night Amber", "", "Bergamot", "Rose", "Oud, Vanilla")
    # Bergamot alone is deliberately not "fresh": it opens almost every perfume.
    assert [family.slug for family in families] == ["oud", "sweet", "floral", "spicy"]
    assert scent_families_for("Plain", "", "", "", "") == []


@pytest.mark.django_db
def test_every_scent_chip_leads_to_a_listing_that_contains_the_product(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(
        name="Velvet", base_notes="Oud, Vanilla", status=Product.Status.PUBLISHED
    )

    character = client.get(product.get_absolute_url()).context["scent_character"]

    assert [family.slug for family in character] == ["oud", "sweet"]
    for family in character:
        listing = client.get(f"/products/?scent={family.slug}")
        assert product in listing.context["products"]
        assert SCENT_FAMILIES_BY_SLUG[family.slug] == family


@pytest.mark.django_db
def test_notes_pyramid_lists_layers_top_to_base_and_skips_empty_ones(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(
        top_notes="Grapefruit, Bergamot",
        base_notes="Tonka Bean, Amber",
        status=Product.Status.PUBLISHED,
    )

    response = client.get(product.get_absolute_url())
    html = response.content.decode()

    layers = response.context["note_layers"]
    assert [layer["label"] for layer in layers] == ["Top notes", "Base notes"]
    assert layers[0]["notes"] == ["Grapefruit", "Bergamot"]
    assert "Heart notes" not in html
    assert html.index("<li>Grapefruit</li>") < html.index("<li>Tonka Bean</li>")


@pytest.mark.django_db
def test_phone_buy_bar_is_inside_the_cart_form_and_hidden_until_scrolled(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(status=Product.Status.PUBLISHED)

    html = client.get(product.get_absolute_url()).content.decode()

    # The form's Alpine attribute contains "=>", so slice by markers, not a tag regex.
    start = html.index('action="/cart/add/"')
    inside = html[start : html.index("</form>", start)]
    assert 'class="pdp-buy-bar lg:hidden"' in inside
    assert 'x-show="pastBuy"' in inside
    assert 'style="display: none;"' in inside
    assert 'x-ref="buyZone"' in inside


@pytest.mark.django_db
def test_floating_buttons_can_move_out_of_the_buy_bars_way(client) -> None:  # type: ignore[no-untyped-def]
    from store.models import StoreSettings

    settings_obj = StoreSettings.load()
    settings_obj.whatsapp_number = "+923341172222"
    settings_obj.save()
    product = ProductFactory(status=Product.Status.PUBLISHED)

    html = client.get(product.get_absolute_url()).content.decode()

    assert 'aria-label="Chat with us on WhatsApp"' in html
    assert re.search(r'class="fab-lift fixed bottom-5', html)
    assert "Original branded perfume" in html


@pytest.mark.django_db
def test_notes_kept_only_in_the_description_still_count(client) -> None:  # type: ignore[no-untyped-def]
    """The live catalogue keeps notes as "Top notes: ..." lines in the
    description. The filter, the counts and the product-page chips must all
    read them, and every chip's listing must contain the product."""
    product = ProductFactory(
        name="Sea Spray",
        description="Eau de Parfum\nTop notes: Grapefruit, Sea Notes\nBase notes: Musk",
        status=Product.Status.PUBLISHED,
    )

    character = client.get(product.get_absolute_url()).context["scent_character"]

    assert "fresh" in [family.slug for family in character]
    for family in character:
        assert product in client.get(f"/products/?scent={family.slug}").context["products"]
