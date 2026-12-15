# S06 — Tạo, hủy và chờ luồng

## Mục tiêu học
- Áp dụng được join, detach và thứ tự hủy đúng để không bỏ lại tài nguyên của luồng.
- Phân tích được đường đi của một yêu cầu hủy từ lúc gửi đến lúc cleanup handler chạy.
- Thiết kế được quy trình shutdown thread pool an toàn với cờ dừng, đánh thức và join.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: So sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí.

## Trực giác
Hãy hình dung mỗi luồng như một ca trực trong nhà máy và có ba cách kết thúc ca. Cách thứ nhất là join: người quản lý đứng đợi ở cổng, nhận báo cáo cuối ca rồi ký biên bản đóng hợp đồng. Cách thứ hai là detach: người quản lý tuyên bố ca trực tự đóng, người lao động tự trả đồ bảo hộ rồi đi về, nhưng không ai nhận được báo cáo. Cách thứ ba là cancel: người quản lý bấm chuông yêu cầu dừng, nhưng người lao động chỉ được rời đi tại các trạm kiểm soát an toàn, và nếu đang cầm chìa khóa kho thì phải có người nhận lại chìa trước khi rời. Ba cơ chế trả lời ba câu hỏi khác nhau: ai chịu trách nhiệm dọn tài nguyên, ai nhận kết quả, và ai kiểm soát thời điểm dừng. Nhầm lẫn giữa chúng là nguồn gốc của phần lớn lỗi vòng đời luồng.

## Cơ chế chi tiết

### Ba thao tác, ba trách nhiệm
Trong POSIX threads, join, detach và cancel không thay thế nhau mà trả lời ba câu hỏi khác nhau. pthread_join chờ một luồng joinable kết thúc, thu exit status và giải phóng phần tài nguyên cuối cùng của luồng; pthread_detach đánh dấu luồng để hệ thống tự giải phóng tài nguyên khi nó kết thúc mà không cần ai join; còn pthread_cancel chỉ gửi yêu cầu hủy, và việc hủy có xảy ra hay không phụ thuộc cancelability state cùng type của luồng đích [C-S06-001]. Nói cách khác, join và detach quyết định ai dọn phần cuối của vòng đời, còn cancel chỉ là một đề nghị hợp tác gửi tới luồng đích.

Điểm cần khắc sâu là join không chỉ là một lời chờ suông. Exit status là phần thông tin cuối cùng mà luồng để lại, và chính lời gọi join là nơi nó được đọc rồi phần tài nguyên cuối cùng của luồng được trả lại [C-S06-001]. Đồng thời join tạo quan hệ happens-before: luồng gọi join biết chắc mọi ghi của luồng kia đã hoàn tất trước khi nó tiếp tục, nhờ vậy join còn là điểm đồng bộ rẻ hơn nhiều so với các cơ chế đồng bộ phụ trợ.

### Hủy hợp tác tại cancellation point
Ở chế độ deferred cancellation (mặc định), yêu cầu hủy chỉ được xử lý khi luồng đích gọi một cancellation point như read(), sleep(), pthread_join() hay pthread_cond_wait(); sau đó cleanup handler được gọi theo thứ tự ngược rồi luồng mới kết thúc [C-S06-002]. Hệ quả là một vòng lặp chỉ tính toán mà không gọi hàm blocking có thể chạy mãi dù đã có yêu cầu hủy đang chờ. pthread_testcancel tạo một cancellation point thủ công để lấp đúng khoảng trống đó, nhờ vậy vòng lặp thuần tính toán vẫn đáp ứng được yêu cầu hủy [C-S06-003] (chưa xác minh: mới có một nguồn T1). Cleanup handler chạy theo thứ tự LIFO cũng là lý do thứ tự đăng ký push rất quan trọng: handler đăng ký sau cùng sẽ chạy trước, giống như bóc hành lý từ trên cùng của chồng túi.

Danh sách cancellation point còn cho thấy hủy có thể xảy ra ở những nơi rất bất ngờ: một lời gọi pthread_join hay pthread_cond_wait bình thường cũng là điểm hẹn. Vì vậy khi thiết kế thư viện, lập trình viên thường tạm tắt cancelability quanh các đoạn cập nhật cấu trúc dữ liệu dùng chung, rồi bật lại ở biên ngoài cùng. Đây là cùng một tư tưởng với miền găng (xem chương S12): giữ vùng nhạy cảm ngắn và có điểm vào ra rõ ràng.

### Khóa bị bỏ quên
Nguy hiểm lớn nhất của hủy nằm ở tài nguyên mà luồng đang giữ lúc bị hủy. Nếu luồng bị hủy tại cancellation point trong khi đang giữ mutex hoặc khóa khác, khóa đó sẽ không được nhả trừ khi cleanup handler đăng ký bằng pthread_cleanup_push thực hiện unlock; vì vậy miền găng dài cần cặp push/pop [C-S06-007]. Điều này giải thích vì sao asynchronous cancellation hiếm khi an toàn: luồng có thể bị hủy ngay giữa lúc đang giữ mutex hoặc giữa malloc, để lại trạng thái tài nguyên và heap không nhất quán [C-S06-008] (chưa xác minh: mới có một nguồn T1). Deferred cancellation không loại bỏ hoàn toàn rủi ro, nhưng nó biến việc hủy thành các điểm hẹn biết trước, nơi lập trình viên có thể đặt handler dọn dẹp đúng thứ tự.

### Detach hay join
Hai lựa chọn vòng đời có đánh đổi rõ ràng. Luồng detached tự giải phóng tài nguyên khi kết thúc nhưng không thể join lại hay lấy exit status; luồng joinable giữ tài nguyên đến khi được join, và nếu bỏ quên thì phần tài nguyên đó tồn tại như một zombie thread, đổi lại việc join cho phép đồng bộ và thu kết quả [C-S06-006] (chưa xác minh: mới có một nguồn T1). Quy tắc thực dụng là chỉ detach khi thật sự không ai cần biết kết quả; còn nếu cần kết quả hoặc cần biết luồng đã dọn xong tài nguyên, hãy giữ joinable và join ở một điểm xác định. Với thread pool, mọi worker nên joinable để shutdown có thể chờ chúng dọn dẹp xong; với luồng bắn một chiều như ghi log, detach tránh cho người tạo phải giữ sổ theo dõi.

### Hai mô hình C++
Các thư viện C++ phản ánh cùng các lựa chọn đó theo cách khác. std::thread không có hủy: destructor yêu cầu luồng đã join hoặc detach, nếu còn joinable khi hủy đối tượng thì std::terminate; pthread tương ứng mặc định joinable và không có destructor tự động [C-S06-010] (chưa xác minh: có nguồn T3). std::jthread hiện đại hóa mẫu này: destructor của nó tự gọi request_stop rồi join nếu luồng còn joinable [C-S06-005] (chưa xác minh: chỉ có nguồn T3). Nói cách khác, C++ chuyển trách nhiệm dọn dẹp từ người gọi sang destructor, nhưng vẫn không có cơ chế hủy cưỡng bức an toàn.

### Lịch sử và vấn đề mở
Các API này có lịch sử dài. pthread_join, pthread_detach, pthread_cancel và cleanup handler được chuẩn hóa từ POSIX.1-2001, với man page ghi lại mốc glibc 2.0/POSIX.1-2001; NPTL từ glibc 2.3.2 thay LinuxThreads (bị bỏ từ glibc 2.4) và là cài đặt 1:1 dựa trên clone() [C-S06-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Việc NPTL là mô hình 1:1 nghĩa là mỗi luồng ứng dụng tương ứng một tác vụ lập lịch trong kernel, đúng với mô hình ánh xạ đã bàn ở S04; đó cũng là lý do các thao tác join, detach và cancel ở user space có thể dựa vào trạng thái luồng do kernel quản lý. Cơ chế hủy vẫn là vấn đề mở: POSIX dùng deferred cancellation tại các điểm hẹn, C++20 dùng stop_token hợp tác, và chưa có cách hủy phổ quát vừa an toàn vừa đồng bộ cho mọi đoạn mã [C-S06-011] (chưa xác minh: có nguồn T3). Đây chính là khoảng trống mà structured concurrency cố lấp: hủy phải lan truyền theo cây tác vụ thay vì gửi tín hiệu tùy tiện giữa các luồng.

## Ví dụ
Mẫu shutdown thread pool là đặt cờ dừng, đánh thức worker rồi join từng luồng worker; chương trình mẫu của pthread_create(3) minh họa đúng vòng join từng luồng sau khi tạo để thu kết quả và free bộ nhớ [C-S06-004] (chưa xác minh: mới có một nguồn T1).

```c
stop = 1;
pthread_mutex_lock(&m);
pthread_cond_broadcast(&cv);
pthread_mutex_unlock(&m);
for (int i = 0; i < N; i++)
    pthread_join(worker[i], NULL);
```

Một trace cụ thể cho thấy vì sao thứ tự dọn dẹp quan trọng. Giả sử worker W giữ mutex M rồi gọi read() trên socket. Tại t1, main gọi pthread_cancel(W); vì read() là cancellation point, tại t2 W nhận yêu cầu, chạy cleanup handler theo LIFO rồi kết thúc. Nếu W không đăng ký handler unlock M, M vẫn bị giữ sau khi W biến mất: các worker khác chờ M vĩnh viễn, còn pthread_join(W) của main vẫn trả về bình thường vì W đã kết thúc. Nếu W có cặp pthread_cleanup_push(unlock, &M) và pthread_cleanup_pop, M được nhả tại t2 trước khi W kết thúc, và pool tiếp tục chạy. Trace này cho thấy join trả về không có nghĩa là mọi tài nguyên liên quan đã nhất quán.

Một biến thể khác của cùng vấn đề xuất hiện khi shutdown bằng cancel thay vì cờ dừng. Nếu main cancel toàn bộ worker trong lúc chúng đang chờ điều kiện trên condvar, mỗi worker chỉ thoát tại pthread_cond_wait, tức là sau khi đã nhả mutex đi kèm; nhưng nếu worker đang ở giữa đoạn cập nhật hàng đợi công việc, việc hủy có thể để hàng đợi ở trạng thái nửa vời. Vì vậy mẫu an toàn là đặt cờ dừng, đánh thức tất cả worker rồi join, để mỗi worker tự thoát ở điểm kiểm soát của nó thay vì bị cắt ngang [C-S06-004] (chưa xác minh: mới có một nguồn T1).

## Sai lầm thường gặp
- Tạo luồng ở trạng thái joinable rồi bỏ quên: tài nguyên cuối của luồng không được thu hồi, tích tụ thành zombie thread qua nhiều chu kỳ tạo mới.
- Hủy luồng đang giữ mutex mà không có cleanup handler: khóa bị treo dù luồng đã kết thúc, và các luồng còn lại chờ vô hạn.
- Dùng asynchronous cancellation cho mã có cấp phát bộ nhớ hoặc giữ khóa, vì luồng có thể dừng ở bất kỳ lệnh nào.
- Detach luồng rồi vẫn đọc dữ liệu trên stack của nó sau khi luồng kết thúc.
- Coi join là thao tác chỉ để chờ: join còn là nơi thu exit status và giải phóng tài nguyên cuối, nên bỏ qua nó là rò rỉ chứ không chỉ là thiếu đồng bộ.

## Tự kiểm tra
1. Nhớ lại: join, detach và cancel khác nhau ở điểm nào?
   Đáp án: join chờ và thu kết quả, detach để hệ thống tự dọn, cancel chỉ gửi yêu cầu phụ thuộc trạng thái đích [C-S06-001].
2. Vận dụng: một worker bị cancel trong khi đang giữ mutex. Cần thêm gì để khóa được nhả?
   Đáp án: cleanup handler đăng ký bằng push/pop thực hiện unlock [C-S06-007].
3. Nhớ lại: deferred cancellation xảy ra ở đâu và handler chạy theo thứ tự nào?
   Đáp án: tại cancellation point, handler chạy LIFO [C-S06-002].
4. Vận dụng: khi nào nên detach thay vì giữ joinable?
   Đáp án: khi không ai cần exit status và không cần chờ luồng dọn xong tài nguyên [C-S06-006] (chưa xác minh: mới có một nguồn T1).

## Đọc thêm
- pthread_join(3): https://man7.org/linux/man-pages/man3/pthread_join.3.html
- pthread_cancel(3): https://man7.org/linux/man-pages/man3/pthread_cancel.3.html
- pthreads(7): https://man7.org/linux/man-pages/man7/pthreads.7.html
- pthread_cleanup_push(3): https://man7.org/linux/man-pages/man3/pthread_cleanup_push.3.html
