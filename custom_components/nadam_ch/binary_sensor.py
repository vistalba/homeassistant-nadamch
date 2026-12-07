"""Binary sensors for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ATTR_NATURAL_RANGE_MAX,
    ATTR_SOURCE,
    ATTR_THRESHOLD,
    CONF_THRESHOLD,
    DEFAULT_THRESHOLD,
)
from .coordinator import NadamConfigEntry, NadamDataUpdateCoordinator
from .entity import NadamEntity

# The coordinator centralises all updates.
PARALLEL_UPDATES = 0

SOURCE_HOURLY = "hourly"
SOURCE_DAILY = "daily"

THRESHOLD_DESCRIPTION = BinarySensorEntityDescription(
    key="threshold_exceeded",
    translation_key="threshold_exceeded",
    device_class=BinarySensorDeviceClass.SAFETY,
    entity_registry_enabled_default=False,
)
NATURAL_RANGE_DESCRIPTION = BinarySensorEntityDescription(
    key="above_natural_range",
    translation_key="above_natural_range",
    device_class=BinarySensorDeviceClass.PROBLEM,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NadamConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors of every selected station."""
    coordinator = entry.runtime_data
    threshold = float(entry.options.get(CONF_THRESHOLD, DEFAULT_THRESHOLD))
    entities: list[BinarySensorEntity] = []
    for station_id in coordinator.station_ids:
        entities.append(NadamThresholdBinarySensor(coordinator, station_id, threshold))
        entities.append(
            NadamNaturalRangeBinarySensor(coordinator, station_id, NATURAL_RANGE_DESCRIPTION)
        )
    async_add_entities(entities)


class NadamThresholdBinarySensor(NadamEntity, BinarySensorEntity):
    """On (unsafe) when the dose rate is above the configured threshold.

    Uses the latest hourly mean; falls back to the daily mean if no hourly
    value is available.
    """

    def __init__(
        self, coordinator: NadamDataUpdateCoordinator, station_id: str, threshold: float
    ) -> None:
        """Initialise the binary sensor."""
        super().__init__(coordinator, station_id, THRESHOLD_DESCRIPTION)
        self._threshold = threshold

    def _value(self) -> tuple[float, str] | None:
        """Return the dose rate to compare and its source."""
        latest = self.latest_hour
        if latest is not None and latest.dose_rate_nsvh is not None:
            return latest.dose_rate_nsvh, SOURCE_HOURLY
        measurement = self.measurement
        if measurement is not None and measurement.dose_rate_nsvh is not None:
            return measurement.dose_rate_nsvh, SOURCE_DAILY
        return None

    @property
    def has_value(self) -> bool:
        """Return True if an hourly or daily value is available."""
        return self._value() is not None

    @property
    def is_on(self) -> bool | None:
        """Return True if the dose rate exceeds the threshold."""
        value = self._value()
        return None if value is None else value[0] > self._threshold

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the threshold in nSv/h and the value source."""
        value = self._value()
        return {ATTR_THRESHOLD: self._threshold, ATTR_SOURCE: value[1] if value else None}


class NadamNaturalRangeBinarySensor(NadamEntity, BinarySensorEntity):
    """On when the latest hourly mean is above the station's natural range."""

    @property
    def has_value(self) -> bool:
        """Return True if an hourly value and the natural range are known."""
        hourly = self.hourly
        return (
            hourly is not None
            and hourly.latest is not None
            and hourly.natural_range_max is not None
        )

    @property
    def is_on(self) -> bool | None:
        """Return True if the hourly dose rate is above the natural range."""
        hourly = self.hourly
        latest = self.latest_hour
        if hourly is None or latest is None or hourly.natural_range_max is None:
            return None
        assert latest.dose_rate_nsvh is not None  # guaranteed by StationHourlyData.latest
        return latest.dose_rate_nsvh > hourly.natural_range_max

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the upper bound of the natural range."""
        hourly = self.hourly
        return None if hourly is None else {ATTR_NATURAL_RANGE_MAX: hourly.natural_range_max}
