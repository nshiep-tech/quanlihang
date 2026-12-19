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
