"""Turns runs into rows and renders them as a Markdown or plain-text table."""

from __future__ import annotations

from .calc import energy_cost_per_million, joules_per_token, kwh_per_million, tokens_per_joule
from .model import Baseline


def rows(b: Baseline, price_per_kwh: float, overhead_w: float = 0.0) -> list[dict]:
    out = []
    for r in b.runs:
        w = r.gpu_w + overhead_w
        out.append(
            {
                "Run": r.label,
                "Tokens/s": f"{r.tok_s:g}",
                "Watts": f"{w:g}",
                "Tokens per J": f"{tokens_per_joule(r.tok_s, w):.2f}",
                "J per token": f"{joules_per_token(r.tok_s, w):.3f}",
                "Wh per 1M": f"{kwh_per_million(r.tok_s, w) * 1000:.1f}",
                "$ per 1M": f"{energy_cost_per_million(r.tok_s, w, price_per_kwh):.4f}",
            }
        )
    return out


def markdown(table: list[dict]) -> str:
    cols = list(table[0])
    right = {c for c in cols if c != "Run"}
    head = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join("---:" if c in right else "---" for c in cols) + " |"
    body = ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in table]
    return "\n".join([head, sep, *body])


def text(table: list[dict]) -> str:
    cols = list(table[0])
    w = {c: max(len(c), *(len(str(r[c])) for r in table)) for c in cols}

    def line(r: dict) -> str:
        return "  ".join(str(r[c]).ljust(w[c]) if c == "Run" else str(r[c]).rjust(w[c]) for c in cols)

    return "\n".join([line({c: c for c in cols}), "  ".join("-" * w[c] for c in cols), *map(line, table)])
