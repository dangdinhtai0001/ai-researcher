# S06 — Tạo, hủy và chờ luồng

<!-- drp-meta: profile=learning kind=mechanism -->

## Mục tiêu học
- Phân biệt được join, detach và cancel theo trách nhiệm dọn tài nguyên.
- Phân tích được khi nào yêu cầu hủy được xử lý và vì sao khóa đang giữ có thể rò rỉ.
- Áp dụng được mẫu shutdown thread pool an toàn.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: so sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí.

## Trực giác
Hãy hình dung mỗi luồng như một ca trực trong nhà máy và có ba cách kết thúc ca. Cách thứ nhất là join: người quản lý đứng đợi ở cổng, nhận báo cáo cuối ca rồi mới cho người lao động về. Cách thứ hai là detach: người lao động tự dọn chỗ và ra về, không ai chờ, cũng không ai nhận báo cáo. Cách thứ ba là cancel: người quản lý gửi một mẩu giấy yêu cầu dừng, nhưng người lao động chỉ đọc nó khi đi ngang một trạm quy định; nếu lúc đó họ đang giữ chìa khóa kho thì chìa có thể bị kẹt lại. Câu hỏi trung tâm: ai chịu trách nhiệm dọn tài nguyên của một luồng, và hủy luồng có an toàn không?

## Cơ chế chi tiết

Để trả lời câu hỏi trung tâm, hãy tách ba thao tác theo câu hỏi mà mỗi thao tác trả lời, rồi xét trường hợp xấu nhất là hủy giữa lúc đang giữ khóa.

### Ba thao tác trả lời ba câu hỏi gì?
`pthread_join` chờ một luồng joinable kết thúc, thu exit status và giải phóng phần tài nguyên cuối cùng của luồng; `pthread_detach` đánh dấu luồng để hệ thống tự giải phóng tài nguyên khi nó kết thúc mà không cần ai join; `pthread_cancel` chỉ gửi yêu cầu hủy, việc hủy có xảy ra hay không phụ thuộc cancelability state và type của luồng đích [C-S06-001]. Ba thao tác không thay thế nhau: join hỏi "ai nhận kết quả", detach hỏi "ai dọn tài nguyên", cancel hỏi "ai có quyền dừng". Nhầm ba câu hỏi này là gốc của phần lớn lỗi vòng đời luồng.

Ba thao tác cũng khác nhau ở thời điểm: join và detach thường gọi sau khi luồng đã tạo, còn cancel có thể gọi bất cứ lúc nào và chỉ có hiệu lực tại điểm hẹn. Vì vậy một luồng có thể vừa joinable vừa đã nhận yêu cầu hủy; trạng thái hủy và trạng thái join là hai trục độc lập [C-S06-001] [C-S06-002].

### Yêu cầu hủy được xử lý khi nào?
Ở chế độ deferred cancellation (mặc định), yêu cầu hủy chỉ được xử lý khi luồng đích gọi một cancellation point như `read()`, `sleep()`, `pthread_join()` hay `pthread_cond_wait()`; sau đó cleanup handler được gọi theo thứ tự ngược rồi luồng mới kết thúc [C-S06-002]. Vì vậy cancel là yêu cầu hợp tác, không phải mệnh lệnh: một vòng lặp tính toán không gọi hàm blocking sẽ không bao giờ nhận hủy. `pthread_testcancel` tạo một cancellation point thủ công để vòng lặp như vậy vẫn đáp ứng được yêu cầu hủy đang chờ [C-S06-003] (chưa xác minh: chỉ có một nguồn).

Hệ quả là cancel không bảo đảm luồng dừng trước khi hàm trả về; nó chỉ đặt yêu cầu. Muốn biết chắc luồng đã chết, vẫn phải join sau khi cancel [C-S06-002] [C-S06-001].

### Khóa đang giữ đi đâu khi luồng bị hủy?
Đây là chỗ nguy hiểm nhất. Nếu luồng bị hủy tại cancellation point trong khi đang giữ mutex hoặc khóa khác, khóa đó sẽ không được nhả trừ khi cleanup handler đăng ký bằng `pthread_cleanup_push` thực hiện unlock; vì vậy miền găng dài cần cặp push/pop [C-S06-007]. Nói cách khác, deferred cancellation chỉ an toàn nếu mọi tài nguyên có thể bị giữ tại cancellation point đều có cleanup handler tương ứng. Asynchronous cancellation hiếm khi an toàn vì luồng có thể bị hủy ngay giữa lúc đang giữ mutex hoặc giữa `malloc`, để lại trạng thái tài nguyên và heap không nhất quán [C-S06-008] (chưa xác minh: mới một nguồn độc lập).

Thứ tự cleanup handler cũng quan trọng: chúng chạy theo thứ tự ngược (LIFO) [C-S06-002], nên handler nhả khóa phải được đăng ký sau các handler cần dùng tài nguyên được khóa bảo vệ. Đăng ký sai thứ tự có thể khiến handler sau chạm vào tài nguyên đã bị handler trước dọn [C-S06-002] [C-S06-007].

### Detached hay joinable: đánh đổi gì?
Luồng detached tự giải phóng tài nguyên khi kết thúc nhưng không thể join lại hay lấy exit status; luồng joinable giữ tài nguyên đến khi được join (bỏ quên sẽ thành "zombie thread"), đổi lại cho phép đồng bộ và thu kết quả [C-S06-006] (chưa xác minh: mới một nguồn độc lập). Vì vậy detach phù hợp với tác vụ "bắn rồi quên", còn joinable phù hợp khi cần biết kết quả hoặc cần đảm bảo tài nguyên đã được dọn trước khi tiếp tục. Detach không có nghĩa là không tốn tài nguyên: luồng vẫn giữ stack và trạng thái tới khi kết thúc, chỉ là không ai chờ nó [C-S06-006] (chưa xác minh: mới một nguồn độc lập).

### pthread và C++ khác nhau ở đâu?
`std::thread` không có hủy: destructor yêu cầu luồng đã join hoặc detach, nếu còn joinable khi hủy đối tượng thì `std::terminate`; pthread tương ứng mặc định joinable và không có destructor tự động [C-S06-010] (chưa xác minh: có nguồn T3). `std::jthread` hiện đại hóa mẫu này: destructor của nó tự gọi `request_stop` rồi join nếu luồng còn joinable [C-S06-005] (chưa xác minh: chỉ có nguồn T3). Hai triết lý khác nhau: pthread để lập trình viên tự quản lý vòng đời, C++ ép vòng đời vào destructor.

## Ví dụ
Ví dụ 1: shutdown thread pool. Mẫu shutdown thread pool là đặt cờ dừng, đánh thức worker rồi join từng luồng worker; chương trình mẫu của `pthread_create(3)` minh họa đúng vòng join từng luồng sau khi tạo để thu kết quả và free bộ nhớ [C-S06-004] (chưa xác minh: mới một nguồn độc lập). Điều này cho thấy thứ tự quan trọng: đặt cờ trước, đánh thức sau, join cuối; nếu join trước khi đánh thức thì worker ngủ mãi. Nếu đổi thứ tự thành join rồi mới đánh thức thì chương trình treo, vì không worker nào thoát khỏi vòng chờ.

Ví dụ 2: hủy giữa vùng găng. Giả sử một worker giữ mutex, gọi `read()` trên pipe và bị cancel tại đó. Nếu không có cleanup handler, mutex vẫn bị giữ sau khi luồng chết, và lần `pthread_mutex_lock` tiếp theo của luồng khác treo [C-S06-007]. Điều này cho thấy cancellation point bên trong vùng găng là điểm rò rỉ khóa, không phải điểm dừng sạch. Nếu thay `read()` bằng tính toán thuần và chèn `pthread_testcancel` có cleanup tương ứng thì hủy mới an toàn [C-S06-003] (chưa xác minh: chỉ có một nguồn).

## Sai lầm thường gặp
- Tạo luồng joinable rồi bỏ quên: tài nguyên cuối của luồng không được thu hồi và tích tụ thành zombie thread qua nhiều chu kỳ tạo mới [C-S06-006] (chưa xác minh: mới một nguồn độc lập).
- Dùng asynchronous cancellation cho tiện: trạng thái tài nguyên và heap có thể không nhất quán vì hủy xảy ra ở điểm bất kỳ [C-S06-008] (chưa xác minh: mới một nguồn độc lập).

## So sánh phương án & trade-off
| Tiêu chí | Joinable | Detached |
|---|---|---|
| Thu exit status | Có [C-S06-001] | Không [C-S06-006] |
| Đồng bộ với luồng | Có [C-S06-001] | Không [C-S06-006] |
| Tài nguyên được dọn | Khi join [C-S06-006] | Khi kết thúc [C-S06-006] |
| Rủi ro | Quên join → zombie thread [C-S06-006] | Không biết khi nào xong [C-S06-006] |
Ghi chú: các ô dựa trên C-S06-006 là chưa xác minh (mới một nguồn độc lập).

Kết luận có điều kiện: nếu cần kết quả hoặc cần chắc chắn tài nguyên đã dọn trước khi thoát thì chọn joinable; nếu tác vụ độc lập và không ai cần kết quả thì detach, chấp nhận không quan sát được lỗi của nó [C-S06-006] (chưa xác minh: mới một nguồn độc lập).

## Điều kiện biên & hệ quả
- Biên nguy hiểm: cancellation point nằm trong vùng giữ khóa. Hệ quả: khóa rò rỉ trừ khi cleanup handler nhả nó [C-S06-007].
- Biên vòng lặp thuần tính toán: không có cancellation point thì cancel không bao giờ được xử lý; phải chèn `pthread_testcancel` [C-S06-003] (chưa xác minh: chỉ có một nguồn).
- Biên asynchronous cancellation: trạng thái tài nguyên có thể hỏng giữa chừng [C-S06-008] (chưa xác minh: mới một nguồn độc lập).

## Bối cảnh & lịch sử thiết kế
`pthread_join`, `pthread_detach`, `pthread_cancel` và cleanup handler được chuẩn hóa từ POSIX.1-2001 (man page ghi HISTORY glibc 2.0/POSIX.1-2001); NPTL từ glibc 2.3.2 thay LinuxThreads (bị bỏ từ glibc 2.4) và là cài đặt 1:1 dựa trên `clone()` [C-S06-009] (chưa xác minh: mới một nguồn độc lập). Áp lực thiết kế: API phải vừa đủ cho hủy hợp tác vừa không phá trạng thái tài nguyên; vì không thể vừa an toàn vừa phổ quát, chuẩn chọn hủy hợp tác tại các điểm hẹn.

## Đối chiếu triển khai thực tế
Hai triển khai cùng bài toán hủy. Thứ nhất là POSIX pthread với deferred cancellation tại cancellation point và cleanup handler LIFO [C-S06-002]. Thứ hai là C++20 với `stop_token` hợp tác: luồng tự kiểm tra yêu cầu dừng thay vì bị hủy từ ngoài [C-S06-011] (chưa xác minh: chưa đối chiếu xong). `std::jthread` đóng gói mô hình thứ hai bằng destructor gọi `request_stop` rồi join [C-S06-005] (chưa xác minh: chỉ có nguồn T3). Khác biệt cốt lõi: POSIX cho phép hủy từ ngoài tại điểm hẹn, C++ yêu cầu luồng tự phối hợp.

## Vấn đề còn mở
Cơ chế hủy vẫn là vấn đề mở: POSIX dùng deferred cancellation tại các điểm hẹn, C++20 dùng stop_token hợp tác, chưa có cách hủy phổ quát vừa an toàn vừa đồng bộ cho mọi đoạn mã [C-S06-011] (chưa xác minh: chưa đối chiếu xong). Câu hỏi để lại: có thể thiết kế một mô hình hủy vừa quan sát được vừa không rò rỉ tài nguyên mà không cần cleanup thủ công không?

## Tự kiểm tra
1. Nhớ lại: câu hỏi trung tâm của chương là gì? Đáp án ngắn: ai dọn tài nguyên của luồng và hủy luồng có an toàn không (xem Trực giác và Cơ chế).
2. Nhớ lại: join, detach, cancel khác nhau ở đâu? Đáp án: join chờ và thu kết quả, detach để hệ thống tự dọn, cancel chỉ gửi yêu cầu [C-S06-001].
3. Vận dụng: vì sao hủy một luồng đang giữ mutex có thể làm treo cả chương trình? Đáp án: khóa không được nhả nếu thiếu cleanup handler, nên lần lock sau treo [C-S06-007].
4. Vận dụng: khi nào nên chọn detached thay vì joinable? Đáp án: khi tác vụ độc lập và không ai cần kết quả, chấp nhận không quan sát được lỗi [C-S06-006] (chưa xác minh: mới một nguồn độc lập).

## Đọc thêm
- pthread_join(3) — https://man7.org/linux/man-pages/man3/pthread_join.3.html
- pthread_cancel(3) — https://man7.org/linux/man-pages/man3/pthread_cancel.3.html
- pthread_cleanup_push(3) — https://man7.org/linux/man-pages/man3/pthread_cleanup_push.3.html
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
