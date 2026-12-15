# Requirements

1. Given measured output tokens/s and GPU watts, report J/token, tokens/J, Wh and $ per 1M output tokens.
2. Electricity price and extra (non-GPU) watts are settings, overridable per command.
3. Estimate time, kWh and $ for a job of N tokens on a chosen run.
4. Break-even: the monthly token volume where laptop (amortised price + electricity) equals an API price, with a capacity check.
5. Show cost at several electricity prices when the exact rate is unknown.
6. Runs offline; no secrets; output as plain text or Markdown for the README.
