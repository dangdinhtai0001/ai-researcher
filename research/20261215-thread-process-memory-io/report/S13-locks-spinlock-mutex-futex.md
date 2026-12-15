# S13 — Khóa: spinlock, mutex và futex

## Mục tiêu học
- Phân biệt được spinlock, mutex và futex theo cách chúng chờ và nơi chúng chờ.
- Giải thích được cách test-and-set/CAS dựng nên spinlock và nhu cầu memory barrier đi kèm.
- Chọn được loại khóa phù hợp theo độ dài critical section và phạm vi chia sẻ.
- Đọc được trace futex wait/wake ở mức word user-space.

## Tiền đề
- S12 — Race condition và nhu cầu mutual exclusion: xác định được critical section và điều kiện hình thành race condition; chương này xây cơ chế khóa để bảo vệ critical section đó.

## Trực giác
Ba cách chờ khác nhau có thể hình dung như ba kiểu xếp hàng ở cửa. Spinlock là đứng ngay trước cửa và liên tục thử nắm tay nắm: nhanh nếu cửa mở ngay, nhưng phí sức nếu phải chờ lâu. Mutex là lấy số, ngồi xuống ghế chờ, được gọi mới đứng dậy: tốt khi chờ dài nhưng có chi phí gọi và đánh thức. Futex là chiếc chuông cửa thông minh: bình thường không ai gọi ai, chỉ khi có tranh chấp mới bấm chuông đánh thức người ngủ. Ba cơ chế không thay thế nhau; chúng trả lời cùng một câu hỏi với chi phí khác nhau ở các độ dài chờ khác nhau.

## Cơ chế chi tiết

Spinlock là khóa quay chờ (busy-wait) tại chỗ nên chỉ dùng cho critical section rất ngắn và không được ngủ khi đang giữ; mutex là sleeping lock đưa luồng vào wait-queue; futex là cơ chế kernel wait/wake trên một word user-space để xây mutex hiệu quả [C-S13-001]. Ba cơ chế này nằm ở ba tầng khác nhau: spinlock và mutex là chính sách khóa, còn futex là primitive kernel mà thư viện dùng để cài đặt mutex. Khác biệt cốt lõi nằm ở trạng thái chờ: quay tại chỗ tiêu CPU, còn ngủ trong wait-queue không tiêu CPU nhưng phải trả độ trễ đánh thức.

Test-and-set/atomic exchange đủ để dựng spinlock; compare-and-swap mạnh hơn, cho phép kiểm tra giá trị và đổi nguyên tử, từ đó xây ticket lock và các cấu trúc không khóa [C-S13-003]. Điều này giải thích vì sao spinlock chỉ cần một lệnh atomic tối thiểu, còn các cấu trúc phức tạp hơn cần CAS: CAS trả lời được câu hỏi giá trị có còn đúng như tôi thấy không trong cùng một thao tác. Nói cách khác, spinlock là khóa rẻ nhất về số lệnh nhưng đắt nhất về CPU khi phải chờ, còn CAS mở đường cho các cấu trúc retry an toàn thay vì giữ khóa.

Trong nhân, spinlock (đặc biệt raw_spinlock_t) vô hiệu hóa preemption và tùy biến thể IRQ vì giữ khóa trong atomic context không được ngủ [C-S13-004] (chưa xác minh). Hệ quả là critical section dưới spinlock phải cực ngắn: trong lúc giữ khóa không ai được ngủ, và các biến thể IRQ còn phải chặn cả ngắt vì lý do đó.

Trên kiến trúc weak memory, barrier như smp_mb/smp_wmb đảm bảo thứ tự quan sát được; atomic RMW vừa nguyên tử vừa mang ngữ nghĩa ordering tùy mức được chọn [C-S13-005] (chưa xác minh). Khóa không chỉ là cờ nguyên tử mà còn là hàng rào: thao tác lấy và nhả khóa phải ngăn compiler và CPU dời truy cập ra ngoài critical section. Nếu thiếu ràng buộc đó, một luồng có thể thấy khóa đã nhả trong khi dữ liệu bên trong vẫn còn cũ.

Futex cung cấp FUTEX_WAIT (ngủ nếu word còn giá trị mong đợi) và FUTEX_WAKE (đánh thức waiter); thư viện như glibc dùng fast path CAS ở user space và chỉ gọi futex khi tranh chấp, nên mutex không vào kernel ở đường không tranh chấp [C-S13-006] (chưa xác minh). Fast path đó là lý do futex quan trọng: chi phí syscall chỉ trả khi thật sự phải ngủ. Việc FUTEX_WAIT kiểm tra giá trị mong đợi trước khi ngủ cũng chính là cơ chế tránh ngủ nhầm khi word đã đổi giữa lúc quyết định và lúc vào kernel.

Spinlock thắng khi chờ ngắn (tránh chi phí ngủ/thức), mutex thắng khi chờ dài; mutex của Linux còn optimistic spinning trước khi ngủ để kết hợp ưu điểm hai bên [C-S13-007] (chưa xác minh). Đây là cùng một trade-off được tối ưu bằng cách quay chờ một lúc rồi mới ngủ: không quá phí như spinlock thuần, cũng không ngủ quá sớm như mutex thuần.

Mutex có các loại normal/error-checking/recursive/adaptive; trylock trả EBUSY thay vì chặn, hữu ích để tránh deadlock khi không thể chờ [C-S13-002] (chưa xác minh). Mutex dùng chung giữa tiến trình cần thuộc tính pshared; spinlock process-shared cũng cần PTHREAD_PROCESS_SHARED nhưng đây chỉ là tùy chọn POSIX nên không phải nền tảng nào cũng hỗ trợ [C-S13-008] (chưa xác minh). Trylock đặc biệt hữu ích trong giao thức khóa lồng nhau: nếu không lấy được khóa thứ hai, luồng có thể nhả khóa thứ nhất thay vì chờ vô hạn.

Các loại khóa trả lời các nhu cầu khác nhau: mutex là một người giữ và ngủ được; spinlock quay chờ và không ngủ; rwlock cho nhiều reader hoặc một writer với tùy chọn ưu tiên reader/writer; seqlock cho writer không bị chặn còn reader đọc lockless và retry khi sequence lẻ hoặc đổi [C-S13-011] (chưa xác minh). Từ mutex đến seqlock là một phổ: càng cho phép nhiều song song thì càng đòi hỏi người đọc hiểu rõ ngữ nghĩa mà mình đang dựa vào. Với seqlock, cái giá dồn về phía reader vì họ phải retry, trong khi writer không bao giờ bị chặn.

Hai lỗi kinh điển: khóa theo thứ tự ngược nhau giữa các luồng gây deadlock, và thiếu memory barrier khiến ghi dữ liệu bị nhìn thấy sau khi công bố cờ/khóa [C-S13-009]. Cả hai đều không phải lỗi cú pháp; chúng là lỗi của giao thức khóa, nên chỉ đọc từng hàm khóa riêng lẻ sẽ không thấy. Điểm chung là thứ tự: thứ tự lấy khóa giữa các luồng, và thứ tự nhìn thấy bộ nhớ trong một luồng.

Futex được merge từ Linux 2.5.7 (năm 2002, Franke và cộng sự) để thay cho việc mỗi thao tác khóa đều phải gọi syscall nặng; nó tách fast path user-space khỏi slow path kernel [C-S13-010] (chưa xác minh). Đây là mốc biến khóa user-space từ chỗ mỗi lần khóa là một lần vào nhân thành chỗ chỉ vào nhân khi tranh chấp.

Các primitive lock-free/wait-free tránh deadlock nhưng mở ra vấn đề ABA, fairness/progress guarantee và chi phí memory ordering; GCC cung cấp __atomic builtins với 6 mức memory order để lập trình viên tự chọn [C-S13-012] (chưa xác minh). Vấn đề còn mở nằm ở chỗ: bỏ khóa không có nghĩa là bỏ đi sự cần thiết phải suy nghĩ về thứ tự và tiến triển; cái giá chuyển từ chờ khóa sang suy luận.

Đọc một khóa trong mã thực tế vì thế nên đi theo ba câu hỏi. Câu hỏi thứ nhất là tầng: đây là khóa user-space hay khóa nhân [C-S13-001]. Câu hỏi thứ hai là cơ chế chờ: quay tại chỗ hay ngủ trong wait-queue, và critical section dài bao lâu để quyết định [C-S13-007] (chưa xác minh). Câu hỏi thứ ba là ngữ nghĩa bộ nhớ: khóa có kèm barrier đủ mạnh để công bố dữ liệu an toàn không [C-S13-005] (chưa xác minh). Trả lời được ba câu hỏi đó thường quan trọng hơn việc nhớ cú pháp API cụ thể.

## Ví dụ
Xét một futex-based mutex với word = 0 nghĩa là chưa khóa. T1 chạy CAS(0 → 1) thành công và vào critical section mà không gọi syscall nào. T2 chạy CAS(0 → 1) thất bại, thấy word = 1, bèn gọi FUTEX_WAIT với giá trị mong đợi 1 và ngủ trong kernel. Khi T1 rời critical section, nó ghi word = 0 rồi gọi FUTEX_WAKE để đánh thức T2. T2 thức dậy, thử CAS(0 → 1) lại; nếu thành công thì vào critical section, nếu thất bại thì lặp lại vòng chờ. Toàn bộ trace này chỉ đi vào kernel ở đúng hai chỗ: lúc T2 ngủ và lúc T1 đánh thức [C-S13-006] (chưa xác minh), đúng như mô tả futex là cơ chế wait/wake trên một word user-space [C-S13-001].

Một biến thể cho thấy giá trị mong đợi quan trọng thế nào: nếu T1 nhả khóa và đưa word về 0 trước khi T2 kịp gọi FUTEX_WAIT, lời gọi của T2 thấy word không còn bằng 1 nên trả về ngay thay vì ngủ. T2 thử CAS lại và thành công, nên không có wakeup nào bị mất [C-S13-006] (chưa xác minh).

Với spinlock, trace ngắn hơn: CPU1 giữ khóa, CPU2 lặp atomic exchange cho tới khi thấy khóa nhả. Không có syscall, không có wait-queue, chỉ có vòng lặp và lệnh atomic [C-S13-003]. Trong nhân, biến thể spinlock còn tắt preemption trong lúc giữ, nên người giữ khóa không bị chính CPU đó preempt [C-S13-004] (chưa xác minh).

So sánh hai trace: futex mutex trả giá bằng hai syscall khi có tranh chấp, còn spinlock trả giá bằng vòng lặp CPU. Với critical section vài chục lệnh, vòng lặp rẻ hơn; với critical section dài, hai syscall rẻ hơn nhiều so với hàng triệu vòng lặp [C-S13-007] (chưa xác minh).

## Sai lầm thường gặp
- Ngủ (ví dụ chờ I/O) khi đang giữ spinlock: đây chính là điều mà atomic context của kernel cấm [C-S13-004] (chưa xác minh).
- Giữ spinlock cho critical section dài: lãng phí CPU quay chờ, trong khi mutex sẽ thắng khi chờ dài [C-S13-007] (chưa xác minh).
- Khóa nhiều khóa theo thứ tự ngược nhau giữa các luồng: gây deadlock [C-S13-009].
- Thiếu memory barrier khi công bố dữ liệu: người đọc có thể thấy cờ trước khi thấy dữ liệu mà cờ bảo vệ [C-S13-009].
- Dùng mutex thường cho vùng nhớ chia sẻ giữa tiến trình thay vì mutex pshared: hành vi không xác định [C-S13-008] (chưa xác minh).
- Tin rằng lock-free là không cần ordering: các primitive lock-free vẫn phải chọn mức memory order và đối mặt ABA, fairness [C-S13-012] (chưa xác minh).
- Coi trylock như khóa thường: nó trả EBUSY thay vì chặn, nên mã phải xử lý nhánh thất bại [C-S13-002] (chưa xác minh).
- Dùng futex trực tiếp thay vì qua thư viện: FUTEX_WAIT chỉ ngủ nếu word còn giá trị mong đợi, nên tự cài đặt phải xử lý đúng trường hợp word đổi giữa chừng [C-S13-006] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Phân biệt spinlock, mutex và futex theo nơi chờ và cách chờ.
2. Nhớ lại: Test-and-set đủ dựng spinlock; CAS thêm được gì?
3. Vận dụng: Với futex word = 0, mô tả trace khi hai luồng tranh nhau và chỉ ra syscall nào xảy ra ở đâu.
4. Vận dụng: Critical section dài 2 ms giữ spinlock trên hệ 4 CPU: vì sao đây là lựa chọn tồi? (Cơ chế + Ví dụ)
5. Phân biệt: rwlock và seqlock khác nhau ở điểm nào về writer/reader?
6. Vận dụng: Một mutex nằm trong vùng mmap chia sẻ giữa hai tiến trình; cần thuộc tính gì?
7. Nhớ lại: Vì sao spinlock trong nhân phải tắt preemption?
8. Vận dụng: Hai luồng lấy L1 rồi L2 theo thứ tự ngược nhau. Mô tả deadlock và cách sửa bằng quy ước thứ tự khóa toàn cục.
9. Nhớ lại: Vì sao futex không vào kernel ở đường không tranh chấp?

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf — xây khóa từ atomic primitive.
- https://docs.kernel.org/locking/spinlocks.html — spinlock trong nhân Linux.
- https://docs.kernel.org/locking/mutex-design.html — thiết kế mutex và optimistic spinning.
- https://man7.org/linux/man-pages/man2/futex.2.html — FUTEX_WAIT/FUTEX_WAKE và fast path.
- https://docs.kernel.org/locking/seqlock.html — seqlock và reader retry.
- https://docs.kernel.org/core-api/wrappers/memory-barriers.html — memory barrier trong nhân.
