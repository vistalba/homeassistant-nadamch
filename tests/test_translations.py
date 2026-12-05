"""Translation parity and integrity tests."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pytest

ROOT = Path(__file__).parent.parent / "custom_components" / "nadam_ch"
LANGUAGES = ("en", "de", "fr", "it", "rm")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _load(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def _flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in tree.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, path))
        else:
            flat[path] = value
    return flat


STRINGS = _flatten(_load(ROOT / "strings.json"))


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_keys_match_strings(language: str) -> None:
    translation = _flatten(_load(ROOT / "translations" / f"{language}.json"))
    assert set(translation) == set(STRINGS)


@pytest.mark.parametrize("language", LANGUAGES)
def test_translation_placeholders_match(language: str) -> None:
    translation = _flatten(_load(ROOT / "translations" / f"{language}.json"))
    for key, text in STRINGS.items():
        assert set(PLACEHOLDER.findall(translation[key])) == set(PLACEHOLDER.findall(text)), key
        assert translation[key].strip(), key


def test_english_matches_strings() -> None:
    assert _flatten(_load(ROOT / "translations" / "en.json")) == STRINGS


def test_german_uses_swiss_spelling() -> None:
    assert "ß" not in (ROOT / "translations" / "de.json").read_text(encoding="utf-8")


def test_icons_cover_translation_keys() -> None:
    icons = _load(ROOT / "icons.json")["entity"]
    strings = _load(ROOT / "strings.json")["entity"]
    for platform, entities in strings.items():
        assert set(entities) == set(icons[platform])
