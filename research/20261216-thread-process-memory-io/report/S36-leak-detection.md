# S36 — Phát hiện rò rỉ bộ nhớ và file descriptor

<!-- drp-meta: profile=report kind=deep_dive -->

S35 khép lại ở câu hỏi làm sao để quyền sở hữu tài nguyên được trả đúng trên cả đường lỗi lẫn đường thành công. Nhưng một process chạy nhiều ngày có thể vẫn lớn dần dù code đã dùng RAII (xem chương S35) và refcount đúng, và lúc đó câu hỏi đổi chiều: làm sao chứng minh đó là rò rỉ thật, chứ không phải allocator giữ lại hay cache phình ra? Nhánh này đi từ định nghĩa của rò rỉ bộ nhớ và rò rỉ file descriptor, qua việc đọc chỉ số bộ nhớ cho đúng, đến những công cụ trả lời những câu hỏi khác nhau, và kết ở quy trình loại suy: xu hướng dài hạn, stack trace cấp phát, rồi mới kết luận.

## Câu hỏi của nhánh

Làm sao phân biệt rò rỉ thật với phình bộ nhớ do allocator giữ lại, và với rò rỉ file descriptor thì nên quan sát ở đâu thay vì đoán theo số fd hiện tại?

## Phân tích chi tiết

### Rò rỉ là khối còn sống nhưng đã mất đường tới, không phải khối còn được trỏ tới

**Memory leak** nghĩa là khối đã cấp phát vẫn còn nhưng không còn con trỏ nào trỏ tới, nên chương trình không thể free() hay delete nó [C-S36-001]. Memcheck phân biệt hai mức: khối không còn đường tới là `definitely lost`, còn khối chỉ được trỏ từ khối đã mất là `indirectly lost` [C-S36-001]. Tiêu chí ở đây không phải số byte đang chiếm mà là còn khả năng tiếp cận hay không: cùng một lượng bộ nhớ, khối còn con trỏ hợp lệ chưa phải rò rỉ.

**File descriptor leak** là trường hợp tương tự ở bảng fd: giữ fd đang mở (từ open, socket, pipe, dup…) mà không gọi close() [C-S36-002]. fd chỉ là chỉ mục trong bảng fd của process, và close() giải phóng chỉ mục đó cùng tài nguyên của open file description khi không còn tham chiếu nào [C-S36-002]. Vì chỉ mục là tài nguyên cấp process, giữ nó vĩnh viễn nghĩa là các lần open, socket hay accept sau dần hết chỗ, nên rò rỉ fd thường hiện ra thành lỗi `EMFILE` ở một chỗ rất xa nguồn gốc.

Công cụ đầu tiên để quan sát fd không phải profiler mà là /proc: mỗi file đang mở có một mục trong /proc/pid/fd, tên theo số fd, là symlink tới file thật; pipe và socket hiện là `type:[inode]`, còn fd không có inode hiện là `anon_inode:file-type` [C-S36-003]. Nhờ đó ta liệt kê được chính xác cái gì đang mở, thay vì suy từ một con số tổng.

### Vì sao RSS tăng chưa đủ để kết luận rò rỉ

RSS của process là tổng RssAnon + RssFile + RssShmem, và nó được cập nhật bất đồng bộ nên có thể không chính xác tại thời điểm đọc [C-S36-005]. Ngay cả khi đọc đúng, RSS tăng không đồng nghĩa rò rỉ: file mapping, shmem và THP (xem chương S27) đều làm RSS tăng [C-S36-005]. Valgrind cũng mặc định không báo các khối `still reachable` như rò rỉ [C-S36-005], nên cả chỉ số lẫn công cụ đều có thể cho cảm giác không có gì mà không chứng minh điều đó.

Phần lớn nhiễu đến từ allocator (xem chương S23): glibc malloc lấy bộ nhớ từ heap bằng sbrk hoặc mmap cho khối lớn hơn MMAP_THRESHOLD (mặc định 128 kB), và tạo thêm arena cho thread khi phát hiện tranh chấp mutex [C-S36-004]. Vì thế bộ nhớ đã free() có thể nằm lại trong arena thay vì trả về hệ điều hành [C-S36-004], khiến RSS cao trong khi số khối đang sống của chương trình thấp. Đây chính là lý do phải phân biệt phình do allocator với rò rỉ: một bên là bộ nhớ còn đường tới, bên kia là bộ nhớ đã mất đường tới.

Cách phân biệt đáng tin là theo dõi xu hướng dài hạn kèm stack trace cấp phát, như UMDH so sánh hai log heap hay heaptrack ghi mọi allocation kèm stack trace, thay vì chỉ nhìn RSS [C-S36-006]. heaptrack còn tách `leaked allocations` (khối cấp phát mà không giải phóng) khỏi `temporary allocations` (cấp phát rồi giải phóng ngay) [C-S36-007]; chi tiết này chưa xác minh vì mới có một nguồn T3 là trang chủ heaptrack. Nếu tách được hai loại, một process đầy allocation tạm thời sẽ không bị kết oan là rò rỉ.

### Mỗi công cụ trả lời một câu hỏi khác nhau

Memcheck theo dõi từng bit hợp lệ trên một CPU tổng hợp nên chi phí phân tích cao, đổi lại nó phân loại leak chi tiết; ASan chèn kiểm tra lúc biên dịch với slowdown điển hình khoảng 2x; LSan gần như không thêm overhead cho đến pha kiểm tra cuối [C-S36-012]. Ba mức chi phí đó ứng với ba mức câu hỏi: cần phân loại `definitely`/`indirectly`/`possibly` thì dùng Memcheck, cần chạy toàn bộ test suite nhanh thì dựa vào ASan/LSan, và cần hiểu chuyện gì xảy ra trong một tiến trình đang sống thì phải dùng công cụ khác.

Chọn công cụ còn theo thời điểm: sanitizer và Valgrind hợp cho kiểm thử lúc exit, còn eBPF memleak (xem chương S39) và heaptrack hợp cho theo dõi tiến trình dài hạn đang chạy, đổi lại sampling (memleak `-s`) có thể bỏ sót allocation [C-S36-013]. Khuyến nghị này chưa xác minh vì dựa trên hai nguồn T3 (bcc và heaptrack); nó hợp lý nhưng nên xem là kinh nghiệm thực hành. Điểm chung là không công cụ nào nhìn thấy mọi thứ: công cụ chạy lúc exit chỉ thấy trạng thái cuối, còn công cụ sampling chỉ thấy theo xác suất.

Cuối cùng, output của mọi công cụ đều cần cơ chế loại trừ: kmemleak thừa nhận có false positive/negative và cung cấp `kmemleak_not_leak`/`ignore`, còn LSan có suppression cho third-party hoặc vị trí đã biết [C-S36-017]. Suppression là con dao hai lưỡi: che quá tay thì rò rỉ thật biến mất khỏi báo cáo mà người đọc không còn cách nào biết.

### Đọc một báo cáo rò rỉ: con số nằm ở đâu

Memcheck in LEAK SUMMARY với bốn dòng: `definitely lost: 48 bytes in 3 blocks`, `indirectly lost: 32 bytes in 2 blocks`, `possibly lost: 96 bytes in 6 blocks`, `still reachable: 64 bytes in 4 blocks` [C-S36-008]. Điều này cho thấy bốn con số trả lời bốn câu hỏi khác nhau: chắc chắn mất, mất theo khối khác, có thể mất, và còn tới được. Nếu chỉ cộng các dòng `lost` thì `still reachable` bị bỏ qua, còn nếu coi `possibly lost` là chắc chắn thì lại báo động quá mức.

UMDH trả lời câu hỏi khác bằng cách so sánh hai log heap và in ra `+ 5320 ( f110 - 9df0) 3a allocs BackTrace00B53`, trong đó 0x5320 = 21 280 byte tăng thêm đến từ stack DisplayMyGraphics, còn 0x14 = 20 allocations × 0x428 = 1064 byte [C-S36-009]. Điều này cho thấy giá trị nằm ở ba lớp thông tin cùng lúc: delta byte, delta số allocation và stack trace nguồn. Nếu chỉ có delta byte thì 21 KB là con số vô nghĩa, còn nếu có stack trace mà không có delta giữa hai thời điểm thì không phân biệt được cấp phát một lần với rò rỉ tăng dần.

Công cụ runtime cho một bức tranh tương tự: bcc memleak trên process `allocs` in stack `main+0x6d` với 80 byte trong 5 allocations, rồi 160 byte trong 10 allocations sau một giây, tức 16 byte mỗi lần [C-S36-010]. Ví dụ này chưa xác minh vì chỉ có một nguồn T3 là tệp ví dụ của bcc. Cách đọc vẫn đáng học: stack cố định cộng số byte tăng đơn điệu theo thời gian là chữ ký của rò rỉ tiến triển; nếu là allocation tạm thời thì số byte phải dao động lên xuống thay vì tăng đều.

LSan ngắn gọn hơn nhưng cùng logic: nó báo `Direct leak of 7 byte(s) in 1 object(s)` với stack `__interceptor_malloc` → `main` [C-S36-011]. Điều này cho thấy LSan trả lời trực tiếp khối này mất đường tới từ đâu, đúng một nơi cấp phát, không phân loại nặng như Memcheck, nên phù hợp làm chốt chặn trong CI hơn là công cụ điều tra.

### Descriptor rò rỉ: đối chiếu /proc/pid/fd thay vì đếm số fd

Với fd, không được suy đoán rò rỉ từ số fd hiện tại: close() cho phép fd được tái sử dụng ngay nên một fd number lặp lại có thể là fd hoàn toàn mới; phải đối chiếu /proc/pid/fd và thời điểm mở/đóng, và fstat(1) là công cụ liệt kê file đang mở theo process [C-S36-015]. Điều này cho thấy số fd là phép đo trạng thái, không phải lịch sử: một process với 1000 fd đang mở có thể hoàn toàn khỏe, trong khi rò rỉ 1 fd mỗi giây chỉ lộ ra sau vài giờ. Nếu đổi cách nhìn sang theo dõi fd nào mở lúc nào và đóng lúc nào thì cả hai trường hợp đều phân biệt được.

Có một bẫy ngược đời khi đóng fd: trên Linux, khi close() trả EINTR thì fd đã được giải phóng, nên retry close() là sai vì có thể đóng fd mà thread khác vừa tái sử dụng [C-S36-016]. Nói cách khác, thói quen lỗi thì thử lại ở đây biến một thao tác đúng thành lỗi nghiêm trọng hơn: đóng nhầm tài nguyên của người khác. Đây là lý do kiểm tra fd phải đi kèm hiểu ngữ nghĩa syscall, không chỉ đếm.

### Ba hệ điều hành, ba giao diện quan sát

Ba hệ quan sát tài nguyên theo ba cách: Linux xem fd qua /proc/pid/fd và dùng Valgrind, sanitizer hay eBPF cho heap; Windows dùng UMDH so sánh log heap và Application Verifier (Handles, Leak) cho handle; BSD dùng fstat(1) liệt kê file đang mở theo process [C-S36-021]. Điều này cho thấy cùng một câu hỏi có rò rỉ hay không nhưng bằng chứng gốc khác nhau hoàn toàn giữa các hệ, nên kỹ năng chuyển được là quy trình loại suy chứ không phải lệnh cụ thể.

Khác biệt nằm ở mô hình tài nguyên: trên Linux fd là chỉ mục bảng fd của process, xem được bằng đọc symlink; trên Windows handle trỏ tới object kernel và Application Verifier kiểm tra handle không hợp lệ lẫn rò rỉ tài nguyên khi DLL bị unload [C-S36-022]. Vì thế rò rỉ fd trên Linux và rò rỉ handle trên Windows là hai hiện tượng tương tự nhưng cách chứng minh khác nhau: đọc symlink và đối chiếu thời điểm so với kiểm tra handle qua verifier.

### Công cụ đã tiến hóa, nhưng độ chính xác vẫn là vấn đề mở

Ý tưởng phân tích leak theo reachability không mới: kmemleak dùng cách tương tự tracing garbage collector và giống Valgrind memcheck `--leak-check` khi phát hiện leak kernel [C-S36-018]. Ở phía fd, fstat xuất hiện từ 4.3BSD-Tahoe (1990), còn /proc/pid/fd là giao diện được man-pages 6.20 mô tả [C-S36-019]. Cả hai trục quan sát, heap bằng reachability và fd bằng liệt kê, đều ổn định về ý tưởng từ lâu; thứ thay đổi là công cụ và chi phí.

Công cụ thay đổi theo thời gian: ASan fully functional từ LLVM 3.1 và LSan được tích hợp vào ASan; eBPF memleak ghép cặp cấp phát/giải phóng ở runtime; heaptrack ghi mọi allocation kèm stack trace [C-S36-020]. Như vậy cùng một mục tiêu được phục vụ ở ba thời điểm khác nhau: lúc biên dịch với ASan, lúc chạy với eBPF, và lúc phân tích sau với heaptrack.

Phần mở nằm ở độ chính xác: kmemleak thừa nhận có false positive/negative và giảm hiệu năng cấp phát; LSan được thiết kế cho kiểm thử, runtime không dành cho binary production vì lý do an ninh [C-S36-023]. Với eBPF memleak, phán đoán leak vẫn sai trong môi trường phức tạp khi free xảy ra trong hard/soft irq nên phải có workaround `--wa-missing-free`, và mặc định nó lọc allocation trẻ hơn 500 ms để giảm false positive [C-S36-024]; chi tiết này chưa xác minh vì chỉ có một nguồn T3 (bcc). Đây là lý do kết luận rò rỉ nên là kết luận có mức tin cậy, dựa trên bằng chứng từ nhiều công cụ độc lập thay vì một dòng log.

## Bảng so sánh hoặc ma trận

Bảng: Năm công cụ quan sát rò rỉ theo cùng bộ tiêu chí.

| Tiêu chí | Memcheck | ASan/LSan | heaptrack | eBPF memleak | UMDH |
|---|---|---|---|---|---|
| Chạy khi nào | Lúc exit [C-S36-012] | Lúc exit [C-S36-012] | Tiến trình đang chạy [C-S36-006] | Runtime [C-S36-020] | So sánh hai log heap [C-S36-006] |
| Chi phí | Cao, CPU tổng hợp [C-S36-012] | Khoảng 2x [C-S36-012] | Ghi mọi allocation [C-S36-006] | Ghép cặp alloc/free [C-S36-020] | Hai snapshot [C-S36-009] |
| Đầu ra chính | Phân loại lost [C-S36-001] | Direct leak + stack [C-S36-011] | Stack trace mọi allocation [C-S36-006] | Ghép cặp alloc/free [C-S36-020] | Delta byte + stack [C-S36-009] |
| Câu hỏi hợp nhất | Có mất đường tới? | Test suite có sạch? | Rò rỉ tiến triển ở đâu? | Đang rò rỉ lúc chạy? | Tăng từ đâu? |

Tiêu chí quyết định là thời điểm cần câu trả lời: kiểm thử lúc exit cần công cụ phân loại chi tiết [C-S36-012], điều tra sự cố đang chạy cần công cụ ghi stack trace theo thời gian [C-S36-006] [C-S36-020], còn so sánh hai thời điểm trên Windows cần UMDH [C-S36-009]. Không công cụ nào thay được công cụ khác vì mỗi cái trả lời một câu hỏi khác nhau.

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất khi điều tra rò rỉ là kết luận chỉ vì RSS tăng: RSS gồm cả file-backed và shmem, cập nhật bất đồng bộ, và allocator có thể giữ khối đã free trong arena, nên phải xác nhận bằng stack trace cấp phát chưa được giải phóng [C-S36-014]. Rủi ro thứ hai là đuổi theo fd number: fd được tái sử dụng ngay sau close() nên số fd lặp lại không chứng minh điều gì, phải đối chiếu /proc/pid/fd và thời điểm mở/đóng [C-S36-015]. Rủi ro thứ ba là suppression che mất rò rỉ thật: cả kmemleak lẫn LSan đều khuyến khích loại trừ vị trí đã biết [C-S36-017], và một danh sách suppression quá rộng sẽ khiến báo cáo sạch vô nghĩa. Cuối cùng, độ chính xác của công cụ có giới hạn đã thừa nhận, vì kmemleak có false positive/negative còn LSan không dành cho production [C-S36-023], nên một kết luận chỉ dựa trên một công cụ là giả định chưa kiểm chứng. Các con số trong ví dụ là dữ liệu minh họa từ tài liệu công cụ [C-S36-008] [C-S36-009], không phải số đo trên hệ của người đọc.

## Điều chỉnh nhận thức

Trước nhánh này, phản xạ dễ mắc là đồng nhất bộ nhớ tăng với rò rỉ, và nhiều fd với rò rỉ fd. Bằng chứng buộc sửa cả hai: RSS tăng có thể do file mapping, shmem, THP hay arena [C-S36-005], và fd number không mang thông tin lịch sử vì được tái sử dụng [C-S36-015]. Nhận thức thứ hai cần sửa là coi công cụ như phán quan: mỗi công cụ chỉ trả lời được một câu hỏi và đều cần suppression [C-S36-017], với độ chính xác có giới hạn [C-S36-023]. Câu hỏi vẫn mở: nếu LSan không dành cho production và eBPF memleak còn false positive, làm sao chứng minh rò rỉ trên hệ đang phục vụ mà không dừng nó? Đó cũng là lý do case study S40 phải ghép rò rỉ với chỉ số tải, không chỉ nhìn bộ nhớ.

## Cơ chế chi tiết

Bước một hỏi Valgrind và heaptrack chỉ ra điều gì khác nhau. Valgrind Memcheck chạy trên CPU tổng hợp, theo dõi từng bit hợp lệ và phân loại leak chi tiết nên chỉ ra được khối nào đã mất đường tới [C-S36-012] [C-S36-001]; heaptrack ghi mọi allocation kèm stack trace nên chỉ ra được cấp phát nào còn sống và từ đâu [C-S36-006]. Khác biệt cốt lõi: một bên là phân loại trạng thái cuối, một bên là lịch sử cấp phát theo thời gian.

Bước hai hỏi descriptor rò rỉ được quan sát qua đâu. Descriptor rò rỉ được quan sát qua /proc/pid/fd, nơi mỗi file đang mở là một symlink tên theo số fd, kết hợp đối chiếu thời điểm mở/đóng vì số fd được tái sử dụng [C-S36-003] [C-S36-015]; fstat(1) đưa cùng thông tin trên BSD [C-S36-015] [C-S36-021].

Bước ba hỏi làm sao loại trừ cache và fragmentation trước khi kết luận rò rỉ. Loại trừ cache và fragmentation bằng cách so sánh xu hướng dài hạn kèm stack trace thay vì tin RSS tức thời: RSS gồm file-backed và shmem [C-S36-005], allocator có thể giữ khối đã free trong arena [C-S36-004], nên chỉ khi stack trace cấp phát vẫn tăng mà không có lần giải phóng tương ứng mới là rò rỉ [C-S36-006] [C-S36-014].
