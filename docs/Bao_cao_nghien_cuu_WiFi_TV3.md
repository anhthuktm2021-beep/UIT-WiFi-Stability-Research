# BÁO CÁO KẾT QUẢ NGHIÊN CỨU

# MÔ HÌNH HÓA SỰ CHẬP CHỜN CỦA WI-FI BẰNG XÍCH MARKOV VÀ QUÁ TRÌNH POISSON

*Trường hợp các khu vực tại Trường Đại học Công nghệ Thông tin – ĐHQG TP.HCM (UIT) – Phần phân tích TV3*

**Phạm vi dữ liệu:** `UIT Public` (Đích kiểm tra: `1.1.1.1`)  
**Quy mô:** 30 phiên đo · 15 khu vực · 9.000 quan sát theo giây  
**Ngày hoàn thiện:** 20/12/2026

---

## TÓM TẮT

Báo cáo tổng hợp kết quả phân tích của thành viên TV3 (Châu) trong đề tài mô hình hóa sự chập chờn Wi-Fi bằng xích Markov và quá trình Poisson. Phạm vi dữ liệu được giới hạn ở SSID **`UIT Public`**, gồm **30 phiên đo** (mỗi phiên 5 phút = 300 giây) tại **15 khu vực** thuộc khuôn viên UIT; mỗi khu vực có hai phiên đo (Morning và Afternoon). Bộ dữ liệu Markov có **9.000 quan sát** theo giây và dữ liệu sự kiện ghi nhận **1.322 episode mất kết nối**.

Phân tích cho thấy số episode mất kết nối theo phiên có mức phân tán lớn: trung bình **44,07 episode/5 phút**, phương sai mẫu **394,62** và Fano factor **8,95**. Mức phương sai lớn hơn trung bình cho thấy giả định Poisson đồng nhất đơn giản không mô tả tốt biến thiên số sự kiện giữa các phiên. Tuy nhiên, phần lớn độ phân tán này bị chi phối bởi **4 phiên vùng sóng cực yếu/chết sóng** mất mạng trên 250/300 giây (`L13_PUB_MOR`, `L13_PUB_AFT`, `L10_PUB_AFT`, `L14_PUB_AFT`); nếu loại bỏ 4 phiên này, Fano factor giảm từ **8,95** xuống **3,49** và hệ số biến thiên (CV) của khoảng interarrival giảm từ **1,71** xuống **0,76**. Kiểm định Exponential pooled trên **1.291 khoảng interarrival theo timestamp thực tế** (đã loại 1 khoảng `44,977` giây băng qua gián đoạn quan sát tại `L08_PUB_MOR`) bị bác bỏ ($KS = 0,2558$; bootstrap $p = 0,0002$).

Kiểm định Wilcoxon ghép cặp giữa buổi sáng và buổi chiều (tính theo tỷ lệ sự kiện trên thời gian quan sát thực tế / *exposure*) cho $W = 25,0$, $p = 0,046826$ (approx, không hiệu chỉnh). Dù $p < 0,05$, giá trị này rất sát ngưỡng $0,05$ với cỡ mẫu nhỏ (15 cặp khu vực) nên chỉ gợi ý bằng chứng yếu theo hướng buổi sáng có tỷ lệ sự kiện cao hơn và cần diễn giải thận trọng. Kiểm định Kruskal–Wallis theo khu vực trên tỷ lệ hiệu chỉnh *exposure* cho $p = 0,7632$; nghiên cứu chưa phát hiện bằng chứng về khác biệt tỷ lệ sự kiện giữa các khu vực, song mỗi khu vực chỉ có hai phiên đo nên sức mạnh kiểm định còn hạn chế.

Ma trận Markov tổng thể cho xác suất `Good` chuyển sang `Good` ở giây kế tiếp là **0,3550**. Phân phối dừng ước lượng cho tỷ trọng `Good` khoảng **23,29%**, `Fair` **30,06%**, `Weak` **10,40%** và `Disconnected` **36,26%**. Mô phỏng Markov 30 phút theo khu vực cho ước lượng điểm cao nhất tại **`L07` (Hội trường A)**; tuy nhiên khoảng hậu nghiệm 95% của các khu vực đầu bảng chồng lấn lớn, vì vậy chưa thể khẳng định `L07` vượt trội có ý nghĩa thống kê so với **`L09` (Tòa E Tầng 10)** và **`L04` (Tòa B Tầng 4)**.

> **Kết luận chính:**  
> Dữ liệu thể hiện biến thiên mất kết nối đáng kể giữa các phiên; mô hình Poisson/Exponential đơn giản không được dữ liệu pooled ủng hộ. Markov cung cấp một mô hình trạng thái và ngoại suy 30 phút, nhưng kết quả rất nhạy với định nghĩa "không có bất kỳ tick `Disconnected` nào" và cần được diễn giải như dự báo mô hình, không phải phép đo trực tiếp cuộc họp trực tuyến 30 phút.

---

## MỤC LỤC

1. Bối cảnh và câu hỏi nghiên cứu
2. Dữ liệu và quy trình tiền xử lý
3. Phương pháp phân tích
4. Kết quả xích Markov
5. Kết quả quá trình Poisson và Negative Binomial
6. Kiểm định thời gian và khác biệt khu vực
7. Mô phỏng Monte Carlo 30 phút
8. Kiểm tra chất lượng, giới hạn và khuyến nghị
9. Kết luận
- Phụ lục A. Thông số và công thức
- Phụ lục B. Nguồn kết quả nội bộ và ánh xạ 15 địa điểm

---

## 1. BỐI CẢNH VÀ CÂU HỎI NGHIÊN CỨU

Wi-Fi có thể thay đổi chất lượng theo thời gian và theo vị trí sử dụng. Các lần mất gói, độ trễ cao hoặc mất kết nối liên tiếp có thể làm giảm trải nghiệm sử dụng mạng. Trong phạm vi phần việc TV3, nghiên cứu sử dụng dữ liệu ping Internet (`1.1.1.1`) qua SSID `UIT Public` để mô tả trạng thái kết nối, số episode mất kết nối và khả năng duy trì trạng thái không mất kết nối trong một khoảng thời gian dài hơn cửa sổ đo.

### 1.1. Mục tiêu
- Mô tả sự chuyển đổi giữa bốn trạng thái chất lượng kết nối: `Good`, `Fair`, `Weak` và `Disconnected`.
- Ước lượng phân phối dài hạn của các trạng thái, xác suất duy trì trạng thái và thời gian lưu trú trung bình.
- Đánh giá mức độ phù hợp của mô hình Poisson/Exponential đối với số lần mất kết nối và thời gian giữa các episode.
- Kiểm tra khác biệt theo thời điểm trong ngày và theo khu vực.
- Ngoại suy theo mô hình Markov khả năng không xuất hiện trạng thái `Disconnected` trong 30 phút (1.800 giây).

### 1.2. Câu hỏi nghiên cứu và câu trả lời tóm tắt

| Câu hỏi | Kết quả tóm tắt |
| :--- | :--- |
| Nếu hiện tại ở `Good`, xác suất giây tiếp theo vẫn `Good` là bao nhiêu? | **0,3550 (35,50%)** theo ma trận Markov tổng thể. |
| Tỷ trọng `Good` dài hạn là bao nhiêu? | Khoảng **23,29%** theo phân phối dừng ước lượng. |
| Xác suất không có tick `Disconnected` trong 30 phút theo khu vực? | Cực nhỏ theo mô hình; **`L07` (Hội trường A)** có ước lượng điểm cao nhất. Xem bảng $\log_{10}(P)$ ở Chương 7. |
| Khu vực nào ổn định nhất? | **`L07`** đứng đầu theo ước lượng điểm, nhưng chưa đủ bằng chứng phân biệt chắc chắn với **`L09`** và **`L04`**. |

---

## 2. DỮ LIỆU VÀ QUY TRÌNH TIỀN XỬ LÝ

### 2.1. Phạm vi và quy mô dữ liệu

| Chỉ tiêu | Giá trị |
| :--- | :--- |
| SSID phân tích | `UIT Public` |
| Đích ping kiểm tra (`target_ip`) | `1.1.1.1` (Internet) |
| Số phiên đo | 30 |
| Thời lượng kế hoạch mỗi phiên | 5 phút (300 giây) |
| Số khu vực | 15 (`L01` – `L15`) |
| Số phiên tại mỗi khu vực | 2 (Morning và Afternoon) |
| Số quan sát Markov | 9.000 |
| Số episode mất kết nối | 1.322 |
| Số dòng sự kiện có khoảng interarrival hợp lệ | 1.292 |

Mỗi phiên gồm 300 tick quan sát một giây. Tổng cộng $30 \times 300 = 9.000$ quan sát. Các trạng thái kết nối được phân loại từ bước tiền xử lý dựa trên độ trễ phản hồi (RTT) và cờ mất gói như sau:
- **`Good`:** $\text{RTT} < 50\text{ ms}$
- **`Fair`:** $50\text{ ms} \le \text{RTT} \le 100\text{ ms}$
- **`Weak`:** $\text{RTT} > 100\text{ ms}$
- **`Disconnected`:** Mất gói (`packet_loss == 1`, Timeout)

### 2.2. Định nghĩa episode mất kết nối
Một *episode* mất kết nối là một đoạn liên tiếp mà trạng thái được ghi nhận là `Disconnected`. Trong file `wifi_disconnect_events.csv`, mỗi episode có `start_seq`, `end_seq`, `start_timestamp` và `duration_sec`. Vì vậy, số episode không đồng nhất với số tick `Disconnected`: một episode có thể kéo dài qua nhiều tick.

### 2.3. Kiểm tra khoảng thời gian bất thường
Trong chuỗi Markov có một khoảng thời gian giữa hai timestamp liên tiếp dài **44,627 giây** tại phiên `L08_PUB_MOR`, giữa `sequence` 272 (`Disconnected`) và 273 (`Weak`). Khoảng này được loại khỏi ước lượng chuyển trạng thái để không xem hai quan sát cách xa gần 45 giây như một bước chuyển trong một giây. Dữ liệu quan sát gốc vẫn được giữ nguyên. Kết quả còn **8.969 chuyển tiếp hợp lệ** trên tổng số 8.970 cặp liên tiếp có thể có trong 30 phiên.

### 2.4. Định nghĩa interarrival và idle gap
Hai đại lượng thời gian được phân biệt rõ:
- **Interarrival (*start-to-start*):** hiệu giữa `start_seq` của episode hiện tại và `start_seq` của episode ngay trước đó trong cùng phiên ($\Delta t_k = \text{start\_seq}_k - \text{start\_seq}_{k-1}$). Đây là đại lượng được dùng để kiểm định thời gian giữa các lần xuất hiện sự kiện.
- **Idle gap (*end-to-start*):** hiệu giữa `start_seq` của episode hiện tại và `end_seq` của episode ngay trước đó ($g_k = \text{start\_seq}_k - \text{end\_seq}_{k-1}$). Đại lượng này đo thời gian kết nối không ở trạng thái mất kết nối giữa hai episode (khớp cột `inter_event_sec` trong file CSV gốc).

| Đại lượng | Số khoảng | Trung bình | Kiểm tra đối chiếu (Audit) |
| :--- | :---: | :---: | :--- |
| Start-to-start interarrival | 1.292 | 6,559598 giây | Dùng trong Step 18 |
| End-to-start idle gap | 1.292 | 5,288700 giây | 1.292/1.292 giá trị khớp `inter_event_sec`; 0 sai khác |

---

## 3. PHƯƠNG PHÁP PHÂN TÍCH

### 3.1. Xích Markov rời rạc
Gọi $X_t$ là trạng thái Wi-Fi tại giây $t$. Xích Markov bậc một giả định phân phối $X_{t+1}$ chỉ phụ thuộc $X_t$, với ma trận chuyển $P$ có phần tử $p_{ij} = P(X_{t+1} = j \mid X_t = i)$. Phân phối dừng $\pi$ thỏa mãn $\pi P = \pi$ và $\sum_i \pi_i = 1$. Nếu trạng thái $i$ có xác suất ở lại $p_{ii}$, thời gian lưu trú kỳ vọng trong trạng thái đó theo mô hình hình học là:
$$E[T_i] = \frac{1}{1 - p_{ii}}$$
Vì dữ liệu lấy mẫu theo chu kỳ 1 giây, đơn vị thời gian lưu trú là giây.

### 3.2. Quá trình Poisson và phân phối mũ
Nếu số sự kiện trong khoảng thời gian $t$ tuân theo Poisson đồng nhất thì $N(t) \sim \text{Poisson}(\lambda t)$ với $E[N(t)] = \text{Var}(N(t)) = \lambda t$. Thời gian giữa các sự kiện có mật độ mũ $f(x) = \lambda e^{-\lambda x}$ ($x \ge 0$). Các giả định này được đánh giá qua độ phân tán số sự kiện theo phiên (Fano factor), kiểm định *goodness-of-fit* và kiểm tra tính đồng nhất có điều kiện.

### 3.3. Negative Binomial NB2
Mô hình NB2 được xét như một lựa chọn cho dữ liệu đếm có phương sai lớn hơn trung bình (*overdispersion*). Với tham số trung bình $\mu$ và tham số phân tán $\alpha$, phương sai có dạng:
$$\text{Var}(N \mid X) = \mu + \alpha \mu^2$$
AIC/BIC được dùng để so sánh độ phù hợp tương đối; kiểm định *goodness-of-fit* và đánh giá ngoài mẫu theo **Leave-One-Location-Out (LOLO)** được dùng để tránh chỉ dựa vào AIC.

### 3.4. Kiểm định thống kê
- **Wilcoxon signed-rank hai phía:** so sánh tỷ lệ sự kiện trung bình theo cặp 15 khu vực giữa buổi sáng và buổi chiều.
- **Kruskal–Wallis:** kiểm tra khác biệt tỷ lệ sự kiện giữa 15 khu vực.
- **Kiểm định uniformity có điều kiện ở cấp phiên:** dùng mô phỏng và hiệu chỉnh Holm–Bonferroni cho nhiều phép kiểm định.
- **Bootstrap goodness-of-fit:** đánh giá giả thuyết phân phối mũ và các mô hình đếm.

### 3.5. Mô phỏng Markov 30 phút
Mục tiêu là ước lượng xác suất không xuất hiện trạng thái `Disconnected` trong 1.800 giây (30 phút). Nếu $Q$ là ma trận con $3 \times 3$ gồm các chuyển tiếp giữa `Good`, `Fair` và `Weak` (không gồm `Disconnected`), xác suất sống sót theo Markov có dạng:
$$P_0(1800) = \mu Q^{1800} \mathbf{1}$$
trong đó $\mu$ là phân phối trạng thái ban đầu trên ba trạng thái không mất kết nối và $\mathbf{1}$ là vector cột gồm các số 1. Phân tích sử dụng *partial pooling* Dirichlet với $\tau = 20$ làm cấu hình chính, đồng thời kiểm tra độ nhạy tại $\tau = 5$ và $\tau = 50$. Xác suất cực nhỏ được trình bày trên thang $\log_{10}$ để tránh hiện tượng tràn dưới (*underflow*).

---

## 4. KẾT QUẢ XÍCH MARKOV

### 4.1. Ma trận chuyển trạng thái tổng thể
Ma trận dưới đây được tổng hợp từ **8.969 chuyển tiếp hợp lệ** (đã loại bỏ 1 khoảng hụt timestamp 44,627 giây tại `L08_PUB_MOR`). Mỗi hàng là trạng thái hiện tại, mỗi cột là trạng thái ở giây tiếp theo.

| Hiện tại $\rightarrow$ Tiếp theo | Good | Fair | Weak | Disconnected |
| :--- | :---: | :---: | :---: | :---: |
| **Good** | 0,3550 | 0,3311 | 0,1062 | 0,2077 |
| **Fair** | 0,2548 | 0,3938 | 0,1118 | 0,2396 |
| **Weak** | 0,2431 | 0,3028 | 0,2068 | 0,2473 |
| **Disconnected** | 0,1333 | 0,2031 | 0,0665 | 0,5971 |

![Hình minh họa: Ma trận chuyển trạng thái Markov](../results/tv3_figures/fig21_02_markov_transition_matrix.png)  
*Hình 1. Ma trận xác suất chuyển trạng thái Markov tổng thể.*

### 4.2. Xác suất duy trì trạng thái `Good`
Khi trạng thái hiện tại là `Good`, xác suất giây tiếp theo vẫn ở `Good` là $P(\text{Good} \rightarrow \text{Good}) = 0,355024$ (**35,50%**). Xác suất chuyển từ `Good` sang `Disconnected` ở giây kế tiếp là $0,207656$ (**20,77%**). Xác suất ở giây kế tiếp vẫn thuộc một trong ba trạng thái không mất kết nối (`Good`/`Fair`/`Weak`) là $0,792344$ (**79,23%**).

### 4.3. Phân phối dừng

| Trạng thái | Phân phối ban đầu quan sát | Phân phối dừng Markov ($\pi$) |
| :--- | :---: | :---: |
| **Good** | 23,33% | **23,29%** |
| **Fair** | 23,33% | **30,06%** |
| **Weak** | 16,67% | **10,40%** |
| **Disconnected** | 36,67% | **36,26%** |

![Hình minh họa: Phân phối dừng Markov](../results/tv3_figures/hinh-02-phan-phoi-dung-markov.png)  
*Hình 2. Phân phối dừng ước lượng của chuỗi Markov tổng thể.*

Tổng tỷ trọng dài hạn của ba trạng thái không mất kết nối là **63,74%**.

### 4.4. Thời gian lưu trú trung bình

| Trạng thái | Xác suất ở lại ($p_{ii}$) | Thời gian lưu trú kỳ vọng ($E[T_i]$) |
| :--- | :---: | :---: |
| **Good** | 0,3550 | 1,550 giây |
| **Fair** | 0,3938 | 1,650 giây |
| **Weak** | 0,2068 | 1,261 giây |
| **Disconnected** | 0,5971 | 2,482 giây |

Theo mô hình rời rạc lấy mẫu mỗi giây, trạng thái `Disconnected` có xác suất tự duy trì cao nhất (0,5971) và thời gian lưu trú kỳ vọng dài nhất (khoảng **2,482 giây**).

---

## 5. KẾT QUẢ QUÁ TRÌNH POISSON VÀ NEGATIVE BINOMIAL

### 5.1. Phân tán số episode theo phiên

| Chỉ tiêu | Toàn bộ 30 phiên | Khi loại 4 phiên chết sóng ($n = 26$) |
| :--- | :---: | :---: |
| Tổng episode mất kết nối | 1.322 | 1.302 |
| Trung bình episode/phiên | 44,0667 | 50,0769 |
| Phương sai mẫu ($ddof = 1$) | 394,6161 | 174,5538 |
| Fano factor ($s^2 / \bar{x}$) | **8,95498** | **3,4857** |

Fano factor bằng khoảng **8,95** cho thấy phương sai số sự kiện giữa các phiên lớn gần chín lần trung bình — dấu hiệu rõ rệt của *overdispersion* so với mô hình Poisson đồng nhất. Tuy nhiên, cần lưu ý hiệu ứng gộp chuỗi rớt dài ở **4 phiên vùng sóng cực yếu/chết sóng** mất mạng trên 250/300 giây (`L13_PUB_MOR`: 291s, `L13_PUB_AFT`: 299s, `L10_PUB_AFT`: 299s, `L14_PUB_AFT`: 293s): khi chỉ có vài episode dài gần trọn phiên, số đếm episode bị kéo giảm đột ngột (2–8 episode), đẩy Fano factor toàn mẫu tăng vọt. Nếu loại bỏ 4 phiên này, Fano factor giảm mạnh xuống còn **3,49**.

### 5.2. So sánh Poisson và NB2

| Mô hình | Log-likelihood | AIC | BIC | Tham số $\alpha$ |
| :--- | :---: | :---: | :---: | :---: |
| **Poisson baseline** | -252,5808 | 507,1617 | 508,5629 | — |
| **NB2 baseline** | -138,3457 | 280,6913 | 283,4937 | 0,3650 |
| **NB2 Time + Crowd** | -136,2371 | 282,4742 | 289,4802 | — |
| **NB2 Time + Crowd + Environment** | -127,0641 | 268,1282 | 277,9366 | 0,1539 |

AIC/BIC của NB2 thấp hơn rất nhiều so với Poisson, cho thấy NB2 cải thiện độ phù hợp tương đối khi xét *overdispersion*. Tuy nhiên, kiểm định *goodness-of-fit* bootstrap đối với NB2 vẫn bị bác bỏ ($p \approx 0,0005$ với 2.000 lần mô phỏng). Do đó, NB2 không được xem là mô hình mô tả hoàn hảo toàn bộ phân phối số sự kiện.

### 5.3. Đánh giá dự báo LOLO (14 common folds)
Để so sánh công bằng giữa các mô hình, toàn bộ chỉ số dưới đây được tính trên đúng **14 common folds** (đã loại trừ fold giữ lại `L13` do đây là vị trí `Basement` duy nhất):

| Mô hình (14 common folds) | MAE kiểm tra | RMSE kiểm tra | Log-score kiểm tra |
| :--- | :---: | :---: | :---: |
| **NB2 baseline** | 14,395 | 15,302 | -4,625 |
| **NB2 Time + Crowd** | 13,708 | 14,563 | **-4,579** |
| **NB2 Time + Crowd + Environment** | **13,656** | 14,566 | -4,693 |

Mô hình **`NB2 Time + Crowd`** có *Log-score* tốt nhất (-4,579) cùng MAE và RMSE giảm rõ rệt so với baseline. Mô hình bổ sung `Environment` cho MAE thấp hơn rất ít (13,656 so với 13,708) nhưng RMSE gần như tương đương và *Log-score* kém hơn (-4,693). Do đó, chưa có bằng chứng nhất quán cho thấy biến môi trường cải thiện khả năng dự báo tổng quát; **`NB2 Time + Crowd`** được chọn làm ứng viên dự báo cân bằng nhất.

---

## 6. KIỂM ĐỊNH THỜI GIAN VÀ KHÁC BIỆT KHU VỰC

### 6.1. Kiểm định phân phối mũ cho interarrival

| Chỉ tiêu | Kết quả pooled ($n = 1.291$ theo timestamp) | Ghi chú khi loại 4 phiên chết sóng |
| :--- | :---: | :---: |
| Trung bình interarrival | 6,546548 giây | — |
| Hệ số biến thiên (CV) | **1,705084** | Giảm xuống **0,7571** |
| Cường độ ước lượng ($\lambda$) | 0,152752 sự kiện/giây | — |
| KS statistic | 0,255798 | — |
| Bootstrap p-value | 0,0002 | — |

*(Ghi chú: Tổng cộng có 1.292 cặp sự kiện liên tiếp; 1 khoảng kéo dài `44,977` giây tại `L08_PUB_MOR` bị loại vì băng qua gián đoạn quan sát, còn lại **1.291** khoảng timestamp hợp lệ.)* Bootstrap $p$-value nhỏ hơn 0,05 nên bác bỏ giả thuyết pooled interarrival tuân theo phân phối mũ. Tuy nhiên, trong 7 khoảng interarrival dài bất thường ($> 40$ giây), có tới **5 khoảng lớn nhất** xuất phát từ 4 phiên chết sóng (`L10_PUB_AFT`: 243s, `L14_PUB_AFT`: 193s, `L13_PUB_AFT`: 175s, `L13_PUB_MOR`: 111s và 60s). Khi loại bỏ 4 phiên này, CV rơi từ **1,71** xuống **0,76** ($< 1$), cho thấy hiện tượng phân tán mạnh hơn hàm mũ trong mẫu gộp phần lớn đến từ tính không đồng nhất giữa các phiên bình thường và vùng chết sóng.

### 6.2. Kiểm tra uniformity có điều kiện theo phiên
Thực hiện mô phỏng 9.999 lần (`seed = 42`), $p$-value hiệu chỉnh *plus-one* và Holm–Bonferroni. Có 28 phiên đủ điều kiện kiểm định; hai phiên `L10_PUB_AFT` và `L13_PUB_AFT` không đủ số sự kiện (mỗi phiên chỉ có 2 episode). Sau hiệu chỉnh Holm, **không có phiên nào** trong 28 phiên bác bỏ giả thuyết uniformity có điều kiện. Không bác bỏ kiểm định này không đồng nghĩa đã chứng minh toàn bộ quá trình là Poisson đồng nhất.

### 6.3. So sánh buổi sáng và buổi chiều

| Chỉ tiêu | Giá trị (tính theo exposure quan sát thực tế) |
| :--- | :--- |
| Số khu vực ghép cặp | 15 |
| Tỷ lệ trung bình buổi sáng (Morning) | 10,4239 episode/phút |
| Tỷ lệ trung bình buổi chiều (Afternoon) | 7,3311 episode/phút |
| Chênh lệch trung bình (Sáng – Chiều) | 3,0928 episode/phút |
| Wilcoxon statistic | $W = 25,0$ |
| Wilcoxon p-value (approx) | $0,046826$ |

*(Ghi chú kỹ thuật: phương pháp chính thức hiện sử dụng tỷ lệ sự kiện chuẩn hóa theo thời gian quan sát thực tế — exposure — thay cho cách chia đều 5 phút danh nghĩa ở phiên bản đầu vốn cho $W = 26,0, p = 0,053474$).* Với $p = 0,046826 < 0,05$, kết quả có ý nghĩa thống kê ở ngưỡng 5%, nhưng vì giá trị $p$ rất sát $0,05$ và cỡ mẫu chỉ gồm 15 cặp khu vực, đây mới là **bằng chứng yếu/sát ngưỡng** và cần được diễn giải thận trọng.

### 6.4. Khác biệt giữa các khu vực
Kiểm định Kruskal–Wallis cho 15 khu vực (dựa trên tỷ lệ hiệu chỉnh *exposure*) cho thống kê $H = 9,986093$ và $p = 0,763200$. Ở mức ý nghĩa 5%, nghiên cứu chưa phát hiện bằng chứng khác biệt về tỷ lệ sự kiện giữa các khu vực. Tuy nhiên, mỗi khu vực chỉ có hai phiên đo nên công suất kiểm định hạn chế.

---

## 7. MÔ PHỎNG MARKOV 30 PHÚT

### 7.1. Tiêu chí thành công và cấu hình
Một đường mô phỏng được xem là không gián đoạn theo định nghĩa nghiên cứu nếu trong toàn bộ **1.800 tick** (30 phút) không xuất hiện bất kỳ tick `Disconnected` nào. Đây là tiêu chí nghiêm ngặt hơn đáng kể so với trải nghiệm sử dụng thực tế (một ứng dụng họp trực tuyến vẫn duy trì phiên nếu chỉ mất gói đơn lẻ 1 giây). Mỗi khu vực được mô phỏng 100.000 đường cho từng kịch bản trạng thái ban đầu, sử dụng ma trận *partial pooling* Dirichlet với $\tau = 20$.

### 7.2. Xác suất ước lượng theo khu vực
Vì xác suất dự báo cực nhỏ, bảng dưới trình bày $\log_{10}(P)$ (ví dụ $-146,112$ nghĩa là $P \approx 10^{-146,112}$, không phải $-146\%$). Giá trị càng gần 0 thì xác suất sống sót theo mô hình càng lớn.

| Hạng | Mã | Khu vực | $\log_{10}(P)$ (start `Good`) | Ghi chú |
| :---: | :---: | :--- | :---: | :--- |
| 1 | **`L07`** | Hội trường A (tầng 3 tòa A) | **-146,112** | Top 4 ổn định theo $\tau$ |
| 2 | **`L09`** | Tòa E Tầng 10 | **-151,635** | Top 4 ổn định theo $\tau$ |
| 3 | **`L04`** | Tòa B Tầng 4 | **-152,761** | Top 4 ổn định theo $\tau$ |
| 4 | **`L15`** | Tòa C Tầng 1 | **-160,153** | Top 4 ổn định theo $\tau$ |
| 5 | `L11` | Đường đi căn tin | -169,047 | |
| 6 | `L05` | Tòa B Tầng 8 | -169,826 | |
| 7 | `L02` | Dãy bàn ghế đá cạnh tòa C | -187,034 | |
| 8 | `L03` | Tòa B Tầng 1 (Sảnh) | -197,864 | |
| 9 | `L12` | Sân trường UIT | -205,677 | |
| 10 | `L01` | Phòng học tầng 2 tòa B | -209,474 | |
| 11 | `L06` | Tòa C Tầng 2 | -229,767 | |
| 12 | `L13` | Hầm xe tòa B | -261,468 | *Prior-only hàng Good* (**rớt thực tế 98,3%**) |
| 13 | `L10` | Tòa E Tầng 9 | -315,501 | *Prior-only hàng Weak* (rớt thực tế 69,2%) |
| 14 | `L14` | Tòa B Tầng 2 (Hành lang) | -332,701 | Rớt thực tế 65,5% |
| 15 | `L08` | Thư viện A | -659,338 | Rớt thực tế 69,7% |

![Hình minh họa: Xác suất không Disconnected 30 phút](../results/tv3_figures/tv3_step23_final_report_integration/step23_30min_probability_log10.png)  
*Hình 3. $\log_{10}$ xác suất không vào `Disconnected` trong 30 phút ($\tau = 20$, bắt đầu từ `Good`).*

> **Lưu ý quan trọng khi đọc thứ hạng `L13` (Hầm xe tòa B):**  
> Trên thực tế, `L13` mất mạng tới **98,3% thời gian** (590/600 giây) — tệ nhất trong 15 địa điểm khảo sát. Sở dĩ `L13` xếp hạng 12 (cao hơn `L10`, `L14` và `L08` vốn mất mạng 65,5%–69,7%) là do tại `L13` **không có bất kỳ quan sát nào xuất phát từ trạng thái `Good`**, khiến mô hình *partial pooling* Dirichlet ($\tau = 20$) phải mượn toàn bộ hàng `Good` từ trung bình các khu vực còn lại (*prior-only*), làm xác suất sống sót từ trạng thái `Good` bị kéo tăng lên giả tạo.

### 7.3. Mô phỏng Monte Carlo và giới hạn độ phân giải
Trong kịch bản bắt đầu từ `Good`, cả 15 khu vực đều không ghi nhận đường sống sót trong 100.000 lần mô phỏng mỗi khu vực. Tỷ lệ thực nghiệm bằng 0 do độ phân giải tần suất của mô phỏng là $1/100.000 = 10^{-5}$, lớn hơn rất nhiều so với xác suất Markov ở các khu vực đầu bảng. Do đó, kết quả $\log$-domain trực tiếp từ ma trận Markov được dùng để biểu diễn xác suất mô hình.

### 7.4. Bất định hậu nghiệm và độ nhạy $\tau$

| Khu vực | Cận dưới hậu nghiệm 95% $\log_{10}(P)$ | Cận trên hậu nghiệm 95% $\log_{10}(P)$ |
| :--- | :---: | :---: |
| **`L07` (Hội trường A)** | -176,946 | -117,780 |
| **`L09` (Tòa E Tầng 10)** | -183,998 | -123,309 |
| **`L04` (Tòa B Tầng 4)** | -183,695 | -125,816 |

Khoảng hậu nghiệm 95% của `L07`, `L09` và `L04` chồng lấn đáng kể. Vì vậy, việc `L07` đứng thứ nhất theo ước lượng điểm không đủ để kết luận `L07` vượt trội có ý nghĩa thống kê so với hai khu vực kế tiếp.

![Hình minh họa: Độ nhạy tau top 4](../results/tv3_figures/hinh-04-do-nhay-tau-top-4.png)  
*Hình 4. Độ nhạy $\log_{10}$ xác suất của top 4 theo $\tau = 5, 20$ và $50$.*

| Tham số $\tau$ | Thứ tự top 4 theo xác suất ước lượng |
| :---: | :--- |
| 5 | `L07` $\rightarrow$ `L09` $\rightarrow$ `L04` $\rightarrow$ `L15` |
| 20 | `L07` $\rightarrow$ `L09` $\rightarrow$ `L04` $\rightarrow$ `L15` |
| 50 | `L07` $\rightarrow$ `L09` $\rightarrow$ `L04` $\rightarrow$ `L15` |

Thứ tự top 4 hoàn toàn ổn định ở cả ba mức $\tau$ đã kiểm tra.

---

## 8. KIỂM TRA CHẤT LƯỢNG, GIỚI HẠN VÀ KHUYẾN NGHỊ

### 8.1. Kiểm tra chất lượng kết quả

| Bước | Số kiểm tra đạt | Nguồn artifact |
| :--- | :---: | :--- |
| Step 19 | 19/19 | `step19_consistency_checks.csv` |
| Step 20 | 27/27 | `step20_consistency_checks.csv` |
| Step 21 | 88/88 | `step21_consistency_checks.csv` |
| Step 22 v3 | 22/22 | `step22_v3_consistency_checks.csv` |
| Step 23 | 25/25 | `step23_consistency_checks.csv` (0 lỗi chặn; 0 cảnh báo) |

### 8.2. Giới hạn nghiên cứu
- Số phiên đo còn ít (2 phiên 5 phút/khu vực), hạn chế khả năng đại diện cho biến thiên theo ngày và khung giờ.
- Mô phỏng 30 phút là ngoại suy từ ma trận chuyển trạng thái ước lượng trên các phiên 5 phút dựa trên giả định tính dừng và tính Markov bậc một.
- Tiêu chí không có bất kỳ tick `Disconnected` nào trong 1.800 giây rất nghiêm ngặt; không tương đương trực tiếp với xác suất cuộc họp Zoom/Teams bị ngắt.
- Bốn phiên mất mạng gần trọn vẹn (`L13_PUB_MOR`, `L13_PUB_AFT`, `L10_PUB_AFT`, `L14_PUB_AFT`) tạo hiệu ứng gộp episode làm méo độ phân tán số đếm và làm hàng `Good` tại `L13` (cũng như `Weak` tại `L10`) phải dựa vào *prior*.
- Kiểm định pooled Exponential và *goodness-of-fit* NB2 bị bác bỏ; cần thận trọng khi diễn giải các mô hình đếm như cơ chế sinh dữ liệu đầy đủ.

### 8.3. Khuyến nghị cho nghiên cứu tiếp theo
- Tăng số phiên đo tại mỗi khu vực và thu thập thêm các phiên thực tế dài 30 phút để kiểm định trực tiếp dự báo Markov.
- Kết hợp ping với chỉ số chất lượng tầng ứng dụng (jitter, độ trễ cuộc gọi video, tỷ lệ mất gói theo luồng).
- Đánh giá mô hình Markov không đồng nhất theo thời gian hoặc *semi-Markov* khi thời gian lưu trú thực tế lệch khỏi phân phối hình học.

---

## 9. KẾT LUẬN

Với dữ liệu `UIT Public` gồm 30 phiên đo tại 15 khu vực (9.000 quan sát theo giây, 1.322 episode mất kết nối), phần phân tích TV3 đã mô tả đầy đủ động thái trạng thái bằng xích Markov và đặc trưng sự kiện mất kết nối bằng mô hình đếm/interarrival:
- Ma trận Markov tổng thể cho thấy xác suất ở `Good` thêm một giây là **35,50%**, tỷ trọng dừng của `Good` là **23,29%** và của `Disconnected` là **36,26%** (thời gian lưu trú kỳ vọng khoảng **2,482 giây**).
- Số episode mất kết nối theo phiên có hiện tượng quá phân tán mạnh ($\text{Fano} = 8,95$; giảm còn $3,49$ khi loại 4 phiên chết sóng). Mô hình NB2 cải thiện AIC vượt trội so với Poisson; trong đánh giá LOLO 14 *common folds*, **`NB2 Time + Crowd`** là mô hình dự báo cân bằng nhất ($\text{MAE} = 13,708$, $\text{Log-score} = -4,579$).
- Mô phỏng Markov 30 phút xác định **`L07` (Hội trường A)** có ước lượng điểm cao nhất, thứ hạng top 4 (`L07 → L09 → L04 → L15`) ổn định theo $\tau$, nhưng khoảng hậu nghiệm 95% của các vị trí đầu bảng chồng lấn nên chưa đủ cơ sở khẳng định `L07` vượt trội có ý nghĩa thống kê so với `L09` và `L04`.

---

## PHỤ LỤC A. THÔNG SỐ VÀ CÔNG THỨC

- **Markov:** $p_{ij} = P(X_{t+1} = j \mid X_t = i)$; phân phối dừng $\pi P = \pi$ với $\sum_i \pi_i = 1$; thời gian lưu trú kỳ vọng $E[T_i] = 1 / (1 - p_{ii})$.
- **Phân tán & Interarrival:** $\text{Fano} = \text{Var}(N) / E[N] = 394,6161 / 44,0667 = 8,9550$; $\Delta t_k = \text{start\_seq}_k - \text{start\_seq}_{k-1}$; $g_k = \text{start\_seq}_k - \text{end\_seq}_{k-1}$.
- **Partial pooling Dirichlet:**
  $$\hat{P}_{ij}^{(l)} = \frac{N_{ij}^{(l)} + \tau P_{ij}^{(-l)}}{N_i^{(l)} + \tau}$$
  với $P_{ij}^{(-l)}$ là *prior* gộp *leave-one-location-out* từ các khu vực còn lại; $\tau = 20$ (chính), $\tau = 5$ và $50$ (độ nhạy).
- **Xác suất sống sót 30 phút (thang log):** $P_0(1800) = \mu Q^{1800} \mathbf{1}$, báo cáo dưới dạng $z = \log_{10}(P)$.

---

## PHỤ LỤC B. NGUỒN KẾT QUẢ NỘI BỘ

| Nguồn | Nội dung sử dụng |
| :--- | :--- |
| `data/processed/wifi_markov_internet.csv` | 9.000 quan sát trạng thái theo giây; nguồn Markov |
| `data/processed/wifi_disconnect_events.csv` | 1.322 episode; `start_seq`, `end_seq` và audit interarrival |
| `data/processed/wifi_poisson_5min.csv` | Số episode trong 30 phiên 5 phút |
| `results/tv3_figures/tv3_step18_exponential_gof_timestamp/` | Kiểm định Exponential trên 1.291 khoảng timestamp hợp lệ |
| `results/tv3_figures/tv3_step19_stratified_poisson_timestamp_v2/` | So sánh thời điểm, khu vực theo exposure và conditional uniformity |
| `results/tv3_figures/tv3_step20_final_model_selection/` | Tổng hợp chọn mô hình và kiểm tra dữ liệu |
| `results/tv3_figures/tv3_step22_monte_carlo_30min_v3/` | Mô phỏng, ma trận khu vực, hậu nghiệm Dirichlet và độ nhạy $\tau$ |
| `results/tv3_figures/tv3_step23_final_report_integration/` | Tổng hợp kết quả, audit interarrival và các hình tổng hợp |


