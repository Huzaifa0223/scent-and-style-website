from __future__ import annotations

from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    """Merchant-facing numbers: daily visitors, page views, add-to-carts and
    the carts customers left behind. Owns two small tables and reads
    ``cart`` and ``orders``; no other app reads from it."""

    name = "analytics"
    default_auto_field = "django.db.models.BigAutoField"
