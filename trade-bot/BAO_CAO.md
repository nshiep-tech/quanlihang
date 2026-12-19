# Báo cáo backtest: SMA20/50 + EMA200 + SL 2×ATR / TP 4×ATR (vàng, khung 1 giờ, 2026)

Notebook: `kaggle_backtest_sma20_50.ipynb` (đã chạy sẵn, có kết quả). Vốn 10.000 USD, 0,1 lot (10 oz), spread 0,30 USD/oz.

![Đường vốn, drawdown, lãi lỗ theo tháng](bao_cao_sma20_50.png)

## Lời lỗ và số lệnh

| | Cả năm | In-sample 01–08 | Out-of-sample 09–12 |
|---|---|---|---|
| Lãi ròng | +13.635 USD (+136%) | +10.362 USD (+104%) | +3.914 USD (+39%) |
| Max drawdown | -14,2% | -14,2% | -10,1% |
| Số lệnh | 105 | 74 | 32 |
| Tỷ lệ thắng | 39% | 39% | 41% |
| Profit factor | 1,57 | 1,56 | 1,70 |
| Lãi TB lệnh thắng / lỗ TB lệnh thua | 920 / -376 USD | 994 / -410 USD | 733 / -295 USD |

- 41 lệnh thắng, 64 lệnh thua. Chuỗi thua dài nhất 5 lệnh, chuỗi thắng dài nhất 3 lệnh.
- Giữ lệnh trung bình 29 giờ. Lệnh lãi lớn nhất +3.822 USD, lệnh lỗ lớn nhất -1.028 USD.
- Lệnh bán: 55 lệnh, +11.856 USD (thắng 42%). Lệnh mua: 50 lệnh, +1.779 USD (thắng 36%).
- Đóng lệnh: 40 lệnh chạm TP (+37.671 USD), 50 lệnh chạm SL (-20.583 USD), 14 lệnh đóng do tín hiệu đảo (-3.335 USD).
- 9/12 tháng có lãi. Tháng 2 lãi 7.391 USD, chiếm khoảng 54% tổng lãi; bỏ tháng 2 thì cả năm còn +62%.

## Kiểm tra độ bền
- Spread 0,5 và 1,0 USD: lãi còn +134% và +129%, drawdown gần như không đổi. Chi phí giao dịch không phải vấn đề.
- Đổi nhẹ chu kỳ: SMA 25/50 +120% (DD -27%), 15/50 +57% (DD -35%), 20/60 +72% (DD -35%), 20/40 +77% (DD -62%).

## Đánh giá
**Điểm mạnh**
- Tỷ lệ thắng thấp (39%) nhưng lệnh thắng lớn gấp khoảng 2,4 lần lệnh thua, đúng kiểu chiến lược theo xu hướng.
- Giai đoạn kiểm tra 09–12 (không dùng khi chọn cấu hình) vẫn lãi, drawdown còn thấp hơn.
- Chịu được chi phí cao hơn.

**Điểm yếu và rủi ro**
- Kết quả nhạy với chu kỳ: chỉ đổi 50 thành 40 hoặc 60 là drawdown tăng lên -35% đến -62%. Con số -14% có phần may mắn, nên tính rủi ro thực tế khoảng -30%.
- Phần lớn lãi đến từ lệnh bán trong năm vàng giảm (khoảng 4.400 xuống 3.680). Gặp năm vàng tăng mạnh, kết quả có thể khác.
- Lãi tập trung vào tháng 2; các tháng đi ngang (03, 05, 07, 08, 10) hòa hoặc lỗ nhẹ.
- Chỉ có 1 năm dữ liệu, 105 lệnh: đủ để tham khảo, chưa đủ để kết luận chắc chắn.
- Dữ liệu là hợp đồng tương lai GC=F, không phải XAUUSD giao ngay của sàn CFD.

**Khuyến nghị:** chưa nên chạy tiền thật ngay. Nên (1) test thêm 2020–2025 để có nhiều năm và cả năm vàng tăng, (2) giảm khối lượng (ví dụ 0,05 lot cho 10.000 USD) nếu chạy thử, (3) chạy tài khoản demo 1–2 tháng để so với backtest.

## Cải tiến tỷ lệ thắng (`improve_winrate.py`, `sltp_grid.csv`)
Vì sao lệnh thua nhiều hơn lệnh thắng: cắt nhau 2 đường trung bình liên tục báo tín hiệu giả khi thị trường đi ngang, còn TP (4×ATR) xa gấp đôi SL (2×ATR) nên giá chạm SL dễ hơn. Điều này không sao nếu lệnh thắng đủ lớn (profit factor > 1). Nhưng chuỗi thua dài thì khó chịu về tâm lý.

Mỗi biến thể được thử trên 7 cặp chu kỳ (10/50, 15/50, 20/40, 20/50, 20/60, 20/100, 25/50) để tránh chọn cấu hình "may mắn". Bảng dưới là trung vị trên 7 cặp, cả năm 2026:

| Biến thể | Tỷ lệ thắng | Lãi | Max DD (trung vị) | DD xấu nhất | Chuỗi thua | Out-of-sample |
|---|---|---|---|---|---|---|
| Gốc SL2/TP4 | 38% | +72% | -35% | -62% | 7 | +27% |
| **SL3/TP3** | **52%** | **+98%** | **-28%** | **-45%** | **4** | +23% |
| SL2.5/TP3 | 49% | +89% | -29% | -47% | 5 | +32% |
| SL2/TP2 (1:1) | 53% | +72% | -38% | -42% | 4 | +21% |

Không đáng giữ (thử trên 5 cặp): lọc ADX ≥ 20/25, lọc phiên 7–20h UTC, dời SL về hòa vốn khi +1R, trailing stop. Các cách này hoặc làm giảm tỷ lệ thắng, hoặc làm drawdown tệ hơn, hoặc lỗ ở out-of-sample.

**Đề xuất:** đổi sang SL 3×ATR / TP 3×ATR. Tỷ lệ thắng tăng từ khoảng 39% lên khoảng 51%, và rủi ro khi lệch tham số giảm. Vì mỗi lệnh thua sẽ lớn hơn (SL xa hơn), nên tính khối lượng theo rủi ro, ví dụ mỗi lệnh chỉ mất tối đa 1% vốn.
