# S06 — Atomic vs mutex: chi phí, bảo đảm và lựa chọn

<!-- drp-meta: profile=report kind=deep_dive -->

Hai cách phổ biến nhất để bảo vệ trạng thái chia sẻ là dùng một phép atomic và dùng một mutex. Chương này so sánh chúng theo ba trục: bảo đảm, chi phí và khả năng mở rộng. Kết luận không phải atomic nhanh hơn hay mutex an toàn hơn, mà là một bộ tiêu chí quyết định, vì hai công cụ không cùng bảo vệ một thứ: một bên bảo vệ một phép trên một biến, bên kia bảo vệ một vùng mã với nhiều bất biến. Nguồn chính: tài liệu nhân Linux, man page futex, tài liệu Rust và Go, báo cáo Mars Pathfinder và benchmark C++ công khai.

## Câu hỏi của nhánh

Nhánh này trả lời một câu hẹp hơn câu hỏi chung: với một đoạn mã cụ thể đang bảo vệ dữ liệu chia sẻ, khi nào một phép atomic là đủ, khi nào phải dùng mutex, và mỗi lựa chọn bảo đảm điều gì với chi phí nào dưới tranh chấp? Hai câu hỏi con được ưu tiên là ranh giới giữa atomic và mutex (Q-S06-01) và quy tắc chọn giữa hai công cụ (Q-S06-09).

## Phân tích chi tiết

### Atomic và mutex thực sự bảo vệ cái gì khác nhau?

Atomic operation là một thao tác đơn lẻ trên một giá trị mà không tác nhân nào quan sát được trạng thái dở dang; mutex là khóa chỉ cho một tác nhân giữ tại một thời điểm để bảo vệ cả một vùng tới hạn [C-S06-001]. Hệ quả mới là điều quan trọng: atomic bảo vệ đúng một phép, còn mutex bảo vệ một chuỗi phép giữa hai lời gọi khóa và mở khóa [C-S06-001].

Vì thế câu hỏi đúng không phải atomic hay mutex nhanh hơn, mà là vùng tới hạn của tôi gồm mấy phép và có bất biến nào trải trên nhiều biến không. Tài liệu Go viết rằng atomic cần dùng rất cẩn thận và ngoài ứng dụng cấp thấp thì nên đồng bộ bằng channel hoặc sync [C-S06-002]; tài liệu nhân Linux cũng chỉ dùng `atomic_t` cho bộ đếm tham chiếu và nói với việc không tầm thường thì khóa rõ ràng hơn [C-S06-002]. Atomic vì vậy là công cụ hẹp, không phải bản thay thế rẻ hơn của khóa.

Mutex của Linux còn có ngữ nghĩa sở hữu: chỉ tác vụ đang giữ mới được mở khóa, không được mở khóa nhiều lần hay khóa đệ quy, và không được dùng trong ngữ cảnh ngắt [C-S06-003]. Chính ngữ nghĩa sở hữu này mở ra những khả năng atomic không có, đồng thời giải thích vì sao đường đi của mutex phức tạp hơn.

### Vì sao đường đi của mutex lại phức tạp hơn một phép atomic?

Trên Linux, `mutex_lock` không phải một lệnh mà là ba đường [C-S06-004]. Fastpath thử `cmpxchg` khi không tranh chấp. Midpath quay vòng lạc quan trên hàng đợi MCS khi chủ sở hữu đang chạy, vì nếu người giữ khóa đang chạy thì nhiều khả năng nó sắp nhả. Slowpath mới đưa tác vụ vào wait-queue và ngủ [C-S06-004]. Ba đường tồn tại vì mỗi cực đều thua ở một loại tải: quay vòng thắng khi giữ khóa ngắn, ngủ thắng khi giữ khóa dài hoặc khi số luồng vượt số CPU.

Phần ngủ dựa trên futex. Ở trường hợp không tranh chấp, futex hoạt động hoàn toàn trong không gian người dùng; kernel chỉ tham gia để chặn (`FUTEX_WAIT`) hoặc đánh thức (`FUTEX_WAKE`) khi thật sự có tranh chấp [C-S06-005]. Bài tổng quan LWN mô tả cùng cơ chế: test-and-set giành khóa, chỉ khi thất bại mới cần system call [C-S06-005]. Điều này bác bỏ hình dung mutex là syscall: mutex không tranh chấp không vào kernel.

Phía atomic, read-modify-write như `fetch_add` hay compare-and-swap được dịch thành một chỉ thị khóa phần cứng, ví dụ `lock incq` trên x86, giữ độc quyền dòng bộ đệm trong suốt thao tác, với chi phí hàng chục nanosecond chứ không gọi kernel [C-S06-006]. Cả hai đều mang ngữ nghĩa acquire–release: `lock()` là acquire, `unlock()` là release, nên mọi ghi trước khi mở khóa trở nên khả kiến với luồng acquire cùng khóa [C-S06-007]. Nhưng atomic chỉ tạo quan hệ đó trên đúng biến được thao tác, còn mutex tạo quan hệ đó cho toàn bộ vùng tới hạn [C-S06-007].

### Số đo nào cho thấy chi phí thật sự nằm ở đâu?

Ba nhóm số liệu trả lời ba mức chi phí. Thứ nhất, benchmark C++ tăng cùng một biến chia sẻ: với một luồng, mutex mất 1,30 ms còn atomic 0,400 ms; với tám luồng, mutex mất 44,8 ms còn atomic 13,4 ms [C-S06-008]. Con số này chưa xác minh vì chỉ có một nguồn T3 là blog tác giả benchmark, cấu hình máy không được chuẩn hóa và phép đo là vi mô nhân tạo. Dù vậy nó cho thấy khoảng cách tăng theo số luồng, tức chi phí gắn với tranh chấp chứ không với bản thân lệnh.

Thứ hai, số đo cổ điển trong tài liệu nhân Linux: trên Pentium III 700 MHz, một lệnh mất khoảng 0,7 ns, một phép tăng atomic khoảng 58 ns, một khóa cache-hot trên CPU này 160 ns, và chuyển dòng bộ đệm từ CPU khác tốn thêm 170–360 ns [C-S06-009]. Phần lớn chi phí vì thế nằm ở việc di chuyển dòng bộ đệm giữa các lõi chứ không ở lệnh. Nếu khóa luôn cache-hot tại chỗ, chi phí rơi xuống gần mức một lệnh; nếu mỗi lần lấy khóa phải kéo dòng từ socket khác thì 170–360 ns mới là phần chi phối [C-S06-009].

Thứ ba, một trace thật: trên Mars Pathfinder, tác vụ ưu tiên cao `bc_dist` bị chặn bởi mutex do tác vụ ưu tiên thấp giữ, rồi tác vụ ưu tiên trung bình chiếm CPU; watchdog thấy chu kỳ không hoàn tất và reset hệ thống [C-S06-013]. Chi phí của mutex vì thế không chỉ là nanosecond mà còn là độ trễ không bị chặn trên khi thiếu priority inheritance. Nếu đổi sang atomic cho cùng dữ liệu thì không phải chờ chủ sở hữu, nhưng cũng không có cách nào bảo vệ cả bất biến của bus [C-S06-013].

### Khi nào atomic thắng và khi nào mutex là lựa chọn đúng?

Quy tắc chọn có thể phát biểu ngắn: atomic thắng khi toàn bộ vùng tới hạn là một phép RMW trên một biến và không cần chờ — bộ đếm, cờ, refcount — vì một chỉ thị phần cứng là đủ và không có syscall [C-S06-022].

Ngược lại, mutex thắng khi cần bảo vệ nhiều biến hoặc một bất biến ghép, khi vùng tới hạn dài hay có thể ngủ bên trong, hoặc khi cần công bằng, ưu tiên và priority inheritance [C-S06-023]. Tiêu chí có thể ngủ bên trong thường quyết định: nếu phải gọi I/O hay cấp phát bộ nhớ trong vùng tới hạn, atomic không có cơ chế nào nhường CPU, còn mutex thì có [C-S06-010].

Một tiêu chí phụ ít được chú ý là chi phí thứ tự bộ nhớ. Mặc định `seq_cst` trong C++/Rust/Go có thể đắt hơn mức cần [C-S06-011]; nếu chỉ cần công bố dữ liệu cho một consumer thì release/acquire là đủ, và mức yếu hơn như relaxed chỉ nên dùng khi đã chứng minh được quan hệ happens-before từ nguồn khác [C-S06-011]. Mutex không có lựa chọn này: ngữ nghĩa acquire–release của nó cố định [C-S06-007].

Khoảng cách hiệu năng có thể biến mất khi công việc trong vùng tới hạn chiếm ưu thế. Trong benchmark nhân ma trận, mutex và atomic gần như bằng nhau vì fetch-and-add chỉ là phần nhỏ của vòng lặp tính toán [C-S06-008] (chưa xác minh, cùng lý do trên). Nếu đổi về đúng trường hợp vùng tới hạn chỉ có một lệnh thì khoảng cách lại mở ra [C-S06-008].

### Ba hệ sinh thái đóng gói cùng một ý tưởng khác nhau ra sao?

Linux tách hai loại khóa theo khả năng ngủ: spinlock dùng được ở mọi ngữ cảnh nhưng không được ngủ khi giữ, mutex ngủ được nhưng không dùng được trong ngữ cảnh ngắt [C-S06-018]. Vì thế khi chọn khóa trong kernel, câu hỏi đầu tiên là đoạn mã này có được phép ngủ không, chỉ sau đó mới là hiệu năng [C-S06-018].

Go đặt atomic ở tầng thấp nhất và khuyến nghị channel hoặc sync cho đồng bộ cấp cao [C-S06-020]; `sync.Mutex` của Go không gắn khóa với goroutine nào, goroutine này có thể khóa rồi goroutine khác mở khóa [C-S06-025]. Rust đi hướng ngược lại: dữ liệu được đóng gói bên trong `Mutex<T>`, guard RAII trả về khi khóa, và mutex bị đầu độc (poison) nếu luồng giữ khóa panic [C-S06-019]; atomic là kiểu riêng với tham số `Ordering` tường minh [C-S06-011]. Ba triết lý khác nhau nhưng cùng một kết luận: atomic là công cụ hẹp, mutex là công cụ mặc định cho vùng tới hạn [C-S06-002].

### Những lựa chọn này hình thành từ lịch sử nào?

Mutex vào nhân Linux năm 2006 như lựa chọn thay thế binary semaphore [C-S06-015]. Futex có từ Linux 2.5.7 (2002), do Russell, Franke và Kirkwood xây dựng làm cơ chế khóa nhẹ cho không gian người dùng [C-S06-016]. Ở tầng ngôn ngữ, C++11 chuẩn hóa atomic và `memory_order` với mặc định `seq_cst`; Rust dùng cùng các thứ tự như C++20; Go chọn ngữ nghĩa nhất quán tuần tự như C++ `seq_cst` và `volatile` của Java [C-S06-017].

Lịch sử này giải thích hình dạng hiện tại: mọi thiết kế đều bắt đầu từ một lệnh atomic phần cứng, rồi dần thêm hàng đợi, quay vòng, ngủ và priority inheritance khi số lõi và số luồng tăng. Xu hướng chung là khóa lai thay vì một cực: mutex hiện đại vừa quay vòng vừa ngủ [C-S06-004].

### Atomic bảo đảm được gì mà mutex không cần?

Tách bảo đảm thành hai cột thì thấy rõ. Atomic bảo đảm tính nguyên tử của một phép, và khi có tham số ordering thì bảo đảm quan hệ happens-before trên đúng biến đó [C-S06-024]. Nó không bảo đảm loại trừ tương hỗ cho một đoạn mã, không có khái niệm chủ sở hữu, và không có cơ chế chặn hay đánh thức [C-S06-024].

Mutex bảo đảm loại trừ tương hỗ trên cả vùng, acquire–release ở mỗi lần khóa và mở khóa, quyền sở hữu (với Linux) hoặc ít nhất một giao thức mở khóa (với Go), khả năng chặn và đánh thức, và có thể mang theo priority inheritance [C-S06-024]. Mutex không cần tính nguyên tử của một biến vì loại trừ tương hỗ trên cả vùng đã bao trùm mọi phép bên trong.

Vì thế câu trả lời là: atomic bảo đảm tính nguyên tử cục bộ mà không phải trả giá cho wait-queue, lập lịch và chủ sở hữu [C-S06-024]. Còn nếu điều cần là công bằng hay kế thừa ưu tiên thì đó là thứ atomic không bao giờ có [C-S06-013].

## Bảng so sánh hoặc ma trận

Ba công cụ bảo vệ trạng thái chia sẻ ở ba mức khác nhau; các ô định lượng chỉ nêu con số đã có nguồn trong shard.

Bảng: So sánh atomic, spinlock và mutex theo cùng một bộ tiêu chí

| Tiêu chí | Atomic | Spinlock (khóa quay vòng) | Mutex (ngủ trên futex) |
|---|---|---|---|
| Phạm vi bảo vệ | một biến, một phép | vùng mã | vùng mã |
| Không tranh chấp | một chỉ thị RMW [C-S06-006] | một lệnh atomic để lấy, store để nhả [C-S06-018] | cmpxchg, không syscall [C-S06-004] |
| Khi tranh chấp | quay vòng trong phần cứng [C-S06-006] | quay vòng, đốt CPU [C-S06-014] | quay vòng lạc quan rồi ngủ [C-S06-004] |
| Có thể ngủ khi giữ | không giữ khóa | không [C-S06-018] | có [C-S06-010] |
| Dùng trong ngắt | được | được [C-S06-018] | không [C-S06-018] |
| Công bằng / ưu tiên | không có | tùy triển khai | có, hỗ trợ PI [C-S06-013] |
| Nhiều biến, bất biến ghép | không [C-S06-002] | có | có [C-S06-023] |

Tiêu chí quyết định trong bảng là có thể ngủ khi giữ và phạm vi bảo vệ, không phải tốc độ: nếu vùng tới hạn chỉ là một phép thì atomic thắng; nếu cần ngủ, bảo vệ nhiều biến hoặc cần ưu tiên thì mutex thắng; spinlock chỉ hợp lý khi vùng tới hạn rất ngắn và tác vụ không thể bị preempt [C-S06-022][C-S06-023][C-S06-018].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là tranh chấp dòng bộ đệm. Mọi lõi cùng chạm một biến hay một khóa đều phải kéo dòng về, và mỗi lần chuyển giao tốn hàng trăm nanosecond [C-S06-009]. Hàng đợi MCS giảm nhảy dòng bộ đệm, nhưng mutex hiện đại vẫn phải kết hợp quay vòng lạc quan với ngủ vì không có lựa chọn nào thắng mọi tải [C-S06-021].

Rủi ro thứ hai là đảo ngược ưu tiên: một mutex không có priority inheritance có thể khiến tác vụ ưu tiên cao chờ không bị chặn trên, như trường hợp Mars Pathfinder đã reset hệ thống [C-S06-013]. Đây là cái giá atomic không phải trả (vì không có chủ sở hữu để chờ) nhưng cũng là thứ atomic không thể sửa giúp.

Rủi ro thứ ba là dùng sai ngữ cảnh: dùng mutex trong ngắt hoặc giữ khóa khi ngủ là lỗi, còn spinlock dùng được ở mọi nơi nhưng không được ngủ khi giữ [C-S06-012]. Đây là lỗi thiết kế, không phải lỗi hiệu năng, và hậu quả có thể là deadlock chứ không chỉ chậm.

Rủi ro thứ tư là chi phí thứ tự bộ nhớ: mặc định `seq_cst` có thể đắt hơn mức cần, nhưng chọn thứ tự yếu hơn mà không có lập luận happens-before thì đổi lỗi hiệu năng lấy lỗi đúng đắn [C-S06-011]. Cuối cùng, bằng chứng định lượng trong shard còn yếu: claim 008 chỉ có một nguồn T3 và đã đánh dấu chưa xác minh [C-S06-008], nên mọi so sánh nanosecond cần được đo lại trên máy mục tiêu.

## Điều chỉnh nhận thức

Hiểu biết phổ biến cần sửa ở ba điểm. Thứ nhất, cho rằng mutex chậm vì phải gọi kernel là sai trong trường hợp phổ biến nhất: fastpath của mutex chỉ là một `cmpxchg`, và futex chỉ vào kernel khi có tranh chấp [C-S06-004][C-S06-005]. Thứ hai, nói atomic luôn nhanh hơn mutex chỉ đúng khi vùng tới hạn đúng bằng một phép RMW; khi vùng tới hạn dài, khác biệt gần như biến mất [C-S06-022][C-S06-008] (chưa xác minh: số đo benchmark chỉ có một nguồn T3). Thứ ba, nghĩ rằng đã dùng atomic là không cần khóa là ngộ nhận nguy hiểm: atomic không bảo vệ bất biến nhiều biến và không thay thế được mutex cho thao tác phức hợp [C-S06-002].

Sau nhánh này, ba câu hỏi vẫn mở và cần số đo trên tải thật: bảo đảm tiến độ chính xác của từng cơ chế là gì, chi phí của `seq_cst` trên các kiến trúc yếu là bao nhiêu, và làm sao đưa priority inheritance vào mutex người dùng một cách phổ quát [C-S06-021][C-S06-011][C-S06-013].
