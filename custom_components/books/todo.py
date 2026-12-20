"""Die vier Leselisten als To-do-Listen."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BooksConfigEntry, async_add_book
from .const import (
    CHECK_TRANSITIONS,
    DOMAIN,
    FORMAT_AUDIOBOOK,
    FORMAT_EBOOK,
    STATUS_READ,
    STATUS_WANT,
    STATUS_WISHLIST,
    STATUSES,
    UNCHECK_TRANSITION,
)
from .entity import BooksEntity
from .library import Book, BookLibrary, looks_like_isbn
from .search import normalize_text

async def async_setup_entry(
    hass: HomeAssistant,
    entry: BooksConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """To-do-Listen anlegen."""
    async_add_entities(
        BookListEntity(entry, entry.runtime_data, status) for status in STATUSES
    )


def describe(book: Book) -> str:
    """Kurzbeschreibung für die Listenansicht."""
    parts: list[str] = []
    audio = book.format == FORMAT_AUDIOBOOK
    if book.author:
        parts.append(book.author)
    if audio:
        parts.append("Hörbuch")
    elif book.format == FORMAT_EBOOK:
        parts.append("E-Book")
    total = book.total
    if audio:
        def hm(minutes: int) -> str:
            return f"{minutes // 60} h {minutes % 60:02d} min"

        if total and (book.status == STATUS_READ or not book.current_page):
            parts.append(hm(total))
        elif total:
            parts.append(
                f"{hm(book.current_page)} von {hm(total)} ({book.progress:.0f} %)"
            )
        elif book.current_page:
            parts.append(hm(book.current_page))
    elif total:
        if book.status == STATUS_READ or not book.current_page:
            parts.append(f"{total} Seiten")
        else:
            parts.append(
                f"Seite {book.current_page} von {total} ({book.progress:.0f} %)"
            )
    elif book.current_page:
        parts.append(f"Seite {book.current_page}")
    if book.rating:
        parts.append("★" * book.rating + "☆" * (5 - book.rating))
    return " · ".join(parts)


class BookListEntity(BooksEntity, TodoListEntity):
    """Eine Leseliste („Wunschliste“, „Ungelesen“, „Lese gerade“, „Gelesen“, „Abgebrochen“)."""

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(
        self, entry: BooksConfigEntry, library: BookLibrary, status: str
    ) -> None:
        """Initialisieren."""
        super().__init__(entry, library, status)
        self.status = status

    def _ordered(self, books: list[Book]) -> list[Book]:
        """Wunschliste und Ungelesen alphabetisch, die übrigen Listen nach Datum absteigend."""
        if self.status in (STATUS_WISHLIST, STATUS_WANT):
            return sorted(books, key=lambda b: (normalize_text(b.title), b.id))
        if self.status == STATUS_READ:
            key = lambda b: b.finished or ""  # noqa: E731
        else:
            key = lambda b: b.status_changed or b.added or ""  # noqa: E731
        return sorted(books, key=key, reverse=True)

    @callback
    def _update_from_library(self) -> None:
        done = self.status == STATUS_READ
        self._attr_todo_items = [
            TodoItem(
                uid=book.id,
                summary=book.title,
                description=describe(book) or None,
                status=TodoItemStatus.COMPLETED if done else TodoItemStatus.NEEDS_ACTION,
            )
            for book in self._ordered(self.library.by_status(self.status))
        ]

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Neues Buch: der Text ist eine ISBN oder ein Titel."""
        text = (item.summary or "").strip()
        if not text:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="empty_title"
            )
        status = self.status
        if item.status == TodoItemStatus.COMPLETED and status in CHECK_TRANSITIONS:
            status = CHECK_TRANSITIONS[status]
        if looks_like_isbn(text):
            await async_add_book(self.hass, self.library, isbn=text, status=status)
        else:
            await async_add_book(self.hass, self.library, title=text, status=status)

    async def async_update_todo_item(self, item: TodoItem) -> None:
        """Abhaken verschiebt das Buch, ein neuer Text benennt es um."""
        book = self.library.get(item.uid or "")
        if book is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="book_not_found",
                translation_placeholders={"query": item.uid or ""},
            )
        if item.summary and item.summary != book.title:
            self.library.update(book, title=item.summary)

        if item.status == TodoItemStatus.COMPLETED and self.status in CHECK_TRANSITIONS:
            self.library.set_status(book, CHECK_TRANSITIONS[self.status])
        elif item.status == TodoItemStatus.NEEDS_ACTION and self.status == STATUS_READ:
            self.library.set_status(book, UNCHECK_TRANSITION)

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        """Bücher löschen."""
        self.library.remove(uids)
