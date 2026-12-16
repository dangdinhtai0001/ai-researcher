# S14 — Mutex, spinlock, futex

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S13 đã chỉ ra rằng một dòng C như `count++` không phải một thao tác nguyên tử, và rằng mutual exclusion chỉ là điều kiện an toàn đầu tiên của bài toán critical section. Nhánh này đi tiếp vào phần hiện thực: khi đã có ba primitive quen thuộc là **Mutex**, **Spinlock** và **Futex**, câu hỏi không còn là chúng có đúng hay không, mà là mỗi cái trả giá bằng gì và nên chọn cái nào trong tình huống nào.

## Câu hỏi của nhánh

Khi nào nên quay vòng chờ khóa thay vì ngủ, và chi phí của mỗi lựa chọn hiện ra ở đâu trong ba primitive mutex, spinlock, futex?

## Phân tích chi tiết

### Spinlock hiệu quả trong trường hợp nào?

Câu trả lời ngắn: khi thời gian chờ ngắn hơn cái giá của hai lần chuyển ngữ cảnh. **Spinlock** là khóa mà bên chờ không ngủ mà quay vòng thử lại: `pthread_spin_lock` lặp kiểm tra khóa tới khi lấy được, còn `pthread_spin_trylock` trả `EBUSY` ngay thay vì quay [C-S14-002]. Điều này cho thấy bản chất đánh đổi của spinlock: nó không xóa thời gian chờ mà biến thời gian chờ thành thời gian CPU bận. Quy tắc định lượng mà các nguồn dạng blog đưa ra là quay có lợi khi thời gian giữ khóa ngắn hơn chi phí hai lần chuyển ngữ cảnh, còn khi chờ dài thì ngủ để nhường CPU cho thread khác [C-S14-007]. Claim đó chưa xác minh vì nó chỉ dựa trên hai bài blog T3, không phải tài liệu chính thức hay phép đo được đối chiếu độc lập.

Các thực nghiệm sẵn có nhất quán với quy tắc này theo hai chiều. Khi số thread không vượt số CPU khả dụng, spinlock luôn nhanh bằng hoặc hơn mutex (có trường hợp tới 2 lần), nhưng khi oversubscribe hoặc critical section dài trên 1k lệnh thì mutex thắng [C-S14-012]. Trong benchmark 32 thread trên máy 4 nhân/8 hyperthread với tranh chấp nặng, `parking_lot` mutex cho trung bình khoảng 10 ms còn spinlock khoảng 55 ms, tối đa 161 ms [C-S14-011]. Ở trạng thái không tranh chấp hai bên gần như tương đương, khoảng 5 ms so với 6–7 ms [C-S14-016]. Cả ba số đo đều chưa xác minh vì xuất phát từ blog T3 đơn lẻ và phụ thuộc cấu hình máy, nhưng chúng nhất quán với nhau: khi không tranh chấp, fast path của cả hai chủ yếu là một lệnh atomic [C-S14-016]; khi oversubscribed, mỗi vòng quay tiêu CPU mà thread khác cần, nên khoảng cách nới rộng.

Đánh đổi cốt lõi vì thế không phải spinlock nhanh hơn, mà là spinlock đổi CPU lấy độ trễ. Nó tránh chi phí chuyển ngữ cảnh nhưng đốt CPU khi chờ lâu, và nguy hiểm hơn: thread đang giữ khóa có thể bị preempt ngay trong critical section [C-S14-017] (chưa xác minh, nguồn T3). Trên nhân preemptible, điều đó nghĩa là kẻ quay vòng có thể đốt trọn quantum trong khi chủ khóa không được chạy. Trong họ khóa quay, reader-writer lock cần nhiều thao tác atomic hơn spinlock đơn, nên trừ khi vùng đọc dài, spinlock thường tốt hơn rwlock [C-S14-019].

Cạm bẫy: dùng spinlock thường khi interrupt handler trên cùng CPU cũng cố lấy khóa đó sẽ deadlock, vì interrupt chờ khóa mà chủ khóa đã bị chính interrupt đó chặn; biến thể `irqsave`/`irq` tắt interrupt cục bộ để phá vòng chờ tự chặn [C-S14-021]. Vì vậy tiêu chí chọn spinlock không chỉ là vùng ngắn, mà còn là hiểu ngữ cảnh nào có thể ngắt mình. Trên nhân PREEMPT_RT, `spinlock_t` thậm chí được chuyển thành sleeping lock dựa trên rt-mutex [C-S14-004], tức phần quay chỉ còn là ngữ nghĩa danh nghĩa.

### Vì sao xây dựng mutex chỉ bằng spinlock là sai?

Một **Mutex** không phải spinlock được gắn thêm hàng đợi. Theo POSIX, `pthread_mutex_lock` chặn thread gọi cho tới khi mutex khả dụng rồi gán quyền sở hữu cho nó; hành vi khi relock hoặc unlock không phải chủ sở hữu phụ thuộc loại khóa NORMAL, ERRORCHECK hay RECURSIVE [C-S14-001]. Hai khác biệt cốt lõi nằm ở đó: mutex có khái niệm chủ sở hữu, và mutex có thể ngủ. Khóa có thể khởi tạo tĩnh bằng `PTHREAD_MUTEX_INITIALIZER` hoặc động bằng `pthread_mutex_init` cùng attr tùy chọn [C-S14-006].

Trong kernel Linux, phân biệt này là nguyên tắc thiết kế chứ không phải chi tiết hiện thực: mutex là sleeping lock còn spinlock là spinning lock, tài liệu locktypes chia khóa thành sleeping, CPU-local và spinning [C-S14-004]. Nhưng mutex hiện đại không ngủ ngay. Nó có midpath optimistic spinning: chỉ quay khi chủ khóa đang chạy và không có task sẵn sàng ưu tiên cao hơn, nếu vẫn không lấy được thì task vào wait-queue và ngủ ở trạng thái `TASK_UNINTERRUPTIBLE` [C-S14-008]. Đây là câu trả lời trực tiếp cho câu hỏi: xây mutex chỉ bằng spinlock là sai vì bỏ mất đúng pha cuối là nhường CPU, trong khi mutex thật ra đã có sẵn pha quay ngắn ở đầu.

Ngữ nghĩa chặt đi kèm khả năng ngủ: kernel mutex chỉ cho chủ sở hữu unlock, không cho recursive locking, không dùng được trong interrupt context; vì thế mutex hợp với critical section có thể block, còn spinlock dành cho vùng rất nhỏ hoặc ngữ cảnh nguyên tử [C-S14-018]. Kích thước cũng là một trục chi phí: trên x86-64 `struct mutex` là 32 byte, `struct semaphore` 24 byte và `rw_semaphore` 40 byte; cấu trúc càng lớn càng tốn cache và bộ nhớ [C-S14-015]. Về lịch sử, kernel mutex được giới thiệu năm 2006 để thay binary semaphore, với interface đơn giản hơn và mã nhỏ hơn ở thời điểm đó [C-S14-026] — sleep mutex không phải phát minh mới mà là hợp nhất hóa các mô hình cũ.

Cạm bẫy nằm ở vòng đời khóa chứ không ở tốc độ: relock mutex NORMAL từ chính thread đang giữ gây deadlock, unlock mutex không do mình giữ là hành vi undefined, và `pthread_spin_lock` trên khóa đã giữ cũng undefined [C-S14-022]. Trên Windows, bức tranh chia hai tầng: mutex là kernel object có thể đặt tên và chia sẻ giữa các process, còn critical section chỉ dùng trong một process nhưng nhanh hơn nhờ test-and-set ở user mode [C-S14-005]; critical section quay `dwSpinCount` lần trước khi chờ trên semaphore, và trên hệ một processor spin count bị bỏ qua [C-S14-010]. Từ Windows Server 2003 SP1, waiter của critical section không còn được phục vụ FIFO — thay đổi tăng hiệu năng nhưng phá ứng dụng phụ thuộc thứ tự [C-S14-028]. Mutex object thì hỗ trợ timeout khi wait và phát hiện abandoned, còn critical section không có cách biết đã bị bỏ rơi hay chưa [C-S14-032]; khi mutex bị bỏ rơi, wait trả `WAIT_ABANDONED` và trạng thái tài nguyên được bảo vệ là không xác định, thứ tự đánh thức các waiter cũng không đảm bảo FIFO [C-S14-023].

FreeBSD đi theo cùng nguyên tắc với tên gọi riêng: SMPng dùng mutex hạt mịn, spin mutex chỉ trong primary interrupt context và không được block, sleep mutex thì block được; critical section tắt preemption và trong implementation hiện tại còn tắt interrupt [C-S14-029]. Ba hệ điều hành vì thế hội tụ ở cùng một phân tách: một khóa quay được dùng trong ngữ cảnh nguyên tử, một khóa ngủ được dùng ở nơi có thể nhường CPU.

### Futex phối hợp fast path user-space với slow path kernel ra sao?

**Futex** (fast user-space mutex) là một word 32 bit nằm trong bộ nhớ chia sẻ: phần lớn thao tác đồng bộ diễn ra ở user space, kernel chỉ tham gia qua `futex(2)` khi cần block (`FUTEX_WAIT`) hoặc đánh thức (`FUTEX_WAKE`) các thread đang chờ [C-S14-003]. Thiết kế này đảo chiến lược chọn khóa: thay vì quyết định trước quay hay ngủ, nó để fast path hoàn toàn ở user space và chỉ gọi kernel khi khóa có khả năng bị giữ lâu [C-S14-009].

Điểm tinh tế nhất nằm ở thời điểm quyết định ngủ. `FUTEX_WAIT` là compare-and-block nguyên tử: kernel chỉ block nếu giá trị futex word vẫn bằng giá trị kỳ vọng do caller truyền vào [C-S14-009]. Nói cách khác, điều kiện ngủ được kiểm tra lại ngay tại thời điểm ngủ thay vì tin vào trạng thái đọc trước đó ở user space. Fast path điển hình vì thế chỉ là một lệnh atomic compare-and-swap, và chỉ khi nó thất bại mới có lý do vào slow path [C-S14-009].

Futex còn có các chi tiết triển khai đáng chú ý. Glibc dùng private futex mặc định cho mutex `PTHREAD_PROCESS_PRIVATE`, tránh `mmap_sem` và giảm cache-line bouncing so với futex chia sẻ giữa các process [C-S14-013]; claim này chưa xác minh vì chỉ dựa trên một bài LWN T3 từ năm 2009. Ví dụ thực tế trong trang man `futex(2)` là chương trình parent/child dùng một cặp futex trong shared anonymous mapping để luân phiên in `Parent (pid) n` và `Child (pid) n` với n từ 0 đến 4 [C-S14-014] — đúng mô hình futex làm word chia sẻ giữa hai thực thể độc lập. So với Windows, `WaitOnAddress` chờ trên giá trị 1, 2, 4 hoặc 8 byte do người dùng chọn nhưng giới hạn trong một process, còn futex là 4 byte và chia sẻ cross-process được qua shared memory [C-S14-030].

Lịch sử giải thích vì sao futex được xem là primitive lai. Nó vào Linux 2.5.7 với semantics khác hiện nay; syscall 4 tham số với semantics như mô tả có từ 2.5.40, tham số thứ 5 thêm ở 2.5.70 và tham số thứ 6 ở 2.6.7 [C-S14-024]. Futex do Rusty Russell, Hubertus Franke và Mathew Kirkwood phát triển, trình bày tại Ottawa Linux Symposium 2002 [C-S14-025] — chưa xác minh vì chỉ một nguồn LWN T3. Các cải tiến về sau gồm wake-up theo priority cho task real-time, robust futex và PI futex của Molnar và Gleixner, private futex của Dumazet và bitset wakeup của Gleixner [C-S14-027], cũng chưa xác minh vì cùng một nguồn T3.

Giới hạn của futex lock tập trung ở bài toán ưu tiên. Futex lock thông thường có thể bị priority inversion; PI-futex khắc phục bằng rt-mutex trong kernel để kế thừa ưu tiên, nhưng fast path của PI-futex vẫn hoàn toàn ở user space [C-S14-020]. Điều này khớp với việc rt-mutex của Linux hỗ trợ priority inheritance và là nền cho PI-futex (thuộc tính `PTHREAD_PRIO_INHERIT` của pthread mutex) [C-S14-031]. Giới hạn còn lại: inheritance chỉ áp cho khóa single-owner, không có read-write, và PREEMPT_RT đổi semantics spinlock thành sleeping lock — cả hai vẫn là chủ đề thiết kế còn tranh luận [C-S14-035]. Ở mức scalability, hash table futex toàn cục bảo vệ bằng spinlock gây overhead trên hệ lớn, với hướng đề xuất hash theo NUMA node hoặc theo process [C-S14-033] — chưa xác minh, as of 2009 và nguồn T3. Việc nên quay bao nhiêu vòng trước khi ngủ cũng vẫn tranh luận: quay ít thì tốn sleep/wake, quay nhiều thì đốt CPU [C-S14-034], chưa xác minh vì hai nguồn đều là T3.

## Bảng so sánh hoặc ma trận

Bảng: Ba primitive theo cơ chế chờ, ai quyết định và rủi ro đặc thù.

| Tiêu chí | Mutex | Spinlock | Futex |
|---|---|---|---|
| Cơ chế chờ | Ngủ sau pha optimistic spinning [C-S14-008] | Quay vòng tại chỗ [C-S14-002] | Kernel block/đánh thức trên một word 32 bit [C-S14-003] |
| Ai quyết định quay hay ngủ | Kernel: chỉ quay khi owner đang chạy và không có task ưu tiên cao hơn [C-S14-008] | Lập trình viên, khi chọn loại khóa [C-S14-002] | User space: chỉ gọi kernel khi khóa có khả năng bị giữ lâu [C-S14-009] |
| Ngữ nghĩa sở hữu | Có chủ sở hữu; relock NORMAL deadlock [C-S14-001] [C-S14-022] | Giữ hai lần là undefined [C-S14-022] | Không có chủ sở hữu; chỉ word trạng thái và hàng đợi [C-S14-009] |
| Rủi ro đặc thù | Unlock sai chủ là undefined [C-S14-022] | Interrupt cùng CPU lấy cùng khóa gây deadlock [C-S14-021] | Priority inversion nếu không dùng PI-futex [C-S14-020] |

Đọc bảng theo cột: tiêu chí quyết định là hàng thứ hai. Mutex quyết định trong kernel dựa trên trạng thái owner [C-S14-008], spinlock bỏ hẳn quyết định đó vì đã chọn khóa quay [C-S14-002], còn futex đẩy quyết định ra user space và giữ kernel làm slow path [C-S14-009]. Ba rủi ro ở hàng cuối vì thế là hệ quả trực tiếp của việc ai giữ trạng thái: khóa có chủ thì lỗi ở vòng đời chủ, khóa quay thì lỗi ở tương tác với interrupt, khóa lai thì lỗi ở ưu tiên.

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế lớn nhất là chọn sai primitive cho mức tranh chấp và ngữ cảnh. Dùng spinlock thường khi interrupt cùng CPU có thể lấy cùng khóa là deadlock chắc chắn [C-S14-021], còn mutex bị relock hoặc unlock sai chủ là deadlock hoặc undefined [C-S14-022]. Với hệ ưu tiên thời gian thực, futex lock thường có thể bị priority inversion và chỉ PI-futex mới khôi phục được tính chất đó [C-S14-020], trong khi PREEMPT_RT đổi hẳn semantics của spinlock [C-S14-035]. Rủi ro thứ hai là tin vào con số benchmark: các so sánh spinlock/mutex ở nhánh này đều là nguồn blog T3 chưa xác minh [C-S14-011] [C-S14-012] [C-S14-016], nên chỉ nên dùng để hiểu xu hướng chứ không làm hằng số thiết kế. Cuối cùng, tính mở rộng của hash table futex vẫn là vấn đề mở chưa xác minh [C-S14-033].

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ sai ở ba điểm. Thứ nhất, spinlock không phải lúc nào cũng nhanh hơn mutex: nó chỉ thắng khi thời gian giữ khóa ngắn và số thread không vượt số CPU [C-S14-012], còn khi tranh chấp nặng, mutex ngủ thắng áp đảo [C-S14-011] (các so sánh hiệu năng này chưa xác minh vì chỉ từ blog T3). Thứ hai, futex không phải mutex trong kernel: kernel chỉ là slow path của một word 32 bit, còn fast path hoàn toàn ở user space [C-S14-003] [C-S14-009]. Thứ ba, mô hình quay hay ngủ nhị phân bỏ sót rằng hai chiến lược có thể trộn trong cùng một primitive: mutex quay trước rồi mới ngủ [C-S14-008] — chính điều futex tổng quát hóa. Câu hỏi còn mở: nên quay bao nhiêu vòng trước khi ngủ vẫn chưa có câu trả lời ổn định [C-S14-034] (chưa xác minh, hai nguồn T3).

## Cơ chế chi tiết

Bước một hỏi spinlock hiệu quả trong trường hợp nào: khi thời gian giữ khóa ngắn hơn chi phí hai lần chuyển ngữ cảnh và số thread không vượt số CPU [C-S14-007] [C-S14-012] (chưa xác minh vì nguồn là blog T3).

Bước hai hỏi vì sao xây dựng mutex chỉ bằng spinlock là sai: mutex thật có thêm pha ngủ nhường CPU sau optimistic spinning [C-S14-008], trong khi spinlock thuần có thể bị preempt ngay trong critical section [C-S14-017] (chưa xác minh).

Bước ba hỏi futex phối hợp fast path user-space với slow path kernel ra sao: user space giữ word trạng thái, kernel chỉ block khi `FUTEX_WAIT` thấy giá trị kỳ vọng còn nguyên và đánh thức bằng `FUTEX_WAKE` [C-S14-003] [C-S14-009].
