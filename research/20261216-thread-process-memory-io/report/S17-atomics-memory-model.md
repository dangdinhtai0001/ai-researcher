# S17 — Atomics, memory model, lock-free cơ bản

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra rằng khóa chỉ đúng khi vùng tới hạn được loại trừ lẫn nhau, nhưng cả mutex lẫn spinlock đều đứng trên một bảo đảm phần cứng hiếm khi được định nghĩa rõ: atomic operation. Nhánh này mổ xẻ bảo đảm đó, thứ tự bộ nhớ mà compiler và CPU được phép thay đổi, và cái giá phải trả khi rời khỏi khóa truyền thống.

## Câu hỏi của nhánh

Nếu CAS chỉ là một thao tác nguyên tử duy nhất mà phần cứng bảo đảm, thì những gì còn lại phải đúng để một cấu trúc dữ liệu không khóa hoạt động đúng trên mọi kiến trúc CPU?

## Phân tích chi tiết

### CAS bảo đảm tính nguyên tử của một read-modify-write, không bảo đảm thứ tự của các truy cập quanh nó

Atomic operation là thao tác bất khả phân: thread hay interrupt handler khác không bao giờ thấy nó nửa hoàn thành, atomic load không trả về giá trị từ hư không và atomic store không để lộ torn write [C-S17-001]. **CAS** (compare-and-swap) là một atomic read-modify-write như vậy, và LKMM mô hình hóa nó bằng một cặp read event cộng write event: tính atomic nghĩa là không có store nào chen giữa read và write đó trong coherence order [C-S17-005]. Điều này cho thấy bảo đảm của CAS là cục bộ và có điều kiện: nó nói về tính toàn vẹn của một vị trí bộ nhớ tại một thời điểm, không nói gì về việc các load/store khác quanh nó sẽ nhìn thấy theo thứ tự nào.

Phần thứ tự là một trục riêng, do memory order quy định. Các mức gồm relaxed (chỉ bảo đảm atomicity), acquire, release, acq_rel và seq_cst, cùng consume đã deprecated; acquire chỉ áp cho thao tác đọc, release chỉ cho ghi, còn seq_cst thêm một tổng thứ tự duy nhất mà mọi thread cùng quan sát [C-S17-003]. Vì CAS vừa đọc vừa ghi, nó có thể mang acq_rel, nhưng mặc định seq_cst có thể tốn kém vì tổng thứ tự đòi full memory fence trên hầu hết hệ multicore và có thể trở thành bottleneck khi mọi core đều phải thấy cùng một thứ tự (chưa xác minh: chỉ một nguồn T3 mô tả chi phí này) [C-S17-017]. Trả lời ngắn cho vế đầu của câu hỏi: CAS bảo đảm không ai thấy nó nửa vời; nó không bảo đảm dữ liệu bạn ghi trước đó đã hiện ra với thread khác.

### Vì sao compiler và CPU được phép đảo thứ tự hai thao tác bộ nhớ?

Câu trả lời gốc là cả hai chỉ bị ràng buộc bởi hành vi quan sát được của chương trình đơn luồng. Compiler và CPU được phép sắp xếp lại các memory operation độc lập miễn là hành vi chương trình đơn luồng không đổi, nên thứ tự thực thi quan sát được giữa các thread có thể khác thứ tự trong chương trình [C-S17-006]. Đây chính là định nghĩa của **memory model** (memory consistency model): mô hình dự đoán, với một đoạn code chạy trên một loại hệ thống, các load có thể nhận những giá trị nào; LKMM là mô hình như vậy cho code trong Linux kernel [C-S17-002].

Phía phần cứng, CPU đổi tốc độ lấy thứ tự bằng reordering, hoãn và gộp access, speculative load, dự đoán nhánh và cache, nên các access độc lập gần như được thực hiện theo thứ tự ngẫu nhiên [C-S17-007]. Cơ chế cụ thể nhất là store buffer: store của một core có thể chưa tới shared memory khi core khác thực hiện load, nên StoreLoad reordering vẫn xảy ra dù chương trình đọc đúng thứ tự (r1==0 và r2==0); write queue hay store buffer là một cách giải thích hiện tượng đó [C-S17-008]. Trên weakly ordered CPU như ARM hay PowerPC, các core có thể thấy thay đổi bộ nhớ theo thứ tự khác nhau; x86/64 mạnh hơn nhưng vẫn có thể reorder read ahead of write khác địa chỉ [C-S17-011]. Một trace cụ thể trong tài liệu kernel: hai CPU chạy A=3; B=4 song song với x=B; y=A, memory system có thể thấy 24 thứ tự access và cho ra 4 tổ hợp giá trị (x==2, y==1), (x==2, y==3), (x==4, y==1), (x==4, y==3) [C-S17-014]. Điều này cho thấy chính khả năng thấy nhiều thứ tự khác nhau giữa các core là nguồn gốc của tính phi tất định mà lập trình viên phải kiểm soát.

### Acquire và release ngăn đúng loại tái sắp xếp nào, và vì sao phải ghép cặp?

Acquire semantics ngăn thao tác read-acquire bị reorder với mọi read/write phía sau nó; release semantics ngăn write-release bị reorder với mọi read/write phía trước nó; cặp acquire/release truyền dữ liệu giữa hai thread mà không cần #StoreLoad barrier đắt [C-S17-009]. Nói cách khác, acquire chặn các loại LoadLoad và LoadStore, release chặn LoadStore và StoreStore, còn StoreLoad chỉ được chặn bởi seq_cst hoặc barrier đầy đủ.

Nhưng barrier không phải là phép thuật: memory barrier chỉ áp một thứ tự bộ phận lên các access quanh nó, không bảo đảm access trước barrier đã hoàn tất; barrier một phía phải được ghép với barrier tương ứng phía kia, nếu không gần như chắc chắn là lỗi [C-S17-010]. Vì sao acquire/release vẫn được ưa dùng? Trên PowerPC, lwsync (LoadLoad+LoadStore+StoreStore) rẻ hơn sync có StoreLoad, đổi lại lập trình viên phải ghép đúng cặp acquire/release [C-S17-018]. Khi barrier phía fast side quá đắt, membarrier() cho phép thay nó bằng compiler barrier và dùng syscall phía slow side; cách này chỉ có lợi khi slow side đủ hiếm vì membarrier() nặng hơn memory barrier thông thường [C-S17-019].

Hai thí nghiệm đo được minh họa cái giá của việc quên ghép cặp (cả hai chưa xác minh vì chỉ có một nguồn T3). Thí nghiệm Dekker trên Intel Xeon W3520 cho r1==0 và r2==0 khoảng một lần mỗi 6600 vòng lặp dù đã có compiler barrier; thêm mfence thì hiện tượng biến mất [C-S17-012]. Trên iPhone 4S (ARM 2 core), một **mutex** tự chế dùng compare_exchange_strong và store ở relaxed: mỗi thread tăng 10^7 lần nhưng final sharedValue luôn nhỏ hơn 20000000; chuyển sang acquire/release thì compiler chèn dmb ish và kết quả đúng [C-S17-013]. Điều này cho thấy chương trình có thể chạy đúng hàng triệu lần rồi mới sai một lần, và nếu đổi CAS relaxed thành acquire/release thì lỗi mất đi vì thứ tự đã được ràng buộc. Ngược lại, nếu chỉ thêm barrier một phía mà không ghép cặp, thứ tự vẫn không được bảo đảm [C-S17-010].

### Vì sao lock-free không đồng nghĩa wait-free, và vì sao bỏ khóa không mặc nhiên nhanh hơn?

Định nghĩa tiến trình của lock-free hẹp hơn nhiều người tưởng: trong mọi execution vô hạn, chỉ cần infinitely often có một method call hoàn thành; định nghĩa này không bảo đảm từng thread riêng lẻ hoàn thành như wait-free, nhưng treo một thread không ngăn các thread khác tiến triển như một nhóm (chưa xác minh: chỉ một nguồn T3 và confidence thấp) [C-S17-004]. Đó là lý do lock-free phù hợp với hệ thống phải tiếp tục sống khi một thread bị treo, nhưng không phù hợp khi cần bảo đảm công bằng cho từng thread.

Về hiệu năng, lockless không mặc nhiên nhanh hơn lock: nên dùng lock nếu nó đủ nhanh, giảm tần suất chia sẻ dữ liệu, và chỉ chọn lockless khi lợi ích đo được biện minh cho độ phức tạp [C-S17-020]. Số đo cụ thể từ thời Windows XP cho thấy khoảng cách không hề đơn điệu: InterlockedIncrement tốn 36–90 cycles, MemoryBarrier 20–90, critical section 40–100, còn mutex khoảng 750–2500; trên Xbox 360, lwsync 33–48 cycles, InterlockedIncrement 225–260, critical section khoảng 345 và mutex khoảng 2350 [C-S17-021]. Điều này cho thấy một critical section rẻ có thể ngang giá một atomic increment, còn mutex đắt hơn cả chục lần; nếu đổi sang trường hợp tranh chấp cao, vòng lặp CAS thất bại lặp lại sẽ cộng dồn chi phí và lợi thế có thể đảo ngược.

## Cơ chế chi tiết

CAS đảm bảo gì và không đảm bảo gì? CAS là atomic read-modify-write nên thread khác không thấy nó nửa hoàn thành và không store nào chen giữa read với write của nó trong coherence order [C-S17-001][C-S17-005]; nó không tự ràng buộc thứ tự các access quanh nó, vì thứ tự đó do memory order quyết định [C-S17-003].

Acquire và release ngăn loại tái sắp xếp nào? Acquire chặn mọi read/write phía sau vượt lên trước read-acquire; release chặn mọi read/write phía trước vượt ra sau write-release [C-S17-009]. Chúng rẻ hơn general barrier vì không cần StoreLoad [C-S17-018], nhưng barrier một phía vẫn phải ghép cặp [C-S17-010].

Vì sao lock-free không đồng nghĩa wait-free? Vì lock-free chỉ hứa trong execution vô hạn có vô số lần một method call hoàn thành, không hứa từng thread riêng lẻ tiến triển [C-S17-004] (chưa xác minh: chỉ một nguồn T3). Wait-free là bảo đảm mạnh hơn; và bỏ khóa cũng không mặc nhiên nhanh hơn khóa [C-S17-020].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các mức memory order theo phạm vi áp dụng, ràng buộc thứ tự và loại tái sắp xếp bị chặn.

| Mức | Áp dụng cho | Ràng buộc thứ tự | Loại reorder bị chặn |
|---|---|---|---|
| relaxed | load/store/RMW | chỉ atomicity [C-S17-003] | không chặn |
| acquire | load, RMW | read-acquire không bị reorder với access phía sau [C-S17-009] | LoadLoad, LoadStore |
| release | store, RMW | write-release không bị reorder với access phía trước [C-S17-009] | LoadStore, StoreStore |
| seq_cst | mọi thao tác | thêm tổng thứ tự duy nhất [C-S17-003] | thêm StoreLoad; cần full fence nên đắt hơn acquire/release [C-S17-018] |

Tiêu chí quyết định là bạn cần bảo vệ dữ liệu gì. Nếu chỉ cần một bộ đếm không làm mất cập nhật, relaxed đủ cho tính atomicity [C-S17-003]; nếu giá trị vừa ghi được dùng để công bố dữ liệu khác, store cần release và load cần acquire để cặp đó truyền dữ liệu [C-S17-009]; seq_cst chỉ đáng khi sự đơn giản trong suy luận quan trọng hơn fence bổ sung [C-S17-018].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất khi triển khai lock-free không phải CAS mà là thứ tự: thiếu hoặc sai acquire/release là lỗi lock-free phổ biến nhất, hậu quả là dữ liệu chia sẻ không được truyền đầy đủ giữa các thread [C-S17-022]. Rủi ro thứ hai là tính di động: code lock-free đúng trên x86 có thể sai trên ARM/PowerPC vì x86 ngăn hầu hết reordering nên bug bị ẩn; chẳng hạn CAS relaxed làm mutex vẫn đúng trên amd64/i386 chỉ vì ở đó CAS được cài đặt với semantics seq_cst dù spec nói relaxed [C-S17-024]. Rủi ro thứ ba nằm ở compiler: nó có thể phá dependency một cách hợp lệ nên READ_ONCE/WRITE_ONCE và barrier không bảo đảm tuyệt đối [C-S17-023], và compiler optimization có thể làm gãy memory model ngay cả khi code dùng READ_ONCE/WRITE_ONCE; LKMM thừa nhận giới hạn này nên đây vẫn là vấn đề chưa được giải quyết trọn vẹn [C-S17-038]. Về bằng chứng, các số đo Dekker và mutex ARM ở trên là chưa xác minh (một nguồn T3), và bộ claim của section không có mục nào về ABA, nên các kết luận định lượng nên được kiểm lại trên nền tảng mục tiêu. Cuối cùng, membarrier() nặng hơn memory barrier thông thường nên chỉ đáng dùng khi slow side đủ hiếm [C-S17-019].

## Điều chỉnh nhận thức

Nhận thức dễ mắc trước nhánh này là cứ dùng CAS là lock-free đúng và nhanh. Bằng chứng cho thấy CAS chỉ bảo đảm tính nguyên tử của một RMW [C-S17-005], còn thứ tự quanh nó phải được chỉ định bằng memory order [C-S17-003][C-S17-009]; thành công trên x86 không chứng minh tính đúng đắn [C-S17-024]; và lockless không mặc nhiên nhanh hơn lock [C-S17-020]. Câu hỏi còn mở là làm sao bảo đảm memory model của kernel không bị compiler optimization phá [C-S17-038].
