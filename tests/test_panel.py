"""Tests für Panel und WebSocket-Befehle."""

from homeassistant.components import frontend

from custom_components.books.const import GOOGLE_BOOKS_URL, OPEN_LIBRARY_SEARCH_URL

RESULTS = {
    "docs": [
        {
            "title": "Der Hobbit",
            "author_name": ["J. R. R. Tolkien"],
            "number_of_pages_median": 300,
            "cover_i": 12345,
            "isbn": ["9783423715928"],
        },
        {"title": "Der Hobbit (Hörbuch)", "author_name": ["J. R. R. Tolkien"]},
    ]
}


async def test_panel_registered(hass, setup_entry, hass_client):
    panels = hass.data[frontend.DATA_PANELS]
    assert "books" in panels
    assert panels["books"].sidebar_title == "Bücherschaf"
    client = await hass_client()
    resp = await client.get("/books_static/books-panel.js")
    assert resp.status == 200
    assert "customElements.define(\"books-panel\"" in await resp.text()

    for name in ("scanner.js", "zxing.min.js", "logo.svg"):
        resp = await client.get(f"/books_static/{name}")
        assert resp.status == 200, name

    assert await hass.config_entries.async_unload(setup_entry.entry_id)
    assert "books" not in hass.data[frontend.DATA_PANELS]


async def test_websocket_flow(hass, setup_entry, hass_ws_client, aioclient_mock):
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json=RESULTS)
    aioclient_mock.get(GOOGLE_BOOKS_URL, status=500)  # eine Quelle darf ausfallen
    ws = await hass_ws_client(hass)

    await ws.send_json({"id": 1, "type": "books/subscribe"})
    assert (await ws.receive_json())["success"]
    snap = (await ws.receive_json())["event"]
    assert snap["books"] == []
    assert snap["stats"]["books_this_year"] == 0

    await ws.send_json({"id": 2, "type": "books/search", "query": "hobbit"})
    msg = await ws.receive_json()
    results = msg["result"]["results"]
    assert len(results) == 2
    assert results[0]["cover_url"].endswith("12345-L.jpg")
    assert results[1]["cover_url"] is None

    hit = results[0]
    await ws.send_json(
        {
            "id": 3,
            "type": "books/add",
            "status": "reading",
            "title": hit["title"],
            "author": hit["author"],
            "pages": hit["pages"],
            "isbn": hit["isbn"],
            "cover_url": hit["cover_url"],
        }
    )
    event = await ws.receive_json()  # Live-Update
    assert event["id"] == 1
    assert event["event"]["stats"]["current_book_id"]
    res = await ws.receive_json()
    assert res["id"] == 3 and res["success"]
    book_id = res["result"]["book"]["id"]

    await ws.send_json(
        {"id": 4, "type": "books/update", "book_id": book_id, "page": 150,
         "rating": 5, "notes": "Großartig"}
    )
    msgs = [await ws.receive_json() for _ in range(4)]
    result = next(m for m in msgs if m.get("id") == 4)
    book = result["result"]["book"]
    assert book["current_page"] == 150
    assert book["progress"] == 50.0
    assert book["rating"] == 5
    assert book["notes"] == "Großartig"
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.bucherschaf_lesefortschritt").state) == 50.0

    await ws.send_json(
        {"id": 5, "type": "books/update", "book_id": book_id, "status": "read"}
    )
    msgs = [await ws.receive_json() for _ in range(2)]
    result = next(m for m in msgs if m.get("id") == 5)
    assert result["result"]["book"]["status"] == "read"
    update = next(m for m in msgs if m.get("id") == 1)
    assert update["event"]["stats"]["books_this_year"] == 1

    # Ungültige Cover-URL wird abgelehnt
    await ws.send_json(
        {"id": 6, "type": "books/add", "title": "X", "cover_url": "javascript:alert(1)"}
    )
    assert not (await ws.receive_json())["success"]

    await ws.send_json({"id": 7, "type": "books/delete", "book_id": book_id})
    msgs = [await ws.receive_json() for _ in range(2)]
    assert next(m for m in msgs if m.get("id") == 7)["success"]
    assert next(m for m in msgs if m.get("id") == 1)["event"]["books"] == []


async def test_websocket_format(hass, setup_entry, hass_ws_client):
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/add", "title": "Hörspiel", "format": "audiobook"})
    res = await ws.receive_json()
    assert res["result"]["book"]["format"] == "audiobook"
    book_id = res["result"]["book"]["id"]
    await ws.send_json({"id": 2, "type": "books/update", "book_id": book_id, "format": "ebook"})
    assert (await ws.receive_json())["result"]["book"]["format"] == "ebook"
    await ws.send_json({"id": 3, "type": "books/update", "book_id": book_id, "format": "x"})
    assert not (await ws.receive_json())["success"]
