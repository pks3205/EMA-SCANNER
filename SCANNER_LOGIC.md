# Scanner logic

All formulas are deterministic and unit-tested. Nothing is an AI probability.

## EMA

EMA 5, 20, 50, 100, 200. SMA seed at `period`, then Wilder/Yahoo-style multiplier `2/(period+1)`.

**Compression %**

```
(max(EMA5,20,50,100,200) - min(...)) / price * 100
```

Default buckets (config, not hardcoded in call sites):

- ≤ 0.50% Extreme
- ≤ 1.00% Tight
- ≤ 2.00% Moderate
- else Wide

**Alignment**

- Bullish: EMA5 > EMA20 > EMA50 > EMA100 > EMA200
- Bearish: reverse
- Mixed: anything else

Slope = % change over 3 bars. Crossover = EMA5 vs EMA20 in the last 5 bars.

## Volume

`RVOL = current / average(lookback=20, excluding current bar)`

Buckets: Low < 0.75, Normal < 1.25, Elevated < 2.0, else High.

## OI / PCR

`PCR = Put OI / Call OI` when both exist. Never fabricated.

Structure (classification, not a prediction):

| Price | OI | Label |
| --- | --- | --- |
| ↑ | ↑ | Long Buildup |
| ↓ | ↑ | Short Buildup |
| ↑ | ↓ | Short Covering |
| ↓ | ↓ | Long Unwinding |
| else |  | Neutral/Unclear |

Non-F&O: `N/A — Non-F&O`. They still pass EMA+volume filters.

## Score (0–100)

Configurable weights (default 25/20/20/15/10/5/5). For non-F&O the OI weight is **redistributed** to EMA structure and volume — missing OI is not a penalty.

Quality bands: Excellent ≥85, Strong ≥70, Developing ≥55, Watch ≥40, Weak ≥20, else Insufficient Data.

Labels used: Strong Setup / Developing / Watch / Weak / Insufficient Data. Never BUY/SELL.

## Default auto-scan

NIFTY 500 · 5m · compression ≤ 1% · RVOL ≥ 1.25 · PCR 1.00–1.20 AUTO · MTF on · liquidity on.

Top N ranked by score. Changes: NEW ENTRY / MOVED UP / MOVED DOWN / UNCHANGED / DROPPED OUT.

## Replay

`CandleSet.as_of(ts)` drops bars with timestamp > ts before any EMA/RVOL/score is computed.

## Lifecycle

Compression → Early Expansion → Breakout/Breakdown context → Trend → Exhaustion/Invalidation, from measurable compression, expansion, RVOL and zone proximity only.
