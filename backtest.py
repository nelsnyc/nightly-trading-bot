"""
Backtest of Nelson's "20/50 Cross Setup (above 200-day)" with a TTM-squeeze trigger.
Paper-trading research only. Not financial advice.

Rules replayed (from the trading plan):
  Setup on day t (daily bars):
    - close > 5
    - close > SMA200, and SMA200 flat or rising (SMA200[t] >= SMA200[t-20] * (1 - FLAT_TOL))
    - 0.98 <= SMA20 / SMA50 < 1.00   (20-day within 2% below the 50-day, not yet crossed)
    - close > SMA20 and close > SMA50
    - TTM squeeze fired upward: Bollinger(20, 2) was inside Keltner(20, 1.5) on at least one
      of the previous SQUEEZE_LOOKBACK sessions and is outside on day t; close > SMA20
  Order:
    - Entry = buy-stop just above the day-t high
    - Stop  = just below the lower of the day-t low and SMA20
    - Shares = floor(RISK / (entry - stop));  Target 1 = entry + 2 x risk per share
    - Pending up to 5 trading days; cancelled if a close is below the stop first
  Fills (conservative):
    - Entry fills at the trigger, or at the open if it gaps above
    - If stop and target are both touched on one day, the stop is assumed first
  Exits:
    - Low <= stop: exit at the stop (or the open if it gaps below)
    - High >= Target 1: sell floor(shares/2) at T1, move stop on the rest to entry,
      then trail: exit the rest on a close below SMA20
    - 20-day crosses back below the 50-day (after having crossed above): exit at the close
    - 15 trading days without reaching Target 1: exit at the close ("no progress")
Earnings are not filtered (ETFs have none; stock baseline ignores them - noted in the report).
"""
import json
import math
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

RISK = 100.0
MAX_OPEN = 3
PENDING_DAYS = 5
MAX_HOLD = 15
SQUEEZE_LOOKBACK = 5
FLAT_TOL = 0.005  # SMA200 may slip at most 0.5% over 20 sessions and still count as "flat"
START = "2019-01-01"

UNIVERSE = {
    "ETF (unlevered)": [
        "SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
        "XLB", "XLC", "XLRE", "SMH", "XBI", "IBB", "KRE", "GDX", "XOP", "XHB", "ITB", "ARKK",
        "EEM", "FXI", "KWEB", "GLD", "SLV", "TLT", "CIBR", "IYZ",
    ],
    "ETF (levered)": [
        "TQQQ", "QLD", "SPXL", "UPRO", "SSO", "UDOW", "TNA", "URTY", "UWM", "SOXL", "USD",
        "TECL", "ROM", "FAS", "LABU", "CURE", "NUGT", "GUSH", "ERX", "DFEN", "NAIL", "YINN",
        "TMF",
    ],
    "Stock (baseline)": [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "JPM", "V", "UNH", "HD", "PG", "KO",
        "PEP", "XOM", "CVX", "LLY", "MRK", "ABBV", "COST", "WMT", "DIS", "NKE", "CAT", "DE",
        "GS", "BA", "AMD", "CRM", "ORCL", "INTC", "BMRN", "ARMK", "MGA", "NEE",
    ],
}


def indicators(df):
    d = df.copy()
    c, h, l = d["Close"], d["High"], d["Low"]
    d["sma20"] = c.rolling(20).mean()
    d["sma50"] = c.rolling(50).mean()
    d["sma200"] = c.rolling(200).mean()
    sd = c.rolling(20).std(ddof=0)
    d["bb_up"] = d["sma20"] + 2 * sd
    d["bb_lo"] = d["sma20"] - 2 * sd
    ema20 = c.ewm(span=20, adjust=False).mean()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(20).mean()
    d["kc_up"] = ema20 + 1.5 * atr
    d["kc_lo"] = ema20 - 1.5 * atr
    d["sq_on"] = (d["bb_up"] < d["kc_up"]) & (d["bb_lo"] > d["kc_lo"])
    recent = d["sq_on"].shift(1).astype(float).rolling(SQUEEZE_LOOKBACK).max() > 0
    ratio = d["sma20"] / d["sma50"]
    d["signal"] = (
        (c > 5)
        & (c > d["sma200"])
        & (d["sma200"] >= d["sma200"].shift(20) * (1 - FLAT_TOL))
        & (ratio >= 0.98) & (ratio < 1.0)
        & (c > d["sma20"]) & (c > d["sma50"])
        & (~d["sq_on"]) & recent
    )
    return d


def tick(price):
    return max(0.01, round(price * 0.001, 2))


def simulate_ticker(sym, group, d):
    """Replay every signal for one ticker, one position/order at a time. Returns trade dicts."""
    trades = []
    o, h, l, c = d["Open"].values, d["High"].values, d["Low"].values, d["Close"].values
    s20, s50 = d["sma20"].values, d["sma50"].values
    sig = d["signal"].values
    dates = d.index
    n = len(d)
    i = 0
    while i < n - 1:
        if not sig[i] or any(np.isnan([s20[i], s50[i]])):
            i += 1
            continue
        entry = round(h[i] + tick(h[i]), 2)
        stop = round(min(l[i], s20[i]) - tick(l[i]), 2)
        rps = entry - stop
        shares = math.floor(RISK / rps) if rps > 0 else 0
        if shares < 1:
            i += 1
            continue
        t1 = round(entry + 2 * rps, 2)
        base = dict(ticker=sym, group=group, signal_date=dates[i].date().isoformat(),
                    entry_trigger=entry, stop=stop, target1=t1, shares=shares,
                    risk=round(rps * shares, 2))
        # pending
        fill_i, fill_px = None, None
        j = i + 1
        while j < n and j <= i + PENDING_DAYS:
            if o[j] >= entry:
                fill_i, fill_px = j, o[j]
                break
            if h[j] >= entry:
                fill_i, fill_px = j, entry
                break
            if c[j] < stop:
                break
            j += 1
        if fill_i is None:
            trades.append({**base, "status": "Cancelled", "end_i": min(j, n - 1)})
            i = min(j, n - 1) + 1
            continue
        # manage
        legs = []  # (shares, price)
        remaining = shares
        cur_stop = stop
        hit_t1 = False
        crossed = s20[fill_i] >= s50[fill_i]
        exit_i, reason = None, None
        k = fill_i
        day = 0
        while k < n:
            day += 1
            if k > fill_i or True:
                # stop check (on entry day only the post-fill range matters; we stay conservative)
                op = o[k] if k > fill_i else fill_px
                if op <= cur_stop and k > fill_i:
                    legs.append((remaining, op)); exit_i, reason = k, ("stop (gap)" if not hit_t1 else "breakeven stop (gap)"); break
                if l[k] <= cur_stop:
                    legs.append((remaining, cur_stop)); exit_i, reason = k, ("stop" if not hit_t1 else "breakeven stop"); break
                if not hit_t1 and h[k] >= t1:
                    half = shares // 2
                    px = max(t1, o[k]) if k > fill_i else t1
                    if half > 0:
                        legs.append((half, px)); remaining -= half
                    hit_t1 = True
                    cur_stop = fill_px
                if not np.isnan(s20[k]) and not np.isnan(s50[k]):
                    if s20[k] >= s50[k]:
                        crossed = True
                    elif crossed:
                        legs.append((remaining, c[k])); exit_i, reason = k, "20/50 cross back"; break
                if hit_t1 and c[k] < s20[k]:
                    legs.append((remaining, c[k])); exit_i, reason = k, "trail (close < 20-day)"; break
                if not hit_t1 and day >= MAX_HOLD:
                    legs.append((remaining, c[k])); exit_i, reason = k, "15-day no progress"; break
            k += 1
        if exit_i is None:
            trades.append({**base, "status": "Open at end", "entry_date": dates[fill_i].date().isoformat(),
                           "entry_price": round(fill_px, 2), "end_i": n - 1})
            break
        sold = sum(s for s, _ in legs)
        avg_exit = sum(s * p for s, p in legs) / sold
        pnl = (avg_exit - fill_px) * shares
        trades.append({**base, "status": "Closed", "entry_date": dates[fill_i].date().isoformat(),
                       "entry_price": round(fill_px, 2), "exit_date": dates[exit_i].date().isoformat(),
                       "avg_exit": round(avg_exit, 2), "pnl": round(pnl, 2),
                       "r_multiple": round(pnl / (rps * shares), 3), "hit_t1": hit_t1,
                       "exit_reason": reason, "days_held": int(exit_i - fill_i + 1),
                       "signal_i": i, "fill_i": fill_i, "end_i": exit_i})
        i = exit_i + 1
    return trades


def capped_portfolio(trades):
    """Take signals in date order with at most MAX_OPEN pending/open at once (like the routine)."""
    rows = sorted(trades, key=lambda t: (t["signal_date"], t["ticker"]))
    active = []  # end dates
    taken = []
    for t in rows:
        end = t.get("exit_date") or t.get("entry_date") or t["signal_date"]
        if t["status"] == "Cancelled":
            end = t["signal_date"]  # approx; frees slot within days
        active = [e for e in active if e > t["signal_date"]]
        if len(active) >= MAX_OPEN:
            continue
        taken.append(t)
        active.append(end if t["status"] != "Open at end" else "9999")
    return taken


def stats(closed):
    if not closed:
        return dict(trades=0)
    pnl = np.array([t["pnl"] for t in closed])
    r = np.array([t["r_multiple"] for t in closed])
    wins = pnl > 0
    gp, gl = pnl[wins].sum(), -pnl[~wins].sum()
    eq = np.cumsum([t["pnl"] for t in sorted(closed, key=lambda t: t["exit_date"])])
    dd = float((np.maximum.accumulate(np.concatenate([[0], eq])) - np.concatenate([[0], eq])).max())
    return dict(
        trades=len(closed), win_rate=round(float(wins.mean()), 3), avg_r=round(float(r.mean()), 3),
        median_r=round(float(np.median(r)), 3), total_r=round(float(r.sum()), 2),
        total_pnl=round(float(pnl.sum()), 2), profit_factor=round(float(gp / gl), 2) if gl > 0 else None,
        hit_t1_rate=round(float(np.mean([t["hit_t1"] for t in closed])), 3),
        avg_days=round(float(np.mean([t["days_held"] for t in closed])), 1),
        best_r=round(float(r.max()), 2), worst_r=round(float(r.min()), 2), max_drawdown=round(dd, 2),
    )


def run(data, out_dir="results"):
    os.makedirs(out_dir, exist_ok=True)
    all_trades, missing = [], []
    for group, syms in UNIVERSE.items():
        for s in syms:
            df = data.get(s)
            if df is None or len(df) < 260:
                missing.append(s)
                continue
            all_trades += simulate_ticker(s, group, indicators(df))
    closed = [t for t in all_trades if t["status"] == "Closed"]
    groups = list(UNIVERSE.keys())
    summary = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "start": START, "missing_data": missing, "every_signal": {}, "capped_3_at_a_time": {},
               "by_year": {}, "exit_reasons": {}}
    for g in groups:
        summary["every_signal"][g] = stats([t for t in closed if t["group"] == g])
        sigs = [t for t in all_trades if t["group"] == g]
        summary["every_signal"][g]["signals"] = len(sigs)
        summary["every_signal"][g]["fill_rate"] = round(
            sum(t["status"] != "Cancelled" for t in sigs) / len(sigs), 3) if sigs else None
        cap = [t for t in capped_portfolio(sigs) if t["status"] == "Closed"]
        summary["capped_3_at_a_time"][g] = stats(cap)
        yrs = sorted({t["exit_date"][:4] for t in closed if t["group"] == g})
        summary["by_year"][g] = {y: stats([t for t in closed if t["group"] == g and t["exit_date"][:4] == y]) for y in yrs}
        reasons = {}
        for t in closed:
            if t["group"] == g:
                reasons[t["exit_reason"]] = reasons.get(t["exit_reason"], 0) + 1
        summary["exit_reasons"][g] = reasons
    etf_mix = [t for t in all_trades if t["group"] != "Stock (baseline)"]
    summary["capped_3_at_a_time"]["All ETFs combined"] = stats(
        [t for t in capped_portfolio(etf_mix) if t["status"] == "Closed"])
    per_ticker = {}
    for t in closed:
        p = per_ticker.setdefault(t["ticker"], {"group": t["group"], "trades": 0, "total_r": 0.0, "wins": 0})
        p["trades"] += 1; p["total_r"] = round(p["total_r"] + t["r_multiple"], 2); p["wins"] += t["pnl"] > 0
    summary["per_ticker"] = per_ticker

    cols = ["ticker", "group", "status", "signal_date", "entry_trigger", "stop", "target1", "shares",
            "risk", "entry_date", "entry_price", "exit_date", "avg_exit", "pnl", "r_multiple",
            "hit_t1", "exit_reason", "days_held"]
    pd.DataFrame(all_trades).reindex(columns=cols).sort_values(["signal_date", "ticker"]).to_csv(
        os.path.join(out_dir, "trades.csv"), index=False)
    with open(os.path.join(out_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=str)
    with open(os.path.join(out_dir, "summary.md"), "w") as f:
        f.write(report_md(summary))
    return summary


def report_md(s):
    def row(name, x):
        if not x or not x.get("trades"):
            return f"| {name} | 0 | | | | | | | |\n"
        return (f"| {name} | {x['trades']} | {x['win_rate']:.0%} | {x['avg_r']:+.2f}R | {x['total_r']:+.1f}R | "
                f"${x['total_pnl']:,.0f} | {x['profit_factor']} | {x['hit_t1_rate']:.0%} | ${x['max_drawdown']:,.0f} |\n")
    hdr = "| Group | Trades | Win rate | Avg R | Total R | Total P&L | Profit factor | Hit T1 | Max drawdown |\n|---|---|---|---|---|---|---|---|---|\n"
    out = f"# Squeeze setup backtest\n\nGenerated {s['generated']} from daily bars since {s['start']}. $100 risk per trade. Paper research only, not financial advice.\n\n"
    out += "## Every signal taken\n\n" + hdr + "".join(row(g, x) for g, x in s["every_signal"].items())
    out += "\nSignals and fill rate: " + "; ".join(f"{g}: {x.get('signals')} signals, {x.get('fill_rate')} filled" for g, x in s["every_signal"].items()) + "\n"
    out += "\n## Max 3 open or pending at once (like the nightly routine)\n\n" + hdr + "".join(row(g, x) for g, x in s["capped_3_at_a_time"].items())
    out += "\n## By year (every signal)\n\n"
    for g, yrs in s["by_year"].items():
        out += f"### {g}\n\n" + hdr.replace("Group", "Year") + "".join(row(y, x) for y, x in yrs.items()) + "\n"
    out += "## Exit reasons\n\n" + "".join(f"- {g}: {r}\n" for g, r in s["exit_reasons"].items())
    if s["missing_data"]:
        out += f"\nNo usable data for: {', '.join(s['missing_data'])}\n"
    return out


def download():
    import yfinance as yf
    syms = [x for v in UNIVERSE.values() for x in v]
    raw = yf.download(syms, start=START, auto_adjust=True, group_by="ticker", progress=False, threads=True)
    data = {}
    for s in syms:
        try:
            df = raw[s][["Open", "High", "Low", "Close"]].dropna()
        except KeyError:
            continue
        if len(df):
            data[s] = df
    return data


if __name__ == "__main__":
    if "--synthetic" in sys.argv:
        rng = np.random.default_rng(1)
        idx = pd.bdate_range("2019-01-01", "2026-12-11")
        data = {}
        for s in [x for v in UNIVERSE.values() for x in v]:
            r = rng.normal(0.0004, 0.02, len(idx))
            c = 50 * np.exp(np.cumsum(r))
            o = c * (1 + rng.normal(0, 0.004, len(idx)))
            h = np.maximum(o, c) * (1 + abs(rng.normal(0, 0.008, len(idx))))
            l = np.minimum(o, c) * (1 - abs(rng.normal(0, 0.008, len(idx))))
            data[s] = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c}, index=idx)
        s = run(data, "results_synthetic")
    else:
        s = run(download())
    print(json.dumps({"every_signal": s["every_signal"], "capped": s["capped_3_at_a_time"],
                      "missing": s["missing_data"]}, indent=1))
