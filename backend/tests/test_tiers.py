"""Doluluk kademeleri (K2-07, K2-10) ve ayar doğrulaması."""

import pytest
from pydantic import ValidationError

from app.engine.tiers import Tier, occupancy_pct, tier_for
from app.settings_catalog import SETTINGS_CATALOG

BANDS = [
    {"min_pct": 0, "tier": 1, "target_c": 25},
    {"min_pct": 34, "tier": 2, "target_c": 24},
    {"min_pct": 67, "tier": 3, "target_c": 23},
]


def test_occupancy_pct():
    assert occupancy_pct(10, 40) == 25
    assert occupancy_pct(0, 30) == 0


@pytest.mark.parametrize(
    ("count", "capacity", "tier"),
    [(0, 40, 1), (13, 40, 1), (34, 100, 2), (33, 100, 1), (66, 100, 2), (67, 100, 3), (120, 80, 3)],
)
def test_band_boundaries_are_inclusive_at_min_pct(count, capacity, tier):
    assert tier_for(count, capacity, BANDS).tier == tier


def test_tier_carries_target_and_band():
    assert tier_for(20, 40, BANDS) == Tier(tier=2, target_c=24.0, min_pct=34.0)


def test_single_band():
    assert tier_for(80, 80, [{"min_pct": 0, "tier": 2, "target_c": 24}]).tier == 2


def validate_tiers(value):
    return SETTINGS_CATALOG["ac_tiers"].validate(value)


def test_default_tiers_are_valid():
    assert validate_tiers(SETTINGS_CATALOG["ac_tiers"].default) == [
        {"min_pct": 0.0, "tier": 1, "target_c": 25.0},
        {"min_pct": 34.0, "tier": 2, "target_c": 24.0},
        {"min_pct": 67.0, "tier": 3, "target_c": 23.0},
    ]


@pytest.mark.parametrize(
    "bands",
    [
        [],
        [{"min_pct": 10, "tier": 1, "target_c": 25}],  # %0'dan başlamıyor
        [{"min_pct": 0, "tier": 1, "target_c": 25}, {"min_pct": 0, "tier": 2, "target_c": 24}],  # aynı yüzde
        [{"min_pct": 0, "tier": 1, "target_c": 25}, {"min_pct": 60, "tier": 3, "target_c": 23}, {"min_pct": 30, "tier": 2, "target_c": 24}],
        [{"min_pct": 0, "tier": 1, "target_c": 40}],  # klimanın kabul etmediği sıcaklık
        [{"min_pct": 0, "tier": 0, "target_c": 25}],
        [{"min_pct": 0, "tier": 1}],
        "kademe",
    ],
)
def test_invalid_tiers_rejected(bands):
    with pytest.raises(ValidationError):
        validate_tiers(bands)


@pytest.mark.parametrize(("key", "value"), [("light_off_after_min", -1), ("ac_off_after_min", "on"), ("occupancy_stale_sec", 0)])
def test_invalid_numbers_rejected(key, value):
    with pytest.raises(ValidationError):
        SETTINGS_CATALOG[key].validate(value)


def test_every_default_passes_its_own_validation():
    for key, spec in SETTINGS_CATALOG.items():
        spec.validate(spec.default)
