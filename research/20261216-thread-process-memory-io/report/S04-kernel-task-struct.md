# S04 — Cấu trúc dữ liệu kernel: PCB, TCB, task_struct

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước cho thấy process và thread khác nhau ở tài nguyên chia sẻ; chương này hỏi kernel ghi lại sự khác biệt đó trong bộ nhớ như thế nào. PCB, TCB và `task_struct` không cùng cấp: PCB và TCB là hai vai trò khái niệm (khối trạng thái của process và của thread) [C-S04-001] [C-S04-002], còn `task_struct` là đối tượng cụ thể của Linux đảm nhận cả hai [C-S04-003].

## Câu hỏi của nhánh

Kernel lưu trạng thái gì cho mỗi thực thể thực thi, và vì sao cách đóng gói trạng thái đó quyết định cả chi phí bộ nhớ lẫn độ phức tạp vận hành của hệ thống?

## Phân tích chi tiết

### PCB phải mang đủ trạng thái để một process bị dừng ở bất kỳ đâu rồi chạy tiếp

PCB, viết tắt của process control block, là cấu trúc dữ liệu kernel biểu diễn một process: trạng thái, program counter, thanh ghi CPU, thông tin lập lịch, quản lý bộ nhớ, trạng thái I/O và thông tin kế toán; trong Linux PCB chính là `task_struct` [C-S04-001]. Có thể đọc danh sách đó như bốn câu hỏi: process đang ở đâu và chạy tiếp từ đâu (ngữ cảnh CPU), có được chọn chạy không (trạng thái, lập lịch), nhìn thấy bộ nhớ và tệp nào (mm, I/O), và đã tiêu bao nhiêu tài nguyên (kế toán).

Kích thước của khối đó trải trên một dải rất rộng. Ở một cực, `struct proc` của xv6 chỉ gồm state, pid, kstack, pagetable, trapframe, context, ofile, cwd và name; ở cực kia, `task_struct` của Linux gần 8KB [C-S04-004]. pahole trên vmlinux kernel 5.10 đo được 7168 byte, 112 cacheline, 155 member, riêng `thread_struct` đã 4288 byte; bản phân tích kernel 6.6 ghi nhận hơn 300 member và khoảng 1600 dòng định nghĩa [C-S04-009]. Điều này cho thấy kích thước đến từ các tính năng được thêm dần vào cùng một đối tượng, không từ dữ liệu thực thi tối thiểu.

Lịch sử cũng cho thấy PCB từng bị ràng buộc với kernel stack. Trong Linux 2.2.x, `task_struct` trên i386 chỉ 960 byte và được đặt ở đáy kernel stack 8 KiB, chỉ còn khoảng 7232 byte cho stack, và `current` được suy ra từ stack pointer [C-S04-012]. Thông tin lịch sử này chưa xác minh (hai nguồn T3 là tài liệu cũ), nhưng cấu trúc của vấn đề thì rõ: đặt PCB cạnh stack khiến hai nhu cầu bộ nhớ tranh nhau một khoản cố định. Vậy nếu mỗi thread là một task, phần nào của khối này được chia sẻ?

### Linux hợp nhất hai khái niệm: mỗi thread là một `task_struct`, process chỉ là thread group

Linux dùng `task_struct` cho cả process lẫn thread: mỗi thread có một `task_struct`, process là thread group với `group_leader` và `tgid`, và `getpid()` trả về `tgid` [C-S04-003]. Đơn vị scheduler nhìn thấy luôn là task; process chỉ là nhãn nhóm gắn lên các task có chung `tgid`. Hệ quả là không có bảng PCB riêng trỏ xuống danh sách TCB như sơ đồ giáo trình vẽ; các task ngang hàng cùng trỏ tới tài nguyên chung.

Phần chia sẻ được thể hiện bằng con trỏ, không bằng quan hệ chứa đựng. `task_struct` lưu state, stack pointer, pid/tgid, parent/children, mm/active_mm, files, fs, signal/sighand, cred, sched_class, `sched_entity` với `se.vruntime` cho CFS/EEVDF, và `thread_struct` cho trạng thái CPU phụ thuộc kiến trúc [C-S04-005]. Những trường như `mm`, `files`, `signal`, `cred` có thể cùng trỏ tới một đối tượng mà nhiều task chia sẻ [C-S04-025]. Vì vậy thay đổi qua một thread có thể hiện ra ở mọi thread, tùy trường là con trỏ chung hay dữ liệu riêng.

Ranh giới chia sẻ đi theo POSIX: thuộc tính process-wide gồm PID, bảng fd, signal dispositions, umask, cwd, resource limits; thuộc tính per-thread gồm thread ID, signal mask, errno, alt signal stack, scheduling policy/priority, capabilities và CPU affinity; `clone()` cho phép chọn chia sẻ từng phần [C-S04-006]. Ràng buộc của các lựa chọn cũng được kernel kiểm tra: `CLONE_FILES` chia sẻ bảng fd nên đóng ở bên này ảnh hưởng bên kia, `CLONE_VM` chia sẻ address space, và `CLONE_SIGHAND` phải đi kèm `CLONE_VM` còn `CLONE_THREAD` phải đi kèm `CLONE_SIGHAND` [C-S04-014]. Từ đó, tạo thread và tạo process chỉ là hai tổ hợp cờ khác nhau của cùng một lời gọi.

Linux có một đường lập lịch chung cho mọi task; Windows tách EPROCESS khỏi ETHREAD, còn FreeBSD tách `struct proc` khỏi `struct thread` với `td_proc` liên kết thread về process [C-S04-013]. Mô hình tách buộc thao tác trên thread đi qua liên kết về process; mô hình hợp nhất buộc nhận diện đúng trường chia sẻ trước khi sửa. Vậy làm sao phân biệt hai loại danh tính nằm trong cùng một khối?

### Vì sao `pid` trong kernel không phải PID mà người dùng nhìn thấy?

Nhầm `pid` với `tgid` là lỗi phổ biến: trong kernel, `task_struct.pid` là TID của thread còn `tgid` mới là PID của process; `getpid()` trả `tgid`, `/proc/<pid>/status` in Pid (tid) và Tgid, còn `ps` lại hiển thị tgid dưới cột PID [C-S04-016]. Vì cùng chữ pid mang nghĩa khác ở kernel và user space, người đọc `/proc` có thể tưởng đang xem process trong khi thực ra là thread.

Cùng sự chia đôi đó lặp lại ở tín hiệu. Tổ hợp clone flag sai gây EINVAL, ví dụ `CLONE_THREAD` thiếu `CLONE_SIGHAND`, `CLONE_SIGHAND` thiếu `CLONE_VM`, hoặc `CLONE_NEWPID` đi với `CLONE_THREAD`; signal dispositions là process-wide nhưng signal mask là per-thread nên các thread có thể chặn tín hiệu khác nhau [C-S04-018]. Kernel không che giấu mô hình chia sẻ: nó đặt tên riêng cho từng mức (tid, tgid, mask, disposition).

### Chi phí bộ nhớ của mỗi task đặt trần thực tế cho số thread

Trên x86-64 và Arm64, mỗi thread tốn 16KB kernel stack không thể swap; Android lúc rảnh có thể có khoảng 5000 thread, và một data center với hàng triệu thread có thể tốn petabyte bộ nhớ stack trên cả fleet [C-S04-010]. Con số petabyte chưa xác minh (hai nguồn T3, ngoại suy cho fleet rất lớn), nhưng phép nhân cơ bản kiểm được: 16KB nhân 1 triệu thread đã là 16GB kernel stack.

Stack phía user lại là câu chuyện khác. Stack mặc định của pthread lấy từ `RLIMIT_STACK` (thường 8 MiB) nhưng chỉ là virtual memory: 10.000 thread chiếm khoảng 80 GiB virtual mà chỉ khoảng 80 MiB resident; trên 32-bit với 2 MiB mặc định giới hạn khoảng 1500 thread, còn máy 64-bit khoảng 32K thread mỗi process [C-S04-011]. Hai con số cuối cho thấy trần đến từ hai phía: địa chỉ ảo trên 32-bit và bộ nhớ thật cho kernel stack trên 64-bit; vì thế server đa thread thường giảm stack size.

Kernel stack cố định 8/16KB là một đánh đổi có chủ đích: an toàn (overflow là fatal) đổi lấy bộ nhớ. Đề xuất dynamic stack bị coi là scary vì allocation có thể xảy ra ở mọi nơi; thử nghiệm 8KB pass hầu hết test nhưng fail memory-pressure test, còn 4KB không boot được [C-S04-015]. Khi stack tràn, điều chặn nó ghi đè dữ liệu khác là guard page của VMAP_STACK, biến overflow thành page fault thay vì âm thầm corrupt `task_struct` lân cận [C-S04-017]. Cả hai kết luận chưa xác minh (hai nguồn T3, số đo từ thảo luận kernel), nhưng giải thích vì sao kích thước stack là tham số an toàn, không chỉ hiệu năng.

Cách bố trí hiện đại phản ánh các bài học đó. `CONFIG_THREAD_INFO_IN_TASK` (4.9) đưa `thread_info` vào `task_struct` và `current` đọc từ biến per-CPU; VMAP_STACK đặt kernel stack trong vùng vmalloc có guard page; `task_struct` được cấp từ slab [C-S04-022]. Các chi tiết phiên bản này chưa xác minh (hai nguồn T3), nhưng hướng đi nhất quán: tách stack khỏi khối trạng thái và biến lỗi tràn thành lỗi quan sát được.

Cuối cùng, bộ nhớ không được trả ngay khi thread kết thúc. Sau `do_exit`, `task_struct` chưa được giải phóng: zombie giữ `task_struct` và kernel stack (khoảng 20KB) đến khi parent wait hoặc subreaper reap, rồi RCU trì hoãn thêm; thread chỉ rời thread group khi bị destroy [C-S04-019]. Con số 20KB chưa xác minh (hai nguồn T3), nhưng hệ quả chắc chắn: cha không wait có thể giữ hàng loạt khối trạng thái đã chết.

### Windows và FreeBSD tách hai object: cùng dữ liệu, khác ranh giới đóng gói

Không phải kernel nào cũng chọn hợp nhất. Windows dùng EPROCESS làm process object và ETHREAD làm thread object; cả hai là opaque structure do Object Manager quản lý refcount nên driver phải dùng routine thay vì đọc field [C-S04-007]. FreeBSD tách `struct proc` (p_threads, p_pid, p_ucred, p_fd, p_vmspace) khỏi `struct thread` (td_proc, td_tid, td_state, td_frame, td_kstack, td_pcb), và một process có thể chứa nhiều thread [C-S04-008]. Ở đây TCB là `struct thread`: đối tượng kernel cho mỗi thread, mang ưu tiên, register và FP context, capability CSpace/VSpace cùng stack, với `td_proc` trỏ về process sở hữu [C-S04-002]. So sánh ba mô hình: Linux một `task_struct` cho mỗi thread với process là thread group; Windows EPROCESS + ETHREAD do Object Manager quản lý; FreeBSD `struct proc` + `struct thread` với `td_proc` [C-S04-023].

Ranh giới tách đó phản ánh POSIX chứ không phá nó: POSIX yêu cầu thread chia sẻ PID, bảng fd, signal dispositions và nhiều thuộc tính process-wide; FreeBSD cài đặt bằng các thread cùng trỏ `td_proc` về một process nhưng mỗi thread giữ `td_sigmask` riêng [C-S04-024]. Ở một cực khác, seL4 gắn capability (CSpace, VSpace) trực tiếp vào TCB cùng register state, trong khi Linux `task_struct` thay vì nhúng tài nguyên lại trỏ tới `mm`, `files`, `cred`, `signal` có thể chia sẻ [C-S04-025].

### Lịch sử: từ mảng `proc` cố định đến cấu trúc cấp phát động

Mô hình hiện đại không xuất hiện từ đầu. V6 Unix (1975) biểu diễn process bằng mảng `struct proc` cố định index theo PID; 4.3BSD (1986) chuyển sang linked list động, 4.4BSD thêm danh sách phụ cho process group, và dấu vết còn trong `struct proc` hiện đại với `p_list` và `p_pglist` [C-S04-020].

Ở phía Linux, bước ngoặt là thread group. Linux 2.4 thêm thread group và `CLONE_THREAD`; trước đó LinuxThreads là các process chia sẻ nhiều thứ nhưng `getpid` khác nhau mỗi thread; NPTL (glibc 2.3.2, Linux 2.6) chuyển sang mô hình 1:1 dùng futex [C-S04-021]. Mô hình dữ liệu và thư viện tiến hóa cùng nhau: kernel hợp nhất danh tính thì thư viện mới cài được thread đúng nghĩa POSIX.

### Vấn đề còn mở: `task_struct` phình ra trong khi kích thước stack chưa có đồng thuận

Kích thước kernel stack vẫn là vấn đề mở: 16KB mỗi thread bị xem là lãng phí; các đề xuất dynamic stack, stack switching và reclaim stack của task đang block chưa đạt đồng thuận, và LPC 2026 kết thúc không có kết luận rõ ràng [C-S04-026]. Chi tiết về LPC 2026 chưa xác minh (hai nguồn T3, sự kiện gần đây chưa có tài liệu chính thức).

`task_struct` thì tiếp tục phình to vì các tính năng quan sát (perf, BPF, ftrace, audit, seccomp) đều thêm field; pahole cho thấy hàng trăm field và việc giảm kích thước là công việc đang tiếp diễn [C-S04-027]. Quy mô thread cũng còn tranh luận: thread-per-task dễ lập trình nhưng tốn bộ nhớ, mô hình async/goroutine nhẹ hơn, thực tế đã chạy hàng chục nghìn thread mỗi process (2018) và hàng triệu thread trên fleet [C-S04-028]. Con số quy mô này chưa xác minh (hai nguồn T3, số liệu 2018 và ước lượng fleet).

## Cơ chế chi tiết

Bước một: PCB chứa những trường nào và vì sao lại đúng những trường đó? Khi kernel tạo một process, nó cấp một khối trạng thái đủ để thực thể đó bị dừng ở bất kỳ lệnh nào rồi chạy tiếp: ngữ cảnh CPU, trạng thái, thông tin lập lịch, không gian địa chỉ, bảng file, tín hiệu và kế toán [C-S04-001]. Mỗi nhóm ứng với một câu hỏi kernel phải trả lời ở một thời điểm khác nhau, nên càng nhiều tính năng càng nhiều trường.

Bước hai: Linux hợp nhất process và thread trong `task_struct` như thế nào? Thay vì một PCB trỏ tới danh sách TCB, Linux cấp một `task_struct` cho mỗi thread; các task cùng nhóm chia sẻ `mm`, `files`, `signal`, `cred` qua con trỏ và được gom bằng `tgid` [C-S04-003] [C-S04-025]. `clone()` chính là thao tác chọn trường nào được chia sẻ [C-S04-006], nên process và thread chỉ là hai tổ hợp cờ.

Bước ba: chi phí bộ nhớ của mỗi task ảnh hưởng gì đến giới hạn số thread? Hai khoản chi phối là `task_struct` (7168 byte đo trên kernel 5.10 [C-S04-009]) và kernel stack không swap [C-S04-010] (chưa xác minh: hai nguồn T3). Stack user là virtual nên không phải trần thật [C-S04-011]; trần thật là RAM cho kernel stack cộng kích thước cấu trúc nhân số task.

## Bảng so sánh hoặc ma trận

Bảng: Đóng gói trạng thái thực thi ở bốn kernel

| Tiêu chí | Linux | Windows | FreeBSD | xv6 |
|---|---|---|---|---|
| Đơn vị lập lịch | mỗi thread một `task_struct` [C-S04-003] | ETHREAD [C-S04-007] | `struct thread` [C-S04-008] | một process, một entry [C-S04-004] |
| Đối tượng mức process | thread group với `tgid` và `group_leader` [C-S04-003] | EPROCESS [C-S04-007] | `struct proc` [C-S04-008] | `struct proc` trong mảng [C-S04-004] |
| Nơi giữ tài nguyên chia sẻ | con trỏ tới `mm`, `files`, `signal`, `cred` [C-S04-025] | object do Object Manager quản lý [C-S04-007] | `p_fd`, `p_vmspace`, `p_ucred` trong `proc` [C-S04-008] | `ofile`, `pagetable` trong `proc` [C-S04-004] |
| Chi phí mỗi thực thể | 7168 byte, 112 cacheline [C-S04-009] | opaque, refcount qua routine [C-S04-007] | liên kết `td_proc` về process [C-S04-008] | tối giản [C-S04-004] |

Tiêu chí quyết định là ranh giới chia sẻ: Linux đặt mọi thứ vào một object, chia sẻ bằng con trỏ nên chi phí mỗi task lớn nhưng lập lịch đơn giản; Windows và FreeBSD tách object nên truy cập qua liên kết hoặc routine, đổi lấy ranh giới rõ hơn [C-S04-013] [C-S04-023].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất không nằm ở tốc độ đọc một trường mà ở bộ nhớ: mỗi thread giữ kernel stack không swap được, nên số thread bị chặn bởi RAM thật chứ không bởi stack user ảo [C-S04-010] (chưa xác minh: hai nguồn T3). Rủi ro thứ hai là stack overflow: nếu thiếu guard page kiểu VMAP_STACK, một khung stack lớn có thể vượt qua và ghi đè `task_struct` lân cận thay vì gây page fault [C-S04-017] (chưa xác minh: hai nguồn T3). Thứ ba là nhầm lẫn danh tính khi đọc `/proc`: `pid` trong kernel là TID, `tgid` mới là PID, nên công cụ tự viết có thể lọc sai thread [C-S04-016]. Thứ tư là zombie giữ `task_struct` và stack đến khi được reap [C-S04-019] (chưa xác minh: hai nguồn T3). Mọi con số kích thước ở đây gắn với một phiên bản kernel và cấu hình biên dịch cụ thể [C-S04-009]; ngoại suy sang kernel khác là giả định chưa kiểm chứng.

## Điều chỉnh nhận thức

Mô hình dễ hình dung trước chương này là một cây: process sở hữu thread. Dữ liệu kernel cho thấy mô hình đúng hơn là một tập task ngang hàng chia sẻ con trỏ, với `tgid` chỉ là nhãn nhóm [C-S04-003]. Cũng cần bỏ ý nghĩ PCB và TCB là hai cấu trúc riêng trên Linux: cả hai vai trò nằm trong một `task_struct` [C-S04-001] [C-S04-002]. Và không nên nhớ giới hạn thread như một hằng số: nó phụ thuộc stack, cấu hình và kiến trúc [C-S04-011]. Câu hỏi còn mở: kích thước kernel stack tối ưu vẫn chưa được chốt [C-S04-026] (chưa xác minh: hai nguồn T3).
