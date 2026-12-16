"""Tests für Version 0.7: Name, Version, Hörbuch-Dauer, deutsche Cover."""

import json
from pathlib import Path

from homeassistant.components import frontend
from homeassistant.helpers import storage
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.books.audible import async_search_audiobooks
from custom_components.books.const import (
    AUDIBLE_URL,
    DNB_COVER_URL,
    OPEN_LIBRARY_ISBN_COVER_URL,
    DOMAIN,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_SEARCH_URL,
)
from custom_components.books.search import async_search
from custom_components.books import covers
from custom_components.books.search import _COVER_CACHE


async def test_panel_gets_manifest_version(hass, setup_entry):
    manifest = json.loads(
        (Path(__file__).parents[1] / "custom_components/books/manifest.json").read_text()
    )
    panel = hass.data[frontend.DATA_PANELS]["books"]
    assert panel.config["version"] == manifest["version"]
    assert panel.config["name"] == "Bücherschaf"
    assert f"?v={manifest['version']}" in panel.config["_panel_custom"]["module_url"]


async def test_legacy_title_is_renamed(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="Bücher", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert entry.title == "Bücherschaf"


async def test_audible_picks_full_unabridged_edition(hass, aioclient_mock):
    from .conftest import AUDIBLE_HOBBIT

    aioclient_mock.get(AUDIBLE_URL, json=AUDIBLE_HOBBIT)
    results = await async_search_audiobooks(hass, "Der Hobbit", "J. R. R. Tolkien")
    assert [r.asin for r in results] == ["B0TESTHOBB", "B0TESTKURZ"]  # kein Podcast
    assert results[0].minutes == 650
    assert results[0].narrators == "Gert Heidenreich"
    assert results[0].year == 2012
    query = aioclient_mock.mock_calls[0][1].query
    assert query["title"] == "Der Hobbit"
    assert query["author"] == "J. R. R. Tolkien"


async def test_add_audiobook_gets_duration_from_audible(
    hass, setup_entry, mock_sources, hass_ws_client
):
    ws = await hass_ws_client(hass)
    await ws.send_json(
        {"id": 1, "type": "books/add", "title": "Der Hobbit", "author": "J. R. R. Tolkien",
         "format": "audiobook"}
    )
    res = (await ws.receive_json())["result"]
    assert res["book"]["duration_minutes"] == 650
    assert res["duration_source"] == "audible"
    assert res["book"]["pages"] is None

    # Von Hand eingetragene Dauer hat Vorrang, es wird nicht gesucht
    calls_before = len(mock_sources.mock_calls)
    await ws.send_json(
        {"id": 2, "type": "books/add", "title": "Anderes", "format": "audiobook", "duration": 90}
    )
    res = (await ws.receive_json())["result"]
    assert res["book"]["duration_minutes"] == 90
    assert res["duration_source"] == "manual"
    assert len(mock_sources.mock_calls) == calls_before


async def test_audiobook_without_audible_result_stays_empty(hass, setup_entry, aioclient_mock, hass_ws_client):
    aioclient_mock.get(AUDIBLE_URL, status=503)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/add", "title": "Unbekannt", "format": "audiobook"})
    res = (await ws.receive_json())["result"]
    assert res["book"]["duration_minutes"] is None
    assert res["duration_source"] is None


async def test_duration_drives_progress_and_stats(hass, setup_entry, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ws.send_json(
        {"id": 1, "type": "books/add", "title": "Hörbuch", "format": "audiobook",
         "duration": 600, "status": "reading"}
    )
    book = (await ws.receive_json())["result"]["book"]
    await ws.send_json({"id": 2, "type": "books/update", "book_id": book["id"], "page": 150})
    book = (await ws.receive_json())["result"]["book"]
    assert book["progress"] == 25.0
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.bucherschaf_lesefortschritt").state) == 25.0
    assert hass.states.get("sensor.bucherschaf_seiten_gesamt").state == "0"

    # Dauer von Hand ändern, bis zum Ende gehört -> Gehört
    await ws.send_json({"id": 3, "type": "books/update", "book_id": book["id"], "duration": 300})
    book = (await ws.receive_json())["result"]["book"]
    assert book["duration_minutes"] == 300
    await ws.send_json({"id": 4, "type": "books/update", "book_id": book["id"], "page": 999})
    book = (await ws.receive_json())["result"]["book"]
    assert book["status"] == "read" and book["current_page"] == 300

    # 0 löscht die Dauer
    await ws.send_json({"id": 5, "type": "books/update", "book_id": book["id"], "duration": 0})
    assert (await ws.receive_json())["result"]["book"]["duration_minutes"] is None


async def test_custom_cover_link(hass, setup_entry, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/add", "title": "Mit Cover"})
    book = (await ws.receive_json())["result"]["book"]
    url = "https://example.org/cover.jpg"
    await ws.send_json({"id": 2, "type": "books/update", "book_id": book["id"], "cover_url": url})
    assert (await ws.receive_json())["result"]["book"]["cover_url"] == url
    # Nur https, nichts Gefährliches
    for bad in ("http://example.org/a.jpg", "javascript:alert(1)", "https://a b"):
        await ws.send_json({"id": 3, "type": "books/update", "book_id": book["id"], "cover_url": bad})
        assert not (await ws.receive_json())["success"]
    await ws.send_json({"id": 4, "type": "books/update", "book_id": book["id"], "cover_url": ""})
    assert (await ws.receive_json())["result"]["book"]["cover_url"] is None


async def test_german_cover_from_dnb_is_preferred(hass, aioclient_mock):
    _COVER_CACHE.clear()
    covers._MISSING.clear()
    covers._CACHE.clear()
    covers._MISSING.clear()
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [{"volumeInfo": {
            "title": "Momo", "authors": ["Michael Ende"], "language": "de",
            "pageCount": 304, "imageLinks": {"thumbnail": "http://books.google/x.jpg"},
            "industryIdentifiers": [{"type": "ISBN_13", "identifier": "9783522202602"}],
        }}, {"volumeInfo": {
            "title": "Momo (Neuausgabe)", "authors": ["Michael Ende"], "language": "de",
            "industryIdentifiers": [{"type": "ISBN_13", "identifier": "9780000000002"}],
        }}]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    aioclient_mock.get(
        DNB_COVER_URL.format(isbn="9783522202602"),
        headers={"Content-Type": "image/jpeg"}, content=b"j" * 1000,
    )
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9780000000002"), status=404)
    aioclient_mock.get(OPEN_LIBRARY_ISBN_COVER_URL.format(isbn="9780000000002"), status=404)

    results = await async_search(hass, "momo")
    by_isbn = {r.isbn: r for r in results}
    assert by_isbn["9783522202602"].cover_url == "/api/books_cover/9783522202602?v=2"
    assert by_isbn["9780000000002"].cover_url is None  # kein Cover bei der DNB


async def test_foreign_cover_not_used_for_german_edition(hass, aioclient_mock):
    _COVER_CACHE.clear()
    covers._MISSING.clear()
    covers._CACHE.clear()
    covers._MISSING.clear()
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [
            {"volumeInfo": {"title": "Momo", "authors": ["Michael Ende"], "language": "de"}},
            {"volumeInfo": {"title": "Momo", "authors": ["Michael Ende"], "language": "it",
                            "imageLinks": {"thumbnail": "http://x/it.jpg"}}},
        ]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    results = await async_search(hass, "momo")
    german = [r for r in results if r.language == "de"][0]
    assert german.cover_url is None


async def test_old_audiobook_pages_move_to_duration(hass):
    from custom_components.books.library import BookLibrary

    store = storage.Store(hass, 1, "books.old")
    await store.async_save({"books": [
        {"id": "a", "title": "Alt", "status": "reading", "format": "audiobook", "pages": 480,
         "current_page": 60},
        {"id": "b", "title": "Papier", "status": "reading", "pages": 200},
    ]})
    library = BookLibrary(hass, "old")
    await library.async_load()
    assert library.get("a").duration_minutes == 480 and library.get("a").pages is None
    assert library.get("a").progress == 12.5
    assert library.get("b").pages == 200 and library.get("b").duration_minutes is None


def test_brand_images_are_shipped():
    brand = Path(__file__).parents[1] / "custom_components/books/brand"
    for name in ("icon.png", "dark_icon.png", "logo.png", "dark_logo.png"):
        assert (brand / name).stat().st_size > 1000, name
