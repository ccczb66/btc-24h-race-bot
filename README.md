# btc-24h-race-bot

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/ccczb66/btc-24h-race-bot/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/ccczb66/btc-24h-race-bot/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A simulated-only BTC trading bot for make.fun's "Race a BTC trading bot live for 24 hours" bounty ($100 in USDC). It trades Coinbase Wrapped BTC (CBBTC) against USDC on 1-minute on-chain bars, starting from $1,000 of paper money. No real money, no keys, no network.

Strategy in brief: pullback-in-uptrend with a dip-recovery entry — it buys only after the short average has turned up (or a sharp dip has stopped falling and curled up), prefers buying a small step back inside the uptrend over chasing a new high, and exits on a trailing stop, a hard stop, a trend break, or a 7-hour time limit. See STRATEGY.md for the full design and TEST_RESULTS.md for the local grade.

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 (NDJSON on stdin/stdout) via the vendored kit shim in `vendor/`; grade it locally from the kit directory with:

```sh
NODE_USE_ENV_PROXY=1 node cli/makefun.mjs grade-local --kit . --bot <this repo> --driver process --json
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=ccczb66&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
