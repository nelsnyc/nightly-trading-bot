"""
Rules backtest: 20/50 MA cross setup, above 200 MA, volatility cap.

Run:
    pip install yfinance pandas numpy
    python backtest.py                 # real data via Yahoo Finance
    python backtest.py --synthetic     # logic test on fake prices

Output goes to results/: trades.csv (every trade) and summary.txt.

Rules (edit the CONFIG block):
  ENTRY  (signal at the close, buy at NEXT day's open - no lookahead)
    - Close above the 200-day SMA
    - 20-day SMA is below the 50-day SMA but within NEAR_PCT of it and rising
      over the last 3 days ("about to cross"), OR it just crossed above
    - 60-day annualized historical volatility below VOL_CAP (35%)
  EXIT   (first to trigger)
    - Hard stop STOP_PCT below entry (intraday low touches it)
    - 20-day SMA falls back below the 50-day SMA (after having crossed above)
    - Close drops below the 200-day SMA
    - MAX_HOLD trading days
  SIZE   risk RISK_USD per trade -> shares = RISK_USD / (entry * STOP_PCT)
  Results are shown in dollars AND in R (1R = RISK_USD).

This is a backtest only. It places no orders.
"""
import os
import sys
import numpy as np
import pandas as pd

# ---------------- CONFIG ----------------
TICKERS = ["AAPL", "MSFT", "JNJ", "PG", "KO", "PEP", "WMT", "COST", "HD", "V",
           "MA", "UNH", "MRK", "ABBV", "LIN", "MCD", "TXN", "HON", "CAT", "AVGO",
           "ORCL", "CSCO", "ADP", "LOW", "SBUX", "AMGN", "BRK-B", "JPM", "XOM", "CVX"]
START = "2015-01-01"
RISK_USD = 100.0
STOP_PCT = 0.08
NEAR_PCT = 0.01      # 20 SMA within 1% below the 50 SMA counts as "about to cross"
VOL_CAP = 0.35
MAX_HOLD = 40
RESULTS_DIR = "results"
# ----------------------------------------


def get_data(synthetic=False):
    data = {}
    if synthetic:
        rng = np.random.default_rng(7)
        idx = pd.bdate_range("2015-01-01", periods=2500)
        for t in TICKERS[:12]:
            r = rng.normal(0.0004, 0.011, len(idx))
            c = 100 * np.exp(np.cumsum(r))
            o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.002, len(idx)))
            h = np.maximum(o, c) * (1 + abs(rng.normal(0, 0.004, len(idx))))
            l = np.minimum(o, c) * (1 - abs(rng.normal(0, 0.004, len(idx))))
            data[t] = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}, index=idx)
        return data
    import yfinance as yf
    raw = yf.download(TICKERS, start=START, auto_adjust=True, progress=False, group_by="ticker")
    for t in TICKERS:
        try:
            df = raw[t][["Open", "High", "Low", "Close"]].dropna()
            if len(df) > 400:
                data[t] = df
        except KeyError:
            pass
    return data


def add_indicators(df):
    df = df.copy()
    df["sma20"] = df.Close.rolling(20).mean()
    df["sma50"] = df.Close.rolling(50).mean()
    df["sma200"] = df.Close.rolling(200).mean()
    df["vol60"] = df.Close.pct_change().rolling(60).std() * np.sqrt(252)
    gap = (df.sma50 - df.sma20) / df.sma50           # >0 means 20 is still below 50
    rising = df.sma20 > df.sma20.shift(3)
    about_to_cross = (gap > 0) & (gap <= NEAR_PCT) & rising
    just_crossed = (df.sma20 > df.sma50) & (df.sma20.shift(1) <= df.sma50.shift(1))
    df["signal"] = ((about_to_cross | just_crossed)
                    & (df.Close > df.sma200)
                    & (df.vol60 < VOL_CAP))
    return df


def backtest_ticker(t, df):
    df = add_indicators(df)
    trades, i, n = [], 0, len(df)
    while i < n - 2:
        if not df.signal.iloc[i]:
            i += 1
            continue
        entry_i = i + 1
        entry = df.Open.iloc[entry_i]
        stop = entry * (1 - STOP_PCT)
        shares = RISK_USD / (entry * STOP_PCT)
        exit_px, exit_i, why = None, None, None
        crossed = False                               # 20>50 seen since entry
        for j in range(entry_i, min(entry_i + MAX_HOLD, n)):
            row = df.iloc[j]
            if row.Low <= stop:
                exit_px, exit_i, why = min(stop, row.Open), j, "stop"
                break
            if row.sma20 > row.sma50:
                crossed = True
            if crossed and row.sma20 < row.sma50:
                exit_px, exit_i, why = row.Close, j, "20<50"
                break
            if row.Close < row.sma200:
                exit_px, exit_i, why = row.Close, j, "<200"
                break
        if exit_px is None:
            exit_i = min(entry_i + MAX_HOLD, n) - 1
            exit_px, why = df.Close.iloc[exit_i], "time"
        pnl = (exit_px - entry) * shares
        trades.append(dict(ticker=t, entry_date=df.index[entry_i], exit_date=df.index[exit_i],
                           entry=entry, exit=exit_px, pnl=pnl, R=pnl / RISK_USD,
                           days=exit_i - entry_i, reason=why))
        i = exit_i + 1                                # one position per ticker at a time
    return trades


def main():
    synthetic = "--synthetic" in sys.argv
    os.makedirs(RESULTS_DIR, exist_ok=True)
    data = get_data(synthetic)
    trades = []
    for t, df in data.items():
        trades += backtest_ticker(t, df)
    lines = []
    if not trades:
        lines.append("No trades generated.")
    else:
        tr = pd.DataFrame(trades).sort_values("exit_date").reset_index(drop=True)
        wins, losses = tr[tr.pnl > 0], tr[tr.pnl <= 0]
        equity = tr.pnl.cumsum()
        dd = (equity - equity.cummax()).min()
        lines += [
            f"Tickers tested: {len(data)}   Trades: {len(tr)}   {'(SYNTHETIC DATA)' if synthetic else ''}",
            f"Win rate:        {len(wins) / len(tr):.1%}",
            f"Avg win:         ${wins.pnl.mean():.2f}   ({wins.R.mean():.2f}R)" if len(wins) else "Avg win: n/a",
            f"Avg loss:        ${losses.pnl.mean():.2f}   ({losses.R.mean():.2f}R)" if len(losses) else "Avg loss: n/a",
            f"Expectancy:      ${tr.pnl.mean():.2f} per trade   ({tr.R.mean():.2f}R)",
            f"Profit factor:   {wins.pnl.sum() / abs(losses.pnl.sum()):.2f}" if len(losses) and losses.pnl.sum() else "Profit factor: n/a",
            f"Total P&L:       ${tr.pnl.sum():.2f}",
            f"Max drawdown:    ${dd:.2f}   (sequential, all tickers pooled)",
            f"Avg hold:        {tr.days.mean():.1f} trading days",
            "Exit reasons:    " + ", ".join(f"{k}={v}" for k, v in tr.reason.value_counts().items()),
            "",
            "Note: tickers are today's large caps (survivorship bias) and costs/slippage are ignored.",
        ]
        tr.to_csv(os.path.join(RESULTS_DIR, "trades.csv"), index=False)
    summary = "\n".join(lines)
    print(summary)
    with open(os.path.join(RESULTS_DIR, "summary.txt"), "w") as f:
        f.write(summary + "\n")


if __name__ == "__main__":
    main()
