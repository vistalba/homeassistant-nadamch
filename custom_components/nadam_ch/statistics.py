"""Backfill the hourly NEOC values into Home Assistant long-term statistics.

NEOC publishes the hourly means only twice a day. The sensor state therefore jumps
from one publication to the next, and the intermediate hours never appear as states.
This module imports every published hour as an external statistic so that statistic
graphs show the complete hourly curve, including hours that passed while Home
Assistant was offline (NEOC keeps the last three days).
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    get_last_statistics,
)
from homeassistant.const import UnitOfLength
from homeassistant.helpers.recorder import get_instance
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util
from nadamch import StationHourlyData

from .const import DOMAIN, LOGGER, UNIT_NSVH

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .coordinator import NadamData

STAT_DOSE_RATE = "dose_rate_hourly"
STAT_PRECIPITATION = "precipitation_hourly"


def statistic_id(station_id: str, kind: str) -> str:
    """Return the external statistic id of a station."""
    return f"{DOMAIN}:{station_id}_{kind}"


class NadamStatisticsImporter:
    """Import the hourly dose rate and precipitation of the selected stations."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise the importer."""
        self.hass = hass
        self._last: dict[str, tuple[datetime, float] | None] = {}

    async def _async_names(self) -> dict[str, str]:
        """Return the translated entity names in the language of the instance."""
        translations = await async_get_translations(
            self.hass, self.hass.config.language, "entity", {DOMAIN}
        )
        prefix = f"component.{DOMAIN}.entity.sensor"
        return {
            kind: translations.get(f"{prefix}.{key}.name", fallback)
            for kind, key, fallback in (
                (STAT_DOSE_RATE, "dose_rate_hourly", "Ambient dose rate (hourly mean)"),
                (STAT_PRECIPITATION, "precipitation", "Precipitation (hourly)"),
            )
        }

    async def async_import(self, data: NadamData) -> None:
        """Import all hours that are newer than the last imported hour."""
        if not data.hourly:
            return
        names = await self._async_names()
        for station_id, hourly in data.hourly.items():
            measurement = data.measurement(station_id)
            station = measurement.station.name if measurement else station_id
            await self._async_import_dose_rate(
                station_id, f"{station} {names[STAT_DOSE_RATE]}", hourly
            )
            await self._async_import_precipitation(
                station_id, f"{station} {names[STAT_PRECIPITATION]}", hourly
            )

    async def _async_last(self, stat_id: str) -> tuple[datetime, float] | None:
        """Return start and sum of the last stored hour, cached after the first query."""
        if stat_id not in self._last:
            result = await get_instance(self.hass).async_add_executor_job(
                get_last_statistics, self.hass, 1, stat_id, False, {"sum"}
            )
            rows = result.get(stat_id)
            self._last[stat_id] = (
                (dt_util.utc_from_timestamp(rows[0]["start"]), rows[0].get("sum") or 0.0)
                if rows
                else None
            )
        return self._last[stat_id]

    async def _async_import_dose_rate(
        self, station_id: str, name: str, hourly: StationHourlyData
    ) -> None:
        """Import the hourly means as mean, min and max of each hour."""
        stat_id = statistic_id(station_id, STAT_DOSE_RATE)
        values = [v for v in hourly.values if v.dose_rate_nsvh is not None]
        last = await self._async_last(stat_id)
        if not values or (last is not None and values[-1].timestamp <= last[0]):
            return
        # Re-import the whole published window (idempotent upsert) so that hours
        # NEOC filled in late are picked up as well.
        statistics = [
            StatisticData(
                start=v.timestamp,
                mean=v.dose_rate_nsvh,
                min=v.dose_rate_nsvh,
                max=v.dose_rate_nsvh,
            )
            for v in values
            if v.dose_rate_nsvh is not None
        ]
        metadata = StatisticMetaData(
            mean_type=StatisticMeanType.ARITHMETIC,
            has_sum=False,
            name=name,
            source=DOMAIN,
            statistic_id=stat_id,
            unit_class=None,
            unit_of_measurement=UNIT_NSVH,
        )
        async_add_external_statistics(self.hass, metadata, statistics)
        self._last[stat_id] = (values[-1].timestamp, 0.0)
        LOGGER.debug("Imported %s hourly dose rates for %s", len(statistics), station_id)

    async def _async_import_precipitation(
        self, station_id: str, name: str, hourly: StationHourlyData
    ) -> None:
        """Import the hourly precipitation as a growing sum."""
        stat_id = statistic_id(station_id, STAT_PRECIPITATION)
        last = await self._async_last(stat_id)
        statistics: list[StatisticData] = []
        last_start, total = last if last is not None else (None, 0.0)
        for value in hourly.values:
            if value.precipitation_mm is None:
                continue
            if last_start is not None and value.timestamp <= last_start:
                continue
            total += value.precipitation_mm
            last_start = value.timestamp
            statistics.append(
                StatisticData(start=value.timestamp, state=value.precipitation_mm, sum=total)
            )
        if not statistics or last_start is None:
            return
        metadata = StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=name,
            source=DOMAIN,
            statistic_id=stat_id,
            unit_class="distance",
            unit_of_measurement=UnitOfLength.MILLIMETERS,
        )
        async_add_external_statistics(self.hass, metadata, statistics)
        self._last[stat_id] = (last_start, total)
        LOGGER.debug("Imported %s hourly precipitation values for %s", len(statistics), station_id)
