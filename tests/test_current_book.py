"""Aktuelles Buch: zuletzt eine Seite eingetragen oder nach „Lese gerade“ gewechselt."""

from datetime import timedelta

from custom_components.books.const import DOMAIN
from custom_components.books.library import BookLibrary

SENSOR = "sensor.bucherschaf_aktuelles_buch"


async def test_last_page_entry_wins(hass, setup_entry, freezer):
    lib = setup_entry.runtime_data
    first = lib.add(title="Erstes", status="reading", pages=300)
    freezer.tick(timedelta(minutes=1))
    second = lib.add(title="Zweites", status="reading", pages=300)
    assert lib.current_book is second  # ohne Seiteneingabe zählt der Statuswechsel

    freezer.tick(timedelta(minutes=1))
    await hass.services.async_call(
        DOMAIN, "set_page", {"book": first.id, "page": 20}, blocking=True
    )
    await hass.async_block_till_done()
    assert lib.current_book is first
    assert hass.states.get(SENSOR).state == "Erstes"

    # Andere Änderungen am zweiten Buch zählen nicht
    freezer.tick(timedelta(minutes=1))
    lib.rate(second, 4)
    lib.update(second, notes="Notiz")
    assert lib.current_book is first


async def test_newly_started_book_and_finished_book(hass, setup_entry, freezer):
    lib = setup_entry.runtime_data
    first = lib.add(title="Erstes", status="reading", pages=300)
    lib.set_page(first, 20)
    freezer.tick(timedelta(minutes=1))
    second = lib.add(title="Zweites", status="want_to_read", pages=300)
    assert lib.current_book is first
    lib.set_status(second, "reading")
    assert lib.current_book is second

    freezer.tick(timedelta(minutes=1))
    lib.set_page(second, 300)  # letzte Seite: gelesen, also nicht mehr aktuell
    assert lib.current_book is first


async def test_page_time_is_stored_and_old_data_loads(hass, setup_entry, hass_storage):
    lib = setup_entry.runtime_data
    book = lib.add(title="Buch", status="reading", pages=300)
    lib.set_page(book, 20)
    await lib.async_flush()

    reloaded = BookLibrary(hass, setup_entry.entry_id)
    await reloaded.async_load()
    assert reloaded.get(book.id).page_updated == book.page_updated is not None

    # Daten von vor dieser Version kennen das Feld nicht
    for raw in hass_storage[f"books.{setup_entry.entry_id}"]["data"]["books"]:
        raw.pop("page_updated")
    old = BookLibrary(hass, setup_entry.entry_id)
    await old.async_load()
    assert old.current_book.id == book.id
