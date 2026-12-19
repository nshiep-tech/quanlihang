"""Kiểm tra chất lượng file OHLC: python check_data.py xauusd.csv [YYYY-MM-DD]"""
import sys

import pandas as pd

from backtest import load_ohlc

df = load_ohlc(sys.argv[1])
start = sys.argv[2] if len(sys.argv) > 2 else "2026-01-01"
df = df[df.index >= pd.Timestamp(start, tz="UTC")]
step = df.index.to_series().diff().mode().iloc[0]
gaps = df.index.to_series().diff()
print(f"Số dòng: {len(df)}")
print(f"Từ {df.index.min()} đến {df.index.max()}")
print(f"Khung thời gian phổ biến: {step}")
print(f"Dòng trùng thời gian: {df.index.duplicated().sum()}")
print(f"Ô thiếu (NaN): {int(df.isna().sum().sum())}")
print(f"Nến lỗi (high<low hoặc open/close ngoài high-low): "
      f"{int(((df.high < df.low) | (df[['open','close']].max(axis=1) > df.high) | (df[['open','close']].min(axis=1) < df.low)).sum())}")
big = gaps[gaps > step * 3]
print(f"Khoảng trống lớn hơn 3 nến (gồm cuối tuần/lễ): {len(big)}")
print(big.sort_values(ascending=False).head(10).to_string())
