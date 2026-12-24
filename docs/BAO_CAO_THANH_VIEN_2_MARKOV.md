# BÁO CÁO THÀNH VIÊN 2 – MÔ HÌNH XÍCH MARKOV (BẢN CẬP NHẬT TIMESTAMP)

**Đề tài:** Mô hình hóa sự chập chờn của Wi‑Fi bằng Xích Markov và Quá trình Poisson: Trường hợp các khu vực tại Trường Đại học Công nghệ Thông tin – ĐHQG TP.HCM (UIT)  
**Môn học:** Thống kê và Xác suất chuyên sâu (DS101)  
**Thành viên:** TV2 – Vy  
**Phạm vi:** Thu thập dữ liệu tại L06–L10; xây dựng, kiểm định và phân tích mô hình Markov trên dữ liệu Internet của 15 địa điểm.  
**Ngày cập nhật:** 24/12/2026  
**Phiên bản dữ liệu:** Timestamp-aware; loại chuyển tiếp L08_PUB_MOR, sequence 272 → 273.

> **Cảnh báo phiên bản:** Bản báo cáo này thay thế số liệu cũ 8.970 chuyển tiếp, 8.940 bộ ba và bootstrap p-value 0,654. Các bảng, ma trận, phân phối dừng, phân tích độ nhạy và kiểm định bậc Markov trong bản này đã được tính lại từ dữ liệu đầu vào và quy tắc timestamp được nêu dưới đây. Không sử dụng các CSV từ bản đóng gói trước để trích dẫn số liệu của bản cập nhật.

---

## 1. Vai trò và phạm vi công việc

TV2 phụ trách thu thập dữ liệu tại năm địa điểm L06–L10 và xây dựng mô hình Xích Markov cho dữ liệu Internet của toàn bộ 15 địa điểm. Phân tích gồm: xác định trạng thái Wi‑Fi theo RTT/packet loss, đếm chuyển tiếp, ước lượng ma trận xác suất, phân phối dừng, so sánh theo địa điểm/khung giờ, kiểm định chất lượng ma trận, phân tích độ nhạy và kiểm định Markov bậc một so với bậc hai.

Mặc dù TV2 trực tiếp thu thập tại L06–L10, các kết quả Markov được tổng hợp trên cả 15 địa điểm để đáp ứng phạm vi nghiên cứu chung của nhóm.

## 2. Dữ liệu và định nghĩa trạng thái

### 2.1. Dữ liệu đầu vào

Tệp đầu vào của bản cập nhật:

```text
data/processed/wifi_markov_internet.csv
```

Tệp có 9.000 quan sát Internet, 30 phiên tại 15 địa điểm, mỗi phiên 300 quan sát. Đích đo Internet là `1.1.1.1`. Phân tích Markov chỉ sử dụng dòng `target = Internet`; không ghép dữ liệu Gateway vào chuỗi trạng thái Internet.

| Thuộc tính | Giá trị |
|---|---:|
| Số địa điểm | 15 |
| Số phiên | 30 |
| Số quan sát Internet | 9.000 |
| Số quan sát mỗi phiên | 300 |
| Số cặp sequence liên tiếp ứng viên | 8.970 |
| Chuyển tiếp được giữ sau audit timestamp | **8.969** |
| Chuyển tiếp bị loại do khoảng timestamp > 2 giây | **1** |

### 2.2. Không gian trạng thái

Không gian trạng thái gồm bốn trạng thái:

\[
S=\{Good,\ Fair,\ Weak,\ Disconnected\}.
\]

Quy tắc phân loại đã dùng trong bước tiền xử lý:

| Điều kiện | Trạng thái |
|---|---|
| `packet_loss = 1` hoặc RTT không có giá trị | Disconnected |
| RTT < 50 ms | Good |
| 50 ms ≤ RTT ≤ 100 ms | Fair |
| RTT > 100 ms | Weak |

Các kết quả trong báo cáo được hiểu là trạng thái phản hồi khi đo tới đích Internet `1.1.1.1`; `Disconnected` trong chuỗi Internet không tự động đồng nghĩa với thiết bị mất kết nối Wi‑Fi ở tầng liên kết.

## 3. Quy tắc xử lý timestamp và chuyển tiếp

### 3.1. Quy tắc thống nhất

Trong phiên bản cập nhật, một chuyển tiếp chỉ được tính khi:

1. Hai quan sát thuộc cùng `session_id`.
2. `sequence_to = sequence_from + 1`.
3. Hai timestamp đọc được và tăng nghiêm ngặt.
4. Khoảng thời gian giữa hai timestamp không vượt quá 2,0 giây.

Các phiên khác nhau không được nối với nhau. Chuyển tiếp qua khoảng trống sequence hoặc khoảng timestamp lớn hơn 2,0 giây không được tính.

### 3.2. Chuyển tiếp timestamp bất thường được loại

Audit timestamp xác định cặp sau:

| Phiên | Sequence | Timestamp trước | Timestamp sau | Δt | Quyết định |
|---|---:|---|---|---:|---|
| L08_PUB_MOR | 272 → 273 | 10:42:02.260 | 10:42:46.887 | **44,627 giây** | Loại |

Do đó:

\[
8.970-1=\boxed{8.969\text{ chuyển tiếp hợp lệ}}.
\]

Khi kiểm định bậc hai, cần loại mọi bộ ba có chứa cạnh bị loại. Hai bộ ba bị ảnh hưởng là:

- (sequence 271, 272, 273);
- (sequence 272, 273, 274).

Vì vậy số bộ ba giảm từ 8.940 xuống:

\[
8.940-2=\boxed{8.938\text{ bộ ba}}.
\]

### 3.3. Cảnh báo cadence timestamp

Audit cũng ghi nhận 27 khoảng thời gian dương nhỏ hơn 0,75 giây; các khoảng này nằm trong đoạn cuối phiên L08_PUB_MOR. Chúng được **đánh dấu cảnh báo nhưng vẫn giữ trong phân tích chính** theo quy tắc loại khoảng dài hơn 2,0 giây ở trên. Tổng số khoảng timestamp dưới 1 giây trong dữ liệu là 1.695, phần lớn gần 1 giây do độ chính xác mili-giây; 27 khoảng dưới 0,75 giây là các trường hợp cần chú ý hơn.

Vì vậy, trong bản cập nhật này, một bước Markov được diễn giải là **một bước quan sát liên tiếp**, không khẳng định mọi bước đều cách nhau chính xác một giây. Đại lượng thời gian chạy liên tiếp Good được đổi tên thành số bước/quan sát liên tiếp kỳ vọng, không gọi là số giây thực đo.

Tệp chi tiết:

```text
results/tv2_kq/markov_timestamp_transition_audit.csv
```

## 4. Cơ sở lý thuyết và phương pháp Markov

### 4.1. Xích Markov bậc một

Gọi \(X_t\) là trạng thái Internet ở quan sát thứ \(t\). Mô hình Markov bậc một giả định:

\[
P(X_{t+1}=j\mid X_t=i,X_{t-1},\ldots)
=P(X_{t+1}=j\mid X_t=i).
\]

Xác suất chuyển trạng thái được ước lượng:

\[
\hat P_{ij}=\frac{N_{ij}}{\sum_j N_{ij}},
\]

trong đó \(N_{ij}\) là số chuyển tiếp hợp lệ từ trạng thái \(i\) sang trạng thái \(j\).

Thứ tự trạng thái của ma trận là `[Good, Fair, Weak, Disconnected]`. Với hàng có dữ liệu chuyển tiếp, tổng xác suất phải bằng 1.

### 4.2. Quy trình tính

Script `analysis/tv2_markov/markov_analysis.py`:

1. Đọc dữ liệu Internet đã tiền xử lý.
2. Sắp xếp quan sát trong từng phiên theo sequence.
3. Tính khoảng timestamp giữa hai quan sát liền kề.
4. Loại chuyển tiếp không hợp lệ theo quy tắc tại Mục 3.
5. Nhóm chuyển tiếp theo tổng thể, địa điểm, khung giờ và địa điểm × khung giờ.
6. Tạo ma trận đếm, ma trận xác suất và phân phối dừng.
7. Xuất báo cáo chất lượng dữ liệu và audit timestamp.

### 4.3. Phân phối dừng

Phân phối dừng \(\pi\) thỏa mãn:

\[
\pi=\pi P,\qquad \sum_i\pi_i=1,\qquad \pi_i\geq0.
\]

Chương trình giải hệ phương trình tuyến tính và kiểm tra nghiệm. Nếu ma trận thiếu hàng xác suất hoặc hệ không có nghiệm dừng duy nhất hợp lệ, kết quả được để trống/N/A; không tự điền xác suất.

### 4.4. Số bước Good liên tiếp kỳ vọng

Nếu \(P_{GG}<1\), số bước quan sát Good liên tiếp kỳ vọng (tính cả bước bắt đầu) là:

\[
E[T_G]=\frac{1}{1-P_{GG}}.
\]

Do có các khoảng timestamp không đều, chỉ số này được diễn giải theo **bước quan sát**, không phải giây đồng hồ chính xác.

## 5. Kết quả ma trận chuyển trạng thái tổng thể

### 5.1. Ma trận số lần chuyển tiếp

Từ 8.969 chuyển tiếp hợp lệ:

| Trạng thái hiện tại | Good | Fair | Weak | Disconnected | Tổng |
|---|---|---|---|---|---|
| Good | 742 | 692 | 222 | 434 | 2090 |
| Fair | 686 | 1060 | 301 | 645 | 2692 |
| Weak | 228 | 284 | 194 | 232 | 938 |
| Disconnected | 433 | 660 | 216 | 1940 | 3249 |

Tổng các hàng bằng 8.969.

### 5.2. Ma trận xác suất chuyển trạng thái

| Trạng thái hiện tại | Good | Fair | Weak | Disconnected |
|---|---|---|---|---|
| Good | 35.50% | 33.11% | 10.62% | 20.77% |
| Fair | 25.48% | 39.38% | 11.18% | 23.96% |
| Weak | 24.31% | 30.28% | 20.68% | 24.73% |
| Disconnected | 13.33% | 20.31% | 6.65% | 59.71% |

Các chỉ số chính:

- \(P(Good\rightarrow Good)=35,5024\%\).
- \(P(Good\rightarrow Disconnected)=20,7656\%\).
- \(P(Disconnected\rightarrow Good)=13,3272\%\).
- \(P(Disconnected\rightarrow Disconnected)=59,7107\%\).

Khi trạng thái hiện tại là Good, xác suất quan sát kế tiếp tiếp tục Good khoảng 35,50%. Khi trạng thái hiện tại là Disconnected, xác suất tiếp tục Disconnected khoảng 59,71%.

![Heatmap ma trận chuyển trạng thái tổng thể](results/tv2_kq/figures/markov_heatmap_overall.png)

### 5.3. Phân phối dừng tổng thể

| Trạng thái | Phân phối dừng | Tỷ lệ quan sát | Số quan sát |
|---|---|---|---|
| Good | 23.29% | 23.29% | 2096 |
| Fair | 30.06% | 30.03% | 2703 |
| Weak | 10.40% | 10.43% | 939 |
| Disconnected | 36.26% | 36.24% | 3262 |

Phân phối dừng Good ước lượng khoảng 23,2862%; Disconnected khoảng 36,2595%. Đây là phân phối dài hạn theo ma trận ước lượng, khác với tỷ lệ trạng thái quan sát trực tiếp trong mẫu.

### 5.4. Số bước Good liên tiếp kỳ vọng

Với \(P_{GG}=0,3550239234\):

\[
E[T_G]=\frac{1}{1-0,3550239234}\approx1,5504\text{ bước quan sát}.
\]

Không diễn giải thành 1,5504 giây do cadence timestamp không hoàn toàn đồng đều.

## 6. So sánh theo địa điểm

| Địa điểm | Chuyển tiếp | P(Good→Good) | Số chuyển tiếp xuất phát từ Good | Good dừng |
|---|---|---|---|---|
| L01 | 598 | 38.59% | 241 | 40.45% |
| L02 | 598 | 39.52% | 248 | 41.15% |
| L03 | 598 | 45.16% | 248 | 41.65% |
| L04 | 598 | 42.91% | 282 | 47.15% |
| L05 | 598 | 44.98% | 289 | 48.02% |
| L06 | 598 | 21.97% | 132 | 22.26% |
| L07 | 598 | 20.00% | 95 | 16.07% |
| L08 | 597 | 0.00% | 12 | 2.01% |
| L09 | 598 | 18.92% | 111 | 18.39% |
| L10 | 598 | 25.81% | 62 | N/A |
| L11 | 598 | 27.73% | 119 | 19.71% |
| L12 | 598 | 19.05% | 63 | 10.57% |
| L13 | 598 | N/A | 0 | N/A |
| L14 | 598 | 0.00% | 14 | 2.34% |
| L15 | 598 | 33.33% | 174 | 29.29% |

![So sánh P Good chuyển Good theo địa điểm](results/tv2_kq/figures/markov_p_good_good_by_location.png)

Nhận xét:

- L03 có \(P(Good\rightarrow Good)\) cao nhất trong các địa điểm có thể ước lượng, khoảng 45,16%.
- L05 có thành phần Good trong phân phối dừng cao nhất, khoảng 48,02%, tiếp theo là L04 khoảng 47,15%.
- L08 và L14 có \(P(Good\rightarrow Good)=0\), nhưng số chuyển tiếp xuất phát từ Good chỉ lần lượt 12 và 14; cần thận trọng vì cỡ mẫu điều kiện nhỏ.
- L13 không có quan sát chuyển tiếp xuất phát từ Good nên \(P(Good\rightarrow Good)\) là N/A, không phải 0%.
- L10 thiếu chuyển tiếp xuất phát từ Weak nên phân phối dừng bốn trạng thái không được ước lượng.

## 7. So sánh theo khung giờ

| Khung giờ | Chuyển tiếp | P(G→G) | P(G→D) | P(D→G) | P(D→D) | Good dừng |
|---|---|---|---|---|---|---|
| Afternoon | 4485 | 39.73% | 15.95% | 10.37% | 67.07% | 22.88% |
| Morning | 4484 | 31.46% | 25.37% | 16.38% | 52.12% | 23.71% |

Buổi chiều có xác suất duy trì Good cao hơn buổi sáng (39,73% so với 31,46%), nhưng xác suất duy trì Disconnected cũng cao hơn (67,07% so với 52,13%). Thành phần Good trong phân phối dừng của buổi sáng (23,71%) nhỉnh hơn buổi chiều (22,88%). Vì vậy không thể kết luận đơn giản rằng một khung giờ tốt hơn trên mọi khía cạnh.

## 8. Xử lý NaN và kiểm định ma trận

### 8.1. Quy tắc

- Xác suất bằng 0: có quan sát chuyển tiếp xuất phát nhưng không quan sát thấy kiểu chuyển tiếp đến trạng thái đích tương ứng.
- NaN/N/A: không có chuyển tiếp xuất phát từ trạng thái đó nên không thể ước lượng cả hàng xác suất.

Không thay NaN bằng 0 và không giả định hàng thiếu bằng một phân phối nhân tạo.

### 8.2. Kết quả kiểm định 48 nhóm

| Kết quả | Số nhóm |
|---|---:|
| PASS | 39 |
| INCOMPLETE | 9 |
| FAIL | 0 |
| Tổng | 48 |

Có 39 nhóm có ma trận đầy đủ và vượt kiểm tra tổng hàng. Chín nhóm INCOMPLETE tiếp tục giữ nguyên theo trạng thái thiếu chuyển tiếp. Trong 39 nhóm đầy đủ, 39 nhóm đạt kiểm tra số học của phân phối dừng.

Các kết quả validation mới nằm tại:

```text
results/tv2_kq/markov_validation_report.csv
```

Báo cáo chất lượng dữ liệu đầu vào đã được tạo và đóng gói:

```text
results/tv2_kq/markov_data_quality.csv
```

## 9. Phân tích độ nhạy sau khi cập nhật timestamp

Hai kịch bản đều áp dụng cùng quy tắc timestamp: loại cạnh có Δt > 2,0 giây, bao gồm L08_PUB_MOR 272 → 273.

- Scenario A: giữ đủ 30 phiên.
- Scenario B: loại thêm bốn phiên được gắn cờ trong audit Gateway–Internet: L10_PUB_AFT, L13_PUB_AFT, L13_PUB_MOR, L14_PUB_AFT. Đây là phép thử bổ sung, không thay thế phân tích chính.

| Kịch bản | Quan sát | Chuyển tiếp | P(G→G) | P(G→D) | P(D→G) | P(D→D) | Good dừng | Disconnected dừng |
|---|---|---|---|---|---|---|---|---|
| A_ALL_30_SESSIONS_TIMESTAMP_CLEANED | 9000 | 8969 | 35.50% | 20.77% | 13.33% | 59.71% | 23.29% | 36.26% |
| B_EXCLUDE_4_FLAGGED_SESSIONS_TIMESTAMP_CLEANED | 7800 | 7773 | 35.62% | 20.50% | 20.57% | 37.57% | 26.78% | 26.67% |
| Chênh lệch B−A | −1.200 | −1.196 | +0,12 điểm % | −0,27 điểm % | +7,24 điểm % | −22,14 điểm % | +3,50 điểm % | −9,59 điểm % |

Kết quả cho thấy xác suất duy trì Good gần như không đổi giữa hai kịch bản. Ngược lại, các chỉ số liên quan đến trạng thái Disconnected thay đổi đáng kể. Do chưa có căn cứ độc lập để kết luận bốn phiên gắn cờ là dữ liệu lỗi, Scenario A vẫn là phân tích chính; Scenario B chỉ dùng để đánh giá độ nhạy.

Các tệp kết quả mới nằm trong:

```text
results/tv2_kq/sensitivity/
```

## 10. Kiểm định Markov bậc một so với bậc hai sau timestamp audit

### 10.1. Giả thuyết

\[
H_0:P(X_{t+1}\mid X_t,X_{t-1})=P(X_{t+1}\mid X_t)
\]

\[
H_1:P(X_{t+1}\mid X_t,X_{t-1})\ne P(X_{t+1}\mid X_t).
\]

Mức ý nghĩa \(\alpha=0,05\).

### 10.2. Quy tắc chuỗi và bộ ba

Script `analysis/tv2_markov/markov_order_test.py` hiện áp dụng cùng quy tắc timestamp với phân tích ma trận. Khi Δt > 2,0 giây, chuỗi được tách thành hai đoạn; không tạo bộ ba băng qua khoảng ngắt.

Với cạnh L08_PUB_MOR 272 → 273 bị loại, hai bộ ba (271,272,273) và (272,273,274) bị loại. Do đó:

| Chỉ tiêu | Kết quả mới |
|---|---:|
| Phiên | 30 |
| Quan sát | 9.000 |
| Đoạn liên tục sau khi tách timestamp | 31 |
| Khoảng trống sequence | 0 |
| Khoảng timestamp bị loại | 1 |
| Chuyển tiếp hợp lệ | 8.969 |
| Bộ ba dùng trong kiểm định | **8.938** |
| Số bootstrap | 1.999 |

### 10.3. Kết quả kiểm định mới

| Chỉ số | Bậc một | Bậc hai |
|---|---:|---:|
| Conditional log-likelihood | −9.011,1512 | −8.551,2063 |
| Số tham số theo cách đếm của script | 330 | 1.209 |
| AIC | **18.682,30** | 19.520,41 |
| BIC | **21.024,66** | 28.101,98 |

| Thống kê kiểm định | Giá trị |
|---|---:|
| Likelihood Ratio | 919,889861 |
| Bootstrap exceedances | 1.411/1.999 |
| Bootstrap p-value | **0,706** |
| Bootstrap LR trung bình | 946,0405 |
| Bootstrap LR phân vị 95% | 1.022,2868 |
| Mô hình được BIC ưu tiên | ORDER_1 |

Vì \(0,706>0,05\), chưa đủ bằng chứng bác bỏ \(H_0\). AIC và BIC cũng ưu tiên mô hình bậc một do mô hình bậc hai có độ phức tạp lớn hơn.

![Phân phối LR Bootstrap sau timestamp audit](results/tv2_kq/markov_order_test/markov_order_test_bootstrap.png)

Kết luận thích hợp là dữ liệu hiện tại chưa cho thấy cải thiện bậc hai có ý nghĩa thống kê trong thiết kế kiểm định này; không khẳng định Markov bậc một đúng tuyệt đối.

Kết quả cũ `8.940 bộ ba, p = 0,654` đã được thay thế. Kết quả cập nhật là **8.938 bộ ba, p = 0,706**.

## 11. Hạn chế và lưu ý diễn giải

1. Timestamp của một cạnh có khoảng cách 44,627 giây; cạnh này đã bị loại. Ngoài ra, 27 khoảng timestamp dưới 0,75 giây được đánh dấu nhưng giữ lại theo quy tắc phân tích chính. Nếu nhóm quyết định yêu cầu cadence nghiêm ngặt hơn, cần chạy một phân tích độ nhạy riêng với ngưỡng hai phía trước khi diễn giải thời gian theo giây.
2. Một số nhóm thiếu chuyển tiếp xuất phát từ trạng thái hiếm; phân phối dừng bốn trạng thái không thể ước lượng cho các nhóm này.
3. Ping tới `1.1.1.1` đo khả năng phản hồi tới đích Internet, không đồng nhất hoàn toàn với chất lượng liên kết Wi‑Fi.
4. Mỗi phiên chỉ kéo dài 5 phút và mỗi địa điểm có hai phiên; kết quả không nhất thiết đại diện mọi thời điểm trong ngày hoặc mọi điều kiện tải.
5. Kiểm định bậc một/bậc hai không thay thế việc kiểm tra tính đồng nhất theo thời gian, ảnh hưởng của biến ngoại sinh và độ ổn định qua nhiều ngày.

## 12. Kết luận phần TV2

Sau khi thống nhất quy tắc timestamp, số chuyển tiếp hợp lệ giảm từ 8.970 xuống **8.969**. Ma trận xác suất, phân phối dừng, bảng so sánh theo địa điểm/khung giờ, validation, sensitivity analysis và kiểm định bậc Markov đều đã được tính lại từ cùng một quy tắc.

Kết quả tổng thể mới có \(P(Good\rightarrow Good)=35,50\%\), \(P(Disconnected\rightarrow Disconnected)=59,71\%\), và phân phối dừng Good xấp xỉ 23,29%. Kiểm định bậc một/bậc hai dùng 8.938 bộ ba, cho bootstrap p-value 0,706; AIC/BIC ưu tiên mô hình bậc một trong phạm vi kiểm định.

Đây là bộ kết quả được đề xuất dùng cho báo cáo TV2. Các kết quả cũ 8.970 chuyển tiếp và p-value 0,654 không còn được dùng.

## 13. Tệp kết quả và cách tái lập

### 13.1. Cấu trúc thư mục

```text
TV2_Markov_Timestamp_Updated/
├── BAO_CAO_THANH_VIEN_2_MARKOV.md
├── README_TV2_MARKOV.md
├── CHANGELOG_TIMESTAMP_UPDATE.md
├── data/
│   └── processed/
│       └── wifi_markov_internet.csv
├── analysis/
│   └── tv2_markov/
│       ├── markov_analysis.py
│       ├── markov_validation.py
│       ├── sensitivity_analysis.py
│       ├── markov_order_test.py
│       ├── plot_markov_results.py
│       └── run_all_tv2.py
└── results/
    └── tv2_kq/
        ├── markov_data_quality.csv
        ├── markov_timestamp_transition_audit.csv
        ├── markov_summary.csv
        ├── markov_transition_counts.csv
        ├── markov_transition_probabilities.csv
        ├── markov_stationary_distribution.csv
        ├── markov_validation_report.csv
        ├── sensitivity/
        ├── markov_order_test/
        └── figures/
```

### 13.2. Lệnh chạy trên Windows CMD

Từ thư mục gốc project:

```cmd
python -m pip install numpy pandas matplotlib
python analysis\tv2_markov\run_all_tv2.py --bootstrap 1999
```

Hoặc chạy từng bước:

```cmd
python analysis\tv2_markov\markov_analysis.py
python analysis\tv2_markov\markov_validation.py
python analysis\tv2_markov\sensitivity_analysis.py
python analysis\tv2_markov\markov_order_test.py --bootstrap 1999 --seed 20261216
python analysis\tv2_markov\plot_markov_results.py
```

Tất cả kết quả được ghi vào:

```text
results/tv2_kq/
```

### 13.3. Danh sách artifact

| Tệp | Ý nghĩa |
|---|---|
| `markov_data_quality.csv` | Kiểm tra số dòng, session, chuyển tiếp và timestamp |
| `markov_timestamp_transition_audit.csv` | Chi tiết từng cặp sequence, Δt và quyết định giữ/loại |
| `markov_summary.csv` | Tổng hợp 48 nhóm |
| `markov_transition_counts.csv` | Ma trận đếm |
| `markov_transition_probabilities.csv` | Ma trận xác suất |
| `markov_stationary_distribution.csv` | Phân phối dừng và tỷ lệ thực nghiệm |
| `markov_validation_report.csv` | Kiểm tra 48 nhóm |
| `sensitivity/` | Kết quả hai kịch bản phân tích độ nhạy |
| `markov_order_test/` | Kết quả bậc một/bậc hai sau timestamp audit |
| `figures/` | Ba biểu đồ ma trận và địa điểm |

---

**Kết thúc báo cáo cập nhật – Thành viên 2, mô hình Xích Markov.**
