"""Version 0.10.0: keine To-do-Listen mehr."""

from homeassistant.helpers import entity_registry as er

from custom_components.books.const import DOMAIN


async def test_no_todo_entities(hass, setup_entry):
    assert hass.states.async_entity_ids("todo") == []
    assert len(hass.states.async_entity_ids("sensor")) == 4


async def test_old_todo_entities_are_removed_and_books_stay(hass, setup_entry):
    lib = setup_entry.runtime_data
    book = lib.add(title="Bleibt", status="reading", pages=300)
    lib.set_page(book, 42)
    registry = er.async_get(hass)
    # Stand vor 0.10.0 nachstellen, dazu eine fremde To-do-Liste
    for status in ("wishlist", "want_to_read", "reading", "read", "abandoned"):
        registry.async_get_or_create(
            "todo", DOMAIN, f"{setup_entry.entry_id}_{status}", config_entry=setup_entry
        )
    other = registry.async_get_or_create("todo", "local_todo", "einkauf")

    assert await hass.config_entries.async_reload(setup_entry.entry_id)
    await hass.async_block_till_done()

    entries = er.async_entries_for_config_entry(registry, setup_entry.entry_id)
    assert {entry.domain for entry in entries} == {"sensor"}
    assert registry.async_get(other.entity_id) is not None
    assert setup_entry.runtime_data.get(book.id).as_dict() == book.as_dict()
