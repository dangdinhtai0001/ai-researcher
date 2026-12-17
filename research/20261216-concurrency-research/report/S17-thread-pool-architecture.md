# S17 — Thread pool: kiến trúc và vòng đời

<!-- drp-meta: profile=report kind=deep_dive -->

Bể luồng là câu trả lời mặc định của hầu hết runtime khi chương trình phải chạy nhiều việc ngắn: thay vì tạo một thread cho mỗi việc, hệ giữ một nhóm worker sống lâu và chuyển việc cho chúng qua hàng đợi [C-S17-001]. Nhưng chính vì hàng đợi và kích thước pool trở thành tham số điều khiển, bể luồng biến một bài toán đơn giản thành hai bài toán mới: độ trễ khi xếp hàng và khả năng cạn thread [C-S17-002]. Nhánh này tách hai bài toán đó bằng một câu hỏi duy nhất.

## Câu hỏi của nhánh

Bể luồng thực chất tối ưu điều gì so với tạo thread theo yêu cầu, và khi nào cái tối ưu đó biến thành điểm nghẽn?

## Phân tích chi tiết

### Tạo thread mới đắt ở đâu?

Một thread mới không chỉ là một hàm đang chạy: nó cần stack riêng, cấu trúc bookkeeping trong kernel và một syscall để tạo. Trên Linux glibc, stack mặc định là 8 MiB không gian ảo; tài liệu Apple dùng 512 KB cho secondary thread; đo trên phần cứng thời 2007, tạo thread mất khoảng 90 µs, còn một context switch trên Linux hiện đại chỉ khoảng 1,2–1,5 µs [C-S17-031]. Điều này cho thấy chi phí lớn nằm ở pha thiết lập tài nguyên chứ không phải ở chuyển ngữ cảnh thường xuyên, nên tái sử dụng thread đánh trúng đúng chỗ đắt.

Chi phí tài nguyên lộ rõ khi số thread tăng. Đo 10.000 thread trên Linux cho thấy khoảng 80 GiB bộ nhớ ảo nhưng chỉ khoảng 80 MiB resident, vì stack được đặt trước chứ chưa chạm tới; giới hạn thực tế vì thế đến từ không gian địa chỉ và các giới hạn kernel, không phải từ CPU [C-S17-032]. Nếu chỉ nhìn CPU, ta sẽ đánh giá quá thấp cái giá của thread; ngược lại nếu chỉ nhìn bộ nhớ ảo, ta lại đánh giá quá cao mức tiêu tốn thật.

Cả phía hủy cũng tốn công: joinable thread chỉ trả tài nguyên khi được join, detached thread tự trả khi kết thúc [C-S17-033]. Một kiến trúc tạo-rồi-hủy thread cho từng task vì thế lặp lại chi phí thiết lập và dọn dẹp trên mọi task; bể luồng cắt cả hai bằng cách giữ thread sống và tái dùng [C-S17-001]. Lập luận này yếu đi nếu runtime có thể làm thread rẻ hơn nhiều nhờ lập lịch M:N, và đó chính là hướng virtual thread khai thác [C-S17-018]. [chưa xác minh: chưa đủ nguồn độc lập]

Đánh đổi này không miễn phí: so với thread-per-task, bể luồng amortize chi phí tạo và hủy thread, cải thiện độ nhạy vì worker có sẵn khi request đến, nhưng đổi lại là độ trễ xếp hàng và nghĩa vụ tinh chỉnh kích thước pool [C-S17-011]. Nếu request đến thưa và mỗi task chạy lâu, thread-per-task đơn giản hơn và không có hàng đợi; ngược lại nếu request dày đặc và task ngắn, pool thắng rõ vì chi phí thiết lập thread được chia sẻ qua nhiều task.

### Hàng đợi task trung gian giải quyết gì?

Hàng đợi là điểm nối giữa người submit và worker: nó giữ task khi mọi worker bận, nên lời gọi submit trả về ngay với một Future thay vì chờ thread rảnh, và người gọi không cần biết task sẽ chạy trên worker nào [C-S17-007]. Nhờ vậy, producer và consumer tách rời về thời gian lẫn danh tính, điều kiện tiên quyết để pool tái sử dụng thread tùy ý [C-S17-001]. Không có hàng đợi, mỗi lần submit sẽ phải đồng bộ trực tiếp với một worker cụ thể.

Hàng đợi cũng là nơi chính sách kích thước thể hiện. Trong mô hình Java, dưới core pool size thì pool luôn tạo thread mới kể cả khi có thread rảnh; từ core trở lên nó ưu tiên xếp hàng; chỉ khi hàng đợi đầy mới tạo tới max; vượt max thì task bị reject [C-S17-005]. Hệ quả là kích thước hàng đợi và kích thước pool đánh đổi lẫn nhau: hàng đợi lớn với pool nhỏ tiết kiệm CPU và context switch nhưng có thể làm throughput thấp giả tạo, còn hàng đợi nhỏ đòi pool lớn hơn và dễ chạm overhead lập lịch [C-S17-012].

Ví dụ Tomcat làm điều này rất cụ thể: mặc định maxThreads 200, minSpareThreads 25, maxIdleTime 60.000 ms và maxQueueSize gần như vô hạn [C-S17-008]. Với hàng đợi không giới hạn, maximumPoolSize không bao giờ đạt tới, nên con số 200 chỉ là trần mềm còn hàng đợi mới là nơi quá tải tích tụ [C-S17-015]. Điều này cho thấy cấu hình đúng không nằm ở việc tăng maxThreads mà ở việc chọn sức chứa hàng đợi và chính sách từ chối.

Cách pool được sở hữu cũng khác nhau giữa các nền tảng: .NET có một thread pool toàn cục mỗi process do runtime quản lý, còn Java cho phép tạo nhiều ExecutorService độc lập với tham số riêng [C-S17-024]. Hệ quả là trong Java, hai nhóm task khác tính chất có thể bị nhốt chung một queue nếu lập trình viên không tách pool; còn trong .NET, mọi Task mặc định chia sẻ một pool và việc tăng min threads ảnh hưởng toàn process [C-S17-026].

### Vòng đời task đi qua những trạng thái nào?

Ở mức thấp nhất, vòng đời gồm: submit, xếp hàng, worker lấy ra và chạy, rồi công bố kết quả qua Future hoặc callback; nếu pool đã shutdown hoặc bão hòa, task bị reject thay vì chạy [C-S17-004]. Mỗi chuyển tiếp đều có thể chặn: submit có thể chặn nếu hàng đợi có giới hạn, worker có thể chặn trong task, và người chờ Future có thể chặn tới khi kết quả sẵn sàng [C-S17-007]. Vì vậy vòng đời task không độc lập với vòng đời pool.

Phía worker, sau mỗi task thread quay lại hàng đợi; nếu rảnh quá keepAliveTime và đang vượt core thì nó bị thu hồi [C-S17-006]. Phía pool, Java phân biệt shutdown (không nhận task mới nhưng chạy hết task đã xếp) với shutdownNow (hủy task đang chờ), rồi mới tới trạng thái kết thúc [C-S17-017]. Mô hình ExecutorService với vòng đời này có từ Java 5, khi ThreadPoolExecutor được đưa vào thư viện chuẩn [C-S17-019]. Bỏ qua bước shutdown là một lỗi kinh điển: thread không phải daemon có thể giữ tiến trình sống, trong khi thread pool .NET dùng background thread nên không giữ ứng dụng sống [C-S17-017].

Ngay cả khi task kết thúc, trạng thái của nó có thể không kết thúc theo: thread-local không được dọn giữa các task, nên dữ liệu của task trước rò rỉ sang task sau trên cùng thread [C-S17-016]. Đây là lý do các server như Tomcat có cơ chế renew thread sau khi context dừng [C-S17-016]. Nếu task giữ khóa hoặc future của task khác trong cùng pool, vòng đời có thể dừng vĩnh viễn ở trạng thái chờ [C-S17-014].

Hàng đợi có giới hạn hay không còn quyết định task phụ thuộc nhau có an toàn không: với hàng đợi không giới hạn, tài liệu khuyến nghị task hoàn toàn độc lập, còn nếu task phải chờ task khác trong cùng pool thì cần tách pool hoặc thiết kế lại để không chờ chéo, nếu không sẽ đối mặt thread-starvation deadlock [C-S17-003] [C-S17-014].

## Bảng so sánh hoặc ma trận

Bảng: So sánh bốn cách hiện thực mô hình thực thi theo cùng bộ tiêu chí.

| Tiêu chí | Fixed thread pool | Cached thread pool | Virtual thread mỗi task | Event loop + thread pool |
|---|---|---|---|---|
| Đơn vị đồng thời | worker cố định [C-S17-022] | worker co giãn [C-S17-022] | một virtual thread mỗi task [C-S17-013] | callback một thread + worker cho I/O blocking [C-S17-023] |
| Chi phí thread | thấp sau khởi tạo [C-S17-001] | dao động theo tải [C-S17-022] | rất thấp, không pool [C-S17-013] | cố định và nhỏ [C-S17-009] |
| Giới hạn đồng thời | đúng bằng pool size | không giới hạn thực tế | do semaphore quyết định [C-S17-027] | do số worker và event loop |
| Độ trễ khi tải tăng | xếp hàng [C-S17-012] | tạo thread liên tục [C-S17-022] | task mới ngay, chờ tài nguyên khác [C-S17-013] | nghẽn ở hàng đợi worker [C-S17-023] |
| Rủi ro chính | cạn thread nếu task phụ thuộc [C-S17-014] | thread bùng nổ [C-S17-022] | tài nguyên khác thành điểm nghẽn [C-S17-027] | file I/O chậm chặn worker [C-S17-023] |

Tiêu chí quyết định là loại workload: CPU-bound thì số thread hữu ích xấp xỉ số nhân, I/O-bound thì cần nhiều hơn; không có kích thước pool đúng cho mọi trường hợp [C-S17-025]. Đó là lý do libuv và .NET chọn hai điểm khác nhau trên phổ: libuv giữ 4 thread toàn cục cho file I/O và DNS [C-S17-009], còn .NET tự điều chỉnh số worker theo throughput đo được [C-S17-026]. Tomcat thì đặt mặc định 200 thread với hàng đợi không giới hạn, một lựa chọn ưu tiên độ trễ tiếp nhận hơn là phát hiện quá tải sớm [C-S17-008] [C-S17-015].

Lịch sử cho thấy các lựa chọn này không cố định: libuv đã nâng trần pool từ 128 lên 1024 thread, tăng stack lên 8 MB và đặt tên thread qua các phiên bản [C-S17-021], trong khi Tomcat chuyển từ pool riêng mỗi connector sang executor chia sẻ [C-S17-020]. Cùng một mô hình bể luồng, nhưng tham số mặc định phản ánh phần cứng và mục tiêu của thời điểm thiết kế, nên đọc tài liệu phải kèm as_of.

## Điểm nghẽn & rủi ro

Điểm nghẽn nguy hiểm nhất của bể luồng không phải hàng đợi mà là sự phụ thuộc giữa các task: task trong pool submit subtask cùng pool rồi chờ, mọi worker bị chặn, và không có chu trình khóa nào để công cụ phát hiện [C-S17-014]. Vấn đề thứ hai là hàng đợi không giới hạn: nó biến quá tải thành độ trễ và bộ nhớ tăng vô hạn thay vì tín hiệu reject sớm [C-S17-015]. Thứ ba, kích thước pool vẫn là tham số thực nghiệm vì phụ thuộc CPU-bound hay I/O-bound, nên mọi con số mặc định chỉ là điểm khởi đầu [C-S17-025]. Thứ tư, trạng thái thread-local rò rỉ qua task [C-S17-016] và việc thiếu shutdown giữ tài nguyên đến hết tiến trình [C-S17-017]. Một rủi ro nhận thức: các số liệu chi phí tạo thread được đo trên phần cứng cũ (Apple 2007; Linux 2018) và có thể không đại diện cho máy hiện tại, nên mọi quyết định định lượng cần đo lại [C-S17-010] [C-S17-031]. Rủi ro cuối cùng là giả định pool bảo vệ tài nguyên miễn phí: nó thực sự chặn số thread đồng thời để tránh cạn stack và tranh chấp scheduler [C-S17-030], nhưng mỗi task vẫn có thể giữ tài nguyên khác như connection, khóa hay bộ nhớ mà pool không hề biết - giới hạn thread không đồng nghĩa giới hạn tài nguyên. Và virtual thread không xóa bỏ bài toán đó; nó chỉ chuyển giới hạn từ số thread sang semaphore và tài nguyên phía sau [C-S17-013].

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ cho rằng bể luồng làm chương trình chạy nhanh hơn; thực tế nó làm giảm chi phí trên mỗi task và giới hạn mức đồng thời, chứ không làm công việc bên trong nhanh hơn [C-S17-028]. Thread có sẵn cũng giảm độ trễ khởi động vì chi phí tạo thread không còn nằm trên đường tới hạn của request [C-S17-029]. Một điều chỉnh nữa: thread trông rẻ trên CPU nhưng lại đắt ở không gian địa chỉ, nên lý lẽ đúng để dùng pool là tái sử dụng tài nguyên chứ không phải tiết kiệm vài microsecond [C-S17-032]. Với virtual thread, câu hỏi đã đổi: thay vì hỏi pool bao nhiêu thread, cần hỏi giới hạn concurrency bằng cấu trúc nào [C-S17-027]. Câu hỏi còn mở: với workload hỗn hợp CPU và I/O, kích thước pool tối ưu vẫn chưa có công thức đóng, và các nền tảng lớn tiếp tục chọn các điểm khác nhau trên phổ cố định-thích nghi [C-S17-025].
