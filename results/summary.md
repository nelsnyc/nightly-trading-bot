# Exit-rule comparison: current rules vs short trailing stops

Generated 2026-12-15T04:55:32+00:00 from daily bars since 2015-01-01. $100 risk per trade; R measured on the actual risk at fill. Paper research only, not financial advice.

Variants: **Current rules** (stop, Target 1 half-sale, breakeven, 20-day trail, 20/50 cross, 15-day limit). **8-day trail after +1R**: same, but once a close is at least 1R above entry, exit on the first close below the 8-day average (replaces the 20-day trail). **8-day / 5-day trail from entry**: that trail is active from day 2.

## Headline: max 3 open or pending at once, all groups together (like the nightly routine)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 225 | 55% | +0.43R | +0.22R | +1.52R | -0.90R | +97.8R | $9,552 | 2.01 | 24% | 15.1 | $1,632 |
| 8-day trail after +1R | 241 | 56% | +0.33R | +0.23R | +1.26R | -0.89R | +78.2R | $7,499 | 1.77 | 23% | 11.8 | $1,582 |
| 8-day trail from entry | 264 | 48% | +0.28R | -0.01R | +1.20R | -0.58R | +75.3R | $7,505 | 1.92 | 21% | 8.6 | $1,213 |
| 5-day trail from entry | 297 | 45% | +0.14R | -0.09R | +0.92R | -0.50R | +41.5R | $4,144 | 1.49 | 14% | 5.4 | $1,424 |

## By market regime at signal (max 3 at once)

### SPY above 200-day

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 205 | 56% | +0.44R | +0.23R | +1.51R | -0.90R | +90.0R | $8,796 | 2.03 | 24% | 15.2 | $1,521 |
| 8-day trail after +1R | 221 | 57% | +0.33R | +0.26R | +1.25R | -0.89R | +73.5R | $7,048 | 1.8 | 23% | 11.8 | $1,471 |
| 8-day trail from entry | 242 | 48% | +0.29R | -0.02R | +1.21R | -0.57R | +69.2R | $6,904 | 1.92 | 21% | 8.5 | $1,079 |
| 5-day trail from entry | 273 | 45% | +0.14R | -0.09R | +0.92R | -0.50R | +37.1R | $3,706 | 1.48 | 14% | 5.3 | $1,177 |

### SPY below 200-day

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 20 | 50% | +0.39R | -0.04R | +1.71R | -0.93R | +7.8R | $755 | 1.8 | 25% | 13.7 | $363 |
| 8-day trail after +1R | 20 | 50% | +0.24R | -0.04R | +1.41R | -0.93R | +4.8R | $451 | 1.48 | 25% | 11.8 | $363 |
| 8-day trail from entry | 22 | 55% | +0.28R | +0.09R | +1.07R | -0.67R | +6.1R | $601 | 1.88 | 23% | 9.0 | $372 |
| 5-day trail from entry | 24 | 46% | +0.18R | -0.09R | +0.98R | -0.50R | +4.4R | $438 | 1.68 | 17% | 6.3 | $378 |

## Every signal taken, by group

### All

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 363 | 51% | +0.31R | +0.06R | +1.45R | -0.87R | +113.4R | $11,103 | 1.69 | 23% | 14.7 | $1,936 |
| 8-day trail after +1R | 363 | 53% | +0.26R | +0.11R | +1.25R | -0.86R | +92.5R | $9,009 | 1.59 | 21% | 11.7 | $1,977 |
| 8-day trail from entry | 366 | 46% | +0.24R | -0.08R | +1.18R | -0.55R | +87.3R | $8,648 | 1.76 | 19% | 8.4 | $1,617 |
| 5-day trail from entry | 389 | 43% | +0.13R | -0.10R | +0.92R | -0.47R | +49.0R | $4,824 | 1.45 | 13% | 5.3 | $1,746 |

### ETF (unlevered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 131 | 53% | +0.38R | +0.15R | +1.41R | -0.77R | +49.2R | $4,807 | 1.94 | 24% | 15.5 | $951 |
| 8-day trail after +1R | 131 | 56% | +0.32R | +0.22R | +1.19R | -0.77R | +42.4R | $4,164 | 1.87 | 22% | 12.3 | $1,075 |
| 8-day trail from entry | 132 | 50% | +0.31R | +0.01R | +1.07R | -0.46R | +40.4R | $4,058 | 2.25 | 20% | 8.7 | $910 |
| 5-day trail from entry | 141 | 50% | +0.27R | +0.04R | +0.96R | -0.42R | +38.5R | $3,917 | 2.25 | 16% | 5.8 | $686 |

### ETF (levered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 55 | 44% | +0.24R | -0.26R | +1.65R | -0.85R | +13.3R | $1,359 | 1.5 | 26% | 14.8 | $555 |
| 8-day trail after +1R | 55 | 44% | +0.10R | -0.26R | +1.34R | -0.85R | +5.7R | $559 | 1.21 | 22% | 11.1 | $892 |
| 8-day trail from entry | 55 | 40% | +0.19R | -0.17R | +1.26R | -0.53R | +10.2R | $991 | 1.54 | 20% | 7.5 | $747 |
| 5-day trail from entry | 61 | 39% | +0.13R | -0.17R | +1.03R | -0.45R | +8.0R | $773 | 1.44 | 15% | 4.9 | $664 |

### Stock (baseline)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 177 | 52% | +0.29R | +0.09R | +1.44R | -0.96R | +51.0R | $4,938 | 1.6 | 20% | 14.1 | $1,258 |
| 8-day trail after +1R | 177 | 53% | +0.25R | +0.09R | +1.28R | -0.92R | +44.4R | $4,286 | 1.56 | 19% | 11.5 | $1,169 |
| 8-day trail from entry | 179 | 44% | +0.20R | -0.11R | +1.25R | -0.62R | +36.7R | $3,599 | 1.57 | 18% | 8.5 | $796 |
| 5-day trail from entry | 187 | 38% | +0.01R | -0.15R | +0.85R | -0.51R | +2.6R | $134 | 1.02 | 11% | 5.1 | $1,026 |

## Every signal, by regime and group

### SPY above 200-day / ETF (unlevered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 127 | 54% | +0.40R | +0.19R | +1.41R | -0.77R | +50.7R | $4,982 | 2.04 | 25% | 15.6 | $951 |
| 8-day trail after +1R | 127 | 57% | +0.34R | +0.26R | +1.19R | -0.76R | +43.8R | $4,339 | 1.97 | 23% | 12.3 | $1,075 |
| 8-day trail from entry | 128 | 50% | +0.31R | +0.01R | +1.08R | -0.46R | +40.0R | $4,030 | 2.29 | 20% | 8.6 | $910 |
| 5-day trail from entry | 135 | 51% | +0.28R | +0.06R | +0.97R | -0.44R | +37.8R | $3,856 | 2.25 | 16% | 5.8 | $686 |

### SPY above 200-day / ETF (levered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 54 | 43% | +0.20R | -0.26R | +1.63R | -0.85R | +11.1R | $1,141 | 1.42 | 24% | 14.8 | $555 |
| 8-day trail after +1R | 54 | 43% | +0.04R | -0.26R | +1.25R | -0.85R | +2.4R | $234 | 1.09 | 20% | 11.1 | $892 |
| 8-day trail from entry | 54 | 39% | +0.13R | -0.17R | +1.17R | -0.53R | +6.9R | $666 | 1.36 | 18% | 7.4 | $747 |
| 5-day trail from entry | 60 | 38% | +0.07R | -0.17R | +0.92R | -0.45R | +4.4R | $418 | 1.24 | 13% | 4.7 | $664 |

### SPY above 200-day / Stock (baseline)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 162 | 52% | +0.27R | +0.09R | +1.41R | -0.96R | +43.9R | $4,225 | 1.56 | 20% | 14.1 | $1,147 |
| 8-day trail after +1R | 162 | 53% | +0.26R | +0.12R | +1.29R | -0.91R | +41.4R | $3,984 | 1.57 | 18% | 11.5 | $1,058 |
| 8-day trail from entry | 162 | 43% | +0.21R | -0.11R | +1.29R | -0.61R | +34.3R | $3,350 | 1.59 | 17% | 8.5 | $740 |
| 5-day trail from entry | 170 | 38% | +0.01R | -0.15R | +0.86R | -0.50R | +2.5R | $112 | 1.02 | 10% | 5.0 | $958 |

### SPY below 200-day / ETF (unlevered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 4 | 25% | -0.37R | -0.69R | +1.16R | -0.88R | -1.5R | $-175 | 0.4 | 0% | 11.8 | $175 |
| 8-day trail after +1R | 4 | 25% | -0.37R | -0.69R | +1.16R | -0.88R | -1.5R | $-175 | 0.4 | 0% | 11.8 | $175 |
| 8-day trail from entry | 4 | 50% | +0.10R | +0.09R | +0.69R | -0.49R | +0.4R | $28 | 1.25 | 0% | 9.5 | $107 |
| 5-day trail from entry | 6 | 33% | +0.11R | -0.09R | +0.65R | -0.16R | +0.6R | $61 | 1.89 | 0% | 5.7 | $50 |

### SPY below 200-day / ETF (levered)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 1 | 100% | +2.21R | +2.21R | +2.21R |  | +2.2R | $219 | None | 100% | 15.0 | $0 |
| 8-day trail after +1R | 1 | 100% | +3.29R | +3.29R | +3.29R |  | +3.3R | $325 | None | 100% | 14.0 | $0 |
| 8-day trail from entry | 1 | 100% | +3.29R | +3.29R | +3.29R |  | +3.3R | $325 | None | 100% | 14.0 | $0 |
| 5-day trail from entry | 1 | 100% | +3.59R | +3.59R | +3.59R |  | +3.6R | $355 | None | 100% | 13.0 | $0 |

### SPY below 200-day / Stock (baseline)

| Variant | Trades | Win rate | Avg R | Median R | Avg win | Avg loss | Total R | P&L | PF | Hit T1 | Days | Max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Current rules | 15 | 53% | +0.47R | +0.06R | +1.72R | -0.96R | +7.0R | $712 | 2.08 | 27% | 14.1 | $363 |
| 8-day trail after +1R | 15 | 53% | +0.20R | +0.06R | +1.21R | -0.96R | +3.0R | $302 | 1.46 | 27% | 11.7 | $363 |
| 8-day trail from entry | 17 | 53% | +0.14R | +0.06R | +0.91R | -0.72R | +2.4R | $248 | 1.44 | 24% | 8.6 | $372 |
| 5-day trail from entry | 17 | 47% | +0.01R | -0.15R | +0.74R | -0.65R | +0.1R | $22 | 1.04 | 18% | 6.1 | $378 |

## Exit reasons (every signal)

- Current rules: {'stop': 104, '15-day no progress': 150, 'breakeven stop': 13, 'trail (close < 20-day)': 68, 'stop (gap)': 27, 'breakeven stop (gap)': 1}
- 8-day trail after +1R: {'stop': 100, '15-day no progress': 117, 'trail (close < 8-day)': 119, 'stop (gap)': 25, 'breakeven stop': 2}
- 8-day trail from entry: {'trail (close < 8-day)': 306, 'stop': 37, '15-day no progress': 11, 'stop (gap)': 10, 'breakeven stop': 2}
- 5-day trail from entry: {'trail (close < 5-day)': 348, 'stop': 30, '15-day no progress': 1, 'stop (gap)': 8, 'breakeven stop': 2}

Known limits: no commissions or slippage; split/dividend-adjusted prices; funds that have since closed are not included; if stop and target are touched the same day the stop is assumed first; Target 1 fills at the target even on a gap above it.
