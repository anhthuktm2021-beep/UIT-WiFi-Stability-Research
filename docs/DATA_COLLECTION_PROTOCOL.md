# QUY TRÌNH THU THẬP DỮ LIỆU (DATA COLLECTION PROTOCOL)

**Đề tài:** Mô hình hóa sự chập chờn của Wi-Fi tại UIT bằng Xích Markov và Quá trình Poisson  
**Phạm vi dữ liệu hiện tại:** SSID `UIT Public` · 15 khu vực · 30 phiên đo · 18.000 bản ghi ping (9.000 cặp Gateway/Internet)  
**Cập nhật lần cuối:** 20/12/2026

## 1. Phạm vi và thiết kế lấy mẫu

- **Mạng đo (SSID):** `UIT Public` (toàn bộ 30/30 phiên hiện có; các khu vực đều ghi nhận `both_slots_available = 1`).
- **Số khu vực:** 15 vị trí trong khuôn viên UIT (`L01`–`L15`), bao gồm 11 khu vực `Indoor`, 3 khu vực `Outdoor` (`L02`, `L11`, `L12`) và 1 khu vực `Basement` (`L13`).
- **Số phiên đo mỗi khu vực:** 2 phiên tại 2 khung giờ (`Morning` và `Afternoon`), tổng cộng 30 phiên.
- **Thời lượng mỗi phiên:** 5 phút (300 tick liên tiếp theo nhịp mục tiêu 1 giây/tick; `valid_ticks = 300` ở toàn bộ 30 phiên).
- **Quy ước đặt mã phiên (`session_id`):** `<location_id>_PUB_<MOR|AFT>` (ví dụ: `L01_PUB_MOR`, `L01_PUB_AFT`).

## 2. Đích đo và cách ghi nhận

Mỗi tick ping đồng thời tới 2 đích để tách lỗi chặng nội bộ khỏi lỗi đường truyền ra ngoài:

| Đích (`target`) | Địa chỉ IP (`target_ip`) | Tổng bản ghi | Tỷ lệ mất gói thực tế | Vai trò phân tích |
| :--- | :--- | :---: | :---: | :--- |
| `Gateway` | `10.45.0.1` | 9.000 | 12,68% | Đánh giá kết nối thiết bị tới Access Point / cổng nội bộ (TV1 đối chiếu) |
| `Internet` | `1.1.1.1` | 9.000 | 36,24% | Nguồn chính cho xích Markov, quá trình Poisson/NB2 và mô phỏng 30 phút (TV3) |

*(Ghi chú: Bổ sung tham số `timeout`, kích thước gói và lệnh ping thực tế theo `scripts/wifi_collector.py`.)*

## 3. Lịch trình thu thập, phân công và thiết bị thực tế

### 3.1. Khung giờ thu thập thực tế

- **Buổi sáng (`Morning`):** 15 phiên, đo từ **07:33:52** đến **11:23:54**.
- **Buổi chiều (`Afternoon`):** 15 phiên, đo từ **14:21:35** đến **16:06:55**.

### 3.2. Phân bổ theo ngày và thành viên

| Ngày đo (`date`) | Số phiên | Phân bổ thành viên |
| :--- | :---: | :--- |
| `2026-12-10` | 16 | TV2 (8 phiên), TV3 (8 phiên) |
| `2026-12-12` | 10 | TV1 (10 phiên) |
| `2026-12-14` | 4 | TV2 (2 phiên), TV3 (2 phiên) |

### 3.3. Thiết bị đo (`device_id`)

| Thành viên | Thiết bị (`device_id`) | Số phiên |
| :--- | :--- | :---: |
| `TV1` | `DESKTOP-66IT6JT` | 10 |
| `TV2` | `DESKTOP-51MN5OI` (4), `DESKTOP-H1F2PVQ` (4), `LAPTOP-3B56AKDL` (2) | 10 |
| `TV3` | `DESKTOP-H1F2PVQ` (8), `LAPTOP-3B56AKDL` (2) | 10 |

## 4. Quy tắc gán nhãn trạng thái và ngữ cảnh

### 4.1. Phân loại trạng thái kết nối (`status`)

| Trạng thái | Điều kiện phân loại | Khoảng `latency_ms` thực tế (`Internet`) | Khoảng `latency_ms` thực tế (`Gateway`) |
| :--- | :--- | :---: | :---: |
| `Good` | `packet_loss = 0` và `latency_ms < 50 ms` | 26 – 49 ms | 1 – 49 ms |
| `Fair` | `packet_loss = 0` và `50 ≤ latency_ms ≤ 100 ms` | 50 – 100 ms | 50 – 100 ms |
| `Weak` | `packet_loss = 0` và `latency_ms > 100 ms` | 101 – 405 ms | 101 – 447 ms |
| `Disconnected` | `packet_loss = 1` (`latency_ms` để trống/`NaN`) | — | — |

### 4.2. Biến ngữ cảnh

- **`environment`:** `Indoor` (22 phiên), `Outdoor` (6 phiên), `Basement` (2 phiên).
- **`crowd_level`:** `Low` (19 phiên), `Medium` (6 phiên), `High` (5 phiên). *(Cần ghi rõ ngưỡng số lượng người để phân biệt Low/Medium/High theo quy ước thực địa của nhóm.)*

## 5. Nhật ký dữ liệu bất thường và quy tắc xử lý

- **Khoảng hở thời gian tại `L08_PUB_MOR`:** Giữa `sequence = 272` (`2026-12-10 10:42:02.260`, trạng thái `Disconnected`) và `sequence = 273` (`2026-12-10 10:42:46.887`, trạng thái `Weak`, `196 ms`), khoảng cách timestamp là **44,627 giây** (trong khi các bước bình thường có `min = 0,036 s`, `median = 1,000 s`, `max = 1,137 s`).
  - **Cách xử lý:** Giữ nguyên dữ liệu thô và `wifi_clean_all.csv`/`wifi_markov_internet.csv` (9.000 dòng); khi ước lượng ma trận chuyển trạng thái Markov bậc một, loại bước chuyển 272→273 để còn **8.969** chuyển tiếp hợp lệ trên tổng số 8.970 cặp liên tiếp.
- **Các phiên mất kết nối kéo dài (> 250/300 giây):** Ghi nhận 4 phiên vùng chết sóng gồm `L10_PUB_AFT` (299s, 2 episode), `L13_PUB_AFT` (299s, 2 episode), `L14_PUB_AFT` (293s, 8 episode) và `L13_PUB_MOR` (291s, 8 episode). Hai phiên `L10_PUB_AFT` và `L13_PUB_AFT` không đủ số sự kiện cho kiểm định uniformity có điều kiện cấp phiên.
- **Sai lệch metadata cần đối chiếu:** Vị trí `L09` và `L15` có sự khác nhau giữa `wifi_availability_summary.csv` và các bảng còn lại (chi tiết tại `LOCATION_GUIDE.md`).

## 6. Quy tắc đặt tên tệp và lưu trữ

- Dữ liệu gốc: `data/raw/` · Dữ liệu sau làm sạch: `data/processed/`
- Cấu hình thu thập: `config/collection_plan.csv`, `config/locations.csv`
- Script thu thập & tiền xử lý: `scripts/wifi_collector.py`, `scripts/data_cleaning.py`, `scripts/data_validator.py`
- Nếu mở rộng đo thêm SSID `UIT` trong tương lai: dùng định dạng mã phiên riêng (`<location_id>_UIT_<MOR|AFT>`), kiểm tra lại `target_ip` của Gateway (có thể khác `10.45.0.1`), và tách riêng phân tích theo cột `ssid` để không trộn hai mạng.