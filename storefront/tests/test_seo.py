"""storefront.seo — JSON-LD structural validation (roadmap Stage 12 gate
1: "JSON-LD validates against a schema validator for a product with and
without a price range").

No offline schema.org/JSON-LD validator library is in this project's
approved dependency list, and a real validator (Google's Rich Results
Test, schema.org's own validator) needs a publicly reachable URL this
dev environment doesn't have — the same class of check §35 already
treats as a live, human task ("verify against Facebook's sharing
debugger"), not something an automated test can do offline. What *is*
automated here: a thorough structural check against schema.org's own
documented Product/Offer/BreadcrumbList requirements (every required
property present, correctly typed, and the whole payload round-trips
through real JSON parsing after going through this project's own
``ld_json`` escaping filter) — real validation of everything that can be
checked without a live URL. The live-validator pass itself is recorded
in specs/state.md under Human tasks, not silently skipped.
"""

from __future__ import annotations

import json
import re
from decimal import Decimal

import pytest
from django.db.models import Prefetch
from django.test import RequestFactory

from catalog.factories import (
    AttributeDefinitionFactory,
    AttributeValueFactory,
    BrandFactory,
    ProductFactory,
    ProductImageFactory,
    ProductVariantFactory,
    VariantAttributeValueFactory,
)
from catalog.models import Brand, Product, ProductVariant
from core.templatetags.jsonld import ld_json
from storefront import seo

_VALID_AVAILABILITY = {"https://schema.org/InStock", "https://schema.org/OutOfStock"}


def _reload_with_available_quantity(product: Product) -> Product:
    """product.default_variant needs variant.available_quantity, which
    only exists when variants were fetched via with_available_quantity()
    — the same prefetch shape every real caller (ProductDetailView,
    ProductListView) already uses. A bare ProductFactory()/`.variants.
    get()` round-trip doesn't have it, so tests calling seo.product_json_ld()
    directly must reload through this shape first, same as production."""
    return Product.objects.prefetch_related(
        Prefetch("variants", queryset=ProductVariant.objects.with_available_quantity())
    ).get(pk=product.pk)


def _assert_valid_product_json_ld(data: dict[str, object]) -> None:
    """Schema.org's own Product + Offer requirements, checked directly —
    see https://schema.org/Product and https://schema.org/Offer, and
    Google's own "required properties" list for Product rich results
    (name, offers.price, offers.priceCurrency, offers.availability)."""
    assert data["@context"] == "https://schema.org/"
    assert data["@type"] == "Product"
    assert isinstance(data["name"], str) and data["name"]
    assert isinstance(data["url"], str) and data["url"].startswith("http")

    offers = data["offers"]
    assert isinstance(offers, dict)
    assert offers["@type"] == "Offer"
    assert isinstance(offers["price"], str)
    Decimal(offers["price"])  # must parse as a real decimal, not just "be a string"
    assert isinstance(offers["priceCurrency"], str) and len(offers["priceCurrency"]) == 3
    assert offers["availability"] in _VALID_AVAILABILITY
    assert isinstance(offers["url"], str) and offers["url"].startswith("http")

    # Round-trips through real JSON parsing after the same escaping the
    # template applies — proves ld_json() doesn't corrupt the payload.
    rendered = str(ld_json(data))
    reparsed = json.loads(rendered)
    assert reparsed == data


@pytest.mark.django_db
def test_gate1_product_json_ld_validates_for_a_product_without_a_price_range() -> None:
    product = ProductFactory(
        name="Single-Price Product",
        default_variant_price=Decimal("500.00"),
        status=Product.Status.PUBLISHED,
    )
    variant = product.variants.get()
    variant.stock_quantity = 5
    variant.save(update_fields=["stock_quantity", "updated_at"])
    product = _reload_with_available_quantity(product)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    _assert_valid_product_json_ld(data)
    assert data["offers"]["price"] == "500.00"
    assert data["offers"]["availability"] == "https://schema.org/InStock"


@pytest.mark.django_db
def test_gate1_product_json_ld_validates_for_a_product_with_a_price_range() -> None:
    """The same markup shape must stay valid when the product has
    multiple variants at different prices — offers is always priced off
    the default variant alone (storefront.seo's own module docstring),
    so nothing here should change shape just because other variants
    exist at other prices."""
    product = ProductFactory(
        name="Price-Range Product",
        default_variant_price=Decimal("500.00"),
        status=Product.Status.PUBLISHED,
    )
    default_variant = product.variants.get()
    default_variant.stock_quantity = 5
    default_variant.save(update_fields=["stock_quantity", "updated_at"])
    ProductVariantFactory(product=product, price=Decimal("750.00"), stock_quantity=5)
    ProductVariantFactory(product=product, price=Decimal("1000.00"), stock_quantity=0)
    product = _reload_with_available_quantity(product)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    _assert_valid_product_json_ld(data)
    # Priced off the default variant specifically, not the range's min/max.
    assert data["offers"]["price"] == "500.00"


@pytest.mark.django_db
def test_product_json_ld_returns_none_for_a_product_with_no_variants() -> None:
    """Shouldn't happen given the catalog's own "every product has >=1
    variant" invariant, but product_json_ld() checks for it explicitly
    rather than letting a template guess what an empty offers block
    means — simulated here via an empty variants prefetch, the same
    mechanism a real (invariant-violating) product would hit."""
    product = ProductFactory(status=Product.Status.PUBLISHED)
    product = Product.objects.prefetch_related(
        Prefetch("variants", queryset=ProductVariant.objects.none())
    ).get(pk=product.pk)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is None


@pytest.mark.django_db
def test_product_json_ld_includes_the_short_description_when_set() -> None:
    product = ProductFactory(
        status=Product.Status.PUBLISHED, short_description="A genuinely short description."
    )
    variant = product.variants.get()
    variant.stock_quantity = 1
    variant.save(update_fields=["stock_quantity", "updated_at"])
    product = _reload_with_available_quantity(product)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    assert data["description"] == "A genuinely short description."


@pytest.mark.django_db
def test_product_json_ld_includes_a_valid_image_url_when_a_primary_image_exists() -> None:
    product = ProductFactory(status=Product.Status.PUBLISHED)
    variant = product.variants.get()
    variant.stock_quantity = 1
    variant.save(update_fields=["stock_quantity", "updated_at"])
    image = ProductImageFactory(product=product, is_primary=True)
    product = _reload_with_available_quantity(product)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=image, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    assert isinstance(data["image"], str)
    assert data["image"].startswith("http")


@pytest.mark.django_db
def test_gate1_breadcrumb_json_ld_validates() -> None:
    """https://schema.org/BreadcrumbList: itemListElement is an ordered
    list of ListItem entries, each with a 1-based position, a name, and
    an item URL."""
    request = RequestFactory().get("/product/example/")

    data = seo.breadcrumb_json_ld(
        request=request,
        items=[("Home", "/"), ("Category", "/category/example/"), ("Product", "/product/example/")],
    )

    assert data["@context"] == "https://schema.org/"
    assert data["@type"] == "BreadcrumbList"
    items = data["itemListElement"]
    assert isinstance(items, list)
    assert len(items) == 3
    for index, item in enumerate(items, start=1):
        assert item["@type"] == "ListItem"
        assert item["position"] == index
        assert isinstance(item["name"], str) and item["name"]
        assert isinstance(item["item"], str) and item["item"].startswith("http")

    rendered = str(ld_json(data))
    assert json.loads(rendered) == data


# --- Developer handover blueprint v2, §E.2 (no-sign-off SEO fixes) ---------


def _published_in_stock_product(**kwargs: object) -> Product:
    product = ProductFactory(status=Product.Status.PUBLISHED, **kwargs)
    variant = product.variants.get()
    variant.stock_quantity = 1
    variant.save(update_fields=["stock_quantity", "updated_at"])
    return _reload_with_available_quantity(product)


@pytest.mark.django_db
def test_product_json_ld_names_the_perfume_house_as_brand_and_the_shop_as_seller() -> None:
    """§E.2 C: brand = the manufacturer, seller = the shop. Swapping them
    tells Google the shop makes the perfume."""
    product = _published_in_stock_product(name="Veloce", brand=BrandFactory(name="Riiffs"))
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    _assert_valid_product_json_ld(data)
    assert data["brand"] == {"@type": "Brand", "name": "Riiffs"}
    assert data["name"] == "Riiffs Veloce"
    assert data["@id"] == f"{data['url']}#product"
    offers = data["offers"]
    assert offers["itemCondition"] == "https://schema.org/NewCondition"
    assert offers["seller"]["@type"] == "Organization"
    assert offers["seller"]["name"] == "Scent & Style"
    assert offers["seller"]["url"].startswith("http")


@pytest.mark.django_db
def test_product_json_ld_omits_brand_rather_than_falling_back_to_the_shop() -> None:
    product = _published_in_stock_product(name="Unbranded Mist", brand=None)
    request = RequestFactory().get(f"/product/{product.slug}/")

    data = seo.product_json_ld(
        product, request=request, primary_image=None, currency="PKR", seller_name="Scent & Style"
    )

    assert data is not None
    assert "brand" not in data
    assert data["offers"]["seller"]["name"] == "Scent & Style"


def test_collection_page_json_ld_is_an_item_list_of_links_not_products() -> None:
    request = RequestFactory().get("/category/perfumes/")

    data = seo.collection_page_json_ld(
        request=request,
        name="Perfumes",
        url="/category/perfumes/",
        items=[("Lattafa Khamrah", "/product/khamrah/"), ("Riiffs Veloce", "/product/veloce/")],
    )

    assert data["@type"] == "CollectionPage"
    assert data["url"] == "http://testserver/category/perfumes/"
    elements = data["mainEntity"]["itemListElement"]
    assert data["mainEntity"]["@type"] == "ItemList"
    assert [element["position"] for element in elements] == [1, 2]
    assert elements[1] == {
        "@type": "ListItem",
        "position": 2,
        "name": "Riiffs Veloce",
        "url": "http://testserver/product/veloce/",
    }
    assert "Product" not in json.dumps(data)
    assert json.loads(str(ld_json(data))) == data


def _unsaved(name: str, brand: str | None) -> Product:
    return Product(name=name, brand=Brand(name=brand) if brand is not None else None)


@pytest.mark.parametrize(
    ("name", "brand", "expected"),
    [
        ("Veloce", "Riiffs", "Riiffs Veloce"),
        ("Lattafa Khamrah", "Lattafa", "Lattafa Khamrah"),
        ("lattafa khamrah", "Lattafa", "lattafa khamrah"),
        ("Veloce", None, "Veloce"),
        ("Veloce", "  ", "Veloce"),
    ],
)
def test_display_name_prefixes_the_house_only_when_missing(
    name: str, brand: str | None, expected: str
) -> None:
    assert _unsaved(name, brand).display_name == expected


@pytest.mark.parametrize(
    ("name", "concentration", "variant_values", "expected"),
    [
        # Blueprint sample record: house + name + concentration + size.
        ("Veloce", "Eau de Parfum", ["100ml"], "Riiffs Veloce Eau de Parfum 100ml"),
        # Multi-size products pass no values: no single size to state.
        ("Veloce", "EDP", [], "Riiffs Veloce EDP"),
        # A value that doesn't read like a volume is never shown as a size.
        ("Veloce", "", ["Gift Box"], "Riiffs Veloce"),
        ("Veloce", "", ["Gift Box", "7.5 ML"], "Riiffs Veloce 7.5 ML"),
        # Parts already typed into the name are not repeated.
        ("Veloce EDP 100ml", "EDP", ["100ml"], "Riiffs Veloce EDP 100ml"),
    ],
)
def test_product_heading_adds_only_verified_parts_once(
    name: str, concentration: str, variant_values: list[str], expected: str
) -> None:
    heading = seo.product_heading(
        _unsaved(name, "Riiffs"), concentration=concentration, variant_values=variant_values
    )
    assert heading == expected


_LD_JSON_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def _ld_types(html: str) -> list[str]:
    return [json.loads(block)["@type"] for block in _LD_JSON_RE.findall(html)]


@pytest.mark.django_db
def test_listing_and_home_cards_emit_no_product_json_ld(client) -> None:  # type: ignore[no-untyped-def]
    """§E.2 D: Product markup belongs on the single product page only."""
    ProductFactory(name="Khamrah", is_featured=True, status=Product.Status.PUBLISHED)

    listing = client.get("/products/").content.decode()
    home = client.get("/").content.decode()

    assert "Khamrah" in listing and "Khamrah" in home
    assert "Product" not in _ld_types(listing)
    assert "Product" not in _ld_types(home)
    assert sorted(_ld_types(listing)) == ["BreadcrumbList", "CollectionPage"]


@pytest.mark.django_db
def test_category_listing_item_list_names_the_current_page_products(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(
        name="Khamrah", brand=BrandFactory(name="Lattafa"), status=Product.Status.PUBLISHED
    )

    html = client.get(product.category.get_absolute_url()).content.decode()

    collection = next(
        json.loads(block)
        for block in _LD_JSON_RE.findall(html)
        if json.loads(block)["@type"] == "CollectionPage"
    )
    assert collection["name"] == product.category.name
    assert collection["mainEntity"]["itemListElement"][0]["name"] == "Lattafa Khamrah"
    assert collection["mainEntity"]["itemListElement"][0]["url"].endswith(
        product.get_absolute_url()
    )


@pytest.mark.django_db
def test_product_page_h1_and_json_ld_carry_house_concentration_and_size(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(
        name="Veloce", brand=BrandFactory(name="Riiffs"), status=Product.Status.PUBLISHED
    )
    variant = product.variants.get()
    concentration = AttributeValueFactory(
        definition=AttributeDefinitionFactory(name="Concentration", slug="concentration"),
        value="Eau de Parfum",
    )
    size = AttributeValueFactory(value="100ml")
    VariantAttributeValueFactory(variant=variant, value=concentration)
    VariantAttributeValueFactory(variant=variant, value=size)

    response = client.get(product.get_absolute_url())
    html = response.content.decode()

    assert response.context["product_heading"] == "Riiffs Veloce Eau de Parfum 100ml"
    assert re.search(r"<h1[^>]*>Riiffs Veloce Eau de Parfum 100ml</h1>", html)
    product_ld = next(
        json.loads(block)
        for block in _LD_JSON_RE.findall(html)
        if json.loads(block)["@type"] == "Product"
    )
    assert product_ld["brand"]["name"] == "Riiffs"
    assert product_ld["offers"]["seller"]["@type"] == "Organization"
    assert product_ld["offers"]["itemCondition"] == "https://schema.org/NewCondition"


@pytest.mark.django_db
def test_product_page_h1_states_no_size_when_several_sizes_are_sold(client) -> None:  # type: ignore[no-untyped-def]
    product = ProductFactory(
        name="Veloce", brand=BrandFactory(name="Riiffs"), status=Product.Status.PUBLISHED
    )
    VariantAttributeValueFactory(
        variant=product.variants.get(), value=AttributeValueFactory(value="50ml")
    )
    VariantAttributeValueFactory(
        variant=ProductVariantFactory(product=product), value=AttributeValueFactory(value="100ml")
    )

    response = client.get(product.get_absolute_url())

    assert response.context["product_heading"] == "Riiffs Veloce"


@pytest.mark.django_db
def test_home_page_has_its_own_seo_title_and_description(client) -> None:  # type: ignore[no-untyped-def]
    """§E.2 A: the homepage title was only the store name."""
    html = client.get("/").content.decode()

    title = re.search(r"<title>(.*?)</title>", html, re.S)
    assert title is not None
    assert title.group(1).strip().startswith("Original Branded Perfumes in Pakistan | ")
    description = re.search(r'<meta name="description" content="([^"]*)"', html)
    assert description is not None
    assert description.group(1).startswith("Discover original branded perfumes at ")
    assert 'property="og:title" content="Original Branded Perfumes in Pakistan' in html
