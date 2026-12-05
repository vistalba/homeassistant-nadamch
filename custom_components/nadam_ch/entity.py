"""Base entity for the NADAM Switzerland integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from nadamch import StationMeasurement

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
        measurement = coordinator.data.get(station_id)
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
        """Return the current measurement of the station."""
        return self.coordinator.data.get(self.station_id)

    @property
    def available(self) -> bool:
        """Return True if the station has a current reading."""
        measurement = self.measurement
        return (
            super().available and measurement is not None and measurement.dose_rate_nsvh is not None
        )
