"""Lokale Bücherverwaltung, gespeichert im Home-Assistant-Store."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time
import re
from typing import Any
from uuid import uuid4

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    COVER_VIEW_URL,
    DOMAIN,
    FORMAT_AUDIOBOOK,
    FORMAT_PAPER,
    FORMATS,
    SIGNAL_UPDATED,
    STATUS_ABANDONED,
    STATUS_READ,
    STATUS_READING,
    STATUSES,
    STORAGE_KEY,
    STORAGE_VERSION,
)

_SAVE_DELAY = 1


@dataclass
class Book:
    """Ein Buch in der Bibliothek."""

    id: str
    title: str
    status: str
    author: str | None = None
    isbn: str | None = None
    pages: int | None = None
    cover_url: str | None = None
    current_page: int = 0
    rating: int | None = None
    added: str = field(default_factory=lambda: dt_util.utcnow().isoformat())
    started: str | None = None
    finished: str | None = None
    status_changed: str | None = None
    notes: str = ""
    format: str = FORMAT_PAPER
    duration_minutes: int | None = None
    page_updated: str | None = None

    @property
    def total(self) -> int | None:
        """Gesamtumfang: Seiten, bei Hörbüchern die Dauer in Minuten."""
        return self.duration_minutes if self.format == FORMAT_AUDIOBOOK else self.pages

    @property
    def progress(self) -> float | None:
        """Lesefortschritt in Prozent."""
        if self.status == STATUS_READ:
            return 100.0
        if not self.total:
            return None
        return round(min(self.current_page, self.total) / self.total * 100, 1)

    @property
    def minutes_listened(self) -> int:
        """Gehörte Minuten (nur Hörbücher)."""
        if self.format != FORMAT_AUDIOBOOK:
            return 0
        if self.status == STATUS_READ:
            return self.duration_minutes or self.current_page
        return self.current_page

    @property
    def pages_read(self) -> int:
        """Gelesene Seiten dieses Buchs (Hörbücher haben keine Seiten)."""
        if self.format == FORMAT_AUDIOBOOK:
            return 0
        if self.status == STATUS_READ:
            return self.pages or self.current_page
        return self.current_page

    def as_dict(self) -> dict[str, Any]:
        """Für Service-Antworten und Speicher."""
        return asdict(self)

    @property
    def cover_display(self) -> str | None:
        """Cover-Adresse zum Anzeigen: DNB-Cover laufen über das Backend.

        Adressen des Backends bekommen ?v=2, damit Browser die abgeschnittenen Bilder
        aus 0.8.1/0.8.2 nicht mehr aus ihrem Zwischenspeicher holen.
        """
        url = self.cover_url or ""
        match = _DNB_COVER.match(url)
        if match:
            return COVER_VIEW_URL.format(isbn=match.group(1))
        if url.startswith("/api/books_cover/") and "?" not in url:
            return f"{url}?v=2"
        return self.cover_url

    def as_json(self) -> dict[str, Any]:
        """Für das Panel, mit berechnetem Fortschritt."""
        return {**asdict(self), "progress": self.progress, "cover_url": self.cover_display}

def _local_date(iso: str) -> date:
    return dt_util.as_local(datetime.fromisoformat(iso)).date()


def _date_to_iso(value: str) -> str | None:
    """Datumstext in einen Zeitstempel mittags (Ortszeit) umwandeln. "" = löschen."""
    if not value:
        return None
    parsed = dt_util.parse_date(value[:10])
    if parsed is None:
        raise ServiceValidationError(f"Ungültiges Datum: {value}")
    if parsed > dt_util.now().date():
        raise ServiceValidationError("Das Datum darf nicht in der Zukunft liegen.")
    noon = datetime.combine(parsed, time(12, 0), tzinfo=dt_util.DEFAULT_TIME_ZONE)
    return dt_util.as_utc(noon).isoformat()


_DNB_COVER = re.compile(r"^https://portal\.dnb\.de/opac/mvb/cover\?isbn=(\d{13}|\d{9}[\dXx])$")


def normalize_isbn(value: str) -> str:
    """Bindestriche und Leerzeichen aus einer ISBN entfernen."""
    return re.sub(r"[^0-9Xx]", "", value).upper()


def looks_like_isbn(value: str) -> bool:
    """Prüfen, ob ein Text eine ISBN-10 oder ISBN-13 ist."""
    return len(normalize_isbn(value)) in (10, 13) and not re.search(
        r"[^0-9Xx\-\s]", value.strip()
    )


class BookLibrary:
    """Hält alle Bücher und speichert sie lokal."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialisieren."""
        self.hass = hass
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{STORAGE_KEY}.{entry_id}"
        )
        self._books: dict[str, Book] = {}
        self.google_api_key: str | None = None

    async def async_load(self) -> None:
        """Bücher aus dem Speicher laden."""
        data = await self._store.async_load() or {}
        known = set(Book.__dataclass_fields__)
        self._books = {
            raw["id"]: Book(**{k: v for k, v in raw.items() if k in known})
            for raw in data.get("books", [])
        }
        # Älterer Stand: Hörbücher hatten die Dauer in "pages".
        for book in self._books.values():
            if book.format == FORMAT_AUDIOBOOK and book.pages and not book.duration_minutes:
                book.duration_minutes, book.pages = book.pages, None

    @callback
    def _changed(self) -> None:
        self._store.async_delay_save(self._data_to_save, _SAVE_DELAY)
        async_dispatcher_send(self.hass, SIGNAL_UPDATED)

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        return {"books": [book.as_dict() for book in self._books.values()]}

    async def async_flush(self) -> None:
        """Ausstehende Änderungen sofort speichern."""
        await self._store.async_save(self._data_to_save())

    @property
    def books(self) -> list[Book]:
        """Alle Bücher in Einfügereihenfolge."""
        return list(self._books.values())

    def by_status(self, status: str) -> list[Book]:
        """Bücher mit einem bestimmten Status."""
        return [book for book in self._books.values() if book.status == status]

    def get(self, book_id: str) -> Book | None:
        """Buch per ID."""
        return self._books.get(book_id)

    def find(self, query: str) -> Book:
        """Buch per ID, ISBN oder Titel finden."""
        query = query.strip()
        if query in self._books:
            return self._books[query]
        if looks_like_isbn(query):
            isbn = normalize_isbn(query)
            for book in self._books.values():
                if book.isbn and normalize_isbn(book.isbn) == isbn:
                    return book
        lowered = query.casefold()
        exact = [b for b in self._books.values() if b.title.casefold() == lowered]
        if len(exact) == 1:
            return exact[0]
        partial = [b for b in self._books.values() if lowered in b.title.casefold()]
        if len(partial) == 1:
            return partial[0]
        if exact or partial:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="book_ambiguous",
                translation_placeholders={"query": query},
            )
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="book_not_found",
            translation_placeholders={"query": query},
        )

    @callback
    def add(
        self,
        *,
        title: str,
        status: str,
        author: str | None = None,
        isbn: str | None = None,
        pages: int | None = None,
        cover_url: str | None = None,
        format: str = FORMAT_PAPER,  # noqa: A002
        duration_minutes: int | None = None,
    ) -> Book:
        """Ein Buch hinzufügen."""
        if isbn:
            isbn = normalize_isbn(isbn)
            for book in self._books.values():
                if book.isbn == isbn:
                    raise ServiceValidationError(
                        translation_domain=DOMAIN,
                        translation_key="book_exists",
                        translation_placeholders={"title": book.title},
                    )
        if format not in FORMATS:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_format"
            )
        book = Book(
            id=uuid4().hex,
            title=title,
            status=status,
            author=author,
            isbn=isbn,
            pages=pages,
            cover_url=cover_url,
            format=format,
            duration_minutes=duration_minutes or None,
        )
        self._apply_status(book, status, initial=True)
        self._books[book.id] = book
        self._changed()
        return book

    @callback
    def remove(self, book_ids: list[str]) -> None:
        """Bücher löschen."""
        for book_id in book_ids:
            self._books.pop(book_id, None)
        self._changed()

    @callback
    def set_status(self, book: Book, status: str) -> None:
        """Status ändern (Buch in andere Liste verschieben)."""
        if status not in STATUSES:
            raise ServiceValidationError(f"Unbekannter Status: {status}")
        self._apply_status(book, status)
        self._changed()

    @callback
    def set_page(self, book: Book, page: int) -> None:
        """Aktuelle Seite eintragen."""
        if page < 0:
            raise ServiceValidationError("Die Seite darf nicht negativ sein.")
        if book.total and page > book.total:
            page = book.total
        book.current_page = page
        book.page_updated = dt_util.utcnow().isoformat()
        # „Abgebrochen“ bleibt, auch wenn die Seite geändert wird.
        if book.status not in (STATUS_READING, STATUS_READ, STATUS_ABANDONED) and page > 0:
            self._apply_status(book, STATUS_READING)
        if book.total and page >= book.total and book.status != STATUS_ABANDONED:
            self._apply_status(book, STATUS_READ)
        self._changed()

    @callback
    def set_format(self, book: Book, format: str) -> None:  # noqa: A002
        """Papierbuch, E-Book oder Hörbuch."""
        if format not in FORMATS:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_format"
            )
        book.format = format
        self._changed()

    @callback
    def rate(self, book: Book, rating: int | None) -> None:
        """Bewertung 1 bis 5 Sterne setzen (None entfernt sie)."""
        if rating is not None and not 1 <= rating <= 5:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_rating"
            )
        book.rating = rating
        self._changed()

    @callback
    def update(
        self,
        book: Book,
        *,
        title: str | None = None,
        author: str | None = None,
        pages: int | None = None,
        notes: str | None = None,
        duration_minutes: int | None = None,
        cover_url: str | None = None,
    ) -> None:
        """Titel, Autor, Seitenzahl, Dauer, Cover-Link oder Notizen ändern.

        Bei pages, duration_minutes und cover_url löscht 0 bzw. "" den Wert.
        """
        if title:
            book.title = title
        if author is not None:
            book.author = author or None
        if pages is not None:
            book.pages = pages or None
            if book.pages and book.current_page > book.pages:
                book.current_page = book.pages
        if duration_minutes is not None:
            book.duration_minutes = duration_minutes or None
            if book.duration_minutes and book.format == FORMAT_AUDIOBOOK:
                book.current_page = min(book.current_page, book.duration_minutes)
        if cover_url is not None:
            book.cover_url = cover_url or None
        if notes is not None:
            book.notes = notes
        self._changed()

    @callback
    def set_dates(
        self,
        book: Book,
        *,
        started: str | None = None,
        finished: str | None = None,
    ) -> None:
        """„Begonnen am“ und „Beendet am“ setzen. None = unverändert, "" = löschen.

        Erwartet Datumstexte wie 2026-12-16 und speichert mittags (Ortszeit), damit die
        Zeitzone das Datum nicht verschiebt.
        """
        new_started = book.started if started is None else _date_to_iso(started)
        new_finished = book.finished if finished is None else _date_to_iso(finished)
        if finished and book.status != STATUS_READ:
            raise ServiceValidationError(
                "„Beendet am“ gibt es nur bei gelesenen Büchern."
            )
        if new_started and new_finished and _local_date(new_started) > _local_date(
            new_finished
        ):
            raise ServiceValidationError(
                "„Begonnen am“ darf nicht nach „Beendet am“ liegen."
            )
        book.started = new_started
        book.finished = new_finished
        self._changed()

    def _apply_status(self, book: Book, status: str, initial: bool = False) -> None:
        now = dt_util.utcnow().isoformat()
        if not initial and book.status == status:
            return
        book.status = status
        book.status_changed = now
        if status == STATUS_READING and not book.started:
            book.started = now
        if status == STATUS_READ:
            book.finished = now
            # Ohne vorheriges „Lese gerade“ bleibt der Beginn unbekannt (statt = Ende).
            if book.total:
                book.current_page = book.total
        elif book.finished and status != STATUS_READ:
            book.finished = None

    # Statistik -------------------------------------------------------

    def finished_in_year(self, year: int) -> list[Book]:
        """Bücher, die in einem Jahr beendet wurden (lokale Zeit)."""
        result = []
        for book in self.by_status(STATUS_READ):
            if not book.finished:
                continue
            finished = dt_util.as_local(datetime.fromisoformat(book.finished))
            if finished.year == year:
                result.append(book)
        return result

    @property
    def current_book(self) -> Book | None:
        """Das Buch in „Lese gerade“, bei dem zuletzt etwas passiert ist.

        Es zählt die letzte Seiteneingabe oder der Wechsel nach „Lese gerade“, je nachdem,
        was später war. So steht auch ein frisch begonnenes Buch ohne Seite oben.
        """
        reading = self.by_status(STATUS_READING)
        if not reading:
            return None
        return max(
            reading,
            key=lambda b: max(b.page_updated or "", b.status_changed or b.added),
        )

    @property
    def pages_total(self) -> int:
        """Alle gelesenen Seiten (fertige Bücher plus Fortschritt)."""
        return sum(book.pages_read for book in self._books.values())


def get_library(hass: HomeAssistant) -> BookLibrary:
    """Die Bibliothek der geladenen Integration."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            return entry.runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="not_loaded"
    )
