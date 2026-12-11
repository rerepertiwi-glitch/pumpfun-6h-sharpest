# Strategy: buy the biggest coins only, scalp +12%, cut at -15%

## What the dev data says

The kit's dev window is 24h of real Pump.fun chain data (1,222 coins,
1,123 with trades, 35 completed). Measured on trade prices:

- Coins pump early: median max return within 60s of creation is +11.8%;
  43% reach +20%, 27% reach +50%, 14% reach +100%.
- Coins fade: median final return is -6.3%; only 8.5% end positive.
- Pumps last seconds: for coins peaking at +25% or more, the price stays
  within 10% of the peak for a median of 4 seconds (67% last >= 3s),
  so a 2-slot (~0.8s) execution latency does not kill a take-profit.
- After a coin's real SOL reserves first reach 1 SOL, the median max
  return over the next 15 minutes is still +36% (60% reach +25%) — but the
  path is what kills a bot: most coins dip hard before they run, and the
  per-slot exit checks plus 2-slot execution latency turn paper peaks
  into real losses.

## Variant comparison (grade-local, --driver process, dev window)

All variants share the same skeleton: enter on real-reserve threshold R
within 600s of creation, accumulate up to the stake within the 1%-of-real-
reserves per-batch cap, exit on take-profit / stop-loss / time. Net PnL in
SOL, 10 SOL capital, guardrails met unless noted.

| variant | R (SOL) | stake | TP | SL | hold | net PnL | Sharpe | win% | trips |
|---------|---------|-------|----|----|------|---------|--------|------|-------|
| v1 | 1.0 | 0.05 | +25% | -10% | 900s | -2.531 | -1.24 | 18.1% | 733 |
| v2 | 1.0 | 0.05 | +25% | -30% | 900s | -2.879 | -1.18 | 27.0% | 714 |
| v3 | 0.5 | 0.02 | +15% | -30% | 600s | -1.040 | -1.19 | 32.3% | 783 |
| v4 | 0.5 | 0.02 | +12% | -20% | 480s | -0.885 | -1.06 | 31.5% | 788 |
| v5 | 0.5 | 0.02 | +10% | -15% | 360s | -0.905 | -1.17 | 30.7% | 789 |
| v6 | 0.5 | 0.01 | +12% | -20% | 480s | -0.535 | -1.22 | 30.6% | 788 |
| v7 | 0.5 | 0.01 | +15% | -20% | 480s | -0.557 | -1.22 | 28.3% | 788 |
| v8 | 0.5 | 0.01 | +12% | -25% | 720s | -0.602 | -1.45 | 31.6% | 779 |
| v9 | 0.25 | 0.01 | +12% | -20% | 480s | -0.543 | -1.24 | 30.2% | 787 |
| v10 | 0.5 | 0.01 | +12% | none | 480s | -0.635 | -1.48 | 34.8% | 776 |
| v11 | 0.5 | 0.01 | +12% | -20% | 480s | -0.521 | -1.33 | 30.8% | 720 |
| v12 | 2.0 | 0.01 | +12% | -20% | 480s | -0.490 | -1.16 | 34.1% | 648 |
| v13 | 2.0 | 0.01 | +12% | -20% | 480s | -0.487 | -1.28 | 34.0% | 624 |
| v14 | 3.0 | 0.01 | +12% | -20% | 480s | -0.443 | -1.21 | 35.9% | 591 |
| v15 | 5.0 | 0.01 | +12% | -20% | 480s | -0.350 | -1.15 | 39.1% | 489 |
| v16 | 8.0 | 0.01 | +12% | -20% | 480s | -0.262 | -0.92 | 40.9% | 362 |
| v17 | 12.0 | 0.01 | +12% | -20% | 480s | -0.123 | -0.59 | 46.1% | 206 |
| v18 | 20.0 | 0.01 | +12% | -20% | 480s | -0.020 | -0.18 | 57.4% | 61 |
| v19 | 30.0 | 0.01 | +12% | -20% | 480s | +0.000 | +0.00 | 70.8% | 24 |
| v20 | 20.0 | 0.05 | +12% | -20% | 480s | -0.078 | -0.12 | 57.4% | 61 |
| v21 | 30.0 | 0.02 | +12% | -20% | 480s | +0.005 | +0.04 | 70.8% | 24 |
| v22 | 20.0 | 0.01 | +15% | -20% | 480s | -0.020 | -0.17 | 54.1% | 61 |
| **v23 champion** | **30.0** | **0.02** | **+12%** | **-15%** | **480s** | **+0.011** | **+0.09** | **70.8%** | **24** |
| v24 | 30.0 | 0.02 | +12% | -10% | 480s | +0.006 | +0.06 | 66.7% | 24 |
| v25 | 40.0 | 0.02 | +12% | -15% | 480s | +0.021 | +0.37 | 88.9% | 9 |
| v26 | 25.0 | 0.02 | +12% | -15% | 480s | -0.040 | -0.26 | 53.1% | 32 |
| v28 | 30.0 | 0.02 | +12% | -15% | 480s | +0.011 | +0.09 | 70.8% | 24 |

Notes: v11 and v13 add a buy-flow momentum filter (>=60% buy share of
SOL volume on >=3 trades before entry); it changes almost nothing
(-0.521 vs -0.535; -0.487 vs -0.490). v25 is DISQUALIFIED despite the best
net: only 9 counted round trips, below the 20-mint guardrail minimum.
v28 extends the entry age window to 1200s; no extra coins qualify.

## Champion rules (v23)

- Entry: on CreateEvent, watch the coin. When real SOL reserves first reach
  30 SOL within ~600s of creation, and the price has not already run more
  than +50% from creation, buy 0.02 SOL in one batch (the per-batch cap at
  30 SOL reserves is 0.3 SOL, so the stake fills at once), never chasing
  more than +10% above the trigger price. One round trip per coin.
- Exit: sell everything when net proceeds reach +12% over all-in cost, fall
  -15% below it, or ~480s pass since the first buy.
- Risk: at most 5 open positions (harness cap), no shorts, no leverage,
  cash checked before every buy. Round-trip fees are ~2.5% + two tx fees,
  so every exit must clear that bar.

## Stress test (v23, 20 rebuilt copies of the dev window)

- Median copy: **-0.0066 SOL**; mean -0.0090 SOL; p10 -0.0331 SOL, p90 +0.0044 SOL.
- **13 of 20 copies lost money**; only 7 positive. Dev rank 19/20 — the dev
  score (+0.011) sits above 90% of the rebuilt copies.
- Kit warnings: "the dev score is above 90% of the rebuilt copies of the
  dev window" and "half or more of the rebuilt copies lost money".
- Verdict: **the dev edge does not survive resampling. v23 is the best of
  23 variants on one fixed window, not a proven edge.** The final window is
  different data; the honest expectation is a small loss, with a thin
  guardrail margin (24 counted mints vs 20 minimum).

## Baseline check (no regression)

Kit's `baselines/baseline-equal-weight` (hold-to-complete, 0.05 SOL per
coin) grades at **-0.019 SOL, 5 fills, 1 counted mint, NON-COMPLIANT**
(min 20 mints not met). v23 beats it on every metric: net +0.011 vs
-0.019, 24 counted mints vs 1, compliant vs non-compliant. No regression.

## Honest verdict

The dev edge is NOT proven. v23's +0.011 SOL on 24 round trips is within
noise: one bad coin (-0.008 SOL was the worst single loss) erases most of
it, and the stress run decides whether the sign survives resampling. The
guardrail margin is thin — 24 counted mints vs the 20 minimum — so on the
final window (different 6h of data) this entry may trade fewer than 20
coins and fail eligibility. The robust-but-losing alternative is v18
(R=20, 61 trips, -0.020 SOL). Picking v23 bets that the final window
looks like the dev window's big-coin tail; that bet is stated here, not
hidden. This is the third Pump.fun 6h edition in a row where no variant
shows a convincing dev profit (e67b209e: 0/46 profitable, mean -0.132 SOL;
e919cc81 champion: -0.2586 SOL).

## What would kill it

- A final window where fewer than 20 coins reach 30 SOL real reserves
  within 600s of creation (guardrail fail), or where the big coins do not
  run +12% after crossing 30 SOL.
- Execution latency on very sharp spikes (peaks under ~2s are uncatchable).
- The 5-position cap forcing skips on busy stretches (first-come admission).
