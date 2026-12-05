"""Tests for helper functions."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
import pytest

from custom_components.nadam_ch.helpers import data_language


@pytest.mark.parametrize(
    ("language", "expected"),
    [("de", "de"), ("de-CH", "de"), ("fr", "fr"), ("it", "it"), ("en-GB", "en"), ("rm", "de")],
)
def test_data_language(hass: HomeAssistant, language: str, expected: str) -> None:
    hass.config.language = language
    assert data_language(hass) == expected
