# S27 — Từ callback đến async/await: continuation như state machine

<!-- drp-meta: profile=report kind=deep_dive -->

Hai thập kỷ trước, lập trình bất đồng bộ trong JavaScript hay C# nghĩa là truyền callback lồng nhau; hôm nay cùng logic đó viết bằng async/await trông như code tuần tự. Bài này mổ xẻ phép biến đổi đứng sau cú pháp đó: một hàm async bị compiler cắt thành máy trạng thái, mỗi await là một trạng thái, và phần còn lại của hàm trở thành continuation được đăng ký chạy lại khi promise hoàn thành. Câu hỏi trung tâm là liệu async/await có làm code chạy song song theo nghĩa vật lý không; câu trả lời ngắn là không, và phần phân tích sẽ chỉ ra chính xác cái gì chạy, cái gì chờ, cái gì được lưu.

## Câu hỏi của nhánh

Async/await có làm cho code chạy song song theo nghĩa vật lý không? Nếu không, tại mỗi await điều gì được lưu vào continuation, vì sao hai async function vẫn xen kẽ trên một thread, và khác biệt về bộ nhớ chia sẻ giữa async với thread nằm ở đâu?

## Phân tích chi tiết

### Tại await, điều gì được lưu vào continuation?

Continuation (phần tiếp tục) là phần còn lại của hàm sau điểm tạm dừng, được lưu cùng trạng thái để chạy tiếp khi sự kiện đang chờ hoàn tất [C-S27-001]. Trong Python, gọi một hàm `async def` không thực thi thân hàm: nó trả về đối tượng coroutine giữ trạng thái của hàm, và `send()` chạy coroutine tới khi gặp điểm tạm dừng kế tiếp [C-S27-001]. Đó là định nghĩa ở mức ngôn ngữ; câu hỏi kỹ thuật là trạng thái đó gồm những gì.

Ở mức compiler, câu trả lời là một máy trạng thái. Mỗi await trở thành một state; khi resume, một switch trên trường state nhảy tới đúng đoạn code sau await [C-S27-004]. Với C#, khi await chưa hoàn tất, hàm gán state, lưu awaiter, đăng ký continuation qua `AwaitUnsafeOnCompleted` rồi return [C-S27-005]; lần gọi sau khôi phục awaiter, gọi `GetResult` và đi tiếp [C-S27-010]. Với Rust, kiểu coroutine do compiler sinh chứa upvars, trường state, và các MIR local còn sống qua điểm suspend; resume dispatch theo state [C-S27-007].

Danh sách tối thiểu mà continuation phải giữ là: state/vị trí chương trình, các biến cục bộ còn sống, awaiter hoặc future đang chờ, và ngữ cảnh thực thi như `ExecutionContext`/`SynchronizationContext` ở .NET hay frame generator ở Python [C-S27-028]. Điều đáng chú ý là danh sách này không có toàn bộ ngăn xếp gọi: các frame giữa hai await bị unwind khi suspend, trạng thái cần thiết được lift vào đối tượng máy trạng thái trên heap [C-S27-030]. Đây là lý do async không cần một stack riêng như thread.

Có một chi tiết tối ưu hóa quan trọng: máy trạng thái C# là struct sống trên stack chừng nào các await còn hoàn thành đồng bộ; nó chỉ bị đưa lên heap ở lần tạm dừng thật đầu tiên [C-S27-006]. Rust chọn cách ngược lại về mặt phân tích: chỉ những local còn sống qua suspend mới được đưa vào struct [C-S27-029]. Điều này cho thấy cùng một ý tưởng continuation có thể hiện thực với chi phí bộ nhớ rất khác nhau, tùy compiler phân tích liveness tốt đến đâu.

### Vì sao hai async function vẫn xen kẽ dù chỉ một thread?

Vì await là điểm nhường quyền, kể cả khi promise đã fulfilled. MDN ghi rằng await luôn hoãn phần sau sang microtask kế tiếp, nên hai async function gọi liên tiếp có thể xen kẽ các đoạn sau await [C-S27-011]. Trên một thread, tại mỗi thời điểm chỉ một tác vụ chạy; xen kẽ là do tác vụ tự nguyện dừng tại await, không phải do hai tác vụ chạy đồng thời [C-S27-027].

Ví dụ có số liệu: ba lượt tải mất 2 s, 1 s và 3 s chạy qua `gather` kết thúc sau 3,0 s thay vì 6 s tuần tự, vì cả ba cùng chờ I/O; kết quả vẫn trả theo thứ tự đầu vào chứ không theo thứ tự hoàn thành [C-S27-009]. Trong C#, `MoveNext` chạy đồng bộ tới await đầu tiên rồi return nếu awaiter chưa xong [C-S27-010]. Như vậy xen kẽ đến từ việc mỗi tác vụ nhường quyền đúng tại await, còn event loop chạy callback kế tiếp.

Cơ chế này là lập lịch hợp tác: task chỉ nhường quyền tại await, còn thread bị OS preempt ở bất kỳ điểm nào [C-S27-021]. Hệ quả là đoạn code giữa hai await chạy trọn vẹn như một vùng mutual exclusion tự nhiên [C-S27-021]. Nhưng chính vì await là điểm duy nhất nhường quyền, một tác vụ không await sẽ giữ thread và chặn mọi tác vụ khác [C-S27-014].

### Async khác thread ở điểm nào về bộ nhớ chia sẻ?

Thread trong cùng process chia sẻ bộ nhớ; task async trong cùng event loop cũng chia sẻ bộ nhớ, nhưng chuyển ngữ cảnh chỉ tại await [C-S27-022]. Sự khác biệt không nằm ở việc có chia sẻ hay không mà ở chỗ ai quyết định thời điểm chuyển: OS preempt thread bất kỳ lúc nào [C-S27-021], còn task async chỉ chuyển khi nó await hoặc kết thúc [C-S27-021]. Vì thế đoạn giữa hai await là vùng tương hỗ loại trừ tự nhiên, còn giữa hai lệnh thường của thread thì không.

Điều đó không có nghĩa async miễn nhiễm race. Vì await là điểm xen kẽ, một bất biến bị phá giữa hai nửa giao dịch logic vẫn có thể bị tác vụ khác chen vào [C-S27-022]. Đây chính là cầu nối sang nhánh S28: một thread không tự động loại bỏ mất tương hỗ quanh bất biến.

Về hạ tầng, event loop của libuv gắn với một thread; loop và handle không thread-safe trừ khi ghi rõ, network I/O chạy trên thread của loop còn file I/O và DNS dùng thread pool [C-S27-031]. Thread pool đó là lý do async vẫn có thể song song ở tầng I/O hệ thống, nhưng phần continuation vẫn do một loop điều phối. Còn nếu cần song song CPU thật, async không tự tạo ra nó: phải có nhiều luồng/nhân hoặc offload [C-S27-027].

### Từ callback đến async/await: ba nấc tiến hóa

Callback thuần buộc lập trình viên tự viết continuation-passing style: mỗi bước nối thêm một closure đóng gói phần còn lại, đó chính là lý do callback hell khó đọc và khó xử lý lỗi [C-S27-013]. Promise đóng gói cặp callback/errorback thành đối tượng first-class, cải thiện composition nhưng vẫn là chuỗi `then` thủ công [C-S27-013]. Async/await là lớp cú pháp cuối cùng che giấu CPS đó, cho phép dùng `try`/`catch` và control flow thông thường quanh code bất đồng bộ [C-S27-013].

Lịch sử không tuyến tính: F# đưa async workflow năm 2007 dựa trên monad/computation expression, C# 5 (2012) chọn biên dịch máy trạng thái, Python 3.5 (2015) chuẩn hóa `async def`/`await` bằng PEP 492 [C-S27-019]. C# không cần runtime mới cho control flow vì dựa trên `Task<T>` và awaiter pattern [C-S27-020]. Hai cách biểu diễn cùng tồn tại: push-based callback/future (Python, C#) nơi continuation được gọi khi xong, và pull-based poll (Rust) nơi executor gọi lại future cho tới khi Ready [C-S27-023].

### Những bẫy làm async trông giống thread hơn nó là

Bẫy đầu tiên là quên await: coroutine/promise vẫn được tạo nhưng kết quả không được chờ, lỗi có thể thành unhandled rejection; Python cảnh báo khi coroutine bị GC mà chưa await [C-S27-015]. Bẫy thứ hai là await tuần tự trong vòng lặp: mỗi await chờ xong mới bắt đầu việc kế nên thời gian là tổng chứ không phải max, phải khởi động trước rồi await `Promise.all`/`gather` [C-S27-016]. Bẫy thứ ba là chặn event loop bằng `time.sleep` hoặc tính toán CPU: tài liệu Python cho thấy heartbeat trễ đúng 3 giây, cách sửa là `asyncio.to_thread` [C-S27-017]. Bẫy thứ tư là bỏ await trên `p2` khi đang await `p1`, khiến rejection của `p2` thành unhandled dù caller có catch [C-S27-018]. Điều này cho thấy async/await không biến code thành thread; nó chỉ làm continuation dễ viết hơn, còn kỷ luật về điểm chờ vẫn do lập trình viên giữ.

## Bảng so sánh hoặc ma trận

Bảng: So sánh năm cách biểu diễn công việc bất đồng bộ theo đơn vị lập lịch, nơi lưu trạng thái và chi phí chuyển.

| Tiêu chí | Callback | Promise/.then | Async/await (event loop) | Future/poll (Rust) | Thread |
|---|---|---|---|---|---|
| Đơn vị lập lịch | callback do I/O gọi | microtask | task/coroutine | task do executor poll | thread do OS |
| Trạng thái nằm ở đâu | closure trên heap [C-S27-013] | closure trong chuỗi promise [C-S27-013] | máy trạng thái, lên heap khi suspend [C-S27-006] | struct coroutine: state + local sống [C-S27-007] | ngăn xếp riêng của OS [C-S27-003] |
| Ai quyết định chạy tiếp | I/O completion | event loop | event loop [C-S27-021] | executor [C-S27-023] | bộ lập lịch OS, preemptive [C-S27-021] |
| Chi phí chuyển | thấp nhưng thủ công | trung bình | thấp [C-S27-014] | rất thấp nhờ poll [C-S27-014] | cao do context switch [C-S27-014] |
| Function coloring | có [C-S27-024] | có [C-S27-024] | có [C-S27-024] | có [C-S27-024] | không [C-S27-024] |

Tiêu chí quyết định khi chọn mô hình là ai giữ trạng thái của continuation và ai được phép preempt: nếu cần hàng chục nghìn tác vụ chờ I/O, máy trạng thái nhỏ trên heap thắng thread vì tránh ngăn xếp riêng [C-S27-014]; nếu cần tận dụng nhiều nhân cho tính toán, async một mình không đủ [C-S27-027].

## Điểm nghẽn & rủi ro

Rủi ro thực tế lớn nhất là chặn event loop: một lời gọi blocking giữa hai await làm mọi timer và I/O khác trễ theo, như ví dụ heartbeat trễ 3 giây [C-S27-017]. Rủi ro thứ hai là cancellation: nó chỉ được giao tại await, nên task có thể đang giữ khóa hoặc ở giữa vùng bất biến bị phá khi bị hủy, và stack trace async bị cắt thành nhiều frame nên khó tái dựng nguyên nhân [C-S27-025]. Rủi ro thứ ba là function coloring: một hàm async lây sang toàn bộ caller, buộc hệ sinh thái có hai bản API sync/async [C-S27-024]. Rủi ro thứ tư là bộ nhớ: mỗi task treo giữ toàn bộ local còn sống trong máy trạng thái, nên số task lớn có thể ngốn bộ nhớ dù chúng đang chờ [C-S27-028]. Cuối cùng, các con số định lượng về overhead trong chương này đến từ tài liệu chính thức, chưa có benchmark độc lập được kiểm chứng trong phiên nghiên cứu.

## Điều chỉnh nhận thức

Hiểu biết trước đây thường là async nghĩa là song song và await nghĩa là chuyển thread; cả hai đều sai. Async/await không tạo song song vật lý, nó chỉ xen kẽ các tác vụ trên cùng một luồng [C-S27-027]. Await không chuyển sang thread khác; nó lưu máy trạng thái và trả quyền về event loop, continuation chạy lại khi promise hoàn thành [C-S27-021]. Cũng cần bỏ hình dung continuation là ngăn xếp được giữ nguyên: ngăn xếp giữa hai await bị unwind, chỉ trạng thái cần thiết được lift lên heap [C-S27-030]. Điều còn mở là cách giao cancellation cho task đang giữ bất biến và cách dựng lại stack trace xuyên các frame async [C-S27-025].
