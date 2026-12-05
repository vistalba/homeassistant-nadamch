"""The NADAM Switzerland integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from nadamch import NadamClient

from .const import CONF_STATIONS, DOMAIN, ISSUE_STATION_MISSING_PREFIX
from .coordinator import NadamConfigEntry, NadamDataUpdateCoordinator
from .helpers import data_language

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: NadamConfigEntry) -> bool:
    """Set up NADAM Switzerland from a config entry."""
    client = NadamClient(async_get_clientsession(hass), language=data_language(hass))
    coordinator = NadamDataUpdateCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    _async_remove_stale_devices(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NadamConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: NadamConfigEntry) -> None:
    """Clean up repair issues when the entry is removed."""
    registry = ir.async_get(hass)
    for domain, issue_id in list(registry.issues):
        if domain == DOMAIN and issue_id.startswith(ISSUE_STATION_MISSING_PREFIX):
            ir.async_delete_issue(hass, DOMAIN, issue_id)


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: NadamConfigEntry, device_entry: dr.DeviceEntry
) -> bool:
    """Allow manual removal of a device only if its station is no longer selected."""
    selected = set(entry.options.get(CONF_STATIONS, []))
    return not any(
        domain == DOMAIN and identifier in selected
        for domain, identifier in device_entry.identifiers
    )


def _async_remove_stale_devices(hass: HomeAssistant, entry: NadamConfigEntry) -> None:
    """Remove devices of stations that are no longer selected."""
    selected = set(entry.options.get(CONF_STATIONS, []))
    registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(registry, entry.entry_id):
        if not any(
            domain == DOMAIN and identifier in selected for domain, identifier in device.identifiers
        ):
            registry.async_update_device(device.id, remove_config_entry_id=entry.entry_id)
