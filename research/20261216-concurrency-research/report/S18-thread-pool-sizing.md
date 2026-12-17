# S18 — Kích thước thread pool: CPU-bound, I/O-bound và Little's law

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã dựng kiến trúc của **thread pool** (bể luồng): worker thread nhận việc từ hàng đợi, tách chi phí tạo thread khỏi chi phí xử lý tác vụ. Kích thước pool không chỉ là một con số thread: nó gồm kích thước core và max, chiến lược hàng đợi và thời gian giữ thread [C-S18-001]. Nhưng kiến trúc đúng vẫn chưa trả lời câu hỏi vận hành quan trọng nhất: đặt bao nhiêu worker? Quá ít thì CPU ngồi không trong khi việc xếp hàng; quá nhiều thì thread tranh nhau CPU, bộ nhớ và khóa. Chương này lập luận rằng không có một con số đúng phổ quát: với workload CPU-bound, kích thước hữu ích bị chặn bởi số nhân và định luật Amdahl; với workload I/O-bound, nó suy ra được từ Little's law theo thời gian chờ và thời gian phục vụ đo được; và trong cả hai trường hợp, công thức chỉ là điểm khởi đầu để đo lại.

## Câu hỏi của nhánh

Có công thức nào cho kích thước pool đúng không? Cụ thể hơn: công thức nào áp cho workload CPU-bound và I/O-bound, các tham số nào phải đo, và vì sao kết quả tính ra chỉ nên được xem là điểm khởi đầu? Câu hỏi này quan trọng vì mọi mặc định của thư viện đều là một câu trả lời ngầm cho nó, và người vận hành cần biết mặc định đó mã hóa giả định gì trước khi tin dùng [C-S18-005].

## Phân tích chi tiết

### Với workload CPU-bound, pool lớn hơn số nhân có lợi gì?

Đầu tiên phải định nghĩa đúng loại workload. Một tác vụ là CPU-bound khi thời gian nó rời CPU gần bằng không so với thời gian nó tính toán; nói cách khác tỷ lệ chờ trên tính toán W/C xấp xỉ 0. Với những tác vụ như vậy, định luật Amdahl cho biết nếu phần tuần tự không thể song song chiếm tỷ lệ f thời gian, speedup tối đa chỉ là 1/f bất kể thêm bao nhiêu đơn vị song song [C-S18-003]. Đây không phải một lời khuyên tinh chỉnh mà là một chặn trên toán học: khi f = 0,1, có thêm bao nhiêu thread đi nữa cũng không vượt quá 10 lần nhanh hơn. Điều này cho thấy câu hỏi đúng không phải là pool lớn hơn số nhân bao nhiêu, mà là phần tuần tự của tác vụ nhỏ đến mức nào.

Bằng chứng từ runtime củng cố kết luận đó. Go mô tả GOMAXPROCS như giới hạn số thread hệ điều hành được chạy code Go đồng thời, và nêu rõ không có giới hạn cho số thread bị block trong syscall vì chúng không tính vào GOMAXPROCS [C-S18-018]. Nói cách khác, runtime chỉ cho tối đa xấp xỉ số nhân tác vụ tính toán chạy thật sự cùng lúc; phần thread vượt quá chỉ chờ trong hàng đợi lập lịch. Mỗi thread dư còn tốn bộ nhớ stack và làm tăng chi phí chuyển ngữ cảnh, nên pool quá lớn có thể làm giảm throughput chứ không tăng [C-S18-010]. Lợi ích duy nhất còn lại là che các khoảng ngắn mà một thread rời CPU vì page fault, syscall hay GC: khi đó một thread runnable dự phòng giữ nhân không bị nghỉ [C-S18-004]. Đây là lý do quy ước phổ biến là số nhân cộng một, nhưng phần cộng thêm là để che stall ngắn, không phải để tăng tính song song.

Một phản chứng làm rõ ranh giới: giả sử tác vụ được gọi là CPU-bound nhưng thực tế dành 20% thời gian chờ bộ nhớ hoặc GC. Khi đó W/C lớn hơn 0 và công thức ở phần sau sẽ cho số thread lớn hơn số nhân [C-S18-005]. Ngược lại, nếu đo được W/C gần 0 thì pool bằng số nhân là đủ; tham chiếu thực tế: Python đặt trần 32 worker cho phần CPU-bound của ThreadPoolExecutor vì lý do tương tự [C-S18-015]. Điều này cho thấy việc phân loại phải dựa trên tỷ lệ chờ đo được, không dựa trên tên gọi của tác vụ, và dẫn sang câu hỏi tiếp theo: khi thời gian chờ là đáng kể thì kích thước pool liên hệ với độ trễ thế nào?

### Với workload I/O-bound, độ trễ phục vụ và độ trễ chờ quan hệ ra sao?

Câu trả lời bắt đầu từ Little's law (định luật Little): số việc trung bình trong một hệ ổn định bằng tốc độ đến nhân thời gian trung bình mỗi việc nằm trong hệ, L = λW [C-S18-006]. Ở đây W là thời gian nằm trong hệ, không chỉ thời gian phục vụ: nó gồm cả chờ trong hàng đợi lẫn thời gian được phục vụ [C-S18-008]. Hệ quả trực tiếp cho một pool có L worker: throughput tối đa là L/W, và nếu muốn đạt λ request mỗi giây với độ trễ W thì cần ít nhất L = λW worker đồng thời [C-S18-007]. Đây là một đẳng thức bắt buộc với mọi hệ ổn định, không phải một ước lượng kinh nghiệm; nó nói rằng kích thước pool, throughput và độ trễ không thể được chọn độc lập.

Với tác vụ I/O-bound, thread bị block trên I/O không dùng CPU, nên số thread chạy được có thể vượt số nhân mà vẫn giữ CPU bận [C-S18-004]. Hình thức hóa phổ biến là công thức Goetz: N = N_cpu × U_cpu × (1 + W/C), trong đó U_cpu là mức sử dụng CPU mục tiêu và W/C là tỷ lệ thời gian chờ trên thời gian tính toán [C-S18-005]. Một ví dụ có số liệu: trên máy hai nhân, nếu mỗi tác vụ chờ I/O 50 ms và xử lý 5 ms thì W/C = 10 và pool xấp xỉ 2 × (1 + 10) = 22 thread; với độ trễ trung bình 55 ms, Little's law cho throughput khoảng 22 / 0,055 ≈ 400 request mỗi giây [C-S18-009]. Điều này cho thấy cùng một phần cứng có thể phục vụ rất khác nhau tùy W/C: nếu I/O chậm gấp đôi, pool cần lớn hơn để giữ cùng throughput.

Tuy nhiên, đẳng thức trên chỉ đúng khi hệ ổn định. Khi tốc độ đến vượt năng lực phục vụ, hàng đợi tăng không giới hạn và W tăng theo thời gian, nên phép nhân L = λW với W cũ không còn mô tả đúng [C-S18-008]. Hơn nữa L không thể lớn tùy ý: thread đang chờ I/O vẫn giữ bộ nhớ và có thể đang giữ connection cơ sở dữ liệu hoặc khóa, nên pool lớn hơn số connection hạ nguồn không tạo thêm capacity [C-S18-019]. Cùng lý do, khi I/O nhanh hơn nhờ SSD hoặc cache, thời gian block giảm và số thread cần lại ít đi chứ không phải nhiều lên [C-S18-019]. Vậy công thức đã cho một con số, nhưng câu hỏi còn lại là vì sao không nên tin nó ngay.

### Vì sao công thức chỉ là điểm khởi đầu cần đo lại?

Ba lý do khiến con số tính được không phải con số cuối. Thứ nhất, W/C không phải hằng số của tác vụ: nó phụ thuộc tải, tỷ lệ cache hit và độ trễ hạ nguồn, mà công thức lại dùng giá trị trung bình nên không bắt được burst hay đuôi trễ; các tác giả thực hành đều nhấn mạnh phải load test với nhiều kích thước pool và xem công thức là điểm khởi đầu vì kích thước phụ thuộc deployment cụ thể [C-S18-017]. Thứ hai, N_cpu có thể sai: trong container, process có thể thấy số CPU của host thay vì CPU quota của container, nên phải dùng quota thực tế; Go runtime cũng nêu rõ nó xét cgroup CPU quota khi chọn GOMAXPROCS [C-S18-021]. Thứ ba, có phản hồi giữa các đại lượng: tăng L làm tăng tranh chấp, do đó W tăng và throughput có thể giảm trước khi đạt lý thuyết L/W [C-S18-010].

Lịch sử thiết kế giải thích vì sao khó có một con số chung. Thread pool xuất hiện để tách chi phí tạo và hủy thread khỏi chi phí xử lý tác vụ [C-S18-014]. Nhưng các nền tảng lại chọn mặc định rất khác nhau vì chúng giả định workload khác nhau: Python đặt ThreadPoolExecutor mặc định min(32, cpu+4), Tomcat đặt 200 thread với hàng đợi gần như vô hạn, libuv giữ pool nhỏ cho công việc blocking, còn Go giới hạn GOMAXPROCS cho code Go nhưng để thread bị block trong syscall tự do [C-S18-015]. Mỗi mặc định là một câu trả lời cho một loại tải điển hình, không phải chân lý chung; chúng còn có thể đổi theo phiên bản, nên mọi kết luận phụ thuộc phiên bản cần ghi mốc thời gian.

Do đó quy trình hợp lý là: chọn công thức làm điểm khởi điểm, đo dưới tải thật, rồi chọn kích thước nhỏ nhất đạt throughput mục tiêu. Vì pool lớn hơn mức cần không tăng throughput mà còn tăng tranh chấp [C-S18-010], và vì mọi phép đo trung bình che giấu đuôi trễ [C-S18-017], nên tiêu chí quyết định không phải throughput trung bình mà là throughput đạt được cùng độ trễ đuôi chấp nhận được trên đúng hệ sẽ triển khai.

## Bảng so sánh hoặc ma trận

Bảng: So sánh ba cấu hình workload theo cùng bộ tiêu chí.

| Tiêu chí | CPU-bound | I/O-bound | Hỗn hợp / tác vụ phụ thuộc nhau |
|---|---|---|---|
| Kích thước khởi điểm | Xấp xỉ số nhân [C-S18-003] | N_cpu × U_cpu × (1 + W/C) [C-S18-005] | Tách pool theo từng lớp workload [C-S18-012] |
| Giới hạn thật | Amdahl: 1/f [C-S18-003] | Connection, khóa, dịch vụ hạ nguồn [C-S18-019] | Deadlock khi tác vụ chờ tác vụ trong cùng pool [C-S18-013] |
| Rủi ro chính | Oversubscription, chuyển ngữ cảnh [C-S18-010] | Hàng đợi bùng nổ khi λ vượt L/W [C-S18-008] | Đói luồng vì tác vụ blocking chiếm hết worker [C-S18-012] |
| Mặc định tham khảo | Python tối đa 32 worker [C-S18-015] | Tomcat 200 thread [C-S18-002] | libuv giữ pool nhỏ [C-S18-015] |

Tiêu chí quyết định trong bảng là loại giới hạn nào đứng đầu: nếu tác vụ gần như không chờ thì số nhân và phần tuần tự là trần; nếu tác vụ chờ nhiều thì tài nguyên hạ nguồn và hàng đợi là trần. Khi hai loại tác vụ cùng tồn tại trong một pool, cả hai trần chồng lên nhau và rủi ro deadlock xuất hiện thêm, nên tách pool là cách làm sạch bài toán.

## Điểm nghẽn & rủi ro

Các rủi ro chính đều nằm ở giả định chưa được kiểm chứng tại chỗ triển khai. Thứ nhất, W/C dùng để tính thường được lấy từ máy khác hoặc từ giai đoạn khác của tải; nó phụ thuộc deployment và che giấu đuôi trễ, nên con số tính ra có thể lạc hậu ngay khi hạ nguồn chậm đi [C-S18-017]. Thứ hai, số nhân nhìn thấy trong container có thể không phản ánh CPU quota, làm mọi phép chia cho N_cpu sai theo cả hai hướng [C-S18-021]. Thứ ba, nếu tác vụ trong pool chờ lẫn nhau, tăng pool chỉ làm deadlock hiếm hơn chứ không mất, vì điều kiện chu trình chờ vẫn còn [C-S18-013]. Thứ tư, pool không bao giờ vượt được tài nguyên hạ nguồn: một pool 200 thread trước connection pool 10 không tạo thêm 190 khả năng phục vụ, chỉ tạo thêm 190 thread bị block [C-S18-019]. Cuối cùng, vì mặc định thay đổi theo phiên bản nền tảng, mọi kết luận dựa trên mặc định phải được ghi mốc thời gian và kiểm lại khi nâng cấp [C-S18-015].

## Điều chỉnh nhận thức

Hiểu biết trước nhánh này là pool lớn hơn thì nhanh hơn. Bằng chứng cho thấy điều đó chỉ đúng trong vùng I/O-bound còn dư thời gian chờ: với CPU-bound thuần, pool lớn hơn số nhân không tăng thông lượng mà còn thêm chi phí [C-S18-018]; với I/O-bound, lợi ích tăng theo W/C nhưng dừng khi thread hết bị block [C-S18-004]; và vượt qua điểm đó, tranh chấp làm hại [C-S18-010]. Điều còn mở là cách đo W/C theo thời gian thực và tự điều chỉnh pool theo tải, ảnh hưởng của đuôi trễ mà Little's law trung bình không thấy [C-S18-017], và việc virtual thread hoặc mô hình async thay đổi hoàn toàn bài toán đo — Tomcat đã có executor virtual-thread một thread mỗi task [C-S18-016].
