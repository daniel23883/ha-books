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


async def async_lookup(hass: HomeAssistant, query: str) -> BookInfo | None:
    """Ein Buch per ISBN oder Titel suchen. None, wenn nichts gefunden wurde."""
    query = query.strip()
    is_isbn = looks_like_isbn(query)
    params: dict[str, str] = {"fields": _FIELDS, "limit": "5"}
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

    docs: list[dict[str, Any]] = data.get("docs") or []
    if not docs:
        return None

    doc = _pick(docs)
    isbn = normalize_isbn(query) if is_isbn else _pick_isbn(doc.get("isbn"))
    cover_id = doc.get("cover_i")
    authors = doc.get("author_name") or []
    return BookInfo(
        title=doc.get("title") or query,
        author=", ".join(authors) or None,
        pages=doc.get("number_of_pages_median"),
        isbn=isbn,
        cover_url=OPEN_LIBRARY_COVER_URL.format(cover_id=cover_id)
        if cover_id
        else None,
    )


def _pick(docs: list[dict[str, Any]]) -> dict[str, Any]:
    """Bevorzugt einen Treffer mit Cover und Seitenzahl."""
    for doc in docs:
        if doc.get("cover_i") and doc.get("number_of_pages_median"):
            return doc
    return docs[0]


def _pick_isbn(isbns: list[str] | None) -> str | None:
    if not isbns:
        return None
    for isbn in isbns:
        if len(isbn) == 13:
            return isbn
    return isbns[0]
