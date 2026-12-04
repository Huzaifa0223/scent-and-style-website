from __future__ import annotations

import pytest

from analytics.sources import DIRECT, classify_source


@pytest.mark.parametrize(
    ("referrer", "utm", "expected"),
    [
        ("https://www.google.com.pk/", "", "Google"),
        ("https://l.instagram.com/?u=x", "", "Instagram"),
        ("https://lm.facebook.com/l.php", "", "Facebook"),
        ("https://scentiq.scentandstyle.pk/#/ask", "", "ScentIQ"),
        ("https://www.reddit.com/r/fragrance", "", "reddit.com"),  # not "t.co"
        ("https://t.co/abc", "", "X (Twitter)"),
        ("", "", DIRECT),
        ("https://scentandstyle.pk/products/", "", DIRECT),  # already on the site
        ("", "instagram", "Instagram"),
        ("https://www.google.com/", "WhatsApp", "WhatsApp"),  # the tag wins
        ("", "newsletter", "newsletter"),
    ],
)
def test_classify_source(referrer: str, utm: str, expected: str) -> None:
    assert (
        classify_source(referrer=referrer, utm_source=utm, own_host="www.scentandstyle.pk:443")
        == expected
    )
