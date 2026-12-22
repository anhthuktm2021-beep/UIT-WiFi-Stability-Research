# TỪ ĐIỂN DỮ LIỆU (DATA DICTIONARY)

Tài liệu mô tả cấu trúc, kiểu dữ liệu, ý nghĩa và các giá trị hợp lệ/rỗng của 5 tệp CSV đã xử lý trong thư mục `data/processed/`.

## Tổng quan các tệp

| Tệp | Số dòng | Số cột | Đơn vị quan sát (1 dòng) |
| :--- | :---: | :---: | :--- |
| `wifi_clean_all.csv` | 18.000 | 19 | 1 lần ping (Gateway hoặc Internet) tại 1 giây |
| `wifi_markov_internet.csv` | 9.000 | 21 | 1 tick ping `Internet` (`1.1.1.1`) kèm trạng thái trước đó |
| `wifi_poisson_5min.csv` | 30 | 19 | 1 phiên đo 5 phút (300 giây) trên đích `Internet` |
| `wifi_disconnect_events.csv` | 1.322 | 17 | 1 đợt (episode) mất kết nối liên tiếp trên đích `Internet` |
| `wifi_availability_summary.csv` | 30 | 10 | 1 phiên đo kèm tên khu vực và trạng thái thu thập |

---

## 1. Các cột dùng chung (metadata)

| Tên cột | Kiểu | Miền giá trị / Ví dụ | Mô tả |
| :--- | :--- | :--- | :--- |
| `session_id` | `string` | `L01_PUB_MOR` … `L15_PUB_AFT` (30 mã) | Định danh duy nhất của phiên đo |
| `date` | `string` | `2026-12-10`, `2026-12-12`, `2026-12-14` | Ngày thu thập (YYYY-MM-DD) |
| `time_slot` | `string` | `Morning`, `Afternoon` | Buổi đo trong ngày |
| `assigned_member` | `string` | `TV1`, `TV2`, `TV3` | Thành viên phụ trách phiên đo |
| `device_id` | `string` | 4 mã máy (`DESKTOP-H1F2PVQ`, `DESKTOP-66IT6JT`, `DESKTOP-51MN5OI`, `LAPTOP-3B56AKDL`) | Tên thiết bị thực hiện ping (không có trong `poisson`, `disconnect_events`, `availability_summary`) |
| `location_id` | `string` | `L01` – `L15` | Mã khu vực đo (xem `LOCATION_GUIDE.md`) |
| `building` | `string` | `A`, `B`, `C`, `E`, `Campus`, `Service` | Tòa nhà / phân khu khuôn viên |
| `floor` | `int` | `-1` (tầng hầm) đến `9` (`10` ở `L09` trong `availability_summary`) | Số tầng (`0` cho khu vực ngoài trời) |
| `environment` | `string` | `Indoor`, `Outdoor`, `Basement` | Loại môi trường vật lý |
| `crowd_level` | `string` | `Low`, `Medium`, `High` | Mức độ đông người lúc đo (không có trong `availability_summary`) |
| `ssid` | `string` | `UIT Public` | Tên mạng Wi-Fi đang kết nối |
| `both_slots_available` | `int` | `1` (toàn bộ 30 phiên) | Cờ xác nhận khu vực đo đủ cả 2 khung giờ sáng/chiều |

---

## 2. `wifi_clean_all.csv` (18.000 dòng × 19 cột)

Gồm các cột chung ở Mục 1 cộng thêm các cột đo ping:

| Tên cột | Kiểu | Null | Miền giá trị / Ý nghĩa |
| :--- | :--- | :---: | :--- |
| `timestamp` | `string` | 0 | Thời điểm ping (9.000 mốc thời gian, mỗi mốc có 1 dòng `Gateway` và 1 dòng `Internet`) |
| `target` | `string` | 0 | `Gateway` hoặc `Internet` |
| `target_ip` | `string` | 0 | `10.45.0.1` (`Gateway`) hoặc `1.1.1.1` (`Internet`) |
| `sequence` | `int` | 0 | Số thứ tự tick trong phiên (`1` đến `300`) |
| `latency_ms` | `float` | **4.403** | Độ trễ phản hồi (ms); `1,0` – `447,0` (median `28,0`). Rỗng đúng ở các dòng `packet_loss = 1` (`1.141` dòng Gateway + `3.262` dòng Internet) |
| `packet_loss` | `int` | 0 | `0` (nhận phản hồi), `1` (mất gói / timeout) |
| `status` | `string` | 0 | `Good` (`< 50 ms`), `Fair` (`50–100 ms`), `Weak` (`> 100 ms`), `Disconnected` (`packet_loss = 1`) |

---

## 3. `wifi_markov_internet.csv` (9.000 dòng × 21 cột)

Là tập con `target = Internet` (`1.1.1.1`) của `wifi_clean_all.csv`, bổ sung 2 cột phục vụ xích Markov (`latency_ms` có 3.262 giá trị rỗng, miền hợp lệ `26,0` – `405,0 ms`, median `54,0 ms`):

| Tên cột | Kiểu | Null | Ý nghĩa |
| :--- | :--- | :---: | :--- |
| `prev_status` | `string` | **31** | Trạng thái ở tick liền trước trong cùng phiên; rỗng ở dòng đầu tiên mỗi phiên và sau khoảng timestamp bất thường |
| `is_state_change` | `float` | **31** | `1,0` nếu `status != prev_status`, `0,0` nếu giữ nguyên; rỗng khi không có chuyển tiếp hợp lệ |

*(Lưu ý: Cặp `sequence 272 -> 273` của `L08_PUB_MOR` cách nhau 44,627 giây; `prev_status` và `is_state_change` không được gán qua khoảng này. Ma trận Markov chỉ tính chuyển tiếp có timestamp tăng dương và cách nhau tối đa 1,5 giây.)*

---

## 4. `wifi_poisson_5min.csv` (30 dòng × 19 cột)

Gồm các cột chung (trừ `device_id`) cộng thêm các chỉ số tổng hợp cấp phiên:

| Tên cột | Kiểu | Null | Miền giá trị / Ý nghĩa |
| :--- | :--- | :---: | :--- |
| `window_index` | `int` | 0 | Chỉ số cửa sổ thời gian (hiện toàn bộ là `1`) |
| `window_start_seq` | `int` | 0 | Tick bắt đầu cửa sổ (`1`) |
| `window_end_seq` | `int` | 0 | Tick kết thúc cửa sổ (`300`) |
| `valid_ticks` | `int` | 0 | Số tick hợp lệ trong cửa sổ (`300`) |
| `disconnect_events` | `int` | 0 | Số episode mất kết nối liên tiếp (`2` – `71`, median `48,5`) |
| `disconnect_seconds` | `int` | 0 | Tổng số giây (tick) `Disconnected` trong phiên (`33` – `299`, median `65,5`); luôn bằng tổng `duration_sec` trong `wifi_disconnect_events.csv` |
| `mean_latency_ms` | `float` | 0 | Trung bình `latency_ms` các tick `Internet` không mất gói (`39,71` – `222,78 ms`, median `67,45`) |
| `median_latency_ms` | `float` | 0 | Trung vị `latency_ms` các tick `Internet` không mất gói (`37,0` – `210,0 ms`, median `56,5`) |

---

## 5. `wifi_disconnect_events.csv` (1.322 dòng × 17 cột)

Gồm các cột chung (trừ `device_id`) cộng thêm 6 cột mô tả từng episode `Disconnected`:

| Tên cột | Kiểu | Null | Miền giá trị / Ý nghĩa |
| :--- | :--- | :---: | :--- |
| `window_index` | `int` | 0 | Chỉ số cửa sổ (`1`) |
| `start_seq` | `int` | 0 | `sequence` bắt đầu đợt mất kết nối (`1` – `300`) |
| `end_seq` | `int` | 0 | `sequence` kết thúc đợt mất kết nối (`1` – `300`) |
| `start_timestamp` | `string` | 0 | Timestamp của tick `start_seq` |
| `duration_sec` | `int` | 0 | Độ dài episode tính theo số tick liên tiếp (`1` – `242 s`, median `1 s`) |
| `inter_event_sec` | `float` | **30** | **Idle gap (end-to-start):** `start_seq_k - end_seq_(k-1)` (giây), đo thời gian kết nối không mất mạng giữa 2 episode (`2,0` – `42,0 s`, median `4,0 s`, mean `5,2887 s`). Rỗng ở 30 episode đầu tiên của mỗi phiên |

> **Lưu ý quan trọng về `inter_event_sec` vs `interarrival`:** Cột `inter_event_sec` trong CSV khớp **1.292/1.292** dòng với công thức **end-to-start** (`start_seq_k - end_seq_{k-1}`). Khi kiểm định phân phối mũ cho quá trình Poisson (Step 18, phần TV3), đại lượng **start-to-start interarrival** được tính lại bằng `start_seq_k - start_seq_{k-1}` (`min = 2 s`, `median = 5 s`, `max = 243 s`, `mean = 6,5596 s`). Hai cột này đo hai khoảng thời gian khác nhau, không thay thế lẫn nhau.

---

## 6. `wifi_availability_summary.csv` (30 dòng × 10 cột)

Bảng tóm tắt danh mục phiên và tên khu vực hiển thị: `session_id`, `location_id`, `location_name` (15 tên khu vực tiếng Việt không dấu), `building`, `floor`, `environment`, `time_slot`, `ssid`, `assigned_member`, `final_status` (`Collected` cho toàn bộ 30/30 phiên). *(Lưu ý: `L09` và `L15` đang lệch `building`/`floor` so với các CSV còn lại — xem `LOCATION_GUIDE.md`.)*