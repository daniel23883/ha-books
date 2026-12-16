"""Statistik- und Fortschrittssensoren."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from . import BooksConfigEntry
from .const import STATUS_READING
from .entity import BooksEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BooksConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    library = entry.runtime_data
    async_add_entities(
        [
            BooksThisYearSensor(entry, library, "books_this_year"),
            CurrentBookSensor(entry, library, "current_book"),
            ReadingProgressSensor(entry, library, "reading_progress"),
            PagesTotalSensor(entry, library, "pages_total"),
        ]
    )


def _book_attrs(book) -> dict[str, Any]:
    return {
        "book_id": book.id,
        "title": book.title,
        "author": book.author,
        "isbn": book.isbn,
        "page": book.current_page,
        "pages": book.pages,
        "duration_minutes": book.duration_minutes,
        "format": book.format,
        "progress": book.progress,
        "rating": book.rating,
        "cover_url": book.cover_display,
        "started": book.started,
    }


class BooksThisYearSensor(BooksEntity, SensorEntity):
    """Anzahl der in diesem Jahr gelesenen Bücher."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "Bücher"

    async def async_added_to_hass(self) -> None:
        """Zum Jahreswechsel neu berechnen."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_change(
                self.hass, self._midnight, hour=0, minute=0, second=1
            )
        )

    @callback
    def _midnight(self, _now) -> None:
        self._handle_update()

    @callback
    def _update_from_library(self) -> None:
        books = self.library.finished_in_year(dt_util.now().year)
        self._attr_native_value = len(books)
        self._attr_extra_state_attributes = {
            "titles": [book.title for book in books],
            "pages": sum(book.pages_read for book in books),
        }


class CurrentBookSensor(BooksEntity, SensorEntity):
    """Titel des Buchs, das gerade gelesen wird."""

    @callback
    def _update_from_library(self) -> None:
        book = self.library.current_book
        if book is None:
            self._attr_native_value = None
            self._attr_entity_picture = None
            self._attr_extra_state_attributes = {}
            return
        self._attr_native_value = book.title[:255]
        self._attr_entity_picture = book.cover_display
        self._attr_extra_state_attributes = _book_attrs(book)


class ReadingProgressSensor(BooksEntity, SensorEntity):
    """Lesefortschritt des aktuellen Buchs in Prozent."""

    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 0

    @callback
    def _update_from_library(self) -> None:
        book = self.library.current_book
        self._attr_native_value = book.progress if book else None
        self._attr_extra_state_attributes = {
            "title": book.title if book else None,
            "books": [
                _book_attrs(b) for b in self.library.by_status(STATUS_READING)
            ],
        }


class PagesTotalSensor(BooksEntity, SensorEntity):
    """Alle gelesenen Seiten."""

    _attr_state_class = SensorStateClass.TOTAL
    _attr_native_unit_of_measurement = "Seiten"

    @callback
    def _update_from_library(self) -> None:
        self._attr_native_value = self.library.pages_total
