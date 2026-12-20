"""Version 0.9.0: Wunschliste, Abgebrochen bleibt, Umbenennung."""

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.books.const import DOMAIN, STATUSES


def test_status_order_and_wishlist_first():
    assert STATUSES[0] == "wishlist" and STATUSES[1] == "want_to_read"


async def test_abandoned_stays_when_page_changes(hass, setup_entry):
    lib = setup_entry.runtime_data
    book = lib.add(title="Abgebrochen", status="abandoned", pages=300)
    lib.set_page(book, 120)
    assert book.status == "abandoned" and book.current_page == 120
    lib.set_page(book, 300)  # auch die letzte Seite macht es nicht „Gelesen“
    assert book.status == "abandoned"
    # andere Status wie bisher
    other = lib.add(title="Neu", status="want_to_read", pages=300)
    lib.set_page(other, 10)
    assert other.status == "reading"
    lib.set_page(other, 300)
    assert other.status == "read"


async def test_wishlist_flow_and_statistics(hass, setup_entry, hass_ws_client):
    lib = setup_entry.runtime_data
    wish = lib.add(title="Will ich haben", status="wishlist", pages=500)
    assert wish.status == "wishlist" and wish.finished is None
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/subscribe"})
    await ws.receive_json()
    snap = await ws.receive_json()
    stats = snap["event"]["stats"]
    assert stats["books_this_year"] == 0 and stats["pages_total"] == 0
    assert stats["current_book_id"] is None
    # Statuswechsel ins Regal
    lib.set_status(wish, "want_to_read")
    assert wish.status == "want_to_read"


async def test_wishlist_todo_list_and_service(hass, setup_entry):
    await hass.services.async_call(
        DOMAIN, "add_book", {"title": "Wunsch", "status": "wishlist", "lookup": False}, blocking=True
    )
    items = await hass.services.async_call(
        "todo", "get_items", {"entity_id": "todo.bucherschaf_wunschliste"}, blocking=True, return_response=True
    )
    assert [i["summary"] for i in items["todo.bucherschaf_wunschliste"]["items"]] == ["Wunsch"]
    # Abhaken in der Wunschliste legt das Buch in „Ungelesen“
    uid = items["todo.bucherschaf_wunschliste"]["items"][0]["uid"]
    await hass.services.async_call(
        "todo", "update_item", {"entity_id": "todo.bucherschaf_wunschliste", "item": uid, "status": "completed"}, blocking=True
    )
    assert setup_entry.runtime_data.get(uid).status == "want_to_read"
    with pytest.raises(Exception):
        await hass.services.async_call(DOMAIN, "set_status", {"book": uid, "status": "bogus"}, blocking=True)


async def test_ws_add_keeps_chosen_format(hass, setup_entry, hass_ws_client, aioclient_mock):
    from custom_components.books.const import AUDIBLE_URL

    aioclient_mock.get(AUDIBLE_URL, json={"products": []})
    ws = await hass_ws_client(hass)
    for i, fmt in enumerate(("ebook", "audiobook", "paper"), start=1):
        await ws.send_json({"id": i, "type": "books/add", "title": f"Buch {fmt}", "format": fmt, "status": "wishlist"})
        res = await ws.receive_json()
        assert res["success"] and res["result"]["book"]["format"] == fmt
        assert res["result"]["book"]["status"] == "wishlist"


async def test_todo_lists_sorted(hass, setup_entry):
    lib = setup_entry.runtime_data
    for title in ("Zebra", "apfel", "Ärger", "Mango"):
        lib.add(title=title, status="want_to_read")
    a = lib.add(title="Alt", status="reading")
    b = lib.add(title="Neu", status="reading")
    a.status_changed, b.status_changed = "2026-01-01T00:00:00+00:00", "2026-06-01T00:00:00+00:00"
    old = lib.add(title="Älter", status="read")
    new = lib.add(title="Neuer", status="read")
    old.finished, new.finished = "2025-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"
    lib._changed()
    await hass.async_block_till_done()

    async def titles(entity):
        res = await hass.services.async_call(
            "todo", "get_items", {"entity_id": entity}, blocking=True, return_response=True
        )
        return [i["summary"] for i in res[entity]["items"]]

    # alphabetisch, ohne Groß-/Kleinschreibung, Ä wie A (wie im Panel)
    assert await titles("todo.bucherschaf_ungelesen") == ["apfel", "Ärger", "Mango", "Zebra"]
    assert await titles("todo.bucherschaf_lese_gerade") == ["Neu", "Alt"]   # neueste zuerst
    assert await titles("todo.bucherschaf_gelesen") == ["Neuer", "Älter"]   # Beendet am absteigend
