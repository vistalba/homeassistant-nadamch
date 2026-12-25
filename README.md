<p align="center">
  <img src="custom_components/nadam_ch/brand/logo.png" alt="NADAM Switzerland" width="480">
</p>

# NADAM Switzerland for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
![Quality Scale](https://img.shields.io/badge/quality%20scale-platinum-8A2BE2)
![Languages](https://img.shields.io/badge/languages-en%20%7C%20de%20%7C%20fr%20%7C%20it%20%7C%20rm-D52B1E)

Custom integration that brings the **ambient gamma dose rate (nSv/h)** of all ~76 stations of the Swiss
**NADAM** network into Home Assistant: the daily and hourly means published by the
**National Emergency Operations Centre** (NEOC, German *Nationale Alarmzentrale*, NAZ) on
[naz.ch](https://www.naz.ch/en/aktuell/tagesmittelwerte) ([hourly records](https://www.naz.ch/en/aktuell/zeitverlaeufe)).

> This is a community project. It is not affiliated with or endorsed by NEOC, the Federal Office
> for Civil Protection or MeteoSwiss.

## Contents

- [NADAM vs. MeteoSwiss](#nadam-vs-meteoswiss)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Changing stations (options and reconfigure)](#changing-stations-options-and-reconfigure)
- [Entities and attributes](#entities-and-attributes)
- [Data updates](#data-updates)
- [Use cases and examples](#use-cases-and-examples)
- [Known limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Removal](#removal)
- [Migration](#migration)
- [Development](#development)

## NADAM vs. MeteoSwiss

| | NADAM (this integration) | MeteoSwiss integration |
|---|---|---|
| Operator | NEOC / NAZ (Federal Office for Civil Protection) | MeteoSwiss |
| Measures | Ambient gamma dose rate (radioactivity) in nSv/h | Weather: temperature, precipitation, wind, … |
| Stations | ~76 NADAM probes, most co-located with SwissMetNet weather stations | ~160 SwissMetNet stations |
| Purpose | Early warning of increased radioactivity | Weather observation and forecast |

Typical values in Switzerland are **80–200 nSv/h**, depending on altitude (cosmic radiation) and
geology (terrestrial radiation). Alpine stations such as Jungfraujoch or Vicosoprano read higher
than lowland stations. Short increases during rain (radon progeny wash-out) are normal.

## Features

- **All NADAM stations** – the station list is discovered dynamically from NEOC; new stations
  appear without an update of the integration.
- **Nearest-station auto-detection** – like the MeteoSwiss integration, the station closest to
  your Home Assistant home location (Haversine distance) is pre-selected.
- **Multi-station selection** – choose one, several or all stations in a single config entry.
- **Options and reconfigure flows** – add or remove stations at any time; removed stations'
  devices are cleaned up automatically.
- **Daily and hourly means** per station, plus hourly precipitation and the station's natural range.
- **Hourly statistics backfill** – every published hour is imported into the long-term
  statistics at its real time, so statistic graphs show all hours despite the twice-daily publication.
- **Hourly polling with conditional requests** (`ETag` / `Last-Modified`): unchanged files are
  answered with *304 Not Modified*, so almost no data is transferred; automatic fallback from
  `www.naz.ch` to `naz.ch`.
- **Graceful missing data** – values published as `--` make only that sensor unavailable.
- **Optional binary sensors** (disabled by default): threshold exceeded (default 1,000 nSv/h) and
  above natural range.
- **Repair issue** when a selected station is no longer published.
- **Diagnostics** download with redacted home location.
- **Five languages**: English, Deutsch, Français, Italiano, Rumantsch Grischun.
- Async client library [`nadamch`](https://github.com/vistalba/nadamch) using Home Assistant's
  shared HTTP session; strict typing; ≥ 95 % test coverage.

## Installation

Requirements: Home Assistant **2025.8** or newer and outbound HTTPS access to `www.naz.ch`.

### HACS (recommended)

1. Open **HACS** in Home Assistant.
2. Open the menu (⋮) → **Custom repositories**.
3. Add `https://github.com/vistalba/homeassistant-nadamch` with category **Integration**.
4. Search for **NADAM Switzerland**, open it and select **Download**.
5. Restart Home Assistant.

### Manual

1. Download the latest release (or clone this repository).
2. Copy `custom_components/nadam_ch` into the `custom_components` folder of your Home Assistant
   configuration directory, so that `config/custom_components/nadam_ch/manifest.json` exists.
3. Restart Home Assistant.

Home Assistant installs the Python dependency `nadamch` automatically on first setup. Until
`nadamch` is published on PyPI, `manifest.json` installs it directly from a pinned commit archive
of [github.com/vistalba/nadamch](https://github.com/vistalba/nadamch).

## Configuration

Configuration is done entirely in the UI; there is no YAML configuration.

1. Make sure your home location is set under **Settings → System → General** (it is only used to
   pre-select the nearest station and to calculate distances; it is never stored in the entry).
2. Go to **Settings → Devices & services → Add integration** and search for **NADAM Switzerland**.
3. The dialog **Select NADAM stations** lists all published stations, sorted by distance, e.g.
   `Koppigen BE (4.3 km)`. The nearest station is already selected.
4. Keep the selection or add more stations (or all of them) and select **Submit**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=nadam_ch)

### Configuration parameters

| Parameter | Where | Description | Default |
|---|---|---|---|
| Stations | Setup, options, reconfigure | NADAM stations to create devices and sensors for (multi-select, at least one) | Nearest station |
| Alert threshold | Options | Dose rate above which the *Threshold exceeded* binary sensor turns on, 1–100,000 nSv/h | 1,000 nSv/h |

Only one config entry is allowed; it can hold any number of stations.

## Changing stations (options and reconfigure)

- **Options**: *Settings → Devices & services → NADAM Switzerland → Configure*. Change the
  station selection and the alert threshold. The entry reloads automatically.
- **Reconfigure**: *⋮ → Reconfigure* on the integration entry. Re-reads the station list from
  NEOC and lets you change the selection.

Devices and entities of deselected stations are removed automatically. Selected stations that
are no longer published stay in the list so that you can deselect them.

## Entities and attributes

For every selected station a **device** named after the station (e.g. *Koppigen BE*, manufacturer
*NEOC / NAZ*, model *NADAM probe*) is created with these entities:

| Entity | Example entity ID | Description |
|---|---|---|
| Ambient dose rate (daily mean) | `sensor.koppigen_be_ambient_dose_rate_daily_mean` | Daily mean ambient gamma dose rate in **nSv/h**, state class *measurement*, icon `mdi:radioactive` |
| Ambient dose rate (hourly mean) | `sensor.koppigen_be_ambient_dose_rate_hourly_mean` | Most recent hourly mean in **nSv/h** |
| Precipitation (hourly) (disabled by default) | `sensor.koppigen_be_precipitation_hourly` | Precipitation in **mm** of the hour of the hourly mean; unavailable for stations without rain gauge (e.g. Jungfraujoch) |
| Threshold exceeded (binary sensor, disabled by default) | `binary_sensor.koppigen_be_threshold_exceeded` | Device class *safety*; `on` when the hourly mean (fallback: daily mean) is above the alert threshold |
| Above natural range (binary sensor, disabled by default) | `binary_sensor.koppigen_be_above_natural_range` | Device class *problem*; `on` when the hourly mean is above the station's natural range |

Daily mean sensor attributes:

| Attribute | Example | Description |
|---|---|---|
| `measured_at` | `2026-12-03` | Report date of the daily mean (ISO date) |
| `canton` | `BE` | Canton code; empty for Vaduz (Liechtenstein) |
| `station_id` | `koppigen_be` | Stable station identifier |
| `level` | `green` | NEOC colour class: `blue` < 100, `green` 100–200, `lightgreen` 200–300, `yellow` 300–400, `orange` 400–500, `red` > 500 nSv/h |
| `distance_km` | `4.3` | Distance from your home location (only if set) |

Hourly mean sensor attributes:

| Attribute | Example | Description |
|---|---|---|
| `measured_at` | `2026-12-06T14:00:00+00:00` | Start of the hour (UTC) |
| `natural_range_min` / `natural_range_max` | `90` / `200` | Natural range of the station in nSv/h |
| `station_code` | `KOP` | NEOC station code |
| `remark` | | NEOC remark for the hour, if any |

The precipitation sensor has `measured_at`. *Threshold exceeded* has `threshold` (nSv/h) and
`source` (`hourly` or `daily`); *Above natural range* has `natural_range_max`.

### Supported stations

All stations of the NEOC daily mean map, currently 76, among them Adelboden BE, Basel / Binningen BL,
Bern / Zollikofen BE, Beznau AG, Genève-Cointrin GE, Gösgen SO, Jungfraujoch VS, Koppigen BE,
Leibstadt AG, Lugano TI, Mühleberg BE, Säntis AI, Vaduz (FL), Zürich / Fluntern ZH and many more.

## Data updates

- NEOC measures every 10 minutes and publishes **daily means** once per day and the **hourly
  means of the last three days** per station twice per day (around 08:00 and 15:00).
- The integration polls **every hour**: one request for the daily dataset plus one per selected
  station for its hourly page, all conditional, so unchanged files cost a *304 Not Modified*
  answer only. At most 4 requests run in parallel.
- If the hourly page of one station fails, that station keeps its previous hourly values; the
  other stations are not affected.
- If the daily dataset is unreachable, all entities become unavailable until the next successful poll; Home
  Assistant logs this once and logs again when the connection recovers.

### Hourly statistics (backfill)

Because NEOC publishes hourly means only twice a day, the hourly sensor jumps from one publication
to the next and its history shows steps instead of the individual hours. The integration therefore
also imports **every published hour into Home Assistant's long-term statistics**:

| Statistic ID | Content |
|---|---|
| `nadam_ch:<station_id>_dose_rate_hourly` | Hourly mean in nSv/h (mean = min = max) |
| `nadam_ch:<station_id>_precipitation_hourly` | Precipitation per hour in mm (sum; not for stations without rain gauge) |

- After each publication the hours since the last import (e.g. 08:00–15:00) are filled in
  retroactively at their real time. NEOC keeps three days, so gaps of up to three days (e.g. Home
  Assistant offline) are filled as well; hours NEOC fills in late are corrected.
- Show them with the **Statistics graph** card (period *hour*, stat type *mean*, or *change* for
  precipitation) or the **Statistic** card. Search for the station name, e.g.
  *Koppigen BE Ambient dose rate (hourly mean)* (the name follows the language of your instance).
- The statistics are kept when a station is deselected or the integration is removed; delete
  them under *Developer tools → Statistics* if no longer needed.
- Requires the `recorder` (part of `default_config`); without it nothing is imported.

```yaml
type: statistics-graph
title: Koppigen BE (hourly)
period: hour
days_to_show: 3
stat_types: [mean]
chart_type: line
entities:
  - nadam_ch:koppigen_be_dose_rate_hourly
```

For near real-time 10-minute values and alarms use the official *Alertswiss* app and
[naz.ch](https://www.naz.ch).

## Use cases and examples

- Plot the dose rate of your nearest station in a history or statistics graph.
- Compare stations across Switzerland on a dashboard.
- Get notified if the dose rate is unusually high (or enable *Above natural range*):

```yaml
automation:
  - alias: "NADAM: dose rate above 300 nSv/h"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.koppigen_be_ambient_dose_rate_hourly_mean
        above: 300
    actions:
      - action: notify.mobile_app_phone
        data:
          title: "Radioactivity"
          message: >-
            {{ state_attr('sensor.koppigen_be_ambient_dose_rate_hourly_mean', 'friendly_name') }}:
            {{ states('sensor.koppigen_be_ambient_dose_rate_hourly_mean') }} nSv/h
            ({{ state_attr('sensor.koppigen_be_ambient_dose_rate_hourly_mean', 'measured_at') }})
```

- Or enable the *Threshold exceeded* binary sensor and trigger on it turning `on`.

## Known limitations

- Hourly means are published only twice per day, so the newest hourly value can be several
  hours old; daily means lag by up to one day.
- NEOC has no official API. The integration reads the files behind the public daily mean map and
  the hourly record pages;
  if NEOC changes its website, the integration may need an update (you get an
  *invalid response* error).
- Station coordinates are not published by NEOC; they come from a curated table in `nadamch`.
  New stations work immediately but show no distance until the table is updated.
- A renamed station is treated as a new station.
- This integration is **not** an official warning system. In an emergency follow the
  instructions of the authorities (Alertswiss, radio).

## Troubleshooting

| Symptom | Cause / solution |
|---|---|
| *Cannot connect to the NEOC website* during setup | Check internet access and DNS for `www.naz.ch`; select **Submit** to retry |
| *The NEOC data could not be interpreted* | NEOC changed its format; open an issue with diagnostics attached |
| Entry shows *Failed to set up, will retry* | NEOC was unreachable at start-up; Home Assistant retries automatically |
| A sensor is *unavailable* while others work | NEOC published `--` for this station (probe maintenance) |
| Repair issue *station no longer published* | Station removed by NEOC; deselect it in the options if it does not return |
| No station pre-selected | Your home location is not set |

### Debug logging

```yaml
logger:
  default: warning
  logs:
    custom_components.nadam_ch: debug
    nadamch: debug
```

Or use **Enable debug logging** on the integration page, reproduce the problem and then
**Disable debug logging** to download the log.

### Diagnostics

*Settings → Devices & services → NADAM Switzerland → ⋮ → Download diagnostics*. The file contains
the options, last update status and the selected station readings; your home coordinates are
redacted. Attach it to [issues](https://github.com/vistalba/homeassistant-nadamch/issues).

## Removal

1. *Settings → Devices & services → NADAM Switzerland → ⋮ → Delete*. All devices, entities and
   repair issues of the integration are removed.
2. With HACS: open the integration in HACS and select **Remove**; manually: delete
   `config/custom_components/nadam_ch`.
3. Restart Home Assistant.

## Migration

- From REST/scrape sensors: install this integration, select the same stations, update your
  dashboards and automations to the new entity IDs and then delete the old sensors.
- Entity unique IDs (`<station_id>_dose_rate`, `<station_id>_dose_rate_hourly`, …) are stable across versions and renames, so the
  history is preserved when you rename entities.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and the functional specification
[FSD-nadam-ch.md](FSD-nadam-ch.md).

## License

MIT – see [LICENSE](LICENSE). Data © NEOC / NAZ, Federal Office for Civil Protection.
