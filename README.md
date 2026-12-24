# UIT Wi-Fi Stability Research

Nghiên cứu thực nghiệm về độ ổn định Wi-Fi tại các khu vực trong khuôn viên Trường Đại học Công nghệ Thông tin, ĐHQG TP.HCM (UIT). Repository gồm quy trình thu thập và kiểm tra dữ liệu, các tập dữ liệu đã xử lý, mã phân tích, bảng kết quả, biểu đồ và báo cáo nghiên cứu.

> **English summary:** This repository contains a small observational study of Wi-Fi connectivity at 15 locations on the UIT campus. It includes Windows-based ping collection scripts, data processing and validation, Markov-chain and event-count analyses, result artifacts, and the Vietnamese research reports.

## Nghiên cứu này làm gì?

Thiết bị đo gửi ping định kỳ một giây tới hai đích: gateway nội bộ và một máy chủ Internet công khai. Các phân tích chính sử dụng chuỗi trạng thái từ đích Internet `1.1.1.1` trên SSID `UIT Public`. Dữ liệu được thu tại 15 vị trí, mỗi vị trí có một phiên buổi sáng và một phiên buổi chiều; mỗi phiên có 300 quan sát một giây. Quy mô thiết kế là 30 phiên, 9.000 quan sát Internet và 18.000 bản ghi ping khi tính cả hai đích.

Repository khảo sát các câu hỏi sau:

- Trạng thái chất lượng kết nối thay đổi như thế nào giữa `Good`, `Fair`, `Weak` và `Disconnected`?
- Xích Markov bậc một mô tả xác suất chuyển tiếp và phân phối trạng thái dài hạn ra sao?
- Số episode mất kết nối và khoảng cách thời gian giữa các episode có phù hợp với các mô hình Poisson/phân phối mũ đơn giản không?
- Kết quả mô tả và dự báo thay đổi thế nào theo địa điểm, buổi đo, hoặc khi loại các phiên có tỷ lệ mất phản hồi cao?
- Theo mô hình Markov, xác suất không gặp trạng thái `Disconnected` trong một khoảng ngoại suy 30 phút là bao nhiêu?

Đây là nghiên cứu quan sát trong một phạm vi hẹp, không phải phép đo chất lượng toàn mạng UIT hay kiểm định dịch vụ ứng dụng cụ thể. Xem phần [Giới hạn và cách diễn giải](#giới-hạn-và-cách-diễn-giải) trước khi sử dụng các con số.

## Kết quả và báo cáo

Báo cáo chi tiết và các bảng/biểu đồ đã tạo được lưu trong repository:

- [Báo cáo nghiên cứu TV3](docs/Bao_cao_nghien_cuu_WiFi_TV3.md) — tổng hợp kết quả Poisson/NB2, kiểm định interarrival và mô phỏng Markov 30 phút.
- [Báo cáo Markov TV2 (bundle ZIP)](docs/BAO_CAO_THANH_VIEN_2_MARKOV_bundle.zip) — báo cáo cùng một số bảng và hình Markov.
- [Quy trình thu thập dữ liệu](docs/DATA_COLLECTION_PROTOCOL.md) — thiết kế lấy mẫu, hai đích ping và quy tắc xử lý khoảng đo bất thường.
- [Từ điển dữ liệu](docs/DATA_DICTIONARY.md) — mô tả các tập CSV đã xử lý và các cột.
- [Hướng dẫn ánh xạ địa điểm](docs/LOCATION_GUIDE.md) — mã địa điểm và các lưu ý metadata.

Một số kết quả tổng hợp hiện có trong phiên bản repository này:

- Có 30 phiên đo tại 15 địa điểm, với 1.322 episode mất kết nối Internet.
- Chuỗi Markov tổng thể có 8.969 chuyển tiếp hợp lệ sau khi loại một chuyển tiếp qua khoảng timestamp bất thường 44,627 giây trong `L08_PUB_MOR`.
- Tỷ lệ `Good → Good` tổng thể ước lượng khoảng 35,50%; đây là xác suất chuyển trạng thái một bước, không phải tỷ lệ thời gian mạng tốt.
- Số episode giữa các phiên có overdispersion so với Poisson đồng nhất; kiểm định phân phối mũ pooled cũng không ủng hộ giả định exponential đơn giản.
- Trong kiểm định ghép cặp theo phiên bản phân tích timestamp hiện tại, tỷ lệ sự kiện buổi sáng cao hơn buổi chiều; kết quả sát ngưỡng 5% và cần diễn giải thận trọng.
- Kết quả 30 phút là ngoại suy từ các phiên đo 5 phút; xác suất rất nhỏ được trình bày trên thang log để tránh hiểu nhầm rằng không có lần mô phỏng thành công nghĩa là xác suất thực bằng 0.

Các con số trên là tóm tắt định hướng, không thay thế bảng kết quả, phương pháp và cảnh báo trong từng báo cáo. Một số artifact TV2 trong bundle được tạo ở phiên bản trước lần cập nhật audit timestamp; đối chiếu ghi chú và nguồn kết quả trong báo cáo TV3 trước khi ghép các số liệu giữa hai phần.

## Thiết kế đo và quy ước trạng thái

Mỗi phiên gồm 300 tick mục tiêu cách nhau một giây. Tại mỗi tick, collector ghi nhận kết quả ping tới gateway và đích Internet. Các trạng thái được phân loại theo quy tắc:

| Trạng thái | Quy tắc |
|---|---|
| `Good` | Có phản hồi và RTT nhỏ hơn 50 ms |
| `Fair` | Có phản hồi và RTT từ 50 đến 100 ms, bao gồm hai ngưỡng |
| `Weak` | Có phản hồi và RTT lớn hơn 100 ms |
| `Disconnected` | Ping timeout/mất gói |

Một *episode mất kết nối* là một hay nhiều tick `Disconnected` liên tiếp; số episode vì vậy khác với tổng số tick mất gói. Phân tích Markov, Poisson và interarrival không nhất thiết dùng cùng một đơn vị quan sát.

Các vị trí được chia thành ba nhóm đo, năm vị trí mỗi nhóm:

| Mã | Khu vực | Môi trường |
|---|---|---|
| `L01`–`L05` | Phòng học, sảnh và hành lang các tầng tòa B; ghế đá cạnh tòa C | Indoor/Outdoor |
| `L06`–`L10` | Tòa C, Hội trường A, Thư viện A và các tầng tòa E | Chủ yếu Indoor |
| `L11`–`L15` | Đường đi căn tin, sân trường, hầm xe tòa B và các hành lang | Outdoor/Basement/Indoor |

Tên và metadata đầy đủ từng điểm được duy trì trong [`config/locations.csv`](config/locations.csv); kế hoạch 30 phiên nằm tại [`config/collection_plan.csv`](config/collection_plan.csv).

## Cấu trúc repository

```text
.
├── analysis/
│   ├── descriptive_statistics.py       # Thống kê mô tả
│   ├── visualization.py                 # Biểu đồ tổng quan
│   ├── tv2_markov/                      # Ma trận, validation, độ nhạy, kiểm định bậc
│   └── tv3_poisson/                     # Poisson/NB2, interarrival và dự báo 30 phút
├── config/
│   ├── locations.csv                    # Danh mục và metadata địa điểm
│   └── collection_plan.csv              # Danh mục phiên và trạng thái thu thập
├── data/
│   ├── raw/                             # Bản ghi ping gốc theo phiên
│   ├── processed/                       # CSV chuẩn hóa/đầu vào phân tích
│   └── metadata/                        # Nhật ký và báo cáo kiểm tra dữ liệu
├── docs/                                # Báo cáo, protocol, data dictionary
├── results/
│   ├── tv2_kq/                           # Bảng/hình phân tích Markov
│   ├── tv3_step*/                       # Đầu ra các bước phân tích TV3
│   └── tv3_figures/                      # Một số hình tổng hợp
├── scripts/
│   ├── wifi_collector.py                # Thu thập ping trên Windows
│   ├── data_validator.py                # Kiểm tra CSV thu thập
│   └── data_cleaning.py                 # Chuẩn hóa và tạo tập dữ liệu phân tích
└── requirements.txt
```

Tên đầu ra và một số thư mục kết quả có thể thay đổi theo phiên bản phân tích; nếu chạy lại script, hãy ưu tiên tham số và đường dẫn mặc định trong chính script hoặc README chuyên biệt của pipeline.

## Bắt đầu: cài môi trường phân tích

Các lệnh phân tích chạy từ thư mục gốc repository. Python 3.10 trở lên được khuyến nghị. Cài các thư viện trong `requirements.txt` trong một môi trường ảo:

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Để tải mã nguồn:

```bash
git clone https://github.com/anhthuktm2021-beep/UIT-WiFi-Stability-Research.git
cd UIT-WiFi-Stability-Research
```

Không chạy lệnh xóa/thay thế toàn bộ file cục bộ để giải quyết xung đột Git. Nếu có sửa đổi chưa commit, hãy lưu hoặc tạo bản sao trước khi đồng bộ để tránh mất công việc.

## Chạy phân tích

### 1. Tiền xử lý dữ liệu

Sau khi có dữ liệu gốc trong `data/raw/`, chạy kiểm tra và làm sạch:

```bash
python scripts/data_validator.py
python scripts/data_cleaning.py
```

Các tập dữ liệu chuẩn hóa được tạo dưới `data/processed/`. Quy tắc kiểm tra và cách xử lý khoảng trống timestamp được mô tả trong protocol và các script tương ứng. Chạy từ root để các đường dẫn tương đối trong dự án được phân giải nhất quán.

### 2. Thống kê mô tả

```bash
python analysis/descriptive_statistics.py
python analysis/visualization.py
```

### 3. Phân tích Markov (TV2)

```bash
python analysis/tv2_markov/markov_analysis.py
python analysis/tv2_markov/markov_validation_v2.py
python analysis/tv2_markov/audit_incomplete_groups.py
python analysis/tv2_markov/sensitivity_analysis.py
python analysis/tv2_markov/markov_order_test.py --bootstrap 1999
python analysis/tv2_markov/plot_markov_results.py
```

Đầu ra mặc định được lưu dưới `results/tv2_kq/`. Kiểm định bậc một/bậc hai tốn thời gian hơn các bước còn lại vì thực hiện parametric bootstrap. Để xem tùy chọn chính xác của từng script:

```bash
python analysis/tv2_markov/markov_analysis.py --help
python analysis/tv2_markov/markov_order_test.py --help
```

### 4. Phân tích Poisson/NB2 và dự báo (TV3)

TV3 có hướng dẫn pipeline và thứ tự chạy riêng tại [`analysis/tv3_poisson/README.md`](analysis/tv3_poisson/README.md). Các bước tổng thể gồm kiểm định interarrival theo timestamp, phân tích Poisson phân tầng, so sánh Poisson/NB2, tạo bảng/hình, mô phỏng Markov 30 phút và tích hợp kiểm tra nhất quán.

Ví dụ chạy pipeline theo hướng dẫn chuyên biệt:

```bash
python analysis/tv3_poisson/tv3_step18_exponential_gof.py
python analysis/tv3_poisson/tv3_step19_stratified_poisson_timestamp_v2.py
python analysis/tv3_poisson/tv3_step20_final_model_selection_timestamp_v2.py
python analysis/tv3_poisson/tv3_step21_report_visuals_timestamp_v2.py
python analysis/tv3_poisson/tv3_step22_monte_carlo_30min_v3.py
python analysis/tv3_poisson/tv3_step23_final_report_integration.py
```

Các script có thể phụ thuộc đầu ra được tạo ở bước trước; nên chạy theo thứ tự và xem README TV3 nếu đầu vào trung gian chưa có.

## Thu thập dữ liệu mới

`scripts/wifi_collector.py` sử dụng tiện ích mạng của Windows (`netsh`, `route`, `ping`) và không phải collector đa nền tảng. Thu thập dữ liệu mới cần máy Windows đã kết nối mạng được cấp phép đo, cùng địa chỉ gateway phù hợp tại nơi đo. Lệnh minh họa:

```powershell
python scripts/wifi_collector.py --session L01_PUB_MOR --crowd Medium --duration 30 --test
python scripts/wifi_collector.py --session L01_PUB_MOR --crowd Low --note "Vi tri do mo ta ngan gon"
```

Phiên chính thức mặc định là 300 giây; `--duration 30 --test` chỉ dùng để kiểm tra collector. Dùng mã phiên có trong `config/collection_plan.csv`, giữ thiết bị cố định tại vị trí đo, ghi đúng SSID/điều kiện đo và không chỉnh sửa rồi lưu lại CSV gốc bằng bảng tính. Xem [`docs/DATA_COLLECTION_PROTOCOL.md`](docs/DATA_COLLECTION_PROTOCOL.md) trước khi tổ chức đo. Không chạy collector ở nơi không được phép hoặc khi chưa có quyền truy cập mạng.

## Dữ liệu, quyền riêng tư và tái lập

- Dữ liệu thô và dữ liệu đã xử lý trong các thư mục `data/` là đầu vào nghiên cứu. Nội dung thực tế có trong một checkout phụ thuộc vào phiên bản repository và chính sách công bố; không giả định clone mới luôn chứa toàn bộ dữ liệu.
- `.gitignore` được cấu hình để ngăn các file dữ liệu raw, processed và metadata mới bị thêm nhầm. Một số file đã được commit trước đó vẫn có thể hiện diện trong lịch sử/repository. Hãy xem `git status` và kiểm tra nội dung trước khi công bố dữ liệu mới.
- Không đưa thông tin cá nhân, thông tin định danh thiết bị không cần thiết, thông tin đăng nhập, hoặc dữ liệu mạng nhạy cảm vào commit. Trước khi thêm dữ liệu, xác nhận quyền chia sẻ và ẩn danh phù hợp.
- Các CSV/PNG trong `results/` là artifact đã xuất tại thời điểm chạy, không tự động cập nhật khi mã hoặc dữ liệu thay đổi. Lưu lại phiên bản mã, đầu vào, seed và lệnh chạy nếu cần tái lập chính xác.
- Các kết quả bootstrap/Monte Carlo có thể phụ thuộc seed, số lần lặp và phiên bản thư viện. Lưu cấu hình chạy cạnh kết quả khi thực hiện phân tích mới.

## Giới hạn và cách diễn giải

1. **Phạm vi nhỏ:** dữ liệu gồm 15 vị trí, hai phiên 5 phút mỗi vị trí, thu trong một số ngày và khung giờ cụ thể. Không đại diện cho mọi ngày, mọi tải mạng hay mọi thiết bị tại UIT.
2. **Ping không phải trải nghiệm ứng dụng:** timeout tới `1.1.1.1` có thể liên quan đến phản hồi ICMP hoặc đường truyền Internet; không tự động chứng minh thiết bị mất kết nối Wi-Fi hay cuộc gọi/video bị ngắt. Gateway và Internet là hai đích khác nhau.
3. **Ngưỡng trạng thái là quy ước:** ranh giới RTT `Good`/`Fair`/`Weak` được chọn cho nghiên cứu này. Kết quả có thể thay đổi nếu thay đổi cách phân loại.
4. **Poisson và exponential cần giả định:** overdispersion, khác biệt giữa phiên và kiểm định goodness-of-fit cho thấy các mô hình đơn giản không nên được xem là mô tả đầy đủ cơ chế phát sinh sự kiện.
5. **Markov là mô hình hóa:** ma trận chuyển tiếp và phân phối dừng được ước lượng từ dữ liệu hữu hạn. Nhóm có mẫu thiếu chuyển tiếp ở một số trạng thái; các hàng đó cần được giữ là chưa ước lượng thay vì tự gán xác suất.
6. **Ngoại suy 30 phút không phải phép đo trực tiếp:** kết quả từ chuỗi đo 5 phút phụ thuộc giả định trạng thái/chuyển tiếp tiếp tục ổn định trong khoảng dài hơn. “Không có tick `Disconnected` nào” cũng là tiêu chí nghiêm ngặt hơn nhiều trải nghiệm ứng dụng thực tế.
7. **Khoảng timestamp bất thường:** trong phiên `L08_PUB_MOR`, một khoảng 44,627 giây giữa hai quan sát liên tiếp không được xem như một chuyển tiếp một giây trong các phân tích liên quan. Dữ liệu nguồn được giữ lại; chỉ chuyển tiếp qua khoảng này bị loại khỏi ước lượng phù hợp.

Các phát hiện nên được diễn giải như kết quả mô hình trên bộ dữ liệu và quy trình cụ thể này, không như bảo đảm chất lượng mạng tại một địa điểm hay khuyến nghị SLA.

## Thử nghiệm

Các kiểm tra đơn vị cho phân tích Markov có thể chạy bằng thư viện `unittest` tích hợp sẵn:

```bash
python -m unittest discover -s analysis/tv2_markov -p "test_*.py" -v
```

Một bài kiểm tra tập trung xác minh rằng chuyển tiếp qua khoảng timestamp bất thường bị loại khỏi ma trận. Các kiểm tra tính nhất quán của kết quả TV3 được tạo trong các bước tích hợp; xem `step23_consistency_checks.csv` trong thư mục kết quả tương ứng nếu artifact có trong checkout.

## Đóng góp và sử dụng

Đóng góp về tài liệu, kiểm tra dữ liệu và phân tích có thể thực hiện qua pull request. Khi thay đổi phương pháp hoặc dữ liệu, vui lòng:

1. Nêu rõ câu hỏi nghiên cứu và phạm vi thay đổi.
2. Giữ nguyên dữ liệu gốc; mô tả mọi lọc, loại trừ, hiệu chỉnh metadata và lý do.
3. Cập nhật các báo cáo/từ điển liên quan và chạy kiểm tra tương ứng.
4. Không công bố dữ liệu mới nếu chưa xác nhận quyền chia sẻ và vấn đề riêng tư.

Repository không có tệp giấy phép phần mềm ở root tại thời điểm viết README này. Việc nhìn thấy mã hoặc dữ liệu công khai không tự động cấp quyền tái sử dụng; hãy xác nhận giấy phép/quyền sử dụng với chủ sở hữu trước khi phân phối lại.

## Tài liệu tham khảo trong repository

- [`docs/DATA_COLLECTION_PROTOCOL.md`](docs/DATA_COLLECTION_PROTOCOL.md)
- [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md)
- [`docs/LOCATION_GUIDE.md`](docs/LOCATION_GUIDE.md)
- [`docs/Bao_cao_nghien_cuu_WiFi_TV3.md`](docs/Bao_cao_nghien_cuu_WiFi_TV3.md)
- [`analysis/tv3_poisson/README.md`](analysis/tv3_poisson/README.md)
