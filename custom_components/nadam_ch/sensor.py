"""Ambient dose rate sensors for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ATTR_CANTON,
    ATTR_DISTANCE_KM,
    ATTR_LEVEL,
    ATTR_MEASURED_AT,
    ATTR_STATION_ID,
)
from .coordinator import NadamConfigEntry
from .entity import NadamEntity
from .helpers import distance_from_home

# The coordinator centralises all updates.
PARALLEL_UPDATES = 0

UNIT_NSV_H = "nSv/h"

DOSE_RATE_DESCRIPTION = SensorEntityDescription(
    key="dose_rate",
    translation_key="dose_rate",
    native_unit_of_measurement=UNIT_NSV_H,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=0,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NadamConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one dose rate sensor per selected station."""
    coordinator = entry.runtime_data
    async_add_entities(
        NadamDoseRateSensor(coordinator, station_id, DOSE_RATE_DESCRIPTION)
        for station_id in coordinator.station_ids
    )


class NadamDoseRateSensor(NadamEntity, SensorEntity):
    """Daily mean ambient gamma dose rate of a NADAM station."""

    @property
    def native_value(self) -> float | None:
        """Return the dose rate in nSv/h."""
        measurement = self.measurement
        return None if measurement is None else measurement.dose_rate_nsvh

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return report date, canton, station id, level and distance."""
        measurement = self.measurement
        if measurement is None:
            return None
        attributes: dict[str, Any] = {
            ATTR_MEASURED_AT: (
                measurement.measured_at.isoformat() if measurement.measured_at else None
            ),
            ATTR_CANTON: measurement.canton,
            ATTR_STATION_ID: measurement.id,
            ATTR_LEVEL: measurement.level,
        }
        distance = distance_from_home(self.hass, measurement.station)
        if distance is not None:
            attributes[ATTR_DISTANCE_KM] = distance
        return attributes
