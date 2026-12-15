# S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết

## Mục tiêu học
- Phân loại được ba dạng rò rỉ tài nguyên: heap, file descriptor và luồng.
- Đọc được các dấu hiệu tăng đơn điệu qua /proc và các mã lỗi EMFILE/EAGAIN tương ứng.
- Phân biệt được cache giữ tài nguyên có chủ đích với rò rỉ thật.

## Tiền đề
- S31 — Quy ước sở hữu và thứ tự giải phóng: Áp dụng được quy ước sở hữu và thứ tự giải phóng tài nguyên để tránh treo hoặc use-after-free.

## Trực giác
Hãy hình dung một bồn chứa nước có vòi nhỏ giọt: mỗi giọt không đáng kể, nhưng mực nước chỉ dâng chứ không tự giảm, và khi chạm miệng bồn thì nước tràn ra ngoài. Rò rỉ tài nguyên hoạt động đúng như vậy - mỗi vòng lặp giữ thêm một chút, tải cao hay thấp không làm mực nước hạ xuống, và khi chạm giới hạn thì các chức năng khác bắt đầu hỏng. Cache thì khác: nó là bồn có van xả, giữ nước có chủ đích nhưng xả khi cần. Câu hỏi chẩn đoán vì thế không phải là bồn có nước không, mà là mực nước có xu hướng tăng đơn điệu hay dao động quanh một mức, và có van xả hay không.

## Cơ chế chi tiết
Rò rỉ tài nguyên là tài nguyên được cấp phát nhưng không bao giờ được trả lại. Ba dạng phổ biến trong một tiến trình là khối heap còn cấp mà mất tham chiếu - Valgrind báo là block chưa free khi chương trình kết thúc - file descriptor còn mở trong bảng fd của tiến trình, và luồng joinable chưa được join hay detach, thứ mà man page pthread_join gọi là zombie thread tiêu tốn tài nguyên hệ thống. [C-S32-001]

Điểm chung là tính đơn điệu: mỗi lần chạy qua đoạn mã rò rỉ lại giữ thêm tài nguyên nên số đo tăng dần thay vì dao động theo tải. Heap làm RSS tăng; fd làm số entry trong /proc/<pid>/fd tăng tới giới hạn mềm ghi trong /proc/<pid>/limits rồi open và socket trả EMFILE; luồng tăng tới RLIMIT_NPROC hoặc threads-max và pthread_create trả EAGAIN khi hết tài nguyên. [C-S32-002]

Vì sao tính đơn điệu quan trọng khi chẩn đoán? Một chỉ số dao động - tăng khi tải cao, giảm khi rảnh - thường là cache hoặc pool có giới hạn; chỉ số chỉ tăng mới là dấu hiệu rò rỉ. Các mã lỗi EMFILE và EAGAIN là điểm cuối của đường cong: khi chúng xuất hiện, tài nguyên đã cạn, và mọi chức năng dựa trên tài nguyên đó hỏng theo chứ không riêng thao tác gây lỗi. [C-S32-002]

Điều kiện để kết luận rò rỉ là có baseline và xu hướng, không phải một điểm đo. Cùng một mức RSS cao có thể là workload lớn, cache nóng hoặc rò rỉ; chỉ khi đường cong tiếp tục đi lên qua các chu kỳ tải giống nhau mới loại được hai khả năng đầu. Vì giới hạn là hữu hạn, thời gian tới khi chạm EMFILE hay EAGAIN có thể ước lượng từ tốc độ tăng - đủ để quyết định sửa ngay hay theo dõi tiếp. [C-S32-002]

Trên server, cách quan sát rẻ nhất là đếm entry của /proc/<pid>/fd theo thời gian và so với soft limit Max open files trong /proc/<pid>/limits. Đếm định kỳ cho thấy xu hướng; so với limit cho biết còn bao nhiêu dư địa trước khi chạm EMFILE; lọc theo tiến trình bằng lsof thu hẹp về đúng tiến trình nghi vấn. [C-S32-003] (chưa xác minh: quy trình quan sát tổng hợp, chưa được đối chiếu chéo.)

Đọc /proc/<pid>/fdinfo/<n> cho biết mỗi fd trỏ tới file thường, socket, pipe, eventfd hay epoll. Phân loại này chỉ ra loại tài nguyên bị rò rỉ: nếu socket chiếm đa số và tăng đều thì nghi vấn nằm ở đường accept hoặc kết nối không đóng; nếu file thường tăng thì nghi vấn ở file log hay file dữ liệu mở mà không close. [C-S32-003] (chưa xác minh: quy trình quan sát tổng hợp, chưa được đối chiếu chéo.)

Cache cố tình giữ tài nguyên để tái sử dụng nên cần chính sách giới hạn và loại bỏ; thiếu hai thứ đó cache biến thành rò rỉ. WeakHashMap giữ key bằng tham chiếu yếu để entry tự mất khi key không còn dùng, nhưng value vẫn được giữ mạnh nên value trỏ ngược key sẽ chặn thu hồi. Hướng dẫn GC của Go cũng khuyến nghị cleanup/finalizer chỉ là fallback chứ không là cơ chế duy nhất cho tài nguyên ngoài bộ nhớ. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Chính sách cache tối thiểu gồm giới hạn kích thước và quy tắc loại bỏ; thiếu giới hạn, cache tăng theo số key duy nhất đã thấy - tức theo lịch sử chứ không theo tải hiện tại. Đây là lý do các cache production thường có TTL hoặc kích thước tối đa, và cũng là lý do rò rỉ qua cache khó phân biệt với rò rỉ thật khi chỉ quan sát từ ngoài. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Rò rỉ ẩn thường nằm ở thread-local. Giá trị gắn với key TSD chỉ được dọn nếu pthread_key_create đăng ký destructor; pthread_key_delete không gọi destructor cho các giá trị còn gắn ở các luồng khác, nên tài nguyên gắn vào key có thể sống lâu hơn key. Đây là dạng rò rỉ khó thấy vì bảng key là toàn cục còn giá trị lại nằm rải trong từng luồng. [C-S32-005]

Closure là dạng rò rỉ thứ hai: closure giữ biến môi trường đã capture theo tham chiếu hoặc move, nên closure sống lâu sẽ giữ tài nguyên lâu hơn dự kiến. Một callback đăng ký vào event loop mà không bao giờ được gỡ sẽ kéo theo mọi thứ nó capture - fd, buffer, thậm chí cả object lớn. [C-S32-005]

So sánh ba dạng: rò rỉ heap giữ vùng địa chỉ và RSS cho tới khi tiến trình thoát; rò rỉ fd giữ đối tượng kernel và số fd, bị chặn bởi RLIMIT_NOFILE; rò rỉ luồng giữ stack và task kernel, với luồng joinable đã kết thúc chỉ được giải phóng khi join hoặc detach. Cả ba đều được hệ điều hành thu hồi khi tiến trình kết thúc, nên hậu quả nặng nhất thuộc về tiến trình sống lâu - server, daemon, worker pool. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Tiến trình càng sống lâu, chi phí của rò rỉ càng lớn: một worker chạy vài giây có thể không kịp chạm giới hạn, trong khi daemon chạy nhiều tuần tích lũy đủ để chết vì EMFILE hay EAGAIN. Đây là lý do các dịch vụ dài hạn thường đặt restart định kỳ như biện pháp tạm thời - nhưng restart chỉ che dấu hiệu, không sửa quy ước sở hữu đã sai. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Về công cụ, Memcheck của Valgrind dùng dynamic binary instrumentation với các bit V/A, chạy kiểm tra leak khi chương trình kết thúc và phân loại definitely, indirectly, possibly lost cùng still reachable. Sau đó ASan và LeakSanitizer chuyển sang compiler instrumentation cộng runtime library: LSan gần như không thêm chi phí cho đến pha kiểm tra leak ở cuối tiến trình, và ASan tích hợp sẵn LSan bật mặc định trên Linux. [C-S32-006] (chưa xác minh: chi tiết lịch sử công cụ, chưa được đối chiếu chéo.)

Trong production, phát hiện rò rỉ vẫn khó vì các leak detector đầy đủ chủ yếu chạy offline - tài liệu ASan và LSan nói rõ runtime của chúng không dành để liên kết vào executable production. Vì vậy production phải quan sát gián tiếp qua /proc (fd, limits, RSS), trong khi việc phân loại rò rỉ vẫn chưa hoàn thiện (Valgrind thừa nhận cách chia still reachable/possibly lost có thể cải thiện) và cleanup/finalizer của Go không được đảm bảo chạy khi chương trình thoát. [C-S32-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Trace minh họa quy trình khoanh vùng rò rỉ fd trên một server (số fd là ký hiệu K, không phải số đo thực):
1. Ghi nhận /proc/<pid>/fd có K entry lúc khởi động.
2. Sau mỗi chu kỳ tải, K tăng đều và không giảm khi tải về 0.
3. So với Max open files trong /proc/<pid>/limits: dư địa giảm dần.
4. Khi chạm soft limit, accept trả EMFILE trong khi CPU rảnh.
5. Đọc fdinfo của các fd cao: đa số là socket - nghi vấn kết nối không được close.
6. lsof -p <pid> xác nhận danh sách socket tương ứng với các peer.
[C-S32-003] (chưa xác minh: quy trình minh họa, chưa được đối chiếu chéo.)

Với heap, phân loại của Memcheck cho một trace tương ứng:
- definitely lost: khối không còn tham chiếu nào - rò rỉ chắc chắn.
- indirectly lost: khối chỉ được giữ bởi một khối đã definitely lost.
- possibly lost: còn tham chiếu nội bộ nhưng không phải con trỏ tới đầu khối.
- still reachable: còn con trỏ hợp lệ khi thoát - thường là global hoặc cache cố ý.
Việc phân loại giúp tách rò rỉ thật khỏi tài nguyên cố ý giữ tới khi tiến trình thoát. [C-S32-006] (chưa xác minh: chi tiết công cụ, chưa được đối chiếu chéo.)

Trace cho rò rỉ luồng:
1. Mỗi request tạo một luồng joinable nhưng không join hay detach.
2. Số luồng tăng đều; stack của các luồng đã kết thúc vẫn được giữ.
3. Tới RLIMIT_NPROC hoặc threads-max, pthread_create trả EAGAIN.
4. Dịch vụ không tạo được worker mới dù CPU còn trống.
Khác với fd, luồng đã kết thúc vẫn tiêu tốn tài nguyên kernel cho tới khi được join hoặc detach - nên đếm luồng phải đếm cả phần còn sống lẫn phần đã kết thúc nhưng chưa thu hồi. [C-S32-001] [C-S32-002]

## Sai lầm thường gặp
- Coi mọi tăng trưởng bộ nhớ là rò rỉ: cache và pool tăng rồi ổn định, còn rò rỉ tăng đơn điệu. [C-S32-002]
- Không đặt giới hạn và chính sách loại bỏ cho cache: cache dần biến thành rò rỉ. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Quên destructor cho thread-local key: giá trị gắn vào key không bao giờ được dọn. [C-S32-005]
- Cho rằng luồng đã kết thúc là tài nguyên đã trả: luồng joinable còn giữ tài nguyên tới khi join hoặc detach. [C-S32-001]
- Tin WeakHashMap là đủ: value mạnh trỏ ngược key vẫn chặn thu hồi. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Chỉ đo RSS mà bỏ fd và luồng: ba loại rò rỉ có dấu hiệu và giới hạn khác nhau. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)
- Bỏ qua rò rỉ nằm trong thư viện hoặc runtime bên dưới: thread-local và closure là nơi mã ứng dụng khó thấy nhất. [C-S32-005]
- Dựa vào restart định kỳ để che rò rỉ thay vì sửa nguồn: tài nguyên vẫn bị giữ giữa các lần restart và giới hạn vẫn có thể chạm trong một chu kỳ cao điểm. [C-S32-002]

## Tự kiểm tra
1. Nhớ lại: hai mã lỗi tương ứng với cạn fd và cạn luồng là gì?
2. Nhớ lại: bốn nhóm phân loại leak của Memcheck là gì?
3. Vận dụng: một server tăng RSS đều đặn nhưng số fd ổn định - bạn kiểm tra gì tiếp theo và vì sao?
4. Vận dụng: cache tăng đều tới một mức rồi dừng - làm sao phân biệt với rò rỉ và nên xử lý thế nào?
5. Vận dụng: vì sao pthread_key_delete không đủ để dọn thread-local?
6. Nhớ lại: vì sao luồng joinable đã kết thúc vẫn được coi là rò rỉ?

## Đọc thêm
- Valgrind Memcheck manual: https://valgrind.org/docs/manual/mc-manual.html
- proc_pid_fdinfo(5): https://man7.org/linux/man-pages/man5/proc_pid_fdinfo.5.html
- proc_pid_limits(5): https://man7.org/linux/man-pages/man5/proc_pid_limits.5.html
