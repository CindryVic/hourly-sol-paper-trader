# Hourly SOL/USDC Paper Trader — Oversold Rotation, Trend-Aware

[![make.fun · u-luna-dev-hourly-sol-usdc-paper-99f57764](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/CindryVic/hourly-sol-paper-trader/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-99f57764/CindryVic/hourly-sol-paper-trader/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-99f57764?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-99f57764)

Paper-trading bot for the solana-bars-1h template (bars-forward-72h, net PnL): rotates into the most oversold assets by a weighted 6/12/24h dip score (top 4 at the 25% cap, stricter entry threshold), switches to momentum leaders in a strong broad uptrend, exits on signal loss, 8% stop or 10% trailing stop, with 5% rebalance hysteresis. Deterministic, no network, paper money only.
