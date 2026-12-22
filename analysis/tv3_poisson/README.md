# Phân tích TV3 – Mô hình Poisson, Kiểm định phân phối mũ & Mô phỏng Monte Carlo

Thư mục này chứa các script phân tích của Thành viên 3 (`TV3`), đọc dữ liệu đã làm sạch từ `data/processed/` và xuất kết quả vào `results/`.

## Danh sách script

1. `tv3_step18_exponential_gof.py`: Kiểm định độ phù hợp phân phối mũ (Exponential GoF) cho khoảng thời gian giữa các sự cố mất kết nối (`inter-arrival times`), xuất vào `results/tv3_step18_exponential_gof/`.
2. `tv3_step19_stratified_poisson.py`: Phân tích quá trình Poisson phân tầng theo vị trí, môi trường, tòa nhà, khung giờ, mật độ người và thiết bị, xuất vào `results/tv3_step19_stratified_poisson/`.
3. `tv3_step20_final_model_selection.py`: Tổng hợp và lựa chọn mô hình cuối cùng (Poisson / Negative Binomial 2), xuất vào `results/tv3_step20_final_model_selection/`.
4. `tv3_step21_report_visuals.py`: Sinh biểu đồ và bảng tổng hợp cho báo cáo, xuất vào `results/tv3_step21_report_visuals/`.
5. `tv3_step22_monte_carlo_30min_v3.py`: Mô phỏng Monte Carlo phiên 30 phút không gián đoạn (kèm xác suất Markov chính xác và khoảng tin cậy Bootstrap), xuất vào `results/tv3_step22_monte_carlo_30min_v3/`.
6. `tv3_step23_final_report_integration.py`: Tích hợp bảng/biểu đồ tổng hợp cuối cùng, xuất vào `results/tv3_step23_final_report_integration/`.

## Cách chạy (từ thư mục gốc dự án)

```bash
pip install -r requirements.txt
python analysis/tv3_poisson/tv3_step18_exponential_gof.py
python analysis/tv3_poisson/tv3_step19_stratified_poisson.py
python analysis/tv3_poisson/tv3_step22_monte_carlo_30min_v3.py
```

*Lưu ý:* Các script `tv3_step20`, `tv3_step21` và `tv3_step23` sử dụng thêm một số kết quả trung gian từ các bước phân tích trước đó nếu có trong `results/`. Báo cáo chi tiết xem tại `docs/Bao_cao_nghien_cuu_WiFi_TV3.md`.
