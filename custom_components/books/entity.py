"""Gemeinsame Basis für alle Bücher-Entitäten."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, SIGNAL_UPDATED
from .library import BookLibrary


class BooksEntity(Entity):
    """Basisklasse: ein Gerät „Bücher“, Aktualisierung bei jeder Änderung."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, library: BookLibrary, key: str) -> None:
        """Initialisieren."""
        self.library = library
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_added_to_hass(self) -> None:
        """Auf Änderungen der Bibliothek hören."""
        await super().async_added_to_hass()
        self._update_from_library()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATED, self._handle_update)
        )

    @callback
    def _handle_update(self) -> None:
        self._update_from_library()
        self.async_write_ha_state()

    @callback
    def _update_from_library(self) -> None:
        """In Unterklassen überschreiben."""
