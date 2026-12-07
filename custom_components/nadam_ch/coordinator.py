"""Data update coordinator for the NADAM Switzerland integration."""

from __future__ import annotations

from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from nadamch import (
    NadamClient,
    NadamConnectionError,
    NadamDataset,
    NadamParseError,
    StationHourlyData,
    StationMeasurement,
)

from .const import CONF_STATIONS, DOMAIN, ISSUE_STATION_MISSING_PREFIX, LOGGER, UPDATE_INTERVAL
from .statistics import NadamStatisticsImporter

type NadamConfigEntry = ConfigEntry[NadamDataUpdateCoordinator]


@dataclass(frozen=True, slots=True)
class NadamData:
    """Daily means of all stations and hourly means of the selected stations."""

    daily: NadamDataset
    hourly: dict[str, StationHourlyData] = field(default_factory=dict)

    def measurement(self, station_id: str) -> StationMeasurement | None:
        """Return the daily mean of a station."""
        return self.daily.get(station_id)

    def hourly_data(self, station_id: str) -> StationHourlyData | None:
        """Return the hourly means of a station."""
        return self.hourly.get(station_id)


class NadamDataUpdateCoordinator(DataUpdateCoordinator[NadamData]):
    """Fetch daily and hourly NADAM data once for all selected stations."""

    config_entry: NadamConfigEntry

    def __init__(
        self, hass: HomeAssistant, config_entry: NadamConfigEntry, client: NadamClient
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client
        self.statistics = NadamStatisticsImporter(hass)

    @property
    def station_ids(self) -> list[str]:
        """Return the identifiers of the selected stations."""
        return list(self.config_entry.options.get(CONF_STATIONS, []))

    async def _async_update_data(self) -> NadamData:
        """Fetch the daily dataset and the hourly means of the selected stations."""
        try:
            dataset = await self.client.async_get_data()
        except NadamConnectionError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err
        except NadamParseError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="invalid_response",
                translation_placeholders={"error": str(err)},
            ) from err
        self._async_update_issues(dataset)
        data = NadamData(daily=dataset, hourly=await self._async_fetch_hourly(dataset))
        if "recorder" in self.hass.config.components:
            await self.statistics.async_import(data)
        return data

    async def _async_fetch_hourly(self, dataset: NadamDataset) -> dict[str, StationHourlyData]:
        """Fetch hourly means; keep the previous data of stations that fail."""
        codes: dict[str, str] = {}
        for station_id in self.station_ids:
            measurement = dataset.get(station_id)
            if measurement is not None and measurement.station.code:
                codes[measurement.station.code] = station_id
        results = await self.client.async_get_hourly_many(codes)
        previous = self.data.hourly if self.data else {}
        hourly: dict[str, StationHourlyData] = {}
        for code, result in results.items():
            station_id = codes[code]
            if isinstance(result, StationHourlyData):
                hourly[station_id] = result
                continue
            LOGGER.debug("Hourly values of %s unavailable: %s", code, result)
            if station_id in previous:
                hourly[station_id] = previous[station_id]
        return hourly

    def _async_update_issues(self, dataset: NadamDataset) -> None:
        """Create or delete repair issues for selected stations missing from the dataset."""
        selected = set(self.station_ids)
        missing = {station_id for station_id in selected if dataset.get(station_id) is None}
        registry = ir.async_get(self.hass)
        for domain, issue_id in list(registry.issues):
            if domain != DOMAIN or not issue_id.startswith(ISSUE_STATION_MISSING_PREFIX):
                continue
            if issue_id.removeprefix(ISSUE_STATION_MISSING_PREFIX) not in missing:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        for station_id in missing:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                f"{ISSUE_STATION_MISSING_PREFIX}{station_id}",
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="station_missing",
                translation_placeholders={"station": station_id},
            )
