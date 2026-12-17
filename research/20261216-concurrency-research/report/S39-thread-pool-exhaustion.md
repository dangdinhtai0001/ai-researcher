# S39 — Case study: cạn thread pool trong production

<!-- drp-meta: profile=report kind=deep_dive -->

Một service trả lời bình thường trong nhiều tháng, rồi vào một buổi chiều p99 bắt đầu tăng, không có deploy, không có lỗi rõ ràng, CPU vẫn thấp. Đây là hình dạng quen thuộc của sự cố cạn bể luồng (thread pool exhaustion), và chương này dựng lại cách đọc nó từ bằng chứng vận hành thay vì từ phỏng đoán.

## Câu hỏi của nhánh

Khi p99 tăng dần rồi đứng hẳn, làm sao từ log, thread dump và metric độ trễ để chứng minh rằng bể luồng đã cạn chứ không phải CPU quá tải, và nên sửa gốc nào thay vì tăng pool? Định nghĩa làm việc: cạn bể luồng là trạng thái mọi worker thread đều bận, nên task mới bị chặn, xếp hàng hoặc bỏ đi, kéo theo độ trễ, timeout và lỗi lan sang tầng khác [C-S39-001]. Câu hỏi này hẹp hơn câu hỏi chung ở chỗ nó đòi ba loại bằng chứng khớp nhau - trạng thái thread, độ sâu hàng đợi và mức CPU - chứ không chỉ một metric.

## Phân tích chi tiết

### Dấu hiệu nào phân biệt cạn pool với quá tải CPU?

Dấu hiệu phân biệt nằm ở chỗ CPU và thread nói hai chuyện khác nhau. Khi bể luồng cạn, CPU thường thấp hoặc vừa trong khi số thread hoạt động tăng, hàng đợi dài và độ trễ tăng; khi quá tải CPU thì CPU gần bão hòa và không nhất thiết có hàng đợi thread dài [C-S39-034]. Cách hình dung: thread đang kẹt chờ một tài nguyên khác không tiêu CPU, còn thread đang tính toán thì tiêu. Chuỗi hình thành điển hình cũng giải thích vì sao hai chỉ số tách nhau: một phụ thuộc chậm đi, mỗi task giữ thread lâu hơn, thông lượng phục vụ giảm trong khi tốc độ đến giữ nguyên, hàng đợi phình ra và tài nguyên phía sau cạn dần [C-S39-005].

Con số cụ thể giúp phân biệt rõ hơn. Trên .NET, sau khi mọi thread bị chặn, ThreadPool chờ khoảng một giây rồi mới thêm thread, và mỗi 0,5-1 giây thêm một thread; vì vậy đỉnh tải có thể chịu độ trễ hàng giây dù CPU còn rảnh [C-S39-033]. Nếu chỉ nhìn CPU, ta sẽ tưởng máy còn thừa sức; nếu nhìn độ trễ và tốc độ tăng thread, ta thấy pool đang chật vật. Ngược lại, một workload CPU-bound thật sẽ đẩy CPU lên gần 100% trước khi độ trễ xấu đi - và lúc đó tăng thread không giúp gì thêm.

Ở tầng web server, bức tranh còn rõ hơn. Tomcat mặc định 200 request thread và acceptCount 100: khi hết thread, kết nối mới chờ trong server socket hoặc hàng đợi của hệ điều hành; khi hàng đợi này đầy, kết nối bị từ chối hoặc timeout [C-S39-035]. Nghĩa là chậm có thể đã chuyển thành không kết nối được trong khi CPU vẫn nhàn. Hai metric bổ sung nhau: thread dump cho biết worker đang chờ gì, còn độ sâu hàng đợi (executor_queued_tasks hoặc getQueue()) cho biết bao nhiêu việc đang chờ [C-S39-036]. Một mình chỉ số active threads bằng max chưa đủ kết luận, vì bể có thể đầy vì thread đang chờ chứ không phải đang chạy.

### Thread dump cho thấy thread đang chờ gì?

Thread dump trả lời câu hỏi ai đang giữ cái gì. Trong JVM, mỗi thread chỉ ở một trạng thái tại một thời điểm: NEW, RUNNABLE, BLOCKED, WAITING, TIMED_WAITING hoặc TERMINATED; đây là trạng thái của máy ảo, không phản ánh trạng thái thread của hệ điều hành [C-S39-003]. Vì vậy đừng đọc từng thread: hãy đếm cụm. Đói luồng khác khóa chết ở chỗ không có chu trình chờ - thread sẽ chạy tiếp khi tài nguyên được giải phóng - nên JVM không báo deadlock, và người đọc phải tự nhận ra mẫu N stack giống nhau với N bằng kích thước bể [C-S39-002].

Đọc trạng thái cũng cần phân biệt ngữ nghĩa: BLOCKED là chờ monitor, còn WAITING và TIMED_WAITING thường là park hoặc wait có hoặc không có timeout; một cụm lớn TIMED_WAITING tại cùng một frame xin connection thường có nghĩa thread đang chờ tới timeout chứ không phải đang tính toán [C-S39-003]. Đây là lý do một dump toàn thread đang chờ lại nguy hiểm hơn một dump có vài thread RUNNABLE: không có tiến triển nào đang diễn ra.

Mẫu đáng nhớ nhất là hai cụm không cân xứng. Trong một sự cố điển hình, hàng trăm thread chờ connection DB trong khi một cụm nhỏ thread đang giữ connection và chờ dịch vụ downstream; p99 tăng vọt nhưng tỉ lệ lỗi phẳng và CPU thấp [C-S39-012]. Cụm lớn là triệu chứng, cụm nhỏ là nguyên nhân [C-S39-019]. Khi đọc dump, câu hỏi đúng không phải thread nào chậm mà là thread nào đang giữ tài nguyên mà kẻ khác chờ.

Có một cái bẫy đáng nêu: thread dump chỉ thấy thread, không thấy độ sâu hàng đợi [C-S39-036]. Một dump trông khỏe vẫn có thể che một hàng đợi khổng lồ. Vì vậy dump phải được ghép với metric hàng đợi và với nhiều lần chụp theo thời gian - nếu không, ta chỉ có một bức ảnh mà không biết thread đang kẹt hay đang bận di chuyển [C-S39-031]. Đây cũng là lý do virtual thread làm thay đổi cách chẩn đoán: mô hình thread-per-task không còn đúng khi thread ảo được dùng [C-S39-031].

### Cách sửa nào xử lý gốc thay vì tăng pool?

Câu trả lời ngắn: sửa tài nguyên phía sau, giới hạn hàng đợi, và cô lập công việc - tăng pool chỉ dời điểm bão hòa. Nguyên nhân gốc thường là connection DB, phụ thuộc HTTP hay khóa bị chậm hoặc bị giữ lâu, không phải bản thân thread [C-S39-019]. Tăng bể chỉ làm sự cố hiếm hơn và lâu hơn, trong khi tài nguyên phía sau vẫn là nút cổ chai thật.

Thứ hai là cấu hình hàng đợi có chủ đích. Với hàng đợi không giới hạn, ThreadPoolExecutor luôn xếp hàng khi đã đủ core thread, nên maximumPoolSize không bao giờ được dùng và hàng đợi có thể phình tới khi cạn bộ nhớ [C-S39-009]. Hàng đợi có giới hạn buộc hệ phải chọn điều gì xảy ra khi đầy: abort ném lỗi, caller-runs chạy trên thread gọi, discard bỏ task, discard-oldest bỏ task cũ nhất [C-S39-007]. CallerRunsPolicy đặc biệt hữu ích vì nó tự làm chậm tốc độ submit [C-S39-008]. Đây là áp lực ngược ở dạng thô: thà trả 503 nhanh còn hơn giữ request trong bộ nhớ mãi mãi. Các hệ lớn cũng làm vậy: Elasticsearch định nghĩa nhiều bể theo loại việc với hàng đợi hữu hạn và từ chối khi đầy, thường làm request thất bại thay vì treo [C-S39-026].

Thứ ba là cô lập và chuyển sang mô hình ít thread hơn. Một task trong bể submit task con vào cùng bể rồi chờ kết quả sẽ tạo khóa chết tài nguyên vĩnh viễn khi đủ task cha chiếm hết thread, dù không có mutex nào bị giữ vòng tròn [C-S39-018]. Tách bể cho các mức công việc, hoặc dùng composition thay vì chờ, tránh được hình dạng này. Về lâu dài, Tomcat 11 đã có tùy chọn executor virtual thread bên cạnh bể platform thread truyền thống [C-S39-020] - hướng tiến hóa từ thread-per-request sang tác vụ nhẹ hơn [C-S39-021]. Nhưng đẩy việc sang nơi khác không miễn phí: worker pool cũng hữu hạn, nên một task dài vẫn làm giảm kích thước hiệu dụng của pool cho các task khác [C-S39-025].

Thứ tư là bảo vệ quá tải ở tầng gọi. Thay vì nhận hết rồi kẹt, backend nên chỉ nhận lượng request xử lý được và từ chối phần dư nhẹ nhàng [C-S39-027]; ngân sách thử lại theo request (tối đa ba lần) và theo client (khoảng 10%) tránh bão retry [C-S39-027]. Adaptive throttling phía client tự giảm tốc khi tỉ lệ bị từ chối tăng, dựa trên lịch sử hai phút và quyết định cục bộ [C-S39-028]. Tín hiệu quá tải có thể là executor load average - số thread chạy hoặc sẵn sàng chạy, làm mượt theo hàm mũ, từ chối khi vượt số processor [C-S39-029].

Bằng chứng đo được ủng hộ hướng bớt chặn thread hơn là thêm thread: trong tutorial chính thức của .NET, với 125 kết nối đồng thời, endpoint chặn thread cho độ trễ trung bình 3,48 s thay vì khoảng 500 ms khi tải thấp, endpoint tệ hơn đạt 15,42 s; sau khi chuyển sang async/await, độ trễ trung bình còn 532 ms và số thread thấp hơn nhiều [C-S39-010]. Điều này cho thấy nút cổ chai là thread bị giữ, không phải số thread ít. Về kích thước, tăng connection/thread tuyến tính theo người dùng là phản tác dụng vì quá nhiều thread gây chuyển ngữ cảnh và tranh chấp; một bể nhỏ bão hòa với thread chờ thường cho thông lượng tốt hơn, và HikariCP nêu công thức khởi điểm ((số nhân × 2) + số spindle) cho database [C-S39-013]. Nếu một thread cần nhiều connection đồng thời, kích thước tối thiểu để tránh khóa chết là Tn × (Cm − 1) + 1 [C-S39-016]. Việc chọn hàng đợi lớn hay nhỏ cũng là đánh đổi: hàng đợi lớn giảm CPU và overhead nhưng có thể làm thông lượng thấp giả tạo, hàng đợi nhỏ cần bể lớn hơn để giữ CPU bận [C-S39-014].

## Bảng so sánh hoặc ma trận

Bảng: Bốn nền tảng bể luồng theo cùng bộ tiêu chí vận hành.

| Tiêu chí | Java ThreadPoolExecutor | .NET ThreadPool | libuv worker pool | Python ThreadPoolExecutor |
|---|---|---|---|---|
| Đơn vị worker | Thread nền tảng do thread factory tạo | Thread pool chung mỗi process [C-S39-022] | 4 worker mặc định [C-S39-024] | Tối đa min(32, cpu+4) [C-S39-023] |
| Hàng đợi | Người dùng chọn: vô hạn hoặc hữu hạn [C-S39-006] | Hàng đợi công việc nội bộ | Hàng đợi công việc dùng chung [C-S39-024] | Hàng đợi nội bộ |
| Khi cạn | Tùy rejection handler [C-S39-007] | Thread được thêm dần theo heuristic [C-S39-033] | Task khác chờ trong pool [C-S39-024] | Task chờ trong hàng đợi |
| Điểm yếu điển hình | Queue vô hạn che quá tải [C-S39-009] | Thread injection chậm gây trễ đỉnh [C-S39-033] | Vài task chậm chặn mọi I/O dùng pool [C-S39-025] | Blocking trong worker làm cạn nhanh |
| Cách quan sát | Active count, queue size, dump [C-S39-036] | Thread count, queue length, stack | Độ trễ task, log worker | Dump thread, độ trễ future |

bảng cho thấy cùng một hiện tượng cạn bể nhưng cơ chế khác nhau. Java để người dùng chọn hàng đợi và chính sách từ chối [C-S39-006], .NET tự thêm thread nhưng chậm [C-S39-033], libuv chỉ có bốn worker mặc định nên vài task chậm là đủ [C-S39-024], còn Python mặc định nhiều worker hơn vì kỳ vọng I/O [C-S39-023]. Lịch sử giải thích sự khác biệt: ThreadPoolExecutor có từ Java 5 [C-S39-021], .NET gom mọi nhu cầu vào một pool chung [C-S39-022], libuv gom file system, DNS, crypto vào cùng bốn worker [C-S39-024]. Tiêu chí quyết định khi chọn mô hình là: ai kiểm soát hàng đợi, ai kiểm soát số thread, và khi cạn thì hệ báo lỗi hay treo.

## Điểm nghẽn & rủi ro

Rủi ro nghiêm trọng nhất là khóa chết tài nguyên ẩn trong chính bể: task cha giữ thread và chờ task con cùng bể, nên khi đủ task cha thì không còn thread nào chạy task con [C-S39-018]. JVM có thể không báo deadlock vì không có chu trình khóa theo nghĩa monitor, nên sự cố hiện ra như một vụ treo im lặng chứ không như lỗi.

Rủi ro thứ hai là hàng đợi không giới hạn biến suy giảm thành sập: queue phình tới cạn bộ nhớ, và khi phụ thuộc hồi phục, hệ vẫn tiếp tục xử lý backlog của các request đã timeout từ lâu [C-S39-009]. Kèm theo là bão retry: nếu client thử lại không có ngân sách, lưu lượng có thể tăng gấp nhiều lần đúng lúc backend yếu nhất [C-S39-027].

Rủi ro thứ ba là chẩn đoán sai vì thiếu bằng chứng ghép: dump chỉ thấy thread [C-S39-036], còn hàng đợi chỉ thấy qua metric; nếu chỉ có một trong hai, ta dễ kết luận rằng CPU rảnh nên không phải lỗi của service. Trong khi đó Tomcat có thể đã đầy 200 thread và kết nối mới đang chờ trong hàng đợi hệ điều hành [C-S39-035], một trạng thái không hề hiện ra như CPU cao.

Rủi ro thứ tư là sửa triệu chứng: tăng pool làm sự cố thưa hơn nhưng tài nguyên phía sau vẫn cạn, và càng nhiều thread thì tranh chấp càng tăng [C-S39-019], [C-S39-013]. Một ca cụ thể được ghi lại - p99 từ 180 ms lên 30 s, CPU 12%, 16 worker cùng park chờ connection DB - là chưa xác minh vì chỉ có một nguồn blog T3 [C-S39-011], nhưng nó khớp với mẫu hai cụm đã được hai nguồn độc lập mô tả [C-S39-012].

## Điều chỉnh nhận thức

Hiểu biết ban đầu thường là pool đầy thì tăng pool. Sau nhánh này, điều cần sửa là: bể luồng là tài nguyên hữu hạn được thiết kế để giới hạn, không phải để mở rộng vô hạn; tăng bể chỉ dời điểm bão hòa và có thể làm tranh chấp nặng hơn [C-S39-004], [C-S39-013]. Điều thứ hai cần sửa là niềm tin pool đầy nghĩa là CPU bận: bằng chứng cho thấy CPU thấp cùng hàng đợi dài mới là dấu hiệu đặc trưng của cạn bể [C-S39-034], [C-S39-032].

Câu hỏi còn mở: chưa có giải pháp vạn năng cho quá tải, vì xử lý đúng phụ thuộc ngữ nghĩa request và hiểu biết hệ thống [C-S39-030]. Và về quan sát, thread dump vẫn không thấy hàng đợi, nên phải ghép dump với metric - một khoảng trống đặc biệt khó khi virtual thread thay đổi giả định thread-per-task [C-S39-031].
