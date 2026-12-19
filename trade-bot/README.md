# Bot trade vàng (XAUUSD): dữ liệu và backtest

## Dữ liệu
- Nguồn: Yahoo Finance, mã `GC=F` (hợp đồng tương lai vàng COMEX, đi sát XAUUSD giao ngay, chênh vài chục USD/oz).
- `xauusd_gcf_1h_2026.csv`: khung 1 giờ, 5.539 nến, 2026-01-02 đến 2026-12-18 (giờ UTC).
- `xauusd_gcf_1d_2026.csv`: khung ngày, 243 nến.
- Không có dòng trùng, ô trống hay nến lỗi; khoảng trống chỉ rơi vào cuối tuần/ngày lễ (`python check_data.py <file>`).

## Khung backtest (`backtest.py`)
- Vào/ra lệnh ở giá mở cửa của nến kế tiếp (không nhìn trước tương lai).
- Có spread, phí, SL/TP (số cố định hoặc theo ATR). Nếu SL và TP cùng chạm trong một nến thì tính SL (bảo thủ).
- Thống kê: lợi nhuận, max drawdown, số lệnh, tỷ lệ thắng, profit factor, Sharpe.

## Khảo sát chiến lược 2 đường trung bình (`survey_ma.py`)
768 cấu hình: SMA/EMA, 32 cặp chu kỳ, mua-bán hoặc chỉ mua, có/không lọc EMA200, 3 kiểu thoát lệnh.
In-sample: 01-08/2026, out-of-sample: 09-12/2026. Vốn 10.000 USD, 0,1 lot (10 oz), spread 0,30 USD/oz.
Kết quả đầy đủ: `survey_results.csv`.

## Chiến lược đề xuất (`strategy_ma_cross.py`)
SMA20 cắt SMA50, chỉ đánh theo chiều EMA200, SL 2xATR(14), TP 4xATR(14), khung 1 giờ.

| Giai đoạn | Lợi nhuận | Max DD | Số lệnh | Tỷ lệ thắng | Profit factor |
|---|---|---|---|---|---|
| Cả năm 2026 | +136% | -14,2% | 105 | 39% | 1,57 |
| In-sample 01-08 | +104% | -14,2% | 74 | 39% | 1,56 |
| Out-of-sample 09-12 | +39% | -10,1% | 32 | 41% | 1,70 |

Lưu ý: kết quả quá khứ không đảm bảo tương lai; lãi tháng 2/2026 chiếm khoảng một nửa tổng lãi; chỉ có 1 năm dữ liệu.
