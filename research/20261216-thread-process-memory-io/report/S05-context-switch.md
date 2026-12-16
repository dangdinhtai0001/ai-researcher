# S05 — Context switch: cơ chế chuyển đổi ngữ cảnh

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S04 đã chỉ ra rằng trạng thái lập lịch và tài nguyên của mọi thực thể thực thi hội tụ trong `task_struct`; nhưng dữ liệu đó chỉ có ý nghĩa khi CPU thực sự rời task này để chạy task khác. Khoảnh khắc đó là **Context switch** (chuyển ngữ cảnh): lưu trạng thái thực thi của task đang chạy vào PCB/TCB rồi khôi phục trạng thái đã lưu của task khác để CPU chạy tiếp task đó [C-S05-001]. Nhánh này không dừng ở định nghĩa mà đi theo ba câu hỏi nối tiếp nhau: phải bảo toàn cái gì, vì sao phạm vi chuyển đổi quyết định chi phí, và phần chi phí nào thoát khỏi tầm nhìn của thanh ghi.

## Câu hỏi của nhánh

Một lần chuyển ngữ cảnh thực sự phải bảo toàn những gì, và phần chi phí nào không nhìn thấy được từ thanh ghi?

## Phân tích chi tiết

### Những trạng thái nào buộc phải được lưu khi chuyển ngữ cảnh?

Kernel không chuyển ngữ cảnh tùy tiện: nó chỉ làm vậy tại các điểm xác định. Đó là khi thread chủ động chờ tài nguyên như I/O, khóa hay sleep; khi bị preempt vì hết time slice hoặc vì có thread ưu tiên cao hơn sẵn sàng chạy; hoặc khi thread yield hay kết thúc [C-S05-003]. Danh sách này quan trọng vì nó nói rằng chuyển ngữ cảnh là một quyết định có chủ đích của kernel, không phải hệ quả ngẫu nhiên của việc CPU đổi việc; mỗi điểm chuyển đều có lý do lập lịch phía sau.

Tại mỗi điểm đó, trạng thái tối thiểu phải được bảo toàn gồm thanh ghi, program counter và stack pointer của task đang chạy; chúng được cất vào PCB/TCB rồi khôi phục từ task kế tiếp [C-S05-001]. Trên Linux, phần ngữ cảnh phần cứng nằm trong `thread_struct` của `task_struct`: `switch_to` lưu các thanh ghi callee-saved cùng stack pointer vào đó, còn thanh ghi user đã được cất ở `pt_regs` trên kernel stack ngay khi vào kernel [C-S05-002]. Nói cách khác, đến lúc `switch_to` chạy thì phần lớn ngữ cảnh user đã nằm yên trên kernel stack; việc chuyển task chỉ còn xử lý phần kernel.

Vì sao chỉ chừng đó là đủ? Vì ABI C đã chia thanh ghi thành hai loại: caller-saved do phía gọi tự lưu trước khi gọi hàm, callee-saved do phía được gọi bảo toàn nếu muốn dùng; địa chỉ trả về thì nằm sẵn trên kernel stack [C-S05-004]. Do đó tập thanh ghi mà `switch_to` phải lưu không phải danh sách tùy ý mà là hợp đồng của ABI. Cạm bẫy: tưởng rằng chuyển ngữ cảnh phải lưu toàn bộ thanh ghi; thực tế phần lớn đã được lưu ở chỗ khác, nên tối ưu hóa chuyển ngữ cảnh chính là tối ưu hóa đúng ranh giới trách nhiệm đó [C-S05-004] [C-S05-002].

Lịch sử cho thấy việc kernel được phép ngắt một task giữa chừng không phải điều hiển nhiên. Các hệ batch đời đầu chỉ chuyển job khi job kết thúc hoặc chờ I/O; time-sharing xuất hiện đầu thập niên 1960 với CTSS của MIT, dùng timer interrupt để chia sẻ mainframe giữa nhiều người dùng [C-S05-013]. Claim lịch sử này chưa xác minh: nó dựa trên một nguồn blog T3 duy nhất chưa được đối chiếu nguồn độc lập, nên chỉ nên đọc như bối cảnh chứ không như mốc chắc chắn. Điều rút ra vẫn vững: preemption biến việc lưu và khôi phục trạng thái từ ngoại lệ hiếm thành thao tác thường trực, và đó là lý do cơ chế này phải được làm cho thật rẻ.

### Vì sao chuyển đổi giữa hai thread cùng process rẻ hơn giữa hai process?

Câu trả lời ngắn: phần đắt nhất của chuyển ngữ cảnh không phải thanh ghi mà là address space. Hai thread cùng process chia sẻ không gian địa chỉ nên chuyển giữa chúng không phải đổi CR3 hay TLB; cái giá còn lại là đổi kernel stack và mất locality cache. Điều này khớp với việc thread tạo bằng `clone` có `CLONE_VM` dùng chung không gian địa chỉ [C-S05-009]. Với hai process khác nhau thì bức tranh đổi hẳn: kernel phải chuyển sang bảng trang (page table, xem chương S20) của process mới.

Có một tinh tế đáng chú ý: ngay cả việc đổi address space cũng không phải lúc nào cũng xảy ra. Khi task kế tiếp là kernel thread không có `mm`, Linux giữ nguyên page table đang hoạt động và chuyển sang lazy TLB; chỉ khi sang một task user khác thì `switch_mm` mới đổi không gian địa chỉ qua CR3 [C-S05-005]. Vì vậy câu hỏi một lần chuyển là rẻ hay đắt không thể trả lời chỉ bằng hai task là ai, mà còn bằng task kế tiếp có `mm` hay không.

Thêm một trục đánh đổi: tự nguyện hay cưỡng bức. Switch tự nguyện xảy ra khi chờ tài nguyên và thường tốt cho thông lượng, vì CPU được giao cho task khác trong lúc task này chờ; switch cưỡng bức xảy ra khi hết quantum hoặc khi tranh CPU, và là cái giá phải trả cho khả năng đáp ứng. `sched_yield` chỉ nên dùng với policy real-time như `SCHED_FIFO` hay `SCHED_RR` [C-S05-010]. Cùng một thao tác phần cứng nhưng động cơ khác nhau dẫn đến chi phí khác nhau: nhường CPU vì chờ I/O là hữu ích, còn nhường vì đoán rằng thread khác có thể cần thường là lãng phí.

Đối chiếu triển khai cho thấy sự tách lớp này là điểm chung. Linux dùng chung `task_struct` cho process và thread với `switch_mm` rồi `switch_to`; FreeBSD tách `mi_switch` (machine-independent) thành `sched_switch` rồi `cpu_switch` (machine-dependent); Windows dispatcher chọn ready thread theo hàng đợi priority rồi khôi phục context của KTHREAD [C-S05-015]. Cả ba hệ đều tách quyết định chọn task kế tiếp của scheduler khỏi việc đổi trạng thái phần cứng ở mức thấp, và đều có khái niệm switch tự nguyện so với cưỡng bức [C-S05-016]. Sự tương đồng không ngẫu nhiên: phần quyết định phụ thuộc policy còn phần đổi trạng thái phụ thuộc kiến trúc, và trộn hai thứ vào nhau sẽ khiến cả hai khó tối ưu.

Lịch sử Linux minh họa cùng nguyên tắc ở mức thread: thread ban đầu được hiện thực chồng lên process; NPTL giữa thập niên 2000 làm thread nhẹ hơn nhờ futex (xem chương S14), và scheduler chuyển từ O(1) sang CFS (xem chương S10) [C-S05-014]. Khi thread càng nhẹ, lý do tách process càng thu hẹp về cô lập và bảo mật thay vì hiệu năng chuyển đổi.

### Điều gì xảy ra với TLB và cache sau khi chuyển?

Đây là nơi chi phí ẩn lớn nhất. Khi address space đổi, các ánh xạ TLB (xem chương S20) cũ mất hiệu lực và cache còn chứa dữ liệu của working set cũ. Sau Meltdown, PTI/KPTI buộc đổi CR3 ở mỗi lần vào và ra kernel, tốn cỡ hàng trăm cycle; cộng đồng vẫn tranh luận có nên tắt PTI trên CPU không bị ảnh hưởng hay giữ vĩnh viễn vì lợi ích bảo mật, trong khi PCID giúp giảm chi phí flush TLB [C-S05-017]. Như vậy chi phí chuyển ngữ cảnh ngày nay phụ thuộc cả cấu hình bảo mật lẫn phần cứng, không chỉ số thanh ghi phải lưu.

Việc đo đạc cũng phản ánh sự phức tạp đó. lmbench `lat_ctx` đo bằng vòng pipe giữa các process: trên SPARCstation 2, hai process cho khoảng 71 µs mỗi switch còn 20 process khoảng 438 µs, vì tập process lớn hơn làm ô nhiễm cache nhiều hơn [C-S05-007]. Định nghĩa context switch latency của lmbench bao gồm cả thời gian nạp working set vào cache; hbench:OS tách riêng phần cache-fill này để đo thời gian switch thuần với độ lệch chuẩn khoảng 3% qua 10 lần chạy [C-S05-008]. Điều này cho thấy hai con số context switch cost có thể khác nhau nhiều lần nếu định nghĩa khác nhau, và so sánh chúng mà không nêu định nghĩa là so sánh vô nghĩa.

Một con số hiện đại hơn: đo trên Linux năm 2018, một context switch giữa hai thread tốn khoảng 1,2–1,5 µs khi ghim vào một core, tăng lên khoảng 2,2 µs khi thread có thể bị migrate giữa các core [C-S05-006]. Claim này chưa xác minh: nó đến từ một nguồn T3 duy nhất, là số đo cũ và phụ thuộc mạnh cấu hình máy, nên chỉ nên dùng để so sánh tương đối giữa hai kịch bản ghim và không ghim. Ngay cả vậy, xu hướng vẫn nhất quán với cơ chế: cho phép migrate nghĩa là có thêm khả năng mất locality, nên chi phí tăng.

Việc đo chính xác chi phí context switch vẫn là vấn đề mở, vì số đo bị lẫn hiệu ứng cache/TLB và phụ thuộc cấu hình máy; việc cho phép tắt PTI theo từng process cũng vậy [C-S05-018]. Đây là lý do các kết luận về hiệu năng chuyển ngữ cảnh nên được nêu kèm điều kiện đo thay vì như hằng số phổ quát.

## Bảng so sánh hoặc ma trận

Bảng: Ba mức chi phí của một lần chuyển ngữ cảnh theo phạm vi address space phải đổi.

| Tiêu chí | Thread cùng process | Process khác, có PCID | Process khác, PTI bật hoặc không PCID |
|---|---|---|---|
| Đổi address space (CR3) | Không [C-S05-009] | Có [C-S05-005] | Có, thêm lần ghi CR3 khi vào/ra kernel [C-S05-017] |
| Ảnh hưởng TLB | Giữ nguyên ánh xạ [C-S05-009] | Flush được giảm nhờ PCID [C-S05-017] | Flush nhiều, chi phí lớn hơn [C-S05-017] |
| Thành phần chi phí chính | Kernel stack và thanh ghi [C-S05-009] | Thanh ghi và page table [C-S05-005] | Thanh ghi, page table và các lần ghi CR3 [C-S05-017] |

Đọc bảng theo hàng ngang: yếu tố quyết định không phải số thanh ghi phải lưu mà là có bao nhiêu trạng thái dịch địa chỉ bị mất hiệu lực. Cột phải không phải phiên bản nặng hơn một cách tuyến tính của cột trái; nó thêm một lớp chi phí khác bản chất, đúng như claim về PTI và PCID mô tả [C-S05-017].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế lớn nhất là tạo quá nhiều thread runnable: mỗi switch tuy chỉ tốn cỡ 1–2 µs nhưng số lượng lớn cộng dồn sẽ ăn hết thông lượng và làm mất locality cache [C-S05-012]. Đi kèm là lạm dụng `sched_yield`: gọi nó khi vẫn đang giữ tài nguyên mà thread khác cần chỉ tạo context switch vô ích, và man page khuyến cáo tránh yield không cần thiết vì làm giảm hiệu năng hệ thống [C-S05-011]. Về phía đo lường, rủi ro là báo cáo một con số switch mà không nói nó có bao gồm cache-fill hay không [C-S05-008], hoặc ngoại suy từ một cấu hình máy sang cấu hình khác trong khi chi phí phụ thuộc PTI, PCID và cả hiệu ứng cache/TLB [C-S05-018]. Các con số ước lượng từ nguồn T3 trong nhánh này chưa được kiểm chứng độc lập và không nên dùng làm hằng số thiết kế.

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ sai ở ba điểm. Thứ nhất, chuyển ngữ cảnh không đồng nghĩa với lưu toàn bộ thanh ghi: phần lớn ngữ cảnh user đã nằm ở `pt_regs` trên kernel stack, còn `switch_to` chỉ chịu trách nhiệm phần callee-saved và stack pointer [C-S05-002] [C-S05-004]. Thứ hai, chi phí chuyển không nằm chủ yếu ở thao tác lưu và khôi phục mà ở việc mất hiệu lực TLB và cache sau khi đổi address space [C-S05-017] [C-S05-007]. Thứ ba, thread rẻ hơn process chỉ đúng khi hai thread thực sự chia sẻ address space; một kernel thread không có `mm` còn được hưởng lazy TLB, còn chuyển sang process user khác thì luôn phải đổi CR3 [C-S05-005] [C-S05-009]. Câu hỏi còn mở: đo chính xác phần chi phí thuần của switch tách khỏi cache và TLB vẫn chưa có câu trả lời ổn định [C-S05-018].

## Cơ chế chi tiết

Nhánh này lần theo ba bước. Bước một hỏi những trạng thái nào buộc phải được lưu khi chuyển ngữ cảnh: ngữ cảnh thực thi gồm thanh ghi, program counter và stack pointer, được cất vào PCB/TCB rồi khôi phục từ task kế tiếp [C-S05-001].

Bước hai hỏi vì sao chuyển đổi giữa hai thread cùng process rẻ hơn giữa hai process: hai thread chia sẻ không gian địa chỉ nên không phải đổi CR3 hay TLB, trong khi process khác phải chuyển page table [C-S05-009] [C-S05-005].

Bước ba hỏi điều gì xảy ra với TLB và cache sau khi chuyển: đổi address space làm mất hiệu lực các ánh xạ TLB và làm ô nhiễm cache, nên chi phí thật nằm ở các lần nạp lại working set sau đó [C-S05-007] [C-S05-017].
