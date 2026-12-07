"""Ambient dose rate and precipitation sensors for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfPrecipitationDepth
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ATTR_CANTON,
    ATTR_DISTANCE_KM,
    ATTR_LEVEL,
    ATTR_MEASURED_AT,
    ATTR_NATURAL_RANGE_MAX,
    ATTR_NATURAL_RANGE_MIN,
    ATTR_REMARK,
    ATTR_STATION_CODE,
    ATTR_STATION_ID,
)
from .coordinator import NadamConfigEntry, NadamDataUpdateCoordinator
from .entity import NadamEntity
from .helpers import distance_from_home

# The coordinator centralises all updates.
PARALLEL_UPDATES = 0

UNIT_NSV_H = "nSv/h"

DAILY_DESCRIPTION = SensorEntityDescription(
    key="dose_rate",
    translation_key="dose_rate",
    native_unit_of_measurement=UNIT_NSV_H,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=0,
)
HOURLY_DESCRIPTION = SensorEntityDescription(
    key="dose_rate_hourly",
    translation_key="dose_rate_hourly",
    native_unit_of_measurement=UNIT_NSV_H,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=0,
)
PRECIPITATION_DESCRIPTION = SensorEntityDescription(
    key="precipitation",
    translation_key="precipitation",
    device_class=SensorDeviceClass.PRECIPITATION,
    native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=1,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NadamConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of every selected station."""
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = []
    for station_id in coordinator.station_ids:
        entities.append(NadamDailyDoseRateSensor(coordinator, station_id, DAILY_DESCRIPTION))
        entities.append(NadamHourlyDoseRateSensor(coordinator, station_id, HOURLY_DESCRIPTION))
        entities.append(NadamPrecipitationSensor(coordinator, station_id))
    async_add_entities(entities)


class NadamDailyDoseRateSensor(NadamEntity, SensorEntity):
    """Daily mean ambient gamma dose rate of a NADAM station."""

    @property
    def native_value(self) -> float | None:
        """Return the daily mean dose rate in nSv/h."""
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


class NadamHourlyDoseRateSensor(NadamEntity, SensorEntity):
    """Most recent hourly mean ambient gamma dose rate of a NADAM station."""

    @property
    def has_value(self) -> bool:
        """Return True if an hourly value is available."""
        return self.latest_hour is not None

    @property
    def native_value(self) -> float | None:
        """Return the latest hourly mean dose rate in nSv/h."""
        latest = self.latest_hour
        return None if latest is None else latest.dose_rate_nsvh

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the hour, natural range, station code and remark."""
        hourly = self.hourly
        latest = self.latest_hour
        if hourly is None or latest is None:
            return None
        return {
            ATTR_MEASURED_AT: latest.timestamp.isoformat(),
            ATTR_NATURAL_RANGE_MIN: hourly.natural_range_min,
            ATTR_NATURAL_RANGE_MAX: hourly.natural_range_max,
            ATTR_STATION_CODE: hourly.code,
            ATTR_REMARK: latest.remark,
        }


class NadamPrecipitationSensor(NadamEntity, SensorEntity):
    """Precipitation of the latest hour with a dose rate (disabled by default)."""

    def __init__(self, coordinator: NadamDataUpdateCoordinator, station_id: str) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, station_id, PRECIPITATION_DESCRIPTION)

    @property
    def has_value(self) -> bool:
        """Return True if the station measured precipitation."""
        latest = self.latest_hour
        return latest is not None and latest.precipitation_mm is not None

    @property
    def native_value(self) -> float | None:
        """Return the precipitation in mm."""
        latest = self.latest_hour
        return None if latest is None else latest.precipitation_mm

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the hour of the value."""
        latest = self.latest_hour
        return None if latest is None else {ATTR_MEASURED_AT: latest.timestamp.isoformat()}
