# S33 — Cancellation, timeout và race khi hủy

<!-- drp-meta: profile=report kind=deep_dive -->

Yêu cầu hủy một tác vụ async là thao tác dễ viết nhất và khó đúng nhất trong lập trình đồng thời. Ta gọi cancel, thấy hàm trả về, rồi giả định công việc đã dừng; nhưng tài liệu của Go, Python, Java, .NET hay POSIX đều nói cùng một điều: hủy là tín hiệu, không phải lệnh cưỡng bức. Khi tác vụ vừa hoàn thành vừa bị hủy, hai đường cùng cố chốt một trạng thái, và mọi thứ quan sát được sau đó — kết quả trả về, cleanup, callback — phụ thuộc vào thứ tự đã được tuần tự hóa chứ không phụ thuộc vào việc bên nào được mong đợi thắng.

## Câu hỏi của nhánh

Khi một tác vụ async vừa hoàn thành vừa bị hủy, cơ chế nào quyết định trạng thái cuối cùng, và cleanup cùng kết quả phải được thiết kế ra sao để không phá bất biến dù thứ tự nào thắng? Đây là câu hỏi hẹp hơn câu hỏi chung của chương: nó không hỏi hủy là gì, mà hỏi điều gì xảy ra ở giao điểm giữa hủy và hoàn thành [C-S33-001].

## Phân tích chi tiết

Câu trả lời ngắn gọn: trạng thái lưu trữ của tác vụ do lần cập nhật được tuần tự hóa đầu tiên quyết định, nhưng quan sát từ bên ngoài có thể thấy cả kết quả lẫn tín hiệu hủy, nên thiết kế đúng phải giả định cả hai đều có thể xảy ra [C-S33-004]. Ba tiểu mục dưới đây lần lượt mổ xẻ cơ chế, hậu quả của cleanup chạy sai, và hợp đồng cụ thể của Go context.

### Hủy là yêu cầu hợp tác, không phải lệnh dừng tức thời

Hủy (cancellation) là một yêu cầu thay đổi hành vi của tác vụ khác, không phải thao tác cưỡng bức. Định nghĩa này gồm ba thành phần: tín hiệu hủy (cờ, token, channel, exception hay signal), trạng thái hủy (đã yêu cầu, đã giao, đã chốt), và điểm hủy nơi tín hiệu được kiểm tra. Nó loại trừ mọi cơ chế dừng cưỡng bức như Thread.stop của Java, vốn bị loại bỏ chính vì phá bất biến [C-S33-001] [C-S33-015]. Mô hình hợp tác này đã được chuẩn hóa ở nhiều hệ sinh thái, từ C++20 stop_token đến .NET CancellationToken và AbortSignal [C-S33-024].

Yêu cầu hủy không được giao ngay. Python ném CancelledError vào coroutine ở chu kỳ kế tiếp của event loop; Trio giao tại checkpoint; POSIX chỉ phản ứng tại cancellation point với kiểu deferred; .NET dựa vào việc mã tự poll token [C-S33-005]. Java còn có thêm tầng interrupt: interrupt() đặt cờ, thao tác chờ ném InterruptedException và xóa cờ, nên code bắt exception phải khôi phục cờ hoặc ném tiếp [C-S33-014]. AbortSignal của Web API thì dùng một lần: sau khi aborted, thao tác dùng lại signal bị từ chối ngay [C-S33-021]. Hệ quả là cancel() có thể trả về trong khi tác vụ vẫn đang chạy, và điều này đúng cả khi tác vụ đã đi qua điểm hủy cuối cùng.

Vì hủy là dữ liệu chia sẻ giữa hai luồng, nó phải có quan hệ happens-before. Oracle khuyến nghị cờ dừng phải volatile hoặc được truy cập trong khối synchronized; Go dùng việc đóng channel làm tín hiệu, và việc đóng channel tạo quan hệ đồng bộ [C-S33-011]. Nếu cờ là biến thường, trình biên dịch có thể giữ nó trong thanh ghi và vòng lặp worker không bao giờ thoát: khi đó hủy bị mất chứ không chỉ bị trễ. POSIX còn cho phép tắt hủy tạm thời, biến việc có phản ứng hay không thành lựa chọn có chủ đích của thread đích [C-S33-016].

Ví dụ trace trong man page pthread_cancel minh họa đúng trình tự hai pha: thread khởi động với hủy đang bị tắt, main gửi yêu cầu, thread bật hủy, rồi thread mới bị hủy tại sleep và main nhận kết quả PTHREAD_CANCELED [C-S33-016]. Điều này cho thấy yêu cầu có thể tồn tại dưới dạng treo trước khi được giao. Nếu đổi trạng thái hủy sang asynchronous thì thread có thể chết giữa lúc đang giữ khóa — đúng loại hậu quả mà Thread.stop từng gây ra, khi ThreadDeath mở khóa mọi monitor trên đường lan lên [C-S33-015].

### Cancel và complete đến cùng lúc thì trạng thái nào thắng?

Ở mức thấp nhất, hủy và hoàn thành là hai đường cùng ghi vào một ô trạng thái. asyncio Future mô tả chính xác cơ chế: cancel() trả False nếu future đã done hoặc cancelled, ngược lại đổi trạng thái sang cancelled, lên lịch callback và trả True [C-S33-003]. Java Future cùng quy ước: một khi computation đã hoàn thành thì không thể hủy, và giá trị trả về của cancel không nhất thiết phản ánh việc task đã cancelled hay chưa — phải hỏi isCancelled [C-S33-003]. Vì mỗi lần chuyển trạng thái là một cập nhật được tuần tự hóa, chỉ một trong hai đường có thể thắng [C-S33-004].

Khi hủy thắng, kết quả đã tính có thể bị vứt đi: Future.get ném CancellationException dù callable đã trả về giá trị, còn asyncio Future.result cũng ném CancelledError [C-S33-007]. Đây không phải mất mát ngẫu nhiên mà là quy ước: trạng thái cancelled được ưu tiên hơn kết quả đến sau. Với người dùng API, điều này có nghĩa hủy thành công phải được coi là kết quả sẽ không bao giờ được giao, chứ không phải công việc đã dừng.

Go chọn triết lý khác: context không có trạng thái hoàn thành. Dù công việc đã xong, defer cancel() vẫn đóng Done và khiến Err() trả non-nil, nên kết quả và hủy là hai kênh độc lập [C-S33-023]. Người nhận thường viết select giữa ctx.Done() và channel kết quả; khi cả hai sẵn sàng, Go chọn ngẫu nhiên một nhánh [C-S33-010]. Vì vậy httpDo trong bài blog Go xử lý nhánh Done bằng cách vẫn đợi kết quả từ channel trước khi trả ctx.Err() [C-S33-010]. Nếu bỏ bước đợi đó và channel không có buffer, goroutine gửi kết quả sẽ chờ mãi — một rò rỉ goroutine điển hình.

Câu hỏi bên nào thắng vì thế có hai câu trả lời. Về trạng thái lưu trữ, bên ghi trước thắng và bên kia thấy trạng thái đã chốt [C-S33-004]. Về quan sát, cả hai có thể cùng đúng: người gọi có thể thấy tín hiệu hủy trong khi kết quả vẫn nằm trong channel, hoặc cancel trả True nhưng task vẫn chạy tiếp vì coroutine chưa tới điểm hủy [C-S33-006]. Timeout không tạo ngoại lệ: nó chỉ là hủy do hạn chót, nên cùng một cuộc đua áp dụng [C-S33-009].

### Cleanup chạy hai lần gây hậu quả gì?

Cleanup là nơi cuộc đua trạng thái gặp hậu quả vật chất. Khối finally chạy trên cả đường thành công lẫn đường hủy, nên nếu cleanup cũng được đăng ký như một callback hủy, nó có thể chạy hai lần: một lần do callback, một lần do finally [C-S33-008]. Với thao tác không idempotent — đóng file descriptor, trả connection về pool, giải phóng buffer — lần thứ hai có thể đóng nhầm tài nguyên đã được cấp lại cho việc khác, gây lỗi khó tái hiện. Vì thế cleanup phải idempotent hoặc được bảo vệ bằng cờ một lần.

Tệ hơn, cleanup cũng có thể bị hủy. Trio mô tả hủy của mình là level-triggered: một khi scope đã hủy, mọi thao tác có thể hủy trong scope tiếp tục ném Cancelled — kể cả await trong finally — nên muốn gửi lời tạm biệt tới server, cleanup phải nằm trong scope shield=True; asyncio cung cấp asyncio.shield cho mục đích tương tự [C-S33-013]. Đây là chỗ hiểu sai phổ biến nhất: finally không phải vùng đất thánh, nó chỉ là mã bình thường chạy trong một ngữ cảnh có thể đã bị hủy.

Callback hủy đến muộn cũng là nguồn hại. MDN khuyến nghị gỡ abort listener trong finally vì once: true chỉ gỡ khi sự kiện thực sự xảy ra, còn asyncio lên lịch callback bằng call_soon ngay cả khi future đã done [C-S33-008]. Trong .NET, Cancel chạy callback đồng bộ trên chính thread gọi, nên Cancel không trả về cho tới khi callback xong; nếu callback chờ một khóa mà thread đang Dispose registration giữ, chương trình deadlock [C-S33-020]. Điều này cho thấy cleanup không chỉ phải idempotent mà còn phải nhanh, không chặn và không chờ tài nguyên do bên hủy giữ.

Cuối cùng, cleanup có thể vô tình nuốt hủy. Python cho phép coroutine bắt CancelledError và tiếp tục, nhưng nếu vậy phải gọi uncancel để xóa trạng thái; tài liệu cảnh báo TaskGroup và asyncio.timeout được hiện thực bằng hủy nội bộ nên có thể hành xử sai nếu bị nuốt [C-S33-006]. Trio khuyến nghị không bắt Cancelled trừ khi cleanup rồi ném lại [C-S33-006]. Hệ quả thực dụng: except Exception không bắt CancelledError vì nó kế thừa BaseException, nhưng except BaseException hoặc except CancelledError thì có — và đó là nơi hủy biến mất.

### Context cancellation của Go bảo đảm điều gì?

Go context bảo đảm một hợp đồng hẹp nhưng rõ. Khi cancel được gọi, Done đóng, có thể bất đồng bộ sau khi cancel trả về; Err trả Canceled hoặc DeadlineExceeded và ổn định sau lần non-nil đầu tiên; CancelFunc không chờ việc dừng và gọi nhiều lần là no-op sau lần đầu; hủy lan xuống toàn bộ context con [C-S33-001] [C-S33-002] [C-S33-018]. Nó không bảo đảm worker dừng: đó là hợp đồng của worker, thể hiện qua việc kiểm tra tín hiệu tại các điểm hủy [C-S33-005].

Ngược lại, context không bảo đảm điều nhiều người tưởng: rằng Err() chỉ non-nil khi công việc thất bại. Vì không có trạng thái hoàn thành, mẫu defer cancel() kinh điển khiến Err() trả Canceled ngay sau khi hàm trả về thành công [C-S33-023]. Đó là lý do handler Go phải trả kết quả qua giá trị trả về hoặc channel riêng, chứ không hỏi context rằng việc đã xong chưa.

Cơ chế nguyên nhân cũng có thứ tự. WithCancelCause ghi cause đầu tiên; nếu context đã bị hủy, CancelCauseFunc không ghi đè, nên hủy cha và hủy con đến cùng lúc thì cause của cha thắng [C-S33-012]. Với deadline, Err phân biệt Canceled và DeadlineExceeded, nhưng khi cả hai xảy ra gần nhau, giá trị đã chốt không đổi [C-S33-022]. Đây là trade-off có chủ đích: tách nguyên nhân rõ ràng đổi lấy việc không có trạng thái đã hoàn thành để phân xử.

Trong thực hành, hợp đồng này buộc người dùng viết select cẩn thận: nhánh Done phải dọn kết quả đang bay, channel nên có buffer hoặc có người đọc, và timeout nên được áp ở nơi có thể hủy được chứ không chỉ ở tầng chờ [C-S33-010] [C-S33-009]. Nếu không, hủy đúng nhưng tài nguyên vẫn rò rỉ.

## Bảng so sánh hoặc ma trận

Bảng: So sánh cơ chế hủy theo runtime

| Runtime | Tín hiệu hủy | Nơi hủy được giao | Khi tác vụ đã xong | Hủy có chờ? |
|---|---|---|---|---|
| Go context | đóng channel Done [C-S33-001] | select hoặc kiểm tra ctx [C-S33-005] | hủy vô hiệu với việc, nhưng Err vẫn non-nil [C-S33-023] | không [C-S33-002] |
| Python asyncio | ném CancelledError [C-S33-005] | await kế tiếp [C-S33-005] | cancel trả False [C-S33-003] | không [C-S33-005] |
| Java Future | interrupt [C-S33-014] và trạng thái future [C-S33-003] | mayInterruptIfRunning [C-S33-003] | hủy vô hiệu khi đã completed [C-S33-003] | không; isDone để biết [C-S33-002] |
| .NET | CancellationToken [C-S33-001] | poll, register hoặc wait [C-S33-005] | token dùng một lần [C-S33-025] | Cancel chờ callback [C-S33-020] |
| Rust future | drop [C-S33-017] (chưa xác minh) | await point khi drop [C-S33-017] (chưa xác minh) | mất tiến độ nếu không cancel-safe [C-S33-017] (chưa xác minh) | đồng bộ [C-S33-017] (chưa xác minh) |
| Trio | cancel scope [C-S33-013] | checkpoint [C-S33-005] | level-triggered: finally cũng bị hủy [C-S33-013] | qua scope exit [C-S33-013] |
| POSIX pthread | yêu cầu hủy được xếp hàng [C-S33-016] | cancellation point [C-S33-016] | join lấy PTHREAD_CANCELED [C-S33-016] | join [C-S33-002] |

Đọc bảng theo cột thứ ba và thứ tư: mọi runtime đều đồng ý rằng hủy không dừng việc ngay, nhưng chúng khác nhau ở việc có chờ hay không. Go, Python, Java và POSIX đều để người gọi phải join hoặc await nếu muốn biết chắc; .NET chờ callback nhưng không chờ tác vụ; Rust chờ vì drop là thao tác đồng bộ trên future. Cột cuối là tiêu chí quyết định khi thiết kế: nếu cần biết cleanup đã xong trước khi trả kết quả, phải chọn runtime hoặc mẫu có bước join tường minh.

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là niềm tin rằng cancel() đã dừng việc: Future.get(timeout) chỉ ném TimeoutException trong khi task Java vẫn chạy tiếp [C-S33-019]. Thứ hai là cleanup bị hủy lần hai khi không shield [C-S33-013]. Thứ ba là nuốt CancelledError [C-S33-006]. Thứ tư là callback muộn ghi đè trạng thái [C-S33-008]. Thứ năm là deadlock trong callback .NET [C-S33-020]. Thứ sáu là mất tín hiệu hủy do thiếu happens-before [C-S33-011]. Với Rust, cancel-safe là thuộc tính của từng thao tác chứ không của cả future, nên select trong vòng lặp có thể mất message [C-S33-017]. Cuối cùng, tính không tất định của select [C-S33-010] khiến test flaky và bug hiếm. [chưa xác minh: chưa đủ nguồn độc lập]

Hạn chế của nhánh: các kết luận dựa trên tài liệu chính thức của từng runtime, không có benchmark đo trực tiếp trong môi trường này; các con số xuất hiện trong tài liệu nguồn (ví dụ vòng lặp thứ 1430 của .NET hay mốc 5/10/20 giây của Trio) là minh họa do tác giả tài liệu đưa ra, không phải phép đo của tôi. Một rủi ro nữa là phiên bản: hành vi cancel của Python đã đổi qua các bản 3.8, 3.11 và 3.15, nên mọi kết luận cần as_of khi áp vào code cụ thể.

## Điều chỉnh nhận thức

Hai điều chỉnh. Thứ nhất, hủy không phải một sự kiện mà là quá trình ba pha: yêu cầu, giao tại điểm hủy, chốt trạng thái, với cleanup có thể chạy sau khi trạng thái đã chốt [C-S33-005] [C-S33-004]. Thứ hai, timeout không phải hủy: nó là lỗi ở tầng chờ trừ khi tầng đó chủ động hủy [C-S33-019]; và trong Go, hủy không tương đương thất bại vì Err() có thể non-nil sau khi việc thành công [C-S33-023]. Câu hỏi còn mở: liệu cancel-safety có thể biểu diễn trong type system, và liệu structured concurrency có chuẩn hóa được ai sở hữu kết quả khi hủy thắng — hiện các runtime vẫn khác nhau [C-S33-010] [C-S33-017]. [chưa xác minh: chưa đủ nguồn độc lập]