# S07 — Khái niệm lập lịch CPU: workload và độ đo

## Mục tiêu học
- Tính được thời gian chờ, thời gian hoàn tất và thời gian đáp ứng trung bình trên một workload mẫu.
- Phân biệt được CPU time, runqueue wait time và elapsed time khi đọc công cụ Linux.
- Đánh giá được vì sao giá trị trung bình che giấu đuôi phân phối và khi nào cần phân vị.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác
Hãy nghĩ về một quán ăn đông khách. Mỗi thực khách đến, xếp hàng, được phục vụ rồi rời đi. Thời gian chờ là lúc đứng trong hàng; thời gian đáp ứng là từ lúc bước vào đến khi được phục vụ món đầu tiên; thời gian hoàn tất là từ lúc bước vào đến lúc rời quán; còn thông lượng là số khách phục vụ được mỗi giờ. Một hàng dài nhưng đều đặn có thể có thời gian chờ trung bình đẹp, trong khi một khách phải đợi gấp mười lần vẫn gần như không làm thay đổi con số trung bình. Vì vậy đo lập lịch cũng giống đo trải nghiệm nhà hàng: phải nhìn cả trung bình lẫn cái đuôi xấu nhất, và phải biết mình đang đo thời gian trong hàng, thời gian nấu, hay toàn bộ thời gian có mặt.

## Cơ chế chi tiết

### Định nghĩa chính xác các độ đo
Bốn độ đo cơ bản cần phân biệt rõ. Thời gian hoàn tất (turnaround) = lúc kết thúc − lúc đến; thời gian chờ là tổng thời gian tác vụ nằm trong runqueue chờ CPU, không gồm lúc đang chạy; thời gian đáp ứng là từ lúc đến tới lần đầu được CPU; và thông lượng là số tác vụ hoàn tất trên một đơn vị thời gian [C-S07-001]. Chú ý thời gian chờ và thời gian đáp ứng nghe giống nhau nhưng trả lời hai câu hỏi khác nhau: một tác vụ dài có thể có thời gian đáp ứng rất tốt (được chạy ngay) nhưng thời gian chờ cộng dồn vẫn lớn nếu nó bị preempt nhiều lần. Chính vì vậy khi so sánh chính sách, người ta thường báo cáo cả bộ ba: chờ, hoàn tất và đáp ứng trung bình, kèm thông lượng.

### Đo trong kernel: schedstat
Linux phơi các bộ đếm lập lịch qua /proc/schedstat (cần CONFIG_SCHEDSTATS, hiện ở schedstat version 17). File này đếm theo CPU: tổng thời gian task chạy, tổng thời gian chờ trên runqueue, số timeslice, cùng thống kê per-domain phục vụ load balancing; các trường là bộ đếm cộng dồn nên muốn có tốc độ hay khoảng thời gian phải lấy hiệu giữa hai lần đọc [C-S07-002] (chưa xác minh: mới có một nguồn T1). Đây là độ đo tự nhiên cho **run queue** vì nó đếm đúng thời gian tác vụ nằm chờ chứ không phải thời gian nó chạy.

### Đo theo từng tác vụ: schedstat và perf
Ở mức từng tiến trình, /proc/<pid>/schedstat có ba trường: thời gian trên CPU (ns), thời gian chờ runqueue (ns) và số timeslice đã chạy; còn perf_event_open mở đường đo các sự kiện phần mềm như context switches, task clock và CPU migrations theo từng task hoặc CPU [C-S07-003] (chưa xác minh: mới có một nguồn T1). Với công cụ perf, đó là cách duy nhất để lấy phân phối chứ không chỉ tổng cộng dồn. Còn getrusage trả ru_utime/ru_stime (CPU time user/kernel) và ru_nvcsw/ru_nivcsw (số context switch tự nguyện và không tự nguyện) cho tiến trình, con hoặc luồng [C-S07-004] (chưa xác minh: mới có một nguồn T1). Hai trường nvcsw/nivcsw rất hữu ích để phân biệt chờ khóa (tự nguyện) với bị preempt (không tự nguyện).

### Đánh đổi giữa thông lượng và đáp ứng
Các độ đo không độc lập nhau. Tối ưu thông lượng thích timeslice dài và ít chuyển ngữ cảnh; tối ưu đáp ứng thích timeslice ngắn và preempt sớm. CFS cân bằng bằng granularity: nó chỉ preempt khi khoảng cách vruntime vượt một ngưỡng nhỏ, tránh over-schedule và làm hỏng cache [C-S07-006] (chưa xác minh: mới có một nguồn T1). Nói cách khác, **scheduler** không tối ưu một chỉ số duy nhất mà chọn điểm cân bằng, và mỗi lần đổi điểm cân bằng sẽ đổi luôn hình dạng của các con số đo được.

Cần nhớ rằng thời gian chờ cộng dồn không gồm lúc tác vụ đang chạy, nên hai tác vụ có cùng thời gian hoàn tất có thể có thời gian chờ rất khác nhau nếu một tác vụ bị preempt nhiều lần. Đây là lý do các công cụ báo cáo riêng runqueue wait và CPU time: một tác vụ bị preempt liên tục vẫn tiêu tốn ít CPU nhưng trải nghiệm rất tệ, còn một tác vụ chạy liền mạch có thể tốn nhiều CPU mà hoàn tất sớm. Khi đọc báo cáo hiệu năng, hãy kiểm tra xem con số đang xem là tổng thời gian nằm trong hàng hay thời gian thực sự được phục vụ.

### Cạm bẫy khi đo: bỏ qua thời gian chờ I/O
Một lỗi đo kinh điển là gộp thời gian chờ I/O vào thời gian chạy. Bỏ qua thời gian chờ I/O làm sai độ đo: vmstat tách cột b (tiến trình blocked chờ I/O) khỏi r (runnable) và CPU có cột wa cho thời gian chờ I/O; gộp chúng vào thời gian chạy sẽ đánh giá quá cao mức dùng CPU và bỏ sót độ trễ thực [C-S07-007] (chưa xác minh: mới có một nguồn T1). Tương tự, elapsed time (real) từ time(1) khác tổng user+sys; chênh lệch chính là thời gian chờ (I/O, sleep, bị preempt), nên đánh giá độ trễ đáp ứng phải dùng real time chứ không chỉ CPU time [C-S07-008] (chưa xác minh: mới có một nguồn T1). Một tác vụ tốn 5 ms CPU nhưng 500 ms elapsed rõ ràng bị chặn ở đâu đó, và chỉ nhìn CPU time sẽ không thấy điều đó.

### Trung bình và đuôi
Ngay cả khi đo đúng, trung bình vẫn che giấu đuôi: schedstat chỉ cộng dồn tổng thời gian chờ nên chỉ cho giá trị trung bình, còn phân vị đuôi (p95/p99) cần lấy mẫu từng sự kiện qua perf hoặc tracing; tài liệu cpu-load cũng cho thấy lấy mẫu tại tick có thể lệch hẳn so với thực tế giữa hai tick [C-S07-010] (chưa xác minh: mới có một nguồn T1). Với dịch vụ tương tác, một tác vụ chờ 200 ms ở p99 đáng lo hơn nhiều so với trung bình 5 ms.

Cách chọn độ đo phụ thuộc câu hỏi đang hỏi. Nếu câu hỏi là máy có xử lý hết việc không, hãy nhìn thông lượng và mức dùng CPU. Nếu câu hỏi là người dùng có thấy chậm không, hãy nhìn thời gian đáp ứng ở đuôi. Nếu câu hỏi là tác vụ bị chặn ở đâu, hãy nhìn thời gian chờ runqueue tách khỏi thời gian chạy và thời gian chờ I/O. Một bộ báo cáo tốt trình bày đủ cả ba lớp: chờ, chạy, và đáp ứng, kèm phân vị chứ không chỉ trung bình.

### Lịch sử các độ đo
Bộ lập lịch Linux tiến hóa O(1) (2003) → CFS từ 2.6.23 (2007) → EEVDF từ 6.6 (2024), kèm theo đó là các độ đo: schedstat được tài liệu hóa theo version (v10 trở đi, domain stats có từ 2.6.13–2.6.20), và sched-nice-design ghi lại việc tách timeslice khỏi HZ [C-S07-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Mỗi lần đổi thuật toán lại kéo theo đổi bộ đếm, nên khi so sánh số liệu giữa các máy phải kiểm tra cả kernel version lẫn schedstat version.

### Công bằng vẫn là vấn đề mở
Đo công bằng vẫn mở: EEVDF dùng lag (dương là còn thiếu CPU, âm là đã vượt phần) nhưng vẫn đang thảo luận cách xử lý lag cho sleeping tasks bằng cơ chế decay theo virtual run time, cho thấy chưa có định nghĩa công bằng ổn định cho mọi workload [C-S07-011] (chưa xác minh: mới có một nguồn T1). Hệ quả thực hành là hai scheduler có thể cùng đạt một mức thông lượng nhưng chia thời gian CPU rất khác nhau giữa các tác vụ, và một chỉ số công bằng duy nhất không đủ để mô tả cả hai.

## Ví dụ
Xét ba tác vụ cùng đến t=0 với thời gian chạy 10, 4, 2 ms. Với FCFS theo thứ tự 10 → 4 → 2, thời gian chờ lần lượt là 0, 10, 14 ms, trung bình 8 ms; thời gian hoàn tất là 10, 14, 16 ms, trung bình 13,33 ms. Với SJF chạy ngắn trước (2 → 4 → 10), thời gian chờ là 0, 2, 6 ms, trung bình 2,67 ms; thời gian hoàn tất là 2, 6, 16 ms, trung bình 8 ms [C-S07-005].

| Tác vụ (ms) | FCFS chờ | FCFS hoàn tất | SJF chờ | SJF hoàn tất |
|---|---|---|---|---|
| 10 | 0 | 10 | 6 | 16 |
| 4 | 10 | 14 | 2 | 6 |
| 2 | 14 | 16 | 0 | 2 |
| Trung bình | 8 | 13,33 | 2,67 | 8 |

Bảng này cho thấy SJF không làm tổng thời gian chạy giảm (vẫn 16 ms) mà chỉ đổi thứ tự phục vụ để tác vụ ngắn không phải chờ tác vụ dài. Đổi lại, thời gian đáp ứng của tác vụ 10 ms tệ đi: ở FCFS nó được chạy ngay, ở SJF nó phải chờ 6 ms. Đây chính là minh họa sống động cho đánh đổi giữa thời gian chờ trung bình và thời gian đáp ứng mà phần cơ chế đã nêu.

## Sai lầm thường gặp
- Đánh đồng elapsed time với CPU time: chênh lệch giữa chúng chính là thời gian chờ, nên dùng CPU time để đánh giá độ trễ là bỏ sót phần lớn câu chuyện.
- Gộp tiến trình blocked chờ I/O vào nhóm runnable khi đọc vmstat, dẫn tới kết luận sai là hệ thống đang quá tải CPU.
- Chỉ báo cáo trung bình mà không xem p95/p99: đuôi mới là nơi người dùng cảm nhận được độ trễ.
- So sánh hai chính sách trên hai workload khác nhau rồi kết luận chính sách nào tốt hơn.
- Đọc /proc/schedstat một lần và dùng giá trị tuyệt đối thay vì lấy hiệu giữa hai lần đọc.

## Tự kiểm tra
1. Nhớ lại: thời gian hoàn tất và thời gian đáp ứng khác nhau thế nào?
   Đáp án: hoàn tất tính từ lúc đến tới lúc kết thúc; đáp ứng tính từ lúc đến tới lần đầu được CPU [C-S07-001].
2. Vận dụng: ba tác vụ 10/4/2 ms cùng đến t=0. FCFS cho thời gian chờ trung bình bao nhiêu?
   Đáp án: 8 ms, còn SJF cho 2,67 ms [C-S07-005].
3. Nhớ lại: vì sao phải lấy hiệu giữa hai lần đọc /proc/schedstat?
   Đáp án: các trường là bộ đếm cộng dồn [C-S07-002] (chưa xác minh: mới có một nguồn T1).
4. Vận dụng: một tác vụ có user+sys = 5 ms nhưng real = 500 ms. Kết luận gì?
   Đáp án: phần lớn thời gian là chờ I/O, sleep hoặc bị preempt, nên phải đo real time khi đánh giá độ trễ [C-S07-008] (chưa xác minh: mới có một nguồn T1).

## Đọc thêm
- Scheduler statistics: https://docs.kernel.org/scheduler/sched-stats.html
- sched(7): https://man7.org/linux/man-pages/man7/sched.7.html
- time(1): https://man7.org/linux/man-pages/man1/time.1.html
- perf_event_open(2): https://man7.org/linux/man-pages/man2/perf_event_open.2.html
- CFS design: https://docs.kernel.org/scheduler/sched-design-CFS.html
