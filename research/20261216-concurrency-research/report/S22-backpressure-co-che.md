# S22 — Cơ chế backpressure: bounded queue, credit, rate limit, load shedding

<!-- drp-meta: profile=report kind=deep_dive -->

Áp lực ngược chỉ có nghĩa khi được hiện thực bằng một cơ chế cụ thể: một hàng đợi có giới hạn, một tín dụng do phía nhận cấp, một hạn mức tốc độ hay một quyết định bỏ việc. Ở mức khái niệm, đó là vòng phản hồi: phía nhận chậm gửi tín hiệu ngược chuỗi để nguồn giảm tốc độ đọc/ghi, nhờ đó buffer không phình vô hạn [C-S22-001]. Chương này đi từ câu hỏi chung đó tới từng họ cơ chế, rồi thu hẹp về tiêu chí chọn cơ chế theo loại luồng dữ liệu.

## Câu hỏi của nhánh

Nhánh này trả lời: bốn cơ chế hàng đợi có giới hạn, credit, rate limit và load shedding khác nhau ở chỗ nào trong cách tạo và truyền áp lực, và với một luồng dữ liệu cụ thể — đồng bộ trong tiến trình, bất đồng bộ qua mạng, hay dòng request nhiều tenant — thì cơ chế nào là lựa chọn đúng? Trọng tâm là tiêu chí quyết định, không phải danh mục API.

## Phân tích chi tiết

### Bounded queue báo áp lực bằng cách nào?

Hàng đợi có giới hạn là dạng áp lực ngược trực tiếp nhất: buffer có sức chứa hữu hạn, nên khi producer nhanh hơn consumer, một thời điểm nào đó lệnh ghi sẽ không còn chỗ. Trong Node stream, `Writable.write()` trả về `false` khi buffer vượt `highWaterMark` hoặc hàng đợi ghi đang bận, và nguồn được kỳ vọng dừng lại chờ sự kiện `'drain'` [C-S22-004]. Điều quan trọng là `highWaterMark` chỉ là ngưỡng phát tín hiệu, không phải trần bộ nhớ cứng: nếu nguồn bỏ qua giá trị `false`, buffer nội bộ vẫn tăng cho tới khi cạn bộ nhớ [C-S22-021].

Với bể luồng, hàng đợi và kích thước pool tương tác theo một thứ tự cố định: khi đã đủ `corePoolSize` thread, task mới xếp hàng; chỉ khi hàng đợi đầy mới sinh thêm thread tới `maximumPoolSize`; khi cả hai đầy, task chuyển cho `RejectedExecutionHandler` [C-S22-003]. Hệ quả là kích thước hàng đợi trở thành tham số quyết định: hàng đợi lớn với pool nhỏ giảm CPU và context switch nhưng làm throughput thấp giả tạo, còn hàng đợi nhỏ thường cần pool lớn hơn, giữ CPU bận nhưng tăng scheduling overhead [C-S22-019].

Chính sách từ chối là nơi hàng đợi hữu hạn biến thành áp lực ngược hoặc thành giảm tải: `CallerRunsPolicy` chạy task trên thread gọi nên làm chậm tốc độ nộp, `AbortPolicy` ném lỗi, `DiscardPolicy` và `DiscardOldestPolicy` bỏ việc [C-S22-005]. Vì vậy cùng một hàng đợi hữu hạn có thể hành xử như van tiết lưu hay như bộ lọc mất dữ liệu, tùy handler [C-S22-032].

Bằng chứng định lượng cho thấy tín hiệu này đáng giá: khi gzip một file khoảng 9 GB qua pipe, tài liệu Node ghi peak RSS 87,81 MB nếu tôn trọng backpressure, so với 1,52 GB nếu bỏ qua giá trị trả về của `write()` [C-S22-016]. Điều này cho thấy giới hạn hữu ích không nằm ở con số `highWaterMark` mà ở việc nguồn có phản ứng với tín hiệu hay không; câu hỏi tiếp theo là tín hiệu đó có thể do phía nhận chủ động cấp thay vì để buffer đầy hay không.

Trong kiến trúc vòng lặp sự kiện kết hợp bể luồng của libuv, network I/O chạy trên thread của vòng lặp còn file I/O, DNS và `uv_queue_work` chạy trên một bể luồng toàn cục có kích thước hạn chế [C-S22-034]. Hàng đợi trước bể luồng vì thế cũng là một hàng đợi có giới hạn cần được đặt kích thước và theo dõi.

### Credit khác semaphore ở điểm nào?

Credit đảo chiều chủ thể cấp phép: thay vì producer ghi tới khi đầy, phía nhận quảng cáo bao nhiêu đơn vị mình sẵn sàng nhận. HTTP/2 hiện thực đúng mô hình đó bằng khung `WINDOW_UPDATE` ở hai mức — cửa sổ từng stream và cửa sổ toàn connection — với cửa sổ khởi tạo 65.535 octet; chỉ DATA frame tiêu thụ credit, các frame điều khiển khác không bị chặn [C-S22-006]. Receiver gửi `WINDOW_UPDATE` khi đã xử lý dữ liệu, và sender không được vượt quá cả hai cửa sổ, nên quyền điều khiển là một chiều từ phía nhận [C-S22-007].

Điểm khác semaphore nằm ở phép cập nhật trạng thái: credit không cộng dồn. Một flow frame đặt link-credit thành giá trị mới, và delivery-count được dùng để đồng bộ trạng thái hai đầu khi transfer và flow chạy song song; semaphore thì ngược lại, `release()` cộng thêm permit vào bộ đếm [C-S22-008]. Semaphore cũng không có khái niệm chủ sở hữu — thread khác có thể release permit đã acquire — và chế độ fair chỉ bảo đảm FIFO cho acquire, trong khi credit do chính receiver quyết định theo năng lực xử lý [C-S22-009].

Trong message queue, credit xuất hiện ở hai dạng. AMQP 0.9.1 dùng prefetch — số message chưa ack tối đa trên mỗi consumer, với giá trị 0 nghĩa là không giới hạn [C-S22-033]. AMQP 1.0 dùng link credit: receiver cấp credit theo nhu cầu và có thể đổi linh hoạt; benchmark của RabbitMQ cho thấy gửi tới hai queue đích đạt throughput gấp 4 lần AMQP 0.9.1, và trong trường hợp cực đoan tốc độ tiêu thụ gấp 73 lần vì flow control theo link không chặn cả connection [C-S22-017].

Ý tưởng credit không mới: theo RabbitMQ, AMQP 1.0 link flow control dường như dựa trên bài báo Credit-Based Flow Control for ATM Networks (1995), nên có thể xem đây là di sản của điều khiển luồng trong mạng viễn thông [C-S22-024]. HTTP/2 flow control hiện hành được đặc tả lại trong RFC 9113 (2022), thay thế RFC 7540; các API thread pool và semaphore của Java đã có từ Java 1.5 [C-S22-025].

Hai bẫy đáng nhớ của credit: endpoint HTTP/2 phải đọc frame ngay khi dữ liệu có sẵn, vì `WINDOW_UPDATE` bị bỏ lỡ có thể gây deadlock, và cửa sổ nhỏ hơn bandwidth-delay product sẽ giới hạn throughput [C-S22-023]. Prefetch hay cửa sổ quá cao dồn message vào bộ nhớ consumer và broker, quá thấp làm giảm throughput [C-S22-020].

### Khi nào bỏ việc (shed) tốt hơn giữ việc?

Giảm tải có chọn lọc là lựa chọn khi không thể giữ thêm việc mà vẫn giữ chất lượng. Load shedding từ chối sớm phần dư để giữ độ trễ thấp cho việc đã nhận; mục tiêu là giữ goodput ổn định khi offered throughput vượt năng lực thay vì để throughput sụp [C-S22-011]. Nói cách khác, bỏ việc là hành vi bảo vệ: server tiếp tục phục vụ đúng năng lực thay vì nhận tất cả rồi chậm cho tất cả.

Lý do khiến giữ việc trở thành lựa chọn tồi là vòng phản hồi dương tính: timeout làm mất công đã làm, client retry, retry ở nhiều tầng khuếch đại tải và có thể gây cascading failure [C-S22-012]. Giới hạn retry là cách chặn vòng đó; Google SRE dùng ngân sách 3 lần thử mỗi request và tỉ lệ retry dưới 10% mỗi client, kèm adaptive throttling dựa trên tỉ lệ requests/accepts trong 2 phút với hệ số K mặc định 2 [C-S22-013].

Bỏ việc không có nghĩa bỏ tùy tiện: khi phải chọn, hệ ưu tiên theo giá trị. SRE gắn bốn mức criticality và từ chối mức thấp trước [C-S22-015]. Kubernetes API Priority and Fairness hiện thực ý tưởng đó ở tầng hạ tầng: tổng concurrency của API server được chia theo nominal concurrency shares cho từng priority level, seat có thể mượn và cho vay, mỗi level chọn Reject (HTTP 429) hay Queue; nhờ vậy một client xấu không bóp nghẹt các flow khác [C-S22-014].

Phân biệt rate limit với giảm tải giúp chọn đúng công cụ: rate limit áp theo khóa khách hàng từ trước khi việc vào hệ, còn giảm tải quyết định theo mức sử dụng thực tế của task khi đã quá tải [C-S22-026]. Rate limiting bảo vệ ứng dụng khỏi tăng tải đột ngột và kiểm soát chi phí; nginx `limit_req` làm phẳng lưu lượng bằng leaky bucket theo khóa, trì hoãn request dư tới hạn burst rồi mới trả lỗi [C-S22-010].

Ở tầng proxy, circuit breaking là dạng giảm tải theo tài nguyên: Envoy giới hạn max connections, max pending requests, max requests và max active retries, mặc định cỡ 1024 connection mỗi cluster, nhằm fail fast và đẩy áp lực ngược xuống thay vì để hàng đợi phình [C-S22-018].

### Mỗi cơ chế phù hợp với luồng dữ liệu nào?

Với luồng đồng bộ trong cùng tiến trình — producer và consumer chia sẻ buffer, có thể chấp nhận chặn — hàng đợi có giới hạn là lựa chọn tự nhiên vì tín hiệu có thể là block hoặc từ chối ngay; thread pool và stream là hai ví dụ [C-S22-030]. Với luồng bất đồng bộ qua mạng, credit phù hợp hơn vì phía nhận cấp quyền từ xa theo năng lực thật, producer không cần biết chi tiết bên kia [C-S22-030].

Với dòng request nhiều tenant hoặc tài nguyên dùng chung bên ngoài, rate limit bảo vệ công bằng và chi phí [C-S22-031]. Khi chính server có nguy cơ quá tải, giảm tải — kể cả ưu tiên theo criticality — bảo vệ goodput [C-S22-031]. Bảng dưới tóm tắt tiêu chí chọn.

## Bảng so sánh hoặc ma trận

Bảng: Bốn cơ chế áp lực ngược theo tín hiệu, vị trí thực thi và cách xử lý phần dư.

| Tiêu chí | Hàng đợi có giới hạn | Credit | Rate limit | Load shedding |
|---|---|---|---|---|
| Tín hiệu | chỗ trống trong buffer; `write()` false hoặc block [C-S22-004] | quyền gửi do receiver cấp [C-S22-006] | hạn mức theo khóa [C-S22-010] | mức sử dụng của task [C-S22-026] |
| Nơi thực thi | trong tiến trình (executor, stream) [C-S22-003] | hai đầu giao thức [C-S22-007] | biên hệ thống, theo key [C-S22-010] | trên server khi quá tải [C-S22-011] |
| Phần dư | chặn hoặc từ chối [C-S22-032] | sender chờ thêm window | trì hoãn tới burst rồi lỗi [C-S22-010] | từ chối sớm [C-S22-011] |
| Phù hợp | pipeline đồng bộ cùng tiến trình [C-S22-030] | luồng message/stream bất đồng bộ [C-S22-030] | nhiều tenant, tài nguyên ngoài [C-S22-031] | bảo vệ chính server [C-S22-031] |
| Rủi ro chính | nguồn bỏ qua tín hiệu; hàng đợi vô hạn [C-S22-021] [C-S22-022] | window/prefetch quá cao hoặc quá thấp [C-S22-020] | burst vượt hạn mức bị trì hoãn/lỗi [C-S22-010] | bỏ nhầm việc quan trọng [C-S22-015] |

Tiêu chí quyết định là loại tín hiệu có thể truyền: nếu producer và consumer cùng tiến trình, độ trễ chặn là chấp nhận được; nếu qua mạng, chỉ credit mới truyền được năng lực nhận mà không chặn cả đường; nếu là nhiều tenant, khóa và hạn mức mới quy định được công bằng; còn khi đã quá tải, giảm tải là cơ chế duy nhất còn giữ được goodput [C-S22-030] [C-S22-031].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất của mọi cơ chế là tín hiệu bị bỏ qua: `highWaterMark` chỉ là ngưỡng, nên producer không phản ứng thì bộ nhớ vẫn cạn [C-S22-021]; hàng đợi không giới hạn làm `maximumPoolSize` vô hiệu và work queue tăng vô hạn [C-S22-022].

Tham số hóa là rủi ro thứ hai: chọn window, prefetch hay credit vẫn phụ thuộc workload; RFC không quy định thuật toán cho `WINDOW_UPDATE` và RabbitMQ khuyến nghị benchmark nhiều giá trị [C-S22-028]. Giá trị quá cao dồn việc vào bộ nhớ, quá thấp giảm throughput [C-S22-020]. Với APF, tăng số queue giảm va chạm nhưng tốn bộ nhớ; cấu hình phải cân bằng bộ nhớ, công bằng, chịu burst và độ trễ xếp hàng [C-S22-029].

Rủi ro hệ thống nằm ở vòng retry và deadlock: retry không giới hạn khuếch đại quá tải [C-S22-012], và HTTP/2 có thể deadlock nếu không đọc frame kịp [C-S22-023]. Các nguồn trong chương mô tả cơ chế ở mức giao thức và vận hành nhưng không đưa ra công thức chọn tham số chung [C-S22-028]; đó là khoảng trống cần đo trong từng hệ cụ thể.

## Điều chỉnh nhận thức

Điều cần sửa là cách nhìn "backpressure = làm chậm producer". Bốn cơ chế đặt giới hạn ở bốn điểm khác nhau [C-S22-002], và không cơ chế nào tự bảo vệ nếu tín hiệu không được tôn trọng [C-S22-021].

Credit không phải semaphore [C-S22-008]; hàng đợi hữu hạn không tự an toàn nếu producer bỏ qua tín hiệu [C-S22-021]; và giảm tải không phải dấu hiệu hệ thất bại mà là cách giữ goodput [C-S22-011]. Câu hỏi còn mở là chọn tham số ban đầu theo công thức nào — hiện chỉ có benchmark và mô hình năng lực [C-S22-028].
