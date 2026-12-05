"""Data update coordinator for the NADAM Switzerland integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from nadamch import NadamClient, NadamConnectionError, NadamDataset, NadamParseError

from .const import CONF_STATIONS, DOMAIN, ISSUE_STATION_MISSING_PREFIX, LOGGER, UPDATE_INTERVAL

type NadamConfigEntry = ConfigEntry[NadamDataUpdateCoordinator]


class NadamDataUpdateCoordinator(DataUpdateCoordinator[NadamDataset]):
    """Fetch the NEOC daily mean dataset once for all selected stations."""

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

    @property
    def station_ids(self) -> list[str]:
        """Return the identifiers of the selected stations."""
        return list(self.config_entry.options.get(CONF_STATIONS, []))

    async def _async_update_data(self) -> NadamDataset:
        """Fetch the latest dataset."""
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
        return dataset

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
