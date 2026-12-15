# S26 — Interrupt, DMA và trình điều khiển thiết bị

## Mục tiêu học
- Mô tả được đường đi của một interrupt từ thiết bị qua interrupt controller đến trap handler và mã driver.
- Phân biệt được top half với bottom half, và interrupt với polling, theo ngữ cảnh chạy lẫn chi phí xử lý.
- Đánh giá được vai trò của DMA, NAPI và hướng đẩy driver ra user space trên một tải cụ thể.

## Tiền đề
- S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous: So sánh được các mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm; đối chiếu readiness (select/epoll) với completion (POSIX AIO, io_uring).

## Trực giác
Hãy hình dung CPU là người thợ đang tập trung làm một việc, còn thiết bị là đồng nghiệp ở phòng bên cạnh. Interrupt giống tiếng gõ cửa: người thợ tạm gác việc, mở cửa nhận đúng mẩu thông tin cần thiết rồi quay lại. DMA giống việc đồng nghiệp tự đẩy cả xe hàng vào kho thay vì người thợ phải ra tận nơi bê từng món. Driver là người phiên dịch giữa ngôn ngữ của thiết bị, tức các thanh ghi, và ngôn ngữ của kernel, tức hàng đợi cùng sleep/wakeup. Top half với bottom half là cách chia việc: mở cửa nhận hàng thật nhanh, rồi xử lý hàng lúc đã rảnh tay.

## Cơ chế chi tiết
Driver là phần mềm trong kernel điều khiển một loại thiết bị cụ thể như đĩa, mạng hay màn hình, và phần lớn mã của kernel sản xuất là mã driver thiết bị [C-S26-001]. Nói cách khác, khi đọc mã nguồn kernel, phần lớn những gì ta gặp là driver; hiểu driver là hiểu phần lớn hệ điều hành. Hai khái niệm đi kèm là interrupt và DMA: interrupt là tín hiệu phần cứng buộc CPU tạm gác công việc hiện tại để phản hồi sự kiện thiết bị, còn DMA là cơ chế thiết bị tự sao chép lô dữ liệu vào RAM để CPU khỏi đọc từng byte [C-S26-002]. Hiểu hai cơ chế này là hiểu vì sao CPU không phải quay vòng chờ đĩa hay card mạng, và vì sao driver là nơi hội tụ của cả phần cứng lẫn phần mềm.

Đường đi của một ngắt khá cố định. Thiết bị phát tín hiệu tới interrupt controller, trên RISC-V là PLIC; CPU nhận trap tại stvec; kernel trap handler chạy; rồi devintr() phân loại nguyên nhân và gọi handler của driver tương ứng [C-S26-004]. Vì mọi ngắt đều đi qua cùng một cửa vào, kernel có thể xử lý chung phần lưu trạng thái rồi mới phân nhánh theo nguyên nhân. Điểm đáng chú ý là trap handler không biết chi tiết thiết bị, nó chỉ định tuyến; mọi hiểu biết về thanh ghi và trạng thái thiết bị đều nằm trong driver. Nhờ vậy, thêm một loại thiết bị mới thường chỉ cần thêm một handler chứ không phải sửa con đường trung tâm.

Kernel chia việc xử lý ngắt thành hai tầng. Top half chính là interrupt handler: nó đọc hoặc ghi thiết bị rồi đánh thức bottom half. Bottom half chạy trong ngữ cảnh syscall của tiến trình và chờ dữ liệu bằng sleep/wakeup [C-S26-006]. Nhờ cách chia này, phần việc nặng không phải chạy trong ngữ cảnh ngắt, nơi mọi thứ phải nhanh và không được ngủ. Nếu top half ngủ, toàn bộ CPU có thể bị treo trong ngữ cảnh ngắt; tách bottom half ra ngữ cảnh tiến trình cho phép nó chờ dữ liệu một cách hợp lệ [C-S26-006]. Nói cách khác, top half mua sự an toàn bằng thời gian cực ngắn, còn bottom half mua sự thoải mái bằng ngữ cảnh tiến trình đầy đủ.

Đánh đổi cốt lõi giữa interrupt và polling phụ thuộc tần suất sự kiện. Khi sự kiện thưa, interrupt tiết kiệm CPU vì không phải chờ quay; nhưng mỗi ngắt tốn overhead, cỡ một microsecond trong ví dụ của MIT, nên ở tần suất cao interrupt có thể chiếm hết CPU và polling hiệu quả hơn [C-S26-010]. Con số một microsecond nghe nhỏ, nhưng nhân với hàng trăm nghìn sự kiện mỗi giây thì overhead vượt xa thời gian xử lý hữu ích. Đây là lý do các hệ thống thực tế thường lai hai cơ chế thay vì chọn một: ngắt đánh thức công việc khi im ắng, còn polling gánh tải khi sự kiện dồn dập.

Ở tầng Linux hiện đại, lớp generic IRQ tách flow handler (level, edge, simple, fasteoi, percpu) khỏi irq_chip mô tả phần cứng; công việc nhẹ trì hoãn từ ngắt có thể chạy trong softirq/BH context hoặc worker thread của workqueue [C-S26-005]. Việc tách đôi này cho phép cùng một logic xử lý dùng lại cho nhiều loại phần cứng khác nhau, trong khi phần mô tả phần cứng chỉ cần cung cấp các thao tác mask, ack hay eoi. Lịch sử của lớp này cũng đáng chú ý: __do_IRQ ban đầu là super-handler chung cho mọi loại ngắt, về sau Linux tách thành các flow handler chuyên biệt cho level/edge/simple/fasteoi/percpu và cuối cùng đã loại bỏ __do_IRQ [C-S26-015]. Cơ chế chống mất ngắt tồn tại ở cả hai phía: interrupt controller hoặc CPU ghi nhớ pending khi CPU tắt ngắt, và delayed disable mask trong flow handler dùng IRQ_PENDING để không mất edge interrupt khi gọi disable_irq [C-S26-013]. Ba nhận định vừa nêu về lớp generic IRQ, lịch sử __do_IRQ và cơ chế pending hiện chưa xác minh vì mới dựa trên tài liệu kernel, chưa có nguồn độc lập thứ hai đối chiếu.

Với mạng, NAPI là cơ chế xử lý sự kiện của network stack: ngắt thiết bị lập lịch một NAPI instance, driver poll theo budget; busy polling đánh đổi chu kỳ CPU lấy độ trễ thấp hơn [C-S26-011]. Budget chính là cách giới hạn công việc mỗi lần poll để một thiết bị không chiếm trọn CPU [C-S26-011]. NAPI thống nhất interrupt và polling trong cùng một instance: nó có thể được lập lịch bởi ngắt, được poll theo budget, busy-poll, hoặc chạy trong kernel thread riêng (threaded NAPI), và xử lý thường diễn ra trong softirq context [C-S26-016]. So với polling thuần trong thiết kế của paper, nơi net thread tự kiểm tra NIC và chỉ bật lại ngắt khi không còn gói, NAPI giữ ngắt như tín hiệu khởi động rồi chuyển sang poll khi có tải, tránh livelock [C-S26-017]. Khi tốc độ input vượt khả năng xử lý, interrupt có thể chiếm toàn bộ CPU, hiện tượng receive livelock: hàng đợi input đầy, gói mới vẫn bị đọc rồi vứt, nên công sức xử lý dở dang bị lãng phí [C-S26-012]. Các mô tả NAPI và livelock ở đoạn này chưa xác minh vì phần lớn dựa trên tài liệu kernel và ghi chú bài giảng, chưa được kiểm chứng độc lập.

Phần lịch sử và hướng đi cũng hé lộ đánh đổi dài hạn. Overhead ngắt tăng từ vài chu kỳ lên hàng nghìn chu kỳ, nên xu hướng là phần cứng thông minh hơn làm nhiều việc mỗi ngắt và chuyển driver ra user space; UIO hiện thực hướng này với module kernel nhỏ [C-S26-014]. Nhưng UIO không dùng cho thiết bị đã có subsystem chuẩn như mạng, serial, USB, còn microkernel đi xa hơn bằng cách đưa cả driver ra user-level service [C-S26-018]. Với DMA, mapping an toàn dựa vào IOMMU hoặc SWIOTLB khi thiết bị không truy cập được vùng nhớ; driver phải kiểm tra lỗi mapping, và cơ chế DMA API debug có thể phát hiện unmap sai kích thước hay sai hàm [C-S26-019]. Ba nhận định về UIO, microkernel và DMA mapping chưa xác minh vì nguồn chủ yếu là tài liệu hướng dẫn của kernel. Cuối cùng, 6.1810 2026 đưa driver thiết bị vào cả bài giảng LEC 11 Device drivers lẫn bài lab network driver, cho thấy đây là nội dung trọng tâm của khóa OS [C-S26-003]; nhận định này chưa xác minh vì chỉ dựa trên lịch học và trang lab của khóa.

## Ví dụ
Trace một byte đến qua UART 16550 theo từng bước. Thứ nhất, thiết bị lộ các thanh ghi memory-mapped gồm RHR/THR, IER, LSR và các thanh ghi khác. Thứ hai, khi RX FIFO chuyển từ rỗng sang có dữ liệu, thiết bị phát ngắt. Thứ ba, driver xác nhận bit Data Ready trong LSR rồi mới đọc byte từ RHR [C-S26-007]. Nối với đường đi ở trên: PLIC chuyển ngắt tới CPU, trap handler gọi devintr(), devintr() gọi handler UART, handler chạy ở top half rồi chuyển phần xử lý tiếp theo cho software interrupt; serial core cung cấp uart_write_wakeup để handler lên lịch phần xử lý đó khi TX buffer đã vơi [C-S26-009]. Hai mô tả chi tiết này chưa xác minh vì chỉ dựa trên ghi chú bài giảng và tài liệu driver API.

Một ví dụ khác là driver mạng Tulip trong lab networking: driver dùng vòng DMA descriptor cho TX/RX và nhận ngắt trên IRQ 33; handler quét receive ring tìm các gói NIC đã DMA vào RAM rồi chuyển chúng cho network stack [C-S26-008]. Ở đây có thể thấy đủ ba thành phần của chương: ngắt báo có hàng, DMA đã đặt hàng vào RAM, và driver là nơi đọc ring để chuyển hàng lên stack. So với UART, nơi mỗi ngắt thường tương ứng một vài byte, NIC xử lý theo lô gói, nên áp lực lên top half lớn hơn và NAPI trở nên đáng giá. Chi tiết về Tulip chưa xác minh vì chỉ có nguồn từ lab notes của khóa học.

## Sai lầm thường gặp
- Tưởng bottom half cũng chạy trong ngữ cảnh ngắt. Thực ra bottom half chạy trong ngữ cảnh syscall của tiến trình và có thể ngủ chờ dữ liệu [C-S26-006].
- Bỏ qua chi phí mỗi ngắt khi thiết kế driver. Ở tần suất cao, interrupt có thể chiếm hết CPU, nên polling có thể tốt hơn [C-S26-010].
- Cho rằng disable_irq không thể mất sự kiện. Edge interrupt có thể mất nếu flow handler không dùng IRQ_PENDING [C-S26-013], nhận định này chưa xác minh vì dựa trên tài liệu kernel.
- Cho rằng DMA mapping không thể sai. Driver vẫn phải kiểm tra lỗi mapping và debug trường hợp unmap sai kích thước [C-S26-019], chưa xác minh vì nguồn là tài liệu kernel.
- Coi interrupt storm là chuyện hiếm. Khi input vượt khả năng xử lý, receive livelock có thể đốt toàn bộ CPU vào việc đọc rồi vứt gói [C-S26-012], chưa xác minh vì dựa trên ghi chú bài giảng và tài liệu kernel.

## Tự kiểm tra
1. Nhớ lại: kể tên các chặng trên đường đi của một ngắt từ thiết bị đến handler của driver.
2. Vận dụng: một NIC nhận hàng trăm nghìn gói mỗi giây nên chọn interrupt thuần, polling thuần hay NAPI? Giải thích bằng đánh đổi chi phí ngắt.
3. Nhớ lại: top half và bottom half khác nhau ở ngữ cảnh chạy và khả năng ngủ như thế nào?
4. Vận dụng: vì sao DMA giúp giảm tải CPU ngay cả khi vẫn cần interrupt?

## Đọc thêm
- MIT 6.1810, bài giảng Interrupt: https://pdos.csail.mit.edu/6.1810/2026/lec/l-interrupt.txt (T2)
- Linux kernel, Generic IRQ: https://docs.kernel.org/core-api/genericirq.html (T1)
- Linux kernel, DMA API: https://docs.kernel.org/core-api/dma-api.html (T1)
- Linux kernel, NAPI: https://docs.kernel.org/networking/napi.html (T1)
