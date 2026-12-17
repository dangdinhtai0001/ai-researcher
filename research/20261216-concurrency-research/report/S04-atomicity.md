# S04 — Atomicity: từ chỉ thị phần cứng đến giao dịch logic

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã tách data race khỏi race condition: chương trình có thể không có data race mà vẫn sai vì thứ tự xen kẽ. Chương này đi xuống ba tầng của cùng một từ — atomic — để thấy mỗi tầng hứa gì, không hứa gì, và vì sao phải chỉ rõ phạm vi trước khi tin.

## Câu hỏi của nhánh

Khi một thao tác được gọi là "atomic", nó đang nguyên tử ở phạm vi nào: một lệnh máy, một thao tác thư viện, hay toàn bộ một giao dịch nhiều bước, và ở mỗi phạm vi đó các luồng khác được bảo đảm sẽ thấy gì?

## Phân tích chi tiết

### Atomicity là một họ bảo đảm, không phải một thuộc tính đơn

Ở nghĩa hẹp nhất, atomicity (tính nguyên tử) là tính all-or-nothing: một nhóm thao tác hoặc xảy ra trọn vẹn hoặc không xảy ra, và không hiệu ứng phụ nào của nhóm được quan sát trước khi nhóm hoàn tất [C-S04-001]. Nhóm do người đặt phạm vi định nghĩa: trên cùng một biến, nhóm càng lớn thì bảo đảm càng mạnh và càng khó thực hiện.

Vì phạm vi do ta chọn, atomicity là tương đối. Một lần đọc hoặc ghi đơn lẻ có thể nguyên tử trong khi biểu thức tăng gồm đọc-sửa-ghi thì không; cùng một biến vì thế nguyên tử ở mức truy cập nhưng không ở mức phép toán [C-S04-002]. Tài liệu Java nói rõ: đọc/ghi nguyên tử với hầu hết kiểu nguyên thủy, nhưng `c++` thì không.

Atomicity cũng không đồng nghĩa với nhất quán bộ nhớ. Một thao tác nguyên tử không thể bị xen kẽ, nhưng lỗi nhất quán bộ nhớ vẫn có thể xảy ra, và mức thứ tự cũng như khả kiến do memory order của thao tác quy định [C-S04-003]. "Không bị chia cắt" và "được nhìn thấy theo thứ tự mong muốn" là hai câu hỏi khác nhau. Vậy phần cứng cung cấp mảnh ghép nguyên tử nào?

### Từ LOCK# đến vòng lặp CAS: phần cứng chỉ cho một mảnh ghép nhỏ

Trên x86, mảnh ghép cơ bản là tiền tố LOCK. Nó biến chuỗi read-modify-write (đọc-sửa-ghi) của một lệnh thành một đơn vị: CPU xả các thao tác bộ nhớ đang chờ để bảo đảm nhất quán và giữ quyền truy cập độc quyền trong suốt lệnh [C-S04-004]. Manual 80386 mô tả cùng ý tưởng ở mức tín hiệu LOCK# cho môi trường đa xử lý; tài liệu Microsoft mô tả hệ quả hiện đại: không ai khác được truy cập cùng vùng nhớ trong lúc lệnh chạy.

Không phải lệnh nào cũng ghép được với LOCK. XCHG với bộ nhớ luôn nguyên tử mà không cần tiền tố, còn LOCK chỉ dùng với tập lệnh read-modify-write nhất định và dùng sai sinh trap opcode không xác định [C-S04-005]. Vì thế primitive nguyên tử thường xoay quanh trao đổi, test-and-set, fetch-and-add và compare-and-swap; mọi thứ phức tạp hơn xây từ chúng.

Tầng ngôn ngữ không khác đi. Atomic builtin như `__atomic_fetch_add` được phép ánh xạ thành lệnh phần cứng hoặc hàng rào, và nếu kiến trúc không có chuỗi lệnh lock-free phù hợp, trình biên dịch gọi routine ngoài tại runtime [C-S04-006]. Một `std::atomic` vì thế có thể là một lệnh LOCK trên x86, một vòng LL/SC trên ARM, hoặc một lời gọi hàm có khóa bên trong trên nền tảng yếu hơn. Atomic mức thư viện là hợp đồng ngữ nghĩa, không phải lệnh cụ thể.

### Vì sao `i++` vẫn mất cập nhật dù từng lần đọc và ghi đều nguyên tử

Trace ở mức vi lệnh trả lời trực tiếp câu hỏi này: `addl $1,(%rdi)` được triển khai thành load, add, store; hai luồng cùng đọc giá trị cũ, cùng tính và cùng ghi một giá trị mới giống nhau, nên một lần tăng bị mất [C-S04-010]. Không có lần đọc hay lần ghi nào bị xé; chính khoảng trống giữa đọc và ghi là nơi luồng kia chen vào.

Thí nghiệm đo được xác nhận: Brown CS300 chạy 4 luồng, mỗi luồng 10^7 lần tăng, và in ra những giá trị như 15.285.711 thay vì 40.000.000; cppreference chạy 10 luồng, mỗi luồng 10^4 lần, thu 69.696 cho biến thường so với đúng 100.000 khi dùng `std::atomic` [C-S04-009]. Sai số phụ thuộc lịch chạy, số lõi và mức tranh chấp, nên cùng một binary cho kết quả khác nhau mỗi lần. Nếu đổi sang `fetch_add`, tổng luôn đúng vì phép cộng và ghi là một thao tác không thể xen kẽ; ngược lại, nếu tách atomic load và atomic store thành hai bước, kết quả lại sai dù cả hai bước đều nguyên tử.

Điều này không đặc trưng cho C. Java xếp `c++` vào loại không atomic, và Python xếp `i = i+1` vào danh sách thao tác không atomic dù mỗi bytecode được GIL bảo vệ [C-S04-011]. Atomicity của truy cập không tự nâng cấp thành atomicity của phép toán; muốn phép toán nguyên tử, phải chọn primitive nguyên tử đúng hoặc bọc cả chuỗi trong một phạm vi lớn hơn.

### Giao dịch logic: all-or-nothing được mở rộng qua nhiều bước

Ở mức giao dịch, phạm vi được mở rộng từ một biến sang một chuỗi thao tác trên nhiều trang, nhiều bảng, thậm chí nhiều tệp. DBMS dùng logging hoặc shadow paging để biến chuỗi thao tác thành all-or-nothing trước mắt ứng dụng [C-S04-007]. Logging ghi lại giá trị cũ để có thể undo; shadow paging giữ bản sao trang và chỉ công bố khi commit; cả hai mô phỏng một phép ghi đồng thời trên nhiều vị trí mà phần cứng không có.

Điểm commit vì thế được đóng dấu tại một thời điểm duy nhất. Trong SQLite, đó là lúc rollback journal bị xóa: trước điểm đó một crash khiến giao dịch bị rollback nhờ hot journal, sau đó nó được coi là hoàn tất [C-S04-008]. Cơ chế này giải thích vì sao atomic commit đắt: SQLite phải flush journal rồi flush database, và phần lớn thời gian commit là I/O đĩa; PostgreSQL cũng ghi các cập nhật vào lưu trữ bền trước khi báo giao dịch hoàn tất [C-S04-013]. Sau crash, trạng thái dở dang được dọn sạch chứ không chỉ bị che đi.

Nhưng all-or-nothing không phải toàn bộ câu chuyện. Trạng thái trung gian không bị nhìn thấy và các cập nhật hiển thị đồng thời khi commit, điều đó đòi hỏi cả isolation chứ không chỉ atomicity [C-S04-022]. Một lịch xen kẽ xấu vẫn làm mất cập nhật và phá bất biến, ví dụ tổng A+B đáng lẽ 150 lại thành 160, dù từng giao dịch all-or-nothing [C-S04-017]. Đây là ranh giới thường bị nhầm giữa giao dịch và tuần tự hóa.

### Ba mức bổ sung nhau chứ không thay thế nhau

Ba mức không phải phiên bản mạnh yếu của cùng một thứ. Chỉ thị read-modify-write nguyên tử hóa một địa chỉ; kiểu atomic của ngôn ngữ thêm hợp đồng memory order; giao dịch thêm all-or-nothing nhiều bước và khôi phục sau crash [C-S04-021]. Một hệ thống có thể dùng cả ba: `fetch_add` cho bộ đếm, mutex cho bất biến nhiều trường, giao dịch cho nhóm thay đổi trên đĩa.

Chọn mức nào là một đánh đổi có tiêu chí. Atomic chỉ bảo vệ một địa chỉ hoặc một biến với chi phí thấp; khi bất biến trải trên nhiều biến phải dùng mutex hoặc giao dịch, tài liệu Python khuyên khi nghi ngờ hãy dùng mutex, còn giáo trình Brown nhấn mạnh atomic chỉ làm việc với biến cỡ một word, căn hàng [C-S04-012].

Với atomic, memory order là một đánh đổi riêng: relaxed không có ràng buộc thứ tự giữa luồng, acquire/release tạo quan hệ happens-before, seq_cst bắt buộc tổng thứ tự với mọi thao tác seq_cst khác [C-S04-014]. Các ngôn ngữ đặt mức khác nhau: Go cho mọi atomic chạy trong thứ tự nhất quán tuần tự, C++ và Rust cho chọn relaxed, acquire hay release, còn Python dựa trên GIL nên atomic ở mức bytecode chứ không phải biểu thức [C-S04-023]. Chọn mạnh hơn cần thiết trả giá hiệu năng; chọn yếu hơn nhận lỗi khó tái hiện.

### Lịch sử ngắn: cùng một ý tưởng, ba lần được chuẩn hóa

Lịch sử phần cứng cho thấy ý tưởng đã cũ. Manual 80386 đã mô tả LOCK# cho môi trường đa xử lý và BTS là nền của test-and-set; ngày nay giáo trình giải thích LOCK giữ dòng cache độc quyền, theo cách hiểu của Intel là khóa bus bộ nhớ, thay vì chỉ là tín hiệu bus [C-S04-018]. Cách giải thích thay đổi vì triển khai đã chuyển từ khóa bus sang giao thức cache, nhưng hợp đồng lập trình giữ nguyên.

Lịch sử giao dịch đi nhánh khác. ACID được đặt tên vào thập niên 1970 gắn với một bài báo năm 1975, và atomic commit trong SQLite được hiện thực bằng rollback journal cộng fsync với điểm commit là xóa journal [C-S04-019]. Mô hình bộ nhớ cũng được chuẩn hóa dần: C++11 chuẩn hóa sáu memory order, Go theo hướng DRF-SC trong phiên bản 2022, và trên ARM chỉ từ ARMv6K trở đi CPU mới có CAS trong phần cứng, trước đó phải dựa vào kernel hỗ trợ [C-S04-020]. Cả ba dòng đều thay một bảo đảm mơ hồ bằng hợp đồng cụ thể hơn.

### Một lệnh nguyên tử hứa gì với các luồng khác

Ngắn gọn: một lệnh máy nguyên tử bảo đảm các luồng khác thấy hoặc trạng thái trước hoặc sau lệnh, không thấy dở dang; trên x86, lệnh read-modify-write có LOCK còn là hàng rào đầy đủ nên không truy cập nào bị di chuyển qua nó [C-S04-029]. Lời hứa gồm hai phần: không chia cắt giá trị, và thứ tự với truy cập khác. Phần sau không miễn phí: relaxed không có ràng buộc thứ tự giữa luồng, và dù mọi atomic của Go chạy như trong thứ tự nhất quán tuần tự, Go vẫn khuyên dùng channel hoặc mutex để tuần tự hóa truy cập dữ liệu [C-S04-030].

Phản chứng: bỏ LOCK khỏi `add` trên bộ nhớ chia sẻ, lệnh vẫn là một lệnh nhưng không còn nguyên tử với lõi khác vì chuỗi load-add-store có thể bị xen vào [C-S04-010]. Ngược lại, giữ LOCK nhưng dùng order yếu hơn cho truy cập lân cận thì lệnh vẫn nguyên tử nhưng thứ tự quan sát có thể đổi [C-S04-029]. Câu hỏi chỉ trả lời được khi nói rõ primitive và ngữ nghĩa thứ tự.

### Ranh giới còn mở: tiến độ, chi phí và khoảng cách mô hình–thực hành

Không phải mọi thứ đã được giải quyết. Atomic không bảo đảm wait-free: kernel ghi nhận vòng CAS có thể bị đói trên kiến trúc LL/SC và khuyến nghị backoff, còn Rust nêu `fetch_or` có thể được hiện thực bằng vòng CAS [C-S04-024]. Một primitive "nguyên tử" vẫn có thể không tiến triển dưới tranh chấp cao; đây là vấn đề mở cả về lý thuyết lẫn lựa chọn kiến trúc.

Khoảng cách giữa mô hình hình thức và thực hành cũng còn mở. Tài liệu chính thức vẫn khuyên tránh thông minh quá mức: Go khuyên đừng thông minh khi phải đọc hết mô hình bộ nhớ, Python khuyên dùng mutex khi nghi ngờ [C-S04-025]. Đây không phải là thiếu hiểu biết; chúng thừa nhận rằng các mô hình đúng đắn đủ phức tạp để con người mắc lỗi trước khi phần cứng kịp sai.

## Bảng so sánh hoặc ma trận

Bảng: Ba mức atomicity theo đơn vị bảo vệ, bảo đảm, giới hạn và chi phí điển hình.

| Tiêu chí | Chỉ thị CPU | Thư viện / ngôn ngữ | Giao dịch logic |
|---|---|---|---|
| Đơn vị | Một lệnh RMW trên một địa chỉ | Một thao tác atomic | Một nhóm đọc/ghi nhiều bước |
| Cơ chế | LOCK, XCHG, CAS; LL/SC | Builtin ánh xạ lệnh/hàng rào; memory order | Logging/shadow paging; commit/abort |
| Bảo đảm | Không xen kẽ trong lệnh; không xé giá trị | Không data race; thứ tự theo order | All-or-nothing, bền sau crash, trung gian không khả kiến |
| Không bảo đảm | Chuỗi nhiều lệnh; thứ tự nếu thiếu barrier | Bất biến nhiều biến; chuỗi vẫn có thể xen kẽ | Serializability nếu isolation yếu; chi phí I/O |
| Chi phí | Thấp, tăng khi tranh chấp dòng cache | Thấp–trung bình; tùy mức order | Cao: fsync, ghi log, giữ khóa |

Tiêu chí quyết định thường là mức bảo vệ cần cho bất biến, không phải mức mạnh nhất sẵn có: nếu bất biến chỉ liên quan một biến, atomic là đủ và rẻ; nếu nhiều biến phải đổi cùng nhau, mutex hoặc giao dịch là cần thiết; nếu cần sống sót qua crash, giao dịch là mức duy nhất có recovery [C-S04-021].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là tranh chấp. Một lệnh LOCK giữ độc quyền dòng cache cho tới khi xong; khi nhiều lõi cùng đánh vào một biến, các lệnh nối đuôi nhau và chi phí tăng mạnh so với trường hợp không tranh chấp [C-S04-004]. Vì vậy bộ đếm toàn cục kiểu `fetch_add` là ví dụ đẹp về ngữ nghĩa nhưng xấu về khả năng mở rộng.

Rủi ro thứ hai là tiến độ: vòng CAS có thể lặp mãi dưới tranh chấp, và trên LL/SC một lần ghi khác chen vào là đủ để hủy [C-S04-024]. Đây là giả định thường bị bỏ qua khi thiết kế lock-free: "không khóa" không có nghĩa "không chờ".

Rủi ro thứ ba là dùng atomic sai kích thước hoặc sai căn hàng. Rust coi truy cập atomic chồng lấn khác kích thước không đồng bộ là hành vi không xác định, còn Microsoft khuyên không dùng LOCK cho truy cập không căn hàng [C-S04-016]. Những lỗi này hiếm khi biểu hiện ngay, nên rủi ro là chúng nằm im cho tới khi chạy trên nền tảng hoặc tải khác.

Rủi ro thứ tư là chi phí và độ bền: giao dịch chỉ bền khi dữ liệu đã tới lưu trữ không khả biến, và các lần flush là phần đắt nhất [C-S04-013]. Bỏ qua fsync để nhanh là đánh đổi atomicity sau crash lấy hiệu năng, thường không đo được cho tới khi mất điện. Cạm bẫy kế cận: tin volatile hoặc từng load/store nguyên tử đủ cho check-then-act; volatile chỉ giảm lỗi nhất quán bộ nhớ và không làm `c++` nguyên tử [C-S04-015].

## Điều chỉnh nhận thức

Hiểu biết trước đây gói atomic thành một tính từ duy nhất. Phải sửa thành câu hỏi có tham số: nguyên tử ở mức nào, trên đối tượng nào, ngữ nghĩa thứ tự nào, ai quan sát. Mức chỉ thị bảo đảm không xen kẽ trong lệnh nhưng không bảo đảm chuỗi lệnh [C-S04-026]; mức thư viện bảo đảm theo hợp đồng ngôn ngữ nhưng vẫn có thể sai nếu ghép chuỗi không nguyên tử [C-S04-027]; mức giao dịch bảo đảm all-or-nothing kể cả crash nhờ recovery, nhưng atomicity một mình không bảo đảm serializability [C-S04-028].

Câu hỏi còn mở: đánh giá chi phí thật của từng lựa chọn dưới tranh chấp và trên các kiến trúc, vì tiến độ vẫn không được hứa trọn vẹn [C-S04-024]. Chương sau đi vào mutex, nơi câu hỏi chuyển từ primitive nào sang khóa bảo vệ cái gì và vòng đời ra sao.
