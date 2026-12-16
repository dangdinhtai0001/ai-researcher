# S02 — Vòng đời process: fork, exec, wait, exit

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S01 đã phân biệt process với thread theo tài nguyên chia sẻ và đơn vị lập lịch; chương này đi tiếp vào bên trong một process để hỏi nó được sinh ra, biến hình, kết thúc và thu hồi ra sao. Bốn thao tác **fork**, **exec**, exit và wait tạo thành một chuỗi chuyển trạng thái có chủ đích, và mỗi trạng thái trung gian đều để lại chi phí: một process đã exit vẫn có thể giữ chỗ trong process table, một bản sao bộ nhớ vừa tạo vẫn tồn tại cho đến khi exec thay toàn bộ ảnh chương trình. Vì thế câu hỏi trung tâm không phải process chết khi nào, mà là tài nguyên nào còn lại sau khi nó chết.

## Câu hỏi của nhánh

Điều gì khiến một process đã kết thúc vẫn chiếm tài nguyên, và tài nguyên đó thực sự được thu hồi ở bước nào của chuỗi fork, exec, exit, wait? Nhánh này trả lời bằng cách đi qua từng chuyển trạng thái, tách phần kernel thu hồi ngay khỏi phần còn treo, rồi so sánh chi phí của các lựa chọn thay thế cho fork+exec.

## Phân tích chi tiết

### fork sao chép những gì và chia sẻ những gì?

fork() tạo process con bằng cách nhân bản process đang gọi: cha và con chạy trong hai không gian địa chỉ riêng biệt nhưng nội dung giống nhau ngay sau fork, nên ghi bộ nhớ ở bên này không ảnh hưởng bên kia [C-S02-001]. Giá trị trả về là hợp đồng phân nhánh: cha nhận PID của con, con nhận 0, còn −1 báo lỗi và khi đó không có process con nào được tạo [C-S02-002]. Chính hợp đồng này cho phép cùng một đoạn mã chạy hai vai, và cũng là nguồn của lỗi kinh điển: quên kiểm tra nhánh con khi exec thất bại.

Ranh giới giữa hai thực thể mỏng hơn tên gọi trên Linux. Từ glibc 2.3.3, fork() của NPTL chỉ là clone(2) với cờ tương đương SIGCHLD, và kernel coi thread là process tạo bằng clone, khác mô hình thread là thực thể riêng của nhiều hệ điều hành khác [C-S02-032]. Hệ quả là fork trong chương trình đa luồng không tạo bản sao đa luồng: con chỉ có đúng một thread (thread gọi fork) nhưng thừa hưởng toàn bộ không gian địa chỉ, kể cả các khóa mà thread khác có thể đang giữ [C-S02-025]. Vì không còn thread nào để nhả các khóa đó, con chỉ được gọi hàm async-signal-safe cho đến khi exec [C-S02-025].

### exec thay đổi không gian địa chỉ ra sao?

execve() không sửa process tại chỗ mà thay hẳn chương trình đang chạy: nó nạp chương trình mới, khởi tạo lại stack, heap và các segment dữ liệu, và nếu thành công thì không bao giờ trả về; chỉ khi lỗi nó mới trả −1 [C-S02-003]. Điểm dễ nhầm là exec không tạo process mới: PID và nhiều thuộc tính của process gọi vẫn giữ nguyên, chỉ ảnh chương trình đổi, nên cách nói exec một process mới là gây nhầm lẫn [C-S02-004]. Vòng đời chuẩn vì thế là fork để có thực thể mới rồi exec để thực thể đó khoác chương trình khác, chứ không phải hai cách song song để tạo process.

Thất bại của exec là nhánh nguy hiểm nhất. execve trả quyền điều khiển lại chương trình cũ, nên nếu con không kiểm tra lỗi rồi exit, nó tiếp tục chạy mã của cha với trạng thái không mong muốn [C-S02-027]. Đây là lý do mọi mẫu spawn đúng đều có bước kiểm tra ngay sau execve.

Các biến thể nằm trên trục chi phí và độ an toàn. vfork rất nhanh vì không sao chép không gian địa chỉ, nhưng con dùng chung bộ nhớ và stack với cha, cha bị treo tới khi con gọi _exit hoặc exec, và con chỉ được làm rất ít việc [C-S02-022]. Trên Linux, điều đó được cài đặt tường minh: fork tương đương clone(SIGCHLD) qua NPTL, vfork tương đương clone(CLONE_VM|CLONE_VFORK|SIGCHLD), còn posix_spawn dùng clone(CLONE_VM|CLONE_VFORK) từ glibc 2.24 [C-S02-035]; nó dùng một stack riêng cho con [C-S02-018].

### Vì sao zombie tồn tại và wait giải quyết nó thế nào?

Khi con kết thúc mà chưa được wait, kernel không xóa ngay mọi thứ: nó giữ thông tin tối thiểu (PID, termination status, resource usage) trong process table, và đó chính là **zombie** [C-S02-009]. Đây là thiết kế có lý do chứ không phải rò rỉ: cha cần đọc status và mức tài nguyên con đã dùng, nên slot thông tin phải sống lâu hơn thân process. Cái giá là zombie chiếm một slot trong process table, và nếu bảng đầy thì hệ thống không tạo thêm process được [C-S02-010].

wait(), waitpid() và waitid() là nửa còn lại của giao kèo: chúng chờ con đổi trạng thái (kết thúc, bị dừng hoặc được tiếp tục), thu exit status cùng thông tin tài nguyên, và chính việc wait mới cho phép kernel giải phóng tài nguyên của con [C-S02-005]. Phần lớn tài nguyên được thu hồi ngay khi exit; chỉ slot tối thiểu còn lại đến khi wait rồi mới được giải phóng [C-S02-013]. Status cha nhận chỉ giữ 8 bit thấp, và cha phải giải mã bằng WIFEXITED/WEXITSTATUS hoặc WIFSIGNALED/WTERMSIG thay vì đọc số thô [C-S02-007].

Hai đường thoát khỏi zombie không cần wait tường minh. Nếu cha kết thúc trước, init(1) hoặc subreaper gần nhất nhận nuôi zombie và tự wait [C-S02-011]. Nếu cha đặt SIGCHLD thành SIG_IGN hoặc gắn SA_NOCLDWAIT, con kết thúc không thành zombie, và wait sau đó thất bại với ECHILD khi mọi con đã kết thúc [C-S02-012]. Như vậy các khái niệm con của vòng đời — quan hệ cha–con, zombie, orphan, exit status và SIGCHLD [C-S02-008] — là các trạng thái vận hành mà người viết chương trình phải xử lý, không phải thuật ngữ trang trí.

Việc theo dõi còn có tầng hiện đại: pidfd là tham chiếu ổn định tới task thay cho PID có thể bị tái sử dụng; pidfd trở nên đọc được khi task thành zombie, phát EPOLLHUP khi bị reap, và waitid(P_PIDFD) thu status của con [C-S02-014]. Trace shell trong wait(2) cho thấy cùng các trạng thái đó ở góc nhìn người dùng: STOP in stopped by signal 19, CONT in continued, TERM in killed by signal 15 [C-S02-017].

### exit khác _exit ở đâu và vì sao điều đó quan trọng sau fork?

exit() không chỉ kết thúc process: nó chạy các handler đăng ký bằng atexit()/on_exit() theo thứ tự ngược rồi flush và đóng các luồng stdio; _exit()/_Exit() kết thúc ngay, không chạy handler và không flush stdio [C-S02-006]. Sự khác biệt này thành lỗi thật trong con sau fork: gọi exit() có thể chạy atexit handler và flush buffer stdio của cha hai lần, nên con nên dùng _exit() [C-S02-028]. Nhìn từ phía cha, không wait con dẫn tới zombie tích tụ và có thể cạn process table; wait cho một PID không phải con (hoặc đã bị SIGCHLD=SIG_IGN dọn) trả ECHILD, còn EINTR xảy ra khi wait bị signal ngắt [C-S02-026].

### Chi phí sinh process nằm ở đâu?

Số đo thực nghiệm định vị chi phí khá rõ: fork+exec tốn 52µs ở mức cơ sở, 56,4µs khi cha đã cấp 1GB, và hơn 7500µs khi cha chạm đủ 1GB, so với vfork 31,5µs, posix_spawn 44,5µs và io_uring_spawn 29,5µs [C-S02-015] (chưa xác minh: chỉ một nguồn T3). Profiling bằng perf khi spawn /bin/true bằng fork+exec cho thấy chi phí chủ yếu ở kernel, nổi bật copy_pte_range khoảng 12% và unmap_page_range khoảng 9% trên x86_64, với tỉ lệ khác nhau trên powerpc64le và aarch64 [C-S02-016] (chưa xác minh: chỉ một nguồn T3). Benchmark 10 000 lần spawn /usr/bin/true cho thấy posix_spawn (glibc mới) nhanh hơn fork+execve và nhỉnh hơn vfork, đồng thời tránh ENOMEM mà fork gặp khi chương trình có RSS lớn hoặc nhiều VMA [C-S02-019] (chưa xác minh: chỉ một nguồn T3).

Cơ chế đằng sau các con số đó giải thích vì sao lựa chọn không đơn giản. Với chương trình lớn, fork đòi commit bộ nhớ bằng kích thước cha (overcommit) và có thể bị OOM, trong khi vfork tránh điều này, hữu ích khi cha lớn muốn chạy helper nhỏ [C-S02-023]. posix_spawn gộp fork+exec cùng các bước housekeeping (signal mask, file actions, scheduling, process group, reset IDs) nhưng không nhằm thay thế fork/execve [C-S02-021], và nó chỉ cung cấp tập con chức năng của fork+exec [C-S02-020]. Không có lựa chọn tối ưu phổ quát: fork+exec khi cần toàn quyền cấu hình; posix_spawn/vfork khi cần spawn nhanh và đơn giản; io_uring_spawn hoặc spawn template khi hiệu năng khởi tạo là ưu tiên [C-S02-024].

### Lịch sử và các hệ điều hành khác có cùng vòng đời này không?

fork không phải đặc sản Linux: nó có từ Version 1 AT&T Unix; vfork xuất hiện trong 3.0BSD, từng đồng nghĩa fork trong 4.4BSD rồi được NetBSD đưa lại, và trên Linux nó là system call độc lập từ khoảng 2.2.0-pre9 [C-S02-030]. posix_spawn ra đời trong POSIX.1-2001 (glibc 2.2) để tạo process chuẩn trên hệ không có MMU, và POSIX.1-2008 loại bỏ vfork khỏi chuẩn [C-S02-031].

Các hệ khác giữ cùng khái niệm nhưng khác cơ chế. Trên FreeBSD, fork gọi atfork handler và là cancellation point; _Fork() từ 13.1 là biến thể async-signal-safe, không gọi handler; con của fork trong chương trình đa luồng chỉ nên dùng hàm async-signal-safe cho đến exec [C-S02-036]. Windows thì không có fork+exec: CreateProcess tạo cả process mới lẫn primary thread từ module được chỉ định, nhận environment và current directory qua tham số [C-S02-034]; CreateProcessA trả PROCESS_INFORMATION chứa handle/ID của process và thread, các handle phải đóng bằng CloseHandle, và API trả về trước khi process khởi tạo xong [C-S02-037]. Điều này cho thấy fork+exec là một lựa chọn thiết kế của họ Unix, không phải yêu cầu tất yếu của vòng đời process.

### Có nên thay fork+exec bằng primitive mới?

Tranh luận chưa ngã ngũ. Baumann, Appavoo, Krieger và Roscoe (HotOS 2019) lập luận fork là hack hợp lý cho máy thập niên 1970 nhưng nay lỗi thời và là gánh nặng, nên deprecate và dạy như di sản lịch sử [C-S02-033]. Năm 2026, đề xuất spawn templates của Li Chen không được chấp nhận ở dạng hiện tại; Mateusz Guzik phản hồi rằng toàn bộ idiom fork + exec là tồi tệ và cần bị bỏ đi [C-S02-038] (chưa xác minh: chỉ một nguồn T3). io_uring_spawn đề xuất IORING_OP_CLONE và IORING_OP_EXEC để cấu hình rồi exec ngay trong kernel, tránh fork; nó nhanh hơn nhưng còn phải giải quyết seccomp/LSM và chưa upstream [C-S02-039] (chưa xác minh: chỉ một nguồn T3). Các hướng thay thế chưa thống nhất giữa deprecate fork, posix_spawn native dựa trên pidfd/spawn template và io_uring_spawn; mỗi hướng đánh đổi khả năng cấu hình, an toàn và hiệu năng khác nhau [C-S02-040].

## Cơ chế chi tiết

Vòng đời bắt đầu bằng fork: kernel tạo một process mới bằng cách sao chép cấu trúc của process gọi, và tại thời điểm đó cha và con có vùng nhớ riêng với nội dung giống hệt, nên một lần ghi bên này không lan sang bên kia [C-S02-001]. Giá trị trả về khác nhau ở hai nhánh giúp mỗi bên biết mình là ai [C-S02-002].

Tiếp theo là exec: execve nạp chương trình mới vào cùng process, khởi tạo lại stack, heap và các segment, và thay đổi toàn bộ không gian địa chỉ mà process đang nhìn thấy; nếu thành công nó không trả về, còn PID vẫn là PID cũ [C-S02-003] [C-S02-004].

Cuối cùng là kết thúc và thu hồi: exit trả phần lớn tài nguyên, nhưng một zombie vẫn tồn tại trong process table vì cha chưa đọc status; wait giải quyết bằng cách thu status và cho phép kernel xóa slot đó [C-S02-009] [C-S02-005] [C-S02-013].

## Bảng so sánh hoặc ma trận

Bảng: Ba cách sinh process trên Linux theo khả năng cấu hình, cài đặt và ràng buộc.

| Tiêu chí | fork + exec | posix_spawn | vfork |
|---|---|---|---|
| Cấu hình trước khi chạy | Toàn quyền: fd, signal, credential, namespace, working directory [C-S02-020] | Tập con của fork+exec; gộp sẵn signal mask, file actions, scheduling, process group, reset IDs [C-S02-021] [C-S02-020] | Rất hạn chế: con dùng chung bộ nhớ và stack với cha [C-S02-022] |
| Cài đặt trên Linux | clone(SIGCHLD) [C-S02-035] | clone(CLONE_VM\|CLONE_VFORK) với stack riêng [C-S02-035] [C-S02-018] | clone(CLONE_VM\|CLONE_VFORK\|SIGCHLD) [C-S02-035] |
| Rủi ro bộ nhớ | Đòi commit bằng kích thước cha, có thể OOM [C-S02-023] | Chưa có claim riêng trong bộ bằng chứng của run | Tránh đòi commit; hữu ích khi cha lớn chạy helper nhỏ [C-S02-023] |
| Ràng buộc của con | Nếu cha đa luồng: chỉ hàm async-signal-safe đến exec [C-S02-025] | Chưa có claim riêng trong bộ bằng chứng của run | Chỉ làm rất ít việc; cha treo đến _exit/exec [C-S02-022] |

Tiêu chí quyết định là mức cấu hình cần thiết trước khi chương trình mới chạy: khi cần đổi fd, signal hay namespace, fork+exec vẫn là lựa chọn duy nhất đủ linh hoạt, còn khi chỉ cần spawn nhanh thì posix_spawn hoặc vfork rẻ hơn nhưng đổi lại ít quyền kiểm soát hơn [C-S02-020] [C-S02-024].

## Điểm nghẽn & rủi ro

Bốn điểm nghẽn thực tế lặp lại nhiều nhất. Thứ nhất, fork trong chương trình đa luồng: con thừa hưởng khóa đang bị giữ và chỉ được gọi hàm async-signal-safe cho đến exec, nếu không sẽ deadlock [C-S02-025]. Thứ hai, không wait con: zombie tích tụ và có thể cạn process table [C-S02-026] [C-S02-010]. Thứ ba, exec thất bại mà không kiểm tra: con chạy tiếp mã của cha [C-S02-027]. Thứ tư, dùng exit() thay _exit() trong con: flush stdio và chạy atexit handler hai lần [C-S02-028]; vfork trong chương trình đa luồng còn có thể chia sẻ address space với thread khác đang đổi credential, tạo rủi ro leo thang đặc quyền [C-S02-029]. Về giả định: các số đo hiệu năng trong chương đến từ nguồn T3 đơn lẻ và chưa xác minh, còn các hướng thay thế fork+exec chưa được upstream nên chưa thể dựa vào cho thiết kế production.

## Điều chỉnh nhận thức

Ba hiểu nhầm phổ biến cần sửa sau chương này. exec không sinh process mới mà chỉ thay ảnh chương trình trong process cũ, nên đếm process theo exec là sai [C-S02-004]. Process đã exit không biến mất: nó còn zombie giữ slot trong process table cho đến khi wait [C-S02-009] [C-S02-010], và wait không chỉ là thao tác lấy status mà là điều kiện để kernel giải phóng tài nguyên [C-S02-005]. Cuối cùng, exit() và _exit() không tương đương trong ngữ cảnh sau fork [C-S02-006]. Câu hỏi còn mở là liệu một primitive thay thế fork+exec có đủ linh hoạt và an toàn để thành chuẩn hay không [C-S02-040].
