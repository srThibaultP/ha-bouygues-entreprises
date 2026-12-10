"""Diagnostics for Bouygues Telecom Entreprises."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .coordinator import BouyguesEntreprisesConfigEntry

TO_REDACT = {CONF_USERNAME, CONF_PASSWORD, "msisdn", "numCf", "coId", "title"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BouyguesEntreprisesConfigEntry
) -> dict[str, Any]:
    """Return the diagnostics of a config entry."""
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "consumption": async_redact_data(entry.runtime_data.data.raw, TO_REDACT),
    }
