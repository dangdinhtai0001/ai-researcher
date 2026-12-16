# S15 — Condition variable, semaphore, monitor, RW lock

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S14 dừng ở chỗ mutex, spinlock và futex chỉ bảo đảm loại trừ: tại mỗi thời điểm chỉ một luồng được vào vùng tới hạn. Nhưng loại trừ không diễn đạt được điều kiện mà luồng phải chờ, cũng không nói ai được đọc song song. Nhánh này khảo sát bốn primitive dựng trên nền đó: **Condition variable**, **Semaphore**, monitor và RW lock. Câu hỏi xuyên suốt là mỗi primitive mã hóa bất biến nào, vì chọn sai primitive là nguồn gốc của nhiều lỗi khó tái hiện.

## Câu hỏi của nhánh

Khi bài toán đồng bộ đã rõ, làm sao chọn đúng giữa condition variable, semaphore, monitor và RW lock, và mỗi lựa chọn đánh đổi điều gì?

## Phân tích chi tiết

### Vì sao condition variable luôn phải đi cùng mutex?

Condition variable cho luồng tạm dừng và nhả CPU đến khi một vị từ trên dữ liệu chia sẻ được thỏa; nó luôn phải gắn với mutex vì nếu không sẽ có race giữa lúc luồng chuẩn bị wait và lúc luồng khác signal [C-S15-001]. Cơ chế bên trong giải thích vì sao điều đó không phải quy ước mà là yêu cầu kỹ thuật: `wait` giải phóng mutex và chặn luồng một cách nguyên tử, rồi re-acquire mutex trước khi trả về; `signal` đánh thức tối đa một waiter, `broadcast` đánh thức tất cả, còn signal khi không có waiter thì không làm gì [C-S15-002]. Nếu hai bước giải phóng khóa và chặn không nguyên tử, một signal chen vào giữa có thể biến mất, nên mutex chính là thứ thu hẹp khe hở đó về không.

Vì sao vẫn phải kiểm tra lại điều kiện sau khi thức dậy? Vì signal chỉ là gợi ý: có wakeup giả và wakeup bị luồng khác giành mất, nên vị từ phải được kiểm tra lại trong vòng `while` sau mỗi lần wake [C-S15-008]. Ví dụ trong man page dùng cặp biến x, y: bên chờ khóa mutex rồi lặp trong `while (x <= y)` mà wait; bên cập nhật khóa mutex, sửa x và y, rồi broadcast khi x > y; biến thể timeout đặt hạn 5 giây [C-S15-013]. Điều này cho thấy vòng lặp không phải phong cách viết mà là một phần của giao kèo, và nếu đổi `while` thành `if` thì luồng có thể chạy tiếp với vị từ sai khi bị wakeup giả hoặc bị giành wakeup [C-S15-022].

Cùng lý do đó, gọi signal hoặc broadcast khi không giữ mutex có thể gây lost wake-up: waiter đang ở giữa bước kiểm tra điều kiện và bước wait, signal không có ai nhận nên mất, và waiter có thể ngủ mãi [C-S15-023]. Mẫu trên Windows minh họa đúng cấu trúc này: khóa critical section, lặp `while (TestPredicate() == FALSE)` gọi `SleepConditionVariableCS(..., INFINITE)`, rồi mới thao tác dữ liệu và rời khóa [C-S15-016]. Một chi tiết cuối: `pthread_cond_wait` là cancellation point, và nếu luồng bị cancel khi đang chờ thì nó re-lock mutex rồi mới thực thi cancel, nên cleanup handler luôn thấy mutex đã bị khóa [C-S15-026].

### Semaphore biểu diễn được ràng buộc nào mà mutex không?

Semaphore là số nguyên không bao giờ âm: `sem_wait` giảm giá trị và chặn khi giá trị bằng 0, `sem_post` tăng giá trị; POSIX semaphore có dạng named (bền theo kernel đến khi unlink) và dạng unnamed hoặc memory-based dùng chung giữa thread hoặc process [C-S15-003]. Khác mutex ở chỗ nó không biểu diễn quyền sở hữu mà biểu diễn số lượng: đếm tài nguyên còn lại, hoặc ghi nhớ rằng một sự kiện đã xảy ra. Chi tiết API cho thấy bộ đếm đó là trung tâm: `sem_wait` chặn khi giá trị bằng 0 hoặc bị signal handler ngắt với EINTR, `sem_trywait` trả EAGAIN thay vì chặn, còn `sem_timedwait` với timeout tuyệt đối trả ETIMEDOUT khi hết hạn [C-S15-007].

Trace cụ thể từ man page làm rõ ba kết cục đó: chạy `./a.out 2 3` thì handler SIGALRM gọi `sem_post` và `sem_timedwait` thành công; chạy `./a.out 2 1` thì `sem_timedwait` hết hạn và in timed out, tức ETIMEDOUT [C-S15-012]. Điều này cho thấy kết quả của một thao tác chờ phụ thuộc cả vào thời điểm lẫn vào việc có ai post hay không; nếu đổi timeout ngắn hơn khoảng cách đến lần post thì cùng một chương trình chuyển từ thành công sang thất bại. Ngược lại với condition variable, bộ đếm khiến signal không bị mất khi không có waiter, đúng điểm mạnh của semaphore so với signal của condition variable [C-S15-009].

Hệ quả thiết kế là semaphore không thay thế mutex một cách tùy tiện. Tài liệu Linux khuyến nghị use case mới nên tách serialization (mutex) khỏi wait (completion) thay vì lạm dụng semaphore, và Windows cho phép bất kỳ thread nào gọi `ReleaseSemaphore` vì semaphore không có owner [C-S15-021]. Chính việc không có owner khiến semaphore không thể priority-inherit và dễ bị đảo ngược ưu tiên, đánh đổi trung tâm khi chọn giữa nó với condition variable [C-S15-017].

### Monitor giải quyết vấn đề gì của khóa thủ công?

Monitor gói dữ liệu chia sẻ cùng các thủ tục của nó và bảo đảm tại mỗi thời điểm chỉ một thủ tục trong monitor thực thi; luồng khác chờ ở entry queue, và luồng bên trong có thể chờ tài nguyên qua condition variable [C-S15-004]. So với khóa thủ công, nó gộp loại trừ tự động với chờ điều kiện trong một API có cấu trúc, nên người viết không phải nhớ khóa và mở khóa đúng thứ tự; cái giá là hạn chế của ngôn ngữ, ví dụ monitor Java chỉ có một điều kiện chờ duy nhất mỗi monitor [C-S15-010].

Ví dụ bounded buffer Java cho thấy monitor hoạt động ra sao với các biến numSlots, count, putIn và takeOut: producer notify khi count chuyển từ 0 sang 1, consumer notify khi count chuyển từ numSlots sang numSlots-1, và cả hai đều chờ trong `while` [C-S15-014]. Điều này cho thấy monitor không xóa bỏ việc kiểm tra điều kiện — nó chỉ tự động hóa phần khóa; nếu đổi sang notify vô điều kiện hoặc bỏ `while`, chương trình vẫn sai dù không còn lệnh lock nào. Một ví dụ thứ hai là reader-writer công bằng bằng monitor Java với các bộ đếm numReaders, numWriters, numWaitingReaders, numWaitingWriters và cờ okToWrite, trong đó writer nhường cho reader đến trước để tránh đói tài nguyên [C-S15-015].

Phần ngữ nghĩa mới là chỗ đánh đổi. Hoare semantics cho lập luận mạnh hơn vì signal chuyển lock ngay và chứng minh dễ hơn, nhưng tốn context switch; Mesa semantics, được Pthreads, Java và C# dùng, để signaler chạy tiếp nên hiệu quả hơn nhưng waiter buộc kiểm tra lại điều kiện [C-S15-019]. Lịch sử đi đúng hướng đó: từ thiết kế Hoare ban đầu (signal chuyển lock ngay, không có broadcast) sang Mesa (signal chỉ đưa waiter vào ready queue, signaler chạy tiếp), và Mesa là ngữ nghĩa được Modula, Pthreads, Java cùng C# dùng [C-S15-028]. Tranh luận monitor semantics giữa Hoare, Mesa và Brinch Hansen vì thế vẫn còn dấu vết trong ngôn ngữ hiện đại: họ chọn Mesa, còn Java monitor vẫn bị hạn chế bởi chỉ một điều kiện chờ [C-S15-037].

### Khi nào RW lock đổi cả bài toán lẫn rủi ro?

RW lock cho phép nhiều reader giữ shared lock đồng thời hoặc đúng một writer giữ exclusive lock; trên FreeBSD, reader đệ quy vô điều kiện, writer chỉ đệ quy khi bật `RW_RECURSE`, và priority propagation chỉ tới writer vì reader là ẩn danh [C-S15-005]. Nó diễn đạt tự nhiên bài toán read-mostly: nhiều reader chạy song song còn writer độc quyền, và chính sách ưu tiên reader hay writer là núm điều chỉnh chính vì nó quyết định ai có thể bị starve [C-S15-011].

Nhưng chính sách đó có giá. POSIX `rdlock` chỉ cấp read lock khi không có writer giữ khóa và không có writer đang chờ; nếu không hỗ trợ Thread Execution Scheduling thì việc cấp cho reader khi writer đang chờ là implementation-defined; thread có thể giữ nhiều read lock và phải unlock đủ số lần [C-S15-006]. Trên glibc, mặc định ưu tiên reader nên writer có thể bị starve; `PTHREAD_RWLOCK_PREFER_WRITER_NONRECURSIVE_NP` tránh starve writer nếu không read lock đệ quy; và `PTHREAD_RWLOCK_PREFER_WRITER_NP` bị glibc bỏ qua vì sẽ gây deadlock [C-S15-018]. Hệ quả là ba lỗi đi kèm nhau: read lock đệ quy cộng ưu tiên writer có thể deadlock, giữ write lock rồi rdlock có thể deadlock, và writer starvation xảy ra khi reader được ưu tiên, trong khi reader ẩn danh nên priority propagation chỉ tới writer [C-S15-025]. Nếu đổi từ ưu tiên reader sang ưu tiên writer thì writer đói được chữa nhưng reader đệ quy lại thành nạn nhân, nên không có cấu hình nào miễn phí cho cả hai phía.

### Vì sao cùng một primitive lại hành xử khác nhau giữa các hệ?

Lịch sử Linux giải thích một phần khác biệt: LinuxThreads là bản pthreads gốc và bị bỏ từ glibc 2.4, còn NPTL (glibc 2.3.2, cần Linux 2.6) ánh xạ 1:1 qua `clone(2)` và dùng futex cho mutex và join; trước Linux 2.6 chỉ có unnamed thread-shared semaphore, NPTL mới có đầy đủ POSIX semaphore [C-S15-027]. Ở mức condvar, glibc viết lại vào 2.25: trước đó internal data lock không hỗ trợ priority inheritance nên có thể bị priority inversion không giới hạn trên hệ real-time [C-S15-029]. Các mốc đưa vào từng hệ cũng lệch nhau: condition variables trên Windows không có ở Windows Server 2003 và XP, còn FreeBSD rwlock(9) xuất hiện từ FreeBSD 7.0 [C-S15-030].

Trong kernel Linux, ranh giới là sleeping lock so với spinning lock: mutex, semaphore, rw_semaphore thuộc nhóm ngủ được, rwlock_t thuộc nhóm quay vòng; trên non-PREEMPT_RT, rw_semaphore công bằng nên chống starve writer, còn dưới PREEMPT_RT, spinlock_t và rwlock_t trở thành rt_mutex nên đổi cả fairness lẫn khả năng chống starvation [C-S15-031]. Vì vậy cùng tên khóa nhưng hành vi phụ thuộc cấu hình kernel. Ở user space Linux cung cấp condition variable gắn mutex, POSIX semaphore và pthread rwlock, nhưng riêng chính sách ưu tiên reader/writer của rwlock là phần mở rộng non-portable của glibc [C-S15-032].

Đối chiếu ba hệ: Windows có `CONDITION_VARIABLE` là user-mode object không chia sẻ liên process, dùng với critical section hoặc SRW lock, còn semaphore object đếm từ 0 đến max, có thể named và chia sẻ liên process qua `OpenSemaphore` [C-S15-033]. FreeBSD kernel có rwlock(9) không được giữ khi sleep và condvar(9) với `cv_wait` nhận mutex, rwlock hoặc sx làm lock, giải phóng lock nguyên tử trước khi block và re-acquire trước khi trả về, và man page đối chiếu rwlock với sx(9) như hai cơ chế khác nhau [C-S15-034]. Điều này cho thấy câu hỏi nên dùng primitive nào không thể trả lời độc lập với hệ đích: cùng một API tên giống nhau có thể khác quyền sở hữu, khác khả năng chia sẻ giữa process và khác chính sách fairness.

## Bảng so sánh hoặc ma trận

Bảng: Bốn primitive theo bất biến mã hóa, trạng thái nhớ khi vắng waiter, quyền sở hữu và rủi ro chính.

| Tiêu chí | Condition variable | Semaphore | Monitor | RW lock |
|---|---|---|---|---|
| Bất biến mã hóa | Vị từ trên dữ liệu chia sẻ, luôn kèm mutex [C-S15-001] | Bộ đếm số tài nguyên hoặc sự kiện [C-S15-003] | Loại trừ tự động cho dữ liệu và thủ tục [C-S15-004] | Nhiều reader hoặc một writer [C-S15-005] |
| Trạng thái khi vắng waiter | Signal bị mất [C-S15-009] | Bộ đếm giữ lại, signal không mất [C-S15-009] | Phụ thuộc ngữ nghĩa chờ Hoare hay Mesa [C-S15-019] | Do lock nắm giữ, không cần waiter [C-S15-006] |
| Quyền sở hữu và ưu tiên | Không có owner cho waiter; cần mutex ngoài [C-S15-001] | Không có owner nên không priority-inherit được [C-S15-017] | Ẩn bên trong ngôn ngữ [C-S15-004] | Reader ẩn danh, chỉ writer được priority propagation [C-S15-005] |
| Rủi ro chính | `if` thay `while`, signal thiếu mutex [C-S15-022] [C-S15-023] | EINTR phải retry [C-S15-024] | Một điều kiện chờ ở Java [C-S15-010] | Deadlock đệ quy, writer starvation [C-S15-025] |

Đọc bảng theo cột: cột quyết định không phải là cú pháp API mà là primitive có nhớ trạng thái hay không và có khái niệm owner hay không. Semaphore nhớ được sự kiện nhưng trả giá bằng việc không thể kế thừa ưu tiên; RW lock không cần waiter để giữ trạng thái nhưng lại sinh deadlock ở các đường nâng cấp khóa; condition variable nhẹ nhất về trạng thái nhưng đòi mutex đi kèm và vòng lặp kiểm tra đúng.

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế lớn nhất là các lỗi im lặng quanh wakeup: dùng `if` thay vì `while` quanh wait khiến luồng chạy với vị từ sai sau wakeup giả hoặc bị giành wakeup [C-S15-022], còn signal hoặc broadcast khi không giữ mutex có thể làm waiter ngủ mãi vì lost wake-up [C-S15-023]. Với semaphore, rủi ro là bỏ qua mã lỗi: EINTR và ETIMEDOUT giữ nguyên giá trị nên phải retry, và vòng retry viết sai dễ biến timeout thành vòng chờ vô hạn [C-S15-024]. Với RW lock, rủi ro là deadlock do read lock đệ quy khi ưu tiên writer hoặc do nâng cấp từ write sang read, cộng với writer starvation khi reader được ưu tiên [C-S15-025]. Riêng semaphore còn mang rủi ro đảo ngược ưu tiên vì không có owner để kế thừa ưu tiên [C-S15-017]. Các mốc lịch sử trước POSIX không được khẳng định trong chương vì chưa có nguồn đã kiểm chứng cho giai đoạn đó.

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ sai ở bốn điểm. Thứ nhất, condition variable không phải một đối tượng chờ độc lập mà là một nửa của cặp với mutex, và signal của nó chỉ là gợi ý chứ không phải sự kiện được ghi nhớ [C-S15-001] [C-S15-008]. Thứ hai, semaphore không phải mutex có thêm bộ đếm: nó không có owner, nên vừa không kế thừa được ưu tiên vừa cho phép thread bất kỳ post [C-S15-017] [C-S15-021]. Thứ ba, monitor không xóa bỏ việc kiểm tra điều kiện mà chỉ tự động hóa phần khóa; waiter vẫn phải kiểm tra lại dưới Mesa semantics [C-S15-004] [C-S15-019]. Thứ tư, RW lock không phải bản nâng cấp miễn phí của mutex: chính sách ưu tiên quyết định ai bị starve, và các đường nâng cấp khóa có thể deadlock [C-S15-018] [C-S15-025]. Câu hỏi còn mở: khi nào thay RW lock bằng RCU và ai nên chịu trách nhiệm về fairness là hai vấn đề chưa có câu trả lời chung [C-S15-035] [C-S15-036].

## Cơ chế chi tiết

Bước một hỏi vì sao condition variable luôn đi cùng một mutex: vì `wait` phải giải phóng mutex và chặn nguyên tử, còn signal chỉ là gợi ý nên vị từ phải được kiểm tra lại trong `while` [C-S15-001] [C-S15-002] [C-S15-008].

Bước hai hỏi semaphore biểu diễn được những ràng buộc nào mà mutex không: bộ đếm không âm ghi nhớ số tài nguyên và sự kiện đã xảy ra, nên signal không mất khi vắng waiter, đổi lại không có owner để kế thừa ưu tiên [C-S15-003] [C-S15-009] [C-S15-017].

Bước ba hỏi monitor giải quyết vấn đề gì của khóa thủ công: nó gói dữ liệu và thủ tục cùng loại trừ tự động, để người viết chỉ còn lo logic điều kiện, nhưng ngữ nghĩa Hoare hay Mesa quyết định waiter có phải kiểm tra lại hay không [C-S15-004] [C-S15-019] [C-S15-028].
