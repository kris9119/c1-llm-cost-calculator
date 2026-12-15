"""Typed inputs: the measured runs (data/baseline.yaml) and your settings (configs/default.yaml)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, PositiveFloat


class Run(BaseModel):
    """One measured run: output tokens per second across all users, and average GPU power."""

    id: str
    label: str
    mode: str
    kind: Literal["sustained", "burst"]
    tok_s: PositiveFloat
    gpu_w: PositiveFloat
    gpu_c_peak: float | None = None
    minutes: float | None = None
    requests: int | None = None


class Baseline(BaseModel):
    hardware: str
    software: str
    model: str
    workload: str
    runs: list[Run] = Field(min_length=1)

    def run(self, run_id: str) -> Run:
        for r in self.runs:
            if r.id == run_id:
                return r
        raise KeyError(f"no run '{run_id}' — choose one of: {', '.join(r.id for r in self.runs)}")


class Settings(BaseModel):
    baseline: str = "data/baseline.yaml"
    price_per_kwh: float = Field(0.40, ge=0)
    overhead_w: float = Field(0, ge=0)
    default_run: str = "perf-soak"


def _yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_settings(path: Path) -> Settings:
    return Settings(**_yaml(path)) if path.exists() else Settings()


def load_baseline(path: Path) -> Baseline:
    return Baseline(**_yaml(path))
