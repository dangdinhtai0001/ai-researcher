# S31 — io_uring, AIO và zero-copy

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S30 đã chỉ ra **epoll** giữ interest list trong kernel nên chi phí chờ tỉ lệ với số sự kiện thay vì số descriptor. Nhưng readiness chỉ trả lời fd đã sẵn sàng; ứng dụng vẫn phải tự phát sinh read/write cho từng thao tác [C-S31-006]. Khi thời gian phục vụ của thiết bị lưu trữ tốc độ cao rất ngắn, chính chi phí system call và context switch mỗi I/O trở thành phần đáng kể của tổng chi phí [C-S31-007]. Nhánh này tiếp nối câu hỏi đó: completion-based I/O của **io_uring** và **zero-copy** loại bỏ những chi phí nào, bằng cơ chế gì, và cái giá nào vẫn còn?

## Câu hỏi của nhánh

Vì sao readiness-based I/O vẫn chưa đủ cho thiết bị lưu trữ tốc độ cao, và completion-based I/O cùng zero-copy lấy lại hiệu năng bằng cách bỏ đi chính xác những chi phí nào?

## Cơ chế chi tiết

Readiness khác completion ở đâu? Với readiness, kernel chỉ báo fd sẵn sàng và ứng dụng vẫn tự phát sinh read/write syscall cho mỗi thao tác; với completion, ứng dụng đẩy request vào hàng đợi gửi và nhận kết quả qua hàng đợi hoàn tất, gộp nhiều thao tác vào một lần gọi [C-S31-006]. Khác biệt này có ý nghĩa vì thời gian phục vụ của thiết bị rất ngắn, nên chi phí system call và context switch mỗi I/O thành phần đáng kể; io_uring bù lại bằng batching nhiều request trong một syscall và có thể bỏ hẳn syscall với SQPOLL [C-S31-007]. Nói cách khác, readiness tối ưu thời gian chờ còn completion tối ưu chi phí phát sinh thao tác.

SQ và CQ của io_uring hoạt động thế nào? **io_uring** là API async I/O của Linux dựa trên hai ring buffer chia sẻ giữa user space và kernel: submission queue chứa các SQE do ứng dụng đẩy vào tail, completion queue chứa các CQE do kernel đẩy vào tail; kernel đọc SQE ở head của SQ còn ứng dụng đọc CQE ở head của CQ [C-S31-001]. Vì hai phía chỉ trao đổi head/tail trên vùng nhớ chung, ứng dụng gửi được một hoặc nhiều request bất đồng bộ mà không block process gọi, và mỗi SQE tương đương một system call lẽ ra phải gọi trực tiếp [C-S31-002]. Ring được tạo bằng io_uring_setup() trả fd rồi mmap các vùng; khái niệm con gồm SQE/CQE, SQPOLL cho kernel thread poll SQ, IOPOLL cho busy-wait completion, cùng fixed/registered buffers và files [C-S31-005].

sendfile và splice tiết kiệm những lần sao chép nào? Zero-copy trong I/O là kỹ thuật tránh copy dữ liệu thừa: splice() chuyển dữ liệu giữa hai file descriptor mà không copy giữa kernel address space và user address space, còn sendfile() copy trong kernel nên hiệu quả hơn tổ hợp read+write [C-S31-004]. Đọc kỹ định nghĩa đó: sendfile vẫn copy, nhưng copy trong kernel thay vì đưa dữ liệu sang user space rồi quay lại, còn splice loại bỏ hẳn lần copy qua ranh giới hai không gian địa chỉ [C-S31-004]. Tuy nhiên tiết kiệm copy đi kèm ràng buộc ngữ nghĩa: sendfile yêu cầu in_fd hỗ trợ mmap-like nên không nhận socket làm nguồn, dữ liệu gửi qua out_fd zero-copy không được sửa đến khi reader tiêu thụ, và splice cần ít nhất một fd là pipe [C-S31-014].

## Phân tích chi tiết

### Readiness tối ưu việc chờ, completion tối ưu việc phát sinh thao tác

**epoll** đã trả lời câu hỏi fd nào cần được phục vụ bằng interest list trong kernel, nhưng sau khi biết fd sẵn sàng, chương trình vẫn phải gọi read/write cho từng thao tác [C-S31-006]. **io_uring** đảo ngược trách nhiệm: ứng dụng mô tả request trước, kernel thực thi rồi báo hoàn tất, nên một lần vào kernel phục vụ được nhiều thao tác [C-S31-006]. Điều này cho thấy hai mô hình tối ưu hai loại chi phí khác nhau: chi phí quan sát trạng thái và chi phí phát sinh thao tác.

Cái giá của completion nằm ở cách nó dùng CPU và ở ràng buộc thiết bị. SQPOLL loại bỏ io_uring_enter vì kernel thread poll SQ thay ứng dụng, nhưng đổi lại tiêu CPU cho thread này và không phải lúc nào cũng nhanh hơn, nên phải đánh giá theo từng ứng dụng [C-S31-012]. IOPOLL busy-wait cho completion để giảm latency nhưng tốn CPU hơn interrupt-driven I/O, và chỉ dùng được với fd mở O_DIRECT trên thiết bị hỗ trợ polling [C-S31-013]. Nói cách khác, mỗi lần bỏ một syscall là đổi lấy CPU hoặc một ràng buộc về loại I/O; câu hỏi thực tế là workload có đủ thao tác mỗi lần vào kernel để hoàn lại chi phí đó.

### Hai ring gộp nhiều thao tác vào một syscall, và mức gộp tăng theo tải

Con số minh họa rõ nhất phần lý thuyết. Trong trace strace của một echo server io_uring xử lý 1.000 client request, submit từng thao tác tốn 4.001 lần io_uring_enter(); khi gộp submission và drain completion queue chỉ còn 79 lần gọi cho cùng khối lượng, tức hơn 60 I/O op mỗi syscall [C-S31-010]. Con số này chưa xác minh vì chỉ dựa trên một bài blog T3. Điều này cho thấy chi phí chủ yếu nằm ở số lần vượt ranh giới user/kernel: giảm số lần gọi là giảm trực tiếp chi phí.

Khi tải tăng, tỉ lệ gộp còn tốt hơn. Trong cùng thí nghiệm, khi server bận hơn, 5.000 thao tác socket I/O hoàn thành chỉ với 23 lần io_uring_enter() [C-S31-011] (chưa xác minh vì một nguồn T3). Lợi ích batching vì thế tăng theo tải: càng nhiều thao tác đến trong lúc ring bận, càng nhiều thao tác được gộp mỗi lần vào kernel.

Benchmark IPC cho thấy batching không thắng mọi trường hợp. Trên VM 32 vCPU (3/2026), với message 64 B, unicast io_uring tốn 632 ns/msg so với pipe 212 ns và shm+eventfd 222 ns; nhưng khi broadcast tới 16 receiver, io_uring còn 5.674 ns/msg so với pipe 28.550 ns [C-S31-009]. Các số này chưa xác minh vì mới một nguồn T3. Điều này cho thấy lợi ích của ring tỉ lệ với số thao tác gộp được trên mỗi lần gọi: message unicast không có gì để gộp nên overhead lộ ra, còn broadcast tới 16 receiver thì io_uring vượt pipe. Nếu đổi sang một producer một consumer với message nhỏ, kết luận có thể đảo và pipe rẻ hơn.

### Ba đường AIO trên Linux: cùng chữ async nhưng khác bản chất

AIO trên Unix/Linux gồm POSIX AIO (aio_read, aio_write, lio_listio, aio_error, aio_return...) và Linux native AIO (io_setup, io_submit, io_getevents, io_cancel); trên Linux phần POSIX do glibc cài trong user space bằng thread [C-S31-003]. Vì vậy async ở POSIX AIO phần lớn là thread chạy nền chứ không phải kernel thực thi bất đồng bộ: glibc dùng nhiều thread user-space nên đắt và scale kém, và khi cần nhiều I/O song song nên chọn kernel AIO hoặc io_uring [C-S31-016]. Linux do đó có ba đường chồng nhau: POSIX AIO, native AIO qua io_submit, và io_uring ring-based completion; io_uring là Linux-specific [C-S31-028].

Lịch sử giải thích vì sao ba đường cùng tồn tại. Native AIO có từ vòng phát triển 2.5, POSIX AIO của glibc có từ 2.1 (chuẩn POSIX.1-2001), và sau nhiều năm kernel AIO vẫn chưa đủ trưởng thành để thay thế hoàn toàn POSIX AIO [C-S31-022]. Việc hoàn thiện POSIX AIO trên cơ chế kernel AIO vì thế vẫn chưa được giải quyết: man page ghi kernel AIO chưa trưởng thành để thay thế hoàn toàn glibc implementation [C-S31-031]. Đánh giá AIO cũ cũng không chỉ là tốc độ: interface này được đánh giá khó dùng, kém hiệu quả và hỗ trợ không đồng đều giữa các loại I/O, còn io_uring hỗ trợ async buffered I/O mà không cần context switch khi dữ liệu đã nằm trong page cache [C-S31-008] (chưa xác minh vì một nguồn T3).

### Cùng chữ async, ba hệ điều hành chọn ba kiến trúc

Trên Windows, overlapped I/O + I/O completion port đặt completion packet xếp FIFO vào port, số thread chạy đồng thời giới hạn bởi concurrency value; IOCP gắn với process tạo ra nó và không chia sẻ giữa process, chỉ handle được chia sẻ giữa thread cùng process [C-S31-026]. Hướng dẫn của Microsoft: IOCP hợp server hàng trăm đến hàng nghìn kết nối, vài chục async op nên dùng thread pool I/O, single-stream thì overlapped I/O + event đơn giản hơn [C-S31-015]. FreeBSD đi đường khác: AIO là syscall-based (aio_read, aio_write, lio_listio, aio_error, aio_return) và dùng pool tiến trình daemon trong kernel cho hầu hết request; raw disk đi thẳng xuống disk layer sau khi wire user pages, thông báo hoàn thành qua signal hoặc kqueue [C-S31-027]. Lịch sử của nó cũng dài: FreeBSD AIO có từ 3.0 dưới dạng kernel option, thành module từ 5.0 và tích hợp mọi kernel từ 11.0 [C-S31-025]. Cùng một bài toán completion, Windows đặt trọng tâm ở port và concurrency, FreeBSD ở pool daemon, còn Linux có ba đường chồng nhau [C-S31-028].

### Zero-copy dời chi phí từ copy sang ràng buộc vòng đời buffer

Zero-copy không miễn phí; nó đổi một loại chi phí lấy một loại trách nhiệm. sendfile/splice tiết kiệm copy nhưng ràng buộc ngữ nghĩa: sendfile yêu cầu in_fd hỗ trợ mmap-like (không thể là socket), dữ liệu qua out_fd zero-copy không được sửa đến khi reader tiêu thụ, splice cần ít nhất một fd là pipe [C-S31-014]. Hai lỗi kinh điển đi kèm: sendfile có thể chuyển ít hơn count byte nên caller phải retry phần còn lại, và out_fd có O_APPEND bị từ chối với EINVAL [C-S31-021]; SPLICE_F_NONBLOCK chỉ làm thao tác trên pipe non-blocking, splice vẫn có thể block trên fd nguồn/đích nếu chúng chưa đặt O_NONBLOCK [C-S31-020].

Với io_uring, ràng buộc chuyển vào vòng đời buffer. Có thể tái dùng SQE sau khi io_uring_enter trả về vì kernel giữ bản sao riêng nếu cần, nhưng buffer SQE trỏ tới phải còn hiệu lực đến khi operation hoàn thành; với SQPOLL là đến completion [C-S31-017]. Với IORING_OP_SEND_ZC còn chặt hơn: buffer không được sửa cho đến khi CQE thông báo (IORING_CQE_F_NOTIF) được post, và request lỗi vẫn có thể sinh notification nên phải kiểm tra IORING_CQE_F_MORE thay vì tin vào res [C-S31-019]. Điều này cho thấy zero-copy dời chi phí từ copy sang quản lý vòng đời: không theo dõi buffer tới completion cuối thì ứng dụng ghi đè dữ liệu kernel hoặc thiết bị vẫn đang đọc.

Thứ tự completion là phần dễ sai tiếp theo. Không được giả định completion theo thứ tự submission: phải dùng user_data để ghép CQE với request; fsync và write có thể chạy song song nên fsync có thể xong trước write, và trên TCP stream không nên có nhiều send/receive outstanding nếu không dùng IOSQE_IO_LINK [C-S31-018]. Giả định CQE đến đúng thứ tự đã submit sẽ gán kết quả request này cho request khác; vì vậy user_data là một phần hợp đồng của API.

### Một API vẫn đang mở rộng

Zero-copy truyền thống được ghép dần qua các phiên bản: sendfile có từ Linux 2.2, splice từ Linux 2.6.17; sendfile ban đầu chỉ gửi tới socket rồi mở rộng cho mọi out_fd từ 2.6.33 [C-S31-023]. io_uring tiếp tục quỹ đạo đó: đề xuất đầu 2019, lên mainline từ Linux 5.1 (5/2019) như ring-buffer interface rồi mở rộng liên tục; BPF trong event loop được chấp nhận cho 7.1 (2026) sau nhiều năm phát triển [C-S31-024] (các mốc này chưa xác minh vì dựa trên một nguồn T3).

io_uring zero-copy Rx hiện vẫn phải cấu hình NIC thủ công (header/data split, flow steering, RSS) và chunk size bị giới hạn bởi hardware/kernel support, nên khả dụng và hạ tầng zero-copy vẫn là vấn đề mở [C-S31-029]. BPF trong io_uring mở câu hỏi ranh giới kernel/user: logic phức tạp có thể chuyển vào BPF trong kernel nhưng khó viết và debug hơn user space, cần giao tiếp ad-hoc giữa hai phía, và về lý thuyết chương trình có thể không bao giờ trả về user space [C-S31-030] (chưa xác minh vì một nguồn T3). API cũng vẫn mở rộng primitive mới như IPC channel với shared-memory ring, multicast/broadcast, cho thấy thiết kế vẫn là chủ đề tranh luận [C-S31-032] (chưa xác minh vì một nguồn T3).

## Bảng so sánh hoặc ma trận

Bảng: Ba cách đặt chi phí I/O — readiness, completion và zero-copy

| Tiêu chí | Readiness (epoll) | Completion (io_uring) | Zero-copy (sendfile/splice) |
|---|---|---|---|
| Ai phát sinh thao tác | Ứng dụng, sau khi kernel báo fd sẵn sàng [C-S31-006] | Ứng dụng mô tả SQE, kernel thực thi [C-S31-001] | Kernel chuyển dữ liệu giữa hai fd, không qua user space [C-S31-004] |
| Chi phí chính | Một syscall cho mỗi thao tác [C-S31-006] | Syscall gộp theo batch; có thể bỏ với SQPOLL [C-S31-007] | Không copy qua ranh giới kernel/user [C-S31-004] |
| Khi nào thắng | Nhiều fd, ít dữ liệu mỗi sự kiện | Nhiều I/O outstanding trên thiết bị nhanh [C-S31-007] | Dữ liệu lớn, chuyển tiếp không cần xử lý trong user space [C-S31-004] |
| Ràng buộc | Phải tự quản lý trạng thái I/O | Buffer phải sống đến completion [C-S31-017] | sendfile cần in_fd mmap-like; splice cần pipe [C-S31-014] |

Ba cột không thay thế nhau mà xếp lớp: readiness quyết định khi nào gọi, completion quyết định gộp bao nhiêu vào một lần gọi, zero-copy quyết định dữ liệu có đi qua user space hay không [C-S31-006] [C-S31-004]. Tiêu chí quyết định là kích thước dữ liệu và số thao tác outstanding: ít dữ liệu, một thao tác thì readiness đơn giản nhất; thiết bị nhanh, nhiều thao tác thì completion thắng; dữ liệu lớn chuyển tiếp thì zero-copy mới có ý nghĩa [C-S31-007] [C-S31-014].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế nhất không phải tốc độ ring mà là kỷ luật vòng đời buffer: kernel có thể còn đọc/ghi buffer sau khi io_uring_enter trả về, nên tái dùng buffer sớm gây hỏng dữ liệu âm thầm, và với SQPOLL mốc an toàn là completion chứ không phải lúc enter trả về [C-S31-017]. Rủi ro thứ hai là giả định sai về thứ tự: CQE không theo thứ tự submission, fsync và write chạy song song, TCP stream cần IOSQE_IO_LINK nếu muốn nhiều thao tác outstanding, nên ghép kết quả mà không dùng user_data là nguồn lỗi khó tái hiện [C-S31-018]. Rủi ro thứ ba là diễn giải số đo quá mạnh: các con số batching và IPC hiện dựa trên một nguồn T3 nên chưa xác minh, cần đo lại trước khi thiết kế theo chúng [C-S31-010] [C-S31-009]. Cuối cùng, zero-copy Rx vẫn cần cấu hình NIC thủ công và bị giới hạn bởi hardware/kernel support, nên lợi ích trên đường nhận chưa phải thứ bật lên là có [C-S31-029].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ nên sửa. Thứ nhất, async không đồng nghĩa nhanh hơn: POSIX AIO trên glibc là nhiều thread user-space đắt và scale kém [C-S31-016], còn io_uring có những cấu hình SQPOLL/IOPOLL đổi CPU lấy syscall hoặc latency [C-S31-012] [C-S31-013]. Thứ hai, zero-copy không phải miễn phí: nó dời chi phí từ copy sang ràng buộc ngữ nghĩa và vòng đời buffer [C-S31-014] [C-S31-017]. Thứ ba, thứ tự completion không phải thứ tự submission, nên user_data và IOSQE_IO_LINK thay cho giả định [C-S31-018]. Câu hỏi còn mở: completion-based I/O có thay hoàn toàn readiness trong server mạng, hay hai mô hình phân vai theo loại thao tác?
