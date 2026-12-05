"""Diagnostics support for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant

from .coordinator import NadamConfigEntry

TO_REDACT = {CONF_LATITUDE, CONF_LONGITUDE}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NadamConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    dataset = coordinator.data
    selected: dict[str, Any] = {}
    for station_id in coordinator.station_ids:
        measurement = dataset.get(station_id) if dataset else None
        selected[station_id] = (
            None
            if measurement is None
            else {
                "name": measurement.name,
                "canton": measurement.canton,
                "dose_rate_nsvh": measurement.dose_rate_nsvh,
                "level": measurement.level,
                "has_coordinates": measurement.station.has_coordinates,
            }
        )
    return {
        "entry": {
            "title": entry.title,
            "version": entry.version,
            "minor_version": entry.minor_version,
            "options": dict(entry.options),
        },
        "home": async_redact_data(
            {CONF_LATITUDE: hass.config.latitude, CONF_LONGITUDE: hass.config.longitude},
            TO_REDACT,
        ),
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "update_interval_seconds": (
                coordinator.update_interval.total_seconds() if coordinator.update_interval else None
            ),
            "dataset_urls": coordinator.client.urls,
        },
        "dataset": {
            "measured_at": (
                dataset.measured_at.isoformat() if dataset and dataset.measured_at else None
            ),
            "station_count": len(dataset.measurements) if dataset else 0,
            "selected_stations": selected,
        },
    }
