## Glossary

| Thuật ngữ | VI | Định nghĩa | Chương |
|---|---|---|---|
| Backpressure | Điều tiết ngược | Cơ chế làm chậm nguồn sinh việc khi hệ phía sau không theo kịp. | S35 |
| Condition variable | Biến điều kiện | Cơ chế chờ sự kiện đi kèm mutex, cho phép luồng ngủ đến khi điều kiện đổi. | S14 |
| Context switch | Chuyển ngữ cảnh | Thao tác lưu trạng thái tác vụ đang chạy và khôi phục trạng thái tác vụ kế tiếp. | S10 |
| Copy-on-write | Sao chép khi ghi | Kỹ thuật chia sẻ trang vật lý cho đến khi một bên ghi thì mới sao chép. | S23 |
| Critical section | Miền găng | Đoạn mã truy cập tài nguyên chia sẻ cần được loại trừ tương hỗ. | S12 |
| Deadlock | Bế tắc | Tập tác vụ chờ nhau vĩnh viễn vì mỗi tác vụ giữ tài nguyên tác vụ khác cần. | S15 |
| File descriptor | Bộ mô tả tệp | Số nguyên đại diện cho tài nguyên I/O mở trong bảng mô tả của tiến trình. | S30 |
| Futex | Futex | Cơ chế kernel hỗ trợ chờ/thức cho mutex cài đặt chủ yếu ở user space. | S13 |
| Mutex | Khóa loại trừ tương hỗ | Khóa đảm bảo tại một thời điểm chỉ một luồng vào miền găng. | S13 |
| Page cache | Bộ đệm trang | Vùng RAM kernel giữ dữ liệu tệp đĩa để tăng tốc đọc và gom ghi. | S28 |
| Page fault | Lỗi trang | Sự kiện khi truy cập trang chưa có ánh xạ hoặc chưa hiện diện trong RAM. | S20 |
| Page table | Bảng trang | Cấu trúc dữ liệu ánh xạ trang địa chỉ ảo sang khung vật lý. | S19 |
| Process | Tiến trình | Chương trình đang thực thi với không gian địa chỉ và tài nguyên riêng. | S01 |
| Process Control Block | Khối điều khiển tiến trình | Cấu trúc dữ liệu kernel lưu trạng thái và tài nguyên của tiến trình. | S05 |
| Race condition | Điều kiện tranh chấp | Kết quả phụ thuộc vào thứ tự xen kẽ không xác định của các thao tác đồng thời. | S12 |
| Resource leak | Rò rỉ tài nguyên | Tài nguyên được cấp phát nhưng không bao giờ giải phóng, tích lũy theo thời gian. | S32 |
| Run queue | Hàng đợi sẵn sàng | Hàng đợi các tác vụ ở trạng thái runnable chờ CPU. | S07 |
| Scheduler | Bộ lập lịch | Thành phần kernel chọn tác vụ nào chạy trên CPU tiếp theo. | S07 |
| Semaphore | Đèn hiệu | Bộ đếm đồng bộ điều khiển số đơn vị tài nguyên được truy cập đồng thời. | S14 |
| Thrashing | Trượt trang quá mức | Hệ thống dành phần lớn thời gian nạp/thải trang thay vì thực thi hữu ích. | S22 |
| Thread | Luồng | Đơn vị thực thi trong tiến trình, chia sẻ không gian địa chỉ với các luồng khác. | S01 |
| Thread Control Block | Khối điều khiển luồng | Cấu trúc dữ liệu kernel lưu trạng thái thực thi của một luồng. | S05 |
| Thundering herd | Bầy thức giấc | Hiện tượng nhiều tác vụ cùng thức dậy cho một sự kiện, tranh nhau xử lý. | S39 |
| Time slice | Lượng tử thời gian | Khoảng thời gian tối đa một tác vụ chạy trước khi bị xem xét chiếm CPU lại. | S08 |
| TLB | TLB | Cache phần cứng lưu các ánh xạ trang gần nhất để tăng tốc chuyển địa chỉ. | S19 |
| Virtual memory | Bộ nhớ ảo | Lớp trừu tượng ánh xạ địa chỉ ảo của tiến trình sang bộ nhớ vật lý hoặc đĩa. | S19 |
