"""Config flow for the NADAM Switzerland integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
from nadamch import NadamClient, NadamConnectionError, NadamParseError, Station
import voluptuous as vol

from .const import (
    CONF_STATIONS,
    CONF_THRESHOLD,
    DEFAULT_THRESHOLD,
    DOMAIN,
    LOGGER,
    MAX_THRESHOLD,
    MIN_THRESHOLD,
)
from .coordinator import NadamConfigEntry
from .helpers import data_language, station_select_options

TITLE = "NADAM Switzerland"


async def _async_fetch_stations(hass: HomeAssistant) -> tuple[list[Station], dict[str, str]]:
    """Fetch the current station list; return the stations and form errors."""
    client = NadamClient(async_get_clientsession(hass), language=data_language(hass))
    try:
        return await client.async_get_stations(), {}
    except NadamConnectionError:
        return [], {"base": "cannot_connect"}
    except NadamParseError:
        return [], {"base": "invalid_response"}
    except Exception:  # noqa: BLE001
        LOGGER.exception("Unexpected error while fetching NADAM stations")
        return [], {"base": "unknown"}


def _stations_schema(
    hass: HomeAssistant,
    stations: list[Station],
    default: list[str] | None,
    extra_ids: list[str] | None = None,
) -> tuple[vol.Schema, str | None]:
    """Return the station multi-select schema and the nearest station id."""
    options, nearest = station_select_options(hass, stations, extra_ids or [])
    if default is None:
        default = [nearest] if nearest else []
    schema = vol.Schema(
        {
            vol.Required(CONF_STATIONS, default=default): SelectSelector(
                SelectSelectorConfig(
                    options=options,
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                    sort=False,
                )
            )
        }
    )
    return schema, nearest


def _nearest_name(stations: list[Station], nearest: str | None) -> str:
    """Return the name of the nearest station for the form description."""
    for station in stations:
        if station.id == nearest:
            return station.name
    return "-"


class NadamConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for NADAM Switzerland."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: NadamConfigEntry) -> NadamOptionsFlow:
        """Return the options flow."""
        return NadamOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Select the stations; the nearest station is pre-selected."""
        stations, errors = await _async_fetch_stations(self.hass)
        if stations and user_input is not None and CONF_STATIONS in user_input:
            selected: list[str] = user_input[CONF_STATIONS]
            if selected:
                return self.async_create_entry(
                    title=TITLE,
                    data={},
                    options={CONF_STATIONS: selected, CONF_THRESHOLD: DEFAULT_THRESHOLD},
                )
            errors[CONF_STATIONS] = "no_stations"

        if not stations:
            return self.async_show_form(step_id="user", data_schema=vol.Schema({}), errors=errors)
        schema, nearest = _stations_schema(self.hass, stations, None)
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "nearest": _nearest_name(stations, nearest),
                "count": str(len(stations)),
            },
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the selected stations of an existing entry."""
        entry = self._get_reconfigure_entry()
        current: list[str] = list(entry.options.get(CONF_STATIONS, []))
        stations, errors = await _async_fetch_stations(self.hass)
        if stations and user_input is not None and CONF_STATIONS in user_input:
            selected: list[str] = user_input[CONF_STATIONS]
            if selected:
                return self.async_update_reload_and_abort(
                    entry, options={**entry.options, CONF_STATIONS: selected}
                )
            errors[CONF_STATIONS] = "no_stations"

        if not stations:
            return self.async_show_form(
                step_id="reconfigure", data_schema=vol.Schema({}), errors=errors
            )
        schema, _ = _stations_schema(self.hass, stations, current, current)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=schema,
            errors=errors,
            description_placeholders={"count": str(len(stations))},
        )


class NadamOptionsFlow(OptionsFlowWithReload):
    """Handle the options of NADAM Switzerland (stations and alert threshold)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage the options."""
        entry: NadamConfigEntry = self.config_entry
        errors: dict[str, str] = {}
        coordinator = getattr(entry, "runtime_data", None)
        if coordinator is not None and coordinator.data is not None:
            stations = coordinator.data.daily.stations
        else:
            stations, errors = await _async_fetch_stations(self.hass)
            if not stations:
                return self.async_abort(reason=errors["base"])

        if user_input is not None:
            selected: list[str] = user_input.get(CONF_STATIONS, [])
            if selected:
                return self.async_create_entry(
                    data={
                        CONF_STATIONS: selected,
                        CONF_THRESHOLD: int(user_input[CONF_THRESHOLD]),
                    }
                )
            errors[CONF_STATIONS] = "no_stations"

        current: list[str] = list(entry.options.get(CONF_STATIONS, []))
        schema, _ = _stations_schema(self.hass, stations, current, current)
        schema = schema.extend(
            {
                vol.Required(
                    CONF_THRESHOLD,
                    default=entry.options.get(CONF_THRESHOLD, DEFAULT_THRESHOLD),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_THRESHOLD,
                        max=MAX_THRESHOLD,
                        step=1,
                        mode=NumberSelectorMode.BOX,
                        unit_of_measurement="nSv/h",
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
