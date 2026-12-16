# S37 — Pool, bounded queue và backpressure

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S36 khép lại ở chỗ rò rỉ tài nguyên là hệ quả của quyền sở hữu mơ hồ. Nhưng có một kiểu cạn tài nguyên khác: giữ đúng tài nguyên trong khi cầu vượt cung - mỗi thread hay kết nối trong pool đều hợp lệ, chỉ là số việc đến nhanh hơn số việc làm xong. Ở kiểu đó, hàng đợi không giới hạn không làm quá tải mất đi mà chỉ chuyển nó thành độ trễ và bộ nhớ tăng dần [C-S37-004], còn backpressure là cơ chế để áp lực ngược về phía nguồn gửi [C-S37-003]. Nhánh này đi theo ba câu hỏi: hàng đợi không giới hạn che giấu điều gì, backpressure lan ngược bằng đường nào, và pool cạn kiệt biểu hiện thành những lỗi gì.

## Câu hỏi của nhánh

Khi tải đến nhanh hơn năng lực xử lý, vì sao hàng đợi không giới hạn thường che giấu quá tải thay vì giải quyết nó - và một pool hữu hạn cùng cơ chế backpressure biến quá tải đó thành tín hiệu đo được như thế nào?

## Phân tích chi tiết

### Pool giới hạn số tài nguyên, nhưng hàng đợi mới là nơi quá tải trú ngụ

Pool tài nguyên là tập tài nguyên - thread, kết nối, object - được tạo sẵn và tái sử dụng, kèm giới hạn số lượng dùng đồng thời để giảm chi phí khởi tạo và kiểm soát tài nguyên; thread pool chỉ là trường hợp quen thuộc nhất, gồm một tập worker thread cộng một hàng đợi công việc [C-S37-001].

Hàng đợi trong pool hầu như không bao giờ trung tính. **Bounded queue** (hàng đợi hữu hạn) có sức chứa tối đa: thao tác chèn chặn khi đầy, thao tác lấy chặn khi rỗng, và API thường có bốn dạng - ném ngoại lệ, trả giá trị đặc biệt, chặn, hoặc chờ có timeout [C-S37-002]. Chính hàng đợi này quyết định pool có phản ứng với quá tải hay không.

Cơ chế phản ứng đó là **backpressure**: phản hồi ngược từ consumer về producer buộc tốc độ sản xuất giảm theo tốc độ xử lý, và Reactive Streams chuẩn hóa nó bằng `request(n)` hoàn toàn bất đồng bộ, không chặn [C-S37-003]. Với ba khái niệm này, câu hỏi trung tâm trở nên cụ thể: nếu hàng đợi không bao giờ đầy thì không kênh nào ở trên hoạt động.

Đó chính xác là điều hàng đợi không giới hạn làm. Nó không làm mất quá tải mà chỉ chuyển nó thành độ trễ tăng dần và bộ nhớ tăng dần: vì không bao giờ đầy, nó không bao giờ từ chối hay báo ngược lên producer [C-S37-004]. Theo **Little's law** (xem chương S38), độ trễ trung bình bằng số việc trong hệ chia thông lượng; khi arrival rate vượt service rate, độ sâu hàng đợi và độ trễ tăng vĩnh viễn [C-S37-005].

### Backpressure lan ngược từ hàng đợi đầy tới cửa sổ TCP

Một hàng đợi hữu hạn đầy sẽ chặn hoặc từ chối producer; khi producer bị chặn, áp lực không dừng ở đó: thread nhận network packet bị chặn, rồi với TCP áp lực tiếp tục qua network buffer phía sender [C-S37-006]. Backpressure vì thế là một chuỗi, không phải một cờ bật tắt.

Ở tầng kernel, TCP đã làm sẵn đúng việc đó bằng cửa sổ nhận quảng cáo: khi buffer nhận đầy, receiver quảng cáo cửa sổ nhỏ dần rồi về zero khiến sender dừng gửi; đây là backpressure với bộ đệm hữu hạn `SO_RCVBUF`/`SO_SNDBUF` [C-S37-007]. Ứng dụng không phát minh ra backpressure từ đầu - nó thừa hưởng cơ chế đã có ở tầng vận chuyển, và chuỗi này chỉ liền mạch khi mọi mắt xích đều hữu hạn, vì một hàng đợi vô hạn ở bất kỳ đâu cũng cắt đứt nó khi producer không bao giờ nhận tín hiệu để dừng [C-S37-004].

### Con số cụ thể: 10 thread, 100 ms mỗi task và cái giá của hàng đợi vô hạn

Ví dụ định lượng làm rõ độ trễ bị giấu: pool 10 thread, mỗi task 100 ms cho năng lực 100 task/s; nếu 200 task/s đến, hàng đợi tăng 100 task/s, sau 10 phút có khoảng 60.000 task chờ và task mới phải chờ khoảng 10 phút trước khi bắt đầu [C-S37-008] (chưa xác minh - con số đến từ một bài blog T3 duy nhất, chưa được đối chiếu với nguồn độc lập).

Con số đó không phải cực đoan: AWS ghi lại rằng một spike ngắn tạo backlog gấp 10 lần năng lực tiêu thụ có thể mất khoảng 300 phút để phục hồi, vì thời gian xử lý backlog tỉ lệ với độ lớn backlog chia cho năng lực dư [C-S37-024]. Điều này cho thấy độ trễ còn kéo dài sau khi tải đã giảm: hàng đợi giữ quá khứ, không phải tương lai.

Hàng đợi hữu hạn không chỉ có trong thread pool. Listen backlog của TCP cũng là một hàng đợi hữu hạn trong kernel: SYN queue đầy thì request bị drop theo `tcp_max_syn_backlog`; accept queue đầy có thể làm kết nối bị reset nếu bật `tcp_abort_on_overflow`, và FreeBSD cho đọc `SO_LISTENQLIMIT`/`SO_LISTENQLEN` để thấy sức chứa cùng độ sâu hiện tại [C-S37-009]. Nếu đổi thread pool sang hàng đợi hữu hạn thì cùng dòng task đó hoặc bị chặn ngay tại producer, hoặc bị từ chối và caller phải quyết định - độ trễ 10 phút biến thành một quyết định ở biên [C-S37-002].

### Khi hàng đợi đầy, mọi lựa chọn chỉ dời chi phí chứ không xóa nó

Khi hàng đợi đầy, chỉ có ba lựa chọn cơ bản: chặn producer, từ chối, hoặc bỏ dữ liệu; mỗi lựa chọn dời chi phí quá tải sang producer, caller hay dữ liệu chứ không xóa nó [C-S37-010]. Đây là lý do câu hỏi đúng không phải làm sao tránh hàng đợi đầy, mà là ai nên trả giá khi nó đầy.

Việc chọn kích thước cũng là đánh đổi chứ không phải tối ưu một chiều: queue lớn với pool nhỏ giảm CPU, tài nguyên OS và context switch nhưng có thể làm throughput thấp giả tưởng; queue nhỏ đòi pool lớn hơn, giữ CPU bận nhưng có thể gây overhead lập lịch không chấp nhận được [C-S37-011]. Nói cách khác, hàng đợi lớn mua sự êm ái bằng độ trễ ẩn, còn hàng đợi nhỏ mua sự thật bằng chi phí chuyển ngữ cảnh.

Một lựa chọn lai là `CallerRunsPolicy`: thread submitter tự chạy task nên không thể submit thêm, tốc độ đầu vào giảm - một dạng feedback control; cái giá là độ trễ của chính caller tăng theo thời gian task [C-S37-012]. Nó tốt khi caller chịu được chậm và tệ khi caller là event loop.

Điều này giải thích vì sao thêm bộ đệm vào hàng đợi không giới hạn chỉ làm failure hiếm hơn nhưng quy mô lớn hơn; backpressure và load shedding cho metrics QoS thật và ít sự cố ban đêm hơn [C-S37-023] (chưa xác minh - cả hai nguồn đều là blog T3 với confidence 0.6, chưa có đo đạc độc lập trong run này).

### Pool cạn kiệt biểu hiện thành OOM, deadlock và thread caller bị chặn

Failure đầu tiên là OOM thay vì rejection: `newFixedThreadPool` dùng `LinkedBlockingQueue` không giới hạn, trông như đã giới hạn nhưng `maximumPoolSize` bị bỏ qua vì queue không bao giờ đầy, nên kết quả là OOM chứ không phải một lỗi từ chối rõ ràng [C-S37-013]. Đây là bẫy tinh vi: API trả về một `ExecutorService` trông đúng đắn, nhưng giới hạn thực sự có hiệu lực chỉ là số thread.

Failure thứ hai là deadlock hoặc starve: nếu task trong pool lại submit task khác rồi chờ kết quả, pool hữu hạn có thể tự khóa vì mọi worker đều đang chờ một task chưa được chạy; ThreadPoolExecutor khuyến nghị direct handoff (`SynchronousQueue`) cho tập request có phụ thuộc nội bộ, và Windows thread pool cũng khuyến cáo loại bỏ phụ thuộc giữa các work item [C-S37-015]. Cái bẫy nằm ở chỗ pool càng nhỏ càng dễ chết, nên giảm pool để tiết kiệm lại tăng rủi ro deadlock.

Failure thứ ba là tác dụng phụ của chính cơ chế chống quá tải: `CallerRunsPolicy` có thể đẩy task nặng vào request thread hoặc event-loop thread, làm chậm hoặc freeze cả những request không liên quan [C-S37-016]. Điều này cho thấy một policy đúng ở nơi này có thể sai ở nơi khác: phải biết caller của pool là ai trước khi chọn.

Failure thứ tư nằm ở phía client của rejection: từ chối mà không kèm backoff gây retry storm, vì client thử lại ngay làm tải tăng thêm thay vì giảm; cách xử lý được đề xuất là trả 503 kèm `Retry-After` và backoff có jitter [C-S37-014] (chưa xác minh - confidence chỉ 0.6 với hai nguồn T3). Như vậy từ chối lịch sự còn quan trọng hơn từ chối nhanh.

### Từ LinuxThreads tới Reactive Streams: ba thời đại của cùng một ý tưởng

Phần thread của câu chuyện đã đi một chặng dài. Trên Linux, glibc chuyển từ LinuxThreads - có manager thread và không đúng POSIX - sang NPTL từ glibc 2.3.2; NPTL là mô hình 1:1 giữa thread và kernel scheduling entity, dùng `clone` và futex cho đồng bộ [C-S37-017]. Chính mô hình 1:1 làm chi phí thread trở nên rõ ràng: mỗi thread là một entity được kernel lập lịch, nên pool hữu hạn là cách giữ chi phí đó có trần.

Phía thư viện, `ThreadPoolExecutor` có từ Java 1.5; Windows thread pool được kiến trúc lại hoàn toàn từ Vista với một loại worker thread thống nhất cho I/O và non-I/O, và nhiều pool độc lập trong một process [C-S37-018]. Pool vì thế không chỉ là tiện ích của ngôn ngữ mà là abstraction được OS đỡ phía sau.

Phía dữ liệu, Reactive Streams chuẩn hóa backpressure bắt buộc cho JVM và JS; bản 1.0.4 phát hành tháng 5/2022, và từ Java 9 `java.util.concurrent.Flow` tương đương ngữ nghĩa 1:1 [C-S37-019]. Ba mốc cùng một ý tưởng: biến áp lực ngầm thành hợp đồng tường minh - thread 1:1, pool, và `request(n)`.

### Linux, Windows và FreeBSD giới hạn tài nguyên theo ba cách khác nhau

Cùng một nhu cầu đặt trần cho tài nguyên, ba hệ thống diễn đạt khác nhau: Linux/POSIX có thread 1:1 với kernel entity và đồng bộ trên futex; Windows có thread pool do OS quản lý, mỗi process một default pool với mặc định tối đa 500 worker; FreeBSD cho truy vấn các tham số socket/backlog qua sockopt [C-S37-020].

Chi tiết cấu hình buffer cho thấy sự khác biệt đó ở mức tham số: Linux nhân đôi giá trị `SO_SNDBUF`/`SO_RCVBUF` khi set và trả về giá trị đã nhân đôi, giới hạn bởi `wmem_max`/`rmem_max`; FreeBSD cũng có hai tham số này nhưng giới hạn tuyệt đối qua `kern.ipc.maxsockbuf` [C-S37-021]. Với người vận hành, cùng một con số cấu hình không mang cùng ý nghĩa trên hai hệ, nên đọc lại giá trị thực từ kernel quan trọng hơn tin vào tham số đã ghi.

### Điều gì vẫn chưa có mô hình chuẩn?

Khó khăn còn lại không phải thiếu tùy chọn mà thiếu mô hình để chọn. Khi nguồn không thể bị backpressure - clock tick, mouse, webhook bên thứ ba - publisher buộc phải chọn buffer hoặc drop; chưa có mô hình chuẩn thống nhất để đo và đặt giới hạn tối ưu, nên hệ thống thực tế phải tự chọn giữa bounded queue, rate limit và load shedding [C-S37-022]. Vì thế hiểu cơ chế chưa đủ để chọn con số: phải đo trên workload thật, và khi không đo được thì nên chọn cấu hình an toàn - hữu hạn kèm shed - thay vì vô hạn.

## Bảng so sánh hoặc ma trận

Bảng: Ba phản ứng khi hàng đợi đầy theo cùng bộ tiêu chí.

| Tiêu chí | Chặn producer | Từ chối | Bỏ dữ liệu |
|---|---|---|---|
| Ai trả giá | Producer bị chặn [C-S37-010] | Caller nhận lỗi [C-S37-010] | Dữ liệu bị mất [C-S37-010] |
| Độ trễ | Producer chờ chỗ trống [C-S37-002] | Caller xử lý lỗi [C-S37-010] | Không tăng |
| Tín hiệu quá tải | Lan ngược lên upstream [C-S37-006] | Lỗi tường minh cho caller [C-S37-010] | Không có |
| Rủi ro chính | Caller hoặc event loop bị chậm [C-S37-016] | Chi phí dồn về caller [C-S37-010] | Mất dữ liệu [C-S37-010] |

Tiêu chí quyết định không phải tốc độ của từng lựa chọn mà là ai có thể chịu độ trễ và ai cần thấy tín hiệu. Chặn producer giữ dữ liệu và tạo backpressure thật nhưng đẩy độ trễ vào caller, nên nó hợp với `CallerRunsPolicy` khi caller chịu được chậm [C-S37-012] và không hợp khi caller là event loop [C-S37-016]. Từ chối và bỏ dữ liệu giữ độ trễ thấp nhưng chỉ an toàn khi phía gọi xử lý lỗi đúng hoặc dữ liệu tái tạo được [C-S37-010].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất của nhánh này là dùng hàng đợi không giới hạn ở đúng nơi cần tín hiệu quá tải: pool trông có giới hạn nhưng `maximumPoolSize` bị bỏ qua và sự cố biểu hiện thành OOM thay vì rejection [C-S37-013]. Rủi ro thứ hai là pool hữu hạn quá nhỏ với task có phụ thuộc nội bộ, dẫn tới deadlock hoặc starve [C-S37-015]. Rủi ro thứ ba là chọn `CallerRunsPolicy` khi caller là request thread hoặc event loop, biến chống quá tải thành lan quá tải [C-S37-016]. Về chất lượng bằng chứng: con số 60.000 task và 10 phút chờ chưa xác minh (một nguồn T3) [C-S37-008], độ tin cậy của khuyến nghị retry-with-backoff chỉ 0.6 [C-S37-014], còn con số 300 phút của AWS là quan sát từ một bài kỹ thuật của vendor [C-S37-024]. Các con số này nên được đo lại trên workload thật trước khi dùng làm ngưỡng.

## Điều chỉnh nhận thức

Trước nhánh này, dễ nghĩ pool lớn và queue lớn là an toàn hơn vì có nhiều tài nguyên dự phòng hơn. Bằng chứng cho thấy ngược lại ở đúng điểm quan trọng: hàng đợi không giới hạn không từ chối và không báo ngược, nên tài nguyên dự phòng biến thành độ trễ và bộ nhớ ẩn cho tới khi hỏng hẳn [C-S37-004]. Nhận thức thứ hai cần sửa là chặn producer là giải pháp: nó là một phản ứng đúng, nhưng chỉ khi chuỗi phía sau hữu hạn và caller chịu được chậm [C-S37-006] [C-S37-016]. Câu hỏi vẫn mở là đặt giới hạn bao nhiêu cho từng tầng - chưa có mô hình chuẩn, nên quyết định phải dựa trên đo lường [C-S37-022].

## Cơ chế chi tiết

Hàng đợi không giới hạn che giấu điều gì? Vì không bao giờ đầy, nó không từ chối và không báo áp lực về phía nguồn gửi, nên quá tải chỉ hiện ra thành độ sâu hàng đợi và độ trễ tăng [C-S37-004] [C-S37-005].

Backpressure lan ngược lên producer ra sao? Hàng đợi hữu hạn đầy khiến producer bị chặn; buffer TCP phía nhận đầy, receiver quảng cáo cửa sổ về zero và sender dừng gửi [C-S37-006] [C-S37-007].

Pool cạn kiệt biểu hiện thành những lỗi nào? OOM do hàng đợi vô hạn [C-S37-013], deadlock hoặc starve khi task chờ task [C-S37-015], và caller bị chậm khi `CallerRunsPolicy` chạy task nặng [C-S37-016].
