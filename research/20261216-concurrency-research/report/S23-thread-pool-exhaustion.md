# S23 — Cạn thread pool và deadlock tài nguyên ẩn

<!-- drp-meta: profile=report kind=deep_dive -->

Một dịch vụ web có CPU chỉ 20% nhưng mọi request đều treo: thread dump cho thấy toàn bộ worker của **thread pool** (bể luồng) đứng trong một lời gọi chờ kết quả, còn hàng đợi phía sau vẫn dài thêm. Đây là chữ ký của cạn pool: tài nguyên hữu hạn là số thread chứ không phải CPU, và chu trình chờ nằm giữa các tác vụ chứ không nằm giữa các khóa. Chương này trả lời vì sao pool đầy thread không đồng nghĩa với CPU đầy tải, và khi nào đó là **deadlock** (khóa chết) tài nguyên ẩn thay vì chỉ chậm [C-S23-001].

## Câu hỏi của nhánh

Nhánh này hỏi: «Vì sao pool đầy thread không đồng nghĩa với CPU đầy tải, và chu trình chờ nào biến một pool hữu hạn thành tài nguyên bị deadlock?» Ba bước lập luận tiếp theo tương ứng ba câu hỏi con: tác vụ cha chờ tác vụ con chiếm tài nguyên gì, vì sao pool lớn chỉ làm lỗi hiếm hơn chứ không mất, và thiết kế nào tránh được chu trình. Mỗi kết luận đều dựa trên nguồn đã đọc trong báo cáo này, không dựa vào trực giác «thêm thread là nhanh hơn».

## Phân tích chi tiết

### Tác vụ cha chờ tác vụ con chiếm tài nguyên gì?

Thread-starvation deadlock xảy ra khi mọi worker của pool bị chặn trên các tác vụ đang chờ tác vụ khác nằm trong hàng đợi của chính pool đó; tài nguyên bị cạn là pool, không phải một khóa [C-S23-001]. Khái niệm này gồm tác vụ lồng nhau, một tài nguyên hữu hạn dùng chung (thread hoặc kết nối cơ sở dữ liệu) và việc tác vụ cha chờ tác vụ con; nó không đòi hỏi có mutex nào bị giữ, nên có thể xảy ra khi không có khóa lồng nhau [C-S23-002].

Cụ thể, tác vụ cha đang chờ chiếm một slot thread của pool, bộ nhớ stack của thread đó, một chỗ trong hàng đợi cho tác vụ con, và có thể giữ cả tài nguyên phía sau như kết nối cơ sở dữ liệu, khóa hay permit trong suốt thời gian chờ [C-S23-024]. Vì tài nguyên phía sau cũng hữu hạn, dù pool thread lớn đến đâu, nếu connection pool nhỏ hơn thì các thread dư thừa chỉ chuyển từ chờ trong hàng đợi của pool sang chờ trong hàng đợi của connection pool [C-S23-024]. Đây là lý do chi phí của việc chờ không nằm ở CPU mà ở chỗ giữ chỗ.

Cơ chế tạo chu trình rất máy móc: cha gửi con vào cùng pool rồi chặn chờ; mỗi cha giữ một thread, con nằm trong hàng đợi; khi số cha bị chặn bằng số thread, không còn worker rảnh để lấy con ra chạy [C-S23-003]. CERT mô tả đúng tình huống này với pool 6 thread và 6 tác vụ cha, mỗi tác vụ lại gửi một tác vụ con vào cùng pool [C-S23-009]. Một ví dụ Python tương tự: các tầng tác vụ lồng nhau (5 client × 5 account × 5 card) có thể vượt số worker hữu hạn và treo chương trình [C-S23-011]. Điều này cho thấy pool không bị cạn vì quá nhiều việc, mà vì các việc đang giữ thread đều chờ việc khác trong hàng đợi. Nếu thay vì submit, tác vụ con được chạy nối tiếp ngay trong thread của cha, chu trình biến mất mà không cần thêm thread nào [C-S23-015].

### Vì sao pool lớn chỉ làm lỗi hiếm hơn chứ không mất?

Với mọi pool hữu hạn, nếu mỗi tác vụ có thể chờ tác vụ con do chính pool đó chạy và số tác vụ chờ đồng thời đủ lớn, chu trình vẫn khép kín; pool lớn đẩy ngưỡng lên cao và làm lỗi phụ thuộc tải [C-S23-008]. Một pool N thread cần N cha đồng thời bị chặn. Con số đó nghe xa vời cho tới khi traffic tăng và mỗi request lại sinh vài tác vụ con; hàng đợi không giới hạn còn làm tình huống khó thấy hơn vì chương trình không bị từ chối việc, nó chỉ chậm dần [C-S23-004]. Tăng pool vì thế đổi xác suất lỗi, không đổi cấu trúc.

Có một lý do thứ hai để con số thread không phải là giới hạn thật: tài nguyên phía sau [C-S23-024]. Nếu mỗi tác vụ cần một kết nối cơ sở dữ liệu, giới hạn hiệu dụng là số kết nối chứ không phải số thread, đúng như CERT cảnh báo. Khi đó tăng thread chỉ làm nhiều tác vụ hơn ngồi chờ cùng một kết nối, làm stack và bộ nhớ tăng mà thông lượng không tăng [C-S23-014]. Ngược lại, nếu các tác vụ độc lập, kích thước pool chỉ ảnh hưởng thông lượng chứ không ảnh hưởng tính đúng đắn [C-S23-008].

Chi phí của việc tăng thread cũng không nhỏ: mỗi thread có stack riêng, và nhiều thread hơn thường tăng thông lượng nhưng tốn bộ nhớ cùng chi phí lập lịch [C-S23-014]. Vì vậy không tồn tại con số an toàn phổ quát: với công việc có phụ thuộc, mọi kích thước hữu hạn đều là một ngưỡng chờ có thể bị vượt, còn với công việc độc lập, kích thước chỉ là bài toán hiệu năng.

### Vì sao pool đầy thread không đồng nghĩa với CPU đầy tải?

Thread đang chờ future, hàng đợi hay I/O không nằm trong hàng đợi runnable của bộ lập lịch OS: nó chiếm một slot của pool nhưng không tiêu CPU, nên pool có thể kín 100% trong khi CPU gần như rảnh [C-S23-006]. Nói cách khác, pool đếm số việc đã nhận, còn CPU đếm số việc thực sự chạy; hai đại lượng chỉ trùng nhau khi mọi tác vụ đều bận tính toán.

Chẩn đoán vì thế phải ghép nhiều tín hiệu: thread của pool tăng dần cùng lúc CPU thấp, hàng đợi dài và số work item hoàn thành ít [C-S23-007]. Pool tự nó chỉ đo được phía nó - kích thước, số thread, độ dài hàng đợi - chứ không đo CPU, nên một dashboard chỉ có thread count sẽ dễ kết luận sai [C-S23-025].

Ví dụ .NET có số liệu cụ thể: với 125 kết nối đồng thời gọi endpoint sync-over-async, độ trễ trung bình tăng từ khoảng 500 ms cho một request lên 3,48 s, còn endpoint sleep-wait lên 15,42 s; ThreadPool thread tăng tới 133 trên máy 16 CPU trong khi CPU thấp hơn nhiều so với 100% [C-S23-010]. Điều này cho thấy độ trễ tăng vì tác vụ chờ nhau, không vì nhân CPU hết: nếu CPU là nút thắt, thread tăng thêm sẽ không giúp và CPU sẽ bão hòa. Ngược lại, nếu tác vụ không giữ thread trong lúc chờ - chẳng hạn dùng await thay vì chặn ở Result - cùng một tác vụ I/O chỉ cần một thread lúc chạy, không cần thread thứ hai để chạy callback hoàn thành [C-S23-005].

Điều này giải thích vì sao pool kín thread vẫn có thể đi kèm CPU rảnh: mỗi thao tác sync-over-async cần một thread bị chặn và một thread khác để hoàn tất callback; khi mọi thread đều đang chặn, callback không chạy được và không thread nào được giải phóng [C-S23-005]. Cùng hình dạng xuất hiện ở libuv: pool mặc định 4 thread, dùng chung cho mọi event loop, phục vụ toàn bộ thao tác file system, getaddrinfo/getnameinfo và uv_queue_work; chỉ vài thao tác chặn đồng thời là đủ làm cạn pool dù CPU rảnh [C-S23-012].

### Những thiết kế nào tránh được (separate pool, async, continuation)?

Các thiết kế tránh chu trình gồm tách pool theo loại việc (bulkhead), không chờ tác vụ con trong cùng pool (hợp nhất hoặc composition), dùng CallerRunsPolicy để thread gọi tự chạy tác vụ bị từ chối, và với fork-join thì báo chặn qua ManagedBlocker [C-S23-015]. Điểm chung: phá vòng cạnh tác vụ chờ tác vụ trên cùng tài nguyên bằng cách đổi tài nguyên hoặc đổi cách chờ.

ForkJoinPool minh họa một nửa giải pháp: work stealing (trộm việc) và join biết giúp cho thread chờ có thể chạy tác vụ khác, pool có thể bù thread qua ManagedBlocker; nhưng tài liệu nói rõ không bảo đảm trước I/O chặn hay đồng bộ không quản lý [C-S23-020]. Đây là giảm thiểu có điều kiện: chỉ những đoạn báo chặn đúng cách mới được bù, còn lời gọi blocking không báo thì vẫn âm thầm rút parallelism.

Với mô hình async, thứ được giữ khi chờ là continuation (phần tiếp tục) thay vì thread: trong asyncio, code chặn giữ thread duy nhất của event loop nên mọi task khác dừng; trong Kotlin, runBlocking bên trong coroutine chặn chính dispatcher mà coroutine con cần [C-S23-017]. Virtual thread đi xa hơn: nó bỏ ràng buộc một tác vụ một thread OS nhưng không nới giới hạn tài nguyên phía sau, và theo tài liệu JDK 21 vẫn bị pinning khi chặn trong synchronized hoặc native code [C-S23-013] [C-S23-023]. Go thì chọn M:N: goroutine chặn trên channel được park mà không giữ thread OS, còn thread kẹt trong syscall vẫn giữ M [C-S23-021]. Mỗi mô hình vì thế chỉ đổi chỗ tài nguyên bị cạn, không xóa khái niệm tài nguyên hữu hạn.

### Thread pool đã tiến hóa để chống chu trình này ra sao?

Thread pool ra đời để giảm chi phí tạo và hủy thread cho từng tác vụ và để giới hạn tài nguyên; Java tutorial mô tả worker thread tái sử dụng và fixed pool giúp server suy giảm mềm thay vì ngừng phản hồi khi request vượt sức hệ thống [C-S23-018]. Từ mục tiêu tái sử dụng đến lỗi phụ thuộc chỉ là một bước: pool càng được chia sẻ thì càng dễ có tác vụ chờ tác vụ khác trong cùng pool.

Chu trình chờ kiểu này được chuẩn hóa thành luật CERT TPS01-J, dẫn lại Goetz 2006, rồi được chuyển sang hướng dẫn Python của OpenSSF, cho thấy nó là mẫu lỗi liên ngôn ngữ [C-S23-019]. Hướng tiến hóa gần đây là giảm vai trò của thread như tài nguyên quý: async runtime, virtual thread và scheduler M:N. Nhưng chính tài liệu của các mô hình đó vẫn ghi rõ giới hạn phía sau và pinning [C-S23-013] [C-S23-023], nên chu trình chỉ đổi hình dạng.

## Bảng so sánh hoặc ma trận

Bảng: Tài nguyên hữu hạn và cách chờ của sáu mô hình thực thi.

| Mô hình | Tài nguyên hữu hạn | Khi tác vụ chờ | Cơ chế bù/phát hiện | Rủi ro chính |
|---|---|---|---|---|
| Thread-per-task | Thread OS + stack | Giữ thread và stack | Không có, chỉ giới hạn bởi OS | Số thread bùng nổ [C-S23-018] |
| Fixed pool, chờ lồng nhau | Slot pool + tài nguyên phía sau | Giữ slot, con vào queue | Queue length, thread count | Thread-starvation deadlock [C-S23-001] [C-S23-024] |
| ForkJoinPool | Worker + thread bù | Join giúp hoặc bù thread | ManagedBlocker, pool status | Chặn không báo làm mất song song [C-S23-020] |
| Event loop / coroutine | Thread loop hoặc dispatcher | Giữ continuation | Cảnh báo callback chậm | Một lời gọi chặn làm dừng tất cả [C-S23-017] |
| Virtual thread | Carrier + tài nguyên phía sau | Unmount khỏi carrier | JFR pinning | Pinning và giới hạn downstream [C-S23-013] [C-S23-023] |
| M:N (Go) | M/P + syscall | Park goroutine | checkdead toàn cục | Deadlock cục bộ không bị báo [C-S23-021] [C-S23-022] |

Sau bảng, tiêu chí quyết định là: mô hình có giữ thread khi chờ hay không, và tài nguyên nào là nút thắt thực sự [C-S23-013]. Nếu tác vụ chờ I/O, mô hình nhường thread thắng về khả năng mở rộng; nếu tác vụ giữ kết nối hoặc khóa, mọi mô hình đều có thể kẹt ở cùng một giới hạn phía sau [C-S23-024].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là lỗi phụ thuộc tải và khó tái hiện: nó chỉ xuất hiện khi số tác vụ chờ đồng thời chạm ngưỡng, nên test nhẹ thường xanh [C-S23-008] [C-S23-016]. Chẩn đoán dựa vào thread count dễ sai vì pool kín có thể do chờ I/O chứ không do CPU; cần đọc queue, số việc hoàn thành và mức CPU cùng lúc [C-S23-007] [C-S23-025]. Với Go, deadlock cục bộ còn không được runtime báo vì checkdead chỉ kết luận khi toàn tiến trình dừng, nên sự cố hiện ra như request treo chứ không như panic [C-S23-022]. Với virtual thread, pinning trong synchronized hoặc native code vẫn giữ carrier, và tài nguyên phía sau vẫn là giới hạn thật [C-S23-023]. Có một căng thẳng giữa các triển khai: libuv giữ pool nhỏ cố định [C-S23-012] trong khi .NET chủ động tăng thread tới hàng trăm [C-S23-010]; cả hai đều nhất quán với mục tiêu của mình - một bên bảo vệ bộ nhớ, một bên giảm độ trễ - nhưng không bên nào loại bỏ được phụ thuộc. Cuối cùng, tăng thread để chữa làm tăng bộ nhớ và chi phí lập lịch, đồng thời che mất phụ thuộc cần sửa [C-S23-014] [C-S23-016].

## Điều chỉnh nhận thức

Hiểu biết ban đầu cần sửa là: pool đầy không có nghĩa CPU bận, và tăng pool không phải là liều thuốc. Thread chờ không tiêu CPU [C-S23-006], còn chu trình vẫn tồn tại với mọi pool hữu hạn [C-S23-008]. Cũng cần sửa niềm tin «async là hết deadlock»: event loop vẫn có thể bị chặn bởi một lời gọi đồng bộ [C-S23-017], còn virtual thread chỉ đổi chỗ chờ [C-S23-023]. Điều vẫn mở là phát hiện: làm sao báo được deadlock cục bộ trong một server đang chạy mà không dừng cả tiến trình - các hướng reachability của GC và synctest mới thu hẹp được thế giới đóng trong phạm vi test [C-S23-022].
