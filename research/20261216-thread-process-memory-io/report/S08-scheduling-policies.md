# S08 — Chính sách lập lịch cổ điển: FCFS, SJF, RR, priority

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã dựng bộ thước đo turnaround, response và fairness; chương này đặt bốn chính sách cổ điển lên cùng bộ thước đo đó. Trình tự đi từ chính sách cần ít thông tin nhất đến chính sách cần nhiều thông tin nhất, rồi mở rộng sang cách các hệ điều hành thật ghép chúng thành nhiều tầng.

## Câu hỏi của nhánh

Nếu chỉ được chọn một trong bốn chính sách FCFS, SJF, round robin hay priority cho một workload cụ thể, dấu hiệu nào trên workload quyết định lựa chọn, và chỉ số nào chắc chắn sẽ xấu đi?

## Phân tích chi tiết

Bốn chính sách dưới đây không phải bốn lựa chọn ngang nhau: chúng khác nhau ở lượng thông tin phải biết trước về job [C-S08-001] [C-S08-006], nên câu hỏi so sánh luôn kèm câu hỏi về thông tin. Phần này phân tích từng chính sách theo cùng một khuôn: định nghĩa, workload hợp, số liệu minh họa và cái giá.

### FCFS đơn giản nhất nhưng trả giá bằng convoy effect khi workload trộn

FCFS (First-Come, First-Served), còn gọi FIFO, là chính sách không preemptive: job đến trước chạy trước và giữ CPU đến khi kết thúc hoặc tự nguyện nhường, chẳng hạn khi chờ I/O [C-S08-001]. Vì không có quyết định nào ngoài thứ tự đến, FCFS hợp với workload đồng nhất và đơn giản; cái giá chỉ lộ ra khi job ngắn buộc phải xếp sau job dài [C-S08-005].

Số liệu cho thấy mức phạt lớn thế nào. Với Gantt P1=24, P2=3, P3=3 theo thứ tự đến P1, P2, P3, thời gian chờ trung bình là 17 s [C-S08-011]. Con số 17 s đó là trung bình của ba thời gian chờ 0 s, 24 s và 27 s: chỉ một job dài đứng đầu hàng đợi đã đủ làm hỏng trung bình của cả ba job. Với A=100 s, B=C=10 s, FIFO cho turnaround trung bình 110 s trong khi SJF chỉ 50 s [C-S08-009]. Điều này cho thấy độ trễ trung bình của FCFS bị chi phối bởi job dài đứng trước chứ không bởi job ngắn: đổi thứ tự đến là đổi hoàn toàn kết quả.

Cạm bẫy: dùng FCFS cho workload trộn job ngắn và job dài gây convoy effect và kéo turnaround trung bình lên rất cao [C-S08-020]. Nếu thứ tự đến đã quyết định tất cả, câu hỏi tiếp theo là: nếu hệ biết trước độ dài job thì sao?

### SJF tối ưu turnaround trên giấy nhưng cần biết trước độ dài job

SJF (Shortest Job First) luôn chọn job có thời gian chạy ngắn nhất tiếp theo; nó chính là priority scheduling với priority tỉ lệ nghịch với độ dài job, và biến thể preemptive của nó là STCF/SRTF [C-S08-002]. Vì luôn phục vụ job ngắn trước, SJF tối ưu turnaround trung bình khi mọi job đến cùng lúc, và STCF/SRTF tối ưu khi cho phép preemption [C-S08-006].

Con số 50 s so với 110 s ở trên chính là biên lợi ích lý thuyết của SJF trên workload đồng loạt đến [C-S08-009]. Nhưng lợi ích đó có điều kiện: thuật toán giả định biết chính xác thời gian chạy của từng job.

Cái giá nằm đúng ở giả định đó: hệ điều hành phải biết trước độ dài job, nên thực tế phải ước lượng bằng trung bình mũ có trọng số của các CPU burst trước [C-S08-006]. Chất lượng của SJF xấp xỉ vì thế phụ thuộc trực tiếp vào chất lượng dự đoán: một ước lượng lệch làm job dài bị xếp nhầm thành ngắn và đẩy các job còn lại chờ lâu hơn. Dự đoán burst kế tiếp vẫn là vấn đề khó chưa đóng [C-S08-031], và đó là lý do các hệ thật dùng nhiều tầng phản hồi thay vì SJF thuần (xem chương S09). Điều rút ra: SJF là chuẩn so sánh lý tưởng để đo chính sách khác kém bao xa, không phải chính sách triển khai trực tiếp.

### Round robin mua response time bằng turnaround và overhead chuyển ngữ cảnh

Round robin là FCFS cộng preemption theo time quantum: mỗi job chạy tối đa một quantum rồi về cuối ready queue, nhờ đó n job chia đều CPU và không job nào chờ quá (n−1)q [C-S08-003]. Vì vậy RR hợp với workload tương tác cần response time thấp [C-S08-007].

Số liệu: với 3 job cùng chạy 5 s và quantum 1 s, RR cho response trung bình 1 s so với 5 s của SJF, nhưng turnaround trung bình của RR là 14 s [C-S08-010]. Với n=3 và q=1 s, bound chờ (n−1)q giải thích vì sao response lại đều như vậy: không job nào phải chờ quá 2 s trước lần chạy đầu tiên, trong khi SJF cho response trung bình tới 5 s. Ví dụ chi tiết hơn với quantum 20 ms và P1=53, P2=8, P3=68, P4=24 cho thời gian chờ trung bình 66¼ ms [C-S08-012]. Trên Linux, quantum của SCHED_RR mặc định là 100 ms và chỉnh được từ Linux 3.9 [C-S08-015]. Điều này cho thấy RR thắng ở chỉ số response nhưng thua ở turnaround đúng trên cùng workload.

Quantum là tham số quyết định tất cả: quantum quá nhỏ làm context switch chiếm phần lớn CPU, quá lớn thì RR suy biến thành FCFS [C-S08-017]. Cạm bẫy: chọn quantum quá nhỏ hoặc quá lớn đều làm mất tác dụng của RR [C-S08-022]. Nói cách khác, RR không thể tối ưu đồng thời turnaround và response [C-S08-016]; câu hỏi còn lại là khi job khác nhau về tầm quan trọng thì sao.

### Priority lập lịch theo tầm quan trọng nhưng có thể bỏ đói job thấp

Priority scheduling chạy job có độ ưu tiên cao nhất; job cùng priority xử lý theo FCFS hoặc RR [C-S08-004]. Thang ưu tiên khác nhau giữa các hệ: Linux dùng 1–99 cho real-time và 0 cho normal, Windows dùng 32 mức 0–31 [C-S08-004]. Chính sách này hợp khi job khác nhau thật sự về tầm quan trọng, ví dụ real-time so với normal hoặc foreground so với background [C-S08-008].

Cái giá là fairness: job priority thấp có thể không bao giờ chạy khi job priority cao luôn sẵn sàng [C-S08-008]. Hai cách giảm nhẹ là aging hoặc chia phần trăm CPU cho từng queue, nhưng cả hai đều là đánh đổi giữa fairness và mức quan trọng [C-S08-018]. Cạm bẫy: tin rằng strict priority là công bằng, trong khi aging quá nhanh lại phá tác dụng của priority [C-S08-023].

Nguy hiểm hơn starvation là đảo ngược ưu tiên (priority inversion, xem chương S12): thread ưu tiên thấp giữ lock mà thread ưu tiên cao cần, còn thread ưu tiên trung bình chiếm CPU khiến thread thấp không chạy được để nhả lock [C-S08-013]. Diễn biến cụ thể: thread thấp giữ lock; thread cao cần lock nên bị chặn; thread trung bình không cần lock nên vẫn được chạy; vòng lặp chỉ phá được khi thread thấp được cấp CPU để nhả lock. Vụ Mars Pathfinder (1997) là ví dụ thật: hệ bị reset bởi watchdog và được sửa bằng priority inheritance nạp từ xa (chưa xác minh: mới dựa trên một nguồn T3) [C-S08-014]. Cạm bẫy: bỏ qua đảo ngược ưu tiên khi dùng lock trong hệ priority, hậu quả có thể là deadlock hoặc reset hệ thống [C-S08-021].

### Các hệ điều hành thật ghép các chính sách thành nhiều tầng

Không hệ thật nào dùng đúng một chính sách. Linux xếp class theo thứ hạng: deadline cao nhất, rồi real-time FIFO/RR (1–99), rồi OTHER/BATCH/IDLE (0) do CFS/EEVDF xử lý [C-S08-027]. Lịch sử Linux đi từ scheduler O(1) sang CFS từ 2.6.23 (2007), rồi EEVDF thay CFS cho SCHED_OTHER từ kernel 6.6 [C-S08-026]. Windows dùng 32 mức priority tạo từ priority class của process và priority level của thread, round robin trong cùng mức, và preempt ngay khi thread ưu tiên cao hơn sẵn sàng [C-S08-028]. FreeBSD dùng ULE với per-CPU run queue, heuristic tương tác và quantum cấu hình được [C-S08-029].

Các ý tưởng này không mới: lập lịch có gốc từ quản lý vận hành, hệ batch đầu tiên dùng scheduler non-preemptive, còn SJF được chuyển từ operations research sang hệ điều hành [C-S08-024]. Round robin được Kleinrock phân tích cho bộ xử lý chia sẻ thời gian năm 1964, và MLFQ xuất hiện trong CTSS [C-S08-025]. Như vậy các chính sách cổ điển đóng vai nguyên liệu, còn scheduler hiện đại là sự kết hợp có trọng số giữa chúng.

Việc chọn tổ hợp phụ thuộc mục tiêu: hệ batch ưu tiên throughput và turnaround, hệ tương tác ưu tiên response time, hệ real-time ưu tiên predictability [C-S08-019]. Nhưng vấn đề vẫn mở: cách quản lý lag cho sleeping tasks trong EEVDF còn tranh luận [C-S08-030], cân bằng latency với fairness trên CPU không đồng nhất (hybrid P-core/E-core) vẫn đang thảo luận [C-S08-032], và dự đoán CPU burst cùng các tham số MLFQ/aging/quantum vẫn là heuristic ad hoc [C-S08-031].

## Cơ chế chi tiết

FCFS chỉ hợp workload đồng nhất; khi trộn job dài với job ngắn, nó gây convoy effect vì job ngắn bị kẹt sau job dài [C-S08-005]. SJF sửa đúng điểm đó: nó tối ưu turnaround trung bình, nhưng thất bại khi hệ không biết trước độ dài job, nên phải ước lượng bằng trung bình mũ của các burst trước [C-S08-006]. Round robin cân bằng response time với chi phí chuyển ngữ cảnh bằng cách chọn quantum: quantum nhỏ nghiêng về response, quantum lớn suy biến thành FCFS [C-S08-017] [C-S08-003].

## Bảng so sánh hoặc ma trận

Bảng: So sánh bốn chính sách cổ điển theo mục tiêu mạnh nhất, cái giá chính, workload phù hợp và tham số quyết định.

| Tiêu chí | FCFS | SJF | Round robin | Priority |
|---|---|---|---|---|
| Mục tiêu mạnh nhất | đơn giản, không cần thông tin trước [C-S08-001] | turnaround trung bình tối ưu khi biết độ dài [C-S08-006] | response time thấp [C-S08-007] | đáp ứng theo tầm quan trọng [C-S08-008] |
| Cái giá chính | convoy effect [C-S08-005] | cần dự đoán độ dài job [C-S08-006] | turnaround tệ, overhead switch [C-S08-007] | starvation job thấp [C-S08-008] |
| Workload phù hợp | đồng nhất [C-S08-005] | batch, job đến cùng lúc [C-S08-006] | tương tác [C-S08-007] | real-time, foreground/background [C-S08-008] |
| Tham số quyết định | thứ tự đến [C-S08-001] | dự đoán burst [C-S08-006] | quantum [C-S08-017] | mức ưu tiên, aging [C-S08-018] |
| Chỉ số xấu đi khi chọn | turnaround trung bình [C-S08-020] | response time [C-S08-016] | turnaround [C-S08-010] | fairness [C-S08-008] |

Đọc bảng theo hàng: tiêu chí quyết định là mục tiêu của hệ thống, vì cùng một chính sách có thể tối ưu chỉ số này và làm hỏng chỉ số khác [C-S08-019]. Nếu workload là batch đồng nhất, FCFS đủ; nếu biết độ dài job, SJF thắng về turnaround; nếu cần response, RR; nếu tầm quan trọng khác biệt, priority kèm cơ chế chống đói.

## Điểm nghẽn & rủi ro

Trong triển khai thật, điểm nghẽn thường không nằm ở thuật toán chọn job mà ở tham số phụ. Quantum quá nhỏ khiến context switch lấn át, còn strict priority không có aging khiến job thấp bị bỏ đói vĩnh viễn [C-S08-017] [C-S08-018]. Rủi ro thứ hai là đảo ngược ưu tiên khi priority đi kèm lock: hậu quả có thể tới mức deadlock hoặc reset hệ thống [C-S08-021]. Rủi ro thứ ba là độ tin của bằng chứng lịch sử: một số mốc như vụ Mars Pathfinder mới dựa trên nguồn T3 nên chưa xác minh đầy đủ [C-S08-014]. Cuối cùng, các heuristic của MLFQ, aging và quantum vẫn là ad hoc và cần tinh chỉnh theo workload [C-S08-031].

## Điều chỉnh nhận thức

Hai điều cần sửa trong trực giác phổ biến. Thứ nhất, strict priority không phải là công bằng: job priority thấp có thể không bao giờ chạy, còn aging quá nhanh lại phá tác dụng của priority [C-S08-023]. Thứ hai, round robin không tệ mọi mặt: nó đánh đổi turnaround lấy response [C-S08-010]. Điều vẫn mở sau chương này: dự đoán burst kế tiếp [C-S08-031] và cân bằng latency với fairness trên CPU không đồng nhất [C-S08-032].
