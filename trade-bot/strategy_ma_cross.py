"""Chiến lược đề xuất: cắt nhau 2 đường SMA 20/50 + lọc xu hướng EMA200 + SL 2xATR / TP 4xATR.

Luật (khung 1 giờ):
  - Mua khi SMA20 > SMA50 và giá đóng cửa > EMA200.
  - Bán khi SMA20 < SMA50 và giá đóng cửa < EMA200.
  - Ngoài 2 trường hợp trên: đứng ngoài (đóng lệnh đang có).
  - Mỗi lệnh có SL = 2 x ATR(14), TP = 4 x ATR(14), tính tại lúc vào lệnh.
  - Sau khi chạm SL/TP, chờ tín hiệu đổi chiều mới vào lại.
  - Vào/ra lệnh ở giá mở cửa của nến kế tiếp.
Chạy: python strategy_ma_cross.py
"""
import os

import pandas as pd

from backtest import atr, load_ohlc, print_report, run_backtest

HERE = os.path.dirname(os.path.abspath(__file__))


def ma_cross_signal(df, fast=20, slow=50, kind="SMA", trend=200):
    f = df.close.rolling(fast).mean() if kind == "SMA" else df.close.ewm(span=fast, adjust=False).mean()
    s = df.close.rolling(slow).mean() if kind == "SMA" else df.close.ewm(span=slow, adjust=False).mean()
    t = df.close.ewm(span=trend, adjust=False).mean()
    pos = ((f > s) & (df.close > t)).astype(int) - ((f < s) & (df.close < t)).astype(int)
    pos[s.isna()] = 0
    return pos


if __name__ == "__main__":
    df = load_ohlc(os.path.join(HERE, "xauusd_gcf_1h_2026.csv"))
    a = atr(df)
    pos = ma_cross_signal(df)
    split = pd.Timestamp("2026-09-01", tz="UTC")
    for name, part in (("Cả năm", df.index == df.index), ("In-sample (1-8/2026)", df.index < split),
                       ("Out-of-sample (9-12/2026)", df.index >= split)):
        print(f"\n=== {name} ===")
        r = run_backtest(df[part], pos[part], spread=0.30, lot_oz=10, initial_capital=10_000,
                         sl=2 * a[part], tp=4 * a[part])
        print_report(r)
        if name == "Cả năm":
            r.trades.to_csv(os.path.join(HERE, "trades_sma20_50.csv"), index=False)
            r.equity.to_csv(os.path.join(HERE, "equity_sma20_50.csv"))
            print("\nLãi/lỗ theo tháng (USD):")
            print(r.trades.groupby(pd.to_datetime(r.trades.exit_time).dt.strftime("%Y-%m")).pnl.sum().round(0).to_string())
            print("\nLý do đóng lệnh:", r.trades.reason.value_counts().to_dict())
    print("\n=== Độ nhạy theo spread (cả năm) ===")
    for sp in (0.3, 0.5, 1.0):
        st = run_backtest(df, pos, spread=sp, lot_oz=10, sl=2 * a, tp=4 * a).stats
        print(f"spread {sp}: lợi nhuận {st['Lợi nhuận (%)']}%, DD {st['Max drawdown (%)']}%, PF {st['Profit factor']}")
