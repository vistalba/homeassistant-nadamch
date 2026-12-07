"""Base entity for the NADAM Switzerland integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from nadamch import HourlyValue, StationHourlyData, StationMeasurement

from .const import ATTRIBUTION, CONFIGURATION_URL, DOMAIN, MANUFACTURER, MODEL
from .coordinator import NadamDataUpdateCoordinator


class NadamEntity(CoordinatorEntity[NadamDataUpdateCoordinator]):
    """An entity bound to one NADAM station."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: NadamDataUpdateCoordinator,
        station_id: str,
        description: EntityDescription,
    ) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self.station_id = station_id
        self._attr_unique_id = f"{station_id}_{description.key}"
        measurement = coordinator.data.measurement(station_id)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, station_id)},
            name=measurement.name if measurement else station_id,
            manufacturer=MANUFACTURER,
            model=MODEL,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=CONFIGURATION_URL,
        )

    @property
    def measurement(self) -> StationMeasurement | None:
        """Return the daily mean of the station."""
        return self.coordinator.data.measurement(self.station_id)

    @property
    def hourly(self) -> StationHourlyData | None:
        """Return the hourly means of the station."""
        return self.coordinator.data.hourly_data(self.station_id)

    @property
    def latest_hour(self) -> HourlyValue | None:
        """Return the most recent hourly mean with a dose rate."""
        hourly = self.hourly
        return None if hourly is None else hourly.latest

    @property
    def has_value(self) -> bool:
        """Return True if the entity has a value to show."""
        measurement = self.measurement
        return measurement is not None and measurement.dose_rate_nsvh is not None

    @property
    def available(self) -> bool:
        """Return True if the coordinator works and the entity has a value."""
        return super().available and self.has_value
