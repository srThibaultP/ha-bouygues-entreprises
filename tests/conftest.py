"""Common fixtures for the Bouygues Telecom Entreprises tests."""

from __future__ import annotations

from collections.abc import Generator
import copy
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.bouygues_entreprises.api import Consumption, Cycle
from custom_components.bouygues_entreprises.const import DOMAIN
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

USERNAME = "jdupont"
PASSWORD = "secret"

CYCLE = {
    "numCf": "CF0000000",
    "coId": "CO0000000",
    "msisdn": "0600000000",
    "dateFacture": "2026-12-27T00:00:00+0100",
    "dateDebutCycle": "2026-11-27T00:00:00+0100",
    "dateFinCycle": "2026-12-26T00:00:00+0100",
    "dateModification": "2026-12-10T14:51:27+0100",
    "encoursGlobal": 0,
    "encoursVoix": 0,
    "volumeVoix": 87,
    "encoursData": 0,
    "volumeData": 8625152,
    "encoursSms": 0,
    "volumeSms": 1,
    "suiviConsoDetails": [
        {
            "type": "DATA",
            "rubrique": "Echanges Data",
            "volumeRubrique": "6372352",
            "montantBrut": 0,
            "montantNet": 0,
        }
    ],
}
PREVIOUS_CYCLE = {
    **CYCLE,
    "dateFacture": "2026-11-27T00:00:00+0100",
    "dateDebutCycle": "2026-10-27T00:00:00+0100",
    "dateFinCycle": "2026-11-26T00:00:00+0100",
    "encoursGlobal": 1.75,
    "encoursSms": 1.75,
    "volumeSms": 12,
}
SUIVI_CONSO = {
    "data": {"masquerMontant": False, "suiviConsoGlobals": [CYCLE, PREVIOUS_CYCLE]}
}


def make_consumption(body: dict[str, Any] | None = None) -> Consumption:
    """Return the consumption parsed from an API answer."""
    body = copy.deepcopy(SUIVI_CONSO if body is None else body)
    cycles = [Cycle.from_api(raw) for raw in body["data"]["suiviConsoGlobals"]]
    return Consumption(cycles=cycles, raw=body)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from custom_components."""


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=USERNAME,
        data={CONF_USERNAME: USERNAME, CONF_PASSWORD: PASSWORD},
        unique_id=USERNAME,
    )


@pytest.fixture
def mock_client() -> Generator[AsyncMock]:
    """Mock the API client used by the integration and the config flow."""
    with (
        patch(
            "custom_components.bouygues_entreprises.BouyguesEntreprisesClient",
            autospec=True,
        ) as client_class,
        patch(
            "custom_components.bouygues_entreprises.config_flow.BouyguesEntreprisesClient",
            new=client_class,
        ),
    ):
        client = client_class.return_value
        client.async_get_consumption.return_value = make_consumption()
        yield client


@pytest.fixture
async def init_integration(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> MockConfigEntry:
    """Set up the integration."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    return mock_config_entry
