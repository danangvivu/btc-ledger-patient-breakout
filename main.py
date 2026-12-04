# BTC Ledger bot: patient breakout rider (Python 3, standard library only).
#
# Strategy (STRATEGY.md has the full write-up): a confirmed-trend follower that
# only trades when a real trend shows up, and otherwise sits in BTC.
#   - Entry: an asset's close jumps more than a threshold over the last 6
#     candles (90 minutes) AND makes a new 6-candle high. Thresholds are
#     per-asset because RAY is far more volatile than ETH/SOL: 1.2% for
#     ETH/SOL, 2.2% for RAY. Flat markets never clear these bars (practice
#     maxima: ETH +1.02%, SOL +0.90%, RAY +1.94% over 6 candles), so the
#     bot makes no trade at all in a flat window.
#   - Size: 40% of total holdings per asset (reduced to the BTC actually
#     available, never below 20%); at most one position per asset, so at
#     most ~100% invested across the three assets.
#   - Exit: sell 100% on a 5% trailing stop from the peak since entry.
#     No other exit: in a trend the bot rides to the end of the window.
#   - Fees are 0.3% per trade, so a round trip costs 0.6%: the entry bars
#     (1.2%/2.2% over 90 minutes) are roughly 2-4x the round-trip fee.
#
# Practice-window (2026-12-01..04, grade-local) result: score +6.19%
# (final 1.0839 BTC, worst drawdown 2.02%, 3 trades); the two flat 24h
# sub-windows score exactly +0.00% (no trades), the 24h rally window
# +6.19%. Full-window oracle ceilings: ETH +15.5%, SOL +19.7%, RAY +38.0%.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle line per asset on
# stdin, exactly one JSON decision line on stdout per line, then exit at
# EOF. The bot mirrors the replay's balances exactly (integer pBTC
# arithmetic, fills at the next candle's open, 0.3% fee) so its sizing
# never asks for BTC it does not hold. Deterministic: no randomness, no
# clock, no network, no files. A line it cannot read is answered hold.
#
# Laid out like an entrant's repository: the grader runs
# `python3 -P -s /bot/main.py` with this directory mounted at /bot.

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
START_PBTC = PBTC
FEE_BPS = 30
BPS = 10_000
HOLD = {"action": "hold"}

# Entry bars: 6-candle (90-minute) return that must be beaten, per asset.
# Chosen from the practice window: flat 24h windows never clear them
# (maxima ETH +1.02%, SOL +0.90%, RAY +1.94%), while the rally window
# clears them within ~1 day and leaves +6-10% on the table.
N = 6
THRESH = {"ETH": 1.2, "SOL": 1.2, "RAY": 2.2}
BUY_PCT = 40
STOP_PCT = 5.0
UNIVERSE = ("ETH", "SOL", "RAY")


def after_fee(x):
    return (x * (BPS - FEE_BPS)) // BPS


class Bot:
    def __init__(self):
        self.hist = {a: [] for a in UNIVERSE}
        self.btc = START_PBTC
        self.qty = {a: 0 for a in UNIVERSE}
        self.latest = {a: None for a in UNIVERSE}
        self.pend = {a: None for a in UNIVERSE}  # (side, amount, t)
        self.peak = {a: 0 for a in UNIVERSE}

    def equity(self):
        e = self.btc
        for a, q in self.qty.items():
            if q > 0:
                e += (q * self.latest[a]) // PBTC
        return e

    def settle_pending(self, asset, t, open_):
        """Confirm the pending order for this asset at this line's open.
        A buy fills at the next candle's open with the 0.3% fee; a sell
        the same. An order whose asset has no candle at the next step was
        rejected (no_candle): the pending order is dropped, nothing moves."""
        pr = self.pend[asset]
        if pr is None:
            return
        side, amount, pt = pr
        self.pend[asset] = None
        if t != pt + STEP_MS:
            return
        if side == "buy":
            q = (after_fee(amount) * PBTC) // open_
            if q == 0:
                return
            self.btc -= amount
            self.qty[asset] += q
            # The position's cost basis is the fill open, which can gap
            # above the decision close: the trailing stop's peak must
            # start there, not at the lower decision close, or a normal
            # pullback from the fill price would trip the stop early.
            if open_ > self.peak[asset]:
                self.peak[asset] = open_
        else:
            gross = (amount * open_) // PBTC
            self.btc += after_fee(gross)
            self.qty[asset] -= amount

    def sized_pct(self, want_pct):
        """The buy percent, reduced to the BTC actually available after
        buys still waiting to fill (never below 20%, else 0 = skip)."""
        e = self.equity()
        waiting = sum(x[1] for x in self.pend.values() if x and x[0] == "buy")
        avail = self.btc - waiting
        if avail <= 0:
            return 0
        pct = min(want_pct, (avail * 100) // e)
        return pct if pct >= 20 else 0

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
        if asset not in UNIVERSE or type(t) is not int:
            return HOLD
        if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
                and isinstance(close, str) and close.isascii() and close.isdigit()):
            return HOLD
        if len(open_) > 20 or len(close) > 20:
            return HOLD
        o, k = int(open_), int(close)
        self.settle_pending(asset, t, o)
        self.latest[asset] = k
        h = self.hist[asset]
        h.append(k)
        holding = self.qty[asset] > 0
        if holding and k > self.peak[asset]:
            self.peak[asset] = k
        if holding:
            if self.peak[asset] > 0 and k < self.peak[asset] * (1 - STOP_PCT / 100):
                q = self.qty[asset]
                if q > 0:
                    self.pend[asset] = ("sell", q, t)
                    return {"action": "sell", "pct": 100}
            return HOLD
        if len(h) > N:
            ret_n = k / h[-N - 1] - 1
            if ret_n > THRESH[asset] / 100 and k >= max(h[-N - 1:-1]) * 0.999:
                pct = self.sized_pct(BUY_PCT)
                if pct >= 20:
                    want = (self.equity() * pct) // 100
                    self.pend[asset] = ("buy", want, t)
                    self.peak[asset] = k
                    return {"action": "buy", "pct": pct}
        return HOLD


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
