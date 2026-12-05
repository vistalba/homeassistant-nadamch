"""Helpers shared by the NADAM Switzerland config flow and entities."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Literal, cast

from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import SelectOptionDict
from nadamch import Station, sort_by_distance, station_distance_km

from .const import SUPPORTED_DATA_LANGUAGES


def data_language(hass: HomeAssistant) -> Literal["de", "en", "fr", "it"]:
    """Return the NEOC dataset language matching the HA language (default German)."""
    language = (hass.config.language or "").split("-")[0].lower()
    if language in SUPPORTED_DATA_LANGUAGES:
        return cast(Literal["de", "en", "fr", "it"], language)
    return "de"


def home_location(hass: HomeAssistant) -> tuple[float, float] | None:
    """Return the configured home location, None if unset (0/0)."""
    latitude, longitude = hass.config.latitude, hass.config.longitude
    if latitude is None or longitude is None or (latitude == 0 and longitude == 0):
        return None
    return float(latitude), float(longitude)


def distance_from_home(hass: HomeAssistant, station: Station) -> float | None:
    """Return the distance between home and a station in km, rounded to 0.1."""
    location = home_location(hass)
    if location is None:
        return None
    distance = station_distance_km(station, *location)
    return None if distance is None else round(distance, 1)


def station_select_options(
    hass: HomeAssistant, stations: Iterable[Station], extra_ids: Iterable[str] = ()
) -> tuple[list[SelectOptionDict], str | None]:
    """Return selector options sorted by distance and the nearest station id.

    ``extra_ids`` are selected station identifiers that are no longer published;
    they are appended so the user can still deselect them.
    """
    location = home_location(hass)
    ordered = sort_by_distance(
        stations,
        location[0] if location else None,
        location[1] if location else None,
    )
    options: list[SelectOptionDict] = [
        SelectOptionDict(
            value=station.id,
            label=station.name if distance is None else f"{station.name} ({distance:.1f} km)",
        )
        for station, distance in ordered
    ]
    known = {station.id for station, _ in ordered}
    options.extend(
        SelectOptionDict(value=station_id, label=station_id)
        for station_id in extra_ids
        if station_id not in known
    )
    nearest = ordered[0][0].id if ordered and ordered[0][1] is not None else None
    return options, nearest
