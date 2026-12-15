# S03 — Process API: tạo, thay thế và thu hồi tiến trình

## Mục tiêu học
- Giải thích được ngữ nghĩa của `fork`, `execve` và `wait` trong vòng đời tiến trình.
- Phân tích được cơ chế copy-on-write khiến `fork` rẻ hơn so với việc chép toàn bộ bộ nhớ.
- Áp dụng được mẫu fork–exec–wait để tránh zombie và thu hồi tài nguyên đúng cách.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: mô tả các trạng thái và chuyển đổi hợp lệ, bao gồm trạng thái zombie.

## Trực giác
Hãy hình dung một văn phòng đang làm việc. `fork` giống như photocopy toàn bộ văn phòng trong nháy mắt: bản sao có đủ giấy tờ và đồ đạc, nhưng từ đó hai văn phòng độc lập, sửa bên này không thấy bên kia. `execve` giống như thuê lại đúng mặt bằng đó nhưng thay toàn bộ nhân sự và nội thất bằng một công ty mới: địa chỉ nhà vẫn thế, nhưng mọi thứ bên trong là chương trình khác. `wait` là thủ tục bàn giao khi công ty con đóng cửa: nếu không ai nhận biên lai, hồ sơ của nó vẫn treo ở quầy lễ tân. Ba thao tác này ghép thành một mô hình đơn giản nhưng đầy bẫy: tạo bản sao, thay nội dung, rồi thu hồi. Hiểu đúng từng bước là điều kiện để tránh cả rò rỉ tiến trình lẫn lỗi khó tái hiện trong chương trình đa luồng. Điểm tinh tế nhất là chi phí: bản photocopy chỉ thực sự tốn giấy khi có người bắt đầu viết lên đó, đúng như copy-on-write chỉ chép trang khi có ghi.

## Cơ chế chi tiết

Ba lời gọi chia nhau vòng đời của tiến trình. `fork` tạo tiến trình con là bản sao của cha; `execve` thay hình ảnh chương trình của tiến trình hiện tại bằng chương trình mới nhưng giữ nguyên PID; `wait`, `waitpid` và `waitid` chờ con đổi trạng thái và thu hồi tài nguyên của con đã kết thúc [C-S03-001]. Sự tách bạch này là một quyết định thiết kế UNIX: giữa `fork` và `execve`, tiến trình con có thể sửa bảng file descriptor, đổi thư mục làm việc, thiết lập pipe và redirection trước khi nạp chương trình mới. Nếu chỉ có một lời gọi gộp cả hai, những bước chuẩn bị đó sẽ phải đưa vào tham số, và API sẽ phình to.

`fork` không chép toàn bộ bộ nhớ của cha. Linux cài đặt nó bằng copy-on-write (xem chương S23): cha và con chia sẻ các trang vật lý được đánh dấu chỉ đọc; khi một bên ghi, page fault chép trang riêng cho bên đó. Chi phí ban đầu vì thế chỉ là sao bảng trang và tạo `task_struct` cho con, không phải chép dữ liệu [C-S03-002]. Đây là lý do `fork` vẫn dùng được trong các chương trình có không gian địa chỉ lớn: chi phí tỉ lệ với số trang được ghi sau đó, chứ không tỉ lệ với kích thước bộ nhớ được ánh xạ. Nhưng cũng chính vì chia sẻ trang mà ghi ở con không thấy ở cha, như đã nói ở chương S01. Mẫu fork–exec khai thác điểm này: nếu con gọi `execve` ngay, nó chưa ghi gì đáng kể, nên hầu như không có trang nào bị chép đôi.

Thu hồi tiến trình có ba biến thể với mức kiểm soát tăng dần. `wait` chờ bất kỳ con nào và tương đương `waitpid(-1, ...)`; `waitpid` chọn con theo PID hoặc process group và hỗ trợ `WNOHANG`, `WUNTRACED`, `WCONTINUED`; `waitid` dùng idtype như `P_PID`, `P_PGID`, `P_PIDFD`, `P_ALL`, trả thông tin chi tiết trong `siginfo_t` và có `WNOWAIT` để giữ con ở trạng thái waitable cho lần gọi sau [C-S03-007] (chưa xác minh: chỉ có một nguồn độc lập). Lựa chọn giữa chúng thường do nhu cầu quan sát quyết định: `waitpid` đủ cho shell và server thông thường, còn `waitid` hữu ích khi cần biết chính xác con đã dừng, tiếp tục hay thoát mà không tiêu thụ trạng thái đó.

Có hai cách viết mẫu tạo tiến trình. `fork` cộng `exec` linh hoạt vì mọi bước chuẩn bị giữa hai lời gọi đều làm được, nhưng phải chép bảng trang và trong chương trình đa luồng chỉ được gọi hàm async-signal-safe trước `exec`. `posix_spawn` gộp `fork` và `exec` với file action và attribute khai báo trước; từ glibc 2.24 nó dùng `clone(CLONE_VM|CLONE_VFORK)` nên nhẹ hơn cho trường hợp đơn giản, đổi lại chỉ hỗ trợ tập con chức năng và vẫn có thể thất bại sau khi đã trả về PID, khi con thoát với mã 127 [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập). Điểm cuối này quan trọng khi viết mã kiểm lỗi: PID trả về không đảm bảo chương trình con đã nạp thành công.

Thu hồi là nơi dễ mắc lỗi nhất. Quên `wait` sau khi con kết thúc để lại zombie giữ slot trong bảng process, PID và exit status; đặt `SIGCHLD` thành `SIG_IGN` hoặc dùng `SA_NOCLDWAIT` có thể tránh zombie, còn `system()` đã tự gọi `waitpid` nên không để lại zombie cho lệnh nó chạy [C-S03-005]. Điều này giải thích vì sao zombie thường xuất hiện ở các chương trình tự tay gọi `fork` mà quên xử lý tín hiệu hoặc quên `wait`: bản thân kernel không thể tự thu hồi exit status vì cha có thể cần đọc nó. Có ba chiến lược hợp lệ: wait đồng bộ ngay sau khi tạo con, xử lý `SIGCHLD` rồi wait trong handler hoặc vòng lặp, hoặc chủ động bỏ exit status bằng `SIG_IGN`/`SA_NOCLDWAIT` khi không cần. Mỗi chiến lược đổi một thứ lấy một thứ: wait đồng bộ đơn giản nhưng chặn cha, xử lý tín hiệu linh hoạt nhưng phức tạp, còn bỏ exit status nhẹ nhất nhưng mất thông tin chẩn đoán.

Việc xác định ai nhận nuôi orphan là một câu hỏi khó hơn tưởng tượng. Các vấn đề còn mở của việc thu hồi tiến trình gồm việc xác định ai nhận nuôi orphan, có thể là init, subreaper gần nhất, hay init của PID namespace cha, và việc PID namespace làm phức tạp quan sát và thu hồi vì một tiến trình có nhiều PID và không thể quay lại namespace cha. Subreaper, có từ Linux 3.4, giúp framework quản lý phiên nhưng không được con thừa kế qua `fork` [C-S03-008] (chưa xác minh: chỉ có một nguồn độc lập). Hệ quả thực tế: một container runtime muốn làm subreaper phải tự đăng ký ở đúng tiến trình, không thể dựa vào việc con cái sẽ tự thừa hưởng vai trò đó. Tương tự, khi gỡ lỗi một tiến trình bên trong container, PID nhìn thấy từ trong namespace khác với PID nhìn thấy từ ngoài, nên mọi so sánh PID giữa hai ngữ cảnh đều phải quy đổi trước.

Lịch sử của API này cho thấy nó tiến hóa từng phần. API tiến trình UNIX hình thành từ V6/V7, với `execve` chuẩn hóa cách kết thúc danh sách tham số và `fork`/`wait` được POSIX.1-1988 chuẩn hóa; `waitid` xuất hiện trên Linux từ 2.6.9; còn `vfork` từ 3.0BSD/4.3BSD dần bị POSIX.1-2008 loại bỏ để nhường chỗ cho `posix_spawn`, ra đời từ nhu cầu của hệ thống nhúng không MMU [C-S03-006] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi bổ sung phản ánh một môi trường mới: máy không MMU cần cách tạo tiến trình không đụng bảng trang, còn hệ thống hiện đại cần API quan sát chi tiết hơn.

## Ví dụ

Shell là ví dụ đầy đủ nhất của mẫu fork–exec–wait. Giả sử người dùng gõ một lệnh. Shell gọi `fork`; tiến trình con thiết lập redirection hoặc pipe rồi gọi `execve` chương trình lệnh; tiến trình cha dùng `waitpid` để lấy exit status [C-S03-003] (chưa xác minh: chỉ có một nguồn độc lập). xv6 minh họa cùng chuỗi này khi `init`/`sh` gọi `fork` và `exec` cho từng lệnh, còn `system(3)` đóng gói đúng mẫu `fork` cộng `execl("/bin/sh", "-c")` cộng `waitpid`. Trace khái niệm gồm bốn mốc: cha ở R gọi fork, con được tạo ở R, con gọi execve và nạp chương trình mới, cha gọi waitpid và có thể chuyển sang S cho tới khi con thoát. Nếu cha không wait, con sau khi thoát chuyển sang Z và giữ slot cho tới khi được thu hồi [C-S03-005].

Một ví dụ về bẫy `posix_spawn`: gọi `posix_spawn` với đường dẫn không tồn tại. Hàm có thể trả về 0 và một PID hợp lệ, nhưng chương trình con thất bại khi `exec` và thoát với mã 127 [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập). Người viết mã chỉ kiểm tra giá trị trả về sẽ tưởng lệnh đã chạy thành công. Cách đúng là vẫn phải `waitpid` và kiểm tra exit status, đúng như với `fork` cộng `exec`.

Một ví dụ về `waitid` với `WNOWAIT`: giả sử một supervisor muốn ghi log trạng thái con trước khi thu hồi nó. Với `waitid(P_PID, pid, &info, WEXITED | WNOWAIT)`, nó đọc được thông tin trong `siginfo_t` mà con vẫn ở trạng thái waitable; lần gọi sau không có `WNOWAIT` mới thực sự thu hồi [C-S03-007] (chưa xác minh: chỉ có một nguồn độc lập). Đây là khác biệt ngữ nghĩa quan trọng so với `waitpid`: đọc trạng thái và tiêu thụ trạng thái có thể tách rời.

## Sai lầm thường gặp
- Quên `wait` sau khi con kết thúc. Zombie giữ slot bảng process, PID và exit status; đặt `SIGCHLD` thành `SIG_IGN` hoặc dùng `SA_NOCLDWAIT` nếu không cần exit status [C-S03-005].
- Gọi hàm không async-signal-safe giữa `fork` và `exec` trong chương trình đa luồng. Chỉ các hàm async-signal-safe là hợp lệ trước khi `exec` [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng subreaper được con thừa kế. Nó không thừa kế qua `fork`, nên vai trò nhận nuôi orphan phải được thiết lập ở đúng tiến trình [C-S03-008] (chưa xác minh: chỉ có một nguồn độc lập).
- Bám vào `vfork` vì nghĩ nó nhanh hơn. `vfork` đã bị POSIX.1-2008 loại bỏ để nhường chỗ cho `posix_spawn`; mã mới nên dùng API được chuẩn hóa thay vì phụ thuộc hành vi cũ [C-S03-006] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: `fork`, `execve` và `waitpid` mỗi lời gọi thay đổi điều gì trong vòng đời tiến trình?
2. Vận dụng: một server tạo tiến trình con cho mỗi kết nối nhưng không wait. Sau vài giờ nó báo lỗi không tạo được tiến trình mới. Nguyên nhân nhiều khả năng nhất là gì, và hai cách khắc phục?
3. Vận dụng: bạn cần chạy một lệnh trong chương trình đa luồng mà không muốn lo các vấn đề sau `fork`. Bạn chọn API nào, và vẫn phải kiểm tra điều gì sau khi nó trả về?

## Đọc thêm
- fork(2) — https://man7.org/linux/man-pages/man2/fork.2.html
- execve(2) — https://man7.org/linux/man-pages/man2/execve.2.html
- wait(2) — https://man7.org/linux/man-pages/man2/wait.2.html
- posix_spawn(3) — https://man7.org/linux/man-pages/man3/posix_spawn.3.html
- pid_namespaces(7) — https://man7.org/linux/man-pages/man7/pid_namespaces.7.html
