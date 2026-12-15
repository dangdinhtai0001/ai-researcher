# S30 — Tài nguyên hệ thống và chủ sở hữu

## Mục tiêu học
- Phân loại được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- Giải thích được vì sao nhiều fd có thể trỏ cùng một open file description và hệ quả của việc chia sẻ đó.
- Áp dụng được quy ước đóng tài nguyên đúng chỗ để tránh rò rỉ, race và cạn giới hạn.

## Tiền đề
- S03 — Process API: tạo, thay thế và thu hồi tiến trình: Giải thích được ngữ nghĩa của fork, exec, wait; SIGCHLD và thu hồi zombie/orphan.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- S13 — Khóa: spinlock, mutex và futex: Giải thích được cách dựng spinlock/mutex từ atomic, vai trò futex và nhu cầu memory barrier.
- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.

## Trực giác
Hãy hình dung mỗi tiến trình là một văn phòng có tủ hồ sơ riêng. **File descriptor** không phải là hồ sơ, mà là số ngăn trong tủ; mở một file là cấp một ngăn trỏ tới một hồ sơ thật nằm ở kho chung. Hai ngăn có thể trỏ cùng một hồ sơ, và lúc đó cả hai cùng thấy con trỏ đọc dịch khi một bên đọc. Đóng một ngăn không có nghĩa là hủy hồ sơ: hồ sơ chỉ bị hủy khi ngăn cuối cùng đóng lại. Chủ sở hữu tài nguyên, vì thế, không phải là con số fd, mà là tập hợp những ngăn cùng trỏ tới một đối tượng ở kho. Và tủ có sức chứa hữu hạn: hết ngăn thì mọi yêu cầu mở mới đều bị từ chối, dù kho phía sau còn rộng.

## Cơ chế chi tiết
Tài nguyên hệ thống là các đối tượng hữu hạn được cấp cho tiến trình, gồm file descriptor cho tệp, socket, pipe, epoll, cùng bộ nhớ, khóa và luồng; chủ sở hữu là đơn vị chịu trách nhiệm giải phóng, thường là tiến trình hoặc kernel object [C-S30-001]. Cách nghĩ theo chủ sở hữu giúp trả lời câu hỏi khó nhất của chương: ai đóng tài nguyên này và đóng khi nào.

Đối tượng trung tâm là fd. fd là chỉ số vào bảng file descriptor của tiến trình và trỏ tới một open file description; qua dup hoặc fork, nhiều fd có thể trỏ cùng open file description và chia sẻ file offset lẫn status flags [C-S30-002]. Nói cách khác, offset không nằm trong fd mà nằm trong đối tượng được chia sẻ, nên hai fd cùng trỏ một đối tượng sẽ đọc tiếp nhau thay vì đọc lại từ đầu.

dup tạo fd mới trỏ cùng open file description, chia sẻ file offset và status flags nhưng không chia sẻ fd flags như close-on-exec; dup2 và dup3 chuyển fd đích atomically, đóng fd đích cũ trước khi tái dùng [C-S30-005]. fork sao chép bảng fd của cha sang con; mỗi fd con trỏ cùng open file description với fd cha tương ứng nên cha và con chia sẻ offset, status flags và thuộc tính signal-driven I/O [C-S30-006]. Vì thế, chương trình fork+exec phải đóng các fd không cần ở child, nếu không reference sẽ bị giữ lâu hơn dự kiến.

close chỉ giải phóng open file description khi fd cuối cùng trỏ tới nó bị đóng; nếu file đã unlink thì việc đóng fd cuối cùng mới xóa file [C-S30-007]. Mỗi tiến trình có giới hạn tài nguyên: RLIMIT_NOFILE giới hạn fd tối đa, vượt sẽ nhận EMFILE, và RLIMIT_NPROC giới hạn số thread/process theo user; các giới hạn này được fork thừa kế và giữ qua exec [C-S30-003]. Hai nhận định này chưa xác minh vì dựa trên man page kernel.

Rò rỉ fd xảy ra khi nhánh lỗi bỏ qua close hoặc cleanup: mỗi fd chiếm một slot trong RLIMIT_NOFILE, chạm trần thì mọi open, socket, accept hay dup trả EMFILE, đó là lý do chương trình dùng cleanup tập trung kiểu goto out hoặc RAII [C-S30-013]. Khi cần dọn hàng loạt, close_range đóng toàn bộ fd trong khoảng bằng một syscall thay vì liệt kê /proc/self/fd và close từng cái; CLOSE_RANGE_UNSHARE tránh race với thread khác chia sẻ bảng fd, hữu ích trước exec hoặc khi dọn dẹp [C-S30-014]. Không được retry close() sau lỗi vì fd đã được giải phóng sớm và có thể bị thread khác tái sử dụng; muốn biết lỗi I/O hãy fsync trước close [C-S30-015]. Trong tiến trình đa luồng, close fd khi thread khác đang dùng có thể gây race vì số fd được tái sử dụng; trên Linux, syscall I/O đang block giữ reference tới open file description nên nó có thể hoàn tất sau close, nhưng không thể đoán fd nào sẽ được cấp lại [C-S30-011]. socket() và accept() trả fd mới, thấp nhất còn trống; dùng SOCK_CLOEXEC và SOCK_NONBLOCK ngay khi tạo tránh race fcntl với fork+exec, còn accept4 cho phép đặt các flag này cho socket kết nối [C-S30-012]. Bốn nhận định về close_range, retry close, race đa luồng và SOCK_CLOEXEC chưa xác minh vì dựa trên man page của kernel.

Việc quan sát tài nguyên cũng đi qua /proc. Có thể liệt kê tài nguyên của tiến trình qua /proc/<pid>/fd: mỗi entry là symlink tới file thật, với pipe hoặc socket là type:[inode] và fd ẩn danh là anon_inode:file-type; lsof hiển thị cùng thông tin này [C-S30-008]. /proc/<pid>/fdinfo/<fd> cho biết thêm pos, flags, mnt_id, ino và thông tin đặc thù loại fd như epoll hiển thị các tfd/events, eventfd hiển thị counter, timerfd hiển thị clockid/ticks; đây là công cụ hữu ích khi debug rò rỉ [C-S30-009]. Hai nhận định này chưa xác minh vì dựa trên man page proc_pid_fd và proc_pid_fdinfo.

Bối cảnh lịch sử thiết kế của mô hình fd bắt đầu từ bảng mô tả mở dùng chung của UNIX, được chuẩn hóa qua POSIX; dup2 có từ 4.3BSD/SVr4, còn dup3 và close_range là bổ sung muộn hơn, close_range lấy ý tưởng từ FreeBSD [C-S30-016]. Cơ chế anon_inode cho thấy mô hình này tiếp tục mở rộng: nhiều loại tài nguyên kernel như epoll, eventfd, timerfd được biểu diễn qua cùng một con số fd, đến mức /proc/pid/fd liệt kê chúng như file [C-S30-017]. Câu hỏi thiết kế xuyên suốt là làm sao user space cầm một con số nhỏ mà không thấy địa chỉ kernel: fd là chỉ số vào bảng per-process trỏ tới open file description, còn handle Windows là chỉ số vào bảng handle per-process trỏ tới object kernel, và object đó có thể được nhiều handle chia sẻ, nên cả hai đều là indirection qua bảng [C-S30-018]. Khác biệt chính là fd mang ngữ nghĩa file, offset và flags trong open file description theo quy ước POSIX, còn handle Windows tổng quát hơn, áp cho mọi loại object như thread, event hay registry key, với quyền truy cập gắn lúc mở [C-S30-019]. Bốn nhận định này chưa xác minh vì dựa trên man page và tài liệu Microsoft.

Với async I/O, vòng đời tài nguyên tách khỏi vòng đời request. Với io_uring, đóng fd của application không tự hủy request đang chờ vì io_uring giữ reference riêng cho mỗi request; muốn dừng phải cancel tường minh, và không phải operation nào cũng cancel được, disk I/O đã submit thường không [C-S30-020]. Cancellation là inherently racy: giữa lúc submit cancel và lúc kernel xử lý, request đích có thể đã hoàn tất, lỗi, hoặc không còn cancelable; ứng dụng phải xử lý mọi kết quả như 0, -ENOENT, -EALREADY hay -ECANCELED thay vì giả định hủy thành công [C-S30-021]. io_uring giữ reference tới file cho request đang chờ, nên vòng đời fd và request tách rời nhau; điều này buộc ứng dụng async phải định nghĩa giao thức sở hữu rõ ràng, khi nào đóng fd và khi nào chờ CQE, và đây vẫn là vấn đề quản lý tài nguyên còn mở [C-S30-022]. Ba nhận định này chưa xác minh vì dựa trên man page io_uring.

Chia sẻ fd có hai mặt. Chia sẻ fd giúp cha con phối hợp I/O qua pipe hay socket và giảm số fd mở, nhưng vì chia sẻ offset nên lseek hay read của bên này ảnh hưởng bên kia; đóng sớm tránh rò rỉ và chạm giới hạn nhưng có thể cắt I/O đang chờ [C-S30-010]. Ngay cả câu hỏi nền tảng cũng đáng nhớ: bài đọc xv6 đặt câu hỏi fd số nguyên thực sự trỏ tới gì khi open() trả về, nhấn mạnh fd là chỉ mục vào bảng do kernel quản lý chứ không phải bản thân file [C-S30-004]. Hai nhận định này chưa xác minh vì dựa trên man page và tài liệu khóa học.

## Ví dụ
Trace một rò rỉ fd trong daemon. Vòng lặp accept một kết nối, xử lý, nhưng nhánh lỗi return mà không close. Mỗi vòng lặp rò một slot; khi chạm RLIMIT_NOFILE, accept trả EMFILE và daemon ngừng nhận kết nối mới dù CPU còn rảnh [C-S30-013] [C-S30-003]. Bạn xác nhận bằng cách đếm entry trong /proc/<pid>/fd, thấy số fd tăng đều theo thời gian, và fdinfo cho thấy các socket còn treo ở trạng thái mở [C-S30-008] [C-S30-009]. Cách sửa điển hình là cleanup tập trung ở một nhãn out hoặc RAII, và nếu cần dọn trước exec thì dùng close_range với CLOSE_RANGE_UNSHARE [C-S30-014]. Các chi tiết về /proc và close_range trong ví dụ này chưa xác minh vì dựa trên man page.

Một trace khác là chia sẻ offset sau fork. Cha mở file, đọc 100 byte đầu rồi fork; child đọc tiếp từ fd của nó và nhận byte thứ 101 chứ không phải từ đầu, vì fd cha và con trỏ cùng open file description [C-S30-006]. Nếu muốn child đọc độc lập, child phải tự open lại file thay vì thừa hưởng fd. Điều tương tự xảy ra với dup trong cùng tiến trình: hai fd chia sẻ offset nên đọc xen kẽ sẽ nối tiếp nhau, còn close-on-exec là thuộc tính riêng của từng fd chứ không đi theo đối tượng chung [C-S30-005]. Chuỗi ví dụ này cho thấy chủ sở hữu thật là open file description chứ không phải con số fd [C-S30-002].

## Sai lầm thường gặp
- Retry close() sau khi nó trả lỗi. fd đã được giải phóng và có thể bị thread khác tái sử dụng [C-S30-015], chưa xác minh vì dựa trên man page.
- Quên close ở nhánh lỗi, rồi chỉ thấy triệu chứng EMFILE ở nơi khác [C-S30-013].
- Nghĩ close xóa file. File đã unlink chỉ bị xóa khi fd cuối cùng đóng [C-S30-007], chưa xác minh.
- Đóng fd io_uring rồi tưởng request đang chờ bị hủy theo [C-S30-020], chưa xác minh.
- Close fd trong thread này khi thread khác đang đọc/ghi, gây race vì số fd được tái sử dụng [C-S30-011], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: fd, open file description và file on-disk khác nhau ở điểm nào?
2. Vận dụng: một tiến trình fork rồi exec, và child vô tình giữ socket của cha. Hậu quả là gì và sửa thế nào?
3. Nhớ lại: vì sao không được retry close() sau lỗi?
4. Vận dụng: dịch vụ dùng io_uring bị rò tài nguyên dù đã close fd. Bạn kiểm tra gì tiếp theo?
5. Nhớ lại: vì sao hai fd tạo bằng dup lại chia sẻ file offset?

## Đọc thêm
- man7, close(2): https://man7.org/linux/man-pages/man2/close.2.html (T1)
- man7, dup(2): https://man7.org/linux/man-pages/man2/dup.2.html (T1)
- man7, fork(2): https://man7.org/linux/man-pages/man2/fork.2.html (T1)
- man7, getrlimit(2): https://man7.org/linux/man-pages/man2/getrlimit.2.html (T1)
- man7, proc_pid_fd(5): https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html (T1)
- man7, io_uring_cancelation(7): https://man7.org/linux/man-pages/man7/io_uring_cancelation.7.html (T1)
