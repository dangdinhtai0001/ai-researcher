# S24 — Áp lực ngược thất bại: hàng đợi vô hạn, OOM và độ trễ bùng nổ

<!-- drp-meta: profile=report kind=deep_dive -->

Chương này đi theo một câu hỏi hẹp: khi một hệ mất áp lực ngược (backpressure), cái chết của nó diễn ra theo thứ tự nào - hàng đợi phình trước, độ trễ nổ trước, hay tiến trình bị OOM trước? Câu trả lời không phải một danh sách lỗi rời rạc mà là một vòng phản hồi: mỗi bước làm bước sau dễ xảy ra hơn, và đó là lý do cùng một lượng tải nhỏ có thể đánh sập một hệ đã ở gần ngưỡng.

## Câu hỏi của nhánh

Khi hàng đợi không còn bị chặn trên, hệ suy sụp theo trình tự nào: độ trễ tăng trước hay bộ nhớ cạn trước, và vì sao retry cùng timeout biến một sự cố ngắn thành trạng thái quá tải tự duy trì?

## Phân tích chi tiết

### Độ trễ tăng làm tốc độ phục vụ giảm ra sao?

Định luật Little (Little's law) nói rằng số việc đồng thời trong hệ bằng tốc độ đến nhân thời gian mỗi việc nằm lại. Hệ quả với một bể luồng (thread pool) cố định rất trực tiếp: nếu mỗi request mất 100 ms và hệ nhận 100 msg/s thì trung bình chỉ cần 10 thread; nhưng khi độ trễ tăng lên 10 s - chẳng hạn vì một dependency chậm đi - cùng lưu lượng đó cần tới 1.000 thread để giữ nguyên tốc độ [C-S24-006]. Vượt quá số thread có thật, hệ không còn khả năng giữ tốc độ: request mới xếp hàng lâu hơn, tốc độ phục vụ hữu ích giảm dù CPU vẫn bận. Điều này cho thấy độ trễ không phải triệu chứng phụ mà là biến điều khiển của throughput.

Vòng xoáy tiếp tục vì hàng đợi chỉ hấp thụ chênh lệch chứ không sinh công suất. Khi tốc độ đến vượt tốc độ xử lý, backlog tích lũy; sau khi cơn lốc qua đi, thời gian xả backlog có thể dài hơn nhiều so với chính sự cố đã gây ra nó [C-S24-005]. Nói cách khác, hàng đợi chỉ chuyển khoản nợ tốc độ thành khoản nợ thời gian, và khoản nợ đó lại làm request mới chờ lâu hơn.

Điều thường bị bỏ sót là thêm bộ đệm không sửa được mất cân bằng bền vững: nó chỉ làm phẳng burst. Nếu tốc độ đến trung bình vẫn cao hơn tốc độ xử lý, mọi kích thước bộ đệm chỉ hoãn sụp đổ và làm tăng độ trễ trên đường tới đó [C-S24-015]. Nếu đổi giả thiết - traffic giảm xuống dưới công suất - backlog sẽ thoát, nên buffer có ích đúng trong cửa sổ chênh lệch tạm thời, không phải chênh lệch thường trực.

### Hàng đợi vô hạn che giấu điều gì cho đến khi OOM?

Áp lực ngược là cơ chế điều tiết để nguồn nhanh không nhấn chìm đích xử lý: phía nhận không bị buộc đệm lượng dữ liệu tùy ý, nhờ đó hàng đợi giữa các luồng có thể được giữ hữu hạn [C-S24-001]. Hàng đợi không giới hạn không xóa bỏ mất cân bằng tốc độ; nó hấp thụ phần dư vào bộ nhớ, nên khi tốc độ đến nhanh hơn tốc độ xử lý thì độ trễ và bộ nhớ cùng tăng đến khi tài nguyên cạn [C-S24-002].

Java là ví dụ gọn: các factory tiện dụng newFixedThreadPool và newSingleThreadExecutor chạy trên hàng đợi không giới hạn chia sẻ, còn newCachedThreadPool là bể luồng không giới hạn [C-S24-009]. Với hàng đợi không giới hạn trong ThreadPoolExecutor, maximumPoolSize gần như vô hiệu vì executor luôn ưu tiên xếp hàng thay vì tạo thread mới, và work queue có thể tăng vô hạn khi tốc độ đến nhanh hơn tốc độ xử lý [C-S24-010]. Một pool cấu hình 200 thread vì thế có thể chỉ chạy đúng số core thread trong khi hàng nghìn task nằm chờ.

Node.js cho thấy cùng cơ chế ở tầng stream. write() trả về false khi bộ đệm đạt hoặc vượt highWaterMark hay khi hàng đợi ghi đang bận; bên ghi phải dừng và chờ sự kiện 'drain' trước khi ghi tiếp [C-S24-003]. Nhưng highWaterMark là ngưỡng báo chứ không phải giới hạn cứng: stream vẫn nhận chunk sau khi write() trả false, và nếu bên ghi tiếp tục thì Node.js đệm tới khi bộ nhớ tối đa bị dùng hết rồi hủy tiến trình [C-S24-004]. Bỏ qua giá trị trả về của write() hoặc push(), hay ghi tiếp sau false mà không chờ 'drain', chính là cách bộ đệm tăng không kiểm soát; tài liệu Node.js khuyến nghị không push khi chưa được hỏi và không write sau false [C-S24-016].

Số liệu đo trong chính tài liệu Node.js cho thấy hậu quả: cùng pipeline gzip, bản tôn trọng write() dùng RSS tối đa khoảng 87,81 MB, bản bỏ qua giá trị trả về dùng khoảng 1,52 GB [C-S24-007]. GC cũng lệch theo cùng hướng - bản chuẩn chạy khoảng 75 lần mỗi phút với sweep ngắn, bản sửa chỉ 36 lần nhưng sweep dài hơn [C-S24-008]. Điều này cho thấy hàng đợi vô hạn không phải van an toàn mà là nơi vấn đề được đổi từ throughput sang bộ nhớ, và cái giá bộ nhớ đó còn kéo theo cả hiệu năng GC. Một con số cụ thể cho phía độ trễ: nếu hàng đợi dài gấp 10 lần số thread và mỗi request cần 100 ms, request khi hàng đợi đầy mất khoảng 1,1 s, phần lớn là chờ (chưa xác minh: mới có một nguồn T2) [C-S24-011].

### Vì sao timeout hàng loạt làm hệ suy sụp nhanh hơn?

Timeout là công cụ hai lưỡi. Đặt quá dài, nó giữ tài nguyên cho request có thể không bao giờ xong; đặt quá ngắn, nó tăng tải backend và độ trễ do retry, và khi mọi request bắt đầu retry thì một gia tăng nhỏ latency có thể thành outage toàn phần [C-S24-017]. Timeout vì thế là tham số điều khiển tải, không chỉ là giới hạn chờ: nó quyết định bao nhiêu công việc bị bỏ và bao nhiêu công việc được nhân bản.

Retry khi lỗi do quá tải là 'ích kỷ': nó làm tăng tải lên hệ đang yếu và có thể trì hoãn phục hồi; với stack 5 tầng và 3 lần thử mỗi tầng, tải lên database có thể nhân lên 243 lần [C-S24-018]. Vì vậy retry cần ngân sách: Google SRE dùng tối đa 3 lần thử mỗi request và tỷ lệ retry mỗi client dưới 10%, cắt mức khuếch đại từ khoảng 3 lần xuống khoảng 1,1 lần, và nên retry ở đúng một tầng của stack [C-S24-019]. Nếu không đặt ngân sách, mỗi tầng tự retry sẽ nhân chéo với nhau thay vì cộng lại.

Thiếu jitter làm retry đồng bộ hóa: các client lỗi cùng lúc quay lại cùng lúc. Mô phỏng của AWS cho thấy full jitter giảm hơn một nửa số call với 100 client tranh chấp so với exponential backoff không jitter (chưa xác minh: hai trang cùng domain AWS) [C-S24-020]. Đây là lý do jitter không phải chi tiết trang trí mà là phần của giao thức áp lực ngược phía client.

Đây là cơ chế của metastable failure: trạng thái quá tải vĩnh viễn với goodput cực thấp, khi một trigger tạm thời khởi động sustaining effect - thường là retry - khiến hệ vẫn kẹt sau khi trigger biến mất [C-S24-028]. Vòng lặp GC minh họa điều đó: hàng đợi cao làm cấp phát bộ nhớ nhiều, GC lâu hơn, xử lý chậm đi, hàng đợi lại cao hơn; heap lớn hơn làm giảm vulnerability nhưng không loại bỏ metastability [C-S24-030]. Trong 21 sự cố metastable công khai được phân tích, hơn 50% được duy trì bởi retry policy, outage kéo dài 1,5-73,53 giờ (phổ biến 4-10 giờ) (chưa xác minh: một nguồn T2) [C-S24-029].

Vì trigger không còn là nguyên nhân duy nhất, phục hồi thường cần giảm tải chủ động - throttle hoặc drop ở cả client lẫn server - thay vì chờ trigger biến mất [C-S24-031]. Nếu chỉ sửa lỗi ban đầu mà không giảm tải, hệ có thể ở lại trạng thái xấu; đó là điểm khác biệt giữa sự cố thông thường và metastable failure.

### Các lựa chọn thay thế đánh đổi điều gì khi hàng đợi đầy?

ThreadPoolExecutor đưa ra ba chiến lược và mỗi chiến lược trả giá ở chỗ khác: hàng đợi không giới hạn làm phẳng burst nhưng có thể phình vô hạn; hàng đợi có giới hạn với pool hữu hạn chống cạn tài nguyên nhưng khó tinh chỉnh và có thể làm throughput thấp giả tạo; direct handoff tránh lockup nhưng cần maximumPoolSize lớn hoặc phải từ chối [C-S24-012]. Nếu chọn hàng đợi có giới hạn, CallerRunsPolicy là phản hồi đơn giản: thread gọi execute tự chạy task khi hàng đợi đầy, làm chậm tốc độ submit thay vì nhận thêm việc [C-S24-013].

Hành vi khi đầy không chỉ là chặn hay không: có thể chặn producer, bỏ phần tử đầu, cuối hoặc mới nhất, hoặc làm stream thất bại - mỗi lựa chọn hy sinh thứ khác nhau; Akka Streams định nghĩa rõ các OverflowStrategy này [C-S24-014]. Chặn giữ dữ liệu nhưng chiếm thread; bỏ giữ độ trễ nhưng mất dữ liệu; fail giữ tính toàn vẹn nhưng đẩy lỗi lên trên. Không có lựa chọn miễn phí, chỉ có lựa chọn phù hợp với thứ không được phép vi phạm. Cách đặt vấn đề này cũng không mới: mẫu producer-consumer với wait/notifyAll đã là áp lực ngược đồng bộ [C-S24-021], còn Reactive Streams sau đó chuẩn hóa request(n) cho biên bất đồng bộ [C-S24-022].

Chặn producer khi đầy là phản hồi tự nhiên, nhưng nếu nó chặn request người dùng cuối thì người dùng phải chờ; Google SRE vì thế khuyến nghị nhiều hệ thống nên shed tải ở biên khi server gần quá tải thay vì để mọi thứ xếp hàng [C-S24-025]. Điều này cho thấy lựa chọn không nằm giữa có hay không backpressure, mà giữa backpressure ở đâu và ai phải chịu độ trễ.

### Dấu hiệu sớm nào cần giám sát?

Độ sâu hàng đợi một mình đánh lừa: nó không cho biết request đã chờ bao lâu và có thể bị làm nhiễu bởi retry. Cách đo tốt hơn là thời gian chờ hoặc tuổi request: AWS dùng AgeOfFirstAttempt để tách backlog thật khỏi retry gây nhiễu, còn SRE khuyến nghị xem phân bố latency chứ không chỉ trung bình [C-S24-033]. Cả hai tránh trung bình vì nó che mất đuôi, và tránh độ sâu hàng đợi vì nó không cho biết ai đang chờ bao lâu.

Các tín hiệu nên theo dõi cùng lúc: độ sâu hàng đợi tăng đều, tỷ lệ retry, số request vượt deadline, p99 và p999 tăng trong khi throughput phẳng, số request in-flight chạm trần bể luồng, và thời gian GC tăng [C-S24-030] [C-S24-033]. Một biện pháp giảm tải phía client là adaptive throttling: mỗi client theo dõi requests/accepts trong hai phút và tự loại bớt request cục bộ khi requests vượt K lần accepts, mặc định K=2 (chưa xác minh: một nguồn T2) [C-S24-036]. Điểm chung của các tín hiệu này là chúng đo áp lực và tuổi công việc, không chỉ đo mức bận.

Như vậy, chuỗi suy sụp có thể đọc ngược từ các tín hiệu: độ trễ và tuổi request tăng trước, retry và deadline-miss theo sau, rồi hàng đợi, bộ nhớ và GC cùng tăng khi goodput đã giảm [C-S24-028] [C-S24-033]. Câu hỏi tiếp theo là những cơ chế lập lịch và vòng lặp sự kiện bên dưới làm chuỗi này nhanh hay chậm ra sao.

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách xử lý khi hàng đợi đầy, theo cùng bộ tiêu chí.

| Tiêu chí | Không giới hạn | Có giới hạn, chặn producer | Có giới hạn, bỏ bớt | Có giới hạn, từ chối hoặc fail |
|---|---|---|---|---|
| Bộ nhớ | Không chặn trên, tăng đến OOM [C-S24-002] | Bị chặn bởi sức chứa [C-S24-012] | Bị chặn bởi sức chứa [C-S24-012] | Bị chặn bởi sức chứa [C-S24-012] |
| Độ trễ | Tăng không giới hạn [C-S24-002] | Producer chờ, consumer giữ nhịp [C-S24-014] | Giữ độ trễ, mất dữ liệu [C-S24-014] | Giữ độ trễ, trả lỗi [C-S24-014] |
| Mất dữ liệu | Không mất cho tới khi crash | Không | Có | Không, nhưng lỗi |
| Tác động producer | Gần như không | Bị chặn [C-S24-014] | Được báo ngược [C-S24-014] | Nhận lỗi [C-S24-012] |
| Hợp khi | Burst ngắn, không có SLO độ trễ | Cần giữ dữ liệu, producer chấp nhận chờ | Dữ liệu cũ hoặc không quan trọng | Cần bảo vệ hệ, client biết backoff |

Đoạn sau bảng: tiêu chí quyết định là mục tiêu nào không được vi phạm. Nếu SLO là độ trễ, hàng đợi vô hạn là lựa chọn tồi vì nó biến quá tải thành chờ đợi [C-S24-015]; nếu dữ liệu không được mất, chặn hoặc từ chối tốt hơn bỏ [C-S24-014]. Bảng này cũng giải thích vì sao cấu hình mặc định quan trọng: nó chọn hộ một dòng.

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là tinh chỉnh: kích thước hàng đợi phụ thuộc bối cảnh - traffic ổn định nên giữ hàng đợi nhỏ so với bể luồng, traffic bursty cần kích thước theo tốc độ xử lý và độ lớn burst (chưa xác minh: một nguồn T2) [C-S24-027]. Rủi ro thứ hai là metastability: không có cấu hình quản lý tải hoàn hảo và chống các dạng chưa biết vẫn là bài toán mở [C-S24-026], trong khi vòng lặp GC cho thấy bộ nhớ và độ trễ có thể tự nuôi nhau [C-S24-030]. Thứ ba là các hệ nằm ngoài tầm kiểm soát: load shedding có thể tương tác xấu với load balancing và autoscaling vì node shed nhiều request bị hiểu là rẻ nên bị dồn thêm tải (chưa xác minh: một nguồn T2) [C-S24-032]. Cuối cùng, backlog dài kéo dài thời gian phục hồi hơn cả sự cố (chưa xác minh: một nguồn T2) [C-S24-034], nên một sự cố ngắn có thể thành outage dài. Các con số đánh dấu chưa xác minh chỉ có một nguồn T2, cần kiểm chứng lại trên hệ thật.

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ là hàng đợi là van an toàn và có buffer thì hệ chịu được burst. Nhánh này cho thấy điều ngược lại: buffer chỉ mua thời gian, không mua công suất [C-S24-015], và hàng đợi vô hạn chỉ chuyển quá tải thành OOM cùng độ trễ bùng nổ [C-S24-002]. Một điều chỉnh thứ hai: backpressure bằng cách chặn producer là chưa đủ; với request người dùng, shed tải có thể là phản hồi đúng hơn [C-S24-025], còn trong pipeline nội bộ, chặn với hàng đợi có giới hạn lại giữ được dữ liệu [C-S24-014]. Điều vẫn mở là làm sao phát hiện một hệ đang bước vào metastable failure trước khi goodput sụp; đây là câu hỏi dẫn sang phần bàn về event loop và các cơ chế phát hiện quá tải ở những chương sau [C-S24-026].
