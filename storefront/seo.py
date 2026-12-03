"""Structured data (§34, roadmap Stage 12) — the one place that builds a
JSON-LD payload for this project. Every function here is pure given its
explicit inputs (no querying, no prefetch assumptions of its own) so a
caller controls exactly what's already loaded — see the module docstring
in ``storefront/views.py`` callers for why that matters: the product-
listing page and the PDP prefetch images differently (``primary_image_
list`` vs the full ``images`` manager), and a function that reached into
``product.images.all()`` itself would silently N+1 on whichever page
didn't happen to prefetch under that exact name.
"""

from __future__ import annotations

import re
from typing import Any

from django.http import HttpRequest
from django.urls import reverse

from catalog.models import Product, ProductImage
from store.models import StoreSettings

# A variant attribute value only counts as a verified bottle size when it
# literally reads like one ("100ml", "7.5 ML"). Variant attributes are a
# free vocabulary the merchant defines, so a slug-based lookup would guess;
# matching the value itself means the heading never shows a colour or a
# gift-set label as if it were a size.
_SIZE_VALUE_RE = re.compile(r"^\d+(?:\.\d+)?\s?ml$", re.IGNORECASE)

_NEW_CONDITION = "https://schema.org/NewCondition"


def product_heading(product: Product, *, concentration: str, variant_values: list[str]) -> str:
    """The PDP ``<h1>``: perfume house + name + concentration + size, the
    pattern searchers actually type ("Riiffs Veloce EDP 100ml").

    Each part is added only when the catalogue has a verified value for it,
    and skipped when the product name already contains it — merchants often
    type the size or concentration into the name itself, and repeating it
    ("Veloce 100ml 100ml") reads as a defect. ``variant_values`` must come
    from the product's *only* variant: a product sold in several sizes has
    no single size to state, so the caller passes ``[]`` for those.
    """
    parts = [product.display_name]
    name_folded = product.display_name.casefold()
    size = next((value for value in variant_values if _SIZE_VALUE_RE.match(value.strip())), "")
    for extra in (concentration.strip(), size.strip()):
        if extra and extra.casefold() not in name_folded:
            parts.append(extra)
    return " ".join(parts)


def product_json_ld(
    product: Product,
    *,
    request: HttpRequest,
    primary_image: ProductImage | None,
    currency: str,
    seller_name: str,
) -> dict[str, Any] | None:
    """§34: "offers... driven off the default variant" — always a single
    ``Offer`` priced off ``product.default_variant``, never an
    ``AggregateOffer`` reflecting the product's full price range. This is
    why the same markup validates whether or not the product has a price
    range (roadmap Stage 12 gate 1): the offer only ever describes one
    variant, and nothing here looks at whether any other variant's price
    differs from it.

    Returns ``None`` for a product with no variants at all — shouldn't
    happen given the catalog's own "every product has >=1 variant"
    invariant, but a caller checking for ``None`` is cheaper than a
    template guessing what an ``offers`` block with no price would even
    mean; schema.org requires ``price`` whenever ``offers`` is present.

    ``currency`` is an explicit parameter, not loaded here via
    ``StoreSettings.load()`` — this project's cache is the *database*
    cache backend (no Redis), so ``cache.get()`` is a real SQL query, not
    a free in-process hit. A caller building JSON-LD once per card on a
    listing page must load ``StoreSettings`` exactly once and pass the
    currency through; calling ``.load()`` inside this function would
    silently reintroduce one query per card — the actual mechanism
    behind the N+1 the human warned about before this function was
    written this way, caught by re-running the Stage 6 listing/home
    ``assertNumQueries`` guards immediately after wiring this in, not
    discovered later.

    ``brand`` is the perfume house (Lattafa, Rasasi…) and ``seller`` is the
    shop: Google's merchant-listing guidance treats ``brand`` as the
    manufacturer, so putting the store name there would tell it this shop
    makes the perfume. A product with no brand set gets no ``brand`` key at
    all rather than a fallback — the store is never the manufacturer.
    Everything sold is new stock, hence the fixed ``NewCondition``.
    """
    variant = product.default_variant
    if variant is None:
        return None

    product_url = request.build_absolute_uri(product.get_absolute_url())
    data: dict[str, Any] = {
        "@context": "https://schema.org/",
        "@type": "Product",
        "@id": f"{product_url}#product",
        "name": product.display_name,
        "sku": variant.sku,
        "url": product_url,
        "offers": {
            "@type": "Offer",
            "price": str(variant.price),
            "priceCurrency": currency,
            "availability": (
                "https://schema.org/InStock"
                if variant.available_quantity > 0  # type: ignore[attr-defined]
                else "https://schema.org/OutOfStock"
            ),
            "itemCondition": _NEW_CONDITION,
            "url": product_url,
            "seller": {
                "@type": "Organization",
                "name": seller_name,
                "url": request.build_absolute_uri(reverse("storefront:home")),
            },
        },
    }
    if product.brand is not None:
        data["brand"] = {"@type": "Brand", "name": product.brand.name}
    if product.short_description:
        data["description"] = product.short_description
    if primary_image is not None:
        data["image"] = request.build_absolute_uri(primary_image.full_webp.url)
    return data


def collection_page_json_ld(
    *, request: HttpRequest, name: str, url: str, items: list[tuple[str, str]]
) -> dict[str, Any]:
    """Listing pages describe themselves as a ``CollectionPage`` whose main
    entity is an ``ItemList`` of links — not one ``Product`` block per card.
    Google's Product rich results are for a page about a single product;
    repeating full Product markup for every tile on a category page is the
    pattern its guidance says not to use. ``items`` is the current page's
    ordered ``(name, url)`` list, so page 2 lists page 2's products."""
    return {
        "@context": "https://schema.org/",
        "@type": "CollectionPage",
        "name": name,
        "url": request.build_absolute_uri(url),
        "mainEntity": {
            "@type": "ItemList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": index,
                    "name": item_name,
                    "url": request.build_absolute_uri(item_url),
                }
                for index, (item_name, item_url) in enumerate(items, start=1)
            ],
        },
    }


def breadcrumb_json_ld(*, request: HttpRequest, items: list[tuple[str, str]]) -> dict[str, Any]:
    """``items`` is an ordered ``(name, url)`` list, home first."""
    return {
        "@context": "https://schema.org/",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": index,
                "name": name,
                "item": request.build_absolute_uri(url),
            }
            for index, (name, url) in enumerate(items, start=1)
        ],
    }


_EVERY_DAY = [
    "https://schema.org/Monday",
    "https://schema.org/Tuesday",
    "https://schema.org/Wednesday",
    "https://schema.org/Thursday",
    "https://schema.org/Friday",
    "https://schema.org/Saturday",
    "https://schema.org/Sunday",
]


def local_business_json_ld(
    *, request: HttpRequest, store: StoreSettings, image_url: str, logo_url: str
) -> dict[str, Any]:
    """The physical shop as a schema.org ``Store`` (a LocalBusiness subtype),
    for Google's local results. Built only from what the merchant entered:
    no address, phone or hours key is emitted when that setting is blank, so
    the markup never claims more than the visible page does."""
    data: dict[str, Any] = {
        "@context": "https://schema.org/",
        "@type": "Store",
        "@id": request.build_absolute_uri(reverse("storefront:home")) + "#store",
        "name": store.name,
        "url": request.build_absolute_uri(reverse("storefront:home")),
        "image": image_url,
        "logo": logo_url,
        "priceRange": store.currency,
    }
    if store.address:
        data["address"] = {
            "@type": "PostalAddress",
            "streetAddress": " ".join(store.address.split()),
            "addressCountry": "PK",
        }
    phone = store.contact_phone or store.whatsapp_number
    if phone:
        data["telephone"] = phone
    if store.opens_at is not None and store.closes_at is not None:
        data["openingHoursSpecification"] = [
            {
                "@type": "OpeningHoursSpecification",
                "dayOfWeek": _EVERY_DAY,
                "opens": store.opens_at.strftime("%H:%M"),
                "closes": store.closes_at.strftime("%H:%M"),
            }
        ]
    return data
