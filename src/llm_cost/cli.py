"""Command line:  uv run llm-cost table | estimate | breakeven | sensitivity   (add --help to any)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from .calc import breakeven as _breakeven
from .calc import energy_cost_per_million, hardware_cost_per_million
from .calc import estimate as _estimate
from .model import load_baseline, load_settings
from .report import markdown, rows, text

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__)

Config = Annotated[Path, typer.Option("--config", "-c", help="Settings file")]
Price = Annotated[float | None, typer.Option("--price", "-p", help="$ per kWh (default: from the config)")]
Overhead = Annotated[
    float | None, typer.Option("--overhead-w", help="Watts to add for the rest of the laptop")
]
RunId = Annotated[str | None, typer.Option("--run", "-r", help="Run id from data/baseline.yaml")]


def _ctx(config: Path, price: float | None, overhead: float | None):
    s = load_settings(config)
    base = Path(s.baseline)
    if not base.is_absolute():
        base = (config.parent.parent / base) if config.parent.name == "configs" else base
    b = load_baseline(base)
    return s, b, s.price_per_kwh if price is None else price, s.overhead_w if overhead is None else overhead


def _count(s: str) -> float:
    """50M, 2.5B, 750k or a plain number."""
    s = s.strip().upper().replace(",", "").replace("_", "")
    mult = {"K": 1e3, "M": 1e6, "B": 1e9}.get(s[-1:], 1)
    return float(s[:-1] if mult != 1 else s) * mult


@app.command()
def table(
    config: Config = Path("configs/default.yaml"),
    price: Price = None,
    overhead_w: Overhead = None,
    fmt: Annotated[str, typer.Option("--format", "-f", help="text or md")] = "text",
) -> None:
    """Energy and electricity cost per million output tokens for every measured run."""
    _, b, p, o = _ctx(config, price, overhead_w)
    t = rows(b, p, o)
    typer.echo(markdown(t) if fmt == "md" else text(t))
    typer.echo(f"\n{b.model} · {b.workload} · {b.hardware}")
    typer.echo(f"${p:g}/kWh · {'GPU power only' if not o else f'GPU + {o:g} W for the rest of the laptop'}")


@app.command()
def estimate(
    tokens: Annotated[str, typer.Argument(help="Output tokens, e.g. 50M")],
    config: Config = Path("configs/default.yaml"),
    run: RunId = None,
    price: Price = None,
    overhead_w: Overhead = None,
) -> None:
    """How long, how much energy and how much electricity a job of N tokens takes."""
    s, b, p, o = _ctx(config, price, overhead_w)
    r = b.run(run or s.default_run)
    e = _estimate(_count(tokens), r.tok_s, r.gpu_w + o, p)
    typer.echo(f"{e.tokens:,.0f} tokens on '{r.label}' ({r.tok_s:g} tok/s, {r.gpu_w + o:g} W)")
    typer.echo(f"  time         {e.hours:,.2f} h")
    typer.echo(f"  energy       {e.kwh:,.3f} kWh")
    typer.echo(f"  electricity  ${e.energy_cost:,.2f} at ${p:g}/kWh")


@app.command()
def breakeven(
    hw_cost: Annotated[float, typer.Option("--hw-cost", help="What the laptop cost, $")],
    api_price: Annotated[
        float, typer.Option("--api-price", help="The API's $ per 1M OUTPUT tokens you compare with")
    ],
    years: Annotated[float, typer.Option(help="Years you'll use it for models")] = 3,
    hours_per_day: Annotated[float, typer.Option("--hours-per-day", help="Hours a day it runs models")] = 4,
    config: Config = Path("configs/default.yaml"),
    run: RunId = None,
    price: Price = None,
    overhead_w: Overhead = None,
) -> None:
    """At what monthly volume does the laptop beat paying an API?"""
    s, b, p, o = _ctx(config, price, overhead_w)
    r = b.run(run or s.default_run)
    k = _breakeven(r.tok_s, r.gpu_w + o, p, hw_cost, years, hours_per_day, api_price)
    hw_m = hardware_cost_per_million(r.tok_s, hw_cost, years, hours_per_day)
    typer.echo(f"Run '{r.label}' · {r.tok_s:g} tok/s · {r.gpu_w + o:g} W · ${p:g}/kWh")
    typer.echo(f"  electricity          ${k.local_energy_per_m:.4f} per 1M tokens")
    typer.echo(
        f"  laptop, spread out   ${k.fixed_per_month:,.2f} per month (${hw_m:.4f} per 1M if busy {hours_per_day:g} h/day)"
    )
    typer.echo(f"  API                  ${api_price:g} per 1M tokens")
    typer.echo(
        f"  laptop capacity      {k.capacity_per_month / 1e6:,.0f}M tokens per month at {hours_per_day:g} h/day"
    )
    if k.tokens_per_month is None:
        typer.echo("  → the API is cheaper than the electricity alone; the laptop never breaks even on cost.")
    elif k.reachable:
        typer.echo(
            f"  → break-even at {k.tokens_per_month / 1e6:,.0f}M tokens per month — within what the laptop can make."
        )
    else:
        typer.echo(
            f"  → break-even needs {k.tokens_per_month / 1e6:,.0f}M tokens per month — more than the laptop makes "
            f"in {hours_per_day:g} h/day, so on cost alone the API wins at this price."
        )


@app.command()
def sensitivity(
    prices: Annotated[str, typer.Option(help="Comma-separated $ per kWh")] = "0.30,0.40,0.50",
    config: Config = Path("configs/default.yaml"),
    overhead_w: Overhead = None,
    fmt: Annotated[str, typer.Option("--format", "-f", help="text or md")] = "text",
) -> None:
    """$ per 1M tokens for every run at several electricity prices — when you don't know your exact rate."""
    _, b, _, o = _ctx(config, None, overhead_w)
    P = [float(x) for x in prices.split(",") if x.strip()]
    t = [
        {
            "Run": r.label,
            **{f"${q:g}/kWh": f"{energy_cost_per_million(r.tok_s, r.gpu_w + o, q):.4f}" for q in P},
        }
        for r in b.runs
    ]
    typer.echo(markdown(t) if fmt == "md" else text(t))


if __name__ == "__main__":
    app()
