"""The CLI end to end on the real baseline file (no network, no GPU needed)."""

from pathlib import Path

from typer.testing import CliRunner

from llm_cost.cli import app

ROOT = Path(__file__).resolve().parents[1]
CFG = str(ROOT / "configs" / "default.yaml")
run = CliRunner().invoke


def test_table_lists_every_run():
    r = run(app, ["table", "-c", CFG, "--price", "0.40"])
    assert r.exit_code == 0, r.output
    for label in ("Performance · 35-min soak", "Custom · 47-min soak", "Balance · burst"):
        assert label in r.output
    assert "0.0259" in r.output  # Performance soak at $0.40/kWh
    assert "GPU power only" in r.output


def test_table_markdown():
    r = run(app, ["table", "-c", CFG, "-f", "md"])
    assert r.exit_code == 0 and r.output.startswith("| Run |")


def test_estimate_units():
    r = run(app, ["estimate", "50M", "-c", CFG, "--run", "custom-soak", "--price", "0.40"])
    assert r.exit_code == 0, r.output
    assert "50,000,000 tokens" in r.output and "kWh" in r.output


def test_unknown_run_is_a_clear_error():
    r = run(app, ["estimate", "1M", "-c", CFG, "--run", "nope"])
    assert r.exit_code != 0 and "choose one of" in str(r.exception)


def test_breakeven_message():
    r = run(app, ["breakeven", "--hw-cost", "3600", "--api-price", "1", "-c", CFG])
    assert r.exit_code == 0 and "break-even at" in r.output


def test_sensitivity_columns():
    r = run(app, ["sensitivity", "--prices", "0.3,0.5", "-c", CFG])
    assert r.exit_code == 0 and "$0.3/kWh" in r.output and "$0.5/kWh" in r.output
