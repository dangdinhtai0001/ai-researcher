# S30 — Critical section quanh await: async mutex và hàng đợi

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra rằng các mẫu như kiểm tra-rồi-hành động, lost update và TOCTOU không biến mất khi chuyển sang async: chúng chỉ đổi hình thức, từ xen kẽ giữa các thread thành xen kẽ giữa các continuation tại điểm await [C-S30-002]. Chương này đi tiếp một bước: nếu vùng tới hạn bắt buộc phải chứa await, thì cơ chế nào còn giữ được loại trừ tương hỗ, và cơ chế đó trả giá bằng gì.

## Câu hỏi của nhánh

Giữa async mutex, hàng đợi promise và tuần tự hóa bằng actor, cơ chế nào bảo vệ bất biến xuyên await tốt nhất cho từng loại tài nguyên, và cái giá phải trả là gì?

## Phân tích chi tiết

### Vì sao mutex đồng bộ thường chết khi await bên trong?

Trong mô hình một luồng của JavaScript hay Python asyncio, đoạn mã không chứa await chạy liên tục: không callback nào chen vào được giữa hai câu lệnh đồng bộ. Loại trừ tương hỗ trong một đoạn như vậy là tự động, không cần khóa. Nhưng mỗi await là điểm treo: quyền điều khiển trở về event loop và một continuation khác có thể chạy trước khi đoạn mã hiện tại được tiếp tục. Hệ quả là hai nửa của cùng một giao dịch logic nằm hai bên await không còn loại trừ lẫn nhau, dù mỗi nửa riêng lẻ chạy không bị xen kẽ [C-S30-002] [C-S30-008].

Đây là lý do mutex kiểu chặn luồng không dùng được qua await. Một mutex đồng bộ thực hiện acquire bằng cách ngủ hoặc quay vòng cho tới khi khóa rảnh; trong event loop một luồng, hành động chặn đó dừng chính luồng duy nhất có thể chạy continuation của người đang giữ khóa để release nó. Tài liệu Tokio nói rõ: dù compiler không ngăn được việc giữ guard của mutex chuẩn qua await trong một số trường hợp, làm vậy gần như không bao giờ đúng và rất dễ gây deadlock [C-S30-003]. Điều đáng chú ý là deadlock ở đây không cần thread nào bị chặn vật lý: nó là chu trình giữ-chờ giữa các tác vụ, và event loop chỉ đơn giản không bao giờ lên lịch bước tiếp theo. CPU có thể rảnh hoàn toàn trong khi hệ mất tiến triển [C-S30-007]. Điều này cho thấy deadlock async là vấn đề liveness, không phải vấn đề tải CPU.

Một biến thể khó thấy hơn là tái nhập. Giả sử `taskA` giữ mutex rồi await `taskB()`, trong khi `taskB` cũng xin chính mutex đó. `taskB` chờ khóa mà `taskA` không thể nhả, vì `taskA` đang chờ `taskB`. Trong ngôn ngữ đa luồng, các thread sẽ treo; trong JavaScript, không có gì treo nhưng bước hoàn tất của `taskA` sẽ không bao giờ được lên lịch [C-S30-006]. Mutex của kernel Linux là một ví dụ rõ cho quy ước ngược lại: nó là khóa ngủ, chỉ chủ sở hữu được unlock, và khóa đệ quy bị cấm [C-S30-014]. Vì vậy không thể kỳ vọng khóa cứu được người giữ khóa khi tái nhập; phải tránh tái nhập ở tầng thiết kế.

Tóm lại, mutex đồng bộ không sai; nó bảo vệ một đơn vị khác. Nó bảo vệ bộ nhớ chia sẻ của các thread có thể bị chiếm quyền bất cứ lúc nào, chứ không bảo vệ giao dịch logic của các tác vụ hợp tác. Code async cần một khóa mà bản thân acquire cũng nhường quyền điều khiển thay vì chặn luồng.

### Async mutex hiện thực bằng hàng đợi promise ra sao?

Cơ chế cốt lõi của async mutex là một hàng đợi promise. `acquire()` trả về một promise: nếu khóa rảnh, promise resolve ngay với một hàm release; nếu khóa bận, hàm resolve của người xin được đẩy vào hàng đợi. Khi release được gọi, nó lấy waiter kế tiếp và resolve, chuyển quyền sở hữu cho waiter đó; nếu hàng đợi rỗng thì khóa trở về trạng thái rảnh [C-S30-004]. Các triển khai hiện đại thường phục vụ hàng đợi theo FIFO hoặc công bằng: Tokio bảo đảm FIFO, `asyncio.Lock` của Python bảo đảm coroutine chờ trước được đi trước. Điều này khác với ngữ nghĩa P/V cổ điển của Dijkstra, nơi khi semaphore được tăng, một trong các tiến trình đang chờ được chọn và thứ tự đó không được xác định [C-S30-010]. Như vậy lịch sử đi từ một primitive không hứa công bằng tới các primitive hiện đại hứa công bằng như một phần của hợp đồng.

Cần nhấn mạnh rằng chuyển khóa không phải context switch. Resolve một promise chỉ lên lịch một microtask; đoạn code đồng bộ hiện tại vẫn chạy tới hết trước, rồi continuation của waiter mới được thực thi ở microtask checkpoint. MDN mô tả await luôn tạm dừng thân hàm, kể cả khi promise đã fulfilled, và continuation được xếp như microtask [C-S30-011]. Trong Node.js, callback chạy theo từng pha với hàng đợi FIFO, còn microtask được xử lý giữa các pha, nên thứ tự giữa continuation và timer không chỉ phụ thuộc thời gian mà còn phụ thuộc cơ chế lên lịch [C-S30-027]. Đây cũng là lý do thân async function chạy đồng bộ tới await đầu tiên, còn phần sau await là phần tiếp tục được đăng ký [C-S30-026].

Phía API, các thư viện cố gắng làm cho việc release khó sai. `runExclusive` của async-mutex chạy callback trong khóa và tự release khi promise resolve, reject hoặc throw; `async with` của Python tương đương try/finally quanh acquire. Acquire thủ công thì người dùng phải tự đặt release trong finally, vì nếu callback lỗi mà không release, khóa bị giữ mãi. Hàm release trả về có tính idempotent nên gọi thừa không sao [C-S30-005] [C-S30-023]. Một so sánh hữu ích: condition variable `wait()` chủ động nhả khóa nền rồi giành lại sau khi được đánh thức, còn giữ async mutex qua await thì khóa vẫn thuộc về tác vụ; đây là hai hợp đồng khác nhau và dễ nhầm [C-S30-018].

Về mặt bộ nhớ, khóa còn là thao tác đồng bộ hóa: unlock của lần giữ trước đồng bộ-trước acquire thành công của lần giữ sau, nên dữ liệu ghi trong vùng tới hạn hiện đến người giữ khóa kế tiếp. Đây chính là nền tảng để mutex bảo vệ bất biến chứ không chỉ bảo vệ đoạn mã [C-S30-015]. Cội nguồn của cơ chế này là semaphore P/V mà Dijkstra mô tả cho bài toán vùng tới hạn: P giảm khi còn chỗ và chờ khi bằng 0, V tăng và đánh thức một tiến trình chờ [C-S30-016]. Async mutex là bản chuyển thể promise của cùng giao thức, thêm tính công bằng nhưng cũng thêm một cái giá: FIFO loại trừ đói, nhưng không loại trừ head-of-line blocking, vì một tác vụ giữ khóa quá lâu làm mọi waiter phía sau trễ theo [C-S30-012].

Vì vậy có thể mô tả async mutex chính xác hơn là một hàng đợi có chủ sở hữu chứ không phải một khóa phần cứng. Tính đúng đắn của nó phụ thuộc vào việc mọi bên tham gia đều tôn trọng hợp đồng acquire/release, và vào việc không có waiter nào bị bỏ quên khi lỗi hoặc hủy.

### Khi nào nên gộp mutation vào một bước không await?

Nếu một chuỗi đọc-sửa-ghi hoặc kiểm tra-rồi-hành động bị chia bởi await, tính nguyên tử mất đi trừ khi toàn bộ chuỗi nằm trong cùng một vùng tới hạn. Đây là hệ quả trực tiếp của việc await là điểm xen kẽ: trạng thái đọc trước await có thể đã bị continuation khác sửa trước khi phần ghi chạy [C-S30-009]. Vùng tới hạn đúng vì thế không phải từng đoạn đồng bộ, mà là cả giao dịch logic trải qua nhiều await [C-S30-001].

Bài học thiết kế từ ví dụ thư viện của MIT rất cụ thể: thay vì vừa kiểm tra vừa chiếm sách rồi thả quyền điều khiển giữa chừng, ta chờ một cách thận trọng cho tới khi mọi điều kiện đúng, rồi thực hiện toàn bộ thay đổi trong một khối không await. Nếu mutation bị bỏ dở giữa đường, một luồng khác có thể quan sát trạng thái nửa vời và phá bất biến [C-S30-019]. Điều này cũng cho thấy vì sao khóa async chỉ là quy ước hợp tác: nó không cưỡng chế ở mức phần cứng, nên chỉ cần một đường ghi quên khóa là bất biến hỏng dù mọi đường khác đều tuân thủ [C-S30-017].

Khi vùng tới hạn buộc phải chứa await dài, một lựa chọn khác là không chia sẻ trạng thái mà tuần tự hóa bằng chủ sở hữu duy nhất: một actor hoặc task nhận message và xử lý lần lượt, hoặc một hàng đợi nối các promise. Cách này tránh được deadlock do tái nhập vì không có khóa nào được giữ rồi xin lại [C-S30-020]. Về chi phí, async mutex đắt hơn mutex đồng bộ khi dùng được mutex đồng bộ; tài liệu Tokio khuyến nghị dùng khóa chặn cho dữ liệu thuần và chỉ dùng khóa async cho tài nguyên I/O hoặc khi buộc giữ qua await [C-S30-021]. Một khác biệt triển khai đáng nhớ: async mutex của Tokio không đầu độc khóa khi task panic, trong khi mutex chuẩn của Rust đánh dấu poisoned; chiến lược phục hồi sau lỗi vì thế khác nhau [C-S30-022].

Hai rủi ro biên cần đưa vào thiết kế là hủy và phạm vi. Tác vụ có thể bị hủy đúng lúc đang giữ khóa, nên phần dọn dẹp phải chạy trong finally để khóa không bị rò [C-S30-024]. Timeout giới hạn thời gian chờ, nhưng hủy một acquire đang chờ có thể làm waiter mất vị trí trong hàng đợi [C-S30-013]. Cuối cùng, async mutex của một event loop không bảo vệ dữ liệu chia sẻ giữa nhiều loop hoặc nhiều thread; khi đó cần primitive an toàn đa luồng hoặc message passing [C-S30-025].

Quy tắc thực dụng rút ra là: xác định await nào thật sự cần nằm trong vùng loại trừ, giữ khóa quanh đúng các await đó, gộp phần thay đổi trạng thái thành một bước không await ở cuối, và đẩy I/O không liên quan ra ngoài. Nếu điều đó bất khả thi, hãy đổi kiến trúc sang chủ sở hữu duy nhất thay vì cố làm cho khóa chia sẻ trở nên thông minh hơn.

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách bảo vệ một giao dịch async theo khả năng giữ qua await, công bằng, tái nhập và chi phí.

| Tiêu chí | Async mutex | Hàng đợi promise hoặc actor | Semaphore | Mutex đồng bộ |
|---|---|---|---|---|
| Giữ qua await | Có, guard sống qua await [C-S30-003] | Có, vì toàn bộ tác vụ được xếp hàng [C-S30-004] | Có ở bản async, theo số chỗ [C-S30-016] | Không an toàn trong event loop [C-S30-003] |
| Công bằng | FIFO hoặc công bằng [C-S30-010] | FIFO nếu hàng đợi FIFO [C-S30-010] | P/V cổ điển không xác định thứ tự đánh thức [C-S30-010] | Tùy hệ điều hành |
| Chống tái nhập | Không tự động [C-S30-006] | Tránh nhờ một chủ sở hữu duy nhất [C-S30-020] | Không | Không cho đệ quy ở kernel [C-S30-014] |
| Chi phí khi tranh chấp | Cao hơn mutex chặn [C-S30-021] | Trung bình, thêm độ trễ hàng đợi [C-S30-012] | Thấp đến trung bình | Thấp nhưng chặn cả loop [C-S30-003] |
| Phù hợp nhất | Tài nguyên I/O cần giữ khóa [C-S30-021] | Trạng thái có chủ sở hữu rõ [C-S30-020] | Giới hạn N tài nguyên [C-S30-016] | Dữ liệu thuần, không await [C-S30-021] |

Bảng cho thấy không có cột nào thắng mọi tiêu chí: async mutex là lựa chọn tự nhiên khi cần giữ khóa qua await trên một tài nguyên I/O, actor thắng khi trạng thái có thể quy về một chủ sở hữu, semaphore thắng khi tài nguyên đếm được, còn mutex đồng bộ chỉ đúng khi vùng tới hạn không chứa await. Tiêu chí quyết định cuối cùng là vùng tới hạn có thật sự cần await bên trong hay có thể gộp thành một bước không await [C-S30-019] [C-S30-021].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất không phải hiệu năng mà là tính đúng đắn im lặng. Quên release khi lỗi sẽ giữ khóa vĩnh viễn và gần như chắc chắn làm ứng dụng deadlock [C-S30-023]. Tái nhập cùng khóa tạo deadlock không có thread nào bị chặn, nên khó chẩn đoán bằng CPU hay thread dump [C-S30-006]. Vì khóa chỉ được cưỡng chế hợp tác, một đường ghi quên khóa đủ để phá bất biến [C-S30-017]. FIFO công bằng cứu khỏi đói nhưng không cứu khỏi head-of-line blocking khi một tác vụ giữ khóa lâu [C-S30-012]. Hủy hoặc timeout đúng lúc đang giữ khóa có thể làm rò tài nguyên nếu cleanup không nằm trong finally [C-S30-024]. Và khi hệ mở rộng sang nhiều event loop, khóa cục bộ của một loop không còn bảo vệ dữ liệu dùng chung [C-S30-025]. Các rủi ro này được rút ra từ tài liệu chính thức và phân tích cơ chế; chưa có phép đo tại chỗ nào trong phiên này kiểm chứng mức độ thường gặp của chúng trong production.

## Điều chỉnh nhận thức

Sau nhánh này, hai hiểu biết trước đây phải sửa. Thứ nhất, đơn luồng không có nghĩa là không có race: loại trừ tương hỗ chỉ tự động trong đoạn không await, còn qua await thì phải có cơ chế tường minh [C-S30-008]. Thứ hai, mutex trong code async không phải bản sao của mutex hệ điều hành: nó là một hàng đợi promise có công bằng và có thể có timeout, ưu tiên, hủy [C-S30-001] [C-S30-010]. Điều vẫn mở là chưa có chuẩn chung cho ngữ nghĩa tái nhập, cho cách đối xử waiter bị hủy, và cho việc chia sẻ khóa giữa nhiều event loop; các thư viện hiện chọn chính sách khác nhau và người dùng phải đọc hợp đồng của từng thư viện [C-S30-013].
