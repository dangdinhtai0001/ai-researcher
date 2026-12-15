# S25 — Chờ nhiều nguồn I/O: select, poll và epoll

## Mục tiêu học
- Giải thích được khác biệt giữa select, poll và epoll theo độ phức tạp khi số kết nối tăng.
- Áp dụng được epoll đúng cách ở chế độ level-triggered và edge-triggered.
- Nhận diện được các giới hạn và lỗi thường gặp khi multiplexing nhiều fd.

## Tiền đề
- S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous: So sánh được các mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm; đối chiếu readiness (select/epoll) với completion (POSIX AIO, io_uring).

## Trực giác
Hãy hình dung bạn là lễ tân trông coi nhiều chuông cửa khác nhau. select là một bảng điểm danh cố định: mỗi lần muốn biết chuông nào reo, bạn phải điền lại danh sách và bảng chỉ chứa được tối đa một số ô nhất định. poll là bảng danh sách dài hơn, không giới hạn cứng, nhưng vẫn là một tờ giấy bạn đưa ra rồi nhận lại. epoll khác hẳn: bạn đăng ký một lần những chuông cần nghe với người gác cửa, và khi có chuông reo, người đó chỉ đưa cho bạn danh sách những chuông vừa reo. Càng nhiều chuông, cách thứ ba càng rõ lợi thế - bạn không phải quét toàn bộ danh sách mỗi lần.

## Cơ chế chi tiết

*Ba API cùng mục đích.* select/poll/epoll đều đợi nhiều fd: select dùng ba fd_set giới hạn FD_SETSIZE (1024 trong glibc); poll dùng mảng pollfd không giới hạn cứng; epoll dùng instance trong kernel với interest list và ready list nên scale tốt với số lớn fd [C-S25-001]. Khác biệt nằm ở nơi lưu trạng thái quan tâm: với select và poll, danh sách fd nằm ở user space và được truyền vào mỗi lời gọi; với epoll, danh sách nằm trong kernel và sống qua nhiều lời gọi.

*Interest list và ready list.* epoll tách đăng ký khỏi chờ: epoll_ctl thêm/sửa/xóa fd trong interest list (khóa là fd + open file description + event), kernel đẩy fd sẵn sàng vào ready list, epoll_wait chỉ trả các mục trong ready list - chi phí không tăng theo số fd theo dõi [C-S25-002]. Cặp khóa fd + open file description giải thích một hành vi tinh tế: cùng một fd số có thể trỏ tới các open file description khác nhau sau khi dup hoặc đóng rồi mở lại, nên đăng ký epoll gắn với đối tượng mở chứ không chỉ với con số. Đây là chi tiết quan trọng khi gỡ bug kiểu sự kiện vẫn báo sau khi fd đã được tái sử dụng.

*Instance epoll.* Epoll instance là một file descriptor tạo bởi epoll_create/epoll_create1; tham số size đã bị bỏ qua từ Linux 2.6.8 vì kernel tự cấp phát động [C-S25-003]. Về phía kernel, eventpoll (fs/eventpoll.c) là subsystem cung cấp interface epoll, được mô tả trong kernel-doc của filesystems API summary [C-S25-004]. Hiểu rằng instance là một fd giúp giải thích vì sao nó có thể được truyền giữa các luồng hoặc đóng như mọi tài nguyên khác. Hai nhận định trên chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Level-triggered và edge-triggered.* Level-triggered báo sự kiện chừng nào điều kiện còn đúng (như poll), dễ lập trình nhưng có thể lặp vô ích; edge-triggered chỉ báo khi trạng thái đổi, giảm wakeup nhưng bắt buộc fd nonblocking và phải đọc hết đến EAGAIN, nếu không sẽ mất sự kiện và treo [C-S25-007]. Có thể nhớ bằng phép so sánh: level-triggered trả lời câu hỏi còn dữ liệu không, edge-triggered trả lời câu hỏi vừa có gì mới. Chế độ thứ hai hiệu quả hơn nhưng chuyển trách nhiệm đọc sạch dữ liệu về phía ứng dụng.

*Server edge-triggered.* Server edge-triggered: thêm listening socket với EPOLLIN|EPOLLET; khi accept kết nối thì set nonblocking và thêm EPOLLIN|EPOLLET; mỗi sự kiện phải read/write đến EAGAIN. epoll_wait trả các epoll_event (events + data) từ ready list [C-S25-005]. Luồng này chuẩn vì listening socket cũng có thể sinh nhiều kết nối trong một lần báo, nên vòng accept cũng phải chạy đến EAGAIN. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Mất sự kiện với edge-triggered.* Với edge-triggered, quên đọc hết socket đến EAGAIN khiến sự kiện tiếp theo không được báo và kết nối treo; epoll(7) mô tả đúng tình huống epoll_wait treo dù buffer còn dữ liệu, còn kqueue dùng EV_CLEAR cho ngữ nghĩa tương tự [C-S25-008]. Đây là lỗi kinh điển vì nó không biểu hiện dưới tải nhẹ - dữ liệu thường đến ít một nên một lần đọc là đủ. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Không chỉ socket.* epoll giám sát được không chỉ socket mà cả eventfd và signalfd - cơ chế biến đếm sự kiện hoặc signal thành fd cho event loop [C-S25-006]. Điều này khiến epoll trở thành trung tâm của một event loop thống nhất: mạng, tín hiệu và sự kiện nội bộ đều là fd. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* Multiplexing tiến hóa: select (4.2BSD) rồi poll (Linux 2.1.23) rồi các giải pháp cho C10K: kqueue (FreeBSD 4.1), /dev/poll (Solaris), epoll (Linux 2.5.44); tài liệu C10K tổng hợp đánh đổi readiness level/edge và completion [C-S25-009]. Bài toán C10K - mười nghìn kết nối đồng thời - chính là động lực khiến các API quét toàn bộ danh sách bị thay bằng cơ chế ready list. Nhận định lịch sử này chưa xác minh vì có nguồn T3.

*epoll và kqueue.* epoll và kqueue cùng mô hình đăng ký một lần rồi chờ ready list, nhưng kqueue tổng quát hơn: kevent là cặp (ident, filter) hỗ trợ fd, signal, process, timer, vnode; epoll tách syscall (create/ctl/wait) và chỉ fd, kqueue gộp changelist + eventlist trong một kevent [C-S25-010]. Sự khác biệt này giải thích vì sao kqueue thường được coi là API thanh lịch hơn, còn epoll đơn giản hơn về mô hình. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Multiplexing hàng triệu kết nối vẫn mở: thundering herd khi nhiều waiter, bộ nhớ mỗi fd (epoll khoảng 160 byte/fd trên 64-bit, giới hạn max_user_watches), starvation với edge-triggered, và thiếu portability giữa các cơ chế [C-S25-011]. Con số 160 byte/fd là chi phí cấu trúc, chưa kể buffer ứng dụng và các cấu trúc liên quan - nên khi tính dung lượng cho một triệu kết nối, cần cộng thêm phần của ứng dụng. Nhận định này chưa xác minh vì có nguồn T3.

## Ví dụ

Ví dụ 1 - so sánh ba API theo giới hạn và mô hình dữ liệu:

| Tiêu chí | select | poll | epoll |
|---|---|---|---|
| Cấu trúc dữ liệu | ba fd_set | mảng pollfd | interest list + ready list trong kernel [C-S25-001] |
| Giới hạn cứng | FD_SETSIZE, 1024 trong glibc | không giới hạn cứng | không theo số fd, nhưng có max_user_watches [C-S25-011] (chưa xác minh: có nguồn T3) |
| Nơi lưu danh sách quan tâm | user space, truyền mỗi lần gọi | user space, truyền mỗi lần gọi | kernel, đăng ký một lần [C-S25-002] |
| Chi phí khi số fd tăng | bị chặn bởi fd_set | mảng dài hơn | không tăng theo số fd theo dõi [C-S25-002] |

Bảng này dựa trên các nhận định chưa xác minh về giới hạn bộ nhớ, ngoài các dòng đã dẫn nguồn: nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 2 - vòng đời một kết nối edge-triggered:
1. Tạo epoll instance bằng epoll_create1; tham số size không còn ý nghĩa từ Linux 2.6.8 [C-S25-003] (chưa xác minh: nguồn chưa đối chiếu độc lập).
2. epoll_ctl thêm listening socket với EPOLLIN|EPOLLET vào interest list [C-S25-002].
3. epoll_wait trả sự kiện; accept trong vòng lặp đến khi hết kết nối chờ.
4. Với mỗi kết nối mới: set nonblocking, epoll_ctl thêm EPOLLIN|EPOLLET.
5. Khi đọc: read đến EAGAIN rồi mới quay lại epoll_wait; nếu không, sự kiện tiếp theo có thể không bao giờ đến [C-S25-007].
6. Khi đóng kết nối: epoll_ctl EPOLL_CTL_DEL và close fd.

Bước 5 là bước dễ sai nhất và cũng là nơi khác biệt giữa level-triggered và edge-triggered lộ rõ nhất. Với level-triggered, nếu đọc chưa hết, lần epoll_wait sau vẫn báo lại sự kiện - chậm nhưng không mất dữ liệu. Với edge-triggered, sự kiện chỉ đến một lần cho mỗi thay đổi trạng thái, nên phần dữ liệu còn lại sẽ nằm im trong buffer và kết nối trông như treo [C-S25-008] (chưa xác minh: nguồn chưa đối chiếu độc lập). Đây là lý do các thư viện event loop thường ẩn chi tiết này sau một vòng đọc chuẩn hóa.

Ví dụ 3 - đăng ký eventfd vào epoll: tạo eventfd, thêm vào epoll với EPOLLIN, rồi mỗi khi một luồng khác muốn đánh thức event loop, nó ghi một giá trị vào eventfd; epoll_wait trả sự kiện và loop đọc giá trị đó để reset bộ đếm [C-S25-006]. Mẫu này thay thế cho việc dùng pipe tự tạo - cùng mục đích nhưng ít fd hơn. Ví dụ này dựa trên cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 4 - ước lượng bộ nhớ: với khoảng 160 byte mỗi fd cho cấu trúc epoll [C-S25-011], một triệu fd tương đương khoảng 160 MB chỉ riêng cho cấu trúc này (160 byte × 1.000.000), chưa kể buffer ứng dụng. Con số này hữu ích để thấy rằng multiplexing hàng triệu kết nối là bài toán bộ nhớ, không chỉ bài toán độ phức tạp thuật toán. Ước lượng này dựa trên nhận định chưa xác minh về dung lượng mỗi fd.

## Sai lầm thường gặp
- Dùng select với fd có số hiệu lớn hơn FD_SETSIZE: giới hạn 1024 trong glibc khiến fd vượt ngưỡng không được theo dõi đúng [C-S25-001].
- Với edge-triggered, đọc một lần rồi quay lại epoll_wait: phải đọc đến EAGAIN, nếu không kết nối treo dù buffer còn dữ liệu [C-S25-008] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Giữ fd nonblocking ở level-triggered nhưng đọc quá ít: sự kiện sẽ báo lặp lại, đốt CPU vô ích [C-S25-007].
- Quên rằng khóa đăng ký epoll gồm cả open file description: sau khi fd được tái sử dụng, sự kiện có thể thuộc về đối tượng khác [C-S25-002].
- Cho rằng epoll miễn nhiễm mọi giới hạn: max_user_watches và bộ nhớ mỗi fd vẫn là ràng buộc thật khi số kết nối lên hàng triệu [C-S25-011] (chưa xác minh: có nguồn T3).

## Tự kiểm tra
1. Nhớ lại: select bị giới hạn bởi hằng số nào và ở đâu, còn poll dùng cấu trúc gì? (xem mục Ba API cùng mục đích)
2. Vận dụng: Bạn có 5.000 kết nối và cần giám sát tất cả - vì sao epoll phù hợp hơn select? (xem mục Interest list và ready list)
3. Nhớ lại / Vận dụng: Vì sao với edge-triggered bắt buộc phải đọc đến EAGAIN? (xem mục Level-triggered và edge-triggered)
4. Vận dụng: Ước tính bộ nhớ cấu trúc epoll cho 500.000 fd là bao nhiêu, và còn giới hạn nào khác ngoài bộ nhớ? (xem mục Ví dụ và Vấn đề còn mở)
5. Nhớ lại: Khóa của một đăng ký epoll gồm những thành phần nào? (xem mục Interest list và ready list)

## Đọc thêm
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html
- select(2) — https://man7.org/linux/man-pages/man2/select.2.html
- poll(2) — https://man7.org/linux/man-pages/man2/poll.2.html
