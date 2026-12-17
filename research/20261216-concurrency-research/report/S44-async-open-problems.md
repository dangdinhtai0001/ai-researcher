# S44 — Vấn đề mở: cancellation, structured concurrency và memory model cho async

<!-- drp-meta: profile=report kind=deep_dive -->

Sau khi async/await đã trở thành cú pháp quen thuộc, phần khó còn lại không còn là viết async thế nào mà là vòng đời và bộ nhớ: hủy đến cùng lúc với hoàn thành, tác vụ sống lâu hơn khối lệnh đã sinh ra nó, và continuation được chuyển giữa các thread. S33 đã phân tích race phát sinh khi hủy hoặc timeout; S34 đã cho thấy khi có nhiều event loop, async quay lại đúng bài toán bộ nhớ chia sẻ của đa luồng. Chương này đánh giá ba vấn đề còn mở: cancellation cleanup, structured concurrency và memory model cho async, đồng thời chỉ ra chỗ nào đã có câu trả lời ổn định và chỗ nào chưa có lời giải được chấp nhận rộng rãi [C-S44-013][C-S44-001][C-S44-012]. Hiệu năng scheduler và backpressure không nằm trong phạm vi ở đây.

## Câu hỏi của nhánh

Những vấn đề nào của async chưa có lời giải được chấp nhận rộng rãi?

Ba ứng viên được xét theo cùng một bộ tiêu chí: (1) đã có đặc tả hay chưa, (2) implementation có cưỡng chế được bảo đảm đó hay chỉ khuyến khích, và (3) các ngôn ngữ có hội tụ về cùng ngữ nghĩa hay mỗi bên chọn một hướng? Ứng viên thứ nhất là tính đúng của cleanup khi bị hủy [C-S44-013][C-S44-019]; thứ hai là structured concurrency (đồng thời có cấu trúc) có thực sự khép kín vòng đời tác vụ hay không [C-S44-001]; thứ ba là memory model (mô hình bộ nhớ) mô tả điều gì được bảo đảm khi continuation chạy tiếp trên thread khác [C-S44-009][C-S44-012]. Các câu hỏi con Q-S44-01 đến Q-S44-10 trong plan lần lượt hỏi định nghĩa, cơ chế, ví dụ, đánh đổi, cạm bẫy, lịch sử, so sánh, vấn đề mở và lý do cleanup khó đúng; phần dưới gom chúng vào ba nhánh lập luận của outline.

## Phân tích chi tiết

### Vì sao cleanup khi cancel vẫn khó đúng?

Hủy trong hầu hết hệ async là một lời *yêu cầu*, không phải một hành động tức thời. Ở Go, `CancelFunc` nói cho tác vụ biết nên bỏ việc nhưng không chờ việc đó dừng, và kênh `Done` có thể đóng bất đồng bộ sau khi hàm cancel đã trả về [C-S44-003]. Kotlin ném `CancellationException` tại điểm suspend kế tiếp, còn Swift chỉ đặt một cờ Boolean, chạy các cancellation handler và hủy tác vụ con, chứ không dừng hàm tùy ý [C-S44-002][C-S44-007]. Hệ quả là cleanup chạy *đồng thời* với công việc mà nó dọn dẹp: nó phải idempotent, phải chịu được việc bị gọi khi công việc vẫn đang ghi dở, và không được giả định rằng đã cancel nghĩa là đã dừng.

Khó khăn thứ hai là cleanup thường chạy *bên trong* chính scope đã bị hủy. Trio dùng hủy kiểu level-triggered: một khi scope đã bị hủy, mọi thao tác có thể hủy trong scope đó tiếp tục ném `Cancelled`, kể cả `await` trong `finally` [C-S44-013]. Kotlin gặp cùng vấn đề ở dạng khác: `finally` không được gọi hàm suspend trừ khi bọc trong `NonCancellable` [C-S44-004]. Nếu không có shield hoặc `NonCancellable`, đoạn cleanup có thể bị hủy lần nữa và bỏ dở đúng lúc cần hoàn tất.

Khó khăn thứ ba là giá trị có thể bị mất giữa lúc nhận và lúc đóng. Kotlin gọi hiện tượng này là prompt cancellation: một coroutine đã nhận được tài nguyên nhưng bị hủy trước khi kịp đóng sẽ làm rò tài nguyên, nên tài liệu khuyến nghị giữ tài nguyên trong biến và đóng trong `finally` [C-S44-004]. Tài liệu Trio bổ sung một quan sát tinh tế: async cleanup như `__aexit__` hay `close` vẫn có thể bị hủy, nhưng được yêu cầu thực hiện mức cleanup tối thiểu trước khi ném `Cancelled`; ví dụ khi đóng socket TLS, dù không gửi được thông báo shutdown, socket nền vẫn phải được đóng [C-S44-019].

Khó khăn thứ tư là scope phải chờ tác vụ con bất kể hủy. `StructuredTaskScope.close()` của Java luôn chờ các thread con kết thúc, kể cả thread không phản hồi interrupt, nên việc đóng scope có thể bị treo vô hạn [C-S44-008]. Tổng hợp lại, cleanup đúng gồm ba tính chất: dừng được, chạy đúng một lần, và giải phóng tài nguyên. Cấu trúc ngôn ngữ chỉ cưỡng chế được tính chất cuối cùng (phải chờ); hai tính chất đầu vẫn phụ thuộc vào kỷ luật của người viết code.

### Structured concurrency giải quyết điều gì?

Structured concurrency tổ chức các tác vụ đồng thời thành một cây: tác vụ con không thể sống lâu hơn phạm vi đã tạo ra nó, và thoát khỏi phạm vi phải chờ mọi tác vụ con kết thúc [C-S44-001]. Đây là phiên bản đồng thời của nguyên tắc khối lệnh tuần tự. Lợi ích không phải là chạy song song nhiều hơn mà là khôi phục khả năng suy luận cục bộ: khi một hàm trả về, ta biết các tác vụ con của nó đã xong; lỗi từ con có thể được ném lại ở cha như lỗi từ call stack; và các khối `with`/`try` không còn bị phá vỡ bởi tác vụ chạy nền sống ngoài tầm kiểm soát.

Cơ chế đằng sau rất nhất quán giữa các hệ. Một nursery, task group hay scope giữ tập tác vụ con; khi một con lỗi, các con khác bị hủy và cha chờ chúng hoàn tất rồi mới ném ngoại lệ. Task group của Swift luôn chờ mọi tác vụ con trước khi trả về, kể cả khi thân hàm đã trả về sớm, và hủy các con chưa xong nếu scope thoát bằng lỗi [C-S44-021]. `asyncio.TaskGroup` của Python gom lỗi thành `ExceptionGroup`, hủy các tác vụ còn lại khi một tác vụ lỗi, và dùng chính cơ chế hủy nội bộ cho timeout [C-S44-005]. `StructuredTaskScope` của Java hiện thực hóa cùng ý tưởng bằng khối `try`-with-resources và `join()` [C-S44-008].

Điều structured concurrency *không* giải quyết là ngữ nghĩa hủy bên trong. Như nhánh trước đã chỉ ra, hủy vẫn hợp tác ở Kotlin, Swift và Go [C-S44-002][C-S44-007], nên scope chỉ bảo đảm chờ con xong, không bảo đảm con dừng nhanh. Nó cũng không giải quyết cleanup suspend: Trio vẫn phải mở scope shield để cleanup có thể chặn [C-S44-013]. Và mọi hệ đều có escape hatch: Swift có unstructured task và detached task, Kotlin có `GlobalScope`, Go vẫn truyền `context.Context` thủ công qua từng hàm thay vì ràng buộc theo scope [C-S44-011]. Guarantee vì thế là cục bộ theo scope, không tự động lan sang thư viện không tuân thủ.

Về lịch sử, ý tưởng này không sinh ra từ một thư viện duy nhất: bài của Smith năm 2018 dẫn lại bài của Martin Sústrik về structured concurrency, libdill, supervisor của Erlang, fork/join, `rayon::scope` và `errgroup` của Go [C-S44-014] (chưa xác minh vì chỉ có một nguồn T3). Từ đó nó lan sang Python (nursery của Trio, rồi `TaskGroup` 3.11), Swift (SE-0304, triển khai từ 5.5), Kotlin (coroutine scope) và Java (chính thức từ JDK 28). Sự hội tụ này cho thấy phần *cấu trúc* của vấn đề đã gần có lời giải chấp nhận rộng rãi.

### Memory model hiện tại thiếu gì cho continuation?

Khi một continuation (phần tiếp tục) được resume trên thread khác, dữ liệu ghi trước `await` phải nhìn thấy được sau `await`. Cầu nối là quan hệ happens-before do runtime tạo ra khi đưa tác vụ vào hàng đợi và đánh thức nó. Một số hệ đã đặc tả tường minh phần này: `StructuredTaskScope` của Java ghi rõ thao tác trước `fork` happens-before tác vụ con, tác vụ con happens-before thread lấy kết quả qua `Subtask.get()`, và nếu kết quả góp vào `join` thì tác vụ con happens-before owner trở về từ `join` [C-S44-009]. Go memory model đặc tả việc tạo goroutine được đồng bộ trước khi goroutine chạy, cùng gửi/nhận channel và unlock/lock mutex [C-S44-010].

Nhưng phần lớn còn lại nằm ở khoảng hở. Go memory model nói rõ các package phải tự ghi tài liệu bảo đảm đồng bộ của mình, và `context` chỉ cam kết an toàn khi nhiều goroutine dùng đồng thời [C-S44-011]. Rust Reference nói thẳng memory model của Rust chưa hoàn chỉnh và chưa được quyết định đầy đủ [C-S44-012]. Swift định nghĩa executor exclusive bằng thứ tự happens-before toàn phần giữa các job [C-S44-015], tức là mô hình bộ nhớ là một phần của thiết kế task/executor chứ không chỉ của thread. C++ có `stop_token` cho hủy hợp tác từ C++20, nhưng đó là cơ chế tín hiệu hủy, không phải đặc tả chuyển giao bộ nhớ giữa các continuation [C-S44-016].

Trong async một luồng, mọi thứ có vẻ đơn giản hơn: loại trừ tương hỗ chỉ đúng giữa các await point, đoạn mã không có `await` chạy không xen kẽ, còn race xuất hiện ở ranh giới `await`; event loop của asyncio cũng chạy từng Task một [C-S44-017]. Đây là lý do nhiều người tin async thì không có race. Niềm tin đó chỉ đúng trong một agent đơn luồng. Khi tác vụ được chuyển sang thread khác — điều gần như tất yếu với thread pool, work stealing hay async đa luồng ở S34 — câu hỏi bộ nhớ quay lại nguyên vẹn.

Điều còn thiếu vì thế là một đặc tả thống nhất cho mọi cạnh chuyển giao: đánh thức waker rồi poll, đưa tác vụ vào hàng đợi work-stealing, đặt cờ hủy, và chuyển quyền sở hữu dữ liệu giữa các tác vụ. Hiện mỗi runtime tự cài đặt các cạnh này bằng atomic hoặc mutex nội bộ, còn lập trình viên phải tự thêm đồng bộ cho dữ liệu chia sẻ vượt ranh giới tác vụ [C-S44-012][C-S44-011]. Liệu có thể đặc tả một mô hình chung cho mọi executor hay không vẫn là câu hỏi mở, không phải kết luận đã có bằng chứng.

## Bảng so sánh hoặc ma trận

Bảng: So sánh cơ chế hủy và mức đặc tả bộ nhớ của các mô hình async tiêu biểu.

| Mô hình | Cơ chế hủy | Lan truyền | Cleanup | Chờ tác vụ con | Đặc tả bộ nhớ |
|---|---|---|---|---|---|
| Go `context` [C-S44-003] | tín hiệu qua kênh `Done` | theo cây context | tự lo; `cancel` không chờ | không tự chờ | memory model chung, package tự đặc tả [C-S44-011] |
| Kotlin `Job` [C-S44-004] | `CancellationException` tại điểm suspend | cha hủy con | `finally` + `NonCancellable` | `coroutineScope` chờ | không nêu trong nguồn đã đọc |
| Swift `Task` [C-S44-007] | cờ Boolean + cancellation handler | tự động xuống con | handler + `defer` | task group luôn chờ [C-S44-021] | executor exclusive theo happens-before [C-S44-015] |
| Python `Task` [C-S44-005] | `CancelledError` + `uncancel` | TaskGroup hủy anh em | `finally`; `shield` [C-S44-020] | TaskGroup chờ | không nêu trong nguồn đã đọc |
| Rust future [C-S44-006] | drop future | state của future bị drop theo | `Drop` cleanup | — | memory model chưa hoàn chỉnh [C-S44-012] |
| Java `StructuredTaskScope` [C-S44-008] | interrupt + join [C-S44-018] | scope hủy con | `close()` chờ | có | fork/join happens-before [C-S44-009] |
| Trio cancel scope [C-S44-013] | level-triggered | scope lồng nhau | shield | nursery chờ | không nêu trong nguồn đã đọc |

Ô gạch ngang trong bảng nghĩa là nguồn đã đọc không nêu bảo đảm tương ứng, không phải khẳng định rằng không có cơ chế nào. Tiêu chí quyết định khi chọn mô hình là ba câu hỏi nối tiếp nhau. Nếu yêu cầu là *phải biết chắc tác vụ đã dừng* trước khi tiếp tục, mô hình join của Java là mạnh nhất nhưng có thể treo vì tác vụ không interruptible [C-S44-008]. Nếu yêu cầu là *phản hồi nhanh*, hủy hợp tác của Kotlin, Swift hay Trio tốt hơn nhưng đẩy trách nhiệm cleanup về phía người viết [C-S44-002][C-S44-013]. Nếu yêu cầu là *dữ liệu chia sẻ giữa các tác vụ phải đúng*, thì chỉ những nơi có đặc tả tường minh như Java fork/join hay Go goroutine mới có câu trả lời bằng văn bản, còn lại là giả định dựa trên implementation [C-S44-009][C-S44-010][C-S44-012].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế đầu tiên là tác vụ không phản hồi hủy. Java ghi rõ `close()` chờ mãi nếu subtask block trên thao tác không interruptible [C-S44-008], và Go không có cơ chế cưỡng chế goroutine dừng [C-S44-003]. Điểm nghẽn thứ hai là mất dữ liệu khi future không cancel-safe bị bỏ giữa chừng, như `read_exact` hay `write_all` trong Rust [C-S44-006]. Thứ ba là nuốt tín hiệu hủy: Python cảnh báo `TaskGroup` và `timeout` có thể hoạt động sai nếu `CancelledError` bị nuốt [C-S44-005], Kotlin cảnh báo bắt `CancellationException` mà không ném lại sẽ phá lan truyền [C-S44-004].

Rủi ro cấu trúc là việc áp dụng không đồng đều. Chỉ cần một thư viện dùng `GlobalScope`, `Task.detached` hay truyền context không đúng, cây tác vụ bị hở và bảo đảm cục bộ không còn suy ra được cho toàn hệ [C-S44-001][C-S44-011]. Đây là lý do các guarantee của structured concurrency khó được xem là đã xong ở cấp hệ sinh thái, dù từng ngôn ngữ đã có API chuẩn.

Rủi ro về bộ nhớ là chạy đúng trên runtime của tôi không phải là chứng minh. Rust nói rõ mô hình chưa hoàn chỉnh [C-S44-012], Go để từng package tự đặc tả [C-S44-011], còn Java và Swift chỉ đặc tả những cạnh mà tài liệu của họ nêu [C-S44-009][C-S44-015]. Một giả định chưa được kiểm chứng là mọi executor đều có thể quy về cùng một bộ cạnh happens-before chuẩn; cho đến khi có đặc tả như vậy, kiểm thử chỉ chứng minh được sự vắng mặt của lỗi trong những lịch trình đã thử.

## Điều chỉnh nhận thức

Hiểu biết trước đây cần sửa thứ nhất là async một luồng nên không có race. Điều đúng là loại trừ tương hỗ chỉ tồn tại giữa các await point [C-S44-017]; khi có nhiều thread hoặc nhiều loop, dữ liệu chia sẻ giữa tác vụ lại cần happens-before tường minh như mọi chương trình đa luồng [C-S44-010].

Hiểu biết cần sửa thứ hai là gọi cancel là công việc dừng. `CancelFunc` không chờ, Swift chỉ đặt cờ và chạy handler, nên hủy chỉ là yêu cầu hợp tác [C-S44-003][C-S44-007]. Cleanup phải được thiết kế như một phần của giao thức hủy, không phải phần phụ thêm.

Hiểu biết cần sửa thứ ba là structured concurrency chỉ là phong cách của Trio. Nó đã trở thành API chuẩn ở Python, Swift, Java và Kotlin [C-S44-001][C-S44-005][C-S44-021][C-S44-008]. Nhưng sau khi sửa ba hiểu biết đó, hai câu hỏi vẫn mở và đáng theo dõi: làm sao để cleanup trong scope đã hủy vừa đúng vừa không treo [C-S44-013], và memory model nào sẽ đặc tả đầy đủ việc chuyển continuation giữa các executor [C-S44-012].
