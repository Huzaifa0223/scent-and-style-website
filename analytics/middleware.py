"""Counts storefront page views after the page has been built."""

from __future__ import annotations

from collections.abc import Callable

from django.http import HttpRequest, HttpResponseBase

from .tracking import is_countable, record_page_view


class VisitorCounterMiddleware:
    """Runs after the view, so it only ever sees finished responses and can
    skip errors, redirects and non-HTML. Must sit after
    ``AuthenticationMiddleware`` to recognise staff."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponseBase:
        response = self.get_response(request)
        if is_countable(request, response):
            record_page_view(request, response)
        return response
