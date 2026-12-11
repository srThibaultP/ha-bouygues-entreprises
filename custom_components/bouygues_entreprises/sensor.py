"""Sensors for Bouygues Telecom Entreprises."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    CURRENCY_EURO,
    EntityCategory,
    UnitOfInformation,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Cycle
from .const import DOMAIN
from .coordinator import BouyguesEntreprisesConfigEntry, BouyguesEntreprisesCoordinator

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class BouyguesEntreprisesSensorDescription(SensorEntityDescription):
    """Describe a sensor read from the current billing cycle."""

    value_fn: Callable[[Cycle], float | datetime | None]
    # Counters restart at the beginning of each billing cycle
    resets: bool = False


def _total(
    key: str, value_fn: Callable[[Cycle], float], **kwargs: object
) -> BouyguesEntreprisesSensorDescription:
    """Describe a counter of the current cycle."""
    return BouyguesEntreprisesSensorDescription(
        key=key,
        translation_key=key,
        state_class=SensorStateClass.TOTAL,
        value_fn=value_fn,
        resets=True,
        **kwargs,  # type: ignore[arg-type]
    )


def _euros(
    key: str, value_fn: Callable[[Cycle], float], enabled: bool = True
) -> BouyguesEntreprisesSensorDescription:
    """Describe an out of bundle amount of the current cycle."""
    return _total(
        key,
        value_fn,
        device_class=SensorDeviceClass.MONETARY,
        native_unit_of_measurement=CURRENCY_EURO,
        suggested_display_precision=2,
        entity_registry_enabled_default=enabled,
    )


def _date(
    key: str, value_fn: Callable[[Cycle], datetime | None], **kwargs: object
) -> BouyguesEntreprisesSensorDescription:
    """Describe a date of the current cycle."""
    return BouyguesEntreprisesSensorDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=value_fn,
        **kwargs,  # type: ignore[arg-type]
    )


SENSORS: tuple[BouyguesEntreprisesSensorDescription, ...] = (
    _total(
        "data",
        lambda cycle: cycle.data_kib,
        device_class=SensorDeviceClass.DATA_SIZE,
        native_unit_of_measurement=UnitOfInformation.KIBIBYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIBIBYTES,
        suggested_display_precision=2,
    ),
    _total(
        "voice",
        lambda cycle: cycle.voice_seconds,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
    ),
    _total("sms", lambda cycle: cycle.sms),
    _euros("out_of_bundle", lambda cycle: cycle.out_of_bundle),
    _euros("out_of_bundle_data", lambda cycle: cycle.out_of_bundle_data, False),
    _euros("out_of_bundle_voice", lambda cycle: cycle.out_of_bundle_voice, False),
    _euros("out_of_bundle_sms", lambda cycle: cycle.out_of_bundle_sms, False),
    _date("cycle_start", lambda cycle: cycle.start),
    _date("cycle_end", lambda cycle: cycle.end),
    _date("invoice_date", lambda cycle: cycle.invoice_date),
    _date(
        "last_update",
        lambda cycle: cycle.updated,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BouyguesEntreprisesConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        BouyguesEntreprisesSensor(coordinator, description) for description in SENSORS
    )


class BouyguesEntreprisesSensor(
    CoordinatorEntity[BouyguesEntreprisesCoordinator], SensorEntity
):
    """A value of the current billing cycle."""

    _attr_has_entity_name = True
    entity_description: BouyguesEntreprisesSensorDescription

    def __init__(
        self,
        coordinator: BouyguesEntreprisesCoordinator,
        description: BouyguesEntreprisesSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.unique_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            name="Bouygues Telecom Entreprises",
            manufacturer="Bouygues Telecom",
            model="Mobile line",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://www.espaceclient.bouyguestelecom-entreprises.fr",
        )

    @property
    def available(self) -> bool:
        """Return True when a billing cycle is known."""
        return super().available and self.coordinator.data.current is not None

    @property
    def native_value(self) -> float | datetime | None:
        """Return the value for the current cycle."""
        cycle = self.coordinator.data.current
        return None if cycle is None else self.entity_description.value_fn(cycle)

    @property
    def last_reset(self) -> datetime | None:
        """Return the start of the cycle for the counters."""
        cycle = self.coordinator.data.current
        if not self.entity_description.resets or cycle is None:
            return None
        return cycle.start
