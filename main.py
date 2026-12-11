"""Pump.fun 6h Paper Sprint: Sharpest Trading Bot Wins — v1.

Strategy (momentum snipe + disciplined exit), built from the dev dataset:
- hello: the harness greets the bot with caps/fees/capital; every batch is one
  slot of pump.fun bonding-curve events, and the bot answers with its orders
  for that slot (at most max_orders_per_batch).
- Entry: a coin becomes a candidate on its CreateEvent. Once its real SOL
  reserves reach ENTRY_REAL_SOL within MAX_AGE_SLOTS of creation — and its
  price has not already run more than CREATE_RUN_BPS above its create price —
  buy up to STAKE_LAMPORTS, one batch at a time, capped at 1% of real
  reserves per batch (state.max_buy_lamports), never chasing more than
  CHASE_BPS above the trigger price. One round trip per coin.
- Exit: sell the whole position when its net proceeds reach TP_BPS above its
  all-in cost, fall SL_BPS below it, or HOLD_SLOTS pass since the first buy.
  A completed curve is force-closed by the harness, so no order is needed.
- Risk: max 5 open positions (harness cap), no shorts, no leverage, cash
  checked before every buy. Pure Python stdlib, deterministic: no clock,
  no environment, no unseeded random; all timing is measured in slots.

Dev evidence (offline, trade-price series of the 24h dev window): coins pump
early (median max +12% within 60s of creation) then fade (median final
-6%), so the edge is in buying the early flow and selling into the pump,
never in holding. Parameters below are v1; they are tuned by grade-local.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bot  # noqa: E402

LAMPORTS_PER_SOL = makefun_bot.LAMPORTS_PER_SOL

# --- v23 parameters (lamports / bps / slots; 1 slot ~= 0.4 s) ---
# Champion after grading 23 variants on the dev window (see STRATEGY.md):
# the edge, such as it is, sits in the biggest coins only. Early sniping
# (real reserves 0.5-1 SOL) loses money on every parameter set tried; the
# loss shrinks monotonically as the entry threshold rises, and only at
# 30 SOL real reserves does the dev net turn (barely) positive. The stake
# is 0.02 SOL: big enough to clear the 0.01 SOL round-trip minimum in one
# batch (the per-batch cap at 30 SOL reserves is 0.3 SOL), small enough
# that the fixed tx fee stays tolerable. Net +0.011 SOL on 24 round trips
# is WITHIN NOISE — this is not a proven edge, and the final window is
# different data. Reported as-is; do not claim more.
ENTRY_REAL_SOL = 30.0          # enter once real SOL reserves reach this
STAKE_LAMPORTS = LAMPORTS_PER_SOL // 50        # 0.02 SOL target per coin
MIN_BUY_LAMPORTS = LAMPORTS_PER_SOL // 200     # 0.005 SOL smallest buy
MAX_AGE_SLOTS = 1500          # ~600 s after creation: entry window closes
HOLD_SLOTS = 1200             # ~480 s: time exit after first buy
CHASE_BPS = 1000              # +10% above trigger price: stop accumulating
CREATE_RUN_BPS = 5000         # skip if trigger price already +50% vs create
TP_BPS = 1200                 # +12% net take-profit
SL_BPS = 1500                 # -15% stop-loss
MAX_SLIPPAGE_BPS = 10_000     # accept any price on exit (fills must land)
SELL_FEE_BPS = 125            # 95 protocol + 30 creator bps, per side

ENTRY_REAL_LAMPORTS = int(ENTRY_REAL_SOL * LAMPORTS_PER_SOL)


class Coin:
    """One candidate coin, tracked from its CreateEvent."""

    __slots__ = ("mint", "created_slot", "create_vs", "create_vt",
                 "trigger_vs", "trigger_vt", "decided", "first_buy_slot")

    def __init__(self, mint, slot, vs, vt):
        self.mint = mint
        self.created_slot = slot
        self.create_vs = vs
        self.create_vt = vt
        self.trigger_vs = None
        self.trigger_vt = None
        self.decided = False
        self.first_buy_slot = None


# mint -> Coin, in first-seen order (insertion order is deterministic).
candidates = {}


def price_vs_vt(curve):
    return curve.virtual_quote_reserves, curve.virtual_token_reserves


def position_value_lamports(tokens, curve):
    """Current lamports value of `tokens` at the curve's latest reserves."""
    vs, vt = price_vs_vt(curve)
    if vt == 0:
        return 0
    return tokens * vs // vt


def on_batch(state, batch):
    caps = state.hello["caps"]
    tx = state.tx_fee_lamports()
    orders = []

    # --- learn new coins from this batch's events (in batch order) ---
    for e in batch["events"]:
        if e["event"] == "CreateEvent":
            mint = e["mint"]
            if mint not in candidates:
                curve = state.curves.get(mint)
                if curve is not None:
                    candidates[mint] = Coin(mint, e["slot"],
                                            curve.virtual_quote_reserves,
                                            curve.virtual_token_reserves)

    # --- exits first: take profit, stop loss, time exit ---
    pending_sell = set()
    for p in state.pending.values():
        if p.order["side"] == "sell":
            pending_sell.add(p.order["mint"])
    for mint, holding in list(state.positions.items()):
        if mint in pending_sell:
            continue
        curve = state.curves.get(mint)
        if curve is None or curve.complete:
            continue
        coin = candidates.get(mint)
        if coin is None or coin.first_buy_slot is None:
            continue
        value = position_value_lamports(holding.token_amount, curve)
        # net proceeds of selling everything now (fees + one tx fee)
        proceeds = value * (10_000 - SELL_FEE_BPS) // 10_000 - tx
        cost = holding.cost_lamports
        take_profit = proceeds * 10_000 >= cost * (10_000 + TP_BPS)
        stop_loss = proceeds * 10_000 <= cost * (10_000 - SL_BPS)
        timed_out = state.slot - coin.first_buy_slot >= HOLD_SLOTS
        if take_profit or stop_loss or timed_out:
            orders.append({"side": "sell", "mint": mint,
                           "token_amount": holding.token_amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            coin.decided = True

    # --- entries: accumulate up to the stake, one batch at a time ---
    if len(orders) < caps["max_orders_per_batch"]:
        slots = caps["max_open_positions"] - state.committed_position_count()
        free = state.free_cash_lamports()
        for mint, coin in list(candidates.items()):
            if len(orders) >= caps["max_orders_per_batch"] or slots <= 0:
                break
            if coin.decided:
                continue
            curve = state.curves.get(mint)
            if curve is None or curve.complete:
                coin.decided = True
                continue
            age = state.slot - coin.created_slot
            if age > MAX_AGE_SLOTS:
                coin.decided = True
                continue
            if curve.real_quote_reserves < ENTRY_REAL_LAMPORTS:
                continue
            vs, vt = price_vs_vt(curve)
            if coin.trigger_vs is None:
                # first batch where the reserve threshold is met
                if vt and coin.create_vt and vs * coin.create_vt > coin.create_vs * vt * (10_000 + CREATE_RUN_BPS) // 10_000:
                    coin.decided = True
                    continue
                coin.trigger_vs, coin.trigger_vt = vs, vt
            # never chase more than CHASE_BPS above the trigger price
            if vt and coin.trigger_vt and vs * coin.trigger_vt > coin.trigger_vs * vt * (10_000 + CHASE_BPS) // 10_000:
                continue
            holding = state.positions.get(mint)
            spent = holding.cost_lamports if holding is not None else 0
            for p in state.pending.values():
                if p.order["side"] == "buy" and p.order["mint"] == mint:
                    spent += int(p.order["quote_lamports"])
            remaining = STAKE_LAMPORTS - spent
            if remaining < MIN_BUY_LAMPORTS:
                continue
            cap = state.max_buy_lamports(mint)
            amount = min(remaining, cap)
            if amount < MIN_BUY_LAMPORTS:
                continue
            if free < amount + tx:
                continue
            orders.append({"side": "buy", "mint": mint,
                           "quote_lamports": amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            if coin.first_buy_slot is None:
                coin.first_buy_slot = state.slot
            free -= amount + tx
            slots -= 1

    return orders


def on_done(state, done):
    cash = state.cash
    start = int(state.hello["capital"]["lamports"])
    print(f"done: batches={state.seq + 1} cash={cash} start={start} "
          f"net_pnl_lamports={cash - start}", file=sys.stderr)


if __name__ == "__main__":
    makefun_bot.run(on_batch, on_done=on_done)
