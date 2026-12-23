# Phân tích TV3 – Poisson, Exponential GoF và Monte Carlo

Thư mục này chứa các script phân tích chính thức của Thành viên 3 (`TV3`) trong đề tài nghiên cứu **“Mô hình hóa sự chập chờn của Wi-Fi bằng xích Markov và quá trình Poisson: trường hợp các khu vực tại trường”**.

Các script sử dụng dữ liệu đã làm sạch trong `data/processed/`, kết hợp với kết quả trung gian từ các bước phân tích trước đó trong `results/`, sau đó xuất kết quả vào các thư mục tương ứng trong `results/`.

## 1. Danh sách script cần tải lên GitHub

| STT | Tên file | Chức năng |
|---|---|---|
| 1 | `tv3_step18_exponential_gof.py` | Kiểm định mức độ phù hợp của phân phối mũ đối với khoảng thời gian giữa hai lần bắt đầu sự cố mất kết nối (*inter-arrival times*). Kết quả được lưu tại `results/tv3_step18_exponential_gof/`. |
| 2 | `tv3_step19_stratified_poisson_timestamp_v2.py` | Phân tích và kiểm định quá trình Poisson phân tầng dựa trên dấu thời gian thực tế. Xem xét số sự cố, thời gian quan sát và khoảng cách giữa các sự cố theo phiên đo, khung giờ và địa điểm; thực hiện các kiểm định thống kê liên quan. Đây là phiên bản timestamp v2 được sử dụng trong báo cáo cuối cùng. Kết quả được lưu tại `results/tv3_step19_stratified_poisson_timestamp_v2/`. |
| 3 | `tv3_step20_final_model_selection_timestamp_v2.py` | Tổng hợp và lựa chọn mô hình cuối cùng giữa Poisson và Negative Binomial 2 (NB2). Đánh giá mô hình bằng các chỉ số phù hợp, kiểm định độ phù hợp và kết quả kiểm định chéo theo địa điểm (Leave-One-Location-Out). Kết quả được lưu tại `results/tv3_step20_final_model_selection/`. |
| 4 | `tv3_step21_report_visuals_timestamp_v2_fixed.py` | Tạo các biểu đồ và bảng thống kê phục vụ báo cáo nghiên cứu từ dữ liệu và kết quả phân tích đã có. Phiên bản `fixed` sử dụng đúng kết quả Step 19 timestamp v2 và các thư mục kết quả chính thức. Kết quả được lưu tại `results/tv3_step21_report_visuals_timestamp_v2/`. |
| 5 | `tv3_step22_monte_carlo_30min_v3.py` | Mô phỏng Monte Carlo các phiên sử dụng Wi-Fi kéo dài 30 phút để ước lượng xác suất không xảy ra gián đoạn. Kết hợp mô phỏng với xác suất suy ra từ mô hình Markov và khoảng tin cậy Bootstrap để so sánh độ ổn định giữa các địa điểm. Kết quả được lưu tại `results/tv3_step22_monte_carlo_30min_v3/`. |
| 6 | `tv3_step23_final_report_integration.py` | Tích hợp kết quả từ các bước phân tích trước đó, tổng hợp bảng và biểu đồ cuối cùng, đồng thời kiểm tra tính đầy đủ và nhất quán của các tệp đầu vào phục vụ báo cáo TV3. Kết quả được lưu tại `results/tv3_step23_final_report_integration/`. |

## 2. Thứ tự thực hiện

Các script được thực hiện theo thứ tự:

1. `tv3_step18_exponential_gof.py`
2. `tv3_step19_stratified_poisson_timestamp_v2.py`
3. `tv3_step20_final_model_selection_timestamp_v2.py`
4. `tv3_step21_report_visuals_timestamp_v2_fixed.py`
5. `tv3_step22_monte_carlo_30min_v3.py`
6. `tv3_step23_final_report_integration.py`

## 3. Cách chạy

Thực hiện các lệnh từ thư mục gốc của dự án:

```bash
pip install -r requirements.txt

python analysis/tv3_poisson/tv3_step18_exponential_gof.py
python analysis/tv3_poisson/tv3_step19_stratified_poisson_timestamp_v2.py
python analysis/tv3_poisson/tv3_step20_final_model_selection_timestamp_v2.py
python analysis/tv3_poisson/tv3_step21_report_visuals_timestamp_v2_fixed.py
python analysis/tv3_poisson/tv3_step22_monte_carlo_30min_v3.py
python analysis/tv3_poisson/tv3_step23_final_report_integration.py
```

## 4. Lưu ý

- Các script cần dữ liệu đầu vào đã được xử lý trong `data/processed/` và một số kết quả trung gian trong `results/`. Vì vậy, cần chuẩn bị dữ liệu và chạy các bước theo đúng thứ tự.
- Các phiên bản có hậu tố `timestamp_v2`, `fixed` và `v3` là những phiên bản được chọn cho pipeline phân tích cuối cùng.
- Không đưa các script thử nghiệm, phiên bản cũ đã được thay thế, tệp sao lưu (`.bak`, `.before_utf8_repair`) hoặc tệp tạm vào danh sách script chính thức.
- Dữ liệu thô và dữ liệu đã xử lý không nằm trong danh sách script cần tải lên GitHub.
- Báo cáo nghiên cứu chi tiết được trình bày tại `docs/Bao_cao_nghien_cuu_WiFi_TV3.md`.
