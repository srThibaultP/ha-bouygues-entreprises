"""Data update coordinator for Bouygues Telecom Entreprises."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    BouyguesEntreprisesAuthError,
    BouyguesEntreprisesClient,
    BouyguesEntreprisesError,
    Consumption,
)
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type BouyguesEntreprisesConfigEntry = ConfigEntry[BouyguesEntreprisesCoordinator]


class BouyguesEntreprisesCoordinator(DataUpdateCoordinator[Consumption]):
    """Read the line consumption every hour."""

    config_entry: BouyguesEntreprisesConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: BouyguesEntreprisesConfigEntry,
        client: BouyguesEntreprisesClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> Consumption:
        """Fetch the consumption."""
        try:
            return await self.client.async_get_consumption()
        except BouyguesEntreprisesAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="invalid_auth"
            ) from err
        except BouyguesEntreprisesError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
