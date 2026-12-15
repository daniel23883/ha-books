"""Fixtures."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.books.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Custom Integrations erlauben."""
    return


@pytest.fixture
async def setup_entry(hass):
    """Integration einrichten."""
    await hass.config.async_set_time_zone("Europe/Berlin")
    hass.config.language = "de"
    entry = MockConfigEntry(domain=DOMAIN, title="Bücher", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
