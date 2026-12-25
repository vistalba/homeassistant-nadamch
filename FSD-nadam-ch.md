# Functional Specification Document — NADAM Switzerland for Home Assistant

| Field | Value |
|---|---|
| Document ID | FSD-nadam-ch |
| Version | 1.1 |
| Status | Approved for implementation |
| Date | 2026-12-07 |
| Product | NADAM Switzerland custom integration for Home Assistant (domain nadam_ch) and its asynchronous client library |

---

## 1. Introduction

### 1.1 Purpose

This document specifies the functional behaviour of the "NADAM Switzerland" custom integration for Home Assistant. The integration exposes the daily and hourly mean ambient gamma dose rate (in nanosievert per hour, nSv/h) published by the Swiss National Emergency Operations Centre (NEOC, German: Nationale Alarmzentrale, NAZ) for every station of the NADAM monitoring network. The audience is developers, testers (QA) and reviewers of the integration and of its client library.

### 1.2 Scope

In scope:

- An asynchronous, strictly typed client library that retrieves and interprets the public NEOC daily mean dataset and the hourly time series per station, and enriches each station with geographic coordinates and its NEOC station code.
- A Home Assistant integration with UI-based setup, nearest-station suggestion, multi-station selection, options and reconfiguration flows, sensors, an optional threshold binary sensor, diagnostics, repair issues and translations in five languages.
- Brand assets (icon and logo) for the integration.

Out of scope (Won't for release 1.0):

- Ten-minute raw values (only the published daily and hourly means are consumed).
- Historical back-filling of past days.
- Other radiation networks (for example MADUK, URAnet, RADAIR) and MeteoSwiss weather data.
- Push notifications or automations shipped by the integration itself (users build these with standard Home Assistant automations).

### 1.3 Definitions, Acronyms & Abbreviations

| Term | Definition |
|---|---|
| NADAM | Netz für automatische Dosisleistungsalarmierung und -messung — the Swiss network of ~76 ambient dose rate probes operated by NEOC, largely co-located with MeteoSwiss SwissMetNet stations |
| NEOC / NAZ | National Emergency Operations Centre (Nationale Alarmzentrale), part of the Federal Office for Civil Protection |
| nSv/h | Nanosievert per hour, unit of ambient dose equivalent rate |
| Daily mean | The 24-hour average dose rate per station that NEOC publishes once per day together with a report date |
| Hourly mean | The one-hour average dose rate per station; NEOC publishes the last three days of hourly means per station twice a day (08:00 and 15:00 local time) together with precipitation and remarks |
| Natural range | Lower and upper bound of the dose rate that NEOC considers natural for a station |
| Station code | Three-letter NEOC code of a station (for example KOP for Koppigen BE) used for the hourly time series |
| Conditional request | HTTP request that the server answers with "not modified" and no content if the file has not changed since the last request |
| Station | One NADAM probe, identified by its published name, which ends with a two-letter canton code (for example "Koppigen BE") |
| Canton | Swiss federal state, two-letter code; the Liechtenstein station Vaduz carries no canton code |
| Report date | Calendar date that NEOC attaches to the published daily means |
| Level | Colour class published by NEOC per value (blue, green, light green, yellow, orange, red) |
| HA | Home Assistant |
| Config entry | The persistent configuration object HA creates for an integration instance |
| Coordinator | The shared HA polling component that fetches data once for all entities |
| Options flow | HA dialog to change settings of an existing config entry |
| Reconfigure flow | HA dialog started from the integration page to change the core configuration of an existing entry |
| Quality Scale | The Home Assistant Integration Quality Scale (Bronze, Silver, Gold, Platinum) |
| HACS | Home Assistant Community Store |
| Haversine | Great-circle distance formula on a sphere with mean Earth radius 6,371 km |
| MoSCoW | Must, Should, Could, Won't prioritisation |

### 1.4 References

| Document | Version | Location |
|---|---|---|
| NEOC daily mean values page | live | https://www.naz.ch/en/aktuell/tagesmittelwerte |
| NEOC records (hourly time series) page | live | https://www.naz.ch/en/aktuell/zeitverlaeufe |
| NEOC website (fallback host) | live | https://naz.ch |
| HA Integration Quality Scale | current | https://contributors.home-assistant.io/core/quality-scale/ |
| FSD skill specification | main | https://github.com/rahmat1929/skill-functional-specification-document |
| HA integration development skill (fork) | main | https://github.com/vistalba/aurora-smart-home/tree/main/ha-integration-dev |
| Reference client library | master | https://github.com/vistalba/hamsclientfork |
| Reference HA integration | master | https://github.com/vistalba/homeassistant-meteoswiss |
| API and data model details | n/a | Not part of this FSD; documented in the source code and README of the repository |

### 1.5 Document Conventions

- The keywords SHALL / MUST denote mandatory requirements, SHOULD denotes a recommended requirement that may be omitted with justification, MAY / COULD denotes an optional requirement, and WON'T denotes something excluded from this release (RFC 2119 style).
- Requirement identifiers follow the pattern PREFIX-section.subsection.number: FR for functional, UC for use cases, UI for interface, NFR for non-functional requirements, BR for business rules attached to a requirement.
- Priorities use MoSCoW: Must, Should, Could, Won't.
- Acceptance criteria use the GIVEN / WHEN / THEN form.
- Error codes use the pattern CATEGORY_NNN.

---

## 2. Product Overview

### 2.1 Product Perspective

The integration is a self-contained extension of a Home Assistant installation. It depends on one external system, the public NEOC website, and on HA core services (configuration, entity registry, device registry, issue registry, shared HTTP session).

```mermaid
flowchart LR
    User((HA user)) -->|configures via UI| HA[Home Assistant core]
    HA -->|loads| INT[NADAM Switzerland integration]
    INT -->|uses| CLI[Async NADAM client library]
    CLI -->|HTTPS GET every hour, conditional| NEOC[(NEOC website www.naz.ch)]
    CLI -.->|fallback| NEOC2[(NEOC fallback host naz.ch)]
    INT -->|entities and devices| HA
    HA -->|dashboards, history, automations| User
```

### 2.2 Product Functions (High-Level)

- PF-1 Discover all currently published NADAM stations dynamically.
- PF-2 Suggest the station closest to the HA home location.
- PF-3 Let the user select one, several or all stations.
- PF-4 Poll the daily mean dataset and the hourly time series of the selected stations once per hour with conditional requests.
- PF-5 Present a daily mean and an hourly mean dose rate sensor per selected station, grouped under one device per station, with report date, canton and natural range metadata.
- PF-6 Optionally signal when a station exceeds a dose rate threshold (default 1,000 nSv/h) or its natural range, and optionally show hourly precipitation.
- PF-7 Allow stations to be added or removed after setup.
- PF-8 Provide diagnostics, repair issues and full localisation (en, de, fr, it, rm).

### 2.3 User Classes & Characteristics

| User class | Characteristics | Primary needs |
|---|---|---|
| Home owner (primary persona "Anna") | Runs HA at home, non-technical, Swiss resident | One-click setup with the nearest station, readable values, history graph |
| Power user / automator ("Marco") | Builds dashboards and automations | Several stations, stable entity IDs, threshold signal, attributes for templating |
| Civil-protection hobbyist ("Corina") | Monitors the whole country, Romansh speaker | All 76 stations at once, Romansh UI, metadata (canton, report date) |
| Integration maintainer | Python developer | Strict typing, testable client, diagnostics, clear error codes |

### 2.4 Operating Environment

- Home Assistant 2025.8 or later, on any supported installation type (OS, Container, Supervised, Core).
- Python version as mandated by the installed HA release (3.13 or later).
- Outbound HTTPS access to www.naz.ch and naz.ch.
- Installation through HACS (custom repository) or manual copy into the custom components folder.

### 2.5 Constraints

- C-1 NEOC offers no documented public API; the integration SHALL consume the publicly reachable dataset that backs the NEOC daily mean map and SHALL tolerate format drift gracefully.
- C-2 NEOC publishes daily means once per day and hourly means twice per day; the integration SHALL NOT poll more often than once per hour and SHALL use conditional requests so that unchanged files are not transferred again.
- C-3 The dataset carries neither station identifiers nor coordinates; identifiers are derived from station names and coordinates come from a curated table maintained with the integration.
- C-4 The integration SHALL NOT require credentials, an account or an API key.
- C-5 Only the HA shared HTTP session may be used for network traffic.

### 2.6 Assumptions & Dependencies

- A-1 Station names are stable over time; a renamed station is treated as a new station.
- A-2 The report date is published in day.month.year format.
- A-3 Missing readings are published as a single or double dash or an empty value.
- A-6 The Home Assistant recorder accepts statistics for past hours from an integration.
- A-5 The hourly time series is available per station under its NEOC station code; hourly timestamps are in UTC.
- A-4 The HA home location (latitude/longitude) is configured; if it is not, no nearest-station suggestion is made.
- D-1 Availability of the NEOC website.
- D-2 HA core helpers: data update coordinator, selectors, device/entity/issue registries, diagnostics.

---

## 3. Functional Requirements

### 3.1 Feature Breakdown

#### FR-3.1 Station Discovery

##### FR-3.1.1: Dynamic station discovery

| Field | Value |
|---|---|
| ID | FR-3.1.1 |
| Title | Dynamic station discovery |
| Description | The system SHALL obtain the complete list of NADAM stations from the current NEOC daily mean dataset at configuration time and at every poll, without relying on a hard-coded station list for availability. |
| Priority | Must |
| Source | Stakeholder request, PF-1 |
| Dependencies | None |

Acceptance Criteria:

- GIVEN the NEOC dataset lists 76 stations, WHEN the config flow opens, THEN all 76 stations are offered for selection.
- GIVEN NEOC adds a 77th station, WHEN the options flow opens, THEN the new station is offered without a software update.
- GIVEN a station name not present in the coordinate table, WHEN stations are listed, THEN it is still offered, without a distance.

Business Rules:

- BR-3.1.1a: The station identifier SHALL be the station name transliterated to lowercase ASCII (umlauts expanded, accents removed) with every run of non-alphanumeric characters replaced by a single underscore, for example "Koppigen BE" becomes koppigen_be.
- BR-3.1.1b: The canton SHALL be the trailing two-letter uppercase token of the station name; if absent, the canton is unknown.
- BR-3.1.1c: Station names SHALL be trimmed of surrounding whitespace.

##### FR-3.1.2: Primary and fallback host

| Field | Value |
|---|---|
| ID | FR-3.1.2 |
| Title | Primary and fallback host |
| Description | The system SHALL request the dataset from www.naz.ch first and SHALL retry once against naz.ch when the primary request fails with a connection error, timeout or HTTP error status. |
| Priority | Must |
| Source | Stakeholder request |
| Dependencies | FR-3.1.1 |

Acceptance Criteria:

- GIVEN the primary host times out, WHEN a poll runs, THEN the fallback host is queried in the same poll and its data is used.
- GIVEN both hosts fail, WHEN a poll runs, THEN the poll fails with error NET_001 and entities become unavailable.

Business Rules:

- BR-3.1.2a: A parse failure on a successful response SHALL NOT trigger the fallback, because both hosts serve the same file.

##### FR-3.1.3: Station coordinates

| Field | Value |
|---|---|
| ID | FR-3.1.3 |
| Title | Station coordinates |
| Description | The client library SHALL enrich every known station with WGS84 latitude and longitude from a curated table covering all stations published at release time. |
| Priority | Must |
| Source | Nearest-station UX of the reference MeteoSwiss integration |
| Dependencies | FR-3.1.1 |

Acceptance Criteria:

- GIVEN the release-time dataset, WHEN stations are parsed, THEN every station has coordinates inside the bounding box of Switzerland and Liechtenstein.

#### FR-3.2 Nearest-Station Suggestion

##### FR-3.2.1: Nearest station pre-selection

| Field | Value |
|---|---|
| ID | FR-3.2.1 |
| Title | Nearest station pre-selection |
| Description | The config flow SHALL compute the Haversine distance from the HA home location to every station with coordinates and SHALL pre-select the closest station. |
| Priority | Must |
| Source | Stakeholder request, reference MeteoSwiss integration |
| Dependencies | FR-3.1.3 |

Acceptance Criteria:

- GIVEN the HA home location is at the Koppigen probe, WHEN the config flow opens, THEN "Koppigen BE" is pre-selected.
- GIVEN the HA home location is in Utzenstorf (between Buchegg and Koppigen), WHEN the config flow opens, THEN "Koppigen BE" is pre-selected.
- GIVEN no station has coordinates, WHEN the config flow opens, THEN no station is pre-selected.

Business Rules:

- BR-3.2.1a: Distances SHALL be shown in kilometres rounded to one decimal.
- BR-3.2.1b: The home location SHALL NOT be stored in the config entry.

##### FR-3.2.2: Distance-sorted selection list

| Field | Value |
|---|---|
| ID | FR-3.2.2 |
| Title | Distance-sorted selection list |
| Description | The station list SHALL be sorted by ascending distance; stations without coordinates SHALL follow, sorted alphabetically. |
| Priority | Should |
| Source | Stakeholder request |
| Dependencies | FR-3.2.1 |

Acceptance Criteria:

- GIVEN a home location in Bern, WHEN the list is shown, THEN "Bern / Zollikofen BE" is first.

#### FR-3.3 Configuration

##### FR-3.3.1: Multi-station selection

| Field | Value |
|---|---|
| ID | FR-3.3.1 |
| Title | Multi-station selection |
| Description | The user SHALL be able to select one, several or all stations in a single multi-select field. |
| Priority | Must |
| Source | Stakeholder request, PF-3 |
| Dependencies | FR-3.1.1 |

Acceptance Criteria:

- GIVEN the config flow form, WHEN the user submits three stations, THEN one entry with three stations is created.
- GIVEN the config flow form, WHEN the user submits no station, THEN error CFG_001 is shown and no entry is created.

##### FR-3.3.2: Single configuration entry

| Field | Value |
|---|---|
| ID | FR-3.3.2 |
| Title | Single configuration entry |
| Description | The system SHALL allow only one config entry, because one entry already covers any number of stations. |
| Priority | Must |
| Source | Quality Scale rule unique-config-entry |
| Dependencies | None |

Acceptance Criteria:

- GIVEN an existing entry, WHEN the user starts a second setup, THEN the flow aborts with reason "single instance allowed" (CFG_003).

##### FR-3.3.3: Test before configure

| Field | Value |
|---|---|
| ID | FR-3.3.3 |
| Title | Test before configure |
| Description | The config flow SHALL fetch the dataset before showing the selection and SHALL show a retryable error if the fetch fails. |
| Priority | Must |
| Source | Quality Scale rule test-before-configure |
| Dependencies | FR-3.1.2 |

Acceptance Criteria:

- GIVEN NEOC is unreachable, WHEN the config flow opens, THEN error NET_001 is shown and submitting the form retries the fetch.
- GIVEN NEOC returns unparsable content, WHEN the config flow opens, THEN error PARSE_001 is shown.

##### FR-3.3.4: Options flow

| Field | Value |
|---|---|
| ID | FR-3.3.4 |
| Title | Options flow |
| Description | The options flow SHALL allow adding and removing stations and changing the alert threshold; saving SHALL reload the entry. |
| Priority | Must |
| Source | Stakeholder request, PF-7 |
| Dependencies | FR-3.3.1 |

Acceptance Criteria:

- GIVEN two configured stations, WHEN the user adds a third in the options flow, THEN a third device and sensor appear after reload.
- GIVEN a station is removed in the options flow, WHEN the entry reloads, THEN its device and entities are removed from the registries (stale devices).

##### FR-3.3.5: Reconfigure flow

| Field | Value |
|---|---|
| ID | FR-3.3.5 |
| Title | Reconfigure flow |
| Description | The integration SHALL offer a reconfigure flow that re-fetches the station list and lets the user change the station selection, then reloads the entry. |
| Priority | Must |
| Source | Quality Scale rule reconfiguration-flow |
| Dependencies | FR-3.3.4 |

Acceptance Criteria:

- GIVEN an existing entry, WHEN the user reconfigures and submits a new selection, THEN the flow aborts with "reconfigure successful" and the entry uses the new selection.
- GIVEN NEOC is unreachable during reconfigure, WHEN the form opens, THEN error NET_001 is shown.

#### FR-3.4 Data Acquisition

##### FR-3.4.1: Shared polling

| Field | Value |
|---|---|
| ID | FR-3.4.1 |
| Title | Shared polling |
| Description | The system SHALL poll once per hour: one request for the daily dataset for all stations plus one request per selected station for its hourly time series (each plus at most one fallback request), all as conditional requests. |
| Priority | Must |
| Source | Quality Scale rule appropriate-polling |
| Dependencies | FR-3.1.2 |

Acceptance Criteria:

- GIVEN ten selected stations, WHEN a poll runs, THEN eleven requests reach NEOC.
- GIVEN unchanged files at NEOC, WHEN a poll runs, THEN NEOC answers every request with "not modified" and no content is transferred.
- GIVEN a successful poll, WHEN 1 hour elapses, THEN the next poll starts.

##### FR-3.4.2: Missing readings

| Field | Value |
|---|---|
| ID | FR-3.4.2 |
| Title | Missing readings |
| Description | A reading published as a double dash, empty or non-numeric value SHALL make the station's sensor unavailable rather than report zero. |
| Priority | Must |
| Source | Stakeholder request, Quality Scale rule entity-unavailable |
| Dependencies | FR-3.4.1 |

Acceptance Criteria:

- GIVEN Koppigen BE is published as a double dash, WHEN the poll completes, THEN the Koppigen sensor is unavailable and other sensors keep their values.

##### FR-3.4.3: Failed polls

| Field | Value |
|---|---|
| ID | FR-3.4.3 |
| Title | Failed polls |
| Description | A poll that fails because of network, HTTP or parse errors SHALL mark all entities unavailable, log once, and SHALL NOT crash HA; the next scheduled poll SHALL retry. |
| Priority | Must |
| Source | Quality Scale rules log-when-unavailable, entity-unavailable |
| Dependencies | FR-3.4.1 |

Acceptance Criteria:

- GIVEN a working entry, WHEN a poll returns HTTP 500 from both hosts, THEN all entities become unavailable and one warning is logged.
- GIVEN the next poll succeeds, THEN entities become available and one recovery message is logged.

##### FR-3.4.4: Test before setup

| Field | Value |
|---|---|
| ID | FR-3.4.4 |
| Title | Test before setup |
| Description | Entry setup SHALL perform a first poll and SHALL defer setup (HA retries automatically) if it fails. |
| Priority | Must |
| Source | Quality Scale rule test-before-setup |
| Dependencies | FR-3.4.1 |

Acceptance Criteria:

- GIVEN NEOC is unreachable at HA start, WHEN the entry is set up, THEN the entry state is "setup retry".

##### FR-3.4.5: Hourly time series

| Field | Value |
|---|---|
| ID | FR-3.4.5 |
| Title | Hourly time series |
| Description | For every selected station with a known station code the system SHALL retrieve the hourly means of the last three days including precipitation, remark and natural range. A failure for one station SHALL NOT affect other stations; the last successfully retrieved hourly data of that station SHALL be kept. |
| Priority | Must |
| Source | Stakeholder request (hourly values per station) |
| Dependencies | FR-3.4.1, FR-3.1.1 |

Acceptance Criteria:

- GIVEN Koppigen BE is selected, WHEN the poll completes, THEN its hourly means of the last three days, the natural range 90 to 200 nSv/h and the precipitation per hour are available.
- GIVEN the hourly page of Thun BE cannot be retrieved, WHEN the poll completes, THEN Koppigen BE still shows its new hourly value and Thun BE keeps its previous hourly value.
- GIVEN a station without precipitation gauge, WHEN the poll completes, THEN its precipitation is reported as unknown.

Business Rules:

- BR-3.4.5a: The current hourly value SHALL be the most recent hour that has a dose rate.
- BR-3.4.5b: Hourly timestamps SHALL be handled as UTC and denote the start of the hour.
- BR-3.4.5c: The station code SHALL come from a curated table maintained with the client library; stations without a code have no hourly values.

##### FR-3.4.6: Hourly statistics backfill

| Field | Value |
|---|---|
| ID | FR-3.4.6 |
| Title | Hourly statistics backfill |
| Description | When the Home Assistant recorder is available the system SHALL import every published hourly mean (as mean, minimum and maximum) and every hourly precipitation (as growing sum) of each selected station into the long-term statistics, at the real start time of the hour, so that hours published later are filled in retroactively. |
| Priority | Should |
| Source | Stakeholder request (statistics despite twice-daily publication) |
| Dependencies | FR-3.4.5 |

Acceptance Criteria:

- GIVEN NEOC publishes the hours 08:00 to 14:00 at 15:00, WHEN the poll completes, THEN the long-term statistics contain one entry per hour from 08:00 to 14:00 with the published value.
- GIVEN Home Assistant was offline for two days, WHEN the first poll after the restart completes, THEN the hours of the missed two days are present in the long-term statistics.
- GIVEN the precipitation statistic ends with a sum of 3.0 mm, WHEN an hour with 0.5 mm is imported, THEN its sum is 3.5 mm.
- GIVEN no new hour was published, WHEN the poll completes, THEN no statistics are written.
- GIVEN the recorder is not loaded, WHEN the poll completes, THEN no statistics are imported and the entities are updated normally.

Business Rules:

- BR-3.4.6a: Statistics are identified per station and quantity; their name consists of the station name and the quantity name in the language of the Home Assistant instance. They are kept when a station is deselected.
- BR-3.4.6b: Hourly means that NEOC fills in late SHALL overwrite the earlier state of the same hour.

#### FR-3.5 Entities

##### FR-3.5.1: Daily mean dose rate sensor

| Field | Value |
|---|---|
| ID | FR-3.5.1 |
| Title | Daily mean dose rate sensor |
| Description | For each selected station the system SHALL provide one daily mean measurement sensor in nSv/h with a radioactive icon, translated name, stable unique identifier and a device representing the station. |
| Priority | Must |
| Source | PF-5 |
| Dependencies | FR-3.3.1 |

Acceptance Criteria:

- GIVEN Koppigen BE reports 118 nSv/h, WHEN the poll completes, THEN the sensor state is 118 with unit nSv/h and state class measurement.
- GIVEN the entity is renamed by the user, WHEN HA restarts, THEN its unique identifier and history are preserved.

Business Rules:

- BR-3.5.1a: The unique identifier SHALL combine the station identifier and the measurement key.
- BR-3.5.1b: The device name SHALL equal the station name; manufacturer SHALL be "NEOC / NAZ"; model SHALL be "NADAM probe".

##### FR-3.5.2: Metadata attributes

| Field | Value |
|---|---|
| ID | FR-3.5.2 |
| Title | Metadata attributes |
| Description | Each dose rate sensor SHALL expose the attributes report date (measured at), canton, station identifier, NEOC level and, when the home location and station coordinates are known, distance in kilometres. |
| Priority | Must |
| Source | Stakeholder request |
| Dependencies | FR-3.5.1 |

Acceptance Criteria:

- GIVEN the report date 3 December 2026, WHEN the sensor is read, THEN the measured-at attribute is 2026-12-03.
- GIVEN the Vaduz station, WHEN the sensor is read, THEN the canton attribute is empty.

##### FR-3.5.3: Threshold binary sensor

| Field | Value |
|---|---|
| ID | FR-3.5.3 |
| Title | Threshold binary sensor |
| Description | The system COULD provide per station a safety binary sensor that is on when the current hourly mean (or, if none is available, the daily mean) exceeds the configured threshold (default 1,000 nSv/h, range 1 to 100,000). It SHALL be disabled by default and SHALL expose which value it used. |
| Priority | Could |
| Source | Stakeholder request |
| Dependencies | FR-3.5.1, FR-3.3.4 |

Acceptance Criteria:

- GIVEN threshold 1,000 and an hourly mean of 1,200, WHEN the poll completes, THEN the binary sensor is on with source hourly.
- GIVEN no hourly value and a daily mean of 1,200, WHEN the poll completes, THEN the binary sensor is on with source daily.
- GIVEN neither an hourly nor a daily value, WHEN the poll completes, THEN the binary sensor is unavailable.

##### FR-3.5.4: Station disappearance repair issue

| Field | Value |
|---|---|
| ID | FR-3.5.4 |
| Title | Station disappearance repair issue |
| Description | When a selected station is absent from a successful poll, the system SHALL raise a repair issue naming the station and SHALL delete the issue when the station reappears or is deselected. |
| Priority | Should |
| Source | Quality Scale rule repair-issues |
| Dependencies | FR-3.4.1 |

Acceptance Criteria:

- GIVEN Koppigen BE is selected, WHEN a poll no longer lists it, THEN a repair issue is shown and the sensor is unavailable.

##### FR-3.5.5: Hourly mean dose rate sensor

| Field | Value |
|---|---|
| ID | FR-3.5.5 |
| Title | Hourly mean dose rate sensor |
| Description | For each selected station the system SHALL provide a measurement sensor in nSv/h with the current hourly mean and the attributes hour (UTC), natural range minimum and maximum, station code and remark. |
| Priority | Must |
| Source | Stakeholder request |
| Dependencies | FR-3.4.5, FR-3.5.1 |

Acceptance Criteria:

- GIVEN the latest hourly mean of Koppigen BE is 116 nSv/h at 14:00 UTC, WHEN the poll completes, THEN the sensor state is 116 and the hour attribute is 14:00 UTC.
- GIVEN no hourly value has ever been retrieved for a station, WHEN the entry is loaded, THEN the hourly sensor is unavailable while the daily sensor shows its value.

##### FR-3.5.6: Precipitation sensor

| Field | Value |
|---|---|
| ID | FR-3.5.6 |
| Title | Precipitation sensor |
| Description | The system COULD provide per station a precipitation sensor in mm for the hour of the current hourly mean. It SHALL be disabled by default. |
| Priority | Could |
| Source | Data available in the NEOC hourly time series |
| Dependencies | FR-3.4.5 |

Acceptance Criteria:

- GIVEN 0.5 mm precipitation in the latest hour, WHEN the sensor is enabled, THEN it shows 0.5 mm.
- GIVEN a station without precipitation gauge, WHEN the sensor is enabled, THEN it is unavailable.

##### FR-3.5.7: Above natural range binary sensor

| Field | Value |
|---|---|
| ID | FR-3.5.7 |
| Title | Above natural range binary sensor |
| Description | The system COULD provide per station a problem binary sensor that is on when the current hourly mean is above the upper bound of the station's natural range. It SHALL be disabled by default. |
| Priority | Could |
| Source | Natural range published by NEOC |
| Dependencies | FR-3.4.5 |

Acceptance Criteria:

- GIVEN a natural range up to 200 nSv/h and an hourly mean of 250 nSv/h, WHEN the poll completes, THEN the binary sensor is on.
- GIVEN no natural range is published, WHEN the poll completes, THEN the binary sensor is unavailable.

#### FR-3.6 Localisation & Diagnostics

##### FR-3.6.1: Five-language localisation

| Field | Value |
|---|---|
| ID | FR-3.6.1 |
| Title | Five-language localisation |
| Description | All user-facing texts (config, options and reconfigure flows, errors, aborts, entity names, exceptions, issues) SHALL be available in English, German, French, Italian and Romansh with identical key sets. |
| Priority | Must |
| Source | Stakeholder request |
| Dependencies | None |

Acceptance Criteria:

- GIVEN HA language Romansh, WHEN the config flow opens, THEN titles and labels are in Rumantsch Grischun.
- GIVEN the translation files, WHEN the parity test runs, THEN all five files and the source strings have identical keys.

##### FR-3.6.2: Diagnostics

| Field | Value |
|---|---|
| ID | FR-3.6.2 |
| Title | Diagnostics |
| Description | The integration SHALL provide config entry diagnostics with the options, the last update status, the report date, the selected station daily readings and a summary of their hourly data, redacting the home location. |
| Priority | Must |
| Source | Quality Scale rule diagnostics |
| Dependencies | FR-3.4.1 |

Acceptance Criteria:

- GIVEN a loaded entry, WHEN diagnostics are downloaded, THEN they contain the selected stations and the home latitude and longitude appear as redacted.

### 3.2 Use Cases

#### UC-3.2.1: Initial setup with nearest station

| Field | Value |
|---|---|
| ID | UC-3.2.1 |
| Title | Initial setup with nearest station |
| Actor(s) | Home owner |
| Preconditions | Integration installed; no existing entry; home location set |
| Postconditions | One entry exists with the selected stations; sensors are available |
| Priority | Must |
| Related Requirements | FR-3.1.1, FR-3.2.1, FR-3.2.2, FR-3.3.1, FR-3.3.2, FR-3.3.3, FR-3.4.4 |

Main Flow:

1. The user adds the integration "NADAM Switzerland".
2. The system fetches the dataset, computes distances and shows the station list sorted by distance with the nearest station pre-selected.
3. The user confirms the pre-selection or picks additional stations and submits.
4. The system creates the entry, performs the first poll and creates one device with one sensor per station.

Alternative Flows:

- 1a. If an entry already exists, then the system aborts with "single instance allowed" (CFG_003).
- 2a. If the home location is not set, then the list is sorted alphabetically and nothing is pre-selected.
- 3a. If the user selects all stations, then 76 devices are created.

Exception Flows:

- E1. If the dataset cannot be fetched, the system shows NET_001 and an empty form; submitting retries step 2.
- E2. If the dataset cannot be interpreted, the system shows PARSE_001.
- E3. If the user submits no station, the system shows CFG_001 and keeps the form.

Sequence Diagram:

```mermaid
sequenceDiagram
    actor U as User
    participant CF as Config flow
    participant C as NADAM client
    participant N as NEOC
    U->>CF: Add integration
    CF->>C: Request station list
    C->>N: Fetch daily mean dataset
    N-->>C: Dataset
    C-->>CF: Stations with coordinates
    CF->>CF: Compute distances, pre-select nearest
    CF-->>U: Multi-select form
    U->>CF: Submit selection
    CF-->>U: Entry created
```

#### UC-3.2.2: Change stations after setup

| Field | Value |
|---|---|
| ID | UC-3.2.2 |
| Title | Change stations after setup |
| Actor(s) | Power user |
| Preconditions | Entry loaded |
| Postconditions | Entry reloaded with new selection; deselected devices removed |
| Priority | Must |
| Related Requirements | FR-3.3.4, FR-3.3.5, FR-3.5.3 |

Main Flow:

1. The user opens the options (or reconfigure) dialog.
2. The system shows all current stations with the current selection pre-filled, plus the threshold (options only).
3. The user changes the selection and submits.
4. The system stores the new options, reloads the entry and removes devices of deselected stations.

Alternative Flows:

- 2a. If a previously selected station is no longer published, then it remains listed by its station identifier so it can be deselected.

Exception Flows:

- E1. If no station is selected, the system shows CFG_001.
- E2. If the dataset cannot be fetched in the reconfigure flow, the system shows NET_001.
- E3. If the entry is not loaded and the dataset cannot be fetched when the options dialog opens, the system aborts the options flow with NET_001.

#### UC-3.2.3: Scheduled update

| Field | Value |
|---|---|
| ID | UC-3.2.3 |
| Title | Scheduled update |
| Actor(s) | System timer |
| Preconditions | Entry loaded |
| Postconditions | Entity states reflect the latest daily means |
| Priority | Must |
| Related Requirements | FR-3.4.1, FR-3.4.2, FR-3.4.3, FR-3.4.5, FR-3.4.6, FR-3.5.4 |

Main Flow:

1. One hour after the last poll the coordinator requests the daily dataset and the hourly time series of the selected stations.
2. NEOC answers unchanged files with "not modified"; the system interprets changed files and updates all entities.

Alternative Flows:

- 2a. If a station value is a double dash, then only that station's entities become unavailable.
- 2b. If a selected station is missing, then a repair issue is raised.
- 2c. If the hourly time series of one station cannot be retrieved, then that station keeps its previous hourly values and all other entities are updated.
- 2d. If the recorder is available, then newly published hours are imported into the long-term statistics.

Exception Flows:

- E1. If both hosts fail, the system marks all entities unavailable, logs once and retries at the next interval.

### 3.3 Feature Interaction Map

```mermaid
flowchart TD
    D[FR-3.1 Station discovery] --> N[FR-3.2 Nearest station]
    D --> CFG[FR-3.3 Configuration]
    N --> CFG
    CFG --> ACQ[FR-3.4 Data acquisition]
    ACQ --> HR[FR-3.4.5 Hourly time series]
    HR --> ENT[FR-3.5 Entities]
    HR --> ST[FR-3.4.6 Statistics backfill]
    ACQ --> ENT
    ACQ --> DIAG[FR-3.6.2 Diagnostics]
    ENT --> REP[FR-3.5.4 Repair issues]
    L10N[FR-3.6.1 Localisation] --> CFG
    L10N --> ENT
```

---

## 4. User Interface Requirements

### 4.1 Screen Inventory

| Screen | Purpose | Related Requirements |
|---|---|---|
| S-1 Config flow "Select NADAM stations" | Initial station selection with nearest pre-selection | FR-3.2.1, FR-3.3.1 |
| S-2 Options dialog | Change stations and threshold | FR-3.3.4, FR-3.5.3 |
| S-3 Reconfigure dialog | Change stations | FR-3.3.5 |
| S-4 Device page (per station) | Show dose rate, precipitation and binary sensors | FR-3.5.1, FR-3.5.3, FR-3.5.5, FR-3.5.6, FR-3.5.7 |
| S-5 Repairs dashboard entry | Inform about a vanished station | FR-3.5.4 |

### 4.2 Navigation Flow

```mermaid
flowchart LR
    A[Settings - Devices and services] -->|Add integration| S1[S-1 Select stations]
    S1 -->|Submit| E[Integration page]
    E -->|Configure| S2[S-2 Options]
    E -->|Reconfigure| S3[S-3 Reconfigure]
    E -->|Device| S4[S-4 Device page]
    A -->|Repairs| S5[S-5 Repair issue]
    S2 --> E
    S3 --> E
```

### 4.3 Screen Descriptions

- S-1: Title "Select NADAM stations". Description explains the pre-selection of the nearest station. One multi-select list field "Stations" whose entries read "Station name (distance km)", sorted by distance. Errors appear above the field.
- S-2: Same list field with the current selection, plus a numeric box "Alert threshold (nSv/h)" with default 1,000.
- S-3: Same list field with the current selection.
- S-4: Device named after the station, manufacturer "NEOC / NAZ", model "NADAM probe", sensors "Ambient dose rate (daily mean)" and "Ambient dose rate (hourly mean)", and the disabled-by-default entities "Precipitation (hourly)", "Threshold exceeded" and "Above natural range".
- S-5: Issue text naming the station and advising to deselect it if it does not return.

### 4.4 Accessibility Requirements

| ID | Requirement | Priority |
|---|---|---|
| UI-4.4.1 | All texts SHALL be delivered through HA translation files so screen readers announce localised labels. | Must |
| UI-4.4.2 | The station list SHALL use the standard HA selector so keyboard navigation and search work. | Must |
| UI-4.4.3 | Distances SHALL be presented as text, not by colour or icon only. | Must |
| UI-4.4.4 | Brand assets SHALL keep a contrast ratio of at least 4.5:1 between symbol and background. | Should |

---

## 5. Non-Functional Requirements

### 5.1 Performance

| ID | Requirement | Target |
|---|---|---|
| NFR-5.1.1 | Polling interval | Exactly 1 hour |
| NFR-5.1.2 | HTTP timeout per request | 20 seconds total |
| NFR-5.1.3 | Requests per poll | 1 plus 1 per selected station (each at most 2 with fallback); 0 bytes of content for unchanged files |
| NFR-5.1.4 | Parsing time for a 76-station dataset or one hourly page | Below 50 ms on a Raspberry Pi 4 |
| NFR-5.1.6 | Concurrent requests to NEOC | At most 4 at a time |
| NFR-5.1.5 | Blocking I/O in the event loop | Zero occurrences |

### 5.2 Security

| ID | Requirement | Target |
|---|---|---|
| NFR-5.2.1 | Transport security | 100 % of requests over HTTPS |
| NFR-5.2.2 | Stored personal data | Zero; home coordinates are never persisted in the entry |
| NFR-5.2.3 | Diagnostics redaction | Home latitude and longitude redacted in 100 % of exports |
| NFR-5.2.4 | Credentials | None required or stored |

### 5.3 Reliability & Availability

| ID | Requirement | Target |
|---|---|---|
| NFR-5.3.1 | Crash safety | Zero unhandled exceptions escape to HA for network, HTTP or parse errors |
| NFR-5.3.2 | Recovery | Entities available again within 1 poll cycle (at most 1 h) after NEOC is reachable, without user action |
| NFR-5.3.3 | Log volume on outage | Exactly 1 unavailability and 1 recovery message per outage |

### 5.4 Scalability

| ID | Requirement | Target |
|---|---|---|
| NFR-5.4.1 | Station count | Supports at least 200 stations without code change |
| NFR-5.4.2 | Selected stations | Any number from 1 to all published stations in one entry |

### 5.5 Maintainability

| ID | Requirement | Target |
|---|---|---|
| NFR-5.5.1 | Test coverage of the integration package | At least 95 % line coverage |
| NFR-5.5.2 | Static typing | 0 errors with strict type checking |
| NFR-5.5.3 | Linting | Zero linter findings |
| NFR-5.5.4 | Client separation | 0 imports from HA in the client library, which is published as its own package |
| NFR-5.5.5 | Translation parity | Five translation files and source strings have 100 % identical key sets |
| NFR-5.5.6 | Quality Scale | 100 % of Bronze, Silver, Gold and Platinum rules documented as done or exempt with justification |

---

## 6. System Behavior & Error Handling

### 6.1 State Diagrams

Config entry and entity availability:

```mermaid
stateDiagram-v2
    [*] --> NotLoaded
    NotLoaded --> SetupInProgress: HA start or reload
    SetupInProgress --> Loaded: first poll succeeds
    SetupInProgress --> SetupRetry: first poll fails
    SetupRetry --> SetupInProgress: automatic retry
    Loaded --> Available
    state Loaded {
        Available --> Unavailable: poll fails
        Unavailable --> Available: poll succeeds
        Available --> StationUnavailable: reading missing
        StationUnavailable --> Available: reading present
    }
    Loaded --> NotLoaded: unload or options change
    NotLoaded --> [*]: entry removed
```

### 6.2 Error Handling Matrix

| Error Code | Condition | User-Facing Message | System Action | Severity |
|---|---|---|---|---|
| NET_001 | Connection error, DNS failure or timeout on both hosts | "Cannot connect to the NEOC website" | Config flow: show error, allow retry. Runtime: entities unavailable, retry next interval | Error |
| NET_002 | HTTP status 400 or higher on both hosts | "Cannot connect to the NEOC website" | Same as NET_001; status code logged at debug level | Error |
| PARSE_001 | Response lacks the dataset or the dataset is malformed | "The NEOC data could not be interpreted" | Config flow: show error. Runtime: entities unavailable | Error |
| PARSE_002 | Report date missing or not a valid date | None | Readings kept; measured-at attribute empty | Warning |
| HOUR_001 | Hourly time series of one station unreachable or not interpretable | None | Previous hourly values of the station kept; hourly entities unavailable if none exist; logged at debug level | Warning |
| DATA_001 | Reading is a double dash, empty or non-numeric | None (entity shows unavailable) | Only affected station entities unavailable | Warning |
| DATA_002 | Selected station absent from dataset | Repair issue "Station no longer published" | Station entities unavailable, repair issue raised | Warning |
| CFG_001 | No station selected | "Select at least one station" | Form re-shown | Warning |
| CFG_003 | Second setup attempted | "Already configured, use the options to add stations" | Flow aborted | Warning |
| SYS_001 | Unexpected exception in config flow | "Unexpected error" | Logged with traceback, form re-shown | Critical |

### 6.3 Edge Cases & Boundary Conditions

| Case | Expected behaviour |
|---|---|
| Value exactly equal to threshold | Binary sensor off (strictly greater triggers) |
| Hourly value exactly equal to natural range maximum | Above natural range binary sensor off |
| Latest hours published as a dash | The most recent hour with a value is used |
| Station without precipitation gauge | Precipitation unknown, sensor unavailable |
| Hourly page answered with not modified | Previously retrieved hourly data reused |
| Value 0 nSv/h | Reported as 0, sensor available |
| Station name with trailing space (Vaduz) | Trimmed; canton unknown |
| Two stations mapping to the same identifier | Second one gets a numeric suffix |
| Home location at 0/0 (unset) | No pre-selection; distance attribute omitted |
| Dataset with zero stations | Treated as PARSE_001 |
| Non-UTF-8 encoded response | Decoded as Latin-1 fallback |
| All stations selected (76) | Single request per poll, 76 devices |

### 6.4 Critical Flow Diagrams

```mermaid
flowchart TD
    A[Poll timer fires - every hour] --> B[Request primary host]
    B -->|success| P[Interpret dataset]
    B -->|network or HTTP error| C[Request fallback host]
    C -->|success| P
    C -->|error| F[Mark poll failed NET_001 or NET_002]
    P -->|valid| H[Request hourly pages of selected stations]
    H -->|per station success or not modified| U[Update entities]
    H -->|per station failure HOUR_001| K[Keep previous hourly values]
    K --> U
    P -->|invalid| G[Mark poll failed PARSE_001]
    U --> M{Selected station missing?}
    M -->|yes| R[Raise repair issue DATA_002]
    M -->|no| X[Delete repair issue if present]
    F --> W[Entities unavailable until next success]
    G --> W
```

---

## 7. Approval & Sign-Off

### 7.1 Stakeholder Sign-Off

| Name | Role | Date | Status |
|---|---|---|---|
| Project owner | Product owner | 2026-12-05 | Approved |
| Integration maintainer | Lead developer | 2026-12-05 | Approved |
| QA reviewer | Test lead | 2026-12-05 | Approved |

### 7.2 Revision History

| Version | Date | Author | Changes |
|---|---|---|---|
| 1.0 | 2026-12-05 | Integration maintainer | Initial approved specification |
| 1.1 | 2026-12-07 | Integration maintainer | Hourly time series, hourly and precipitation sensors, natural range binary sensor, hourly polling with conditional requests, hourly statistics backfill |

---

## 8. Appendices

### Appendix A: Architecture Diagram

```mermaid
flowchart TB
    subgraph HA[Home Assistant]
        CF[Config, options and reconfigure flows]
        INIT[Entry setup and unload]
        CO[Data update coordinator - 1 h]
        SE[Dose rate sensors]
        BS[Threshold and natural range binary sensors]
        DG[Diagnostics]
        RI[Repair issues]
    end
    subgraph LIB[NADAM client library]
        CL[Client]
        PA[Daily and hourly interpreters]
        GEO[Coordinates, station codes and distance]
    end
    CF --> CL
    INIT --> CO
    CO --> CL
    CL --> PA
    CL --> GEO
    CO --> SE
    CO --> BS
    CO --> RI
    DG --> CO
    CL -->|HTTPS| NEOC[(NEOC)]
```

### Appendix B: Wireframe Links

Not applicable for this project; all screens are rendered by standard Home Assistant dialogs.

### Appendix C: Feature Interaction Map

See section 3.3.

### Appendix D: Glossary

See section 1.3.

### Appendix E: Poll Sequence

```mermaid
sequenceDiagram
    participant T as Timer
    participant CO as Coordinator
    participant C as Client
    participant P as Primary host
    participant F as Fallback host
    participant E as Entities
    T->>CO: Interval elapsed (1 h)
    CO->>C: Fetch daily dataset
    C->>P: Request
    alt primary fails
        P-->>C: Error
        C->>F: Request
        F-->>C: Dataset
    else primary succeeds
        P-->>C: Dataset
    end
    C-->>CO: Report date and readings
    loop each selected station
        CO->>C: Fetch hourly time series
        C->>P: Conditional request
        P-->>C: Hourly page or not modified
        C-->>CO: Hourly means and natural range
    end
    CO-->>E: Notify listeners
```
