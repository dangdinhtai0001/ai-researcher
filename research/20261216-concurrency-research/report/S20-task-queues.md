# S20 — Hàng đợi task: bounded, unbounded, blocking và non-blocking

<!-- drp-meta: profile=report kind=deep_dive -->

Nếu bể luồng ở S17 là phần nổi của mô hình thực thi, thì hàng đợi task là phần chìm quyết định điều gì xảy ra khi công việc đến nhanh hơn khả năng xử lý. Bốn nhãn bounded, unbounded, blocking và non-blocking thường bị dùng lẫn, trong khi chúng mô tả hai trục khác nhau: hàng đợi có bị giới hạn sức chứa hay không, và thao tác lên nó có chờ hay không. Chương này tách bốn nhãn đó, rồi lần theo hệ quả của chúng khi hệ quá tải.

## Câu hỏi của nhánh

Hàng đợi vô hạn trông an toàn vì không bao giờ từ chối ai, nhưng chính vì thế nó che giấu điều gì khi producer nhanh hơn consumer, và cái giá đó khác nhau thế nào giữa các cấu hình hàng đợi task?

## Phân tích chi tiết

### Khi producer nhanh hơn consumer, điều gì xảy ra với hàng đợi vô hạn?

Hàng đợi là danh sách công việc đã nhận nhưng chưa xong, nên mỗi phần tử nằm trong đó vừa chiếm bộ nhớ vừa đợi thời gian phục vụ. Gọi tốc độ đến là λ và tốc độ phục vụ là μ; khi λ lớn hơn μ, backlog tăng với tốc độ λ−μ, và thời gian chờ của một phần tử mới xấp xỉ backlog chia μ. Độ trễ vì thế tăng không giới hạn dù μ không đổi, còn bộ nhớ tăng theo từng phần tử cho tới khi OOM hoặc timeout hàng loạt [C-S20-045]. Điều này không có nghĩa hàng đợi vô hạn luôn xấu: nếu tải trung bình thấp hơn năng lực và burst ngắn, backlog được rút về 0 sau đỉnh. Nhưng chỉ cần trung bình vượt năng lực trong thời gian đủ dài, backlog không bao giờ rút [C-S20-046].

Vì sao nó trông an toàn? Vì mọi lời gọi submit đều thành công khi bộ nhớ còn. Với ThreadPoolExecutor dùng hàng đợi không giới hạn, maximumPoolSize trở thành cấu hình chết: pool chỉ dùng tới corePoolSize thread, phần còn lại dồn vào hàng đợi, và hàng đợi có thể lớn không giới hạn nếu tốc độ đến trung bình vượt tốc độ xử lý [C-S20-009]. Cùng cơ chế đó lặp lại ở nhiều runtime: newFixedThreadPool của Java dùng LinkedBlockingQueue không sức chứa, ThreadPoolExecutor của Python dùng SimpleQueue, .NET ThreadPool giới hạn số việc chỉ bởi bộ nhớ [C-S20-024]. Không có bộ đếm từ chối nào tăng lên, nên bảng điều khiển trông yên bình đúng lúc hệ đang xấu đi.

Ba thứ bị che: tín hiệu quá tải, món nợ độ trễ và tăng trưởng bộ nhớ [C-S20-043]. SRE minh họa món nợ độ trễ bằng số học đơn giản: hàng đợi dài gấp 10 số thread, mỗi request phục vụ 100 ms, thì request cuối mất 1,1 s, phần lớn là chờ chứ không phải làm việc [C-S20-020]; con số này chưa xác minh độc lập vì chỉ có một nguồn T2. Người dùng thấy độ trễ tăng trước khi bất kỳ cảnh báo nào về hàng đợi kêu.

Hệ quả quan trọng nhất là bán kính ảnh hưởng. Khi hàng đợi không có điểm từ chối, executor không có chỗ trả lỗi sớm: công việc tích tụ trong bộ nhớ và kéo dài độ trễ thay vì bị chặn ngay ở cổng vào [C-S20-044]. Từ chối sớm đau một request; tích tụ đau cả tiến trình.

### Hàng đợi hữu hạn chặn producer hay báo lỗi?

Câu trả lời là cả hai, tùy thao tác được chọn. BlockingQueue định nghĩa bốn dạng cho mỗi thao tác: ném ngoại lệ, trả giá trị đặc biệt, chặn, hoặc chặn có thời hạn. Thêm phần tử có add ném lỗi, offer trả false, put chặn; lấy phần tử có remove ném lỗi, poll trả null, take chặn [C-S20-001]. Cần hiểu non-blocking ở đây là thuộc tính của thao tác: offer trả false thay vì chờ, add ném lỗi thay vì chờ, chứ không phải nhãn cho toàn bộ hàng đợi [C-S20-002].

Cơ chế nền của hàng đợi hữu hạn chặn là bounded buffer có hai condition variable: producer chờ khi buffer đầy, consumer chờ khi rỗng, và mỗi bên kiểm lại điều kiện trong vòng while vì tín hiệu có thể đánh thức nhầm đối tượng hoặc xảy ra wakeup giả [C-S20-007]. Bỏ vòng while hoặc dùng một condition cho cả hai phía từng tạo ra trace hỏng: consumer tỉnh dậy khi buffer rỗng trong khi producer vẫn ngủ [C-S20-025]. Đây là lý do các thư viện hiện đại giấu cơ chế này sau API hàng đợi thay vì để người dùng tự viết.

Trong bể luồng, câu trả lời phụ thuộc hàng đợi. ThreadPoolExecutor thử tạo thread khi dưới core, xếp hàng khi đã đủ core, chỉ tạo thêm thread khi hàng đợi từ chối, và reject khi vượt maximumPoolSize [C-S20-008]. Với SynchronousQueue dung lượng bằng 0, mỗi lần ghi phải gặp một lần đọc, nên pool buộc phải lớn tới maximum rồi từ chối thay vì xếp hàng [C-S20-021]; đó cũng là lý do cấu hình này cần maximum lớn hoặc CallerRunsPolicy [C-S20-030]. Với ArrayBlockingQueue, lời gọi put chặn producer cho tới khi worker lấy bớt.

Còn một dạng thứ tư: hữu hạn nhưng không chặn, khi đầy thì bỏ. .NET Channel cho phép chọn DropWrite, DropOldest, DropNewest hoặc Wait; Wait làm WriteAsync chờ, tức áp lực ngược bất đồng bộ, còn các chế độ Drop thì hy sinh dữ liệu [C-S20-022]. Netty dùng một tín hiệu mềm tương tự: khi tổng byte chờ ghi vượt high watermark thì isWritable() thành false, và chỉ trở lại true khi xuống dưới low watermark, tạo hysteresis để tránh bật tắt liên tục; mặc định là 32 KiB và 64 KiB [C-S20-023]. Điểm chung: hàng đợi hữu hạn không tự động an toàn, nó chỉ buộc phải có một chính sách.

### Vì sao thiết kế hàng đợi đã tiến hóa từ bounded buffer đến ring buffer?

API BlockingQueue của Java xuất hiện từ Java 1.5, đưa mô hình hàng đợi chặn vào thư viện chuẩn [C-S20-033].

Đến 2011, LMAX công bố Disruptor như phương án thay hàng đợi có giới hạn để trao đổi dữ liệu giữa thread, dựa trên ring buffer cấp phát trước [C-S20-034]. Cơ chế là producer dành sequence, ghi dữ liệu rồi công bố cursor; consumer giữ sequence riêng để producer không ghi đè khi ring đầy [C-S20-013]. Cả hai mô tả đến từ paper kỹ thuật của LMAX nên chưa xác minh độc lập; điều rút ra được là mọi ô đã cấp phát trước, không có cấp phát động trên đường nóng, và tranh chấp head/tail được tách khỏi dữ liệu.

### Lựa chọn nào phù hợp với từng loại workload?

Với thread pool chạy task độc lập, mặc định nên là hàng đợi hữu hạn cộng chính sách rõ ràng: từ chối để caller biết, hoặc CallerRunsPolicy để chính thread submit làm việc và tự chậm lại. Hàng đợi vô hạn mặc định biến quá tải thành độ trễ hoặc OOM [C-S20-024], trong khi hàng đợi hữu hạn kích hoạt đúng thứ tự admission của ThreadPoolExecutor [C-S20-008]. Nếu cần bắt tay trực tiếp giữa producer và consumer, SynchronousQueue hoặc kênh Go không đệm là lựa chọn tự nhiên vì chúng buộc hai bên gặp nhau [C-S20-021], [C-S20-037].

Với event loop bất đồng bộ, tiêu chí đầu tiên không phải kích thước mà là không được chặn thread của loop: libuv đẩy I/O chặn xuống threadpool [C-S20-010], còn asyncio.Queue không thread-safe và chỉ dành cho một loop, await put() nhường quyền thay vì chặn thread [C-S20-026]. Hàng đợi async nên có maxsize dương để await put() tạo áp lực ngược; nếu cần tránh cả việc chờ, dùng put_nowait() và coi QueueFull là tín hiệu giảm tải thay vì bỏ qua [C-S20-026]. Sự khác biệt giữa chặn thread, chặn coroutine và chờ bất đồng bộ chính là tiêu chí phân loại ở đây [C-S20-037].

Với pipeline cần thứ tự chặt và throughput cao, ring buffer cấp phát trước thường thắng: Disruptor đo 25.998.336 ops/s so với 5.339.256 của ArrayBlockingQueue ở unicast 1P-1C trên Nehalem, và mean latency mỗi hop 52 ns so với 32.757 ns trong pipeline ba tầng [C-S20-016] (chưa xác minh vì chỉ có paper của LMAX). Nhưng ring buffer đòi hỏi biết trước kích thước và chấp nhận producer phải chờ khi đầy, nên nó không miễn nhiễm với bài toán đánh đổi [C-S20-019].

Với tải bursty, hàng đợi lớn hơn có ích để hấp thụ đỉnh, nhưng kích thước nên suy ra từ số thread, thời gian phục vụ, độ lớn và tần suất burst; với tải ổn định, hàng đợi nhỏ so với pool giúp từ chối sớm [C-S20-020]. Nếu chấp nhận mất việc, phải chọn chế độ bỏ và đăng ký callback quan sát để mất mát không âm thầm [C-S20-022], [C-S20-028]. Khi backend đã quá tải, retry mù làm mọi thứ tệ hơn; cần backoff, giới hạn và ngân sách retry [C-S20-027]. Và vì kích thước tối ưu phụ thuộc workload, đây vẫn là quyết định cần đo chứ không phải công thức [C-S20-039]. Ba hướng dẫn định lượng ở đoạn này dựa trên nguồn T2 đơn lẻ nên chưa xác minh độc lập.

Các runtime khác nhau ở điểm đặt hàng đợi: .NET ThreadPool xếp việc chỉ giới hạn bởi bộ nhớ [C-S20-011], libuv dùng threadpool toàn cục cố định cho I/O chặn [C-S20-010], còn ThreadPoolExecutor của Python không có cơ chế từ chối vì work queue là SimpleQueue không có sức chứa [C-S20-012]. Biết điểm đặt hàng đợi giúp biết nơi nào cần đặt giới hạn.

## Bảng so sánh hoặc ma trận

Bảng: Các cấu hình hàng đợi task theo áp lực ngược, độ trễ khi quá tải, an toàn bộ nhớ và mất việc

| Cấu hình | Áp lực ngược | Độ trễ khi quá tải | An toàn bộ nhớ | Mất việc |
|---|---|---|---|---|
| Vô hạn, chặn (LinkedBlockingQueue mặc định) | Không | Tăng theo backlog | Kém: heap quyết định | Không, nhưng OOM |
| Hữu hạn, chặn (ArrayBlockingQueue, kênh Go, asyncio maxsize, .NET Wait) | Có: producer chậm lại | Chờ ở producer | Tốt: trần cố định | Không |
| Hữu hạn, không chặn, từ chối (offer false, add ném lỗi, abort) | Có: tín hiệu từ chối | Thấp: thất bại nhanh | Tốt | Có: task bị trả |
| Hữu hạn, không chặn, bỏ (DropWrite, DropOldest, DropNewest) | Yếu: chỉ khi quan sát drop | Thấp | Tốt | Có, thầm lặng nếu không đo |
| Dung lượng 0 (SynchronousQueue, kênh không đệm) | Mạnh nhất: bắt tay | Phụ thuộc consumer | Tốt | Không, nhưng cần consumer sẵn sàng |
| Ring buffer cấp trước (Disruptor) | Có: producer chờ khi đầy | Thấp, ổn định hơn | Tốt: cấp trước | Không |

Tiêu chí quyết định là thứ bạn không thể hy sinh: nếu không thể mất việc, chọn hữu hạn cộng chặn; nếu không thể hy sinh độ trễ đuôi, chọn hữu hạn cộng từ chối hoặc bỏ và giảm tải; nếu cần throughput tối đa và biết trước kích thước, ring buffer; nếu cần ngữ nghĩa bắt tay, dung lượng 0. Không cấu hình nào đồng thời đạt cả bốn cột, đúng như bảng so sánh triển khai cho thấy [C-S20-036], [C-S20-019].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là chặn sai chỗ: một put chặn trong khi consumer của cùng hàng đợi lại chạy trên chính thread đang chặn sẽ tạo deadlock, dù hàng đợi hữu hạn trông vô hại [C-S20-007]. Rủi ro thứ hai là retry khuếch đại: khi hàng đợi đầy, client retry, tải tăng, hàng đợi càng đầy [C-S20-027]. Rủi ro thứ ba là bỏ việc mà không quan sát, biến mất dữ liệu thành im lặng [C-S20-028]. Thứ tư, độ sâu hàng đợi là chỉ số trễ pha: nó tăng sau khi độ trễ đã tăng và có thể không kịp cảnh báo trước khi bộ nhớ cạn [C-S20-043]. Cuối cùng, với runtime có GC, các đối tượng nằm lâu trong hàng đợi bị thăng cấp thế hệ, gây pause dài hơn, làm consumer chậm hơn và hàng đợi dài hơn, một vòng phản hồi dương tính mà Disruptor mô tả khi so sánh với hàng đợi thông thường [C-S20-013]. Hai điểm về retry và vòng GC ở đoạn này chưa xác minh độc lập vì mỗi điểm chỉ dựa trên một nguồn T2 [C-S20-027], [C-S20-013].

## Điều chỉnh nhận thức

Hiểu biết phổ biến trước chương này có ba điểm phải sửa. Thứ nhất, hàng đợi vô hạn không an toàn; nó là thất bại bị hoãn lại và che tín hiệu quá tải [C-S20-043], [C-S20-044]. Thứ hai, hàng đợi hữu hạn không tự động an toàn: nó chỉ buộc phải chọn giữa chặn, từ chối hay bỏ, và chặn có thể deadlock nếu đặt sai chỗ [C-S20-019], [C-S20-007]. Thứ ba, blocking không phải kẻ thù; nó là áp lực ngược, câu hỏi đúng là ai chịu độ trễ và có được quan sát hay không. Non-blocking cũng có hai nghĩa dễ lẫn: thao tác không chờ và thuật toán bảo đảm tiến trình [C-S20-002]. Điều còn mở là cách chọn kích thước và chính sách cho từng phân bố tải, vì hướng dẫn hiện có chưa thay thế được đo đạc và chưa xác minh độc lập [C-S20-039], [C-S20-040].
