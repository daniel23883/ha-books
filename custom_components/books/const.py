"""Konstanten für die Bücher-Integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "books"

STORAGE_KEY: Final = "books"
STORAGE_VERSION: Final = 1

STATUS_WISHLIST: Final = "wishlist"  # noch nicht im Besitz, zählt nicht in die Statistik
STATUS_WANT: Final = "want_to_read"  # „Ungelesen“ / „Ungehört“
STATUS_READING: Final = "reading"
STATUS_READ: Final = "read"
STATUS_ABANDONED: Final = "abandoned"

STATUSES: Final = (STATUS_WISHLIST, STATUS_WANT, STATUS_READING, STATUS_READ, STATUS_ABANDONED)

FORMAT_PAPER: Final = "paper"
FORMAT_EBOOK: Final = "ebook"
FORMAT_AUDIOBOOK: Final = "audiobook"
FORMATS: Final = (FORMAT_PAPER, FORMAT_EBOOK, FORMAT_AUDIOBOOK)

# Wohin ein Buch wandert, wenn es in einer Liste abgehakt wird.
CHECK_TRANSITIONS: Final = {
    STATUS_WISHLIST: STATUS_WANT,
    STATUS_WANT: STATUS_READING,
    STATUS_READING: STATUS_READ,
    STATUS_ABANDONED: STATUS_READING,
}
# Wohin ein Buch wandert, wenn der Haken in "Gelesen" entfernt wird.
UNCHECK_TRANSITION: Final = STATUS_READING

ATTR_BOOK: Final = "book"
ATTR_ISBN: Final = "isbn"
ATTR_TITLE: Final = "title"
ATTR_AUTHOR: Final = "author"
ATTR_PAGES: Final = "pages"
ATTR_STATUS: Final = "status"
ATTR_PAGE: Final = "page"
ATTR_RATING: Final = "rating"
ATTR_LOOKUP: Final = "lookup"
ATTR_FORMAT: Final = "format"
ATTR_DURATION: Final = "duration_minutes"

SERVICE_ADD_BOOK: Final = "add_book"
SERVICE_SET_STATUS: Final = "set_status"
SERVICE_SET_PAGE: Final = "set_page"
SERVICE_SET_DATES: Final = "set_dates"
ATTR_STARTED: Final = "started"
ATTR_FINISHED: Final = "finished"
SERVICE_RATE: Final = "rate"
SERVICE_SET_FORMAT: Final = "set_format"

SIGNAL_UPDATED: Final = f"{DOMAIN}_updated"

GOOGLE_BOOKS_URL: Final = "https://www.googleapis.com/books/v1/volumes"
AUDIBLE_URL: Final = "https://api.audible.de/1.0/catalog/products"
DNB_SRU_URL: Final = "https://services.dnb.de/sru/dnb"
DNB_COVER_URL: Final = "https://portal.dnb.de/opac/mvb/cover?isbn={isbn}"
OPEN_LIBRARY_ISBN_COVER_URL: Final = "https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg?default=false"
# ?v=2: neue Adresse, damit Browser die abgeschnittenen Cover aus 0.8.1/0.8.2 verwerfen
COVER_VIEW_URL: Final = "/api/books_cover/{isbn}?v=2"
OPEN_LIBRARY_SEARCH_URL: Final = "https://openlibrary.org/search.json"
OPEN_LIBRARY_COVER_URL: Final = "https://covers.openlibrary.org/b/id/{cover_id}-L.jpg"
USER_AGENT: Final = "HomeAssistant-Books/0.9.0 (+https://www.home-assistant.io)"

CONF_GOOGLE_API_KEY: Final = "google_books_api_key"
