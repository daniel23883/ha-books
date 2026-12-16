"""Ende-zu-Ende-Tests der Bücher-Integration."""

from homeassistant import config_entries
from homeassistant.components.todo import DOMAIN as TODO_DOMAIN
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.books.const import (
    DOMAIN,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_SEARCH_URL,
)

WISHLIST = "todo.bucherschaf_wunschliste"
WANT = "todo.bucherschaf_ungelesen"
READING = "todo.bucherschaf_lese_gerade"
READ = "todo.bucherschaf_gelesen"
ABANDONED = "todo.bucherschaf_abgebrochen"


async def items(hass, entity_id):
    res = await hass.services.async_call(
        TODO_DOMAIN, "get_items", {}, target={"entity_id": entity_id},
        blocking=True, return_response=True,
    )
    return res[entity_id]["items"]


async def test_config_flow(hass):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"name": "Bücher"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Bücher"
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT


async def test_full_reading_cycle(hass, setup_entry, mock_sources):

    for entity in (WANT, READING, READ, ABANDONED):
        assert hass.states.get(entity) is not None, entity

    res = await hass.services.async_call(
        DOMAIN, "add_book", {"isbn": "978-3-423-71592-8"},
        blocking=True, return_response=True,
    )
    book = res["book"]
    assert book["title"] == "Der Hobbit"
    assert book["author"] == "J. R. R. Tolkien"
    assert book["pages"] == 300
    assert book["isbn"] == "9783423715928"
    assert book["cover_url"].endswith("/12345-L.jpg")
    assert hass.states.get(WANT).state == "1"

    # Doppelt hinzufügen schlägt fehl
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "add_book", {"isbn": "9783423715928"}, blocking=True
        )

    # Abhaken in "Ungelesen" -> "Lese gerade"
    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "Der Hobbit", "status": "completed"},
        target={"entity_id": WANT}, blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(WANT).state == "0"
    assert hass.states.get(READING).state == "1"
    assert hass.states.get("sensor.bucherschaf_aktuelles_buch").state == "Der Hobbit"
    assert (
        hass.states.get("sensor.bucherschaf_aktuelles_buch").attributes["entity_picture"]
        == book["cover_url"]
    )

    # Seite eintragen
    await hass.services.async_call(
        DOMAIN, "set_page", {"book": "hobbit", "page": 75}, blocking=True
    )
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.bucherschaf_lesefortschritt").state) == 25.0
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "75"
    reading_items = await items(hass, READING)
    assert "Seite 75 von 300 (25 %)" in reading_items[0]["description"]

    # Letzte Seite -> Gelesen
    await hass.services.async_call(
        DOMAIN, "set_page", {"book": "Der Hobbit", "page": 300}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(READ).state == "0"  # erledigte zählen nicht
    read_items = await items(hass, READ)
    assert read_items[0]["status"] == "completed"
    assert hass.states.get("sensor.bucherschaf_bucher_dieses_jahr").state == "1"
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "300"
    assert hass.states.get("sensor.bucherschaf_aktuelles_buch").state == "unknown"

    # Bewerten
    await hass.services.async_call(
        DOMAIN, "rate", {"book": "9783423715928", "rating": 4}, blocking=True
    )
    await hass.async_block_till_done()
    read_items = await items(hass, READ)
    assert read_items[0]["description"].endswith("★★★★☆")

    # Haken entfernen -> wieder "Lese gerade"
    await hass.services.async_call(
        TODO_DOMAIN, "update_item", {"item": "Der Hobbit", "status": "needs_action"},
        target={"entity_id": READ}, blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(READING).state == "1"
    assert hass.states.get("sensor.bucherschaf_bucher_dieses_jahr").state == "0"

    # Abbrechen per Service, Löschen über To-do
    await hass.services.async_call(
        DOMAIN, "set_status", {"book": "Der Hobbit", "status": "abandoned"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(ABANDONED).state == "1"
    await hass.services.async_call(
        TODO_DOMAIN, "remove_item", {"item": "Der Hobbit"},
        target={"entity_id": ABANDONED}, blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get(ABANDONED).state == "0"


async def test_add_via_todo_and_persist(hass, setup_entry, mock_sources):
    await hass.services.async_call(
        TODO_DOMAIN, "add_item", {"item": "der hobbit"},
        target={"entity_id": READING}, blocking=True,
    )
    await hass.async_block_till_done()
    reading_items = await items(hass, READING)
    assert reading_items[0]["summary"] == "Der Hobbit"
    assert reading_items[0]["description"] == "J. R. R. Tolkien · 300 Seiten"

    # Neu laden: Daten bleiben erhalten
    assert await hass.config_entries.async_reload(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(READING).state == "1"


async def test_offline_and_errors(hass, setup_entry, aioclient_mock):
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, status=500)
    aioclient_mock.get(GOOGLE_BOOKS_URL, status=429)
    # Ohne Open Library: Titel reicht
    res = await hass.services.async_call(
        DOMAIN, "add_book", {"title": "Mein Notizbuch", "pages": 120},
        blocking=True, return_response=True,
    )
    assert res["book"]["title"] == "Mein Notizbuch"
    assert res["book"]["pages"] == 120
    # Nur ISBN und nichts gefunden -> Fehler
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "add_book", {"isbn": "9780000000002"}, blocking=True
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "set_page", {"book": "Gibt es nicht", "page": 3}, blocking=True
        )
    # 0 Sterne entfernt Bewertung
    await hass.services.async_call(
        DOMAIN, "rate", {"book": "Mein Notizbuch", "rating": 5}, blocking=True
    )
    res = await hass.services.async_call(
        DOMAIN, "rate", {"book": "Mein Notizbuch", "rating": 0},
        blocking=True, return_response=True,
    )
    assert res["book"]["rating"] is None


async def test_formats(hass, setup_entry, mock_sources):
    # Standard ist Papierbuch, Hörbücher übernehmen keine Seitenzahl aus der Suche
    res = await hass.services.async_call(
        DOMAIN, "add_book", {"isbn": "9783423715928", "format": "audiobook"},
        blocking=True, return_response=True,
    )
    book = res["book"]
    assert book["format"] == "audiobook"
    assert book["pages"] is None

    res = await hass.services.async_call(
        DOMAIN, "add_book", {"title": "Ein Papierbuch", "lookup": False},
        blocking=True, return_response=True,
    )
    assert res["book"]["format"] == "paper"

    # Format ändern, Hörbuch-Minuten zählen nicht als Seiten
    await hass.services.async_call(
        DOMAIN, "set_status", {"book": "Der Hobbit", "status": "reading"}, blocking=True
    )
    await hass.services.async_call(
        DOMAIN, "set_page", {"book": "Der Hobbit", "page": 90}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "0"
    reading = await items(hass, READING)
    assert "Hörbuch" in reading[0]["description"]
    assert "1 h 30 min von 10 h 50 min" in reading[0]["description"]

    await hass.services.async_call(
        DOMAIN, "set_format", {"book": "Der Hobbit", "format": "ebook"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "90"
    reading = await items(hass, READING)
    assert "E-Book" in reading[0]["description"]

    with pytest.raises(Exception):
        await hass.services.async_call(
            DOMAIN, "set_format", {"book": "Der Hobbit", "format": "papyrus"}, blocking=True
        )
