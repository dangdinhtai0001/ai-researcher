# S29 — Chọn mô hình I/O theo tải: event loop và thread pool

## Mục tiêu học
- Phân biệt được event loop và thread pool theo đơn vị song song, chi phí bộ nhớ và cách xử lý công việc blocking.
- Đánh giá được khi nào một tải I/O-bound nên dùng event loop, khi nào nên dùng thread pool.
- Nhận diện được các lỗi làm sập mô hình đã chọn, từ callback blocking đến edge-triggered epoll đọc thiếu.

## Tiền đề
- S25 — Chờ nhiều nguồn I/O: select, poll và epoll: Giải thích được khác biệt giữa select, poll và epoll theo độ phức tạp khi số kết nối tăng.
- S10 — Chuyển ngữ cảnh: cơ chế và chi phí: Phân tích được chi phí context switch gồm lưu trạng thái và ô nhiễm cache.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- S14 — Biến điều kiện, semaphore và monitor: Áp dụng được condition variable hoặc semaphore để giải quyết bài toán producer–consumer.

## Trực giác
Event loop giống một người phục vụ duy nhất đi vòng quanh quầy: ai giơ tay thì xử lý, nhưng nếu một khách giữ anh ta quá lâu thì cả quầy chờ. Thread pool giống nhiều người phục vụ, mỗi người nhận một việc từ hàng đợi chung; khách nặng có thể chiếm một người nhưng những người khác vẫn chạy. Event loop thắng khi mỗi việc đều ngắn và số khách đông; thread pool thắng khi một số việc dài hoặc blocking. Câu hỏi thiết kế vì thế không phải chọn cái nào tốt hơn, mà là công việc của bạn thuộc loại nào và bạn định trả giá ở đâu: bộ nhớ stack cho mỗi luồng, hay một callback dài chặn tất cả.

## Cơ chế chi tiết
Event loop là vòng lặp single-thread nhận sự kiện I/O từ kernel và gọi callback tương ứng; libuv dùng epoll trên Linux, kqueue trên BSD/macOS, IOCP trên Windows, và mỗi loop gắn với một thread [C-S29-001]. Điểm mấu chốt là kernel chịu trách nhiệm chờ, còn loop chỉ chạy những gì đã sẵn sàng.

Thread pool là tập worker thread nhận task từ hàng đợi; ThreadPoolExecutor của Java tách corePoolSize, maximumPoolSize và workQueue, đồng thời tái dùng thread để giảm overhead khởi tạo mỗi task [C-S29-002]. Nhờ tái dùng, chi phí tạo thread chỉ trả một lần thay vì mỗi task, nhưng số thread vẫn là thứ quyết định chi phí bộ nhớ. Nhận định này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu Java và bài viết c10k.

Cơ chế reactor của event loop dựa trên danh sách sẵn sàng: epoll_wait trả danh sách fd sẵn sàng từ ready list, ứng dụng dispatch callback cho từng fd; epoll instance giữ interest list và ready list nên không phải quét toàn bộ fd mỗi lần [C-S29-003]. Đó là lý do epoll mở rộng tốt hơn select hay poll khi số fd tăng. Mô tả này chưa xác minh vì mới dựa trên man page epoll và bài viết c10k.

Trong thực tế, event loop thường phải mượn thread pool. Công việc blocking như file I/O, DNS, hoặc code do người dùng đẩy được libuv đưa vào thread pool toàn cục để event loop không bị chặn; network I/O thì luôn chạy trên thread của loop [C-S29-004]. Vì thế hai mô hình không loại trừ nhau mà thường xếp lớp. Chi tiết này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu thiết kế libuv.

Một event loop cụ thể còn có thứ tự pha. Trong Node.js, mỗi pha của event loop có FIFO callback queue; poll phase lấy I/O mới và block khi thích hợp, check phase chạy setImmediate, timers phase chạy setTimeout; process.nextTick chạy sau mỗi thao tác chứ không thuộc pha nào [C-S29-005]. Hiểu thứ tự này quan trọng vì nó quyết định callback nào chạy trước khi loop quay lại chờ. Thứ tự pha này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu Node.js và libuv.

Đánh đổi chính nằm ở loại công việc. Event loop hiệu quả cho I/O-bound nhiều kết nối vì một thread quản nhiều fd, không cần stack cho mỗi kết nối; nhưng callback CPU-bound dài sẽ chặn toàn bộ loop [C-S29-009]. Thread pool phù hợp việc blocking/CPU-bound vì mỗi task có thread riêng có thể bị preempt bởi scheduler; cái giá là stack mỗi thread và context switch, nên số thread lớn rất tốn kém [C-S29-010]. Hai nhận định này chưa xác minh vì dựa trên tài liệu libuv, Node.js và ghi chú bài giảng, chưa có nguồn độc lập thứ hai; riêng nhận định về thread pool có nguồn T2 của khóa học.

Ở tải cao, chỉ số đáng nhìn là đuôi phân phối. Khi tải cao, độ trễ đuôi p99 và p99.9 quan trọng hơn trung bình; cấu trúc ứng dụng single-queue so với multi-queue quyết định liệu core rảnh có hấp thụ burst hay không, thread-per-connection một hàng đợi chung tốt hơn cho tail ở một số tải, còn partition theo connection làm n core giống n bản sao 1 core [C-S29-011]. Nhận định này chưa xác minh vì dựa trên ghi chú bài giảng về tail latency và man page epoll.

Hai lỗi làm hỏng mô hình. Nếu callback trong event loop gọi syscall blocking như đọc đĩa, DNS đồng bộ, sleep hay tính toán dài, toàn bộ kết nối khác bị đói vì chỉ có một thread xử lý; libuv tránh điều này bằng cách đưa file I/O và DNS vào thread pool [C-S29-012]. Với edge-triggered epoll, quên đọc hết dữ liệu đến EAGAIN sẽ làm event loop treo vĩnh viễn vì không còn event mới; epoll khuyến cáo dùng nonblocking fd và chỉ chờ event sau khi read/write trả EAGAIN [C-S29-013]. Nhận định đầu chưa xác minh vì dựa trên tài liệu libuv và Node.js.

Bên trong thread pool cũng có cơ chế riêng. ThreadPoolExecutor: nếu ít hơn corePoolSize thread đang chạy thì tạo thread mới kể cả khi thread khác rảnh; nếu đã đủ core thì xếp hàng; nếu hàng đầy mới tạo đến maximumPoolSize, quá thì reject [C-S29-007]. Hàng đợi bounded giúp tránh cạn tài nguyên khi dùng với maximumPoolSize hữu hạn nhưng khó tune; hàng đợi lớn cộng pool nhỏ giảm context switch nhưng có thể làm throughput thấp giả tạo, đặc biệt với task I/O-bound cần nhiều thread hơn số CPU [C-S29-008]. Hai nhận định này chưa xác minh vì dựa trên tài liệu Java và ghi chú bài giảng.

Lịch sử giải thích vì sao có nhiều mô hình. Bài toán C10K, giai đoạn 1999-2001, đặt mục tiêu 10.000 client đồng thời; các chiến lược tiến hóa từ select/poll sang readiness change như epoll/kqueue, async I/O completion, thread-per-client và thread pool [C-S29-014]. select bị giới hạn FD_SETSIZE, 1024 trong glibc, và phải reinit fd_set mỗi vòng; poll bỏ giới hạn nhưng vẫn quét toàn bộ mảng nên chậm dần khi số fd tăng, đó là động lực cho epoll [C-S29-015]. Hai nhận định này chưa xác minh vì dựa trên man page và bài viết c10k.

Cuối cùng là sắc thái readiness và completion. Reactor thông báo sẵn sàng rồi ứng dụng tự read/write; proactor thông báo hoàn tất và engine đã thực hiện I/O; POSIX AIO và io_uring nghiêng về completion, còn epoll là readiness [C-S29-016]. POSIX AIO trong Linux được glibc cài đặt ở user space với nhiều thread, tốn kém và scale kém; io_uring dùng submission/completion queue chia sẻ giữa user và kernel để tránh copy dữ liệu khi khởi tạo và hoàn tất I/O [C-S29-017]. Hỗ trợ hủy cũng chưa trọn vẹn: POSIX AIO cho phép cancel request nhưng buffer và aiocb phải còn hiệu lực đến khi hoàn tất, và cancel đồng thời các thao tác trên cùng aiocb là undefined [C-S29-018]. io_uring_setup trả về file descriptor; đóng fd giải phóng context nhưng có thể bất đồng bộ, nên không thể giả định tài nguyên được giải phóng ngay khi close [C-S29-019]. ThreadPoolExecutor shutdownNow chỉ interrupt best-effort; task không phản hồi interrupt có thể không bao giờ kết thúc [C-S29-020]. Năm nhận định này chưa xác minh vì dựa trên man page và tài liệu Java.

## Ví dụ
Xét một máy chủ chat giữ 10.000 kết nối TCP nhàn rỗi. Với select, FD_SETSIZE 1024 buộc phải chia thành nhiều process hoặc thread, và mỗi vòng lặp phải reinit fd_set [C-S29-015]. Với epoll, interest list và ready list nằm trong kernel, nên event loop chỉ nhận những fd thực sự có sự kiện [C-S29-003]. Một thread là đủ để quản 10.000 fd vì không cần stack cho mỗi kết nối [C-S29-009]; đây chính là điểm mà bài toán C10K muốn chứng minh [C-S29-014]. Ba nhận định này chưa xác minh vì dựa trên tài liệu và bài viết cộng đồng.

Nhưng nếu mỗi tin nhắn chat phải ghi xuống đĩa trước khi broadcast, file I/O blocking sẽ chặn loop. Lúc đó libuv đẩy ghi file sang thread pool toàn cục để loop tiếp tục chạy [C-S29-004], và thread pool phải đủ lớn cho số tác vụ blocking đồng thời. Nếu thay vào đó mỗi kết nối có một thread riêng, 10.000 thread tiêu tốn stack và context switch [C-S29-010]; đổi lại, một thread bị block không kéo theo các thread khác. Đây là minh họa trực tiếp cho trade-off: event loop tối ưu bộ nhớ, thread pool tối ưu khả năng chịu blocking. Chi tiết về việc libuv đẩy I/O sang thread pool trong ví dụ này chưa xác minh vì dựa trên tài liệu thiết kế libuv.

## Sai lầm thường gặp
- Chặn event loop bằng syscall đồng bộ trong callback [C-S29-012], chưa xác minh vì dựa trên tài liệu libuv.
- Với edge-triggered epoll, đọc chưa đến EAGAIN đã chờ event tiếp theo, khiến loop treo [C-S29-013].
- Cho rằng càng nhiều thread càng nhanh. Stack và context switch làm chi phí tăng phi tuyến [C-S29-010].
- Nghĩ thread pool chỉ là hàng đợi. Thứ tự tạo thread theo core, rồi xếp hàng, rồi mở rộng tới maximum mới là ngữ nghĩa thật [C-S29-007], chưa xác minh.
- Đo độ trễ trung bình rồi kết luận mô hình tốt, trong khi tail mới là thứ người dùng cảm nhận [C-S29-011], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: event loop trên Linux dùng cơ chế kernel nào để chờ I/O, và ai chạy callback?
2. Vận dụng: một dịch vụ vừa nhận webhook vừa nén ảnh. Nên đặt phần nén ở đâu và vì sao?
3. Nhớ lại: ThreadPoolExecutor xử lý task mới theo thứ tự nào khi core đã đầy?
4. Vận dụng: vì sao cùng 10.000 kết nối, select lại cần nhiều thread hơn epoll?

## Đọc thêm
- man7, epoll(7): https://man7.org/linux/man-pages/man7/epoll.7.html (T1)
- man7, aio(7): https://man7.org/linux/man-pages/man7/aio.7.html (T1)
- man7, io_uring_setup(2): https://man7.org/linux/man-pages/man2/io_uring_setup.2.html (T1)
- MIT 6.1810, Threads: https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt (T2)
- MIT 6.1810, Tail latency: https://pdos.csail.mit.edu/6.1810/2026/lec/l-tail.txt (T2)
