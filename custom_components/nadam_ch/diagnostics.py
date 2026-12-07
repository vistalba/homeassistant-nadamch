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
    data = coordinator.data
    selected: dict[str, Any] = {}
    for station_id in coordinator.station_ids:
        measurement = data.measurement(station_id)
        hourly = data.hourly_data(station_id)
        latest = hourly.latest if hourly else None
        selected[station_id] = {
            "daily": None
            if measurement is None
            else {
                "name": measurement.name,
                "canton": measurement.canton,
                "code": measurement.station.code,
                "dose_rate_nsvh": measurement.dose_rate_nsvh,
                "level": measurement.level,
                "has_coordinates": measurement.station.has_coordinates,
            },
            "hourly": None
            if hourly is None
            else {
                "values": len(hourly.values),
                "first": hourly.values[0].timestamp.isoformat(),
                "latest": latest.timestamp.isoformat() if latest else None,
                "latest_dose_rate_nsvh": latest.dose_rate_nsvh if latest else None,
                "natural_range_min": hourly.natural_range_min,
                "natural_range_max": hourly.natural_range_max,
            },
        }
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
            "measured_at": data.daily.measured_at.isoformat() if data.daily.measured_at else None,
            "station_count": len(data.daily.measurements),
            "selected_stations": selected,
        },
    }
