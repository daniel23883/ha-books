"""Einrichtung über die Oberfläche."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback

from .const import CONF_GOOGLE_API_KEY, DOMAIN

DEFAULT_NAME = "Bücherschaf"


class BooksConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config Flow für die Bücher-Integration."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Optionen (Google-Books-Schlüssel)."""
        return BooksOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Einziger Schritt: Name bestätigen."""
        if user_input is not None:
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or DEFAULT_NAME, data={}
            )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Optional(CONF_NAME, default=DEFAULT_NAME): str}
            ),
        )


class BooksOptionsFlow(OptionsFlowWithReload):
    """Optionaler Google-Books-API-Schlüssel für höhere Abfragegrenzen."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Schlüssel eingeben."""
        if user_input is not None:
            key = (user_input.get(CONF_GOOGLE_API_KEY) or "").strip()
            return self.async_create_entry(data={CONF_GOOGLE_API_KEY: key})
        current = self.config_entry.options.get(CONF_GOOGLE_API_KEY, "")
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Optional(CONF_GOOGLE_API_KEY, default=current): str}
            ),
        )
