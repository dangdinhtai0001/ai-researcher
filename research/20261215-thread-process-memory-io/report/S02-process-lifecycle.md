# S02 — Trạng thái và vòng đời tiến trình

## Mục tiêu học
- Mô tả được các trạng thái của tiến trình trên Linux và ý nghĩa của từng mã trong cột State.
- Phân tích được các chuyển đổi hợp lệ giữa runnable, running, sleeping, stopped và zombie.
- Áp dụng được mô hình trạng thái để chẩn đoán vì sao một tiến trình không chạy dù CPU còn trống.

## Tiền đề
- S01 — Chương trình, tiến trình và luồng: các mô hình thực thi: phân biệt tiến trình và luồng theo đơn vị tài nguyên và đơn vị lập lịch.

## Trực giác
Một tiến trình giống như nhân viên trong một tòa nhà công sở. Có người đang thực sự làm việc (running), có người đã sẵn sàng nhưng đang chờ được giao việc (runnable), có người tạm nghỉ vì đang chờ đồng nghiệp gửi tài liệu (sleeping), có người bị yêu cầu đứng yên để điều tra (stopped), và có người đã xong việc nhưng hồ sơ chưa được bàn giao nên vẫn còn treo tên trong danh sách (zombie). Điều quan trọng là các trạng thái này không phải nhãn trang trí: chúng quyết định ai được xếp vào hàng đợi lấy CPU và ai đang chờ một sự kiện. Khi hệ thống chậm, câu hỏi đầu tiên thường là: có bao nhiêu người thực sự sẵn sàng làm việc, và có bao nhiêu người đang treo ở trạng thái chờ.

## Cơ chế chi tiết

Trên Linux, trạng thái chuẩn của tiến trình gồm R (đang chạy hoặc sẵn sàng chạy), S (ngủ có thể đánh thức), D (ngủ không thể ngắt, thường chờ I/O), T/t (dừng bởi job control hoặc debugger), Z (zombie, đã kết thúc nhưng chưa được thu hồi) và X (dead); `/proc/<pid>/status` ghi trạng thái hiện tại ở trường State [C-S02-001]. Hai điều đáng chú ý trong bảng này. Thứ nhất, R gộp cả running lẫn runnable, nên từ một dòng State bằng R không thể biết tiến trình đang thực sự chiếm CPU hay chỉ đang chờ trong runqueue. Thứ hai, D khác S ở chỗ tín hiệu không thể ngắt nó, và Z không còn thực thi gì nhưng vẫn giữ một chỗ trong bảng process. Bảng mã này là ngôn ngữ chung giữa kernel, `ps` và người vận hành; đọc sai một mã là chẩn đoán sai hướng.

Vòng đời có thể hiểu qua hai hàng đợi. Khi một task trở nên runnable, nó được enqueue vào runqueue, nơi CFS dùng cây đỏ-đen sắp theo vruntime; khi không còn runnable thì dequeue. Các chuyển đổi chính gồm đánh thức khi sự kiện xảy ra, chiếm quyền ưu tiên khi có task thích hợp hơn, và block khi chờ I/O hoặc `wait()` [C-S02-003]. Cây đỏ-đen ở đây không phải chi tiết cài đặt vụn vặt: nó cho phép chọn task có vruntime nhỏ nhất trong thời gian logarit, đó chính là cách CFS xấp xỉ sự công bằng. Vì khóa sắp xếp là vruntime, thời điểm enqueue và dequeue quyết định thứ tự task được chọn; một chuyển trạng thái sai có thể làm sai cả thứ tự lập lịch chứ không chỉ sai một dòng thống kê.

xv6 minh họa cùng ý tưởng bằng mô hình tối giản hơn: các trạng thái RUNNING, RUNNABLE, SLEEPING, thêm ZOMBIE khi thoát, để scheduler biết xử lý ra sao và tránh chạy cùng một process trên hai CPU [C-S02-002] (chưa xác minh: chỉ có một nguồn độc lập). Trong xv6, `sleep()` đặt `p->state = SLEEPING` và nhường CPU, `wakeup(chan)` quét bảng process và đổi SLEEPING thành RUNNABLE, còn `yield()` đổi RUNNING thành RUNNABLE để scheduler chọn process khác [C-S02-004] (chưa xác minh: chỉ có một nguồn độc lập). Việc `wakeup` quét toàn bảng là lựa chọn đơn giản đổi lấy chi phí tuyến tính; kernel thật dùng cấu trúc dữ liệu tinh vi hơn nhưng ngữ nghĩa chuyển trạng thái vẫn tương tự.

Một ví dụ chuyển đổi cụ thể: gọi `read()` trên pipe rỗng. Luồng vào kernel, kiểm tra điều kiện dữ liệu, ngủ trên wait channel của pipe và nhường CPU; khi `pipewrite` ghi dữ liệu và gọi `wakeup`, luồng chuyển SLEEPING sang RUNNABLE và được xếp vào runqueue để trở lại user space với dữ liệu, còn vòng lặp quanh `sleep` phải kiểm tra lại điều kiện sau khi thức [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập). Chi tiết cuối cùng là bài học lớn: thức dậy không có nghĩa là điều kiện đã đúng, vì giữa lúc được đánh thức và lúc được chạy, một luồng khác có thể đã tiêu thụ dữ liệu.

Đánh đổi giữa runnable và sleeping là trọng tâm của thiết kế lập lịch. Giữ nhiều tác vụ runnable giúp CPU không nhàn rỗi nhưng tăng độ trễ mỗi tác vụ và chi phí chuyển ngữ cảnh; cho tác vụ ngủ giải phóng CPU cho việc khác nhưng nếu ngủ sai hoặc đánh thức trễ sẽ tăng latency. `schedstat` đo thời gian chạy, thời gian chờ runqueue và số timeslice để đánh giá đánh đổi này [C-S02-006] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, trạng thái không chỉ là thông tin mô tả mà còn là đầu vào của quyết định lập lịch: một tác vụ ở S không tranh CPU, một tác vụ ở R thì có. Vì vậy tối ưu hóa sai trạng thái ngủ có thể biến một hệ thống trông có vẻ nhàn rỗi thành hệ thống có độ trễ cao.

Hai trạng thái kết thúc cần phân biệt rõ. Bỏ qua zombie gây rò rỉ slot trong bảng process: tiến trình đã kết thúc nhưng cha chưa `wait` vẫn giữ PID, exit status và thông tin tài nguyên, có thể làm cạn bảng process; orphan, tức cha chết trước, được init hoặc subreaper gần nhất nhận nuôi và tự wait [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập). Zombie không tiêu CPU và không chiếm không gian địa chỉ, nhưng nó chiếm đúng thứ khan hiếm nhất trong một số hệ thống: một slot định danh.

Lịch sử giải thích vì sao bảng trạng thái Linux có nhiều mã đến vậy. Mô hình UNIX cổ điển xoay quanh running, runnable, sleeping, stopped và zombie; theo thời gian Linux bổ sung các mã chi tiết hơn như D cho uninterruptible sleep, I cho idle kernel thread, t cho tracing stop, cùng mô hình thread group, trong khi xv6 vẫn minh họa mô hình tối giản với `wakeup()` quét bảng process [C-S02-008] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi mã mới thường xuất phát từ một nhu cầu quan sát hoặc gỡ lỗi cụ thể chứ không phải từ một thiết kế tổng thể.

Vì luồng cũng là task, trạng thái có thể đọc ở hai mức. `/proc/<pid>/status` có trường State cho task đang được đọc, còn `/proc/<pid>/task/<tid>/status` báo trạng thái của từng luồng; `ps` phân biệt tiến trình và luồng bằng LWP/NLWP, và một tiến trình đa luồng có thể hiện Z nếu luồng chính đã thoát trong khi các luồng khác còn chạy [C-S02-009] (chưa xác minh: chỉ có một nguồn độc lập). Đây là cái bẫy quan sát điển hình: nhìn PID thấy Z và kết luận cả tiến trình đã chết, trong khi thực tế chỉ luồng chính đã thoát.

Các vấn đề còn mở cho thấy mô hình trạng thái chưa hoàn hảo. Dừng và tiếp tục luồng không có cơ chế chuẩn di động (các mã T/t chỉ quan sát được qua signal); các hệ điều hành khác nhau gán ý nghĩa khác cho cùng một mã (W không còn hợp lệ từ Linux 2.6); và trạng thái D không thể ngắt khiến `kill` không có hiệu lực ngay, vì kill chỉ đặt cờ để target tự thoát khi tới điểm an toàn, nên nó có thể tiếp tục chạy một lúc [C-S02-010] (chưa xác minh: chỉ có một nguồn độc lập).

## Ví dụ

Giả sử một tiến trình đơn luồng đọc từ một pipe chưa có dữ liệu. Trace quan sát được có dạng như sau. Ở thời điểm t0, tiến trình ở R vì đang chạy trong user space và gọi `read`. Ở t1, sau khi vào kernel và thấy pipe rỗng, nó ngủ trên wait channel của pipe: trạng thái chuyển sang S và CPU được nhường cho task khác. Ở t2, một tiến trình khác ghi vào pipe và gọi wakeup: trạng thái chuyển từ S sang R và task được đưa lại vào runqueue. Ở t3, scheduler chọn nó, kernel trả dữ liệu về user space. Toàn bộ chuỗi này khớp với mô tả trong [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập): ngủ khi điều kiện chưa thỏa, được đánh thức khi dữ liệu xuất hiện, và kiểm tra lại điều kiện sau khi thức.

Một trace thứ hai cho trạng thái kết thúc: giả sử tiến trình cha tạo con rồi không gọi `wait`. Khi con gọi `exit`, nó không biến mất ngay mà chuyển sang Z. `ps` vẫn hiển thị nó với mã Z và một PID cụ thể; slot trong bảng process vẫn bị giữ cho tới khi cha gọi `wait` hoặc chính cha kết thúc và orphan được init/subreaper nhận nuôi [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập). Nếu cứ lặp lại việc tạo con mà không wait, số zombie tăng dần và cuối cùng có thể làm cạn bảng process.

Ví dụ thứ ba minh họa khác biệt giữa quan sát theo tiến trình và theo luồng. Giả sử một tiến trình đa luồng có luồng chính gọi `pthread_exit` trong khi các luồng worker vẫn chạy. Đọc `/proc/<pid>/status` có thể thấy State bằng Z cho luồng chính, nhưng `/proc/<pid>/task/<tid>/status` của từng worker vẫn báo R hoặc S tùy hoạt động [C-S02-009] (chưa xác minh: chỉ có một nguồn độc lập). Kết luận rút ra: khi chẩn đoán, luôn xác định mình đang đọc trạng thái của task nào, và dùng `ps -L` để không bỏ lỡ các luồng còn sống.

## Sai lầm thường gặp
- Bỏ qua zombie vì cho rằng tiến trình đã kết thúc thì không còn ảnh hưởng. Thực tế zombie vẫn giữ slot bảng process, PID và exit status cho tới khi được wait [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập).
- Kiểm tra điều kiện trước khi ngủ nhưng không kiểm tra lại sau khi thức. Vòng lặp quanh sleep phải đánh giá lại điều kiện vì luồng khác có thể đã thay đổi trạng thái dữ liệu [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Kỳ vọng `kill` dừng tiến trình ngay lập tức. Kill chỉ đặt cờ; target chỉ thoát khi tới điểm an toàn, và trạng thái D có thể trì hoãn việc đó [C-S02-010] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: kể tên các mã trạng thái Linux R, S, D, T/t, Z, X và ý nghĩa của từng mã.
2. Vận dụng: một tiến trình hiện S nhưng CPU gần như rảnh. Nó đang chờ gì, và bạn cần thêm thông tin nào để phân biệt chờ I/O với chờ một sự kiện nội bộ?
3. Nhớ lại: trong xv6, `sleep`, `wakeup` và `yield` thay đổi trường state như thế nào?

## Đọc thêm
- proc_pid_status(5) — https://man7.org/linux/man-pages/man5/proc_pid_status.5.html
- ps(1) — https://man7.org/linux/man-pages/man1/ps.1.html
- CFS scheduler design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- xv6 riscv book, chương scheduling — https://mit-pdos.github.io/xv6-riscv-book/sched.html
- MIT 6.1810 lecture notes về coordination — https://pdos.csail.mit.edu/6.1810/2026/lec/l-coordination.txt
