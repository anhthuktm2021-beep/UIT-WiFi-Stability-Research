# Phân tích TV3 – Poisson, kiểm định phân phối mũ và Monte Carlo

Thư mục này chứa các script TV3. Chạy lệnh từ thư mục gốc của repository; dữ liệu đầu vào được đọc từ `data/processed/` và các kết quả được lưu trong các thư mục tương ứng dưới `results/`.

## Pipeline

1. `tv3_step18_exponential_gof_timestamp.py` – kiểm định phân phối mũ cho khoảng thời gian giữa các sự cố; kết quả tại `results/tv3_step18_exponential_gof_timestamp/`.
2. `tv3_step19_stratified_poisson_timestamp_v2.py` – phân tích Poisson phân tầng theo timestamp; kết quả tại `results/tv3_step19_stratified_poisson_timestamp_v2/`.
3. `tv3_step20_final_model_selection_timestamp_v2.py` – so sánh và chọn mô hình Poisson/NB2; kết quả tại `results/tv3_step20_final_model_selection/`.
4. `tv3_step21_report_visuals_timestamp_v2.py` – tạo bảng và hình cho báo cáo; kết quả tại `results/tv3_step21_report_visuals_timestamp_v2/`.
5. `tv3_step22_monte_carlo_30min_v3.py` – mô phỏng xác suất duy trì kết nối trong 30 phút; kết quả tại `results/tv3_step22_monte_carlo_30min_v3/`.
6. `tv3_step23_final_report_integration.py` – tổng hợp kết quả và kiểm tra tính nhất quán; kết quả tại `results/tv3_step23_final_report_integration/`.

Chạy theo thứ tự trên. Các bước 18–23 cần dữ liệu đã xử lý và một số kết quả trung gian của các bước phân tích trước đó trong `results/`.

```bash
pip install -r requirements.txt
python analysis/tv3_poisson/tv3_step18_exponential_gof_timestamp.py
python analysis/tv3_poisson/tv3_step19_stratified_poisson_timestamp_v2.py
python analysis/tv3_poisson/tv3_step20_final_model_selection_timestamp_v2.py
python analysis/tv3_poisson/tv3_step21_report_visuals_timestamp_v2.py
python analysis/tv3_poisson/tv3_step22_monte_carlo_30min_v3.py
python analysis/tv3_poisson/tv3_step23_final_report_integration.py
```

Báo cáo nghiên cứu chi tiết nằm tại `docs/Bao_cao_nghien_cuu_WiFi_TV3.md`.
