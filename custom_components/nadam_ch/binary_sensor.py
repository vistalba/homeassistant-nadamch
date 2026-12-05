"""Dose rate threshold binary sensors for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ATTR_THRESHOLD, CONF_THRESHOLD, DEFAULT_THRESHOLD
from .coordinator import NadamConfigEntry, NadamDataUpdateCoordinator
from .entity import NadamEntity

# The coordinator centralises all updates.
PARALLEL_UPDATES = 0

THRESHOLD_DESCRIPTION = BinarySensorEntityDescription(
    key="threshold_exceeded",
    translation_key="threshold_exceeded",
    device_class=BinarySensorDeviceClass.SAFETY,
    entity_registry_enabled_default=False,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: NadamConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one threshold binary sensor per selected station."""
    coordinator = entry.runtime_data
    threshold = float(entry.options.get(CONF_THRESHOLD, DEFAULT_THRESHOLD))
    async_add_entities(
        NadamThresholdBinarySensor(coordinator, station_id, threshold)
        for station_id in coordinator.station_ids
    )


class NadamThresholdBinarySensor(NadamEntity, BinarySensorEntity):
    """On (unsafe) when the dose rate is above the configured threshold."""

    def __init__(
        self, coordinator: NadamDataUpdateCoordinator, station_id: str, threshold: float
    ) -> None:
        """Initialise the binary sensor."""
        super().__init__(coordinator, station_id, THRESHOLD_DESCRIPTION)
        self._threshold = threshold

    @property
    def is_on(self) -> bool | None:
        """Return True if the dose rate exceeds the threshold."""
        measurement = self.measurement
        if measurement is None or measurement.dose_rate_nsvh is None:
            return None
        return measurement.dose_rate_nsvh > self._threshold

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the threshold in nSv/h."""
        return {ATTR_THRESHOLD: self._threshold}
