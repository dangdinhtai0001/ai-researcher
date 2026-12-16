# S26 — Copy-on-write và bộ nhớ sau fork

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S25 dừng ở ranh giới giữa page cache và thiết bị lưu trữ; chương S20 đã dựng cây page table nhiều cấp và chiếc TLB đứng giữa địa chỉ ảo với địa chỉ vật lý. Nhánh này đứng đúng chỗ hai mạch đó giao nhau: **fork** không chép dữ liệu mà nhân bản cấu trúc ánh xạ [C-S26-004], còn **Copy-on-write** (COW) là cơ chế biến việc chia sẻ trang sau fork thành an toàn [C-S26-001]. Câu hỏi không còn là fork nhanh bao nhiêu, mà là nó đã hoãn việc gì và món nợ đó được trả ở đâu.

## Câu hỏi của nhánh

Chi phí của fork nằm ở page table hay ở dữ liệu, và phần nào của món nợ COW quay lại khi child bắt đầu ghi?

## Phân tích chi tiết

### Trang bị đánh dấu read-only ở đâu khi fork?

Định nghĩa gọn: **Copy-on-write** là cơ chế chia sẻ cùng một trang vật lý giữa nhiều ánh xạ hoặc process và chỉ tạo bản sao khi có thao tác ghi; sau fork, parent và child dùng chung trang cho tới lần ghi đầu tiên của một bên [C-S26-001]. Điểm đánh dấu không nằm ở trang dữ liệu mà ở PTE: trong Linux, với mapping private-writable, cả PTE của parent lẫn child đều bị đặt read-only và refcount của trang tăng lên 2, nên bên nào ghi trước sẽ nhận **Page fault** và được cấp trang riêng [C-S26-002]. Đó là lý do **fork** có thể trả về trước khi một byte dữ liệu nào được chép: thứ bị nhân bản là page table và task_struct, không phải nội dung trang [C-S26-004].

Cơ chế này rộng hơn bộ nhớ ẩn danh: COW cũng áp dụng cho mapping file MAP_PRIVATE và cho các trang đã được KSM hợp nhất [C-S26-003]. Hệ quả là chi phí fork tỷ lệ với số trang được ánh xạ, không phải lượng dữ liệu đã cấp phát; process có không gian địa chỉ lớn hoặc thưa vẫn chịu chi phí này [C-S26-006]. Một process giữ 1 GB mapping nhưng chỉ chạm vài trang vẫn trả giá page table cho toàn bộ 1 GB, trong khi nội dung thật sự dùng chỉ là vài trang.

Số liệu minh họa đến từ patch RFC COW page table: với mapping 1 GB, fork làm PageTables tăng từ 3356 kB lên 5432 kB trong khi AnonPages gần như không đổi, khoảng 1.07 GB [C-S26-007]. Các con số này chưa xác minh vì cả hai nguồn đều là T3 và đây là patch RFC chứ không phải kernel phát hành. Điều này cho thấy chi phí fork bám theo cấu trúc ánh xạ chứ không theo dữ liệu thật sự được dùng; nếu đổi giả thiết sang trường hợp process chỉ đọc hoặc exec ngay, AnonPages vẫn giữ nguyên nhưng trang COW không bao giờ bị break, nên toàn bộ chi phí thực tế dồn vào page table [C-S26-006] [C-S26-007].

### Bên nào trả giá khi một trang COW bị ghi?

Khi một trong hai bên ghi vào trang COW, bên ghi nhận page fault; kernel cấp trang mới, copy nội dung, cập nhật PTE và xử lý **TLB** [C-S26-005]. Claim này chưa xác minh vì chỉ dựa trên hai nguồn T3, dù nó khớp với cơ chế PTE read-only ở trên [C-S26-002]. Điều đáng nhấn mạnh là chi phí không biến mất mà đổi chỗ: COW đổi việc copy trả trước thành trả sau, nên nếu child ghi phần lớn address space thì tổng công việc gồm page fault cộng copy có thể tệ hơn copy ngay, còn nếu child chỉ đọc hoặc exec ngay thì gần như miễn phí [C-S26-010].

Vì thế câu hỏi vận hành là bên nào ghi và ghi bao nhiêu. Cải tiến gần đây cho thấy phần kernel cũng là chi phí thật: tại USENIX ATC 2024, cơ chế theo dõi folio exclusive (FolioMap) cho fork nhanh hơn 1.9 lần, munmap nhanh hơn 4.2 lần và workload fork-intensive như Redis nhanh hơn tới 2.2 lần [C-S26-008]. Điều này cho thấy khi bookkeeping page table được theo dõi chính xác hơn, phần chi phí thuộc về kernel teo lại đáng kể, đúng như dự đoán rằng fork tốn theo số trang được ánh xạ [C-S26-006]. Ngược lại, nếu workload chủ yếu ghi sau fork thì tối ưu page table ít giúp được gì, vì chi phí nằm ở copy dữ liệu [C-S26-010].

Với **Huge page**, món nợ còn lớn hơn: anonymous THP thường bị split trước khi COW, còn hugetlbfs không split nên chỉ một byte ghi vào cũng copy toàn bộ 2 MB [C-S26-025]. Claim này chưa xác minh vì hai nguồn đều là T3. Cạm bẫy tiếp theo nằm ở phía cấp phát: child ghi ngay toàn bộ buffer lớn sau fork sẽ chạm từng trang COW và có thể nhân đôi bộ nhớ vật lý; khi hết RAM, **OOM killer** có thể giết process thay vì fork trả lỗi [C-S26-014]. Claim này cũng chưa xác minh vì hai nguồn đều là T3, nhưng nó giải thích vì sao fork thành công không đồng nghĩa child sẽ chạy được.

### Vì sao fork trong process đa thread lại nguy hiểm?

Đây là chỗ COW gặp trạng thái không phải bộ nhớ. Sau fork trong chương trình đa luồng, child chỉ còn một **Thread** nhưng thừa hưởng **Mutex**, **Condition variable** và trạng thái **Allocator** có thể đang bị giữ bởi thread không còn tồn tại; vì vậy child chỉ được gọi hàm async-signal-safe cho tới khi exec [C-S26-013]. COW không giúp gì ở đây: bộ nhớ được chia sẻ đúng như thiết kế, nhưng khóa nằm trong đó đã bị sao chép ở trạng thái có thể đang bị giữ.

FreeBSD dẫn đến cùng kết luận với sắc thái riêng: fork cũng tạo child một thread và cảnh báo chỉ async-signal-safe là an toàn, nhưng implementation cung cấp malloc/rtld dùng được trong child; fork trả ENOMEM khi thiếu swap [C-S26-021]. Sự khác biệt cho thấy async-signal-safe là yêu cầu ngữ nghĩa, còn mức độ malloc dùng được trong child là chi tiết implementation: tin vào chi tiết đó là bẫy khi chuyển sang hệ khác [C-S26-013] [C-S26-021].

API madvise phản ánh chính giới hạn này: MADV_DONTFORK cho vùng DMA và MADV_WIPEONFORK cho dữ liệu nhạy cảm tồn tại vì COW làm đổi vị trí vật lý của trang sau fork và vì child thừa hưởng dữ liệu không nên thấy; vùng WIPEONFORK hiện zero trong child nhưng parent giữ nguyên nội dung [C-S26-016]. Ở tầng bảo mật, Dirty COW (CVE-2016-5195) là race giữa COW và madvise(MADV_DONTNEED) trên mapping private read-only, cho phép user không đặc quyền ghi vào trang gốc read-only và leo thang đặc quyền; lỗi tồn tại từ 2007 tới khi công bố 2016 [C-S26-015]. Cạm bẫy ở đây là xem COW như cơ chế chỉ đọc: nó ghi, và mỗi lần ghi là một cửa sổ race với pin trang và madvise.

Tương tác giữa COW và pin trang cho DMA/GUP vì thế vẫn là nguồn lỗi phức tạp: Dirty COW cho thấy race trong COW break, và các cơ chế sau đó như FOLL_PIN, PG_anon_exclusive được thêm để phân biệt pin dài hạn với tham chiếu ngắn hạn [C-S26-024]. Hướng COW ở mức page table vẫn đang phát triển: RFC năm 2022 dựa trên On-demand-fork còn nhiều TODO về swap, TLB flush và COW cho toàn bộ cấp page table [C-S26-023]. Claim sau chưa xác minh vì cả hai nguồn là T3, nên nó chỉ nên được đọc như hướng nghiên cứu chứ không phải tính năng đã có.

### Khi nào nên bỏ COW để đi thẳng bằng vfork hay posix_spawn?

Với mẫu fork+exec, COW là trung gian không cần thiết: vfork/posix_spawn tránh cả việc commit bộ nhớ tạm vì vfork không copy page table và parent bị block tới khi child exec hoặc _exit; posix_spawn từ glibc 2.24 dùng clone(CLONE_VM|CLONE_VFORK) [C-S26-011]. Đây là câu trả lời trực tiếp cho câu hỏi của nhánh: nếu mục đích duy nhất của fork là exec thì mọi trang COW được dựng lên đều là công việc sẽ bị vứt bỏ.

Đánh đổi còn lộ ra ở kế toán bộ nhớ. Nếu đặt vm.overcommit_memory=2 (không overcommit), process lớn có thể không fork được dù child sẽ exec ngay, vì kernel phải dự phòng bộ nhớ cho các bản sao COW tiềm năng; chế độ 0 mặc định là heuristic [C-S26-012]. Điều này cho thấy COW không miễn phí ở mức commit: nó biến fork thành lời hứa cấp phát, và chính sách overcommit quyết định lời hứa đó có được chấp nhận hay không. Nếu đổi chính sách sang chế độ 0, cùng workload có thể fork được nhưng rủi ro OOM chuyển về phía sau [C-S26-012] [C-S26-014] (chưa xác minh).

Lịch sử cho thấy đây không phải tranh luận mới. BSD thêm vfork để tránh copy address space khi fork+exec; khi Mach VM thêm COW, 4.4BSD làm vfork đồng nghĩa fork; NetBSD sau đó phục hồi vfork chia sẻ address space vì hiệu năng [C-S26-018]. NetBSD ghi nhận vfork kiểu chia sẻ address space vẫn nhanh hơn fork+COW+exec: nó tiết kiệm vài giây khi build libc trên PPro 200 MHz [C-S26-009]. Các hệ BSD vì thế khác nhau về đánh đổi này chứ không hội tụ [C-S26-022].

Windows đứng ngoài mô hình fork: nó không dùng fork làm cơ chế nhân bản process; COW ở Windows là thuộc tính bảo vệ bộ nhớ PAGE_WRITECOPY trên các section view, dùng để chia sẻ trang DLL giữa các process và lazy evaluation, không gắn với fork [C-S26-020]. Về lịch sử, COW xuất hiện sớm nhất trong TENEX trên PDP-10 (1972), kế thừa từ BBN-LISP trên SDS 940 cuối thập niên 1960, rồi lan sang Unix/Mach [C-S26-017]; Linux dùng COW ngay từ bản đầu (1991) và vfork từng đồng nghĩa fork tới khoảng Linux 2.2.0-pre9 khi nó thành syscall độc lập [C-S26-019].

## Bảng so sánh hoặc ma trận

Bảng: Ba cách tạo process con theo thứ được chép, ai bị chặn và rủi ro đặc thù.

| Tiêu chí | fork+COW | vfork | posix_spawn |
|---|---|---|---|
| Page table | Nhân bản; PTE private-writable thành read-only [C-S26-002] | Không copy page table [C-S26-011] | clone(CLONE_VM\|CLONE_VFORK) [C-S26-011] |
| Dữ liệu trang | Chia sẻ tới lần ghi đầu tiên [C-S26-001] | Chia sẻ toàn bộ address space tới exec/_exit [C-S26-011] | Như vfork qua clone [C-S26-011] |
| Parent | Chạy song song với child [C-S26-004] | Bị block tới exec/_exit [C-S26-011] | Bị block trong lúc spawn [C-S26-011] |
| Kế toán bộ nhớ | Dự phòng cho bản sao COW tiềm năng [C-S26-012] | Không commit bộ nhớ tạm [C-S26-011] | Không commit bộ nhớ tạm [C-S26-011] |
| Rủi ro chính | Khóa và allocator thừa hưởng trong child đa thread [C-S26-013] | Parent treo nếu child không exec [C-S26-011] | Ít linh hoạt hơn fork+exec tùy chỉnh [C-S26-011] |

Đọc bảng theo cột: tiêu chí quyết định là hai hàng giữa. Nếu sau fork là exec ngay, cột vfork/posix_spawn thắng vì không có trang COW nào bị dựng lên [C-S26-011]; nếu child tiếp tục chạy code phức tạp trước exec thì fork+COW vẫn cần thiết nhưng phải trả giá bằng khóa thừa hưởng và các page fault sau đó [C-S26-013] [C-S26-010].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất của nhánh này là chi phí fork bám theo số trang được ánh xạ chứ không theo dữ liệu thật sự dùng [C-S26-006], nên process có address space lớn hoặc thưa vẫn trả giá đầy đủ; patch page-table COW nhắm đúng vào phần này [C-S26-023] (chưa xác minh vì hai nguồn T3). Rủi ro thứ hai là món nợ COW chỉ trả khi ghi: child ghi phần lớn address space có thể làm tổng công việc tệ hơn copy ngay [C-S26-010], và khi bộ nhớ vật lý cạn, OOM killer có thể giết process thay vì fork trả lỗi [C-S26-014] (chưa xác minh). Rủi ro thứ ba là trạng thái khóa trong child đa thread: child chỉ an toàn với các hàm async-signal-safe cho tới exec [C-S26-013], trong khi chính sách overcommit có thể làm fork thất bại sớm [C-S26-012]. Các con số hiệu năng như fork nhanh hơn 1.9 lần đến từ một bài ATC 2024 [C-S26-008], còn các con số page table là từ RFC chưa phát hành [C-S26-007] (chưa xác minh).

## Điều chỉnh nhận thức

Hiểu biết trước đây dễ sai ở ba điểm. Thứ nhất, fork nhanh không có nghĩa là fork rẻ: nó nhanh vì hoãn copy dữ liệu, nhưng vẫn nhân bản page table [C-S26-004] [C-S26-006]. Thứ hai, COW không phải đặc quyền của bộ nhớ ẩn danh: nó áp cho cả mapping file private và trang KSM [C-S26-003]. Thứ ba, nguy hiểm lớn nhất của fork trong process đa thread không nằm ở bộ nhớ mà ở khóa và allocator được thừa hưởng [C-S26-013]. Câu hỏi còn mở: COW ở mức page table có khép được khoảng cách giữa chi phí page table và chi phí dữ liệu không [C-S26-023] (chưa xác minh, hai nguồn T3)?

## Cơ chế chi tiết

Bước một hỏi trang được đánh dấu read-only ở đâu: câu trả lời là ở PTE của cả parent lẫn child cho mapping private-writable, với refcount trang tăng lên 2, trong khi nội dung trang vẫn dùng chung [C-S26-002].

Bước hai hỏi page fault xảy ra khi bên nào ghi: bên ghi trước nhận page fault, kernel cấp trang mới, copy nội dung, cập nhật PTE và xử lý TLB [C-S26-005] (chưa xác minh vì hai nguồn là T3).

Bước ba hỏi vì sao fork trong process đa thread nguy hiểm: child chỉ còn một thread nhưng thừa hưởng mutex, condition variable và allocator có thể đang bị thread đã mất giữ, nên chỉ async-signal-safe là an toàn tới khi exec [C-S26-013].
