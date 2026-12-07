"""Tests for NADAM Switzerland diagnostics."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN

from .conftest import setup_entry


@pytest.mark.usefixtures("mock_naz")
async def test_diagnostics(hass: HomeAssistant, hass_client: ClientSessionGenerator) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="NADAM Switzerland",
        options={CONF_STATIONS: ["koppigen_be", "gone_xx"], CONF_THRESHOLD: 1000},
    )
    await setup_entry(hass, entry)
    result = await get_diagnostics_for_config_entry(hass, hass_client, entry)

    assert result["home"] == {"latitude": "**REDACTED**", "longitude": "**REDACTED**"}
    assert result["entry"]["options"] == {
        CONF_STATIONS: ["koppigen_be", "gone_xx"],
        CONF_THRESHOLD: 1000,
    }
    assert result["coordinator"]["last_update_success"] is True
    assert result["coordinator"]["update_interval_seconds"] == 3600
    assert result["dataset"]["measured_at"] == "2026-12-03"
    assert result["dataset"]["station_count"] == 76
    assert result["dataset"]["selected_stations"] == {
        "koppigen_be": {
            "daily": {
                "name": "Koppigen BE",
                "canton": "BE",
                "code": "KOP",
                "dose_rate_nsvh": 118.0,
                "level": "green",
                "has_coordinates": True,
            },
            "hourly": {
                "values": 63,
                "first": "2026-12-04T00:00:00+00:00",
                "latest": "2026-12-06T14:00:00+00:00",
                "latest_dose_rate_nsvh": 116.0,
                "natural_range_min": 90.0,
                "natural_range_max": 200.0,
            },
        },
        "gone_xx": {"daily": None, "hourly": None},
    }
