# S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu

## Mục tiêu học
- Phân tích được ảnh hưởng của seek và sector hóa đến độ trễ đọc/ghi trên HDD so với SSD.
- So sánh được mq-deadline, kyber và BFQ theo mục tiêu độ trễ, thông lượng và công bằng.
- Đọc được số liệu block layer để phân biệt độ sâu hàng đợi với độ trễ thực tế.

## Tiền đề
- S26 — Interrupt, DMA và trình điều khiển thiết bị: Mô tả được đường đi của một interrupt từ thiết bị đến driver và chi phí xử lý.

## Trực giác
Hãy hình dung HDD như một giá hàng tròn quay đều, còn đầu từ là cánh tay phải chạy ngang để với đúng kệ rồi chờ đúng món đi ngang qua. Mỗi lần đổi kệ là một lần seek đắt đỏ; vì thế thứ tự các yêu cầu quan trọng hơn số lượng yêu cầu. SSD thì giống một tủ hồ sơ không có cánh tay: lấy nhiều ngăn cùng lúc được, nhưng ghi đè một hồ sơ lại kéo theo việc dọn cả ngăn. Lập lịch I/O vì thế không chỉ là xếp hàng, mà là chọn giữa việc chờ cho đầu từ đi một vòng dài hay phục vụ sớm vài yêu cầu nhỏ.

## Cơ chế chi tiết
HDD lưu dữ liệu trên các platter quay đều và đọc/ghi sector bằng cách seek đầu từ đến track rồi chờ sector quay tới, nên truy cập ngẫu nhiên chậm, cỡ 5-10 ms, còn truy cập tuần tự nhanh nhờ mật độ bit cao; SSD flash không có bộ phận cơ học và không chịu phạt random access như vậy [C-S27-001]. Cả hai loại đều lộ ra cùng một interface mảng sector, thường 512 byte, nhưng HDD cần reorder request theo vị trí đầu từ còn SSD được hưởng lợi từ nhiều queue song song; filesystem dùng block lớn 4 KB để giảm bookkeeping và seek [C-S27-002]. Sự khác biệt về bản chất phần cứng này quyết định mọi lựa chọn lập lịch phía sau.

Trên nền blk-mq, mq-deadline gán deadline, tức thời điểm hiện tại cộng read_expire hoặc write_expire, cho từng request, ưu tiên đọc, và xếp batch theo hướng đọc/ghi trong thứ tự sector tăng dần; fifo_batch quyết định cân bằng giữa độ trễ từng request và thông lượng tổng [C-S27-003]. Cách làm này phù hợp với HDD: đi theo hướng sector tăng dần là giảm seek, còn deadline bảo đảm không request nào bị đói quá lâu.

Kyber đi theo hướng ngược lại về tham số hóa: nó chỉ có hai tham số mục tiêu là độ trễ đọc và độ trễ ghi đồng bộ; nó throttle request để đạt các mục tiêu đó và là một trong các scheduler chọn được qua sysfs [C-S27-004]. Thay vì cố đoán thứ tự đĩa, kyber giới hạn số request đang xử lý để giữ độ trễ trong mục tiêu, phù hợp với thiết bị nhanh nơi hàng đợi sâu không còn là miễn phí.

BFQ là proportional-share scheduler chia băng thông theo trọng số, không chỉ thời gian; mặc định nó ưu tiên độ trễ hơn thông lượng, dùng B-WF2Q+ trên cây đỏ-đen với độ phức tạp O(log N), và hoạt động cả với thiết bị multi-queue [C-S27-005]. Đây là lựa chọn khi cần công bằng giữa nhiều tiến trình hoặc nhiều nhóm hơn là tối đa IOPS.

Hai tham số nhỏ lại quyết định lớn. fifo_batch nhỏ giảm độ trễ từng request còn giá trị lớn hơn tăng thông lượng; deadline chỉ kiểm tra expiry giữa các batch để tránh seek thêm, nên tham số này là điểm cân bằng trực tiếp giữa độ trễ và thông lượng [C-S27-009]. BFQ mặc định ưu tiên độ trễ: nó có thể idle thiết bị để đảm bảo service guarantee, đánh đổi thông lượng; với flash có queue nội bộ, slice_idle=0 thường cho thông lượng tốt hơn [C-S27-010]. Như vậy cùng một scheduler có thể là lựa chọn đúng trên HDD và sai trên NVMe, đơn giản vì thiết bị đã tự xếp hàng lệnh.

Danh sách scheduler hiện hành gồm mq-deadline, none, bfq và kyber; có thể đổi trên từng thiết bị bằng cách ghi tên vào /sys/block/<dev>/queue/scheduler [C-S27-006]. blk-mq được đưa vào vì thiết kế một hàng đợi một khóa không mở rộng tốt trên SMP và không khai thác được song song của SSD/NVM; thiết kế mới tạo software staging queue riêng theo CPU/node và các hardware dispatch queue ánh xạ submission queue/DMA ring của driver [C-S27-014]. Các scheduler Linux hiện đại là pluggable và chọn được lúc chạy qua sysfs, khác với mô hình elevator một hàng đợi thời HDD [C-S27-015]. I/O priority chỉ tác dụng khi scheduler hỗ trợ; ioprio_set là syscall cũ của Linux và thời kỳ đầu chỉ CFQ hỗ trợ, còn BFQ hiện nay vẫn phục vụ ioprio class theo thứ tự ưu tiên nghiêm ngặt [C-S27-016]. Nhóm nhận định về danh sách scheduler, lịch sử blk-mq và ioprio này chưa xác minh vì chủ yếu dựa trên tài liệu kernel đơn lẻ, chưa có nguồn độc lập thứ hai.

Hai hệ quả tinh vi hơn là thứ tự hoàn thành và giới hạn của idling. blk-mq không bảo đảm thứ tự hoàn thành request; tầng cao hơn như filesystem phải xử lý, và điều này quan trọng vì crash consistency phụ thuộc thứ tự ghi log trước khi install [C-S27-021]. Với thiết bị flash có xếp hàng lệnh nội bộ (NCQ), idling của BFQ luôn bất lợi cho thông lượng và hiện chưa có giải pháp cung cấp đồng thời bảo đảm dịch vụ mạnh lẫn thông lượng tối ưu [C-S27-020]. Hai nhận định này chưa xác minh vì dựa trên tài liệu blk-mq và BFQ của kernel.

Phần quan sát cũng đáng bàn. /sys/block/<dev>/stat chứa 17 giá trị gồm read/write I/O, merges, sectors, ticks, in_flight, io_ticks và time_in_queue; read/write ticks là tổng thời gian chờ tính bằng ms nên có thể tăng nhanh hơn 1000 mỗi giây khi nhiều request cùng chờ [C-S27-007]. Vì time_in_queue cộng dồn thời gian chờ của từng request đang xếp hàng, cùng một khoảng thời gian thực với queue depth lớn sẽ cho giá trị lớn hơn nhiều lần; so sánh in_flight và time_in_queue là cách đọc độ sâu hàng đợi và độ trễ thay vì chỉ nhìn thông lượng [C-S27-008]. Về độ bền, thiết bị có volatile write-back cache báo hoàn tất I/O trước khi dữ liệu thực sự nằm trên bộ nhớ bền; vì vậy fsync, sync hay unmount phải buộc flush cache (REQ_PREFLUSH) hoặc dùng FUA để đảm bảo dữ liệu không mất khi mất điện [C-S27-011]. Trên HDD, bố cục file rải rác gây seek liên tục giữa inode và nội dung nên grep trong thư mục nhiều file chậm hẳn so với bố cục gần nhau [C-S27-012]. SSD không sửa flash tại chỗ: nó ghi dữ liệu vào vị trí mới và cập nhật mapping table, xóa cả erase block khi mọi sector trong đó đã chuyển đi; ghi nhỏ, ngẫu nhiên vì thế gây write amplification và mài mòn [C-S27-013]. HDD cần reorder request theo vị trí đầu từ vì seek đắt, còn SSD/NVMe xử lý song song nhiều queue nên trọng tâm chuyển sang giảm khóa và khai thác parallelism; scheduler vẫn hữu ích cho fairness và độ trễ [C-S27-018]. Các nhận định trong đoạn này chưa xác minh vì nguồn hiện có là tài liệu kernel và ghi chú bài giảng, chưa được kiểm chứng độc lập.

## Ví dụ
Một phép tính nhỏ cho thấy vì sao seek quan trọng. Với HDD có truy cập ngẫu nhiên cỡ 5-10 ms, 100 lần đọc ngẫu nhiên tốn khoảng 0,5-1 giây chỉ để chờ cơ học, chưa tính thời gian truyền dữ liệu; cùng 100 lần đọc tuần tự thì nhanh hơn nhiều vì đầu từ gần như không phải đổi track [C-S27-001]. Đây chính là lý do mq-deadline xếp batch theo sector tăng dần thay vì phục vụ theo thứ tự đến [C-S27-003].

Ví dụ thứ hai là đọc /sys/block/<dev>/stat khi nghi ngờ đĩa chậm. Bạn thấy in_flight tăng trong khi thông lượng đo được gần như không đổi; time_in_queue tăng nhanh hơn nhiều so với số I/O hoàn tất, nghĩa là các request đang xếp chồng chứ không phải thiết bị bỗng chậm đi [C-S27-008]. Cùng một khoảng thời gian thực, queue depth càng lớn thì time_in_queue càng lớn hơn nhiều lần, nên so sánh hai chỉ số này là cách phân biệt hàng đợi sâu với độ trễ thực [C-S27-007]. Hai ví dụ chi tiết về số liệu này chưa xác minh vì dựa trên tài liệu thống kê block của kernel.

Ví dụ thứ ba là chọn scheduler theo workload. Một job biên dịch ghi nhiều file nhỏ trên HDD sẽ thấy lợi ích từ việc gộp ghi và xếp theo sector của mq-deadline, vì mỗi lần nhảy giữa inode và nội dung là một lần seek [C-S27-012] [C-S27-003]. Trên cùng workload nhưng chạy trên NVMe nhiều queue, việc giữ độ trễ mục tiêu bằng kyber hoặc tắt idling của BFQ bằng slice_idle=0 thường hợp lý hơn là cố reorder theo địa chỉ [C-S27-004] [C-S27-010]. Hai gợi ý cấu hình này chưa xác minh vì dựa trên tài liệu kernel mô tả scheduler.

## Sai lầm thường gặp
- Chỉ nhìn thông lượng để đánh giá đĩa. in_flight và time_in_queue mới cho biết độ sâu hàng đợi và độ trễ [C-S27-008], chưa xác minh vì dựa trên tài liệu kernel.
- Tin rằng write() hoàn tất là dữ liệu đã bền. Với write-back cache, fsync hoặc FUA mới là thứ buộc dữ liệu xuống bộ nhớ bền [C-S27-011], chưa xác minh vì dựa trên tài liệu kernel và ghi chú bài giảng.
- Đặt nội dung file rải rác trên HDD rồi ngạc nhiên vì grep chậm [C-S27-012], chưa xác minh vì nguồn là ghi chú bài giảng.
- Nghĩ SSD không cần scheduler vì không có seek. Scheduler vẫn hữu ích cho fairness và độ trễ [C-S27-018], chưa xác minh.
- Giả định request hoàn thành đúng thứ tự gửi. blk-mq không bảo đảm điều đó, nên crash consistency phải do tầng trên lo [C-S27-021], chưa xác minh.
- Dùng một scheduler cho mọi thiết bị. Cùng một lựa chọn có thể đúng trên HDD nhưng sai trên flash có queue nội bộ, nơi idling làm mất thông lượng [C-S27-010].

## Tự kiểm tra
1. Nhớ lại: vì sao HDD cần reorder request theo vị trí đầu từ còn SSD thì không?
2. Vận dụng: một máy chủ cơ sở dữ liệu chạy trên NVMe có nhiều tiến trình cùng ghi log và đọc bảng. Nên chọn mq-deadline, kyber hay BFQ? Nêu trade-off.
3. Nhớ lại: fifo_batch lớn ảnh hưởng gì đến độ trễ và thông lượng?
4. Vận dụng: bạn đọc được time_in_queue tăng nhanh trong khi IOPS không đổi. Kết luận hợp lý là gì?

## Đọc thêm
- Linux kernel, Block layer: https://docs.kernel.org/block/blk-mq.html (T1)
- Linux kernel, mq-deadline tunables: https://docs.kernel.org/block/deadline-iosched.html (T1)
- Linux kernel, BFQ: https://docs.kernel.org/block/bfq-iosched.html (T1)
- Linux kernel, Kyber: https://docs.kernel.org/block/kyber-iosched.html (T1)
- Linux kernel, Block statistics: https://docs.kernel.org/block/stat.html (T1)
- OSTEP, phần Persistence: https://pages.cs.wisc.edu/~remzi/OSTEP/ (T1)
