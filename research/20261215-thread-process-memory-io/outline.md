---
run_id: 20261215-thread-process-memory-io
version: 2
generated_at: 2026-12-15T15:20:00Z
---

<!-- Outline S1 cho preset expert: 40 section, DAG tiền đề theo 10 chủ đề. Không chứa nội dung kiến thức. -->
<!-- Version 2: áp dụng review outline.review.md (P0/P1/P2), giữ nguyên numbering. -->

## S01 — Chương trình, tiến trình và luồng: các mô hình thực thi
- objective: Phân tích được khác biệt giữa chương trình, tiến trình và luồng theo đơn vị tài nguyên và đơn vị lập lịch.
- prerequisites: []
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S02 — Trạng thái và vòng đời tiến trình
- objective: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.
- prerequisites: [S01]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://pdos.csail.mit.edu/6.1810/2026/schedule.html]

## S03 — Process API: tạo, thay thế và thu hồi tiến trình
- objective: Giải thích được ngữ nghĩa của fork, exec, wait; SIGCHLD và thu hồi zombie/orphan.
- prerequisites: [S02]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://pdos.csail.mit.edu/6.1810/2026/schedule.html]

## S04 — Luồng và các mô hình ánh xạ luồng–nhân
- objective: So sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí.
- prerequisites: [S01]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S05 — Dữ liệu kernel theo tiến trình và luồng
- objective: Mô tả được vai trò của PCB, TCB và bảng ánh xạ tài nguyên dùng chung.
- prerequisites: [S04]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pdos.csail.mit.edu/6.1810/2026/schedule.html, https://cs162.org/]

## S06 — Tạo, hủy và chờ luồng
- objective: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- prerequisites: [S04]
- maps_to: "Tiến trình và luồng"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S07 — Khái niệm lập lịch CPU: workload và độ đo
- objective: Tính được thời gian chờ, thời gian đáp ứng và thông lượng trên một workload mẫu.
- prerequisites: [S02]
- maps_to: "Lập lịch CPU"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S08 — Các chính sách lập lịch cổ điển
- objective: So sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng.
- prerequisites: [S07]
- maps_to: "Lập lịch CPU"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S09 — Lập lịch trên hệ nhiều nhân
- objective: Giải thích được cân bằng tải, affinity và cache nóng giữa các CPU.
- prerequisites: [S08]
- maps_to: "Lập lịch CPU"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://docs.kernel.org/scheduler/index.html]

## S10 — Chuyển ngữ cảnh: cơ chế và chi phí
- objective: Phân tích được chi phí context switch gồm lưu trạng thái và ô nhiễm cache (chi phí TLB nối tiếp ở S19).
- prerequisites: [S05, S08]
- maps_to: "Chuyển ngữ cảnh"
- structural_sources: [https://pdos.csail.mit.edu/6.1810/2026/schedule.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S11 — Lập lịch thời gian thực, ưu tiên và starvation
- objective: Đánh giá được starvation và lựa chọn kỹ thuật aging hoặc lớp lập lịch thời gian thực.
- prerequisites: [S08]
- maps_to: "Lập lịch CPU"
- structural_sources: [https://cs162.org/, https://docs.kernel.org/scheduler/index.html]

## S12 — Race condition và nhu cầu mutual exclusion
- objective: Xác định được critical section và điều kiện hình thành race condition.
- prerequisites: [S04]
- maps_to: "Đồng bộ hóa"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S13 — Khóa: spinlock, mutex và futex
- objective: Giải thích được cách dựng spinlock/mutex từ atomic (test-and-set/CAS), vai trò futex và nhu cầu memory barrier.
- prerequisites: [S12]
- maps_to: "Đồng bộ hóa"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S14 — Biến điều kiện, semaphore và monitor
- objective: Áp dụng được condition variable hoặc semaphore để giải quyết bài toán producer–consumer.
- prerequisites: [S13]
- maps_to: "Đồng bộ hóa"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S15 — Deadlock và các chiến lược xử lý
- objective: Trình bày được bốn điều kiện Coffman, cách phòng tránh hoặc phát hiện deadlock và cơ chế priority inheritance/priority ceiling.
- prerequisites: [S13]
- maps_to: "Đồng bộ hóa"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S16 — Lỗi đồng thời thường gặp
- objective: Xác định được lost wakeup, TOCTOU (ví dụ access() + open()) và tranh chấp khóa trong mã thực tế.
- prerequisites: [S14, S15]
- maps_to: "Đồng bộ hóa"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ
- objective: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.
- prerequisites: [S02]
- maps_to: "Quản lý bộ nhớ"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S18 — Cấp phát động và phân mảnh bộ nhớ
- objective: Giải thích được cách allocator cấp phát và nguồn gốc phân mảnh trong và ngoài.
- prerequisites: [S17]
- maps_to: "Quản lý bộ nhớ"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S19 — Paging, bảng trang và TLB
- objective: Phân tích được lợi ích của bảng trang nhiều cấp và vai trò của TLB trong chuyển địa chỉ.
- prerequisites: [S18]
- maps_to: "Bộ nhớ ảo"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://pdos.csail.mit.edu/6.1810/2026/schedule.html]

## S20 — Demand paging và page fault
- objective: Mô tả được luồng xử lý page fault từ phần cứng đến kernel và khi nào cần đọc đĩa.
- prerequisites: [S19]
- maps_to: "Bộ nhớ ảo"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S21 — Chính sách thay thế trang và working set
- objective: So sánh được LRU và clock theo tỉ lệ trượt trang và chi phí cài đặt; giải thích working set như chính sách giữ tập trang thường trú.
- prerequisites: [S20]
- maps_to: "Bộ nhớ ảo"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S22 — Swapping, thrashing và quan hệ RAM–đĩa
- objective: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.
- prerequisites: [S21]
- maps_to: "Bộ nhớ ảo"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://docs.kernel.org/mm/index.html]

## S23 — mmap, bộ nhớ chia sẻ và copy-on-write
- objective: Áp dụng được mmap và copy-on-write để chia sẻ dữ liệu giữa tiến trình một cách có kiểm soát.
- prerequisites: [S03, S19]
- maps_to: "Bộ nhớ ảo"
- structural_sources: [https://pdos.csail.mit.edu/6.1810/2026/schedule.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous
- objective: So sánh được các mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm; đối chiếu readiness (select/epoll) với completion (POSIX AIO, io_uring).
- prerequisites: [S02]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/, https://man7.org/linux/man-pages/man7/io_uring.7.html]

## S25 — Chờ nhiều nguồn I/O: select, poll và epoll
- objective: Giải thích được khác biệt giữa select, poll và epoll theo độ phức tạp khi số kết nối tăng.
- prerequisites: [S24]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://cs162.org/, https://man7.org/linux/man-pages/man7/epoll.7.html]

## S26 — Interrupt, DMA và trình điều khiển thiết bị
- objective: Mô tả được đường đi của một interrupt từ thiết bị đến driver và chi phí xử lý.
- prerequisites: [S24]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://pdos.csail.mit.edu/6.1810/2026/schedule.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu
- objective: Phân tích được ảnh hưởng của seek và lập lịch yêu cầu đến độ trễ đĩa HDD/SSD.
- prerequisites: [S26]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://cs162.org/]

## S28 — Page cache, buffering và writeback
- objective: Giải thích được cách page cache che giấu độ trễ đĩa, ngữ nghĩa fsync và rủi ro mất dữ liệu khi writeback trễ.
- prerequisites: [S27, S22]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://docs.kernel.org/filesystems/index.html]

## S29 — Chọn mô hình I/O theo tải: event loop và thread pool
- objective: Đánh giá được khi nào dùng event loop và khi nào dùng thread pool theo tính chất công việc.
- prerequisites: [S25, S10, S06, S14]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S30 — Tài nguyên hệ thống và chủ sở hữu
- objective: Phân tích được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- prerequisites: [S03, S06, S13, S17]
- maps_to: "Vòng đời tài nguyên"
- structural_sources: [https://man7.org/linux/man-pages/man2/close.2.html, https://man7.org/linux/man-pages/man2/getrlimit.2.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S31 — Quy ước sở hữu và thứ tự giải phóng
- objective: Áp dụng được quy ước sở hữu và thứ tự giải phóng tài nguyên để tránh treo hoặc use-after-free.
- prerequisites: [S30, S06]
- maps_to: "Vòng đời tài nguyên"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết
- objective: Xác định được các dấu hiệu rò rỉ của descriptor, heap và luồng theo thời gian chạy.
- prerequisites: [S31]
- maps_to: "Rò rỉ tài nguyên"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên
- objective: Áp dụng được Valgrind, AddressSanitizer, lsof và /proc để khoanh vùng rò rỉ.
- prerequisites: [S32]
- maps_to: "Rò rỉ tài nguyên"
- structural_sources: [https://valgrind.org/docs/manual/mc-manual.html, https://clang.llvm.org/docs/AddressSanitizer.html, https://docs.kernel.org/filesystems/proc.html]

## S34 — Tắt máy chương trình an toàn và hủy tác vụ
- objective: Thiết kế được quy trình shutdown an toàn kích hoạt bằng SIGTERM/SIGINT, chặn signal trong worker, hủy tác vụ và giải phóng theo thứ tự nghịch.
- prerequisites: [S31, S29]
- maps_to: "Vòng đời tài nguyên"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S35 — Giới hạn tài nguyên, cgroup và backpressure
- objective: Áp dụng được ulimit, cgroup và backpressure để giữ hệ thống trong giới hạn tài nguyên.
- prerequisites: [S30, S17, S22]
- maps_to: "Vòng đời tài nguyên"
- structural_sources: [https://docs.kernel.org/admin-guide/cgroup-v2.html, https://cs162.org/]

## S36 — Định luật Little, hàng đợi và đuôi độ trễ
- objective: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- prerequisites: [S07]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://cs162.org/]

## S37 — Nghẽn CPU và bão chuyển ngữ cảnh
- objective: Xác định được nghẽn CPU qua run queue, thời gian chờ lập lịch và tần suất context switch.
- prerequisites: [S36, S10, S09]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://cs162.org/, https://docs.kernel.org/scheduler/index.html]

## S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm
- objective: Xác định được nghẽn bộ nhớ qua chỉ số page fault, swap và áp lực cấp phát.
- prerequisites: [S36, S22]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://docs.kernel.org/mm/index.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]

## S39 — Nghẽn I/O và thundering herd
- objective: Xác định được bão I/O qua độ trễ hàng đợi và thundering herd qua wakeup thừa (EPOLLEXCLUSIVE), phân biệt với tranh chấp khóa.
- prerequisites: [S36, S29, S13]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://cs162.org/, https://man7.org/linux/man-pages/man7/epoll.7.html]

## S40 — Quy trình chẩn đoán tổng hợp và thiết kế
- objective: Thiết kế được quy trình đo, khoanh vùng và khắc phục rò rỉ hoặc nghẽn cho một dịch vụ mẫu.
- prerequisites: [S37, S38, S39, S33, S35]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://cs162.org/, https://pages.cs.wisc.edu/~remzi/OSTEP/]

<!--
Phủ phạm vi đề xuất (trình tại G1, không phải nội dung kiến thức):
- Tiến trình và luồng → S01–S06
- Lập lịch CPU → S07–S09, S11
- Chuyển ngữ cảnh → S10
- Đồng bộ hóa → S12–S16
- Quản lý bộ nhớ → S17–S18
- Bộ nhớ ảo → S19–S23
- I/O blocking vs non-blocking → S24–S29
- Vòng đời tài nguyên → S30–S31, S34–S35
- Rò rỉ tài nguyên → S32–S33
- Nghẽn khi tải tăng → S36–S40

Ngoài phạm vi: IPC (pipe, socket, unix domain) — shared memory chỉ xét ở S23.

Nguồn cấu trúc đã dùng (3 nguồn độc lập trở lên):
- OSTEP, Operating Systems: Three Easy Pieces (giáo trình, T1) — https://pages.cs.wisc.edu/~remzi/OSTEP/
- MIT 6.1810 Operating System Engineering, schedule 2026 (khóa học đại học, T1) — https://pdos.csail.mit.edu/6.1810/2026/schedule.html
- UC Berkeley CS162 Operating Systems and System Programming (khóa học đại học, T1) — https://cs162.org/ (URL gốc trỏ học kỳ hiện hành; chưa có URL học kỳ cố định để ghim)
- Bổ trợ cho section chuyên biệt: Linux kernel docs (https://docs.kernel.org/...), man7 (https://man7.org/...), Valgrind/ASan docs
-->
