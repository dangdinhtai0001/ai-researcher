# S34 — Tắt máy chương trình an toàn và hủy tác vụ

## Mục tiêu học
- Thiết kế được quy trình shutdown ba bước: ngừng nhận việc mới, drain việc đang chạy, giải phóng tài nguyên.
- Viết được signal handler chỉ gọi hàm async-signal-safe và cơ chế đánh thức vòng lặp chính.
- Phân biệt được SIGTERM, SIGINT và SIGKILL, và chọn giới hạn drain phù hợp với service manager.

## Tiền đề
- S31 — Quy ước sở hữu và thứ tự giải phóng: Áp dụng được quy ước sở hữu và thứ tự giải phóng tài nguyên để tránh treo hoặc use-after-free.
- S29 — Chọn mô hình I/O theo tải: event loop và thread pool: Đánh giá được khi nào dùng event loop và khi nào dùng thread pool theo tính chất công việc.

## Trực giác
Hãy hình dung việc đóng một cửa hàng ăn uống: bước một là ngừng mời khách mới vào, bước hai là phục vụ cho xong những khách đang ngồi, bước ba là dọn bếp và khóa cửa. Nếu ai đó cắt điện ngay giữa bữa, nồi trên bếp cháy, khách dở món, và sổ sách không kịp ghi - đó chính là SIGKILL. Nếu người quản lý đứng trước cửa nhắc nhẹ bằng SIGTERM, cửa hàng có thể chọn cách đóng an toàn: nhân viên hoàn tất đơn đang làm, ghi sổ, rồi mới ra về. Câu hỏi thiết kế là ai giữ chìa khóa, ai được ngừng nhận việc, và ai quyết định bao lâu thì cắt điện.

## Cơ chế chi tiết
Shutdown an toàn là quy trình chủ động ba bước: ngừng nhận việc mới, chờ việc đang chạy hoàn tất (drain), rồi giải phóng tài nguyên trước khi tiến trình thoát. Go mô tả Server.Shutdown đóng listener, đóng kết nối idle rồi chờ các kết nối đang hoạt động trở về idle; Tokio tách ba phần: quyết định khi nào tắt, báo mọi thành phần cùng tắt, và chờ chúng tắt xong. [C-S34-001]

Điểm chung của hai mô hình là thứ tự: đóng cổng vào trước, rồi mới chờ phần đang chạy. Nếu đảo thứ tự - chờ trước khi ngừng nhận - thì tải mới vẫn tiếp tục đổ vào trong lúc drain, và quá trình không bao giờ kết thúc khi tải duy trì đủ cao. Đây là lý do bước ngừng nhận việc phải là bước đầu tiên và phải hoàn tất trước khi bắt đầu đếm thời gian drain. [C-S34-001]

Ở tầng hệ điều hành, tiến trình cài handler cho SIGTERM bằng sigaction. Vì handler chỉ được gọi hàm async-signal-safe, nó thường chỉ đặt cờ hoặc ghi vào fd đánh thức (self-pipe hoặc signalfd) rồi để vòng lặp chính thực hiện drain - làm việc nặng trong handler là vi phạm ràng buộc này. [C-S34-002]

Cơ chế self-pipe đáng để đi sâu: handler ghi một byte vào một pipe, còn vòng lặp chính đang chờ trong select hoặc poll trên đầu đọc của pipe đó. Khi byte xuất hiện, vòng lặp thức dậy, đọc cờ, và chạy quy trình shutdown trong ngữ cảnh bình thường - nơi malloc, mutex và logging đều an toàn. signalfd làm điều tương tự nhưng để kernel giữ signal thay vì dùng handler. [C-S34-002]

Các runtime bọc cơ chế này: Node phát signal event, Python chạy handler ở main thread giữa các bytecode, Go chuyển signal vào channel. Nhờ vậy lập trình viên làm việc với callback hoặc channel thay vì tự quản lý handler, nhưng ràng buộc async-signal-safe vẫn hiện diện ngầm - mọi thứ chạy trong handler vẫn phải tuân thủ nó. [C-S34-002]

Sau khi signal được chuyển thành sự kiện, worker được báo hủy (ví dụ CancellationToken) và chờ hoàn tất (TaskTracker, Shutdown context). Hai cơ chế này tách biệt có chủ đích: token chỉ nói đã đến lúc dừng, còn tracker trả lời khi nào mọi worker thực sự dừng - thiếu cái sau, tiến trình có thể thoát trong khi worker còn đang ghi. [C-S34-002]

Ba tín hiệu có ngữ nghĩa khác nhau. SIGTERM và SIGINT mặc định đều kết thúc tiến trình nhưng bắt được bằng handler: SIGTERM là tín hiệu chấm dứt chuẩn do kill hoặc systemd gửi, SIGINT đến từ bàn phím (Ctrl+C) và Python mặc định biến nó thành KeyboardInterrupt. SIGKILL thì không thể bắt, chặn hay ignore - kernel kết thúc tiến trình ngay. [C-S34-007] (chưa xác minh: so sánh tín hiệu, chưa được đối chiếu chéo.)

Hệ quả của SIGKILL rất cụ thể: không handler, không flush buffer, không đóng fd. Ngay cả close() bình thường cũng không bảo đảm dữ liệu đã xuống đĩa - phải fsync nếu cần độ bền. Với luồng, main thread return sẽ kết thúc cả tiến trình và bỏ rơi các luồng khác; luồng joinable đã kết thúc chỉ được giải phóng tài nguyên khi join hoặc detach. [C-S34-005]

Chi tiết về fsync đáng nhấn mạnh: close() chỉ trả fd về kernel và ghi qua page cache, còn fsync mới ép dữ liệu xuống thiết bị. Một shutdown gọi close mà không fsync có thể mất dữ liệu đã ghi nếu máy mất điện ngay sau đó - shutdown an toàn phải bao gồm cả bước bền hóa dữ liệu, không chỉ bước đóng tài nguyên. [C-S34-005]

Với luồng, quy tắc là không để main thread return trước khi các luồng khác xong: return từ main kết thúc cả tiến trình, bỏ rơi luồng, và tài nguyên của luồng joinable đã kết thúc vẫn bị giữ tới khi join hoặc detach. Trình tự đúng là main thread chờ join (hoặc detach có chủ đích) rồi mới thoát. [C-S34-005]

Đánh đổi của drain: drain lâu giúp request đang chạy hoàn tất nhưng kéo dài thời gian tắt. Service manager vẫn có giới hạn - systemd gửi SIGKILL sau khi hết TimeoutStopSec - nên drain quá lâu cuối cùng vẫn bị cắt. Go để Shutdown chờ đến khi context hết hạn và trả lỗi, buộc caller chọn giữa chờ thêm hay đóng cưỡng bức; đánh đổi cốt lõi là downtime khi deploy so với mất request giữa chừng. [C-S34-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)

Về lịch sử, mô hình shutdown tiến hóa từ daemon UNIX tự bắt SIGTERM rồi dọn dẹp, sang service manager quản lý có cấu hình: systemd với KillMode (control-group, mixed, process, none), KillSignal mặc định SIGTERM, TimeoutStopSec rồi SIGKILL, cùng WatchdogSignal. Ở tầng ứng dụng, thư viện chuẩn bổ sung API shutdown có kiểm soát (Go Server.Shutdown) và runtime async có mô hình cancellation token cộng task tracker (Tokio). [C-S34-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Trong async runtime, shutdown vẫn khó vì tác vụ có thể bị hủy tại điểm await bất kỳ và future bị drop giữa chừng, nên dọn dẹp phải được thiết kế đúng. Tokio khuyến nghị dùng CancellationToken để task tự chạy quy trình shutdown thay vì bị hủy ngay, và TaskTracker để chờ tất cả; Go Shutdown có thể chờ vô hạn nếu context không có deadline, nên trách nhiệm đặt giới hạn thuộc về caller. [C-S34-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

Việc service manager quản lý shutdown thay đổi thiết kế ứng dụng: ứng dụng không còn tự quyết định mọi thứ mà chỉ cần phản ứng đúng với SIGTERM và hoàn tất trong cửa sổ thời gian manager cho phép. KillMode và KillSignal xác định ai nhận tín hiệu gì, TimeoutStopSec xác định cửa sổ, còn WatchdogSignal là kênh manager dùng để giám sát tiến trình. Ứng dụng không kiểm soát các giá trị này nhưng phải thiết kế drain cho phù hợp với chúng. [C-S34-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

## Ví dụ
Ví dụ Go: bắt SIGTERM bằng signal.NotifyContext, gọi srv.Shutdown(ctx) với deadline. Shutdown đóng listener, đóng idle connections và chờ active connections trở về idle; nếu ctx hết hạn thì trả lỗi để caller có thể srv.Close() cưỡng bức. Cấu trúc này đặt toàn bộ quyết định thời gian vào một chỗ: deadline của context. [C-S34-003] (chưa xác minh: ví dụ minh họa, chưa được đối chiếu chéo.)

Ví dụ Python trong tài liệu signal: cài handler SIGINT ghi một byte vào socketpair để vòng select của server thoát khỏi serve_forever rồi mới in Shutdown. Đây chính là mẫu self-pipe - handler chỉ làm một việc tối thiểu, còn logic dọn dẹp chạy ở luồng chính. [C-S34-003] (chưa xác minh: ví dụ minh họa, chưa được đối chiếu chéo.)

Trace đầy đủ của một lần deploy:
1. systemd gửi SIGTERM theo KillSignal mặc định.
2. Handler đặt cờ hoặc ghi self-pipe; vòng lặp chính thức dậy.
3. Đóng listener - kết nối mới bị từ chối, kết nối idle bị đóng.
4. Báo CancellationToken cho worker.
5. Chờ TaskTracker hoặc Shutdown context tới khi worker xong.
6. Flush và fsync dữ liệu, đóng fd theo thứ tự ngược, join luồng.
7. Tiến trình thoát; nếu quá TimeoutStopSec thì systemd gửi SIGKILL và bước 6 bị cắt.
[C-S34-001] [C-S34-002] [C-S34-004] (chưa xác minh: trace tổng hợp, chưa được đối chiếu chéo.)

Điều đáng chú ý trong trace là bước 6 - bước duy nhất không thể hoàn tác. Nếu deadline hết trước bước này, các bước trước vẫn có giá trị (không nhận thêm việc, worker đã dừng), nhưng dữ liệu và tài nguyên có thể bị bỏ dở. Vì vậy khi thiết kế cửa sổ drain cần chừa thời gian cho flush, fsync và close sau khi worker dừng, chứ không chỉ chừa cho worker. [C-S34-001] [C-S34-005]

## Sai lầm thường gặp
- Dùng SIGKILL hoặc kill -9 để dừng nhanh: không flush, không fsync, không đóng fd, không dọn tài nguyên. [C-S34-005]
- Làm việc nặng trong signal handler: handler chỉ được gọi hàm async-signal-safe. [C-S34-002]
- Không đặt deadline cho Shutdown: Go Shutdown có thể chờ vô hạn nếu context không có deadline. [C-S34-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Để main thread return khi còn luồng chạy: cả tiến trình kết thúc và các luồng bị bỏ rơi. [C-S34-005]
- Drain dài hơn TimeoutStopSec của service manager: phần cuối vẫn bị SIGKILL cắt. [C-S34-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)
- Đóng fd mà không fsync rồi coi dữ liệu đã an toàn: close không bảo đảm dữ liệu xuống đĩa. [C-S34-005]
- Chờ worker trước khi đóng listener: tải mới vẫn đổ vào và drain không bao giờ kết thúc khi tải duy trì đủ cao. [C-S34-001]
- Quên join hoặc detach luồng đã kết thúc: tài nguyên của luồng joinable chỉ được giải phóng khi một trong hai xảy ra. [C-S34-005]

## Tự kiểm tra
1. Nhớ lại: ba bước của shutdown an toàn là gì, theo đúng thứ tự?
2. Nhớ lại: vì sao signal handler không được malloc hay khóa mutex?
3. Vận dụng: một server Go bị SIGTERM nhưng Shutdown treo mãi - nguyên nhân khả dĩ và cách sửa?
4. Vận dụng: vì sao self-pipe hoạt động trong khi gọi thẳng logic shutdown từ handler thì không?
5. Vận dụng: dữ liệu đã ghi vào file log trước khi bị SIGKILL - cái gì có thể mất và cần thêm bước gì để tránh?
6. Nhớ lại: KillMode, KillSignal và TimeoutStopSec của systemd ảnh hưởng thế nào tới cửa sổ drain của ứng dụng?

## Đọc thêm
- sigaction(2): https://man7.org/linux/man-pages/man2/sigaction.2.html
- signal(7): https://man7.org/linux/man-pages/man7/signal.7.html
- Tokio graceful shutdown: https://tokio.rs/tokio/topics/shutdown
- systemd.kill: https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html
