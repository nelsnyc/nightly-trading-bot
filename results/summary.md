# Squeeze setup backtest

Generated 2026-12-15T04:23:25+00:00 from daily bars since 2019-01-01. $100 risk per trade. Paper research only, not financial advice.

## Every signal taken

| Group | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| ETF (unlevered) | 78 | 60% | +0.66R | +51.1R | $4,982 | 3.15 | 32% | $728 |
| ETF (levered) | 29 | 48% | +0.38R | +10.9R | $1,097 | 1.68 | 38% | $533 |
| Stock (baseline) | 117 | 54% | +0.43R | +50.5R | $4,764 | 1.93 | 23% | $709 |

Signals and fill rate: ETF (unlevered): 92 signals, 0.848 filled; ETF (levered): 33 signals, 0.879 filled; Stock (baseline): 141 signals, 0.837 filled

## Max 3 open or pending at once (like the nightly routine)

| Group | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| ETF (unlevered) | 68 | 60% | +0.71R | +48.4R | $4,709 | 3.2 | 34% | $625 |
| ETF (levered) | 25 | 52% | +0.57R | +14.2R | $1,420 | 2.19 | 40% | $322 |
| Stock (baseline) | 99 | 54% | +0.48R | +48.0R | $4,465 | 2.01 | 25% | $495 |
| All ETFs combined | 84 | 57% | +0.60R | +50.6R | $4,935 | 2.65 | 34% | $852 |

## By year (every signal)

### ETF (unlevered)

| Year | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 2020 | 15 | 73% | +1.30R | +19.5R | $1,945 | 10.5 | 40% | $158 |
| 2021 | 12 | 50% | +0.39R | +4.7R | $462 | 1.99 | 33% | $211 |
| 2022 | 7 | 71% | +0.50R | +3.5R | $350 | 2.54 | 29% | $208 |
| 2023 | 7 | 57% | +0.44R | +3.1R | $305 | 2.14 | 29% | $266 |
| 2024 | 16 | 44% | +0.01R | +0.1R | $17 | 1.02 | 25% | $638 |
| 2025 | 8 | 62% | +0.56R | +4.5R | $458 | 3.42 | 12% | $99 |
| 2026 | 13 | 69% | +1.21R | +15.7R | $1,446 | 11.07 | 46% | $96 |

### ETF (levered)

| Year | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 2020 | 3 | 67% | +0.49R | +1.5R | $146 | 2.0 | 33% | $146 |
| 2021 | 5 | 20% | -0.15R | -0.8R | $-73 | 0.77 | 20% | $322 |
| 2022 | 2 | 100% | +1.72R | +3.4R | $338 | None | 50% | $0 |
| 2023 | 2 | 100% | +3.42R | +6.8R | $681 | None | 100% | $0 |
| 2024 | 12 | 42% | -0.30R | -3.6R | $-341 | 0.57 | 33% | $392 |
| 2025 | 3 | 33% | +0.82R | +2.5R | $234 | 1.97 | 33% | $141 |
| 2026 | 2 | 50% | +0.56R | +1.1R | $112 | 2.16 | 50% | $96 |

### Stock (baseline)

| Year | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 2020 | 9 | 56% | +0.14R | +1.3R | $131 | 1.38 | 22% | $298 |
| 2021 | 33 | 58% | +0.42R | +13.9R | $1,315 | 2.1 | 21% | $231 |
| 2022 | 7 | 43% | +0.45R | +3.2R | $338 | 1.87 | 43% | $300 |
| 2023 | 15 | 53% | -0.03R | -0.5R | $-39 | 0.95 | 7% | $361 |
| 2024 | 17 | 53% | +0.40R | +6.7R | $566 | 1.77 | 29% | $301 |
| 2025 | 9 | 44% | -0.08R | -0.7R | $-110 | 0.77 | 11% | $389 |
| 2026 | 27 | 56% | +0.99R | +26.7R | $2,562 | 3.06 | 30% | $709 |

## Exit reasons

- ETF (unlevered): {'15-day no progress': 35, 'breakeven stop': 4, 'stop': 14, 'trail (close < 20-day)': 20, 'stop (gap)': 4, 'breakeven stop (gap)': 1}
- ETF (levered): {'trail (close < 20-day)': 8, 'stop': 12, 'stop (gap)': 2, 'breakeven stop': 3, '15-day no progress': 4}
- Stock (baseline): {'trail (close < 20-day)': 23, '15-day no progress': 45, 'stop': 37, 'stop (gap)': 8, 'breakeven stop': 4}
