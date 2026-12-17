# S37 — Case study: race trong bộ đếm của web server

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S02 đã định nghĩa điều kiện tranh đua là tình huống tính đúng của chương trình phụ thuộc thời điểm các sự kiện, và S35 đã chỉ cách phát hiện tranh chấp dữ liệu bằng ThreadSanitizer. Bộ đếm request là nơi hai ý đó gặp nhau trong dòng code nhỏ nhất của web server: mỗi request đến, một worker tăng một biến chia sẻ. Nếu biến đó là `int` thường và phép tăng là `i++`, con số trên trang status có thể thấp hơn số request thật mà không có exception, không log lỗi, không dấu hiệu nào khác [C-S37-003] [C-S37-004]. Chương này dùng bộ đếm đó làm case study: phân rã `i++`, chỉ ra đúng thứ tự xen kẽ làm mất một đơn vị, rồi so sánh atomic, khóa và các bộ đếm phân mảnh.

## Câu hỏi của nhánh

Vì sao bộ đếm request bị mất số dù chỉ `i++`, và thay `i++` bằng atomic hay khóa thì được gì, mất gì?

## Phân tích chi tiết

### Bộ đếm request là bộ đếm lũy tích chứ không phải đồng hồ trạng thái

Web server công bố nhiều con số cùng lúc: nginx qua `stub_status` cho biết số kết nối đang hoạt động, số kết nối đã chấp nhận và xử lý, tổng số request, cùng số kết nối đang đọc, đang ghi và đang chờ. Trong đó `accepts`, `handled` và `requests` là các bộ đếm lũy tích, còn `Active connections` và các giá trị đọc/ghi/chờ là trạng thái tức thời [C-S37-002]. Prometheus phân biệt đúng hai loại này: counter chỉ tăng hoặc reset về 0 khi khởi động lại, dùng cho số request đã phục vụ; gauge mới là giá trị lên xuống được, dùng cho số request đang chạy đồng thời [C-S37-002]. Cách phân loại này nghe như chi tiết đặt tên nhưng nó quyết định điều gì được phép hỏi: một counter không có nghĩa tại một thời điểm chính xác, chỉ có nghĩa khi so hai lần đọc.

Phạm vi của case study vì thế hẹp hơn chữ web server nghe có vẻ: đó là một bộ đếm trong bộ nhớ của một tiến trình, được nhiều worker cập nhật và được đọc bởi trang quản trị. Nó không phải bộ đếm phân tán giữa nhiều máy, không phải sổ ghi request bền xuống đĩa, và không phải đồng hồ đo độ trễ. Cái chung với mọi trường hợp là trạng thái chia sẻ khả biến: race xảy ra khi tính đúng của kết quả phụ thuộc thứ tự xen kẽ các thao tác trên cùng dữ liệu [C-S37-001]. Vì web server bản chất phải phục vụ nhiều người dùng đồng thời, nó là môi trường tự nhiên của loại lỗi này [C-S37-001].

### Hai worker xen kẽ `i++` theo thứ tự nào làm mất một đơn vị?

`i++` trông như một lệnh nhưng không phải một thao tác. Nó gồm ba bước: đọc giá trị hiện tại, cộng thêm một, ghi giá trị mới trở lại [C-S37-003]. Ba bước đó có thể bị xen kẽ giữa các luồng, và đó là toàn bộ cơ chế gây mất số.

Giả sử bộ đếm đang là 100 và hai worker cùng xử lý một request. Một thứ tự xen kẽ gây lỗi là: W1 đọc 100, W2 đọc 100, W1 cộng được 101, W2 cộng được 101, W1 ghi 101, W2 ghi 101. Sau hai request, bộ đếm là 101 thay vì 102. Ví dụ chuẩn của MIT dùng số dư tài khoản 200: hai máy ATM cùng đọc 200 rồi cùng ghi 201, làm mất một khoản nộp [C-S37-006]. Oracle mô tả cùng dạng với một increment và một decrement trên `c = 0`, cho kết quả -1: kết quả của luồng này bị luồng kia ghi đè [C-S37-006]. Điều này cho thấy lỗi không nằm ở phép cộng mà ở khoảng trống giữa đọc và ghi.

Điều kiện tối thiểu là cả hai worker đọc trước khi ai đó ghi. Nếu W1 ghi xong trước khi W2 đọc, W2 thấy 101 và ghi 102, không mất gì [C-S37-006]. Ngược lại, thêm một worker thứ ba hoặc thêm log giữa hai bước sẽ đổi xác suất xen kẽ: race vì thế là heisenbug, có thể biến mất khi bị quan sát vì debugger làm thời gian thay đổi [C-S37-005]. Đây cũng là lý do test tải bình thường không đủ chứng minh bộ đếm đúng: không thấy mất số chỉ có nghĩa là chưa gặp xen kẽ xấu.

### Atomic RMW loại bỏ xen kẽ ở đâu?

Phép `fetch_add` được định nghĩa là read-modify-write nguyên tử: nó thay giá trị hiện tại bằng tổng của giá trị đó với đối số, và trả về giá trị trước khi cộng, tức là một dạng post-increment nguyên tử [C-S37-007]. Go mô tả `AddInt64` tương đương `*addr += delta` nhưng nguyên tử và trả về giá trị mới; `AtomicLong.incrementAndGet` của Java cũng là phép cộng nguyên tử [C-S37-007]. Điểm mấu chốt là phần cứng bảo đảm ba bước đọc-cộng-ghi không thể bị chen vào bởi một thao tác khác trên cùng vị trí, nên không còn khoảng trống để hai worker cùng đọc một giá trị cũ.

Thứ tự giữa các thao tác atomic cũng được quy định, và mức quy định khác nhau giữa các ngôn ngữ. C++ cho `fetch_add` nhận tham số `memory_order`, kể cả `relaxed` khi chỉ cần tính nguyên tử; Java atomic có ngữ nghĩa volatile; Go quy định mọi thao tác atomic hành xử như tuần tự nhất quán [C-S37-019]. Nói cách khác, cùng một phép cộng nguyên tử nhưng chi phí hàng rào bộ nhớ đi kèm có thể khác: `relaxed` đủ cho một bộ đếm thuần thống kê, còn tuần tự nhất quán là mặc định ở nhiều nơi vì dễ lập luận hơn.

Atomic không miễn phí. Trên nền tảng không có lệnh khóa-free cho kiểu dữ liệu, GCC phát sinh lời gọi thư viện runtime thay vì một lệnh phần cứng duy nhất [C-S37-008]. Và dù có lệnh phần cứng, mọi cập nhật vào cùng một địa chỉ vẫn phải xếp thành một thứ tự, nên nhiều nhân cùng tăng một biến sẽ dội qua lại đúng dòng cache đó [C-S37-011]. Atomic loại bỏ được xen kẽ sai, không loại bỏ được tranh chấp.

### Khi nào khóa lại tốt hơn atomic cho bộ đếm?

Với đúng một bộ đếm, atomic thường là lựa chọn nhẹ hơn. Java tutorial nói thẳng `synchronized` là giải pháp chấp nhận được cho lớp `Counter` đơn giản, nhưng với lớp phức tạp hơn thì có thể muốn tránh tác động liveness của đồng bộ không cần thiết; thay `int` bằng `AtomicInteger` ngăn được xen kẽ mà không cần synchronization [C-S37-009]. Khóa làm luồng thua phải ngủ và đánh thức, trong khi atomic để phần cứng xử lý tuần tự hóa một cách gọn hơn khi vùng tới hạn chỉ là một phép trên một biến.

Khóa thắng khi bất biến trải trên nhiều trường. Nếu bộ đếm phải luôn nhất quán với giới hạn tối đa, số kết nối đang mở hay số byte đã gửi, mỗi lớp atomic chỉ bảo vệ được một biến riêng lẻ, còn một khóa bảo vệ cả nhóm [C-S37-010]. Ví dụ điều kiện kiểu tăng nếu chưa vượt trần: làm bằng compare-and-set thì đúng nhưng phải lặp lại khi thua, còn làm bằng khóa thì đơn giản và dễ chứng minh. Cùng lý do, thao tác kiểm tra rồi hành động vẫn race dù từng bước riêng lẻ nguyên tử; cách sửa là gộp điều kiện và cập nhật vào một thao tác như compare-and-set, hoặc giữ khóa quanh cả hai [C-S37-013].

Khi tranh chấp rất cao, cả khóa lẫn một biến atomic đều thành điểm nghẽn. Bộ đếm phân mảnh giải bài toán bằng nhiều biến cộng dồn: `LongAdder` tăng số biến khi tranh chấp, đổi lại `sum()` không phải ảnh chụp nguyên tử và tốn thêm không gian [C-S37-011]. Nhân Linux dùng cùng ý tưởng với biến per-CPU: phép cộng cục bộ không cần tiền tố khóa vì chỉ CPU hiện tại truy cập vùng của nó, nhưng chỉ tổng của các biến mới có ý nghĩa, và việc cộng gộp khi đọc chính là cái giá [C-S37-018]. Ba mức triển khai vì thế tăng dần khả năng mở rộng: biến thường cộng khóa, atomic một biến, rồi per-CPU hoặc striped [C-S37-018].

### Bộ đếm đã tiến hóa từ synchronized đến striped như thế nào?

Lịch sử Java cho thấy động lực rõ: các lớp atomic vào `java.util.concurrent.atomic` từ Java 5, với `AtomicLong` có từ 1.5, rồi `LongAdder` xuất hiện từ Java 8 để tối ưu bộ đếm thống kê dưới tranh chấp cao [C-S37-016]. Đó không phải tiến hóa vì tính nguyên tử yếu đi, mà vì tính nguyên tử đã đủ rẻ ở mức thấp và trở nên đắt ở mức cao. Web server cũng phản ánh cùng nhu cầu: `mod_status` của Apache hiển thị số request từng worker cùng tổng access, còn `stub_status` của nginx công bố `accepts`, `handled`, `requests` [C-S37-017]. Càng nhiều nhân và càng nhiều request, chi phí cập nhật một biến chung càng lộ.

So sánh theo mô hình bộ nhớ cho thấy cùng một phép cộng có ba hợp đồng khác nhau: C++ để lập trình viên chọn thứ tự, Go cố định tuần tự nhất quán, Java dùng ngữ nghĩa volatile [C-S37-019]. Không có lựa chọn nào miễn phí: thứ tự mạnh dễ lập luận nhưng tốn hàng rào, thứ tự yếu nhanh hơn nhưng đòi hiểu biết. Vì web server đọc bộ đếm không thường xuyên, thường chỉ cần tính nguyên tử chứ không cần thứ tự mạnh giữa request và các biến khác, nhưng đây là quyết định phải dựa vào ngữ nghĩa mong muốn chứ không chỉ benchmark.

Các vấn đề còn mở nằm đúng chỗ giao nhau đó. Một là đọc chính xác tức thời so với throughput: `sum()` của `LongAdder` có thể bỏ sót cập nhật đồng thời, và `reset` chỉ an toàn khi không còn luồng cập nhật [C-S37-020]. Hai là chi phí tổng hợp của per-CPU: đọc phải cộng các vùng, còn ghi chéo CPU có thể đẩy cache line và làm chậm CPU đang cập nhật [C-S37-021]. Với một bộ đếm request, câu hỏi thực tế là con số dùng để làm gì: nếu chỉ để tính tốc độ theo khoảng thì sai số nhất thời không quan trọng; nếu dùng để cắt tải ngay tại ngưỡng thì cần một điểm quyết định chính xác và phải trả giá cho nó.

## Bảng so sánh hoặc ma trận

Bảng: So sánh các cách triển khai bộ đếm request theo khả năng chống mất cập nhật, khả năng mở rộng, độ chính xác khi đọc, chi phí và trường hợp dùng.

| Cách triển khai | Có thể mất cập nhật? | Mở rộng khi nhiều nhân | Đọc tức thời chính xác | Chi phí bộ nhớ | Khi nên dùng |
|---|---|---|---|---|---|
| `int` thường + `i++` | Có, do xen kẽ đọc-ghi [C-S37-003] | Kém vì race, không phải vì tranh chấp | Không đáng tin [C-S37-004] | Một biến | Không dùng cho dữ liệu chia sẻ |
| `volatile int` + `i++` | Vẫn có: volatile không gộp ba bước [C-S37-012] | Kém | Đọc thấy giá trị mới nhưng có thể thiếu | Một biến | Không dùng cho phép đếm |
| Khóa quanh phép cộng | Không, nếu mọi truy cập đi qua khóa [C-S37-009] | Trung bình đến kém khi tranh chấp | Chính xác | Một khóa | Bộ đếm đi cùng bất biến nhiều trường [C-S37-010] |
| `AtomicLong` / `fetch_add` | Không [C-S37-007] | Trung bình: một dòng cache bị tranh chấp [C-S37-011] | Chính xác từng giá trị | Một biến | Bộ đếm đơn, cần số chính xác |
| `LongAdder` | Không [C-S37-011] | Cao: nhiều biến cộng dồn [C-S37-011] | Không: `sum()` không phải snapshot [C-S37-020] | Nhiều biến | Thống kê, metric không cần đọc tức thời |
| Per-CPU / striped | Không, nếu đúng vùng riêng [C-S37-018] | Cao: tránh dội cache line [C-S37-021] | Không: phải cộng gộp [C-S37-018] | Một biến mỗi CPU | Nhân Linux, thống kê quy mô lớn |

Tiêu chí quyết định không phải tốc độ trung bình mà là câu hỏi đọc đòi hỏi gì. Nếu chỉ cần xu hướng theo thời gian, `LongAdder` hoặc per-CPU là lựa chọn hợp lý vì đổi độ chính xác tức thời lấy khả năng mở rộng [C-S37-011] [C-S37-018]. Nếu con số là đầu vào cho một quyết định như chặn request khi vượt trần, cần một phép compare-and-set hoặc khóa để điều kiện và cập nhật là một bước, chấp nhận tranh chấp ở điểm nóng [C-S37-013] [C-S37-010].

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là chẩn đoán nhầm: bộ đếm thiếu số thường bị coi là lỗi mạng hoặc client retry, trong khi nguyên nhân là xen kẽ ghi đè và chỉ lộ khi tải cao [C-S37-004] [C-S37-005]. Rủi ro thứ hai là tối ưu nửa vời: đổi sang volatile vẫn hỏng [C-S37-012], còn trộn truy cập atomic với truy cập thường vẫn là data race [C-S37-014]. Rủi ro thứ ba là tranh chấp và dội cache line: mọi worker cùng cập nhật một ô nhớ, nên càng nhiều nhân càng chậm và có thể tệ hơn cả khóa [C-S37-011] [C-S37-018]. Rủi ro thứ tư là đọc sai bản chất: coi `sum()` của bộ đếm phân mảnh như ảnh chụp nguyên tử, hoặc reset nó trong lúc vẫn có luồng cập nhật [C-S37-020]; truy cập chéo CPU làm hỏng cache line của CPU đang ghi [C-S37-021]. Cuối cùng, trên nền 32-bit, bộ đếm 64-bit kiểu `long` thường có thể bị xé nếu không dùng `AtomicLong` [C-S37-015], và ngay cả GIL của CPython cũng không làm `x += 1` nguyên tử [C-S37-022]. Mọi kết luận về hiệu năng ở đây cần đo lại trên workload thật: các nguồn mô tả cơ chế, không thay thế benchmark.

## Điều chỉnh nhận thức

Hiểu biết ban đầu nên được sửa ở ba điểm. Một, `i++` không phải thao tác đơn: nó là đọc-sửa-ghi, và mọi ngôn ngữ cấp cao đều có dạng này [C-S37-003] [C-S37-022]. Hai, volatile và GIL không phải hàng rào bảo vệ phép đếm: volatile chỉ nguyên tử từng lần đọc/ghi [C-S37-012], GIL chỉ giới hạn một luồng chạy bytecode [C-S37-022]. Ba, atomic không phải đích cuối: nó sửa đúng đắn nhưng còn tranh chấp, nên bộ đếm hiệu năng cao thường đi tiếp đến phân mảnh và chấp nhận đọc gần đúng [C-S37-011] [C-S37-020]. Câu hỏi còn mở là chọn điểm cân bằng nào cho từng mục đích đọc, và đó là quyết định thiết kế chứ không phải chi tiết cài đặt.
