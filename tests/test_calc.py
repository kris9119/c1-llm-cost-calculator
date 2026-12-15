"""The arithmetic, checked against numbers worked out by hand from the Dec 14 soaks."""

import pytest

from llm_cost.calc import (
    breakeven,
    energy_cost_per_million,
    estimate,
    hardware_cost_per_million,
    joules_per_token,
    kwh_per_million,
    tokens_per_joule,
)


def test_performance_soak_energy():
    # 139 W / 596 tok/s = 0.2332 J per token → 233,221 J per 1M = 64.78 Wh
    assert joules_per_token(596, 139) == pytest.approx(0.23322, rel=1e-4)
    assert kwh_per_million(596, 139) == pytest.approx(0.064784, rel=1e-4)
    assert energy_cost_per_million(596, 139, 0.40) == pytest.approx(0.025913, rel=1e-4)


def test_custom_soak_is_more_efficient():
    assert tokens_per_joule(449, 90) == pytest.approx(4.99, abs=0.01)  # runbook: 5.0
    assert tokens_per_joule(596, 139) == pytest.approx(4.29, abs=0.01)  # runbook: 4.3
    assert kwh_per_million(449, 90) < kwh_per_million(596, 139)


def test_estimate_matches_the_soak_itself():
    # the Performance soak: 5000 requests × 256 output tokens in ~35 min at 596 tok/s
    e = estimate(5000 * 256, 596, 139, 0.40)
    assert e.hours * 60 == pytest.approx(35.8, abs=0.1)
    assert e.kwh == pytest.approx(0.0829, abs=0.0005)


def test_hardware_amortisation():
    # $3650 over 1 year at 1 h/day = $10/h; 596 tok/s = 2.1456M tokens/h → $4.66 per 1M
    assert hardware_cost_per_million(596, 3650, 1, 1) == pytest.approx(10 / 2.1456, rel=1e-4)


def test_breakeven_reachable_and_not():
    k = breakeven(596, 139, 0.40, hw_cost=3600, years=3, hours_per_day=4, api_per_m=1.00)
    assert k.fixed_per_month == pytest.approx(100)
    assert k.tokens_per_month == pytest.approx(100 / ((1.00 - k.local_energy_per_m) / 1e6))
    assert k.reachable  # ~103M needed, capacity ~257M

    cheap = breakeven(596, 139, 0.40, hw_cost=3600, years=3, hours_per_day=4, api_per_m=0.01)
    assert cheap.tokens_per_month is None and not cheap.reachable  # API below the electricity cost


def test_bad_input():
    with pytest.raises(ValueError):
        joules_per_token(0, 100)
