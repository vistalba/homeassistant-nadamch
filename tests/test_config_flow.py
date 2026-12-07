"""Tests for the NADAM Switzerland config, reconfigure and options flows."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker
import voluptuous as vol

from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN

from .conftest import FALLBACK_URL, PRIMARY_URL, load_fixture, setup_entry


def _default(schema: vol.Schema | None, key: str) -> Any:
    """Return the default of a schema field."""
    assert schema is not None
    for marker in schema.schema:
        if marker == key:
            return marker.default()
    raise KeyError(key)


def _options(schema: vol.Schema | None) -> list[dict[str, str]]:
    """Return the selector options of the stations field."""
    assert schema is not None
    for marker, selector in schema.schema.items():
        if marker == CONF_STATIONS:
            return list(selector.config["options"])
    raise KeyError(CONF_STATIONS)


def _schema_is_empty(schema: vol.Schema | None) -> bool:
    """Return True if the schema has no fields."""
    assert schema is not None
    return len(schema.schema) == 0


def _fail(aioclient_mock: AiohttpClientMocker, **kwargs: Any) -> None:
    """Make both NEOC hosts fail."""
    aioclient_mock.clear_requests()
    aioclient_mock.get(PRIMARY_URL, **kwargs)
    aioclient_mock.get(FALLBACK_URL, **kwargs)


@pytest.mark.usefixtures("mock_naz")
async def test_user_flow_preselects_nearest_station(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}
    assert result["description_placeholders"] == {"nearest": "Koppigen BE", "count": "76"}
    schema = result["data_schema"]
    assert _default(schema, CONF_STATIONS) == ["koppigen_be"]
    options = _options(schema)
    assert len(options) == 76
    assert options[0]["value"] == "koppigen_be"
    assert options[0]["label"].startswith("Koppigen BE (")
    assert options[0]["label"].endswith(" km)")

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATIONS: ["koppigen_be", "thun_be"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "NADAM Switzerland"
    assert result["data"] == {}
    assert result["options"] == {
        CONF_STATIONS: ["koppigen_be", "thun_be"],
        CONF_THRESHOLD: 1000,
    }
    entry = result["result"]
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.koppigen_be_ambient_dose_rate_daily_mean") is not None


@pytest.mark.usefixtures("mock_naz")
async def test_user_flow_no_home_location(hass: HomeAssistant) -> None:
    hass.config.latitude, hass.config.longitude = 0, 0
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    schema = result["data_schema"]
    assert _default(schema, CONF_STATIONS) == []
    assert result["description_placeholders"] == {"nearest": "-", "count": "76"}
    options = _options(schema)
    assert options[0]["label"] == "Aadorf / Tänikon TG"


@pytest.mark.usefixtures("mock_naz")
async def test_user_flow_requires_station(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_STATIONS: []})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_STATIONS: "no_stations"}


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"status": 500}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"text": "<html>maintenance</html>"}, "invalid_response"),
    ],
)
async def test_user_flow_errors_and_recovery(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs: dict[str, Any], error: str
) -> None:
    _fail(aioclient_mock, **kwargs)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}
    assert _schema_is_empty(result["data_schema"])

    aioclient_mock.clear_requests()
    aioclient_mock.get(PRIMARY_URL, text=load_fixture("dataset_valid.js"))
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {}
    assert _default(result["data_schema"], CONF_STATIONS) == ["koppigen_be"]


async def test_user_flow_unknown_error(hass: HomeAssistant) -> None:
    with patch(
        "custom_components.nadam_ch.config_flow.NadamClient.async_get_stations",
        side_effect=RuntimeError("boom"),
    ):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["errors"] == {"base": "unknown"}


@pytest.mark.usefixtures("mock_naz")
async def test_single_instance(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


@pytest.mark.usefixtures("mock_naz")
async def test_reconfigure_flow(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    await setup_entry(hass, config_entry)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert _default(result["data_schema"], CONF_STATIONS) == ["koppigen_be", "thun_be"]

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_STATIONS: []})
    assert result["errors"] == {CONF_STATIONS: "no_stations"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_STATIONS: ["grenchen_so"]}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert config_entry.options == {CONF_STATIONS: ["grenchen_so"], CONF_THRESHOLD: 1000}
    assert hass.states.get("sensor.grenchen_so_ambient_dose_rate_daily_mean") is not None
    assert hass.states.get("sensor.koppigen_be_ambient_dose_rate_daily_mean") is None


async def test_reconfigure_flow_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    _fail(aioclient_mock, status=503)
    result = await config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reconfigure_keeps_unpublished_station(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, options={CONF_STATIONS: ["gone_xx"], CONF_THRESHOLD: 1000}
    )
    entry.add_to_hass(hass)
    aioclient_mock.get(PRIMARY_URL, text=load_fixture("dataset_valid.js"))
    result = await entry.start_reconfigure_flow(hass)
    options = _options(result["data_schema"])
    assert options[-1] == {"value": "gone_xx", "label": "gone_xx"}


@pytest.mark.usefixtures("mock_naz")
async def test_options_flow(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    await setup_entry(hass, config_entry)
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    assert _default(result["data_schema"], CONF_STATIONS) == ["koppigen_be", "thun_be"]
    assert _default(result["data_schema"], CONF_THRESHOLD) == 1000

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_STATIONS: [], CONF_THRESHOLD: 500}
    )
    assert result["errors"] == {CONF_STATIONS: "no_stations"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_STATIONS: ["koppigen_be", "jungfraujoch_vs"], CONF_THRESHOLD: 150.0},
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {
        CONF_STATIONS: ["koppigen_be", "jungfraujoch_vs"],
        CONF_THRESHOLD: 150,
    }
    assert hass.states.get("sensor.jungfraujoch_vs_ambient_dose_rate_daily_mean") is not None
    assert hass.states.get("sensor.thun_be_ambient_dose_rate_daily_mean") is None


async def test_options_flow_entry_not_loaded(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    _fail(aioclient_mock, status=500)
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY

    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "cannot_connect"

    aioclient_mock.clear_requests()
    aioclient_mock.get(PRIMARY_URL, text=load_fixture("dataset_valid.js"))
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
