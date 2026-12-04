"""``manage.py import_live_catalog`` — dev only. See ``catalog/live_import.py``."""

from __future__ import annotations

import os
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from catalog.live_import import DEFAULT_BASE_URL, LiveCatalogImporter

OPT_IN_VARIABLE = "ALLOW_LIVE_CATALOG_IMPORT"


class Command(BaseCommand):
    help = (
        "Copy the live shop's public catalogue (products, prices, notes, photos, brand "
        "logos, featured picks) into this LOCAL development database. Refuses to run "
        "unless DEBUG is on. Local products not on the live site are unpublished, not deleted."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
        parser.add_argument(
            "--no-images", action="store_true", help="Skip downloading photos and logos."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        if not settings.DEBUG:
            raise CommandError(
                "import_live_catalog is a development tool and only runs with DEBUG on; "
                "it rewrites catalogue data and must never run against production."
            )
        # Second, explicit opt-in: on the VPS manage.py defaults to the dev settings
        # module, so DEBUG alone rests on one .env line. This tool overwrites stock.
        if os.environ.get(OPT_IN_VARIABLE) != "1":
            raise CommandError(
                f"Set {OPT_IN_VARIABLE}=1 to confirm this is a local development database."
            )
        report = LiveCatalogImporter(base_url=options["base_url"]).run(
            with_images=not options["no_images"]
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Created {report.created}, updated {report.updated}, "
                f"{report.images} photos downloaded, {report.featured} featured, "
                f"{report.unpublished} local-only products unpublished."
            )
        )
        for problem in report.problems:
            self.stdout.write(self.style.WARNING(problem))
