# S40 — Case study: backpressure trong pipeline streaming

<!-- drp-meta: profile=report kind=deep_dive -->

Một pipeline streaming hiếm khi chỉ có một tầng: dữ liệu đi từ nguồn đọc, qua bộ phân tích, bộ làm giàu, bộ tổng hợp rồi mới tới đích ghi. Mỗi cặp tầng nối với nhau bằng một hàng đợi, và mỗi hàng đợi là nơi dữ liệu có thể dồn lại khi tầng sau xử lý chậm hơn tầng trước. Chương này xem backpressure như một bài toán thiết kế xuyên suốt pipeline chứ không phải một cờ bật tắt ở tầng cuối; phần cơ chế cơ bản của áp lực ngược đã có ở chương S22, còn ảnh hưởng của nó lên vòng lặp sự kiện đã có ở chương S32 [C-S40-001].

Câu hỏi hẹp hơn của nhánh là: khi tầng tiêu thụ chậm nhất không theo kịp, làm sao để tín hiệu chậm đi ngược qua các tầng mà không biến tầng nào thành điểm chờ cứng? Điều này quan trọng vì một pipeline bất đồng bộ thường trông như đang chạy tốt trong khi bộ nhớ đã bị giữ bởi các buffer ẩn [C-S40-018].

## Câu hỏi của nhánh

Nhánh này trả lời: làm sao áp backpressure xuyên nhiều tầng của một pipeline streaming mà không chặn tầng nào, và khi một tầng không theo kịp thì nên chặn, giữ, gộp hay bỏ dữ liệu? Phạm vi là các pipeline ứng dụng, với Flink, Node.js streams, Akka Streams và TCP/HTTP2 làm ví dụ đối chiếu; các thuật toán congestion control của mạng lõi nằm ngoài phạm vi [C-S40-003].

## Phân tích chi tiết

### Tầng nào là nguồn áp lực thực sự?

Trong pipeline streaming, mỗi ranh giới bất đồng bộ là một buffer hữu hạn kèm chính sách khi đầy, và backpressure là tín hiệu lan qua các ranh giới ấy chứ không phải thuộc tính riêng của tầng cuối [C-S40-002]. Phía nhận chậm phát tín hiệu buộc phía gửi giảm tốc; nhờ vậy hàng đợi giữa các tầng có thể bị chặn trên thay vì phình vô hạn [C-S40-001]. Điều này cho thấy câu hỏi không phải là bật hay tắt backpressure, mà là đặt buffer ở đâu, đo cái gì và chọn chính sách nào khi buffer đầy.

Tầng đầu tiên trông bận chưa chắc là nguồn áp lực; nguồn thực sự là tầng có hàng đợi tăng bền vững. Flink khuyên bắt đầu điều tra từ operator ngay sau operator cuối cùng đang bị backpressure, còn hướng dẫn Node.js cho thấy đích ghi chậm hơn nguồn đọc là nơi áp lực hình thành khi nén và ghi file [C-S40-035]. Nếu chỉ nhìn CPU, một tầng serialize có thể trông nhàn rỗi trong khi hàng đợi trước nó đã đầy.

Flink cung cấp backpressure monitor lấy mẫu stack trace và báo tỉ lệ lần xin buffer bị chặn với các ngưỡng OK, LOW, HIGH [C-S40-011], cùng một ma trận đọc metric theo pool usage [C-S40-036]; cả hai chi tiết này chưa xác minh vì chỉ dựa trên một blog chính thức T2 và phụ thuộc phiên bản Flink. Vì vậy chúng nên được coi là gợi ý chẩn đoán, không phải số liệu chuẩn tắc. Liệu áp lực quan sát được là tạm thời do tăng tải, checkpoint hay backlog sau khởi động lại, hay bền vững do thiếu tài nguyên? Trả lời câu đó cần đo hàng đợi theo thời gian trước khi tối ưu.

### Tín hiệu chậm truyền ngược qua các tầng ra sao?

TCP đã có window flow control từ RFC 793 năm 1981 và RFC 9293 năm 2022 hợp nhất các cập nhật [C-S40-022]. Bên nhận quảng bá dung lượng buffer trống của mình dưới dạng window; bên gửi chỉ được có tối đa chừng ấy byte chưa ACK, và window bằng 0 buộc bên gửi dừng cho tới khi ứng dụng đọc dữ liệu và cửa sổ mở lại [C-S40-005]. Khi ứng dụng nhận không đọc, bên gửi phải probe định kỳ, còn bên nhận nên tránh quảng bá cửa sổ tăng từng chút một để không rơi vào hội chứng cửa sổ ngớ ngẩn [C-S40-020]. Điều này cho thấy tín hiệu flow control là một con số tích lũy, không phải thông điệp cho từng phần tử.

Ở mức ứng dụng, Reactive Streams đảo chiều điều khiển: subscriber gọi request(n) và publisher không được phát nhiều hơn n phần tử, nên consumer chứ không phải producer quyết định tốc độ [C-S40-006]. Bản JVM 1.0.4 phát hành năm 2022 và JDK 9 có Flow API tương đương ngữ nghĩa [C-S40-023], với giao tiếp một chiều dựa trên request(long) [C-S40-032]. Vì tín hiệu phải đi qua ranh giới bất đồng bộ, Reactive Streams yêu cầu nó non-blocking; RxJava chỉ coi chặn callstack là ngoại lệ hợp lệ khi thread an toàn để chặn [C-S40-027]. Nếu tín hiệu bị chặn, hàng đợi giữa hai tầng sẽ phình ra đúng lúc hệ thống cần nó co lại.

Node.js hiện thực cùng ý tưởng bằng giá trị trả về: write() trả false khi buffer nội bộ đạt highWaterMark, và pipe tạm dừng readable cho tới sự kiện drain [C-S40-007]. highWaterMark chỉ là ngưỡng chứ không phải giới hạn cứng; stream ngừng hỏi thêm dữ liệu nhưng không bảo đảm bộ nhớ không vượt mức [C-S40-021]. Hệ quả là buffer quá nhỏ làm giảm throughput, còn buffer quá lớn chỉ che vấn đề chứ không giải quyết nó.

Flink mô hình hóa sức chứa bằng credit: bên nhận thông báo số buffer còn trống, mỗi buffer là một credit, và bên gửi chỉ chuyển dữ liệu khi còn credit [C-S40-008]. Cơ chế này giống quảng bá cửa sổ TCP ở chỗ bên nhận thông báo sức chứa còn trống [C-S40-024], và cùng ý tưởng với cửa sổ theo byte của HTTP/2 [C-S40-026]. Khác biệt là credit được tính theo buffer và theo từng logical channel, nhờ đó một kênh chậm không chặn các kênh khác dùng chung kết nối TCP [C-S40-034]. HTTP/2 cũng đặt flow control ở mức stream và cấp thêm window bằng WINDOW_UPDATE để dữ liệu truyền chỉ bằng phần bên nhận xử lý được [C-S40-012].

Chi phí truyền tín hiệu không miễn phí: Akka dùng chiến lược windowed, batching để giảm số thông điệp qua ranh giới bất đồng bộ, còn ví dụ của JDK Flow request nửa buffer khi đã tiêu thụ nửa [C-S40-033]. Điều này giải thích vì sao request(1) cho từng phần tử là đơn giản nhưng chậm: mỗi phần tử phải trả một round-trip tín hiệu. Nếu credit quá nhỏ so với RTT và băng thông, đường truyền có thể nhàn rỗi dù CPU còn dư [C-S40-030].

### Tầng nào nên shed thay vì giữ?

Khi buffer đầy, mỗi tầng phải chọn: chặn producer, bỏ phần tử, gộp phần tử hay làm lỗi stream; lựa chọn phụ thuộc ngữ nghĩa dữ liệu và có thể khác nhau giữa các tầng [C-S40-014]. Buffer lớn hơn tăng throughput nhờ hấp thụ burst và giảm chi phí đồng bộ, nhưng đổi lại tăng latency và làm phản hồi backpressure chậm đi; Akka khuyến nghị giữ buffer nhỏ và chỉ tăng theo yêu cầu thông lượng [C-S40-013]. Tiêu chí quyết định không phải tốc độ trung bình mà là mức chịu đuôi trễ và ngữ nghĩa mất mát mà ứng dụng cho phép.

Backpressure không làm vấn đề biến mất mà chuyển nó lên thượng nguồn tới nơi có thể xử lý; chặn callstack là lựa chọn hợp lệ nếu thread an toàn để chặn nhưng đi ngược mô hình reactive non-blocking [C-S40-015]. Với dữ liệu idempotent hoặc có thể gộp, bỏ hay gộp rẻ hơn giữ; với dữ liệu phải đủ và đúng thứ tự, chặn producer là lựa chọn trung thực duy nhất. Một toán tử có buffer ẩn như zip giữ phần tử của nguồn nhanh chờ nguồn chậm sẽ âm thầm biến lựa chọn bỏ thành lựa chọn giữ [C-S40-018].

Ở tầng TCP, cửa sổ nhỏ giới hạn thông lượng vì bên gửi chờ round-trip sau mỗi cửa sổ; cửa sổ lớn hơn giúp khi ứng dụng nhận đọc đủ nhanh, nhưng gửi vượt sức chứa thì dữ liệu bị bỏ và phải truyền lại [C-S40-016]. Đây là cùng một đánh đổi giữa giữ và bỏ, chỉ khác là TCP giữ ở buffer của bên nhận và bỏ ở hàng đợi mạng. Vì thế tăng window không thay thế được việc tăng tốc consumer.

Hai bẫy hay gặp: bỏ qua giá trị trả về của write() hoặc push() để vô hiệu hóa backpressure một cách âm thầm [C-S40-017], và chờ đồng bộ trên thread của event loop [C-S40-019]. Bẫy thứ nhất làm buffer phình và có thể cạn bộ nhớ; bẫy thứ hai có thể deadlock khi cả hai phía vừa ghi vừa đọc đồng bộ, hoặc chặn toàn bộ vòng lặp I/O mạng một luồng [C-S40-019]. Cạm bẫy: giữ khóa trong khi chờ buffer, vì khi hai phía cùng chờ nhau thì đúng tình huống deadlock mà gRPC cảnh báo sẽ xuất hiện [C-S40-019].

Thiết kế đầu-cuối tránh các bẫy đó bằng ba quy tắc: mỗi cạnh có hàng đợi hữu hạn, consumer báo demand hoặc credit ngược lên, producer chỉ gửi trong hạn mức, và khi hạn mức bằng 0 producer tạm dừng bất đồng bộ thay vì block thread [C-S40-031]. Điểm mấu chốt là tín hiệu đi qua ranh giới bất đồng bộ thay vì giữ khóa xuyên tầng [C-S40-032]. Nếu một tầng không thể báo ngược, ví dụ nguồn dữ liệu bên ngoài không hỗ trợ, tầng đó cần buffer hữu hạn và chính sách shed rõ ràng thay vì buffer vô hạn.

## Bảng so sánh hoặc ma trận

Bảng: Ba chính sách khi một tầng không theo kịp

| Tiêu chí | Chặn producer | Buffer hữu hạn + gộp/bỏ | Lỗi stream |
|---|---|---|---|
| Tín hiệu | demand/credit/window ngược lên [C-S40-031] | chính sách tại chỗ [C-S40-014] | báo lỗi tới consumer |
| Bộ nhớ | thấp nếu upstream dừng được | bị chặn bởi kích thước buffer [C-S40-013] | thấp |
| Độ trễ | tăng ở upstream | tăng trong buffer rồi bị bỏ/gộp | kết thúc sớm |
| Mất dữ liệu | không | có thể có [C-S40-015] | toàn bộ phần còn lại |
| Dùng khi | dữ liệu phải đủ, đúng thứ tự | dữ liệu idempotent hoặc mới nhất là đủ | cấu hình sai hoặc vi phạm hợp đồng |
| Rủi ro | deadlock nếu chờ đồng bộ [C-S40-019] | bộ nhớ phình nếu buffer vô hạn [C-S40-017] | mất việc đang xử lý |

Tiêu chí quyết định là khả năng dừng upstream và ngữ nghĩa mất mát. Nếu upstream dừng được và dữ liệu không được mất, chặn là mặc định [C-S40-014]; nếu upstream không dừng được như nguồn bên ngoài hay sự kiện thời gian thực, phải chọn gộp hay bỏ có chủ đích [C-S40-015]. Lỗi stream chỉ nên là lựa chọn khi vi phạm hợp đồng là tín hiệu tốt hơn im lặng sai, còn chờ đồng bộ trong pipeline thì dễ đổi backpressure thành deadlock [C-S40-019].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất khi triển khai không phải thuật toán mà là các buffer ẩn và ranh giới không báo ngược: một toán tử giữ dữ liệu, một thread pool chia sẻ, hay một kết nối TCP multiplex. Flink phải lấy mẫu stack hoặc suy luận từ pool usage vì không có metric nào toàn diện [C-S40-028], và chưa có tín hiệu backpressure thống nhất xuyên hệ thống: Reactive Streams chỉ định nghĩa interface, gRPC dựa vào transport, HTTP/2 có window riêng [C-S40-029]. Vì vậy mỗi ranh giới công nghệ là một chỗ có thể mất tín hiệu.

Rủi ro thứ hai là cấu hình dựa trên trực giác: credit hay window quá nhỏ làm giảm thông lượng vì RTT [C-S40-030], còn buffer quá lớn che mất áp lực và đẩy độ trễ lên. Các ngưỡng cụ thể của Flink trong chương này chưa xác minh vì chỉ có một nguồn T2 và phụ thuộc phiên bản; kết quả thí nghiệm Node.js là một workload cụ thể, không nên ngoại suy sang mọi pipeline. Điểm cần đo trên hệ thật là phân bố độ trễ đuôi, độ sâu hàng đợi theo thời gian và tỉ lệ rớt, chứ không chỉ throughput trung bình.

## Điều chỉnh nhận thức

Cách hiểu ban đầu thường là backpressure đồng nghĩa với làm chậm producer. Nhánh này cho thấy nó là một thiết kế tín hiệu và chính sách: buffer ở mọi ranh giới [C-S40-002], demand hoặc credit đi ngược [C-S40-031], và mỗi tầng phải quyết định giữ, gộp, bỏ hay lỗi [C-S40-014]. Thí nghiệm Node.js lượng hóa hậu quả của việc bỏ qua tín hiệu: RSS đỉnh khoảng 87,81 MB so với 1,52 GB [C-S40-009], kèm GC chạy ít lần hơn nhưng sweep dài hơn khi không có backpressure [C-S40-010].

Điều vẫn mở là một hợp đồng xuyên hệ thống: làm sao để danh sách demand từ consumer đi qua HTTP/2, gRPC, hàng đợi tin nhắn và cơ sở dữ liệu mà không bị một tầng nào âm thầm biến thành buffer vô hạn [C-S40-029]. Quan sát cũng còn mở vì tín hiệu không được chuẩn hóa [C-S40-028]. Câu hỏi cho bước tiếp theo: liệu một giao diện chung cho credit và window, kèm metric chuẩn ở mỗi ranh giới, có khả thi hơn việc để từng thư viện tự định nghĩa? Đó là chỗ lý thuyết backpressure gặp thực tế vận hành.
