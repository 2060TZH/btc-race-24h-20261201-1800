"""Breakout-ride BTC trading bot for make.fun btc-race-24h-20261201-1800.

Trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on
1-minute on-chain bars, starting with $1,000 of paper money. Long only, at
most one open position, full size per trade.

Idea, in one line: buy a fresh one-hour high and ride it, giving a winning
position wide room and a losing one almost none.

Why this shape: on 1-minute bars the noise is about 7 bps a minute while a
full-size round trip costs roughly 30 bps in fees, slippage and impact, so
catching small wiggles loses money and the only trades worth taking are the
ones that catch a real move. A close above the highest close of the last
hour is a real move often enough; a 1% trailing stop then keeps most of it,
and while the position is under water the stop tightens to 0.5% so a failed
breakout costs little. The bot trades rarely on purpose: two round trips in
the dev window.

All arithmetic is integer, all decisions are deterministic: no wall clock, no
randomness, no network, no files outside this repository.

Speaks agent-fun/bars-replay/v1 through the kit's Python SDK shim, vendored
unchanged under vendor/.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Strategy parameters, in basis points (1 bp = 0.01%) and bars.
BREAKOUT_BARS = 60        # enter on a close above the highest close of this many bars
TRAIL_BPS = 100           # trailing stop below the best close since entry
UNDERWATER_TRAIL_BPS = 50  # tighter trailing stop while the position is below entry
STOP_BPS = 200            # distant hard stop below the entry close
COOLDOWN = 5              # bars to wait after an exit before the next entry
LAST_ENTRY_BAR = 1400     # do not open after this many bars seen
MAX_SLIPPAGE_BPS = 100    # reject a fill more than this above/below the latest close


class BreakoutRide:
    """Keeps the close history and the enter/exit state."""

    def __init__(self):
        self.closes = []         # closes, oldest first, one per CBBTC bar seen
        self.entry_close = None  # close at the bar the entry was decided on
        self.peak = None         # best close since entry
        self.entry_bar = None    # bars seen at the entry decision
        self.cooldown_until = -1

    def on_batch(self, state, batch):
        for bar in batch.get("bars", []):
            if bar.get("symbol") == SYMBOL:
                self.closes.append(int(bar["c"]))
        if state.warming_up:
            return []
        if len(self.closes) <= BREAKOUT_BARS:
            return []

        close = self.closes[-1]
        bars_seen = len(self.closes)
        holding = state.positions.get(SYMBOL)

        if holding is not None and holding.qty > 0:
            return self._maybe_exit(state, close, bars_seen, holding)
        return self._maybe_enter(state, close, bars_seen)

    def _maybe_enter(self, state, close, bars_seen):
        if bars_seen > LAST_ENTRY_BAR or bars_seen <= self.cooldown_until:
            return []
        high = max(self.closes[-BREAKOUT_BARS - 1:-1])
        if close <= high:
            return []
        self.entry_close = close
        self.peak = close
        self.entry_bar = bars_seen
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": state.cash,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]

    def _maybe_exit(self, state, close, bars_seen, holding):
        if close > self.peak:
            self.peak = close
        # A losing position gets little room; a winning one gets the full trail.
        trail_bps = UNDERWATER_TRAIL_BPS if close < self.entry_close else TRAIL_BPS
        trailing = close * 10000 <= self.peak * (10000 - trail_bps)
        hard_stop = close * 10000 <= self.entry_close * (10000 - STOP_BPS)
        if trailing or hard_stop:
            self.entry_close = None
            self.peak = None
            self.entry_bar = None
            self.cooldown_until = bars_seen + COOLDOWN
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": holding.qty,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []


_STRATEGY = BreakoutRide()


def on_batch(state, batch):
    return _STRATEGY.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
