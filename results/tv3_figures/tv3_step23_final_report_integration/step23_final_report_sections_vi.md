# TỔNG HỢP KẾT QUẢ PHÂN TÍCH TV3 – STEP 23



## 1. Dữ liệu nghiên cứu

Bộ dữ liệu gồm 30 phiên đo tại 15 khu vực, với 1322 episode mất kết nối. Phạm vi SSID là UIT Public. Các phân tích Markov sử dụng 9.000 quan sát một giây; một khoảng thời gian bất thường 44,627 giây được loại khỏi ước lượng chuyển trạng thái, còn dữ liệu quan sát gốc được giữ nguyên.



## 2. Định nghĩa interarrival

Interarrival trong Step 18 được xác định theo start-to-start: hiệu giữa start_seq của hai sự kiện liên tiếp trong cùng phiên. Audit tính lại được 1292 khoảng, trung bình 6.559598 giây. Cột inter_event_sec đo end-to-start, trung bình 5.288700 giây; cả 1292 giá trị đều khớp công thức này (số sai khác: 0). Hai đại lượng không thay thế cho nhau.



## 3. So sánh buổi sáng và buổi chiều

Trung bình tỷ lệ sự kiện mất kết nối là 10.423949 event/phút vào buổi sáng và 7.331136 event/phút vào buổi chiều; chênh lệch sáng-trừ-chiều là 3.092813. Kiểm định Wilcoxon signed-rank hai phía cho W=25.000, p=0.046826 (zero_method=wilcox, method=approx, continuity correction=False). Vì p <= 0,05, có bằng chứng thống kê về sự khác biệt giữa hai thời điểm ở mức ý nghĩa 5%.



## 4. Kiểm định interarrival theo phân phối mũ

Step 18 dùng 1292 khoảng interarrival start-to-start, với trung bình tính lại 6.559598 giây. Bootstrap p-value pooled được ghi nhận là 0.00019996; KS statistic=0.255798. Kết quả kiểm định cần được diễn giải theo đúng giả định mô hình và không đồng nghĩa mọi phiên/khu vực đều có cùng cường độ sự kiện.



## 5. Mô phỏng Markov 30 phút

Step 22 v3 ngoại suy xác suất không rơi vào trạng thái Disconnected trong 1.800 giây từ ma trận Markov theo khu vực. Các khu vực đứng đầu theo ước lượng điểm ở kịch bản bắt đầu từ Good là: L07 (log10 P=-146.112), L09 (log10 P=-151.635), L04 (log10 P=-152.761). Đây là xác suất theo mô hình, không phải xác suất đo trực tiếp trong phiên thực nghiệm 30 phút.

15/15 khu vực có 0 phiên sống sót trong 100,000 lần mô phỏng. Với 0 thành công/100,000 lần mô phỏng, cận trên chính xác một phía 95% theo Clopper-Pearson là 2.9956874e-05. Không được diễn giải tỷ lệ Monte Carlo bằng 0 thành xác suất toán học bằng 0. Dùng log10 xác suất Markov để biểu diễn các giá trị cực nhỏ.

Mức độ pooling tau được khảo sát tại 5, 20 và 50. Thứ tự top 4 có ổn định giữa các mức tau hay không: Có. Các hàng prior-only nằm tại: L10, L13. Những khu vực này cần được đánh dấu khi diễn giải do thiếu chuyển tiếp địa phương ở ít nhất một trạng thái.

Khoảng 95% được tạo từ phân phối hậu nghiệm Dirichlet của các hàng chuyển trạng thái; đây là khoảng tin cậy Bayes hậu nghiệm (credible interval), không gọi là khoảng tin cậy tần suất.



## 6. Kiểm tra chất lượng và giới hạn

Step 20: 27/27 checks đạt; Step 21: 88/88 checks đạt; Step 22 v3: 22/22 checks đạt.

Kiểm kê đệ quy Step 21 tìm thấy 27 file tổng cộng, gồm 12 file bảng và 13 file hình. Figure catalog khai báo 13 hình; số hình chưa tìm thấy là 0. Các hình thiếu: không có. Step 23 tạo các hình tổng hợp riêng trong thư mục đầu ra của mình; không ghi đè sản phẩm Step 21.

Mỗi khu vực chỉ có hai phiên đo 5 phút. Kết quả 30 phút là ngoại suy theo giả định Markov đồng nhất theo thời gian và không thay thế phép đo trực tiếp 30 phút. Tiêu chí không có bất kỳ tick Disconnected nào nghiêm ngặt hơn tiêu chí một cuộc gọi trực tuyến thực tế không bị ngắt.



## 7. Tệp đầu ra Step 23

Các bảng CSV và hình PNG trong thư mục tv3_step23_final_report_integration là sản phẩm tổng hợp. Không có dữ liệu gốc hoặc kết quả Step 18–22 nào bị ghi đè.