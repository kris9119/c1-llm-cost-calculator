"""The arithmetic, kept free of I/O so it is easy to test.

Energy per token is power divided by throughput:  J/token = W / (tokens/s).
One kWh is 3.6 million joules, so for a million tokens:  kWh per 1M = W / (tokens/s) / 3.6.
"""

from __future__ import annotations

from dataclasses import dataclass

J_PER_KWH = 3_600_000
SECONDS_PER_MONTH = 30 * 24 * 3600


def joules_per_token(tok_s: float, watts: float) -> float:
    if tok_s <= 0:
        raise ValueError("tokens/s must be positive")
    return watts / tok_s


def tokens_per_joule(tok_s: float, watts: float) -> float:
    return tok_s / watts


def kwh_per_million(tok_s: float, watts: float) -> float:
    return joules_per_token(tok_s, watts) * 1_000_000 / J_PER_KWH


def energy_cost_per_million(tok_s: float, watts: float, price_per_kwh: float) -> float:
    return kwh_per_million(tok_s, watts) * price_per_kwh


def hardware_cost_per_hour(hw_cost: float, years: float, hours_per_day: float) -> float:
    """Spread the purchase price over the hours you actually run models."""
    if years <= 0 or hours_per_day <= 0:
        raise ValueError("years and hours per day must be positive")
    return hw_cost / (years * 365 * hours_per_day)


def hardware_cost_per_million(tok_s: float, hw_cost: float, years: float, hours_per_day: float) -> float:
    tokens_per_hour = tok_s * 3600
    return hardware_cost_per_hour(hw_cost, years, hours_per_day) / tokens_per_hour * 1_000_000


@dataclass(frozen=True)
class Estimate:
    tokens: float
    hours: float
    kwh: float
    energy_cost: float


def estimate(tokens: float, tok_s: float, watts: float, price_per_kwh: float) -> Estimate:
    seconds = tokens / tok_s
    kwh = watts * seconds / J_PER_KWH
    return Estimate(tokens=tokens, hours=seconds / 3600, kwh=kwh, energy_cost=kwh * price_per_kwh)


@dataclass(frozen=True)
class Breakeven:
    local_energy_per_m: float  # $ per 1M tokens, electricity only
    fixed_per_month: float  # $ per month, the laptop spread over its life
    api_per_m: float  # $ per 1M tokens from the API you compare with
    tokens_per_month: float | None  # monthly volume where local = API; None if local never wins
    capacity_per_month: float  # most tokens the laptop can make in your hours per day

    @property
    def reachable(self) -> bool:
        return self.tokens_per_month is not None and self.tokens_per_month <= self.capacity_per_month


def breakeven(
    tok_s: float,
    watts: float,
    price_per_kwh: float,
    hw_cost: float,
    years: float,
    hours_per_day: float,
    api_per_m: float,
) -> Breakeven:
    """Monthly token volume T where   hw_cost/(years*12) + energy*T  =  api*T."""
    e = energy_cost_per_million(tok_s, watts, price_per_kwh)
    fixed = hw_cost / (years * 12)
    cap = tok_s * 3600 * hours_per_day * 30
    t = None if api_per_m <= e else fixed / ((api_per_m - e) / 1_000_000)
    return Breakeven(
        local_energy_per_m=e,
        fixed_per_month=fixed,
        api_per_m=api_per_m,
        tokens_per_month=t,
        capacity_per_month=cap,
    )
