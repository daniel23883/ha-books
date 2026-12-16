"""Version 0.8.1: Cover über das Backend, Seitenzahl aus anderen Quellen."""

from custom_components.books import covers
from custom_components.books.const import (
    DNB_COVER_URL,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_ISBN_COVER_URL,
    OPEN_LIBRARY_SEARCH_URL,
)
from custom_components.books.library import Book
from custom_components.books.search import async_find_pages

IMG = b"\xff\xd8" + b"x" * 1500


async def test_cover_view_serves_dnb_image(hass, setup_entry, hass_client_no_auth, aioclient_mock):
    covers._CACHE.clear()
    aioclient_mock.get(
        DNB_COVER_URL.format(isbn="9783423450713"),
        headers={"Content-Type": "image/jpeg"}, content=IMG,
    )
    client = await hass_client_no_auth()  # ohne Anmeldung, wie ein <img>
    resp = await client.get("/api/books_cover/9783423450713")
    assert resp.status == 200
    assert resp.headers["Content-Type"] == "image/jpeg"
    assert "max-age" in resp.headers["Cache-Control"]
    assert await resp.read() == IMG


async def test_cover_view_falls_back_to_open_library(hass, setup_entry, hass_client_no_auth, aioclient_mock):
    covers._CACHE.clear()
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9783423450713"), status=404)
    aioclient_mock.get(
        OPEN_LIBRARY_ISBN_COVER_URL.format(isbn="9783423450713"),
        headers={"Content-Type": "image/jpeg"}, content=IMG,
    )
    client = await hass_client_no_auth()
    resp = await client.get("/api/books_cover/9783423450713")
    assert resp.status == 200 and await resp.read() == IMG


async def test_cover_view_rejects_bad_isbn_and_missing(hass, setup_entry, hass_client_no_auth, aioclient_mock):
    covers._CACHE.clear()
    client = await hass_client_no_auth()
    assert (await client.get("/api/books_cover/evil..path")).status == 404
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9780000000002"), status=404)
    aioclient_mock.get(OPEN_LIBRARY_ISBN_COVER_URL.format(isbn="9780000000002"), status=404)
    assert (await client.get("/api/books_cover/9780000000002")).status == 404


def test_stored_dnb_cover_is_served_locally():
    book = Book(id="1", title="Momo", status="want_to_read",
                cover_url="https://portal.dnb.de/opac/mvb/cover?isbn=9783522202602")
    assert book.as_json()["cover_url"] == "/api/books_cover/9783522202602"
    assert book.as_dict()["cover_url"].startswith("https://portal.dnb.de")  # gespeichert bleibt es


async def test_pages_from_isbn_then_title(hass, aioclient_mock):
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [{"volumeInfo": {"title": "Other Mommy", "language": "de", "pageCount": 336}}]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    assert await async_find_pages(hass, "9783423450713", "Other Mommy", "Josh Malerman") == 336


async def test_pages_none_when_unknown(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, json={})
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    assert await async_find_pages(hass, None, "Unbekannt", None) is None


async def test_add_fills_missing_pages(hass, setup_entry, aioclient_mock):
    """DNB-Treffer ohne Seitenzahl: beim Hinzufügen kommt sie aus einer anderen Quelle."""
    from custom_components.books.const import DOMAIN

    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [{"volumeInfo": {"title": "Other Mommy", "language": "de", "pageCount": 336}}]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    res = await hass.services.async_call(
        DOMAIN, "add_book",
        {"title": "Other Mommy", "author": "Josh Malerman", "isbn": "9783423450713"},
        blocking=True, return_response=True,
    )
    assert res["book"]["pages"] == 336
