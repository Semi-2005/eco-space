"""Ön soğutma süresi (K2-12): saf hesap."""

import pytest

from app.engine.precool import ac_direction, plan_precool, temperature_extra
from app.settings_catalog import SETTINGS_CATALOG

S = {key: spec.default for key, spec in SETTINGS_CATALOG.items()}
# temel 10, sıcak > 24, soğuk < 12, 2 °C'de bir 5 dk, doluluk en çok 10 dk, üst sınır 45, sınav ×1.5


@pytest.mark.parametrize(
    ("outside", "extra", "mode"),
    [
        (None, 0, "yok"),
        (20, 0, "yok"),
        (24, 0, "yok"),
        (24.5, 5, "soğutma"),  # başlanan kademe sayılır
        (26, 5, "soğutma"),
        (26.1, 10, "soğutma"),
        (31, 20, "soğutma"),
        (12, 0, "yok"),
        (8, 10, "ısıtma"),
        (-1, 35, "ısıtma"),
    ],
)
def test_temperature_extra_is_stepwise_both_ways(outside, extra, mode):
    assert temperature_extra(outside, S) == (extra, mode)


def test_formula_parts():
    plan = plan_precool(outside_c=31, expected_count=20, capacity=40, is_exam=False, settings=S)
    assert (plan.base_min, plan.temp_extra_min, plan.occupancy_extra_min) == (10, 20, 5)
    assert plan.minutes == 35
    assert not plan.capped
    assert (plan.tier, plan.target_c) == (2, 24)  # %50 beklenen doluluk


def test_occupancy_extra_is_proportional_and_capped_at_full():
    assert plan_precool(20, 10, 40, False, S).occupancy_extra_min == 2.5
    assert plan_precool(20, 120, 80, False, S).occupancy_extra_min == 10


def test_upper_limit():
    plan = plan_precool(outside_c=40, expected_count=80, capacity=80, is_exam=False, settings=S)
    assert plan.minutes == 45  # 10 + 40 + 10 = 60 → 45
    assert plan.capped


def test_exam_is_earlier_and_stronger():
    normal = plan_precool(31, 20, 40, False, S)
    exam = plan_precool(31, 20, 40, True, S)
    assert exam.minutes == normal.minutes * 1.5
    assert exam.exam_multiplier == 1.5
    assert (exam.tier, exam.target_c) == (3, 23)  # bir kademe güçlü
    full_exam = plan_precool(40, 80, 80, True, S)
    assert full_exam.minutes == 45 * 1.5  # sınavda üst sınır da çarpılır
    assert full_exam.tier == 3  # en üst kademeyi aşmaz


def test_unknown_weather_uses_base_and_occupancy_only():
    plan = plan_precool(None, 40, 40, False, S)
    assert plan.minutes == 20
    assert plan.mode == "yok"


def test_everything_comes_from_settings():
    custom = {**S, "precool_base_min": 0, "precool_occupancy_max_min": 0, "precool_hot_above_c": 30, "precool_temp_step_c": 1, "precool_temp_step_min": 3}
    assert plan_precool(32, 40, 40, False, custom).minutes == 6


@pytest.mark.parametrize(
    ("outside", "target", "mode"),
    [(35, 24, "soğutma"), (5, 24, "ısıtma"), (18, 24, "ısıtma"), (23.5, 22, "soğutma"), (24.5, 25, "soğutma"), (24, 24, "yok"), (None, 24, "yok"), (20, None, "yok")],
)
def test_ac_direction(outside, target, mode):
    assert ac_direction(outside, target, S) == mode
