"""Thử các cải tiến để tăng tỷ lệ thắng cho chiến lược 2 đường trung bình.
Mỗi biến thể chạy trên 5 cặp chu kỳ (15/50, 20/40, 20/50, 20/60, 25/50) để xem có bền không.
Chạy: python improve_winrate.py -> improve_results.csv
"""
import itertools
import os

import numpy as np
import pandas as pd

from backtest import atr, load_ohlc, run_backtest

HERE = os.path.dirname(os.path.abspath(__file__))
df = load_ohlc(os.path.join(HERE, "xauusd_gcf_1h_2026.csv"))
SPLIT = pd.Timestamp("2026-09-01", tz="UTC")
KW = dict(spread=0.30, lot_oz=10, initial_capital=10_000)
a = atr(df)
ema200 = df.close.ewm(span=200, adjust=False).mean()


def adx(df, n=14):
    up, dn = df.high.diff(), -df.low.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(), (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    atr_w = tr.ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr_w
    ndi = 100 * pd.Series(ndm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr_w
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return dx.ewm(alpha=1 / n, adjust=False).mean()


ADX = adx(df)
HOUR = df.index.hour


def signal(fast, slow, adx_min=None, session=False):
    f, s = df.close.rolling(fast).mean(), df.close.rolling(slow).mean()
    pos = ((f > s) & (df.close > ema200)).astype(int) - ((f < s) & (df.close < ema200)).astype(int)
    if adx_min:
        # chỉ MỞ lệnh mới khi ADX đủ mạnh; lệnh đang chạy vẫn giữ tới khi tín hiệu hết
        start = (pos != 0) & (pos != pos.shift())
        ok = ADX >= adx_min
        if session:
            ok &= (HOUR >= 7) & (HOUR < 20)
        pos = _gate(pos, start, ok)
    elif session:
        start = (pos != 0) & (pos != pos.shift())
        pos = _gate(pos, start, pd.Series((HOUR >= 7) & (HOUR < 20), index=df.index))
    pos[s.isna()] = 0
    return pos


def _gate(pos, start, ok):
    """Một chuỗi tín hiệu cùng chiều chỉ được vào nếu tại một nến nào đó trong chuỗi điều kiện ok đúng;
    vào từ nến đầu tiên thỏa điều kiện."""
    out = pos.copy() * 0
    run_id = (pos != pos.shift()).cumsum()
    okv = (ok & (pos != 0)).groupby(run_id).cummax()
    out[okv] = pos[okv]
    return out


VARIANTS = {
    "Gốc (SL2/TP4)":            dict(sl=2, tp=4),
    "TP/SL 1:1 (SL2/TP2)":      dict(sl=2, tp=2),
    "TP/SL 1,5:1 (SL2/TP3)":    dict(sl=2, tp=3),
    "SL rộng 3/TP 3":           dict(sl=3, tp=3),
    "Hòa vốn khi +1R":          dict(sl=2, tp=4, be_at=1.0),
    "Trailing 1,5R, không TP":  dict(sl=2, tp=None, trail=1.5),
    "Trailing 2R + TP4":        dict(sl=2, tp=4, trail=2.0),
    "Lọc ADX>=20":              dict(sl=2, tp=4, adx_min=20),
    "Lọc ADX>=25":              dict(sl=2, tp=4, adx_min=25),
    "Lọc phiên 7-20h UTC":      dict(sl=2, tp=4, session=True),
    "ADX>=20 + TP3 + hòa vốn":  dict(sl=2, tp=3, be_at=1.0, adx_min=20),
    "ADX>=20 + hòa vốn":        dict(sl=2, tp=4, be_at=1.0, adx_min=20),
}
PAIRS = [(20, 50), (15, 50), (20, 40), (20, 60), (25, 50)]

rows = []
for (name, v), (f, s) in itertools.product(VARIANTS.items(), PAIRS):
    pos = signal(f, s, v.get("adx_min"), v.get("session", False))
    row = {"bien_the": name, "cap": f"{f}/{s}"}
    for tag, part in (("ALL", df.index == df.index), ("IS", df.index < SPLIT), ("OOS", df.index >= SPLIT)):
        st = run_backtest(df[part], pos[part], sl=v["sl"] * a[part],
                          tp=None if v["tp"] is None else v["tp"] * a[part],
                          be_at=v.get("be_at"), trail=v.get("trail"), **KW).stats
        row.update({f"{tag}_ret": st["Lợi nhuận (%)"], f"{tag}_dd": st["Max drawdown (%)"], f"{tag}_n": st["Số lệnh"],
                    f"{tag}_win": st["Tỷ lệ thắng (%)"], f"{tag}_pf": st["Profit factor"]})
    rows.append(row)

res = pd.DataFrame(rows)
res.to_csv(os.path.join(HERE, "improve_results.csv"), index=False)
pd.set_option("display.width", 250)
print("=== Cặp 20/50 ===")
print(res[res.cap == "20/50"].set_index("bien_the")[["ALL_ret", "ALL_dd", "ALL_n", "ALL_win", "ALL_pf", "OOS_ret", "OOS_dd", "OOS_win", "OOS_pf"]].to_string())
print("\n=== Trung vị trên 5 cặp chu kỳ (độ bền) ===")
g = res.groupby("bien_the", sort=False)
print(pd.concat([g[["ALL_ret", "ALL_dd", "ALL_n", "ALL_win", "ALL_pf", "OOS_ret"]].median(),
                 g.ALL_dd.min().rename("DD_te_nhat"), g.ALL_ret.min().rename("lai_te_nhat")], axis=1).round(1).to_string())
