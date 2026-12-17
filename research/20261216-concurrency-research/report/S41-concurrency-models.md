# S41 — So sánh mô hình đồng thời: Java, Go, Rust, JavaScript/Python

<!-- drp-meta: profile=report kind=deep_dive -->

Bốn mô hình đồng thời trong chương này giải cùng một bài toán theo bốn cách: Java dựng bất biến quanh monitor, Go ưu tiên chuyển giao dữ liệu qua channel, Rust đẩy việc chứng minh an toàn sang type system, còn JavaScript và Python giới hạn song song thật bằng event loop hoặc GIL rồi mở lại bằng worker, bộ nhớ chia sẻ hoặc tiến trình. Điểm chung ít được nói tới là cả năm hệ đều hướng tới DRF-SC: chương trình không có data race chỉ cho kết quả giải thích được bằng một xen kẽ nhất quán tuần tự [C-S41-013]. Vì vậy câu hỏi so sánh là mỗi hệ đặt trách nhiệm chứng minh race-free lên ai và dùng cấu trúc nào buộc lập trình viên nhìn thấy bất biến.

## Câu hỏi của nhánh

Khi so sánh Java, Go, Rust, JavaScript và Python, mỗi mô hình đồng thời đặt gánh nặng lập luận của lập trình viên ở đâu: runtime, type system hay môi trường thực thi, và cấu trúc nào của ngôn ngữ buộc người viết phải nghĩ tới bất biến trước khi viết code?

## Phân tích chi tiết

### Java bảo vệ bất biến bằng cấu trúc nào?

Trong Java, mỗi đối tượng gắn với một monitor, và synchronized khóa đúng monitor đó trong suốt thân khối; chỉ một thread giữ khóa tại một thời điểm, nhưng cùng thread được khóa lặp lại [C-S41-001]. Hệ quả là bất biến của đối tượng có thể buộc vào chính đối tượng thay vì một khóa rời: ai muốn đọc hay ghi trạng thái được bảo vệ phải đi qua cùng monitor. Cơ chế không chỉ loại trừ tương hỗ mà còn tạo thứ tự: unlock monitor happens-before mọi lần lock sau đó, và ghi volatile happens-before mọi lần đọc volatile tiếp theo [C-S41-002]. Đó là lý do khóa Java vừa bảo vệ khả kiến vừa bảo vệ bất biến nếu phạm vi khóa bao trọn giao dịch logic.

Volatile không thay thế synchronized: nó có hiệu ứng bộ nhớ tương tự vào và ra monitor nhưng không kèm loại trừ tương hỗ, nên với bất biến gồm hai trường liên quan, hai lần ghi volatile riêng lẻ vẫn có thể bị quan sát nửa vời [C-S41-003]. Java cũng cho thấy cái giá của việc bỏ qua hợp đồng: JLS minh họa chương trình không đồng bộ đúng có thể quan sát kết quả tưởng như bất khả thi, chẳng hạn hai thread đọc ghi A, B rồi cùng thấy giá trị mà trực giác tuần tự cho là không thể, vì compiler và CPU được phép tái sắp xếp [C-S41-006]. Một bẫy tinh vi hơn: Thread.sleep và Thread.yield không có ngữ nghĩa đồng bộ, nên compiler được phép đọc trường không volatile một lần rồi dùng lại; vòng lặp chờ cờ có thể không bao giờ kết thúc [C-S41-005].

Từ Java 5.0, nền tảng bổ sung executor, thread pool, concurrent collection và biến nguyên tử, và các lớp này mở rộng bảo đảm happens-before lên thao tác người dùng [C-S41-004]. Chính đó tạo đánh đổi: collection synchronized an toàn nhờ một khóa loại trừ nhưng dễ nghẽn, còn collection concurrent vẫn thread-safe mà không bị một khóa chi phối, cho phép nhiều đọc và ghi song song hơn [C-S41-007]. Java vì thế xếp nhiều mức bảo đảm từ monitor đến thư viện chuyên biệt.

### Go dùng channel thay khóa ở đâu và không thay được ở đâu?

Go khuyến khích chuyển tham chiếu dữ liệu qua channel thay vì khóa tường minh, theo triết lý không giao tiếp bằng chia sẻ bộ nhớ mà chia sẻ bộ nhớ bằng giao tiếp [C-S41-008]. Channel không chỉ là hàng đợi mà còn là điểm đồng bộ: gửi đồng bộ trước khi nhận tương ứng hoàn tất, nhận từ channel không đệm đồng bộ trước khi gửi tương ứng hoàn tất, đóng channel đồng bộ trước lần nhận trả zero [C-S41-009]. Với sức chứa C, lần nhận thứ k đồng bộ trước lần gửi thứ k+C, nên channel có đệm như semaphore đếm [C-S41-010].

Nhưng Go không chỉ có channel: gói sync vẫn cung cấp Mutex, RWMutex, Once, WaitGroup cho thư viện cấp thấp, trong khi channel là cách đồng bộ chính giữa goroutine [C-S41-011]. Ranh giới hợp lý là quyền sở hữu dữ liệu: channel hợp khi một giá trị được chuyển giao và không ai khác giữ tham chiếu; mutex hợp khi nhiều đoạn ngắn cùng bảo vệ một bất biến và dựng thêm goroutine chỉ để giữ dữ liệu làm code khó đọc hơn. Channel cũng có thể deadlock nếu ownership không rõ.

Một bẫy đặc trưng là vòng đời goroutine: kết thúc goroutine không được đồng bộ trước bất kỳ sự kiện nào, và nếu hiệu ứng không quan sát được, compiler có thể xóa cả câu lệnh go [C-S41-012]. Vì thế go f() không phải join; muốn quan sát kết quả phải dùng khóa, WaitGroup hoặc channel. Nếu đổi sang một lần nhận trên channel không đệm trước khi main in, chương trình được bảo đảm in ra dữ liệu đã ghi trước lần gửi [C-S41-009].

### Rust ngăn data race ở compile time nhờ đâu?

Safe Rust bảo đảm không có data race vì data race là hành vi không xác định; cơ chế chính là ownership: không thể có alias của mutable reference, nên không thể tạo truy cập ghi đồng thời không được đồng bộ [C-S41-014]. Bất biến của borrow checker phát biểu ngắn: hoặc nhiều tham chiếu bất biến, hoặc đúng một tham chiếu khả biến. Hai thread muốn cùng ghi phải cùng có &mut, điều đó bị cấm ngay ở biên dịch, trừ khi dùng interior mutability có khóa đi kèm.

Trên nền đó, Send và Sync mã hóa khả năng chuyển ownership sang thread khác và chia sẻ tham chiếu giữa các thread; chúng là unsafe marker trait nhưng được suy ra tự động [C-S41-015]. Type system vì thế trả lời câu hỏi mà Java và Go để runtime trả lời: kiểu này có được đi qua ranh giới thread không? Ví dụ chính thức của std::sync::Mutex dùng Arc<Mutex<...>> cho nhiều thread; Mutex<T> gắn dữ liệu với khóa, chỉ cho truy cập qua RAII guard, nhả khóa khi guard ra khỏi phạm vi và đánh dấu poisoned nếu thread giữ khóa panic [C-S41-017].

Giới hạn cần nói rõ: Rust không ngăn race condition tổng quát như deadlock hay logic race, và race condition chỉ phá memory safety khi có unsafe code [C-S41-016]. Poisoning cũng chỉ là cảnh báo vì có trường hợp panic bị bỏ qua [C-S41-017]. Rust không áp đặt một mô hình duy nhất; nó cung cấp công cụ cho cả message passing lẫn trạng thái chia sẻ, và mục tiêu của *fearless concurrency* là biến lỗi đồng thời thành lỗi biên dịch [C-S41-018]. Nó mạnh ở lớp chứng minh truy cập bộ nhớ, không ở lớp chứng minh giao thức đồng bộ.

### JavaScript và Python che giấu đồng thời sau cơ chế nào?

JavaScript đặt đơn vị thực thi là agent, và mỗi agent xử lý job trên một thread; mỗi job chạy xong trước job kế tiếp, gọi là run-to-completion [C-S41-019]. Hai promise callback cùng tăng một biến cho kết quả xác định 1 rồi 2 chứ không phải hai lần đọc cùng giá trị, vì mỗi callback hoàn tất trước callback sau [C-S41-022]. Race trong JavaScript vì thế không đến từ preemption trong một agent; nó xuất hiện ở ranh giới job hoặc await, nơi nửa giao dịch logic có thể bị chen vào.

Phía sau là event loop. Node.js đạt I/O không chặn trên một thread JavaScript mặc định bằng cách đẩy thao tác cho kernel; loop chạy callback theo phase timers, poll, check, close, còn process.nextTick chạy sau mỗi operation nên đệ quy nextTick có thể làm đói I/O [C-S41-020]. Mô hình một thread loại bỏ hầu hết data race trong một agent nhưng biến mọi callback chậm thành điểm chặn toàn hệ. Song song thật quay lại khi có nhiều agent: chúng chỉ chia sẻ bộ nhớ qua SharedArrayBuffer, truy cập thường không có bảo đảm thứ tự, còn Atomics thì tuần tự nhất quán [C-S41-021].

Python thì che đồng thời sau GIL. Trong CPython, tại một thời điểm chỉ một thread thực thi Python bytecode; threading phù hợp với I/O-bound, còn CPU-bound nên dùng multiprocessing hoặc ProcessPoolExecutor [C-S41-023]. asyncio cung cấp lựa chọn khác: coroutine, async/await và event loop, phù hợp với code mạng I/O-bound có cấu trúc [C-S41-025]. Từ Python 3.13, bản free-threaded có thể tắt GIL theo PEP 703, nhưng GIL vẫn mặc định; bỏ GIL kéo theo khóa theo đối tượng và critical section, và C API thay đổi nên hệ sinh thái chưa chuyển đổi hoàn toàn [C-S41-024].

Sai lầm phổ biến là đồng nhất GIL với thread-safety ở mức ứng dụng. GIL bảo vệ trạng thái nội bộ interpreter nhưng không biến mọi thao tác cấp Python thành nguyên tử: PEP 703 dẫn trường hợp list.extend có thể không nguyên tử và list.remove có thể xóa nhầm phần tử khi chồng lấn [C-S41-026]. GIL là khóa của interpreter, không phải hợp đồng bất biến của chương trình.

### Vậy mỗi ngôn ngữ ép lập trình viên suy nghĩ khác nhau ở đâu?

Câu trả lời tổng hợp là: khác nhau ở vị trí đặt hợp đồng an toàn. Java và Go định nghĩa an toàn bằng memory model cộng thư viện runtime; Rust mã hóa bằng ownership và type system; JavaScript và Python giới hạn song song thật bằng event loop hoặc GIL rồi mở lại qua worker, shared memory hoặc process [C-S41-027]. Từ đó suy ra năm câu hỏi mà lập trình viên buộc phải trả lời. Với Java: khóa nào bảo vệ bất biến này và giữ nó trong bao lâu? Với Go: ai sở hữu dữ liệu giữa các goroutine và quyền đó có được chuyển giao rõ ràng không? Với Rust: ai borrow dữ liệu này và kiểu có Send/Sync không? Với JavaScript: job nào đang chạy và await ở đâu chia cắt giao dịch logic? Với Python: GIL đang che điều gì và khóa nào vẫn cần?

Điểm chung vẫn là DRF-SC [C-S41-013], nhưng ai chịu trách nhiệm chứng minh race-free thì khác hẳn. Rust compiler kiểm tra tại biên dịch [C-S41-014]; Java và Go dựa vào runtime, thư viện và kỷ luật lập trình [C-S41-002] [C-S41-009]; JavaScript tuần tự hóa trong một agent [C-S41-019]; Python tuần tự hóa bytecode bằng GIL [C-S41-023]. Chính vì vậy cùng một lỗi TOCTOU có thể là lỗi biên dịch ở Rust, lỗi logic im lặng ở Java, và lỗi chỉ lộ khi await ở JavaScript.

Cuối cùng, không mô hình nào miễn nhiễm với lỗi đồng thời ngoài data race. Java không ngăn cũng không bắt buộc phát hiện deadlock; Rust không ngăn race condition tổng quát; JavaScript chỉ tuần tự hóa trong một agent chứ không loại bỏ tranh chấp giữa các agent [C-S41-029]. Vì thế so sánh đúng đắn không phải mô hình nào an toàn hơn, mà là mô hình nào buộc bạn nhìn thấy loại bất biến nào sớm nhất.

## Bảng so sánh hoặc ma trận

Bảng: So sánh năm mô hình đồng thời theo đơn vị tác vụ, cơ chế bảo vệ dữ liệu chia sẻ, cách phát hiện data race và điểm yếu điển hình.

| Tiêu chí | Java | Go | Rust | JavaScript | Python |
|---|---|---|---|---|---|
| Đơn vị tác vụ | thread + monitor [C-S41-001] | goroutine + channel [C-S41-009] | thread + Send/Sync [C-S41-015] | agent/job một thread [C-S41-019] | thread dưới GIL [C-S41-023] |
| Bảo vệ dữ liệu | synchronized, volatile, j.u.c [C-S41-002] | channel, Mutex, atomic [C-S41-011] | ownership + Mutex guard [C-S41-014] [C-S41-017] | run-to-completion; Atomics [C-S41-021] | Lock, Condition; GIL [C-S41-023] |
| Phát hiện data race | memory model + công cụ | memory model + race detector | biên dịch trong safe code [C-S41-014] | trong agent gần như không; cross-agent dùng Atomics [C-S41-021] | GIL che phần lớn; free-threaded phải khóa [C-S41-024] |
| Điểm yếu | khóa rộng, deadlock, sleep [C-S41-005] | goroutine exit không đồng bộ [C-S41-012] | deadlock, race logic [C-S41-016] | callback chặn loop [C-S41-020] | GIL không bảo đảm atomicity [C-S41-026] |
| Hợp workload | server đa luồng [C-S41-004] | dịch vụ mạng [C-S41-008] | hệ thống cần an toàn bộ nhớ [C-S41-018] | UI, I/O-bound [C-S41-020] | I/O-bound; CPU dùng process [C-S41-023] |

Tiêu chí quyết định là loại song song cần có và mức độ chấp nhận lỗi runtime. Nếu cần song song CPU thật với an toàn bộ nhớ chứng minh ở biên dịch, Rust nổi bật [C-S41-014]; nếu cần giao tiếp qua channel rõ ràng, Go có lợi thế [C-S41-008]; nếu hệ sinh thái và thư viện đa luồng đã trưởng thành, Java phù hợp [C-S41-004]; còn JavaScript và Python thắng ở môi trường I/O-bound khi chi phí đồng bộ đa nhân không phải ưu tiên [C-S41-019] [C-S41-023]. Bảng chỉ so sánh định tính: không có nguồn đo hiệu năng định lượng trong phiên này, và mọi kết luận về tốc độ sẽ cần benchmark riêng.

## Điểm nghẽn & rủi ro

Rủi ro kỹ thuật nằm đúng chỗ mỗi mô hình đặt hợp đồng an toàn. Java nghẽn vì monitor quá rộng hoặc deadlock vì khóa lồng sai thứ tự [C-S41-029], và sleep không cứu được vòng lặp chờ cờ [C-S41-005]. Go rò goroutine hoặc deadlock channel khi ownership không rõ [C-S41-012]. Rust loại data race trong safe code nhưng vẫn deadlock [C-S41-016], mutex vẫn có thể bị poisoned [C-S41-017], và interior mutability vẫn có thể đưa lỗi vào unsafe code [C-S41-015]. JavaScript chặn cả loop bằng một callback dài [C-S41-020]; Python không được tin vào tính nguyên tử của thao tác phức hợp [C-S41-026].

Rủi ro bằng chứng: so sánh này dựa trên tài liệu chính thức và MDN, không có benchmark, nên không thể kết luận mô hình nào nhanh hơn hay tốn bộ nhớ hơn. Hành vi phụ thuộc phiên bản (Java SE 21, Go 1.27, Rust 1.100, Node.js 20+, Python 3.13+). DRF-SC cũng dễ bị hiểu thành bảo đảm đúng đắn logic, trong khi nó chỉ nói về chương trình race-free [C-S41-013]; deadlock và race condition vẫn nằm ngoài hợp đồng [C-S41-029].

## Điều chỉnh nhận thức

Bốn điều phải sửa. Thứ nhất, Rust không làm mọi lỗi đồng thời biến mất: nó loại data race trong safe code, còn deadlock và logic race vẫn nguyên [C-S41-016]. Thứ hai, GIL không làm code Python thread-safe; nó tuần tự hóa bytecode chứ không biến chuỗi thao tác thành giao dịch nguyên tử [C-S41-026]. Thứ ba, Go không thay khóa bằng channel hoàn toàn; sync vẫn là nửa còn lại [C-S41-011]. Thứ tư, JavaScript một thread không có nghĩa là không có race; race chỉ dời tới ranh giới job, await và cross-agent [C-S41-019] [C-S41-021].

Câu hỏi còn mở: free-threading của Python có đạt hiệu năng và tương thích C extension để thành mặc định, và có tái tạo đúng các bảo đảm GIL từng vô tình cung cấp [C-S41-028]? Với JavaScript, bộ nhớ chia sẻ giữa agent vẫn đặt gánh nặng lên Atomics thay vì type system. Với Rust, làm sao mở rộng bảo đảm biên dịch sang bất biến logic như thứ tự khóa? Và async/await đang tái tạo các vấn đề cancellation và race giữa continuation mà chưa mô hình nào giải quyết trọn vẹn [C-S41-029].
