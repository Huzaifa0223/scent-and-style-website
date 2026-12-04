"""Turns a referrer or ``utm_source`` into a short, human source name."""

from __future__ import annotations

from urllib.parse import urlsplit

from core.config import VISITOR_SOURCE_MAX_LENGTH

DIRECT = "Direct"

_EXACT_HOSTS: dict[str, str] = {
    "t.co": "X (Twitter)",
    "x.com": "X (Twitter)",
    "youtu.be": "YouTube",
    "fb.me": "Facebook",
}
_DOMAIN_LABELS: dict[str, str] = {
    "google": "Google",
    "bing": "Bing",
    "yahoo": "Yahoo",
    "duckduckgo": "DuckDuckGo",
    "instagram": "Instagram",
    "facebook": "Facebook",
    "whatsapp": "WhatsApp",
    "tiktok": "TikTok",
    "youtube": "YouTube",
    "twitter": "X (Twitter)",
    "scentiq": "ScentIQ",
}


def _named(host: str) -> str:
    """Matches whole domain labels, never substrings: "t.co" must not
    claim reddit.com, and "google" must match google.com.pk."""
    if host in _EXACT_HOSTS:
        return _EXACT_HOSTS[host]
    for label in host.split("."):
        if label in _DOMAIN_LABELS:
            return _DOMAIN_LABELS[label]
    return host


def classify_source(*, referrer: str, utm_source: str, own_host: str) -> str:
    """A campaign tag wins over the referrer, because links shared in
    Instagram bios and WhatsApp chats usually arrive with no referrer at
    all. A referrer from this shop's own host means the visitor was already
    browsing (e.g. across midnight), which counts as direct."""
    tag = utm_source.strip().lower()
    if tag:
        return _named(tag)[:VISITOR_SOURCE_MAX_LENGTH]
    host = (urlsplit(referrer).hostname or "").lower()
    own = own_host.split(":", 1)[0].lower()
    for prefix in ("www.", "m.", "l.", "lm."):
        host = host.removeprefix(prefix)
        own = own.removeprefix(prefix)
    if not host or host == own:
        return DIRECT
    return _named(host)[:VISITOR_SOURCE_MAX_LENGTH]
