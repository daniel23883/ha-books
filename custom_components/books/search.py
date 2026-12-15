"""Buchsuche: Google Books und Open Library, deutsche Ausgaben zuerst."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
import re
import unicodedata
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DNB_COVER_URL,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_COVER_URL,
    OPEN_LIBRARY_SEARCH_URL,
    USER_AGENT,
)
from .library import looks_like_isbn, normalize_isbn

_LOGGER = logging.getLogger(__name__)

_TIMEOUT = aiohttp.ClientTimeout(total=12)
_OL_FIELDS = (
    "title,author_name,number_of_pages_median,cover_i,isbn,language,first_publish_year"
)
_GB_FIELDS = (
    "items(volumeInfo(title,subtitle,authors,pageCount,language,imageLinks,"
    "industryIdentifiers,publishedDate))"
)
# Unter dieser Trefferzahl wird zusätzlich ohne Sprachfilter gesucht.
_MIN_GERMAN_RESULTS = 4


@dataclass
class BookInfo:
    """Metadaten zu einem Buch."""

    title: str
    author: str | None
    pages: int | None
    isbn: str | None
    cover_url: str | None
    language: str | None = None
    year: int | None = None
    source: str = ""


class SearchError(Exception):
    """Keine der Quellen war erreichbar."""


# Alter Name, damit bestehender Code weiter funktioniert.
OpenLibraryError = SearchError


def normalize_text(value: str | None) -> str:
    """Klein, ohne Umlaute/Akzente und Satzzeichen, für Vergleiche."""
    if not value:
        return ""
    value = value.casefold().replace("ß", "ss")
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _dedupe_key(info: BookInfo) -> str:
    title = normalize_text(re.split(r"[:–—]| - ", info.title)[0])
    author = normalize_text((info.author or "").split(",")[0])
    last = author.split(" ")[-1] if author else ""
    return f"{title}|{last}"


def _year(value: Any) -> int | None:
    match = re.match(r"(\d{4})", str(value or ""))
    return int(match.group(1)) if match else None


# --- Quellen ------------------------------------------------------------


async def _get_json(
    hass: HomeAssistant, url: str, params: dict[str, str]
) -> dict[str, Any]:
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            url, params=params, headers={"User-Agent": USER_AGENT}, timeout=_TIMEOUT
        ) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
        raise SearchError(f"{url}: {err}") from err


def _pick_isbn(identifiers: list[str] | None) -> str | None:
    if not identifiers:
        return None
    for isbn in identifiers:
        if len(isbn) == 13:
            return isbn
    return identifiers[0]


async def _google_books(
    hass: HomeAssistant,
    query: str,
    *,
    restrict_german: bool,
    api_key: str | None,
    limit: int,
) -> list[BookInfo]:
    params = {
        "q": f"isbn:{normalize_isbn(query)}" if looks_like_isbn(query) else query,
        "maxResults": str(min(limit, 40)),
        "printType": "books",
        "projection": "lite",
        "fields": _GB_FIELDS,
    }
    if restrict_german:
        params["langRestrict"] = "de"
    if api_key:
        params["key"] = api_key
    data = await _get_json(hass, GOOGLE_BOOKS_URL, params)

    results: list[BookInfo] = []
    for item in data.get("items") or []:
        vol = item.get("volumeInfo") or {}
        title = vol.get("title")
        if not title:
            continue
        if vol.get("subtitle") and len(vol["subtitle"]) < 60:
            title = f"{title}: {vol['subtitle']}"
        ids = {
            i.get("type"): i.get("identifier")
            for i in vol.get("industryIdentifiers") or []
        }
        links = vol.get("imageLinks") or {}
        cover = links.get("thumbnail") or links.get("smallThumbnail")
        if cover:
            cover = cover.replace("http://", "https://").replace("&edge=curl", "")
        results.append(
            BookInfo(
                title=title,
                author=", ".join(vol.get("authors") or []) or None,
                pages=vol.get("pageCount") or None,
                isbn=ids.get("ISBN_13") or ids.get("ISBN_10"),
                cover_url=cover,
                language=(vol.get("language") or "").split("-")[0] or None,
                year=_year(vol.get("publishedDate")),
                source="google",
            )
        )
    return results


async def _open_library(
    hass: HomeAssistant,
    query: str,
    *,
    restrict_german: bool,
    limit: int,
) -> list[BookInfo]:
    params = {"fields": _OL_FIELDS, "limit": str(limit)}
    if looks_like_isbn(query):
        params["isbn"] = normalize_isbn(query)
    else:
        params["q"] = query
        if restrict_german:
            params["language"] = "ger"
        params["lang"] = "de"
    data = await _get_json(hass, OPEN_LIBRARY_SEARCH_URL, params)

    results: list[BookInfo] = []
    for doc in data.get("docs") or []:
        title = doc.get("title")
        if not title:
            continue
        languages = doc.get("language") or []
        if "ger" in languages:
            language = "de"
        elif languages:
            language = languages[0][:2]
        else:
            language = None
        cover_id = doc.get("cover_i")
        results.append(
            BookInfo(
                title=title,
                author=", ".join(doc.get("author_name") or []) or None,
                pages=doc.get("number_of_pages_median"),
                isbn=_pick_isbn(doc.get("isbn")),
                cover_url=OPEN_LIBRARY_COVER_URL.format(cover_id=cover_id)
                if cover_id
                else None,
                language=language,
                year=doc.get("first_publish_year"),
                source="openlibrary",
            )
        )
    return results


# --- Zusammenführen und Ranking ---------------------------------------------


def _merge(batches: list[list[BookInfo]]) -> list[BookInfo]:
    """Gleiche Bücher aus mehreren Quellen oder Ausgaben zu einem Treffer vereinen."""
    merged: dict[str, BookInfo] = {}
    for batch in batches:
        for info in batch:
            key = _dedupe_key(info)
            known = merged.get(key)
            if known is None:
                merged[key] = info
                continue
            # Die deutsche Ausgabe gewinnt, sonst bleibt der erste Treffer.
            base, other = (
                (info, known)
                if info.language == "de" and known.language != "de"
                else (known, info)
            )
            same_language = (
                base.language == other.language or None in (base.language, other.language)
            )
            for field in ("author", "pages", "isbn", "cover_url", "language", "year"):
                if field == "cover_url" and not same_language:
                    continue  # kein fremdsprachiges Cover für eine deutsche Ausgabe
                if getattr(base, field) in (None, ""):
                    setattr(base, field, getattr(other, field))
            merged[key] = base
    return list(merged.values())


def _score(info: BookInfo, query: str, language: str) -> float:
    q_norm = normalize_text(query)
    tokens = q_norm.split()
    title = normalize_text(info.title)
    haystack = f"{title} {normalize_text(info.author)}"
    score = 0.0
    if language == "de" and info.language == "de":
        score += 50
    if q_norm and title == q_norm:
        score += 40
    elif q_norm and title.startswith(q_norm):
        score += 25
    if tokens:
        score += 20 * sum(1 for t in tokens if t in haystack) / len(tokens)
    if info.cover_url:
        score += 5
    if info.pages:
        score += 3
    if info.isbn:
        score += 1
    return score


# --- Deutsche Cover (Deutsche Nationalbibliothek) ----------------------------

_COVER_CACHE: dict[str, str | None] = {}
_COVER_TIMEOUT = aiohttp.ClientTimeout(total=5)
_COVER_CHECKS = 8


async def _dnb_cover(hass: HomeAssistant, isbn: str) -> str | None:
    """Cover der deutschen Ausgabe, falls die DNB eines hat."""
    if isbn in _COVER_CACHE:
        return _COVER_CACHE[isbn]
    url = DNB_COVER_URL.format(isbn=isbn)
    session = async_get_clientsession(hass)
    try:
        async with session.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=_COVER_TIMEOUT
        ) as resp:
            found = resp.status == 200 and resp.content_type.startswith("image/")
    except (aiohttp.ClientError, asyncio.TimeoutError):
        return None  # nicht merken, beim nächsten Mal erneut versuchen
    if len(_COVER_CACHE) > 2000:
        _COVER_CACHE.clear()
    _COVER_CACHE[isbn] = url if found else None
    return _COVER_CACHE[isbn]


async def _german_covers(hass: HomeAssistant, results: list[BookInfo]) -> None:
    """Deutschen Ausgaben das Cover der deutschen Ausgabe geben (hat Vorrang)."""
    targets = [
        r for r in results if r.language == "de" and r.isbn and len(r.isbn) == 13
    ][:_COVER_CHECKS]
    covers = await asyncio.gather(
        *(_dnb_cover(hass, r.isbn) for r in targets), return_exceptions=True
    )
    for info, cover in zip(targets, covers):
        if isinstance(cover, str):
            info.cover_url = cover


async def _fetch_all(
    hass: HomeAssistant,
    query: str,
    *,
    restrict_german: bool,
    api_key: str | None,
    limit: int,
) -> list[BookInfo]:
    outcomes = await asyncio.gather(
        _google_books(
            hass, query, restrict_german=restrict_german, api_key=api_key, limit=limit
        ),
        _open_library(hass, query, restrict_german=restrict_german, limit=limit),
        return_exceptions=True,
    )
    batches = [o for o in outcomes if isinstance(o, list)]
    for outcome in outcomes:
        if isinstance(outcome, Exception):
            _LOGGER.debug("Buchsuche: Quelle fehlgeschlagen: %s", outcome)
    if not batches:
        raise SearchError("; ".join(str(o) for o in outcomes))
    return _merge(batches)


async def async_search(
    hass: HomeAssistant,
    query: str,
    *,
    language: str = "de",
    api_key: str | None = None,
    limit: int = 20,
) -> list[BookInfo]:
    """Bücher per ISBN, Titel oder Autor suchen.

    Mit language="de" werden zuerst deutsche Ausgaben gesucht und nach vorn sortiert.
    Gibt es zu wenige, wird zusätzlich ohne Sprachfilter gesucht.
    """
    query = query.strip()
    if not query:
        return []
    is_isbn = looks_like_isbn(query)
    german = language == "de" and not is_isbn

    results = await _fetch_all(
        hass, query, restrict_german=german, api_key=api_key, limit=limit
    )
    if german and len(results) < _MIN_GERMAN_RESULTS:
        try:
            more = await _fetch_all(
                hass, query, restrict_german=False, api_key=api_key, limit=limit
            )
        except SearchError:
            more = []
        results = _merge([results, more])

    if is_isbn:
        isbn = normalize_isbn(query)
        for info in results:
            info.isbn = isbn

    ranked = sorted(results, key=lambda i: _score(i, query, language), reverse=True)
    # Die besten Treffer bekommen, wenn möglich, das Cover der deutschen Ausgabe.
    await _german_covers(hass, ranked[:_COVER_CHECKS * 2])
    ranked.sort(key=lambda i: _score(i, query, language), reverse=True)
    return ranked[:limit]


async def async_lookup(
    hass: HomeAssistant, query: str, api_key: str | None = None
) -> BookInfo | None:
    """Bester Treffer, bevorzugt deutsch. None, wenn nichts gefunden wurde."""
    results = await async_search(hass, query, api_key=api_key, limit=10)
    return results[0] if results else None
