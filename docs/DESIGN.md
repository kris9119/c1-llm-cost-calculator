# Design

- **Data vs settings.** `data/baseline.yaml` is what was measured (append-only); `configs/default.yaml` is what you assume (price, overhead).
- **Pure core.** `calc.py` is arithmetic only, so tests pin every formula to hand-worked numbers from the Dec 14 soaks.
- **Validation.** Pydantic rejects zero or negative tokens/s and watts, and unknown run ids name the valid ones.
- **Honest defaults.** The default run is the sustained soak, not the burst; the table says "GPU power only" unless overhead is set.
- **No stored API prices.** They go stale; the user passes today's price.
