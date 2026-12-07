"""Constants for the NADAM Switzerland integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Final

DOMAIN: Final = "nadam_ch"
LOGGER = logging.getLogger(__package__)

CONF_STATIONS: Final = "stations"
CONF_THRESHOLD: Final = "threshold"

DEFAULT_THRESHOLD: Final = 1000
MIN_THRESHOLD: Final = 1
MAX_THRESHOLD: Final = 100_000

UNIT_NSVH: Final = "nSv/h"

# Hourly means are published twice a day; conditional requests (HTTP 304) keep
# hourly polling cheap while picking up new data within one hour.
UPDATE_INTERVAL: Final = timedelta(hours=1)

ATTR_CANTON: Final = "canton"
ATTR_DISTANCE_KM: Final = "distance_km"
ATTR_LEVEL: Final = "level"
ATTR_MEASURED_AT: Final = "measured_at"
ATTR_STATION_ID: Final = "station_id"
ATTR_THRESHOLD: Final = "threshold"
ATTR_NATURAL_RANGE_MIN: Final = "natural_range_min"
ATTR_NATURAL_RANGE_MAX: Final = "natural_range_max"
ATTR_REMARK: Final = "remark"
ATTR_STATION_CODE: Final = "station_code"
ATTR_SOURCE: Final = "source"

MANUFACTURER: Final = "NEOC / NAZ"
MODEL: Final = "NADAM probe"
ATTRIBUTION: Final = "Data provided by the National Emergency Operations Centre (NEOC)"
CONFIGURATION_URL: Final = "https://www.naz.ch/en/aktuell/tagesmittelwerte"

ISSUE_STATION_MISSING_PREFIX: Final = "station_missing_"

SUPPORTED_DATA_LANGUAGES: Final = ("de", "en", "fr", "it")
