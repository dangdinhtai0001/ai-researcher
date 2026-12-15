# S37 — Nghẽn CPU và bão chuyển ngữ cảnh

## Mục tiêu học
- Xác định được nghẽn CPU qua độ dài run queue và độ trễ lập lịch thay vì chỉ nhìn %CPU.
- Đọc được schedstat và perf sched để quy thời gian chờ CPU cho từng task.
- Phân biệt được nghẽn CPU-bound với nghẽn do khóa dựa trên bằng chứng off-CPU.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S10 — Chuyển ngữ cảnh: cơ chế và chi phí: Phân tích được chi phí context switch gồm lưu trạng thái và ô nhiễm cache (chi phí TLB nối tiếp ở S19).
- S09 — Lập lịch trên hệ nhiều nhân: Giải thích được cân bằng tải, affinity và cache nóng giữa các CPU.

## Trực giác
Hãy hình dung một trạm thu phí trên cao tốc. Cột %CPU giống tốc độ trung bình hiển thị trên bảng điện tử: nó cho biết làn đường đang chạy nhanh hay chậm, nhưng không cho biết có bao nhiêu xe đang xếp hàng trước trạm. Run queue là số xe đang chờ; độ trễ lập lịch là thời gian một xe đã sẵn sàng đi nhưng còn phải chờ làn trống. Bão context switch giống việc trạm liên tục đóng mở làn: mỗi lần đổi làn, xe phải dừng lại, và nếu đổi quá thường xuyên thì thời gian hữu ích bị ăn mòn dù bảng tốc độ vẫn đẹp. Một chiếc xe quay vòng chờ khóa có thể hiện tốc độ cao trên đồng hồ trong khi thực chất chẳng đi được bao xa.

## Cơ chế chi tiết

### Hai hiện tượng, một gốc quan sát

Nghẽn CPU là khi tác vụ sẵn sàng chạy phải chờ CPU: run queue dài và độ trễ lập lịch lớn thay vì được chạy ngay. Bão context switch là tình trạng chuyển ngữ cảnh dày đặc làm giảm thời gian hữu ích, vì mỗi lần chuyển phải lưu và khôi phục trạng thái, làm lạnh cache, và có thể phải flush TLB [C-S37-001]. Hai hiện tượng thường đi cùng nhau nhưng không đồng nhất: một hệ có thể có run queue dài mà ít chuyển ngữ cảnh (các task chạy dài), hoặc chuyển ngữ cảnh dày mà run queue ngắn (nhiều task chờ I/O luân phiên). Điểm chung là cả hai đều là vấn đề saturation chứ không phải utilization: CPU có thể chỉ 70% bận nhưng task vẫn chờ lâu.

### Đo bằng schedstat

Độ dài run queue và độ trễ lập lịch được đo bằng schedstat: /proc/schedstat và /proc/<pid>/schedstat có các trường thời gian chạy trên CPU, thời gian chờ trên runqueue và số timeslice, còn perf sched latency/timehist đo trực tiếp delay của từng task [C-S37-002]. Với số liệu từng task, có thể tính độ trễ trung bình mỗi lượt chạy bằng thời gian chờ chia số timeslice; nếu tỉ lệ này tăng theo thời gian trong khi runtime không tăng, hệ đang dồn việc vào hàng chứ không làm được nhiều hơn. Bộ đếm toàn cục trong /proc/schedstat hữu ích để xem xu hướng tổng, còn bộ đếm theo pid cần thiết để quy trách nhiệm.

### Tách voluntary và involuntary

getrusage trả ru_nvcsw và ru_nivcsw, tức số lần chuyển ngữ cảnh tự nguyện và không tự nguyện, cho phép tách thời gian chờ tài nguyên khỏi thời gian bị preempt; pidstat -w hiển thị hai đại lượng này theo từng task [C-S37-003] (chưa xác minh: claim chưa được kiểm chứng chéo trong run này). Cách đọc: chuyển tự nguyện cao thường là task tự ngủ vì chờ I/O, khóa hay điều kiện; chuyển không tự nguyện cao là dấu hiệu CPU bị tranh chấp và task bị đẩy ra khỏi CPU giữa chừng. Hai con số này khác bản chất, nên cộng gộp chúng thành một con số context switch duy nhất sẽ làm mất đúng phần thông tin cần để khoanh vùng.

### perf sched

Chạy `perf sched record -- sleep 1` rồi `perf sched latency` sẽ báo cho từng task Runtime, Count và Avg/Max delay, trong đó delay là thời gian task đã sẵn sàng nhưng còn phải chờ CPU; `perf sched timehist` bổ sung wait time và sch delay cho từng sự kiện lập lịch [C-S37-004]. Max delay quan trọng hơn average delay khi chẩn đoán đuôi: một task có average 1 ms nhưng max 200 ms là ứng viên gây timeout thỉnh thoảng. timehist cho phép nhìn từng dòng thời gian, nhờ đó nối được một độ trễ cụ thể với sự kiện wakeup và CPU đích.

### %CPU không phải nghẽn

Lỗi thường gặp là đồng nhất %CPU cao với nghẽn CPU: một tiến trình quay chờ khóa vẫn hiện %CPU cao trong khi công việc hữu ích thấp; ngược lại CPU có thể thấp mà độ trễ cao do chờ I/O hoặc chờ lập lịch. Vì vậy cần đọc cả utilization lẫn saturation (run queue, run delay, context switch) thay vì chỉ một cột %CPU [C-S37-006]. Cột %CPU đo thời gian CPU được dùng, không đo thời gian công việc tiến triển; một vòng quay spin trên khóa đốt CPU rất nhiệt tình mà không hoàn thành được việc gì.

### CPU-bound hay lock?

Nghẽn CPU-bound làm tăng run queue và %CPU của nhiều task, kèm độ trễ lập lịch tăng theo tải; nghẽn do lock có thể không làm %CPU cao nhưng làm tăng thời gian chờ ngoài CPU và tranh chấp khóa. Vì vậy phải phân biệt bằng off-CPU stack, lock profiling như perf lock và các bộ đếm wait/contention thay vì chỉ nhìn CPU [C-S37-009] (chưa xác minh: nguồn hiện có chỉ là T3). Một dấu hiệu thực dụng: nếu thêm CPU mà thông lượng không tăng, điểm nghẽn nhiều khả năng là khóa hoặc phụ thuộc tuần tự chứ không phải số nhân.

### Thêm CPU hay bớt thread?

Thêm CPU làm tăng dung lượng chạy song song nhưng không loại bỏ tranh chấp khóa hay phụ thuộc tuần tự; giảm số luồng làm giảm chi phí chuyển ngữ cảnh và tranh chấp nhưng giảm khả năng che lấp I/O. Vì vậy quyết định nên dựa trên utilization và saturation thật của từng tài nguyên [C-S37-005] (chưa xác minh: nguồn hiện có chỉ là T3). Nói cách khác, số thread tối ưu không phải hằng số của ứng dụng mà là hàm của tỉ lệ công việc chờ I/O so với công việc CPU, và hàm đó đổi theo tải.

### Scheduler: từ CFS tới EEVDF

Linux dùng CFS từ 2.6.23 và chuyển dần sang EEVDF từ 6.6. EEVDF chọn task có lag không âm với virtual deadline sớm nhất, nhờ đó task có timeslice ngắn được ưu tiên và độ nhạy độ trễ tốt hơn [C-S37-008] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Lag là chênh lệch giữa thời gian CPU task đã nhận và thời gian nó lẽ ra được nhận theo trọng số; quy tắc không chọn task có lag âm tránh việc task đã được ưu ái lại tiếp tục được ưu ái.

### Quan sát và tinh chỉnh qua debugfs

Hạ tầng quan sát/điều chỉnh scheduler nằm một phần ở debugfs: các tham số NUMA balancing như scan_period_min_ms, scan_delay_ms, scan_period_max_ms và scan_size_mb điều chỉnh tần suất quét, đánh đổi giữa overhead page fault/migration và tốc độ đưa dữ liệu về node cục bộ [C-S37-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Quét dày giúp phát hiện dữ liệu nằm sai node nhanh hơn nhưng tốn CPU; quét thưa tiết kiệm hơn nhưng để ứng dụng chịu truy cập xa lâu hơn.

### Lịch sử chẩn đoán

Chẩn đoán CPU tiến hóa từ top/ps đơn giản sang perf_events (2009) với bộ đếm phần cứng, sampling và tracepoint scheduler, rồi đến eBPF/bpftrace (2014 trở đi) cho phép tổng hợp độ trễ ngay trong kernel với chi phí thấp; USE method hệ thống hóa cách kiểm tra utilization, saturation và errors [C-S37-007] (chưa xác minh: nguồn hiện có chỉ là T3). Mỗi bước tiến không thay thế bước trước: top vẫn đủ để nghi ngờ, còn perf/eBPF để chứng minh.

### Vấn đề còn mở

Quan sát scheduler không xâm lấn vẫn là vấn đề mở: tracepoint và sampling đều có overhead, có thể mất sự kiện khi tải cao, còn các bộ đếm schedstat chỉ cho tổng hợp chứ không cho biết nguyên nhân theo từng task; bản thân EEVDF vẫn đang thảo luận cách quản lý lag cho task đang ngủ [C-S37-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

## Ví dụ

Giả sử đọc /proc/1234/schedstat thấy ba số: 123456789012 9876543210 4560. Ba trường theo thứ tự là thời gian chạy trên CPU (ns), thời gian chờ trên runqueue (ns) và số timeslice [C-S37-002]. Quy đổi: task chạy khoảng 123,5 s, chờ khoảng 9,88 s, qua 4560 lượt, nên độ trễ trung bình mỗi lượt là 9876543210 / 4560 ≈ 2,17 ms. Tỉ lệ chờ trên thời gian thực thi khoảng 8%, chưa nghiêm trọng; nhưng nếu lấy lại mẫu sau vài phút và thấy thời gian chờ tăng gấp ba trong khi thời gian chạy gần như đứng yên, đó là bằng chứng định lượng cho nghẽn CPU chứ không phải task chậm đi.

Với cùng số liệu, có thể kiểm tra chéo bằng pidstat -w: nếu ru_nivcsw tăng mạnh đúng trong giai đoạn chờ tăng, task đang bị preempt chứ không tự ngủ; còn nếu ru_nvcsw tăng, task đang chờ tài nguyên [C-S37-003] (chưa xác minh). Khi đã nghi ngờ, chạy `perf sched record -- sleep 1` và `perf sched latency` để thấy Max delay theo từng task [C-S37-004]; task nào có Max delay cao nhất chính là nơi bắt đầu đọc timehist.

Điểm cần so sánh là cùng một workload trước và sau khi đổi cấu hình: nếu Max delay giảm trong khi Runtime không đổi, thay đổi đó có tác dụng; nếu Run queue vẫn dài và delay vẫn cao, cần quay lại bước khoanh vùng. Cũng nên nhớ rằng schedstat là số tổng hợp theo task còn timehist là từng sự kiện; kết luận nên dựa trên cả hai để tránh quy kết một độ trễ đơn lẻ cho cả task [C-S37-010] (chưa xác minh).

## Sai lầm thường gặp
- Đồng nhất %CPU cao với nghẽn CPU: vòng quay chờ khóa cũng đốt CPU, còn CPU thấp vẫn có thể có độ trễ cao vì chờ I/O hay chờ lập lịch [C-S37-006].
- Thêm CPU để chữa tranh chấp khóa: thêm nhân không phá được phụ thuộc tuần tự hay khóa, chỉ làm tranh chấp nóng hơn [C-S37-005] (chưa xác minh).
- Đọc cswch/s như một con số duy nhất: không tách voluntary và involuntary thì không biết task chờ tài nguyên hay bị preempt [C-S37-003] (chưa xác minh).
- Dùng bộ đếm schedstat tổng hợp để quy nguyên nhân cho từng task: tổng hợp không có ngữ cảnh từng task [C-S37-010] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Nghẽn CPU được định nghĩa bằng gì thay vì %CPU? Đáp án: task sẵn sàng chạy phải chờ CPU, thể hiện qua run queue dài và độ trễ lập lịch lớn [C-S37-001].
2. Vận dụng: /proc/<pid>/schedstat cho thời gian chờ 9,88 s và 4560 timeslice. Độ trễ trung bình mỗi lượt là bao nhiêu? Đáp án: 9876543210 ns / 4560 ≈ 2,17 ms [C-S37-002].
3. Vận dụng: Task có ru_nivcsw tăng mạnh trong khi %CPU thấp, nghi ngờ gì? Đáp án: CPU bị tranh chấp hoặc cấu hình sai scheduler; cần xem run queue và saturation [C-S37-003] (chưa xác minh).
4. Nhớ lại: EEVDF khác CFS ở điểm nào? Đáp án: EEVDF chọn task có lag không âm với virtual deadline sớm nhất, ưu tiên timeslice ngắn [C-S37-008] (chưa xác minh).

## Đọc thêm
- perf-sched(1) — https://man7.org/linux/man-pages/man1/perf-sched.1.html
- Scheduler statistics — https://docs.kernel.org/scheduler/sched-stats.html
- CFS design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- EEVDF scheduler — https://docs.kernel.org/scheduler/sched-eevdf.html
