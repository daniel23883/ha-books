"""Buchdaten von Open Library abrufen."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import OPEN_LIBRARY_COVER_URL, OPEN_LIBRARY_SEARCH_URL, USER_AGENT
from .library import looks_like_isbn, normalize_isbn

_LOGGER = logging.getLogger(__name__)

_FIELDS = "title,author_name,number_of_pages_median,cover_i,isbn,language"
_TIMEOUT = aiohttp.ClientTimeout(total=15)


@dataclass
class BookInfo:
    """Metadaten zu einem Buch."""

    title: str
    author: str | None
    pages: int | None
    isbn: str | None
    cover_url: str | None


class OpenLibraryError(Exception):
    """Open Library nicht erreichbar."""


async def async_search(
    hass: HomeAssistant, query: str, limit: int = 12
) -> list[BookInfo]:
    """Bücher per ISBN oder Titel/Autor suchen."""
    query = query.strip()
    if not query:
        return []
    is_isbn = looks_like_isbn(query)
    params: dict[str, str] = {"fields": _FIELDS, "limit": str(limit)}
    if is_isbn:
        params["isbn"] = normalize_isbn(query)
    else:
        params["q"] = query

    session = async_get_clientsession(hass)
    try:
        async with session.get(
            OPEN_LIBRARY_SEARCH_URL,
            params=params,
            headers={"User-Agent": USER_AGENT},
            timeout=_TIMEOUT,
        ) as resp:
            resp.raise_for_status()
            data: dict[str, Any] = await resp.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
        raise OpenLibraryError(str(err)) from err

    results = []
    for doc in data.get("docs") or []:
        cover_id = doc.get("cover_i")
        authors = doc.get("author_name") or []
        results.append(
            BookInfo(
                title=doc.get("title") or query,
                author=", ".join(authors) or None,
                pages=doc.get("number_of_pages_median"),
                isbn=normalize_isbn(query) if is_isbn else _pick_isbn(doc.get("isbn")),
                cover_url=OPEN_LIBRARY_COVER_URL.format(cover_id=cover_id)
                if cover_id
                else None,
            )
        )
    return results


async def async_lookup(hass: HomeAssistant, query: str) -> BookInfo | None:
    """Bestes Ergebnis für ISBN oder Titel. None, wenn nichts gefunden wurde."""
    results = await async_search(hass, query, limit=5)
    if not results:
        return None
    for info in results:
        if info.cover_url and info.pages:
            return info
    return results[0]


def _pick_isbn(isbns: list[str] | None) -> str | None:
    if not isbns:
        return None
    for isbn in isbns:
        if len(isbn) == 13:
            return isbn
    return isbns[0]
