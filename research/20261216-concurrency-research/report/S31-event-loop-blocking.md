# S31 — Event loop bị chặn: CPU-bound và I/O đồng bộ

<!-- drp-meta: profile=report kind=deep_dive -->

Chương này đi sâu vào một dạng sự cố tinh vi: server không hề bị deadlock, không mất kết nối, CPU có thể chỉ ở mức vừa phải, nhưng mọi request đều chậm dần đều vì vòng lặp sự kiện (event loop) đang bận chạy một đoạn mã. Điểm mấu chốt là phân biệt được hai câu chuyện thường bị gộp làm một: một callback chiếm thread của loop quá lâu, và một tác vụ blocking chiếm hết bể luồng khiến các tác vụ khác xếp hàng. Cả hai đều biểu hiện ra ngoài gần như nhau — độ trễ tăng, timer trễ, health check timeout — nhưng nguyên nhân và cách chữa khác nhau [C-S31-001][C-S31-003].

## Câu hỏi của nhánh

Vì sao một đoạn tính toán nặng, hoặc một lời gọi I/O đồng bộ, lại làm cả server đứng trong khi máy vẫn còn nhiều nhân CPU rảnh? Câu hỏi này tách thành ba phần: (1) việc chạy callback tuần tự trên một thread gây ra hệ quả gì khi một callback chậm, (2) libuv đẩy loại việc nào sang bể luồng và loại nào giữ lại trên loop, và (3) dấu hiệu nào đo được để chỉ ra loop đang bị chặn thay vì chỉ chậm do mạng [C-S31-002].

## Phân tích chi tiết

### Event loop xử lý callback tuần tự nghĩa là gì khi một callback chậm?

Event loop là một vòng lặp lấy từng task (hoặc job) ra khỏi hàng đợi và chạy nó. Điều quan trọng nhất nằm ở tính tuần tự: mỗi task chạy đến khi hoàn tất (run-to-completion), nghĩa là bên trong một callback, vòng lặp không thể chen vào chạy callback khác. Không có preemption như với thread do hệ điều hành quản lý; JavaScript không có cơ chế bị ngắt giữa chừng để nhường cho task khác. Hệ quả trực tiếp là thời gian thread bị chiếm đúng bằng thời gian đồng bộ của callback, bất kể callback đó đang chờ gì [C-S31-004].

Vì chỉ có một thread, mọi thứ xếp sau callback chậm đều phải chờ: timer đến hạn, sự kiện socket đã sẵn sàng, request mới vừa kết nối, cả callback `setImmediate` lẫn microtask. Đây là head-of-line blocking kinh điển: độ trễ của một việc ngắn không do việc đó quyết định mà do việc dài nhất đang chạy trước nó quyết định, kể cả khi CPU còn nhàn rỗi hoàn toàn [C-S31-002]. Một ví dụ có số liệu nằm ngay trong tài liệu Node.js: một timer 100 ms có thể chạy ở 105 ms nếu một callback I/O mất 10 ms chen vào trước khi loop quay lại phase timers [C-S31-011]. Điều này cho thấy độ trễ quan sát được là tổng của các đoạn chặn nối tiếp, nên một đoạn 1 giây đủ làm mọi request đang chờ trễ thêm 1 giây, chứ không phải trung bình cộng.

Còn một tầng nữa: sau mỗi task, loop xử lý hết microtask queue trước khi lấy task kế tiếp. Vì hàng đợi được rút tới khi rỗng, một chuỗi vi tác vụ (microtask) tự sinh liên tục có thể trì hoãn I/O và timer vô hạn — trong Node.js, đệ quy `process.nextTick()` là ví dụ được tài liệu cảnh báo là làm cạn kiệt I/O [C-S31-005]. Trên trình duyệt, việc render và xử lý input cũng chỉ có cơ hội chen vào giữa các task; task dài hơn 50 ms đã được xem là long task và phần vượt 50 ms là blocking period, trong đó tương tác người dùng không được xử lý [C-S31-013]. Nếu đổi một callback dài 200 ms thành bốn callback 50 ms, các task khác có cơ hội chen vào giữa chúng — đó chính là cơ sở của kỹ thuật partition ở phần bảng. Nhưng trước khi bàn cách chia nhỏ, cần hiểu libuv đẩy việc gì ra khỏi thread của loop.

### libuv đẩy việc gì sang thread pool?

libuv giữ thread của loop cho I/O mạng: socket được đặt non-blocking và được poll bằng epoll trên Linux, kqueue trên BSD/macOS, IOCP trên Windows. Khi không có sự kiện nào, `epoll_wait` chặn chính thread đang gọi nó cho tới khi có sự kiện hoặc hết timeout [C-S31-023]. Bể luồng (thread pool) chỉ nhận những việc không có primitive bất đồng bộ tương ứng: thao tác file system, `getaddrinfo`/`getnameinfo`, và code người dùng gửi qua `uv_queue_work` [C-S31-008]. Ở tầng Node.js, bể công nhân (worker pool) này phục vụ danh sách API gồm fs bất đồng bộ (trừ FSWatcher và các bản sync), `dns.lookup()`, một số API crypto như pbkdf2/scrypt/randomBytes và zlib bất đồng bộ [C-S31-026].

Sự phân chia này giải thích vì sao I/O file bất đồng bộ không miễn phí: nó vẫn là I/O blocking, chỉ được che bằng một luồng khác. Bể luồng mặc định chỉ có 4 luồng, dùng chung toàn cục cho mọi event loop, và có thể tăng bằng `UV_THREADPOOL_SIZE` tới tối đa 1024 [C-S31-009]. Khi bốn tác vụ file chậm cùng chạy, tác vụ thứ năm phải chờ dù event loop hoàn toàn rảnh; mỗi task dài làm giảm kích thước hiệu dụng của bể cho tới khi nó xong. Đây là điểm nhiều người bỏ sót: độ trễ có thể tăng vì bể luồng cạn chứ không phải vì loop bận JavaScript [C-S31-009].

Ngược lại, các API đồng bộ như `fs.readFileSync`, crypto/zlib bản sync hay `child_process` sync không đi qua bể luồng mà chạy thẳng trên thread của loop, nên chặn mọi thứ trong suốt thời gian thực thi; tài liệu Node.js khuyến cáo không dùng chúng trong request path của server [C-S31-017]. Khi cần đẩy việc CPU-bound đi nơi khác, worker thread hoặc process là lựa chọn, nhưng phải trả chi phí khởi tạo và serialize dữ liệu qua ranh giới; với công việc I/O-intensive, I/O bất đồng bộ sẵn có thường hiệu quả hơn worker [C-S31-014]. Vậy làm sao biết trong một sự cố cụ thể, cái gì đang chặn?

### Dấu hiệu đo được nào chỉ ra loop bị block?

Dấu hiệu trực tiếp nhất là độ trễ của chính vòng lặp: đo khoảng thời gian từ khi hẹn một timer tới khi callback của nó chạy. Timer 100 ms chạy ở 105 ms cho thấy loop trễ 5 ms [C-S31-011]. Cùng thang đo đó, tài liệu Node.js ghi nhận stringify một object 50 MB mất 0,7 giây và parse lại mất 1,3 giây [C-S31-010]. Ở quy mô hệ thống, chuỗi dấu hiệu thường gặp là event-loop delay tăng, timer trễ, p99 latency tăng, health check timeout, và trong asyncio là log callback chậm hơn 100 ms [C-S31-024]. Điều đáng chú ý là p99 tăng nhanh hơn trung bình: chỉ một phần nhỏ request rơi vào cửa sổ bị chặn nhưng độ trễ của chúng tăng đúng bằng độ dài đoạn chặn, nên nhìn mean dễ đánh giá thấp sự cố.

Trên trình duyệt, ngưỡng tác vụ dài (long task) là 50 ms và blocking period là phần vượt quá 50 ms; đây là thước đo trực tiếp mức độ người dùng phải chờ [C-S31-013]. Với Python asyncio, debug mode ghi log mọi callback chạy lâu hơn 100 ms và `loop.slow_callback_duration` cho phép chỉnh ngưỡng; một hàm CPU 1 giây chạy trên loop làm mọi Task và thao tác I/O khác trễ đúng 1 giây [C-S31-012]. Nhưng các ngưỡng này chỉ là phát hiện triệu chứng: không có cách tổng quát nào tự động biết từ signature rằng một callback sẽ chặn bao lâu, nên profiling và đo đạc vẫn là bắt buộc [C-S31-022].

Một cách phân biệt hữu ích khi điều tra là đối chiếu độ trễ loop với mức CPU của tiến trình. Nếu loop delay cao và CPU của tiến trình cao, giả thuyết hợp lý là một callback CPU-bound đang chiếm thread của loop [C-S31-007]. Nếu loop delay cao nhưng CPU thấp, nhiều khả năng thread đang chờ đâu đó: chờ I/O, chờ bể luồng đã cạn, hoặc chờ một khóa [C-S31-009]. Cả hai trường hợp đều cần profile để xác nhận, nhưng việc phân loại trước giúp thu hẹp công cụ: CPU profile cho trường hợp đầu, còn theo dõi hàng đợi và thời gian chờ của bể luồng cho trường hợp sau [C-S31-022].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các cách đối phó khi event loop bị chặn, theo bốn tiêu chí: mua được gì, trả giá gì, và khi nào nên chọn.

| Cách đối phó | Mua được gì | Trả giá gì | Khi nào chọn |
|---|---|---|---|
| Giữ nguyên việc trên loop | Đơn giản nhất, không ranh giới dữ liệu | Toàn bộ server chờ trong suốt callback [C-S31-004] | Chỉ khi công việc thật sự ngắn và đã được giới hạn đầu vào |
| Partition/yield | Giảm độ trễ tail, loop chen được việc khác [C-S31-015] | Overhead chuyển task, mất lợi ích đa nhân, yield quá dày làm chậm chính công việc [C-S31-015] | Việc dài nhưng không cần song song, hoặc cần ưu tiên tương tác |
| Offload sang worker thread/process | Song song thật cho CPU-bound, tận dụng nhiều nhân [C-S31-014] | Khởi tạo worker, serialize/deserialize dữ liệu qua ranh giới [C-S31-014] | Tính toán nặng, xử lý dữ liệu lớn, mã hoá/giải mã |
| Dựa vào worker pool cho I/O blocking | Không phải viết lại API blocking [C-S31-008] | Bể luồng hữu hạn dùng chung dễ cạn, làm chậm tác vụ khác [C-S31-009] | Khi I/O thật sự blocking và khối lượng được kiểm soát |

Tiêu chí quyết định không phải tốc độ trung bình mà là độ trễ tail của đối tượng nào quan trọng nhất. Nếu mục tiêu là giữ loop phản hồi nhanh cho nhiều client, partition và offload đều tốt hơn giữ nguyên; nếu công việc là I/O blocking khối lượng lớn, việc tăng bể luồng hoặc tách bể riêng có thể là cách rẻ nhất, nhưng đó là đánh đổi bộ nhớ và độ phức tạp vận hành [C-S31-014]. Và với mọi lựa chọn, giới hạn đầu vào vẫn là điều kiện cần để thời gian xấu nhất có thể dự đoán được [C-S31-015].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất trong thực tế là đoạn mã blocking lọt vào request path mà không ai thấy: một lời gọi `readFileSync` trong handler, một biểu thức chính quy có thể bùng nổ, hay một callback CPU nặng nằm trong hàm vốn được coi là đã async. Vì callback async trông giống hệt callback đồng bộ ở chỗ phần thân vẫn chạy trọn trên loop giữa hai lần await, niềm tin rằng đã await là an toàn chính là cạm bẫy phổ biến nhất [C-S31-016]. Hậu quả không chỉ là chậm: nếu kẻ tấn công điều khiển được đầu vào làm callback chạy lâu, đó là con đường tới tấn công từ chối dịch vụ, vì mọi request khác đều bị chặn trong khi thread xử lý đầu vào độc hại [C-S31-009].

Rủi ro thứ hai nằm ở phía đo lường. Một hệ thống có thể đang bị chặn mà CPU tổng của máy vẫn thấp, vì thread loop chờ I/O hoặc chờ bể luồng; chỉ nhìn CPU sẽ kết luận sai là hệ thống khỏe. Ngoài ra, các giải pháp offload cũng có điểm nghẽn riêng: bể luồng cạn, worker pool quá nhỏ so với số nhân, hoặc chi phí serialize lớn hơn phần tính toán được cứu [C-S31-014]. Đây là những giả định cần kiểm chứng bằng thực nghiệm trên workload thật, không phải điều suy ra được từ tài liệu.

## Điều chỉnh nhận thức

Hiểu biết phổ biến trước đây là async đồng nghĩa non-blocking, và nhánh này buộc phải sửa điều đó: async chỉ có nghĩa là kết quả được trả sau, không có nghĩa là thread được nhường trong lúc chờ. Tài liệu Node.js còn phân biệt rạch ròi hơn nữa: *blocking* thường chỉ việc chờ một thao tác non-JavaScript như sync I/O, còn *CPU-intensive* chỉ JavaScript chạy lâu; cả hai đều khiến loop không xử lý được việc khác trong lúc chạy [C-S31-025]. Nói cách khác, thuật ngữ hẹp khác nhau nhưng hậu quả vận hành giống nhau, và người vận hành nên đo độ trễ thay vì tranh luận nhãn.

Điều thứ hai phải sửa là kỳ vọng rằng offload là miễn phí. Worker thread chỉ thật sự giúp khi công việc là CPU-bound đủ lớn để bù chi phí serialize; với I/O-intensive, I/O bất đồng bộ sẵn có thường tốt hơn [C-S31-014]. Câu hỏi vẫn mở là làm sao phát hiện sớm và tự động một callback sẽ chặn bao lâu — hiện tại câu trả lời vẫn là profile, đo event-loop delay và đặt ngưỡng, chứ chưa có công cụ tổng quát [C-S31-022].
