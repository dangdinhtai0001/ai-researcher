# S34 — Khi event loop có nhiều thread: async đa luồng

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra cancellation là sự kiện đồng thời với completion; chương này mở rộng cùng câu hỏi đó ra cấp runtime: điều gì xảy ra khi một chương trình không còn một vòng lặp sự kiện duy nhất mà có nhiều vòng lặp chạy song song trên nhiều thread? [C-S34-001] Câu trả lời ngắn là code async quay lại đúng các vấn đề bộ nhớ chia sẻ của đa luồng, cộng thêm một lớp race mới về việc callback chạy trên vòng lặp nào [C-S34-039].

## Câu hỏi của nhánh

Nhiều vòng lặp sự kiện chạy song song trên nhiều thread thay đổi bản chất của race như thế nào, và dữ liệu chia sẻ giữa hai vòng lặp cần được đồng bộ bằng gì để chương trình còn xác định? [C-S34-037] [C-S34-040]

## Phân tích chi tiết

### Khi nào một chương trình thật sự có nhiều vòng lặp sự kiện?

Điểm xuất phát là một ràng buộc kiến trúc: libuv thiết kế mỗi vòng lặp sự kiện gắn với một thread, cho phép nhiều vòng lặp cùng tồn tại miễn là mỗi vòng lặp chạy trên thread riêng, và API của vòng lặp cùng handle không thread-safe trừ chỗ được ghi rõ [C-S34-001]. Vì vậy nhiều vòng lặp không phải là một vòng lặp bị chia sẻ cho nhiều thread; đó là nhiều vòng lặp độc lập, mỗi vòng lặp sở hữu tập handle và callback của nó. Trong Node.js, worker_threads chạy JavaScript song song trên nhiều thread trong cùng process và có thể chia sẻ bộ nhớ qua SharedArrayBuffer hoặc chuyển ArrayBuffer, khác với child_process và cluster vốn cách ly bộ nhớ [C-S34-002]. libuv vốn được viết cho Node.js [C-S34-023], và worker_threads chỉ được thêm từ v10.5.0 [C-S34-025]. Đây là mô hình chuẩn của một chương trình async đa luồng: một process, nhiều thread, nhiều vòng lặp, và một không gian địa chỉ chung.

Cần phân biệt mô hình này với mô hình một vòng lặp cộng bể luồng, vốn là Node.js cổ điển: chỉ có một event loop orchestrate mọi callback JavaScript, còn các việc blocking được đẩy sang worker pool; bể luồng của libuv là tài nguyên toàn cục dùng chung cho mọi vòng lặp [C-S34-004]. Sự khác biệt không chỉ là số thread. Trong mô hình một vòng lặp, mọi callback JavaScript vẫn tuần tự trên một thread, nên trạng thái JavaScript không cần khóa giữa các callback. Trong mô hình nhiều vòng lặp, hai callback có thể chạy đồng thời trên hai thread và cùng chạm một vùng nhớ, nên mọi lập luận về loại trừ tương hỗ phải làm lại từ đầu.

Các runtime lớn minh họa cùng một phổ thiết kế. Tokio mặc định dùng bộ lập lịch multi-thread chạy future trên bể luồng work-stealing với một worker cho mỗi nhân CPU, và cung cấp bộ lập lịch current-thread cho trường hợp đơn luồng [C-S34-003]. Netty tổ chức NioEventLoopGroup như một vòng lặp sự kiện đa luồng xử lý I/O, tách boss group nhận kết nối và worker group xử lý lưu lượng, với ánh xạ thread-channel phụ thuộc implementation và cấu hình [C-S34-010]. Go thì chọn hướng M:N: runtime ghép nhiều goroutine lên một tập thread hệ điều hành và chuyển goroutine khác sang thread còn chạy được khi một goroutine bị chặn ở syscall [C-S34-009]. Ba thiết kế khác nhau nhưng cùng trả lời một câu hỏi: làm sao chạy nhiều tác vụ async song song mà vẫn giữ được bất biến bộ nhớ.

### Dữ liệu chia sẻ giữa hai vòng lặp cần đồng bộ gì?

Câu trả lời có thể phát biểu chính xác bằng happens-before. Mô hình bộ nhớ Go định nghĩa data race là hai truy cập cùng một địa chỉ, ít nhất một là ghi, và không được sắp thứ tự bởi quan hệ happens-before; chương trình không có data race thì chạy nhất quán tuần tự, tính chất gọi là DRF-SC [C-S34-024]. Vì thế yêu cầu tối thiểu để chia sẻ dữ liệu giữa hai vòng lặp là tạo một cạnh happens-before giữa phía ghi và phía đọc: channel, mutex hoặc thao tác atomic; mô hình bộ nhớ Go yêu cầu serialize truy cập và bảo đảm send trên channel xảy ra trước receive tương ứng [C-S34-040].

Cụ thể theo từng ngôn ngữ, cách hiện thực cạnh này khác nhau. Worker JavaScript dùng SharedArrayBuffer cộng Atomics, hoặc postMessage theo structured clone; asyncio dùng call_soon_threadsafe và run_coroutine_threadsafe để marshal công việc về thread của vòng lặp; Tokio dùng Arc cùng các primitive đồng bộ [C-S34-041]. Điểm chung là không có cách chia sẻ nào miễn phí: message passing trả chi phí serialize, còn bộ nhớ chia sẻ trả chi phí đồng bộ và rủi ro bỏ sót.

Con số minh họa cho thấy vì sao phải nghiêm túc với chi phí đó. Bể luồng libuv mặc định chỉ có 4 thread và đổi được bằng UV_THREADPOOL_SIZE, tối đa 1024; nhiều thread hơn thường tăng thông lượng nhưng tốn bộ nhớ hơn [C-S34-012]. Tokio thì giới hạn hàng đợi cục bộ mỗi worker ở 256 task, worker rảnh lấy một nửa hàng đợi của worker khác, và kiểm tra I/O sau mỗi 61 task [C-S34-007]. Những con số này không phải chi tiết vụn vặt: chúng quyết định độ trễ đuôi và mức tranh chấp khi nhiều vòng lặp cùng chia nhau vài thread hoặc vài nhân CPU.

Một trace tối thiểu làm rõ chỗ bộ nhớ chia sẻ đổi bản chất vấn đề. Giả sử hai vòng lặp cùng tăng một bộ đếm trong SharedArrayBuffer: A đọc 0, B đọc 0, A ghi 1, B ghi 1; kết quả cuối là 1 thay vì 2 dù cả hai lần tăng đều đã chạy. Đây chính là read-modify-write không nguyên tử, và là data race theo định nghĩa ở trên [C-S34-013]. Điều này cho thấy khóa hay Atomics không phải là tối ưu hóa hiệu năng mà là điều kiện để kết quả có nghĩa; nếu hai lần tăng được bọc trong cùng một khóa thì trace chỉ còn hai kết quả tuần tự 1 rồi 2. Ngược lại, nếu bỏ qua đồng bộ, chương trình vẫn chạy nhưng cho kết quả phụ thuộc lịch trình không quan sát được.

### Vì sao giả định single-threaded của thư viện trở thành bẫy?

Trong một vòng lặp đơn, mọi callback chạy liền đến hết và chỉ nhường quyền tại await, tạo loại trừ tương hỗ theo cấu trúc; đó là lý do các thư viện async quen thuộc giả định ngầm rằng trạng thái của chúng không bị chạm đồng thời [C-S34-037]. Khi nhiều vòng lặp chạy trên thread, thực thi mang tính preemptive: thread bị ngắt tại điểm bất kỳ, nên lập luận chỉ xét các điểm await không còn đủ và cần lock, mutex hoặc semaphore [C-S34-020]. Java gọi hai dạng lỗi đi kèm là thread interference và memory consistency errors [C-S34-031]. Giả định cũ không biến mất có thông báo; nó vỡ âm thầm trong thư viện được viết cho môi trường đơn luồng.

Hệ quả cụ thể là gọi API của vòng lặp từ sai thread trở thành bug thật. Vòng lặp libuv không thread-safe, còn đối tượng asyncio không thread-safe và chế độ debug sẽ ném lỗi khi bị gọi từ thread sai [C-S34-019]. Điều này không chỉ là chuyện crash: một callback bị đẩy vào hàng đợi của vòng lặp A trong khi dữ liệu của nó do vòng lặp B sở hữu tạo ra race logic về quyền sở hữu, ngay cả khi từng dòng lệnh đều hợp lệ [C-S34-039].

Tầng thread pool làm bẫy tinh vi hơn. Trong libuv, I/O mạng luôn diễn ra trên thread của chính vòng lặp, còn bể luồng chỉ xử lý file, DNS và việc người dùng đẩy vào, với callback hoàn tất được gọi trên thread của vòng lặp [C-S34-005]. Chặn một thread của vòng lặp chỉ làm đói client của vòng lặp đó, nhưng làm cạn bể luồng toàn cục mặc định 4 thread thì mọi vòng lặp đều bị ảnh hưởng [C-S34-021]. Nghĩa là một tác vụ file I/O chậm trên vòng lặp A có thể làm vòng lặp B đứng dù B không hề chia sẻ dữ liệu với A. Một ví dụ định lượng: trên thread của loop, stringify một object 50 MB mất khoảng 0,7 giây và parse mất khoảng 1,3 giây [C-S34-011], trong khi loop đó không phục vụ client nào. Và khi task của Tokio chạy trên thread khác nơi spawn hoặc được chuyển giữa các thread lúc tạm dừng ở await [C-S34-006], mọi trạng thái còn dùng sau await phải Send; một Rc giữ qua await bị từ chối biên dịch chính vì lý do này [C-S34-022].

### Mô hình nào giảm rủi ro: thread-per-core, work-stealing hay actor?

Không có mô hình nào miễn nhiễm, nhưng chúng giảm rủi ro ở các điểm khác nhau. Thread-per-core giữ mỗi vòng lặp trên một thread cố định, như thiết kế loop-per-thread của libuv [C-S34-001], nên trạng thái cục bộ không bị migration và cache cục bộ được giữ; cái giá là khó cân bằng tải giữa các nhân khi công việc không đều. Work-stealing, như Tokio, làm ngược lại: worker rảnh trộm một nửa hàng đợi của worker khác [C-S34-007], đổi lấy migration và ràng buộc Send cùng 'static [C-S34-015]. Với workload I/O-heavy, worker threads của Node.js lại không giúp nhiều vì I/O bất đồng bộ sẵn có hiệu quả hơn; worker hợp với CPU-intensive [C-S34-016].

Actor và message passing né bộ nhớ chia sẻ bằng cách sao chép thông điệp hoặc chuyển quyền sở hữu. Node.js cho thấy hai mức: worker nhận bản serialize qua postMessage vì chỉ vòng lặp sự kiện được thấy namespace JavaScript của ứng dụng [C-S34-017], còn cluster cách ly hẳn bộ nhớ giữa các process và buộc state chung sang store ngoài [C-S34-018]. So sánh ba mô hình mở rộng, gồm nhiều process, worker threads và nhiều vòng lặp trong một process, cho thấy mức chia sẻ bộ nhớ tăng dần thì chi phí đồng bộ cũng tăng dần, còn mức cách ly giảm dần [C-S34-028]. Nếu ưu tiên an toàn bộ nhớ, process là lựa chọn mặc định; nếu ưu tiên chia sẻ dữ liệu lớn, nhiều vòng lặp trong một process là lựa chọn nhưng phải trả giá bằng kỷ luật đồng bộ.

Các runtime còn khác nhau ở cách chúng trộn concurrency với parallelism. Concurrency là bố cục các tiến trình độc lập, parallelism là thực thi đồng thời; nhiều vòng lặp trên nhiều thread là song song thật sự chứ không chỉ đồng thời [C-S34-032]. Go ghép goroutine lên thread kiểu M:N, Tokio dùng bể worker work-stealing, libuv chạy một vòng lặp mỗi thread, asyncio giữ một vòng lặp cộng executor thread [C-S34-029]. Python thêm một tầng đặc biệt: GIL ngăn nhiều thread chạy mã Python cùng lúc; free-threading thay bằng per-object lock nhưng chỉ bảo vệ ở mức từng object, không biến chuỗi thao tác thành nguyên tử [C-S34-030]. Điều này cho thấy bỏ GIL không xóa race; nó chỉ làm race trở nên thật sự song song và khó tái hiện hơn.

## Bảng so sánh hoặc ma trận

Bảng: So sánh các mô hình đa vòng lặp theo mức chia sẻ bộ nhớ, cơ chế đồng bộ và rủi ro chính.

| Mô hình | Đơn vị song song | Chia sẻ bộ nhớ | Đồng bộ điển hình | Rủi ro chính |
|---|---|---|---|---|
| Một loop + worker pool | Thread trong pool | Không cho JS; pool chung | Hàng đợi task của libuv [C-S34-004] | Cạn pool làm mọi loop đói [C-S34-021] |
| Nhiều loop cùng process | Thread, mỗi loop một thread | Toàn bộ heap | Mutex, atomic, channel [C-S34-040] | Data race, gọi API sai thread [C-S34-019] |
| Work-stealing runtime | Task migrate giữa worker | Toàn bộ heap | Send + Arc + primitive [C-S34-038] | Giữ dữ liệu không Send qua await [C-S34-022] |
| Worker threads + SAB | Thread trong process | SharedArrayBuffer | Atomics [C-S34-013] | Mất cập nhật khi không đồng bộ [C-S34-013] |
| Nhiều process (cluster) | Process | Không | IPC, store ngoài [C-S34-018] | Chi phí giao tiếp, state phân tán |
| asyncio + executor | Một loop + thread phụ | Heap, nhưng loop không thread-safe | call_soon_threadsafe [C-S34-008] | Chạm đối tượng loop từ sai thread [C-S34-019] |

Tiêu chí quyết định trong bảng là mức chia sẻ bộ nhớ: càng lên trên, dữ liệu càng ít được chia sẻ và rủi ro càng thấp, nhưng chi phí giao tiếp và giới hạn mở rộng càng cao. Hàng work-stealing nằm giữa vì nó chia sẻ toàn bộ heap nhưng bắt compiler kiểm tra Send, biến một phần rủi ro thành lỗi biên dịch thay vì lỗi chạy [C-S34-038].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là bể luồng toàn cục của libuv: chỉ 4 thread mặc định phục vụ file, DNS và việc người dùng đẩy vào cho mọi vòng lặp trong process, nên một tác vụ chậm có thể làm cạn pool và kéo mọi vòng lặp xuống [C-S34-012] [C-S34-021]. Điểm nghẽn thứ hai là độ trễ đuôi trong bộ lập lịch work-stealing: một task dài giữ worker, và các task khác phải chờ dù được trộm sang thread khác; Tokio bảo đảm công bằng chỉ dưới giả định task không chặn thread và số task có giới hạn [C-S34-007] [C-S34-015]. Điểm nghẽn thứ ba là ranh giới thread-safety của thư viện: asyncio và libuv chỉ an toàn khi dùng đúng thread, còn debug mode của asyncio phát hiện callback chậm quá 100 mili giây chứ không phát hiện data race [C-S34-019] [C-S34-036].

Rủi ro lớn nhất là ảo giác an toàn: người viết thấy async và await rồi kết luận không cần khóa, trong khi định nghĩa data race chỉ quan tâm truy cập đồng thời có được sắp thứ tự hay không [C-S34-024]. Một rủi ro thứ hai là ngoại suy quá xa từ tài liệu: tuyên bố về cross-origin isolation của SharedArrayBuffer mới có một nguồn T2 nên chưa xác minh đầy đủ, và các chi tiết như NUMA vẫn được tài liệu Tokio ghi là hạn chế chứ chưa có giải pháp đóng [C-S34-035] [C-S34-033]. Cuối cùng, ngân sách nghiên cứu của section này không có benchmark đa vòng lặp tự đo; các con số dùng trong chương đều lấy từ tài liệu chính thức, nên kết luận về hiệu năng cụ thể trên máy thật vẫn cần kiểm chứng.

## Điều chỉnh nhận thức

Hiểu biết trước đây nên sửa: async không có nghĩa là không có race. Ngay trong một vòng lặp, race logic vẫn tồn tại giữa các điểm await [C-S34-037]; khi nhiều vòng lặp chạy trên thread, race dữ liệu thật quay lại đầy đủ và thêm race về việc callback chạy trên vòng lặp nào [C-S34-039]. Câu hỏi còn mở là làm sao xây dựng công cụ phát hiện race xuyên nhiều vòng lặp một cách tất định, và liệu thread-per-core hay work-stealing sẽ là mặc định cho các hệ đa nhân ngày càng nhiều nhân và phức tạp về topology.
