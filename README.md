# UIT-WiFi-Stability-Research

**Đề tài:** Mô hình hóa sự chập chờn của Wi-Fi bằng Xích Markov và Quá trình Poisson: Trường hợp các khu vực tại Trường Đại học Công nghệ Thông tin – ĐHQG TP.HCM (UIT)  
**Môn học:** Thống kê và Xác suất chuyên sâu (DS101)

---

## 1. Giới thiệu và Mục tiêu nghiên cứu

Dự án thu thập dữ liệu độ trễ mạng (RTT) và sự cố mất phản hồi theo từng giây tại 15 vị trí thuộc khuôn viên UIT trên mạng Wi-Fi **`UIT Public`** để trả lời 4 câu hỏi nghiên cứu:
1. **Xích Markov rời rạc theo thời gian:** Khi mạng đang ở trạng thái tốt, xác suất giây tiếp theo duy trì trạng thái tốt là bao nhiêu? Về dài hạn (phân phối dừng), mạng duy trì trạng thái tốt trong bao nhiêu phần trăm thời gian?
2. **Quá trình Poisson:** Tốc độ xảy ra sự cố rớt mạng ($\lambda$) trong mỗi cửa sổ 5 phút là bao nhiêu? Các sự cố rớt mạng xảy ra ngẫu nhiên độc lập hay có xu hướng dồn cục theo thời gian?
3. **Mô phỏng Monte Carlo:** Xác suất tham gia một phiên họp/học trực tuyến kéo dài 30 phút mà không bị gián đoạn kết nối ở từng khu vực là bao nhiêu (kèm khoảng tin cậy Bootstrap)?
4. **So sánh không gian và khung giờ:** Khu vực nào (trong phòng học, hành lang các tầng, ngoài trời, hầm xe) và khung giờ nào (Sáng so với Chiều) ổn định nhất?

---

## 2. Cấu trúc thư mục dự án

```text
UIT-WiFi-Stability-Research/
├── config/
│   ├── locations.csv               # Danh sách 15 vị trí đo và người phụ trách
│   └── collection_plan.csv         # Kế hoạch chi tiết 30 phiên đo chuẩn hóa
├── scripts/
│   ├── wifi_collector.py           # Script chính thu thập dữ liệu Ping mỗi giây (5 phút/phiên)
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

### 3.2. Dành cho Vy (`TV2`) và Châu (`TV3`) tải dự án lần đầu (`git clone`)
1. Mở **Visual Studio Code** (hoặc mở **Command Prompt / PowerShell**).
2. Nhấn tổ hợp phím `` Ctrl + ` `` (hoặc chọn menu **Terminal -> New Terminal**) để mở cửa sổ dòng lệnh.
3. Di chuyển đến ổ đĩa muốn lưu dự án (ví dụ ổ `D:`) và chạy lệnh sao chép repository về máy:
   ```bash
   cd /d D:\
   git clone https://github.com/anhthuktm2021-beep/UIT-WiFi-Stability-Research.git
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
Mỗi khi Thư (`TV1`) cập nhật script hoặc file cấu hình mới trên GitHub, cả nhóm đồng bộ về máy trước khi chạy đo bằng hai lệnh sau trong Terminal của VS Code:
```bash
git status
git pull origin main
```
*Lưu ý:* Nếu máy báo xung đột do bạn có chỉnh sửa nháp file nào đó trong thư mục code, chạy `git checkout -- .` rồi chạy lại `git pull origin main`.

---

## 4. Phân công 15 địa điểm và Định mức thu thập dữ liệu

### 4.1. Phân công thành viên và Danh sách 15 vị trí khảo sát
* **TV1 – Thư:** Phụ trách Dữ liệu, tiền xử lý, thống kê mô tả và đo 5 vị trí (`L01` – `L05`).
* **TV2 – Vy:** Phụ trách Mô hình Xích Markov và đo 5 vị trí (`L06` – `L10`).
* **TV3 – Châu:** Phụ trách Mô hình Poisson, Monte Carlo và đo 5 vị trí (`L11` – `L15`).

| Mã vị trí | Tên khu vực | Tòa / Vị trí cụ thể | Môi trường | Phụ trách |
| :--- | :--- | :--- | :--- | :--- |
| **L01** | Phòng học tầng 2 tòa B | Bên trong phòng học tầng 2 tòa B | Indoor | **TV1 (Thư)** |
| **L02** | Ghế đá cạnh tòa C | Dãy bàn ghế đá cạnh tòa C | Outdoor | **TV1 (Thư)** |
| **L03** | Tòa B Tầng 1 | Sảnh tầng 1 tòa B | Indoor | **TV1 (Thư)** |
| **L04** | Tòa B Tầng 4 | Hành lang tầng 4 tòa B | Indoor | **TV1 (Thư)** |
| **L05** | Tòa B Tầng 8 | Hành lang tầng 8 tòa B | Indoor | **TV1 (Thư)** |
| **L06** | Tòa C Tầng 2 | Hành lang khu học tập tầng 2 tòa C | Indoor | **TV2 (Vy)** |
| **L07** | Hội trường A | Hội trường tầng 3 tòa A | Indoor | **TV2 (Vy)** |
| **L08** | Thư viện A | Khu tự học thư viện tòa A | Indoor | **TV2 (Vy)** |
| **L09** | Tòa E Tầng 10 | Hành lang tầng 10 tòa E | Indoor | **TV2 (Vy)** |
| **L10** | Tòa E Tầng 9 | Hành lang tầng 9 tòa E | Indoor | **TV2 (Vy)** |
| **L11** | Đường đi căn tin | Đường đi tới Nhà phục vụ sinh viên (căn tin) | Outdoor | **TV3 (Châu)** |
| **L12** | Sân trường UIT | Trước chữ *Welcome to UIT* | Outdoor | **TV3 (Châu)** |
| **L13** | Hầm xe tòa B | Khu vực trung tâm hầm xe tòa B | Basement | **TV3 (Châu)** |
| **L14** | Tòa B Tầng 2 | Hành lang tầng 2 tòa B | Indoor | **TV3 (Châu)** |
| **L15** | Tòa C Tầng 1 | Hành lang tầng 1 tòa C | Indoor | **TV3 (Châu)** |

### 4.2. Định mức phiên đo cho mỗi vị trí
Tại mỗi địa điểm, thành viên phụ trách đo đủ **2 phiên** trên mạng **`UIT Public`** (mỗi phiên kéo dài **5 phút = 300 giây**):
* **2 khung giờ:**
  * `MOR` (Morning): `08:00 – 10:00`
  * `AFT` (Afternoon): `15:00 – 17:00`
* **Tổng khối lượng:** Mỗi thành viên thực hiện **10 phiên** (50 phút đo/người, tổng toàn nhóm = **30 phiên**). Toàn bộ mã phiên đã được định nghĩa sẵn trong file `config/collection_plan.csv`.

---

## 5. Quy trình chạy script thu thập dữ liệu

### 5.1. Checklist bắt buộc trước khi bấm chạy
1. **Giữ cố định vị trí:** Ngồi/đặt laptop tại cùng một vị trí đại diện của khu vực trong suốt 5 phút, không vừa đi vừa đo.
2. **Kiểm tra nguồn điện:** Tắt chế độ tiết kiệm pin (Battery Saver) để Windows không tự giảm công suất card Wi-Fi.
3. **Tắt tác vụ gây nhiễu:** Tắt VPN (Warp 1.1.1.1, NordVPN...), không tải file lớn hay xem video 4K trong lúc đang đo.
4. **Kết nối đúng mạng:** Kết nối laptop vào đúng Wi-Fi **`UIT Public`**.

### 5.2. Bước 1: Chạy thử nghiệm 30 giây (`--test`) để kiểm tra máy
Trước khi đo chính thức lần đầu trên laptop cá nhân, chạy lệnh thử 30 giây với cờ `--test` (dữ liệu test sẽ lưu riêng vào thư mục `data/test/` để dễ xóa):
```bash
python scripts/wifi_collector.py --session L01_PUB_MOR --crowd Medium --duration 30 --test
```
Kiểm tra màn hình Terminal:
* Dòng `WIFI THUC TE` hiển thị đúng `UIT Public`.
* Chạy xong, xóa thư mục `data/test/` trong VS Code trước khi bắt đầu đo thật.

### 5.3. Bước 2: Chạy thu thập dữ liệu chính thức (5 phút = 300 giây)

**Cú pháp lệnh chuẩn:**
```bash
python scripts/wifi_collector.py --session <MA_PHIEN> --crowd <MAT_DO> --note "<GHI_CHU>"
```

**Giải thích các tham số:**
* `--session`: Mã phiên lấy chính xác từ cột `session_id` trong `config/collection_plan.csv` (ví dụ: `L01_PUB_MOR`, `L08_PUB_AFT`, `L13_PUB_AFT`).
* `--crowd`: Mức độ đông người quan sát thực tế tại vị trí đo, chỉ nhận 1 trong 3 giá trị:
  * `Low`: Vắng người (dưới 10 người xung quanh).
  * `Medium`: Mật độ vừa phải (10 – 30 người).
  * `High`: Đông đúc (trên 30 người, giờ tan tầm hoặc đang có sự kiện).
* `--note`: *(Tùy chọn)* Ghi chú ngắn không dấu về tình trạng thực tế (ví dụ: `"Ngoi ban giua phong hoc"`, `"Gan loi len xuong ham"`).
* `--duration`: Mặc định là `300` (5 phút), **không cần nhập** khi đo chính thức.

**Ví dụ lệnh chạy thực tế cho từng thành viên:**
* **Thư (`TV1`)** đo bên trong phòng học tầng 2 tòa B (`L01`), buổi sáng, vắng người:
  ```bash
  python scripts/wifi_collector.py --session L01_PUB_MOR --crowd Low --note "Ben trong phong hoc tang 2 toa B"
  ```
* **Vy (`TV2`)** đo tại Thư viện A (`L08`), buổi chiều, đông người:
  ```bash
  python scripts/wifi_collector.py --session L08_PUB_AFT --crowd High --note "Khu tu hoc giua thu vien"
  ```
* **Châu (`TV3`)** đo tại Hầm xe tòa B (`L13`), buổi chiều, ít người:
  ```bash
  python scripts/wifi_collector.py --session L13_PUB_AFT --crowd Low --note "Trung tam ham B"
  ```

### 5.4. Quy tắc xử lý khi gặp vùng mất sóng hoặc yếu sóng
Tuyệt đối **không chạy đo 5 phút khi laptop chưa kết nối được vào `UIT Public`**. Script `wifi_collector.py` sẽ tự động kiểm tra sóng và bắn thử 3 gói tin trước khi đo:
1. **Vùng chết sóng (không hiện Wi-Fi `UIT Public` hoặc 0/3 gói ping thử ra Internet thành công):**
   * Di chuyển laptop trong bán kính **5–10 mét** ra gần hành lang trung tâm, sảnh thang máy hoặc phía dưới cục phát Wi-Fi (Access Point) sao cho cường độ sóng (`Signal`) đạt từ **40%** trở lên rồi tiến hành đo.
   * Nếu toàn bộ khu vực đó đều mất sóng hoàn toàn, chọn phím **`1`** trên menu cảnh báo để hệ thống tự động đánh dấu phiên đó là **`Unavailable`** trong `config/collection_plan.csv`.
2. **Đang đo giữa chừng thì bị rớt mạng:**
   * Giữ nguyên laptop và để script chạy đủ 300 giây. Các lần mất kết nối và tự kết nối lại giữa phiên là dữ liệu hợp lệ của đề tài.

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
   * Mỗi file đo đủ 5 phút sẽ có **601 dòng** (1 dòng tiêu đề + 300 giây $\times$ 2 đích đo).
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
| `timestamp` | Thời điểm gửi gói tin (chính xác đến mili-giây) | `2026-12-10 08:25:57.360` |
| `session_id` | Mã phiên đo chuẩn hóa | `L08_PUB_MOR` |
| `device_id` | Tên máy tính thực hiện đo (dùng kiểm soát sai số thiết bị) | `DESKTOP-66IT6JT` |
| `location_id` | Mã địa điểm (`L01` – `L15`) | `L08` |
| `crowd_level` | Mật độ người tại thời điểm đo (`Low`, `Medium`, `High`) | `Medium` |
| `planned_ssid` / `detected_ssid` | Tên mạng theo kế hoạch và tên mạng thực tế laptop đang kết nối | `UIT Public` |
| `target` | Đích kiểm tra (`Gateway` hoặc `Internet`) | `Internet` |
| `sequence` | Số thứ tự giây trong phiên (`1` đến `300`) | `26` |
| `latency_ms` | Độ trễ phản hồi tính bằng mili-giây (để trống nếu Timeout) | `57.0` |
| `packet_loss` | Cờ mất gói (`0`: nhận phản hồi, `1`: Timeout) | `0` |
| `status` | Trạng thái mạng phân loại tự động | `Fair` |

### 7.2. Quy định phân loại trạng thái (Xích Markov)
* `Good`: `latency_ms < 50 ms`
* `Fair`: `50 ms <= latency_ms <= 100 ms`
* `Weak`: `latency_ms > 100 ms`
* `Disconnected`: Không nhận được phản hồi (`packet_loss == 1`)

### 7.3. Quy định đếm sự cố mất kết nối (Quá trình Poisson)
* Mỗi phiên đo 5 phút (300 giây) tương ứng với **1 cửa sổ quan sát 5 phút** trong file `data/processed/wifi_poisson_5min.csv`.
* Một chuỗi nhiều giây `Disconnected` liên tiếp được tính là **1 sự kiện mất kết nối duy nhất**, không đếm thành nhiều lần riêng lẻ.

### 7.4. Lưu ý kỹ thuật quan trọng (Dành cho Vy và Châu)
* **Bắt buộc lọc `target == "Internet"` (`1.1.1.1`) khi chạy mô hình:** Qua kiểm thử thực tế tại UIT, địa chỉ `Gateway` nội bộ (`10.45.0.1`) có cơ chế giới hạn tốc độ phản hồi ICMP nên thường xuyên báo Timeout ngay cả khi mạng vẫn truy cập Internet bình thường. Do đó, chuỗi `Internet` (`1.1.1.1`) phản ánh chính xác trải nghiệm kết nối thực tế và được dùng làm biến đầu vào chính cho cả Xích Markov lẫn Quá trình Poisson.

## 8. Cài đặt và chạy lại phân tích

### 8.1. Cài thư viện

```bash
pip install -r requirements.txt
```

### 8.2. Chạy thống kê mô tả và biểu đồ (TV1)

```bash
python analysis/descriptive_statistics.py
python analysis/visualization.py
```

Kết quả xuất ra: `results/tv1_descriptive/` (8 CSV + 5 PNG).

### 8.3. Chạy mô hình Markov, Poisson/NB2 và mô phỏng 30 phút (TV3)

Các script từ `tv3_step18` đến `tv3_step23` nằm trong `analysis/tv3_poisson/`.

Chi tiết xem tại `analysis/tv3_poisson/README.md` và `docs/Bao_cao_nghien_cuu_WiFi_TV3.md`.