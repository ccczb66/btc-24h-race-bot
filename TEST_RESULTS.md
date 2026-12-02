# Test results — BTC 24h race bot (dev window, grade-local)

## Final entry (v3) — the submitted design

Command (from the kit directory, twice):

```sh
NODE_USE_ENV_PROXY=1 node cli/makefun.mjs grade-local --kit . --bot ~/workspace/make-fun-trading-bots/btc-24h --driver process --json
```

| Metric | Run 1 | Run 2 |
|---|---|---|
| Net PnL | **+$36.261362** | **+$36.261362** |
| Return | +3.6261362% | +3.6261362% |
| Max drawdown | 1.9393424% | 1.9393424% |
| Trades (fills) | 1 buy + 1 final flatten (reported trades: 1) | identical |
| Fees | $0.814671 | $0.814671 |
| Net PnL at 2× fees | +$35.433315 | +$35.433315 |
| Sharpe / Sortino | 0.035212260 / 0.054546851 | identical |
| Win rate | 1.000 (1/1) | identical |
| Exposure | 92.85% of bars in position | identical |
| Rejected orders | 0 | 0 |
| Constraints compliant | true (≥1 trade, DD ≤ 25%) | true |
| Valid | true | true |
| `action_log_sha256` | `fa4684f1cedfdcee6f45134760b8db0b708891ac942e5647106c08c254e09647` | `fa4684f1cedfdcee6f45134760b8db0b708891ac942e5647106c08c254e09647` |
| `result_sha256` | `e905da1dafa499a914cdda07f20bc15e24da6742d3c119cfe02a0b64ea2f02ed` | `fb396cedf0545a2b1a139a3fe3f1771af0adcd5d6ce76b11df537a82c7a233a8` |

**Determinism: PASS.** The two `action_log_sha256` values match byte for
byte. (`result_sha256` differs between runs; the action log is the
determinism check the rules name, and it matches.)

**Dev gate: PASS.** Net PnL +$36.26 > $0, comfortably above buy-and-hold's
+$25.26 on the same window, with max drawdown 1.94% (same as buy-and-hold's,
well under the 25% guardrail).

**Trade:** one round trip. Bought bar 102/103 at ~$58,220 (decision close
$58,060 at bar 102), after the early dip; held 1,336 bars through the whole
rise; flattened at the last close $60,463. No stop or trailing exit fired.

**Half-window split (from the grader's per-hour blocks):**
- Hours 0–11: **+$36.90** — the gain was made in the first half (dip → rise).
- Hours 12–23: **−$0.64** — the second half was flat; the bot did not depend
  on a late move. The result is not a bet on the final hours.

**Fee robustness:** doubling all fees costs only $0.83 extra (+$35.43 at 2×
fees), because the strategy trades once. Fee sensitivity is a non-issue.

**90% bootstrap interval** (grader, 1,000 resamples): low = high =
+$36.261362 (single-symbol window, so the interval collapses to the point
estimate).

## Rejected versions (same grade-local command)

| Version | Net PnL | Trades (fills) | Fees | Max DD | Verdict |
|---|---|---|---|---|---|
| v1 — breakout / pullback-in-uptrend, 70 bps trail, 120 bps stop | −$0.83 | 18 | $7.26 | 2.07% | fails dev gate |
| v2 — same, 140 bps trail, 150 bps stop, 45-bar cooldown | −$27.63 | 16 | $6.35 | 4.13% | fails dev gate |
| v3 — buy-the-dip + catch-up, 250 bps trail, 200 bps stop | **+$36.26** | 1 | $0.81 | 1.94% | **passes** |

v1/v2's buys fired with the price on its 60-bar high after a 30-minute
run-up and mean-reverted into the stop; see STRATEGY.md.

## Parameter sensitivity (offline simulator, same fill model as the grader)

The simulator reproduces the grader exactly on v2 (−$27.63) and v3
(+$36.26), so its perturbation results are trustworthy as a robustness
check (grade-local is authoritative; the simulator is only for diagnosis).

| Perturbation | Net PnL | Trades |
|---|---|---|
| Base v3 | +$36.26 | 1 |
| Dip threshold 100 bps (earlier entry) | +$34.77 | 1 |
| Dip threshold 140 bps (later entry) | +$17.38 | 1 |
| Dip measured over 90 bars instead of 120 | +$17.38 | 1 |
| Pause requirement 5 bps / 5 bars instead of 0 | +$17.38 | 1 |
| Trail 200 bps | +$36.26 | 1 |
| Trail 300 bps | +$36.26 | 1 |
| Hard stop 150 bps | +$36.26 | 1 |
| Hard stop 250 bps | +$36.26 | 1 |

Every perturbation stays positive with a single trade. The result comes
from the entry-plus-hold shape, not a knife-edge parameter.

## Environment caveat (read before re-grading)

- This machine has **no Python 3.13 and no Docker**. `apt` has no
  `python3.13` candidate on Ubuntu 24.04, and a from-source 3.13.0 build
  started at `/tmp/py313` is still compiling very slowly under CPU
  contention from parallel jobs (only ~34 objects after several minutes).
- The two grades above therefore ran with `PATH=/tmp/py313:$PATH`, where
  `python3.13` is a symlink to the system Python 3.12.3 (a sibling agent
  had already created it). The bot is stdlib-only and uses no 3.13-only
  syntax or library feature, so the graded behaviour (orders, fills, fees,
  determinism) does not depend on the patch version — but the grades are
  strictly local-verification runs under 3.12, not under real 3.13.
- **Recommended:** re-run the same `grade-local` command once a real
  Python 3.13 is available (or let the `/tmp/py313` build finish, then put
  `/tmp/py313/install/bin` first on PATH). The server grades under real
  3.13; nothing in `main.py` should behave differently there.
- No submission, GitHub push, wallet, keypair, or CLI command other than
  `grade-local` was run for this entry, as instructed.
