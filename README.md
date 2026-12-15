# C1 · What does a local LLM cost per million tokens?

A small calculator that turns **measured** throughput and GPU power into energy and electricity cost per million output tokens — and tells you at what monthly volume a laptop beats paying an API.

Every number here comes from real runs on my lab laptop (Phase 0, Dec 14, 2026), not from spec sheets.

## The problem

"Running models locally is free" is wrong, and "APIs are always cheaper" is too simple. The honest answer needs three inputs most people guess: **tokens per second under real load**, **watts while doing it**, and **what the hardware cost**. I measured the first two; this tool does the arithmetic.

## How to run

```bash
uv sync
uv run llm-cost table                          # every measured run, $ per 1M tokens at your $/kWh
uv run llm-cost table --price 0.35 -f md       # your rate, as Markdown
uv run llm-cost sensitivity                    # $0.30 / $0.40 / $0.50 per kWh side by side
uv run llm-cost estimate 50M --run custom-soak # time, kWh and $ for a 50M-token job
uv run llm-cost breakeven --hw-cost <what you paid> --api-price <API $ per 1M output tokens>
uv run pytest -q
```

Settings live in `configs/default.yaml` (electricity price, extra watts, default run). The measurements live in `data/baseline.yaml`.

## Results

Hardware: Lenovo Legion 9i Gen 10 · RTX 5090 Laptop 24 GB · Windows 11 Pro + WSL2 Ubuntu 24.04 · driver 621.24 · CUDA 13.5
Engine: vLLM v0.35.0 · Qwen2.5-7B-Instruct BF16 · `vllm bench serve`, 512 input / 256 output tokens, 16 requests at a time.
Power: GPU board power from `nvidia-smi dmon` (not wall power). Electricity: $0.40/kWh, an example rate.

| Run | Tokens/s | Watts | Tokens per J | J per token | Wh per 1M | $ per 1M |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Performance · 35-min soak | 596 | 139 | 4.29 | 0.233 | 64.8 | 0.0259 |
| Custom · 47-min soak | 449 | 90 | 4.99 | 0.200 | 55.7 | 0.0223 |
| Performance · burst | 715 | 132 | 5.42 | 0.185 | 51.3 | 0.0205 |
| Custom · burst | 552 | 92 | 6.00 | 0.167 | 46.3 | 0.0185 |
| Balance · burst | 534 | 109 | 4.90 | 0.204 | 56.7 | 0.0227 |

At other electricity prices (`uv run llm-cost sensitivity -f md`):

| Run | $0.3/kWh | $0.4/kWh | $0.5/kWh |
| --- | ---: | ---: | ---: |
| Performance · 35-min soak | 0.0194 | 0.0259 | 0.0324 |
| Custom · 47-min soak | 0.0167 | 0.0223 | 0.0278 |
| Performance · burst | 0.0154 | 0.0205 | 0.0256 |
| Custom · burst | 0.0139 | 0.0185 | 0.0231 |
| Balance · burst | 0.0170 | 0.0227 | 0.0283 |

**What it says**

- **Electricity is a rounding error:** about 2–3 cents per million output tokens on the GPU. Even if the whole laptop draws twice the GPU's power, it stays under a dime.
- **Quote sustained, not burst.** The 35-minute soak runs 17% below the 64-prompt burst (596 vs 715 tok/s), because new prompts keep interrupting decoding. The soak is what serving looks like.
- **The lower power mode is the efficient one.** Custom (94 W cap) makes 25% fewer tokens per second but uses 35% less power: 16% more tokens per joule.
- **The real cost is the hardware.** Spread over its life, the laptop costs far more per month than the power it burns. `breakeven` shows whether your monthly volume ever pays that back against an API — and the answer depends far more on the API price and your hours per day than on the electricity rate.

## How the maths works

```
J per token      = watts / (tokens per second)
kWh per 1M       = J per token × 1,000,000 / 3,600,000
$ per 1M         = kWh per 1M × $ per kWh
laptop per month = price / (years × 12)
break-even T     = laptop per month / (API $ per token − electricity $ per token)
```

`breakeven` also checks capacity: the most tokens the laptop can make in your hours per day. If break-even needs more than that, it says the API wins at that price.

## Trade-offs and limits

- **GPU power only.** CPU, RAM, screen and fans are not in `gpu_w`. Add them with `--overhead-w` if you measure at the wall.
- **Output tokens only.** Each request also had 512 input tokens; their prefill energy is included in the watts, but the cost is reported per *output* token — the usual unit for API prices too.
- **One model, one shape.** A 7B BF16 model with 512/256-token requests at 16 concurrent. A quantized model, longer outputs or more users change tokens/s — measure and add a row.
- **Burst power for Performance** is 132 W, the value behind the runbook's 5.4 tokens per watt (observed 123–139 W).
- **API prices change.** The tool never stores one; pass today's price with `--api-price`.

## Next steps

- Wall-power measurements (a plug-in meter) as an `overhead_w` row.
- Rows for FP8 / AWQ quantized Qwen2.5-7B and for llama.cpp, from ★ A3.
- Feed the M2 gateway's per-request token counts into `estimate` for a live cost dashboard.

## Repo layout

```
src/llm_cost/   model.py (typed inputs) · calc.py (the maths, no I/O) · report.py (tables) · cli.py (Typer)
configs/        default.yaml — your $/kWh, extra watts, default run
data/           baseline.yaml — the measured runs
tests/          pytest: the maths against hand-worked numbers, the CLI end to end
notebooks/      walkthrough.ipynb
docs/           REQUIREMENTS · DESIGN · ARCHITECTURE
```
