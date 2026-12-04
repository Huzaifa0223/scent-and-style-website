"""Visitor counting tables.

Deliberately not a page-view event log (requirements §39 keeps a full
events table out of scope): one row per visitor per day, and one counter
row per day. That answers "how many people came, and from where" while
staying a few hundred rows a day for a single shop.
"""

from __future__ import annotations

from django.db import models

from core.config import VISITOR_LANDING_PATH_MAX_LENGTH, VISITOR_SOURCE_MAX_LENGTH


class DailyVisitor(models.Model):
    """One browser seen on one shop-local day. ``visitor_id`` is a random
    cookie value, never an IP address or anything that names a person."""

    day = models.DateField()
    visitor_id = models.UUIDField()
    is_new = models.BooleanField(default=False, help_text="First time this browser was ever seen.")
    is_mobile = models.BooleanField(default=False)
    source = models.CharField(
        max_length=VISITOR_SOURCE_MAX_LENGTH,
        blank=True,
        help_text="Where the first visit of the day came from, e.g. Google or Instagram.",
    )
    landing_path = models.CharField(max_length=VISITOR_LANDING_PATH_MAX_LENGTH, blank=True)

    class Meta:
        ordering = ["-day", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["day", "visitor_id"], name="dailyvisitor_unique_day_visitor"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.day} {self.visitor_id}"


class DailyTraffic(models.Model):
    """Per-day counters, incremented with ``F()`` so concurrent requests
    never overwrite each other."""

    day = models.DateField(unique=True)
    page_views = models.PositiveIntegerField(default=0)
    cart_adds = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-day"]
        verbose_name_plural = "daily traffic"

    def __str__(self) -> str:
        return f"{self.day}: {self.page_views} views"
