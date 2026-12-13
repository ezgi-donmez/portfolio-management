"""DS588 regime test, step 1: choose a rising-market window by a fixed rule.

Run on the laptop (needs internet and yfinance), from this folder:
    ..\.venv\Scripts\python find_window.py

Proxies (Yahoo Finance, weekly Friday closes):
    XU100.IS  BIST 100 index (TRY)      -> Turkish side
    SPY       S&P 500 ETF (USD)          -> US side
    USDTRY=X  TRY per USD

Rule (written before looking at the results):
    For every window of TEST_WEEKS weeks, compute both markets' return in USD.
    Score = the weaker of the two (min of BIST in USD, SPY in USD), so a window
    only scores high if BOTH markets rose, and the TRY depreciation is removed.
    Windows that overlap my 2026 study data (1 Apr to 27 Nov 2026) are excluded.
    The top non-overlapping windows are listed; the first one is the candidate.

Output: windows_ranked.csv (all windows) and the top list printed with the
TEFAS months to export (WARMUP_WEEKS before the window for the 12-week lookback).
"""
import pandas as pd

START, END = "2021-06-01", "2026-11-30"
TEST_WEEKS = [13, 26]          # 13 = same length as Phase 3, 26 = half a year
WARMUP_WEEKS = 13              # Phase 3 had about 13 weeks of data before the first decision
EXCLUDE = (pd.Timestamp("2026-04-01"), pd.Timestamp("2026-11-27"))
TOP = 5


def weekly_prices():
    import yfinance as yf
    px = yf.download(["XU100.IS", "SPY", "USDTRY=X"], start=START, end=END,
                     auto_adjust=True, progress=False)["Close"]
    w = px.resample("W-FRI").last().ffill().dropna()
    if len(w) < 60:
        raise SystemExit("Too little data from Yahoo; run again (rate limit?).")
    return w


def scan(w, n):
    bist, spy, fx = w["XU100.IS"], w["SPY"], w["USDTRY=X"]
    rows = []
    for i in range(len(w) - n):
        a, b = w.index[i], w.index[i + n]
        r_fx = fx.iloc[i + n] / fx.iloc[i] - 1
        r_bist_try = bist.iloc[i + n] / bist.iloc[i] - 1
        r_spy_usd = spy.iloc[i + n] / spy.iloc[i] - 1
        r_bist_usd = (1 + r_bist_try) / (1 + r_fx) - 1
        rows.append(dict(weeks=n, start=a, end=b,
                         bist_try=r_bist_try, bist_usd=r_bist_usd,
                         spy_usd=r_spy_usd, spy_try=(1 + r_spy_usd) * (1 + r_fx) - 1,
                         usdtry=r_fx, score=min(r_bist_usd, r_spy_usd)))
    return pd.DataFrame(rows)


def pick(df):
    chosen = []
    for _, r in df.sort_values("score", ascending=False).iterrows():
        if r.start <= EXCLUDE[1] and r.end >= EXCLUDE[0]:
            continue
        if any(r.start <= c.end and r.end >= c.start for c in chosen):
            continue
        chosen.append(r)
        if len(chosen) == TOP:
            break
    out = pd.DataFrame(chosen)
    data_from = (out.start - pd.Timedelta(weeks=WARMUP_WEEKS)).dt.to_period("M").dt.start_time
    out.insert(1, "data_from", data_from.dt.date)
    out["start"], out["end"] = out.start.dt.date, out.end.dt.date
    out["tefas_months"] = [len(pd.period_range(f, e, freq="M")) for f, e in zip(out.data_from, out.end)]
    return out


def main(w=None):
    w = weekly_prices() if w is None else w
    all_rows = pd.concat([scan(w, n) for n in TEST_WEEKS], ignore_index=True)
    all_rows.to_csv("windows_ranked.csv", index=False)
    pct = lambda x: f"{x:+.1%}"
    for n in TEST_WEEKS:
        top = pick(all_rows[all_rows.weeks == n])
        print(f"\n=== {n}-week windows, top {TOP} (score = weaker market's USD return) ===")
        print(top[["data_from", "start", "end", "bist_try", "bist_usd", "spy_usd", "usdtry", "score", "tefas_months"]]
              .to_string(index=False, formatters={c: pct for c in ["bist_try", "bist_usd", "spy_usd", "usdtry", "score"]}))
    print("\ndata_from..end = TEFAS months to export (borsa + menkul for each month) and the .env dates.")
    print("All windows: windows_ranked.csv")


if __name__ == "__main__":
    main()
