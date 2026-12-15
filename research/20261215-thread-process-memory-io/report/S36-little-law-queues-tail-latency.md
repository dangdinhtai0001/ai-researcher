# S36 — Định luật Little, hàng đợi và đuôi độ trễ

## Mục tiêu học
- Tính được số mục đồng thời trong hệ từ λ và W bằng định luật Little, rồi suy ra kích thước pool cần thiết.
- Giải thích được vì sao độ trễ tăng phi tuyến khi utilization tiến gần 1 trong mô hình hàng đợi M/M/1.
- Phân biệt được độ trễ trung bình với đuôi p95/p99 để chọn chỉ số đánh giá đúng cho SLO.

## Tiền đề
- S07 — Khái niệm lập lịch CPU: workload và độ đo: Tính được thời gian chờ, thời gian đáp ứng và thông lượng trên một workload mẫu.

## Trực giác
Hãy hình dung một quán cà phê chỉ có một quầy pha chế. Lúc vắng, khách đến là được phục vụ ngay, gần như không có hàng. Khi quán gần kín công suất, mỗi khách mới đến đúng lúc barista đang bận phải xếp hàng, và hàng dài ra nhanh hơn trực giác: công suất từ chỗ còn dư một nửa sang chỗ chỉ còn dư một phần mười không làm hàng dài gấp đôi mà gấp nhiều lần. Đó là điểm gãy của hàng đợi. Định luật Little cho một cách đếm rất gọn: nếu biết mỗi phút có bao nhiêu khách vào và mỗi khách ở lại bao lâu, ta suy ra trung bình lúc nào cũng có bao nhiêu người trong quán. Phần cơ chế sẽ trả lời hai câu hỏi: cách đếm đó đúng trong điều kiện nào, và vì sao hàng đợi lại nổ gần công suất tối đa.

## Cơ chế chi tiết

### Định luật Little: đếm mục trong hệ mà không cần giả định phân phối

Định luật Little phát biểu L = λW: số mục trung bình trong hệ bằng tốc độ đến trung bình nhân với thời gian trung bình mỗi mục ở trong hệ. Điều kiện áp dụng nhẹ hơn nhiều người tưởng: hệ chỉ cần ổn định và các đại lượng có trung bình dài hạn; không cần giả định đến Poisson hay thời gian phục vụ phân phối mũ [C-S36-001] (chưa xác minh: các nguồn hiện có cho claim này chỉ là T3).

Vì sao điều kiện lại nhẹ như vậy? Hãy đếm theo một cửa sổ thời gian dài: số mục đi vào hệ xấp xỉ λ nhân độ dài cửa sổ; mỗi mục ở trong hệ trung bình W giây, nên tổng thời gian mục ở trong hệ là λT·W; chia tổng thời gian đó cho T được số mục trung bình L. Phép đếm không dùng gì ngoài các trung bình, nên nó không quan tâm mục đến rải đều hay thành từng đợt. Cùng một đẳng thức áp cho phần đang chờ: nếu Wq là thời gian chờ trung bình trước khi được phục vụ thì Lq = λWq là số mục trung bình trong hàng. Đây là lý do định luật Little hữu ích như một ràng buộc kiểm tra chéo: đo hai trong ba đại lượng là suy ra được đại lượng còn lại, và ba số đo độc lập mà không khớp nhau thì ít nhất một phép đo có vấn đề về ranh giới đo.

### M/M/1 và điểm gãy

Mô hình M/M/1 mô tả hàng đợi một server với đến Poisson và thời gian phục vụ phân phối mũ. Với tốc độ đến λ, tốc độ phục vụ μ và thời gian phục vụ trung bình S = 1/μ, thời gian đáp ứng trung bình là W = 1/(μ−λ) = S/(1−ρ), trong đó ρ = λ/μ là utilization. Khi ρ tiến tới 1, mẫu số 1−ρ tiến tới 0 nên độ trễ tăng phi tuyến; khi ρ ≥ 1, hàng đợi không ổn định và các công thức trạng thái dừng không còn hiệu lực [C-S36-002] (chưa xác minh: nguồn hiện có chỉ là T3).

Công thức cho một bảng rất đáng nhớ, suy ra trực tiếp chứ không phải số đo:

| ρ | W |
|---|---|
| 0,5 | 2S |
| 0,8 | 5S |
| 0,9 | 10S |
| 0,95 | 20S |
| 0,99 | 100S |

Điểm gãy không nằm ở ρ = 1 mà ở chỗ độ dốc tăng vọt trước đó: từ 0,8 lên 0,9 thời gian đáp ứng tăng gấp đôi, từ 0,9 lên 0,99 tăng gấp mười. Vì thế câu còn 10% công suất không hề có nghĩa là còn nhiều dư địa; ở ρ = 0,9, một request trung bình đã chờ gấp chín lần thời gian phục vụ của chính nó.

### Nhiều tầng, nhiều hàng đợi

Trong một hệ nhiều tầng, mỗi ranh giới là một hàng đợi riêng: load balancer, thread pool, connection pool, và cả cơ sở dữ liệu phía sau. Tầng có utilization cao nhất thường chi phối độ trễ đầu-cuối, vì độ trễ các tầng cộng dồn và tầng gần gãy nhất tăng nhanh nhất [C-S36-008] (chưa xác minh: nguồn hiện có chỉ là T3). Một chi tiết thiết kế quan trọng là một hàng đợi chung trước nhiều server (M/M/c) đẩy điểm gãy sang phải so với nhiều hàng đợi nhỏ tách biệt [C-S36-008]. Trực giác: với hàng riêng, có thể server này rảnh trong khi mục đang chờ ở hàng của server khác; hàng chung cho phép mục chờ được server rảnh bất kỳ phục vụ, nên ít thời gian chờ lãng phí hơn với cùng tổng dung lượng.

### Tầng lập lịch của hệ điều hành

Trên Linux, đơn vị được lập lịch là thread với policy và priority riêng, và danh sách thread runnable được tổ chức theo từng mức priority. Vì vậy thời gian chờ của một worker gồm cả độ trễ lập lịch trên CPU bên cạnh thời gian chờ trong hàng đợi ứng dụng [C-S36-005] (chưa xác minh: claim chưa được kiểm chứng chéo trong run này). Hệ quả khi đo đạc: nếu W được đo ở tầng ứng dụng, một phần của W không nằm trong hàng đợi do bạn thiết kế mà nằm ở run queue của kernel; muốn quy trách nhiệm cho đúng tầng, cần đo thêm độ trễ lập lịch thay vì chỉ đo thời gian xử lý trong handler.

### Trung bình và đuôi

Tối ưu theo độ trễ trung bình có thể che mất đuôi: không có cách chuyển từ mean sang p99 mà không có giả định phân phối. Dưới M/M/1, thời gian đáp ứng FCFS có phân phối mũ với mean W, nên p99 = ln(100)·W ≈ 4,6·W; khi ρ cao, p99 tăng nhanh hơn mean [C-S36-006] (chưa xác minh: nguồn hiện có chỉ là T3).

Con số 4,6 đến từ đâu? Với phân phối mũ, P(W > x) = e^(−x/W); đặt xác suất này bằng 1% và giải ra được x = W·ln(100) ≈ 4,6W. Nghĩa là p99 luôn là một bội số của mean, nhưng bội số đó phụ thuộc phân phối; với đuôi nặng hơn mũ, khoảng cách còn lớn hơn. Vì vậy một bảng chỉ báo mean thấp không chứng minh được SLO đuôi đạt, còn ngược lại p99 đạt thường kéo mean xuống.

### Worker, queue depth và đánh đổi

Tăng số worker làm tăng dung lượng phục vụ nên giảm utilization với cùng λ, và có thể cắt độ trễ rất mạnh khi hệ gần điểm gãy; tăng queue depth thì chỉ hấp thụ burst chứ không tăng thông lượng, và pool quá lớn có thể dồn tranh chấp sang tài nguyên phía sau như cơ sở dữ liệu hay khóa thay vì giảm tải [C-S36-004] (chưa xác minh: nguồn hiện có chỉ là T3). Nói cách khác, queue depth là bộ đệm chống sốc, còn worker là dung lượng thật; nếu thêm worker chỉ làm request đến sớm hơn tầng sau thì độ trễ đầu-cuối không giảm mà còn có thể tăng vì tầng sau bị đẩy sâu hơn vào vùng gãy của nó.

### Lịch sử ngắn

Lý thuyết hàng đợi khởi nguồn từ công trình năm 1909 của Agner Krarup Erlang về các cuộc gọi điện thoại tại sở điện thoại Copenhagen. Kendall đưa ra ký hiệu A/S/c năm 1953, Little chứng minh L = λW năm 1961, và các giáo trình hệ điều hành như OSTEP về sau đưa lập lịch CPU vào giảng dạy [C-S36-007] (chưa xác minh: nguồn hiện có chỉ là T3). Điều thú vị là bài toán gốc của Erlang là tổng đài điện thoại, nhưng cùng bộ công cụ đó sau này được dùng cho CPU, đĩa, connection pool và cả hệ phân tán.

### Vấn đề còn mở

Dự đoán đuôi độ trễ vẫn là vấn đề mở: các công thức hàng đợi cổ điển giả định hệ dừng và đến độc lập, trong khi thực tế có traffic không dừng, retry tương quan, thời gian phục vụ đuôi nặng và buffer hữu hạn. Do đó cần mô phỏng và đo thay vì chỉ dựa vào mô hình [C-S36-009] (chưa xác minh: nguồn hiện có chỉ là T3). Một lý do rất thực dụng: mô hình đẹp thường bỏ qua chính những hiệu ứng làm đuôi nặng nhất, như retry bùng nổ khi một phần hệ thống chậm đi.

## Ví dụ

Dịch vụ nhận λ = 1000 request/s và mỗi request ở trong hệ trung bình W = 50 ms. Định luật Little cho L = λW = 1000 × 0,05 = 50 request đồng thời; nếu mỗi request giữ một kết nối cơ sở dữ liệu trong suốt thời gian đó thì cần khoảng 50 kết nối [C-S36-003] (chưa xác minh: nguồn hiện có chỉ là T3).

Từ con số đó có thể làm phân tích độ nhạy. Nếu W tăng gấp đôi lên 100 ms do tầng sau chậm đi, L thành 100 kết nối; nếu W giảm còn 25 ms thì L còn 25. Vì L = λW tuyến tính theo W, sai số khi đo W nhân thẳng vào kích thước pool cần thiết [C-S36-001] (chưa xác minh: nguồn hiện có chỉ là T3).

Tiếp tục với giả định một server phục vụ và λ = 1000/s. Muốn có W = 50 ms thì μ − λ = 1/W = 20/s, tức μ = 1020/s, S = 1/μ ≈ 0,98 ms và ρ = λ/μ ≈ 0,98 [C-S36-002] (chưa xác minh: nguồn T3). Hệ ở rất sát điểm gãy: mean là 50 ms nhưng p99 theo M/M/1 FCFS xấp xỉ 4,6 × 50 = 230 ms [C-S36-006] (chưa xác minh: nguồn T3). Một SLO đặt ở p99 = 200 ms sẽ vỡ dù dashboard mean trông rất đẹp; nếu đọc nhầm mean là đủ thì sẽ tưởng còn dư địa trong khi thực tế chỉ cần tăng nhẹ tải là p99 vượt xa.

## Sai lầm thường gặp
- Đánh giá bằng độ trễ trung bình: mean không suy ra được p99 nếu không có giả định phân phối, và dưới M/M/1 FCFS thì p99 xấp xỉ 4,6 lần mean [C-S36-006] (chưa xác minh).
- Tăng queue depth để tăng thông lượng: queue chỉ hấp thụ burst, thông lượng do dung lượng phục vụ quyết định [C-S36-004] (chưa xác minh).
- Tưởng định luật Little cần giả định Poisson hay phân phối mũ: nó chỉ cần trung bình dài hạn, nên dùng nó để kiểm tra chéo λ, W, L là hợp lệ [C-S36-001] (chưa xác minh).
- Đọc utilization 0,9 như còn dư 10%: theo công thức, W đã gấp mười lần S [C-S36-002] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Phát biểu định luật Little và điều kiện tối thiểu để áp dụng. Đáp án: L = λW; hệ ổn định và có trung bình dài hạn là đủ, không cần Poisson hay phân phối mũ [C-S36-001] (chưa xác minh).
2. Vận dụng: Dịch vụ nhận 1000 request/s, mỗi request ở trong hệ trung bình 50 ms. Có bao nhiêu request đồng thời và cần bao nhiêu kết nối cơ sở dữ liệu nếu mỗi request giữ một kết nối? Đáp án: L = 1000 × 0,05 = 50 request, khoảng 50 kết nối [C-S36-003] (chưa xác minh).
3. Vận dụng: Với một server, λ = 1000/s và W = 50 ms, utilization xấp xỉ bao nhiêu? Đáp án: μ = λ + 1/W = 1020/s nên ρ = λ/μ ≈ 0,98 [C-S36-002] (chưa xác minh).
4. Nhớ lại: Vì sao p99 xấp xỉ 4,6 lần mean dưới M/M/1 FCFS? Đáp án: thời gian đáp ứng có phân phối mũ với mean W nên p99 = ln(100)·W [C-S36-006] (chưa xác minh).
5. Vận dụng: Vì sao một hàng đợi chung trước nhiều server lại đẩy điểm gãy sang phải so với nhiều hàng nhỏ? Đáp án: mục chờ có thể được server rảnh bất kỳ phục vụ, giảm thời gian chờ lãng phí [C-S36-008] (chưa xác minh).

## Đọc thêm
- OSTEP, Operating Systems: Three Easy Pieces — https://pages.cs.wisc.edu/~remzi/OSTEP/
- Tài liệu scheduler của Linux kernel — https://docs.kernel.org/scheduler/index.html
- sched(7), Linux manual page — https://man7.org/linux/man-pages/man7/sched.7.html
