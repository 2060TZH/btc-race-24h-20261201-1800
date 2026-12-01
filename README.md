# BTC Race Bot — btc-race-24h-20261201-1800

[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/2060TZH/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/2060TZH/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)

A trading bot for the [make.fun](https://make.fun) competition
[Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261201-1800):
it trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on
1-minute on-chain bars from an Orca Whirlpool pool, starting with $1,000 of
paper money. Long only, at most one open position.

## Strategy

Breakout-ride, written from scratch: the bot buys a close above the highest
close of the last hour and rides it with a 1% trailing stop, tightened to
0.5% while the position is under water, plus a distant 2% hard stop. It
trades rarely on purpose — one-minute noise is about 7 bps while a full-size
round trip costs roughly 30 bps, so only a real move is worth catching. All
arithmetic is integer, all decisions are deterministic (seeded from the hello
message, never the wall clock).

## Run

```
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 over NDJSON stdin/stdout (see the
competition kit's `protocol.schema.json`). The kit's Python SDK shim is vendored
unchanged under `vendor/`.
