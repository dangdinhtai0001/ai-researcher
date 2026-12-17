# S26 — Event loop của Node.js: phase, microtask, macrotask

<!-- drp-meta: profile=report kind=deep_dive -->

Node.js phục vụ được nhiều kết nối trên một luồng JavaScript nhờ một vòng lặp sự kiện do libuv điều phối: thao tác I/O được giao cho kernel, luồng chính quay về vòng lặp để nhận sự kiện và chạy callback [C-S26-001]. Nhưng thứ tự quan sát được của callback không suy ra được từ thứ tự dòng mã, vì callback được xếp theo phase và vi tác vụ được rút cạn ở những ranh giới nhất định [C-S26-041]. Chương này, tiếp nối chương S25 về kiến trúc reactor, mổ xẻ ba lớp đó và trả lời vì sao promise, setTimeout và I/O callback lại khó đoán đến vậy.

## Câu hỏi của nhánh

Nhánh này trả lời một câu hỏi hẹp: trên cùng một luồng, điều gì quyết định callback nào chạy trước khi ta trộn promise, setTimeout và I/O? Câu trả lời không nằm ở «độ ưu tiên của API» mà ở hợp đồng hai tầng: các phase của libuv sắp callback I/O và timer [C-S26-005], còn microtask checkpoint chen vào giữa những callback và ranh giới phase [C-S26-012]. Tách được hai tầng này thì mọi trace đều đọc được.

## Phân tích chi tiết

### Các phase timers, poll, check chạy theo thứ tự nào?

Vòng lặp của Node là vòng lặp C của libuv, không phải một tính năng của ngôn ngữ. Một vòng lặp đi qua các phase timers, pending callbacks, idle/prepare, poll, check, close callbacks, mỗi phase có hàng đợi callback riêng [C-S26-005][C-S26-002]. Tài liệu libuv mô tả chính xác trình tự đó: pending callback, idle, prepare, poll (chặn chờ I/O), check, close, cập nhật đồng hồ, rồi timers [C-S26-006]. Điểm cốt lõi là poll: đây là phase duy nhất được phép ngủ, nó tính timeout từ timer gần nhất, chờ sự kiện I/O rồi chạy callback tương ứng [C-S26-007]. Ngay sau khi poll thức dậy, check chạy callback setImmediate [C-S26-008], close xử lý handle đã đóng [C-S26-010], và chỉ khi đó timers mới có lượt của mình.

Có một chi tiết lịch sử dễ làm sai: thứ tự timers-sau-poll mới đúng từ libuv 1.45 (Node.js 20); trước đó timers chạy trước khi poll. Libuv giữ thêm một lượt timers trước khi vào vòng lặp để tương thích ngược, nên nhiều bài viết cũ vẫn vẽ timers ở đầu sơ đồ [C-S26-011][C-S26-030]. Với người đọc code Node hiện đại, hệ quả là setImmediate và setTimeout có thể đổi chỗ so với mô tả cũ, tùy vòng lặp đang ở đâu.

Một ví dụ số làm rõ sự trễ: hẹn timer 100 ms, rồi khởi động fs.readFile mất 95 ms với callback chạy 10 ms. Khi vào poll, hàng đợi rỗng nên loop ngủ chờ timer; sau 95 ms file xong, callback 10 ms chạy ngay trong poll, hết 105 ms thì timers mới chạy timer [C-S26-015]. Điều này cho thấy timer là ngưỡng tối thiểu chứ không phải hạn chót: callback poll càng dài, timer càng trễ [C-S26-009]. Nếu đổi ví dụ để callback I/O ngắn hơn, con số 105 ms giảm về sát 100 ms; nếu callback dài hơn, nó tăng vượt 105 ms.

Cơ chế chọn timeout cũng giải thích vòng đời tiến trình: loop chỉ chạy khi còn handle được tham chiếu, request đang chạy hoặc handle đang đóng; hết các điều kiện đó, uv_run trả về và tiến trình thoát [C-S26-013]. Đây là lý do một setInterval còn hiệu lực giữ tiến trình sống, và cũng là lý do server không tự tắt khi còn socket mở [C-S26-013].

Cũng vì thế mà ví dụ kinh điển setTimeout(0) so với setImmediate() lại không tất định khi chạy từ module chính: cả hai đều là «vòng kế tiếp», và máy nhanh hay chậm quyết định ai vào hàng trước [C-S26-014][C-S26-027]. Khi đặt cả hai bên trong một callback I/O, setImmediate luôn thắng vì check nằm ngay sau poll [C-S26-008][C-S26-014]. Poll cũng không chờ vô hạn: nếu đã có immediate chờ, nó kết thúc để check chạy [C-S26-044]; nếu không có gì, nó chờ sự kiện mới [C-S26-045]; và libuv đặt giới hạn cứng để poll không bỏ đói phần còn lại [C-S26-046]. Cuối cùng, các callback file system đến từ bể luồng toàn cục (mặc định 4 luồng), còn I/O mạng chạy trên luồng của loop [C-S26-047], nên độ trễ poll còn phụ thuộc cả hàng đợi threadpool.

### Microtask chen vào đâu?

Microtask là tầng thứ hai, và nó chen vào giữa các callback chứ không phải một phase. Trong mô hình của HTML, mỗi agent có event loop; processing model chọn một task khả thi, chạy trọn vẹn, rồi thực hiện microtask checkpoint [C-S26-033]. Checkpoint rút cạn microtask queue trước khi loop lấy task kế tiếp, với một cờ chống tái nhập [C-S26-012]. Microtask queue không phải task queue [C-S26-003]; «microtask» chỉ là tên thông dụng của task được tạo bằng queue a microtask. Đây là điểm nhiều bài giải thích nhầm: microtask không phải một phase của Node, mà là một hàng đợi được xử lý tại các điểm kiểm tra.

Node thêm một lớp nữa: nextTick queue. Tầng «microtask» của Node vì thế không phải một hàng đợi duy nhất [C-S26-034]. Trong CommonJS, nextTick chạy trước promise callback và queueMicrotask; trong ES module thứ tự có thể đảo lại [C-S26-043]. Bản thân promise job tuân thủ FIFO theo lúc enqueue: đặc tả yêu cầu host chạy job đúng thứ tự đã lên lịch [C-S26-048]. Điều đó nghĩa là thứ tự promise ổn định, nhưng vị trí của cả hàng đợi promise so với nextTick và các phase mới là biến số.

Một trace nhỏ cho thấy microtask vượt timer dù được lên lịch sau: script start, script end, promise1, promise2, setTimeout [C-S26-017]. Lý do: timer phải chờ ít nhất 1 ms và một lượt phase [C-S26-016], còn promise chỉ chờ stack rỗng [C-S26-012]. Trộn thêm nextTick và setImmediate, CommonJS cho start, foo, bar, zoo, baz [C-S26-018]; cùng đoạn mã trong ES module cho start, bar, foo, zoo, baz vì việc nạp module đã là một promise job, nên hàng đợi đã ở trạng thái khác ngay từ đầu [C-S26-019]. Điều này cho thấy ngữ cảnh nạp mã (CJS hay ESM) là một phần của «thứ tự», không chỉ API được gọi.

So với trình duyệt, Node thiếu bước render giữa các task, nên checkpoint microtask là ranh giới gần như duy nhất giữa hai task; trong trình duyệt, cùng kỷ luật đó còn phải chia chỗ cho cơ hội cập nhật giao diện [C-S26-032][C-S26-033]. Điều này khiến các trace của Node sạch hơn về mặt hàng đợi, nhưng cũng khiến một microtask dài nguy hiểm hơn: không có khung hình nào buộc nó phải kết thúc.

Microtask hấp dẫn vì nhanh, nhưng chính vì checkpoint rút tới cạn nên microtask sinh thêm microtask có thể tạo vòng không dứt [C-S26-025]. Đây là lý do microtask chỉ nên dùng cho việc ngắn, và việc dài nên trả về task thường để loop còn nhường cho I/O [C-S26-023].

### process.nextTick khác promise ở chỗ nào?

process.nextTick không thuộc event loop về mặt kỹ thuật; hàng đợi nextTick được xử lý sau thao tác hiện tại, trước khi loop đi tiếp [C-S26-049]. Callback của nó chạy sau khi stack JavaScript đã tháo, nên có thể đệ quy mà không tràn stack [C-S26-050]. Về mặt hàng đợi, queueMicrotask và promise reaction dùng chung microtask queue [C-S26-051], còn nextTick có hàng đợi riêng và trong CommonJS được rút trước [C-S26-043].

Sự khác biệt hành vi quan trọng nhất là ngữ cảnh. nextTick được thiết kế để phát lỗi hoặc sự kiện sau khi script hiện tại chạy xong nhưng trước khi loop tiếp tục, ví dụ phát sự kiện listening hay EventEmitter trong constructor [C-S26-021]. Đổi lại, nó dễ bỏ đói I/O nếu đệ quy [C-S26-024]. Hai cái tên nextTick và setImmediate gần như ngược nghĩa trực giác; đổi tên sẽ phá nhiều gói npm nên chúng vẫn tồn tại [C-S26-029], và hướng dẫn Node khuyến nghị dùng setImmediate trong mọi trường hợp vì dễ suy luận hơn [C-S26-020].

Với thư viện dùng chung, queueMicrotask thường là lựa chọn tốt hơn nextTick: nó là cách chuẩn, khả chuyển giữa các host JavaScript và tránh chi phí cấp phát promise [C-S26-022]. Tóm lại: nextTick là hàng đợi riêng của Node chạy ngay sau thao tác hiện tại; promise và queueMicrotask là microtask chuẩn của ECMAScript/HTML; setImmediate là một phase thật của loop. Ba thứ này chỉ trùng nhau ở chỗ đều «chạy sau», còn thời điểm chính xác khác nhau.

## Bảng so sánh hoặc ma trận

Bảng: Các loại callback trong Node.js theo hàng đợi và thời điểm chạy (libuv 1.45+, Node.js 20+).

| Cơ chế | Hàng đợi / phase | Chạy khi nào | Hệ quả thực hành |
|---|---|---|---|
| setTimeout / setInterval | timers | Ngưỡng timer đã qua, sau poll trong vòng hiện tại [C-S26-009][C-S26-011] | Chỉ là ngưỡng tối thiểu, có thể trễ vô hạn nếu loop bận [C-S26-042] |
| setImmediate | check | Ngay sau poll [C-S26-008] | Tất định hơn timer khi lên lịch trong I/O [C-S26-014] |
| I/O callback | poll | Khi kernel báo sự kiện; poll có thể ngủ chờ [C-S26-007] | Callback dài làm trễ timer và mọi việc khác [C-S26-015] |
| process.nextTick | nextTick queue | Sau thao tác hiện tại, trước mọi phase [C-S26-049] | Nhanh nhất nhưng dễ bỏ đói I/O nếu đệ quy [C-S26-024] |
| Promise.then / queueMicrotask | microtask queue | Tại microtask checkpoint sau mỗi callback [C-S26-012] | Ưu tiên cao, có thể vòng vô tận [C-S26-025] |
| close callback | close callbacks | Sau check, trước timers [C-S26-006][C-S26-010] | Dùng để dọn tài nguyên, không để làm việc nặng |

Tiêu chí quyết định không phải «API nào nhanh hơn» mà là «tôi cần việc này chạy trước ranh giới nào»: trước phase kế tiếp thì dùng nextTick hoặc microtask, sau poll thì dùng setImmediate, và sau một khoảng thời gian thì dùng timer [C-S26-014][C-S26-024]. Nếu việc dài, tiêu chí thứ hai là khả năng nhường loop, và task thường thắng microtask [C-S26-023].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là bỏ đói loop. nextTick đệ quy ngăn loop tới poll [C-S26-024]; microtask đệ quy gây hiệu ứng tương tự [C-S26-025]; và callback đồng bộ dài như tính toán nặng, I/O đồng bộ hay regex/JSON đắt còn tệ hơn vì không có điểm chen nào cả [C-S26-026]. Trong cả ba trường hợp, triệu chứng giống nhau: timer trễ, I/O không được phục vụ, độ trễ tăng dù CPU có thể chưa bão hòa.

Rủi ro thứ hai là giả định sai về thứ tự. setTimeout(0) không bảo đảm chạy trước setImmediate từ module chính [C-S26-027][C-S26-038]. Thêm nữa, thay đổi timers-sau-poll của libuv 1.45 làm tài liệu và bài viết cũ lệch với hành vi hiện tại [C-S26-030]; một đội đọc bài viết cũ có thể kết luận sai về production. Cuối cùng, phần tối ưu await của V8 vẫn đang tiến hóa và các nhận định về chi phí microtask dễ lỗi thời [C-S26-031] (chưa xác minh: chỉ có một nguồn kỹ thuật cấp T2 là blog V8, chưa đối chiếu được với nguồn độc lập thứ hai).

## Điều chỉnh nhận thức

Điều phải sửa đầu tiên là từ vựng. «Macrotask» không phải thuật ngữ hình thức trong spec HTML/ECMAScript; spec nói task và microtask [C-S26-004][C-S26-036]. Vì vậy khi đọc tài liệu, nên dịch «macrotask» thành «task» và hỏi tiếp: task đó thuộc hàng đợi nào? Microtask không phải một phase, và process.nextTick cũng không thuộc event loop [C-S26-049]; cả hai là các hàng đợi được xử lý tại điểm kiểm tra hoặc sau thao tác hiện tại.

Điều thứ hai là từ bỏ ý niệm «thứ tự cố định». Thứ tự phụ thuộc ngữ cảnh: module chính hay callback I/O [C-S26-014], CommonJS hay ESM [C-S26-037], và phiên bản libuv [C-S26-030]. Các API lập lịch thử nghiệm của Node cho thấy ngay cả cách nhường quyền hợp tác vẫn đang được chuẩn hóa [C-S26-039]. Câu hỏi còn mở là làm sao có một mô hình tinh thần ổn định cho lập trình viên khi ba tầng hàng đợi (nextTick, microtask, phase) cùng tồn tại; đây là chỗ chương S27 về continuation và S28 về race async sẽ tiếp tục.
