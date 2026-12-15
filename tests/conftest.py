"""Fixtures."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.books.const import (
    AUDIBLE_URL,
    DNB_SRU_URL,
    DOMAIN,
    GOOGLE_BOOKS_URL,
    OPEN_LIBRARY_SEARCH_URL,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Custom Integrations erlauben."""
    return


@pytest.fixture
async def setup_entry(hass):
    """Integration einrichten."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.config.language = "de"
    entry = MockConfigEntry(domain=DOMAIN, title="Bücherschaf", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


HOBBIT_GOOGLE = {
    "items": [
        {
            "volumeInfo": {
                "title": "Der Hobbit",
                "authors": ["J. R. R. Tolkien"],
                "pageCount": 300,
                "language": "de",
                "publishedDate": "2012-03-01",
                "industryIdentifiers": [
                    {"type": "ISBN_10", "identifier": "3423715928"},
                    {"type": "ISBN_13", "identifier": "9783423715928"},
                ],
            }
        }
    ]
}
AUDIBLE_HOBBIT = {
    "products": [
        {
            "asin": "B0TESTHOBB",
            "title": "Der Hobbit",
            "authors": [{"name": "J. R. R. Tolkien"}],
            "narrators": [{"name": "Gert Heidenreich"}],
            "runtime_length_min": 650,
            "language": "german",
            "format_type": "unabridged",
            "content_delivery_type": "MultiPartBook",
            "issue_date": "2012-05-02",
            "product_images": {"500": "https://m.media-amazon.com/images/I/x._SL500_.jpg"},
        },
        {
            "asin": "B0TESTKURZ",
            "title": "Der Hobbit",
            "authors": [{"name": "J. R. R. Tolkien"}],
            "runtime_length_min": 120,
            "language": "german",
            "format_type": "abridged",
            "content_delivery_type": "SinglePartBook",
        },
        {
            "asin": "B0PODCAST",
            "title": "Der Hobbit Podcast",
            "runtime_length_min": 9,
            "content_delivery_type": "PodcastEpisode",
        },
    ]
}
HOBBIT_OL = {
    "docs": [
        {
            "title": "Der Hobbit",
            "author_name": ["J. R. R. Tolkien"],
            "number_of_pages_median": 300,
            "cover_i": 12345,
            "isbn": ["3423715920", "9783423715928"],
        }
    ]
}


@pytest.fixture
def mock_sources(aioclient_mock):
    """Google Books und Open Library mit demselben Buch beantworten."""
    aioclient_mock.get(GOOGLE_BOOKS_URL, json=HOBBIT_GOOGLE)
    aioclient_mock.get(OPEN_LIBRARY_SEARCH_URL, json=HOBBIT_OL)
    aioclient_mock.get(AUDIBLE_URL, json=AUDIBLE_HOBBIT)
    aioclient_mock.get(DNB_SRU_URL, text="<searchRetrieveResponse xmlns=\"http://www.loc.gov/zing/srw/\"/>")
    return aioclient_mock
