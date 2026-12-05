"""Fixtures for the NADAM Switzerland tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.nadam_ch.const import CONF_STATIONS, CONF_THRESHOLD, DOMAIN

FIXTURES = Path(__file__).parent / "fixtures"
PRIMARY_URL = "https://www.naz.ch/shared/DAY/dataset_en.js"
FALLBACK_URL = "https://naz.ch/shared/DAY/dataset_en.js"

KOPPIGEN = (47.1153, 7.6056)
UTZENSTORF = (47.1300, 7.5580)


def load_fixture(name: str) -> str:
    """Return a fixture file."""
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: Any) -> None:
    """Enable custom integrations in all tests."""
    return


@pytest.fixture(autouse=True)
def home_location(hass: HomeAssistant) -> None:
    """Place the HA home location next to Utzenstorf (between Buchegg and Koppigen)."""
    hass.config.latitude, hass.config.longitude = UTZENSTORF
    hass.config.language = "en"


@pytest.fixture
def mock_naz(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    """Serve the valid NEOC dataset."""
    aioclient_mock.get(PRIMARY_URL, text=load_fixture("dataset_valid.js"))
    return aioclient_mock


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """Return a config entry with Koppigen and Thun selected."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="NADAM Switzerland",
        data={},
        options={CONF_STATIONS: ["koppigen_be", "thun_be"], CONF_THRESHOLD: 1000},
        version=1,
        minor_version=1,
    )


async def setup_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add and set up a config entry."""
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
