# HƯỚNG DẪN ĐỊA ĐIỂM ĐO (LOCATION GUIDE)

Danh sách 15 vị trí thu thập dữ liệu Wi-Fi (`UIT Public`) tại Trường Đại học Công nghệ Thông tin – ĐHQG TP.HCM, tổng hợp từ `wifi_availability_summary.csv`, `wifi_clean_all.csv` và `wifi_poisson_5min.csv`.

## 1. Bảng ánh xạ `L01` – `L15`

| Mã | Tên địa điểm (`location_name`) | Tòa / Tầng (`availability_summary`) | Tòa / Tầng (`clean` / `markov` / `poisson`) | Môi trường | TV | Thiết bị | Phiên Sáng (ngày, giờ, crowd) | Phiên Chiều (ngày, giờ, crowd) | TB episode/phiên | TB mất mạng (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- | :--- | :---: | :---: |
| `L01` | Phong hoc tang 2 toa B | B / 2 | B / 2 | Indoor | TV1 | `DESKTOP-66IT6JT` | 12-12 11:05 (Medium) | 12-12 15:30 (Low) | 55,0 | 21,8% |
| `L02` | Ghe da canh toa C | C / 0 | C / 0 | Outdoor | TV1 | `DESKTOP-66IT6JT` | 12-12 11:18 (Medium) | 12-12 15:14 (High) | 50,0 | 20,2% |
| `L03` | Toa B Tang 1 | B / 1 | B / 1 | Indoor | TV1 | `DESKTOP-66IT6JT` | 12-12 11:12 (High) | 12-12 15:41 (High) | 51,0 | 24,3% |
| `L04` | Toa B Tang 4 | B / 4 | B / 4 | Indoor | TV1 | `DESKTOP-66IT6JT` | 12-12 07:33 (Medium) | 12-12 15:36 (Medium) | 43,0 | 16,0% |
| `L05` | Toa B Tang 8 | B / 8 | B / 8 | Indoor | TV1 | `DESKTOP-66IT6JT` | 12-12 10:58 (Low) | 12-12 15:23 (Low) | 46,0 | 19,2% |
| `L06` | Toa C Tang 2 | C / 2 | C / 2 | Indoor | TV2 | `LAPTOP-3B56AKDL` | 12-14 09:53 (Low) | 12-14 15:35 (Low) | 55,5 | 28,0% |
| `L07` | Hoi truong A | A / 3 | A / 3 | Indoor | TV2 | `DESKTOP-H1F2PVQ` | 12-10 10:29 (Low) | 12-10 15:54 (Low) | 41,0 | 16,0% |
| `L08` | Thu vien A | A / 1 | A / 1 | Indoor | TV2 | `DESKTOP-H1F2PVQ` | 12-10 10:37 (High) | 12-10 15:46 (High) | 65,0 | 69,7% |
| `L09` | Toa E Tang 10 | **E / 10** | **E / 5** | Indoor | TV2 | `DESKTOP-51MN5OI` | 12-10 10:33 (Low) | 12-10 14:21 (Low) | 42,0 | 17,2% |
| `L10` | Toa E Tang 9 | E / 9 | E / 9 | Indoor | TV2 | `DESKTOP-51MN5OI` | 12-10 10:39 (Low) | 12-10 14:27 (Low) | 34,5 | 69,2% |
| `L11` | Duong di can tin | Service / 0 | Service / 0 | Outdoor | TV3 | `DESKTOP-H1F2PVQ` | 12-10 09:56 (Low) | 12-10 15:30 (Low) | 46,0 | 18,7% |
| `L12` | San truong UIT | Campus / 0 | Campus / 0 | Outdoor | TV3 | `DESKTOP-H1F2PVQ` | 12-10 10:46 (Low) | 12-10 16:01 (Low) | 46,0 | 36,2% |
| `L13` | Ham xe toa B | B / -1 | B / -1 | Basement | TV3 | `DESKTOP-H1F2PVQ` | 12-10 10:07 (Low) | 12-10 15:38 (Low) | 5,0 | 98,3% |
| `L14` | Toa B Tang 2 | B / 2 | B / 2 | Indoor | TV3 | `DESKTOP-H1F2PVQ` | 12-10 08:27 (Medium) | 12-10 14:57 (Medium) | 39,5 | 65,5% |
| `L15` | Toa C Tang 1 | **C / 1** | **E / 3** | Indoor | TV3 | `LAPTOP-3B56AKDL` | 12-14 10:05 (Low) | 12-14 15:24 (Low) | 41,5 | 23,5% |

## 2. Quy ước mã đặc biệt

- `building = Service`, `floor = 0` (`L11`): khu vực dịch vụ / đường đi căn tin ngoài trời.
- `building = Campus`, `floor = 0` (`L12`): không gian sân trường ngoài trời.
- `floor = -1`, `environment = Basement` (`L13`): tầng hầm để xe tòa B.

## 3. Các điểm cần xác minh & lưu ý khi diễn giải

- **Lệch metadata tại `L09` và `L15`:**
  - `L09`: tên là `Toa E Tang 10` (`E / 10` trong `wifi_availability_summary.csv`), nhưng `clean` / `markov` / `poisson` ghi `E / 5`.
  - `L15`: tên là `Toa C Tang 1` (`C / 1` trong `wifi_availability_summary.csv`), nhưng `clean` / `markov` / `poisson` ghi `E / 3`.
  - *Cần hỏi lại TV2/TV3 (và kiểm tra `config/locations.csv`) xem vị trí đo thật là tầng nào rồi sửa đồng bộ cả CSV lẫn bảng này.*
- **Phân biệt `L01` và `L14` (cùng `B / 2 / Indoor`):** Hai điểm độc lập, đo khác ngày, khác thiết bị và khác chất lượng sóng (`L01` TV1 đo ngày 12/12, mất mạng TB 21,8%; `L14` TV3 đo ngày 10/12, mất mạng TB 65,5%). *(Nên ghi thêm số phòng/góc hành lang cụ thể nếu còn nhớ vị trí đứng thực tế.)*
- **Các khu vực đặc thù cho mô hình Markov (TV3):**
  - `L13` (Hầm xe tòa B): mất kết nối 590/600 tick (98,3%), `0` quan sát ở trạng thái `Good`, nên hàng `Good` của ma trận Markov dùng hoàn toàn prior khi pooling.
  - `L10` (Tòa E tầng 9): không có quan sát ở trạng thái `Weak`, nên hàng `Weak` dùng hoàn toàn prior khi pooling.
  - `L08` (Thư viện A): phiên sáng có gap timestamp 44,627 giây giữa `sequence 272` và `273`.