"""
Khung backtest đơn giản cho XAUUSD (hoặc bất kỳ chuỗi OHLC nào).

Cách dùng:
    import pandas as pd
    from backtest import load_ohlc, run_backtest, print_report

    df = load_ohlc("xauusd_2026.csv")

    def strategy(df):
        # Trả về Series vị thế cùng index với df: 1 = mua, -1 = bán, 0 = đứng ngoài.
        # Vị thế ở nến t được khớp ở giá mở cửa của nến t+1 (tránh nhìn trước tương lai).
        ...

    res = run_backtest(df, strategy(df), spread=0.30, commission=0.0, lot_oz=100)
    print_report(res)

Giả định mặc định:
  - Khớp lệnh tại giá Open của nến kế tiếp sau khi có tín hiệu.
  - Mỗi lần đổi vị thế mất phí spread (USD/oz) + commission (USD/lệnh/lot).
  - Khối lượng cố định `lot_oz` ounce (1 lot chuẩn = 100 oz).
  - Có hỗ trợ stop loss / take profit tính theo USD giá (sl, tp), kiểm tra bằng High/Low trong nến.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


def load_ohlc(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    cols = {c.lower(): c for c in df.columns}
    tcol = next(cols[c] for c in ("datetime", "date", "time", "timestamp") if c in cols)
    df[tcol] = pd.to_datetime(df[tcol], utc=True)
    df = df.rename(columns={tcol: "time"}).set_index("time").sort_index()
    df.columns = [c.lower() for c in df.columns]
    return df[["open", "high", "low", "close"] + [c for c in ("volume",) if c in df.columns]]


@dataclass
class Result:
    trades: pd.DataFrame
    equity: pd.Series
    stats: dict = field(default_factory=dict)


def run_backtest(df: pd.DataFrame, position: pd.Series, *, spread: float = 0.30,
                 commission: float = 0.0, lot_oz: float = 100, initial_capital: float = 10_000,
                 sl: float | pd.Series | None = None, tp: float | pd.Series | None = None,
                 be_at: float | None = None, trail: float | None = None) -> Result:
    """sl/tp: khoảng cách USD từ giá vào lệnh; có thể là số cố định hoặc Series (vd 2*ATR),
    khi là Series thì lấy giá trị của nến ngay trước nến vào lệnh.
    be_at: khi giá đi có lợi >= be_at x khoảng SL (R) thì dời SL về giá vào lệnh (hòa vốn).
    trail: trailing stop cách đỉnh/đáy có lợi nhất trail x R. Cả hai cập nhật ở cuối nến
    (áp dụng từ nến sau) nên không nhìn trước tương lai."""
    pos = position.reindex(df.index).fillna(0).clip(-1, 1).astype(int).shift(1).fillna(0).astype(int)
    o, h, l, c = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    idx = df.index

    def _arr(x):
        if x is None or np.isscalar(x):
            return None if x is None else np.full(len(df), float(x))
        return x.reindex(df.index).shift(1).to_numpy(dtype=float)
    sl_arr, tp_arr = _arr(sl), _arr(tp)
    trades, cur, equity = [], None, np.empty(len(df))
    realized = 0.0
    blocked = 0  # sau SL/TP: không vào lại cùng chiều cho tới khi tín hiệu đổi

    def close_trade(i, price, reason):
        nonlocal cur, realized
        pnl = (price - cur["entry"]) * cur["side"] * lot_oz - spread * lot_oz - commission
        realized += pnl
        trades.append({**cur, "exit_time": idx[i], "exit": price, "reason": reason, "pnl": pnl})
        cur = None

    for i in range(len(df)):
        want = pos.iloc[i]
        if blocked and want != blocked:
            blocked = 0
        if want == blocked:
            want = 0 if cur is None else cur["side"]
        if cur is not None and cur["side"] != want:
            close_trade(i, o[i], "signal")
        if cur is None and want != 0:
            cur = {"entry_time": idx[i], "side": want, "entry": o[i],
                   "sl_d": sl_arr[i] if sl_arr is not None else np.nan,
                   "tp_d": tp_arr[i] if tp_arr is not None else np.nan}
        if cur is not None and (sl_arr is not None or tp_arr is not None):
            s, e = cur["side"], cur["entry"]
            sl_px = cur.get("stop", e - s * cur["sl_d"] if cur["sl_d"] == cur["sl_d"] else None)
            tp_px = e + s * cur["tp_d"] if cur["tp_d"] == cur["tp_d"] else None
            hit_sl = sl_px is not None and (l[i] <= sl_px if s > 0 else h[i] >= sl_px)
            hit_tp = tp_px is not None and (h[i] >= tp_px if s > 0 else l[i] <= tp_px)
            if hit_sl or hit_tp:
                blocked = cur["side"]
            if hit_sl:  # bảo thủ: nếu cả SL và TP cùng chạm trong 1 nến thì tính SL
                close_trade(i, sl_px, "sl" if (sl_px - e) * s < 0 else "sl_hoa_von_hoac_trail")
            elif hit_tp:
                close_trade(i, tp_px, "tp")
            elif sl_px is not None and (be_at or trail):
                r = cur["sl_d"]
                cur["best"] = max(cur.get("best", e) * s, (h[i] if s > 0 else l[i]) * s) * s
                new = sl_px
                if be_at and (cur["best"] - e) * s >= be_at * r:
                    new = e if s > 0 and new < e or s < 0 and new > e else new
                if trail:
                    t_px = cur["best"] - s * trail * r
                    new = max(new, t_px) if s > 0 else min(new, t_px)
                cur["stop"] = new
        unreal = (c[i] - cur["entry"]) * cur["side"] * lot_oz if cur else 0.0
        equity[i] = initial_capital + realized + unreal
    if cur is not None:
        close_trade(len(df) - 1, c[-1], "end")
        equity[-1] = initial_capital + realized

    eq = pd.Series(equity, index=idx, name="equity")
    tr = pd.DataFrame(trades)
    return Result(tr, eq, compute_stats(tr, eq, initial_capital))


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    tr = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(),
                    (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def compute_stats(trades: pd.DataFrame, equity: pd.Series, initial_capital: float) -> dict:
    dd = equity / equity.cummax() - 1
    daily = equity.resample("1D").last().dropna().pct_change().dropna()
    n = len(trades)
    wins = trades[trades.pnl > 0] if n else trades
    losses = trades[trades.pnl <= 0] if n else trades
    gp, gl = (wins.pnl.sum() if n else 0.0), (-losses.pnl.sum() if n else 0.0)
    return {
        "Vốn ban đầu": initial_capital,
        "Vốn cuối": round(float(equity.iloc[-1]), 2),
        "Lợi nhuận (%)": round((equity.iloc[-1] / initial_capital - 1) * 100, 2),
        "Max drawdown (%)": round(float(dd.min()) * 100, 2),
        "Số lệnh": n,
        "Tỷ lệ thắng (%)": round(len(wins) / n * 100, 2) if n else 0.0,
        "Profit factor": round(gp / gl, 2) if gl > 0 else float("inf") if gp > 0 else 0.0,
        "Lãi TB / lệnh thắng": round(float(wins.pnl.mean()), 2) if len(wins) else 0.0,
        "Lỗ TB / lệnh thua": round(float(losses.pnl.mean()), 2) if len(losses) else 0.0,
        "Sharpe (năm hóa, theo ngày)": round(float(daily.mean() / daily.std() * np.sqrt(252)), 2)
        if len(daily) > 1 and daily.std() > 0 else 0.0,
    }


def print_report(res: Result) -> None:
    for k, v in res.stats.items():
        print(f"{k:<30}{v}")


if __name__ == "__main__":
    # Tự kiểm tra trên dữ liệu giả (KHÔNG phải chiến lược thật).
    rng = np.random.default_rng(0)
    t = pd.date_range("2026-01-01", periods=2000, freq="h", tz="UTC")
    close = 2600 + np.cumsum(rng.normal(0, 3, len(t)))
    df = pd.DataFrame({"open": np.r_[close[0], close[:-1]], "close": close}, index=t)
    df["high"] = df[["open", "close"]].max(axis=1) + 1
    df["low"] = df[["open", "close"]].min(axis=1) - 1
    dummy = pd.Series(np.sign(rng.normal(size=len(t))), index=t).rolling(24).mean().apply(np.sign).fillna(0)
    print_report(run_backtest(df, dummy, sl=15, tp=30))
