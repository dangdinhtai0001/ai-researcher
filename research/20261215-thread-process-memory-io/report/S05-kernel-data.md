# S05 — Dữ liệu kernel theo tiến trình và luồng

## Mục tiêu học
- Mô tả được vai trò và nội dung của PCB, TCB cùng bảng ánh xạ tài nguyên dùng chung.
- Phân tích được cách Linux gộp PCB và TCB vào `task_struct` với các con trỏ tới tài nguyên chia sẻ.
- Đánh giá được đánh đổi giữa tách TCB khỏi PCB và gộp chúng, cùng các bẫy khi đọc trạng thái luồng.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: so sánh 1:1, N:1 và M:N theo khả năng song song và chi phí.

## Trực giác
Hãy hình dung một công ty có nhiều nhân viên. Khối điều khiển tiến trình, viết tắt là **PCB**, giống như hồ sơ pháp lý của công ty: mã số thuế, địa chỉ, tài khoản ngân hàng, danh sách tài sản. Khối điều khiển luồng, viết tắt là **TCB**, giống như hồ sơ cá nhân của từng nhân viên: lịch làm việc, kỹ năng, ngăn kéo riêng. Trong một mô hình lý tưởng, công ty có một hồ sơ pháp lý và mỗi nhân viên có một hồ sơ cá nhân trỏ về hồ sơ công ty. Nhưng Linux chọn cách khác: mỗi nhân viên có một hồ sơ riêng đầy đủ, trong đó các trường về công ty được chia sẻ qua con trỏ tới cùng một đối tượng. Hình ảnh này giải thích vì sao cùng một thao tác có thể ảnh hưởng một người hoặc cả công ty: tất cả phụ thuộc hồ sơ đó ghi trực tiếp dữ liệu hay chỉ trỏ tới một hồ sơ chung.

## Cơ chế chi tiết

Ở mức khái niệm, PCB chứa thông tin mức tiến trình như định danh, trạng thái, thông tin lập lịch, ngữ cảnh CPU, ngữ cảnh bộ nhớ, tài nguyên I/O, thống kê và thông tin bảo mật; TCB chứa ngữ cảnh thực thi riêng của luồng như thanh ghi, stack, signal mask, errno. Trong Linux, cả hai vai trò nằm trong `task_struct`, với các trường như `se.vruntime` cho lập lịch, `mm`, `files`, `signal`, và các trường Tgid/Pid/State; còn `struct proc` của xv6 gộp chúng với trapframe, context, kstack, state, lock và page table [C-S05-001]. Việc gộp không có nghĩa là mọi trường đều riêng cho từng luồng: nhiều trường trong `task_struct` chỉ là con trỏ tới cấu trúc dùng chung. Cách phân loại hữu ích là chia trường thành ba nhóm: dữ liệu thực thi riêng như thanh ghi và stack, dữ liệu nhóm chia sẻ như không gian địa chỉ và bảng file descriptor, và dữ liệu kernel quản lý như trạng thái lập lịch và thống kê.

Đó là điểm cốt lõi của mô hình dữ liệu Linux. Linux không có bảng liên kết kiểu PCB trỏ tới danh sách TCB: mỗi luồng là một `task_struct`, các `task_struct` trong cùng thread group liên kết qua TGID/TID, chia sẻ tài nguyên bằng con trỏ như `mm_struct`, `files_struct`, `signal_struct`, `nsproxy`, và mỗi task có mặt trong bảng task cùng các namespace mà nó tham gia [C-S05-002]. Nói cách khác, quan hệ tiến trình–luồng không phải quan hệ cha–con chứa đựng mà là quan hệ các sibling cùng trỏ tới những tài nguyên chung, với TGID làm khóa nhóm. Hệ quả là tạo luồng và tạo tiến trình dùng chung một cơ chế `clone`, chỉ khác bộ cờ; đó là lý do mô hình dữ liệu kernel không cần hai loại thực thể riêng.

Từ user space, mô hình đó quan sát được qua `/proc`. Có thể liệt kê luồng của một tiến trình bằng `ls /proc/<pid>/task`, mỗi thư mục con là một TID; đọc `/proc/<pid>/task/<tid>/status` cho từng luồng với các trường Tgid, Pid, State, Threads; và dùng `ps -L` để thấy cột LWP/NLWP. Thư mục task không còn nội dung nếu luồng chính đã kết thúc [C-S05-003] (chưa xác minh: chỉ có một nguồn độc lập). Giao diện này phản ánh trung thực cấu trúc bên dưới: mỗi thư mục con là một task, và các trường trong status cho biết task đó thuộc nhóm nào.

Việc tách TCB khỏi PCB hay gộp lại là một đánh đổi thật. Tách cho phép lập lịch độc lập từng luồng, tận dụng nhiều CPU và phục vụ mô hình M:N, nhưng phải giữ nhất quán dữ liệu chia sẻ như credentials, signal, file descriptor và tốn chi phí đồng bộ; gộp như xv6 đơn giản và ít tranh chấp nhưng mỗi process chỉ có một luồng user cộng một luồng kernel và không chạy song song nhiều luồng user trong cùng process [C-S05-004] (chưa xác minh: chỉ có một nguồn độc lập). Linux chọn điểm giữa: một cấu trúc duy nhất cho mỗi task, nhưng tách phần chia sẻ ra thành các đối tượng riêng được tham chiếu bằng con trỏ. Điểm giữa này không miễn phí: mỗi lần đọc một trường chia sẻ, kernel phải đi qua con trỏ, và mỗi lần thay đổi phải nghĩ tới các task khác đang nhìn cùng đối tượng.

Sự chia sẻ đó tạo ra những cái bẫy tinh vi khi đọc trạng thái. Lỗi phổ biến là tưởng errno chia sẻ giữa các luồng, trong khi errno là thread-local, hoặc đọc errno sau khi đã gọi hàm khác làm nó thay đổi. Một lỗi khác là tưởng credential và nice là thuộc tính per-process, trong khi kernel Linux giữ chúng per-thread: NPTL phải đồng bộ `setuid` cho mọi luồng bằng tín hiệu, và nice cũng theo từng thread dù POSIX nói per-process. Cuối cùng, bảng file descriptor, signal dispositions, umask và thư mục làm việc là chia sẻ, nên thao tác ở một luồng ảnh hưởng tất cả [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập). Ba nhóm này thường bị nhầm lẫn với nhau vì cùng nằm trong một `task_struct` nhưng có mức chia sẻ khác nhau.

Lịch sử của `task_struct` giải thích vì sao cấu trúc hiện tại phức tạp. Nó tiến hóa từ mô hình bảng process cố định kiểu UNIX/xv6 sang cấu trúc liên kết động, thêm con trỏ tới tài nguyên chia sẻ của thread group như `mm`, `files`, `signal`, namespace, thêm scheduling entity cho CFS/EEVDF, và các namespace; xv6 với mảng `proc[NPROC]` và các trường cốt lõi vẫn là phiên bản thu nhỏ minh họa cùng ý tưởng [C-S05-006] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi lần kernel cần một khái niệm mới, nó thường thêm một con trỏ hoặc một namespace thay vì tạo cấu trúc song song, và đó là nguồn gốc của độ phức tạp hiện nay. Hệ quả cho người đọc kernel là phải phân biệt trường nào là dữ liệu thật, trường nào là con trỏ tới đối tượng chia sẻ, và trường nào chỉ là cache thống kê.

So sánh trực tiếp Linux và xv6 làm rõ hai triết lý. Linux dùng `task_struct` cho mọi luồng với thread group chia sẻ tài nguyên qua con trỏ, cho phép đa luồng trong một tiến trình; xv6 dùng `struct proc` tĩnh trong mảng `proc[NPROC]`, mỗi process có một user thread và một kernel thread, chuyển ngữ cảnh qua scheduler thread và không hỗ trợ nhiều user-space thread trong một process [C-S05-007] (chưa xác minh: chỉ có một nguồn độc lập). xv6 không phải bản Linux thu nhỏ: nó là một lựa chọn thiết kế khác, tối ưu cho khả năng đọc hiểu thay vì cho khả năng mở rộng.

Các vấn đề còn mở nằm ở chỗ các tổ hợp cờ `clone` tạo ra không gian trạng thái chia sẻ rất lớn. Mỗi cờ tạo một tổ hợp khác nhau: `CLONE_NEWUSER` không kết hợp được với `CLONE_THREAD` hay `CLONE_FS`, `CLONE_NEWPID` không kết hợp được với `CLONE_THREAD`, nên dễ sinh lỗi bảo mật khi container hoặc checkpoint/restore tái tạo task. `clone3` ra đời để mở rộng có kiểm soát với tham số size, set_tid, cgroup, nhưng làm bề mặt API phức tạp hơn [C-S05-008] (chưa xác minh: chỉ có một nguồn độc lập).

## Ví dụ

Giả sử một tiến trình đa luồng có TGID 2000 và ba luồng. `ls /proc/2000/task` cho ba thư mục 2000, 2001, 2002. Với mỗi thư mục, `/proc/2000/task/<tid>/status` có các trường Tgid bằng 2000 cho cả ba, Pid lần lượt bằng 2000, 2001, 2002, State riêng cho từng luồng và Threads bằng 3 [C-S05-003] (chưa xác minh: chỉ có một nguồn độc lập). Cùng lúc, `ps -L -p 2000` hiển thị ba dòng với LWP trùng ba TID. Ví dụ này cho thấy Tgid là khóa nhóm còn Pid trong ngữ cảnh task chính là TID; đọc đúng cặp trường này là kỹ năng cơ bản khi điều tra tiến trình đa luồng.

Một ví dụ về cái bẫy chia sẻ: giả sử một luồng gọi `setuid` để hạ quyền. Vì kernel giữ credential per-thread, NPTL phải gửi tín hiệu để đồng bộ thay đổi sang mọi luồng; nếu chương trình tự tạo luồng bằng `clone` thô và bỏ qua bước đồng bộ, các luồng khác có thể vẫn giữ quyền cũ [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập). Ngược lại, nếu một luồng gọi `close` trên file descriptor, mọi luồng đều thấy descriptor đó đóng vì bảng fd là chia sẻ. Cùng một thao tác, hai mức ảnh hưởng khác nhau, tùy thuộc tài nguyên nằm ở đâu trong mô hình dữ liệu. Bài học rút ra: trước khi sửa bất kỳ trạng thái nào, hãy xác định nó thuộc nhóm per-thread, per-process hay shared, rồi mới quyết định có cần đồng bộ hay không.

Một ví dụ về so sánh Linux và xv6: trong xv6, `struct proc` nằm cố định trong mảng `proc[NPROC]`, nên số process tối đa được quyết định lúc biên dịch và mỗi process chỉ có một luồng; trong Linux, `task_struct` được cấp phát động và một tiến trình có thể chứa nhiều task [C-S05-007] (chưa xác minh: chỉ có một nguồn độc lập). Khi đọc mã xv6 để hiểu ý tưởng, cần nhớ rằng sự đơn giản ở đó đến từ việc bỏ qua đa luồng, chứ không phải vì mô hình dữ liệu Linux là thừa.

## Sai lầm thường gặp
- Coi errno là biến chung. Errno là thread-local; giá trị đọc được ở luồng này không phản ánh lỗi của luồng khác [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng Linux có bảng PCB trỏ tới danh sách TCB. Thực tế mỗi luồng là một `task_struct` và các task liên kết qua TGID/TID với tài nguyên chia sẻ bằng con trỏ [C-S05-002].
- Mặc định credential và nice là per-process như POSIX mô tả. Kernel Linux giữ chúng per-thread, nên cần đồng bộ khi thay đổi [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: PCB và TCB khác nhau ở loại thông tin nào, và trong Linux chúng nằm ở đâu?
2. Vận dụng: một luồng gọi `setuid` rồi một luồng khác kiểm tra quyền. Kết quả có thể khác nhau ở đâu, và vì sao?
3. Nhớ lại: kể tên các trường của `task_struct` dùng để chia sẻ tài nguyên giữa các luồng trong cùng thread group.

## Đọc thêm
- clone(2) — https://man7.org/linux/man-pages/man2/clone.2.html
- gettid(2) — https://man7.org/linux/man-pages/man2/gettid.2.html
- proc_pid_task(5) — https://man7.org/linux/man-pages/man5/proc_pid_task.5.html
- xv6 riscv book, chương scheduling — https://mit-pdos.github.io/xv6-riscv-book/sched.html
- CFS scheduler design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- credentials(7) — https://man7.org/linux/man-pages/man7/credentials.7.html
