# S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous

## Mục tiêu học
- So sánh được bốn mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm.
- Đối chiếu được readiness (select/poll/epoll) với completion (POSIX AIO, io_uring).
- Nhận diện được busy-wait và chọn được mô hình phù hợp với tải thực tế.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác
Hãy hình dung bạn đặt món ở ba kiểu quán. Quán kiểu blocking: bạn đứng ở quầy đến khi món xong, không làm gì khác được. Quán kiểu non-blocking: nhân viên trả lời ngay là chưa có, bạn phải tự hỏi lại liên tục - nếu hỏi liên tục mà không chờ tín hiệu, bạn đốt thời gian. Quán kiểu signal-driven: nhân viên gọi bạn khi món sẵn sàng. Quán kiểu asynchronous: bạn đặt món rồi đi làm việc khác, khi xong họ mang đến tận bàn kèm kết quả. Điểm khác biệt then chốt giữa hai kiểu sau không phải là ai chờ, mà là ai giữ đồ: với tín hiệu sẵn sàng, bạn vẫn phải tự ra quầy lấy; với completion, món đã được xử lý xong và bàn giao kết quả.

## Cơ chế chi tiết

*Bốn mô hình.* Blocking I/O giữ tiến trình ngủ đến khi xong; non-blocking trả EAGAIN nếu chưa thể nên ứng dụng phải dùng readiness (select/poll/epoll); signal-driven báo SIGIO khi sẵn sàng (O_ASYNC + F_SETOWN/F_SETSIG qua fcntl); asynchronous khởi tạo thao tác và nhận completion sau (POSIX AIO, io_uring) [C-S24-001]. Bốn mô hình này khác nhau ở hai trục: ai chờ thao tác hoàn tất, và thông báo đến dưới dạng sẵn sàng hay hoàn tất. Blocking gộp cả hai vào một lời gọi; non-blocking và signal-driven tách phần chờ ra thành readiness; asynchronous chuyển hẳn phần thực thi cho kernel.

*Readiness so với completion.* Readiness chỉ báo thao tác sẽ không block và ứng dụng vẫn tự gọi read/write; completion báo thao tác đã xong kèm kết quả - io_uring dùng SQE mô tả thao tác, kernel thực thi, đặt CQE (res = kết quả) và io_uring_enter submit/reap [C-S24-002]. Khác biệt này quyết định cả mô hình lập trình lẫn mô hình sở hữu bộ đệm: với readiness, buffer thuộc ứng dụng và chỉ được kernel chạm tới trong lúc syscall chạy; với completion, kernel có thể đọc/ghi buffer sau khi ứng dụng đã submit, nên ứng dụng phải giữ buffer sống đến khi reap CQE.

*Đánh đổi.* Readiness rẻ, dễ hiểu, cho ứng dụng tự quyết định đọc bao nhiêu, nhưng tốn hai syscall mỗi I/O và dễ busy-loop; completion (io_uring) gộp submit và hoàn tất, hỗ trợ batch và zero-copy, nhưng đòi hỏi quản lý vòng đời buffer, SQPOLL và chỉ có trên Linux [C-S24-006]. Cái giá của completion không nằm ở syscall mà ở trách nhiệm: ứng dụng phải theo dõi buffer nào đang bay, khi nào được tái sử dụng, và xử lý kết quả bất đồng bộ ở đâu. Với workload đơn giản, cái giá đó thường lớn hơn phần tiết kiệm.

*Ai sở hữu bộ đệm.* Có thể tóm gọn bốn mô hình bằng câu hỏi bộ đệm: với blocking, non-blocking và signal-driven, kernel chỉ chạm buffer trong lúc syscall đang chạy, nên khi lời gọi trả về ứng dụng biết chắc buffer an toàn để đọc kết quả [C-S24-002]. Với asynchronous, kernel có thể còn đang dùng buffer sau khi submit, nên quyền sở hữu phải được chuyển giao tạm thời và chỉ lấy lại khi completion xuất hiện [C-S24-006]. Đây là lý do các API io_uring tiên tiến đi kèm registered buffer và những quy ước vòng đời rõ ràng [C-S24-010] (chưa xác minh: nguồn chưa đối chiếu độc lập). Nếu bỏ qua khác biệt này, code chạy đúng trên máy nhàn rỗi nhưng hỏng dưới tải - nơi completion đến trễ và buffer bị ghi đè trước khi kernel đọc xong.

*eventfd và signalfd.* eventfd cung cấp fd đếm sự kiện (có thể dùng báo hoàn tất I/O của kernel AIO), và signalfd chuyển signal thành dữ liệu đọc được qua fd - cả hai đều monitor được bằng select/poll/epoll [C-S24-003]. Hai cơ chế này cho phép nhét các sự kiện không phải file vào cùng một event loop: thay vì cài signal handler bất đồng bộ, ứng dụng đọc một fd. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các thế hệ async.* POSIX AIO trong glibc được cài đặt ở user space bằng thread pool nên đắt và scale kém; io_uring là cơ chế kernel bất đồng bộ thật sự với SQ/CQ chia sẻ; kernel AIO hẹp hơn và chưa thay thế được POSIX AIO [C-S24-009]. Hệ quả thực hành là tên API không nói lên chi phí thật: một lời gọi trông như async có thể ẩn bên trong một thread pool. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* I/O tiến hóa từ blocking read/write, qua readiness multiplexing select rồi poll rồi epoll, song song là signal-driven (SIGIO), POSIX AIO, kernel AIO (io_submit) và io_uring với ring buffer chia sẻ [C-S24-008]. Dòng tiến hóa này cho thấy một xu hướng rõ: chuyển dần trách nhiệm thực thi từ ứng dụng sang kernel, và giảm số syscall trên mỗi thao tác. Nhận định lịch sử này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Busy-wait.* Lỗi phổ biến là quay vòng read/write trên fd non-blocking khi chưa chờ readiness, đốt CPU; đúng ra phải chờ POLLIN/POLLOUT hoặc dùng completion. Với epoll edge-triggered, phải đọc cho đến EAGAIN nếu không sẽ mất sự kiện [C-S24-007]. Hai lỗi này ngược nhau nhưng cùng gốc: không tôn trọng hợp đồng của cơ chế đang dùng - một bên là chờ đúng tín hiệu, một bên là đọc đúng đến hết. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Readiness trên fd không phải socket.* PSI cho phép đăng ký trigger trên /proc/pressure/* rồi chờ bằng select/poll/epoll - ví dụ thực tế của readiness notification trên fd không phải socket [C-S24-005]. Điều này nhắc rằng mô hình readiness không gắn với mạng: bất kỳ fd nào biểu diễn được trạng thái sẵn sàng đều tham gia event loop được. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* io_uring vẫn mở về bảo mật - có thể bị vô hiệu/giới hạn qua /proc/sys/kernel/io_uring_disabled - và portability vì là Linux-specific; việc quản lý bộ nhớ pinned (registered buffers) cũng là chủ đề đang phát triển [C-S24-010]. Cả ba điểm đều ảnh hưởng đến quyết định dùng io_uring trong sản phẩm: bề mặt tấn công của kernel, khóa nhà cung cấp hệ điều hành, và chi phí quản lý bộ nhớ. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Ví dụ

Cùng một tác vụ đọc socket, hai luồng thực thi khác nhau:

*Cách A - readiness.*
1. Đặt fd ở chế độ O_NONBLOCK [C-S24-001].
2. poll(POLLIN) và ngủ cho đến khi có sự kiện.
3. read(); nếu trả EAGAIN, quay lại bước 2 thay vì quay vòng [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
4. Xử lý dữ liệu trong buffer của ứng dụng.

*Cách B - completion với io_uring.*
1. Chuẩn bị SQE IORING_OP_READ trỏ tới buffer.
2. io_uring_enter để submit [C-S24-002].
3. Nếu dữ liệu chưa sẵn sàng, kernel có thể arm poll nội bộ (IORING_FEAT_FAST_POLL) thay vì trả EAGAIN cho ứng dụng [C-S24-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
4. Chờ CQE; đọc res để biết số byte thực sự đọc được [C-S24-002].
5. Chỉ khi reap xong mới được tái sử dụng buffer.

Khác biệt cốt lõi nằm ở bước 3-4: cách A trả quyền quyết định cho ứng dụng sau mỗi sự kiện, cách B để kernel hoàn tất thao tác và chỉ báo kết quả cuối. Bảng dưới tóm tắt bốn mô hình theo các trục liên quan:

| Mô hình | Ai chờ thao tác | Thông báo | Bộ đệm thuộc về |
|---|---|---|---|
| Blocking | kernel, trong lúc gọi | không cần | ứng dụng, không bị chạm sau khi trả về [C-S24-001] |
| Non-blocking + readiness | ứng dụng, qua select/poll/epoll | sẵn sàng | ứng dụng, kernel chỉ chạm trong syscall [C-S24-002] |
| Signal-driven | ứng dụng, qua SIGIO | sẵn sàng | ứng dụng [C-S24-001] |
| Asynchronous | kernel | hoàn tất | ứng dụng phải giữ sống đến khi nhận completion [C-S24-006] |

Ví dụ này dựa một phần vào các nhận định chưa xác minh về fast poll và lịch sử mô hình [C-S24-004] - nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 3 - gộp sự kiện không phải file vào cùng event loop: thay vì cài signal handler bất đồng bộ, tiến trình đọc signalfd như một fd thông thường, và một producer đánh thức consumer qua eventfd; cả hai fd đều đăng ký được vào epoll cùng với socket [C-S24-003]. Kết quả là vòng lặp chính chỉ còn một điểm chờ duy nhất, nên thứ tự xử lý sự kiện trở nên rõ ràng và dễ tái hiện hơn. Ví dụ này dựa trên các cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Quay vòng read/write trên fd non-blocking thay vì chờ POLLIN/POLLOUT: đốt CPU mà không tăng thông lượng [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Với epoll edge-triggered, đọc một lần rồi bỏ: phải đọc đến EAGAIN nếu không sự kiện tiếp theo sẽ mất [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Tái sử dụng buffer ngay sau khi submit io_uring: buffer phải sống đến khi reap CQE [C-S24-002] [C-S24-006].
- Coi POSIX AIO là bất đồng bộ thật: trong glibc nó dựa trên thread pool ở user space [C-S24-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Chọn completion cho mọi thứ: với workload nhỏ, quản lý vòng đời buffer và SQPOLL có thể đắt hơn hai syscall của readiness [C-S24-006].
- Trộn signal handler bất đồng bộ với event loop thay vì dùng signalfd: signalfd biến signal thành dữ liệu đọc được nên tránh được code handler khó kiểm soát [C-S24-003] (chưa xác minh: nguồn chưa đối chiếu độc lập).

## Tự kiểm tra
1. Nhớ lại: Bốn mô hình I/O khác nhau ở điểm nào theo thông báo sẵn sàng hay hoàn tất? (xem mục Bốn mô hình)
2. Vận dụng: Bạn đọc một socket bằng O_NONBLOCK - bước nào phải có trước read để tránh busy-wait? (xem mục Busy-wait)
3. Nhớ lại / Vận dụng: Vì sao buffer trong io_uring phải sống lâu hơn buffer trong mô hình readiness? (xem mục Readiness so với completion)
4. Vận dụng: Khi nào bạn vẫn chọn readiness dù io_uring hỗ trợ batch và zero-copy? (xem mục Đánh đổi)
5. Nhớ lại: Hai fd nào giúp đưa event và signal vào chung một event loop? (xem mục eventfd và signalfd)

## Đọc thêm
- io_uring(7) — https://man7.org/linux/man-pages/man7/io_uring.7.html
- aio(7) — https://man7.org/linux/man-pages/man7/aio.7.html
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html
