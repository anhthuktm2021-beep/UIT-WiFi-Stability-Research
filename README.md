# UIT-WiFi-Stability-Research

**Đề tài:** Mô hình hóa sự chập chờn của Wi-Fi bằng Xích Markov và Quá trình Poisson: Trường hợp các khu vực tại Trường Đại học Công nghệ Thông tin – ĐHQG TP.HCM (UIT)  
**Môn học:** Thống kê và Xác suất chuyên sâu (DS101)

---

## 1. Giới thiệu và Mục tiêu nghiên cứu

Dự án thu thập dữ liệu độ trễ mạng (RTT) và sự cố mất phản hồi theo từng giây tại 15 vị trí thuộc khuôn viên UIT trên hai mạng Wi-Fi (`UIT` và `UIT Public`) để trả lời 4 câu hỏi nghiên cứu:
1. **Xích Markov rời rạc theo thời gian:** Khi mạng đang ở trạng thái tốt, xác suất giây tiếp theo duy trì trạng thái tốt là bao nhiêu? Về dài hạn (phân phối dừng), mạng duy trì trạng thái tốt trong bao nhiêu phần trăm thời gian?
2. **Quá trình Poisson:** Tốc độ xảy ra sự cố rớt mạng ($\lambda$) trong mỗi cửa sổ 5 phút là bao nhiêu? Các sự cố rớt mạng xảy ra ngẫu nhiên độc lập hay có xu hướng dồn cục theo thời gian?
3. **Mô phỏng Monte Carlo:** Xác suất tham gia một phiên họp/học trực tuyến kéo dài 30 phút mà không bị gián đoạn kết nối ở từng khu vực là bao nhiêu (kèm khoảng tin cậy Bootstrap)?
4. **So sánh không gian và hạ tầng:** Khu vực nào (tầng thấp, tầng cao, ngoài trời, hầm xe) và mạng nào (`UIT` hay `UIT Public`) ổn định nhất?

---

## 2. Cấu trúc thư mục dự án

```text
UIT-WiFi-Stability-Research/
├── config/
│   ├── locations.csv               # Danh sách 15 vị trí đo và người phụ trách
│   └── collection_plan.csv         # Kế hoạch chi tiết 90 phiên đo chuẩn hóa
├── scripts/
│   ├── wifi_collector.py           # Script chính thu thập dữ liệu Ping mỗi giây
│   ├── data_validator.py           # Script kiểm tra tính hợp lệ của file CSV thô
│   └── data_cleaning.py            # Script làm sạch và chuẩn hóa dữ liệu
├── data/
│   ├── raw/                        # Dữ liệu thô từng phiên (tự động tạo member_1, 2, 3)
│   ├── processed/                  # Dữ liệu sạch dùng cho Markov và Poisson
│   └── metadata/
│       └── session_log.csv         # Nhật ký tổng hợp toàn bộ các phiên đã đo
├── docs/
│   └── DATA_COLLECTION_PROTOCOL.md # Tài liệu quy chuẩn thu thập dữ liệu
├── analysis/                       # Code phân tích thống kê, Markov, Poisson, Monte Carlo
├── results/                        # Biểu đồ và bảng kết quả xuất ra
├── .gitignore                      # Cấu hình chặn đẩy file dữ liệu thô nặng lên GitHub
├── requirements.txt                # Danh sách thư viện Python cho phần phân tích
└── README.md                       # Tài liệu hướng dẫn sử dụng (file này)
```

---

## 3. Hướng dẫn tải code và cập nhật từ GitHub

### 3.1. Yêu cầu môi trường
* **Hệ điều hành:** Windows 10 hoặc Windows 11 (script sử dụng lệnh `netsh`, `route` và `ping` chuẩn của Windows).
* **Python:** Phiên bản 3.10 trở lên. Script thu thập dữ liệu (`wifi_collector.py`) chỉ dùng thư viện chuẩn có sẵn của Python, **không cần cài đặt thêm thư viện ngoài** để bắt đầu đo.
* **Git:** Đã cài đặt Git trên máy tính.

### 3.2. Dành cho Thành viên 2 và Thành viên 3 tải dự án lần đầu (`git clone`)
1. Mở **Visual Studio Code** (hoặc mở **Command Prompt / PowerShell**).
2. Nhấn tổ hợp phím `` Ctrl + ` `` (hoặc chọn menu **Terminal -> New Terminal**) để mở cửa sổ dòng lệnh.
3. Di chuyển đến ổ đĩa muốn lưu dự án (ví dụ ổ `D:`) và chạy lệnh sao chép repository về máy:
   ```bash
   cd /d D:\
   git clone [https://github.com/anhthuktm2021-beep/UIT-WiFi-Stability-Research.git](https://github.com/anhthuktm2021-beep/UIT-WiFi-Stability-Research.git)
   ```
4. Di chuyển vào bên trong thư mục dự án vừa tải về:
   ```bash
   cd UIT-WiFi-Stability-Research
   ```
5. Mở thư mục này trên VS Code bằng lệnh:
   ```bash
   code .
   ```

### 3.3. Cập nhật phiên bản code mới nhất trước khi đi đo (`git pull`)
Mỗi khi Thành viên 1 cập nhật script hoặc file cấu hình mới trên GitHub, cả nhóm cần đồng bộ về máy trước khi chạy đo bằng hai lệnh sau trong Terminal của VS Code:
```bash
git status
git pull origin main
```
*Lưu ý:* Nếu máy báo xung đột do bạn có chỉnh sửa nháp file nào đó trong thư mục code, chạy `git checkout -- .` rồi chạy lại `git pull origin main`.

---

## 4. Phân công 15 địa điểm và Định mức thu thập dữ liệu

## 4. Phân công 15 địa điểm và Định mức thu thập dữ liệu

### 4.1. Phân công thành viên và Danh sách 15 vị trí khảo sát
* **TV1 – Thư:** Phụ trách Dữ liệu, tiền xử lý, thống kê mô tả và đo 5 vị trí (`L01` – `L05`).
* **TV2 – Vy:** Phụ trách Mô hình Xích Markov và đo 5 vị trí (`L06` – `L10`).
* **TV3 – Châu:** Phụ trách Mô hình Poisson, Monte Carlo và đo 5 vị trí (`L11` – `L15`).

| Mã vị trí | Tên khu vực | Tòa / Vị trí cụ thể | Môi trường | Phụ trách |
| :--- | :--- | :--- | :--- | :--- |
| **L01** | Tòa E Tầng 1 | Hành lang tầng 1 tòa E | Indoor | **TV1 (Thư)** |
| **L02** | Hội trường E | Hội trường tầng 12 tòa E | Indoor | **TV1 (Thư)** |
| **L03** | Tòa B Tầng 1 | Sảnh tầng 1 tòa B | Indoor | **TV1 (Thư)** |
| **L04** | Tòa B Tầng 4 | Hành lang tầng 4 tòa B | Indoor | **TV1 (Thư)** |
| **L05** | Tòa B Tầng 8 | Hành lang tầng 8 tòa B | Indoor | **TV1 (Thư)** |
| **L06** | Tòa C Tầng 2 | Hành lang khu học tập tầng 2 tòa C | Indoor | **TV2 (Vy)** |
| **L07** | Hội trường A | Hội trường tầng 3 tòa A | Indoor | **TV2 (Vy)** |
| **L08** | Thư viện A | Khu tự học thư viện tòa A | Indoor | **TV2 (Vy)** |
| **L09** | Tòa E Tầng 5 | Hành lang tầng 5 tòa E | Indoor | **TV2 (Vy)** |
| **L10** | Tòa E Tầng 9 | Hành lang tầng 9 tòa E | Indoor | **TV2 (Vy)** |
| **L11** | Đường đi căn tin | Đường đi tới Nhà phục vụ sinh viên (căn tin) | Outdoor | **TV3 (Châu)** |
| **L12** | Sân trường UIT | Trước chữ *Welcome to UIT* | Outdoor | **TV3 (Châu)** |
| **L13** | Hầm xe tòa B | Khu vực trung tâm hầm xe tòa B | Basement | **TV3 (Châu)** |
| **L14** | Tòa B Tầng 2 | Hành lang tầng 2 tòa B | Indoor | **TV3 (Châu)** |
| **L15** | Tòa E Tầng 3 | Hành lang tầng 3 tòa E | Indoor | **TV3 (Châu)** |

### 4.2. Định mức phiên đo cho mỗi vị trí
Tại mỗi địa điểm, thành viên phụ trách đo đủ **6 phiên** (mỗi phiên kéo dài **15 phút = 900 giây**):
* **3 khung giờ:**
  * `MOR` (Morning): `08:00 – 10:00`
  * `NOON` (Noon): `11:00 – 13:00`
  * `AFT` (Afternoon): `15:00 – 17:00`
* **2 mạng Wi-Fi cho mỗi khung giờ:**
  * `UIT` (mạng đăng nhập tài khoản sinh viên UIT)
  * `UIT Public` (mạng công cộng không mật khẩu của UIT)
* **Tổng khối lượng:** Mỗi thành viên thực hiện **30 phiên** (tổng toàn nhóm = **90 phiên**). Toàn bộ mã phiên đã được định nghĩa sẵn trong file `config/collection_plan.csv`.

---

## 5. Quy trình chạy script thu thập dữ liệu

### 5.1. Checklist bắt buộc trước khi bấm chạy
1. **Giữ cố định vị trí:** Ngồi/đặt laptop tại cùng một vị trí đại diện của khu vực trong suốt 15 phút, không vừa đi vừa đo.
2. **Kiểm tra nguồn điện:** Cắm sạc hoặc tắt chế độ tiết kiệm pin (Battery Saver) để Windows không tự giảm công suất card Wi-Fi.
3. **Tắt tác vụ gây nhiễu:** Tắt VPN (Warp 1.1.1.1, NordVPN...), không tải file lớn, không xem video 4K hay cập nhật Windows trong lúc đang đo.
4. **Kết nối đúng mạng:** Kết nối laptop vào đúng Wi-Fi **`UIT`** hoặc **`UIT Public`** tương ứng với mã phiên sắp chạy (nếu dùng mạng `UIT`, phải đăng nhập thành công tài khoản sinh viên trước khi chạy script).

### 5.2. Bước 1: Chạy thử nghiệm 30 giây (`--test`) để kiểm tra máy
Trước khi đo chính thức lần đầu trên laptop cá nhân, chạy lệnh thử 30 giây với cờ `--test` (dữ liệu test sẽ lưu riêng vào thư mục `data/test/` để dễ xóa):
```bash
python scripts/wifi_collector.py --session L01_UIT_MOR --crowd Medium --duration 30 --test
```
Kiểm tra màn hình Terminal:
* Dòng `WIFI THUC TE` hiển thị đúng tên mạng đang kết nối.
* Cứ mỗi 30 giây (hoặc giây đầu/cuối) màn hình in ra độ trễ đo được.
* Chạy xong, xóa thư mục `data/test/` trong VS Code trước khi bắt đầu đo thật.

### 5.3. Bước 2: Chạy thu thập dữ liệu chính thức (15 phút = 900 giây)

**Cú pháp lệnh chuẩn:**
```bash
python scripts/wifi_collector.py --session <MA_PHIEN> --crowd <MAT_DO> --note "<GHI_CHU>"
```

**Giải thích các tham số:**
* `--session`: Mã phiên lấy chính xác từ cột `session_id` trong `config/collection_plan.csv` (ví dụ: `L01_UIT_MOR`, `L08_PUB_NOON`, `L13_UIT_AFT`).
* `--crowd`: Mức độ đông người quan sát thực tế tại vị trí đo, chỉ nhận 1 trong 3 giá trị:
  * `Low`: Vắng người (dưới 10 người xung quanh).
  * `Medium`: Mật độ vừa phải (10 – 30 người).
  * `High`: Đông đúc (trên 30 người, giờ tan tầm hoặc đang có sự kiện).
* `--note`: *(Tùy chọn)* Ghi chú ngắn không dấu về tình trạng thực tế (ví dụ: `"Ngoi gan cuc phat wifi"`, `"Dang co lop hoc ben canh"`).
* `--duration`: Mặc định là `900` (15 phút), **không cần nhập** khi đo chính thức.

**Ví dụ lệnh chạy thực tế cho từng thành viên:**
* **Thành viên 1** đo tại Tòa E Tầng 1 (`L01`), mạng `UIT`, buổi sáng, vắng người:
  ```bash
  python scripts/wifi_collector.py --session L01_UIT_MOR --crowd Low --note "Hanh lang tang 1 toa E"
  ```
* **Thành viên 2** đo tại Thư viện A (`L08`), mạng `UIT Public`, buổi trưa, đông người:
  ```bash
  python scripts/wifi_collector.py --session L08_PUB_NOON --crowd High --note "Khu tu hoc giua thu vien"
  ```
* **Thành viên 3** đo tại Hầm xe tòa B (`L13`), mạng `UIT`, buổi chiều, ít người:
  ```bash
  python scripts/wifi_collector.py --session L13_UIT_AFT --crowd Low --note "Trung tam ham B"
  ```

*Mẹo thao tác nhanh:* Bạn có thể chạy lệnh mà không cần truyền tham số (`python scripts/wifi_collector.py`), chương trình sẽ tự hiện menu nhắc bạn nhập mã phiên và chọn mật độ người từ bàn phím.

### 5.4. Quy tắc xử lý khi không bắt được 1 mạng hoặc cả 2 mạng
Tuyệt đối **không chạy đo 15 phút khi laptop chưa kết nối được vào mạng mục tiêu**. Script `wifi_collector.py` sẽ tự động kiểm tra sóng và bắn thử 3 gói tin trước khi đo:

1. **Chỉ bắt được `UIT Public`, không vào được mạng `UIT` (lỗi xác thực 802.1X hoặc không hiện sóng):**
   * Thử bấm **Forget** (Quên mạng) `UIT` trên Windows và đăng nhập lại tài khoản sinh viên tối đa 2 lần.
   * Nếu vẫn không kết nối được: Chạy lệnh đo phiên `..._UIT_...` như bình thường; khi script báo lệch mạng hoặc không có Internet, chọn phím **`1`** để hệ thống tự động đánh dấu phiên đó là **`Unavailable`** trong `config/collection_plan.csv`, sau đó chuyển sang đo mạng `UIT Public`.
2. **Cả 2 mạng đều không kết nối được (vùng chết sóng ở hầm xe B hoặc góc khuất):**
   * Di chuyển laptop trong bán kính **5–10 mét** ra gần hành lang trung tâm, sảnh thang máy hoặc phía dưới cục phát Wi-Fi (Access Point) sao cho cường độ sóng (`Signal`) đạt từ **40%** trở lên rồi tiến hành đo.
   * Nếu toàn bộ khu vực đó đều mất sóng hoàn toàn, nhóm thống nhất đổi sang tầng/vị trí khác có sóng yếu–trung bình và cập nhật lại `config/locations.csv`.
3. **Đang đo giữa chừng thì bị rớt mạng:**
   * Giữ nguyên laptop và để script chạy đủ 900 giây. Các lần mất kết nối và tự kết nối lại giữa phiên là dữ liệu hợp lệ của đề tài.
---

## 6. Lưu trữ và Bàn giao dữ liệu qua Google Drive

1. **Vị trí file tự động lưu trên máy cá nhân sau mỗi phiên:**
   * **File dữ liệu từng giây:**
     * **Thư (`TV1`):** `data/raw/member_1/<MA_PHIEN>_<NGAY_GIO>.csv`
     * **Vy (`TV2`):** `data/raw/member_2/<MA_PHIEN>_<NGAY_GIO>.csv`
     * **Châu (`TV3`):** `data/raw/member_3/<MA_PHIEN>_<NGAY_GIO>.csv`
   * **File nhật ký phiên đo:** Tự động ghi thêm 1 dòng tóm tắt vào `data/metadata/session_log.csv`.
2. **Quy tắc bảo toàn dữ liệu:**
   * Tuyệt đối **không mở file CSV thô bằng Excel rồi bấm Save** (Excel tự đổi định dạng cột `timestamp` làm hỏng dữ liệu thời gian). Chỉ xem file bằng VS Code hoặc Notepad.
   * Mỗi file đo đủ 15 phút sẽ có **1.801 dòng** (1 dòng tiêu đề + 900 giây $\times$ 2 đích đo).
3. **Cách tải dữ liệu lên Google Drive chung của nhóm:**
   * Link Google Drive lưu trữ dữ liệu: `<DÁN_LINK_GOOGLE_DRIVE_CỦA_NHÓM_VÀO_ĐÂY>`
   * Cuối mỗi ngày đo, các thành viên tải toàn bộ file trong thư mục `member_X` và file `data/metadata/session_log.csv` vào đúng thư mục cá nhân trên Drive:
     * **Thư (`TV1`):** Tải lên thư mục **`Thư_data`**
     * **Vy (`TV2`):** Tải lên thư mục **`Vy_Data`**
     * **Châu (`TV3`):** Tải lên thư mục **`Châu_data`**

---

## 7. Từ điển dữ liệu và Quy ước mô hình hóa

### 7.1. Ý nghĩa các cột trong file CSV thô
| Tên cột | Mô tả | Ví dụ |
| :--- | :--- | :--- |
| `timestamp` | Thời điểm gửi gói tin (chính xác đến mili-giây) | `2026-12-09 10:25:57.360` |
| `session_id` | Mã phiên đo chuẩn hóa | `L08_PUB_MOR` |
| `device_id` | Tên máy tính thực hiện đo (dùng kiểm soát sai số thiết bị) | `DESKTOP-66IT6JT` |
| `location_id` | Mã địa điểm (`L01` – `L15`) | `L08` |
| `crowd_level` | Mật độ người tại thời điểm đo (`Low`, `Medium`, `High`) | `Medium` |
| `planned_ssid` / `detected_ssid` | Tên mạng theo kế hoạch và tên mạng thực tế laptop đang kết nối | `UIT Public` |
| `target` | Đích kiểm tra (`Gateway` hoặc `Internet`) | `Internet` |
| `sequence` | Số thứ tự giây trong phiên (`1` đến `900`) | `26` |
| `latency_ms` | Độ trễ phản hồi tính bằng mili-giây (để trống nếu Timeout) | `57.0` |
| `packet_loss` | Cờ mất gói (`0`: nhận phản hồi, `1`: Timeout) | `0` |
| `status` | Trạng thái mạng phân loại tự động | `Fair` |

### 7.2. Quy định phân loại trạng thái (Xích Markov)
* `Good`: `latency_ms < 50 ms`
* `Fair`: `50 ms <= latency_ms <= 100 ms`
* `Weak`: `latency_ms > 100 ms`
* `Disconnected`: Không nhận được phản hồi (`packet_loss == 1`)

### 7.3. Quy định đếm sự cố mất kết nối (Quá trình Poisson)
* Một chuỗi nhiều giây `Disconnected` liên tiếp (ví dụ từ giây thứ 10 đến giây thứ 13 đều Timeout) được tính là **1 sự kiện mất kết nối duy nhất**, không đếm thành 4 lần riêng lẻ.

### 7.4. Lưu ý kỹ thuật quan trọng (Dành cho TV2 và TV3)
* **Bắt buộc lọc `target == "Internet"` (`1.1.1.1`) khi chạy mô hình:** Qua kiểm thử thực tế tại UIT, địa chỉ `Gateway` nội bộ (`10.45.0.1`) có cơ chế giới hạn tốc độ phản hồi ICMP (ICMP rate-limiting) nên thường xuyên báo Timeout ngay cả khi mạng vẫn truy cập Internet bình thường. Do đó, chuỗi `Internet` (`1.1.1.1`) phản ánh chính xác trải nghiệm kết nối thực tế của người dùng và phải được dùng làm biến đầu vào chính cho cả Xích Markov lẫn Quá trình Poisson.

### 7.5. Xử lý dữ liệu đối với các phiên `Unavailable`
* Các phiên đánh dấu `Unavailable` không bị tính là đo thiếu tiến độ, mà được tổng hợp thành chỉ số **Tỷ lệ khả dụng vùng phủ (Availability Rate)** của mạng `UIT` so với `UIT Public` tại UIT.
* Khi chạy kiểm định so sánh chất lượng giữa hai mạng, Vy (`TV2`) và Châu (`TV3`) lọc điều kiện `both_ssids_available == 1` trong các file ở `data/processed/` để chỉ đối chiếu trên tập các địa điểm và khung giờ bắt được đồng thời cả hai mạng.
---

## 8. Xử lý sự cố thường gặp

* **Cảnh báo `[CANH BAO] Wi-Fi dang ket noi khac voi ke hoach`:**
  * Kiểm tra góc phải thanh Taskbar xem laptop đang bắt đúng mạng `UIT` hay `UIT Public` chưa. Gõ `n` để hủy, chuyển đúng Wi-Fi rồi chạy lại lệnh.
* **Lỗi `'python' is not recognized as an internal or external command`:**
  * Thử thay chữ `python` bằng `py` trong câu lệnh (ví dụ: `py scripts/wifi_collector.py --session L01_UIT_MOR --crowd Low`).
* **Đang đo giữa chừng bị sập nguồn hoặc lỡ đóng Terminal:**
  * Dữ liệu các giây trước đó đã được lưu an toàn trong file CSV. Bạn kiểm tra số dòng trong file: nếu chưa đủ 10 phút (dưới 1.200 dòng), hãy xóa file đo dở đó và đo lại phiên mới để đảm bảo tính đồng nhất 15 phút/phiên.