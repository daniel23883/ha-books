"""Buchsuche: Google Books, Open Library und Deutsche Nationalbibliothek, deutsche Ausgaben zuerst."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
import re
import unicodedata
from typing import Any
from xml.etree import ElementTree as ET

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DNB_COVER_URL,
    DNB_SRU_URL,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_COVER_URL,
    OPEN_LIBRARY_SEARCH_URL,
    USER_AGENT,
)
from .covers import async_get_cover, local_url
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


_NS = {
    "srw": "http://www.loc.gov/zing/srw/",
    "oai": "http://www.openarchives.org/OAI/2.0/oai_dc/",
    "dc": "http://purl.org/dc/elements/1.1/",
}
_ISBN_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"
_DNB_LANGS = {"ger": "de", "eng": "en", "fre": "fr", "spa": "es", "ita": "it"}
_DNB_ROLES = re.compile(r"\s*\[([^\]]*)\]\s*$")


def _isbn10_to_13(isbn: str) -> str | None:
    core = "978" + isbn[:9]
    if not core.isdigit():
        return None
    total = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(core))
    return core + str((10 - total % 10) % 10)


def _dnb_isbn(identifiers: list[str]) -> str | None:
    isbn13, isbn10 = None, None
    for raw in identifiers:
        digits = re.sub(r"[^0-9Xx]", "", raw)
        if len(digits) == 13 and digits.isdigit():
            isbn13 = isbn13 or digits
        elif len(digits) == 10:
            isbn10 = isbn10 or digits
    return isbn13 or (_isbn10_to_13(isbn10) if isbn10 else None)


def _dnb_title(raw: str) -> str:
    """Titel ohne Verfasserangabe, Reihe und Werbetext."""
    title = raw.split("|")[0]
    title = title.split(" / ")[0]
    if " ; " in title and title.startswith("["):  # "[Reihe] ; Titel"
        title = title.split(" ; ", 1)[1]
    title = re.sub(r"\s+", " ", title).strip(" ;:/")
    main, _, sub = title.partition(" : ")
    # Kurzer Untertitel bleibt (z. B. "Thriller"), langer fliegt raus.
    return f"{main} : {sub}" if sub and len(sub) <= 30 else main


def _dnb_author(creators: list[str]) -> tuple[str | None, bool]:
    """Autor und ob er eindeutig als Verfasser ausgewiesen ist."""
    explicit: list[str] = []
    plain: list[str] = []
    for raw in creators:
        role = _DNB_ROLES.search(raw)
        name = _DNB_ROLES.sub("", raw).strip()
        if "," in name:
            last, _, first = name.partition(",")
            name = f"{first.strip()} {last.strip()}".strip()
        if not name or "]" in name or "[" in name:
            continue
        if role is None:
            plain.append(name)
        elif role.group(1).strip().casefold() in ("verfasser", "autor"):
            explicit.append(name)
    names = list(dict.fromkeys(explicit or plain))
    return (", ".join(names[:2]) or None), bool(explicit)


def _parse_dnb(xml_text: str) -> list[BookInfo]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as err:
        raise SearchError(f"DNB: {err}") from err
    results: list[BookInfo] = []
    unsure: list[BookInfo] = []
    for dc in root.iterfind(".//oai:dc", _NS):

        def values(tag: str, dc=dc) -> list[str]:
            return [(e.text or "").strip() for e in dc.iterfind(f"dc:{tag}", _NS)]

        isbns = [
            (e.text or "")
            for e in dc.iterfind("dc:identifier", _NS)
            if (e.get(_ISBN_TYPE) or "").endswith("ISBN")
        ]
        isbn = _dnb_isbn(isbns)
        titles = values("title")
        if not titles or not isbn:
            continue  # ohne ISBN meist Aufsätze, Noten oder Sekundärliteratur
        title = _dnb_title(titles[0])
        if not title:
            continue
        author, is_author = _dnb_author(values("creator"))
        creators = " ".join(values("creator")).casefold()
        # Hörbücher haben Sprecher oder Erzähler: nicht als Papierbuch-Ausgabe nehmen.
        if any(r in creators for r in ("erzähler]", "sprecher]", "künstler]")):
            is_author = False
        lang = (values("language") or [""])[0]
        results.append(
            BookInfo(
                title=title,
                author=author,
                pages=None,
                isbn=isbn,
                cover_url=None,
                language=_DNB_LANGS.get(lang, lang or None),
                year=_year((values("date") or [None])[0]),
                source="dnb",
            )
        )
        if not is_author:
            unsure.append(results.pop())
    # Einträge ohne eindeutigen Verfasser (z. B. Hörbuch-Sprecher) kommen zuletzt.
    return results + unsure


async def _dnb_query(hass: HomeAssistant, cql: str, limit: int) -> list[BookInfo]:
    session = async_get_clientsession(hass)
    params = {
        "version": "1.1",
        "operation": "searchRetrieve",
        "query": cql,
        "recordSchema": "oai_dc",
        "maximumRecords": str(min(limit, 50)),
    }
    try:
        async with session.get(
            DNB_SRU_URL, params=params, headers={"User-Agent": USER_AGENT}, timeout=_TIMEOUT
        ) as resp:
            resp.raise_for_status()
            text = await resp.text()
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        raise SearchError(f"DNB: {err}") from err
    return _parse_dnb(text)


async def _dnb(
    hass: HomeAssistant, query: str, *, restrict_german: bool, limit: int
) -> list[BookInfo]:
    """Deutsche Nationalbibliothek (SRU, ohne Schlüssel): findet auch neue deutsche Titel."""
    if looks_like_isbn(query):
        return await _dnb_query(hass, f"isbn={normalize_isbn(query)}", limit)
    words = [w for w in re.findall(r"[\w']+", query.casefold()) if w]
    if not words:
        return []
    suffix = " and spr=ger" if restrict_german else ""
    # Alle Wörter im Titel (genau) und alle Wörter irgendwo (Titel + Autor).
    queries = [
        " and ".join(f"tit={w}" for w in words) + suffix,
        " and ".join(f"woe={w}" for w in words) + suffix,
    ]
    outcomes = await asyncio.gather(
        *(_dnb_query(hass, q, limit) for q in queries), return_exceptions=True
    )
    batches = [o for o in outcomes if isinstance(o, list)]
    if not batches:
        raise SearchError(str(outcomes[0]))
    return _merge(batches)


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
        # Titel + Autor als Suchanfrage: der Titel steckt ganz in der Anfrage.
        title_tokens = title.split()
        extra = [t for t in title_tokens if t not in tokens]
        if title_tokens and not extra:
            score += 30
        # Lange Titel mit vielen fremden Wörtern sind meist Sekundärliteratur.
        score -= min(len(extra) * 2, 20)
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
    """Cover der deutschen Ausgabe: das Backend holt es und liefert es selbst aus."""
    if isbn in _COVER_CACHE:
        return _COVER_CACHE[isbn]
    try:
        cover = await async_get_cover(hass, isbn)
    except Exception:  # noqa: BLE001
        return None
    if not cover:
        return None  # „kein Cover“ merkt sich das Backend selbst, und nur kurz
    if len(_COVER_CACHE) > 2000:
        _COVER_CACHE.clear()
    _COVER_CACHE[isbn] = local_url(isbn)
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


_MARC = {"srw": "http://www.loc.gov/zing/srw/", "m": "http://www.loc.gov/MARC21/slim"}
_EXTENT = re.compile(r"(\d{2,4})\s*(?:Seiten|S\.|Blatt|Bl\.)")


def _parse_marc_pages(xml_text: str) -> int | None:
    """Seitenzahl aus dem Feld „Umfang“ (MARC 300$a) des ersten passenden Datensatzes."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    for rec in root.iterfind(".//m:record", _MARC):
        for sub in rec.iterfind("m:datafield[@tag='300']/m:subfield[@code='a']", _MARC):
            match = _EXTENT.search(sub.text or "")
            if match and 20 <= int(match.group(1)) <= 5000:
                return int(match.group(1))
    return None


async def _dnb_pages(hass: HomeAssistant, isbn: str) -> int | None:
    """Seitenzahl genau dieser Ausgabe aus dem DNB-Katalog (über die ISBN)."""
    session = async_get_clientsession(hass)
    params = {
        "version": "1.1",
        "operation": "searchRetrieve",
        "query": f"isbn={isbn}",
        "recordSchema": "MARC21-xml",
        "maximumRecords": "3",
    }
    try:
        async with session.get(
            DNB_SRU_URL, params=params, headers={"User-Agent": USER_AGENT}, timeout=_TIMEOUT
        ) as resp:
            resp.raise_for_status()
            return _parse_marc_pages(await resp.text())
    except Exception:  # noqa: BLE001 - die Seitenzahl ist nur ein Zusatz
        return None


# --- Seitenzahl nachtragen ----------------------------------------------------


async def async_find_pages(
    hass: HomeAssistant,
    isbn: str | None,
    title: str,
    author: str | None,
    api_key: str | None = None,
) -> int | None:
    """Seitenzahl aus anderen Quellen: erst über die ISBN, dann über Titel und Autor."""
    if isbn and (isbn := normalize_isbn(isbn)):
        # Genau diese Ausgabe aus dem DNB-Katalog, das ist die verlässlichste Quelle.
        if pages := await _dnb_pages(hass, isbn):
            return pages
    attempts: list[tuple[str, Any]] = []
    if isbn:
        attempts.append(("isbn", isbn))
    attempts.append(("title", (title, author)))
    for kind, value in attempts:
        try:
            if kind == "isbn":
                found = await asyncio.gather(
                    _google_books(hass, value, restrict_german=False, api_key=api_key, limit=3),
                    _open_library(hass, value, restrict_german=False, limit=3),
                    return_exceptions=True,
                )
                candidates = [i for batch in found if isinstance(batch, list) for i in batch]
            else:
                name, writer = value
                query = f"{name} {writer or ''}".strip()
                found = await asyncio.gather(
                    _google_books(hass, query, restrict_german=True, api_key=api_key, limit=5),
                    _open_library(hass, query, restrict_german=True, limit=5),
                    return_exceptions=True,
                )
                wanted = normalize_text(re.split(r"[:–—]| - ", name)[0])
                candidates = [
                    i
                    for batch in found
                    if isinstance(batch, list)
                    for i in batch
                    if normalize_text(re.split(r"[:–—]| - ", i.title)[0]) == wanted
                ]
        except Exception:  # noqa: BLE001
            continue
        candidates = [i for i in candidates if i.pages and 20 <= i.pages <= 5000]
        # Deutsche Ausgabe zuerst, sonst die erste mit Seitenzahl.
        candidates.sort(key=lambda i: i.language != "de")
        if candidates:
            return candidates[0].pages
    return None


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
        _dnb(hass, query, restrict_german=restrict_german, limit=limit),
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
