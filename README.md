# btc-ledger-patient-breakout

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/danangvivu/btc-ledger-patient-breakout/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/danangvivu/btc-ledger-patient-breakout/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Patient Breakout Rider — a confirmed-trend follower for make.fun's "BTC Ledger: Trade 14 Assets, Keep the Most BTC" bounty, $50 in USDC. It starts with 1 BTC of paper money, trades ETH, SOL and RAY against BTC on 15-minute candles, and only trades when a real trend has already shown up; otherwise it sits in BTC.

## Strategy

- **Entry:** buy when the close is up more than +1.2% (ETH/SOL) or +2.2% (RAY) over the previous 6 candles (90 minutes) **and** makes a new 6-candle high. Size: 40% of total holdings per asset.
- **Exit:** 5% trailing stop from the peak since entry, sell 100%. No other exit.
- **Practice window (2026-12-01 → 2026-12-04):** +6.19% (final 1.0839 BTC, worst drawdown 2.02%, 3 trades); flat 24h windows score exactly +0.00% with 0 trades.

See [STRATEGY.md](STRATEGY.md) for the full reasoning, walk-forward results and oracle ceilings.

## Run it

```sh
python3 main.py
```

`main.py` (Python 3 standard library only) reads one JSON candle per line on stdin and writes exactly one JSON decision per line on stdout. Deterministic: no randomness, no clock, no network. Paper trading only — no real money anywhere in this competition.

---

<sub>Entered on [make.fun](https://make.fun/?ref=r0w02473&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
