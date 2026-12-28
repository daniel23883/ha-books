"""Bücher: Leselisten, Lesefortschritt und Statistik für Home Assistant."""

from __future__ import annotations

import asyncio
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
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .covers import CoverView, async_get_cover, local_url, valid_isbn
from .const import (
    ATTR_AUTHOR,
    ATTR_BOOK,
    ATTR_FINISHED,
    ATTR_STARTED,
    ATTR_DURATION,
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
    SERVICE_SET_DATES,
    SERVICE_SET_PAGE,
    SERVICE_SET_STATUS,
    STATUS_WANT,
    STATUSES,
)
from .library import Book, BookLibrary, get_library
from .audible import async_best_runtime
from .search import SearchError, async_find_pages, async_lookup
from .websocket_api import async_setup as async_setup_websocket

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PANEL_URL_PATH = "books"
PANEL_COMPONENT = "books-panel"
STATIC_URL = "/books_static"
FRONTEND_DIR = Path(__file__).parent / "frontend"
APP_NAME = "Bücherschaf"
LEGACY_TITLE = "Bücher"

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
            vol.Optional(ATTR_DURATION): vol.All(vol.Coerce(int), vol.Range(min=1)),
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
SET_DATES_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_BOOK): cv.string,
        vol.Optional(ATTR_STARTED): vol.Any("", cv.string),
        vol.Optional(ATTR_FINISHED): vol.Any("", cv.string),
    }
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
        hass.http.register_view(CoverView())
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
            duration_minutes=call.data.get(ATTR_DURATION),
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

    async def set_dates(call: ServiceCall) -> ServiceResponse:
        library = get_library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_dates(
            book,
            started=call.data.get(ATTR_STARTED),
            finished=call.data.get(ATTR_FINISHED),
        )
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
        (SERVICE_SET_DATES, set_dates, SET_DATES_SCHEMA),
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
    if entry.title == LEGACY_TITLE:
        hass.config_entries.async_update_entry(entry, title=APP_NAME)
    _remove_todo_entities(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(
        hass, _async_backfill(hass, library), f"{DOMAIN}_backfill"
    )
    if hass.http is not None and PANEL_URL_PATH not in hass.data.get(
        frontend.DATA_PANELS, {}
    ):
        # Die Versionsnummer kommt aus der manifest.json.
        version = str((await async_get_integration(hass, DOMAIN)).version)
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_COMPONENT,
            sidebar_title=APP_NAME,
            sidebar_icon="mdi:sheep",
            module_url=f"{STATIC_URL}/books-panel.js?v={version}",
            config={"version": version, "name": APP_NAME},
            require_admin=False,
        )
    return True


def _remove_todo_entities(hass: HomeAssistant, entry: BooksConfigEntry) -> None:
    """To-do-Listen aus Versionen vor 0.10.0 entfernen. Die Bücher bleiben erhalten."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.domain == Platform.TODO:
            registry.async_remove(entity.entity_id)


async def _async_backfill(hass: HomeAssistant, library: BookLibrary) -> None:
    """Fehlende Seitenzahlen und Cover bei vorhandenen Büchern nachtragen."""
    for book in list(library.books):
        changed = {}
        if not book.pages and book.format != FORMAT_AUDIOBOOK:
            pages = await async_find_pages(
                hass, book.isbn, book.title, book.author, library.google_api_key
            )
            if pages and not book.pages:
                changed["pages"] = pages
        if not book.cover_url and book.isbn and valid_isbn(book.isbn):
            if await async_get_cover(hass, book.isbn):
                changed["cover_url"] = local_url(book.isbn)
        if changed:
            library.update(book, **changed)
        await asyncio.sleep(1)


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
    duration_minutes: int | None = None,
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
    # bei reiner Titelsuche wird die korrekte Schreibweise der Quelle genommen.
    if info and not (title and isbn):
        final_title = info.title
    else:
        final_title = title or (info.title if info else "")
    final_author = author or (info.author if info else None)

    # Hörbuch: Laufzeit bei Audible suchen, wenn keine angegeben wurde.
    if format == FORMAT_AUDIOBOOK and not duration_minutes and lookup:
        audio = await async_best_runtime(hass, final_title, final_author)
        if audio:
            duration_minutes = audio.minutes

    final_isbn = isbn or (info.isbn if info else None)
    final_pages = pages or (info.pages if info and format != FORMAT_AUDIOBOOK else None)
    if not final_pages and format != FORMAT_AUDIOBOOK and lookup:
        # Seitenzahl fehlt (z. B. DNB-Treffer): aus anderen Quellen ergänzen.
        final_pages = await async_find_pages(
            hass, final_isbn, final_title, final_author, library.google_api_key
        )

    return library.add(
        title=final_title,
        status=status,
        author=final_author,
        isbn=final_isbn,
        # Bei Hörbüchern sind Seitenzahlen aus der Suche bedeutungslos.
        pages=final_pages,
        cover_url=info.cover_url if info else None,
        format=format,
        duration_minutes=duration_minutes,
    )
