"""Generate strings.json and translations/*.json from one source of truth.

Run: python script/gen_translations.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "custom_components" / "nadam_ch"

T: dict[str, dict[str, str]] = {
    "user_title": {
        "en": "Select NADAM stations",
        "de": "NADAM-Messstationen auswählen",
        "fr": "Sélectionner les stations NADAM",
        "it": "Seleziona le stazioni NADAM",
        "rm": "Tscherna las staziuns NADAM",
    },
    "user_desc": {
        "en": "The station closest to your Home Assistant location has been pre-selected: **{nearest}**. You can select one, several or all {count} NADAM stations.",
        "de": "Die nächstgelegene Station zu deinem Home-Assistant-Standort wurde vorausgewählt: **{nearest}**. Du kannst eine, mehrere oder alle {count} NADAM-Stationen auswählen.",
        "fr": "La station la plus proche de l'emplacement de votre Home Assistant a été présélectionnée : **{nearest}**. Vous pouvez sélectionner une, plusieurs ou l'ensemble des {count} stations NADAM.",
        "it": "La stazione più vicina alla posizione del tuo Home Assistant è stata preselezionata: **{nearest}**. Puoi selezionare una, più o tutte le {count} stazioni NADAM.",
        "rm": "La staziun la pli datiers da la posiziun da tes Home Assistant è vegnida preselecziunada: **{nearest}**. Ti pos tscherner ina, pliras u tut las {count} staziuns NADAM.",
    },
    "reconf_title": {
        "en": "Change NADAM stations",
        "de": "NADAM-Messstationen ändern",
        "fr": "Modifier les stations NADAM",
        "it": "Modifica le stazioni NADAM",
        "rm": "Midar las staziuns NADAM",
    },
    "reconf_desc": {
        "en": "Add or remove stations. {count} NADAM stations are currently published.",
        "de": "Stationen hinzufügen oder entfernen. Aktuell werden {count} NADAM-Stationen publiziert.",
        "fr": "Ajoutez ou retirez des stations. {count} stations NADAM sont actuellement publiées.",
        "it": "Aggiungi o rimuovi stazioni. Attualmente sono pubblicate {count} stazioni NADAM.",
        "rm": "Agiuntar u allontanar staziuns. Actualmain vegnan publitgadas {count} staziuns NADAM.",
    },
    "stations": {
        "en": "Stations",
        "de": "Stationen",
        "fr": "Stations",
        "it": "Stazioni",
        "rm": "Staziuns",
    },
    "stations_desc": {
        "en": "NADAM stations sorted by distance from your home location.",
        "de": "NADAM-Stationen, sortiert nach Distanz zu deinem Standort.",
        "fr": "Stations NADAM triées par distance depuis votre domicile.",
        "it": "Stazioni NADAM ordinate per distanza dalla tua abitazione.",
        "rm": "Staziuns NADAM, zavradas tenor la distanza da tia chasa.",
    },
    "options_title": {
        "en": "NADAM Switzerland options",
        "de": "Optionen NADAM Schweiz",
        "fr": "Options NADAM Suisse",
        "it": "Opzioni NADAM Svizzera",
        "rm": "Opziuns NADAM Svizra",
    },
    "options_desc": {
        "en": "Add or remove stations and set the alert threshold of the binary sensors.",
        "de": "Stationen hinzufügen oder entfernen und den Alarm-Schwellenwert der binären Sensoren festlegen.",
        "fr": "Ajoutez ou retirez des stations et définissez le seuil d'alerte des capteurs binaires.",
        "it": "Aggiungi o rimuovi stazioni e imposta la soglia d'allarme dei sensori binari.",
        "rm": "Agiuntar u allontanar staziuns e fixar la limita d'alarm dals sensurs binars.",
    },
    "threshold": {
        "en": "Alert threshold",
        "de": "Alarm-Schwellenwert",
        "fr": "Seuil d'alerte",
        "it": "Soglia d'allarme",
        "rm": "Limita d'alarm",
    },
    "threshold_desc": {
        "en": "The threshold binary sensor turns on when the daily mean dose rate is above this value (default 1000 nSv/h).",
        "de": "Der Schwellenwert-Sensor schaltet ein, wenn das Tagesmittel der Dosisleistung über diesem Wert liegt (Standard 1000 nSv/h).",
        "fr": "Le capteur de seuil s'active lorsque la moyenne journalière du débit de dose dépasse cette valeur (par défaut 1000 nSv/h).",
        "it": "Il sensore di soglia si attiva quando la media giornaliera dell'intensità di dose supera questo valore (predefinito 1000 nSv/h).",
        "rm": "Il sensur da limita s'activescha, sche la media dal di da la rata da dosa è sur questa valur (standard 1000 nSv/h).",
    },
    "cannot_connect": {
        "en": "Cannot connect to the NEOC website.",
        "de": "Verbindung zur Website der Nationalen Alarmzentrale (NAZ) nicht möglich.",
        "fr": "Impossible de se connecter au site de la Centrale nationale d'alarme (CENAL).",
        "it": "Impossibile connettersi al sito della Centrale nazionale d'allarme (CENAL).",
        "rm": "Impussibel da connectar cun la pagina d'internet da la Centrala naziunala d'alarm (NAZ).",
    },
    "invalid_response": {
        "en": "The NEOC data could not be interpreted.",
        "de": "Die Daten der NAZ konnten nicht interpretiert werden.",
        "fr": "Les données de la CENAL n'ont pas pu être interprétées.",
        "it": "I dati della CENAL non hanno potuto essere interpretati.",
        "rm": "Las datas da la NAZ n'han betg pudì vegnir interpretadas.",
    },
    "unknown": {
        "en": "Unexpected error.",
        "de": "Unerwarteter Fehler.",
        "fr": "Erreur inattendue.",
        "it": "Errore imprevisto.",
        "rm": "Errur nunspetgada.",
    },
    "no_stations": {
        "en": "Select at least one station.",
        "de": "Wähle mindestens eine Station aus.",
        "fr": "Sélectionnez au moins une station.",
        "it": "Seleziona almeno una stazione.",
        "rm": "Tscherna almain ina staziun.",
    },
    "single_instance_allowed": {
        "en": "NADAM Switzerland is already configured. Use the options to add more stations.",
        "de": "NADAM Schweiz ist bereits eingerichtet. Weitere Stationen kannst du über die Optionen hinzufügen.",
        "fr": "NADAM Suisse est déjà configuré. Utilisez les options pour ajouter d'autres stations.",
        "it": "NADAM Svizzera è già configurato. Usa le opzioni per aggiungere altre stazioni.",
        "rm": "NADAM Svizra è gia configurà. Utilisescha las opziuns per agiuntar ulteriuras staziuns.",
    },
    "reconfigure_successful": {
        "en": "Re-configuration was successful.",
        "de": "Die Neukonfiguration war erfolgreich.",
        "fr": "La reconfiguration a réussi.",
        "it": "La riconfigurazione è avvenuta con successo.",
        "rm": "La reconfiguraziun è reussida.",
    },
    "dose_rate": {
        "en": "Ambient dose rate (daily mean)",
        "de": "Ortsdosisleistung (Tagesmittel)",
        "fr": "Débit de dose ambiant (moyenne journalière)",
        "it": "Intensità di dose ambientale (media giornaliera)",
        "rm": "Rata da dosa ambientala (media dal di)",
    },
    "dose_rate_hourly": {
        "en": "Ambient dose rate (hourly mean)",
        "de": "Ortsdosisleistung (Stundenmittel)",
        "fr": "Débit de dose ambiant (moyenne horaire)",
        "it": "Intensità di dose ambientale (media oraria)",
        "rm": "Rata da dosa ambientala (media per ura)",
    },
    "measured_at_hour": {
        "en": "Hour (UTC)",
        "de": "Stunde (UTC)",
        "fr": "Heure (UTC)",
        "it": "Ora (UTC)",
        "rm": "Ura (UTC)",
    },
    "natural_range_min": {
        "en": "Natural range minimum",
        "de": "Natürlicher Bereich Minimum",
        "fr": "Plage naturelle minimum",
        "it": "Intervallo naturale minimo",
        "rm": "Interval natiral minimum",
    },
    "natural_range_max": {
        "en": "Natural range maximum",
        "de": "Natürlicher Bereich Maximum",
        "fr": "Plage naturelle maximum",
        "it": "Intervallo naturale massimo",
        "rm": "Interval natiral maximum",
    },
    "station_code": {
        "en": "Station code",
        "de": "Stationscode",
        "fr": "Code de la station",
        "it": "Codice della stazione",
        "rm": "Code da la staziun",
    },
    "remark": {
        "en": "Remark",
        "de": "Bemerkung",
        "fr": "Remarque",
        "it": "Osservazione",
        "rm": "Remartga",
    },
    "precipitation": {
        "en": "Precipitation (last hour)",
        "de": "Niederschlag (letzte Stunde)",
        "fr": "Précipitations (dernière heure)",
        "it": "Precipitazioni (ultima ora)",
        "rm": "Precipitaziun (ultima ura)",
    },
    "above_natural_range": {
        "en": "Above natural range",
        "de": "Über natürlichem Bereich",
        "fr": "Au-dessus de la plage naturelle",
        "it": "Sopra l'intervallo naturale",
        "rm": "Sur l'interval natiral",
    },
    "source": {
        "en": "Source",
        "de": "Quelle",
        "fr": "Source",
        "it": "Fonte",
        "rm": "Funtauna",
    },
    "source_hourly": {
        "en": "Hourly mean",
        "de": "Stundenmittel",
        "fr": "Moyenne horaire",
        "it": "Media oraria",
        "rm": "Media per ura",
    },
    "source_daily": {
        "en": "Daily mean",
        "de": "Tagesmittel",
        "fr": "Moyenne journalière",
        "it": "Media giornaliera",
        "rm": "Media dal di",
    },
    "measured_at": {
        "en": "Report date",
        "de": "Messdatum",
        "fr": "Date de mesure",
        "it": "Data di misurazione",
        "rm": "Data da la mesiraziun",
    },
    "canton": {
        "en": "Canton",
        "de": "Kanton",
        "fr": "Canton",
        "it": "Cantone",
        "rm": "Chantun",
    },
    "station_id": {
        "en": "Station ID",
        "de": "Stations-ID",
        "fr": "ID de la station",
        "it": "ID della stazione",
        "rm": "ID da la staziun",
    },
    "level": {
        "en": "NEOC level",
        "de": "NAZ-Stufe",
        "fr": "Niveau CENAL",
        "it": "Livello CENAL",
        "rm": "Nivel NAZ",
    },
    "distance_km": {
        "en": "Distance",
        "de": "Distanz",
        "fr": "Distance",
        "it": "Distanza",
        "rm": "Distanza",
    },
    "threshold_exceeded": {
        "en": "Threshold exceeded",
        "de": "Schwellenwert überschritten",
        "fr": "Seuil dépassé",
        "it": "Soglia superata",
        "rm": "Limita surpassada",
    },
    "exc_cannot_connect": {
        "en": "Cannot connect to the NEOC website: {error}",
        "de": "Verbindung zur Website der NAZ nicht möglich: {error}",
        "fr": "Impossible de se connecter au site de la CENAL : {error}",
        "it": "Impossibile connettersi al sito della CENAL: {error}",
        "rm": "Impussibel da connectar cun la pagina d'internet da la NAZ: {error}",
    },
    "exc_invalid_response": {
        "en": "The NEOC data could not be interpreted: {error}",
        "de": "Die Daten der NAZ konnten nicht interpretiert werden: {error}",
        "fr": "Les données de la CENAL n'ont pas pu être interprétées : {error}",
        "it": "I dati della CENAL non hanno potuto essere interpretati: {error}",
        "rm": "Las datas da la NAZ n'han betg pudì vegnir interpretadas: {error}",
    },
    "issue_title": {
        "en": "NADAM station {station} is no longer published",
        "de": "NADAM-Station {station} wird nicht mehr publiziert",
        "fr": "La station NADAM {station} n'est plus publiée",
        "it": "La stazione NADAM {station} non è più pubblicata",
        "rm": "La staziun NADAM {station} na vegn betg pli publitgada",
    },
    "issue_desc": {
        "en": "The selected station {station} is missing from the current NEOC daily mean values, so its entities are unavailable. If the station does not return, remove it in the integration options.",
        "de": "Die ausgewählte Station {station} fehlt in den aktuellen Tagesmittelwerten der NAZ, ihre Entitäten sind daher nicht verfügbar. Falls die Station nicht zurückkehrt, entferne sie in den Optionen der Integration.",
        "fr": "La station sélectionnée {station} est absente des valeurs moyennes journalières actuelles de la CENAL ; ses entités sont donc indisponibles. Si la station ne revient pas, retirez-la dans les options de l'intégration.",
        "it": "La stazione selezionata {station} manca nei valori medi giornalieri attuali della CENAL, pertanto le sue entità non sono disponibili. Se la stazione non ritorna, rimuovila nelle opzioni dell'integrazione.",
        "rm": "La staziun tschernida {station} manca en las valurs medias dal di actualas da la NAZ, perquai n'èn sias entitads betg disponiblas. Sche la staziun na returna betg, l'allontanescha en las opziuns da l'integraziun.",
    },
}


def build(lang: str) -> dict[str, object]:
    """Return the translation tree for one language."""
    t = {key: value[lang] for key, value in T.items()}
    stations_step = {
        "data": {"stations": t["stations"]},
        "data_description": {"stations": t["stations_desc"]},
    }
    errors = {
        "cannot_connect": t["cannot_connect"],
        "invalid_response": t["invalid_response"],
        "unknown": t["unknown"],
        "no_stations": t["no_stations"],
    }
    return {
        "config": {
            "step": {
                "user": {"title": t["user_title"], "description": t["user_desc"], **stations_step},
                "reconfigure": {
                    "title": t["reconf_title"],
                    "description": t["reconf_desc"],
                    **stations_step,
                },
            },
            "error": errors,
            "abort": {
                "single_instance_allowed": t["single_instance_allowed"],
                "reconfigure_successful": t["reconfigure_successful"],
            },
        },
        "options": {
            "step": {
                "init": {
                    "title": t["options_title"],
                    "description": t["options_desc"],
                    "data": {"stations": t["stations"], "threshold": t["threshold"]},
                    "data_description": {
                        "stations": t["stations_desc"],
                        "threshold": t["threshold_desc"],
                    },
                }
            },
            "error": {"no_stations": t["no_stations"]},
            "abort": {
                "cannot_connect": t["cannot_connect"],
                "invalid_response": t["invalid_response"],
                "unknown": t["unknown"],
            },
        },
        "entity": {
            "binary_sensor": {
                "above_natural_range": {
                    "name": t["above_natural_range"],
                    "state_attributes": {"natural_range_max": {"name": t["natural_range_max"]}},
                },
                "threshold_exceeded": {
                    "name": t["threshold_exceeded"],
                    "state_attributes": {
                        "source": {
                            "name": t["source"],
                            "state": {"daily": t["source_daily"], "hourly": t["source_hourly"]},
                        },
                        "threshold": {"name": t["threshold"]},
                    },
                },
            },
            "sensor": {
                "dose_rate": {
                    "name": t["dose_rate"],
                    "state_attributes": {
                        key: {"name": t[key]}
                        for key in ("canton", "distance_km", "level", "measured_at", "station_id")
                    },
                },
                "dose_rate_hourly": {
                    "name": t["dose_rate_hourly"],
                    "state_attributes": {
                        "measured_at": {"name": t["measured_at_hour"]},
                        **{
                            key: {"name": t[key]}
                            for key in (
                                "natural_range_max",
                                "natural_range_min",
                                "remark",
                                "station_code",
                            )
                        },
                    },
                },
                "precipitation": {
                    "name": t["precipitation"],
                    "state_attributes": {"measured_at": {"name": t["measured_at_hour"]}},
                },
            },
        },
        "exceptions": {
            "cannot_connect": {"message": t["exc_cannot_connect"]},
            "invalid_response": {"message": t["exc_invalid_response"]},
        },
        "issues": {"station_missing": {"title": t["issue_title"], "description": t["issue_desc"]}},
    }


def main() -> None:
    """Write strings.json and all translations."""
    (ROOT / "translations").mkdir(exist_ok=True)
    for lang in ("en", "de", "fr", "it", "rm"):
        content = json.dumps(build(lang), ensure_ascii=False, indent=2) + "\n"
        (ROOT / "translations" / f"{lang}.json").write_text(content, encoding="utf-8")
        if lang == "en":
            (ROOT / "strings.json").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
