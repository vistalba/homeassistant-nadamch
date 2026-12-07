"""Tests for setting up and unloading NADAM Switzerland."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.nadam_ch import async_remove_config_entry_device
from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN
from custom_components.nadam_ch.coordinator import NadamDataUpdateCoordinator

from .conftest import FALLBACK_URL, PRIMARY_URL, serve, setup_entry


@pytest.mark.usefixtures("mock_naz")
async def test_setup_and_unload(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    assert isinstance(config_entry.runtime_data, NadamDataUpdateCoordinator)

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retry_on_failure(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    aioclient_mock.get(PRIMARY_URL, exc=TimeoutError())
    aioclient_mock.get(FALLBACK_URL, status=502)
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retry_on_parse_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    aioclient_mock.get(PRIMARY_URL, text="garbage")
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("mock_naz")
async def test_fallback_host_used(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    text = await _valid_text()
    serve(aioclient_mock, status=500)
    aioclient_mock.get(FALLBACK_URL, text=text)
    await setup_entry(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    called = [str(call[1]) for call in aioclient_mock.mock_calls]
    assert called[:2] == [PRIMARY_URL, FALLBACK_URL]


async def _valid_text() -> str:
    from .conftest import load_fixture  # noqa: PLC0415

    return load_fixture("dataset_valid.js")


@pytest.mark.usefixtures("mock_naz")
async def test_devices_and_stale_device_removal(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    await setup_entry(hass, config_entry)
    device = device_registry.async_get_device(identifiers={(DOMAIN, "thun_be")})
    assert device is not None
    assert device.name == "Thun BE"
    assert device.manufacturer == "NEOC / NAZ"
    assert device.model == "NADAM probe"
    assert entity_registry.async_get("sensor.thun_be_ambient_dose_rate_daily_mean") is not None

    # A selected station cannot be removed manually.
    assert not await async_remove_config_entry_device(hass, config_entry, device)

    hass.config_entries.async_update_entry(
        config_entry, options={CONF_STATIONS: ["koppigen_be"], CONF_THRESHOLD: 1000}
    )
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    assert device_registry.async_get_device(identifiers={(DOMAIN, "thun_be")}) is None
    assert entity_registry.async_get("sensor.thun_be_ambient_dose_rate_daily_mean") is None
    assert device_registry.async_get_device(identifiers={(DOMAIN, "koppigen_be")}) is not None


@pytest.mark.usefixtures("mock_naz")
async def test_remove_unselected_device_allowed(
    hass: HomeAssistant, config_entry: MockConfigEntry, device_registry: dr.DeviceRegistry
) -> None:
    await setup_entry(hass, config_entry)
    orphan = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, "sion_vs")}
    )
    assert await async_remove_config_entry_device(hass, config_entry, orphan)
