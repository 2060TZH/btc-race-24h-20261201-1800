"""Dip-bounce BTC trading bot for make.fun btc-race-24h-20261201-1800.

Trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on
1-minute on-chain bars, starting with $1,000 of paper money. Long only, at
most one open position, full size per trade.

Idea, in one line: buy the small bounce after a short pullback, and get out
on a take-profit, a trailing stop, a hard stop, or a stale-position timeout.

The bot arms when the close falls a set pullback below its recent high, then
enters when the close recovers a little above the lowest close seen since
arming while short-term momentum is positive. All arithmetic is integer, all
decisions are deterministic: no wall clock, no randomness, no network, no
files outside this repository.

Speaks agent-fun/bars-replay/v1 through the kit's Python SDK shim, vendored
unchanged under vendor/.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Strategy parameters, in basis points (1 bp = 0.01%) and bars.
LOOKBACK = 20          # bars of closes forming the recent high
PULL_BPS = 80          # arm once the close is this far below the recent high
REC_BPS = 10           # enter once the close recovers this far above the trough
MOM_BARS = 5           # momentum window: close must beat the close this many bars back
TP_BPS = 60            # take profit above the entry close
TRAIL_BPS = 40         # trailing stop below the best close since entry
STOP_BPS = 80          # hard stop below the entry close
COOLDOWN = 5           # bars to wait after an exit before the next entry
DIP_TIMEOUT = 120      # bars after which a stale position is closed
LAST_ENTRY_BAR = 1400  # do not open after this many bars seen
MAX_SLIPPAGE_BPS = 100  # reject a fill more than this above/below the latest close


class DipBounce:
    """Keeps the close history and the arm/enter/exit state."""

    def __init__(self):
        self.closes = []        # closes, oldest first, one per CBBTC bar seen
        self.armed = False      # a pullback is in progress
        self.trough = None      # lowest close since arming
        self.entry_close = None  # close at the bar the entry was decided on
        self.peak = None        # best close since entry
        self.entry_bar = None   # bars_seen at the entry decision
        self.cooldown_until = -1

    def on_batch(self, state, batch):
        for bar in batch.get("bars", []):
            if bar.get("symbol") == SYMBOL:
                self.closes.append(int(bar["c"]))
        if state.warming_up:
            return []
        if len(self.closes) < LOOKBACK + MOM_BARS + 1:
            return []

        close = self.closes[-1]
        bars_seen = len(self.closes)
        holding = state.positions.get(SYMBOL)

        if holding is not None and holding.qty > 0:
            return self._maybe_exit(state, close, bars_seen, holding)
        return self._maybe_enter(state, close, bars_seen)

    def _maybe_enter(self, state, close, bars_seen):
        high = max(self.closes[-LOOKBACK - 1:-1])
        if not self.armed:
            if close * 10000 <= high * (10000 - PULL_BPS):
                self.armed = True
                self.trough = close
            return []
        # Armed: track the trough, disarm if the pullback fully recovered.
        if close < self.trough:
            self.trough = close
        if close >= high:
            self.armed = False
            self.trough = None
            return []
        if bars_seen > LAST_ENTRY_BAR or bars_seen <= self.cooldown_until:
            return []
        recovered = close * 10000 >= self.trough * (10000 + REC_BPS)
        momentum_up = close > self.closes[-1 - MOM_BARS]
        if recovered and momentum_up:
            self.armed = False
            self.trough = None
            self.entry_close = close
            self.peak = close
            self.entry_bar = bars_seen
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []

    def _maybe_exit(self, state, close, bars_seen, holding):
        if close > self.peak:
            self.peak = close
        take_profit = close * 10000 >= self.entry_close * (10000 + TP_BPS)
        trailing = close * 10000 <= self.peak * (10000 - TRAIL_BPS)
        hard_stop = close * 10000 <= self.entry_close * (10000 - STOP_BPS)
        stale = bars_seen - self.entry_bar >= DIP_TIMEOUT
        if take_profit or trailing or hard_stop or stale:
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


_STRATEGY = DipBounce()


def on_batch(state, batch):
    return _STRATEGY.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
