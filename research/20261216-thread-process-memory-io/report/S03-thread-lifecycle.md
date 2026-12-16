# S03 — Vòng đời thread: create, join, detach, cancel

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S02 đã khép vòng đời process ở mức fork, exec, wait và exit. Chương này lùi một cấp vào bên trong process: cùng câu hỏi về thời điểm tài nguyên được trả lại, nhưng đơn vị là thread. Bốn thao tác create, join, detach và cancel là bốn cửa mà qua đó tài nguyên của một thread đi vào, bị giữ lại hoặc được trả ra, nên chúng chính là vòng đời cần được quản lý tường minh.

## Câu hỏi của nhánh

Khi một thread đã kết thúc, điều gì quyết định tài nguyên của nó được thu hồi ngay, bị giữ đến lúc join, hay mất luôn kèm exit status - và cái giá của từng lựa chọn là gì?

## Cơ chế chi tiết

Tài nguyên của một thread được giải phóng khi nào? Không phải ngay lúc thread kết thúc, mà lúc quan hệ của nó với process được đóng lại đúng cách. Một thread là đơn vị thực thi bên trong process: các thread chạy cùng chương trình và chia sẻ không gian địa chỉ (data, heap), nhưng mỗi thread có stack riêng cho biến automatic và thread ID riêng [C-S03-001]. Thread có thể kết thúc theo bốn đường: gọi pthread_exit, return khỏi start routine, bị cancel, hoặc bất kỳ thread nào gọi exit() hay main() return khiến toàn bộ thread trong process dừng [C-S03-002]. Ba đường đầu chỉ kết thúc một thread, nên câu hỏi thu hồi tài nguyên thực sự nằm ở chỗ khác: ai đóng phần cuối của vòng đời?

Join khác detach ở điểm nào? Đây là hai cách đóng quan hệ giữa thread và process, và chúng trả lời hai câu hỏi khác nhau. Thread joinable sau khi kết thúc vẫn giữ phần tài nguyên cuối cùng cho đến khi pthread_join; chỉ sau khi join thành công tài nguyên cuối mới trả về hệ thống, và bên gọi nhận exit status hoặc PTHREAD_CANCELED [C-S03-004]. Thread detached thì ngược lại: nó tự trả tài nguyên ngay khi kết thúc mà không cần ai join, nhưng đã detach thì không thể join lại hay chuyển về joinable, và exit status của nó không thu hồi được [C-S03-005]. Vì vậy join đáng giá khi cần exit status, khi cần đảm bảo thread đã dọn xong trước khi dùng tài nguyên của nó, hoặc khi cần giới hạn số thread đồng thời; detach phù hợp với daemon kiểu fire-and-forget vì tránh zombie, đổi lại mất khả năng quan sát kết thúc [C-S03-011].

Cần phân biệt tài nguyên riêng của thread với tài nguyên dùng chung của process. Khi một thread kết thúc, mutex hay condition variable (xem chương S14), semaphore (xem chương S15) và file descriptor không được giải phóng, và atexit cũng không chạy; chúng chỉ được giải phóng khi thread cuối cùng kết thúc [C-S03-006]. Join hay detach chỉ thu hồi phần riêng. Thread joinable bị bỏ quên trở thành zombie thread vẫn chiếm tài nguyên, và tích lũy đủ nhiều sẽ chặn tạo thread hoặc process mới, nên mỗi thread phải được join hoặc detach [C-S03-007]. Bù lại, không join cũng không detach không phải rò rỉ vĩnh viễn: tài nguyên được trả khi process kết thúc, nên detach chủ yếu quan trọng với process sống lâu [C-S03-012].

Điều gì xảy ra với stack của thread khi nó kết thúc? Stack là tài nguyên riêng lớn nhất của thread, và nó đi theo đúng join/detach: thread joinable giữ stack đến khi được join [C-S03-004], thread detached trả ngay khi kết thúc [C-S03-005]. Kích thước stack mặc định của NPTL do RLIMIT_STACK lúc khởi động quyết định nếu khác unlimited - ví dụ ulimit -s 8192 tương ứng 8 MB; nếu unlimited thì dùng 2 MB trên đa số kiến trúc và 4 MB trên POWER, Sparc-64 [C-S03-008]. Stack cũng là lý do các giới hạn thread xuất hiện: pthread_create trả EAGAIN khi chạm RLIMIT_NPROC, threads-max hay pid_max trên Linux, RACCT_NTHR hay PTHREAD_THREADS_MAX trên FreeBSD, và POSIX quy định EAGAIN khi vượt PTHREAD_THREADS_MAX [C-S03-009].

Vì sao cancel là thao tác nguy hiểm cần điểm hủy? Vì cancel không dừng thread ngay; nó chỉ gửi yêu cầu. Cancel mặc định là deferred: yêu cầu chỉ được xử lý tại cancellation point kế tiếp, nên thread kẹt trong vòng lặp tính toán sẽ không bị hủy cho đến khi gọi pthread_testcancel hoặc một hàm blocking [C-S03-013]. Kiểu asynchronous còn nguy hiểm hơn: thread có thể bị hủy giữa malloc hoặc giữa lúc đang giữ khóa, để lại heap và trạng thái tài nguyên không nhất quán; chỉ pthread_cancel, pthread_setcancelstate và pthread_setcanceltype là async-cancel-safe [C-S03-014]. Khi cancellation thực sự chạy, cleanup handler chạy theo thứ tự ngược, rồi TSD destructor, rồi thread kết thúc; pthread_join sau đó nhận PTHREAD_CANCELED và là cách duy nhất để biết cancellation đã hoàn tất [C-S03-015].

## Phân tích chi tiết

### pthread_create chỉ hứa một hợp đồng tối thiểu

pthread_create nhận con trỏ hàm start_routine và đúng một đối số void*, ghi thread ID vào tham số thread, và trả 0 khi thành công hoặc mã lỗi như EAGAIN, EPERM, EINVAL khi thất bại - nó không set errno [C-S03-003]. Điều này cho thấy phần khó của vòng đời không nằm ở lúc tạo: API tạo thread cố tình mỏng, còn trách nhiệm thu hồi được đẩy cho người gọi qua join, detach hoặc cancel.

### Hủy thread trong C++ không làm vòng đời an toàn hơn

Trong C++, hủy một std::thread còn joinable sẽ gọi std::terminate; phải join hoặc detach trước, hoặc dùng std::jthread (C++20) với destructor tự request_stop rồi join [C-S03-016]. Nói cách khác, C++ chuyển trách nhiệm dọn dẹp từ người gọi sang destructor, nhưng vẫn không cung cấp hủy cưỡng bức an toàn tài nguyên - cùng giới hạn mà POSIX deferred cancellation đã gặp ở phần cơ chế.

### Một trace: worker trả về trước khi main join

Giả sử main tạo worker W bằng pthread_create, W chạy xong start routine và return - tức W kết thúc nhưng chưa ai join. Tại thời điểm đó W đã ngừng chạy, nhưng stack và phần tài nguyên cuối của nó vẫn bị giữ, còn exit status nằm chờ trong đối tượng thread [C-S03-004]. Nếu sau đó main gọi pthread_join(W), join trả exit status và giải phóng phần cuối [C-S03-004]. Ngược lại, nếu main detach W trước khi W kết thúc, W tự trả tài nguyên khi return và exit status mất [C-S03-005]. Điều này cho thấy cùng một worker, hai cách quản lý cho hai kết cục tài nguyên khác nhau; và nếu main không làm gì mà tiếp tục tạo thread mới, mỗi W như vậy là một zombie thread tích lũy đến khi chạm giới hạn [C-S03-007].

### Windows và FreeBSD: cùng ý tưởng thread, khác API thu hồi

Cách thu hồi khác nhau giữa các hệ: Linux dùng pthread_t với join/detach; Windows dùng HANDLE, chờ bằng WaitForSingleObject/WaitForMultipleObjects và trả bằng CloseHandle; FreeBSD dùng pthread chuẩn với các mã lỗi đặc thù như RACCT_NTHR [C-S03-019]. Khác biệt quan trọng nằm ở ngữ nghĩa: trên Windows, đối tượng thread tồn tại đến khi thread kết thúc và mọi handle được đóng; đóng handle trước khi thread kết thúc không hủy thread đang chạy, chỉ làm handle không dùng được nữa - khác mô hình joinable của POSIX, nơi join vừa chờ vừa thu hồi tài nguyên [C-S03-020]. Hệ quả là trên Windows, thread có thể đã kết thúc trong khi đối tượng vẫn tồn tại vì còn handle chưa đóng, và việc đóng handle không phải là thao tác dừng thread [C-S03-020]; muốn thu hồi tài nguyên phải đóng mọi handle, còn muốn đồng bộ phải chờ trên đối tượng [C-S03-019].

### Từ LinuxThreads đến NPTL: mô hình ánh xạ là một quyết định thiết kế

Linux từng dùng LinuxThreads - 1:1 qua clone() nhưng có manager thread, mỗi thread một PID riêng và nhiều sai lệch POSIX; NPTL thay thế từ glibc 2.3.2 (cần tính năng của Linux 2.6), đưa mọi thread vào cùng thread group chia sẻ TGID/PID và dùng futex cho đồng bộ (xem chương S14); LinuxThreads bị bỏ từ glibc 2.4 [C-S03-017]. Bài học thiết kế nằm ở chỗ NPTL sửa mô hình ở tầng kernel - thread group thay cho mỗi thread một PID - chứ không vá thêm ở tầng thư viện [C-S03-017]. Bước chuyển này gắn với tranh luận 1:1 hay M:N: khoảng 2002, NPTL chọn 1:1 với lập luận có thể tối ưu kernel thay vì dựng scheduler thứ hai, vì M:N khó phối hợp hai scheduler, signal handling và blocking phức tạp hơn; benchmark tạo và chạy 100.000 thread dưới 2 giây (trước đó khoảng 15 phút) cùng việc NPTL nhanh hơn NGPT khoảng 4 lần củng cố lựa chọn [C-S03-018].

### Câu hỏi nào vẫn mở?

Ngữ nghĩa hủy thread chưa thống nhất: POSIX cho phép hủy deferred tại cancellation point hoặc asynchronous (không an toàn tài nguyên), còn C++20 chuyển sang cooperative cancellation qua stop_token/jthread; chưa có mô hình vừa an toàn tài nguyên vừa dừng được thread kẹt trong code không có điểm hủy [C-S03-021]. Lựa chọn ánh xạ 1:1 hay M:N cũng vẫn là câu hỏi thiết kế mở: LWN năm 2002 ghi nhận quan điểm phổ biến thời đó ủng hộ M:N trong khi NPTL chọn 1:1 và thắng benchmark, cho thấy lựa chọn phụ thuộc mục tiêu và điều kiện kernel [C-S03-022] - claim này chưa xác minh vì chỉ dựa trên hai bài LWN cùng một trang nguồn T3 và độ tin cậy 0,5.

## Bảng so sánh hoặc ma trận

Bảng: Ba cách đóng vòng đời thread và hệ quả thu hồi tài nguyên.

| Tiêu chí | Joinable + pthread_join | Detached | Windows HANDLE |
|---|---|---|---|
| Ai thu hồi tài nguyên cuối | bên gọi join [C-S03-004] | hệ thống, ngay khi thread kết thúc [C-S03-005] | bên đóng handle cuối cùng [C-S03-020] |
| Exit status | nhận được, hoặc PTHREAD_CANCELED [C-S03-004] | mất [C-S03-005] | - |
| Đồng bộ với kết thúc | join vừa chờ vừa thu hồi [C-S03-011] | không chờ được [C-S03-005] | WaitForSingleObject [C-S03-019] |
| Rủi ro chính | zombie thread nếu quên join [C-S03-007] | không quan sát được kết thúc [C-S03-011] | đóng handle sớm không hủy thread [C-S03-020] |

Tiêu chí quyết định là ai cần biết kết thúc: nếu cần exit status hoặc cần chắc thread đã dọn xong thì join; nếu chỉ cần thread tự biến mất thì detach; còn trên Windows, vòng đời đối tượng do handle quyết định chứ không phải thread [C-S03-011] [C-S03-020].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là zombie thread: mỗi thread joinable bị bỏ quên vẫn giữ stack và tài nguyên cuối, tích lũy đủ nhiều sẽ chặn tạo thread hoặc process mới [C-S03-007]. Rủi ro thứ hai là cancel: deferred chỉ có hiệu lực ở cancellation point, còn asynchronous có thể phá heap hoặc để lại khóa đang giữ [C-S03-014]. Rủi ro thứ ba là giới hạn vật lý: stack mặc định tính theo RLIMIT_STACK nên số thread tối đa phụ thuộc môi trường [C-S03-008], và trên Windows 32-bit, stack 1 MB mặc định khiến không thể đạt 2.048 thread nếu không giảm stack hoặc dùng /3GB - giới hạn thực tế là virtual memory chứ không phải một con số thread cố định [C-S03-010]. Cuối cùng, số liệu lịch sử về 1:1 so với M:N dựa trên bài LWN năm 2002 [C-S03-022] chưa xác minh nên nên đọc như bối cảnh, không phải kết luận hiện hành.

## Điều chỉnh nhận thức

Hiểu biết thường gặp rằng thread kết thúc là tài nguyên được trả cần sửa thành: kết thúc chỉ là điều kiện cần, còn thu hồi tài nguyên cuối phụ thuộc join hoặc detach [C-S03-004] [C-S03-005]. Hiểu biết rằng detach luôn tốt cũng cần sửa: detach tránh zombie nhưng mất exit status và khả năng quan sát, trong khi process kết thúc vốn đã trả mọi thứ [C-S03-011] [C-S03-012]. Và cancel không phải kill: nó chỉ là đề nghị hợp tác tại cancellation point, còn asynchronous cancel không an toàn tài nguyên [C-S03-013] [C-S03-014].
