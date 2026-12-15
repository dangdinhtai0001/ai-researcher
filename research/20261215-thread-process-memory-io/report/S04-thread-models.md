# S04 — Luồng và các mô hình ánh xạ luồng–nhân

## Mục tiêu học
- Phân biệt được ba mô hình ánh xạ 1:1, N:1 và M:N theo số luồng người dùng trên mỗi luồng kernel.
- Giải thích được cách runtime user-space phối hợp với kernel khi một tác vụ bị block.
- Đánh giá được đánh đổi về khả năng song song, chi phí bộ nhớ và độ phức tạp giữa các mô hình.

## Tiền đề
- S01 — Chương trình, tiến trình và luồng: các mô hình thực thi: phân biệt luồng user-space và kernel-space cùng đơn vị lập lịch.

## Trực giác
Hãy hình dung một quán cà phê. Mô hình 1:1 là mỗi khách có một nhân viên phục vụ riêng: phục vụ nhanh, không ai phải chờ ai, nhưng thuê đủ nhân viên cho hàng nghìn khách thì tốn kém. Mô hình N:1 là chỉ một nhân viên phục vụ tất cả khách: chi phí thấp và chuyển khách rất nhanh, nhưng nếu một khách chờ pha cà phê thì cả quán đứng. Mô hình M:N là một đội nhân viên phục vụ nhiều khách, có điều phối viên chia việc: vừa tiết kiệm nhân viên, vừa phục vụ được nhiều khách cùng lúc, nhưng điều phối viên phải giỏi và việc chuyển giao phải đúng. Ba mô hình không khác nhau ở chỗ luồng có tồn tại hay không, mà ở chỗ ai quyết định luồng nào được chạy tiếp: kernel, thư viện, hay cả hai phối hợp.

## Cơ chế chi tiết

Ba mô hình ánh xạ được định nghĩa theo số luồng kernel tương ứng. Mô hình 1:1 ánh xạ mỗi luồng người dùng lên một luồng kernel, như NPTL của Linux; N:1 ánh xạ nhiều luồng người dùng lên một luồng kernel, như green thread hay luồng user-space thuần; M:N ánh xạ M luồng người dùng lên N luồng kernel do runtime user-space lập lịch, như Java virtual thread dùng carrier thread hay Go goroutine multiplex trên OS thread [C-S04-001]. Điểm mấu chốt nằm ở chữ do ai lập lịch: trong 1:1 và N:1 chỉ có một bộ lập lịch quyết định, còn M:N có hai tầng lập lịch chồng lên nhau, một ở runtime và một ở kernel.

Tầng thứ hai tồn tại để giải quyết bài toán block. Khi một goroutine hoặc luồng ảo bị block, runtime user-space gỡ nó khỏi luồng OS và đưa tác vụ khác vào chạy trên luồng OS đó: Go chuyển các coroutine khác sang thread runnable, Java chuyển carrier thread sang virtual thread khác. Nhờ vậy ít carrier thread vẫn phục vụ nhiều tác vụ. Nhưng một system call chặn thật vẫn chiếm một thread OS cho tới khi hoàn tất, và asyncio khuyến nghị đẩy việc blocking sang thread riêng [C-S04-002]. Đây là giới hạn cơ bản của M:N: runtime có thể che giấu blocking ở mức ngôn ngữ, nhưng không thể che giấu một lời gọi hệ thống đang chặn thật.

Ba hệ sinh thái minh họa ba điểm trên phổ. Linux/NPTL dùng 1:1, mỗi luồng là thực thể kernel lập lịch với TID riêng; Go dùng goroutine theo mô hình M:N với stack khởi đầu vài KB có thể tăng giảm động; Java 21 có platform thread 1:1 và virtual thread do JVM lập lịch trên ít carrier thread, mặc định song song bằng số CPU và pool tối đa 256 [C-S04-003] (chưa xác minh: chỉ có một nguồn độc lập). Con số 256 đáng chú ý: nó cho thấy virtual thread không nhằm thay thế hoàn toàn platform thread mà nhằm giảm chi phí cho các tác vụ chờ I/O, trong khi carrier vẫn là nguồn song song thật.

Đánh đổi giữa các mô hình là đánh đổi giữa tiện lợi và kiểm soát. M:N cho phép hàng trăm nghìn tác vụ nhẹ và che giấu blocking I/O, nhưng runtime phải tự quản lý stack, lập lịch, phối hợp syscall và tranh chấp khi nhiều tác vụ cùng chạy; 1:1 đơn giản và tận dụng bộ lập lịch kernel, vốn lập lịch theo từng thread với chính sách và nice riêng, nhưng mỗi thread tốn stack lớn và tài nguyên kernel [C-S04-004] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, M:N chuyển độ phức tạp từ kernel sang runtime ngôn ngữ, còn 1:1 chuyển độ phức tạp từ runtime sang người viết ứng dụng và kernel. Không có mô hình nào miễn nhiễm với tranh chấp: M:N có tranh chấp ở tầng runtime, 1:1 có tranh chấp ở tầng kernel, và cả hai đều phải đối mặt với dữ liệu chia sẻ ở tầng ứng dụng.

Một trục so sánh khác là coroutine so với kernel thread. Coroutine là tác vụ user-space do runtime lập lịch hợp tác, chỉ chuyển khi yield hoặc await, stack nhỏ và chuyển nhanh; kernel thread là thực thể do OS lập lịch, có thể bị preempt, stack lớn hơn và chuyển ngữ cảnh đắt hơn nhưng tận dụng nhiều CPU và xử lý syscall blocking tự động. Go gọi goroutine là lightweight thread do runtime quản lý với stack tăng theo nhu cầu, còn asyncio Task minh họa coroutine hợp tác trên một event loop chạy từng Task một [C-S04-007] (chưa xác minh: chỉ có một nguồn độc lập). Sự khác biệt cốt lõi là preemption: kernel thread có thể bị lấy CPU bất cứ lúc nào, coroutine chỉ nhường khi nó chủ động.

Lịch sử của các mô hình là một vòng lặp. Green thread và luồng user-space thuần theo mô hình N:1 nhường chỗ cho luồng kernel 1:1 qua LinuxThreads rồi NPTL; sau đó các runtime ngôn ngữ quay lại M:N ở mức ngôn ngữ với Go goroutine và Java virtual thread, nhằm giảm chi phí mỗi tác vụ trong khi vẫn dùng được nhiều nhân [C-S04-006] (chưa xác minh: chỉ có một nguồn độc lập). Điều đã thay đổi không phải ý tưởng M:N mà là ngữ cảnh: runtime ngôn ngữ hiện đại có đủ thông tin về tác vụ và đủ khả năng phối hợp với kernel để làm M:N an toàn hơn thời green thread. Vòng lặp này cũng nhắc rằng không có mô hình nào thắng vĩnh viễn; mỗi thế hệ chọn điểm cân bằng theo chi phí phần cứng và nhu cầu tải.

Hủy tác vụ là nơi mô hình N:1 phơi bày điểm yếu. Trong mô hình N:1, một luồng người dùng gọi thao tác chặn mà không có cancellation point, hoặc giữ lock khi bị hủy, có thể treo cả nhóm: hủy kiểu deferred chỉ xảy ra ở cancellation point, `pthread_cancel` không tự giải phóng mutex đang giữ, NPTL dùng tín hiệu thời gian thực cho hủy, và Java đã bỏ `Thread.stop`/`suspend` vì không an toàn. xv6 cho thấy `kill()` chỉ đặt cờ để target tự thoát ở điểm an toàn chứ không hủy tức thì [C-S04-005] (chưa xác minh: chỉ có một nguồn độc lập). Bài học chung: hủy không phải là xóa, mà là yêu cầu hợp tác; mọi mô hình đều phải định nghĩa điểm hợp tác đó.

Các vấn đề còn mở tập trung ở hai chỗ. Stack nhỏ để có nhiều tác vụ nhưng dễ tràn: Go phải tăng giảm stack động, còn virtual thread của Java không phù hợp tác vụ CPU-bound dài. Và syscall blocking có thể giữ carrier thread. Structured concurrency với TaskGroup và timeout đang được chuẩn hóa để hủy và chờ tác vụ con an toàn hơn [C-S04-008] (chưa xác minh: chỉ có một nguồn độc lập). Đây là hướng đi đáng theo dõi: thay vì để lập trình viên tự quản lý vòng đời tác vụ, thư viện và ngôn ngữ dần đảm bảo rằng tác vụ con luôn được chờ hoặc hủy trước khi tác vụ cha kết thúc.

## Ví dụ

Giả sử một dịch vụ mạng phục vụ 10.000 kết nối đồng thời, mỗi kết nối chủ yếu chờ I/O. Với mô hình 1:1 kiểu NPTL, cần 10.000 luồng kernel, mỗi luồng có stack lớn và một mục trong bảng task; chi phí bộ nhớ và lập lịch tăng theo số kết nối. Với Go goroutine hoặc Java virtual thread, runtime ánh xạ 10.000 tác vụ lên một số nhỏ carrier thread, mặc định xấp xỉ số CPU; khi một tác vụ chờ I/O, runtime gỡ nó và đưa tác vụ khác vào carrier [C-S04-002]. Con số 10.000 ở đây chỉ là kịch bản minh họa; điều được claim hỗ trợ là quan hệ nhiều tác vụ trên ít carrier thread, không phải một ngưỡng cụ thể nào.

Trace khái niệm cho một tác vụ bị block: ở t0, virtual thread V1 chạy trên carrier C1 và gọi một thao tác I/O. Ở t1, runtime gỡ V1 khỏi C1 và đưa V2 vào C1. Ở t2, I/O hoàn tất và V1 trở lại hàng đợi runnable của runtime. Ở t3, V1 được gán lại cho một carrier trống. Nếu thay I/O không chặn bằng một system call chặn thật, bước t1 không xảy ra: C1 bị giữ cho tới khi syscall trả về, đúng như [C-S04-002] mô tả. Đó là lý do các runtime phải phân biệt I/O có thể nhường với syscall chặn. Cũng từ trace này thấy vì sao số carrier thread mặc định thường gắn với số CPU: carrier là nơi thực thi thật, còn virtual thread chỉ là công việc được xếp lên đó.

## Sai lầm thường gặp
- Mặc định M:N luôn song song hơn 1:1. Số carrier thread mặc định thường bằng số CPU, nên M:N không tạo thêm nhân; nó chủ yếu giảm chi phí cho tác vụ chờ [C-S04-003] (chưa xác minh: chỉ có một nguồn độc lập).
- Dùng virtual thread cho tác vụ CPU-bound dài. Chúng không phù hợp với loại tải đó, vì lợi ích nằm ở chỗ che giấu thời gian chờ [C-S04-008] (chưa xác minh: chỉ có một nguồn độc lập).
- Hủy luồng đang giữ lock mà không có cơ chế giải phóng. `pthread_cancel` không tự giải phóng mutex, và hủy deferred chỉ xảy ra ở cancellation point [C-S04-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng một system call blocking không chiếm OS thread. Nó vẫn chiếm cho tới khi hoàn tất, bất kể runtime có bao nhiêu tác vụ khác [C-S04-002].

## Tự kiểm tra
1. Nhớ lại: định nghĩa 1:1, N:1 và M:N theo số luồng người dùng trên mỗi luồng kernel, kèm một ví dụ cho mỗi mô hình.
2. Vận dụng: một dịch vụ có 5.000 tác vụ chờ mạng và 8 CPU. Bạn chọn M:N hay 1:1, và yếu tố nào trong tính chất công việc quyết định lựa chọn?
3. Vận dụng: một virtual thread gọi API không có cancellation point và giữ lock. Điều gì có thể xảy ra khi bạn cố hủy nó, và bạn nên thiết kế lại chỗ nào?

## Đọc thêm
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
- Go FAQ về goroutine — https://go.dev/doc/faq
- Java 21 Thread API (virtual thread) — https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Thread.html
- asyncio Task — https://docs.python.org/3/library/asyncio-task.html
- nptl(7) — https://man7.org/linux/man-pages/man7/nptl.7.html
- sched(7) — https://man7.org/linux/man-pages/man7/sched.7.html
