# S14 — Biến điều kiện, semaphore và monitor

## Mục tiêu học
- Áp dụng được **condition variable** hoặc **semaphore** để giải quyết bài toán producer–consumer.
- Giải thích được khác biệt giữa Hoare và Mesa semantics và hệ quả khi viết vòng chờ.
- Chọn được primitive phù hợp giữa semaphore, condition variable và monitor.
- Nhận diện được lỗi dùng if thay vì while quanh cond_wait.

## Tiền đề
- S13 — Khóa: spinlock, mutex và futex: giải thích được cách dựng spinlock/mutex từ atomic và vai trò futex; chương này dùng mutex làm nền cho condvar và monitor, và quy tắc pshared ở đó cũng áp dụng cho semaphore.

## Trực giác
Hãy hình dung một phòng chờ có bảng trắng chung. Condition variable giống một chiếc chuông cửa không có bộ nhớ: ai bấm chuông thì người đang chờ được đánh thức, nhưng nếu chuông reo trước khi ai đó kịp ngồi chờ thì sự kiện đó mất, không được lưu lại. Semaphore giống quầy phát vé: còn vé thì vào ngay, hết vé thì phải chờ, và mỗi người vào lấy một vé, ra trả lại một vé. Monitor giống căn phòng chỉ có một chìa khóa kèm nhiều chuông: muốn xem bảng trắng phải có chìa, và khi chờ một điều kiện thì trả chìa rồi ngồi chờ tiếng chuông tương ứng. Hiểu ai giữ gì và sự kiện có được ghi nhớ hay không là chìa để chọn đúng primitive.

## Cơ chế chi tiết

**Condition variable** là đối tượng chờ/báo không lưu trạng thái, luôn gắn với một mutex; **semaphore** là bộ đếm hỗ trợ hai thao tác P (giảm, chờ) và V (tăng); monitor gói trạng thái chia sẻ cùng mutex và các condition variable trong một đơn vị đồng bộ [C-S14-001]. Ba primitive này giải cùng một bài toán với mức trừu tượng khác nhau: condvar là tín hiệu thuần, semaphore là bộ đếm, monitor là gói trọn trạng thái và đồng bộ. Vì thế ba primitive không cạnh tranh nhau: chúng là ba mức của cùng một ý tưởng, từ tín hiệu đến bộ đếm đến gói trạng thái.

Semaphore đếm tài nguyên. Giá trị của nó không bao giờ âm: sem_wait giảm khi giá trị lớn hơn 0 và chặn khi bằng 0, còn sem_post tăng và đánh thức waiter [C-S14-002] (chưa xác minh). Điều này nghĩa là bộ đếm tự nó đã là trạng thái: không cần biến phụ để nhớ còn bao nhiêu đơn vị tài nguyên, và phép P/V chính là giao thức duy nhất mà hai bên phải theo.

Condition variable bắt buộc phải đi kèm mutex: pthread_cond_wait mở khóa mutex và ngủ nguyên tử, rồi khóa lại trước khi trả về, nên predicate luôn được bảo vệ [C-S14-009] (chưa xác minh). Việc mở khóa và ngủ là một thao tác nguyên tử chính là lý do không thể tự viết chuỗi unlock rồi sleep bằng tay: sẽ có khe hở giữa hai bước để luồng khác chen vào. Đây cũng là lý do condvar không thể dùng một mình: nó không có chỗ để lưu predicate.

Khi đã ngủ, luồng được đánh thức theo một trong hai ngữ nghĩa. Với Hoare semantics, luồng được signal nhận khóa và chạy ngay; với Mesa semantics (hầu hết hệ thống hiện đại), luồng signal chỉ chuyển waiter sang ready queue, waiter phải giành lại khóa và kiểm tra lại điều kiện, nên phải dùng vòng lặp while [C-S14-004]. Đây là khác biệt về ai chạy sau signal: Hoare chuyển quyền chủ động cho waiter, Mesa trả waiter về hàng chờ để cạnh tranh khóa lại. Khác biệt này ảnh hưởng trực tiếp đến cách viết vòng chờ: với Mesa, mỗi lần thức dậy là một lần phải kiểm tra lại.

Hệ quả trực tiếp là dùng if thay vì while quanh pthread_cond_wait là lỗi, vì Mesa semantics cho phép thức dậy giả (spurious wakeup) và waiter có thể bị luồng khác giành mất điều kiện; while kiểm tra lại predicate mỗi lần thức [C-S14-010]. Quy tắc thực hành: điều kiện luôn được kiểm tra trong vòng lặp, và vòng lặp đó nằm dưới mutex.

Tín hiệu có hai mức: pthread_cond_signal đánh thức ít nhất một waiter, còn pthread_cond_broadcast đánh thức tất cả waiter trên cùng condition variable [C-S14-005] (chưa xác minh). Chọn sai mức có thể gây mất wakeup hoặc đánh thức thừa; broadcast là lựa chọn an toàn khi nhiều waiter chờ các predicate khác nhau, còn signal đủ khi mọi waiter chờ cùng một điều kiện. Mức tín hiệu vì thế là một phần của giao thức, không chỉ là tối ưu hiệu năng.

Bài toán mẫu là bounded buffer. Với semaphore, dùng empty/full đếm số slot và một mutex bảo vệ buffer; với condition variable, dùng not_empty/not_full cùng mutex và kiểm tra điều kiện trong while trước mỗi lần chờ [C-S14-006] (chưa xác minh). Hai cách cài cùng một bài toán cho thấy semaphore phù hợp với đếm, còn condvar phù hợp với điều kiện phức tạp.

Phạm vi chia sẻ quyết định cách khởi tạo: semaphore dùng chung giữa tiến trình cần sem_init với pshared, còn condition variable được khởi tạo qua pthread_cond_init (có thể kèm attribute) và dùng trong cùng tiến trình theo phạm vi pthread [C-S14-007] (chưa xác minh). Đây là cùng một quy tắc như với mutex ở S12: đối tượng đồng bộ phải khớp với phạm vi bộ nhớ mà nó bảo vệ.

Về đánh đổi, semaphore phù hợp cho đếm tài nguyên và tín hiệu đơn giản (một giá trị, không cần khóa đi kèm), còn condvar cộng mutex linh hoạt hơn cho điều kiện phức tạp vì cho phép kiểm tra predicate tùy ý trong critical section [C-S14-008] (chưa xác minh). Nói cách khác, semaphore mã hóa còn bao nhiêu, còn condvar mã hóa điều kiện nào đang đúng.

Vấn đề kinh điển là lost wakeup: xảy ra khi signal đến trước khi waiter kịp ngủ; API hiện đại giảm rủi ro bằng cách yêu cầu giữ mutex khi kiểm tra predicate và signal, hỗ trợ timedwait, và broadcast khi nhiều waiter cùng chờ một điều kiện [C-S14-013] (chưa xác minh). Đây là lý do condvar không lưu trạng thái lại cần mutex: mutex chính là bộ nhớ tạm bảo vệ predicate, còn condvar chỉ là kênh báo. Nói cách khác, lost wakeup là lỗi của thứ tự giữa kiểm tra và ngủ, không phải lỗi của bản thân condvar.

Lịch sử: Dijkstra đưa ra semaphore như primitive hợp nhất cho đồng bộ; Hoare và Hansen phát triển monitor với condition variable, sau đó Mesa (Lampson/Redell) định nghĩa lại semantics thức dậy mà hầu hết hệ thống ngày nay dùng [C-S14-011] (chưa xác minh). Ba cái tên tương ứng ba câu hỏi: làm sao đếm tài nguyên, làm sao gói trạng thái, và khi đánh thức thì ai chạy.

Monitor và message passing là hai hướng khác nhau: monitor đồng bộ hóa trạng thái chia sẻ bằng mutex và condition variable trong một đối tượng; message passing thay chia sẻ bộ nhớ bằng kênh thông điệp, ví dụ POSIX message queue cho phép tiến trình gửi/nhận thông điệp có ưu tiên mà không cần khóa chung [C-S14-012] (chưa xác minh). Lựa chọn này quyết định ai sở hữu trạng thái: monitor giữ trạng thái chung, message passing chuyển trạng thái qua thông điệp.

Trong nhân Linux, completion là primitive kiểu barrier chờ hoàn thành sự kiện một lần (tương tự condition variable cho sự kiện), được liệt kê cùng mutex và seqlock trong tài liệu locking của kernel [C-S14-003] (chưa xác minh). Nó cho thấy mô hình condvar không chỉ là chuyện user-space mà còn là khuôn mẫu chung cho đồng bộ trong nhân.

## Ví dụ
Xét bounded buffer sức chứa 4 với semaphore empty = 4, full = 0 và mutex = 1. Producer gọi sem_wait(empty), empty giảm còn 3, rồi khóa mutex, đặt item vào buffer, mở khóa và sem_post(full) làm full tăng lên 1. Consumer gọi sem_wait(full), full giảm còn 0, khóa mutex, lấy item, mở khóa và sem_post(empty) làm empty về 4. Nếu producer chạy trước khi có ai tiêu thụ, empty giảm dần 4 → 3 → 2 → 1 → 0; lần sem_wait(empty) tiếp theo chặn cho tới khi consumer trả slot [C-S14-002] (chưa xác minh) [C-S14-006] (chưa xác minh).

Cùng bài toán với condvar: mutex, not_empty, not_full và biến count. Producer giữ mutex, kiểm tra while (count == 4) cond_wait(not_full, mutex), đặt item, tăng count, signal(not_empty), mở khóa. Consumer giữ mutex, kiểm tra while (count == 0) cond_wait(not_empty, mutex), lấy item, giảm count, signal(not_full), mở khóa. Nếu producer dùng if thay vì while, sau khi thức dậy nó có thể thấy buffer đã đầy trở lại do luồng khác chen vào, và ghi tràn: đây đúng là lỗi mà while ngăn chặn [C-S14-010]. Với Mesa semantics, việc thức dậy không bảo đảm điều kiện còn đúng, nên lần kiểm tra lại là bắt buộc [C-S14-004].

Một trace khác với semaphore: empty = 1 và hai producer cùng chạy. P1 gọi sem_wait(empty), empty về 0 và vào buffer; P2 gọi sem_wait(empty) và bị chặn. Consumer lấy một item, gọi sem_post(empty), empty về 1 và đánh thức P2 [C-S14-002] (chưa xác minh). Nếu có hai consumer cùng chờ full, một signal chỉ đánh thức một người; broadcast mới đánh thức cả hai [C-S14-005] (chưa xác minh).

## Sai lầm thường gặp
- Dùng if thay vì while quanh pthread_cond_wait: thức dậy giả hoặc bị luồng khác giành mất điều kiện dẫn tới đọc/ghi sai [C-S14-010].
- Gọi signal khi không giữ mutex: predicate có thể đổi giữa lúc kiểm tra và lúc signal, gây lost wakeup [C-S14-013] (chưa xác minh).
- Dùng semaphore cho predicate phức tạp: semaphore chỉ đếm, không cho kiểm tra điều kiện tùy ý trong critical section [C-S14-008] (chưa xác minh).
- Khởi tạo semaphore hoặc condvar sai phạm vi: thiếu pshared khi dùng chung giữa tiến trình [C-S14-007] (chưa xác minh).
- Chỉ signal một waiter khi nhiều waiter chờ cùng một điều kiện: dùng broadcast [C-S14-005] (chưa xác minh).
- Dùng signal khi nhiều waiter chờ các predicate khác nhau: có thể đánh thức nhầm người và để người đúng ngủ mãi; broadcast an toàn hơn [C-S14-005] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Condition variable khác semaphore ở điểm nào về trạng thái được lưu?
2. Nhớ lại: Hoare và Mesa semantics khác nhau thế nào, và vì sao phải dùng while?
3. Vận dụng: Viết trace bounded buffer với empty = 1, full = 0 khi producer và consumer chạy đồng thời; chỉ ra chỗ bị chặn.
4. Vận dụng: Trong bounded buffer dùng condvar, điều gì xảy ra nếu producer dùng if thay vì while và bị đánh thức giả?
5. Phân biệt: monitor và message passing khác nhau ở cách xử lý trạng thái chia sẻ?
6. Vận dụng: Semaphore dùng chung giữa hai tiến trình cần khởi tạo thế nào?
7. Nhớ lại: Vì sao condition variable không thể hoạt động nếu không có mutex?
8. Vận dụng: Với empty = 1 và hai producer, mô tả ai bị chặn và ai đánh thức ai khi consumer trả slot.

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf — semaphore và producer–consumer.
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf — condition variable, Mesa semantics.
- https://man7.org/linux/man-pages/man7/sem_overview.7.html — tổng quan semaphore POSIX.
- https://man7.org/linux/man-pages/man3/pthread_cond_wait.3.html — API chờ condvar.
- https://man7.org/linux/man-pages/man7/mq_overview.7.html — message queue POSIX.
- https://docs.kernel.org/scheduler/completion.html — completion trong nhân.
