"""Counting visitors, page views and add-to-carts.

Counting is best-effort by design: a failed counter write is logged and
dropped, never allowed to break the page a customer is looking at. The
numbers are for spotting trends, not for accounting.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date
from typing import Literal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import DatabaseError, transaction
from django.db.models import F
from django.http import HttpRequest, HttpResponseBase
from django.utils import timezone

from core.config import (
    VISITOR_BOT_USER_AGENT_MARKERS,
    VISITOR_COOKIE_MAX_AGE_SECONDS,
    VISITOR_COOKIE_NAME,
    VISITOR_DAY_COOKIE_MAX_AGE_SECONDS,
    VISITOR_DAY_COOKIE_NAME,
    VISITOR_LANDING_PATH_MAX_LENGTH,
    VISITOR_UNTRACKED_PATH_PREFIXES,
)
from store.models import StoreSettings

from .models import DailyTraffic, DailyVisitor
from .sources import classify_source

logger = logging.getLogger(__name__)

Counter = Literal["page_views", "cart_adds"]


def shop_today() -> date:
    """Today in the shop's own time zone, so a day's numbers run midnight
    to midnight in Pakistan rather than in UTC."""
    zone = ZoneInfo(StoreSettings.load().timezone)
    return timezone.now().astimezone(zone).date()


def is_automated(request: HttpRequest) -> bool:
    """Real browsers always send a user agent; scripts, uptime checks and
    link-preview fetchers either send none or name themselves."""
    agent = request.headers.get("user-agent", "").lower()
    return not agent or any(marker in agent for marker in VISITOR_BOT_USER_AGENT_MARKERS)


def _is_staff(request: HttpRequest) -> bool:
    user = getattr(request, "user", None)
    return bool(user is not None and user.is_authenticated and user.is_staff)


def is_countable(request: HttpRequest, response: HttpResponseBase) -> bool:
    """A page view is a full HTML page a customer loaded successfully.
    HTMX fragments (cart drawer, filters) are interactions on a page
    already counted, and the shop's own staff browsing would inflate the
    numbers the owner is trying to read."""
    if request.method != "GET" or response.status_code != 200:
        return False
    if not response.get("Content-Type", "").startswith("text/html"):
        return False
    if request.headers.get("HX-Request"):
        return False
    if request.path.startswith(VISITOR_UNTRACKED_PATH_PREFIXES):
        return False
    return not (_is_staff(request) or is_automated(request))


def _visitor_id(request: HttpRequest) -> tuple[uuid.UUID, bool]:
    """The cookie's id when it is a valid UUID, else a fresh one. Returns
    whether it is new."""
    raw = request.COOKIES.get(VISITOR_COOKIE_NAME, "")
    try:
        return uuid.UUID(hex=raw), False
    except ValueError:
        return uuid.uuid4(), True


def increment(day: date, counter: Counter) -> None:
    """One ``UPDATE`` in the common case; the day's row is created only by
    the first request of the day."""
    bump = {counter: F(counter) + 1}
    if DailyTraffic.objects.filter(day=day).update(**bump):
        return
    DailyTraffic.objects.bulk_create([DailyTraffic(day=day)], ignore_conflicts=True)
    DailyTraffic.objects.filter(day=day).update(**bump)


def record_page_view(request: HttpRequest, response: HttpResponseBase) -> None:
    """Counts the page view, and the visitor once per day (the day cookie
    saves the insert on every later page). Sets the cookies on the
    response."""
    day = shop_today()
    visitor_id, is_new = _visitor_id(request)
    first_today = request.COOKIES.get(VISITOR_DAY_COOKIE_NAME) != day.isoformat()
    try:
        with transaction.atomic():
            if first_today:
                DailyVisitor.objects.bulk_create(
                    [
                        DailyVisitor(
                            day=day,
                            visitor_id=visitor_id,
                            is_new=is_new,
                            is_mobile="mobi" in request.headers.get("user-agent", "").lower(),
                            source=classify_source(
                                referrer=request.headers.get("referer", ""),
                                utm_source=request.GET.get("utm_source", ""),
                                own_host=request.get_host(),
                            ),
                            landing_path=request.path[:VISITOR_LANDING_PATH_MAX_LENGTH],
                        )
                    ],
                    ignore_conflicts=True,
                )
            increment(day, "page_views")
    except DatabaseError:
        logger.warning("Visitor counting failed; page served uncounted.", exc_info=True)
        return

    secure = bool(settings.SESSION_COOKIE_SECURE)
    if is_new:
        response.set_cookie(
            VISITOR_COOKIE_NAME,
            visitor_id.hex,
            max_age=VISITOR_COOKIE_MAX_AGE_SECONDS,
            httponly=True,
            samesite="Lax",
            secure=secure,
        )
    if first_today:
        response.set_cookie(
            VISITOR_DAY_COOKIE_NAME,
            day.isoformat(),
            max_age=VISITOR_DAY_COOKIE_MAX_AGE_SECONDS,
            httponly=True,
            samesite="Lax",
            secure=secure,
        )


def record_cart_add(request: HttpRequest) -> None:
    """Called by the cart's add endpoint after a successful add. Same
    exclusions as page views (staff, automated clients)."""
    if _is_staff(request) or is_automated(request):
        return
    try:
        with transaction.atomic():
            increment(shop_today(), "cart_adds")
    except DatabaseError:
        logger.warning("Add-to-cart counting failed.", exc_info=True)
