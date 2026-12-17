# S21 — Backpressure: định nghĩa và Little's law

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã phân loại hàng đợi task và chỉ ra rằng hàng đợi vô hạn chỉ che giấu quá tải chứ không loại bỏ nó. Chương này đi tiếp một bước: nếu hàng đợi hữu hạn là điểm tựa, thì ai báo cho producer biết phải dừng, và vì sao thêm buffer không phải câu trả lời? Câu trả lời ngắn là áp lực ngược (backpressure) không phải một mẹo tối ưu mà là một vòng điều khiển, và định luật Little cho biết chính xác vòng điều khiển đó phải giữ đại lượng nào hữu hạn [C-S21-003].

## Câu hỏi của nhánh

Áp lực ngược giải quyết vấn đề gì mà tăng buffer không giải quyết, và định luật Little giải thích vì sao điều đó đúng? Nhánh này giới hạn phạm vi ở quan hệ giữa số việc đang có trong hệ, tốc độ đến và thời gian nằm lại; các cơ chế cụ thể như credit, rate limit hay load shedding được để sang chương sau.

## Phân tích chi tiết

### Định luật Little nói gì về số việc trong hệ?

Định luật Little phát biểu rằng ở trạng thái dừng, số mục trung bình trong hệ L bằng tốc độ đến trung bình λ nhân thời gian trung bình mỗi mục nằm trong hệ W, tức L = λW [C-S21-001]. Nếu một dịch vụ nhận 1000 request mỗi giây và mỗi request nằm trong hệ trung bình 50 ms, thì số request đồng thời trung bình là 50; nếu thời gian nằm lại tăng lên 200 ms trong khi tốc độ đến không đổi, con số đó thành 200 [C-S21-013]. Điều đáng chú ý là phép nhân này không giả định phân bố mũ hay quy trình Poisson: nó chỉ cần hệ ở trạng thái dừng với các trung bình hữu hạn [C-S21-002].

Vì L, λ và W chỉ là ba cách nhìn cùng một hệ, có thể áp dụng công thức cho toàn hệ hoặc cho một phần của hệ, chẳng hạn riêng phần hàng đợi với Lq = λWq [C-S21-005]. Tách W thành thời gian chờ Wq và thời gian phục vụ S, ta được Lq = λ(W − S) = L − λS [C-S21-029]. Với ví dụ trên, nếu thời gian phục vụ là 20 ms thì trung bình có 20 request đang được phục vụ và 30 request đang chờ; đó chính là con số mà một hàng đợi có giới hạn 32 phần tử phải đối diện.

Hệ quả khái niệm là mỗi khi một trong ba đại lượng bị đẩy lên, hai đại lượng còn lại phải hấp thụ. Một hệ tăng tốc phục vụ thì hoặc giảm L với cùng λ, hoặc cho phép λ tăng. Ngược lại, nếu buffer cho phép L tăng mà λ không đổi, thì W buộc phải tăng cùng tỷ lệ. Định luật Little không nói tăng W là tốt hay xấu; nhưng nó biến câu hỏi về buffer thành câu hỏi về thời gian nằm lại. Và trong hệ thực, W không phải hằng số độc lập: khi concurrency tăng, tranh chấp tăng và thời gian phục vụ có thể tăng theo, đúng điểm mà mô hình dừng đơn giản không bắt được [C-S21-024].

### Vì sao tăng buffer không giảm thời gian nằm lại?

Buffer là chỗ chứa tạm, không phải tín hiệu điều khiển [C-S21-004]. Hàng đợi không giới hạn giữ producer chạy tự do, nhưng cái giá là bộ nhớ và độ trễ không có giới hạn; hàng đợi có giới hạn buộc producer chờ, đổi lấy hai đại lượng hữu hạn [C-S21-015]. Về mặt toán học, với λ cố định, tăng L kéo theo W = L/λ tăng [C-S21-027]. Nói cách khác, dung lượng buffer chỉ quyết định thời gian quá tải bị biến thành độ trễ nhanh hay chậm, chứ không làm nó biến mất.

Quá trình này còn có thể tự làm mình nặng hơn. Khi độ trễ tăng, client timeout và retry, làm tăng tốc độ đến; tăng tốc độ đến lại làm tăng độ trễ, tạo vòng phản hồi dương mà Brooker mô tả như những vực thẳm của hệ phân tán [C-S21-027]. Ở tầng mạng, bufferbloat là biểu hiện quen thuộc: hàng đợi đầy liên tục chỉ thêm độ trễ, không thêm throughput, nên điều cần phân biệt là hàng đợi tốt hấp thụ burst và hàng đợi xấu tồn tại lâu [C-S21-026]. Việc chỉ tăng buffer làm mờ đúng ranh giới này.

Ví dụ đo được từ Node.js minh họa rõ điều đó. Với cùng một pipeline nén file lớn, phiên bản tôn trọng backpressure có maximum RSS khoảng 87,81 MB, còn phiên bản bỏ qua giá trị trả về của write() dùng khoảng 1,52 GB [C-S21-012]. Điều này cho thấy bỏ tín hiệu không làm dữ liệu sai ngay, nhưng biến toàn bộ chênh lệch tốc độ thành bộ nhớ bị giữ; nếu đổi sang pipe() để tín hiệu đi ngược, cùng khối lượng dữ liệu lại chạy trong một lượng bộ nhớ cố định [C-S21-017]. Phản chứng nằm ở chiều ngược lại: nếu consumer chậm đi một nửa mà producer vẫn ghi tự do, buffer không giúp gì ngoài việc đẩy thời điểm cạn bộ nhớ ra xa.

Kafka cho thấy buffer phía consumer có thể rất lớn mà không hề là backpressure: mặc định consumer có thể nhận tới 50 MiB mỗi fetch, 1 MiB mỗi partition và 500 record mỗi lần poll [C-S21-014]. Những con số này là năng lực đệm được thiết kế để tăng throughput; chúng không tự báo cho producer biết consumer đang chậm. Tín hiệu phải đến từ nơi khác, thường là ứng dụng gọi poll chậm hoặc pause partition.

### Backpressure cần tín hiệu gì từ consumer?

Tín hiệu tối thiểu là một hạn mức do consumer cấp và producer không được vượt. Reactive Streams biểu diễn nó bằng request(n): Subscriber gọi request để xin đúng số mục, publisher chỉ được phát trong hạn mức đó và phải chờ yêu cầu tiếp theo [C-S21-006]. Điểm tinh tế là tín hiệu này không nhất thiết đơn giản: toán tử trung gian có thể gộp request, nhân lên khi buffer gom lô, hoặc phát trước để tránh round-trip request(1) [C-S21-007].

Trong Node.js, tín hiệu mang dạng giá trị trả về đồng bộ: writable.write() trả false khi buffer nội bộ đạt highWaterMark, và producer phải dừng, chờ sự kiện drain rồi mới ghi tiếp [C-S21-008]. Ở tầng giao vận, TCP dùng một tín hiệu khác: bên nhận quảng bá receive window bằng dung lượng còn trống trong buffer nhận, bên gửi không được gửi vượt quá cửa sổ đó [C-S21-009]. Khi ứng dụng nhận không đọc, window về 0 và bên gửi dừng; khi ứng dụng đọc, window mở lại và dòng dữ liệu tiếp tục [C-S21-010]. Unix pipe là dạng đơn giản nhất của cùng ý tưởng: sức chứa hữu hạn, mặc định 16 trang tức 65.536 byte trên Linux, và write vào pipe đầy sẽ block cho đến khi có người đọc [C-S21-011].

Ba cơ chế này khác nhau ở chỗ đặt trạng thái và thời điểm báo, nhưng cùng một ngữ nghĩa: consumer quảng bá một ngân sách, producer tiêu ngân sách đó. Hàng đợi có giới hạn báo khi buffer đã đầy; request(n) cấp phép trước khi gửi; còn TCP quảng bá dung lượng nhận còn trống liên tục [C-S21-023]. Chính vì tín hiệu có thể đồng bộ (giá trị trả về), bất đồng bộ (sự kiện drain) hay ngầm định (window), việc chọn cơ chế phụ thuộc vào nơi nào trong pipeline có thể dừng lại mà không phá vỡ giao kèo.

### Từ TCP đến Reactive Streams: tín hiệu đã tiến hóa ra sao?

Lịch sử cho thấy đây không phải ý tưởng mới. TCP đã có điều khiển luồng dựa trên window từ RFC 793 năm 1981, và RFC 9293 năm 2022 hợp nhất các cập nhật; ở tầng thư viện, Reactive Streams chuẩn hóa giao kèo bất đồng bộ cho JVM, và các interface tương đương vào JDK 9 dưới dạng java.util.concurrent.Flow [C-S21-019]. Cùng lúc, định luật Little đã sống trong lý thuyết hàng đợi và vận trù từ lâu trước khi lập trình bất đồng bộ cần đến nó [C-S21-020].

Sự tiến hóa nằm ở mô hình kiểm soát tốc độ. Mô hình push thuần để producer quyết; pull thuần để consumer quyết; còn hybrid request(n) cho consumer đặt hạn mức và producer quyết thời điểm trong hạn mức [C-S21-021]. So với chỉ buffer hoặc drop, backpressure giữ dữ liệu và lan tín hiệu chậm; nhưng khi nguồn không thể giảm tốc, như phím gõ hay thời gian trôi, hệ buộc phải chọn buffer hoặc drop [C-S21-022].

Lựa chọn nào cũng có giá. Hàng đợi hữu hạn và vô hạn là hai cực của cùng một đánh đổi giữa độ trễ và bộ nhớ [C-S21-015]. Backpressure còn đẩy vấn đề chênh lệch tốc độ về phía producer, đòi hỏi xử lý non-blocking và làm tăng độ phức tạp API [C-S21-016]. Đó là lý do các thư viện như Reactor hay Mutiny tồn tại thay vì mỗi ứng dụng tự viết lại giao kèo.

## Bảng so sánh hoặc ma trận

Bảng: So sánh bốn cách biểu hiện áp lực ngược ở các tầng khác nhau.

| Tiêu chí | Hàng đợi có giới hạn | request(n) | TCP receive window | Fetch budget của Kafka |
|---|---|---|---|---|
| Tín hiệu | write trả false hoặc chặn | request(n) [C-S21-006] | dung lượng nhận còn trống [C-S21-009] | kích thước fetch tối đa [C-S21-014] |
| Nơi giữ trạng thái | buffer đã đầy | hạn mức còn lại [C-S21-006] | buffer nhận của peer [C-S21-009] | ứng dụng và broker |
| Ai quyết tốc độ | producer bị chặn [C-S21-023] | consumer [C-S21-021] | bên nhận [C-S21-010] | ứng dụng gọi poll |
| Điểm yếu | chặn cứng, dễ deadlock | toán tử có thể tự buffer [C-S21-018] | phụ thuộc buffer nhận và RTT [C-S21-009] | không tự động giảm nguồn |

Điều bảng này cho thấy là không có cơ chế nào tự thân là backpressure hoàn chỉnh; chúng khác nhau ở chỗ tín hiệu được đặt ở đâu và ai có khả năng phản ứng. Fetch budget của Kafka không phải backpressure vì nó chỉ giới hạn lượng dữ liệu mỗi lần lấy, không lan áp lực ngược về nguồn [C-S21-014].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất của backpressure là tín hiệu dễ bị mất dọc đường: một toán tử trung gian không lan truyền demand đúng sẽ tái tạo unbounded buffering ngay tại điểm mà thiết kế định chặn [C-S21-018]. Trong hệ nhiều tầng, tín hiệu phải đi qua mọi toán tử, nguồn vật lý không giảm tốc được, và mỗi tầng có thể tự chèn buffer làm mất tín hiệu [C-S21-025]. Rủi ro thứ hai là bỏ qua tín hiệu: buffer phình tới khi cạn bộ nhớ, tiến trình Node.js có thể bị abort, và ghi vào socket không drain có thể là lỗ hổng khai thác từ xa [C-S21-017]. Rủi ro thứ ba là áp dụng định luật Little như hằng đẳng thức trong khi λ và W phụ thuộc lẫn nhau; các trung bình dài hạn có thể che mất chu kỳ, spike và retry [C-S21-024]. Cuối cùng, các con số cụ thể trong chương này gắn với tài liệu tại thời điểm truy cập: mặc định của Kafka và Node.js có thể thay đổi, còn thí nghiệm RSS chỉ là một phép đo trên một máy nên không nên ngoại suy tuyệt đối [C-S21-012] [C-S21-014].

## Điều chỉnh nhận thức

Hiểu biết trước đây thường là buffer lớn hơn thì an toàn hơn. Sau nhánh này, cần sửa lại: với λ cố định, buffer lớn hơn chỉ đổi lỗi cạn bộ nhớ thành độ trễ lớn hơn theo L = λW, và có thể làm tốc độ phục vụ giảm do tranh chấp [C-S21-027]. Backpressure là cơ chế duy nhất thực sự giữ L hữu hạn bằng cách điều khiển λ [C-S21-028]. Câu hỏi còn mở là làm sao đưa tín hiệu end-to-end qua các tầng không đồng nhất mà không tự tạo buffer ở giữa [C-S21-025].
