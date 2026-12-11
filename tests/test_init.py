"""Tests for the setup, the updates and the diagnostics."""

from __future__ import annotations

from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.bouygues_entreprises.api import (
    BouyguesEntreprisesAuthError,
    BouyguesEntreprisesError,
)
from custom_components.bouygues_entreprises.const import DOMAIN, UPDATE_INTERVAL
from custom_components.bouygues_entreprises.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.config_entries import SOURCE_REAUTH, ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant

from .conftest import make_consumption

DATA = "sensor.bouygues_telecom_entreprises_data_used"


async def test_setup_and_unload(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Set up and unload the entry."""
    assert init_integration.state is ConfigEntryState.LOADED
    await hass.config_entries.async_unload(init_integration.entry_id)
    await hass.async_block_till_done()
    assert init_integration.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """Retry later when the customer area is down."""
    mock_client.async_get_consumption.side_effect = BouyguesEntreprisesError("down")
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_reauth(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """Ask for the password when it is refused."""
    mock_client.async_get_consumption.side_effect = BouyguesEntreprisesAuthError
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert flows[0]["context"]["source"] == SOURCE_REAUTH


async def test_update_failure(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_client: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Sensors become unavailable, then come back."""
    mock_client.async_get_consumption.side_effect = BouyguesEntreprisesError("down")
    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(DATA).state == STATE_UNAVAILABLE

    mock_client.async_get_consumption.side_effect = None
    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(DATA).state != STATE_UNAVAILABLE


async def test_no_cycle(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_client: AsyncMock,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Sensors are unavailable while the line has no billing cycle."""
    mock_client.async_get_consumption.return_value = make_consumption(
        {"data": {"suiviConsoGlobals": []}}
    )
    freezer.tick(UPDATE_INTERVAL)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get(DATA).state == STATE_UNAVAILABLE


async def test_diagnostics(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Personal data is redacted from the diagnostics."""
    diagnostics = await async_get_config_entry_diagnostics(hass, init_integration)
    assert diagnostics["entry"]["data"] == {
        "username": "**REDACTED**",
        "password": "**REDACTED**",
    }
    cycle = diagnostics["consumption"]["data"]["suiviConsoGlobals"][0]
    assert cycle["msisdn"] == "**REDACTED**"
    assert cycle["numCf"] == "**REDACTED**"
    assert cycle["volumeData"] == 8625152
