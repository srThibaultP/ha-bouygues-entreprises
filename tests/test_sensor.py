"""Tests for the sensors."""

from __future__ import annotations

from pytest_homeassistant.common import MockConfigEntry

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

PREFIX = "sensor.bouygues_telecom_entreprises"


async def test_sensors(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """Values of the current cycle, in the suggested units."""
    data = hass.states.get(f"{PREFIX}_data_used")
    assert data.state == "8.2255859375"
    assert data.attributes["unit_of_measurement"] == "GiB"
    assert dt_util.parse_datetime(data.attributes["last_reset"]) == (
        dt_util.parse_datetime("2026-11-27T00:00:00+01:00")
    )

    calls = hass.states.get(f"{PREFIX}_calls")
    assert calls.state == "1.45"
    assert calls.attributes["unit_of_measurement"] == "min"

    assert hass.states.get(f"{PREFIX}_sms_sent").state == "1.0"
    out = hass.states.get(f"{PREFIX}_out_of_bundle")
    assert out.state == "0.0"
    assert out.attributes["unit_of_measurement"] == "€"

    for key, expected in (
        ("cycle_start", "2026-11-27T00:00:00+01:00"),
        ("cycle_end", "2026-12-26T00:00:00+01:00"),
        ("next_invoice", "2026-12-27T00:00:00+01:00"),
        ("last_update", "2026-12-10T14:51:27+01:00"),
    ):
        state = hass.states.get(f"{PREFIX}_{key}")
        assert dt_util.parse_datetime(state.state) == dt_util.parse_datetime(expected)
    update = hass.states.get(f"{PREFIX}_last_update")
    assert "last_reset" not in update.attributes


async def test_disabled_by_default(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """The split of the out of bundle amount is disabled by default."""
    registry = er.async_get(hass)
    entry = registry.async_get(f"{PREFIX}_out_of_bundle_sms")
    assert entry is not None
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert hass.states.get(f"{PREFIX}_out_of_bundle_sms") is None
