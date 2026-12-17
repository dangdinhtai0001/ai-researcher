# S25 — Event loop: kiến trúc reactor và vòng lặp sự kiện

<!-- drp-meta: profile=report kind=deep_dive -->

Nhánh này đi vào một trong những cơ chế đỡ lưng cho gần như mọi server hiện đại: thay vì cấp một thread cho mỗi kết nối, chương trình giữ một vòng lặp sự kiện và để kernel báo khi nào có việc. Câu hỏi trung tâm của chương là vì sao một thread lại đủ; để trả lời, nhánh này bóc tách kiến trúc reactor, hành vi của các bộ poll và cái giá phải trả khi mọi callback chia sẻ cùng một thread. [C-S25-001]

## Câu hỏi của nhánh

Nhánh này trả lời một câu hỏi hẹp hơn câu hỏi chung: bằng cơ chế nào một event loop đơn luồng vừa chờ được nhiều nguồn sự kiện vừa chạy callback tuần tự, và kiến trúc reactor tổ chức các thành phần đó ra sao? [C-S25-001]

Kiến trúc đó có bốn vai rõ ràng: Handle đại diện cho tài nguyên như socket hay timer; Synchronous Event Demultiplexer (trên Unix thường là select, poll, epoll hay kqueue) chặn chờ sự kiện trên tập handle; Initiation Dispatcher giữ bảng đăng ký và gọi đúng handler; Event Handler là mã ứng dụng xử lý sự kiện. Điểm cốt lõi là demultiplexer và dispatcher được tách khỏi logic ứng dụng, nên cùng một vòng lặp dùng lại được cho nhiều loại dịch vụ. [C-S25-002]

Một điều cần nói ngay để định nghĩa khỏi phình: event loop không tự biến mọi thao tác thành bất đồng bộ. Nó chỉ chờ và điều phối; những thao tác không có primitive bất đồng bộ - điển hình là file I/O trên nhiều nền tảng - vẫn phải chạy ở thread khác, nếu không sẽ chặn đúng cái vòng lặp đáng lẽ luôn sẵn sàng. [C-S25-003]

## Phân tích chi tiết

### Blocking I/O lãng phí thread ở đâu?

Hãy nhìn từ chi phí chứ không từ mô hình. Một read/write đồng bộ giữ nguyên thread - và toàn bộ stack của nó - trong lúc ngủ chờ dữ liệu; với mô hình thread-per-connection, hàng nghìn kết nối nghĩa là hàng nghìn thread chủ yếu ngủ, mỗi thread một stack, một context switch tiềm năng và một chỗ trong scheduler, trong khi CPU gần như nhàn rỗi vì dữ liệu chưa tới. [C-S25-023]

Con số cụ thể làm cái giá rõ hơn: nếu stack mặc định là 2 MB, một máy 32-bit với 1 GB không gian địa chỉ người dùng cạn bộ nhớ ảo ở khoảng 512 thread (chưa xác minh - mới có một nguồn T3). Con số này chỉ là đại lượng minh họa phụ thuộc cấu hình, nhưng nó cho thấy giới hạn đến từ bộ nhớ chứ không từ CPU. [C-S25-011]

Vấn đề còn nặng hơn khi vào bên trong event loop: chỉ cần một handler gọi thao tác chặn - đọc đĩa chưa nằm trong cache, tính toán dài, hay thậm chí page fault - thì cả vòng lặp đứng, vì không có thread khác chạy thay. [C-S25-012] Đó chính là lý do nhiều runtime đẩy file I/O, DNS và công việc tùy biến sang thread pool dùng chung có giới hạn, còn network I/O vẫn một thread mỗi loop; vì pool nhỏ, một thao tác chặn trong pool cũng đủ thành nút thắt. asyncio theo cùng logic với run_in_executor cho mã blocking. [C-S25-024]

### Poller (select/epoll/kqueue) cho biết điều gì?

Bộ poll trả lời một câu hỏi hẹp: file descriptor nào có thể đọc/ghi mà không block ngay lúc này? epoll giữ hai cấu trúc trong kernel - interest list các fd đã đăng ký và ready list các fd đang sẵn sàng - nên epoll_wait chỉ trả những gì đã ready, còn select/poll phải nhận lại toàn bộ tập quan tâm rồi quét. [C-S25-016] Mỗi vòng lặp điển hình vì thế lặp lại: tính timeout tới timer gần nhất, chặn trên poll, nhận các fd sẵn sàng, chạy callback, rồi chạy timer và close callback, cập nhật thời gian và lặp lại. [C-S25-004]

Điều quan trọng là thông báo của poller chỉ là gợi ý. fd có thể không còn sẵn sàng khi đọc - dữ liệu đã bị checksum loại, hay fd bị đóng ở thread khác - nên ứng dụng phải đặt non-blocking và đọc/ghi tới khi gặp EAGAIN thay vì tin rằng poll báo sẵn sàng là đọc chắc chắn không chặn. [C-S25-005]

Lịch sử của cơ chế này giải thích vì sao các API trông khác nhau. select ra đời trong 4.2BSD năm 1983 cùng BSD sockets và non-blocking I/O, chủ yếu để multiplex I/O cho những ứng dụng như telnet/cu và inetd; poll thay nó ở SVR3 năm 1987; về sau kqueue (FreeBSD 4.1) và epoll (Linux 2.5.x) tách hẳn phần đăng ký quan tâm khỏi phần chờ sự kiện. [C-S25-015]

Sự khác biệt đó có hệ quả đo được. Trong thí nghiệm µserver công bố tại OLS 2004, khi không có kết nối idle, select và poll cho throughput tương đương epoll; nhưng khi thêm idle connections, select/poll suy giảm mạnh còn epoll gần như không đổi, vì chi phí của nó bám theo số event chứ không bám theo kích thước interest set. [C-S25-007]

Một trace nhỏ khác cho thấy cùng cơ chế ở tầng ứng dụng: select-server của Bendersky phục vụ ba client trong một thread, cả ba nhận phản hồi tại cùng mốc thời gian 05:29:15.865 - xen kẽ công việc giữa các kết nối chứ không chạy song song vật lý. [C-S25-009] Và khi poll phase đang xử lý một callback 10 ms, timer 100 ms của Node.js có thể chạy trễ tới khoảng 105 ms, minh họa rằng timer cũng chỉ là một sự kiện trong cùng hàng đợi. [C-S25-008]

### Vì sao callback tuần tự vừa là điểm mạnh vừa là điểm yếu?

Điểm mạnh bắt nguồn từ một bất biến đơn giản: mỗi lúc chỉ có một handler chạy và nó không bị handler khác preempt. Không có hai đoạn mã ứng dụng cùng chạm vào một biến, nên ứng dụng giữ quyền kiểm soát scheduling: chọn xử lý sự kiện nào tiếp theo chính là quyết định của nó, chứ không phải của scheduler hệ điều hành. [C-S25-006]

Nhờ vậy, code event loop tránh được cả lớp lỗi khóa và deadlock của mô hình đa thread, đổi lại phải trả giá bằng cấu trúc: trạng thái giữa các callback phải được đóng gói thủ công thành state machine hay continuation, và luồng điều khiển bị đảo ngược. Đánh đổi này đáng khi công việc chủ yếu là chờ I/O; nó kém hấp dẫn khi handler nặng CPU. [C-S25-010]

Điểm yếu là mặt trái của cùng bất biến: không preempt nghĩa là một handler chậm chặn mọi client khác. [C-S25-012] Ở tầng poll, edge-triggered còn thêm bẫy: nếu không đọc tới EAGAIN, lần epoll_wait sau có thể treo dù buffer còn dữ liệu, và drain một fd quá lâu gây starvation cho fd khác. [C-S25-013] Ở tầng callback, đệ quy process.nextTick có thể chạy hết trước khi vòng lặp tiếp tục và làm đói poll phase. [C-S25-014]

Chi phí vận hành cũng nằm ở đây: luồng điều khiển đảo ngược làm việc debug khó hơn code tuần tự vì stack nhảy giữa framework và callback ứng dụng. [C-S25-020] Một thực tế thường bị bỏ qua là tính "đơn luồng" chỉ đúng cho từng loop: một tiến trình có thể chạy nhiều loop trên nhiều thread, loop không thread-safe, và asyncio phải cung cấp call_soon_threadsafe để thread khác gửi callback vào loop. [C-S25-018]

Tổng hợp lại, câu trả lời cho câu hỏi trung tâm nằm ở chỗ thread không chờ từng kết nối: nó ngủ trên một bộ poll đại diện cho toàn bộ tập fd, kernel đánh thức khi có fd sẵn sàng, và mỗi kết nối chỉ cần trạng thái nhỏ thay vì một thread cùng stack riêng. [C-S25-021] Giới hạn thực sự của mô hình vì thế là bộ nhớ trạng thái mỗi kết nối và chi phí bộ poll, không phải số thread. [C-S25-022]

## Bảng so sánh hoặc ma trận

Bảng: So sánh các cơ chế thông báo I/O tiêu biểu theo mô hình, chi phí và giới hạn.

| Cơ chế | Mô hình thông báo | Chi phí mỗi lần chờ | Giới hạn fd | Nền tảng tiêu biểu |
|---|---|---|---|---|
| select | readiness, fd_set sửa tại chỗ | O(n) quét và dựng lại set | FD_SETSIZE (1024 với glibc) | Unix truyền thống |
| poll | readiness, mảng pollfd | O(n) copy và quét | Không giới hạn cứng | System V, Linux, BSD |
| epoll | readiness, interest list + ready list | Xấp xỉ O(số event) | Theo bộ nhớ kernel | Linux |
| kqueue | readiness, filter/kevent | Xấp xỉ O(số event) | Theo bộ nhớ kernel | FreeBSD, macOS, NetBSD |
| io_uring / IOCP | completion (proactor) | Hàng đợi chia sẻ / completion port | Theo bộ nhớ kernel | Linux / Windows |

Cách đọc bảng: cột quyết định là "chi phí mỗi lần chờ" khi số kết nối idle lớn - đó là lúc select/poll thua, còn epoll/kqueue gần như không đổi. Mô hình readiness (reactor) đơn giản hơn cho ứng dụng vì ứng dụng tự đọc/ghi khi fd sẵn sàng; mô hình completion (proactor) như io_uring hay IOCP đẩy hẳn việc thực thi vào kernel và chỉ trả kết quả, đỡ phải quản lý trạng thái đọc/ghi dở dang, nhưng ràng buộc vào API của từng hệ. [C-S25-016] [C-S25-017]

## Điểm nghẽn & rủi ro

Nút thắt đầu tiên và nghiêm trọng nhất vẫn là handler chặn: mọi thứ trong loop - timer, kết nối khác, callback close - đứng chờ nó. [C-S25-012] Nút thắt thứ hai là thread pool: vì file I/O và DNS bị đẩy sang pool giới hạn, một loạt thao tác đĩa chậm có thể làm cạn pool và biến async thành chờ đồng bộ. [C-S25-024]

Thứ ba là các lỗi tinh vi ở tầng poll: edge-triggered không đọc hết, starvation, và những fd bị đóng trong lúc batch sự kiện đang xử lý. [C-S25-013] Thứ tư là giới hạn mở rộng: số kết nối bị chặn bởi bộ nhớ trạng thái mỗi kết nối và chi phí poll, không phải số thread; với select/poll chi phí đó tăng tuyến tính theo tập fd. [C-S25-022]

Cuối cùng là những vấn đề còn mở: dùng đa nhân với nhiều loop mà vẫn chia sẻ trạng thái an toàn, xử lý file I/O và page fault vốn vẫn chặn loop, và chuyển từ readiness sang completion - io_uring hứa hẹn nhưng hiện vẫn là API riêng của Linux. [C-S25-019] Khả năng quan sát cũng là rủi ro thực tế: khi sự cố xảy ra trong callback, stack không còn kể câu chuyện tuyến tính nữa. [C-S25-020]

## Điều chỉnh nhận thức

Điều dễ hiểu sai nhất là đồng nhất "event loop một thread" với "không có tranh chấp". Tuần tự hóa chỉ đúng trong phạm vi một loop: khi ứng dụng mở nhiều loop trên nhiều thread, hoặc thread khác gọi vào loop, các vấn đề chia sẻ trạng thái quay lại đầy đủ, và đó là lý do libuv tuyên bố loop không thread-safe còn asyncio có API riêng cho thread khác. [C-S25-018] [C-S25-006]

Điều thứ hai cần chỉnh là kỳ vọng về song song: event loop cho phép xen kẽ nhiều kết nối I/O trên một thread, không làm cho hai handler chạy đồng thời - muốn dùng nhiều nhân phải có nhiều loop hoặc thread. [C-S25-021] Câu hỏi còn mở đáng theo đuổi tiếp là số liệu benchmark hiện đại so sánh trực tiếp mô hình này với thread pool trên cùng workload; trong run này chỉ có thí nghiệm µserver 2004 và các tài liệu cơ chế, nên phần định lượng vẫn là gap G-S25-001.
