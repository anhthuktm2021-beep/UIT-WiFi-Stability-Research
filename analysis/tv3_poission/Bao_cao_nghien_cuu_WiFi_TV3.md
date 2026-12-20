# BÁO CÁO KẾT QUẢ NGHIÊN CỨU

# MÔ HÌNH HÓA SỰ CHẬP CHỜN CỦA WI-FI BẰNG XÍCH MARKOV VÀ QUÁ TRÌNH POISSON

*Trường hợp các khu vực tại trường – Phần phân tích TV3*

**Phạm vi dữ liệu:** UIT Public  
30 phiên đo · 15 khu vực · 9.000 quan sát theo giây

**Bản tổng hợp kết quả TV3**  
**Ngày lập:** 20/12/2026

---


# TÓM TẮT

Báo cáo tổng hợp kết quả phân tích của thành viên TV3 trong đề tài mô hình hóa sự chập chờn Wi-Fi bằng xích Markov và quá trình Poisson. Phạm vi dữ liệu được giới hạn ở SSID UIT Public, gồm 30 phiên đo, mỗi phiên 5 phút, tại 15 khu vực; mỗi khu vực có hai phiên đo. Bộ dữ liệu Markov có 9.000 quan sát theo giây và dữ liệu sự kiện ghi nhận 1.322 episode mất kết nối.

Phân tích cho thấy số episode mất kết nối theo phiên có mức phân tán lớn: trung bình 44,07 episode/5 phút, phương sai mẫu 394,62 và Fano factor 8,95. Mức phương sai lớn hơn trung bình cho thấy giả định Poisson đồng nhất đơn giản không mô tả tốt biến thiên số sự kiện giữa các phiên. Kiểm định Exponential pooled trên 1.292 khoảng interarrival start-to-start cũng bị bác bỏ (KS = 0,2628; bootstrap p = 0,0002).

Kiểm định Wilcoxon ghép cặp giữa buổi sáng và buổi chiều cho p = 0,05347, lớn hơn 0,05; do đó chưa đủ bằng chứng thống kê về khác biệt ở mức ý nghĩa 5%. Kiểm định Kruskal–Wallis theo khu vực cho p = 0,78666; nghiên cứu chưa phát hiện bằng chứng về khác biệt tỷ lệ sự kiện giữa các khu vực, nhưng mỗi khu vực chỉ có hai phiên đo nên sức mạnh kiểm định còn hạn chế.

Ma trận Markov tổng thể cho xác suất Good chuyển sang Good ở giây kế tiếp là 0,3550. Phân phối dừng ước lượng cho tỷ trọng Good khoảng 23,29%, Fair 30,06%, Weak 10,40% và Disconnected 36,26%. Mô phỏng Markov 30 phút theo khu vực cho ước lượng điểm cao nhất tại L07; tuy nhiên khoảng hậu nghiệm của các khu vực đầu bảng chồng lấn lớn, vì vậy chưa thể khẳng định L07 vượt trội có ý nghĩa so với L09 và L04.


| Kết luận chính<br>Dữ liệu thể hiện biến thiên mất kết nối đáng kể giữa các phiên; mô hình Poisson/Exponential đơn giản không được dữ liệu pooled ủng hộ. Markov cung cấp một mô hình trạng thái và ngoại suy 30 phút, nhưng kết quả rất nhạy với định nghĩa “không có bất kỳ tick Disconnected nào” và cần được diễn giải như dự báo mô hình, không phải phép đo trực tiếp cuộc họp trực tuyến 30 phút. |
| --- |


# MỤC LỤC

- 1. Bối cảnh và câu hỏi nghiên cứu
- 2. Dữ liệu và quy trình tiền xử lý
- 3. Phương pháp phân tích
- 4. Kết quả xích Markov
- 5. Kết quả quá trình Poisson và Negative Binomial
- 6. Kiểm định thời gian và khác biệt khu vực
- 7. Mô phỏng Monte Carlo 30 phút
- 8. Kiểm tra chất lượng, giới hạn và khuyến nghị
- 9. Kết luận
- Phụ lục A. Thông số và công thức
- Phụ lục B. Nguồn kết quả nội bộ và trạng thái kiểm tra

# 1. BỐI CẢNH VÀ CÂU HỎI NGHIÊN CỨU

Wi-Fi có thể thay đổi chất lượng theo thời gian và theo vị trí sử dụng. Các lần mất gói, độ trễ cao hoặc mất kết nối liên tiếp có thể làm giảm trải nghiệm sử dụng mạng. Trong phạm vi phần việc TV3, nghiên cứu sử dụng dữ liệu ping Internet qua SSID UIT Public để mô tả trạng thái kết nối, số episode mất kết nối và khả năng duy trì trạng thái không mất kết nối trong một khoảng thời gian dài hơn cửa sổ đo.


## 1.1. Mục tiêu

- Mô tả sự chuyển đổi giữa bốn trạng thái chất lượng kết nối: Good, Fair, Weak và Disconnected.
- Ước lượng phân phối dài hạn của các trạng thái, xác suất duy trì trạng thái và thời gian lưu trú trung bình.
- Đánh giá mức độ phù hợp của mô hình Poisson/Exponential đối với số lần mất kết nối và thời gian giữa các episode.
- Kiểm tra khác biệt theo thời điểm trong ngày và theo khu vực.
- Ngoại suy theo mô hình Markov khả năng không xuất hiện trạng thái Disconnected trong 30 phút.

## 1.2. Câu hỏi nghiên cứu và câu trả lời tóm tắt


| Câu hỏi | Kết quả tóm tắt |
| --- | --- |
| Nếu hiện tại ở Good, xác suất giây tiếp theo vẫn Good là bao nhiêu? | 0,3550 (35,50%) theo ma trận Markov tổng thể. |
| Tỷ trọng Good dài hạn là bao nhiêu? | Khoảng 23,29% theo phân phối dừng ước lượng. |
| Xác suất không có tick Disconnected trong 30 phút theo khu vực? | Cực nhỏ theo mô hình; L07 có ước lượng điểm cao nhất. Xem bảng log10 ở Chương 7. |
| Khu vực nào ổn định nhất? | L07 đứng đầu theo ước lượng điểm, nhưng chưa đủ bằng chứng phân biệt chắc chắn với L09 và L04. |


# 2. DỮ LIỆU VÀ QUY TRÌNH TIỀN XỬ LÝ


## 2.1. Phạm vi và quy mô dữ liệu


| Chỉ tiêu | Giá trị |
| --- | --- |
| SSID phân tích | UIT Public |
| Số phiên đo | 30 |
| Thời lượng kế hoạch mỗi phiên | 5 phút (300 giây) |
| Số khu vực | 15 |
| Số phiên tại mỗi khu vực | 2 |
| Số quan sát Markov | 9.000 |
| Số episode mất kết nối | 1.322 |
| Số dòng sự kiện có khoảng interarrival hợp lệ | 1.292 |

Mỗi phiên gồm 300 tick quan sát một giây. Tổng cộng 30 × 300 = 9.000 quan sát. Dữ liệu được lọc theo SSID UIT Public; trường target_ip trong dữ liệu ghi nhận đích ping 1.1.1.1. Mỗi khu vực có hai phiên đo; do đó các so sánh theo khu vực cần được xem là thăm dò, không phải đánh giá có độ bao phủ thời gian cao.


## 2.2. Định nghĩa episode mất kết nối

Một episode mất kết nối là một đoạn liên tiếp mà trạng thái được ghi nhận là Disconnected. Trong file wifi_disconnect_events.csv, mỗi episode có start_seq, end_seq, start_timestamp và duration_sec. Vì vậy, số episode không đồng nhất với số tick Disconnected: một episode có thể kéo dài qua nhiều tick.


## 2.3. Kiểm tra khoảng thời gian bất thường

Trong chuỗi Markov có một khoảng thời gian giữa hai timestamp liên tiếp dài 44,627 giây tại phiên L08_PUB_MOR, giữa sequence 272 và 273. Khoảng này được loại khỏi ước lượng chuyển trạng thái để không xem hai quan sát cách xa gần 45 giây như một bước chuyển trong một giây. Dữ liệu quan sát gốc vẫn được giữ nguyên. Kết quả còn 8.969 chuyển tiếp hợp lệ trên tổng số 8.970 cặp liên tiếp có thể có trong 30 phiên.


## 2.4. Định nghĩa interarrival và idle gap

Hai đại lượng thời gian được phân biệt rõ:

- Interarrival start-to-start: hiệu giữa start_seq của episode hiện tại và start_seq của episode ngay trước đó trong cùng phiên. Đây là đại lượng Step 18 sử dụng để kiểm định thời gian giữa các lần xuất hiện sự kiện.
- Idle gap end-to-start: hiệu giữa start_seq của episode hiện tại và end_seq của episode ngay trước đó. Đại lượng này đo thời gian kết nối không ở trạng thái mất kết nối giữa hai episode.

| Đại lượng | Số khoảng | Trung bình | Audit |
| --- | --- | --- | --- |
| Start-to-start interarrival | 1.292 | 6,559598 giây | Dùng trong Step 18 |
| End-to-start idle gap | 1.292 | 5,288700 giây | 1.292/1.292 giá trị khớp; 0 sai khác |

Audit độc lập xác nhận toàn bộ 1.292 giá trị inter_event_sec khớp với công thức end-to-start. Không có lý do thay thế interarrival start-to-start bằng inter_event_sec; hai cột đo hai khoảng thời gian khác nhau.


# 3. PHƯƠNG PHÁP PHÂN TÍCH


## 3.1. Xích Markov rời rạc

Gọi X_t là trạng thái Wi-Fi tại giây t. Xích Markov bậc một giả định phân phối X_(t+1) chỉ phụ thuộc X_t, với ma trận chuyển P có phần tử p_ij = P(X_(t+1)=j | X_t=i). Bốn trạng thái được đọc trực tiếp từ cột status trong dữ liệu đã xử lý: Good, Fair, Weak và Disconnected.

Phân phối dừng π thỏa mãn πP = π và tổng các thành phần bằng 1. Nếu trạng thái i có xác suất ở lại p_ii, thời gian lưu trú kỳ vọng trong trạng thái đó theo mô hình hình học là 1/(1-p_ii) tick. Vì dữ liệu lấy mẫu theo giây, đơn vị thời gian lưu trú là giây.


## 3.2. Quá trình Poisson và phân phối mũ

Nếu số sự kiện trong khoảng thời gian t tuân theo Poisson đồng nhất thì N(t) ~ Poisson(λt), E[N(t)] = Var[N(t)] = λt. Thời gian giữa các sự kiện có mật độ mũ f(x) = λ exp(−λx), x ≥ 0. Các giả định này được đánh giá qua độ phân tán số sự kiện theo phiên, kiểm định goodness-of-fit và kiểm tra tính đồng nhất có điều kiện.


## 3.3. Negative Binomial NB2

Mô hình NB2 được xét như một lựa chọn cho dữ liệu đếm có phương sai lớn hơn trung bình. Với tham số trung bình μ và tham số phân tán α, dạng NB2 thường được biểu diễn qua Var(N|X) = μ + αμ². Hệ số alpha biểu diễn mức độ phân tán bổ sung so với Poisson. AIC/BIC được dùng để so sánh độ phù hợp tương đối; kiểm định goodness-of-fit và đánh giá ngoài mẫu theo Leave-One-Location-Out (LOLO) được dùng để tránh chỉ dựa vào AIC.


## 3.4. Kiểm định thống kê

- Wilcoxon signed-rank hai phía: so sánh tỷ lệ sự kiện trung bình theo cặp khu vực giữa buổi sáng và buổi chiều.
- Kruskal–Wallis: kiểm tra khác biệt tỷ lệ sự kiện giữa 15 khu vực.
- Kiểm định uniformity có điều kiện ở cấp phiên: dùng mô phỏng và hiệu chỉnh Holm cho nhiều phép kiểm định.
- Bootstrap goodness-of-fit: đánh giá giả thuyết phân phối mũ và các mô hình đếm.

## 3.5. Mô phỏng Markov 30 phút

Mục tiêu mô phỏng là xác suất không xuất hiện trạng thái Disconnected trong 1.800 giây. Nếu Q là ma trận con 3×3 gồm các chuyển tiếp giữa Good, Fair và Weak (không gồm Disconnected), xác suất sống sót theo Markov có dạng P₀(1800) = μQ^1800 1, trong đó μ là phân phối trạng thái ban đầu trên ba trạng thái không mất kết nối và 1 là vector đơn vị. Hai kịch bản trạng thái ban đầu được xét: bắt đầu từ Good và bắt đầu theo phân phối trạng thái quan sát tại khu vực. Phân tích v3 sử dụng partial pooling Dirichlet với tau = 20 làm cấu hình chính, đồng thời kiểm tra độ nhạy tại tau = 5 và tau = 50. Xác suất cực nhỏ được trình bày trên thang log10 để tránh underflow.


# 4. KẾT QUẢ XÍCH MARKOV


## 4.1. Ma trận chuyển trạng thái tổng thể

Ma trận dưới đây được tổng hợp từ kết quả Step 10. Mỗi hàng là trạng thái hiện tại, mỗi cột là trạng thái ở giây tiếp theo. Các hàng có tổng xấp xỉ 1.


| Hiện tại → Tiếp theo | Good | Fair | Weak | Disconnected |
| --- | --- | --- | --- | --- |
| Good | 0.3550 | 0.3311 | 0.1062 | 0.2077 |
| Fair | 0.2548 | 0.3938 | 0.1118 | 0.2396 |
| Weak | 0.2431 | 0.3028 | 0.2068 | 0.2473 |
| Disconnected | 0.1333 | 0.2031 | 0.0665 | 0.5971 |


![Hình minh họa: hinh 01 ma tran chuyen trang thai markov](./assets/hinh-01-ma-tran-chuyen-trang-thai-markov.png)


*Hình 1. Ma trận xác suất chuyển trạng thái Markov tổng thể.*


## 4.2. Xác suất duy trì trạng thái Good

Khi trạng thái hiện tại là Good, xác suất giây tiếp theo vẫn ở Good là P(Good→Good) = 0.355024, tương đương 35.50%. Đây là xác suất “tiếp tục ở trạng thái Good”, không đồng nghĩa với xác suất “không mất kết nối”. Xác suất chuyển từ Good sang Disconnected ở giây kế tiếp là 0.207656 (20.77%). Xác suất ở giây kế tiếp vẫn thuộc một trong ba trạng thái không mất kết nối (Good/Fair/Weak) là 0.792344 (79.23%).


## 4.3. Phân phối dừng


| Trạng thái | Phân phối trạng thái ban đầu quan sát | Phân phối dừng Markov |
| --- | --- | --- |
| Good | 23.33% | 23.29% |
| Fair | 23.33% | 30.06% |
| Weak | 16.67% | 10.40% |
| Disconnected | 36.67% | 36.26% |


![Hình minh họa: hinh 02 phan phoi dung markov](./assets/hinh-02-phan-phoi-dung-markov.png)


*Hình 2. Phân phối dừng ước lượng của chuỗi Markov tổng thể.*

Theo phân phối dừng, tỷ trọng dài hạn ước lượng của Good là 23.29%; Fair là 30.06%; Weak là 10.40% và Disconnected là 36.26%. Tổng tỷ trọng ba trạng thái không mất kết nối là 63.74%. Đây là đặc tính dài hạn suy ra từ ma trận chuyển trạng thái, không phải tỷ lệ đếm trực tiếp trong một phiên cụ thể.


## 4.4. Thời gian lưu trú trung bình


| Trạng thái | Xác suất ở lại p_ii | Thời gian lưu trú kỳ vọng |
| --- | --- | --- |
| Good | 0.3550 | 1.550 giây |
| Fair | 0.3938 | 1.650 giây |
| Weak | 0.2068 | 1.261 giây |
| Disconnected | 0.5971 | 2.482 giây |

Theo mô hình rời rạc lấy mẫu mỗi giây, trạng thái Disconnected có xác suất tự duy trì cao nhất (0,5971) và thời gian lưu trú kỳ vọng dài nhất, khoảng 2,482 giây. Các thời gian trên là kỳ vọng hình học từ ma trận Markov; chúng không phải thời lượng episode trung bình được tính trực tiếp từ file sự kiện.


# 5. KẾT QUẢ QUÁ TRÌNH POISSON VÀ NEGATIVE BINOMIAL


## 5.1. Phân tán số episode theo phiên


| Chỉ tiêu | Giá trị | Diễn giải |
| --- | --- | --- |
| Số phiên | 30 | Mỗi phiên 5 phút |
| Tổng episode mất kết nối | 1.322 | Trên toàn bộ 30 phiên |
| Trung bình episode/phiên | 44,0667 | Trung bình số đếm mỗi cửa sổ 5 phút |
| Phương sai mẫu | 394,6161 | ddof = 1 |
| Fano factor | 8,95498 | Phương sai / trung bình; lớn hơn 1 |

Fano factor bằng khoảng 8,95 cho thấy phương sai số sự kiện giữa các phiên lớn gần chín lần trung bình. Đây là dấu hiệu overdispersion ở cấp số đếm theo phiên, không phù hợp với giả định equidispersion của Poisson đồng nhất đơn giản. Kết quả gợi ý cần xét biến thiên cường độ giữa phiên, thời điểm, mật độ người hoặc điều kiện môi trường.


## 5.2. So sánh Poisson và NB2


| Mô hình | AIC | BIC | Log-likelihood / alpha |
| --- | --- | --- | --- |
| Poisson (mô hình đếm) | 507,1617 | Không ghi nhận trong nguồn tổng hợp | Không ghi nhận trong nguồn tổng hợp |
| NB2 baseline | 280,6913 | 283,4937 | LL = -138,3457; alpha = 0,3650 |
| NB2 Time + Crowd + Environment | 268,1282 | Không trích đủ trong bản tổng hợp | alpha = 0,1539 |

AIC của NB2 thấp hơn Poisson trong các kết quả được tổng hợp, cho thấy NB2 cải thiện độ phù hợp tương đối khi xét overdispersion. Tuy nhiên, kiểm định goodness-of-fit NB2 ở các bước 12/15 vẫn bị bác bỏ. Do đó, NB2 không được xem là mô hình mô tả hoàn hảo toàn bộ phân phối số sự kiện.


## 5.3. Đánh giá dự báo LOLO


| Mô hình | MAE kiểm tra trung bình | Log-score kiểm tra trung bình | Ghi chú |
| --- | --- | --- | --- |
| NB2 baseline | 16,226 | -4,825 | Mốc so sánh |
| NB2 Time + Crowd | 15,423 | -4,835 | Ứng viên dự báo cạnh tranh |
| NB2 Time + Crowd + Environment | 13,656 | -4,693 | Có giới hạn do fold Basement L13 |

Kết quả LOLO được tính trên 14 common folds. Mô hình có biến môi trường cho MAE trung bình thấp nhất trong bảng tổng hợp, nhưng fold khi giữ lại Basement L13 không thực hiện được. Vì vậy, chưa nên kết luận chắc chắn rằng bổ sung biến môi trường tạo ra cải thiện tổng quát. Step 20 chọn NB2 Time + Crowd làm ứng viên dự báo cạnh tranh, đồng thời không xem bằng chứng cải thiện của biến môi trường là quyết định.


# 6. KIỂM ĐỊNH THỜI GIAN VÀ KHÁC BIỆT KHU VỰC


## 6.1. Kiểm định phân phối mũ cho interarrival


| Chỉ tiêu | Kết quả |
| --- | --- |
| Số interarrival pooled | 1.292 |
| Trung bình interarrival | 6,559598 giây |
| Hệ số biến thiên (CV) | 1,700234 |
| Cường độ ước lượng lambda | 0,152448 sự kiện/giây |
| KS statistic | 0,262801 |
| Bootstrap p-value | 0,00019996 |

Bootstrap p-value nhỏ hơn 0,05 nên bác bỏ giả thuyết pooled interarrival tuân theo phân phối mũ với tham số được ước lượng. CV lớn hơn 1 cũng phản ánh mức biến thiên mạnh. Kết quả này là kiểm định trên dữ liệu pooled; nó không chứng minh mọi phiên hoặc mọi khu vực đều có cùng cường độ sự kiện. Tính không đồng nhất giữa phiên/khu vực có thể góp phần làm phân phối gộp lệch khỏi mô hình mũ đơn giản.


## 6.2. Kiểm tra uniformity có điều kiện theo phiên

Step 19 dùng mô phỏng 9.999 lần, seed 42, p-value hiệu chỉnh kiểu plus-one và Holm–Bonferroni. Có 28 phiên đủ điều kiện kiểm định; hai phiên L10_PUB_AFT và L13_PUB_AFT không đủ số sự kiện (mỗi phiên có 2 episode). Sau hiệu chỉnh Holm, không có phiên nào trong 28 phiên bị bác bỏ giả thuyết uniformity có điều kiện. Không bác bỏ ở các kiểm định này không đồng nghĩa đã chứng minh toàn bộ quá trình là Poisson đồng nhất.


## 6.3. So sánh buổi sáng và buổi chiều


| Chỉ tiêu | Giá trị |
| --- | --- |
| Số khu vực ghép cặp | 15 |
| Tỷ lệ trung bình buổi sáng | 10,3200 episode/phút |
| Tỷ lệ trung bình buổi chiều | 7,3067 episode/phút |
| Chênh lệch sáng – chiều | 3,0133 episode/phút |
| Wilcoxon statistic | 26,0 |
| Wilcoxon p-value | 0,053474 |

Kiểm định Wilcoxon signed-rank hai phía sử dụng zero_method = wilcox, method = approx và correction = False. Vì p = 0,053474 lớn hơn mức ý nghĩa 0,05, chưa đủ bằng chứng để kết luận tỷ lệ sự kiện giữa buổi sáng và buổi chiều khác nhau có ý nghĩa thống kê. Tỷ lệ quan sát trung bình buổi sáng cao hơn về mặt mô tả, nhưng không nên diễn giải chênh lệch này như một hiệu ứng đã được xác nhận.


## 6.4. Khác biệt giữa các khu vực

Kiểm định Kruskal–Wallis cho 15 khu vực có thống kê H = 9,659126 và p = 0,786657. Ở mức ý nghĩa 5%, nghiên cứu không bác bỏ giả thuyết không có khác biệt phân phối tỷ lệ sự kiện giữa các khu vực. Tuy nhiên, mỗi khu vực chỉ có hai phiên đo; kết quả không có ý nghĩa thống kê có thể phản ánh sức mạnh kiểm định hạn chế, không phải bằng chứng rằng các khu vực giống hệt nhau.


# 7. MÔ PHỎNG MARKOV 30 PHÚT


## 7.1. Tiêu chí thành công và cấu hình

Một đường mô phỏng được xem là không gián đoạn theo định nghĩa nghiên cứu nếu trong toàn bộ 1.800 tick không xuất hiện trạng thái Disconnected. Đây là tiêu chí nghiêm ngặt hơn đáng kể so với việc một ứng dụng họp trực tuyến không bị ngắt phiên. Mỗi khu vực được mô phỏng 100.000 đường cho từng kịch bản trạng thái ban đầu. Kết quả dùng ma trận theo khu vực đã ước lượng bằng partial pooling Dirichlet, tau = 20.


## 7.2. Xác suất ước lượng theo khu vực

Vì xác suất dự báo cực nhỏ, bảng dưới trình bày log10(P). Giá trị -146,112 có nghĩa xác suất xấp xỉ 10^(-146,112), không phải -146%. Giá trị càng gần 0 thì xác suất theo mô hình càng lớn.


| Hạng | Khu vực | log10(P) – start Good | Ghi chú |
| --- | --- | --- | --- |
| 1 | L07 | -146.112 | Top 4 ổn định theo tau |
| 2 | L09 | -151.635 | Top 4 ổn định theo tau |
| 3 | L04 | -152.761 | Top 4 ổn định theo tau |
| 4 | L15 | -160.153 | Top 4 ổn định theo tau |
| 5 | L11 | -169.047 |  |
| 6 | L05 | -169.826 |  |
| 7 | L02 | -187.034 |  |
| 8 | L03 | -197.864 |  |
| 9 | L12 | -205.677 |  |
| 10 | L01 | -209.474 |  |
| 11 | L06 | -229.767 |  |
| 12 | L13 | -261.468 | Prior-only một hàng |
| 13 | L10 | -315.501 | Prior-only một hàng |
| 14 | L14 | -332.701 |  |
| 15 | L08 | -659.338 |  |


![Hình minh họa: hinh 03 xac suat khong disconnected 30 phut](./assets/hinh-03-xac-suat-khong-disconnected-30-phut.png)


*Hình 3. Log10 xác suất không vào Disconnected trong 30 phút, tau = 20, bắt đầu từ Good.*

L07 đứng đầu theo ước lượng điểm với log10(P) = -146,112; tiếp theo là L09 (-151,635), L04 (-152,761) và L15 (-160,153). L10 có hàng Weak prior-only; L13 có hàng Good prior-only do không có chuyển tiếp địa phương từ các trạng thái tương ứng. Cần gắn cờ hai khu vực này khi diễn giải.


## 7.3. Mô phỏng Monte Carlo và giới hạn độ phân giải

Trong kịch bản bắt đầu từ Good, cả 15 khu vực đều không ghi nhận đường sống sót trong 100.000 lần mô phỏng mỗi khu vực. Tỷ lệ thực nghiệm Monte Carlo bằng 0 trong mẫu mô phỏng, nhưng điều này không chứng minh xác suất toán học bằng 0. Độ phân giải tần suất của phép mô phỏng là 1/100.000 = 0,00001, trong khi xác suất Markov theo log10 ở các khu vực đứng đầu có bậc cực nhỏ hơn nhiều. Do đó, phép mô phỏng trực tiếp không đủ để ước lượng các xác suất này; kết quả log-domain từ ma trận Markov được dùng để biểu diễn xác suất mô hình.


## 7.4. Bất định hậu nghiệm và độ nhạy tau


| Khu vực | Cận dưới hậu nghiệm 95% log10(P) | Cận trên hậu nghiệm 95% log10(P) |
| --- | --- | --- |
| L07 | -176,946 | -117,780 |
| L09 | -183,998 | -123,309 |
| L04 | -183,695 | -125,816 |

Khoảng hậu nghiệm 95% của L07, L09 và L04 chồng lấn đáng kể. Vì vậy, việc L07 đứng thứ nhất theo ước lượng điểm không đủ để kết luận L07 tốt hơn có ý nghĩa thống kê so với các khu vực đứng tiếp theo.


![Hình minh họa: hinh 04 do nhay tau top 4](./assets/hinh-04-do-nhay-tau-top-4.png)


*Hình 4. Độ nhạy log10 xác suất của top 4 theo tau = 5, 20 và 50.*


| Tau | Thứ tự top 4 theo xác suất ước lượng |
| --- | --- |
| 5 | L07 → L09 → L04 → L15 |
| 20 | L07 → L09 → L04 → L15 |
| 50 | L07 → L09 → L04 → L15 |

Thứ tự top 4 không thay đổi ở cả ba mức tau đã kiểm tra. Đây là bằng chứng về tính ổn định thứ hạng đối với lựa chọn mức pooling trong khoảng đã xét; không thay thế cho đánh giá bất định giữa các khu vực hoặc mở rộng độ bao phủ dữ liệu.


# 8. KIỂM TRA CHẤT LƯỢNG, GIỚI HẠN VÀ KHUYẾN NGHỊ


## 8.1. Kiểm tra chất lượng kết quả


| Bước | Số kiểm tra đạt | Tình trạng |
| --- | --- | --- |
| Step 19 | 7/7 | Đạt |
| Step 20 | 27/27 | Đạt |
| Step 21 | 88/88 | Đạt; cần lưu ý tệp bảng/hình gốc không còn trong thư mục được kiểm kê |
| Step 22 v3 | 22/22 | Đạt |
| Step 23 | 21/22 | 0 lỗi chặn; 1 cảnh báo về sản phẩm Step 21 không hiện diện |

Step 21 đã báo cáo 88/88 checks đạt, nhưng tại thời điểm kiểm kê thư mục chỉ còn step21_consistency_checks.csv và step21_report_notes.txt. Do đó, báo cáo này không khẳng định các hình/bảng Step 21 cũ vẫn tồn tại. Các hình tổng hợp được dựng lại cho báo cáo này từ nguồn Step 18–22 và kết quả Step 23.


## 8.2. Giới hạn nghiên cứu

- Số phiên đo còn ít: chỉ hai phiên 5 phút cho mỗi khu vực. Điều này hạn chế khả năng đại diện cho biến thiên theo ngày, thời điểm và mức độ đông người.
- Mô phỏng 30 phút là ngoại suy từ ma trận chuyển trạng thái ước lượng trên các phiên 5 phút, dựa trên giả định tính đồng nhất theo thời gian và tính Markov bậc một.
- Tiêu chí không có bất kỳ tick Disconnected nào trong 1.800 giây rất nghiêm ngặt; nó không tương đương trực tiếp với xác suất một cuộc họp Zoom/Teams bị ngắt.
- Một số hàng chuyển trạng thái tại L10 và L13 không có dữ liệu địa phương; mô hình partial pooling phải dựa hoàn toàn vào prior ở các hàng đó.
- Kiểm định pooled Exponential và goodness-of-fit NB2 bị bác bỏ; cần thận trọng khi diễn giải Poisson/Exponential như mô hình sinh dữ liệu đầy đủ.
- Các ngưỡng độ trễ dùng để phân loại Good/Fair/Weak chưa được trích nguyên văn trong các bảng kết quả tổng hợp hiện có; cần đối chiếu script tiền xử lý trước khi nộp.
- Mã khu vực L01–L15 chưa được ánh xạ sang tên địa điểm cụ thể trong tài liệu đầu vào của báo cáo này.

## 8.3. Khuyến nghị cho nghiên cứu tiếp theo

- Tăng số phiên đo tại mỗi khu vực và thu thập vào nhiều ngày, khung giờ, mức độ đông người khác nhau.
- Bổ sung các phiên đo thực tế dài 30 phút để kiểm định trực tiếp dự báo Markov.
- Kết hợp ping với phép đo ứng dụng thực tế (cuộc gọi video, độ trễ/jitter, packet loss theo luồng) để liên hệ trạng thái mạng với trải nghiệm người dùng.
- Đánh giá mô hình Markov không đồng nhất theo thời gian hoặc mô hình semi-Markov nếu thời gian lưu trú thực tế không phù hợp giả định hình học.
- Tiếp tục dùng mô hình đếm có overdispersion và đánh giá ngoài mẫu theo vị trí; cân nhắc mô hình phân cấp khi có đủ phiên đo.

# 9. KẾT LUẬN

Với dữ liệu UIT Public gồm 30 phiên đo tại 15 khu vực, phần phân tích TV3 đã mô tả được trạng thái kết nối bằng xích Markov và đặc trưng sự kiện mất kết nối bằng các mô hình đếm/thời gian giữa sự kiện. Ma trận Markov tổng thể cho thấy xác suất ở Good thêm một giây là 35,50%, trong khi tỷ trọng dài hạn ước lượng của Good là 23,29%. Trạng thái Disconnected có tỷ trọng dừng 36,26% và thời gian lưu trú kỳ vọng khoảng 2,482 giây theo mô hình.

Ở phần mô hình đếm, phương sai số episode theo phiên lớn hơn đáng kể trung bình (Fano = 8,95), và kiểm định pooled Exponential bị bác bỏ. NB2 cải thiện AIC so với Poisson nhưng goodness-of-fit của NB2 vẫn bị bác bỏ; vì vậy không có một mô hình đơn giản nào được xem là mô tả hoàn hảo toàn bộ dữ liệu. Kiểm định Wilcoxon và Kruskal–Wallis chưa phát hiện khác biệt có ý nghĩa ở mức 5%, song số phiên tại mỗi khu vực còn hạn chế.

Mô phỏng Markov 30 phút cho L07 xác suất ước lượng điểm cao nhất; thứ hạng top 4 ổn định khi thay đổi tau từ 5 đến 50. Tuy nhiên, khoảng hậu nghiệm của các khu vực đầu bảng chồng lấn và tiêu chí sống sót rất nghiêm ngặt. Kết quả nên được trình bày như dự báo theo mô hình có giới hạn, không phải phép đo trực tiếp chất lượng cuộc họp trực tuyến 30 phút.


| Kết luận sử dụng trong báo cáo<br>Có thể nêu L07 là khu vực có xác suất ước lượng cao nhất theo mô hình trong dữ liệu hiện có. Không nên kết luận L07 vượt trội có ý nghĩa thống kê so với L09 hoặc L04. Cần bổ sung phép đo dài hơn và nhiều phiên hơn trước khi đưa ra khuyến nghị vận hành chắc chắn. |
| --- |


# PHỤ LỤC A. THÔNG SỐ VÀ CÔNG THỨC


## A1. Công thức Markov

Xác suất chuyển trạng thái: p_ij = P(X_(t+1)=j | X_t=i).

Phân phối dừng: πP = π; tổng_i π_i = 1.

Thời gian lưu trú kỳ vọng trong trạng thái i: E[T_i] = 1/(1-p_ii) (đơn vị tick, ở đây một tick bằng một giây).


## A2. Công thức phân tán và interarrival

Fano factor theo phiên: F = Var(N) / E[N]. Với dữ liệu này, F = 394,616092 / 44,066667 = 8,954979.

Interarrival start-to-start: Δt_k = start_seq_k − start_seq_(k−1).

Idle gap end-to-start: g_k = start_seq_k − end_seq_(k−1).


## A3. Partial pooling Dirichlet

Với khu vực l và hàng trạng thái i, ước lượng kết hợp có dạng: P_hat_ij^(l) = (N_ij^(l) + tau × P_ij^(-l)) / (N_i^(l) + tau). P_ij^(-l) là prior gộp leave-one-location-out từ các khu vực còn lại. Nếu N_i^(l)=0, hàng đó là prior-only. Cấu hình chính tau=20; phân tích độ nhạy tau=5 và tau=50.


## A4. Thang logarit

Xác suất sống sót trong 1.800 bước: P₀(1800) = μQ^1800 1, với Q là ma trận chuyển giữa ba trạng thái không mất kết nối. Nếu báo cáo log10(P) = z thì xác suất được biểu diễn là P = 10^z. Thang log giúp giữ thông tin khi P quá nhỏ để biểu diễn ổn định bằng số thực dấu phẩy động thông thường.


# PHỤ LỤC B. NGUỒN KẾT QUẢ NỘI BỘ VÀ KIỂM TRA


| Nguồn | Nội dung sử dụng |
| --- | --- |
| data/processed/wifi_markov_internet.csv | 9.000 quan sát trạng thái theo giây; nguồn Markov |
| data/processed/wifi_disconnect_events.csv | 1.322 episode; start/end sequence và audit interarrival |
| data/processed/wifi_poisson_5min.csv | Số episode trong 30 phiên 5 phút |
| results/tv3_step18_exponential_gof/ | Kiểm định Exponential pooled/theo phiên/theo khu vực |
| results/tv3_step19_stratified_poisson/ | So sánh thời điểm, khu vực, conditional uniformity |
| results/tv3_step20_final_model_selection/ | Tổng hợp chọn mô hình và kiểm tra dữ liệu |
| results/tv3_step21_report_visuals/ | 88 kiểm tra; các sản phẩm bảng/hình gốc không còn trong inventory |
| results/tv3_step22_monte_carlo_30min_v3/ | Mô phỏng, ma trận theo khu vực, hậu nghiệm Dirichlet và độ nhạy tau |
| results/tv3_step23_final_report_integration/ | Tổng hợp kết quả, audit interarrival và các hình tổng hợp |


## B3. Các thông tin cần đối chiếu trước khi nộp

- Bổ sung bảng ngưỡng latency cụ thể được dùng để gán Good, Fair, Weak và Disconnected từ script tiền xử lý.
- Thay mã L01–L15 bằng tên địa điểm/khu vực thực tế theo sơ đồ lấy mẫu của nhóm; không tự suy đoán tên địa điểm từ mã.
- Đối chiếu lại số hiệu bảng/hình và quy định định dạng của giảng viên hoặc mẫu báo cáo môn học.
