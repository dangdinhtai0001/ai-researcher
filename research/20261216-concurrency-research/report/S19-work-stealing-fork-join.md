# S19 — Work stealing và fork-join

<!-- drp-meta: profile=report kind=deep_dive -->

Bể luồng trả lời câu hỏi «có bao nhiêu luồng»; câu hỏi còn lại là «luồng nào lấy việc nào, từ đâu, và vì sao cách chia việc đó quyết định khả năng mở rộng». Chương này phân tích work stealing như một cơ chế lập lịch, đặt nó trong mô hình fork-join, rồi đối chiếu với các kết quả đo và các triển khai thực tế.

## Câu hỏi của nhánh

Vì sao mỗi thread một deque riêng lại giảm tranh chấp so với một hàng đợi chung, và work stealing bảo đảm được gì về thời gian hoàn thành của một computation fork-join?

## Phân tích chi tiết

### Work stealing và fork-join chính xác là gì?

Work stealing là chiến lược lập lịch phân tán: mỗi worker sở hữu một deque công việc riêng, worker hết việc trở thành kẻ trộm và lấy việc từ deque của worker khác được chọn ngẫu nhiên, thay vì mọi worker rút việc từ một hàng đợi chung [C-S19-001]. Nó gồm deque riêng, hai đầu cho hai nhóm người dùng và chính sách chọn nạn nhân; nó không bao gồm lập lịch preemptive của hệ điều hành hay mô hình dữ liệu song song kiểu SIMD.

Fork-join là mô hình song song chia-để-trị: tác vụ cha tách vấn đề thành các tác vụ con chạy song song, chờ tất cả con hoàn tất rồi ghép kết quả [C-S19-002]. Hai khái niệm trực giao: work stealing là bộ lập lịch, fork-join là mô hình tính toán, và scheduler không bị ràng buộc vào một dạng song song duy nhất [C-S19-003].

Nền tảng định lượng là work-span: computation là một DAG với work T1 và span T∞, và mọi lịch trình mất ít nhất max(T1/P, T∞) [C-S19-039].

### Hàng đợi chung tranh chấp ở đâu khi số worker tăng?

Hàng đợi chung tập trung buộc mọi thao tác lấy và đặt việc đồng bộ trên cùng một cấu trúc dữ liệu. Khi số worker tăng, các lõi tranh nhau cùng một cache line, thao tác bị tuần tự hóa và chi phí chờ tăng [C-S19-008]. Chi phí nằm ở việc giành quyền cập nhật trạng thái chia sẻ, không ở công việc. (chưa xác minh trực tiếp.)

Số liệu minh họa rõ điều này. Trước mô hình GMP, Go dùng hàng đợi toàn cục bảo vệ bằng một khóa; máy chủ Vtocc chỉ đạt 70% CPU trên máy 8 nhân với 14% thời gian ở futex [C-S19-013] (con số này chỉ có nguồn cộng đồng nên chưa xác minh độc lập). Trên scatter-gather hạt mịn, work stealing cũng mất hiệu năng vì tranh chấp run-queue: ở mức chia 10^5, speedup trên 8 CPU chỉ còn hơn 1, trong khi biến thể giảm truy cập queue vẫn trên 4 [C-S19-014].

Work stealing không xóa tranh chấp mà chuyển nó: khi nhiều kẻ trộm cùng nhắm một nạn nhân, các yêu cầu trộm vẫn bị tuần tự hóa ở đầu deque [C-S19-011]. Câu hỏi tiếp theo là deque được thiết kế thế nào để phần lớn thao tác không rơi vào tình huống đó. (chưa xác minh trực tiếp.)

### Deque hai đầu giảm tranh chấp thế nào?

Chủ deque đẩy việc mới xuống đáy và lấy việc ở đáy theo LIFO; kẻ trộm lấy việc ở đỉnh theo FIFO, nên việc bị trộm là việc cũ nhất, thường là cây con lớn nhất [C-S19-004]. Thao tác của chủ ở đáy chỉ có một người ghi nên đường nhanh gần như không tranh chấp; chỉ worker rảnh mới trộm ở đầu kia [C-S19-009]. Hai đầu deque có hai nhóm người dùng khác nhau, và nhóm thường xuyên nhất chỉ có một thành viên. (chưa xác minh trực tiếp.)

Việc chủ và kẻ trộm thao tác ở hai đầu đối diện vừa giảm tranh chấp vừa hợp với chia-để-trị, vì việc cũ ở đỉnh thường còn nhiều việc con để sinh ra [C-S19-010]. Chọn nạn nhân ngẫu nhiên cũng quan trọng: random hóa phân tán các kẻ trộm và là nền tảng của phân tích xác suất về thời gian kỳ vọng [C-S19-007].

Phần còn lại là tranh chấp ở phía trộm: nhiều kẻ trộm cùng nạn nhân bị tuần tự hóa, và Blumofe–Leiserson phân tích bằng mô hình adversary và bóng–thùng [C-S19-011]. Về cài đặt, ABP dùng mảng cố định dễ tràn; Chase–Lev đề xuất deque mảng vòng động, lock-free, bộ nhớ tuyến tính [C-S19-034]. (chưa xác minh trực tiếp.)

### Fork-join bảo đảm điều gì về thứ tự hoàn thành?

Join là điểm đồng bộ: tác vụ không đi qua join khi con chưa xong. Với continuation stealing, khi spawn, chủ chạy thread con và đẩy continuation xuống đáy deque; continuation bị trộm trước nên thứ tự tuần tự được giữ [C-S19-005]. Greedy join cho thread chạm join sau cùng chạy tiếp, stalling join giữ thread khởi tạo fork; greedy cần cho bound Brent Tp ≤ T1/P + T∞ và bound không gian [C-S19-006]. (chưa xác minh trực tiếp.)

Về thời gian, với computation fully strict, work stealing chạy trong thời gian kỳ vọng T1/P + O(T∞) và dùng không gian tối đa S1·P [C-S19-020]. Trong môi trường đa chương trình, phiên bản non-blocking đạt O(T1/PA + T∞·P/PA) kỳ vọng, tối ưu trong một hằng số [C-S19-021]. (chưa xác minh trực tiếp.)

Điều không được bảo đảm: bound là kỳ vọng chứ không worst-case, và không áp dụng cho scheduler Go vì tác vụ Go có thể block, I/O và bị preempt [C-S19-029].

### Một lần trộm việc diễn ra theo trình tự nào?

Bốn quy tắc của thuật toán Blumofe–Leiserson: khi spawn thread con, chủ đặt continuation xuống đáy deque và chạy thread con [C-S19-005]; khi thread stall hoặc chết, chủ lấy ở đáy nếu còn, ngược lại trộm ở đỉnh của processor ngẫu nhiên [C-S19-004]; khi thread được enable, nó được đẩy xuống đáy [C-S19-004]. (chưa xác minh trực tiếp.)

TBB tinh chỉnh cùng bộ quy tắc: ưu tiên task vừa trả về, rồi lấy từ đáy deque của mình, rồi trộm từ đỉnh deque của thread ngẫu nhiên; hiệu ứng là chạy sâu theo chiều sâu tới khi hết việc, rồi mở rộng theo chiều rộng tạm thời khi trộm [C-S19-004]. Kẻ trộm thử lại nạn nhân khác nếu thất bại [C-S19-007].

Điểm join nằm trong trình tự này. Trong Rayon, join(a, b) chạy a trên thread hiện tại và quảng bá b cho thread khác trộm; nếu b đã bị trộm, thread xong a tìm việc khác thay vì chờ [C-S19-040]. Join vì thế không nhất thiết là chặn; nếu stalling join thì thread gốc phải chờ và bound có thể xấu đi [C-S19-006].

### Con số đo được nói gì?

Cilk-5 giảm chi phí spawn xuống 2–6 lần chi phí gọi hàm C nhờ nguyên lý work-first: dồn overhead vào critical path thay vì vào work [C-S19-018]. Chi phí lập lịch vì thế có thể nhỏ tới mức chương trình song song chạy trên một nhân gần như không chậm hơn bản tuần tự.

Trên deque ABP, một lần trộm tốn 15 ns liên lạc khi cùng NUMA node và 141 ns khi khác node; phía nạn nhân bị can thiệp 170 ns (cùng node) và 278 ns (khác node); chính sách NUMA-aware giảm overhead trộm 56% [C-S19-015]. Chi phí trộm không phải hằng số mà phụ thuộc topology: nếu đổi nạn nhân sang cùng node thì liên lạc giảm gần mười lần, nhưng can thiệp vào nạn nhân vẫn là rào cản chính. (chưa xác minh trực tiếp.)

Ở mức hệ thống, PufferFish đạt speedup trung bình nhân 1,5× so với HPT trong HClib và 1,9× so với random work stealing của CilkPlus trên AMD EPYC 32 nhân [C-S19-016]; BWS tăng thông lượng trung bình 12,5% và giảm mất công bằng từ 124% xuống 20% so với Cilk++ [C-S19-017]; LAWS cải thiện tới 54,2% và CLAWS trung bình 40,1% cho chương trình memory-bound [C-S19-036]. Đây là bằng chứng định hướng, không phải so sánh trực tiếp: máy, benchmark và baseline khác nhau. (chưa xác minh trực tiếp.)

### Lịch sử nào dẫn tới thiết kế này?

Ý tưởng work stealing có từ Burton–Sleep 1981 về chạy chương trình hàm trên virtual tree of processors và Multilisp của Halstead 1984 với future [C-S19-030]. Các hệ đầu tiên nhận ra lợi ích về không gian và liên lạc khi mỗi processor làm như thể nó duy nhất, còn processor rảnh thì đi trộm.

Lazy task creation (Mohr–Kranz–Halstead, 1990) tăng độ thô: fork point chỉ được «mở» thành task khi có processor rảnh tới trộm, thay vì tạo task ngay [C-S19-031].

Năm 1994–1999 là bước ngoặt lý thuyết: Blumofe–Leiserson là scheduler work stealing đầu tiên có bảo đảm tốt về thời gian, không gian và liên lạc cho multithreaded computation có phụ thuộc [C-S19-032]. Cilk-5 hiện thực hóa work-first [C-S19-018], Java có framework fork/join của Lea từ năm 2000 và đưa vào java.util.concurrent từ Java SE 7 [C-S19-033], còn Chase–Lev giải quyết tràn deque [C-S19-034]. Gần đây là công nghiệp hóa: Go 1.1 (2013) thay scheduler toàn cục bằng GMP với hàng đợi cục bộ mỗi P [C-S19-035], và các runtime Rust như Tokio, Rayon cũng dùng work stealing [C-S19-026].

### Các triển khai khác nhau ở đâu?

Khác biệt lớn nhất là chính sách ở điểm join và phía bị trộm. Cilk dùng continuation stealing với greedy join; TBB và OpenMP (tied task) dùng child stealing với stalling join; lựa chọn này ảnh hưởng không gian tiệm cận và ngữ nghĩa thread-local [C-S19-024]. Về deque, ForkJoinPool cho mỗi worker một deque cục bộ với chủ lấy LIFO, kẻ trộm lấy FIFO, và asyncMode đảo sang FIFO cho tác vụ không join [C-S19-025].

Go dùng hàng đợi vòng cục bộ dung lượng 256, kẻ trộm lấy một nửa số goroutine, duyệt các P theo hoán vị giả ngẫu nhiên bước nguyên tố cùng nhau để tránh dồn tụ [C-S19-019]. Tokio multi-thread và Rayon đều dùng work stealing; Tokio còn có LIFO slot cho tác vụ vừa được đánh thức, có thể tắt bằng disable_lifo_slot, để tối ưu message-passing [C-S19-026].

### Đánh đổi và sai lầm nào đáng chú ý?

Work stealing migrate ít hơn work sharing khi mọi processor bận, nên giảm liên lạc; đổi lại nó phụ thuộc worker rảnh chủ động đi trộm và có thể mất cân bằng tạm thời khi tải lệch [C-S19-012]. Khi lệch, kẻ trộm trả chi phí liên lạc, cache miss và can thiệp vào nạn nhân [C-S19-022]. (chưa xác minh trực tiếp.)

Nó cũng làm mất công bằng FIFO: .NET ThreadPool đặt công việc nội bộ vào hàng đợi cục bộ LIFO và công việc ngoài vào hàng đợi toàn cục, còn cờ PreferFairness đẩy tác vụ ra hàng đợi toàn cục để giữ công bằng [C-S19-023].

Sai lầm phổ biến nhất là chặn thread trong pool: chờ tác vụ con, I/O đồng bộ hay .Result làm cạn thread khả dụng, và vì pool tăng thread rất chậm khi đói, thông lượng sụp trong lúc chờ; executor kiểu cũ còn đặt tác vụ chờ con vào trạng thái chờ và lãng phí cơ hội chạy việc khác [C-S19-027]. Sai lầm thứ hai là join sai thứ tự: nên join trong cùng trước, vì a.fork(); b.fork(); b.join(); a.join() thường hiệu quả hơn đáng kể so với join a trước b [C-S19-028]. Sai lầm thứ ba là áp bound lý thuyết cho scheduler không thỏa giả định, như Go [C-S19-029].

### Vấn đề nào còn mở?

Trên hệ NUMA, trộm việc ngẫu nhiên kém scale cho ứng dụng memory-bound do cache miss và độ trễ bộ nhớ xa; địa phương hóa cải thiện đáng kể: LAWS tới 54,2%, CLAWS trung bình 40,1%, PufferFish 1,5–1,9× [C-S19-036]. Địa phương hóa đủ mà vẫn cân bằng, và không can thiệp quá nhiều vào nạn nhân, vẫn là câu hỏi mở. (chưa xác minh trực tiếp.)

Khoảng cách lý thuyết–thực tiễn cũng còn mở: bound sạch chỉ đúng cho fully strict, còn bound chặt cho scheduler đa dụng với tác vụ block, I/O và preempt vẫn chưa có [C-S19-037]. Deque Chase–Lev trên mô hình bộ nhớ yếu (ARM/POWER) cần chứng minh tinh chỉnh và rào bộ nhớ cẩn thận; tối ưu thủ công cho các mô hình này vẫn là chủ đề nghiên cứu [C-S19-038].

## Bảng so sánh hoặc ma trận

Bảng: So sánh work stealing, hàng đợi chung và work sharing theo sáu tiêu chí.

| Tiêu chí | Work stealing (deque/worker) | Hàng đợi chung | Work sharing |
|---|---|---|---|
| Nơi tranh chấp | đầu deque khi nhiều kẻ trộm cùng nạn nhân | mọi thao tác trên một cấu trúc | hàng đợi đích khi migrate |
| Cục bộ cache | cao: chủ chạy LIFO ở đáy [C-S19-004] | thấp: mọi worker chạm cùng dữ liệu | trung bình: việc bị đẩy đi |
| Cân bằng tải | tốt khi worker rảnh đi trộm [C-S19-001] | tốt nhưng bị tuần tự hóa | tốt nhưng migrate liên tục |
| Công bằng FIFO | kém: mặc định LIFO cục bộ [C-S19-023] | cao | cao |
| Chi phí khi tải đều | gần như không trộm | cao vì mọi thao tác đều đồng bộ | cao vì luôn migrate |
| Bound lý thuyết | T1/P + O(T∞) cho fully strict | không có bound tương đương | O(T1/PA + T∞P/PA) đa chương trình [C-S19-021] |

Tiêu chí quyết định là tranh chấp và độ cục bộ khi tác vụ mịn; khi tác vụ thô, hàng đợi chung có thể đủ tốt vì chi phí đồng bộ nhỏ so với công việc [C-S19-014]. Khi có việc đến từ ngoài pool, công bằng lại là tiêu chí chính [C-S19-023].

## Điểm nghẽn & rủi ro

Rủi ro chính là diễn giải quá mức các con số: mọi kết quả đo đến từ một máy, một benchmark và một baseline cụ thể, nên không thể cộng gộp thành luật chung [C-S19-016] [C-S19-017]. Trên NUMA, chi phí trộm và can thiệp nạn nhân tăng mạnh khi khác node, nên scheduler tốt trên máy một socket có thể tệ trên máy nhiều socket [C-S19-015]. Deque lock-free còn kéo theo rủi ro bộ nhớ: thu hồi bộ nhớ, ABA và tính đúng đắn trên mô hình bộ nhớ yếu đều chưa được giải quyết trọn vẹn [C-S19-038]. Trong ứng dụng thực, chặn thread trong pool là rủi ro vận hành lớn hơn mọi bound lý thuyết [C-S19-027], còn mất công bằng có thể làm đói công việc từ ngoài [C-S19-023]. Cuối cùng, con số cụ thể của Go trước GMP chỉ có nguồn cộng đồng nên chưa xác minh [C-S19-013].

## Điều chỉnh nhận thức

Trước chương này, dễ nghĩ work stealing là «hàng đợi không khóa nên không tranh chấp». Sau chương, tranh chấp không biến mất mà bị dồn sang đầu trộm và sang trường hợp mất cân bằng [C-S19-011] [C-S19-022]; deque riêng giảm tranh chấp vì chủ và kẻ trộm dùng hai đầu khác nhau, chứ không phải vì không có đồng bộ [C-S19-010]. Bảo đảm thời gian đẹp nhất chỉ đúng trong mô hình fully strict [C-S19-020], và trên NUMA thì kết luận về hiệu năng có thể đảo ngược [C-S19-036]. Câu hỏi còn mở: trên workload của mình, lợi ích đến từ deque hay từ chính sách trộm, và đo bằng cách nào để tách hai yếu tố đó? (chưa xác minh trực tiếp.)
