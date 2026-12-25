"""Tests for the hourly statistics backfill."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder.core import Recorder
from homeassistant.components.recorder.statistics import (
    list_statistic_ids,
    statistics_during_period,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.recorder import get_instance
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN

from .conftest import UTZENSTORF, load_fixture, serve, setup_entry

DOSE = "nadam_ch:koppigen_be_dose_rate_hourly"
RAIN = "nadam_ch:koppigen_be_precipitation_hourly"
JUN_DOSE = "nadam_ch:jungfraujoch_vs_dose_rate_hourly"
JUN_RAIN = "nadam_ch:jungfraujoch_vs_precipitation_hourly"
START = datetime(2026, 12, 1, tzinfo=UTC)
END = datetime(2026, 12, 8, tzinfo=UTC)


# The recorder must start before hass: override the autouse fixtures of conftest.
@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(
    recorder_mock: Recorder, enable_custom_integrations: Any
) -> None:
    """Enable custom integrations after the recorder fixture."""
    return


@pytest.fixture(autouse=True)
def home_location(recorder_mock: Recorder, hass: HomeAssistant) -> None:
    """Set the home location after the recorder fixture."""
    hass.config.latitude, hass.config.longitude = UTZENSTORF
    hass.config.language = "en"


def page(rows: list[tuple[int, str, str]]) -> str:
    """Return an hourly page; rows are (hour on 06.12.2026, nSv/h, mm)."""
    cells = "".join(
        f"<tr><td>06.12.2026 {hour:02d}:00</td><td><b>{dose}</b></td>"
        f"<td><b>{rain}</b></td><td>-</td></tr>"
        for hour, dose, rain in rows
    )
    return (
        "<p>The natural range of values from the station in X is 90 nSv/h and 200 nSv/h.</p>"
        f"<table><tr><th>UTC</th></tr>{cells}</table>"
    )


def entry(*stations: str) -> MockConfigEntry:
    """Return a config entry for the given stations."""
    return MockConfigEntry(
        domain=DOMAIN, options={CONF_STATIONS: list(stations), CONF_THRESHOLD: 1000}
    )


async def stats(hass: HomeAssistant, statistic_id: str) -> list[dict[str, Any]]:
    """Return the stored hourly statistics of one statistic id."""
    await async_wait_recording_done(hass)
    result = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        START,
        END,
        {statistic_id},
        "hour",
        None,
        {"mean", "min", "max", "state", "sum"},
    )
    return [dict(row) for row in result.get(statistic_id, [])]


async def refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Advance time past the update interval."""
    freezer.tick(timedelta(hours=1, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_backfill_all_published_hours(
    recorder_mock: Recorder, hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    serve(aioclient_mock)
    await setup_entry(hass, entry("koppigen_be", "jungfraujoch_vs"))

    dose = await stats(hass, DOSE)
    assert len(dose) == 63
    assert dose[0]["start"] == datetime(2026, 12, 4, tzinfo=UTC).timestamp()
    assert dose[-1]["start"] == datetime(2026, 12, 6, 14, tzinfo=UTC).timestamp()
    assert dose[-1]["mean"] == dose[-1]["min"] == dose[-1]["max"] == 116.0

    rain = await stats(hass, RAIN)
    assert len(rain) == 63
    assert rain[-1]["sum"] == sum(row["state"] for row in rain)

    # Jungfraujoch has no rain gauge: only the dose rate is imported.
    assert len(await stats(hass, JUN_DOSE)) > 0
    assert await stats(hass, JUN_RAIN) == []

    ids = {
        item["statistic_id"]: item
        for item in await get_instance(hass).async_add_executor_job(list_statistic_ids, hass)
    }
    assert ids[DOSE]["name"] == "Koppigen BE Ambient dose rate (hourly mean)"
    assert ids[RAIN]["name"] == "Koppigen BE Precipitation (hourly)"
    assert ids[DOSE]["statistics_unit_of_measurement"] == "nSv/h"
    assert ids[RAIN]["statistics_unit_of_measurement"] == "mm"
    assert ids[RAIN]["has_sum"] is True


async def test_new_hours_continue_sum_and_late_values(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    serve(aioclient_mock, hourly={"KOP": page([(8, "110", "1.0"), (9, "--", "0.5")])})
    await setup_entry(hass, entry("koppigen_be"))
    assert [row["mean"] for row in await stats(hass, DOSE)] == [110.0]
    assert [row["sum"] for row in await stats(hass, RAIN)] == [1.0, 1.5]

    # Unchanged page: nothing new is imported.
    await refresh(hass, freezer)
    assert len(await stats(hass, DOSE)) == 1

    # Next publication: hour 9 filled in late, hours 10 to 14 added.
    serve(
        aioclient_mock,
        hourly={
            "KOP": page(
                [(8, "110", "1.0"), (9, "111", "0.5")]
                + [(hour, str(100 + hour), "0.0") for hour in range(10, 15)]
                + [(15, "-", "-")]
            )
        },
    )
    await refresh(hass, freezer)
    dose = await stats(hass, DOSE)
    assert [row["mean"] for row in dose] == [110.0, 111.0, 110.0, 111.0, 112.0, 113.0, 114.0]
    rain = await stats(hass, RAIN)
    assert len(rain) == 7
    assert rain[-1]["sum"] == 1.5


async def test_restart_continues_from_stored_sum(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    serve(aioclient_mock, hourly={"KOP": page([(8, "110", "1.0"), (9, "111", "2.0")])})
    config_entry = entry("koppigen_be")
    await setup_entry(hass, config_entry)
    await async_wait_recording_done(hass)

    # A fresh importer after a reload reads the last sum from the database.
    serve(
        aioclient_mock,
        hourly={"KOP": page([(8, "110", "1.0"), (9, "111", "2.0"), (10, "112", "0.5")])},
    )
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert [row["sum"] for row in await stats(hass, RAIN)] == [1.0, 3.0, 3.5]
    assert len(await stats(hass, DOSE)) == 3


async def test_station_without_hourly_values(
    recorder_mock: Recorder, hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    serve(aioclient_mock, hourly={"KOP": page([(8, "--", "-")])})
    await setup_entry(hass, entry("koppigen_be"))
    assert await stats(hass, DOSE) == []
    assert await stats(hass, RAIN) == []


async def test_statistic_names_follow_instance_language(
    recorder_mock: Recorder, hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    hass.config.language = "de"
    serve(aioclient_mock)
    aioclient_mock.get(
        "https://www.naz.ch/shared/DAY/dataset_de.js", text=load_fixture("dataset_valid.js")
    )
    aioclient_mock.get(
        "https://www.naz.ch/shared/HOUR/KOP_de.html", text=load_fixture("hourly_KOP.html")
    )
    await setup_entry(hass, entry("koppigen_be"))
    await async_wait_recording_done(hass)
    ids = {
        item["statistic_id"]: item
        for item in await get_instance(hass).async_add_executor_job(list_statistic_ids, hass)
    }
    assert ids[DOSE]["name"] == "Koppigen BE Ortsdosisleistung (Stundenmittel)"
    assert ids[RAIN]["name"] == "Koppigen BE Niederschlag (stündlich)"


async def test_no_hourly_data_imports_nothing(
    recorder_mock: Recorder, hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    serve(aioclient_mock, hourly={"KOP": ""})
    await setup_entry(hass, entry("koppigen_be"))
    assert await stats(hass, DOSE) == []
