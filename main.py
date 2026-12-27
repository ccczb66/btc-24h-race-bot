"""BTC 24-hour race bot: buy the dip, then let it run.

Idea, in one paragraph: on a 1-minute chart Bitcoin mostly drifts sideways
in small steps, and a day's move is usually one slow walk in a direction,
punctuated by dips. This bot buys a genuine dip -- price at least 120 bps
below its 2-hour high, the last hour down, but the last 5 minutes no longer
falling -- and then holds it, with a wide trailing stop and a hard stop as
the only exits. If a window never dips at all, one catch-up buy rides an
already-running 4-hour rise instead of sitting in cash all day. At most
three entries per day, at least 90 minutes apart, so a choppy day can cost
at most three small stopped-out trades instead of a death by a thousand
cuts. It never shorts, never uses leverage, holds at most one position,
sized at the whole account.

Why this shape: two earlier versions of this bot bought breakouts and
pullbacks inside an uptrend, and on the dev window they lost money -- 16
fills, about $7 of fees, net -$28. Their buys fired with the price sitting
on its 60-bar high after a 30-minute run-up, and the price then
mean-reverted into the stop, losing ~1.5% a time, while the winners were
cut short by a tight trailing stop. The dip entry was the one that caught
the real move, so the bot was rebuilt around it, with exits widened until
a normal hourly swing no longer shakes it out.

Everything is integer arithmetic on the bar closes the harness sends. No
network, no clock, no files, no randomness: the same bars always produce
the same orders.

Parameters were chosen from the shape of 1-minute BTC noise, not from any
single price level: a minute moves about 7 bps on average, an hour's range
is usually 40-180 bps, and a full-size round trip costs roughly 30-40 bps
in fees, slippage and pool impact, so every threshold below is comfortably
above the noise and above the round-trip cost. Perturbing them (dip
100-140 bps, trail 200-300 bps, stop 150-250 bps) keeps the dev result
positive in every case; see TEST_RESULTS.md.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
SLIPPAGE_BPS = 100

# --- trend lengths (bars) -------------------------------------------------
FAST_LEN = 12          # fast average: reacts within a quarter-hour
SLOW_LEN = 48          # slow average: the direction of the last hour
HISTORY_NEEDED = 60    # bars before any entry is considered

# --- the dip entry ---------------------------------------------------------
# Price must sit this far below its 2-hour high, the last hour must be down,
# and the last 5 minutes must have stopped falling: the fall has paused.
DIP_BPS = 120
DIP_HOUR_MAX_BPS = -30

# --- the catch-up entry ----------------------------------------------------
# Only if we have never traded, only after bar 300, only on a strong 4-hour
# rise with the averages pointing up and the price near its 90-bar high.
CATCHUP_AFTER_SEQ = 300
CATCHUP_4H_MIN_BPS = 150
CATCHUP_NEAR_HIGH_BPS = 50

# --- exits and pacing ------------------------------------------------------
TRAIL_BPS = 250        # sell 250 bps below the best close since entry
HARD_STOP_BPS = 200    # sell 200 bps below the entry close, no exceptions
TREND_BREAK_1H_BPS = -150   # averages turned down AND the hour fell hard
COOLDOWN_BARS = 90     # bars to wait after an exit before re-entering
MAX_ENTRIES = 3        # entries per day, however the day goes
NO_NEW_ENTRY_AFTER_SEQ = 1200   # do not open in the final four hours


class _Book:
    """Per-run memory: closes, averages, and the current trade's markers."""

    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.entry_close = None
        self.entry_seq = None
        self.peak_close = None
        self.last_exit_seq = -10 ** 9
        self.entries = 0

    def note_close(self, close):
        self.closes.append(close)
        if self.ema_fast is None:
            self.ema_fast = close
            self.ema_slow = close
        else:
            # Pure integer EMA: ema = (ema * (n-1) + close * 2) // (n + 1)
            # Equivalent to alpha = 2/(n+1) with integer arithmetic
            self.ema_fast = (self.ema_fast * FAST_LEN + close * 2) // (FAST_LEN + 2)
            self.ema_slow = (self.ema_slow * SLOW_LEN + close * 2) // (SLOW_LEN + 2)

    def ret_bps(self, n):
        """Return over the last n bars, in basis points (int)."""
        if len(self.closes) <= n:
            return 0
        old = self.closes[-1 - n]
        return (self.closes[-1] - old) * 10000 // old

    def dip_bps(self, n):
        """How far the latest close sits below the high of the last n bars."""
        window = self.closes[-n:]
        high = max(window)
        return (high - self.closes[-1]) * 10000 // high


BOOK = _Book()


def _buy_all(state):
    """One full-size buy at the cash on hand, capped by the weight room."""
    room = state.weight_room(SYMBOL)
    amount = min(state.cash, room)
    if amount < 1_000_000:  # below the $1 minimum buy
        return []
    return [{"side": "buy", "symbol": SYMBOL,
             "notional_quote_units": amount, "max_slippage_bps": SLIPPAGE_BPS}]


def _sell_all(state):
    holding = state.positions.get(SYMBOL)
    if holding is None or holding.qty <= 0:
        return []
    return [{"side": "sell", "symbol": SYMBOL,
             "qty": holding.qty, "max_slippage_bps": SLIPPAGE_BPS}]


def _should_buy(state):
    close = state.close(SYMBOL)
    if close is None or len(BOOK.closes) < HISTORY_NEEDED:
        return False
    if state.seq > NO_NEW_ENTRY_AFTER_SEQ:
        return False
    if state.seq - BOOK.last_exit_seq < COOLDOWN_BARS:
        return False
    if BOOK.entries >= MAX_ENTRIES:
        return False

    # Way in 1: buy a genuine dip, while it is still a dip.
    dip = (BOOK.dip_bps(120) >= DIP_BPS
           and BOOK.ret_bps(60) <= DIP_HOUR_MAX_BPS
           and BOOK.ret_bps(5) >= 0)

    # Way in 2: catch-up for a window that never dips.
    catchup = (BOOK.entries == 0 and state.seq >= CATCHUP_AFTER_SEQ
               and BOOK.ema_fast > BOOK.ema_slow
               and BOOK.ret_bps(240) >= CATCHUP_4H_MIN_BPS
               and BOOK.dip_bps(90) <= CATCHUP_NEAR_HIGH_BPS
               and BOOK.ret_bps(30) >= 0)

    return dip or catchup


def _should_sell(state):
    close = state.close(SYMBOL)
    if close is None or BOOK.entry_close is None:
        return False
    if close > BOOK.peak_close:
        BOOK.peak_close = close

    held = state.seq - BOOK.entry_seq
    # Hard stop: never let one trade lose more than ~2%.
    if (BOOK.entry_close - close) * 10000 // BOOK.entry_close >= HARD_STOP_BPS:
        return True
    # The other exits need a few bars of history first: the fill lands at
    # the next bar's open, a minute or two away from the decision close,
    # so judging a fresh trade on noise would churn it straight back out.
    if held < 10:
        return False
    # Trailing stop off the best price since entry.
    if (BOOK.peak_close - close) * 10000 // BOOK.peak_close >= TRAIL_BPS:
        return True
    # Trend has turned hard: fast average back under slow and the hour down.
    if BOOK.ema_fast < BOOK.ema_slow and BOOK.ret_bps(60) <= TREND_BREAK_1H_BPS:
        return True
    return False


def on_batch(state, batch):
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    BOOK.note_close(close)

    holding = state.positions.get(SYMBOL)
    in_position = holding is not None and holding.qty > 0

    if in_position:
        if BOOK.entry_close is None:
            # Position arrived without our entry markers (should not happen
            # in a fresh run); anchor them at the current close.
            BOOK.entry_close = close
            BOOK.entry_seq = state.seq
            BOOK.peak_close = close
        if _should_sell(state):
            BOOK.last_exit_seq = state.seq
            BOOK.entry_close = None
            BOOK.entry_seq = None
            BOOK.peak_close = None
            return _sell_all(state)
        return []

    # Flat: only buy, and remember where the trade started.
    if _should_buy(state):
        BOOK.entries += 1
        BOOK.entry_close = close
        BOOK.entry_seq = state.seq
        BOOK.peak_close = close
        return _buy_all(state)
    return []


makefun_bars.run(on_batch)
