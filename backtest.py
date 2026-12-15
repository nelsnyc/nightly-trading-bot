"""
Squeeze-fired pullback backtest: unlevered ETFs, levered ETFs and a stock baseline.

Run:
    pip install yfinance pandas numpy
    python backtest.py                 # real data via Yahoo Finance
    python backtest.py --synthetic     # logic test on fake prices

Writes results/:
    summary.md          the full report (both views, all groupings)
    trades_all.csv      every signal taken
    trades_max3.csv     at most 3 open or pending trades at once

This is a backtest only. It places no orders.

SETUP (all true on the signal day)
  1. Close > $5
  2. Close > 200-day SMA, and the 200-day is flat or rising
     (no more than 0.5% below its value 20 sessions ago)
  3. 0.98 <= SMA20 / SMA50 < 1.00  (20-day 0-2% below the 50-day, not crossed yet)
  4. Close > SMA20 and Close > SMA50
  5. Squeeze fired up: Bollinger Bands (20, 2) inside the Keltner Channel
     (EMA20 +/- 1.5 x ATR20) on at least one of the previous 5 sessions,
     back outside on the signal day, with the close above the 20-day
  6. No earnings filter (ETFs don't report; skipped for the stock baseline)

ORDER
  buffer = max(0.1% of the signal-day close, $0.01)
  entry  = signal-day high + buffer (buy-stop)
  stop   = min(signal-day low, SMA20) - buffer
  shares = floor($100 / (entry - stop))
  T1     = entry + 2 x (entry - stop)
  Pending up to 5 trading days; cancelled early on a close below the stop.

FILLS (conservative)
  Entry at the trigger, or at the open on a gap above it.
  Stop and T1 touched the same day -> stop first.
  Gap down through the stop -> exit at the open.

EXITS (first to happen)
  1. Stop hit -> exit everything.
  2. T1 hit -> sell half (rounded down) at T1, stop on the rest moves to the
     entry price; the rest exits on the first close below the 20-day.
  3. SMA20 crosses back below SMA50 (after crossing above) -> exit at the close.
  4. T1 not reached by day 15 (fill day = day 1) -> exit at the close.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

# ---------------- CONFIG ----------------
UNLEVERED = ["SPY", "QQQ", "IWM", "DIA",
             "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLB", "XLU", "XLRE", "XLC",
             "SMH", "XBI", "IBB", "KRE", "GDX", "XOP", "XHB", "ITB", "ARKK", "EEM", "FXI",
             "KWEB", "GLD", "SLV", "TLT", "CIBR", "IYZ"]
LEVERED = ["TQQQ", "QLD", "SPXL", "UPRO", "SSO", "UDOW", "TNA", "URTY", "UWM", "SOXL",
           "USD", "TECL", "ROM", "FAS", "LABU", "CURE", "NUGT", "GUSH", "ERX", "DFEN",
           "NAIL", "YINN", "TMF"]
STOCKS = ["AAPL", "MSFT", "JNJ", "PG", "KO", "PEP", "WMT", "COST", "HD", "V",
          "MA", "UNH", "MRK", "ABBV", "LIN", "MCD", "TXN", "HON", "CAT", "AVGO",
          "ORCL", "CSCO", "ADP", "LOW", "SBUX", "AMGN", "BRK-B", "JPM", "XOM", "CVX",
          "BMRN", "ARMK", "MGA", "NEE"]
GROUPS = {"Unlevered ETFs": UNLEVERED, "Levered ETFs": LEVERED, "Stocks": STOCKS}

START = "2015-01-01"
RISK_USD = 100.0
MIN_PRICE = 5.0
SMA200_FLAT_TOL = 0.005      # 200-day no more than 0.5% below its value 20 sessions ago
SMA200_LOOKBACK = 20
RATIO_LO, RATIO_HI = 0.98, 1.00
BB_LEN, BB_MULT = 20, 2.0
KC_LEN, KC_MULT = 20, 1.5
SQUEEZE_LOOKBACK = 5
BUFFER_PCT, BUFFER_MIN = 0.001, 0.01
T1_R = 2.0
PENDING_DAYS = 5
NO_PROGRESS_DAY = 15
MAX_OPEN = 3
RESULTS_DIR = "results"
# ----------------------------------------

GROUP_OF = {t: g for g, ts in GROUPS.items() for t in ts}
ALL_TICKERS = UNLEVERED + LEVERED + STOCKS
assert (len(UNLEVERED), len(LEVERED), len(STOCKS)) == (32, 23, 34)


# ---------------------------------------------------------------- data
def get_data(synthetic=False):
    data = {}
    if synthetic:
        rng = np.random.default_rng(11)
        idx = pd.bdate_range("2015-01-01", periods=2600)
        for k, t in enumerate(ALL_TICKERS[::6]):
            vol = 0.025 if t in LEVERED else 0.012
            r = rng.normal(0.0003, vol, len(idx))
            c = 50 * np.exp(np.cumsum(r))
            o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, vol / 4, len(idx)))
            h = np.maximum(o, c) * (1 + abs(rng.normal(0, vol / 2, len(idx))))
            l = np.minimum(o, c) * (1 - abs(rng.normal(0, vol / 2, len(idx))))
            data[t] = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}, index=idx)
        return data
    import yfinance as yf
    raw = yf.download(ALL_TICKERS, start=START, auto_adjust=True, progress=False,
                      group_by="ticker", threads=True)
    for t in ALL_TICKERS:
        try:
            df = raw[t][["Open", "High", "Low", "Close"]].dropna()
        except KeyError:
            continue
        if len(df) > 260:
            data[t] = df
    return data


# ---------------------------------------------------------- indicators
def add_indicators(df):
    df = df.copy()
    c, h, l = df.Close, df.High, df.Low
    df["sma20"] = c.rolling(20).mean()
    df["sma50"] = c.rolling(50).mean()
    df["sma200"] = c.rolling(200).mean()
    ema20 = c.ewm(span=KC_LEN, adjust=False).mean()
    prev_c = c.shift(1)
    tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / KC_LEN, adjust=False).mean()          # Wilder ATR
    basis = c.rolling(BB_LEN).mean()
    dev = c.rolling(BB_LEN).std(ddof=0)
    bb_up, bb_lo = basis + BB_MULT * dev, basis - BB_MULT * dev
    kc_up, kc_lo = ema20 + KC_MULT * atr, ema20 - KC_MULT * atr
    sq_on = (bb_up < kc_up) & (bb_lo > kc_lo)
    df["sq_on"] = sq_on
    was_on = sq_on.shift(1).astype(float).rolling(SQUEEZE_LOOKBACK).max() > 0
    fired = was_on & ~sq_on & (c > df.sma20)
    ratio = df.sma20 / df.sma50
    sma200_ok = df.sma200 >= df.sma200.shift(SMA200_LOOKBACK) * (1 - SMA200_FLAT_TOL)
    df["signal"] = ((c > MIN_PRICE)
                    & (c > df.sma200) & sma200_ok
                    & (ratio >= RATIO_LO) & (ratio < RATIO_HI)
                    & (c > df.sma20) & (c > df.sma50)
                    & fired)
    return df


# ------------------------------------------------------------ one trade
def simulate(t, df, i):
    """Simulate the order from signal bar i. Returns a dict (filled or cancelled)."""
    O, H, L, C = df.Open.values, df.High.values, df.Low.values, df.Close.values
    s20, s50 = df.sma20.values, df.sma50.values
    n = len(df)
    buf = max(BUFFER_PCT * C[i], BUFFER_MIN)
    entry = H[i] + buf
    stop = min(L[i], s20[i]) - buf
    risk = entry - stop
    shares = math.floor(RISK_USD / risk) if risk > 0 else 0
    base = dict(ticker=t, group=GROUP_OF.get(t, "?"), signal_date=df.index[i],
                entry_trigger=entry, stop=stop, target1=entry + T1_R * risk, shares=shares,
                risk_pct=risk / entry)
    if shares < 1:
        return dict(base, status="skipped", end_i=i, reason="risk > $100 per share")

    # ---- pending order
    f, fill = None, None
    for d in range(i + 1, min(i + 1 + PENDING_DAYS, n)):
        if H[d] >= entry:
            f, fill = d, max(entry, O[d])
            break
        if C[d] < stop:
            return dict(base, status="cancelled", end_i=d, reason="closed below stop")
    if f is None:
        last = min(i + PENDING_DAYS, n - 1)
        status = "cancelled" if i + PENDING_DAYS < n else "pending at end"
        return dict(base, status=status, end_i=last, reason="not triggered in 5 days")

    # ---- open trade
    t1 = base["target1"]
    rem, pnl, cur_stop, t1_hit, crossed = shares, 0.0, stop, False, False
    exit_i, reason = None, None
    for j in range(f, n):
        day = j - f + 1
        if s20[j] > s50[j]:
            crossed = True
        if not t1_hit:
            gap_open = (j > f) and O[j] <= cur_stop
            if gap_open or L[j] <= cur_stop:                 # stop first, even if T1 also touched
                px = O[j] if gap_open else cur_stop
                pnl += (px - fill) * rem
                exit_i, reason = j, "stop (gap)" if gap_open else "stop"
                break
            if H[j] >= t1:
                half = rem // 2
                pnl += (t1 - fill) * half
                rem -= half
                t1_hit, cur_stop = True, fill
                if rem == 0:
                    exit_i, reason = j, "T1 (all)"
                    break
                if crossed and s20[j] < s50[j]:
                    pnl += (C[j] - fill) * rem
                    exit_i, reason = j, "T1 + 20<50"
                    break
                if C[j] < s20[j]:
                    pnl += (C[j] - fill) * rem
                    exit_i, reason = j, "T1 + trail 20d"
                    break
                continue
            if crossed and s20[j] < s50[j]:
                pnl += (C[j] - fill) * rem
                exit_i, reason = j, "20<50"
                break
            if day >= NO_PROGRESS_DAY:
                pnl += (C[j] - fill) * rem
                exit_i, reason = j, "no progress (day 15)"
                break
        else:
            gap_open = O[j] <= cur_stop
            if gap_open or L[j] <= cur_stop:
                px = O[j] if gap_open else cur_stop
                pnl += (px - fill) * rem
                exit_i, reason = j, "T1 + breakeven stop"
                break
            if crossed and s20[j] < s50[j]:
                pnl += (C[j] - fill) * rem
                exit_i, reason = j, "T1 + 20<50"
                break
            if C[j] < s20[j]:
                pnl += (C[j] - fill) * rem
                exit_i, reason = j, "T1 + trail 20d"
                break
    status = "closed"
    if exit_i is None:                                       # still open at the end of the data
        exit_i = n - 1
        pnl += (C[exit_i] - fill) * rem
        reason = "T1 + open at end" if t1_hit else "open at end"
        status = "open at end"
    init_risk = shares * (fill - stop)                       # actual risk (gap fills risk more)
    return dict(base, status=status, end_i=exit_i, reason=reason,
                fill_date=df.index[f], fill=fill, exit_date=df.index[exit_i],
                pnl=pnl, R=pnl / init_risk, t1_hit=t1_hit, days=exit_i - f + 1)


def run_ticker(t, df):
    """Every signal taken: one order or position per ticker at a time."""
    df = add_indicators(df)
    sig = np.flatnonzero(df.signal.values)
    out, busy_until = [], -1
    for i in sig:
        if i <= busy_until or i >= len(df) - 1:
            continue
        r = simulate(t, df, i)
        r["signal_i"] = i
        out.append(r)
        busy_until = r["end_i"]
    return out


# --------------------------------------------------------- max-3 view
def apply_max_open(orders):
    """At most MAX_OPEN open or pending trades at once. A slot is taken the night of the
    signal and freed on the close of the exit/cancel day. Same-day ties: tightest stop
    (smallest risk % of price) first."""
    rows = [o for o in orders if o["status"] != "skipped"]
    rows.sort(key=lambda o: (o["signal_date"], o["risk_pct"], o["ticker"]))
    taken, active = [], []                                    # active: list of end dates
    for o in rows:
        active = [e for e in active if e > o["signal_date"]]
        if len(active) >= MAX_OPEN:
            continue
        end = o.get("exit_date") if o["status"] in ("closed", "open at end") else None
        if end is None:
            end = o["cancel_date"]
        active.append(end)
        taken.append(o)
    return taken


# ------------------------------------------------------------ report
def stats(tr):
    if tr.empty:
        return None
    wins, losses = tr[tr.pnl > 0], tr[tr.pnl <= 0]
    eq_r = tr.sort_values("exit_date").R.cumsum()
    eq_d = tr.sort_values("exit_date").pnl.cumsum()
    gl = -losses.pnl.sum()
    return {
        "Trades": len(tr),
        "Win %": f"{len(wins) / len(tr):.1%}",
        "Avg R": f"{tr.R.mean():+.2f}",
        "Median R": f"{tr.R.median():+.2f}",
        "Total R": f"{tr.R.sum():+.1f}",
        "P&L $": f"{tr.pnl.sum():,.0f}",
        "PF": f"{wins.pnl.sum() / gl:.2f}" if gl > 0 else "n/a",
        "T1 hit %": f"{tr.t1_hit.mean():.1%}",
        "Avg days": f"{tr.days.mean():.1f}",
        "Max DD R": f"{(eq_r - eq_r.cummax()).min():.1f}",
        "Max DD $": f"{(eq_d - eq_d.cummax()).min():,.0f}",
    }


def md_table(rows, key_name):
    rows = [(k, s) for k, s in rows if s]
    if not rows:
        return "_No trades._\n"
    cols = list(rows[0][1].keys())
    out = [f"| {key_name} | " + " | ".join(cols) + " |",
           "|" + "---|" * (len(cols) + 1)]
    for k, s in rows:
        out.append(f"| {k} | " + " | ".join(str(s[c]) for c in cols) + " |")
    return "\n".join(out) + "\n"


def view_report(title, tr, orders):
    p = [f"## {title}\n"]
    n_sig = len(orders)
    st = pd.Series([o["status"] for o in orders]).value_counts()
    p.append(f"Signals: {n_sig} | filled: {st.get('closed', 0) + st.get('open at end', 0)} "
             f"| cancelled: {st.get('cancelled', 0)} | skipped (risk too wide): {st.get('skipped', 0)} "
             f"| still pending: {st.get('pending at end', 0)} | still open: {st.get('open at end', 0)}\n")
    p.append("### Overall\n")
    p.append(md_table([("All", stats(tr))] +
                      [(g, stats(tr[tr.group == g])) for g in GROUPS], "Group"))
    for g in GROUPS:
        sub = tr[tr.group == g]
        p.append(f"### {g}\n")
        if sub.empty:
            p.append("_No trades._\n")
            continue
        p.append("**By year (of entry)**\n")
        p.append(md_table([(y, stats(s)) for y, s in sub.groupby(sub.fill_date.dt.year)], "Year"))
        p.append("**By exit reason**\n")
        p.append(md_table([(r, stats(s)) for r, s in sub.groupby("reason")], "Exit"))
        p.append("**By ticker**\n")
        p.append(md_table([(k, stats(s)) for k, s in sub.groupby("ticker")], "Ticker"))
    return "\n".join(p)


def to_frame(orders):
    tr = pd.DataFrame([o for o in orders if o["status"] in ("closed", "open at end")])
    if tr.empty:
        return tr
    return tr.sort_values("exit_date").reset_index(drop=True)


def main():
    synthetic = "--synthetic" in sys.argv
    os.makedirs(RESULTS_DIR, exist_ok=True)
    data = get_data(synthetic)
    orders = []
    for t, df in data.items():
        for o in run_ticker(t, df):
            o["cancel_date"] = df.index[o["end_i"]]
            orders.append(o)
    missing = [t for t in ALL_TICKERS if t not in data]

    all_tr = to_frame(orders)
    max3_orders = apply_max_open(orders)
    max3_tr = to_frame(max3_orders)

    first = min(df.index[0] for df in data.values()).date() if data else "n/a"
    last = max(df.index[-1] for df in data.values()).date() if data else "n/a"
    head = [
        "# Squeeze-fired pullback backtest" + (" (SYNTHETIC DATA)" if synthetic else ""),
        "",
        f"Data: {first} to {last}, daily, split- and dividend-adjusted. "
        f"Tickers with data: {len(data)} of {len(ALL_TICKERS)}"
        + (f" (missing: {', '.join(missing)})" if missing else "") + ".",
        f"Risk: ${RISK_USD:.0f} per trade. R = P&L / actual initial risk (shares x (fill - stop)); "
        "a gap fill above the trigger carries more than $100 of risk.",
        "",
        "Known limits: no commissions or slippage; prices adjusted for splits and dividends; "
        "funds that have since closed aren't included, which flatters the results somewhat; "
        "levered-ETF decay is already in their prices; no earnings filter "
        "(ETFs don't report, and it is skipped for the stock baseline). "
        "One order or position per ticker at a time. Max-3 view: ties on the same night go to "
        "the tightest stop (smallest risk as % of price). Trades still open at the end are "
        "marked to the last close.",
        "",
    ]
    body = [view_report("View 1: every signal taken", all_tr, orders),
            view_report(f"View 2: at most {MAX_OPEN} open or pending at once", max3_tr, max3_orders)]
    report = "\n".join(head) + "\n" + "\n".join(body)
    with open(os.path.join(RESULTS_DIR, "summary.md"), "w") as fh:
        fh.write(report)
    cols = ["ticker", "group", "signal_date", "fill_date", "exit_date", "entry_trigger", "fill",
            "stop", "target1", "shares", "pnl", "R", "t1_hit", "days", "reason", "status"]
    for name, tr in (("trades_all.csv", all_tr), ("trades_max3.csv", max3_tr)):
        (tr[cols] if not tr.empty else pd.DataFrame(columns=cols)).to_csv(
            os.path.join(RESULTS_DIR, name), index=False, float_format="%.4f")
    print(report[:4000])


if __name__ == "__main__":
    main()
