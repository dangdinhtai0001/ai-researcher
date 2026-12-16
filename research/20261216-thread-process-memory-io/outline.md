---
run_id: 20261216-thread-process-memory-io
version: 1
generated_at: 2026-12-16T00:00:00Z
---
## S01 — Process và thread: mô hình thực thi cốt lõi
- objective: Giải thích được sự khác nhau giữa process và thread theo tài nguyên chia sẻ và đơn vị được lập lịch
- prerequisites: []
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-intro.pdf, https://cs162.org/static/lectures/3.pdf]
- kind: concept
- central_question: Điều gì thực sự được chia sẻ giữa các thread trong cùng một process?
- thesis: Process là đơn vị cô lập tài nguyên, còn thread là đơn vị thực thi chia sẻ không gian địa chỉ với chi phí chuyển đổi thấp hơn
- argument_steps: Một process sở hữu những gì mà thread không sở hữu riêng? -> Vì sao kernel phải nhìn thấy từng thread như một thực thể lập lịch? -> Khi nào dùng nhiều process lại rẻ hơn nhiều thread?

## S02 — Vòng đời process: fork, exec, wait, exit
- objective: Mô tả được vòng đời process từ tạo lập đến thu hồi qua fork, exec, wait và exit
- prerequisites: [S01]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-api.pdf, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: mechanism
- central_question: Điều gì khiến một process đã kết thúc vẫn chiếm tài nguyên?
- thesis: Vòng đời process là chuỗi chuyển trạng thái có chủ đích, và mỗi trạng thái trung gian đều có chi phí tài nguyên phải được thu hồi đúng cách
- argument_steps: fork sao chép những gì và chia sẻ những gì? -> exec thay đổi không gian địa chỉ ra sao? -> Vì sao zombie tồn tại và wait giải quyết nó thế nào?

## S03 — Vòng đời thread: create, join, detach, cancel
- objective: Áp dụng được các quy tắc join, detach và cancel để tránh thread mồ côi hoặc rò rỉ tài nguyên
- prerequisites: [S01]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/threads-api.pdf, https://cs162.org/static/lectures/3.pdf]
- kind: api
- central_question: Tài nguyên của một thread được giải phóng khi nào?
- thesis: Thread chưa join hoặc chưa detach giữ lại stack và descriptor, nên vòng đời thread phải được quản lý tường minh
- argument_steps: join khác detach ở điểm nào? -> Điều gì xảy ra với stack của thread khi nó kết thúc? -> Vì sao cancel là thao tác nguy hiểm cần điểm hủy?

## S04 — Cấu trúc dữ liệu kernel: PCB, TCB, task_struct
- objective: Phân tích được cách kernel biểu diễn process và thread trong các cấu trúc dữ liệu của nó
- prerequisites: [S01]
- maps_to: "Thread, process"
- structural_sources: [https://pdos.csail.mit.edu/6.1810/2024/schedule.html, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf]
- kind: mechanism
- central_question: Kernel lưu trạng thái gì cho mỗi thực thể thực thi?
- thesis: PCB và TCB là nơi hội tụ mọi trạng thái lập lịch, tài nguyên và bảo mật, nên cấu trúc của chúng quyết định chi phí vận hành
- argument_steps: PCB chứa những trường nào và vì sao? -> Linux hợp nhất process và thread trong task_struct như thế nào? -> Chi phí bộ nhớ của mỗi task ảnh hưởng gì đến giới hạn số thread?

## S05 — Context switch: cơ chế chuyển đổi ngữ cảnh
- objective: Mô tả được các bước lưu và khôi phục ngữ cảnh khi CPU chuyển giữa hai thực thể thực thi
- prerequisites: [S02, S03, S04]
- maps_to: "Context switch"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-mechanisms.pdf, https://cs162.org/static/lectures/3.pdf]
- kind: mechanism
- central_question: Khi nào kernel được phép chuyển ngữ cảnh và nó phải bảo toàn những gì?
- thesis: Context switch là thao tác phối hợp giữa phần cứng và kernel, và mỗi lần chuyển đổi đều kéo theo chi phí ẩn ngoài việc lưu thanh ghi
- argument_steps: Những trạng thái nào buộc phải được lưu khi chuyển ngữ cảnh? -> Vì sao chuyển đổi giữa hai thread cùng process rẻ hơn giữa hai process? -> Điều gì xảy ra với TLB và cache sau khi chuyển?

## S06 — Đo chi phí context switch
- objective: Tính được chi phí context switch thực nghiệm và phân biệt chi phí trực tiếp với chi phí gián tiếp do cache
- prerequisites: [S05]
- maps_to: "Context switch"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-multi.pdf, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: measurement
- central_question: Làm sao tách chi phí chuyển ngữ cảnh thuần túy khỏi hiệu ứng làm nóng lại cache?
- thesis: Benchmark chuyển ngữ cảnh chỉ có ý nghĩa khi kiểm soát được kích thước working set và loại bỏ chi phí hệ thống đo lường
- argument_steps: Đo context switch bằng cách nào mà không lẫn syscall overhead? -> Working set lớn làm số đo thay đổi ra sao? -> Khi nào tăng thread lại làm giảm thông lượng?

## S07 — Các chỉ số lập lịch: turnaround, response, fairness
- objective: So sánh được các chỉ số đánh giá chính sách lập lịch và mâu thuẫn giữa chúng
- prerequisites: [S02]
- maps_to: "CPU scheduling"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf, https://cs162.org/static/lectures/10.pdf]
- kind: concept
- central_question: Vì sao không thể tối ưu đồng thời mọi chỉ số lập lịch?
- thesis: Turnaround, response time và fairness kéo nhau theo các hướng khác nhau, nên lập lịch luôn là bài toán đánh đổi có trọng số
- argument_steps: Turnaround time đo điều gì khác response time? -> Fairness xung đột với throughput ra sao? -> Workload nào nên ưu tiên chỉ số nào?

## S08 — Chính sách lập lịch cổ điển: FCFS, SJF, RR, priority
- objective: Đánh giá được ưu nhược điểm của các chính sách FCFS, SJF, round robin và priority trên cùng một workload
- prerequisites: [S07]
- maps_to: "CPU scheduling"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf, https://cs162.org/static/lectures/10.pdf]
- kind: tradeoff
- central_question: Chính sách nào phù hợp với workload nào và cái giá phải trả là gì?
- thesis: Không có chính sách tối ưu phổ quát, chỉ có chính sách phù hợp với phân bố công việc và mục tiêu đáp ứng
- argument_steps: FCFS gây convoy effect khi nào? -> SJF tối ưu turnaround nhưng thất bại ra sao khi không biết trước độ dài job? -> Round robin cân bằng response time với chi phí chuyển ngữ cảnh thế nào?

## S09 — MLFQ: đa mức phản hồi
- objective: Phân tích được cách MLFQ điều chỉnh độ ưu tiên theo hành vi của job và các cơ chế chống lạm dụng
- prerequisites: [S08]
- maps_to: "CPU scheduling"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf, https://cs162.org/static/lectures/11.pdf]
- kind: mechanism
- central_question: Làm sao scheduler học được hành vi của job mà không cần biết trước?
- thesis: MLFQ xấp xỉ SJF bằng phản hồi lịch sử, nhưng cần cơ chế chống starvation và gaming để giữ tính đúng đắn
- argument_steps: Job ngắn được ưu tiên nhờ đâu? -> Gaming priority diễn ra thế nào và chống bằng cách nào? -> Vì sao cần định kỳ nâng ưu tiên toàn bộ job?

## S10 — Lập lịch trên Linux: CFS và EEVDF
- objective: Mô tả được cách CFS và EEVDF phân chia CPU theo weight và độ trễ mục tiêu
- prerequisites: [S08, S09]
- maps_to: "CPU scheduling"
- structural_sources: [https://cs162.org/static/lectures/11.pdf, https://www.kernel.org/doc/html/latest/]
- kind: mechanism
- central_question: Làm sao scheduler công bằng mà vẫn đáp ứng độ trễ cho tác vụ tương tác?
- thesis: CFS dùng vruntime để xấp xỉ công bằng và EEVDF bổ sung khái niệm lag và thời hạn để kiểm soát độ trễ tốt hơn
- argument_steps: vruntime được cập nhật theo weight như thế nào? -> EEVDF chọn task kế tiếp dựa trên lag và deadline ra sao? -> Nice value biến thành trọng số CPU thế nào?

## S11 — Lập lịch đa nhân: load balancing, affinity, NUMA
- objective: Phân tích được các quyết định cân bằng tải, ghim CPU và đặt bộ nhớ trong hệ nhiều nhân
- prerequisites: [S10]
- maps_to: "CPU scheduling"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-multi.pdf, https://cs162.org/static/lectures/11.pdf]
- kind: mechanism
- central_question: Làm sao giữ các nhân bận đều mà không phá hỏng locality?
- thesis: Cân bằng tải và locality là hai mục tiêu xung đột, nên scheduler dùng affinity, work stealing và miền NUMA để thỏa hiệp
- argument_steps: Vì sao migrate task làm mất cache? -> Work stealing giảm mất cân bằng ra sao? -> NUMA khiến việc đặt bộ nhớ quan trọng thế nào?

## S12 — Lập lịch thời gian thực, priority inversion, starvation
- objective: Phân tích được các triệu chứng starvation và priority inversion trong hệ có độ ưu tiên
- prerequisites: [S10, S11]
- maps_to: "CPU scheduling"
- structural_sources: [https://cs162.org/static/lectures/12.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf]
- kind: diagnosis
- central_question: Vì sao tác vụ ưu tiên cao có thể bị chặn bởi tác vụ ưu tiên thấp?
- thesis: Priority inversion là hệ quả của việc chia sẻ tài nguyên giữa các mức ưu tiên, và cần inheritance hoặc ceiling protocol để khắc phục
- argument_steps: Ba tác vụ có ưu tiên khác nhau chia sẻ một khóa thì điều gì xảy ra? -> Priority inheritance giải quyết phần nào của vấn đề? -> Làm sao phát hiện starvation trên hệ thống thật?

## S13 — Race condition, critical section, atomicity
- objective: Giải thích được vì sao race condition xuất hiện và điều kiện nào một critical section phải thỏa
- prerequisites: [S03]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf, https://cs162.org/static/lectures/6.pdf]
- kind: concept
- central_question: Vì sao một dòng lệnh C có thể không phải một thao tác nguyên tử?
- thesis: Race condition nảy sinh từ xen kẽ không kiểm soát trên trạng thái chia sẻ, và mutual exclusion chỉ là một trong ba điều kiện cần
- argument_steps: Count++ gồm những bước máy nào? -> Ba điều kiện của critical section là gì? -> Vì sao chỉ khóa đôi khi vẫn chưa đủ?

## S14 — Mutex, spinlock, futex
- objective: So sánh được mutex, spinlock và futex theo chi phí và tình huống sử dụng
- prerequisites: [S13]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf, https://cs162.org/static/lectures/7.pdf]
- kind: mechanism
- central_question: Khi nào nên quay vòng chờ khóa thay vì ngủ?
- thesis: Spinlock lãng phí CPU khi chờ dài còn mutex trả chi phí syscall, và futex kết hợp hai chiến lược để có giải pháp thích nghi
- argument_steps: Spinlock hiệu quả trong trường hợp nào? -> Vì sao xây dựng mutex chỉ bằng spinlock là sai? -> Futex phối hợp fast path user-space với slow path kernel ra sao?

## S15 — Condition variable, semaphore, monitor, RW lock
- objective: Áp dụng được condition variable, semaphore, monitor và RW lock vào các bài toán đồng bộ điển hình
- prerequisites: [S14]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf, https://cs162.org/static/lectures/9.pdf]
- kind: api
- central_question: Công cụ đồng bộ nào diễn đạt bài toán của bạn rõ ràng nhất?
- thesis: Mỗi primitive mã hóa một bất biến khác nhau, nên chọn sai primitive là nguồn gốc của nhiều lỗi khó tái hiện
- argument_steps: Vì sao condition variable luôn đi cùng một mutex? -> Semaphore biểu diễn được những ràng buộc nào mà mutex không? -> Monitor giải quyết vấn đề gì của khóa thủ công?

## S16 — Deadlock, livelock, starvation
- objective: Phân tích được deadlock và phân biệt với livelock và starvation dựa trên trạng thái tài nguyên
- prerequisites: [S15]
- maps_to: "Thread, process"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf, https://cs162.org/static/lectures/13.pdf]
- kind: diagnosis
- central_question: Làm sao phân biệt một hệ treo do deadlock với một hệ vẫn chạy nhưng không tiến triển?
- thesis: Deadlock cần đủ bốn điều kiện Coffman, và mỗi điều kiện bị phá vỡ mở ra một chiến lược phòng ngừa khác nhau
- argument_steps: Bốn điều kiện Coffman là gì? -> Deadlock detection khác avoidance ở đâu? -> Livelock và starvation khác deadlock ở dấu hiệu quan sát nào?

## S17 — Atomics, memory model, lock-free cơ bản
- objective: Mô tả được vai trò của atomic operation và thứ tự bộ nhớ trong cấu trúc không khóa
- prerequisites: [S14]
- maps_to: "Thread, process"
- structural_sources: [https://cs162.org/static/lectures/8.pdf, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: mechanism
- central_question: Vì sao compiler và CPU có thể đảo thứ tự hai thao tác bộ nhớ?
- thesis: Lock-free đúng đắn không chỉ cần CAS mà cần hiểu memory ordering, ABA và tiến trình đảm bảo của thuật toán
- argument_steps: CAS đảm bảo gì và không đảm bảo gì? -> Acquire và release ngăn loại tái sắp xếp nào? -> Vì sao lock-free không đồng nghĩa wait-free?

## S18 — Tranh chấp khóa: convoy, thundering herd, false sharing
- objective: Phân tích được ba dạng suy giảm hiệu năng do tranh chấp khóa phổ biến
- prerequisites: [S14, S15]
- maps_to: "Thread, process"
- structural_sources: [https://cs162.org/static/lectures/8.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks-usage.pdf]
- kind: diagnosis
- central_question: Vì sao thêm thread lại làm hệ chậm đi khi khóa trở thành điểm hội tụ?
- thesis: Convoy, thundering herd và false sharing đều là nghẽn ở mức cache-line hoặc hàng đợi, nên cách chữa khác nhau hoàn toàn
- argument_steps: Lock convoy hình thành thế nào? -> Thundering herd xảy ra khi nhiều chờ đợi cùng được đánh thức ra sao? -> False sharing gây mất hiệu năng qua cơ chế coherence nào?

## S19 — Không gian địa chỉ ảo và MMU
- objective: Giải thích được vai trò của MMU trong việc ánh xạ địa chỉ ảo sang địa chỉ vật lý
- prerequisites: [S01]
- maps_to: "RAM/disk, virtual memory"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf, https://cs162.org/static/lectures/14.pdf]
- kind: concept
- central_question: Vì sao chương trình không cần biết mình nằm ở đâu trong RAM?
- thesis: Địa chỉ ảo là lớp gián tiếp cho phép cô lập, chia sẻ và di trú mà chương trình không hay biết
- argument_steps: MMU dịch địa chỉ ở thời điểm nào? -> Không gian địa chỉ ảo tạo cô lập ra sao? -> Vì sao mỗi process có thể cùng thấy một địa chỉ ảo giống nhau?

## S20 — Paging, page table nhiều cấp, TLB
- objective: Phân tích được đường đi của một truy cập bộ nhớ qua page table nhiều cấp và TLB
- prerequisites: [S19]
- maps_to: "RAM/disk, virtual memory"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf, https://cs162.org/static/lectures/15.pdf]
- kind: mechanism
- central_question: Vì sao dịch địa chỉ không làm chậm mọi truy cập bộ nhớ?
- thesis: TLB biến phép dịch địa chỉ nhiều cấp thành chi phí gần như miễn phí ở hit rate cao, còn page table nhiều cấp giữ bộ nhớ trang bị chiếm ở mức chấp nhận được
- argument_steps: Một lần dịch địa chỉ cần đọc bao nhiêu mức page table? -> TLB hit khác TLB miss ở chi phí nào? -> Vì sao page table nhiều cấp tiết kiệm bộ nhớ hơn mảng phẳng?

## S21 — Page fault, demand paging, swap, thrashing
- objective: Mô tả được luồng xử lý page fault và dấu hiệu thrashing khi hệ lý bộ nhớ quá tải
- prerequisites: [S20]
- maps_to: "RAM/disk, virtual memory"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf, https://cs162.org/static/lectures/16.pdf]
- kind: mechanism
- central_question: Điều gì xảy ra khi working set lớn hơn bộ nhớ vật lý?
- thesis: Demand paging giúp quá cam kết bộ nhớ nhưng thrashing cho thấy khi working set vượt RAM, chi phí phân trang vượt xa lợi ích
- argument_steps: Page fault được xử lý qua những bước nào? -> Page replacement policy ảnh hưởng hit rate ra sao? -> Thrashing biểu hiện qua những chỉ số nào?

## S22 — Working set, RSS/PSS/USS, memory pressure, OOM
- objective: Xác định được mức tiêu thụ bộ nhớ thực sự của process bằng RSS, PSS, USS và nhận diện memory pressure
- prerequisites: [S21]
- maps_to: "RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-complete.pdf, https://www.kernel.org/doc/html/latest/]
- kind: measurement
- central_question: Vì sao tổng RSS của các process thường lớn hơn RAM thực tế?
- thesis: RSS đếm trùng trang chia sẻ, nên PSS mới phản ánh đóng góp thực của từng process và OOM là kết quả cuối của memory pressure không được xử lý
- argument_steps: RSS, PSS và USS khác nhau ở cách chia trang chia sẻ thế nào? -> Page cache được tính vào ai? -> OOM killer chọn nạn nhân theo tiêu chí gì?

## S23 — Allocator: malloc/free, arena, slab, fragmentation
- objective: Phân tích được cách allocator cấp phát và tái sử dụng bộ nhớ, cùng nguồn gốc fragmentation
- prerequisites: [S19]
- maps_to: "RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf]
- kind: mechanism
- central_question: Vì sao free() không trả bộ nhớ về hệ điều hành?
- thesis: Allocator thương mại hy sinh trả bộ nhớ ngay để đổi lấy tốc độ, nên fragment nội bộ và ngoại vi là cái giá phải đo chứ không phải phỏng đoán
- argument_steps: Free list quản lý khối trống thế nào? -> Fragmentation ngoại vi khác nội bộ ra sao? -> Arena và slab giảm tranh chấp đa nhân thế nào?

## S24 — Heap internals: metadata, tcache, jemalloc
- objective: Phân tích được cách glibc malloc và jemalloc tổ chức metadata, tcache và size class
- prerequisites: [S23]
- maps_to: "RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: mechanism
- central_question: Metadata của heap ảnh hưởng gì đến dung lượng thực và bảo mật?
- thesis: Tcache và size class tăng tốc dịch vụ đáng kể nhưng tạo ra các đường tấn công và các dạng phình bộ nhớ cần hiểu rõ
- argument_steps: Mỗi khối cấp phát mang metadata gì? -> Tcache làm gì cho fast path? -> Jemalloc phân vùng theo arena và size class ra sao?

## S25 — mmap, page cache, dirty writeback, fsync
- objective: Mô tả được luồng dữ liệu từ write() qua page cache đến thiết bị lưu trữ bền vững
- prerequisites: [S20]
- maps_to: "RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/file-intro.pdf, https://www.kernel.org/doc/html/latest/]
- kind: mechanism
- central_question: Khi write() trả về, dữ liệu đã thực sự nằm trên đĩa chưa?
- thesis: Page cache khiến I/O ghi nhanh nhưng không bền vững, và chỉ fsync cùng hiểu biết writeback mới đảm bảo durability
- argument_steps: write() đi qua những lớp nào trước khi chạm đĩa? -> Dirty page được ghi lại khi nào? -> fsync đảm bảo điều gì mà fdatasync không bảo đảm?

## S26 — Copy-on-write và bộ nhớ sau fork
- objective: Giải thích được cơ chế copy-on-write khiến fork tiết kiệm bộ nhớ và các bẫy đi kèm
- prerequisites: [S02, S20]
- maps_to: "Thread, process, RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-mechanism.pdf, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: mechanism
- central_question: Vì sao fork() gần như tức thời dù process có thể dùng hàng gigabyte?
- thesis: Copy-on-write biến fork thành chia sẻ trang ghi-on-write, nhưng chi phí thực lại chuyển sang các page fault sau đó
- argument_steps: Trang được đánh dấu read-only ở đâu? -> Page fault xảy ra khi bên nào ghi? -> Vì sao fork trong process đa thread nguy hiểm?

## S27 — Huge pages, THP và chính sách NUMA
- objective: Đánh giá được đánh đổi giữa huge page, transparent huge page và chính sách NUMA cho hiệu năng bộ nhớ
- prerequisites: [S20, S22]
- maps_to: "RAM/disk, virtual memory"
- structural_sources: [https://www.kernel.org/doc/html/latest/, https://pages.cs.wisc.edu/~remzi/OSTEP/vm-smalltables.pdf]
- kind: tradeoff
- central_question: Khi nào trang lớn tăng tốc và khi nào nó phản tác dụng?
- thesis: Trang lớn giảm TLB miss nhưng tăng chi phí fault, lãng phí nội bộ và khó thu hồi, nên lợi ích phụ thuộc workload truy cập
- argument_steps: Huge page giảm áp lực TLB bao nhiêu? -> Khi nào THP gây khựng do compaction? -> NUMA policy ảnh hưởng độ trễ truy cập bộ nhớ ra sao?

## S28 — Stack, guard page và tràn stack
- objective: Mô tả được cách stack thread được cấp phát, bảo vệ và cách nhận diện tràn stack
- prerequisites: [S19]
- maps_to: "Thread, process, RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/vm-segmentation.pdf, https://cs162.org/static/lectures/14.pdf]
- kind: mechanism
- central_question: Điều gì chặn một stack frame vô tình ghi đè vùng nhớ khác?
- thesis: Guard page biến tràn stack thành lỗi tường minh thay vì ghi đè âm thầm, và kích thước stack là tham số vận hành quan trọng của server đa thread
- argument_steps: Stack mọc theo hướng nào và được ánh xạ ra sao? -> Guard page gây SIGSEGV như thế nào? -> Vì sao server nhiều thread cần stack nhỏ hơn mặc định?

## S29 — Blocking vs non-blocking I/O
- objective: Giải thích được ngữ nghĩa khác nhau của read/write blocking và non-blocking, cùng vai trò của EAGAIN
- prerequisites: [S28]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/file-devices.pdf, https://cs162.org/static/lectures/5.pdf]
- kind: concept
- central_question: Điều gì xảy ra với thread gọi read() khi dữ liệu chưa sẵn sàng?
- thesis: Blocking chuyển chi phí chờ sang scheduler còn non-blocking chuyển sang ứng dụng, nên lựa chọn là bài toán về nơi đặt trạng thái chờ
- argument_steps: read() blocking đi qua những trạng thái nào? -> O_NONBLOCK thay đổi hành vi trả về ra sao? -> EAGAIN khác lỗi thật ở điểm nào?

## S30 — Readiness: select, poll, epoll, kqueue
- objective: So sánh được select, poll và epoll về độ phức tạp và hành vi level-triggered so với edge-triggered
- prerequisites: [S29]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://man7.org/linux/man-pages/man7/epoll.7.html, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-events.pdf, https://cs162.org/static/lectures/18.pdf]
- kind: api
- central_question: Vì sao epoll mở rộng tốt hơn select khi số descriptor tăng?
- thesis: select và poll quét toàn bộ tập descriptor mỗi lần gọi còn epoll duy trì interest list trong kernel, khiến chi phí tỉ lệ với số sự kiện thay vì số descriptor
- argument_steps: select chịu giới hạn và chi phí gì? -> Interest list và ready list của epoll khác poll thế nào? -> Edge-triggered đòi hỏi quy tắc lập trình gì?

## S31 — io_uring, AIO và zero-copy
- objective: Mô tả được mô hình completion-based của io_uring và lợi ích zero-copy cho I/O hiệu năng cao
- prerequisites: [S30]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://www.kernel.org/doc/html/latest/, https://cs162.org/static/lectures/18.pdf]
- kind: api
- central_question: Vì sao readiness-based I/O vẫn chưa đủ cho thiết bị lưu trữ tốc độ cao?
- thesis: io_uring giảm syscall bằng submission và completion queue dùng chung, còn zero-copy loại bỏ sao chép dữ liệu trung gian giữa kernel và user
- argument_steps: Readiness khác completion ở đâu? -> SQ và CQ của io_uring hoạt động thế nào? -> sendfile và splice tiết kiệm những lần sao chép nào?

## S32 — Buffering: page cache, direct I/O, durability
- objective: Đánh giá được đánh đổi giữa buffered I/O, direct I/O và các mức đảm bảo bền vững
- prerequisites: [S25, S29]
- maps_to: "RAM/disk, I/O blocking vs non-blocking"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/file-intro.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/file-implementation.pdf]
- kind: tradeoff
- central_question: Khi nào nên bỏ page cache để đọc ghi trực tiếp thiết bị?
- thesis: Buffered I/O tối ưu thông lượng nhờ cache nhưng làm mờ thời điểm bền vững, còn direct I/O đổi thông lượng lấy kiểm soát và độ trễ dự đoán được
- argument_steps: Page cache tăng tốc loại truy cập nào? -> Direct I/O phù hợp với ứng dụng nào? -> Các mức bền vững write, fdatasync, fsync khác nhau ra sao?

## S33 — Thiết bị lưu trữ: HDD, SSD, queue depth, latency
- objective: Xác định được đặc tính độ trễ và thông lượng của HDD và SSD dưới các mức queue depth khác nhau
- prerequisites: [S32]
- maps_to: "RAM/disk"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/file-disks.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/file-ssd.pdf, https://cs162.org/static/lectures/19.pdf]
- kind: measurement
- central_question: Vì sao SSD cần nhiều I/O song song để đạt thông lượng tối đa?
- thesis: HDD bị giới hạn bởi chuyển đầu từ còn SSD bị giới hạn bởi kênh và độ song song, nên queue depth và kích thước I/O quyết định hiệu năng thực
- argument_steps: Seek time và rotational latency chi phối HDD ra sao? -> Flash dịch erase block lớn thành ghi nhỏ thế nào? -> Queue depth ảnh hưởng IOPS và độ trễ đuôi ra sao?

## S34 — Mạng: socket buffer, backpressure, C10K
- objective: Phân tích được vòng đời một kết nối mạng từ socket buffer đến mô hình server chịu tải cao
- prerequisites: [S30, S33]
- maps_to: "I/O blocking vs non-blocking"
- structural_sources: [https://cs162.org/static/lectures/5.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-events.pdf]
- kind: tradeoff
- central_question: Vì sao mô hình thread-per-request sụp đổ ở hàng chục nghìn kết nối?
- thesis: Giới hạn thực của server mạng là bộ nhớ mỗi kết nối và chi phí chuyển ngữ cảnh, nên event loop với non-blocking I/O thắng ở quy mô lớn nhưng thua ở độ đơn giản
- argument_steps: Socket buffer và flow control gây backpressure thế nào? -> Thread-per-request tốn bộ nhớ ở đâu? -> Event loop phải xử lý tác vụ blocking ra sao?

## S35 — Vòng đời tài nguyên: acquire/release, RAII, refcount
- objective: Áp dụng được các mẫu quản lý vòng đời tài nguyên để tránh rò rỉ trên mọi đường thoát
- prerequisites: [S28]
- maps_to: "Vòng đời tài nguyên"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-api.pdf, https://www.kernel.org/doc/html/latest/]
- kind: concept
- central_question: Làm sao đảm bảo tài nguyên được trả trên cả đường lỗi lẫn đường thành công?
- thesis: Rò rỉ là hệ quả của quyền sở hữu mơ hồ, nên gắn vòng đời với phạm vi hoặc bộ đếm tham chiếu là cách giải quyết gốc rễ
- argument_steps: Những đường thoát nào dễ bỏ sót release? -> RAII buộc release ở đâu? -> Refcount sai gây rò rỉ hoặc use-after-free thế nào?

## S36 — Phát hiện rò rỉ bộ nhớ và file descriptor
- objective: Xác định được rò rỉ bộ nhớ và descriptor bằng công cụ và dấu hiệu hệ thống
- prerequisites: [S35, S24, S22]
- maps_to: "Rò rỉ tài nguyên"
- structural_sources: [https://www.kernel.org/doc/html/latest/, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: diagnosis
- central_question: Làm sao phân biệt rò rỉ thật với phình bộ nhớ do allocator giữ lại?
- thesis: Rò rỉ cần được chứng minh bằng xu hướng tăng dài hạn có stack trace nguồn, vì RSS tăng đơn thuần không đủ kết luận
- argument_steps: Valgrind và heaptrack chỉ ra điều gì khác nhau? -> Descriptor rò rỉ quan sát qua đâu? -> Làm sao loại trừ cache và fragmentation trước khi kết luận rò rỉ?

## S37 — Pool, bounded queue và backpressure
- objective: Thiết kế được pool tài nguyên có giới hạn và cơ chế backpressure chống quá tải
- prerequisites: [S35, S34]
- maps_to: "Nghẽn khi tải tăng, Vòng đời tài nguyên"
- structural_sources: [https://cs162.org/static/lectures/20.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/threads-events.pdf]
- kind: tradeoff
- central_question: Vì sao hàng đợi không giới hạn thường che giấu thay vì giải quyết quá tải?
- thesis: Hàng đợi hữu hạn biến quá tải thành tín hiệu đo được, còn hàng đợi vô hạn chỉ hoãn sụp đổ và làm độ trễ bùng nổ trước khi hỏng hẳn
- argument_steps: Hàng đợi vô hạn che giấu điều gì? -> Backpressure lan ngược lên producer ra sao? -> Pool cạn kiệt biểu hiện thành những lỗi nào?

## S38 — Queueing theory: Little's law, utilization, bottleneck
- objective: Tính được độ trễ dự kiến theo Little's law và nhận diện điểm nghẽn khi utilization tăng
- prerequisites: [S07]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://cs162.org/static/lectures/20.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched.pdf]
- kind: measurement
- central_question: Vì sao độ trễ tăng phi tuyến khi hệ tiến gần công suất tối đa?
- thesis: Ở utilization cao, thời gian chờ trong hàng đợi tăng theo cấp số nhân, nên giữ tải dưới một ngưỡng an toàn quan trọng hơn tăng công suất đỉnh
- argument_steps: Little's law liên hệ số việc đang xử lý, thông lượng và độ trễ thế nào? -> Đường cong độ trễ theo utilization có dạng gì? -> Làm sao xác định điểm nghẽn thực sự?

## S39 — Observability: perf, eBPF, vmstat, flame graph
- objective: Áp dụng được bộ công cụ quan sát để khoanh vùng nghẽn CPU, bộ nhớ, I/O và khóa
- prerequisites: [S06, S22, S33, S38]
- maps_to: "Nghẽn khi tải tăng"
- structural_sources: [https://www.kernel.org/doc/html/latest/, https://pdos.csail.mit.edu/6.1810/2024/schedule.html]
- kind: measurement
- central_question: Chỉ số nào chỉ ra nghẽn đang nằm ở CPU, bộ nhớ, I/O hay khóa?
- thesis: Điều tra nghẽn phải đi từ chỉ số thô đến profile có ngữ cảnh, vì mỗi tầng quan sát chỉ trả lời được một loại câu hỏi
- argument_steps: vmstat và pidstat cho thấy dấu hiệu gì đầu tiên? -> perf và eBPF bổ sung ngữ cảnh nào? -> Flame graph giúp phát hiện hot path ra sao?

## S40 — Case study tổng hợp: rò rỉ và nghẽn khi tải tăng
- objective: Phân tích được một sự cố tổng hợp vừa rò rỉ tài nguyên vừa nghẽn bằng quy trình loại suy có bằng chứng
- prerequisites: [S36, S37, S38, S39]
- maps_to: "Rò rỉ tài nguyên, Nghẽn khi tải tăng"
- structural_sources: [https://www.kernel.org/doc/html/latest/, https://cs162.org/static/lectures/20.pdf, https://pages.cs.wisc.edu/~remzi/OSTEP/vm-complete.pdf]
- kind: diagnosis
- central_question: Làm sao tách nguyên nhân gốc khỏi triệu chứng khi độ trễ tăng dần theo thời gian chạy?
- thesis: Sự cố tải tăng thường là chuỗi nhân quả giữa rò rỉ, cạn pool và suy giảm thông lượng, nên phải đo theo từng mắt xích thay vì đoán theo triệu chứng
- argument_steps: Dấu hiệu nào phân biệt rò rỉ tiến triển với nghẽn tức thời? -> Cạn pool và tăng độ trễ liên hệ nhân quả thế nào? -> Bằng chứng nào đủ để xác nhận nguyên nhân gốc?
