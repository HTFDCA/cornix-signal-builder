# Cornix Signal Builder & Validator — a Claude skill

Write signals that **Cornix parses the first time** — and see the risk before you post.

Signal channel admins know the pain: one long dash, a stop on the wrong side or a wrong trailing line, and Cornix
silently ignores part of the signal (or the whole trade). This skill builds the exact Cornix free-text format and
checks every rule from the Cornix docs.

## What it supports

- Up to **10 entries** and **10 take-profits**, one stop
- Regular, **Breakout** (max 2 entries), **entry zone**, market entry
- Leverage **Isolated / Cross** and the `Exchanges:` line
- **Every Cornix trailing type** under `Trailing Configuration:`
  - Trailing entry and trailing take-profit (`Percentage`, min 0.4 %)
  - Stop: **Breakeven**, **Moving Target**, **Moving 2 Target**, **Percent Below Highest**, **Percent Below Triggers**
  - Triggers: `Target (n)` or `Percent (x%)`, with the Cornix rules for each type
- Amount / risk lines (`Amount per trade 5%`, `Risk 1% of your portfolio`)

## What it parses (validate mode)

The parser reads a signal the way the Cornix parser does (keywords from the Cornix help center):

- Pair: `#BTC/USDT`, `BTC/USDT`, `#BTCUSDT`, `BTCUSDT`
- Entries: `Buy` / `Entry` / `Entry Targets`, `Entry zone` / `Buy zone 100-200`, `Enter above` / `Enter below`
  (breakout), `Buy at current price`; prices on one line (`Buy 100 300 200 400` — sorted by direction, like Cornix)
  or numbered (`1) 100`)
- Take-profits: `Take Profit` / `TP` / `TP1:` / `Target` / `Sell`; stop: `Stop` / `SL` / `Stop loss`
- Leverage: `Leverage: Isolated 5x`, `Lev 10x`, `Long Cross x20`; `LONG` / `SHORT` (optional, Cornix infers it)
- `Amount 5%`, `Amount per trade 5%`, `Risk management 1%`, `RM: 10%` (first number of a range)
- Emoji and bullets in front of the keywords are ignored
- Prices without decimals: `30K` for 0.0003 (Cornix satoshi style) or `4256` for 0.4256 are moved by a power of 10 to
  the signal's median price, or to the exchange price with `--ref-price 0.43`

For other tools: `parse_signal(text, ref_price=None)` returns the parsed signal, errors, warnings and notes.

## What it checks

Errors (Cornix would reject or ignore it): stop not beyond every entry, more than 10 targets, a take-profit on the stop
side, Moving Target with a percent trigger, Moving 2 Target below Target (2), trigger target above the number of TPs,
trailing below the Cornix minimums, long dashes (– —) instead of `-`, unrecognised trailing lines.

Warnings: entries not ordered against the trade, TP1 not beyond E1 (Cornix may close the signal at once), unordered
TPs, entries closer than 0.1 %, very tight trailing, trailing wider than its trigger, high leverage, ratios not summing to 100 %.

Metrics: full-ladder average entry, entry gaps, risk to the stop (from E1, from the average, in % of margin at your
leverage — with a liquidation warning), reward and R:R per take-profit, where the trailing stop activates.

## Install

**Claude Code / Claude apps with skills:** copy the `cornix-signal-builder` folder into your skills directory
(e.g. `~/.claude/skills/cornix-signal-builder/`) and ask Claude: *"Build a Cornix signal: SOL long, entries ..., stop ..."*
or *"Check this signal before I post it"*.

**Plain Python** (standard library only):

```bash
python3 scripts/cornix_signal.py build --json examples/signal_dca_long.json
python3 scripts/cornix_signal.py validate examples/signal_to_check.txt
python3 scripts/cornix_signal.py validate my_signal.txt --ref-price 0.43   # fix prices written without decimals
```

## Example

```bash
python3 scripts/cornix_signal.py build --symbol SOLUSDT --entries 151.2,150.1,148.9,147.6 --stop 146.5 \
  --tps 153,155,158 --leverage 5 --trail-tp 0.5 --stop-trailing moving_2_target --trigger target:2 \
  --entry-ratios 30,30,20,20
```

```
#SOL/USDT

Exchanges: Bybit USDT
Signal Type: Regular (Long)
Leverage: Isolated (5X)

Entry Targets:
1) 151.2
2) 150.1
3) 148.9
4) 147.6

Take-Profit Targets:
1) 153
2) 155
3) 158

Stop Targets:
1) 146.5

Trailing Configuration:

Take-Profit: Percentage (0.5%)
Stop: Moving 2 Target - Trigger: Target (2)
```

```
  E1 151.2 | full-ladder average 149.69 (entry ratios 30/30/20/20)
  entry gaps: 0.73% / 0.80% / 0.87% (smallest 0.73%), ladder width 2.38%
  risk to the stop: from E1 3.11% | from the full average 2.13% = 10.7% of margin at 5x (+ fees)
  TP1 153: +2.21% from the full average, +1.19% from E1 | R:R 1:1.04
  TP2 155: +3.55% from the full average, +2.51% from E1 | R:R 1:1.66
  TP3 158: +5.55% from the full average, +4.50% from E1 | R:R 1:2.61
RESULT: VALID
```

The exact syntax follows the Cornix Help Center (Signal Posting, Signal Posting Format). Cornix may change its
parser; if something stops parsing, open an issue.

## Who made this

Made by **HTF Adaptive DCA Signals** — every signal in our channel is built with this exact format.
See also our [DCA backtester](https://github.com/HTFDCA/dca-backtester),
[trade results video](https://github.com/HTFDCA/trade-results-video),
[AI Cornix autotrader](https://github.com/HTFDCA/ai-cornix-autotrader) (let an AI agent trade through Cornix) and
[Telegram signal auditor](https://github.com/HTFDCA/telegram-signal-auditor) (audit any signal channel: claimed results vs candles) skills.

- Telegram channel: https://t.me/freesignalsch
- Auto-trade the signals with Cornix: https://dashboard.cornix.io/register/E2B9CD75
- Copy our account on Bybit: https://bybit.onelink.me/EhY6/w3ffhm7b?action=inviteToCopy

The Cornix and Bybit links are referral links; using them costs you nothing extra. Not affiliated with Cornix.

## Support this project

Free and open source. If it saves you time, you can support further development with USDT:

| Network | Address |
|---|---|
| BNB Smart Chain (BEP20) | `0x3824A8920199CB059a22297bfCFeDd555df093cb` |
| Ethereum (ERC20) | `0x3824A8920199CB059a22297bfCFeDd555df093cb` |
| Tron (TRC20) | `TYzVA6S7F8kUnPsQj8kebYcSc1nRobqQwB` |

Send **USDT only**, and only on the network shown next to the address. Coins sent on another network may be lost.
Starring the repository and sharing it helps too.

## Disclaimer

The tool checks the signal format and the arithmetic, not whether a trade is a good idea. Not financial advice.
Trading leveraged futures can lose part or all of your capital.

## License

MIT
