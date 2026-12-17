# S16 — Deadlock không do mutex: thread pool, message passing, database

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra cách thứ tự khóa và các lối thoát thực dụng như try-lock, timeout hay khóa phân cấp xử lý chu trình chờ giữa các mutex. Nhưng khóa không phải tài nguyên duy nhất có thể bị giữ: một worker thread trong bể luồng, một slot trong hàng đợi có giới hạn, một connection JDBC, hay một row lock do database tự acquire cũng tạo ra đúng cấu trúc giữ-chờ ấy [C-S16-001] [C-S16-003]. Điều đáng chú ý là không trường hợp nào yêu cầu lập trình viên viết hai lệnh lock lồng nhau; chu trình hình thành từ những thứ trông như cơ chế hạ tầng bình thường.

## Câu hỏi của nhánh

Nếu khóa chết (deadlock) chỉ là một chu trình chờ trên tài nguyên, vậy tài nguyên nào đang bị giữ khi mã nguồn không hề acquire khóa lồng nhau? Nhánh này trả lời bằng cách đi qua ba môi trường điển hình - bể luồng, message passing và database - và chỉ ra cùng một bất biến: bất kỳ tài nguyên hữu hạn nào bị giữ trong khi chờ tài nguyên khác đều có thể là cạnh của chu trình [C-S16-002]. Hệ quả là ta phải đọc đồ thị chờ (wait-for graph) của hệ, chứ không chỉ đọc các lời gọi lock trong code.

## Phân tích chi tiết

### Thread pool có thể tạo chu trình chờ giữa các task như thế nào?

Một bể luồng (thread pool, xem chương S17) là tập worker hữu hạn rút việc từ hàng đợi. Khi một task đang chạy submit task con vào cùng bể rồi block chờ kết quả, nó đang giữ một worker trong khi chờ một tài nguyên khác cũng là worker. Nếu đủ nhiều task cha làm vậy, mọi worker bị giữ bởi task cha, còn task con nằm trong hàng đợi mà không worker nào rảnh để chạy: đó là thread-starvation deadlock [C-S16-006] [C-S16-014]. Không có mutex nào bị lock, nhưng đồ thị chờ vẫn có chu trình giữa task cha, worker và task con.

Ví dụ tất định trong CERT rất rõ: bể 6 worker, 6 task cha cùng submit 6 task con rồi gọi future.get(). Cả 6 worker bị chặn, 6 task con không bao giờ chạy, chương trình treo [C-S16-007]. Tăng kích thước bể chỉ làm xác suất thấp hơn chứ không loại bỏ khả năng, vì số task cha đồng thời có thể tăng theo tải [C-S16-007] [C-S16-027]. Trên .NET, Microsoft đo được điều tương tự dưới 125 request đồng thời: endpoint gọi .Result có latency trung bình 3,48 giây và biến thể tệ hơn lên 15,42 giây, so với khoảng 500 ms khi rảnh; dùng await giữ latency quanh 500 ms [C-S16-026]. Đây là số liệu quan trọng vì nó cho thấy starvation không chỉ là chậm hơn một chút mà là sụp đổ thông lượng.

libuv là một biến thể khác của cùng cơ chế. Threadpool của nó mặc định chỉ có 4 worker, dùng chung toàn cục cho mọi event loop, và phục vụ file system, DNS lẫn uv_queue_work [C-S16-008]. Một worker bị chặn chờ công việc khác trong cùng pool sẽ giữ slot đó; khi đủ 4 worker bị giữ, các request file hay DNS xếp hàng dù event loop còn rảnh [C-S16-008]. Kích thước pool vì thế là tham số sống còn của liveness.

Nếu đổi cách lập trình - compose hay await thay vì block, tách pool cho từng tầng, hoặc dùng CallerRunsPolicy - task cha trả worker lại khi chờ, nên cạnh chu trình bị phá [C-S16-023]. ForkJoinPool đi xa hơn: worker đang join có thể giúp chạy task khác, và ManagedBlocker cho phép pool bù thêm thread khi worker sắp block, mặc dù common pool mặc định chỉ có tối đa 256 spare thread [C-S16-015]. Cùng một bể có thể an toàn hơn nếu runtime biết về việc block; nếu không, thread chỉ treo im lặng.

### Bounded queue gây deadlock hai chiều ra sao?

Message passing không miễn nhiễm deadlock khi kênh bị giới hạn. Với hàng đợi có giới hạn (bounded queue, xem chương S20), put() block khi hàng đợi đầy còn take() block khi hàng đợi rỗng; nếu module xử lý message tuần tự, nó ngừng lấy message tiếp theo ngay khi chặn ở một thao tác gửi [C-S16-024] [C-S16-010]. Đó là mầm của chu trình: mỗi bên chờ bên kia rút bớt khỏi hàng đợi của mình.

Ví dụ Squarer của MIT 6.031 cho thấy ngưỡng chính xác. Với N = 100 request và QUEUE_SIZE = 100, chương trình chạy được; khi N > QUEUE_SIZE, hàng đợi reply đầy vì client chưa đọc, Squarer chặn ở put() và thôi take() request; khi N > 2 × QUEUE_SIZE, hàng đợi request cũng đầy và client chặn ở put() [C-S16-009]. Hai bên cùng chờ nhau giải phóng không gian: Squarer chờ client đọc reply, client chờ Squarer nhận request. Deadlock ở message passing vì thế là deadlock trên dung lượng hàng đợi, không phải trên khóa. [chưa xác minh: chưa đủ nguồn độc lập]

Connection pool là cùng một bài toán với đơn vị tài nguyên khác. Trong thí nghiệm 50 request thread, pool 30 connection, mỗi request cần 2 connection cùng lúc, 30 thread giữ một connection và chờ connection thứ hai; không ai nhả connection đang giữ nên pool đứng. Đo 106 run cho thấy deadlock xảy ra thường xuyên, kể cả khi pool tự tăng dần hay đã đầy sẵn; connectionTimeout chỉ phá từng đợt deadlock sau 30 giây chứ không ngăn nó tái hình thành [C-S16-020]. Công thức an toàn tối thiểu là pool size = Tn × (Cm − 1) + 1, với 50 thread và 2 connection là 51; đo ở đúng 51 cho 0 deadlock trong 15 run, còn ở 50 có 9/15 run deadlock [C-S16-021]. Kích thước pool vì thế là biên an toàn tính được, không chỉ là kinh nghiệm.

Ngược lại, nếu hàng đợi không giới hạn thì put() không bao giờ block và deadlock kiểu này biến mất, nhưng đổi lấy việc tích lũy message trong bộ nhớ và mất tín hiệu áp lực ngược (xem chương S21) [C-S16-024]. Nếu đặt timeout thay vì chờ vô hạn, deadlock biến thành exception phải retry - đúng là điều MIT gợi ý - nhưng retry có thể lặp lại nếu chu trình chưa bị phá [C-S16-009]. [chưa xác minh: chưa đủ nguồn độc lập]

### Database row lock tạo deadlock khi thứ tự cập nhật khác nhau như thế nào?

Database là nơi deadlock hiện ra rõ nhất vì row lock được acquire ngầm. Một UPDATE hoặc SELECT ... FOR UPDATE tự khóa các row liên quan; lập trình viên không gọi lock API nào nhưng hệ vẫn có tài nguyên bị giữ [C-S16-012]. Vì vậy câu không có mutex thì không deadlock sai ngay cả trong code chỉ có SQL [C-S16-025]. Row lock là mutex ẩn do engine quản lý, và thứ tự acquire do kế hoạch thực thi quyết định chứ không do ý định của người viết.

Ví dụ Animals/Birds của MySQL 8.4 diễn ra theo hai bước: client A giữ S lock trên row Animals, client B giữ S lock trên row Birds; sau đó B UPDATE Animals (chờ X lock) và A UPDATE Birds (chờ X lock) - hai transaction cùng nâng cấp khóa theo chiều ngược nhau, InnoDB trả ERROR 1213 và rollback một transaction [C-S16-017]. SHOW ENGINE INNODB STATUS ghi lại HOLDS và WAITING của từng transaction, tức là chính đồ thị chờ. Khi tắt deadlock detection, InnoDB dựa vào innodb_lock_wait_timeout thay vì phát hiện chu trình, nên độ trễ phục hồi phụ thuộc timeout [C-S16-018]. Detection vì thế đổi thời gian chờ từ vô hạn thành ngắn.

PostgreSQL cũng gặp đúng tình huống đó và cũng tự phát hiện. Hai transaction UPDATE hai row theo thứ tự ngược có thể tạo chu trình hoàn toàn tự động [C-S16-012]. Nhưng server không kiểm tra mỗi lần chờ: deadlock_timeout mặc định là 1 giây vì kiểm tra khá đắt; hết thời gian đó nó mới dò và abort một transaction [C-S16-019]. Transaction nào bị abort rất khó đoán, nên ứng dụng không được giả định - đây là lý do retry là phần bắt buộc của giao thức, không phải tùy chọn [C-S16-019] [C-S16-033]. Đổi lại, engine chọn detect-and-recover vì không biết trước lock nào sẽ được acquire; cái giá là công việc đã làm trong transaction nạn nhân bị bỏ và phải làm lại [C-S16-022].

Nếu mọi transaction luôn acquire lock theo cùng một thứ tự toàn cục thì chu trình không thể hình thành, và đây vẫn là khuyến nghị chính của cả hai hệ quản trị [C-S16-022] [C-S16-029]. Nhưng trong hệ thật, thứ tự này khó giữ vì đường thực thi phụ thuộc dữ liệu, nên detect-and-recover tồn tại như lưới an toàn.

### Vì sao không cần khóa lồng nhau để có chu trình chờ?

Cơ chế chung của deadlock không nói gì về mutex [C-S16-005] [C-S16-034]: nó chỉ cần một tác nhân giữ tài nguyên, chờ tài nguyên khác, và không bị tước tài nguyên đang giữ [C-S16-005]. Bất kỳ thao tác block nào cũng tạo cạnh chờ: Future.get/join chờ task, getConnection chờ connection, put chờ slot hàng đợi, receive chờ reply message [C-S16-011]. Câu hỏi đúng vì thế là ai đang giữ thứ tôi chờ, và người đó chờ gì.

Go là ví dụ tốt cho giới hạn của việc dò tự động: runtime chỉ kết luận deadlock toàn chương trình khi không còn M nào chạy và mọi timer heap rỗng; một chu trình cục bộ giữa vài goroutine không bị báo nếu goroutine khác vẫn chạy, vì mutex của Go không gắn chủ sở hữu nên không dựng được cạnh chờ. Nguồn duy nhất cho chi tiết này là sách Under the Hood ở mức T3, nên phần này chưa xác minh đầy đủ - nó nhất quán với hành vi thực tế nhưng cần đối chiếu source runtime gốc [C-S16-013]. Điều rút ra vẫn vững: detector toàn cục không thay thế được phân tích chu trình cục bộ.

Về mặt lịch sử, khung phân tích này không mới: Coffman, Elphick và Shoshani hệ thống hóa bốn điều kiện và đồ thị chờ trong khảo sát năm 1971 [C-S16-028], còn Dijkstra đề xuất thứ tự phân cấp tài nguyên cũng năm 1971 như cách phá chờ vòng tròn [C-S16-029]. Những gì thay đổi sau nửa thế kỷ là loại tài nguyên: từ process và thiết bị trong hệ điều hành đa chương trình sang worker thread, hàng đợi hữu hạn và row lock trong dịch vụ hiện đại; ForkJoinPool xuất hiện từ Java 7, còn libuv đưa threadpool toàn cục vào event loop của Node.js [C-S16-030]. Điều này cho thấy lý thuyết đứng yên còn bề mặt áp dụng mở rộng.

Trong code bất đồng bộ, cạnh chờ thường nằm ở continuation. Một thread gọi .Result giữ thread pool trong khi continuation sau await cần chính một thread pool khác để chạy; .NET thêm thread chậm (1-2 thread mỗi giây sau giai đoạn đầu) nên starvation vẫn xảy ra dù pool tự điều chỉnh [C-S16-016] [C-S16-026]. Không có detector nào báo deadlock ở đây - chỉ có counter thread tăng dần, CPU thấp và latency tăng [C-S16-026]. Đây là lý do phải xem thread dump và trạng thái chờ, chứ không chỉ nhìn lỗi.

Tóm lại, chu trình chờ là thuộc tính của đồ thị phụ thuộc, không phải của API khóa [C-S16-002]. Bể luồng, hàng đợi, pool connection và database đều là những cách khác nhau để nói tài nguyên hữu hạn bị giữ trong khi chờ. Ai hiểu điều này sẽ đi tìm tài nguyên bị giữ thay vì đi tìm lệnh lock.

## Bảng so sánh hoặc ma trận

Bảng: So sánh deadlock theo loại tài nguyên ẩn trong bốn môi trường.

| Môi trường | Tài nguyên bị giữ | Ai chờ ai | Detector có sẵn? | Phục hồi | Dấu hiệu |
|---|---|---|---|---|---|
| Bể luồng | worker | task cha chờ task con [C-S16-014] | Không; chỉ thread dump hoặc counter [C-S16-031] | timeout hoặc treo | thread tăng, CPU thấp, latency tăng [C-S16-026] |
| Hàng đợi hữu hạn | slot hàng đợi | producer chờ chỗ, consumer chờ message [C-S16-009] (chưa xác minh) | Không | timeout, drop, hoặc treo | pipeline đứng, queue đầy [C-S16-009] (chưa xác minh) |
| Connection pool | connection | thread chờ connection thứ hai [C-S16-020] | Không; metric active=max, idle=0 [C-S16-020] | connectionTimeout phá từng đợt [C-S16-020] | timeout sau 30 s, deadlock tái hình thành |
| Database | row hoặc table lock | transaction chờ lock của transaction khác [C-S16-012] | Có: wait-for graph [C-S16-017] [C-S16-019] | rollback nạn nhân, retry [C-S16-022] | ERROR 1213 hoặc deadlock detected, retry |
| Continuation async | thread pool | continuation chờ thread đang bị block [C-S16-016] | Không | chờ thread mới | latency tăng, thread tăng [C-S16-026] |

Cột quyết định là cột detector: chỉ database có cơ chế phát hiện chu trình và phục hồi tự động; các môi trường còn lại biến deadlock thành treo hoặc timeout, nên kỹ năng thiết kế và quan sát thay thế cho detector [C-S16-031]. Cột ai chờ ai cho thấy mọi dòng đều có cùng cấu trúc giữ-chờ; khác nhau chỉ ở tài nguyên và khả năng phá chu trình.

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là quan sát: thread dump cho thấy thread bị block nhưng không cho biết ai giữ tài nguyên mà nó chờ, nên chẩn đoán phải ghép nhiều nguồn [C-S16-031]. Thứ hai là độ trễ phát hiện: database chỉ kiểm tra sau deadlock_timeout và việc kiểm tra khá đắt, nên tăng timeout giảm lãng phí nhưng làm báo lỗi chậm hơn [C-S16-019]. Thứ ba là cấu hình: công thức pool size chỉ đúng khi biết Tn và Cm - con số khó biết chính xác trong ứng dụng nhiều tầng - và biên an toàn có thể lớn hơn sức chứa database [C-S16-021]. Thứ tư là phục hồi: timeout biến deadlock thành bão lỗi và deadlock có thể tái hình thành ngay, như trường hợp pool cần 331 giây để dùng lại được sau một đợt burst [C-S16-020]. Rủi ro lớn nhất là suy rộng từ một lab nhỏ: số đo connection pool đến từ một laptop với database cục bộ, nên là bằng chứng cơ chế chứ không phải benchmark tuyệt đối [C-S16-020].

## Điều chỉnh nhận thức

Hiểu biết trước đây - deadlock là lỗi của mutex - cần sửa thành: deadlock là lỗi của chu trình giữ-chờ trên bất kỳ tài nguyên hữu hạn nào [C-S16-001] [C-S16-003]. Hiểu biết khác cũng phải sửa: async/await không tự động hết deadlock; nó chỉ bỏ block khi toàn chuỗi dùng await, còn .Result hay .Wait vẫn tạo chu trình [C-S16-026]. Và code không có lock không có nghĩa database không khóa, vì row lock do engine acquire ngầm [C-S16-012]. Câu hỏi còn mở là làm sao phát hiện chu trình cục bộ trong hệ lớn, khi Go mới dò được deadlock toàn cục [C-S16-032]. Liệu ta có thể dựng một đồ thị chờ xuyên thread pool, mailbox và database để thấy một chu trình duy nhất trải trên nhiều tầng? Đó là hướng cho chương sau về bể luồng và trộm việc.
