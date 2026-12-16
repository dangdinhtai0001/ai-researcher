# S29 — Blocking vs non-blocking I/O

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S28 khép lại ở guard page: stack của thread là vùng nhớ hữu hạn, và mỗi thread thêm vào đều ăn vào đó. Câu hỏi kế tiếp là thread làm gì trong khoảng thời gian nó không chạy: khi chương trình gọi `read()` mà dữ liệu chưa tới, ai giữ trạng thái chờ và ai trả giá cho thời gian đó? Nhánh này tách câu hỏi thành ba lớp: ngữ nghĩa của **Blocking I/O** mặc định [C-S29-001], hợp đồng thay đổi khi bật **Non-blocking I/O** [C-S29-002], và cách ứng dụng phải xử lý tín hiệu **EAGAIN** [C-S29-006].

## Câu hỏi của nhánh

Điều gì xảy ra với thread gọi `read()` khi dữ liệu chưa sẵn sàng, và khi chuyển sang non-blocking thì trách nhiệm quản lý trạng thái chờ chuyển từ kernel sang ứng dụng theo nghĩa nào?

## Phân tích chi tiết

### Thread gọi read() ngủ trong kernel thay vì quay vòng chờ

Mặc định trên Unix, `read()`, `write()` hay `connect()` là **Blocking I/O**: nếu thao tác chưa thể hoàn tất, thread gọi không nhận về lỗi mà bị đưa vào trạng thái ngủ cho tới khi có dữ liệu, thao tác xong hoặc lỗi [C-S29-001]. Bề ngoài đây là một lời gọi hàm bình thường, nhưng bên trong nó là một thương lượng với scheduler: thread rời CPU và chỉ chạy lại khi điều kiện nó chờ đã đổi.

Pipe là ví dụ sạch nhất vì cả hai đầu đều là bộ đệm hữu hạn. `read()` trên pipe rỗng, hoặc socket chưa có dữ liệu, block cho tới khi có dữ liệu hoặc đầu ghi đóng lại; ở chiều ngược, `write()` trên pipe đầy block cho tới khi có chỗ trống [C-S29-004]. Cùng một cơ chế chờ xuất hiện ở hai lý do khác nhau - chờ dữ liệu đến và chờ chỗ để ghi - nên blocking không gắn với riêng thao tác đọc.

Vì thread bị deschedule chứ không quay vòng, blocking không đốt CPU khi chờ [C-S29-010]. Đó là lý do blocking đơn giản và dễ đúng: lập trình viên viết code tuần tự, còn kernel lo việc treo và đánh thức. Nhưng cái giá không mất đi, nó chỉ được chuyển: mỗi thao tác đồng thời cần một thread, kèm stack và context switch riêng [C-S29-010]. Vậy chi phí đó chỉ đáng khi số thao tác đồng thời nhỏ - và điều gì xảy ra khi ta muốn một thread theo nhiều kết nối?

### O_NONBLOCK đổi hợp đồng của syscall từ chờ sang trả ngay

`O_NONBLOCK` - bật qua `open()` hoặc `fcntl(F_SETFL)` - đổi hợp đồng đó: **Non-blocking I/O** khiến syscall trả về ngay, và nếu thao tác sẽ phải chờ thì nó trả `-1` với `errno` là `EAGAIN`/`EWOULDBLOCK` thay vì treo thread [C-S29-002]. Hợp đồng mới không làm phần cứng nhanh hơn; nó chỉ đổi người quyết định phải làm gì khi dữ liệu chưa tới: kernel trả quyền điều khiển lại cho ứng dụng thay vì tự treo thread.

Hệ quả trực tiếp là `read()` trên một fd non-blocking không sẵn sàng trả `-1`/`EAGAIN`; trên Linux, `EAGAIN` và `EWOULDBLOCK` là cùng một giá trị, nhưng ứng dụng portable vẫn phải kiểm cả hai [C-S29-005]. Đây là kiểu khác biệt dễ bỏ sót: code chạy đúng trên Linux có thể sai trên hệ khác chỉ vì so sánh đúng một hằng.

Non-blocking cũng không phải là bất đồng bộ, và đây là chỗ hay nhầm: `O_NONBLOCK` chỉ đổi hợp đồng tức thời của từng syscall, nó không theo dõi hay hoàn tất thao tác thay ứng dụng; mô hình completion như overlapped I/O hay io_uring (xem chương S31) mới làm việc đó [C-S29-003]. Với non-blocking thuần, ứng dụng gọi lại, kiểm tra, thử lại - trạng thái chờ vẫn thuộc ứng dụng, chỉ là nó không còn bị treo ở trong kernel.

Một giới hạn nữa giải thích vì sao non-blocking không đủ cho mọi nguồn I/O: trên Linux, `O_NONBLOCK` không có tác dụng với regular file và block device, nên đọc đĩa vẫn có thể block dù fd đã đặt non-blocking [C-S29-016]. Lý do nằm ở mô hình readiness: regular file luôn được coi là ready, nên epoll (xem chương S30) cũng không hữu ích cho file I/O; chính khoảng trống này thúc đẩy AIO và io_uring [C-S29-026]. Như vậy `O_NONBLOCK` là công cụ đúng cho socket và pipe, không phải vé thông hành cho mọi thao tác I/O.

### EAGAIN là lời hẹn thử lại, không phải lỗi để đóng kết nối

`EAGAIN` nghĩa là thao tác chưa tiến triển vì điều kiện chưa thỏa, không phải lỗi kết thúc [C-S29-006]. Phân biệt này quan trọng vì cùng một giá trị `-1` mang hai nghĩa rất khác: lỗi thật đòi đóng tài nguyên, còn `EAGAIN` đòi thử lại sau khi điều kiện đổi. Với edge-triggered, quy tắc là đọc/ghi đến `EAGAIN` mới dừng, vì đó là dấu hiệu duy nhất cho biết đã lấy hết dữ liệu hiện có [C-S29-006].

Sai lầm phổ biến là coi `EAGAIN`/`EWOULDBLOCK` là lỗi thật rồi đóng kết nối đang khỏe; chúng chỉ báo chưa sẵn sàng và nên thử lại khi điều kiện có thể đã đổi [C-S29-013]. Một biến thể tinh vi hơn là lẫn `read() == 0` với `-1`/`EAGAIN`: số 0 là EOF, peer đã đóng, còn `-1`/`EAGAIN` là tạm thời chưa có dữ liệu; xử lý sai gây đóng kết nối sớm hoặc giữ kết nối đã chết [C-S29-015].

Ví dụ trong `epoll(7)` cho thấy hậu quả cụ thể của việc bỏ quy tắc drain. Với `EPOLLET`, giả sử ghi 2 kB vào pipe, reader đọc 1 kB rồi gọi `epoll_wait` lần nữa: lời gọi có thể treo dù còn 1 kB trong buffer, vì edge-triggered chỉ báo khi trạng thái đổi [C-S29-007]. Điều này cho thấy sự kiện không phải là còn dữ liệu mà là vừa có thay đổi; nếu đổi reader sang đọc đến `EAGAIN` trước khi chờ thì 1 kB còn lại được xử lý ngay và không có lần chờ mù nào. Cùng cơ chế đó là lý do epoll edge-triggered yêu cầu fd non-blocking: với fd blocking, lần đọc cuối cùng sẽ treo thay vì trả `EAGAIN`, và ứng dụng không bao giờ quay lại vòng chờ [C-S29-014].

### Ai giữ trạng thái chờ: mỗi kết nối một thread hay một vòng lặp readiness?

Quay lại câu hỏi chi phí ở phần đầu: blocking cần một thread cho mỗi thao tác đồng thời, nên nó tốn stack và context switch, đổi lại code đơn giản và không đốt CPU khi chờ; nó hợp với số kết nối nhỏ [C-S29-010]. Non-blocking kết hợp readiness multiplexing (`select`/`poll`/`epoll`/`kqueue`, xem chương S30) cho một thread theo dõi nhiều fd, nhưng đẩy việc quản lý trạng thái, buffer và retry sang ứng dụng, đổi lại mở rộng tốt khi số kết nối lớn [C-S29-011]. Hai mô hình vì thế không hơn kém nhau tuyệt đối: chúng đặt trạng thái chờ ở hai nơi khác nhau.

Lịch sử của các API này phản ánh đúng áp lực đó. `select()` xuất phát từ 4.2BSD, được POSIX chuẩn hóa, nhưng giới hạn bởi `FD_SETSIZE` và phải quét toàn bộ tập fd mỗi lần gọi [C-S29-017]. epoll được hợp nhất vào Linux 2.5.44 (glibc 2.3.2) từ hướng `/dev/epoll` của Davide Libenzi, với interest list trong kernel để chi phí gắn với sự kiện thay vì quét mọi fd [C-S29-019]; trên BSD, kqueue do Jonathan Lemon phát triển từ FreeBSD 4.1, tổng quát hóa event notification qua filter cho readiness, signal và AIO completion [C-S29-018]. Điểm chung: mọi hướng đều dời việc "chờ cái gì" vào một danh sách do kernel quản lý.

Áp lực định lượng đằng sau các API đó là bài toán C10K. Ghi chép thường được dẫn nói rằng năm 1999 cdrom.com đã phục vụ 10000 client đồng thời qua Gigabit Ethernet; với mô hình một thread mỗi client và stack mặc định 2 MB, máy 32-bit có 1 GB virtual memory chỉ chịu khoảng 512 thread [C-S29-008]. Con số 512 này chưa xác minh: nó đến từ hai nguồn T3 tổng hợp (kegel.com, eklitzke.org), chưa được đối chiếu với tài liệu gốc, nên chỉ nên dùng để minh họa bậc độ lớn chứ không làm trích dẫn chính xác.

Hai hệ điều hành lớn diễn đạt cùng ý tưởng bằng hai ngôn ngữ khác nhau. POSIX diễn đạt non-blocking bằng cờ trạng thái `O_NONBLOCK` trên fd và `errno = EAGAIN`, còn Windows diễn đạt bất đồng bộ bằng handle mở với `FILE_FLAG_OVERLAPPED` và struct `OVERLAPPED` [C-S29-024]. Trên Windows, I/O mặc định là synchronous; overlapped I/O khi chưa xong trả `FALSE` + `ERROR_IO_PENDING` và hoàn tất qua event, completion routine hoặc I/O completion port [C-S29-022]. Trong khi đó BSD có `kqueue`/`kevent`, Linux có select/poll/epoll cho readiness và io_uring (xem chương S31) cho completion, còn POSIX chỉ chuẩn hóa `O_NONBLOCK` + `EAGAIN` cho read/write [C-S29-023]. Cùng một bài toán, ba bộ từ vựng.

Đối chiếu lại hai mô hình, lựa chọn thực dụng khá rõ: ít kết nối thì thread blocking là đơn giản nhất; hàng nghìn kết nối thì epoll/kqueue; cần batching hoặc completion-based, đặc biệt với file I/O, thì io_uring [C-S29-012]. Tiêu chí quyết định không phải "cái nào nhanh hơn" mà là trạng thái chờ nên nằm ở đâu: trong kernel (thread ngủ), trong ứng dụng (retry trên fd non-blocking), hay trong ring buffer chia sẻ (completion).

### Từ readiness sang completion: khi syscall thứ hai trở thành chi phí

Ngay cả khi đã có epoll, mô hình readiness vẫn còn một khoản chi phí cấu trúc: sự kiện chỉ báo fd sẵn sàng, ứng dụng vẫn phải gọi syscall thứ hai để thực sự truyền dữ liệu, và mỗi vòng như vậy tốn context switch [C-S29-025]. Vì thế io_uring (xem chương S31) - API async dùng ring buffer SQ/CQ chia sẻ giữa user và kernel, gom nhiều request vào một syscall, hỗ trợ zero-copy (xem chương S31) - chuyển từ readiness sang completion-based và hợp nhất file lẫn network I/O [C-S29-021]. Đây là bước tiến về ngữ nghĩa: kernel báo đã xong thay vì sẵn sàng để bạn tự làm.

Các con số từ Red Hat cho thấy khoản tiết kiệm đến từ đâu. Với echo server 1000 request, submit từng thao tác tốn 4001 lần gọi `io_uring_enter`; khi gom lô chỉ còn 79 lời gọi, tức hơn 12 request mỗi lần gọi và hơn 60 I/O op mỗi lần gọi; một lượt đo khác hoàn tất 5000 thao tác I/O socket với 23 syscall [C-S29-009]. Điều này cho thấy chi phí đáng kể nằm ở biên giới user-kernel chứ không ở thiết bị: càng gom được nhiều việc vào một lần vào kernel, chi phí mỗi thao tác càng giảm. Ngược lại, nếu ứng dụng vẫn submit từng request một thì lợi ích gần như biến mất - số lần vào kernel không đổi [C-S29-009].

Con đường đến completion không bằng phẳng. POSIX AIO (`aio_read`...) ra đời với POSIX.1-2001 và glibc 2.1; trên Linux, glibc cài đặt nó ở user space bằng thread pool, tốn kém và scale kém, trong khi kernel AIO (`io_submit`) chưa đủ trưởng thành để thay thế hoàn toàn [C-S29-020]. Khoảng trống đó vẫn đang được giải quyết: POSIX AIO kiểu glibc scale kém còn kernel AIO chưa thay thế được hẳn [C-S29-027].

Cuối cùng, các API mới vẫn chủ yếu Linux-specific và đang phát triển, nên tính portable và ổn định ngữ nghĩa giữa các hệ điều hành vẫn là thách thức cho thư viện đa nền tảng [C-S29-028]. Với người viết ứng dụng, điều này có nghĩa: chọn API theo mục tiêu hiệu năng là chuyện của kernel hiện tại, còn che giấu khác biệt ngữ nghĩa giữa POSIX, BSD và Windows vẫn là việc của lớp trừu tượng chứ không phải của code ứng dụng.

## Bảng so sánh hoặc ma trận

Bảng: Ba nơi đặt trạng thái chờ - thread blocking, readiness multiplexing và completion-based - theo cùng bộ tiêu chí.

| Tiêu chí | Thread blocking | Readiness (select/poll/epoll/kqueue) | Completion (io_uring, overlapped) |
|---|---|---|---|
| Ai giữ trạng thái chờ | Kernel giữ thread ngủ [C-S29-001] | Ứng dụng giữ, kernel báo ready [C-S29-011] | Kernel giữ request trong ring [C-S29-021] |
| Chi phí khi chờ | Một thread + stack + context switch [C-S29-010] | Một thread theo dõi nhiều fd [C-S29-011] | Syscall gom lô, giảm biên user-kernel [C-S29-025] |
| Khi dữ liệu chưa sẵn sàng | Thread ngủ [C-S29-004] | Syscall trả EAGAIN [C-S29-002] | Request xếp hàng, hoàn tất báo sau [C-S29-021] |
| Phù hợp khi | Ít kết nối [C-S29-012] | Hàng nghìn kết nối [C-S29-012] | Cần batching hoặc file I/O [C-S29-012] |
| Rủi ro chính | Tốn thread khi kết nối nhiều [C-S29-010] | Ứng dụng phải quản lý state/buffer/retry [C-S29-011] | API Linux-specific, đang phát triển [C-S29-028] |

Tiêu chí quyết định là số thao tác đồng thời và loại nguồn I/O. Với vài chục kết nối, blocking thread rẻ hơn về công sức lập trình; khi số kết nối tăng, chi phí stack và context switch của mô hình thread-per-connection thành trội, và readiness thắng nhờ một thread theo dõi nhiều fd [C-S29-010] [C-S29-011] [C-S29-012]. Nhưng với file I/O - nơi regular file luôn ready nên cả `O_NONBLOCK` lẫn epoll đều vô hiệu - completion-based mới là hướng đúng [C-S29-026].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế lớn nhất là xử lý sai tín hiệu `EAGAIN`: coi nó là lỗi rồi đóng kết nối khỏe [C-S29-013], hoặc dùng edge-triggered trên fd blocking hay không drain đến `EAGAIN` làm mất sự kiện và treo kết nối [C-S29-014]. Rủi ro thứ hai là kỳ vọng `O_NONBLOCK` làm mọi I/O phi chặn: trên Linux, regular file và block device phớt lờ cờ này nên đọc đĩa vẫn block, và epoll cũng không giúp cho file I/O [C-S29-016] [C-S29-026]. Rủi ro thứ ba là tin vào con số C10K như sự thật đã kiểm chứng - nó chưa xác minh, chỉ dựa trên nguồn T3 [C-S29-008]. Về chất lượng bằng chứng, nhiều tuyên bố về hiệu năng dựa trên bài viết T3 (eklitzke.org, kegel.com) và man page T1; con số io_uring của Red Hat là trace trên workload mẫu, không đại diện mọi ứng dụng [C-S29-009].

## Điều chỉnh nhận thức

Nhận thức dễ mắc trước nhánh này là đồng nhất non-blocking với asynchronous; bằng chứng cho thấy `O_NONBLOCK` chỉ đổi hợp đồng từng syscall, còn completion-based mới là mô hình bất đồng bộ thực sự [C-S29-003]. Nhận thức thứ hai cần sửa là `EAGAIN` là lỗi: nó là tín hiệu thử lại, và với edge-triggered còn là dấu hiệu để dừng drain [C-S29-006]. Nhận thức thứ ba là non-blocking là thuộc tính của mọi fd: nó không có tác dụng với regular file và block device [C-S29-016]. Câu hỏi vẫn mở: readiness-based I/O vẫn cần syscall thứ hai để truyền dữ liệu và tốn context switch, nên io_uring với batching và SQPOLL tiếp tục được tối ưu [C-S29-025]; POSIX AIO kiểu glibc scale kém, kernel AIO chưa thay thế được hẳn [C-S29-027]; và vì API mới vẫn Linux-specific, tính portable giữa các hệ vẫn là thách thức [C-S29-028].

## Cơ chế chi tiết

Bước một hỏi `read()` blocking đi qua những trạng thái nào. Thread chạy trong kernel, phát hiện nguồn chưa có dữ liệu nên bị đưa vào trạng thái ngủ và rời CPU; nó chỉ chạy lại khi dữ liệu đến, thao tác xong hoặc lỗi, còn với pipe rỗng thì điều đó nghĩa là chờ đến khi có dữ liệu hoặc đầu ghi đóng [C-S29-001] [C-S29-004]. Vì thread ngủ thay vì quay vòng, chi phí chờ rơi vào scheduler chứ không vào CPU [C-S29-010].

Bước hai hỏi `O_NONBLOCK` thay đổi hành vi trả về ra sao. Khi fd được đặt non-blocking, syscall không còn ngủ: nếu thao tác sẽ phải chờ, nó trả về ngay `-1` với `EAGAIN`/`EWOULDBLOCK`, nên ứng dụng nhận một tín hiệu thay vì một thread bị treo [C-S29-002] [C-S29-005]. Giới hạn là cờ này không áp dụng cho regular file và block device trên Linux, nên hành vi trả về tức thời không bảo đảm cho mọi nguồn I/O [C-S29-016].

Bước ba hỏi `EAGAIN` khác lỗi thật ở điểm nào. `EAGAIN` nói thao tác chưa tiến triển vì điều kiện chưa thỏa, không phải lỗi kết thúc; vì thế thay vì đóng fd, ứng dụng nên thử lại khi điều kiện đổi, và khi dùng edge-triggered phải drain đến `EAGAIN` mới dừng [C-S29-006]. Sự khác biệt nằm ở hệ quả: đọc `EAGAIN` như lỗi thật sẽ đóng kết nối đang khỏe [C-S29-013], còn lẫn nó với `read() == 0` (EOF) sẽ đóng sớm hoặc giữ mãi kết nối đã chết [C-S29-015].
