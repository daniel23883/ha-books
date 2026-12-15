"""Tests der Buchsuche (Google Books plus Open Library)."""

import pytest

from custom_components.books.const import DNB_SRU_URL, GOOGLE_BOOKS_URL, OPEN_LIBRARY_SEARCH_URL
from custom_components.books.search import SearchError, async_search


def gb(title, authors=("Autor",), lang="de", pages=None, isbn=None, cover=None, year="2000"):
    vol = {"title": title, "authors": list(authors), "language": lang, "publishedDate": year}
    if pages:
        vol["pageCount"] = pages
    if isbn:
        vol["industryIdentifiers"] = [{"type": "ISBN_13", "identifier": isbn}]
    if cover:
        vol["imageLinks"] = {"thumbnail": cover}
    return {"volumeInfo": vol}


def ol(title, authors=("Autor",), languages=("ger",), pages=None, cover_i=None, isbn=None):
    doc = {"title": title, "author_name": list(authors), "language": list(languages)}
    if pages:
        doc["number_of_pages_median"] = pages
    if cover_i:
        doc["cover_i"] = cover_i
    if isbn:
        doc["isbn"] = [isbn]
    return doc


def queries(aioclient_mock, url):
    return [c[1].query for c in aioclient_mock.mock_calls if str(c[1]).startswith(url)]


async def test_german_editions_first(hass, aioclient_mock):
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [
            gb("The Hobbit", lang="en", pages=310, cover="http://x/a.jpg&edge=curl"),
            gb("Der Hobbit", lang="de", pages=300),
        ]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})

    results = await async_search(hass, "hobbit")

    assert [r.title for r in results] == ["Der Hobbit", "The Hobbit"]
    assert results[1].cover_url == "https://x/a.jpg"  # https, ohne Seitenknick
    g = queries(aioclient_mock, GOOGLE_BOOKS_URL)
    o = queries(aioclient_mock, OPEN_LIBRARY_SEARCH_URL)
    assert g[0]["langRestrict"] == "de"
    assert o[0]["language"] == "ger"
    # zu wenig deutsche Treffer: zusätzlich ohne Sprachfilter
    assert "langRestrict" not in g[1]
    assert "language" not in o[1]


async def test_all_languages_has_no_filter(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, json={"items": [gb("The Hobbit", lang="en")]})
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})

    await async_search(hass, "hobbit", language="all")

    assert len(queries(aioclient_mock, GOOGLE_BOOKS_URL)) == 1
    assert "langRestrict" not in queries(aioclient_mock, GOOGLE_BOOKS_URL)[0]
    assert "language" not in queries(aioclient_mock, OPEN_LIBRARY_SEARCH_URL)[0]


async def test_editions_and_sources_are_merged(hass, aioclient_mock):
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [
            gb("Momo", ("Michael Ende",), isbn="9783522202602"),
            gb("Momo: Roman", ("Michael Ende",), pages=304, isbn="9783522202600"),
            gb("Die unendliche Geschichte", ("Michael Ende",), pages=480),
            gb("Jim Knopf und Lukas der Lokomotivführer", ("Michael Ende",), pages=300),
        ]},
    )
    aioclient_mock.get(
        OPEN_LIBRARY_SEARCH_URL,
        json={"docs": [ol("Momo", ("Michael Ende",), cover_i=77, pages=300)]},
    )

    results = await async_search(hass, "momo ende")

    momo = [r for r in results if r.title.startswith("Momo")]
    assert len(momo) == 1
    assert momo[0].cover_url.endswith("/77-L.jpg")  # fehlendes Cover ergänzt
    assert momo[0].pages in (300, 304)
    assert results[0].title.startswith("Momo")  # beste Titelübereinstimmung vorn
    assert len(results) == 3  # Momo (zwei Ausgaben + Open Library) zählt einmal


async def test_umlauts_and_case_match(hass, aioclient_mock):
    aioclient_mock.get(
        GOOGLE_BOOKS_URL,
        json={"items": [
            gb("Irgendein Buch", ("Jemand",), pages=100),
            gb("Die Schöne und das Biest", ("Wer",), pages=200),
            gb("Ein drittes", ("X",)), gb("Ein viertes", ("Y",)),
        ]},
    )
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    results = await async_search(hass, "schoene und das biest")
    assert results[0].title == "Die Schöne und das Biest"


async def test_one_source_may_fail(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, status=429)
    aioclient_mock.get(
        OPEN_LIBRARY_SEARCH_URL,
        json={"docs": [ol("Tschick", ("Wolfgang Herrndorf",), pages=256)]},
    )
    results = await async_search(hass, "tschick")
    assert [r.title for r in results] == ["Tschick"]
    assert results[0].language == "de"


async def test_all_sources_failing_raises(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, status=500)
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, exc=TimeoutError())
    with pytest.raises(SearchError):
        await async_search(hass, "tschick")


async def test_isbn_search_and_api_key(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, json={"items": [gb("Der Hobbit", pages=300)]})
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})

    results = await async_search(hass, "978-3-423-71592-8", api_key="GEHEIM")

    g = queries(aioclient_mock, GOOGLE_BOOKS_URL)[0]
    assert g["q"] == "isbn:9783423715928"
    assert g["key"] == "GEHEIM"
    assert "langRestrict" not in g
    assert queries(aioclient_mock, OPEN_LIBRARY_SEARCH_URL)[0]["isbn"] == "9783423715928"
    assert results[0].isbn == "9783423715928"


async def test_empty_query(hass):
    assert await async_search(hass, "   ") == []


async def test_ws_search_failure_message(hass, setup_entry, hass_ws_client, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, status=500)
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, status=500)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "books/search", "query": "hobbit", "language": "all"})
    msg = await ws.receive_json()
    assert not msg["success"]
    assert msg["error"]["code"] == "search_failed"
    assert "nicht erreichbar" in msg["error"]["message"]


async def test_options_flow_sets_api_key(hass, setup_entry, aioclient_mock):
    result = await hass.config_entries.options.async_init(setup_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"google_books_api_key": " KEY123 "}
    )
    await hass.async_block_till_done()
    assert setup_entry.options["google_books_api_key"] == "KEY123"
    assert setup_entry.runtime_data.google_api_key == "KEY123"


DNB_XML = """<?xml version="1.0" encoding="UTF-8"?>
<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/"><records>
<record><recordData><dc xmlns="http://www.openarchives.org/OAI/2.0/oai_dc/"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Other Mommy : Thriller | Der perfekte Gruselroman / Josh Malerman</dc:title>
<dc:creator>Malerman, Josh [Verfasser]</dc:creator>
<dc:creator>Hofstetter, Urban [Übersetzer]</dc:creator>
<dc:date>2026</dc:date><dc:language>ger</dc:language>
<dc:identifier xsi:type="tel:ISBN">3-423-26481-0</dc:identifier>
</dc></recordData></record>
<record><recordData><dc xmlns="http://www.openarchives.org/OAI/2.0/oai_dc/"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Other Mommy</dc:title>
<dc:creator>Malerman, Josh [Verfasser]</dc:creator>
<dc:creator>Saxe, Pia-Rhona [Erzähler]</dc:creator>
<dc:date>2026</dc:date><dc:language>ger</dc:language>
<dc:identifier xsi:type="tel:ISBN">978-3-8449-4715-1</dc:identifier>
</dc></recordData></record>
<record><recordData><dc xmlns="http://www.openarchives.org/OAI/2.0/oai_dc/"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Aufsatz ohne ISBN</dc:title><dc:language>ger</dc:language>
</dc></recordData></record>
</records></searchRetrieveResponse>"""


async def test_dnb_finds_german_title(hass, aioclient_mock):
    """„Other Mommy“ kommt nur von der DNB: Autor ohne Übersetzer, ISBN-13, Papierbuch zuerst."""
    aioclient_mock.get(GOOGLE_BOOKS_URL, json={})
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    aioclient_mock.get(DNB_SRU_URL, text=DNB_XML)
    aioclient_mock.get("https://portal.dnb.de/opac/mvb/cover", status=404)
    results = await async_search(hass, "other mommy malerman")
    assert len(results) == 1  # Hörbuch-Eintrag wird mit dem Buch zusammengeführt
    book = results[0]
    assert book.title == "Other Mommy : Thriller"
    assert book.author == "Josh Malerman"
    assert book.isbn == "9783423264815"
    assert book.language == "de" and book.year == 2026
    sent = [q["query"] for q in queries(aioclient_mock, DNB_SRU_URL)]
    assert any("tit=other" in q and "spr=ger" in q for q in sent)
    assert any("woe=malerman" in q for q in sent)


async def test_dnb_isbn_query_and_failure_is_tolerated(hass, aioclient_mock):
    aioclient_mock.get(GOOGLE_BOOKS_URL, json={"items": [gb("Der Hobbit", isbn="9783608960358")]})
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json={"docs": []})
    aioclient_mock.get(DNB_SRU_URL, status=500)
    results = await async_search(hass, "978-3-608-96035-8")
    assert [r.title for r in results] == ["Der Hobbit"]
    assert any(q.get("query") == "isbn=9783608960358" for q in queries(aioclient_mock, DNB_SRU_URL))
