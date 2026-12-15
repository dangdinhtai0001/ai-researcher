# S01 — Chương trình, tiến trình và luồng: các mô hình thực thi

<!-- drp-meta: profile=learning kind=mechanism -->

## Mục tiêu học
- Phân biệt được chương trình, tiến trình và luồng theo đơn vị tài nguyên mà mỗi khái niệm sở hữu.
- Phân tích được vì sao trên Linux luồng và tiến trình cùng dựa trên `clone` nhưng khác nhau ở mức chia sẻ tài nguyên.
- Đánh giá được đánh đổi giữa mô hình nhiều tiến trình và nhiều luồng trong cùng một ứng dụng.

## Tiền đề
- Không có.

## Trực giác
Hãy hình dung một nhà máy. Bản vẽ kỹ thuật là chương trình: nó mô tả cách lắp ráp nhưng chưa tiêu tốn mét vuông đất nào. Khi nhà máy được xây và vận hành, ta có tiến trình: một thực thể chiếm mặt bằng riêng, có địa chỉ riêng và hàng rào riêng. Bên trong là nhiều dây chuyền sản xuất: đó là các luồng. Các dây chuyền dùng chung nhà xưởng, kho nguyên liệu và hệ thống điện, tức heap, biến toàn cục và bảng file descriptor, nhưng mỗi dây chuyền có băng tải và người vận hành riêng, tức stack và thanh ghi. Một dây chuyền kẹt không nhất thiết làm cả nhà máy dừng, nhưng nếu nó kẹt trong khi đang giữ chìa khóa kho chung thì cả nhà máy có thể đứng. Hình ảnh này dẫn tới câu hỏi trung tâm: tài nguyên nào thuộc về ai, và ai là đơn vị mà bộ lập lịch thực sự nhìn thấy?

## Cơ chế chi tiết

Để trả lời câu hỏi trung tâm, hãy đi từ đơn vị nhỏ nhất mà bộ lập lịch thực sự nhìn thấy, rồi mở rộng ra tài nguyên mà đơn vị đó sở hữu.

### Ai là đơn vị mà bộ lập lịch nhìn thấy?
Trên Linux, ranh giới giữa tiến trình và luồng mỏng hơn nhiều giáo trình mô tả. Mỗi luồng là một task được tạo bằng `clone(2)`, và bộ lập lịch CFS lập lịch từng task như một scheduling entity chứ không lập lịch cả nhóm luồng như một đơn vị [C-S01-002]. Vì đơn vị lập lịch là task, hai luồng của cùng một tiến trình có thể chạy trên hai CPU khác nhau: mỗi luồng là một thực thể độc lập trong hàng đợi của bộ lập lịch.

Hệ quả thứ hai ít được nói tới: mọi chi phí lập lịch được tính trên task, không trên tiến trình. Một tiến trình có nhiều luồng xuất hiện trong runqueue nhiều lần như nhiều thực thể bằng nhau; vì vậy chia việc cho nhiều luồng làm tăng số thực thể phải lập lịch, kéo theo chi phí chuyển ngữ cảnh và bộ nhớ cho mỗi thực thể [C-S01-002] [C-S01-012] (chưa xác minh: chưa đối chiếu xong).

### Nếu mỗi luồng là một task, kernel biểu diễn một tiến trình nhiều luồng bằng gì?
Linux dùng một `task_struct` cho mỗi luồng. Các luồng trong cùng nhóm chia sẻ TGID, chính là giá trị `getpid()` trả về, trong khi mỗi luồng có TID riêng do `gettid()` trả về; giao diện `/proc/<pid>/task/<tid>` cho phép quan sát từng luồng [C-S01-003]. Hai định danh trả lời hai câu hỏi khác nhau: TGID trả lời "thuộc tiến trình nào", TID trả lời "là luồng nào". Đó là lý do một tiến trình đa luồng hiện ra như một cây thư mục trong `/proc`, và các công cụ như `ps -L` phải in thêm cột LWP: nếu chỉ in PID, người đọc thấy một dòng duy nhất và bỏ lỡ các luồng bên trong.

### Tài nguyên nào thuộc về ai, và mức chia sẻ do đâu quyết định?
POSIX quy định sự chia sẻ theo từng thuộc tính chứ không theo nhãn tiến trình hay luồng. Các thuộc tính process-wide mà mọi luồng chia sẻ gồm PID, parent PID, process group và session, terminal điều khiển, UID/GID, bảng file descriptor, signal dispositions, umask, thư mục làm việc và resource limits. Các thuộc tính per-thread gồm `pthread_t`, signal mask, errno, alternate signal stack, chính sách và độ ưu tiên lập lịch; trên Linux, capabilities và affinity cũng là per-thread [C-S01-004] (chưa xác minh: mới một nguồn độc lập).

Cơ chế chia sẻ đó được hiện thực bằng các cờ `clone`. `CLONE_VM` chia sẻ không gian địa chỉ, `CLONE_FILES` chia sẻ bảng file descriptor, `CLONE_SIGHAND` chia sẻ bảng signal handler, `CLONE_THREAD` đặt task vào cùng thread group, và các cờ `CLONE_NEW*` tạo namespace mới như PID, mount, network hay user cho tiến trình con [C-S01-005] (chưa xác minh: mới một nguồn độc lập). Nhìn theo cách này, tiến trình và luồng không phải hai loại thực thể khác nhau mà là hai điểm trên cùng một phổ: một lần `clone` với đầy đủ cờ chia sẻ cho ta luồng, một lần `clone` không chia sẻ gì cho ta tiến trình độc lập kiểu truyền thống, và các tổ hợp ở giữa cho những mức chia sẻ tùy biến.

Cạm bẫy: vì errno là per-thread, đừng coi nó là biến chung giữa các luồng; ngược lại, đổi signal disposition hay bảng file descriptor ở một luồng là đổi cho cả tiến trình [C-S01-009] (chưa xác minh: mới một nguồn độc lập).

Bảng phân loại này là công cụ thực dụng nhất khi gỡ lỗi. Khi một thay đổi ở luồng này bất ngờ ảnh hưởng luồng khác, câu hỏi đầu tiên là thuộc tính đó nằm ở cột chia sẻ hay cột riêng: nếu ở cột chia sẻ thì mọi luồng đều thấy thay đổi, nếu ở cột riêng thì chỉ luồng đó thấy [C-S01-004] (chưa xác minh: mới một nguồn độc lập). Đây cũng là lý do các lỗi "chia sẻ trạng thái" thường bị chẩn đoán nhầm thành lỗi đa luồng chung chung.

### Ai nhìn thấy luồng: thư viện hay kernel?
Một trục phân loại khác là ai nhìn thấy luồng. Luồng user-space do thư viện tự chuyển ngữ cảnh nên nhanh, nhưng kernel không thấy từng luồng: một luồng bị block trong system call chặn cả nhóm, và các luồng không chạy song song trên nhiều nhân. Với luồng kernel-space như NPTL 1:1 trên Linux, mỗi luồng là thực thể kernel lập lịch được nên chạy song song được, đổi lại chuyển ngữ cảnh tốn chi phí vào kernel [C-S01-011] (chưa xác minh: chưa đối chiếu xong).

### Vì sao `fork` trong chương trình đa luồng phải `exec` ngay?
Trong chương trình đa luồng, sau `fork` tiến trình con chỉ còn luồng đã gọi `fork`, và luồng đó chỉ được gọi các hàm async-signal-safe cho tới khi gọi `execve`; `execve` thay toàn bộ hình ảnh bộ nhớ và hủy mọi luồng khác, nên mẫu fork rồi exec ngay là cách dùng an toàn [C-S01-008] (chưa xác minh: mới một nguồn độc lập). Quy tắc này không phải hình thức: nó mô tả chính xác trạng thái hợp lệ duy nhất của con sau `fork` trong chương trình đa luồng.

### Nhiều tiến trình hay nhiều luồng: đánh đổi nào thắng?
Sự khác biệt về đơn vị tài nguyên dẫn trực tiếp đến đánh đổi khi thiết kế ứng dụng. Nhiều tiến trình có không gian địa chỉ riêng nên lỗi bộ nhớ được cô lập, nhưng trao đổi dữ liệu phải qua IPC như pipe; nhiều luồng chia sẻ heap và biến toàn cục nên trao đổi nhanh nhưng phải tự đồng bộ, và bộ nhớ của tiến trình con sau `fork` là bản sao tách biệt nên ghi ở con không thấy ở cha [C-S01-007] (chưa xác minh: chưa đối chiếu xong). Nói cách khác, mô hình nhiều tiến trình mua sự cô lập bằng chi phí liên lạc, còn mô hình nhiều luồng mua tốc độ liên lạc bằng chi phí đồng bộ.

Đánh đổi này không đối xứng: chi phí liên lạc giữa tiến trình là chi phí cấu trúc (dữ liệu phải đi qua biên giới địa chỉ), còn chi phí đồng bộ giữa luồng là chi phí phụ thuộc tải (tranh chấp càng nhiều càng đắt). Vì vậy với tải nhẹ và giao tiếp nhiều, luồng thường thắng; với tải cao và ưu tiên cô lập lỗi, tiến trình thường thắng [C-S01-007] (chưa xác minh: chưa đối chiếu xong).

## Ví dụ
Ví dụ 1: đọc cấu trúc luồng từ `/proc`. Giả sử một tiến trình có TGID 1000 và ba luồng. Lệnh `ls /proc/1000/task` trả về ba thư mục con 1000, 1001, 1002, mỗi thư mục là TID của một luồng; `ps -L -p 1000` hiển thị ba dòng với cột LWP trùng các TID đó và NLWP bằng 3, còn ký tự `l` trong cột STAT đánh dấu tiến trình đa luồng dùng `CLONE_THREAD` [C-S01-006] (chưa xác minh: mới một nguồn độc lập). Điều này cho thấy cùng một thực thể vừa có một danh tính nhóm (TGID) vừa có nhiều danh tính thành viên (TID). Nếu chỉ đọc `/proc/1000/status` thì ta thấy một dòng trạng thái và dễ kết luận tiến trình chỉ có một luồng; đi vào `task/` hoặc dùng `ps -L` mới thấy đủ [C-S01-006].

Ví dụ 2: `fork` trong chương trình đa luồng. Một chương trình bốn luồng, luồng thứ hai gọi `fork`. Trong tiến trình con chỉ còn luồng đã gọi `fork`, và luồng đó chỉ được gọi các hàm async-signal-safe cho tới khi gọi `execve` [C-S01-008] (chưa xác minh: mới một nguồn độc lập). Điều này cho thấy mẫu fork–exec không phải mẹo mà là hợp đồng: sau `fork` chỉ async-signal-safe, rồi `execve`. Nếu con cần làm nhiều việc trước khi exec thì hãy làm chúng ở cha trước khi fork hoặc sau exec ở chương trình mới, thay vì chen vào cửa sổ hẹp giữa hai lời gọi [C-S01-008].

## Sai lầm thường gặp
- Kỳ vọng luồng user-space chạy song song trên nhiều nhân. Kernel không thấy từng luồng, nên một system call blocking của một luồng chặn cả nhóm [C-S01-011] (chưa xác minh: chưa đối chiếu xong).
- Gọi hàm không async-signal-safe giữa `fork` và `exec`. Sau `fork`, con chỉ còn một luồng và phải ở lại vùng hàm an toàn cho tới `execve` [C-S01-008] (chưa xác minh: mới một nguồn độc lập).

## So sánh phương án & trade-off
Ba cách tổ chức cùng một ứng dụng, chấm trên cùng bộ tiêu chí:

| Tiêu chí | Nhiều tiến trình | Nhiều luồng kernel-space | Luồng user-space |
|---|---|---|---|
| Cô lập lỗi bộ nhớ | Có: không gian địa chỉ riêng [C-S01-001] | Không: chia sẻ heap [C-S01-007] | Không: chia sẻ heap [C-S01-007] |
| Trao đổi dữ liệu | Qua IPC/pipe [C-S01-007] | Trực tiếp, cần đồng bộ [C-S01-007] | Trực tiếp, cần đồng bộ [C-S01-007] |
| Song song trên nhiều nhân | Có, mỗi tiến trình là task [C-S01-002] | Có, mỗi luồng là task kernel [C-S01-011] | Không, kernel chỉ thấy một task [C-S01-011] |
| Chi phí chuyển ngữ cảnh | Vào kernel [C-S01-002] | Vào kernel [C-S01-011] | Trong thư viện, nhanh hơn [C-S01-011] |
| Bộ nhớ trên mỗi đơn vị | Không gian địa chỉ riêng [C-S01-001] | Stack riêng mỗi luồng [C-S01-012] | Stack riêng mỗi luồng [C-S01-012] |
Ghi chú: các ô dựa trên C-S01-007, C-S01-011 và C-S01-012 là chưa xác minh (nguồn hiện có chưa đủ độc lập).

Kết luận có điều kiện: nếu ưu tiên cô lập lỗi thì chọn nhiều tiến trình và trả giá IPC; nếu ưu tiên trao đổi dữ liệu lớn thường xuyên thì chọn nhiều luồng và trả giá đồng bộ; nếu cần song song thật trên nhiều nhân thì tránh mô hình user-space, vì kernel không thấy từng luồng [C-S01-011] (chưa xác minh: chưa đối chiếu xong).

## Điều kiện biên & hệ quả
- Khi số luồng tăng, mỗi luồng cần stack riêng nên chi phí bộ nhớ tăng, và chi phí chuyển ngữ cảnh cũng tăng [C-S01-012] (chưa xác minh: chưa đối chiếu xong). Hệ quả: một thread pool có giới hạn thường hợp lý hơn tạo luồng theo từng yêu cầu.
- Khi một luồng user-space bị block trong system call, cả nhóm bị chặn [C-S01-011] (chưa xác minh: chưa đối chiếu xong). Hệ quả an toàn: trong mô hình đó phải dùng I/O non-blocking hoặc chuyển sang luồng kernel-space.
- Ranh giới `fork`: bộ nhớ của con là bản sao tách biệt nên ghi ở con không thấy ở cha [C-S01-007] (chưa xác minh: chưa đối chiếu xong). Hệ quả: không dùng `fork` để chia sẻ kết quả tính toán; phải dùng IPC hoặc shared memory.

## Bối cảnh & lịch sử thiết kế
Trước 2.4, luồng chỉ là trường hợp đặc biệt của tiến trình và một luồng không thể `wait` cho con của luồng khác; LinuxThreads không chia sẻ PID đúng chuẩn POSIX; NPTL, từ glibc 2.3.2 và cần Linux 2.6, là mô hình 1:1 khớp POSIX hơn và dùng futex để đồng bộ [C-S01-010] (chưa xác minh: mới một nguồn độc lập). Điểm đáng học không phải niên đại mà là áp lực thiết kế: chuẩn POSIX buộc mọi thứ trong một tiến trình phải chia sẻ một số định danh và thuộc tính, trong khi hiệu năng lại đòi hỏi đơn vị lập lịch mịn hơn.

## Đối chiếu triển khai thực tế
Hai triển khai khác nguồn gốc cho cùng bài toán. Thứ nhất là Linux NPTL: luồng kernel-space 1:1, mỗi luồng là task kernel lập lịch được, nên song song thật nhưng chuyển ngữ cảnh tốn chi phí vào kernel [C-S01-002] [C-S01-011] (chưa xác minh: chưa đối chiếu xong). Thứ hai là thư viện luồng user-space: thư viện tự chuyển ngữ cảnh nên nhanh, nhưng kernel chỉ thấy một task, nên một system call blocking chặn cả nhóm và không có song song trên nhiều nhân [C-S01-011] (chưa xác minh: chưa đối chiếu xong). Sự khác nhau không nằm ở API người dùng mà ở chỗ ai là đơn vị mà bộ lập lịch nhìn thấy.

## Vấn đề còn mở
Các vấn đề còn mở của mô hình thực thi vẫn xoay quanh chính các trục trên: chi phí bộ nhớ vì mỗi luồng cần stack riêng, chi phí chuyển ngữ cảnh khi số luồng tăng, sự phối hợp kernel–thư viện trong mô hình M:N với scheduler activations hoặc một kernel thread cho mỗi user thread, và tính tiện lợi của luồng so với lập trình hướng sự kiện hoặc máy trạng thái [C-S01-012] (chưa xác minh: chưa đối chiếu xong). Câu hỏi để lại: nếu M:N cần phối hợp kernel–thư viện, mô hình nào trả giá ít hơn ở tải thực?

## Tự kiểm tra
1. Nhớ lại: câu hỏi trung tâm của chương là gì? Đáp án ngắn: tài nguyên nào thuộc về ai, và ai là đơn vị mà bộ lập lịch nhìn thấy (xem Trực giác và Cơ chế).
2. Nhớ lại: TGID và TID khác nhau ở điểm nào, mỗi giá trị do hàm nào trả về? Đáp án: TGID là nhóm tiến trình (`getpid`), TID là luồng (`gettid`) [C-S01-003].
3. Vận dụng: một dịch vụ cần cô lập lỗi bộ nhớ giữa các tác vụ nhưng vẫn muốn trao đổi dữ liệu lớn thường xuyên. Bạn chọn gì và trả giá gì? Đáp án: nhiều tiến trình nếu cô lập là ưu tiên (trả giá IPC), nhiều luồng nếu trao đổi là ưu tiên (trả giá đồng bộ) [C-S01-007] (chưa xác minh: chưa đối chiếu xong).
4. Vận dụng: vì sao sau `fork` trong chương trình đa luồng phải `exec` ngay? Đáp án: con chỉ còn luồng gọi fork và chỉ được gọi hàm async-signal-safe tới `execve` [C-S01-008] (chưa xác minh: mới một nguồn độc lập).

## Đọc thêm
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
- clone(2) — https://man7.org/linux/man-pages/man2/clone.2.html
- MIT 6.1810 lecture notes về luồng — https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt
- proc_pid_task(5) — https://man7.org/linux/man-pages/man5/proc_pid_task.5.html
