# S36 — Chẩn đoán deadlock: lockdep, thread dump, timeout

<!-- drp-meta: profile=report kind=deep_dive -->

Khi một tiến trình đứng im, câu hỏi thực tế không phải là «deadlock là gì» mà là «làm sao biết chắc đây là deadlock chứ không phải chỉ chậm». Chương này tiếp cận câu hỏi đó qua ba nguồn bằng chứng khác nhau về bản chất: một bộ kiểm thứ tự khóa chủ động (Lockdep), một ảnh chụp trạng thái thread (thread dump) và một tín hiệu thụ động (timeout/watchdog). Chẩn đoán deadlock là việc thu bằng chứng cho thấy một tập tác nhân bị chặn vĩnh viễn trong chu trình phụ thuộc lẫn nhau, chứ không chỉ chậm; đây là vấn đề liveness, và chu trình phụ thuộc là đặc trưng cốt lõi cần chứng minh [C-S36-001].

## Câu hỏi của nhánh

Nhánh này trả lời: làm sao chứng minh một tiến trình đang deadlock chứ không chỉ chậm, và mỗi công cụ đóng góp loại bằng chứng nào? Câu hỏi được tách thành ba phần tương ứng ba bước lập luận: Lockdep phát hiện thứ tự khóa nguy hiểm ở đâu, thread dump cho thấy gì trong chu trình chờ, và vì sao timeout là bằng chứng yếu hơn. Phạm vi ở đây là chẩn đoán và thu bằng chứng; phòng ngừa bằng lock ordering hay xử lý sự cố bằng retry giao dịch là chủ đề thiết kế riêng, dù chúng cùng dựa trên khái niệm chu trình [C-S36-002]. Nói cách khác, nhánh này không hỏi «sửa deadlock thế nào» mà hỏi «biết chắc nó là deadlock bằng dữ liệu nào».

## Phân tích chi tiết

### Lockdep phát hiện thứ tự khóa nguy hiểm ở đâu?

Lockdep (bộ kiểm thứ tự khóa) là runtime locking correctness validator của Linux. Đơn vị làm việc của nó không phải từng mutex cụ thể mà là lock-class: một lớp gồm mọi lock giống nhau về luật khóa, dù có hàng nghìn thể hiện. Nó theo dõi phụ thuộc giữa các lớp, trong đó cạnh L1→L2 nghĩa là có lúc L2 được acquire khi đang giữ L1; chính vì vậy Lockdep chứng minh được tính đúng của thứ tự khóa ngay cả khi kịch bản đa CPU phức tạp chưa từng xảy ra [C-S36-003].

Điểm phát hiện nằm trên đường acquire, không phải lúc hệ thống đã chết. Mỗi lần lấy lock mới, validator kiểm tra vi phạm giữa lock mới và mọi lock đang giữ: cấm acquire cùng một lock-class hai lần, và cấm tồn tại đồng thời L1→L2 lẫn L2→L1 vì chúng tạo vòng có thể dẫn tới deadlock [C-S36-004]. Nó còn theo dõi trạng thái sử dụng theo ngữ cảnh hardirq/softirq và read-lock; cặp hardirq-safe → hardirq-unsafe bị cấm vì interrupt có thể xen vào giữa chừng và tạo lock inversion [C-S36-005]. Đây là lý do Lockdep bắt được lỗi thứ tự khóa trước khi có ai thực sự chờ ai.

Cái giá của khả năng đó là chi phí. Mỗi lock acquire phải kiểm tra với mọi lock đang giữ, tức O(N²); tài liệu kernel mô tả đây là lượng kiểm tra khổng lồ và chỉ khả thi nhờ tối ưu hóa chuỗi hash [C-S36-016]. Hệ quả là số lock-class bị giới hạn (MAX_LOCKDEP_KEYS, mặc định 8191), và load/unload module lặp lại có thể làm rò rỉ class [C-S36-035]. Lockdep vì thế là công cụ debug chứ không phải thứ bật mặc định trên mọi hệ thống production.

Ví dụ về dạng bằng chứng: báo cáo Lockdep in dòng trạng thái như (&sio_locks[i].lock){-.-.}, trong đó các bit mã hóa việc lock từng được acquire khi irq disabled hoặc trong irq context [C-S36-010]. ThreadSanitizer dùng cùng ý tưởng đồ thị và in chu trình M0 → M1 → M0 khi hai mutex được lấy ngược chiều [C-S36-012]. Nhưng phải đọc báo cáo cho đúng: witness, cơ chế lock validation của FreeBSD, cũng báo lock order reversal, và một LOR không có nghĩa hệ thống đang deadlock, vì witness là conservative nên có thể false positive; báo cáo đúng cũng chỉ là cảnh báo rằng deadlock có thể đã xảy ra [C-S36-022].

Lịch sử cho thấy đây là họ ý tưởng được phát triển độc lập nhiều nơi: Lockdep được khởi xướng bởi Ingo Molnar với bổ sung của Arjan van de Ven, còn witness xuất hiện lần đầu trong BSD/OS 5.0 và được import vào FreeBSD 5.0 [C-S36-028][C-S36-026]. Tóm lại, Lockdep phát hiện ngay tại thời điểm acquire, khi cạnh ngược chiều lần đầu được quan sát, kể cả khi chưa từng có hai thread chạy đồng thời [C-S36-040]. Vì báo cáo là deadlock tiềm năng chứ không phải thực tế, nó cần được triage; ngược lại thread dump chỉ thấy vòng đang tồn tại nhưng bỏ sót vòng tiềm năng chưa xảy ra [C-S36-041].

### Thread dump cho thấy gì trong chu trình chờ?

Thread dump (bản ghi luồng) là ảnh chụp toàn bộ thread kèm trạng thái và stack. Với JVM, jstack in stack Java và có thực hiện deadlock detection, còn ThreadMXBean.findDeadlockedThreads trả về ID các thread nền tảng mắc vòng chờ object monitor hoặc ownable synchronizer, hoặc null nếu không có [C-S36-007]. Điểm mạnh của nó là nhìn thấy đúng chu trình: mỗi thread giữ một lock và chờ lock do thread kế tiếp trong vòng giữ, đúng định nghĩa deadlock theo quan hệ «đang chờ monitor/synchronizer do thread khác sở hữu» [C-S36-036].

Một dump cụ thể của HotSpot liệt kê từng thread với state (RUNNABLE, BLOCKED, WAITING, TIMED_WAITING...) và stack, và việc dump không làm dừng ứng dụng [C-S36-013]. Nhưng một dump chỉ là ảnh chụp một thời điểm; tài liệu Oracle khuyến nghị lấy chuỗi dump khi cần xác định thread nào liên tục bận hoặc đang lặp, và state trong dump giúp phân biệt BLOCKED chờ monitor với RUNNABLE [C-S36-037]. Với deadlock, chuỗi dump càng giá trị: nếu cùng một tập thread giữ nguyên trạng thái chờ và stack qua nhiều lần chụp, khả năng «chỉ chậm» giảm mạnh.

Ví dụ kinh điển từ MIT 6.031: hai thread cùng chạy friend/defriend trên hai đối tượng Wizard theo chiều ngược nhau sẽ nhanh chóng deadlock vì mỗi thread giữ monitor của một đối tượng và chờ monitor của đối tượng kia [C-S36-014]. Trong dump, hai thread này sẽ hiện BLOCKED với dòng chờ monitor của nhau, tạo thành vòng hai nút - đúng dạng dễ đọc nhất của deadlock. Nếu đổi code sang lock ordering theo tên, vòng không thể hình thành; đó là phản chứng cho thấy dump phản ánh cấu trúc khóa chứ không chỉ «ứng dụng chậm».

Thread dump cũng có giới hạn. ThreadMXBean không hỗ trợ thread ảo, nên vòng deadlock có thread ảo không được findDeadlockedThreads phát hiện, dù dump của HotSpot vẫn chứa platform thread và virtual thread đã mount [C-S36-008]. Bản thân jstack bị Oracle đánh dấu experimental/unsupported và có thể biến mất trong bản JDK sau; tài liệu khuyến nghị dùng jcmd hoặc jhsdb jstack thay thế vì chẩn đoán tốt hơn và overhead thấp hơn [C-S36-019].

Ở tầng database, detector vòng chờ của lock manager đóng vai trò tương tự nhưng mạnh hơn: PostgreSQL và InnoDB đều tự phát hiện deadlock và rollback một transaction làm victim; PostgreSQL nói rõ khó dự đoán victim nào, còn MySQL nhấn mạnh ứng dụng vẫn phải xử lý trường hợp phải retry [C-S36-015]. Đây là bằng chứng chủ động: detector đi theo vòng và hành động, chứ không chỉ hiển thị một ảnh chụp.

### Vì sao timeout là bằng chứng yếu hơn?

Timeout là tín hiệu thụ động: nó nói «đã lâu chưa xong», không nói «không thể xong». Trong PostgreSQL, server chỉ chạy deadlock check sau khi một transaction chờ lock quá deadlock_timeout (mặc định 1 giây) vì check tương đối đắt; trong kernel, hung task detector chỉ báo task ở trạng thái D không được schedule quá hung_task_timeout_secs [C-S36-009]. Watchdog cũng cùng bản chất: watchdog_thresh mặc định 10 giây là đánh đổi giữa phản ứng nhanh với lockup và overhead phát hiện, softlockup threshold là 20 giây, còn hard lockup có thể mất 6 đến 20 giây mới lộ [C-S36-020].

Các tham số này đều là đánh đổi có ý thức. Tăng deadlock_timeout giảm thời gian lãng phí cho những lần check không cần thiết nhưng làm chậm báo lỗi deadlock thật; mặc định 1 giây được xem là nhỏ nhất hợp lý, và server tải cao nên tăng [C-S36-017]. InnoDB mặc định bật detection, nhưng nếu tắt innodb_deadlock_detect thì nó dựa vào innodb_lock_wait_timeout để rollback transaction bị kẹt - tức chọn giữa phát hiện chính xác và chi phí/độ trễ của timeout [C-S36-018]. Thư viện parking_lot còn cho thấy một khía cạnh tinh tế: các wait có deadline không được báo là deadlock vì chúng có thể tự hết bằng timeout [C-S36-025].

Vì sao đây là bằng chứng yếu? Timeout chỉ chứng minh chưa hoàn thành trong T giây, không chứng minh không thể hoàn thành. PostgreSQL nói rõ nếu không phát hiện deadlock, transaction chờ lock sẽ đợi vô hạn; hung task cũng chỉ là task D-state không được schedule quá ngưỡng [C-S36-024][C-S36-038]. Một GC pause dài, I/O chậm hay database quá tải đều tạo timeout mà không có chu trình nào. Ngược lại, không có timeout không có nghĩa không deadlock: deadlock có thể tồn tại mà chưa vượt ngưỡng.

So sánh với database detector làm rõ khoảng cách: detector chủ động phát hiện vòng chờ và abort victim nên là bằng chứng mạnh hơn timeout; InnoDB có thể tắt detection và quay về timeout, khi đó deadlock chỉ được phát hiện gián tiếp qua hết hạn chờ [C-S36-039][C-S36-015]. Cạm bẫy thực tế là đọc timeout như kết luận. Cùng lý do đó, một LOR của witness không phải deadlock [C-S36-022], và ngay cả mặc định của TSan cũng thay đổi giữa tài liệu cũ và mới, nên phải kiểm tra tài liệu đúng phiên bản thay vì tin trang cũ [C-S36-021].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các nguồn bằng chứng chẩn đoán deadlock theo loại kết luận, thời điểm và giới hạn chính.

| Công cụ / cơ chế | Kết luận đưa ra | Thời điểm | Giới hạn chính |
|---|---|---|---|
| Lockdep (Linux) | Deadlock tiềm năng từ vòng phụ thuộc lock-class | Trước khi deadlock xảy ra | Chỉ trên chuỗi khóa đã chạy; overhead O(N²); giới hạn lock-class |
| witness (FreeBSD) | Lock order reversal tiềm năng | Trước khi deadlock | Conservative, có false positive |
| TSan deadlock detector | Lock-order inversion tiềm năng | Trước khi deadlock | Experimental; chỉ lock pthread |
| Thread dump (jstack, ThreadMXBean) | Vòng chờ thực tế giữa thread nền tảng | Khi đang treo | Không thấy thread ảo; không thấy vòng tiềm năng |
| Timeout / hung task / watchdog | Thiếu tiến triển trong T giây | Khi treo hoặc chậm | Không phân biệt deadlock với chậm |
| DB deadlock detector (PostgreSQL, InnoDB) | Vòng chờ thực tế và abort victim | Khi chờ lock | Ứng dụng phải retry; có thể tắt để dùng timeout |

Tiêu chí quyết định không phải «công cụ nào tốt hơn» mà là câu hỏi nào đang cần trả lời. Nếu cần biết trước một thiết kế có thể deadlock, validator lock-order là lựa chọn: nó chứng minh từ đồ thị acquire, trước khi sự cố xảy ra [C-S36-029]. Nếu cần biết vì sao hệ đang treo ngay lúc này, thread dump hoặc detector của database cho vòng thực tế, còn timeout chỉ đủ để kích hoạt điều tra [C-S36-030]. Nếu cần lý do tại sao công cụ tiềm năng không thể thay thế công cụ thực tế, hãy nhớ TSan chỉ hỗ trợ vài loại lock pthread và witness có thể báo sai; báo cáo của chúng cần triage [C-S36-034][C-S36-032].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất của validator là độ phủ giả tạo. Lockdep chỉ chứng minh trên các chuỗi khóa đã từng chạy, nên code path chưa kích hoạt vẫn có thể ẩn deadlock; dùng _nested() sai còn tạo cả false positive lẫn false negative [C-S36-033][C-S36-023]. Cộng với giới hạn lock-class và khả năng rò rỉ class khi nạp module lặp lại, một hệ thống «sạch» theo Lockdep không đồng nghĩa không còn deadlock [C-S36-035].

Độ trưởng thành của công cụ cũng là rủi ro. TSan deadlock detector được ghi nhận là experimental, chỉ hỗ trợ vài loại lock pthread và mới test trên case nhỏ; witness bị conservative; báo cáo của chúng cần triage [C-S36-034]. Một LOR của witness không có nghĩa hệ thống đang deadlock, vì witness có thể false positive [C-S36-022].

Với thread dump, rủi ro là tưởng đã phủ hết trong khi ThreadMXBean không hỗ trợ thread ảo, nên vòng có virtual thread không được findDeadlockedThreads phát hiện [C-S36-008]. Với timeout, rủi ro là kết luận sai: timeout không phân biệt deadlock với chậm, và PostgreSQL có thể chờ vô hạn nếu không có chu trình nào được phát hiện [C-S36-024]. Cơ chế phá hủy như deadlock detection của parking_lot còn nhắc rằng việc «chụp bằng chứng» có thể làm thread bị chặn vĩnh viễn, và các wait có deadline bị loại khỏi báo cáo [C-S36-025].

Rủi ro vận hành của database detector là retry storm và victim không đoán trước: PostgreSQL và InnoDB đều rollback một transaction, nên ứng dụng phải retry đúng cách [C-S36-015]. Cuối cùng, tài liệu công cụ trôi theo phiên bản - ví dụ mặc định detect_deadlocks của TSan khác nhau giữa wiki cũ và tài liệu Clang hiện hành - nên chẩn đoán phải đối chiếu đúng phiên bản [C-S36-021].

## Điều chỉnh nhận thức

Ba hiểu nhầm cần sửa. Thứ nhất, «Lockdep báo là deadlock» sai: nó báo deadlock tiềm năng, và báo cáo cần triage [C-S36-041]. Thứ hai, «timeout là bằng chứng deadlock» sai: timeout chỉ là tín hiệu thiếu tiến triển, còn deadlock cần chu trình [C-S36-038]. Thứ ba, «thread dump là đủ» sai: nó chỉ thấy vòng thực tế giữa các thread nó quản lý, và bỏ sót thread ảo [C-S36-008].

Những giới hạn trên để lại các câu hỏi mở [C-S36-041]. Làm sao chứng minh deadlock xuyên nhiều tiến trình hoặc nhiều service khi không có wait-for graph toàn cục? Làm sao phát hiện vòng deadlock trong code async nơi thread có thể chuyển sang việc khác thay vì chờ? Và khi thread ảo ngày càng phổ biến, công cụ nào sẽ thay ThreadMXBean cho chúng? Những câu hỏi này vượt quá bằng chứng đã đọc trong nhánh này, nhưng chúng nối trực tiếp từ kết luận trung tâm: chẩn đoán deadlock là chứng minh chu trình, và mỗi công cụ chỉ nhìn thấy một phần của chu trình đó.
