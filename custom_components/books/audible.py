"""Hörbuch-Laufzeit über den Audible-Katalog (deutscher Marktplatz)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
import re
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import AUDIBLE_URL, USER_AGENT
from .search import SearchError, normalize_text

_LOGGER = logging.getLogger(__name__)

_TIMEOUT = aiohttp.ClientTimeout(total=10)
_BOOK_TYPES = {"SinglePartBook", "MultiPartBook"}


@dataclass
class AudiobookInfo:
    """Ein Hörbuch aus dem Audible-Katalog."""

    asin: str
    title: str
    author: str | None
    narrators: str | None
    minutes: int
    year: int | None
    language: str | None
    abridged: bool
    cover_url: str | None


def _names(people: list[dict[str, Any]] | None) -> str | None:
    # Audible hängt gelegentlich Rollen an („… — Other“, „… - Übersetzer“).
    names = [
        p["name"]
        for p in people or []
        if p.get("name") and " — " not in p["name"] and " - " not in p["name"]
    ]
    return ", ".join(names) or None


def _main_title(title: str) -> str:
    return re.split(r"[:–—]| - ", title)[0].strip()


def _score(info: AudiobookInfo, title: str, author: str | None) -> float:
    wanted = normalize_text(_main_title(title))
    got = normalize_text(_main_title(info.title))
    score = 0.0
    if got == wanted:
        score += 100
    elif got.startswith(wanted) or wanted.startswith(got):
        score += 40
    elif wanted and wanted in normalize_text(info.title):
        score += 15
    if author:
        last = normalize_text(author.split(",")[0]).split(" ")[-1]
        if last and last in normalize_text(info.author):
            score += 30
    if info.language == "german":
        score += 20
    if not info.abridged:
        score += 10
    if "hörspiel" in normalize_text(info.title) and "hörspiel" not in wanted:
        score -= 25
    return score


async def async_search_audiobooks(
    hass: HomeAssistant, title: str, author: str | None = None, limit: int = 6
) -> list[AudiobookInfo]:
    """Hörbücher zu Titel (und Autor) suchen, beste Treffer zuerst."""
    title = title.strip()
    if not title:
        return []
    params = {
        "title": _main_title(title) or title,
        "num_results": "15",
        "products_sort_by": "Relevance",
        "response_groups": "product_attrs,contributors,media",
    }
    if author:
        params["author"] = author.split(",")[0].strip()

    session = async_get_clientsession(hass)
    try:
        async with session.get(
            AUDIBLE_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=_TIMEOUT,
        ) as resp:
            resp.raise_for_status()
            data: dict[str, Any] = await resp.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
        raise SearchError(f"Audible: {err}") from err

    found: list[AudiobookInfo] = []
    for product in data.get("products") or []:
        minutes = product.get("runtime_length_min")
        if (
            product.get("content_delivery_type") not in _BOOK_TYPES
            or not minutes
            or not product.get("asin")
        ):
            continue
        cover = (product.get("product_images") or {}).get("500")
        found.append(
            AudiobookInfo(
                asin=product["asin"],
                title=product.get("title") or title,
                author=_names(product.get("authors")),
                narrators=_names(product.get("narrators")),
                minutes=int(minutes),
                year=int(str(product.get("issue_date") or "")[:4] or 0) or None,
                language=product.get("language"),
                abridged=product.get("format_type") == "abridged",
                cover_url=cover if cover and cover.startswith("https://") else None,
            )
        )

    # Bei gleicher Passung gewinnt die längste (vollständigste) Fassung.
    found.sort(key=lambda i: (_score(i, title, author), i.minutes), reverse=True)
    # Nur plausible Treffer: mindestens der Titel muss ungefähr passen.
    good = [i for i in found if _score(i, title, author) >= 40]
    return good[:limit]


async def async_best_runtime(
    hass: HomeAssistant, title: str, author: str | None = None
) -> AudiobookInfo | None:
    """Wahrscheinlichste Fassung oder None. Fehler führen nie zum Abbruch."""
    try:
        results = await async_search_audiobooks(hass, title, author, limit=1)
    except Exception as err:  # noqa: BLE001 - die Dauer ist nur eine Zugabe
        _LOGGER.debug("Hörbuch-Dauer nicht ermittelt: %s", err)
        return None
    return results[0] if results else None
