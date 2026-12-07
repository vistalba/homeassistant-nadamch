"""Tests for NADAM Switzerland sensors, binary sensors and repair issues."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.sensor import ATTR_STATE_CLASS, SensorStateClass
from homeassistant.const import (
    ATTR_ATTRIBUTION,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN

from .conftest import FALLBACK_URL, load_fixture, serve, setup_entry

KOPPIGEN_SENSOR = "sensor.koppigen_be_ambient_dose_rate_daily_mean"
THUN_SENSOR = "sensor.thun_be_ambient_dose_rate_daily_mean"
KOPPIGEN_BINARY = "binary_sensor.koppigen_be_threshold_exceeded"


async def _refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Advance time past the update interval."""
    freezer.tick(timedelta(hours=1, seconds=1))
    async_fire_time_changed(hass)
    # Scheduled refreshes run as background tasks.
    await hass.async_block_till_done(wait_background_tasks=True)


def _serve(
    aioclient_mock: AiohttpClientMocker, text: str, hourly: dict[str, str] | None = None
) -> None:
    serve(aioclient_mock, daily=text, hourly=hourly)


def hourly_page(*values: str, natural_max: int = 200) -> str:
    """Return a minimal hourly page with one row per value (06.12.2026 from 00:00 UTC)."""
    rows = "".join(
        f"<tr><td>06.12.2026 {hour:02d}:00</td><td><b>{value}</b></td>"
        f"<td><b>0.5</b></td><td>-</td></tr>"
        for hour, value in enumerate(values)
    )
    return (
        f"<p>The natural range of values from the station in X is 90 nSv/h and "
        f"{natural_max} nSv/h.</p><table><tr><th>UTC</th></tr>{rows}</table>"
    )


@pytest.mark.usefixtures("mock_naz")
async def test_sensor_state_and_attributes(
    hass: HomeAssistant, config_entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    await setup_entry(hass, config_entry)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == "118.0"
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "nSv/h"
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes["measured_at"] == "2026-12-03"
    assert state.attributes["canton"] == "BE"
    assert state.attributes["station_id"] == "koppigen_be"
    assert state.attributes["level"] == "green"
    assert 0 < state.attributes["distance_km"] < 10
    assert "NEOC" in state.attributes[ATTR_ATTRIBUTION]

    entry = entity_registry.async_get(KOPPIGEN_SENSOR)
    assert entry is not None
    assert entry.unique_id == "koppigen_be_dose_rate"
    assert entry.translation_key == "dose_rate"

    thun = hass.states.get(THUN_SENSOR)
    assert thun is not None
    assert thun.state == "85.0"


@pytest.mark.usefixtures("mock_naz")
async def test_no_distance_without_home(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    hass.config.latitude, hass.config.longitude = 0, 0
    await setup_entry(hass, config_entry)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert "distance_km" not in state.attributes


@pytest.mark.usefixtures("mock_naz")
async def test_missing_reading_unavailable(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_entry(hass, config_entry)
    _serve(aioclient_mock, load_fixture("dataset_missing.js"))
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    thun = hass.states.get(THUN_SENSOR)
    assert thun is not None
    assert thun.state == STATE_UNAVAILABLE


@pytest.mark.usefixtures("mock_naz")
async def test_update_failure_and_recovery(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_entry(hass, config_entry)
    serve(aioclient_mock, status=500)
    aioclient_mock.get(FALLBACK_URL, status=500)
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    _serve(aioclient_mock, "not a dataset")
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    _serve(aioclient_mock, load_fixture("dataset_valid.js"))
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == "118.0"


async def test_station_missing_repair_issue(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    issue_registry: ir.IssueRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    valid = load_fixture("dataset_valid.js")
    without_koppigen = valid.replace('["Koppigen BE","green","118 nSv/h"],', "")
    _serve(aioclient_mock, without_koppigen)
    # Unrelated issues must be left alone.
    ir.async_create_issue(
        hass,
        "other",
        "station_missing_x",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="x",
    )
    ir.async_create_issue(
        hass,
        DOMAIN,
        "unrelated",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="x",
    )
    entry = MockConfigEntry(
        domain=DOMAIN, options={CONF_STATIONS: ["koppigen_be", "thun_be"], CONF_THRESHOLD: 1000}
    )
    await setup_entry(hass, entry)

    issue = issue_registry.async_get_issue(DOMAIN, "station_missing_koppigen_be")
    assert issue is not None
    assert issue.translation_key == "station_missing"
    assert issue.translation_placeholders == {"station": "koppigen_be"}
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    assert "measured_at" not in state.attributes

    _serve(aioclient_mock, valid)
    await _refresh(hass, freezer)
    assert issue_registry.async_get_issue(DOMAIN, "station_missing_koppigen_be") is None
    state = hass.states.get(KOPPIGEN_SENSOR)
    assert state is not None
    assert state.state == "118.0"

    # Issue is removed with the entry.
    _serve(aioclient_mock, without_koppigen)
    await _refresh(hass, freezer)
    assert issue_registry.async_get_issue(DOMAIN, "station_missing_koppigen_be") is not None
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, "station_missing_koppigen_be") is None
    assert issue_registry.async_get_issue(DOMAIN, "unrelated") is not None
    assert issue_registry.async_get_issue("other", "station_missing_x") is not None


@pytest.mark.usefixtures("mock_naz")
async def test_threshold_binary_sensor(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_entry(hass, config_entry)
    entry = entity_registry.async_get(KOPPIGEN_BINARY)
    assert entry is not None
    assert entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert hass.states.get(KOPPIGEN_BINARY) is None

    entity_registry.async_update_entity(KOPPIGEN_BINARY, disabled_by=None)
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    state = hass.states.get(KOPPIGEN_BINARY)
    assert state is not None
    assert state.state == STATE_OFF
    assert state.attributes["threshold"] == 1000
    assert state.attributes["device_class"] == "safety"

    assert state.attributes["source"] == "hourly"

    # Hourly value above the threshold, daily mean below.
    _serve(aioclient_mock, load_fixture("dataset_valid.js"), {"KOP": hourly_page("1200")})
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_BINARY)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["source"] == "hourly"

    # No hourly value: fall back to the daily mean.
    high = load_fixture("dataset_valid.js").replace(
        '["Koppigen BE","green","118 nSv/h"]', '["Koppigen BE","red","1200 nSv/h"]'
    )
    _serve(aioclient_mock, high, {"KOP": hourly_page("-")})
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_BINARY)
    assert state is not None
    assert state.state == STATE_ON
    assert state.attributes["source"] == "daily"

    # Neither hourly nor daily value.
    _serve(aioclient_mock, load_fixture("dataset_missing.js"), {"KOP": hourly_page("-")})
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_BINARY)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE


KOPPIGEN_HOURLY = "sensor.koppigen_be_ambient_dose_rate_hourly_mean"
KOPPIGEN_PRECIPITATION = "sensor.koppigen_be_precipitation_last_hour"
KOPPIGEN_NATURAL = "binary_sensor.koppigen_be_above_natural_range"


async def _enable(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    *entity_ids: str,
) -> None:
    for entity_id in entity_ids:
        entity_registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.usefixtures("mock_naz")
async def test_hourly_sensor(
    hass: HomeAssistant, config_entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    await setup_entry(hass, config_entry)
    state = hass.states.get(KOPPIGEN_HOURLY)
    assert state is not None
    assert state.state == "116.0"
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "nSv/h"
    assert state.attributes["measured_at"] == "2026-12-06T14:00:00+00:00"
    assert state.attributes["natural_range_min"] == 90.0
    assert state.attributes["natural_range_max"] == 200.0
    assert state.attributes["station_code"] == "KOP"
    assert state.attributes["remark"] is None
    entry = entity_registry.async_get(KOPPIGEN_HOURLY)
    assert entry is not None
    assert entry.unique_id == "koppigen_be_dose_rate_hourly"


@pytest.mark.usefixtures("mock_naz")
async def test_precipitation_and_natural_range(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_entry(hass, config_entry)
    for entity_id in (KOPPIGEN_PRECIPITATION, KOPPIGEN_NATURAL):
        registry_entry = entity_registry.async_get(entity_id)
        assert registry_entry is not None
        assert registry_entry.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    await _enable(hass, config_entry, entity_registry, KOPPIGEN_PRECIPITATION, KOPPIGEN_NATURAL)

    precipitation = hass.states.get(KOPPIGEN_PRECIPITATION)
    assert precipitation is not None
    assert precipitation.state == "0.0"
    assert precipitation.attributes["unit_of_measurement"] == "mm"
    assert precipitation.attributes["measured_at"] == "2026-12-06T14:00:00+00:00"
    natural = hass.states.get(KOPPIGEN_NATURAL)
    assert natural is not None
    assert natural.state == STATE_OFF
    assert natural.attributes["natural_range_max"] == 200.0

    _serve(aioclient_mock, load_fixture("dataset_valid.js"), {"KOP": hourly_page("150", "250")})
    await _refresh(hass, freezer)
    natural = hass.states.get(KOPPIGEN_NATURAL)
    assert natural is not None
    assert natural.state == STATE_ON
    precipitation = hass.states.get(KOPPIGEN_PRECIPITATION)
    assert precipitation is not None
    assert precipitation.state == "0.5"


async def test_station_without_precipitation_gauge(
    hass: HomeAssistant, mock_naz: AiohttpClientMocker, entity_registry: er.EntityRegistry
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, options={CONF_STATIONS: ["jungfraujoch_vs"], CONF_THRESHOLD: 1000}
    )
    await setup_entry(hass, entry)
    entity_id = "sensor.jungfraujoch_vs_precipitation_last_hour"
    await _enable(hass, entry, entity_registry, entity_id)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    hourly = hass.states.get("sensor.jungfraujoch_vs_ambient_dose_rate_hourly_mean")
    assert hourly is not None
    assert hourly.state != STATE_UNAVAILABLE


@pytest.mark.usefixtures("mock_naz")
async def test_hourly_failure_keeps_previous_values(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_entry(hass, config_entry)
    _serve(aioclient_mock, load_fixture("dataset_valid.js"), {"KOP": "", "THU": "garbage"})
    await _refresh(hass, freezer)
    state = hass.states.get(KOPPIGEN_HOURLY)
    assert state is not None
    assert state.state == "116.0"
    thun = hass.states.get("sensor.thun_be_ambient_dose_rate_hourly_mean")
    assert thun is not None
    assert thun.state == "116.0"


async def test_hourly_unavailable_without_previous_values(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    serve(aioclient_mock, hourly={"KOP": ""})
    await setup_entry(hass, config_entry)
    state = hass.states.get(KOPPIGEN_HOURLY)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    await _enable(hass, config_entry, entity_registry, KOPPIGEN_NATURAL, KOPPIGEN_PRECIPITATION)
    for entity_id in (KOPPIGEN_NATURAL, KOPPIGEN_PRECIPITATION):
        other = hass.states.get(entity_id)
        assert other is not None
        assert other.state == STATE_UNAVAILABLE
    # The daily mean is still shown.
    daily = hass.states.get(KOPPIGEN_SENSOR)
    assert daily is not None
    assert daily.state == "118.0"


async def test_hourly_without_natural_range(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    page = "<table><tr><td>06.12.2026 01:00</td><td>120</td><td>0</td><td>-</td></tr></table>"
    serve(aioclient_mock, hourly={"KOP": page})
    await setup_entry(hass, config_entry)
    await _enable(hass, config_entry, entity_registry, KOPPIGEN_NATURAL)
    state = hass.states.get(KOPPIGEN_NATURAL)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
