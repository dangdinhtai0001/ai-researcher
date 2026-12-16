# S34 — Mạng: socket buffer, backpressure, C10K

<!-- drp-meta: profile=report kind=deep_dive -->

Một kết nối mạng là nơi mọi thứ đã bàn hội tụ: kernel giữ bộ đệm receive và send cho từng socket [C-S34-001], ứng dụng phải chọn giữa một thread hay một máy trạng thái cho mỗi kết nối [C-S34-010], và ở quy mô hàng chục nghìn kết nối, stack của từng thread trở thành giới hạn cứng [C-S34-004]. Nhánh này lần theo vòng đời một kết nối từ lúc byte đầu tiên nằm trong socket buffer, qua các điểm backpressure, tới mô hình server **C10K** [C-S34-003], để trả lời vì sao thread-per-request sụp đổ ở quy mô đó.

## Câu hỏi của nhánh

Vì sao mô hình thread-per-request sụp đổ ở hàng chục nghìn kết nối, và giới hạn thực nằm ở bộ nhớ mỗi kết nối, ở chi phí chuyển ngữ cảnh, hay ở cách kernel thông báo sự kiện I/O?

## Phân tích chi tiết

### Socket buffer và flow control tạo backpressure ở đâu?

Mỗi socket được kernel gắn hai bộ đệm: receive buffer giữ dữ liệu đã nhận mà ứng dụng chưa đọc, send buffer giữ dữ liệu ứng dụng đã ghi mà chưa truyền hết; `SO_RCVBUF`/`SO_SNDBUF` đặt kích thước từng socket còn `rmem_*`/`wmem_*` là trần toàn hệ thống [C-S34-001]. Chính hai bộ đệm này biến chênh lệch tốc độ giữa ứng dụng, kernel và đường truyền thành tín hiệu ngược.

**Backpressure** là chuỗi phản hồi đó: khi receive buffer đầy, TCP thu nhỏ advertised window để phía gửi không bơm thêm; khi send buffer đầy, `send()` trên socket non-blocking trả `EAGAIN`; khi listen backlog đầy, kernel bỏ SYN hoặc ACK cuối handshake khiến client phải chờ và gửi lại [C-S34-002]. Ba mức chặn khác nhau nhưng cùng một nguyên tắc: nơi chậm nhất quyết định tốc độ, phần dư bị dồn vào bộ đệm hoặc bị bỏ.

Mức thứ ba dễ bị bỏ qua nhất vì nó không hiện trong log ứng dụng. Khi `accept()` không kịp, accept queue đầy và kernel âm thầm bỏ SYN mới hoặc ACK cuối handshake: client tưởng đã kết nối, hoặc retry với backoff giây, còn server chưa có socket nào để xử lý [C-S34-006]. Điều này cho thấy backpressure không chỉ là đọc ghi chậm mà còn là hàng đợi kết nối đầy trước khi ứng dụng kịp nhìn thấy.

### Thread-per-request tốn bộ nhớ ở đâu?

Mô hình một thread cho mỗi kết nối trả giá trước hết bằng stack. Mỗi thread có stack riêng theo `RLIMIT_STACK`, thường 8 MB mặc định hoặc 2 MB khi unlimited, nên 10.000 kết nối đòi hàng chục GB bộ nhớ ảo; trên máy 32-bit 1 GB với stack 2 MB chỉ còn khoảng 512 thread [C-S34-004]. Con số 512 cho thấy giới hạn đến từ không gian địa chỉ chứ không từ CPU.

Thêm vào đó là chi phí chuyển ngữ cảnh và đồng bộ. Mô hình thread cho code tuần tự dễ viết nhưng tốn bộ nhớ mỗi kết nối và chịu chi phí chuyển ngữ cảnh; event loop tiết kiệm bộ nhớ, scale tốt hơn nhưng phải viết máy trạng thái, dễ mất sự kiện và khó debug hơn [C-S34-010]. Nói cách khác, thread-per-request mua sự đơn giản bằng bộ nhớ và chi phí lập lịch, và hóa đơn tăng theo số kết nối chứ không theo lượng việc thực.

### Vì sao select/poll không đủ và epoll thay đổi điều gì?

Ngay cả khi thread rẻ, vòng chờ sự kiện kiểu cũ vẫn không scale. `select()`/`poll()` phải quét toàn bộ tập file descriptor mỗi lần chờ nên chi phí là O(n) theo số kết nối; epoll giữ interest list trong kernel và chỉ trả về các fd đã sẵn sàng nên chi phí chủ yếu theo số sự kiện thực tế [C-S34-005]. Với 10.000 kết nối phần lớn đang im lặng, khác biệt giữa O(n) và O(số sự kiện) chính là khác biệt giữa quét 10.000 fd mỗi vòng và xử lý vài chục sự kiện.

Đây cũng là nội dung bài toán C10K: phục vụ 10.000 kết nối đồng thời, tên lấy từ bài tổng hợp của Dan Kegel năm 1999, với các mảnh ghép gồm giới hạn file descriptor và thread, accept queue/backlog, non-blocking I/O kèm readiness notification (select, poll, /dev/poll, kqueue, epoll) và async I/O kèm completion notification [C-S34-003]. Điều rút ra: C10K không phải một bug đơn lẻ mà là một chùm giới hạn tầng tầng, mỗi tầng cần một cơ chế khác nhau.

### Event loop xử lý tác vụ blocking ra sao?

Event loop chỉ mạnh khi mọi thao tác đều không chặn. Bất kỳ tác vụ blocking nào, từ đọc đĩa, page fault, DNS tới file I/O, đều chặn toàn bộ loop; giải pháp là offload sang thread pool hoặc worker, như NGINX dùng `thread_pool` để đọc ghi file mà không chặn worker process [C-S34-011]. Hệ quả thiết kế là event loop không loại bỏ thread mà thu gọn số thread về một pool nhỏ cố định.

Cái giá thứ hai là tính đúng đắn của vòng lặp. Với epoll edge-triggered, nếu không đọc ghi tới khi trả `EAGAIN` thì sự kiện tiếp theo sẽ không được báo và kết nối treo; fd phải non-blocking và vòng lặp phải xử lý hết dữ liệu trước khi chờ sự kiện mới [C-S34-014]. Như vậy event loop đổi bộ nhớ lấy trách nhiệm: code phải tự quản lý trạng thái từng kết nối đúng đến từng byte.

### Buffer lớn hay nhỏ: đánh đổi thật nằm ở đâu?

Buffer là con dao hai lưỡi. Buffer lớn tăng throughput trên đường có băng thông × RTT lớn nhưng tốn RAM và tăng latency, tức bufferbloat; buffer nhỏ giảm latency nhưng giới hạn throughput; Linux tự điều chỉnh trong khoảng `tcp_rmem`/`tcp_wmem` nhờ `tcp_moderate_rcvbuf` để cân bằng [C-S34-012]. Không có kích thước đúng phổ quát, chỉ có kích thước đúng cho một phân bố RTT và mức chịu latency cụ thể.

Càng tăng buffer càng dễ tưởng là miễn phí. Linux nhân đôi giá trị `setsockopt` và tính cả overhead, mỗi kết nối giữ buffer theo cấu hình nên nhiều socket nhân buffer lớn sẽ ăn hết RAM; `tcp_mem`/`tcp_moderate_rcvbuf` chỉ điều tiết chứ không biến buffer lớn thành miễn phí [C-S34-016]. Đây là lý do cấu hình buffer phải tính theo số kết nối đồng thời dự kiến chứ không theo một kết nối đơn lẻ.

Vấn đề này vẫn mở ở tầng kiểm soát: Linux thêm `TCP_NOTSENT_LOWAT`, `tcp_notsent_lowat` và `tcp_limit_output_bytes` để giảm byte chờ trong qdisc/device, nhưng vẫn phải đánh đổi với throughput trên đường RTT lớn [C-S34-025]. Nói cách khác, bufferbloat đã có van nhưng chưa có cấu hình tối ưu cho mọi workload.

### Số đo và lịch sử nói gì thêm?

Các số đo định lượng đáng nhớ nhất đều đến từ nguồn T3 nên cần đọc như minh họa. Năm 1999 cdrom.com phục vụ 10.000 client đồng thời qua Gigabit Ethernet; với máy khoảng 1200 USD (1000 MHz, 2 GB RAM, NIC 1 Gbit), 20.000 client chỉ cần khoảng 50 kHz, 100 KB và 50 kbit/s mỗi client [C-S34-007] (chưa xác minh: chỉ một nguồn T3 và số liệu từ 1999). Đo trên NGINX với 100.000 HTTP request ở concurrency 200 cho thấy một accept queue chung có median 30,28 ms, max 72,65 ms, độ lệch 1,58 ms; tách queue bằng `SO_REUSEPORT` hạ median xuống 24,67 ms nhưng max tăng lên 144,55 ms và độ lệch 25,27 ms [C-S34-008] (chưa xác minh: một nguồn T3, đo trên một cấu hình máy). Trace của Evan Jones cho thấy proxy gửi gói 1 byte do `writeInt` không buffer bị delayed ACK của Linux giữ khoảng 40 ms sau mỗi cụm ba gói; bọc `BufferedOutputStream` và bật `TCP_NODELAY` khắc phục được [C-S34-009] (chưa xác minh: một nguồn T3). Điều này cho thấy các con số tuyệt đối có thể lệch nhưng hình dạng đánh đổi thì nhất quán: queue và buffer quyết định latency nhiều hơn CPU.

Lịch sử giải thích vì sao các mảnh ghép xuất hiện không cùng lúc. Năm 1999 bài toán 10.000 kết nối được tổng hợp; Solaris có `/dev/poll` (7/8), FreeBSD có kqueue từ 4.1 (2000), Linux có epoll từ 2.5.44 (2002), Java có NIO từ 2001 [C-S34-017]. Về threading, Linux chuyển từ LinuxThreads sang NPTL (1:1) năm 2003 sau giai đoạn M:N (NGPT, KSE trên FreeBSD); NPTL cho phép rất nhiều thread nhưng stack mặc định vẫn là nút cổ chai bộ nhớ [C-S34-018]. Sau đó hướng kernel-bypass (netmap, DPDK, user-space TCP stack) được nghiên cứu cho C10M, trong khi Linux đưa async I/O vào kernel bằng io_uring từ 5.1 với ring buffer chia sẻ user/kernel [C-S34-019]. Như vậy cùng một bài toán được giải ở ba tầng khác nhau: bớt thread, bớt quét, rồi bớt cả syscall.

So sánh nền tảng cho thấy không có mô hình thắng tuyệt đối. Linux epoll và BSD kqueue là readiness notification (báo khi fd sẵn sàng), còn Windows IOCP là completion notification (báo khi I/O overlapped hoàn tất); IOCP dùng thread pool với concurrency value, tối ưu theo số CPU [C-S34-020]. Chi tiết API cũng khác: kqueue gộp sự kiện cùng filter thành một `struct kevent` và hỗ trợ cả edge lẫn level trigger; epoll có `EPOLLET`/`EPOLLONESHOT`; IOCP nhận completion packet FIFO nhưng đánh thức thread chờ theo LIFO [C-S34-021]. Khác biệt nền tảng còn ở lớp trừu tượng: Windows dùng `closesocket()` thay `close()` và `select()` chỉ nhận socket descriptor, còn Unix coi socket là file descriptor dùng chung `close()`/`read()`/`write()`, nên mã portable phải trừu tượng hóa lớp socket [C-S34-022].

Hai vấn đề mở nối tiếp các quan sát trên. Ranh giới kernel/user cho I/O hiệu năng cao vẫn tranh luận: io_uring mở rộng async vào kernel với ring chia sẻ và SQPOLL, trong khi hướng kernel-bypass/user-space stack cho rằng kernel là nút thắt; chưa có câu trả lời chung cho mọi workload [C-S34-023]. Cân bằng tải giữa các worker `accept()` trên cùng listen socket cũng chưa trọn vẹn: epoll đánh thức LIFO khiến worker bận nhất nhận nhiều nhất, `SO_REUSEPORT` cân bằng hơn nhưng làm xấu phân bố latency, và đề xuất FIFO chưa vào mainline [C-S34-024]. Điều này cho thấy ngay cả khi đã có epoll và io_uring, phần khó vẫn là chính sách chứ không chỉ là cơ chế.

## Cơ chế chi tiết

Socket buffer và flow control gây backpressure thế nào? Kernel giữ receive buffer và send buffer cho mỗi socket [C-S34-001]; khi receive buffer đầy, TCP thu advertised window, khi send buffer đầy, `send()` non-blocking trả `EAGAIN`, và khi backlog đầy, kernel bỏ SYN hoặc ACK khiến client chờ và retry [C-S34-002]. Chuỗi này giải thích vì sao chỗ chậm lan ngược về phía gửi thay vì biến mất.

Thread-per-request tốn bộ nhớ ở đâu? Chủ yếu ở stack từng thread: mặc định 8 MB hoặc 2 MB khi unlimited, nên 10.000 kết nối cần hàng chục GB bộ nhớ ảo và máy 32-bit 1 GB chỉ còn khoảng 512 thread [C-S34-004]. Đó là lý do giới hạn đến sớm hơn nhiều so với giới hạn CPU.

Event loop phải xử lý tác vụ blocking ra sao? Mọi tác vụ blocking đều chặn cả loop, nên phải offload sang thread pool hoặc worker như NGINX `thread_pool` [C-S34-011]; và với edge-triggered, vòng lặp phải đọc ghi tới `EAGAIN` nếu không muốn mất sự kiện và treo kết nối [C-S34-014].

## Bảng so sánh hoặc ma trận

Bảng: So sánh ba mô hình server mạng theo cùng bộ tiêu chí.

| Tiêu chí | Thread-per-request | Event loop + readiness | Async I/O + completion |
|---|---|---|---|
| Bộ nhớ theo kết nối | Stack riêng, mặc định 8 MB [C-S34-004] | Tiết kiệm bộ nhớ hơn thread [C-S34-010] | Ring chia sẻ user/kernel với io_uring [C-S34-019] |
| Chi phí khi nhiều kết nối | Chuyển ngữ cảnh giữa nhiều thread [C-S34-010] | O(số sự kiện) thay vì O(n) fd [C-S34-005] | Completion packet FIFO, đánh thức LIFO [C-S34-021] |
| Độ phức tạp code | Tuần tự, dễ viết [C-S34-010] | Máy trạng thái, dễ mất sự kiện, khó debug [C-S34-010] | Thread pool với concurrency value [C-S34-020] |
| Tác vụ blocking | — | Phải offload sang thread pool/worker [C-S34-011] | Thread pool nhận completion [C-S34-020] |

Đọc bảng theo cột: thread-per-request thắng ở độ đơn giản code [C-S34-010] nhưng thua ở bộ nhớ [C-S34-004]; event loop thắng ở bộ nhớ và chi phí chờ [C-S34-005] nhưng đòi code trạng thái đúng [C-S34-014]; mô hình completion giữ được async lẫn xử lý blocking trong thread pool [C-S34-020] nhưng phụ thuộc nền tảng và khó debug. Tiêu chí quyết định thường là số kết nối đồng thời dự kiến chứ không phải throughput đỉnh.

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là accept queue: backlog nhỏ chỉ chịu được burst ngắn, overflow làm client timeout thay vì bị từ chối rõ ràng, nên phải tăng cả đối số `listen()` và `somaxconn`, đồng thời theo dõi `TcpExtListenOverflows`/`TcpExtListenDrops` bằng `ss` và `nstat` [C-S34-013]. Rủi ro thứ hai nằm trong code event loop: edge-triggered mà không drain tới `EAGAIN` sẽ mất sự kiện và treo kết nối [C-S34-014]; `send()` cũng có thể ghi ít hơn yêu cầu nên phải giữ buffer và gửi tiếp phần còn lại, và nhiều ghi nhỏ cộng Nagle với delayed ACK tạo độ trễ hàng chục ms [C-S34-015] (chưa xác minh: hai nguồn T3). Rủi ro thứ ba là bộ nhớ: tăng buffer mù quáng khiến nhiều socket nhân buffer lớn ăn hết RAM [C-S34-016], còn bufferbloat vẫn là đánh đổi mở với throughput [C-S34-025]. Cuối cùng, các số đo trong chương chủ yếu là T3 nên chỉ nên dùng để minh họa hình dạng vấn đề.

## Điều chỉnh nhận thức

Nhận thức dễ mắc là thread-per-request chậm vì chuyển ngữ cảnh, và epoll là lời giải trọn vẹn. Bằng chứng cho thấy giới hạn đầu tiên là bộ nhớ stack mỗi kết nối [C-S34-004], epoll chỉ giải quyết phần chờ sự kiện chứ không giải quyết tác vụ blocking [C-S34-011] lẫn tính đúng đắn của edge-triggered [C-S34-014], và ngay cả cân bằng tải giữa các worker vẫn là vấn đề mở [C-S34-024]. Điều còn mở là ranh giới kernel/user cho I/O hiệu năng cao [C-S34-023] và cấu hình buffer tối ưu cho từng loại đường truyền [C-S34-025].
