"""Version 0.9.0: Wunschliste, Abgebrochen bleibt, Umbenennung."""

import pytest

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


async def test_wishlist_service(hass, setup_entry):
    res = await hass.services.async_call(
        DOMAIN, "add_book", {"title": "Wunsch", "status": "wishlist", "lookup": False},
        blocking=True, return_response=True,
    )
    assert res["book"]["status"] == "wishlist"
    with pytest.raises(Exception):
        await hass.services.async_call(
            DOMAIN, "set_status", {"book": res["book"]["id"], "status": "bogus"}, blocking=True
        )


async def test_ws_add_keeps_chosen_format(hass, setup_entry, hass_ws_client, aioclient_mock):
    from custom_components.books.const import AUDIBLE_URL

    aioclient_mock.get(AUDIBLE_URL, json={"products": []})
    ws = await hass_ws_client(hass)
    for i, fmt in enumerate(("ebook", "audiobook", "paper"), start=1):
        await ws.send_json({"id": i, "type": "books/add", "title": f"Buch {fmt}", "format": fmt, "status": "wishlist"})
        res = await ws.receive_json()
        assert res["success"] and res["result"]["book"]["format"] == fmt
        assert res["result"]["book"]["status"] == "wishlist"
