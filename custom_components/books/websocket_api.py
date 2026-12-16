"""WebSocket-Befehle für das Bücher-Panel."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.util import dt as dt_util

from .const import FORMAT_AUDIOBOOK, FORMAT_PAPER, FORMATS, SIGNAL_UPDATED, STATUSES, STATUS_WANT
from .audible import async_best_runtime, async_search_audiobooks
from .library import BookLibrary, get_library
from .search import SearchError, async_search


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Befehle registrieren."""
    for command in (
        ws_subscribe,
        ws_search,
        ws_audio_search,
        ws_add,
        ws_update,
        ws_delete,
    ):
        websocket_api.async_register_command(hass, command)


def _snapshot(library: BookLibrary) -> dict[str, Any]:
    current = library.current_book
    year = dt_util.now().year
    this_year = library.finished_in_year(year)
    return {
        "books": [book.as_json() for book in library.books],
        "stats": {
            "year": year,
            "books_this_year": len(this_year),
            "pages_this_year": sum(b.pages_read for b in this_year),
            "pages_total": library.pages_total,
            "formats": FORMATS,
            "current_book_id": current.id if current else None,
        },
    }


def _library(connection: websocket_api.ActiveConnection, msg_id: int, hass) -> BookLibrary | None:
    try:
        return get_library(hass)
    except HomeAssistantError:
        connection.send_error(msg_id, "not_loaded", "Die Bücher-Integration ist nicht geladen.")
        return None


@websocket_api.websocket_command({vol.Required("type"): "books/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Alle Bücher und Statistik liefern, danach bei jeder Änderung erneut."""
    if (library := _library(connection, msg["id"], hass)) is None:
        return

    @callback
    def forward() -> None:
        try:
            lib = get_library(hass)
        except HomeAssistantError:
            return
        connection.send_message(websocket_api.event_message(msg["id"], _snapshot(lib)))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_UPDATED, forward
    )
    connection.send_result(msg["id"])
    connection.send_message(websocket_api.event_message(msg["id"], _snapshot(library)))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "books/search",
        vol.Required("query"): vol.All(str, vol.Length(max=200)),
        vol.Optional("language", default="de"): vol.In(("de", "all")),
    }
)
@websocket_api.async_response
async def ws_search(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Bei Google Books und Open Library suchen."""
    if (library := _library(connection, msg["id"], hass)) is None:
        return
    try:
        results = await async_search(
            hass,
            msg["query"],
            language=msg["language"],
            api_key=library.google_api_key,
        )
    except SearchError:
        connection.send_error(
            msg["id"],
            "search_failed",
            "Die Buchsuche ist gerade nicht erreichbar. Bitte später noch einmal versuchen.",
        )
        return
    connection.send_result(msg["id"], {"results": [asdict(r) for r in results]})


_COVER = vol.Any(None, vol.All(str, vol.Match(r"^(https://|/api/books_cover/)[^\s]+$"), vol.Length(max=2000)))
_COVER_OR_EMPTY = vol.Any("", vol.All(str, vol.Match(r"^(https://|/api/books_cover/)[^\s]+$"), vol.Length(max=2000)))


@websocket_api.websocket_command(
    {
        vol.Required("type"): "books/audio_search",
        vol.Required("title"): vol.All(str, vol.Length(min=1, max=300)),
        vol.Optional("author"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def ws_audio_search(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Hörbuch-Fassungen mit Laufzeit bei Audible suchen."""
    try:
        results = await async_search_audiobooks(hass, msg["title"], msg.get("author"))
    except SearchError:
        connection.send_error(
            msg["id"],
            "search_failed",
            "Audible ist gerade nicht erreichbar. Du kannst die Dauer auch von Hand eintragen.",
        )
        return
    connection.send_result(msg["id"], {"results": [asdict(r) for r in results]})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "books/add",
        vol.Required("title"): vol.All(str, vol.Length(min=1, max=500)),
        vol.Optional("author"): vol.Any(None, str),
        vol.Optional("pages"): vol.Any(None, vol.All(int, vol.Range(min=1))),
        vol.Optional("isbn"): vol.Any(None, str),
        vol.Optional("cover_url"): _COVER,
        vol.Optional("status", default=STATUS_WANT): vol.In(STATUSES),
        vol.Optional("format", default=FORMAT_PAPER): vol.In(FORMATS),
        vol.Optional("duration"): vol.Any(None, vol.All(int, vol.Range(min=1, max=100000))),
    }
)
@websocket_api.async_response
async def ws_add(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Ein Buch aus einem Suchtreffer anlegen."""
    if (library := _library(connection, msg["id"], hass)) is None:
        return
    duration = msg.get("duration")
    duration_source = "manual" if duration else None
    if msg["format"] == FORMAT_AUDIOBOOK and not duration:
        audio = await async_best_runtime(hass, msg["title"], msg.get("author"))
        if audio:
            duration, duration_source = audio.minutes, "audible"
    try:
        book = library.add(
            title=msg["title"],
            author=msg.get("author"),
            pages=None if msg["format"] == FORMAT_AUDIOBOOK else msg.get("pages"),
            isbn=msg.get("isbn"),
            cover_url=msg.get("cover_url"),
            status=msg["status"],
            format=msg["format"],
            duration_minutes=duration,
        )
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "add_failed", str(err))
        return
    connection.send_result(
        msg["id"], {"book": book.as_json(), "duration_source": duration_source}
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "books/update",
        vol.Required("book_id"): str,
        vol.Optional("status"): vol.In(STATUSES),
        vol.Optional("format"): vol.In(FORMATS),
        vol.Optional("page"): vol.All(int, vol.Range(min=0)),
        vol.Optional("rating"): vol.All(int, vol.Range(min=0, max=5)),
        vol.Optional("notes"): vol.All(str, vol.Length(max=10000)),
        vol.Optional("title"): vol.All(str, vol.Length(min=1, max=500)),
        vol.Optional("author"): str,
        vol.Optional("pages"): vol.All(int, vol.Range(min=0)),
        vol.Optional("duration"): vol.All(int, vol.Range(min=0, max=100000)),
        vol.Optional("cover_url"): _COVER_OR_EMPTY,
        vol.Optional("started"): vol.Any("", vol.All(str, vol.Length(max=40))),
        vol.Optional("finished"): vol.Any("", vol.All(str, vol.Length(max=40))),
    }
)
@callback
def ws_update(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Status, Seite, Bewertung, Notizen oder Stammdaten ändern."""
    if (library := _library(connection, msg["id"], hass)) is None:
        return
    book = library.get(msg["book_id"])
    if book is None:
        connection.send_error(msg["id"], "not_found", "Buch nicht gefunden.")
        return
    try:
        if any(
            k in msg
            for k in ("title", "author", "pages", "notes", "duration", "cover_url")
        ):
            library.update(
                book,
                title=msg.get("title"),
                author=msg.get("author"),
                pages=msg.get("pages"),
                notes=msg.get("notes"),
                duration_minutes=msg.get("duration"),
                cover_url=msg.get("cover_url"),
            )
        if "format" in msg:
            library.set_format(book, msg["format"])
        if "status" in msg:
            library.set_status(book, msg["status"])
        if "started" in msg or "finished" in msg:
            # nach dem Status, der „Beendet am“ sonst wieder auf heute setzen würde
            library.set_dates(
                book, started=msg.get("started"), finished=msg.get("finished")
            )
        if "page" in msg:
            library.set_page(book, msg["page"])
        if "rating" in msg:
            library.rate(book, msg["rating"] or None)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "update_failed", str(err))
        return
    connection.send_result(msg["id"], {"book": book.as_json()})


@websocket_api.websocket_command(
    {vol.Required("type"): "books/delete", vol.Required("book_id"): str}
)
@callback
def ws_delete(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Ein Buch löschen."""
    if (library := _library(connection, msg["id"], hass)) is None:
        return
    library.remove([msg["book_id"]])
    connection.send_result(msg["id"])
