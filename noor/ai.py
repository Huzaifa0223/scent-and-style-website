"""ScentIQ message understanding: one customer message in, one short canonical
English query out (owner approved an AI service on 4 Dec 2026).

The model never sees the catalogue and never chooses perfumes. Its only job
is to restate what the customer typed (Roman Urdu, slang, typos, long
sentences) in the plain vocabulary ScentIQ's own deterministic parser
already understands. ScentIQ then parses that query against its catalogue,
so a perfume name the model gets wrong simply matches nothing, and nothing
the model writes is ever shown to a customer.

Privacy: phone numbers and e-mail addresses are removed before the request
leaves this server, the text is never logged or stored, and only token counts
are kept (for the monthly budget).
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import anthropic
from django.conf import settings

from .config import AI_MAX_OUTPUT_TOKENS, AI_PRICES_PER_MTOK_USD, AI_QUERY_MAX_CHARS

logger = logging.getLogger(__name__)

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"\+?\d[\d\s-]{8,}\d")

SYSTEM_PROMPT = "\n".join(
    [
        ("You turn one message from a perfume-shop customer into a short English search query."),
        "",
        (
            "The customer may write in English, Roman Urdu or Urdu, with typos, slang and "
            "long sentences."
        ),
        (
            "Rewrite it as a comma-separated query using only these patterns, in this order "
            "when present:"
        ),
        (
            '- "alternative to <designer perfume name>" when they name a perfume they like '
            "(keep the name as written, fix obvious spelling)"
        ),
        '- "compare <name> and <name>"',
        '- "only <brand>" or "like <brand>"',
        (
            "- liked scents, using only these words: fresh, citrus, aquatic, green, aromatic,"
            " floral, fruity, sweet, vanilla, gourmand, amber, spicy, woody, oud, leather, "
            "smoky, musk, powdery"
        ),
        (
            '- disliked scents as "no <word>" (hate / never) or "not too <word>" (mild), same'
            " word list"
        ),
        (
            '- "under <rupees>" or "between <rupees> and <rupees>" as plain numbers (8 hazar '
            '= 8000, 1 lakh = 100000); "cheaper", "affordable" or "premium" if no number'
        ),
        '- "for men", "for women" or "unisex" only if they restrict it',
        "- occasions: office, daily, jummah, evening, date, wedding, sport, travel, eid",
        "- seasons: summer, winter",
        '- "gift for <wife|husband|mother|father|friend|sister|brother|boss>"',
        '- "long lasting", "strong", "soft" for performance wishes',
        (
            '- "sweeter", "fresher", "woodier", "stronger", "more options" when they adjust '
            "earlier results"
        ),
        (
            'Keep a question about one perfume as a short English question, for example "how '
            'long does <name> last".'
        ),
        (
            "If the message is a greeting, thanks or not about perfume, return it translated "
            "to short English."
        ),
        "Never add a perfume, brand, price or preference the customer did not state.",
        "Never include personal details. Answer with the JSON object only.",
    ]
)

_OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"query": {"type": "string"}},
    "required": ["query"],
    "additionalProperties": False,
}


class AiUnavailableError(Exception):
    """The model could not produce a usable query; the caller falls back to
    ScentIQ's offline understanding of the original message."""


@dataclass(frozen=True)
class Rewrite:
    query: str
    input_tokens: int
    output_tokens: int

    @property
    def cost_usd(self) -> Decimal:
        return estimate_cost(self.input_tokens, self.output_tokens)


def mask_personal_details(text: str) -> str:
    """Removes e-mail addresses and anything that looks like a phone number
    (10+ digits). Same rule as ScentIQ's own parser, applied again here so the
    server never forwards them even if a client skipped it."""
    without_email = _EMAIL.sub(" ", text)

    def _phone(match: re.Match[str]) -> str:
        digits = re.sub(r"\D", "", match.group(0))
        return " " if len(digits) >= 10 else match.group(0)

    return " ".join(_PHONE.sub(_phone, without_email).split())


def estimate_cost(input_tokens: int, output_tokens: int) -> Decimal:
    """US dollars for one call at the configured model's list price."""
    input_price, output_price = AI_PRICES_PER_MTOK_USD[settings.NOOR_AI_MODEL]
    million = Decimal(1_000_000)
    return (input_price * input_tokens + output_price * output_tokens) / million


def is_configured() -> bool:
    """An API key is set and the model has a known price (an unpriced model
    could not be held to the monthly budget, so it counts as off)."""
    return bool(settings.ANTHROPIC_API_KEY) and settings.NOOR_AI_MODEL in AI_PRICES_PER_MTOK_USD


def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(
        api_key=settings.ANTHROPIC_API_KEY,
        timeout=settings.NOOR_AI_TIMEOUT_SECONDS,
        max_retries=1,
    )


def rewrite_message(text: str) -> Rewrite:
    """One Claude call. Raises ``AiUnavailableError`` on any failure, refusal,
    truncation or malformed output; never returns a partial answer."""
    try:
        response = _client().messages.create(
            model=settings.NOOR_AI_MODEL,
            max_tokens=AI_MAX_OUTPUT_TOKENS,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": text}],
            # Low effort: a short rewrite, not a reasoning task.
            output_config={
                "effort": "low",
                "format": {"type": "json_schema", "schema": _OUTPUT_SCHEMA},
            },
        )
    except anthropic.APIError as error:
        # Type only: the message may echo request details.
        logger.warning("ScentIQ AI call failed: %s", type(error).__name__)
        raise AiUnavailableError from error

    if response.stop_reason != "end_turn":
        logger.warning("ScentIQ AI stopped early: %s", response.stop_reason)
        raise AiUnavailableError(str(response.stop_reason))

    text_blocks = [block.text for block in response.content if block.type == "text"]
    try:
        query = json.loads(text_blocks[0])["query"]
    except (IndexError, KeyError, TypeError, json.JSONDecodeError) as error:
        logger.warning("ScentIQ AI returned unusable output")
        raise AiUnavailableError from error
    if not isinstance(query, str):
        raise AiUnavailableError("query is not text")
    cleaned = mask_personal_details(query)[:AI_QUERY_MAX_CHARS].strip()
    if not cleaned:
        raise AiUnavailableError("empty query")
    return Rewrite(
        query=cleaned,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )
