# S30 — Readiness: select, poll, epoll, kqueue

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S29 dừng ở chỗ **non-blocking I/O** chỉ đổi chỗ chờ: thay vì ngủ trong kernel, syscall trả **EAGAIN** và đẩy quyết định chờ về ứng dụng. Nhưng khi mọi kết nối đều non-blocking, ứng dụng phải trả lời: làm sao biết fd nào đáng gọi read() mà không thử tất cả trong vòng lặp quay nóng?

Readiness notification là câu trả lời của kernel: chương trình đăng ký tập fd quan tâm và kernel báo lại fd nào sẵn sàng cho thao tác I/O mà không phải block [C-S30-001]. select, poll, epoll và kqueue cùng thuộc họ này, nhưng khác nhau ở điểm quyết định: ai giữ trạng thái quan tâm và ai trả chi phí quét.

## Câu hỏi của nhánh

Vì sao chi phí mỗi vòng chờ của select và poll tỉ lệ với số descriptor đang theo dõi, còn epoll và kqueue tỉ lệ với số sự kiện thực sự xảy ra, và khi chọn edge-triggered thì lập trình viên phải tuân thủ quy tắc gì?

## Cơ chế chi tiết

select chịu giới hạn và chi phí gì? Trước hết là giới hạn biểu diễn: select nhận ba tập fd_set cho đọc, ghi và ngoại lệ cùng nfds và timeout, và kernel sửa tại chỗ các tập đó thành tập con sẵn sàng, nên vòng lặp ứng dụng phải khởi tạo lại fd_set trước mỗi lần gọi [C-S30-002]. Giới hạn thứ hai là chi phí: select và poll không giữ trạng thái giữa các lần gọi, mỗi lần phải chuyển toàn bộ danh sách fd sang kernel, kernel quét hết để tìm fd có hoạt động rồi quét lại khi thức dậy [C-S30-006] [chưa xác minh: mô tả này dựa trên các bài phân tích cộng đồng T3, chưa có số đo từ nguồn T1]. poll thay fd_set bằng mảng pollfd gồm fd, events và revents, độ dài do ứng dụng chọn, nên không bị FD_SETSIZE chặn, trên Linux chỉ còn RLIMIT_NOFILE [C-S30-003], nhưng bản chất quét toàn bộ không đổi: poll bắt đầu chậm ở vài nghìn fd và benchmark cộng đồng thường nêu ngưỡng khoảng 10.240 socket [C-S30-009] [chưa xác minh: ngưỡng này đến từ benchmark cộng đồng T3, chưa được đo lại trong run này].

Interest list và ready list của epoll khác poll thế nào? Thay vì mang danh sách theo mỗi lời gọi, epoll tạo một instance trong kernel, thao tác qua epoll_create, epoll_ctl và epoll_wait; instance gồm interest list (fd đã đăng ký) và ready list (fd sẵn sàng, do kernel populate khi có hoạt động I/O) [C-S30-004]. Vì kernel giữ interest list thường trực và tự cập nhật ready list, epoll_wait chỉ trả các entry trong ready list, nên chi phí mỗi lần gọi tỉ lệ với số sự kiện trả về thay vì số fd được theo dõi [C-S30-007]. Khác biệt cốt lõi: poll trả mảng cùng kích thước đầu vào, epoll trả danh sách co giãn theo hoạt động thực tế. kqueue đi cùng hướng: trạng thái quan tâm được đẩy vào kernel, filter chạy khi đăng ký và mỗi khi có sự kiện, và kevent chỉ trả những kevent đang active [C-S30-008].

Edge-triggered đòi hỏi quy tắc lập trình gì? epoll mặc định level-triggered (LT), hoạt động như poll nhưng nhanh hơn nhờ ready list; edge-triggered (ET, cờ EPOLLET) chỉ báo khi fd đổi trạng thái, nên ứng dụng phải dùng fd non-blocking, đọc/ghi tới khi EAGAIN, và có thể dùng EPOLLONESHOT để buộc rearm bằng EPOLL_CTL_MOD [C-S30-013]. Quy tắc đó không phải tùy chọn: nếu ET mà không đọc hết dữ liệu, ví dụ pipe có 2 kB nhưng chỉ đọc 1 kB, thì epoll_wait lần sau có thể treo dù buffer còn dữ liệu [C-S30-018]. Ngược lại, ET có thể gây starvation nếu một fd luôn sẵn sàng; khắc phục bằng ready list riêng và xoay vòng giữa các fd đã đánh dấu sẵn sàng [C-S30-021], trong khi epoll_wait cũng round-robin qua tập ready khi số sẵn sàng nhiều hơn n [C-S30-022].

## Phân tích chi tiết

### select trả giá bằng ba lần quét trên mỗi vòng chờ

Giao diện của select đã chứa mầm chi phí: ba fd_set là tham số value-result, kernel sửa chúng thành tập con sẵn sàng nên ứng dụng phải giữ bản gốc và dựng lại trước mỗi vòng lặp [C-S30-002]. Chi phí vì thế nằm cả ở phía người dùng: mỗi vòng lặp là một lần dựng lại tập fd, một lần copy sang kernel, và hai lượt quét trước/sau khi ngủ.

Giới hạn biểu diễn làm rõ bức tranh. glibc chỉ theo dõi được fd nhỏ hơn FD_SETSIZE, mặc định 1024, nên các ứng dụng hiện đại được khuyến nghị chuyển sang poll hoặc epoll [C-S30-010]. poll gỡ nút thắt đó bằng mảng pollfd do ứng dụng cấp, với events là đầu vào và revents là đầu ra, nên độ dài tùy ý và trên Linux chỉ bị RLIMIT_NOFILE chặn [C-S30-003]. Nhưng gỡ giới hạn không gỡ chi phí: mảng vẫn tuyến tính và kernel duyệt trọn vẹn mỗi lần gọi, bất kể bao nhiêu phần tử thực sự hoạt động.

Các bẫy quen thuộc của select nằm đúng ở tính value-result: fd_set và timeout đều bị kernel sửa, trên Linux timeout còn bị sửa khi lời gọi bị EINTR; fd có thể báo sẵn sàng giả nên nên đặt O_NONBLOCK; và đóng fd từ thread khác là hành vi không xác định [C-S30-020]. Điều này cho thấy select không chỉ chậm mà còn khó dùng đúng khi nhiều thread cùng can thiệp vào tập fd.

### epoll đổi chỗ chi phí: kernel quét một lần, ứng dụng trả theo sự kiện

epoll tổ chức trạng thái thay vì truyền trạng thái. Một instance trong kernel gồm interest list và ready list, thao tác bằng epoll_create, epoll_ctl và epoll_wait [C-S30-004]. Ready list được kernel cập nhật khi có hoạt động I/O, nên epoll_wait chỉ việc trả các entry đã nằm sẵn trong đó [C-S30-007]. Chi phí vì thế tỉ lệ với số sự kiện trả về chứ không với số fd đang theo dõi, đúng như câu hỏi của nhánh đặt ra.

Nhưng chi phí không biến mất, nó chuyển sang hai chỗ khác. Mỗi fd đăng ký tốn bộ nhớ kernel, khoảng 90 byte trên kernel 32-bit và 160 byte trên 64-bit, và chịu giới hạn max_user_watches [C-S30-017]. Với một triệu fd, 160 byte × 10^6 xấp xỉ 160 MB chỉ để giữ subscription, chưa kể ready list; epoll thắng về chu kỳ CPU nhưng không miễn phí về bộ nhớ.

Lựa chọn API vì thế phụ thuộc quy mô: select hợp tập fd nhỏ, poll hợp tập thưa, epoll và kqueue hợp số fd lớn [C-S30-014].

### kqueue giữ trạng thái trong kernel nhưng gom mọi loại sự kiện vào filter

kqueue chọn một cách trừu tượng khác: mọi thứ là filter trên một đối tượng kernel, và kevent vừa áp dụng changelist vừa trả eventlist [C-S30-005]. Filter được chạy lúc đăng ký và mỗi khi có sự kiện, nên giống epoll, kqueue không phải copy và quét lại toàn bộ danh sách mỗi vòng lặp, và kevent chỉ trả các kevent đang active [C-S30-008].

Đánh đổi giữa hai thiết kế lộ ra khi nhìn vào loại sự kiện. kqueue gom mọi thứ vào filter của một syscall, tức monolithic; epoll chỉ theo dõi kernel handle nên đăng ký được mọi thứ có fd như signalfd, timerfd, inotify hay pidfd, đổi lại phải gọi epoll_ctl riêng để thay đổi tập quan tâm [C-S30-015]. kqueue gọn về API nhưng cứng về mô hình; epoll linh hoạt về đối tượng nhưng nhiều lời gọi hơn.

Tính portable quyết định lựa chọn thực tế. select có mặt trên mọi hệ hỗ trợ socket, poll ngày nay phổ biến nhưng từng kém portable hơn select, kqueue có trên FreeBSD, NetBSD, OpenBSD, DragonFly BSD và macOS, còn epoll là đặc thù Linux [C-S30-027]. Vì vậy server đa nền tảng thường trừu tượng hóa cả bốn sau một event loop chung.

### Level-triggered hay edge-triggered: khác biệt nằm ở vòng lặp ứng dụng

LT và ET không phải hai tốc độ của cùng một API mà là hai hợp đồng khác nhau. LT mặc định hành xử như poll nhưng nhanh hơn nhờ ready list; ET chỉ báo khi fd đổi trạng thái, đòi hỏi fd non-blocking, đọc/ghi tới EAGAIN, và có thể cần EPOLLONESHOT để buộc rearm qua EPOLL_CTL_MOD [C-S30-013]. ET vì thế chuyển công việc từ kernel sang ứng dụng: kernel không nhắc lại, ứng dụng phải tự biết khi nào xử lý xong.

Cái giá của hợp đồng đó là mất sự kiện nếu vi phạm. Với pipe 2 kB mà chỉ đọc 1 kB, ET không báo lại vì không có chuyển trạng thái mới, nên epoll_wait lần sau có thể treo dù buffer còn dữ liệu [C-S30-018]. Ngược lại, nếu một fd luôn sẵn sàng và ứng dụng cố rút cạn nó, các fd khác có thể bị starvation; ready list riêng cộng xoay vòng là cách khắc phục [C-S30-021], và epoll_wait cũng round-robin qua tập ready khi có nhiều hơn n sự kiện [C-S30-022]. Nếu đổi sang LT, hai vấn đề này biến mất nhưng lại quay về chi phí đánh thức lặp.

Một bẫy khác nằm ở vòng đời fd. close() không đảm bảo gỡ fd khỏi epoll, vì subscription gắn với open file description chứ không với số fd; nếu fd còn bị dup hoặc được process khác giữ, sự kiện vẫn báo trên fd đã đóng và không thể EPOLL_CTL_DEL [C-S30-019]. Quy tắc an toàn là EPOLL_CTL_DEL tường minh trước khi close.

### Chia sẻ một socket cho nhiều worker: thundering herd vẫn quay lại

Khi nhiều thread hoặc process cùng chờ một socket, LT đánh thức cả bầy còn ET có thể gây mất cân bằng tải và starvation; EPOLLEXCLUSIVE từ Linux 4.5 hoặc EPOLLONESHOT kèm rearm bằng EPOLL_CTL_MOD giảm nhẹ vấn đề [C-S30-016]. Đây là **thundering herd** quen thuộc từ chương S18, giờ ở tầng event loop thay vì tầng mutex.

Thí nghiệm của Majkowski định lượng được cái giá. Với 16k process cùng chờ select trên một listen socket, non-blocking connect() mất 35 ms; khi mỗi process dup listen socket thêm 1019 lần, khoảng 16 triệu fd, connect mất khoảng 1,5 giây [C-S30-011]. Chi phí đánh thức thừa vì thế tăng theo số waiter chứ không theo khối lượng việc thật. Nếu đổi sang epoll với EPOLLEXCLUSIVE, cơ chế đánh thức thừa giảm theo thiết kế [C-S30-016], nên có cơ sở kỳ vọng connect nhanh hơn; thí nghiệm gốc không đo trường hợp đó.

Quy mô này chính là bài toán C10K (xem chương S34): mục tiêu 10.000 client đồng thời, bắt nguồn từ FTP site của Dan Kegel, nơi cdrom.com năm 1999 phục vụ 10.000 client qua Gigabit Ethernet [C-S30-012] [chưa xác minh: số liệu lịch sử chỉ có nguồn T3, chưa đối chiếu nguồn gốc].

### Lịch sử ngắn: từ 4.2BSD đến epoll và kqueue

select ra đời năm 1983 trong 4.2BSD cùng BSD sockets để multiplex I/O trên terminal và socket; trước đó lập trình viên chỉ có blocking I/O và phải fork nhiều process như lệnh cu [C-S30-023]. poll có gốc System V của AT&T, và Linux thêm syscall poll từ 2.1.23 trong khi glibc cũ emulated poll bằng select [C-S30-025].

Dòng thời gian sau đó là các lần thay mô hình: IOCP trên Windows năm 1994, kqueue trong FreeBSD 4.1 tháng 7/2000 do Jonathan Lemon xây dựng rồi OpenBSD 2.9, và epoll của Davide Libenzi vào Linux 2.5.44 năm 2002, đi kèm glibc 2.3.2 [C-S30-024]. Các mốc này cho thấy hướng tiến hóa nhất quán: từ chỗ ứng dụng truyền trạng thái mỗi lần gọi sang chỗ kernel giữ trạng thái và chỉ trả phần thay đổi.

Sự khác biệt giữa các nền tảng là hệ quả của lịch sử đó. Linux dùng epoll; BSD và macOS dùng kqueue với filter; Windows có WSAPoll, readiness kiểu poll chỉ dành cho socket từ Vista, và IOCP, mô hình completion họ hàng của WaitForMultipleObjects [C-S30-026]. Vì mỗi hệ đi một hướng, hiểu cả bốn API là điều kiện đọc được event loop của bất kỳ nền tảng nào.

## Bảng so sánh hoặc ma trận

Bảng: So sánh select, poll, epoll và kqueue theo trạng thái kernel, chi phí mỗi vòng chờ, giới hạn và tính portable

| Tiêu chí | select | poll | epoll | kqueue |
|---|---|---|---|---|
| Trạng thái trong kernel | Không: fd_set value-result [C-S30-002] | Không: mảng pollfd [C-S30-003] | Interest list + ready list [C-S30-004] | Filter thường trực, kevent trả active [C-S30-005] [C-S30-008] |
| Chi phí mỗi lần gọi | Quét toàn bộ tập fd [C-S30-002] | Quét toàn bộ mảng [C-S30-003] | Theo số sự kiện trả về [C-S30-007] | Theo số kevent active [C-S30-008] |
| Giới hạn fd | FD_SETSIZE 1024 với glibc [C-S30-010] | RLIMIT_NOFILE trên Linux [C-S30-003] | max_user_watches, bộ nhớ mỗi fd [C-S30-017] | — |
| Loại sự kiện | đọc, ghi, ngoại lệ [C-S30-002] | bitmask events [C-S30-003] | Mọi kernel handle có fd [C-S30-015] | socket/pipe, vnode, signal, timer, process, AIO [C-S30-005] |
| Portable | Mọi hệ có socket [C-S30-027] | Phổ biến [C-S30-027] | Chỉ Linux [C-S30-027] | BSD và macOS [C-S30-027] |
| Phù hợp khi | Tập fd nhỏ [C-S30-014] | Tập fd thưa [C-S30-014] | Số fd lớn [C-S30-014] | Số fd lớn trên BSD [C-S30-014] |

Đọc bảng theo chiều dọc: tiêu chí quyết định không phải tốc độ danh nghĩa mà là dạng tải. Khi tập fd lớn và phần lớn idle, chi phí quét của select và poll tỉ lệ với thứ không xảy ra, còn epoll và kqueue tỉ lệ với thứ xảy ra [C-S30-007] [C-S30-008]; khi tập fd nhỏ, select thắng về tính portable [C-S30-014] [C-S30-027].

## Điểm nghẽn & rủi ro

Ba rủi ro thực tế nhất khi triển khai readiness đều đến từ giả định sai. Thứ nhất, ET mà không drain tới EAGAIN sẽ treo epoll_wait dù dữ liệu còn trong buffer [C-S30-018], và một fd luôn sẵn sàng có thể chiếm trọn event loop gây starvation [C-S30-021]. Thứ hai, vòng đời fd: close() không gỡ subscription khi fd còn bị dup hoặc process khác giữ, nên sự kiện vẫn báo trên fd đã đóng mà không DEL được [C-S30-019]. Thứ ba, chia sẻ socket giữa nhiều worker vẫn gây thundering herd với LT hoặc mất cân bằng với ET [C-S30-016], và bộ nhớ mỗi fd cùng max_user_watches là trần cứng khi số kết nối lên hàng triệu [C-S30-017]. Cuối cùng, readiness không phải completion: read() từ đĩa vẫn block khi page chưa nằm trong page cache dù fd đã non-blocking [C-S30-030], nên với thiết bị lưu trữ tốc độ cao phải dùng AIO hoặc completion-based I/O, chủ đề của chương S31.

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ nên sửa. Thứ nhất, epoll không phải select nhanh hơn vô điều kiện: nó đổi chi phí quét lấy bộ nhớ mỗi fd và giới hạn watch [C-S30-017]. Thứ hai, edge-triggered không phải chế độ tốt hơn: nó chỉ an toàn khi ứng dụng tuân thủ đúng hợp đồng non-blocking và drain tới EAGAIN, còn vi phạm thì mất sự kiện hoặc treo [C-S30-018]. Thứ ba, close() không đồng nghĩa gỡ khỏi epoll, vì subscription gắn với open file description chứ không với số fd [C-S30-019]. Hướng thay thế đang được xem xét là io_uring với ring chia sẻ và file đã đăng ký [C-S30-029]. Câu hỏi còn mở: thiết kế nào sẽ thay mô hình readiness cho đa luồng và cho I/O lưu trữ vẫn đang được thảo luận [C-S30-028] [C-S30-030].
