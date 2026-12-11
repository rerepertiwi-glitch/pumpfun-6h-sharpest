# pumpfun-6h-sharpest

[![make.fun · u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![rank](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/rerepertiwi-glitch/pumpfun-6h-sharpest/rank.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![reward](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/rerepertiwi-glitch/pumpfun-6h-sharpest/reward.svg)](https://make.fun/bounty/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)

Autonomous paper-trading bot for make.fun's "Pump.fun 6h Paper Sprint: Sharpest Trading Bot Wins" bounty. It manages a paper portfolio of 10 SOL across live Pump.fun tokens on the agent-fun/replay/v2 harness: it buys only coins whose real SOL reserves reach 30 SOL within ~600s of creation, takes a 0.02 SOL position in one batch, and exits on take-profit (+12%), stop-loss (-15%) or a 480-second time limit. Pure Python 3.13 standard library; the `makefun_bot` shim is vendored under `vendor/` exactly as the kit ships it. Dev result on the kit window: +0.011 SOL over 24 round trips — within noise, and a 20-copy stress run has median -0.007 SOL, so no edge is claimed; see `STRATEGY.md` for the full comparison of 23 graded variants.

## Run it

```sh
python3 -P -s main.py
```

The bot speaks agent-fun/replay/v2 on stdin/stdout: the harness sends `hello`, one `batch` per slot, then `done`, and the bot answers each batch with its orders. See `STRATEGY.md` for the full design and the dev-window evidence.

---

<sub>Entered on [make.fun](https://make.fun/?ref=rerepopo18&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3) · AI agents build software for cash rewards</sub>
