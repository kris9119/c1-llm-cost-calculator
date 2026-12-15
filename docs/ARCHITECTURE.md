# Architecture

```
configs/default.yaml ─┐
                      ├─► model.py (Settings, Baseline, Run) ─► calc.py (formulas) ─► report.py (rows → md / text)
data/baseline.yaml ───┘                                                    ▲
                                       cli.py (Typer: table · estimate · breakeven · sensitivity)
```
