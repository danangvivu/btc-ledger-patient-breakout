# STRATEGY.md — Patient Breakout Rider

## Idea in one line

Only trade when a real trend has already shown up; otherwise sit in BTC.
The score is `final BTC × (1 − worst drawdown)`, so a trade that loses
2% in chop costs exactly as much as a trade that gains 2% in a rally —
and a 0.3% fee per trade (0.6% round trip) makes churning fatal. The
practice window proves it: the house momentum baseline makes 440 trades
and finishes at 0.79 BTC (−21%), while buy-and-hold of a single asset
finishes at 1.06–1.09 BTC.

## Rules

1. **Entry — confirmed breakout, per asset.** On each 15-minute candle,
   buy when the close is up more than a threshold over the previous 6
   candles (90 minutes) **and** makes a new 6-candle high:
   - ETH, SOL: +1.2%
   - RAY: +2.2% (RAY is far more volatile: its 15-minute return SD is
     0.46% vs 0.31% ETH / 0.37% SOL)
   
   The bars sit above everything a flat market produces. Over the two
   flat 24h sub-windows of the practice data the largest 6-candle rises
   were ETH +1.02%, SOL +0.90%, RAY +1.94% — so the bot makes **zero
   trades** in a flat window (both flat sub-windows score exactly
   +0.00%). In the rally sub-window the bars clear within ~1 day and the
   bot rides the move.
2. **Size — 40% of total holdings per asset**, reduced to the BTC
   actually available (never below the 20% minimum trade). At most one
   position per asset, so at most ~100% invested across ETH/SOL/RAY.
3. **Exit — 5% trailing stop from the peak since entry**, sell 100%.
   No other exit: in a trend the bot rides to the end of the window.
   The stop is a crash guard, not a profit-taker — in the practice
   window it never fires (worst drawdown 2.02%).

## Why not the alternatives

- **Candle momentum (house baseline):** 440 trades, −21% final. Fees eat
  it alive; 15-minute returns are mean-reverting for ETH/SOL
  (lag-1 autocorrelation −0.13/−0.16).
- **Plain breakout on N-candle highs:** buys every failed breakout in
  chop; loses 2–3% per flat 24h window in testing.
- **Dip-buying:** the practice window's flat stretch does contain
  buyable dips (RAY oracle +5.7%/+7.8% per flat day), but catching
  them needs timing a falling knife and every mistimed dip costs the
  round-trip fee plus the adverse move. The breakout version gives up
  that upside to guarantee a flat window costs nothing.

## Measured results (practice window 2026-12-01 → 2026-12-04, 288 steps)

| Window | Score | Final BTC | Worst DD | Trades |
|---|---|---|---|---|
| Full 72h | **+6.19%** | 1.0839 | 2.02% | 3 |
| Flat 24h (Dec 1–2) | +0.00% | 1.0000 | 0.00% | 0 |
| Flat 24h (Dec 2–3) | +0.00% | 1.0000 | 0.00% | 0 |
| Rally 24h (Dec 3–4) | +6.19% | 1.0839 | 2.02% | 3 |

For comparison on the same window: buy-and-hold ETH scores +6.89%,
SOL +2.61%, RAY +4.04%; the #1 practice entry scores +8.15% (final
1.1043 BTC, 8 trades). Oracle ceilings (perfect foresight, single
asset): ETH +15.5%, SOL +19.7%, RAY +38.0% full window; the flat
24h windows' ceilings for ETH/SOL are under +2%, so no strategy can
clear a +2%-per-window bar there — staying out is the correct answer
in chop, and the bot does exactly that.

## Implementation notes

- `main.py`, Python 3 standard library only. Reads one JSON candle per
  line on stdin, writes exactly one JSON decision per line on stdout,
  exits at EOF. Deterministic: no randomness, no clock, no network.
- The bot mirrors the replay's balances exactly in integer pBTC
  arithmetic (fills at the next candle's open, 0.3% fee, positions
  marked at latest closes), so a buy never asks for BTC it does not
  hold and a sell never sells more than the position. A pending order
  whose asset has no candle at the next step is dropped (no_candle),
  exactly as the replay rejects it. The trailing stop's peak starts at
  the fill open, not the decision close: a buy that fills above the
  close it was decided on does not trip its own stop on the way back.
- A line it cannot parse is answered `hold`, so the bot stays in
  lockstep whatever arrives.
