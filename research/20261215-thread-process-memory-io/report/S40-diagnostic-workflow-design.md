# S40 — Quy trình chẩn đoán tổng hợp và thiết kế

## Mục tiêu học
- Thiết kế được vòng đo → khoanh vùng → khắc phục → xác minh cho một sự cố dịch vụ.
- Chọn được khung USE hoặc RED phù hợp với câu hỏi chẩn đoán đang đặt ra.
- Điều tra được một rò rỉ file descriptor bằng /proc, lsof và strace.

## Tiền đề
- S37 — Nghẽn CPU và bão chuyển ngữ cảnh: Xác định được nghẽn CPU qua run queue, thời gian chờ lập lịch và tần suất context switch.
- S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm: Xác định được nghẽn bộ nhớ qua chỉ số page fault, swap và áp lực cấp phát.
- S39 — Nghẽn I/O và thundering herd: Xác định được bão I/O qua độ trễ hàng đợi và thundering herd qua wakeup thừa (EPOLLEXCLUSIVE), phân biệt với tranh chấp khóa.
- S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên: Áp dụng được Valgrind, AddressSanitizer, lsof và /proc để khoanh vùng rò rỉ.
- S35 — Giới hạn tài nguyên, cgroup và backpressure: Áp dụng được ulimit, cgroup và backpressure để giữ hệ thống trong giới hạn tài nguyên.

## Trực giác
Hãy hình dung một bác sĩ tiếp nhận bệnh nhân đau ngực. Triệu chứng là đau; nguyên nhân có thể là tim, phổi, cơ, hay lo lắng. Bác sĩ không chỉ giảm đau mà hỏi, khám, làm xét nghiệm, khoanh vùng, điều trị thử, rồi tái khám để xác nhận. Chẩn đoán sự cố dịch vụ cũng vậy: triệu chứng là p99 tăng hay lỗi 503; nguyên nhân có thể là rò rỉ tài nguyên, nghẽn bộ nhớ, bão I/O hay khóa. Một quy trình tốt luôn gồm đo, khoanh vùng, sửa, và đo lại; bỏ bước cuối là tự lừa mình rằng đã khỏi. Bác sĩ giỏi không kết luận chỉ vì một xét nghiệm duy nhất, và cũng không hẹn tái khám bằng cảm giác.

## Cơ chế chi tiết

### Quy trình sáu bước

Quy trình chẩn đoán tổng hợp gồm: xác định triệu chứng và phạm vi ảnh hưởng; thu thập bằng chứng (metrics, log, trace, profile); khoanh vùng tài nguyên hoặc tầng gây nghẽn; khắc phục; đo lại để xác minh; và ghi lại postmortem. Khung USE kiểm tra từng tài nguyên theo utilization/saturation/errors, còn SRE tách rõ triệu chứng (cái gì hỏng) khỏi nguyên nhân (vì sao) [C-S40-001] (chưa xác minh: nguồn hiện có chỉ là T3).

### Vòng lặp đo, khoanh vùng, khắc phục, xác minh

Chu trình đo → khoanh vùng → khắc phục → xác minh là một vòng lặp: đo baseline, dùng checklist tài nguyên để tìm điểm nghẽn, đặt giả thuyết, chỉ thay đổi một biến, rồi đo lại với cùng workload để so sánh. SRE nhấn mạnh thu thập cả white-box (metrics nội bộ) và black-box (hành vi người dùng thấy) để phân biệt đang hỏng gì với vì sao [C-S40-002] (chưa xác minh: nguồn hiện có chỉ là T3). Chỉ thay đổi một biến là kỷ luật quan trọng: sửa hai thứ cùng lúc thì không biết cái nào có tác dụng, và lần sau sự cố tái diễn sẽ không học được gì.

### USE, RED và golden signals

USE duyệt từng tài nguyên theo utilization, saturation, errors nên phù hợp để tìm tài nguyên nào đã cạn; RED theo dõi từng service theo rate, errors, duration nên phù hợp để biết dịch vụ đang lỗi hoặc chậm từ khi nào; golden signals của SRE (latency, traffic, errors, saturation) là biến thể hướng người dùng, thêm cảnh báo dựa trên saturation dự báo. RED và USE bổ sung nhau: RED phát hiện, USE khoanh vùng [C-S40-008] (chưa xác minh: nguồn hiện có chỉ là T3). Trình tự thực dụng: RED trả lời dịch vụ có vấn đề không và từ lúc nào; USE trả lời vấn đề nằm ở tài nguyên nào. Cách dùng thực tế: bắt đầu bằng RED trên dashboard dịch vụ để xác định cửa sổ thời gian có vấn đề; sau đó đi qua từng tài nguyên theo USE trong đúng cửa sổ đó, ghi utilization, saturation và errors cho CPU, bộ nhớ, đĩa, mạng và các pool. Tài nguyên nào có saturation tăng trước khi độ trễ tăng là nghi phạm đầu tiên; tài nguyên nào chỉ tăng sau khi độ trễ tăng thường là nạn nhân chứ không phải nguyên nhân [C-S40-008] (chưa xác minh).

### Dừng dịch vụ hay quan sát thụ động?

Dừng dịch vụ để điều tra cho phép tái lập có kiểm soát và dùng debugger/trace chính xác nhưng gây mất dịch vụ; quan sát thụ động (lsof, /proc, perf, ftrace, eBPF off-CPU) giữ dịch vụ chạy nhưng có overhead và thiên lệch, có thể mất sự kiện khi ring buffer đầy. Vì vậy nên chọn mức xâm lấn tối thiểu đủ trả lời câu hỏi, và SRE chấp nhận hy sinh ngắn hạn có kiểm soát để cải thiện dài hạn [C-S40-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Sửa triệu chứng hay sửa nguyên nhân?

Sửa triệu chứng mà không xác định nguyên nhân gốc có thể chỉ che lỗi: tăng ulimit thay vì sửa rò rỉ fd chỉ trì hoãn EMFILE, tăng pool thay vì rút ngắn thời gian giữ kết nối chỉ dồn hàng đợi xuống cơ sở dữ liệu. SRE định nghĩa root cause là khuyết điểm trong hệ phần mềm hoặc con người mà nếu sửa thì sự kiện sẽ không tái diễn theo cách đó [C-S40-006] (chưa xác minh: nguồn hiện có chỉ là T3). Tiêu chí thực hành: nếu biện pháp chỉ làm triệu chứng xuất hiện muộn hơn hoặc chuyển chỗ, đó là chưa phải nguyên nhân gốc.

### Postmortem và phòng ngừa tái diễn

Postmortem không phải biên bản kể chuyện mà là đầu vào cho lần sau: ghi triệu chứng, bằng chứng, giả thuyết đã loại, thay đổi đã làm và số đo trước/sau. Với rò rỉ fd, mục cần ghi là nhánh mã nào mở fd mà không đóng ở đường lỗi, và test nào sẽ bắt được nếu nó tái diễn [C-S40-001] (chưa xác minh: nguồn hiện có chỉ là T3). Một postmortem tốt trả lời được câu hỏi nguyên nhân gốc theo định nghĩa SRE: nếu sửa khuyết điểm đó thì sự kiện không tái diễn theo cách cũ [C-S40-006] (chưa xác minh: nguồn hiện có chỉ là T3). Nếu câu trả lời vẫn là tăng giới hạn, nghĩa là chưa tìm ra nguyên nhân.

### Lịch sử phương pháp

Debugging hiệu năng tiến hóa từ print/printf và debugger tương tác, qua profiling sampling (perf) và tracing tĩnh/động (ftrace, kprobes, uprobes), tới eBPF cho phép tổng hợp ngay trong kernel; song song đó USE method (công bố 2012–2013) và các nguyên lý SRE (2016) hệ thống hóa cách tiếp cận thay vì dựa vào công cụ rời rạc [C-S40-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Vấn đề còn mở

Chẩn đoán tự động trong production vẫn mở vì tracing có overhead khi sự kiện dày đặc (off-CPU có thể hàng triệu sự kiện/giây), stack trace phụ thuộc frame pointer và symbol, dữ liệu có thể bị mất khi ring buffer đầy, và việc tự động chọn nguyên nhân từ nhiều tín hiệu vẫn khó; eBPF giúp tổng hợp trong kernel nhưng con người vẫn phải diễn giải, còn fault localization tự động mới là hướng nghiên cứu [C-S40-009] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: dịch vụ web có số fd tăng dần. Trình tự điều tra theo quy trình. (1) Triệu chứng: log có EMFILE khi mở kết nối mới, p99 tăng [C-S40-003] (chưa xác minh). (2) Bằng chứng: `ls /proc/<pid>/fd | wc -l` cho thấy 900 rồi 1000 fd; `/proc/<pid>/limits` xác nhận giới hạn; `lsof -p <pid>` cho thấy phần lớn là socket. (3) Khoanh vùng: `/proc/<pid>/fdinfo/<fd>` với vài fd nghi ngờ cho biết chúng là socket, epoll hay eventfd, nhờ đó phân loại được nguồn rò rỉ thay vì chỉ đếm tổng [C-S40-004] (chưa xác minh). (4) Khắc phục: đóng fd ở mọi nhánh lỗi, kể cả nhánh ném ngoại lệ. (5) Xác minh: chạy lại cùng workload và theo dõi số fd trong 30 phút; nếu phẳng thì đã sửa đúng. (6) Postmortem: ghi lại nhánh nào rò rỉ.

Con số trên là giả định minh họa, nhưng cấu trúc điều tra là thật: từ triệu chứng EMFILE, qua đếm tổng, qua phân loại, tới sửa và đo lại. Nếu chỉ tăng ulimit, dịch vụ sẽ chạm giới hạn mới muộn hơn một chút và sự cố tái diễn [C-S40-006] (chưa xác minh).

Sau khi sửa, kế hoạch xác minh nên có ba mức: (a) kiểm tra tĩnh số fd sau khi chạy lại test tái hiện; (b) chạy tải thật trong 30 phút và theo dõi fd, RSS, PSI; (c) đối chiếu log EMFILE không còn xuất hiện. Nếu (a) đạt mà (b) chưa, sửa chưa đủ mọi nhánh. Đây là lý do vòng lặp phải khép kín bằng đo lại chứ không dừng ở phân tích [C-S40-002] (chưa xác minh).

Một cách kiểm tra chéo: chạy strace với bộ lọc các syscall mở fd như openat, socket, accept trong khoảng 60 giây trên tiến trình đang bị nghi, rồi đếm số lần mở và đóng theo từng loại. Nếu số mở lớn hơn số đóng một cách hệ thống, rò rỉ được xác nhận ở tầng syscall chứ không chỉ ở tầng đếm fd [C-S40-003] (chưa xác minh).

## Sai lầm thường gặp
- Tăng ulimit thay vì sửa rò rỉ: chỉ trì hoãn EMFILE [C-S40-006] (chưa xác minh).
- Chỉ đếm tổng fd mà không phân loại: không biết rò rỉ socket, epoll hay file [C-S40-004] (chưa xác minh).
- Dừng dịch vụ để điều tra khi quan sát thụ động là đủ: mất dịch vụ không cần thiết [C-S40-005] (chưa xác minh).
- Sửa xong không đo lại: không có bằng chứng sự cố đã hết [C-S40-002] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Sáu bước của quy trình chẩn đoán tổng hợp là gì? Đáp án: triệu chứng/phạm vi, thu thập bằng chứng, khoanh vùng, khắc phục, đo lại, postmortem [C-S40-001] (chưa xác minh).
2. Vận dụng: RED phát hiện sự cố, bước tiếp theo nên dùng khung nào và vì sao? Đáp án: USE để duyệt từng tài nguyên theo utilization/saturation/errors và khoanh vùng [C-S40-008] (chưa xác minh).
3. Vận dụng: fd tăng tới giới hạn, open trả EMFILE. Hai lệnh đầu tiên nên chạy là gì? Đáp án: đếm fd qua /proc/<pid>/fd và xem giới hạn qua /proc/<pid>/limits; sau đó lsof -p để phân loại [C-S40-003] (chưa xác minh).
4. Nhớ lại: Khi nào nên dừng dịch vụ thay vì quan sát thụ động? Đáp án: khi cần tái lập có kiểm soát và trace chính xác, chấp nhận mất dịch vụ [C-S40-005] (chưa xác minh).
5. Vận dụng: Sau khi sửa rò rỉ, cần đo gì để xác nhận? Đáp án: chạy lại cùng workload và theo dõi fd, RSS, PSI trong khoảng thời gian đủ dài; nếu fd phẳng và EMFILE không tái diễn thì mới coi là đã sửa [C-S40-002] (chưa xác minh).

## Đọc thêm
- lsof(8) — https://man7.org/linux/man-pages/man8/lsof.8.html
- proc_pid_fd(5) — https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html
- ftrace documentation — https://docs.kernel.org/trace/ftrace.html
- perf(1) — https://man7.org/linux/man-pages/man1/perf.1.html
