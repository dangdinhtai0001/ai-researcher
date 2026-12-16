# S28 — Stack, guard page và tràn stack

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S19 đã đặt nền về không gian địa chỉ ảo và MMU: mỗi process thấy một không gian địa chỉ riêng và phần cứng dịch từng truy cập theo bảng trang. Stack là nơi phép dịch đó gặp một vùng nhớ không có kích thước cố định từ đầu, vì nó lớn dần theo chuỗi lời gọi hàm. Nhánh này hỏi cơ chế nào giữ cho sự lớn dần đó không ghi đè lên vùng nhớ khác, và cái giá nào đi kèm.

## Câu hỏi của nhánh

Điều gì thực sự chặn một stack frame vô tình ghi đè vùng nhớ khác: guard page, khoảng đệm giữa các mapping, hay chính sách mở rộng stack của kernel? Và vì sao cùng một cơ chế vừa đủ cho trường hợp thường gặp lại vừa bị nhảy qua trong trường hợp xấu?

## Phân tích chi tiết

### Stack mọc xuống, và chỉ main thread mới được kernel mở rộng

Mỗi thread có stack riêng (thread chính dùng stack của process), chứa dữ liệu ngắn hạn gắn với chuỗi lời gọi hàm; trên hầu hết kiến trúc stack nằm ở địa chỉ cao và mọc xuống địa chỉ thấp [C-S28-001]. Hướng mọc này không phải chi tiết trang trí: nó quyết định vùng nguy hiểm nằm ngay dưới đáy stack hiện tại, nơi địa chỉ còn trống chờ được cấp thêm.

Với main thread trên Linux, kernel mở rộng stack dần khi chương trình truy cập bên dưới đáy hiện tại, tối đa đến RLIMIT_STACK, và chạm giới hạn thì sinh SIGSEGV [C-S28-005]. Cùng logic với mapping mọc xuống kiểu MAP_GROWSDOWN: kernel tự mở rộng khi chương trình chạm trang phía dưới, nhưng khi không còn khoảng trống hợp lệ trước mapping kế tiếp thì truy cập gây SIGSEGV thay vì ghi đè [C-S28-004]. Điều này cho thấy biên an toàn không phải một hằng số địa chỉ mà là một điều kiện động: còn chỗ hợp lệ thì mở, hết chỗ thì báo lỗi.

Thread tạo bằng pthread_create thì khác hẳn: stack của nó có kích thước cố định từ lúc tạo và không tự mở rộng; chỉ stack của main thread mới mọc động [C-S28-006]. Mặc định guard area của thread là một trang hệ thống ở cuối stack [C-S28-007]. Ở tầng mapping, khoảng đệm giữa stack và mapping kế cận mặc định là 256 trang, tức 1 MiB với trang 4 KiB, chỉnh bằng tham số khởi động stack_guard_gap= [C-S28-013].

Windows chọn cùng ý tưởng nhưng máy trạng thái khác: linker mặc định reserve 1 MB cho stack mỗi thread, commit dần khi dùng, và trang cuối của vùng đã commit đóng vai trò guard page [C-S28-010]. Linux mở rộng main-thread stack tự động đến RLIMIT_STACK, trong khi Windows reserve cố định rồi commit từng trang khi chạm guard, và guard được dời xuống thấp hơn sau mỗi lần mở rộng [C-S28-024].

Cạm bẫy: coi guard page là bức tường vật lý. Trên Windows cờ PAGE_GUARD bị xóa khi bị truy cập và phải được đặt lại, còn trên Linux vùng guard được giữ nguyên và kernel quyết định mở rộng stack dựa trên page fault [C-S28-025] — cùng mục đích nhưng hành vi quan sát được khác nhau.

### Guard page biến tràn stack thành lỗi tường minh thay vì ghi đè âm thầm

**Guard page**/guard area là vùng ảo bị chặn truy cập ngay dưới đáy stack: trên Linux truy cập vào đó gây SIGSEGV, trên Windows trang mang cờ PAGE_GUARD gây STATUS_GUARD_PAGE_VIOLATION [C-S28-002]. Tràn stack, theo định nghĩa vận hành, là khi stack của thread vượt quá giới hạn cho phép (RLIMIT_STACK) hoặc chạm guard area; trên Linux kernel gửi SIGSEGV cho thread [C-S28-003].

Vì sao cần cơ chế này thay vì để stack tự do? Lịch sử cho câu trả lời khá thẳng: Linux chỉ thêm guard page dưới stack từ năm 2010, sau một exploit nhắm X server; trước đó stack và heap không được ngăn cách [C-S28-021]. Điều này cho thấy guard page không phải thiết kế hiển nhiên có từ đầu, mà là phản ứng trước việc hai vùng nhớ mọc ngược chiều nhau có thể gặp nhau và ghi đè nhau âm thầm.

Tuy nhiên, hiệu quả của guard phụ thuộc kích thước và cách truy cập. Một khung stack lớn như alloca/VLA có thể nhảy qua nhiều trang mà không chạm từng trang, vượt qua guard page và ghi vào vùng khác [C-S28-008] — cơ chế sẽ được mổ xẻ ở mục sau. Ngay cả khoảng đệm 1 MiB cũng chỉ là một con số: guard gap mặc định 256 trang [C-S28-013] đủ lớn cho các trường hợp phổ biến nhưng vẫn được chỉnh bằng stack_guard_gap= [C-S28-022].

Số liệu thực nghiệm minh họa biên này: với đệ quy khung 1024 byte trên Linux, ulimit 8 MiB cho SIGSEGV ở độ sâu 8179, địa chỉ lỗi cách đỉnh stack 8.389.264 byte; nâng lên 16 MiB thì độ sâu là 16.367 [C-S28-012]. Con số này chưa xác minh — nó đến từ một bài blog T3 duy nhất, không có nguồn độc lập xác nhận, nên chỉ nên đọc như minh họa bậc độ lớn chứ không phải hằng số để định cỡ hệ thống.

### Stack Clash: khi khung stack nhảy qua guard

Lập luận trên cho thấy guard chỉ chặn được truy cập tuần tự từng trang. alloca/VLA cấp một vùng lớn bằng cách hạ con trỏ stack một lần, nên các trang trung gian không hề bị chạm; nếu vùng đó đủ lớn để nhảy qua guard, nó ghi thẳng vào mapping khác [C-S28-008]. Đây không phải giả thuyết suông: năm 2017 Qualys công bố Stack Clash và kernel tăng guard gap từ một trang lên 1 MB, kèm tham số stack_guard_gap= [C-S28-022].

Phản ứng đó là mitigation, không phải lời giải: guard region lớn hơn làm khó tấn công hơn nhưng vẫn có thể bị vượt qua bởi cấp phát stack rất lớn; biện pháp bổ sung là compiler chèn probe từng trang trước khi cấp phát [C-S28-020]. Cũng vì thế Stack Clash cho thấy hướng triệt để cần probe của compiler hoặc phần cứng hỗ trợ memory-type bits để phát hiện truy cập ngoài stack [C-S28-027].

Nhưng cái giá của gap lớn không miễn phí: nó là thay đổi layout bộ nhớ mà user space phụ thuộc, gây regression thực tế như với LibreOffice 32-bit, và dẫn tới tranh luận có nên quay lại gap nhỏ hơn [C-S28-016]. Việc chọn kích thước gap vẫn là vấn đề mở vì gap lớn bảo vệ tốt hơn nhưng thay đổi layout mà user space xem như ABI, gây regression khó lường [C-S28-028]. Điều này mở ra câu hỏi kế tiếp: nếu guard không thể là tường tuyệt đối, tham số nào của stack mới là thứ vận hành thực sự quan trọng?

### Vì sao server nhiều thread nên thu nhỏ stack

Kích thước mặc định của stack thread mới trên Linux do RLIMIT_STACK quyết định: với ulimit -s 8192 (8 MiB) thì thread nhận 8 MiB; nếu RLIMIT_STACK là unlimited thì glibc dùng 2 MB cho hầu hết kiến trúc (4 MB trên POWER và Sparc-64) [C-S28-009]. FreeBSD tương tự về tinh thần: main thread theo RLIMIT_STACK, thread mới mặc định 2 MB trên 64-bit và 1 MB trên 32-bit [C-S28-011], còn Windows reserve mặc định 1 MB [C-S28-010].

Đánh đổi là rõ: stack lớn giảm nguy cơ tràn nhưng mỗi trang reserve/commit bị chiếm cho thread đó, nên với ứng dụng nhiều thread nên chọn stack nhỏ nhất đủ dùng [C-S28-014]. Với 8 MiB mỗi stack, một nghìn thread suy ra khoảng 8 GiB không gian đặt trước theo số học đơn giản từ [C-S28-009] và [C-S28-014]; con số đó chưa tính guard và khoảng đệm vốn cộng thêm vào cùng phía chi phí [C-S28-007] [C-S28-013].

Guard size cũng là một núm chỉnh: guard lớn hơn giúp phát hiện tràn khi thread đặt cấu trúc dữ liệu lớn trên stack, đổi lại tốn bộ nhớ; guard size 0 tiết kiệm nhưng chỉ hợp lý khi chắc chắn không thể tràn [C-S28-015]. Có một tương tác dễ bỏ qua: trong NPTL của glibc, guard area được tính lẫn vào kích thước stack được cấp, nên guard quá lớn có thể làm pthread_create trả EINVAL vì không còn chỗ cho stack thực [C-S28-019]. OpenBSD cũng cung cấp pthread_attr_setstacksize và từ chối giá trị nhỏ hơn PTHREAD_STACK_MIN hoặc vượt giới hạn hệ thống bằng EINVAL [C-S28-026].

### Bắt tín hiệu tràn đúng cách còn khó hơn phát hiện

Guard page chỉ có ích nếu phần xử lý tín hiệu thực sự chạy được. Bẫy phổ biến là đặt handler SIGSEGV để bắt tràn stack mà không có alternate signal stack: khi stack chuẩn đã cạn, handler không thể chạy trên stack đó nên process chết mà không được xử lý [C-S28-017]. Cơ chế này khá cũ: alternate signal stack có từ 4.2BSD với system call sigstack(); sigaltstack() thay thế vì không bắt người dùng phải biết hướng mọc của stack [C-S28-023].

Windows gặp một biến thể khác của cùng vấn đề: sau khi xử lý EXCEPTION_STACK_OVERFLOW mà không gọi _resetstkoflw(), guard page không được phục hồi và lần tràn kế tiếp kết thúc process ngay không có exception [C-S28-018]. Như vậy cả hai hệ đều cho thấy phát hiện tràn chỉ là nửa đầu; nửa sau là khôi phục trạng thái guard đủ để lần sau còn tín hiệu.

Ở tầng kernel, ý tưởng tương tự được đẩy xa hơn: VMAP_STACK cho kernel stack có guard page đầu và cuối giúp phát hiện tràn ngay, nhưng mức hỗ trợ phụ thuộc kiến trúc và việc xử lý page fault tràn stack (trên x86 dùng double-fault stack) là chi tiết dễ vỡ [C-S28-029]. Đây là lý do câu hỏi mở vẫn tồn tại: liệu probe của compiler hay memory-type bits của phần cứng có thay được các mitigation dựa trên guard không [C-S28-027]?

## Bảng so sánh hoặc ma trận

Bảng: Mô hình stack trên Linux, Windows và FreeBSD theo các claim đã kiểm chứng trong chương.

| Tiêu chí | Linux | Windows | FreeBSD |
|---|---|---|---|
| Stack main thread | Mở rộng tự động đến RLIMIT_STACK [C-S28-005] | Reserve cố định rồi commit dần [C-S28-024] | Theo RLIMIT_STACK [C-S28-011] |
| Stack thread mới | Cố định từ lúc tạo [C-S28-006] | Reserve mặc định 1 MB [C-S28-010] | 2 MB (64-bit) / 1 MB (32-bit) [C-S28-011] |
| Guard | Vùng giữ nguyên, kernel xét page fault [C-S28-025]; mặc định 1 trang [C-S28-007] | PAGE_GUARD one-shot, phải đặt lại [C-S28-025] | Không có claim riêng trong phạm vi |
| Báo tràn | SIGSEGV [C-S28-003] | STATUS_GUARD_PAGE_VIOLATION [C-S28-002] | Không có claim riêng trong phạm vi |
| Kích thước mặc định | RLIMIT_STACK, hoặc 2 MB nếu unlimited [C-S28-009] | 1 MB reserve [C-S28-010] | 2 MB / 1 MB [C-S28-011] |

Tiêu chí quyết định khi chọn kích thước stack là mô hình mở rộng: trên Linux thread không mọc thêm [C-S28-006] nên phải cấp đủ ngay từ đầu, còn main thread thì không [C-S28-005]; trên Windows reserve và commit tách rời [C-S28-024] nên reserve lớn không đồng nghĩa tốn bộ nhớ ngay.

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là guard gap: tăng lên 1 MiB vá được Stack Clash nhưng đổi layout bộ nhớ mà user space phụ thuộc, gây regression như LibreOffice 32-bit và dấy lên tranh luận có nên thu nhỏ lại [C-S28-016]; đến nay việc chọn kích thước vẫn là vấn đề mở vì user space xem layout như ABI [C-S28-028]. Rủi ro thứ hai mang tính cơ chế: một khung stack rất lớn vẫn có thể nhảy qua bất kỳ gap nào, nên guard chỉ là mitigation và hướng triệt để cần compiler probe từng trang hoặc phần cứng memory-type bits [C-S28-020] [C-S28-027]. Rủi ro thứ ba nằm ở đường xử lý lỗi: handler SIGSEGV không có alternate signal stack sẽ chết cùng stack, còn trên Windows thiếu _resetstkoflw thì lần tràn sau không còn exception [C-S28-017] [C-S28-018]. Cuối cùng, kích thước stack mặc định lớn (8 MiB trên Linux khi RLIMIT_STACK là 8 MiB) nhân theo số thread là chi phí đặt trước thật, và guard quá lớn còn có thể làm pthread_create trả EINVAL [C-S28-009] [C-S28-014] [C-S28-019]. Số liệu độ sâu tràn 8179 và 16.367 là chưa xác minh (một nguồn T3), nên không nên dùng để định cỡ hệ thống [C-S28-012].

## Điều chỉnh nhận thức

Sau nhánh này, ba điều chỉnh lớn. Thứ nhất, guard page không phải bức tường tuyệt đối mà là một trang chặn truy cập tuần tự, kèm khoảng đệm cấu hình được [C-S28-002] [C-S28-013]; khung stack lớn có thể nhảy qua cả hai [C-S28-008]. Thứ hai, cùng tên guard nhưng ngữ nghĩa khác nhau: Windows one-shot và phải đặt lại, Linux giữ vùng chặn và kernel quyết định mở rộng theo page fault [C-S28-025]. Thứ ba, 8 MiB là con số của RLIMIT_STACK chứ không phải thuộc tính cố hữu của thread, và có thể xuống 2 MB khi unlimited [C-S28-009]; vì thread không mọc thêm [C-S28-006], chọn sai kích thước là trả tiền ở cả hai phía: tràn nếu quá nhỏ, phí đặt trước nếu quá lớn [C-S28-014]. Câu hỏi còn mở: probe của compiler hay memory-type bits của phần cứng sẽ thay thế guard gap trước hay không [C-S28-027]?

## Cơ chế chi tiết

Bước một hỏi stack mọc theo hướng nào và được ánh xạ ra sao: stack là vùng riêng của mỗi thread, trên hầu hết kiến trúc nằm ở địa chỉ cao và mọc xuống [C-S28-001]; main thread được kernel mở rộng dần tới RLIMIT_STACK theo cùng logic mapping mọc xuống [C-S28-004] [C-S28-005], còn stack của thread do pthread_create tạo là cố định từ lúc tạo [C-S28-006] với guard area một trang ở cuối [C-S28-007].

Bước hai hỏi guard page gây SIGSEGV như thế nào: truy cập vào vùng ảo bị chặn ngay dưới đáy stack gây SIGSEGV trên Linux hoặc STATUS_GUARD_PAGE_VIOLATION trên Windows [C-S28-002]; khi khoảng trống hợp lệ trước mapping kế tiếp đã hết, kernel không mở rộng nữa mà để truy cập fault thay vì ghi đè [C-S28-004], và khoảng đệm mặc định giữa stack với mapping kế cận là 256 trang [C-S28-013]. Giới hạn của cơ chế lộ ra khi một khung stack lớn nhảy qua nhiều trang cùng lúc và bỏ qua guard [C-S28-008].

Bước ba hỏi vì sao server nhiều thread cần stack nhỏ hơn mặc định: kích thước mặc định bám RLIMIT_STACK (8 MiB với ulimit phổ biến, 2 MB khi unlimited) [C-S28-009], và mỗi trang reserve/commit là bộ nhớ bị chiếm cho thread đó [C-S28-014]; guard còn được tính lẫn vào kích thước stack nên guard quá lớn có thể làm pthread_create trả EINVAL [C-S28-019], và muốn tràn được xử lý đúng thì handler cần alternate signal stack [C-S28-017].
