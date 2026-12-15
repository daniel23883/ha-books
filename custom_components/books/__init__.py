"""Bücher: Leselisten, Lesefortschritt und Statistik für Home Assistant."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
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
    ATTR_ISBN,
    ATTR_LOOKUP,
    ATTR_PAGE,
    ATTR_PAGES,
    ATTR_RATING,
    ATTR_STATUS,
    ATTR_TITLE,
    DOMAIN,
    SERVICE_ADD_BOOK,
    SERVICE_RATE,
    SERVICE_SET_PAGE,
    SERVICE_SET_STATUS,
    STATUS_WANT,
    STATUSES,
)
from .library import Book, BookLibrary
from .openlibrary import OpenLibraryError, async_lookup

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.TODO]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type BooksConfigEntry = ConfigEntry[BookLibrary]

ADD_BOOK_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional(ATTR_ISBN): cv.string,
            vol.Optional(ATTR_TITLE): cv.string,
            vol.Optional(ATTR_AUTHOR): cv.string,
            vol.Optional(ATTR_PAGES): vol.All(vol.Coerce(int), vol.Range(min=1)),
            vol.Optional(ATTR_STATUS, default=STATUS_WANT): vol.In(STATUSES),
            vol.Optional(ATTR_LOOKUP, default=True): cv.boolean,
        }
    ),
    cv.has_at_least_one_key(ATTR_ISBN, ATTR_TITLE),
)
SET_STATUS_SCHEMA = vol.Schema(
    {vol.Required(ATTR_BOOK): cv.string, vol.Required(ATTR_STATUS): vol.In(STATUSES)}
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
    """Services registrieren."""

    async def add_book(call: ServiceCall) -> ServiceResponse:
        library = _library(hass)
        book = await async_add_book(
            hass,
            library,
            isbn=call.data.get(ATTR_ISBN),
            title=call.data.get(ATTR_TITLE),
            author=call.data.get(ATTR_AUTHOR),
            pages=call.data.get(ATTR_PAGES),
            status=call.data[ATTR_STATUS],
            lookup=call.data[ATTR_LOOKUP],
        )
        return {"book": book.as_dict()}

    async def set_status(call: ServiceCall) -> ServiceResponse:
        library = _library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_status(book, call.data[ATTR_STATUS])
        return {"book": book.as_dict()}

    async def set_page(call: ServiceCall) -> ServiceResponse:
        library = _library(hass)
        book = library.find(call.data[ATTR_BOOK])
        library.set_page(book, call.data[ATTR_PAGE])
        return {"book": book.as_dict()}

    async def rate(call: ServiceCall) -> ServiceResponse:
        library = _library(hass)
        book = library.find(call.data[ATTR_BOOK])
        rating = call.data[ATTR_RATING]
        library.rate(book, rating or None)
        return {"book": book.as_dict()}

    for name, handler, schema in (
        (SERVICE_ADD_BOOK, add_book, ADD_BOOK_SCHEMA),
        (SERVICE_SET_STATUS, set_status, SET_STATUS_SCHEMA),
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
    entry.runtime_data = library
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BooksConfigEntry) -> bool:
    """Integration entladen."""
    await entry.runtime_data.async_flush()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


def _library(hass: HomeAssistant) -> BookLibrary:
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    if not entries:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="not_loaded"
        )
    return entries[0].runtime_data


async def async_add_book(
    hass: HomeAssistant,
    library: BookLibrary,
    *,
    isbn: str | None = None,
    title: str | None = None,
    author: str | None = None,
    pages: int | None = None,
    status: str = STATUS_WANT,
    lookup: bool = True,
) -> Book:
    """Buch anlegen und dabei Metadaten von Open Library ergänzen."""
    info = None
    if lookup:
        try:
            info = await async_lookup(hass, isbn or title or "")
        except OpenLibraryError as err:
            _LOGGER.warning("Open Library nicht erreichbar: %s", err)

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
        pages=pages or (info.pages if info else None),
        cover_url=info.cover_url if info else None,
    )
