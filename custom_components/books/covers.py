"""Cover über das Backend abrufen und ausliefern.

Die Deutsche Nationalbibliothek schützt ihren Cover-Dienst mit einer Bot-Abwehr: Wer sich
wie ein Browser meldet (User-Agent mit „Mozilla“), bekommt statt des Bildes eine HTML-Seite
mit Rechenaufgabe. Deshalb holt Home Assistant das Bild selbst, mit ehrlichem
Programm-User-Agent, und liefert es unter einer eigenen Adresse aus. Fehlt es dort, wird auf
Open Library ausgewichen.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import OrderedDict

import aiohttp
from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    COVER_VIEW_URL,
    DNB_COVER_URL,
    OPEN_LIBRARY_ISBN_COVER_URL,
    USER_AGENT,
)

_LOGGER = logging.getLogger(__name__)

_ISBN_RE = re.compile(r"^(\d{13}|\d{9}[\dX])$")
_TIMEOUT = aiohttp.ClientTimeout(total=8)
_MAX_BYTES = 2_000_000
_MIN_BYTES = 800  # kleinere Antworten sind Platzhalter oder Fehlerseiten
_CACHE_SIZE = 200
# Ehrlicher Programm-User-Agent: ein Browser-User-Agent löst die DNB-Bot-Abwehr aus.
_HEADERS = {"User-Agent": USER_AGENT, "Accept": "image/*"}

# isbn -> (Bytes, Content-Type). Gefunden bleibt im Speicher (die ältesten fliegen raus).
_CACHE: OrderedDict[str, tuple[bytes, str]] = OrderedDict()
# isbn -> Zeitpunkt, bis zu dem „kein Cover“ gilt. Kurz, damit sich Fehlschläge
# (z. B. eine Bot-Abwehr-Seite) nicht festsetzen.
_MISSING: dict[str, float] = {}
_MISSING_SECONDS = 3600
_MISSING_MAX = 2000


def valid_isbn(isbn: str) -> bool:
    """Nur reine ISBNs zulassen, damit die Adresse nichts anderes abrufen kann."""
    return bool(_ISBN_RE.match(isbn))


def local_url(isbn: str) -> str:
    """Adresse, unter der das Backend das Cover ausliefert."""
    return COVER_VIEW_URL.format(isbn=isbn)


async def _download(
    hass: HomeAssistant, url: str
) -> tuple[bytes, str] | None:
    """Bild vollständig laden. Unvollständige oder zu große Antworten gelten als „kein Bild“."""
    session = async_get_clientsession(hass)
    async with session.get(url, headers=_HEADERS, timeout=_TIMEOUT) as resp:
        if resp.status != 200:
            return None
        ctype = resp.content_type or ""
        if not ctype.startswith("image/"):
            return None
        header = resp.headers.get("Content-Length", "")
        expected = int(header) if header.isdigit() else None
        if expected is not None and expected > _MAX_BYTES:
            return None
        # Stückweise bis zum Ende lesen: content.read(n) liefert nur den gerade
        # gepufferten Teil und würde das Bild abschneiden.
        chunks: list[bytes] = []
        size = 0
        async for chunk in resp.content.iter_chunked(65536):
            size += len(chunk)
            if size > _MAX_BYTES:
                return None
            chunks.append(chunk)
    data = b"".join(chunks)
    if expected is not None and len(data) != expected:
        return None  # abgeschnitten
    if len(data) < _MIN_BYTES:
        return None
    return data, ctype


async def async_get_cover(hass: HomeAssistant, isbn: str) -> tuple[bytes, str] | None:
    """Cover zur ISBN: erst DNB, dann Open Library. None, wenn keines existiert."""
    if not valid_isbn(isbn):
        return None
    if isbn in _CACHE:
        _CACHE.move_to_end(isbn)
        return _CACHE[isbn]
    if _MISSING.get(isbn, 0) > time.monotonic():
        return None
    found = None
    failed = False
    for template in (DNB_COVER_URL, OPEN_LIBRARY_ISBN_COVER_URL):
        try:
            found = await _download(hass, template.format(isbn=isbn))
        except (aiohttp.ClientError, asyncio.TimeoutError):
            failed = True
            continue
        if found:
            break
    if found is None:
        if not failed:  # Netzwerkproblem: gar nicht merken, gleich wieder versuchen
            if len(_MISSING) > _MISSING_MAX:
                _MISSING.clear()
            _MISSING[isbn] = time.monotonic() + _MISSING_SECONDS
        return None
    _CACHE[isbn] = found
    while len(_CACHE) > _CACHE_SIZE:
        _CACHE.popitem(last=False)
    return found


class CoverView(HomeAssistantView):
    """Liefert Cover aus: /api/books_cover/<isbn>.

    Ohne Anmeldung, weil <img> keinen Token mitschicken kann. Es werden nur Bilder zu
    gültigen ISBNs von festen Quellen ausgeliefert.
    """

    url = "/api/books_cover/{isbn}"
    name = "api:books:cover"
    requires_auth = False

    async def get(self, request: web.Request, isbn: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        cover = await async_get_cover(hass, isbn.upper())
        if cover is None:
            return web.Response(status=404)
        data, ctype = cover
        return web.Response(
            body=data,
            content_type=ctype,
            headers={"Cache-Control": "public, max-age=604800"},
        )
