# S18 — Tranh chấp khóa: convoy, thundering herd, false sharing

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S17 cho thấy atomic operation và thứ tự bộ nhớ là nền của đồng bộ không khóa, nhưng phần lớn code thực tế vẫn dùng khóa. Khi số thread tăng, khóa thành điểm hội tụ cho mọi giao tiếp giữa các nhân, và ba hiện tượng khác nhau thường bị gộp thành một nhãn chậm vì khóa. Nhánh này tách chúng theo tầng bị đánh và rút ra cách chẩn đoán, cách chữa.

## Câu hỏi của nhánh

Khi một workload chậm đi vì khóa, tín hiệu đo được nào phân biệt convoy, thundering herd và false sharing, và mỗi tín hiệu dẫn tới cách chữa nào?

## Cơ chế chi tiết

Lock convoy hình thành từ chính cơ chế bàn giao công bằng: khóa FIFO chuyển quyền trực tiếp cho waiter nên mỗi lần acquire phải trả một **context switch** đầy đủ, gồm đánh thức rồi lập lịch; ngược lại khóa unfair cho phép barging nên thread vừa nhả khóa có thể tái chiếm ngay trước khi waiter được đánh thức kịp chạy [C-S18-005]. Chi phí đó không nhỏ: bàn giao qua park/unpark thường tốn hơn 30000 cycle ngay cả khi hệ rảnh, có quan sát hơn 80000 cycle trên Intel hiện đại khi unpark đánh thức CPU đang ngủ sâu, và riêng unpark tốn hơn 9000 cycle cho caller trên SPARC T5 [C-S18-006]. Hệ quả là convoy tự nuôi: sau khi hình thành, mọi acquire đi qua slow path dạng syscall park/wake, chi phí mỗi thao tác tăng, và các thread mới tiếp tục bị hút vào hàng đợi nên convoy không tự tan [C-S18-007] (chưa xác minh: ba nguồn T3, độ tin cậy 0,7).

Thundering herd xảy ra khi một sự kiện đánh thức nhiều waiter cùng lúc dù chỉ một thread có thể tiến bộ; số còn lại tranh **mutex**, thất bại rồi ngủ lại, tốn wakeup và context switch vô ích [C-S18-002]. Nguồn gốc thường là chính sách đánh thức chứ không phải bản thân khóa: broadcast luôn an toàn nhưng tạo herd, còn signal chỉ nên dùng khi chứng minh được tối đa một waiter cần đánh thức [C-S18-015]. Vì thế Linux bổ sung requeue-PI để vừa đánh thức một waiter vừa chuyển phần còn lại sang futex gắn với mutex thay vì đánh thức tất cả [C-S18-027].

False sharing gây mất hiệu năng ở tầng coherence của cache chứ không ở tầng khóa: khi hai core ghi hai biến khác nhau nằm chung một cache line, mỗi lần ghi buộc core lấy quyền sở hữu độc quyền cả line và vô hiệu bản sao của core kia, dù không ai đọc biến của người kia [C-S18-003]. Hai thao tác trông như độc lập vì thế bị tuần tự hóa ngầm bởi phần cứng, và chi phí phụ thuộc giao thức coherence chứ không phụ thuộc độ dài critical section.

## Phân tích chi tiết

### Lock convoy: hàng đợi tự nuôi chứ không phải một thread chậm

Convoy không phải một thread chậm mà là chuỗi chờ dai dẳng quanh một khóa: nhiều thread cùng mức ưu tiên acquire khóa ngắn vài lần mỗi quantum, và khi một thread hết quantum trong lúc giữ khóa, các thread khác lần lượt block trên khóa đó; mỗi lần acquire kéo theo ít nhất vài context switch và throughput giảm [C-S18-001] (chưa xác minh: ba nguồn T3, độ tin cậy 0,65). Chi phí nằm ở chuyển giao quyền sở hữu, không ở độ dài critical section.

Khóa công bằng FIFO chống starvation nhưng tạo convoy và một context switch mỗi lần acquire, còn barging giữ throughput nhưng cho phép bypass không giới hạn nên có thể gây starvation vô hạn [C-S18-014]. Tệ hơn, với spin lock công bằng khi số thread vượt số core, thread đầu hàng đợi có thể không được chạy nên cả hàng đợi spin hết timeslice tính bằng mili giây trước khi tới lượt nó; throughput khi oversubscribed sụp khoảng 500 lần, từ hàng trăm ns xuống hàng trăm µs [C-S18-008] (chưa xác minh: một nguồn T3, độ tin cậy 0,5).

Linux mutex chọn hybrid thay vì chọn hẳn một bên: spinner xếp hàng bằng MCS để chỉ một spinner tranh khóa tại một thời điểm, tránh cache-line bouncing, và mutex chỉ spin khi owner đang chạy và không có task ưu tiên cao hơn cần chạy [C-S18-009]. Ý tưởng không mới: MCS lock (Mellor-Crummey và Scott, 1991) là khóa fair trong đó mỗi CPU spin trên biến cục bộ thay vì cùng một biến để tránh bouncing [C-S18-028]. Microbenchmark tăng counter có bảo vệ cho thấy mutex khoảng 21 ns khi một thread, khoảng 125 ns khi hai thread tranh chấp rồi tăng theo số thread, và khóa fair blocking chậm hơn khoảng một bậc độ lớn so với yield [C-S18-010] (chưa xác minh: một nguồn T3, độ tin cậy 0,5).

### Thundering herd: chính sách đánh thức sai, không phải khóa chậm

Herd là hậu quả của việc đánh thức rộng hơn mức tiến bộ thực tế. Khi một điều kiện chung được báo cho nhiều waiter, tất cả cùng thức dậy và cùng thử lấy mutex, nhưng chỉ một người thắng; phần còn lại trả giá wakeup, chạy một đoạn ngắn rồi ngủ tiếp [C-S18-002]. Vì man page điều kiện khuyến cáo signal chỉ nên dùng khi chứng minh được tối đa một waiter cần đánh thức, còn khi nghi ngờ thì broadcast, đây là đánh đổi có chủ đích giữa an toàn và lãng phí [C-S18-015]. Lỗi thường gặp đi theo cả hai hướng: broadcast khi chỉ một waiter tiến được tạo herd, còn signal khi các waiter chờ các predicate khác nhau có thể đánh thức nhầm người và bỏ sót người cần [C-S18-019].

Lịch sử của **futex** cho thấy herd từng là động lực thiết kế. Futex được merge vào Linux 2.5.7 năm 2002 với semantics khác, API bốn tham số xuất hiện ở 2.5.40, tham số thứ năm ở 2.5.70 và tham số thứ sáu ở 2.6.7; fast path hoàn toàn ở userspace và kernel chỉ vào cuộc khi cần block hoặc đánh thức [C-S18-024]. Với các waiter PI, glibc pthread_cond_broadcast từng phải đánh thức mọi người, nên kernel thêm FUTEX_WAIT_REQUEUE_PI và FUTEX_CMP_REQUEUE_PI để chuyển waiter sang PI futex gắn với mutex, dùng nr_wake=1 và nr_requeue=INT_MAX cho broadcast [C-S18-027]. Phía glibc, condvar trước 2.25 dùng internal lock không hỗ trợ priority inheritance nên có thể gây priority inversion không giới hạn trên hệ real-time, và 2.25 viết lại cách dùng lock nội bộ [C-S18-026]. FreeBSD xử lý tương tự trong `_umtx_op`: unlock ghi UMUTEX_UNOWNED với release barrier và đánh thức đúng một waiter, nếu còn nhiều waiter ngủ thì set UMUTEX_CONTESTED [C-S18-031].

### False sharing: hai biến khác nhau, một cache line

Cơ chế ở đây là coherence giao thức chứ không phải khóa phần mềm. Hai core ghi hai biến khác nhau trong cùng một cache line; mỗi lần ghi buộc core lấy quyền sở hữu độc quyền cả line và làm invalidate bản sao của core kia, dù không ai đọc biến của người kia [C-S18-003]. Nói cách khác, đơn vị chia sẻ của phần cứng là cache line, còn đơn vị độc lập của chương trình là biến, và khoảng cách giữa hai đơn vị này chính là chỗ mất hiệu năng.

Trong một ví dụ đếm 2 triệu increment bằng Go trên Apple M2 Pro, mỗi goroutine tăng counter riêng nhưng các counter nằm sát nhau: 8,4 ms với 1 goroutine, 25,9 ms với 2 và 52,9 ms với 4; khi pad, 4 goroutine chỉ còn 2,2 ms [C-S18-011] (chưa xác minh: một nguồn T3, độ tin cậy 0,5). Đo trên ba máy với 8 thread, mỗi thread một atomic counter riêng, layout packed cách nhau 8 byte chậm hơn 13 đến 88 lần so với pad tới interference size; trên M2 Max là 176 ns so với 2,11 ns, và pad 64 byte chưa đủ vì line ở đó là 128 byte [C-S18-012] (chưa xác minh: một nguồn T3, độ tin cậy 0,5).

Tuy nhiên pad không miễn phí: tách dữ liệu nóng ra cache line riêng giảm invalidation nhưng tốn bộ nhớ, cache line và TLB, nên kernel khuyến nghị chỉ tối ưu nơi thật sự nóng vì chi phí phải cân với độ phức tạp và không gian [C-S18-016]. Ngay cả khi đã quyết định pad, kích thước phải khớp line thật: trên Apple M2 Max, pad 64 byte vẫn còn false sharing vì line là 128 byte, và hằng số hardware_destructive_interference_size do compiler đặt có thể là 256 trên macOS, lớn hơn line thật, lại có thể đổi theo compiler hay cờ tuning [C-S18-020] (chưa xác minh: một nguồn T3, độ tin cậy 0,5). Vì thế nên đo trước khi sửa: với false sharing có thể dùng perf c2c đếm HITM và pahole để tìm cache line bị tranh chấp, nhưng sau khi sửa một chỗ, hotspot có thể chuyển sang chỗ khác nên chưa chắc thấy cải thiện rõ [C-S18-022].

### Ba hiện tượng, ba tầng: phân biệt bằng tín hiệu nào

Điều đáng nhớ là ba hiện tượng không phải ba mức độ của cùng một bệnh. Chúng đánh vào ba tầng khác nhau của đường đi qua khóa: convoy ở tầng hàng đợi handoff và scheduler, thundering herd ở chính sách đánh thức, còn false sharing ở giao thức coherence của cache line [C-S18-004].

Chẩn đoán convoy đặc biệt dễ nhầm vì profiler thường không thấy hotspot ở một hàm nào; dấu hiệu là throughput tụt không hồi phục, system call và context switch tăng, và dừng workload có thể chữa tạm thời [C-S18-021] (chưa xác minh: hai nguồn T3, độ tin cậy 0,6). Một trace cổ điển trên Windows CE cho thấy cơ chế này: sau khi một thread hết quantum 100 ms trong lúc giữ critical section, các UI thread chỉ chạy những blip rất ngắn mỗi quantum của thread pimg.exe, khiến UI chậm đi vài giây dù critical section được giữ rất ngắn [C-S18-013] (chưa xác minh: một nguồn T3, độ tin cậy 0,5).

Cả ba hệ đều tách fast path khỏi slow path trong kernel: Linux dùng futex cho pthread mutex và condvar, FreeBSD dùng `_umtx_op` cho libthr với m_owner chứa tid cộng bit UMUTEX_CONTESTED, còn Windows critical section dùng test-and-set và spin count trước khi wait semaphore [C-S18-029]. Nhưng chúng không giống nhau về fairness: từ Windows Server 2003 SP1, critical section không còn cấp cho waiter theo FCFS để tăng hiệu năng, đánh đổi là ứng dụng phụ thuộc thứ tự FIFO có thể chạy chậm hoặc sai, và trên hệ single-processor spin count bị bỏ qua [C-S18-030]. Bức tranh chung: pthread mutex trên Linux và Solaris cho phép barging, Windows critical section không FCFS, còn khóa FIFO như MCS hay ticket công bằng hơn nhưng dễ rơi vào convoy [C-S18-032].

### Từ System R đến futex: các cách chữa đã tiến hóa ra sao

Convoy được đặt tên trong báo cáo IBM RJ 2516 của Blasgen và cộng sự (1977, bản sửa 1979, với Jim Gray là một tác giả), và System R xử lý bằng cách cấp khóa theo thứ tự ngẫu nhiên thay vì FCFS để convoy có thể tan [C-S18-023] (chưa xác minh: hai nguồn T3, độ tin cậy 0,6). Kinh nghiệm đó để lại một luật vẫn được nhắc: không chờ khóa, không I/O, không page fault khi đang giữ khóa high-traffic, vì vi phạm sẽ mở đường cho convoy [C-S18-018] (chưa xác minh: hai nguồn T3, độ tin cậy 0,6).

Phía kernel Linux, cách chữa tiến hóa theo hướng hybrid. Kernel mutex được giới thiệu năm 2006 thay cho semaphore, do Ingo Molnar khởi xướng, về sau có thêm optimistic spinning dựa trên MCS [C-S18-025]. Đánh đổi nền tảng vẫn là spin so với ngủ: spin tránh syscall và context switch nhưng đốt CPU và có thể trì hoãn thread khác, còn ngủ nhường CPU nhưng tốn syscall cộng context switch; Linux mutex chọn hybrid, spin có điều kiện rồi mới ngủ [C-S18-017].

### Vì sao vẫn chưa có cách chữa trọn vẹn

Scalability collapse khi overthread cộng khóa tranh chấp vẫn là vấn đề được nghiên cứu: bài Malthusian Locks đề xuất concurrency restriction, giới hạn số thread tuần hoàn qua khóa, để giảm áp lực LLC, chấp nhận bất công ngắn hạn đổi lấy throughput nhưng chỉ là giải pháp palliative [C-S18-033]. Ở mức thiết kế khóa, vẫn còn tranh luận giữa direct handoff và competitive succession: handoff tốt khi tranh chấp cao nhưng xấu khi successor bị preempt trước khi chạy, còn competitive succession tốt khi tranh chấp nhẹ và giảm độ trễ bàn giao [C-S18-034]. Và với false sharing trong kernel, vấn đề vẫn mở: randomization cấu trúc dữ liệu làm ngẫu nhiên hóa cả việc chia sẻ cache line giữa các thành viên, nên tối ưu layout có thể bị vô hiệu [C-S18-035].

## Bảng so sánh hoặc ma trận

Bảng: Ba hiện tượng tranh chấp khóa theo tầng bị đánh, dấu hiệu nhận biết và cách chữa chính

| Hiện tượng | Tầng | Dấu hiệu đo được | Cách chữa chính | Đánh đổi |
|---|---|---|---|---|
| Convoy | Hàng đợi handoff + scheduler [C-S18-005] | Throughput tụt không hồi phục, syscall và context switch tăng [C-S18-006] | Giảm fairness cứng, cho barging có kiểm soát, optimistic spinning [C-S18-009] | Barging có thể gây starvation [C-S18-014] |
| Thundering herd | Chính sách đánh thức [C-S18-002] | Nhiều wakeup vô ích, nhiều thread thức rồi ngủ lại [C-S18-002] | Signal khi chắc một waiter, requeue-PI, wake một người [C-S18-027] | Signal sai predicate có thể bỏ sót waiter [C-S18-015] |
| False sharing | Coherence cache line [C-S18-003] | HITM cao (perf c2c), biến nóng nằm chung line [C-S18-022] | Pad/tách cache line, đổi layout dữ liệu [C-S18-016] | Tốn bộ nhớ, cache và TLB [C-S18-016] |

Tiêu chí quyết định là tầng nào đang phản ứng: context switch và syscall tăng mà không có hotspot rõ thì nghĩ đến convoy; nhiều thread thức dậy cùng lúc quanh một điều kiện thì nghĩ đến chính sách đánh thức; biến độc lập về logic lại chậm đi khi chạy đa nhân thì nghĩ đến layout.

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là tin vào microbenchmark của người khác: các số như 500 lần sụp throughput hay 13 đến 88 lần chậm vì false sharing đến từ máy cụ thể, nhiều nguồn T3, độ tin cậy 0,5 [C-S18-008] [C-S18-012] (chưa xác minh: chưa được tái lập độc lập). Thứ hai là chẩn đoán nhầm: convoy không có hotspot rõ, còn sau khi sửa false sharing hotspot có thể chuyển chỗ [C-S18-021] [C-S18-022] (chưa xác minh: mô tả dựa trên nguồn T3). Thứ ba là tối ưu quá tay: pad mọi thứ tốn bộ nhớ và cache, còn randomization trong kernel có thể vô hiệu chính tối ưu layout [C-S18-016] [C-S18-035]. Cuối cùng, giới hạn concurrency chỉ là palliative và đánh đổi fairness [C-S18-033].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ cần sửa. Thứ nhất, thêm thread không nhất thiết thêm throughput: khi khóa là điểm hội tụ, thread thêm vào chỉ làm hàng đợi dài hơn [C-S18-004]. Thứ hai, fairness không phải lúc nào cũng tốt: FIFO công bằng chống starvation nhưng là nguồn của convoy [C-S18-014]. Thứ ba, pad không phải công tắc an toàn: kích thước line thật và hằng số của compiler có thể lệch nhau [C-S18-020] (chưa xác minh: một nguồn T3), nên đo mới là bước quyết định. Câu hỏi còn mở: direct handoff hay competitive succession khi tranh chấp cao vẫn chưa có câu trả lời nhất quán [C-S18-034].
