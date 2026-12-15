# S08 — Các chính sách lập lịch cổ điển

## Mục tiêu học
- So sánh được FIFO, SJF, RR và MLFQ theo thời gian chờ, thời gian đáp ứng và chi phí chuyển ngữ cảnh.
- Tính được thời gian chờ trung bình của RR với các quantum khác nhau trên cùng một workload.
- Nhận diện được ba lỗi kinh điển: game MLFQ, starvation của SJF và lạm dụng sched_yield.

## Tiền đề
- S07 — Khái niệm lập lịch CPU: workload và độ đo: Tính được thời gian chờ, thời gian đáp ứng và thông lượng trên một workload mẫu.

## Trực giác
Hãy hình dung một ngân hàng với bốn cách tổ chức hàng. FIFO là một hàng duy nhất, ai đến trước phục vụ trước, không ai được chen ngang. SJF là quầy ưu tiên việc ngắn: giao dịch rút tiền nhanh được làm trước, còn người mở tài khoản phức tạp phải chờ, đôi khi chờ mãi nếu người rút tiền liên tục đến. RR là mỗi khách được phục vụ tối đa một phút rồi quay lại cuối hàng, nhờ vậy không ai bị bỏ đói quá lâu nhưng ai cũng phải chờ nhiều lượt. MLFQ là nhiều hàng có mức ưu tiên: khách mới vào hàng cao, ai dùng hết lượt bị xuống hàng thấp hơn, và định kỳ mọi người được nâng lên để chống đói. Mỗi cách tổ chức tối ưu cho một mục tiêu khác nhau: công bằng, trung bình nhanh, đáp ứng tốt, hay thích nghi với hành vi.

## Cơ chế chi tiết

### Bốn chính sách nền tảng
FIFO chạy lần lượt theo thứ tự đến và không preempt; SJF chọn job còn ít việc nhất (SRTF là bản preempt khi job ngắn hơn đến); RR là FIFO nhưng mỗi task chỉ chạy một **time slice** cố định rồi xuống cuối hàng; MLFQ dùng nhiều hàng ưu tiên RR, job mới vào hàng cao nhất, bị hạ cấp khi dùng hết timeslice và được nâng hạng định kỳ [C-S08-001]. Chú ý SJF cần biết trước thời gian chạy còn lại, điều gần như không thể biết chính xác trong hệ thật; MLFQ ra đời chính vì không cần biết điều đó mà vẫn học được từ hành vi quan sát được.

### MLFQ học từ hành vi
MLFQ học từ hành vi thay vì cần thông tin tiên nghiệm: Rule 4a - job dùng hết time slice thì bị hạ một mức ưu tiên; Rule 4b - job nhả CPU trước khi hết slice (thường do I/O) thì giữ nguyên mức; Rule 5 - định kỳ nâng mọi job lên hàng cao nhất để chống starvation và thích nghi khi hành vi đổi; Rule 4 bản sửa tính tổng thời gian đã dùng ở mỗi mức để chống game I/O [C-S08-002]. Ba quy tắc này ghép lại thành một vòng phản hồi: job tương tác nhả CPU sớm nên ở lại hàng cao, job CPU-bound dùng hết slice nên bị đẩy xuống, và cơ chế nâng hạng định kỳ đảm bảo không ai bị bỏ đói vĩnh viễn.

Cần hiểu MLFQ là một họ chính sách chứ không phải một thuật toán cố định: số hàng, độ dài slice ở mỗi hàng và chu kỳ nâng hạng đều là tham số. Cùng một bộ quy tắc có thể cấu hình thành scheduler thiên về đáp ứng (nhiều hàng, slice ngắn) hoặc thiên về thông lượng (ít hàng, slice dài). Chính vì vậy khi đọc mô tả MLFQ, điều quan trọng là đọc kèm cấu hình cụ thể chứ không chỉ tên quy tắc.

### Quantum và đánh đổi trung tâm
Quantum lớn giảm số chuyển ngữ cảnh và tăng thông lượng nhưng làm đáp ứng tệ vì job tương tác phải chờ; quantum nhỏ tăng đáp ứng nhưng chi phí chuyển ngữ cảnh và làm nguội cache tăng. SCHED_RR mặc định quantum 100 ms (/proc/sys/kernel/sched_rr_timeslice_ms) [C-S08-004]. Con số 100 ms đáng để ý: nó lớn hơn nhiều ngưỡng tương tác cảm nhận được, phản ánh việc kernel chấp nhận đáp ứng kém hơn để giữ thông lượng trên các tác vụ thường.

### SJF hay RR: đáp ứng đổi lấy trung bình
SJF tối ưu thời gian chờ và thời gian hoàn tất trung bình nhưng thời gian đáp ứng tệ cho job dài; RR đảm bảo mỗi job được chạy trong tối đa (n−1) quantum khi chờ nên đáp ứng tốt hơn, đổi lại thời gian chờ trung bình thường cao hơn SJF [C-S08-007] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Đây là lý do các hệ tương tác không dùng SJF thuần dù nó tối ưu trung bình: người dùng cảm nhận đáp ứng, không cảm nhận trung bình.

### Các lớp chính sách của Linux
Linux chia chính sách theo lớp: SCHED_OTHER/BATCH/IDLE cho tác vụ thường, SCHED_FIFO và SCHED_RR cho real-time (priority 1–99), SCHED_DEADLINE đặt riêng qua sched_setattr; chrt đặt được các chính sách này từ dòng lệnh [C-S08-010] (chưa xác minh: mới có một nguồn độc lập). SCHED_DEADLINE dùng EDF cộng Constant Bandwidth Server với ba tham số runtime/deadline/period, có admission control (đặt sai bị EBUSY) và chrt -d đặt được reservation từ dòng lệnh [C-S08-011] (chưa xác minh: mới có một nguồn độc lập). Điểm cần nhớ là các lớp này xếp chồng: tác vụ real-time luôn thắng tác vụ thường, nên một vòng lặp SCHED_FIFO không nhường CPU có thể treo cả máy.

### sched_yield
sched_yield chuyển thread xuống cuối hàng của mức ưu tiên hiện tại; với SCHED_DEADLINE nó bỏ runtime còn lại và bị throttle tới period sau; lạm dụng gây chuyển ngữ cảnh thừa và giảm hiệu năng [C-S08-009] (chưa xác minh: mới có một nguồn độc lập). Trong đa số trường hợp, yield là dấu hiệu thiết kế đồng bộ chưa đúng: nếu phải tự nguyện nhường CPU để luồng khác chạy, có thể nên dùng khóa hoặc điều kiện thay vì vòng chờ.

### Lỗi kinh điển: game MLFQ và đói SJF
MLFQ bị game nếu job phát I/O ngay trước khi hết slice để giữ mức ưu tiên; tính tổng thời gian dùng ở mỗi mức (Rule 4 sửa) khắc phục. SJF làm job dài đói vô hạn nếu job ngắn liên tục đến, nên cần aging hoặc priority boost [C-S08-005] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Hai lỗi này đối xứng nhau: một bên là người dùng khai thác quy tắc của scheduler, một bên là scheduler quên mất một lớp job. Trên thực tế, cả hai đều là bài học chung: bất kỳ scheduler nào dựa trên hành vi quan sát được cũng có thể bị đánh lừa bởi hành vi được tạo ra có chủ đích, và bất kỳ scheduler nào ưu tiên một lớp job cũng cần cơ chế bù cho lớp còn lại.

### Lịch sử
Trên Linux: O(1) scheduler (2003) → CFS từ 2.6.23 thay bằng rbtree vruntime → EEVDF từ 6.6 dùng lag và virtual deadline; MLFQ là họ chính sách chia sẻ thời gian nhiều mức ưu tiên mà các hệ điều hành dùng từ lâu trước đó [C-S08-006] (chưa xác minh: có nguồn T3). Điều thú vị là các chính sách cổ điển vẫn sống trong kernel hiện đại dưới dạng lớp real-time hoặc deadline, trong khi tác vụ thường đã tiến hóa qua nhiều thế hệ thuật toán khác.

### Vấn đề mở của EEVDF
EEVDF thay CFS từ 6.6 bằng cách chọn task eligible có virtual deadline sớm nhất, nhưng vẫn mở các câu hỏi: decay lag cho sleeping task, preemption theo virtual deadline, và cách cấp time slice ngắn qua sched_setattr (100 µs–100 ms) chưa hoàn chỉnh, kể cả tương tác với cgroup [C-S08-008] (chưa xác minh: có nguồn T3). Nói cách khác, ngay cả khi đã có thuật toán tốt hơn, các tham số cụ thể vẫn là vùng đang được tinh chỉnh.

## Ví dụ
Ba job 10/4/2 ms cùng đến t=0 cho thấy ảnh hưởng của quantum. RR quantum 1 cho thời gian chờ trung bình 5,33 ms; quantum 4 cho 6 ms; quantum 10 (xấp xỉ FCFS) cho 8 ms - quantum nhỏ giúp job ngắn xong sớm nhưng tăng số lần chuyển ngữ cảnh [C-S08-003].

| Quantum | Thời gian chờ trung bình | Ghi chú |
|---|---|---|
| 1 ms | 5,33 ms | nhiều lượt chạy nhất |
| 4 ms | 6 ms | cân bằng |
| 10 ms | 8 ms | xấp xỉ FCFS |

Có thể kiểm chứng dòng quantum 4 bằng tay: 0–4 ms job 10 chạy (còn 6), 4–8 ms job 4 chạy xong (chờ 4), 8–10 ms job 2 chạy xong (chờ 8), 10–14 ms job 10 chạy (còn 2), 14–16 ms job 10 xong. Thời gian chờ lần lượt là 6, 4, 8 ms, trung bình 6 ms, khớp với bảng. Với quantum 1, job ngắn được phục vụ gần như ngay lập tức nên trung bình giảm còn 5,33 ms; nhưng tổng burst là 16 ms nên xấp xỉ 16 lượt chạy và 16 lần chuyển ngữ cảnh, gấp nhiều lần so với quantum 10. Đây chính là nội dung định lượng của đánh đổi đã nêu: mỗi lần giảm quantum, thời gian chờ trung bình giảm trong khi số lần chuyển ngữ cảnh tăng.

Dòng quantum 1 cũng kiểm được: các job chạy xen kẽ từng mili giây theo vòng 10, 4, 2. Job 2 xong tại t=6 nên chờ 4 ms; job 4 xong tại t=10 nên chờ 6 ms; job 10 xong tại t=16 nên chờ 6 ms. Trung bình (4 + 6 + 6)/3 = 5,33 ms, đúng bằng con số trong bảng. Điều đáng chú ý là job ngắn nhất hưởng lợi nhiều nhất, còn job dài nhất chờ ít hơn ở quantum 1 so với quantum 10 dù phải chịu nhiều lần chuyển ngữ cảnh hơn.

## Sai lầm thường gặp
- Chọn quantum quá nhỏ cho workload CPU-bound: phần lớn thời gian rơi vào chuyển ngữ cảnh thay vì tính toán.
- Để MLFQ không có cơ chế nâng hạng định kỳ: job CPU-bound bị đẩy xuống hàng thấp và có thể đói rất lâu.
- Dùng SJF cho hệ tương tác vì nó tối ưu thời gian chờ trung bình, rồi bỏ qua việc job dài có thể bị đói.
- Gọi sched_yield như một cách đồng bộ: nó chỉ đổi thứ tự hàng đợi, không đảm bảo luồng khác đã chạy xong việc cần chờ.
- So sánh MLFQ với RR mà không cố định quantum và workload.

## Tự kiểm tra
1. Nhớ lại: Rule 5 của MLFQ giải quyết vấn đề gì?
   Đáp án: nâng mọi job lên hàng cao nhất định kỳ để chống starvation và thích nghi khi hành vi đổi [C-S08-002].
2. Vận dụng: ba job 10/4/2 ms cùng đến t=0. RR quantum 4 cho thời gian chờ trung bình bao nhiêu?
   Đáp án: 6 ms, so với 5,33 ms ở quantum 1 và 8 ms ở quantum 10 [C-S08-003].
3. Nhớ lại: vì sao quantum lớn tăng thông lượng nhưng giảm đáp ứng?
   Đáp án: ít chuyển ngữ cảnh hơn nhưng job tương tác phải chờ lâu hơn [C-S08-004].
4. Vận dụng: vì sao SCHED_FIFO không nhường CPU có thể treo máy?
   Đáp án: tác vụ real-time luôn thắng tác vụ thường nên giữ CPU mãi nếu không tự nhả [C-S08-010] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- Scheduling notes (CSE 451, T2): https://courses.cs.washington.edu/courses/cse451/22au/lectures/notes/scheduling.html
- MLFQ notes (IITM, T2): https://www.cse.iitm.ac.in/~prashla/cs3500/6mlfs.html
- sched(7): https://man7.org/linux/man-pages/man7/sched.7.html
- sched_rr_get_interval(2): https://man7.org/linux/man-pages/man2/sched_rr_get_interval.2.html
- SCHED_DEADLINE: https://docs.kernel.org/scheduler/sched-deadline.html
