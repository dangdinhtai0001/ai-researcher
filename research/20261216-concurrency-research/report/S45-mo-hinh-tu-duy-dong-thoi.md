# S45 — Tổng hợp: mô hình tư duy đồng thời và lộ trình học tiếp

<!-- drp-meta: profile=report kind=synthesis -->

Đồng thời không phải một danh sách API cần nhớ mà là một cách đọc trạng thái: chương này khép lại báo cáo bằng cách gom race condition, deadlock, async race và backpressure về cùng một mô hình tư duy, rồi đề xuất lộ trình ôn tập tiếp theo.

## Tóm tắt điều hành

- Điểm hội tụ: race, deadlock, async race và backpressure là các kiểu thất bại của cùng một mô hình gồm trạng thái chia sẻ, bất biến, thứ tự quan sát được và tài nguyên hữu hạn [C-S45-026].
- Race condition rộng hơn data race: cái sau có định nghĩa hình thức bằng happens-before, cái trước là phụ thuộc của tính đúng vào thời điểm [C-S45-001] [C-S45-002]; và chương trình không có data race vẫn có thể sai [C-S45-016].
- Deadlock được đọc như một chu trình trong thứ tự chờ; áp thứ tự khóa toàn cục là biện pháp tĩnh rẻ nhất để phá chu trình [C-S45-007], còn try-lock đổi deadlock lấy nguy cơ livelock [C-S45-015].
- Code async không miễn nhiễm: await là điểm xen kẽ và primitive asyncio không thread-safe [C-S45-027]; tài nguyên hữu hạn buộc phải có backpressure và hàng đợi có giới hạn [C-S45-028] [C-S45-014].

Luận điểm: Nắm bốn khái niệm trạng thái chia sẻ, bất biến, thứ tự và tài nguyên hữu hạn thì mọi mô hình đồng thời đều đọc được, vì mỗi lỗi là một cách để một trong bốn khái niệm đó bị vi phạm [C-S45-026].

## Trade-off

Mô hình chung không miễn phí: mỗi lựa chọn thiết kế đổi một loại rủi ro lấy một loại chi phí khác. Ba mục dưới đây đi theo đúng ba bước lập luận của chương: bất biến và quyền sở hữu ghi, thứ tự từng phần, rồi tài nguyên hữu hạn.

### Bất biến và chủ sở hữu ghi giải thích race ra sao?

Bất biến là một quan hệ phải đúng bất cứ khi nào luồng khác có thể quan sát trạng thái, chứ không phải một thuộc tính của từng biến riêng lẻ; vì thế câu hỏi đầu tiên khi thiết kế vùng tới hạn là chuyển trạng thái nào phải trọn vẹn dưới một lần giữ khóa [C-S45-005]. Ví dụ tài khoản ngân hàng cho thấy hệ quả: hai luồng cùng đọc số dư 200, cùng cộng và cùng ghi 201, nên một khoản cộng biến mất dù mỗi lần đọc và ghi riêng lẻ đều hợp lệ; bất biến tổng tiền không đổi đã bị vi phạm bởi thứ tự xen kẽ [C-S45-009]. Định nghĩa hình thức gọi đúng tình huống đó là hai truy cập xung đột không được sắp thứ tự bởi happens-before [C-S45-002].

Nói cách khác, quyền sở hữu ghi là một tài nguyên logic: tại mỗi thời điểm chỉ một tác nhân được chuyển trạng thái từ bất biến này sang bất biến kế tiếp. Khóa hiện thực hóa quyền sở hữu đó và đồng thời chuyển giao nó qua cạnh happens-before: unlock có ngữ nghĩa release, lock kế tiếp có ngữ nghĩa acquire [C-S45-006]. Hệ quả là race không nhất thiết cần hai lần ghi; một đọc song song với một ghi cũng đủ phá bất biến nếu bên đọc quan sát trạng thái dở dang [C-S45-005]. Và vì happens-before là thứ tự từng phần chứ không phải thứ tự thực thi, việc có cạnh này không có nghĩa code chạy đúng thứ tự đó trên CPU [C-S45-021].

Đánh đổi nằm ở chỗ chọn đơn vị đồng bộ. Khóa phù hợp khi nhiều trường cùng một bất biến, khi thao tác là check-then-act, hoặc khi cần thay đổi quyền sở hữu vòng đời đối tượng; atomic chỉ phù hợp khi toàn bộ thao tác là một lần đọc-sửa-ghi và lợi ích đã được đo, bởi atomic cũng có chi phí tranh chấp dòng cache [C-S45-013]. Đánh dấu volatile không biến phép tăng phức hợp thành nguyên tử, nên trực giác sai phổ biến là cho rằng nó thay được khóa [C-S45-011]. Nếu có thể, nên loại bỏ trạng thái chia sẻ thay vì đồng bộ nó: trạng thái chưa công bố, bất biến sau công bố an toàn, cục bộ một luồng hoặc đã nằm dưới khóa của caller đều không cần khóa mới, nhưng phải nêu rõ ngoại lệ nào đang áp dụng [C-S45-030]. Đồng bộ bộ nhớ không xóa được race condition: quyết định dựa trên trạng thái đọc trước vẫn có thể bị vô hiệu trước khi hành động, kể cả khi giao tiếp bằng thông điệp [C-S45-012].

### Thứ tự từng phần giải thích deadlock ra sao?

Deadlock là chu trình tác nhân giữ tài nguyên và chờ tài nguyên của nhau; bốn điều kiện Coffman (loại trừ, giữ-chờ, không tước đoạt, chờ vòng tròn) là điều kiện cần, nhưng khi tài nguyên có nhiều bản sao thì chu trình chưa đủ để kết luận deadlock [C-S45-004]. Điểm mấu chốt của chương này là nhìn nó như một vấn đề thứ tự: nếu mọi luồng acquire tài nguyên theo cùng một thứ tự từng phần thì đồ thị chờ trở thành DAG và không thể có chu trình, nên deadlock bị loại bỏ bằng thiết kế chứ không bằng may mắn [C-S45-007].

Thực tế cho thấy hai mức can thiệp. Ở mức phòng ngừa, thứ tự khóa toàn cục là quy ước rẻ nhưng cần kỷ luật: mọi đường code, kể cả callback, phải tuân cùng thứ tự [C-S45-007]. Ở mức kiểm chứng, lockdep theo dõi phụ thuộc giữa các lớp khóa và báo khi xuất hiện cặp ngược chiều, chứng minh khả năng deadlock từ những chuỗi đơn giản đã quan sát được dù kịch bản đa nhân chưa từng xảy ra [C-S45-008]. Đây là đánh đổi giữa chi phí runtime và độ chắc chắn: kiểm tra động O(N²) đắt, nhưng rẻ hơn nhiều so với tái hiện deadlock hiếm trong production.

Ý tưởng thứ tự khóa không mới: bài toán triết gia ăn tối của Dijkstra (1971) đã được giải bằng cách đánh số nĩa và luôn lấy nĩa số nhỏ trước, cùng thời điểm Coffman và cộng sự hệ thống hóa bốn điều kiện deadlock [C-S45-019]. Khi không thể áp thứ tự toàn cục (thư viện bên ngoài, khóa động), try-lock là van xả: nó phá điều kiện giữ-chờ nên không thể tạo chu trình, nhưng chính vì không có chu trình nên các luồng có thể nhả và thử lại mãi, tạo livelock [C-S45-015]. Phục hồi sau khi đã deadlock cũng không hấp dẫn: phá tài nguyên có thể tạo race mới, rewind cần bookkeeping, giết luồng là biện pháp thô, và Banker's algorithm hiếm khi được dùng thực tế [C-S45-025]. Vì thế lựa chọn hợp lý thường là phòng ngừa bằng thứ tự cộng với phát hiện sớm bằng công cụ, thay vì phục hồi.

### Tài nguyên hữu hạn và áp lực ngược giải thích thread pool, event loop và backpressure thế nào?

Thread pool là cách giới hạn số việc chạy đồng thời: một tập worker cố định nhận việc từ hàng đợi. Nhưng hàng đợi là bộ đệm, không phải năng lực: nếu tốc độ đến vượt tốc độ phục vụ, độ dài hàng đợi tăng và độ trễ tăng theo; hàng đợi có giới hạn buộc phải chọn chặn, từ chối hay bỏ việc, còn hàng đợi không giới hạn chỉ che giấu quá tải đến khi bộ nhớ cạn [C-S45-014]. Đây là lý do các chương S17–S24 nên được đọc cùng nhau: cùng một câu hỏi về giới hạn, chỉ khác chỗ đặt giới hạn.

Event loop đổi nguồn tài nguyên: thay vì giới hạn thread, nó dùng một luồng JavaScript và đẩy I/O cho kernel, xử lý callback theo pha [C-S45-022]. Điều đó cho đồng thời cao nhưng không có song song CPU; một callback chạy lâu chặn cả vòng lặp, nên việc blocking phải đẩy sang worker pool. Các primitive asyncio như Lock, Semaphore hay Condition được thiết kế cho task trong cùng event loop và không thread-safe [C-S45-022]; vì thế chia sẻ chúng giữa các thread là lỗi mô hình, không chỉ là lỗi cấu hình.

Backpressure là cầu nối giữa tài nguyên hữu hạn và giao diện async: thay vì để buffer phình ra, consumer gửi tín hiệu giảm tốc ngược lên producer [C-S45-028]. Reactive Streams chuẩn hóa điều này bằng giao thức demand: publisher không được phát nhiều hơn số phần tử subscriber đã yêu cầu, và mọi kích thước buffer phải có giới hạn do subscriber kiểm soát [C-S45-028]. Số liệu Node stream cho thấy khác biệt không nhỏ: cùng tệp khoảng 9 GB, tôn trọng backpressure dùng 87,81 MB so với 1,52 GB khi bỏ qua, và GC quét 75 so với 36 lần mỗi phút [C-S45-010]. Bỏ qua giá trị trả về của write() hay push() chính là cách phổ biến để rơi vào trạng thái thứ hai [C-S45-018].

## Khuyến nghị hành động

Các khuyến nghị dưới đây chuyển mô hình tư duy thành việc làm kiểm được, mỗi việc gắn với một dấu hiệu thành công rõ ràng.

### Ngay lập tức

- Với mỗi vùng trạng thái chia sẻ, viết một câu bất biến và chỉ định khóa hoặc chủ sở hữu ghi; nếu không viết được, đó là dấu hiệu thiết kế chưa rõ [C-S45-005] [C-S45-029].
- Rà mọi truy cập xung đột, kể cả chỉ đọc, xem có nằm dưới cùng một khóa không, rồi chạy công cụ phát hiện: ThreadSanitizer cho data race (xem chương S35) và lockdep cho thứ tự khóa (xem chương S36) [C-S45-008].
- Đặt giới hạn cho mọi hàng đợi và kiểm giá trị trả về của write/push trước khi cam kết cấu hình production [C-S45-014] [C-S45-018].

### Ngắn hạn

- Chốt một thứ tự khóa toàn cục, ghi vào tài liệu kiến trúc và đưa vào checklist review; nơi không áp được, dùng try-lock có timeout và backoff ngẫu nhiên để tránh livelock [C-S45-007] [C-S45-015].
- Với code async, xác định vùng tới hạn xuyên await và bảo vệ bằng asyncio.Lock hoặc Mutex của coroutine; không chia sẻ primitive của event loop này sang thread khác [C-S45-027].
- Chạy test đồng thời trên CI đa kiến trúc, tối thiểu một nền tảng thứ tự yếu, vì x86 có thể che lỗi mà ARM phơi ra [C-S45-023].

### Dài hạn

- Dựng lộ trình học theo đúng thứ tự phụ thuộc: race và happens-before (S01–S03), mô hình bộ nhớ và reordering (S07–S09), deadlock và thứ tự khóa (S11–S15), thread pool và backpressure (S17–S24), event loop và async (S25–S33), cuối cùng là chẩn đoán (S35–S36) [C-S45-026].
- Duy trì thư viện case study có số liệu thật (mất cập nhật, deadlock, cạn bộ nhớ vì mất backpressure) để khóa học không chỉ là khái niệm [C-S45-009] [C-S45-010].
- Theo dõi các vấn đề mở của mô hình bộ nhớ và công cụ chứng minh; đừng xem mô hình hiện tại là đóng [C-S45-024].

## Câu hỏi mở / bước tiếp theo

Mô hình bốn thành tố trả lời câu hỏi trung tâm của chương, nhưng nó chưa phải một lý thuyết hoàn chỉnh. Mô hình bộ nhớ C/C++ mà Rust kế thừa được ghi nhận có nhiều lỗ hổng, và happens-before consistency là điều kiện cần chứ chưa đủ: cần cơ chế causality để loại hành vi out-of-thin-air [C-S45-024]. Vì vậy một chương trình không có data race vẫn có thể nằm ngoài những gì lập trình viên trực giác mong đợi, và đây là lý do nên đọc S07–S09 như một hợp đồng chứ không phải một mẹo tối ưu.

Hai câu hỏi thực nghiệm đáng làm tiếp: thứ nhất, lộ trình học đề xuất có thực sự giảm thời gian chẩn đoán lỗi so với học theo API không; thứ hai, với async, quy tắc vùng tới hạn xuyên await có đủ hay cần công cụ theo dõi riêng? Đồng bộ không bảo đảm công bằng, nên cả hai câu hỏi cần đo cả trường hợp starvation chứ không chỉ throughput [C-S45-017]. Với deadlock, chi phí phục hồi vẫn là lý do ưu tiên phòng ngừa [C-S45-025].

Bước tiếp theo cụ thể là chạy lại các chương thực hành S35–S36 trên một codebase thật có cả thread, event loop và queue, rồi so sánh số lỗi tìm được khi bật và tắt từng lớp công cụ. Chương S44 đã mở rộng mô hình sang structured concurrency; câu hỏi còn lại là làm sao biến cấu trúc tác vụ đó thành bất biến kiểm được bằng máy chứ không chỉ bằng quy ước.
