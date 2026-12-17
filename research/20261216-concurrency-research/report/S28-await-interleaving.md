# S28 — Vì sao async vẫn có race: await là điểm interleaving

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra rằng async/await chỉ là cú pháp cho continuation: hàm bị tạm dừng tại await và phần còn lại được đăng ký chạy lại khi promise hoàn thành. Điều đó vẫn thường bị đọc nhầm thành một bảo đảm an toàn: nếu chỉ có một thread chạy JavaScript, hai dòng lệnh đâu thể chạy cùng lúc, nên khó mà có race. Nhánh này bác bỏ suy luận đó bằng cách chỉ ra chính xác cái gì xen kẽ vào giữa hai await, vì sao chuỗi đọc rồi chờ rồi ghi là điểm chết người, và một ví dụ library checkout đã làm mất bất biến mà không cần đến hai thread. Sau nhánh này, người đọc nên trả lời được hai câu: tại sao một event loop đơn luồng vẫn có race condition, và vì sao bất biến chứ không phải biến đơn lẻ mới là đơn vị cần bảo vệ.

## Câu hỏi của nhánh

Khi event loop chỉ chạy một thread, chính xác cái gì có thể xen vào giữa hai nửa của một giao dịch logic, và vì sao xen kẽ kiểu đó đủ sinh race condition mà không cần hai luồng chạy đồng thời? Nhánh này trả lời cho code async nói chung, tức JavaScript, Python asyncio và các runtime có cùng mô hình continuation, chứ không đi sâu vào cách lập lịch riêng của từng runtime.

## Phân tích chi tiết

### Đoạn mã giữa hai await có gì đặc biệt?

Một callback của event loop chạy đến hết hoặc đến suspension point kế tiếp, không có preemption giữa chừng. Vì vậy đoạn mã nằm giữa hai await là một vùng loại trừ tương hỗ tự nhiên: không task nào khác trên cùng loop chen vào được giữa hai dòng của nó. [C-S28-002] [C-S28-035]

Tại await, runtime làm năm việc nối tiếp: gọi hàm, đóng gói phần còn lại thành continuation, trả quyền cho scheduler, chạy việc khác đang sẵn sàng, rồi khi kết quả sẵn sàng thì đưa continuation vào hàng đợi để chạy lại với biến cục bộ đã khôi phục. Biến cục bộ sống qua điểm treo nhờ frame được chuyển lên heap khi hàm async được biên dịch thành state machine. [C-S28-005] [C-S28-007]

Điểm tinh tế là thứ tự resume do hàng đợi chứ không do thứ tự gọi quyết định. Ở Node, microtask là continuation của promise và được drain cạn trước macrotask kế tiếp; ở asyncio, callback chạy khi future mà nó chờ đã sẵn sàng. Nhiều continuation có thể chạy liên tiếp trước khi timer tiếp theo có cơ hội, nên một chuỗi promise tự lập có thể làm timer đói vô hạn. [C-S28-006]

Do đó ranh giới của tính nguyên tử đúng là chỗ await: trong khoảng giữa hai await, code nguyên tử đối với loop; bất kỳ thứ gì trải qua await thì không. Đây là điểm tương đương với context switch của luồng, chỉ khác là nó do code quyết định thay vì bộ lập lịch preemptive của OS. [C-S28-001] [C-S28-028]

### Vì sao đọc rồi chờ rồi ghi là nguy hiểm?

Khi một chuỗi read-modify-write bị await chia cắt, hai flow có thể cùng đọc một giá trị trước khi bên nào ghi, rồi cả hai ghi đè lên nhau. Điều đó xảy ra vì cả hai continuation được xếp lịch trong cùng một khoảng thời gian, trước khi bất kỳ bên nào kịp chạy phần sau await; không cần chúng chạy đồng thời, chỉ cần chúng chồng lấn tại điểm chờ. Ví dụ kinh điển là balance = 100 với hai lời gọi withdraw(30) và withdraw(50): cả hai đọc 100 trước khi ghi, nên kết quả cuối là 50 thay vì 20. [C-S28-008] [chưa xác minh: chưa đủ nguồn độc lập]

Đây không phải lỗi hiếm gặp trên lý thuyết. Cùng dạng đó, năm lời gọi withdraw(30) trên balance 100 trong Python 3.13 đều thành công và để lại -50 trên 100/100 lần chạy; khi bọc asyncio.Lock, đúng ba lần thành công và balance còn 10. [C-S28-009] Con số âm là bằng chứng bất biến số dư không âm đã bị phá bởi interleaving, chứ không bởi hai luồng vật lý. [chưa xác minh: chưa đủ nguồn độc lập]

Dạng tổng quát là check-then-act: điều kiện được kiểm tra, quyền điều khiển bị nhường ở await, rồi hành động dựa trên kết luận đã cũ. Bất biến như remaining bằng allowance trừ số request đã nhận, hay mỗi sách chỉ ở một chỗ, bị phá đúng trong khoảng giữa check và act. Vì tính đúng của chương trình concurrent không được phụ thuộc tai nạn thời điểm, phải liệt kê interleaving có thể có và bảo vệ vùng tới hạn. [C-S28-033] [C-S28-034]

Cần phân biệt với data race. Theo memory model, data race là hai truy cập đồng thời cùng một địa chỉ, ít nhất một là ghi, không được sắp thứ tự bởi happens-before; trong Go, mutex và channel tạo ra quan hệ synchronized-before. [C-S28-027] Một event loop chỉ chạy một callback tại một thời điểm trên heap của nó, nên không có data race ở đó, nhưng race condition logic thì đầy đủ và không được memory model nào cứu. [C-S28-003] [C-S28-018]

Lịch sử giải thích vì sao lỗi này có mặt ở mọi ngôn ngữ: cú pháp await xuất hiện từ F# (2010), được C# và VB chính thức hóa (2012), rồi lan sang Python, TypeScript, Hack, Dart và JavaScript. [C-S28-023] Trong JavaScript, await dùng then() của promise; vì bản chất vẫn là continuation trên future/promise, mô hình race đi kèm cú pháp ở mọi ngôn ngữ có nó. [C-S28-024] Python có một khác biệt riêng: coroutine không tự là task; await một coroutine chạy inline đến khi gặp awaitable chưa sẵn sàng, và chỉ task mới tạo concurrency. [C-S28-025]

### Ví dụ library checkout minh họa mất bất biến ra sao?

MIT 6.031 kể một trace cụ thể, nhưng vì chỉ một nguồn T2 mô tả nên chi tiết này chưa xác minh thêm: Frodo muốn mượn Fellowship và Two Towers; cậu thấy Fellowship còn trong thư viện, đặt giữ chỗ Two Towers rồi chờ. Trong lúc Frodo chờ, Gandalf mượn Fellowship. Khi Two Towers được trả, Frodo resume và hoàn tất mượn cả hai sách, dù Fellowship đã không còn. [C-S28-010]

Một trace khác từ Engineer Atlas cũng chỉ có một nguồn nên chưa xác minh: checkout đọc cart có giá 50, await authorize(50), trong lúc chờ cart bị sửa xuống 40, rồi handler resume và ghi order 40 trong khi thẻ đã bị charge 50. Bất biến giỏ hàng được định giá bằng giỏ hàng được charge bị phá. [C-S28-011]

Races async không chỉ làm mất tiền. Một truy vấn cũ chậm 40 ms có thể ghi đè truy vấn mới nhanh 10 ms, khiến UI hiển thị kết quả của input đã cũ [C-S28-013]; và năm request đồng thời cho cùng một cache key đều thấy miss rồi cùng load, giảm còn một nếu cache promise thay vì value, một mô tả chưa xác minh vì chỉ một nguồn T3 [C-S28-012].

Điều này cho thấy race async là lỗi của giao dịch logic chứ không của từng biến: một chuỗi đọc, quyết định, chờ, ghi phải giữ bất biến như một khối. Trong ví dụ thư viện, cách sửa là giành quyền sở hữu sách ngay khi kiểm tra thay vì chờ ở cuối; trong ví dụ cart, cách sửa là snapshot giỏ hàng trước khi authorize và validate lại sau đó, hoặc claim session trước khi chờ. Hai hướng sửa đối lập nhau: thu nhỏ thứ đi qua await bằng cách giữ vùng tới hạn đồng bộ [C-S28-014], hoặc giữ bất biến xuyên await bằng lock, queue hay conditional write [C-S28-036]. Chọn hướng nào là câu hỏi của bảng dưới đây.

## Bảng so sánh hoặc ma trận

Bảng: Năm cách giữ bất biến khi giao dịch logic trải qua await, so theo cùng bộ tiêu chí

| Tiêu chí | Vùng tới hạn đồng bộ | Async mutex | Claim hoặc queue theo key | Optimistic/conditional write | Transaction ở storage |
|---|---|---|---|---|---|
| Bảo vệ xuyên await | Không, phải bố trí lại code [C-S28-014] | Có [C-S28-015] | Có [C-S28-017] | Có ở mức ghi [C-S28-016] (chưa xác minh) | Có ở mức dữ liệu [C-S28-016] (chưa xác minh) |
| Throughput | Cao [C-S28-014] | Giảm khi key nóng [C-S28-015] | Trung bình, fast-fail [C-S28-017] | Cao khi ít conflict [C-S28-016] (chưa xác minh) | Tùy tải database [C-S28-016] (chưa xác minh) |
| Độ phức tạp | Thấp [C-S28-014] | Trung bình [C-S28-015] | Cao vì lifecycle khóa [C-S28-017] | Trung bình vì retry [C-S28-016] (chưa xác minh) | Trung bình [C-S28-016] (chưa xác minh) |
| Hiệu lực đa process | Không [C-S28-015] | Không [C-S28-015] | Không [C-S28-017] | Có [C-S28-016] (chưa xác minh) | Có [C-S28-016] (chưa xác minh) |
| Rủi ro treo hoặc deadlock | Không | Có nếu lồng khóa [C-S28-015] | Có nếu quên release [C-S28-017] | Không, nhưng có thể retry mãi [C-S28-016] (chưa xác minh) | Không |

Tiêu chí quyết định thường là số process và độ dài vùng tới hạn. Nếu bất biến chỉ sống trong một loop và vùng tới hạn ngắn, giữ nó đồng bộ là rẻ nhất [C-S28-014]. Nếu buộc phải await bên trong, async mutex đúng đắn nhưng tuần tự hóa và có thể deadlock khi lồng khóa [C-S28-015]. Khi trạng thái nằm ở storage dùng chung, conditional write hoặc transaction ở database là lựa chọn bền nhất [C-S28-016], còn claim theo key chỉ nên dùng khi chấp nhận fast-fail và có kỷ luật release [C-S28-017]. [chưa xác minh: chưa đủ nguồn độc lập]

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là dùng sai loại khóa. asyncio primitive không thread-safe, còn threading.Lock đặt trong code async có thể chặn cả event loop; vùng tới hạn trải qua await phải dùng asyncio.Lock, và khóa đó chỉ có nghĩa trong một loop. [C-S28-021]

Rủi ro thứ hai là tưởng mọi await đều là điểm nhường. Trong Python, await một coroutine không tự nhường loop trừ khi nó gặp awaitable chưa sẵn sàng; trong JavaScript, mọi await đều tạo microtask. [C-S28-025] Người review vì thế phải hỏi awaited call có yield point thật hay không, thay vì đếm số chữ await.

Rủi ro thứ ba là khả năng quan sát. Stack trace bị cắt qua await boundary, và cancellation hay shutdown có thể khiến continuation không bao giờ chạy, đây là mô tả chưa xác minh vì chỉ một nguồn T3. [C-S28-031] Công cụ tự động cũng chưa hoàn chỉnh: AegisAsync báo 180/180 labeled risk với 0 false positive trên AsyncBench, nhưng trên 2.500 package version chỉ 50,2% candidate được review xác nhận, cũng chưa xác minh vì một nguồn T3. [C-S28-030]

Rủi ro thứ tư là claim leak. Claim theo key là một lock có lifecycle thủ công: phải release trong finally, nếu handler ném exception hoặc bị hủy mà không release thì key bị treo vĩnh viễn, đúng kiểu deadlock một người tham gia. [C-S28-017]

Rủi ro thứ năm là ranh giới process. Mọi claim trong bộ nhớ chỉ bảo vệ một event loop; khi có hai instance của service, bất biến phải được giữ ở storage hoặc một coordination service, nếu không mỗi instance sẽ tuần tự hóa đúng phần của mình và cùng nhau phá bất biến. [C-S28-016] [chưa xác minh: chưa đủ nguồn độc lập]

## Điều chỉnh nhận thức

Hiểu biết phải sửa là câu single-threaded nên không có race. Single thread chỉ loại data race trên heap của loop [C-S28-018]; nó không loại race condition, và việc các điểm xen kẽ hiện rõ trong source làm chúng dễ bị bỏ qua hơn chứ không dễ tránh hơn [C-S28-026].

Một niềm tin cụ thể khác cũng phải sửa: biểu thức x += await y. Vế trái được đánh giá và ghi nhớ trước khi chờ y, nên nếu task khác cập nhật x trong lúc chờ, bản cập nhật đó bị ghi đè khi resume. [C-S28-019] Tương tự, đọc lại trạng thái sau await không thay thế được snapshot và validate, vì nó chỉ đổi một quyết định cũ thành hai nửa có thể lệch nhau. [C-S28-020] [chưa xác minh: chưa đủ nguồn độc lập]

Câu hỏi còn mở là đâu là biên đúng của một giao dịch logic và làm sao kiểm chứng biên đó. Races vốn pass mọi test viết kiểu một call một lúc [C-S28-029], nên kết luận thực dụng là: đánh dấu mọi await trong vùng tới hạn, và biện minh cho từng thứ sống qua nó thay vì mặc định nó an toàn. Một checklist tối thiểu gồm ba câu hỏi: đoạn code này đọc trạng thái nào trước await và ghi lại sau đó; nếu task khác chạm đúng trạng thái ấy thì bất biến nào vỡ; và cơ chế nào đang giữ bất biến đó, lock, snapshot, conditional write hay may mắn về thời điểm. [chưa xác minh: chưa đủ nguồn độc lập]