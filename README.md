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

Dip-bounce mean reversion, written from scratch: the bot arms when the price
pulls back from its recent high, enters on a small recovery with positive
short-term momentum, and exits on a take-profit, a trailing stop, a hard stop,
or a stale-position timeout. All arithmetic is integer, all decisions are
deterministic (seeded from the hello message, never the wall clock).

## Run

```
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 over NDJSON stdin/stdout (see the
competition kit's `protocol.schema.json`). The kit's Python SDK shim is vendored
unchanged under `vendor/`.
