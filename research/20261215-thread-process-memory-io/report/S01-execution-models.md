# S01 — Chương trình, tiến trình và luồng: các mô hình thực thi

## Mục tiêu học
- Phân biệt được chương trình, tiến trình và luồng theo đơn vị tài nguyên mà mỗi khái niệm sở hữu.
- Phân tích được vì sao trên Linux luồng và tiến trình cùng dựa trên một cơ chế tạo task nhưng khác nhau ở mức chia sẻ tài nguyên.
- Đánh giá được đánh đổi giữa mô hình nhiều tiến trình và nhiều luồng trong cùng một ứng dụng.

## Tiền đề
- Không có.

## Trực giác
Hãy hình dung một nhà máy. Bản vẽ kỹ thuật là chương trình: nó mô tả cách lắp ráp nhưng chưa tiêu tốn mét vuông đất nào. Khi nhà máy được xây và vận hành, ta có tiến trình: một thực thể chiếm mặt bằng riêng, có địa chỉ riêng và hàng rào riêng. Bên trong nhà máy là nhiều dây chuyền sản xuất: đó là các luồng. Các dây chuyền dùng chung nhà xưởng, kho nguyên liệu và hệ thống điện, tức heap, biến toàn cục và bảng file descriptor, nhưng mỗi dây chuyền có băng tải và người vận hành riêng, tức stack và thanh ghi. Một dây chuyền kẹt không nhất thiết làm cả nhà máy dừng, nhưng nếu nó kẹt trong khi đang giữ chìa khóa kho chung thì cả nhà máy có thể đứng. Hình ảnh này dẫn tới câu hỏi trung tâm của chương: tài nguyên nào thuộc về ai, và ai là đơn vị mà bộ lập lịch thực sự nhìn thấy. Khi trả lời được hai câu đó, mọi so sánh giữa tiến trình và luồng trở nên có hệ thống thay vì dựa vào trực giác mơ hồ.

## Cơ chế chi tiết

Ở mức định nghĩa, chương trình là hình ảnh thực thi tĩnh nằm trên đĩa; tiến trình là chương trình đang chạy với không gian địa chỉ riêng; luồng là đơn vị thực thi bên trong tiến trình. Các luồng chia sẻ bộ nhớ toàn cục và heap, nhưng mỗi luồng có stack và ngữ cảnh thanh ghi riêng [C-S01-001]. Đây không phải ba mức kế thừa mà là ba cách nhìn: một chương trình có thể sinh nhiều tiến trình, một tiến trình có thể chứa một hoặc nhiều luồng, và chính luồng mới là thứ thực thi lệnh. Hệ quả thực tiễn là khi nói về tài nguyên, câu hỏi đúng là tài nguyên đó gắn với tiến trình hay với luồng; khi nói về lập lịch, câu hỏi đúng là đơn vị nào được xếp hàng chờ CPU.

Trên Linux, ranh giới giữa tiến trình và luồng mỏng hơn nhiều giáo trình mô tả. Mỗi luồng là một task được tạo bằng `clone(2)`, và bộ lập lịch CFS lập lịch từng task như một scheduling entity chứ không lập lịch cả nhóm luồng như một đơn vị [C-S01-002]. Đơn vị lập lịch vì thế không phải tiến trình mà là task; hai luồng của cùng một tiến trình có thể chạy trên hai CPU khác nhau mà kernel không cần biết chúng thuộc cùng một chương trình.

Vì mỗi luồng là một task, Linux dùng một `task_struct` cho mỗi luồng. Các luồng trong cùng nhóm chia sẻ TGID, chính là giá trị `getpid()` trả về, trong khi mỗi luồng có TID riêng do `gettid()` trả về; giao diện `/proc/<pid>/task/<tid>` cho phép quan sát từng luồng [C-S01-003]. Hai khái niệm định danh cùng tồn tại: TGID trả lời câu hỏi thuộc tiến trình nào, TID trả lời câu hỏi là luồng nào. Đó là lý do một tiến trình đa luồng hiện ra như một cây thư mục trong `/proc`, và cũng là lý do các công cụ như `ps -L` phải in thêm cột LWP: nếu chỉ in PID, người đọc sẽ thấy một dòng duy nhất và bỏ lỡ các luồng bên trong.

Ở mức chuẩn POSIX, sự chia sẻ được quy định theo từng thuộc tính chứ không theo nhãn tiến trình hay luồng. Các thuộc tính process-wide mà mọi luồng chia sẻ gồm PID, parent PID, process group và session, terminal điều khiển, UID/GID, bảng file descriptor, signal dispositions, umask, thư mục làm việc và resource limits. Các thuộc tính per-thread gồm `pthread_t`, signal mask, errno, alternate signal stack, chính sách và độ ưu tiên lập lịch; trên Linux, capabilities và affinity cũng là per-thread [C-S01-004] (chưa xác minh: chỉ có một nguồn độc lập). Bảng phân loại này là công cụ thực dụng nhất khi gỡ lỗi: khi một thay đổi ở luồng này bất ngờ ảnh hưởng luồng khác, hãy tra xem thuộc tính đó nằm ở cột chia sẻ hay cột riêng.

Cơ chế chia sẻ đó được hiện thực bằng các cờ `clone`. `CLONE_VM` chia sẻ không gian địa chỉ, `CLONE_FILES` chia sẻ bảng file descriptor, `CLONE_SIGHAND` chia sẻ bảng signal handler, `CLONE_THREAD` đặt task vào cùng thread group, và các cờ `CLONE_NEW*` tạo namespace mới như PID, mount, network hay user cho tiến trình con [C-S01-005] (chưa xác minh: chỉ có một nguồn độc lập). Nhìn theo cách này, tiến trình và luồng không phải hai loại thực thể khác nhau mà là hai điểm trên cùng một phổ: một lần `clone` với đầy đủ cờ chia sẻ cho ta luồng, một lần `clone` không chia sẻ gì cho ta tiến trình độc lập kiểu truyền thống, và các tổ hợp ở giữa cho những mức chia sẻ tùy biến.

Một trục phân loại khác là ai nhìn thấy luồng. Luồng user-space do thư viện tự chuyển ngữ cảnh nên nhanh, nhưng kernel không thấy từng luồng: một luồng bị block trong system call chặn cả nhóm, và các luồng không chạy song song trên nhiều nhân. Với luồng kernel-space như NPTL 1:1 trên Linux, mỗi luồng là thực thể kernel lập lịch được nên chạy song song được, đổi lại chuyển ngữ cảnh tốn chi phí vào kernel [C-S01-011] (chưa xác minh: chỉ có một nguồn độc lập). Đánh đổi này là gốc rễ của nhiều quyết định thiết kế về sau, từ chọn thư viện luồng đến chọn runtime ngôn ngữ: thư viện muốn giữ chuyển ngữ cảnh ở user space, còn kernel muốn thấy đủ thông tin để lập lịch công bằng giữa các luồng.

Lịch sử Linux minh họa rõ quá trình tiến hóa đó. Trước 2.4, luồng chỉ là trường hợp đặc biệt của tiến trình và một luồng không thể `wait` cho con của luồng khác; LinuxThreads không chia sẻ PID đúng chuẩn POSIX; NPTL, từ glibc 2.3.2 và cần Linux 2.6, là mô hình 1:1 khớp POSIX hơn và dùng futex để đồng bộ [C-S01-010] (chưa xác minh: chỉ có một nguồn độc lập). Điểm đáng học không phải niên đại mà là áp lực thiết kế: chuẩn POSIX buộc mọi thứ trong một tiến trình phải chia sẻ một số định danh và thuộc tính, trong khi hiệu năng lại đòi hỏi đơn vị lập lịch mịn hơn.

Sự khác biệt về đơn vị tài nguyên dẫn trực tiếp đến đánh đổi khi thiết kế ứng dụng. Nhiều tiến trình có không gian địa chỉ riêng nên lỗi bộ nhớ được cô lập, nhưng trao đổi dữ liệu phải qua IPC như pipe; nhiều luồng chia sẻ heap và biến toàn cục nên trao đổi nhanh nhưng phải tự đồng bộ, và bộ nhớ của tiến trình con sau `fork` là bản sao tách biệt nên ghi ở con không thấy ở cha [C-S01-007] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, mô hình nhiều tiến trình mua sự cô lập bằng chi phí liên lạc, còn mô hình nhiều luồng mua tốc độ liên lạc bằng chi phí đồng bộ. Không có lựa chọn nào miễn phí: cái giá của cô lập là dữ liệu phải đi qua biên giới địa chỉ, còn cái giá của chia sẻ là mọi truy cập đồng thời phải được phối hợp.

Các vấn đề còn mở của mô hình thực thi vẫn xoay quanh chính các trục trên: chi phí bộ nhớ vì mỗi luồng cần stack riêng, chi phí chuyển ngữ cảnh khi số luồng tăng, sự phối hợp kernel-thư viện trong mô hình M:N với scheduler activations hoặc một kernel thread cho mỗi user thread, và tính tiện lợi của luồng so với lập trình hướng sự kiện hoặc máy trạng thái [C-S01-012] (chưa xác minh: chỉ có một nguồn độc lập). Đó là lý do các ngôn ngữ hiện đại vẫn thử nghiệm nhiều mô hình song song: không có một đáp án tối ưu cho mọi tải.

## Ví dụ

Ví dụ 1: đọc cấu trúc luồng từ /proc. Giả sử một tiến trình có TGID 1000 và ba luồng. Lệnh `ls /proc/1000/task` trả về ba thư mục con 1000, 1001, 1002, mỗi thư mục là TID của một luồng; `ps -L -p 1000` hiển thị ba dòng với cột LWP trùng các TID đó và NLWP bằng 3, còn ký tự `l` trong cột STAT đánh dấu tiến trình đa luồng dùng `CLONE_THREAD` [C-S01-006] (chưa xác minh: chỉ có một nguồn độc lập). Các con số ở đây chỉ là minh họa cách đọc; điều quan trọng là cùng một thực thể vừa có một danh tính nhóm (TGID) vừa có nhiều danh tính thành viên (TID). Cột LWP lặp lại TID vì mỗi dòng ps -L tương ứng đúng một luồng, còn NLWP là tổng số luồng của tiến trình; nhờ vậy chỉ một lệnh là đủ để biết tiến trình đang có bao nhiêu luồng và mỗi luồng mang định danh nào.

Ví dụ 2: fork trong chương trình đa luồng. Một chương trình bốn luồng, luồng thứ hai gọi `fork`. Trong tiến trình con chỉ còn luồng đã gọi `fork`, và luồng đó chỉ được gọi các hàm async-signal-safe cho tới khi gọi `execve`; `execve` thay toàn bộ hình ảnh bộ nhớ và hủy mọi luồng khác, nên mẫu fork rồi exec ngay là cách dùng an toàn [C-S01-008] (chưa xác minh: chỉ có một nguồn độc lập). Quy tắc này không phải hình thức: nó mô tả chính xác trạng thái hợp lệ duy nhất của con sau `fork` trong chương trình đa luồng. Nếu con cần làm nhiều việc trước khi exec, hãy làm chúng ở cha trước khi fork hoặc sau exec ở chương trình mới, thay vì chen vào cửa sổ hẹp giữa hai lời gọi.

## Sai lầm thường gặp
- Coi errno là biến chung giữa các luồng. Thực tế errno là per-thread nên không chia sẻ giữa các luồng, trong khi biến toàn cục và heap là chia sẻ; các thuộc tính như bảng file descriptor, signal dispositions và credentials lại dùng chung nên thay đổi ở một luồng ảnh hưởng cả tiến trình [C-S01-009] (chưa xác minh: chỉ có một nguồn độc lập).
- Kỳ vọng luồng user-space chạy song song trên nhiều nhân. Kernel không thấy từng luồng trong mô hình N:1, nên một system call blocking của một luồng chặn cả nhóm [C-S01-011] (chưa xác minh: chỉ có một nguồn độc lập).
- Gọi hàm không async-signal-safe giữa fork và exec. Sau `fork`, con chỉ còn một luồng và phải ở lại vùng hàm an toàn cho tới `execve` [C-S01-008] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: TGID và TID khác nhau ở điểm nào, và mỗi giá trị do hàm nào trả về?
2. Vận dụng: một dịch vụ cần cô lập lỗi bộ nhớ giữa các tác vụ nhưng vẫn muốn trao đổi dữ liệu lớn thường xuyên. Bạn chọn nhiều tiến trình hay nhiều luồng, và cái giá phải trả là gì?
3. Nhớ lại: nêu ba thuộc tính process-wide và ba thuộc tính per-thread theo POSIX.

## Đọc thêm
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
- clone(2) — https://man7.org/linux/man-pages/man2/clone.2.html
- MIT 6.1810 lecture notes về luồng — https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt
- proc_pid_task(5) — https://man7.org/linux/man-pages/man5/proc_pid_task.5.html
