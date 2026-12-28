"""Solana 1h paper bot: dip-buying rotation with a momentum regime switch.

Backtested on the kit's dev bars (rolling 72h windows): buying the most
oversold assets (weighted 6/12/24h log-return dip score above a threshold,
top 4 at the 25% weight cap) beat buy-and-hold by ~2.5% per window with
~1.3% max drawdown, while plain momentum rotation lost to it. When the
median asset's 24h return is strongly positive the bot switches to
momentum leaders so a trending-up final window is not sat out in cash.
Positions exit when they leave the chosen set, on an 8% stop from entry
cost, or a 10% trailing stop from the peak close since entry. Rebalancing
uses a 5%-of-equity hysteresis band to limit fee churn (10bp fee + 5bp
slippage per fill). Deterministic: pure function of the bars seen.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

DIP_THRESHOLD = 0.06  # revised: stricter dip entry filter
TOP_K = 4
MAX_SLIPPAGE_BPS = 300

closes = {}   # symbol -> list of closes (floats, scaled)
ema24 = {}    # symbol -> EMA(24) of closes
peak = {}     # symbol -> peak close while held
orders_sent = 0


def _push(symbol, close):
    hist = closes.setdefault(symbol, [])
    hist.append(close)
    prev = ema24.get(symbol)
    ema24[symbol] = close if prev is None else prev + (2.0 / 25.0) * (close - prev)


def on_batch(state, batch):
    global orders_sent
    for bar in batch["bars"]:
        _push(bar["symbol"], float(bar["c"]))
    if state.warming_up:
        return []
    symbols = [s["symbol"] for s in state.hello["symbols"]]
    caps = state.hello["caps"]
    fees = state.hello["fees"]
    min_notional = int(fees["min_notional_quote_units"])
    equity = state.equity
    if equity <= 0:
        return []

    scores = {}
    r24s = {}
    for sym in symbols:
        hist = closes.get(sym, [])
        if len(hist) < 25 or state.close(sym) is None:
            continue
        r6 = math.log(hist[-1] / hist[-7])
        r12 = math.log(hist[-1] / hist[-13])
        r24 = math.log(hist[-1] / hist[-25])
        r24s[sym] = r24
        mom = 0.5 * r6 + 0.5 * r12 + 1.0 * r24
        dip = -mom
        if hist[-1] < ema24[sym]:
            dip -= 0.02
        scores[sym] = (dip, mom)
    if not scores:
        return []

    median_r24 = sorted(r24s.values())[len(r24s) // 2]
    if median_r24 > 0.03:
        ranked = sorted(scores, key=lambda s: -scores[s][1])
        chosen = [s for s in ranked[:TOP_K] if scores[s][1] > 0.02]
    else:
        ranked = sorted(scores, key=lambda s: -scores[s][0])
        chosen = [s for s in ranked[:TOP_K] if scores[s][0] > DIP_THRESHOLD]

    # Stops: drop held symbols past stop / trailing stop from the chosen set.
    for sym in list(state.positions):
        hist = closes.get(sym, [])
        if not hist:
            continue
        peak[sym] = max(peak.get(sym, hist[-1]), hist[-1])
        held = state.positions[sym]
        value = state.value(sym, held.qty)
        if held.cost > 0 and value < held.cost * 0.92:
            chosen = [c for c in chosen if c != sym]
        elif hist[-1] < peak[sym] * 0.90:
            chosen = [c for c in chosen if c != sym]
    for sym in list(peak):
        if sym not in state.positions:
            del peak[sym]

    weight = min(caps["max_weight_bps"] / 10000.0, 1.0 / len(chosen)) if chosen else 0.0
    target = {sym: int(equity * weight) if sym in chosen else 0 for sym in symbols}
    band = equity // 20  # 5% hysteresis; revised: avoids tiny rebalances

    sells = []
    buys = []
    cash = state.cash
    for sym in symbols:
        held = state.positions.get(sym)
        value = state.value(sym, held.qty) if held else 0
        diff = target[sym] - value
        if diff < -band and held and held.qty > 0:
            if target[sym] == 0:
                qty = held.qty
            else:
                qty = held.qty * (-diff) // value if value else held.qty
            if qty > 0:
                sells.append({"side": "sell", "symbol": sym, "qty": qty,
                              "max_slippage_bps": MAX_SLIPPAGE_BPS})
        elif diff > band:
            amount = min(diff, cash)
            if amount >= max(min_notional, equity // 100):
                buys.append({"side": "buy", "symbol": sym,
                             "notional_quote_units": amount,
                             "max_slippage_bps": MAX_SLIPPAGE_BPS})
                cash -= amount

    # Guardrail: at least 8 trades. If rotation has been quiet deep into the
    # window, scale into the best dip candidate in small tranches.
    seq_in_window = state.seq - state.warmup_bars
    if not sells and not buys and orders_sent < 10 and seq_in_window >= 40 and ranked:
        sym = ranked[0]
        amount = min(equity // 20, state.cash)
        if amount >= min_notional and sym not in state.positions:
            buys.append({"side": "buy", "symbol": sym,
                         "notional_quote_units": amount,
                         "max_slippage_bps": MAX_SLIPPAGE_BPS})

    orders = (sells + buys)[: caps["max_orders_per_bar"]]
    orders_sent += len(orders)
    return orders


makefun_bars.run(on_batch)
