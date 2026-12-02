# Strategy: buy the dip, then let it run

## The market, as the dev window shows it

- 1,440 one-minute bars of CBBTC/USDC, Nov 30 18:00 – Dec 1 18:00 UTC.
- The window dips first (low −1.6% from the open, around bar 150), then
  walks up slowly to +4.2% (bar 1029) and fades to +2.87% at the close.
- A minute moves ~7 bps on average; an hour's range is usually 40–180 bps.
- A full-size round trip costs ~30–40 bps (4 bps fee + 2 bps slippage +
  ~12 bps pool impact each way at dev depths). Any trade must clear that.
- Buy-and-hold on the window: +$25.26, max drawdown 1.94%, 1 trade.

## What did not work (tried, measured, rejected)

Two earlier versions bought breakouts and pullbacks inside an uptrend
(fast EMA above slow EMA, buy the step back or the new high). On the dev
window they made **−$0.83 (18 fills) and −$27.63 (16 fills)**. The buys
fired with the price sitting on its 60-bar high after a 30-minute run-up,
and the price then mean-reverted into the stop, losing ~1.5% a time, while
the winners were cut short by a 70–140 bps trailing stop. At this timescale
30-minute momentum does not persist; the slow drift does. Those entry rules
were deleted, not widened.

## What the bot does now

One idea, two ways in, three ways out. Long only, one position, full size.

**Entry 1 — the dip (the main entry).** Buy when all three hold:
- price ≥ 120 bps below its 2-hour high;
- the last hour is down ≥ 30 bps (it is a real dip, not noise);
- the last 5 minutes are flat-to-up (the fall has paused, not reversed
  and run away — we buy the pause near the low, never the falling leg).

**Entry 2 — the catch-up.** Only if we have never traded, only after bar
300, only when the 4-hour return is ≥ 150 bps, the fast EMA is above the
slow EMA, and the price is within 50 bps of its 90-bar high. This is for a
window that never dips: ride the running uptrend rather than sit in cash.

**Pacing.** At most 3 entries per day, at least 90 bars apart, no new entry
after bar 1200 (final four hours). A choppy day can therefore cost at most
three small stopped-out trades.

**Exits (while long).**
- Hard stop: −200 bps from the entry close. One trade can lose ~2%.
- Trailing stop: −250 bps from the best close since entry — wide enough
  that a normal hourly swing (40–180 bps) does not shake a good trade out.
- Trend break: fast EMA back under slow EMA *and* the last hour down
  ≥ 150 bps.
- No time exit and no take-profit: a winning trade rides to the end of the
  window (the harness flattens it at the last close).
- Non-hard exits are suppressed for the first 10 bars after entry, because
  the fill lands at the next bar's open, a minute away from the decision
  close, and judging a fresh trade on that noise would churn it out.

## Why it should survive an unseen window

- **Up window with a dip:** buys low, rides the drift — the dev case.
- **Up window with no dip:** the catch-up entry buys the trend late and
  rides it.
- **Down window:** the dip entry fires, the hard stop caps the loss at
  ~2% (+ fees); at most three such trades, ~6% worst case, far inside the
  25% drawdown guardrail.
- **Sideways window:** at most three dip buys, each stopped out small;
  the wide trail keeps it from churning on every hourly swing.
- **Fees:** a 1-trade day pays ~$0.81 in fees; doubling the fees (the
  grader's cost-sensitivity check) barely moves the result.

## Parameters

| Parameter | Value | Why |
|---|---|---|
| Fast / slow EMA | 12 / 48 bars | quarter-hour reaction vs last-hour direction |
| History before trading | 60 bars | averages and 2-hour high must exist |
| Dip | ≥ 120 bps below 120-bar high | a real dip, not 1-minute noise |
| Dip hour | ≤ −30 bps over 60 bars | confirms the dip |
| Dip pause | ≥ 0 bps over 5 bars | fall has stopped, not accelerating |
| Catch-up 4h return | ≥ 150 bps | a genuine running uptrend |
| Trailing stop | 250 bps | above the usual hourly range |
| Hard stop | 200 bps | one trade loses ~2% at most |
| Trend-break hour | ≤ −150 bps | strong confirmation, not a wobble |
| Cooldown / max entries | 90 bars / 3 | caps chop-day losses |
| No new entry after | bar 1200 | no late-day gambles |

Sensitivity (offline simulator, same fills as the grader): dip 100 bps →
+$34.77; dip 140 bps → +$17.38; trail 200 bps → +$36.26; trail 300 bps →
+$36.26; stop 150/250 bps → +$36.26. Every perturbation stays positive
with a single trade — the result is the entry-plus-hold shape, not a
knife-edge parameter.
