"""Cover über das Backend abrufen und ausliefern.

Der Browser lädt Cover der Deutschen Nationalbibliothek manchmal nicht (Hotlink-Schutz,
Referer, Mixed Content). Deshalb holt Home Assistant das Bild selbst und liefert es unter
einer eigenen Adresse aus. Fehlt es dort, wird auf Open Library ausgewichen.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections import OrderedDict

import aiohttp
from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import COVER_VIEW_URL, DNB_COVER_URL, OPEN_LIBRARY_ISBN_COVER_URL

_LOGGER = logging.getLogger(__name__)

_ISBN_RE = re.compile(r"^(\d{13}|\d{9}[\dX])$")
_TIMEOUT = aiohttp.ClientTimeout(total=8)
_MAX_BYTES = 2_000_000
_MIN_BYTES = 800  # kleinere Antworten sind Platzhalter oder Fehlerseiten
_CACHE_SIZE = 200
# Wie ein Browser auftreten: manche Server verweigern unbekannte Clients.
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; HomeAssistant-Books)",
    "Accept": "image/*",
}

# isbn -> (Bytes, Content-Type) oder None, wenn nirgends ein Cover existiert
_CACHE: OrderedDict[str, tuple[bytes, str] | None] = OrderedDict()
_MISSING_TTL_CACHE = 500


def valid_isbn(isbn: str) -> bool:
    """Nur reine ISBNs zulassen, damit die Adresse nichts anderes abrufen kann."""
    return bool(_ISBN_RE.match(isbn))


def local_url(isbn: str) -> str:
    """Adresse, unter der das Backend das Cover ausliefert."""
    return COVER_VIEW_URL.format(isbn=isbn)


async def _download(
    hass: HomeAssistant, url: str
) -> tuple[bytes, str] | None:
    session = async_get_clientsession(hass)
    try:
        async with session.get(url, headers=_HEADERS, timeout=_TIMEOUT) as resp:
            if resp.status != 200:
                return None
            ctype = resp.content_type or ""
            if not ctype.startswith("image/"):
                return None
            data = await resp.content.read(_MAX_BYTES + 1)
    except (aiohttp.ClientError, asyncio.TimeoutError):
        raise
    if not _MIN_BYTES <= len(data) <= _MAX_BYTES:
        return None
    return data, ctype


async def async_get_cover(hass: HomeAssistant, isbn: str) -> tuple[bytes, str] | None:
    """Cover zur ISBN: erst DNB, dann Open Library. None, wenn keines existiert."""
    if not valid_isbn(isbn):
        return None
    if isbn in _CACHE:
        _CACHE.move_to_end(isbn)
        return _CACHE[isbn]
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
    if found is None and failed:
        return None  # Netzwerkproblem: nicht als „kein Cover“ merken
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
            headers={"Cache-Control": "public, max-age=2592000"},
        )
