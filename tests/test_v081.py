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
    covers._MISSING.clear()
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
    covers._MISSING.clear()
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
    covers._MISSING.clear()
    client = await hass_client_no_auth()
    assert (await client.get("/api/books_cover/evil..path")).status == 404
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9780000000002"), status=404)
    aioclient_mock.get(OPEN_LIBRARY_ISBN_COVER_URL.format(isbn="9780000000002"), status=404)
    assert (await client.get("/api/books_cover/9780000000002")).status == 404


def test_stored_dnb_cover_is_served_locally():
    book = Book(id="1", title="Momo", status="want_to_read",
                cover_url="https://portal.dnb.de/opac/mvb/cover?isbn=9783522202602")
    assert book.as_json()["cover_url"] == "/api/books_cover/9783522202602?v=2"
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


MARC = """<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><records><record><recordData>
<record xmlns="http://www.loc.gov/MARC21/slim"><datafield tag="300" ind1=" " ind2=" ">
<subfield code="a">Online-Ressource, 432 Seiten</subfield></datafield></record>
</recordData></record></records></searchRetrieveResponse>"""


async def test_pages_come_from_dnb_catalog_by_isbn(hass, aioclient_mock):
    from custom_components.books.const import DNB_SRU_URL

    aioclient_mock.get(DNB_SRU_URL, text=MARC)
    assert await async_find_pages(hass, "978-3-423-45071-3", "Other Mommy", "Josh Malerman") == 432
    sent = [c[1].query for c in aioclient_mock.mock_calls]
    assert sent[0]["query"] == "isbn=9783423450713"
    assert sent[0]["recordSchema"] == "MARC21-xml"
    assert len(sent) == 1  # DNB genügt, keine weiteren Quellen nötig


def test_marc_extent_variants():
    from custom_components.books.search import _parse_marc_pages

    def doc(text):
        return MARC.replace("Online-Ressource, 432 Seiten", text)

    assert _parse_marc_pages(doc("286 Seiten")) == 286
    assert _parse_marc_pages(doc("XII, 301 S.")) == 301
    assert _parse_marc_pages(doc("1 CD")) is None
    assert _parse_marc_pages(doc("26 ungezählte Seiten")) is None  # unter 20 + ungezählt: kein Roman
    assert _parse_marc_pages("kaputt") is None


async def test_cover_uses_honest_user_agent_and_rejects_bot_page(hass, setup_entry, hass_client_no_auth, aioclient_mock):
    covers._CACHE.clear()
    covers._MISSING.clear()
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9783423450713"),
                       headers={"Content-Type": "text/html"}, content=b"<html>Making sure you're not a bot</html>" * 50)
    aioclient_mock.get(OPEN_LIBRARY_ISBN_COVER_URL.format(isbn="9783423450713"), status=404)
    client = await hass_client_no_auth()
    assert (await client.get("/api/books_cover/9783423450713")).status == 404
    ua = [c[3]["User-Agent"] for c in aioclient_mock.mock_calls if "dnb.de" in str(c[1])]
    assert ua and all("Mozilla" not in u for u in ua)
    # „kein Cover“ wird nur kurz gemerkt
    assert covers._MISSING["9783423450713"] > 0
    covers._MISSING.clear()
    aioclient_mock.clear_requests()
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9783423450713"),
                       headers={"Content-Type": "image/jpeg"}, content=IMG)
    assert (await client.get("/api/books_cover/9783423450713")).status == 200


async def test_dates_set_and_validated(hass, setup_entry):
    from homeassistant.exceptions import ServiceValidationError
    import pytest
    from custom_components.books.const import DOMAIN

    lib = setup_entry.runtime_data
    book = lib.add(title="Momo", status="want_to_read")
    # Direkt auf „Gelesen“: Beginn bleibt unbekannt, nicht = Ende
    lib.set_status(book, "read")
    assert book.started is None and book.finished is not None
    await hass.services.async_call(
        DOMAIN, "set_dates", {"book": "Momo", "started": "2026-12-01", "finished": "2026-12-10"}, blocking=True
    )
    assert book.started.startswith("2026-12-01") or book.started.startswith("2026-12-01T")  # mittags
    assert book.finished[:10] in ("2026-12-10",)
    with pytest.raises(ServiceValidationError):  # Beginn nach Ende
        lib.set_dates(book, started="2026-12-11")
    with pytest.raises(ServiceValidationError):  # Zukunft
        lib.set_dates(book, finished="2999-01-01")
    with pytest.raises(ServiceValidationError):  # Quatsch
        lib.set_dates(book, started="gestern")
    lib.set_dates(book, finished="")  # „Beendet am“ darf leer bleiben (seit 0.9.0)
    assert book.status == "read" and book.finished is None
    lib.set_dates(book, finished="2026-12-10")
    lib.set_dates(book, started="")  # Beginn darf leer sein
    assert book.started is None
    other = lib.add(title="Neu", status="reading")
    with pytest.raises(ServiceValidationError):  # Ende nur bei gelesenen Büchern
        lib.set_dates(other, finished="2026-12-10")


async def test_ws_update_dates_after_status(hass, setup_entry, hass_ws_client):
    lib = setup_entry.runtime_data
    book = lib.add(title="Momo", status="reading")
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/update", "book_id": book.id,
                        "status": "read", "started": "2026-11-01", "finished": "2026-11-20"})
    res = await ws.receive_json()
    assert res["success"], res
    assert res["result"]["book"]["started"][:7] == "2026-11"
    assert res["result"]["book"]["finished"][:7] == "2026-11"  # Datum gewinnt gegen „jetzt“
    await ws.send_json({"id": 2, "type": "books/update", "book_id": book.id, "started": "2999-01-01"})
    assert not (await ws.receive_json())["success"]


class _FakeContent:
    def __init__(self, parts):
        self._parts = parts

    async def iter_chunked(self, _size):
        for part in self._parts:
            yield part

    async def read(self, n=-1):  # wie aiohttp: liefert nur das, was gerade gepuffert ist
        return self._parts[0][:n]


class _FakeResp:
    def __init__(self, parts, length=None, status=200, ctype="image/jpeg"):
        self.status = status
        self.content_type = ctype
        self.headers = {"Content-Length": str(length)} if length is not None else {}
        self.content = _FakeContent(parts)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _FakeSession:
    def __init__(self, resp):
        self._resp = resp

    def get(self, *args, **kwargs):
        return self._resp


async def test_cover_is_read_completely_in_chunks(hass, monkeypatch):
    """Regression 0.8.1/0.8.2: content.read(n) lieferte nur das erste Stück (Bild abgeschnitten)."""
    image = bytes(range(256)) * 140  # 35,8 KB
    parts = [image[i : i + 3693] for i in range(0, len(image), 3693)]
    assert len(parts) > 5
    monkeypatch.setattr(covers, "async_get_clientsession", lambda _h: _FakeSession(_FakeResp(parts, len(image))))
    data, ctype = await covers._download(hass, "https://example.test/c.jpg")
    assert data == image and ctype == "image/jpeg"


async def test_truncated_cover_is_rejected(hass, monkeypatch):
    image = b"x" * 5000
    monkeypatch.setattr(covers, "async_get_clientsession", lambda _h: _FakeSession(_FakeResp([image[:1000]], len(image))))
    assert await covers._download(hass, "https://example.test/c.jpg") is None


async def test_oversized_cover_is_rejected(hass, monkeypatch):
    monkeypatch.setattr(
        covers, "async_get_clientsession",
        lambda _h: _FakeSession(_FakeResp([b"x" * 100000] * 30)),  # ohne Content-Length, > 2 MB
    )
    assert await covers._download(hass, "https://example.test/c.jpg") is None


async def test_cover_view_cache_is_one_week(hass, setup_entry, hass_client_no_auth, aioclient_mock):
    covers._CACHE.clear()
    covers._MISSING.clear()
    aioclient_mock.get(DNB_COVER_URL.format(isbn="9783423450713"),
                       headers={"Content-Type": "image/jpeg", "Content-Length": str(len(IMG))}, content=IMG)
    client = await hass_client_no_auth()
    resp = await client.get("/api/books_cover/9783423450713?v=2")  # Versionsangabe wird ignoriert
    assert resp.status == 200 and await resp.read() == IMG
    assert "max-age=604800" in resp.headers["Cache-Control"]


def test_stored_backend_cover_gets_version():
    old = Book(id="1", title="Momo", status="want_to_read", cover_url="/api/books_cover/9783522202602")
    assert old.as_json()["cover_url"] == "/api/books_cover/9783522202602?v=2"
    new = Book(id="2", title="Momo", status="want_to_read", cover_url="/api/books_cover/9783522202602?v=2")
    assert new.as_json()["cover_url"] == "/api/books_cover/9783522202602?v=2"
    ext = Book(id="3", title="Momo", status="want_to_read", cover_url="https://example.org/a.jpg")
    assert ext.as_json()["cover_url"] == "https://example.org/a.jpg"
