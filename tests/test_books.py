"""Ende-zu-Ende-Tests der Bücher-Integration."""

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.books.const import (
    DOMAIN,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_SEARCH_URL,
)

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
    lib = setup_entry.runtime_data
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
    assert book["status"] == "want_to_read"

    # Doppelt hinzufügen schlägt fehl
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "add_book", {"isbn": "9783423715928"}, blocking=True
        )

    # "Ungelesen" -> "Lese gerade"
    await hass.services.async_call(
        DOMAIN, "set_status", {"book": "Der Hobbit", "status": "reading"}, blocking=True
    )
    await hass.async_block_till_done()
    assert lib.get(book["id"]).status == "reading"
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

    # Letzte Seite -> Gelesen
    await hass.services.async_call(
        DOMAIN, "set_page", {"book": "Der Hobbit", "page": 300}, blocking=True
    )
    await hass.async_block_till_done()
    assert lib.get(book["id"]).status == "read"
    assert hass.states.get("sensor.bucherschaf_bucher_dieses_jahr").state == "1"
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "300"
    assert hass.states.get("sensor.bucherschaf_aktuelles_buch").state == "unknown"

    # Bewerten
    await hass.services.async_call(
        DOMAIN, "rate", {"book": "9783423715928", "rating": 4}, blocking=True
    )
    await hass.async_block_till_done()
    assert lib.get(book["id"]).rating == 4

    # Wieder "Lese gerade"
    await hass.services.async_call(
        DOMAIN, "set_status", {"book": "Der Hobbit", "status": "reading"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bucherschaf_bucher_dieses_jahr").state == "0"

    # Abbrechen
    await hass.services.async_call(
        DOMAIN, "set_status", {"book": "Der Hobbit", "status": "abandoned"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert lib.get(book["id"]).status == "abandoned"


async def test_add_by_title_and_persist(hass, setup_entry, mock_sources):
    await hass.services.async_call(
        DOMAIN, "add_book", {"title": "der hobbit", "status": "reading"}, blocking=True
    )
    await hass.async_block_till_done()
    book = setup_entry.runtime_data.current_book
    assert (book.title, book.author, book.pages) == ("Der Hobbit", "J. R. R. Tolkien", 300)

    # Neu laden: Daten bleiben erhalten
    assert await hass.config_entries.async_reload(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert setup_entry.runtime_data.current_book.as_dict() == book.as_dict()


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
    hobbit = setup_entry.runtime_data.current_book
    assert (hobbit.minutes_listened, hobbit.duration_minutes) == (90, 650)

    await hass.services.async_call(
        DOMAIN, "set_format", {"book": "Der Hobbit", "format": "ebook"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "90"
    assert hobbit.format == "ebook"

    with pytest.raises(Exception):
        await hass.services.async_call(
            DOMAIN, "set_format", {"book": "Der Hobbit", "format": "papyrus"}, blocking=True
        )
