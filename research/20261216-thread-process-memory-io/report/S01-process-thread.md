# S01 — Process và thread: mô hình thực thi cốt lõi

<!-- drp-meta: profile=report kind=deep_dive -->

Khi một chương trình chạy, hệ điều hành phải trả lời đồng thời hai câu hỏi: tài nguyên thuộc về ai, và đơn vị nào được CPU phục vụ tiếp theo? Process là đơn vị sở hữu tài nguyên, thread là đơn vị thực thi bên trong nó [C-S01-001][C-S01-002]; nhánh này đi từ định nghĩa đó tới quy tắc chọn giữa hai mô hình.

## Câu hỏi của nhánh

Điều gì thực sự được chia sẻ giữa các thread trong cùng một process, và ranh giới chia sẻ đó quyết định khi nào nên chọn process thay vì thread?

## Phân tích chi tiết

### Ranh giới giữa process và thread nằm ở miền tài nguyên được bảo vệ, không phải ở mã chương trình

Định nghĩa chuẩn đặt hai khái niệm ở hai tầng khác nhau. Process là một chương trình đang thực thi, sở hữu không gian địa chỉ ảo và tập tài nguyên riêng gồm bảng handle, ngữ cảnh bảo mật và một định danh duy nhất; `fork()` tạo ra process con chạy trong không gian bộ nhớ tách biệt với cha [C-S01-001]. Thread là một luồng điều khiển trong process, đơn vị cơ bản được hệ điều hành cấp thời gian xử lý; mỗi thread có stack, thanh ghi, program counter và thread ID riêng nhưng cùng chạy một chương trình với các thread khác [C-S01-002]. Khác biệt vì thế không nằm ở mã lệnh mà ở tầng sở hữu: process có miền tài nguyên riêng, thread dùng chung miền đó.

Liệt kê cụ thể cho thấy ranh giới nằm ở đâu. Về phía process, tài nguyên gồm không gian địa chỉ, các handle đang mở, ngữ cảnh bảo mật, biến môi trường và priority class; vòng đời của nó có cả trạng thái zombie khi process con đã kết thúc mà cha chưa `wait()` [C-S01-003]. Về phía thread, thuộc tính riêng gồm thread ID, signal mask, errno, alternate signal stack, chính sách và độ ưu tiên lập lịch; trên Linux còn có capabilities và CPU affinity riêng [C-S01-004]. Ở giữa hai danh sách đó là phần chia sẻ: các thread trong một process dùng chung bộ nhớ toàn cục (data và heap), process ID, bảng file descriptor, signal dispositions, thư mục làm việc, umask và resource limits, trong khi stack là phần duy nhất mỗi thread có riêng [C-S01-005]. Nói cách khác, process sở hữu miền bảo vệ và thread sở hữu ngữ cảnh thực thi nằm trong miền đó.

Ba hệ quả kỹ thuật đi trực tiếp từ ranh giới này. Thứ nhất, vì stack là riêng, khi tạo thread bằng `CLONE_VM` kernel không tự sao chép stack mà caller phải cấp phát vùng stack cho thread mới [C-S01-007]. Thứ hai, vì heap và biến toàn cục dùng chung, ghi từ thread này hiện ra ngay với thread khác, nên mọi truy cập đồng thời phải được đồng bộ bằng mutex, condition variable hay rwlock của pthread [C-S01-008] (xem chương S14 và S15). Thứ ba, không gian địa chỉ ảo được dịch qua page table với con trỏ bảng cấp cao nhất nằm trong thanh ghi CPU, và chính vì mỗi process có không gian bộ nhớ tách biệt nên bộ nhớ được bảo vệ giữa các process [C-S01-009] (xem chương S19 và S20). Trên Linux, phần chia sẻ là tham số của `clone()`: `CLONE_VM` cho chung không gian địa chỉ, `CLONE_FILES` cho chung bảng file descriptor, `CLONE_FS` cho chung thông tin filesystem, `CLONE_SIGHAND` cho chung bảng signal handler, `CLONE_THREAD` đưa vào cùng thread group [C-S01-006]. Nếu mọi thứ là tham số, vì sao kernel vẫn phải lập lịch cho từng thread?

### Vì sao kernel phải nhìn thấy từng thread như một thực thể lập lịch?

CPU time được cấp cho thread chứ không cho process như một khối [C-S01-002]. Trên Linux, sự phân biệt đó còn mờ hơn nữa: kernel không tách cấu trúc process và thread, cả hai đều là task do `clone()` tạo ra; process là task chia sẻ ít hoặc không chia sẻ, thread là task chia sẻ address space, file table và signal handler qua các cờ, và scheduler lập lịch trên từng thread/task [C-S01-025]. Hệ quả là đơn vị quan sát của kernel là task, và mỗi task mang một TID trong khi cả thread group chia sẻ TGID [C-S01-028]. Trace của `gettid(2)` cho thấy điều này trực tiếp: process một luồng có thread ID bằng process ID, process đa luồng có chung PID nhưng mỗi thread một TID, và thread group leader có TGID bằng chính TID của nó [C-S01-010].

Lịch sử Linux giải thích vì sao kernel chọn cách nhìn đó. Nếu kernel chỉ thấy một thực thể cho cả nhóm user thread (many-to-one), một syscall blocking sẽ chặn toàn bộ process, nên mô hình đó không giải quyết được blocking I/O và phải nhờ tới kernel thread hoặc event-driven [C-S01-016]. Linux từng dùng LinuxThreads, nơi thread được cài như process chia sẻ nhiều thông tin với manager thread và PID riêng, rồi chuyển sang NPTL 1:1 từ glibc 2.3.2 trên kernel 2.6, dùng `clone(2)` và futex [C-S01-022]. Song song đó, Linux 2.4 thêm thread group với `CLONE_THREAD`: các thread chung TGID, và từ đó một thread mặc định `wait()` được con của thread khác trong cùng nhóm, điều trước đây không làm được [C-S01-023]. Như vậy, kernel nhìn thấy từng thread là điều kiện vừa không chặn cả process vừa giữ ngữ nghĩa POSIX cho wait.

Phía lập lịch, mô hình cấp CPU cho từng task cũng định lượng được: CFS mô hình hóa CPU đa nhiệm lý tưởng, nếu có hai task chạy thì mỗi task nhận 50% năng lực CPU vật lý, và virtual runtime là thời gian chạy thực được chuẩn hóa theo số task đang chạy [C-S01-011]. Đó là lý do lợi ích của thread được mô tả bằng responsiveness, chia sẻ tài nguyên mặc định, tính kinh tế (tạo và chuyển ngữ cảnh giữa thread nhanh hơn process) và khả năng co giãn trên máy nhiều CPU, đổi lại là nguy cơ race condition và yêu cầu đồng bộ [C-S01-014].

So sánh các hệ điều hành cho thấy đây là lựa chọn thiết kế. Windows tách vai trò: process là vỏ tài nguyên (virtual address space, code, handles, security context, PID duy nhất) và luôn có ít nhất một thread; thread là thực thể được lập lịch với thanh ghi, kernel stack, thread environment block, user stack và thread ID riêng, kèm các cơ chế bổ sung như job object, thread pool, fiber và user-mode scheduling [C-S01-026]. FreeBSD cung cấp POSIX threads 1:1 qua libthr với pthread_create/join/cancel và các primitive đồng bộ chuẩn [C-S01-027]. Các mô hình ánh xạ user thread lên kernel thread đã tiến hóa qua many-to-one, one-to-one và many-to-many/two-tier, mỗi mô hình đánh đổi giữa hiệu quả chuyển ngữ cảnh và khả năng chạy song song không chặn [C-S01-024], và mô hình nào tối ưu vẫn là câu hỏi thiết kế mở vì đánh đổi giữa độ trễ syscall blocking, overhead lập lịch và khả năng song song chưa có lời giải thống nhất [C-S01-030].

Nếu kernel đã nhìn thấy từng thread và thread lại nhẹ hơn process, khi nào chọn nhiều process lại hợp lý hơn?

### Khi nào nhiều process lại rẻ hơn nhiều thread? Câu trả lời phụ thuộc vào thước đo của chữ rẻ

Ví dụ ứng dụng cổ điển giúp tách hai thước đo. Một web server truyền thống `fork()` một process con cho mỗi request, trong khi server đa luồng phục vụ nhiều request trong cùng một address space; vì `fork()` dùng copy-on-write, chi phí của nó là sao chép page table và tạo task struct chứ không sao chép toàn bộ bộ nhớ ngay [C-S01-012]. Nhưng nếu đo bằng thời gian tạo và chuyển ngữ cảnh, thread lại thắng: tính kinh tế của thread chính là tạo và switch nhanh hơn process [C-S01-014]. Vậy rẻ phải được định nghĩa trước: về tạo và switch, hay về phối hợp, cô lập và gỡ lỗi?

Khi thước đo là cô lập, process rẻ hơn về tổng chi phí tin cậy. Process cha và con chạy trong không gian bộ nhớ tách biệt, ghi bộ nhớ hay ánh xạ của bên này không ảnh hưởng bên kia [C-S01-013], nhờ cơ chế page table bảo vệ bộ nhớ giữa các process [C-S01-009]; cái giá là dữ liệu phải trao đổi qua IPC như pipe, shared memory hay socket [C-S01-013]. Quy tắc chọn vì thế: khi cần cô lập lỗi hoặc an toàn (sandbox, dịch vụ độc lập, tác vụ có thể crash) thì chọn process; khi cần chia sẻ lượng lớn dữ liệu, làm I/O đồng thời trong cùng ứng dụng hoặc khai thác nhiều core cho cùng bài toán thì chọn thread hoặc cơ chế nhẹ hơn như fiber/async [C-S01-015].

Phía thread, những cái giá không hiện trong phép đo tạo và switch lại hiện ra khi chương trình lớn dần. `fork()` trong chương trình đa luồng chỉ để lại trong con thread đã gọi nó; mutex, condition variable và trạng thái pthread khác bị sao chép nên con có thể deadlock, và con chỉ được gọi hàm async-signal-safe cho tới khi `execve()`, với `pthread_atfork()` là cơ chế xử lý có kiểm soát [C-S01-017]. Nếu cha không `wait()`, con đã kết thúc vẫn là zombie chiếm một slot trong kernel process table, và bảng đầy thì không tạo được process mới [C-S01-018]. Trong khi đó, data race khi nhiều thread đọc/ghi biến chia sẻ mà không đồng bộ cho kết quả không xác định, và debug chương trình song song khó hơn hẳn chương trình tuần tự vì số lịch trình xen kẽ là rất lớn [C-S01-019]. Các bẫy tinh vi khác còn gồm errno per-thread, tín hiệu hướng tới process hoặc thread riêng, cancellation bất đồng bộ để lại tài nguyên chưa giải phóng và nhiều hàm libc không thread-safe [C-S01-020].

Ở mức sâu hơn, đánh giá này không chỉ là kỹ thuật mà còn là mô hình tính toán. Lee (2006) lập luận thread là mô hình cực kỳ nondeterministic, đánh mất tính hiểu được, dự đoán được và xác định của lập trình tuần tự; thay vì tỉa bớt nondeterminism, nên xây từ thành phần xác định, composable và đưa nondeterminism vào tường minh, có kỷ luật bằng ngôn ngữ phối hợp đồng bộ có nền tảng hình thức [C-S01-029]. Bức tranh lịch sử cho thấy đây là vấn đề tích lũy nhiều thập kỷ: khái niệm thread như flow tuần tự xuất hiện từ 1965 ở Berkeley Timesharing, Multics khoảng 1970 có prototype nhiều stack trong một process, Unix đóng gói luồng điều khiển với không gian địa chỉ thành process, rồi các microkernel cuối thập niên 1970-1980 mới tách thread lightweight khỏi process heavyweight [C-S01-021] (chưa xác minh: chỉ có một nguồn T3). Và câu hỏi lớn vẫn mở: làm sao giữ tính xác định cùng composability của lập trình song song mà không từ bỏ hiệu năng của kernel-level threads, khi các hướng tiếp cận gồm ngôn ngữ đồng bộ hóa hình thức, runtime async/event-driven và mô hình M:N vẫn chưa có câu trả lời được chấp nhận rộng rãi [C-S01-031].

## Cơ chế chi tiết

Một process sở hữu những gì mà thread không sở hữu riêng? Kernel gắn không gian địa chỉ với process qua page table [C-S01-009], dùng chung bảng file descriptor, signal dispositions, umask và resource limits cho mọi thread [C-S01-005], còn stack cấp riêng cho từng thread [C-S01-007]. Các cờ clone biến ranh giới đó thành tham số [C-S01-006].

Vì sao kernel phải nhìn thấy từng thread như một thực thể lập lịch? Vì CPU time được cấp cho thread [C-S01-002], và trên Linux mỗi thread là task có TID riêng, được scheduler xếp hàng độc lập [C-S01-010][C-S01-025]. Nếu kernel chỉ thấy một thực thể cho cả nhóm, một syscall blocking chặn cả process [C-S01-016]; NPTL 1:1 là câu trả lời hiện tại [C-S01-022].

Khi nào dùng nhiều process lại rẻ hơn nhiều thread? Khi thước đo là cô lập: process tách không gian địa chỉ [C-S01-013], còn thread chia sẻ heap nên phải đồng bộ [C-S01-008][C-S01-019]. Khi thước đo là tạo và switch, thread rẻ hơn [C-S01-014], còn `fork()` chỉ trả chi phí copy-on-write cho page table và task struct [C-S01-012].

## Bảng so sánh hoặc ma trận

Bảng: So sánh process và thread theo tài nguyên sở hữu, đơn vị lập lịch và cái giá phải trả.

| Tiêu chí | Process | Thread |
|---|---|---|
| Đơn vị sở hữu tài nguyên | Không gian địa chỉ riêng, bảng handle, ngữ cảnh bảo mật, PID [C-S01-001] | Dùng chung address space, bảng file descriptor, signal dispositions [C-S01-005] |
| Thuộc tính riêng | Address space, biến môi trường, priority class; vòng đời có zombie [C-S01-003] | TID, stack, thanh ghi, errno, signal mask, chính sách lập lịch [C-S01-004] |
| Đơn vị lập lịch | Không: scheduler lập lịch trên task/thread [C-S01-025] | Có: là task trên runqueue, được cấp CPU time [C-S01-002] |
| Cấu hình chia sẻ | Mặc định cô lập [C-S01-013] | Tham số hóa bằng cờ `clone` [C-S01-006] |
| Chi phí tạo | `fork` cộng copy-on-write page table và task struct [C-S01-012] | Nhẹ hơn process [C-S01-014] |
| Cô lập lỗi | Cao: không gian bộ nhớ tách biệt [C-S01-009] | Thấp: cần cô lập thì chọn process [C-S01-015] |
| Giao tiếp | IPC: pipe, shared memory, socket [C-S01-013] | Qua bộ nhớ chia sẻ, phải đồng bộ [C-S01-008] |
| Rủi ro điển hình | Zombie nếu không `wait` [C-S01-018] | Data race và deadlock sau `fork` đa luồng [C-S01-019][C-S01-017] |

Tiêu chí quyết định là loại rủi ro muốn trả trước: process trả chi phí giao tiếp để mua cô lập, thread trả chi phí đồng bộ để mua chia sẻ [C-S01-013][C-S01-014].

## Điểm nghẽn & rủi ro

Điểm nghẽn của mô hình process và thread không nằm ở định nghĩa mà ở các giả định khi triển khai. Giả định thread luôn rẻ dẫn tới lạm dụng thread; bằng chứng của section này chỉ ra tính kinh tế của thread đúng cho tạo và chuyển ngữ cảnh [C-S01-014], nhưng cái giá đồng bộ và gỡ lỗi dồn về sau [C-S01-019][C-S01-020]. Rủi ro thứ hai là dùng `fork()` trong chương trình đa luồng: con có thể deadlock vì mutex bị sao chép ở trạng thái bất kỳ và chỉ được gọi async-signal-safe tới `execve` [C-S01-017]. Rủi ro thứ ba là vòng đời: không `wait()` thì zombie giữ slot trong process table [C-S01-018]. Về bằng chứng, số đo định lượng về chi phí tạo thread/process và context switch chưa có trong bộ bằng chứng của section này, nên các so sánh chi phí ở đây dựa trên tài liệu API và lập luận, không phải benchmark đã kiểm chứng. Cuối cùng, mô hình ánh xạ tối ưu vẫn là vấn đề mở [C-S01-030], nên khuyến nghị nào cũng nên được kiểm lại trên workload cụ thể.

## Điều chỉnh nhận thức

Nhận thức dễ mắc trước nhánh này là process và thread là hai loại đối tượng tách biệt, và thread luôn rẻ hơn. Bằng chứng cho thấy cả hai đều là task được cấu hình bằng cờ chia sẻ [C-S01-006][C-S01-025], khác biệt cốt lõi nằm ở miền bộ nhớ được chia sẻ hay cô lập [C-S01-005][C-S01-013], và chữ rẻ chỉ có nghĩa khi gắn với thước đo: thread rẻ về tạo và switch [C-S01-014], process có thể rẻ hơn về phối hợp và tin cậy khi dữ liệu không cần chia sẻ thường xuyên [C-S01-013]. Câu hỏi còn mở là mô hình ánh xạ nào tối ưu [C-S01-030] và làm sao giữ composability mà không mất hiệu năng [C-S01-031].
