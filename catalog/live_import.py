"""Copy the live shop's public catalogue into a *local development* database,
so a developer previews changes against the real products instead of
placeholders (``manage.py import_live_catalog``).

Reads only public, unauthenticated data: ``/api/noor/products.json`` (name,
brand, category, price, availability, description, notes, photo) plus the
homepage and ``/brands/`` HTML for what the feed doesn't carry (featured
products, brand logos, category images). Never writes anything to the live
site. Stock *counts* are not public, so "in stock" becomes a small preview
quantity and "not in stock" becomes 0.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from html import unescape
from typing import Any
from urllib.parse import urljoin

from django.core.files.base import ContentFile
from django.db import transaction
from django.utils.text import slugify

from catalog import services
from catalog.models import Brand, Category, Product, ProductImage

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://scentandstyle.pk"
HTTP_TIMEOUT_SECONDS = 30
# Stock counts aren't public; an in-stock product gets this many units so the
# local preview can add it to the cart, and an out-of-stock one gets 0.
PREVIEW_STOCK_QUANTITY = 5
_USER_AGENT = "scent-style-dev-import/1.0"


@dataclass(frozen=True)
class LiveProduct:
    slug: str
    name: str
    brand: str
    category: str
    price: Decimal
    in_stock: bool
    order_lead_days: int | None
    description: str
    image_url: str
    top_notes: str
    heart_notes: str
    base_notes: str


@dataclass(frozen=True)
class LiveBrand:
    slug: str
    name: str
    logo_url: str


@dataclass
class ImportReport:
    created: int = 0
    updated: int = 0
    images: int = 0
    unpublished: int = 0
    featured: int = 0
    problems: list[str] = field(default_factory=list)


def parse_products(feed: dict[str, object]) -> list[LiveProduct]:
    """``products.json`` → rows. Rows without a slug, name or price are skipped:
    a product the shop can't price isn't one a preview should invent."""
    rows: list[LiveProduct] = []
    items = feed.get("items")
    if not isinstance(items, list):
        return rows
    for item in items:
        if not isinstance(item, dict):
            continue
        slug, name, price = item.get("slug"), item.get("name"), item.get("price")
        if not (isinstance(slug, str) and slug and isinstance(name, str) and name):
            continue
        if not isinstance(price, int | float) or price < 0:
            continue
        notes = item.get("notes") if isinstance(item.get("notes"), dict) else {}
        assert isinstance(notes, dict)

        def layer(key: str, notes: dict[object, object] = notes) -> str:
            value = notes.get(key)
            if not isinstance(value, list):
                return ""
            return ", ".join(v for v in value if isinstance(v, str))

        lead = item.get("orderLeadDays")
        rows.append(
            LiveProduct(
                slug=slug,
                name=name,
                brand=str(item.get("brand") or "").strip(),
                category=str(item.get("category") or "").strip() or "Perfumes",
                price=Decimal(str(price)),
                in_stock=bool(item.get("inStock")),
                order_lead_days=lead if isinstance(lead, int) and lead > 0 else None,
                description=str(item.get("description") or "").strip(),
                image_url=str(item.get("image") or ""),
                top_notes=layer("top"),
                heart_notes=layer("heart"),
                base_notes=layer("base"),
            )
        )
    return rows


def parse_featured_slugs(home_html: str) -> list[str]:
    """Product slugs in the live homepage's featured section (between its
    heading and "New arrivals"). Empty if the section isn't found."""
    start = home_html.find("Quietly best-selling")
    if start < 0:
        start = home_html.find("Featured fragrances")
    if start < 0:
        return []
    end = home_html.find("New arrivals", start)
    section = home_html[start : end if end > 0 else len(home_html)]
    return list(dict.fromkeys(re.findall(r'href="/product/([^/"]+)/"', section)))


def parse_brands(brands_html: str) -> list[LiveBrand]:
    """Brand cards on ``/brands/``: URL slug, displayed name (the logo's alt
    text) and logo path."""
    found = re.findall(
        r'href="/products/\?brand=([^"&]+)".{0,800}?<img[^>]*src="([^"]+)"[^>]*alt="([^"]*)"',
        brands_html,
        re.S,
    )
    return [LiveBrand(slug=s, name=unescape(n), logo_url=u) for s, u, n in found]


@dataclass(frozen=True)
class LiveCategory:
    slug: str
    name: str
    image_url: str


def parse_categories(home_html: str) -> list[LiveCategory]:
    """The live homepage's category tiles: URL slug, displayed name and image.
    A tile without an image still counts (its image is just left empty)."""
    tiles: list[LiveCategory] = []
    for match in re.finditer(r'href="/category/([^/"]+)/"(.*?)</a>', home_html, re.S):
        body = match.group(2)
        image = re.search(r'<img[^>]*src="([^"]+)"', body)
        name = " ".join(re.sub(r"<[^>]+>", " ", body.split(">", 1)[-1]).split())
        tiles.append(
            LiveCategory(
                slug=match.group(1),
                name=unescape(name) or match.group(1).replace("-", " ").title(),
                image_url=image.group(1) if image else "",
            )
        )
    return list({tile.slug: tile for tile in tiles}.values())


def _get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
        body: bytes = response.read()
    return body


def _file_name(url: str, fallback: str) -> str:
    tail = url.rsplit("/", 1)[-1].split("?", 1)[0]
    return tail or fallback


class LiveCatalogImporter:
    """Runs the import. ``fetch`` is injectable so tests never touch the network."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        fetch: Callable[[str], bytes] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._fetch: Callable[[str], bytes] = fetch or _get

    def _url(self, path_or_url: str) -> str:
        return urljoin(self.base_url + "/", path_or_url)

    def _download(self, path_or_url: str) -> bytes | None:
        try:
            data = self._fetch(self._url(path_or_url))
        except OSError as error:
            logger.warning("Could not download %s: %s", path_or_url, error)
            return None
        return data or None

    def run(self, *, with_images: bool = True) -> ImportReport:
        report = ImportReport()
        feed = json.loads(self._fetch(self._url("/api/noor/products.json")))
        products = parse_products(feed)
        home = self._fetch(self._url("/")).decode("utf-8", "replace")
        brands_html = self._fetch(self._url("/brands/")).decode("utf-8", "replace")

        brands = self._import_brands(parse_brands(brands_html), with_images, report)
        categories = self._import_categories(products, parse_categories(home), with_images)

        live_slugs = {p.slug for p in products}
        for row in products:
            self._import_product(row, brands, categories, with_images, report)

        report.unpublished = (
            Product.objects.filter(status=Product.Status.PUBLISHED)
            .exclude(slug__in=live_slugs)
            .update(status=Product.Status.DRAFT)
        )
        featured = set(parse_featured_slugs(home))
        Product.objects.filter(slug__in=live_slugs).update(is_featured=False)
        report.featured = Product.objects.filter(slug__in=featured).update(is_featured=True)
        return report

    def _import_brands(
        self, live: list[LiveBrand], with_images: bool, report: ImportReport
    ) -> dict[str, Brand]:
        by_name: dict[str, Brand] = {}
        for item in live:
            brand, _ = Brand.objects.get_or_create(
                slug=item.slug, defaults={"name": item.name, "is_published": True}
            )
            if with_images and not brand.logo:
                data = self._download(item.logo_url)
                if data:
                    name = _file_name(item.logo_url, f"{item.slug}.png")
                    brand.logo.save(name, ContentFile(data))
            by_name[item.name.casefold()] = brand
        return by_name

    def _import_categories(
        self, products: list[LiveProduct], tiles: list[LiveCategory], with_images: bool
    ) -> dict[str, Category]:
        """Local categories take the live slug, name and image, so category URLs
        match the live site (``/category/perfumes/``). An existing local
        category is matched by live slug, then by name, and renamed in place
        rather than duplicated. Local categories the live site doesn't show
        and no live product uses are unpublished (not deleted)."""
        by_name: dict[str, Category] = {}
        live_ids: set[int] = set()
        for tile in tiles:
            category = (
                Category.objects.filter(slug=tile.slug).first()
                or Category.objects.filter(name__iexact=tile.name).first()
                or Category(slug=tile.slug, name=tile.name)
            )
            category.slug, category.name, category.is_published = tile.slug, tile.name, True
            category.save()
            live_name = _file_name(tile.image_url, "") if tile.image_url else ""
            has_live_image = bool(category.image) and (category.image.name or "").endswith(
                live_name
            )
            if with_images and live_name and not has_live_image:
                data = self._download(tile.image_url)
                if data:
                    category.image.save(live_name, ContentFile(data))
            by_name[tile.name.casefold()] = category
            live_ids.add(category.pk)
        for name in dict.fromkeys(p.category for p in products):
            if name.casefold() not in by_name:
                slug = slugify(name)
                category = (
                    Category.objects.filter(name__iexact=name).first()
                    or Category.objects.filter(slug=slug).first()
                    or Category.objects.create(name=name, slug=slug, is_published=True)
                )
                by_name[name.casefold()] = category
            live_ids.add(by_name[name.casefold()].pk)
        Category.objects.filter(parent__isnull=True, is_published=True).exclude(
            pk__in=live_ids
        ).update(is_published=False)
        return by_name

    def _import_product(
        self,
        row: LiveProduct,
        brands: dict[str, Brand],
        categories: dict[str, Category],
        with_images: bool,
        report: ImportReport,
    ) -> None:
        brand = None
        if row.brand:
            brand = brands.get(row.brand.casefold())
            if brand is None:
                brand, _ = Brand.objects.get_or_create(
                    slug=slugify(row.brand), defaults={"name": row.brand, "is_published": True}
                )
                brands[row.brand.casefold()] = brand
        fields: dict[str, Any] = {
            "name": row.name,
            "brand": brand,
            "category": categories[row.category.casefold()],
            "description": row.description,
            "top_notes": row.top_notes,
            "heart_notes": row.heart_notes,
            "base_notes": row.base_notes,
            "status": Product.Status.PUBLISHED,
        }
        with transaction.atomic():
            product = Product.objects.filter(slug=row.slug).first()
            if product is None:
                product = services.create_product(
                    slug=row.slug, default_variant_price=row.price, **fields
                )
                report.created += 1
            else:
                for key, value in fields.items():
                    setattr(product, key, value)
                product.save()
                report.updated += 1
            variant = product.variants.order_by("-is_default", "position", "pk").first()
            if variant is None:
                report.problems.append(f"{row.slug}: no variant")
                return
            variant.price = row.price
            variant.stock_quantity = PREVIEW_STOCK_QUANTITY if row.in_stock else 0
            variant.order_lead_days = row.order_lead_days
            variant.save()

        if with_images and row.image_url and not product.images.exists():
            data = self._download(row.image_url)
            if data:
                try:
                    ProductImage.objects.create(
                        product=product,
                        image=ContentFile(data, name=_file_name(row.image_url, f"{row.slug}.jpg")),
                        is_primary=True,
                    )
                    report.images += 1
                except (OSError, ValueError) as error:
                    report.problems.append(f"{row.slug}: image {error}")
