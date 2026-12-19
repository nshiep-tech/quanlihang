"""Khảo sát chiến lược 2 đường trung bình trên XAUUSD (GC=F) khung 1 giờ.
In-sample: 2026-01-02 -> 2026-08-31, Out-of-sample: 2026-09-01 -> hết dữ liệu.
Chạy: python survey_ma.py  -> ghi survey_results.csv
"""
import itertools
import os

import pandas as pd

from backtest import atr, load_ohlc, run_backtest

HERE = os.path.dirname(os.path.abspath(__file__))
SPLIT = pd.Timestamp("2026-09-01", tz="UTC")
CAPITAL, LOT_OZ, SPREAD = 10_000, 10, 0.30  # 0.1 lot cho tài khoản 10k

df = load_ohlc(os.path.join(HERE, "xauusd_gcf_1h_2026.csv"))
a = atr(df, 14)
ma = {"SMA": lambda n: df.close.rolling(n).mean(), "EMA": lambda n: df.close.ewm(span=n, adjust=False).mean()}
trend200 = df.close.ewm(span=200, adjust=False).mean()

PAIRS = [(f, s) for f, s in itertools.product([5, 9, 10, 12, 20, 21, 50], [20, 21, 26, 50, 100, 200]) if s > f * 1.5]
EXITS = {"dao_chieu": (None, None), "ATR_1.5/3": (1.5, 3.0), "ATR_2/4": (2.0, 4.0)}


def signal(kind, f, s, direction, filt):
    fast, slow = ma[kind](f), ma[kind](s)
    pos = (fast > slow).astype(int) - (fast < slow).astype(int)
    if filt:
        pos = pos.where(((pos > 0) & (df.close > trend200)) | ((pos < 0) & (df.close < trend200)), 0)
    if direction == "chi_mua":
        pos = pos.clip(lower=0)
    pos[slow.isna()] = 0
    return pos


rows = []
for kind, (f, s), direction, filt, (ex, (k_sl, k_tp)) in itertools.product(
        ma, PAIRS, ["mua_ban", "chi_mua"], [False, True], EXITS.items()):
    pos = signal(kind, f, s, direction, filt)
    sl = a * k_sl if k_sl else None
    tp = a * k_tp if k_tp else None
    row = {"ma": kind, "fast": f, "slow": s, "huong": direction, "loc_EMA200": filt, "thoat": ex}
    for tag, part in (("IS", df.index < SPLIT), ("OOS", df.index >= SPLIT), ("ALL", df.index == df.index)):
        d = df[part]
        r = run_backtest(d, pos[part], spread=SPREAD, lot_oz=LOT_OZ, initial_capital=CAPITAL,
                         sl=None if sl is None else sl[part], tp=None if tp is None else tp[part])
        st = r.stats
        row.update({f"{tag}_ret": st["Lợi nhuận (%)"], f"{tag}_dd": st["Max drawdown (%)"],
                    f"{tag}_n": st["Số lệnh"], f"{tag}_win": st["Tỷ lệ thắng (%)"],
                    f"{tag}_pf": st["Profit factor"], f"{tag}_sharpe": st["Sharpe (năm hóa, theo ngày)"]})
    rows.append(row)

res = pd.DataFrame(rows)
for t in ("IS", "OOS", "ALL"):
    res[f"{t}_calmar"] = (res[f"{t}_ret"] / res[f"{t}_dd"].abs().clip(lower=0.1)).round(2)
res.to_csv(os.path.join(HERE, "survey_results.csv"), index=False)
print(len(res), "cấu hình")
