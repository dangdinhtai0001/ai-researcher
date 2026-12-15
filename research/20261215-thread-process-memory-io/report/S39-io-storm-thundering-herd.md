# S39 — Nghẽn I/O và thundering herd

## Mục tiêu học
- Xác định được bão I/O qua độ sâu hàng đợi và độ trễ thiết bị, và thundering herd qua số wakeup thừa.
- Phân biệt được thundering herd với tranh chấp khóa bằng nguồn wakeup và stack.
- Chọn được giữa wakeup rộng và hẹp (EPOLLEXCLUSIVE, EPOLLONESHOT, edge-triggered) theo tải.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S29 — Chọn mô hình I/O theo tải: event loop và thread pool: Đánh giá được khi nào dùng event loop và khi nào dùng thread pool theo tính chất công việc.
- S13 — Khóa: spinlock, mutex và futex: Giải thích được cách dựng spinlock/mutex từ atomic (test-and-set/CAS), vai trò futex và nhu cầu memory barrier.

## Trực giác
Hãy hình dung chuông báo cháy trong một tòa nhà lớn. Một chuông reo đánh thức toàn bộ cư dân; tất cả cùng chạy ra cửa, nhưng cửa chỉ mở cho một người tại một thời điểm, nên phần lớn quay lại phòng và ngủ tiếp. Mỗi lần chuông reo là một đợt thức giấc vô ích cho tất cả trừ một người. EPOLLEXCLUSIVE giống việc chuông chỉ đánh thức đúng một phòng: người được đánh thức xử lý, còn lại ngủ yên. Nhưng hẹp quá cũng có cái giá: nếu người được đánh thức không kịp xử lý hết sự kiện, phần việc còn lại phải có ai đó rearm hoặc đánh thức tiếp.

## Cơ chế chi tiết

### Định nghĩa: bão I/O và thundering herd

Bão I/O là tình trạng nhiều tác vụ cùng chờ hoặc cùng được đánh thức cho một tài nguyên I/O, làm hàng đợi thiết bị và độ trễ tăng; **Thundering herd** là khi một sự kiện đánh thức rất nhiều waiter nhưng chỉ một xử lý được, phần còn lại ngủ lại, tiêu tốn CPU vô ích [C-S39-001]. Hai khái niệm gần nhau nhưng khác phạm vi: bão I/O nói về tải dồn lên thiết bị, còn thundering herd nói về chi phí đánh thức ở phía phần mềm.

### Chuyện gì xảy ra khi nhiều waiter cùng chờ?

Khi nhiều thread cùng chờ trên một file descriptor, sự kiện đến có thể đánh thức cả nhóm; với epoll ở chế độ edge-triggered chỉ một thread chờ trên cùng epoll fd được đánh thức, còn accept trên cùng listening socket là hàng đợi chung có backlog hữu hạn (giới hạn bởi somaxconn), nên waiter thừa sẽ tranh nhau và thường nhận EAGAIN [C-S39-002]. Điểm cần nhớ: EAGAIN không phải lỗi, nó là tín hiệu waiter đã thức dậy mà không có việc; chi phí nằm ở chính vòng thức dậy đó.

### EPOLLEXCLUSIVE

EPOLLEXCLUSIVE (thêm từ Linux 4.5) cho phép nhiều epoll set cùng chờ một tài nguyên mà chỉ một set được đánh thức, nên giảm số wakeup thừa cho workload có nhiều thread/process cùng chờ; nó chỉ giải quyết phần đánh thức chứ không giải quyết tranh chấp dữ liệu sau đó [C-S39-003] (chưa xác minh: nguồn hiện có chỉ là T3). Cần phân biệt hai tầng: exclusive giảm số thread bị gọi dậy, nhưng thread được gọi dậy vẫn có thể phải tranh khóa với các thread khác trong cùng epoll set.

### eventfd: dồn sự kiện về một điểm

eventfd cung cấp bộ đếm 64-bit trong kernel làm cơ chế wait/notify: ghi để cộng bộ đếm, đọc để lấy giá trị và reset (hoặc giảm 1 với EFD_SEMAPHORE); nó được poll/select/epoll theo dõi như fd thường nên nhiều producer có thể dồn sự kiện về một fd thay vì đánh thức từng waiter [C-S39-004] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Đây là mô hình coalescing: 1000 sự kiện có thể biến thành một lần thức dậy và một phép đọc trả về 1000.

### Level-triggered và edge-triggered

Level-triggered (mặc định) trả sự kiện chừng nào điều kiện còn đúng nên nhiều waiter có thể cùng được đánh thức và không bỏ sót nếu đọc dở; edge-triggered chỉ trả khi có thay đổi, và với epoll nhiều thread chờ cùng fd thì chỉ một thread được đánh thức, nên fd phải nonblocking và phải đọc/ghi đến EAGAIN [C-S39-008] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Đọc dở trên fd level-triggered chỉ tốn thêm một vòng lặp; đọc dở trên edge-triggered có thể treo vĩnh viễn vì không có sự kiện mới để đánh thức lại.

### Đánh đổi wakeup rộng và hẹp

Wakeup rộng (level-triggered, nhiều waiter) giảm nguy cơ bỏ sót sự kiện và giữ độ trễ thấp khi tải nhẹ nhưng gây bão wakeup khi tải cao; wakeup hẹp (EPOLLEXCLUSIVE, EPOLLONESHOT, edge-triggered) giảm CPU thức giấc nhưng cần rearm cẩn thận để không bỏ sự kiện hoặc dồn việc cho một worker [C-S39-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Quyết định nên theo tải: đường tới hạn ở tải thấp ưu tiên không bỏ sót; ở tải cao ưu tiên giảm wakeup.

### Nhầm với tranh chấp khóa

Dễ nhầm thundering herd với lock contention: thundering herd là nhiều waiter bị đánh thức bởi cùng một sự kiện rồi phần lớn ngủ lại, còn lock contention là nhiều thread thực sự tranh chấp một khóa và quay hoặc chờ; hai hiện tượng có thể cùng xuất hiện, đều làm tăng context switch, nên cần xem wakeup source và stack thay vì chỉ nhìn cswch/s [C-S39-006]. Cách phân biệt thực hành: bắt stack của các thread đang chạy; nếu phần lớn nằm trong epoll_wait/accept rồi quay lại ngay, nghi ngờ herd; nếu nằm trong futex hoặc spin, nghi ngờ khóa.

### Lịch sử ngắn

Kỹ thuật chống thundering herd tiến hóa từ cơ chế kernel/IO completion port chỉ đánh thức một waiter, tới EPOLLONESHOT (Linux 2.6.2), EPOLLEXCLUSIVE cho epoll (4.5, 2016), SO_REUSEPORT (3.9) cho nhiều listener độc lập, và jitter/exponential backoff ở tầng client để phá đồng bộ retry [C-S39-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Hai hướng khác nhau: giảm số người được đánh thức ở server, và làm lệch thời điểm retry ở client.

### Từ readiness tới completion: io_uring

io_uring là cơ chế completion-based: ứng dụng đặt SQE vào submission queue chung, kernel trả CQE trong completion queue; một io_uring_enter có thể submit nhiều request và chờ nhiều completion cùng lúc, nên giảm số syscall so với mô hình readiness của epoll [C-S39-009] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Với thundering herd, khác biệt cốt lõi là ai quyết định ghép việc: ở readiness, nhiều waiter cùng hỏi một fd; ở completion, mỗi request có một CQE riêng nên không có cảnh nhiều thread cùng thức cho một sự kiện.

### Vấn đề còn mở

I/O dưới tải cao vẫn là vấn đề mở: io_uring có bề mặt tấn công lớn (60% exploit gửi cho bug bounty của Google năm 2022 liên quan io_uring, bị tắt trên Android và ChromeOS), còn epoll bị chỉ trích về thiết kế so với kqueue/IO completion port; shared ring giảm syscall nhưng tăng độ phức tạp memory ordering và vòng đời buffer [C-S39-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Tầng lưu trữ cũng có hàng đợi

Ở tầng lưu trữ, Linux có nhiều I/O scheduler (BFQ, mq-deadline, Kyber) và thống kê thiết bị trong /sys/block/<dev>/stat; io_uring gửi request bất đồng bộ xuống tầng này nên bão I/O biểu hiện ở độ sâu hàng đợi và độ trễ thiết bị chứ không chỉ ở socket [C-S39-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: một server có 200 thread cùng gọi accept trên một listening socket, backlog giới hạn bởi somaxconn. Khi một kết nối đến, cả nhóm có thể được đánh thức; một thread accept thành công, 199 thread còn lại nhận EAGAIN rồi ngủ lại, tức 199 lần chuyển ngữ cảnh thừa cho một kết nối [C-S39-002]. Nếu tần suất kết nối là 1000/s thì số wakeup thừa lên tới gần 200 nghìn mỗi giây; con số này là số học từ giả định, không phải số đo, nhưng đủ thấy bậc độ lớn.

Giảm herd bằng hai cách. Cách thứ nhất: chia thành 8 epoll set và dùng EPOLLEXCLUSIVE cho listening socket; mỗi sự kiện chỉ đánh thức một set, giảm wakeup từ 200 xuống một [C-S39-003] (chưa xác minh). Cách thứ hai: dồn sự kiện qua eventfd; 1000 producer ghi vào eventfd tạo bộ đếm 1000, một reader đọc một lần lấy 1000 và reset, thay vì 1000 lần đánh thức [C-S39-004] (chưa xác minh). Cả hai đều không xóa tranh chấp ở tầng sau: sau khi thức dậy, thread vẫn phải giành khóa với các thread khác [C-S39-003].

Điều đáng đo không chỉ là số wakeup mà là tỉ lệ wakeup hữu ích: đếm số lần accept thành công chia cho số lần thức dậy. Nếu tỉ lệ thấp và stack mẫu cho thấy các thread quay vòng trong epoll_wait/accept, đó là herd; nếu stack nằm trong futex hoặc spin, đó là tranh chấp khóa, dù cả hai đều làm cswch/s tăng [C-S39-006].

Một lưu ý về eventfd: vì bộ đếm cộng dồn, người đọc phải xử lý hết giá trị trả về; nếu đọc một lần rồi bỏ, các sự kiện đã gộp vẫn còn trong bộ đếm và lần đọc sau sẽ thấy số cũ. Đây là mặt trái của coalescing: ít wakeup hơn nhưng mỗi wakeup phải làm nhiều việc hơn [C-S39-004] (chưa xác minh).

Với bão I/O ở tầng lưu trữ, cách đọc tương tự: độ sâu hàng đợi và độ trễ thiết bị trong /sys/block/<dev>/stat tăng cùng lúc là dấu hiệu thiết bị quá tải, còn nếu độ sâu thấp mà độ trễ cao thì nghi vấn nằm ở thiết bị hoặc driver hơn là ở tầng ứng dụng [C-S39-011] (chưa xác minh).

## Sai lầm thường gặp
- Nhầm thundering herd với tranh chấp khóa: cả hai đều tăng context switch, phải xem wakeup source và stack [C-S39-006].
- Dùng edge-triggered mà không đọc/ghi đến EAGAIN: có thể treo vì không còn sự kiện đánh thức lại [C-S39-008] (chưa xác minh).
- Tưởng EPOLLEXCLUSIVE giải quyết luôn tranh chấp dữ liệu: nó chỉ giảm wakeup, phần sau vẫn phải tự bảo vệ [C-S39-003] (chưa xác minh).
- Dùng EPOLLONESHOT mà quên rearm: sự kiện tiếp theo không được đánh thức [C-S39-005] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Thundering herd là gì? Đáp án: một sự kiện đánh thức nhiều waiter nhưng chỉ một xử lý được, phần còn lại ngủ lại, tốn CPU [C-S39-001].
2. Vận dụng: 200 thread accept trên cùng socket, một kết nối đến. Bao nhiêu thread nhận EAGAIN? Đáp án: 199, vì chỉ một accept thành công [C-S39-002].
3. Vận dụng: Khi nào chọn edge-triggered? Đáp án: khi fd nonblocking và code đọc/ghi đến EAGAIN, cần wakeup hẹp [C-S39-008] (chưa xác minh).
4. Nhớ lại: EPOLLEXCLUSIVE làm gì? Đáp án: nhiều epoll set cùng chờ nhưng chỉ một set được đánh thức [C-S39-003] (chưa xác minh).

## Đọc thêm
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html
- eventfd(2) — https://man7.org/linux/man-pages/man2/eventfd.2.html
- accept(2) — https://man7.org/linux/man-pages/man2/accept.2.html
- io_uring(7) — https://man7.org/linux/man-pages/man7/io_uring.7.html
