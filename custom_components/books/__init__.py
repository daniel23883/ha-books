"""Bücher: Leselisten, Lesefortschritt und Statistik für Home Assistant."""

from __future__ import annotations

import logging
from pathlib import Path

import voluptuous as vol

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_AUTHOR,
    ATTR_BOOK,
    ATTR_FORMAT,
    ATTR_ISBN,
    ATTR_LOOKUP,
    ATTR_PAGE,
    ATTR_PAGES,
    ATTR_RATING,
    ATTR_STATUS,
    ATTR_TITLE,
    CONF_GOOGLE_API_KEY,
    DOMAIN,
    FORMAT_AUDIOBOOK,
    FORMAT_PAPER,
    FORMATS,
    SERVICE_ADD_BOOK,
    SERVICE_RATE,
    SERVICE_SET_FORMAT,
    SERVICE_SET_PAGE,
    SERVICE_SET_STATUS,
    STATUS_WANT,
    STATUSES,
)
from .library import Book, BookLibrary, get_library
from .search import SearchError, async_lookup
from .websocket_api import async_setup as async_setup_websocket

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.TODO]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PANEL_URL_PATH = "books"
PANEL_COMPONENT = "books-panel"
STATIC_URL = "/books_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
VERSION = "0.5.0"

type BooksConfigEntry = ConfigEntry[BookLibrary]

ADD_BOOK_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional(ATTR_ISBN): cv.string,
            vol.Optional(ATTR_TITLE): cv.string,
            vol.Optional(ATTR_AUTHOR): cv.string,
            vol.Optional(ATTR_PAGES): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Optional(ATTR_STATUS, default=STATUS_WANT): vol.In(STATUSES),
            vol.Optional(ATTR_FORMAT, default=FORMAT_PAPER): vol.In(FORMATS),
            vol.Optional(ATTR_LOOKUP, default=True): cv.boolean,
        }
    ),
    cv.has_at_least_one_key(ATTR_ISBN, ATTR_TITLE),
)
SET_STATUS_SCHEMA = vol.Schema(
    {vol.Required(ATTR_BOOK): cv.string, vol.Required(ATTR_STATUS): vol.In(STATUSES)}
)
SET_FORMAT_SCHEMA = vol.Schema(
    {vol.Required(ATTR_BOOK): cv.string, vol.Required(ATTR_FORMAT): vol.In(FORMATS)}
)
SET_PAGE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_BOOK): cv.string,
        vol.Required(ATTR_PAGE): vol.All(vol.Coerce(int), vol.Range(min=0)),
    }
)
RATE_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_BOOK): cv.string,
        vol.Required(ATTR_RATING): vol.All(vol.Coerce(int), vol.Range(min=0, max=5)),
    }
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Services, WebSocket-Befehle und Panel-Dateien registrieren."""
    async_setup_websocket(hass)
    if hass.http is not None:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), cache_headers=False)]
        )

    async def add_book(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = await async_add_book(
            hass,
            library,
            isbn=call.data.get(ATTR_ISBN),
            title=call.data.get(ATTR_TITLE),
            author=call.data.get(ATTR_AUTHOR),
            pages=call.data.get(ATTR_PAGES),
            status=call.data[ATTR_STATUS],
            format=call.data[ATTR_FORMAT],
            lookup=call.data[ATTR_LOOKUP],
        )
        return {"book": book.as_dict()}

    async def set_status(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_status(book, call.data[ATTR_STATUS])
        return {"book": book.as_dict()}

    async def set_format(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_format(book, call.data[ATTR_FORMAT])
        return {"book": book.as_dict()}

    async def set_page(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_page(book, call.data[ATTR_PAGE])
        return {"book": book.as_dict()}

    async def rate(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = library.find(call.data[ATTR_BOOK])
        rating = call.data[ATTR_RATING]
        library.rate(book, rating or None)
        return {"book": book.as_dict()}

    for name, handler, schema in (
        (SERVICE_ADD_BOOK, add_book, ADD_BOOK_SCHEMA),
        (SERVICE_SET_STATUS, set_status, SET_STATUS_SCHEMA),
        (SERVICE_SET_FORMAT, set_format, SET_FORMAT_SCHEMA),
        (SERVICE_SET_PAGE, set_page, SET_PAGE_SCHEMA),
        (SERVICE_RATE, rate, RATE_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN, name, handler, schema=schema,
            supports_response=SupportsResponse.OPTIONAL,
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BooksConfigEntry) -> bool:
    """Integration einrichten."""
    library = BookLibrary(hass, entry.entry_id)
    await library.async_load()
    library.google_api_key = entry.options.get(CONF_GOOGLE_API_KEY) or None
    entry.runtime_data = library
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if hass.http is not None and PANEL_URL_PATH not in hass.data.get(
        frontend.DATA_PANELS, {}
    ):
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_COMPONENT,
            sidebar_title=entry.title,
            sidebar_icon="mdi:bookshelf",
            module_url=f"{STATIC_URL}/books-panel.js?v={VERSION}",
            require_admin=False,
        )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BooksConfigEntry) -> bool:
    """Integration entladen."""
    await entry.runtime_data.async_flush()
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_add_book(
    hass: HomeAssistant,
    library: BookLibrary,
    *,
    isbn: str | None = None,
    title: str | None = None,
    author: str | None = None,
    pages: int | None = None,
    status: str = STATUS_WANT,
    format: str = FORMAT_PAPER,  # noqa: A002
    lookup: bool = True,
) -> Book:
    """Buch anlegen und dabei Metadaten von Open Library ergänzen."""
    info = None
    if lookup:
        try:
            info = await async_lookup(
                hass, isbn or title or "", library.google_api_key
            )
        except SearchError as err:
            _LOGGER.warning("Buchsuche nicht erreichbar: %s", err)

    if info is None and not title:
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="isbn_not_found",
            translation_placeholders={"isbn": isbn or ""},
        )

    # Ein ausdrücklich angegebener Titel zusammen mit einer ISBN gewinnt;
    # bei reiner Titelsuche wird die korrekte Schreibweise von Open Library genommen.
    if info and not (title and isbn):
        final_title = info.title
    else:
        final_title = title or (info.title if info else "")
    return library.add(
        title=final_title,
        status=status,
        author=author or (info.author if info else None),
        isbn=isbn or (info.isbn if info else None),
        # Bei Hörbüchern sind Seitenzahlen aus der Suche bedeutungslos.
        pages=pages
        or (info.pages if info and format != FORMAT_AUDIOBOOK else None),
        cover_url=info.cover_url if info else None,
        format=format,
    )
