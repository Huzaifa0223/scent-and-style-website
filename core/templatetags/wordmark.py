"""``{{ store_settings.name|wordmark }}`` — the shop name as the header and
footer wordmark, echoing the S&S monogram logo: spaced capitals with the
ampersand set apart in gold. Text, not an image: the only logo artwork on
the site is a 64px favicon, and redrawing the mark would invent a lockup.
"""

from __future__ import annotations

from django import template
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import SafeString, mark_safe

register = template.Library()


@register.filter
def wordmark(name: str) -> SafeString:
    if "&" not in name:
        return mark_safe(conditional_escape(name))  # escaped first
    before, after = name.split("&", 1)
    return format_html(
        '{}<span class="wordmark__amp" aria-hidden="true">&amp;</span>'
        '<span class="sr-only">and</span>{}',
        before.rstrip() + " ",
        " " + after.lstrip(),
    )
