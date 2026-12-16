# Thread, process, RAM/disk, CPU scheduling, context switch, virtual memory, I/O blocking vs non-blocking, quản lý bộ nhớ và vòng đời tài nguyên (rò rỉ, nghẽn khi tải tăng)

- **Run:** `20261216-thread-process-memory-io`
- **Phiên bản:** 1.0.0
- **Ngày:** 2026-12-16
- **Mục tiêu:** understand
- **Trong phạm vi:** (Cartographer đề xuất)
- **Ngoài phạm vi:** —

## Tóm tắt điều hành
Sự cố tải tăng hiếm khi là một nguyên nhân đơn: nó thường là chuỗi rò rỉ tài nguyên làm cạn pool, cạn pool làm tăng thời gian chờ, và thời gian chờ làm tăng retry khiến tải đến vượt năng lực phục vụ [1157] [1159]. Vì thế phép đo trung bình dễ đánh lừa: utilization 5 phút có thể che một đỉnh 100% kéo dài vài giây, và PSI ra đời để lượng hóa phần thời gian task bị chặn thay vì phần thời gian tài nguyên bận [1154] [1156].

Luận điểm: khi độ trễ tăng dần theo thời gian chạy, hãy nghi rò rỉ trước và nghẽn sau, nhưng chỉ kết luận nguyên nhân gốc khi có bằng chứng cho từng mắt xích: số tài nguyên tăng đơn điệu, pool bị chiếm bởi đối tượng chờ, và thời gian chặn tăng tương ứng. Nếu chỉ thấy triệu chứng ở tầng ngoài, mọi biện pháp chỉ đẩy giới hạn ra xa thêm một chút [1149] [1150].

## Mục lục

1. Process và thread: mô hình thực thi cốt lõi
2. Vòng đời process: fork, exec, wait, exit
3. Vòng đời thread: create, join, detach, cancel
4. Cấu trúc dữ liệu kernel: PCB, TCB, task_struct
5. Context switch: cơ chế chuyển đổi ngữ cảnh
6. Đo chi phí context switch
7. Các chỉ số lập lịch: turnaround, response, fairness
8. Chính sách lập lịch cổ điển: FCFS, SJF, RR, priority
9. MLFQ: đa mức phản hồi
10. Lập lịch trên Linux: CFS và EEVDF
11. Lập lịch đa nhân: load balancing, affinity, NUMA
12. Lập lịch thời gian thực, priority inversion, starvation
13. Race condition, critical section, atomicity
14. Mutex, spinlock, futex
15. Condition variable, semaphore, monitor, RW lock
16. Deadlock, livelock, starvation
17. Atomics, memory model, lock-free cơ bản
18. Tranh chấp khóa: convoy, thundering herd, false sharing
19. Không gian địa chỉ ảo và MMU
20. Paging, page table nhiều cấp, TLB
21. Page fault, demand paging, swap, thrashing
22. Working set, RSS/PSS/USS, memory pressure, OOM
23. Allocator: malloc/free, arena, slab, fragmentation
24. Heap internals: metadata, tcache, jemalloc
25. mmap, page cache, dirty writeback, fsync
26. Copy-on-write và bộ nhớ sau fork
27. Huge pages, THP và chính sách NUMA
28. Stack, guard page và tràn stack
29. Blocking vs non-blocking I/O
30. Readiness: select, poll, epoll, kqueue
31. io_uring, AIO và zero-copy
32. Buffering: page cache, direct I/O, durability
33. Thiết bị lưu trữ: HDD, SSD, queue depth, latency
34. Mạng: socket buffer, backpressure, C10K
35. Vòng đời tài nguyên: acquire/release, RAII, refcount
36. Phát hiện rò rỉ bộ nhớ và file descriptor
37. Pool, bounded queue và backpressure
38. Queueing theory: Little's law, utilization, bottleneck
39. Observability: perf, eBPF, vmstat, flame graph
40. Case study tổng hợp: rò rỉ và nghẽn khi tải tăng
