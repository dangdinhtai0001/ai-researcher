# S33 — Thiết bị lưu trữ: HDD, SSD, queue depth, latency

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S32 đã chỉ ra rằng buffered I/O chỉ đẩy dữ liệu vào page cache, còn direct I/O đổi thông lượng lấy quyền kiểm soát thời điểm bền vững. Nhánh này đi tiếp xuống lớp dưới: khi request đã rời bộ nhớ, thiết bị lưu trữ nhận nó với đặc tính gì? Câu trả lời gói trong ba đại lượng đo được — độ trễ một I/O, thông lượng tổng và **queue depth**, tức số I/O được giữ đồng thời in flight [C-S33-003]. Ba đại lượng này cũng là nơi các con số benchmark dễ đánh lừa nhất.

## Câu hỏi của nhánh

Vì sao SSD cần nhiều I/O song song để đạt thông lượng tối đa, HDD bị giới hạn bởi chuyển đầu từ và vòng quay ra sao, và queue depth ảnh hưởng thế nào đến IOPS lẫn độ trễ đuôi?

## Cơ chế chi tiết

Seek time và rotational latency chi phối HDD ra sao? HDD là thiết bị cơ học: đầu từ phải di chuyển tới track và đĩa phải quay cho sector tới đúng vị trí, nên truy cập ngẫu nhiên bị phạt nặng; block layer đời đầu vì thế sắp xếp request theo vị trí đầu từ thay vì theo thứ tự đến [C-S33-001]. Hệ quả là toàn bộ thiết kế hàng đợi cổ điển gắn với hình học đĩa quay, và nó chỉ đủ cho mức vài trăm IOPS [C-S33-024].

Flash dịch erase block lớn thành ghi nhỏ thế nào? SSD không có bộ phận cơ học, không chịu phạt truy cập ngẫu nhiên, và có khả năng truy cập song song cao — nên nút cổ chai chuyển từ thiết bị sang hệ điều hành [C-S33-002]. Bên trong, một SSD gồm controller và nhiều flash chip/die/plane, và controller truy cập các chip song song nên thông lượng tổng nhân theo mức song song [C-S33-005]. Cái giá là controller phải giấu FTL, garbage collection và over-provisioning sau giao diện block, trong khi host không kiểm soát được placement — đó là block interface tax [C-S33-029].

Queue depth ảnh hưởng IOPS và độ trễ đuôi ra sao? Vì mỗi I/O flash có độ trễ riêng còn tài nguyên die/kênh hữu hạn, phải giữ nhiều I/O đồng thời để lấp đầy các đơn vị song song và đạt **IOPS** cùng thông lượng tối đa; blk-mq được tạo ra chính để khai thác mức song song đó [C-S33-006]. Nhưng độ sâu lớn cũng kéo dài hàng đợi, làm tăng queueing latency và tail latency, nên điểm vận hành thực dụng là độ sâu lớn nhất còn thỏa ràng buộc độ trễ [C-S33-016]. Và vì độ trễ một I/O biến thiên mạnh ở quy mô lớn, quyết định phải dựa trên phân bố đuôi chứ không phải trung bình [C-S33-004].

## Phân tích chi tiết

### HDD: seek cộng nửa vòng quay là trần vật lý, nên locality quyết định thông lượng

Thời gian phục vụ một I/O trên HDD là tổng thời gian di chuyển đầu từ tới track, thời gian chờ sector quay tới và overhead controller. Con số minh họa: 71 IOPS tương đương access time trung bình 14,08 ms, gồm seek time, nửa vòng quay và overhead; trên cùng thang đó NVMe PCIe Gen3 có độ trễ cỡ 3–10 µs [C-S33-010] (chưa xác minh: số liệu lấy từ wiki Thomas-Krenn T3, chưa có phép đo độc lập xác nhận). Hai con số này khác nhau hàng nghìn lần, nên với HDD việc tối ưu locality bằng coalescing và sắp xếp theo vị trí đầu từ có ý nghĩa hơn hẳn việc tăng độ sâu hàng đợi [C-S33-017]. Điều này cho thấy với HDD, tăng queue depth chủ yếu mua cơ hội sắp xếp lại thứ tự phục vụ chứ không mua thêm phần cứng song song.

Ngay cả I/O tuần tự trên HDD cũng không đồng đều theo vùng đĩa. Đo trên HDD WD5002ABYS, đọc tuần tự ở đầu vùng dữ liệu đạt khoảng 111 MB/s nhưng cuối đĩa chỉ còn khoảng 62,8 MB/s vì tốc độ tuyến tính ở track trong thấp hơn [C-S33-011] (chưa xác minh: chỉ một nguồn T3, chưa lặp lại trên thiết bị khác). Nếu đổi vị trí đo sang cuối đĩa thì con số tuần tự gần như giảm một nửa, nên một benchmark không ghi rõ vùng dữ liệu là một benchmark không so sánh được. Ngược lại, SSD không có hình học quay nên việc reorder theo locality ít lợi ích, thậm chí phân tán request có thể giúp xử lý song song tốt hơn [C-S33-017].

Lịch sử kernel phản ánh đúng bước ngoặt đó. Block layer đơn queue được thiết kế cho HDD vài trăm IOPS, rồi NVMe driver vào mainline ở Linux 3.3 (2012), blk-mq hợp nhất ở 3.13 (2014), blk-mq-sched ở 4.11 với BFQ và Kyber ở 4.12, còn writeback throttling có từ 4.10 [C-S33-024]. Điều này cho thấy khi thiết bị đổi từ một cơ cấu cơ học sang hàng nghìn kênh song song, hàng đợi phải viết lại chứ không chỉ tinh chỉnh tham số.

### Flash: erase block lớn hơn đơn vị ghi, nên hoặc thiết bị giấu FTL/GC hoặc host phải gánh

Flash không có bộ phận cơ học nên nút cổ chai chuyển sang hệ điều hành [C-S33-002], nhưng song song không tự đến tay ứng dụng: một SSD gồm controller và nhiều chip/die/plane, controller truy cập chúng song song nên thông lượng tổng nhân theo mức song song [C-S33-005]. Để trình ra một ổ đĩa tuyến tính, firmware phải giữ FTL, garbage collection và over-provisioning; host gửi logical block và không kiểm soát được dữ liệu nằm ở die nào — đó là block interface tax [C-S33-029]. Điều này cho thấy độ trễ và độ biến thiên của SSD block-interface một phần là cái giá của lớp giả lập, không chỉ là giới hạn của chip nhớ.

ZNS là thí nghiệm trả lời câu hỏi bỏ lớp giả lập đó thì được gì. Trên cùng phần cứng vật lý, RocksDB tối ưu cho zone đạt p99.9 random-read latency thấp hơn ít nhất 2–4 lần và write throughput gấp 2 lần so với SSD block-interface [C-S33-013]. Điều này cho thấy phần lớn khoảng cách hiệu năng nằm ở interface chứ không ở chip nhớ. Cái được không miễn phí: ZNS chuyển GC và placement sang host, đặt ra bài toán zone size, giới hạn open zone và GC phía host vẫn đang được nghiên cứu [C-S33-029].

Một chi tiết nhỏ nhưng hay bị bỏ qua là kích thước đơn vị I/O vật lý. Logical sector 512 B là con số tương thích, còn physical sector thường 4096 B (Advanced Format); ứng dụng I/O trực tiếp phải align theo physical sector để có hiệu năng và độ tin cậy tối ưu [C-S33-014]. Điều này cho thấy buffer align theo 512 B vẫn có thể lệch đơn vị vật lý; nếu đổi phép tính offset từ logical sang physical sector thì kết quả đo mới phản ánh đúng thiết bị.

Lịch sử giao diện cũng giải thích vì sao ZNS xuất hiện muộn: giao diện block của SSD đã tồn tại hàng chục năm, ZNS mới chuyển GC/placement sang host, còn io_uring của Linux vẫn tiếp tục mở rộng với các flag mới trong giai đoạn 6.12–6.15 [C-S33-025].

### Queue depth chỉ có nghĩa khi I/O thực sự in flight: async trước, độ sâu sau

**Queue depth** là số I/O giữ đồng thời in flight; trong blk-mq mỗi hardware queue có queue_depth tag, phía ứng dụng fio điều khiển bằng iodepth (mặc định 1) [C-S33-003]. blk-mq tách software staging queue theo CPU và hardware dispatch queue theo thiết bị, loại bỏ lock đơn của request queue cũ — một trong những điểm nghẽn lớn nhất của hệ thống [C-S33-008]. Điều này cho thấy độ sâu là tài nguyên hai tầng: phần mềm giữ request theo CPU, phần cứng giới hạn số lệnh đồng thời.

Đặt iodepth=32 không tự tạo ra 32 I/O in flight. fio cảnh báo tăng iodepth vô tác dụng với ioengine đồng bộ, và trên Linux dùng libaio mà không đặt direct=1 thì buffered I/O không async nên không đạt độ sâu mong muốn [C-S33-009]. Điều này cho thấy một benchmark ghi depth 32 có thể thực chất chạy depth 1 nếu thiếu async engine; nếu đổi ioengine sang synchronous thì cùng tham số iodepth cho kết quả khác hẳn.

NVMe cho thấy trần phần cứng. Thiết kế NVMe hỗ trợ tới 64K I/O queue, mỗi queue tới 64K lệnh in flight, kèm MSI-X để nhiều CPU submit/complete song song [C-S33-007] (chưa xác minh: chỉ có một nguồn Thomas-Krenn T3). Nếu thiết bị nhận được hàng nghìn lệnh đồng thời mà kernel chỉ có một request queue thì phần cứng phải chờ phần mềm — đúng điểm nghẽn mà blk-mq loại bỏ [C-S33-008]. Điều này cho thấy queue depth hiệu dụng bị chặn bởi tầng thấp nhất trong chuỗi phần mềm, không chỉ bởi ổ.

Ba hệ điều hành cùng giải bài toán completion-based nhưng khác API. Linux dùng blk-mq nhiều queue cộng io_uring với submission/completion ring dùng chung giữa user và kernel; Windows dùng synchronous hoặc asynchronous overlapped I/O với FILE_FLAG_OVERLAPPED, OVERLAPPED và I/O completion ports; FreeBSD quản lý thiết bị lưu trữ như thiết bị SCSI trực tiếp (da) qua GEOM với camcontrol [C-S33-026]. Trên Linux, io_uring cho phép vừa submit vừa chờ completion trong cùng một syscall io_uring_enter (to_submit + min_complete), giảm số lần chuyển vào kernel so với một syscall cho một I/O [C-S33-028]. Trên Windows, handle mở cho async không duy trì file pointer — offset truyền qua OVERLAPPED — còn handle synchronous thì hệ thống tự cập nhật [C-S33-027]. Điều này cho thấy cùng một mô hình async nhưng lập trình viên phải nhớ ai giữ trạng thái: ring trong kernel hay OVERLAPPED trong user.

Async không miễn phí. Với thao tác nhanh, overhead xử lý request và signal của kernel có thể khiến async kém lợi hơn synchronous, nên cần chọn theo kích thước và tốc độ I/O [C-S33-018]. Điều này cho thấy queue depth là công cụ cho I/O đủ chậm hoặc đủ nhiều để chi phí async được hoàn lại; ngược lại, async có thể thua synchronous.

### Độ trễ đuôi: depth lớn kéo throughput lên nhưng đuôi dài ra

Latency là thời gian hoàn thành một I/O và biến thiên mạnh ở quy mô lớn; phải nhìn phân bố đuôi chứ không chỉ trung bình, và hệ thống được thiết kế theo hướng đó gọi là tail-tolerant [C-S33-004]. Với queue depth, độ sâu lớn tăng throughput nhờ song song nhưng tăng queueing latency và tail latency; cách thực dụng là chọn độ sâu lớn nhất còn thỏa ràng buộc độ trễ, ví dụ fio latency_target/latency_percentile dò từ 1 đến 128 [C-S33-016]. Điều này cho thấy mục tiêu tối ưu không phải IOPS cực đại mà là điểm gãy nơi đuôi bắt đầu dài ra.

Ví dụ writeback throttling cho thấy can thiệp hàng đợi ghi đổi được đuôi: worst-case request trên ổ quay giảm từ 6,5 giây xuống 478 ms; write lifetime hints giảm 25–30% lượng ghi vật lý trong workload database [C-S33-012] (chưa xác minh: số liệu từ một bài LWN T3, chưa được tái lập độc lập). Điều này cho thấy đuôi có thể được cắt bằng chính sách hàng đợi ghi, không chỉ bằng phần cứng nhanh hơn. Nếu bỏ throttle thì worst-case lại quay về mức hàng giây như trước can thiệp [C-S33-012].

Vấn đề còn mở là giữ đuôi latency thấp khi hệ thống lớn lên hoặc utilization tăng, cùng hiện tượng noisy neighbor; hướng giải được nêu là kỹ thuật tail-tolerant thay vì over-provisioning, và kernel còn hướng tới I/O determinism cho từng ứng dụng [C-S33-030].

### Đo đạc: precondition, cache setting và thứ tự completion quyết định con số

Benchmark SSD trên ổ mới hoặc zero-data sẽ lạc quan vì controller có thể nén dữ liệu và hiệu năng ghi giảm khi gần đầy; cần Secure Erase hoặc precondition, dùng random data và giữ cùng cache settings khi so sánh [C-S33-020] (chưa xác minh: một nguồn T3). Nếu đổi sang ổ đã dùng đầy và dữ liệu ngẫu nhiên thì con số có thể thấp hơn hẳn, nên mọi so sánh SSD phải kèm trạng thái ổ.

Hai niềm tin phổ biến về ghi dữ liệu đều sai. Đánh đổi buffered và direct I/O là: O_DIRECT cho ứng dụng tự quản cache nhưng thường làm giảm hiệu năng và không tự bảo đảm đồng bộ — muốn dữ liệu xuống thiết bị phải dùng O_SYNC/O_DSYNC [C-S33-015]. Cụ thể hơn, man page nói rõ phải kèm O_SYNC mới có bảo đảm, và trộn O_DIRECT với I/O thường hoặc mmap trên cùng file còn làm throughput tệ hơn [C-S33-021]. write() cũng không có nghĩa dữ liệu đã xuống đĩa — nó nằm trong page cache; chỉ O_SYNC/O_DSYNC hoặc fsync/fdatasync mới buộc dữ liệu và metadata cần thiết xuống thiết bị [C-S33-022]. Điều này cho thấy direct I/O giải quyết chuyện cache nhưng không giải quyết durability; chương S32 đã tách hai khái niệm đó.

Cuối cùng là thứ tự completion. Giả định completion order trùng submission order là sai: block layer và device protocol không bảo đảm, completion của io_uring cũng không theo thứ tự, nên cần IOSQE_IO_DRAIN, linked SQE hoặc chờ CQE khi cần ordering [C-S33-019]. Trên Windows, hai lỗi lifetime hay gặp là đặt OVERLAPPED trên stack hoặc giải phóng buffer khi async chưa xong, và chờ trên file handle thay vì event của từng OVERLAPPED vì handle chỉ báo hiệu chung [C-S33-023]. Điều này cho thấy buffer và OVERLAPPED phải sống ít nhất bằng I/O — đó là hợp đồng lifetime chứ không phải chi tiết phụ.

## Bảng so sánh hoặc ma trận

Bảng: HDD, SSD block-interface và ZNS theo giới hạn chính, cách khai thác song song và rủi ro khi đo

| Tiêu chí | HDD cơ học | SSD block-interface | ZNS |
|---|---|---|---|
| Giới hạn chính | Seek + vòng quay [C-S33-001] | Song song die/kênh; FTL, GC, over-provisioning [C-S33-005] [C-S33-029] | Host quản lý zone, GC, placement [C-S33-029] |
| Cách khai thác | Locality, sắp xếp request [C-S33-017] | Queue depth cao để lấp die [C-S33-006] | RocksDB tối ưu cho zone [C-S33-013] |
| Số liệu đo | ~111 MB/s đầu đĩa, ~62,8 MB/s cuối đĩa [C-S33-011] (chưa xác minh) | p99.9 đọc ngẫu nhiên làm mốc [C-S33-013] | p99.9 thấp hơn ≥2–4×, write 2× [C-S33-013] |
| Rủi ro khi đo | Vùng dữ liệu khác nhau cho số khác nhau [C-S33-011] | Precondition và cache settings [C-S33-020] (chưa xác minh) | So sánh khác interface [C-S33-013] |

Đọc bảng theo hàng cho thấy cùng một câu hỏi nút cổ chai ở đâu có ba câu trả lời: HDD ở cơ cấu cơ học, SSD block ở lớp giả lập block cộng song song die, ZNS ở trách nhiệm host. Tiêu chí quyết định khi chọn vì thế không phải loại thiết bị nhanh nhất mà là ai quản lý placement: thiết bị giấu thì dễ dùng nhưng host khó kiểm soát, host giữ thì kiểm soát được nhưng phải tự lo GC [C-S33-029], còn bằng chứng hiệu năng hiện có cho thấy interface mới hơn thắng ở đuôi đọc và thông lượng ghi [C-S33-013].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế nhất không phải IOPS trung bình mà là đuôi độ trễ khi queue depth và số tenant tăng: độ sâu lớn mua throughput nhưng kéo dài hàng đợi, và completion không theo thứ tự khiến ứng dụng giữ buffer lâu hơn dự kiến [C-S33-016] [C-S33-019]. Rủi ro thứ hai là rủi ro đo đạc: năm con số quan trọng trong chương — NVMe queue, độ trễ NVMe/HDD, thông lượng HDD theo vùng đĩa, writeback throttling và precondition benchmark — đều chưa xác minh, chủ yếu từ một nguồn T3 đơn lẻ [C-S33-007] [C-S33-010] [C-S33-011] [C-S33-012] [C-S33-020]. Rủi ro thứ ba là nhầm O_DIRECT với durability: direct I/O bỏ page cache nhưng không bảo đảm dữ liệu xuống thiết bị nếu thiếu O_SYNC [C-S33-021] [C-S33-022]. Trong khi đó bài toán đuôi latency và noisy neighbor vẫn mở [C-S33-030].

## Điều chỉnh nhận thức

Ba hiểu biết nên sửa sau nhánh này. Thứ nhất, SSD không miễn nhiễm với hàng đợi: thiếu async và độ sâu thì mức song song bên trong SSD không được dùng [C-S33-006] [C-S33-009]. Thứ hai, queue depth không phải càng cao càng tốt: điểm tối ưu là độ sâu lớn nhất còn thỏa ràng buộc đuôi [C-S33-016], và đuôi phụ thuộc utilization lẫn noisy neighbor chứ không chỉ thiết bị [C-S33-004] [C-S33-030]. Thứ ba, write() và O_DIRECT đều không phải cam kết bền vững; cam kết nằm ở O_SYNC/O_DSYNC, fsync/fdatasync [C-S33-021] [C-S33-022]. Câu hỏi còn mở đúng như câu hỏi của nhánh: độ sâu tối ưu cho một workload cụ thể vẫn phải đo bằng latency_percentile chứ không suy ra được từ thông số thiết bị [C-S33-016].
