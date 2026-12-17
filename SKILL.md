---
name: cornix-signal-builder
description: Build and validate Cornix free-text trading signals for Telegram / Discord signal channels - up to 10 entries and 10 take-profits, one stop, leverage, Regular / Breakout / entry zone, and every Cornix trailing type (trailing entry, trailing take-profit, Breakeven, Moving Target, Moving 2 Target, Percent Below Highest, Percent Below Triggers). Use when the user wants to write a signal Cornix will parse, check a signal before posting, or see its risk / reward.
---

# Cornix signal builder & validator

Script: `scripts/cornix_signal.py` (Python 3.8+, standard library only).

## Build a signal

Collect from the user: symbol, entries (E1..En, max 10), stop, optional take-profits (max 10), leverage and type
(Isolated / Cross), exchange line (default "Bybit USDT"), signal type (regular / breakout / entry zone / market entry),
and the trailing they want. Then run:

```bash
python3 scripts/cornix_signal.py build --symbol SOLUSDT --entries 151.2,150.1,148.9 --stop 146.5 \
  --tps 153,155,158 --leverage 5 --trail-tp 0.5 --stop-trailing breakeven --trigger target:1
# or all parameters in a JSON file (see examples/):
python3 scripts/cornix_signal.py build --json examples/signal_dca_long.json
```

Trailing options (Cornix syntax, the script writes the exact lines under "Trailing Configuration:"):

| option | Cornix line | rules |
|---|---|---|
| `--trail-entry 0.5` | `Entry: Percentage (0.5%)` | min 0.4 % |
| `--trail-tp 0.5` | `Take-Profit: Percentage (0.5%)` | min 0.4 % |
| `--stop-trailing breakeven --trigger target:1` / `percent:0.5` | `Stop: Breakeven - Trigger: Target (1)` | percent min 0.05 % |
| `--stop-trailing moving_target --trigger target:1` | `Stop: Moving Target - Trigger: Target (1)` | target trigger only |
| `--stop-trailing moving_2_target --trigger target:2` | `Stop: Moving 2 Target - Trigger: Target (2)` | target only, >= 2 |
| `--stop-trailing percent_below_highest --stop-trailing-pct 0.4 --trigger percent:0.8` | `Stop: Percent Below Highest (0.4%) - Trigger: Percent (0.8%)` | target or percent trigger |
| `--stop-trailing percent_below_triggers --stop-trailing-pct 0.4 --trigger target:1` | `Stop: Percent Below Triggers (0.4%) - Trigger: Target (1)` | target or percent trigger |

Entry / take-profit RATIOS are not read by Cornix from a free-text signal (they come from the channel's trading
configuration). Pass `--entry-ratios` / `--tp-ratios` only to get correct metrics, and tell the user to set the same
ratios in Cornix.

## Validate an existing signal

```bash
python3 scripts/cornix_signal.py validate signal.txt
python3 scripts/cornix_signal.py validate signal.txt --ref-price 0.43   # current price: fixes 4256 -> 0.4256
```

The parser accepts the Cornix keywords in any common layout: `#BTC/USDT` or `BTCUSDT`, `Buy` / `Entry` /
`Entry zone` / `Enter above|below` / `Buy at current price`, prices on one line or numbered, `TP` / `Target` /
`Take Profit` / `Sell`, `Stop` / `SL`, `Leverage` / `Lev` / `Long Cross x20`, `Amount 5%`, `RM: 10%`, emoji in front.
NOTE lines show what it inferred (sorted entries, rescaled prices) - mention them to the user.

It parses the text, then reports errors (Cornix would reject or ignore something) and warnings (it would parse, but
looks risky or unintended): stop on the wrong side, more than 10 targets, take-profit before E1, bad trigger targets,
trailing below the Cornix minimums, long dashes instead of "-", missing "Trailing Configuration:" lines, etc.

## How to answer

- Show the signal text in a code block so the user can copy it, then the metrics (average entry, risk to the stop in %
  and in % of margin at the leverage, reward and R:R per take-profit, where the trailing stop activates).
- If there are ERRORS, fix them with the user before giving a final text. Explain warnings briefly.
- Never post signals anywhere yourself and never ask for exchange or Telegram keys.
- Cornix rules worth reminding: no picture in the same message as the signal, max 7 signals per minute per
  channel, prices only (no percentages) for entries / TPs / stop, standard hyphens only.
- Not financial advice: the tool checks format and arithmetic, not whether a trade is good.
