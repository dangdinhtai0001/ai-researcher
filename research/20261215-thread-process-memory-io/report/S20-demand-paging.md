# S20 — Demand paging và page fault

## Mục tiêu học

- Mô tả được luồng xử lý một **Page fault** từ trap phần cứng đến khi kernel đọc dữ liệu từ đĩa.
- Phân biệt được minor fault và major fault theo công việc I/O phải làm và theo bộ đếm đo được.
- Đánh giá được đánh đổi giữa demand paging và các cơ chế nạp trước.

## Tiền đề

- S19 — Paging, bảng trang và TLB: Phân tích được lợi ích của bảng trang nhiều cấp và vai trò của TLB trong chuyển địa chỉ.

## Trực giác

Hãy hình dung bộ nhớ như một tủ lạnh nhỏ và đĩa như siêu thị lớn. Demand paging là thói quen chỉ đi chợ khi cần nguyên liệu: mỗi lần mở tủ không thấy món mình muốn, bạn phải chạy ra siêu thị, đó chính là fault. Có hai loại lần thiếu: món đã nằm sẵn ở bàn bếp phụ (page cache) thì chỉ cần bê vào tủ, nhanh; món chưa có thì phải đi chợ thật, chậm gấp nhiều lần. Nếu khách đến quá đông mà tủ vẫn nhỏ, bạn sẽ dành cả ngày chạy đi chợ thay vì nấu ăn: đó là thrashing. Nạp trước là mua sẵn nguyên liệu dự đoán sẽ dùng, lợi khi đoán đúng và lãng phí khi đoán sai.

## Cơ chế chi tiết

Demand paging là chính sách nạp trang: OS chỉ đưa trang vào bộ nhớ khi trang được truy cập; PTE có present bit cho biết trang đã ở bộ nhớ vật lý chưa, nếu chưa thì phần cứng phát sinh page fault và chuyển điều khiển cho kernel xử lý [C-S20-001]. Điểm mấu chốt là present bit biến việc nạp thành lười: kernel không cần chuẩn bị sẵn mọi trang, nó chỉ cần một bảng trang mô tả trang nào đáng lẽ thuộc về đâu và một handler cho trường hợp trang chưa có mặt.

Page fault không đồng nghĩa với lỗi: lazy allocation, copy-on-write và swap-in đều là các fault hợp lệ và thường gặp; fault do truy cập địa chỉ không được phép hoặc địa chỉ độc hại thì kernel gửi SIGSEGV [C-S20-002]. Vì vậy handler phải phân biệt ba câu hỏi: địa chỉ có thuộc không gian địa chỉ hợp lệ không, quyền truy cập có đúng không, và trang có thể lấy từ đâu. Chỉ khi câu trả lời đầu hoặc hai là không thì SIGSEGV mới đúng.

Trên Linux, đường đi của một fault được chia thành các tầng rõ ràng: fault đi từ trap của phần cứng (do_page_fault/handle_page_fault) tới handle_mm_fault, rồi __handle_mm_fault đi bộ PGD → P4D → PUD → PMD → PTE và cấp các bảng trang còn thiếu; cuối cùng handle_pte_fault/do_fault quyết định xử lý read, copy-on-write hay shared fault, có thể phải đọc dữ liệu từ đĩa và block tiến trình trong lúc I/O trước khi chạy lại lệnh [C-S20-003]. Chú ý thứ tự: đi bộ cây bảng trang trước để biết trang thuộc mapping nào, rồi mới quyết định nạp từ đâu. Việc chạy lại lệnh sau khi lập PTE là bắt buộc vì lệnh gây fault chưa hoàn thành.

Hai loại fault khác nhau ở công việc I/O. Minor (soft) fault không cần I/O: trang đã có trong RAM (page cache hoặc frame vừa được reclaim) và kernel chỉ cần lập PTE, được đếm vào ru_minflt; major (hard) fault cần I/O đọc trang từ đĩa/swap, được đếm vào ru_majflt, chậm hơn nhiều bậc độ lớn và block tiến trình trong lúc chờ [C-S20-013] (chưa xác minh: ba nguồn T1 nhưng chưa có thực nghiệm độc lập). Sự khác biệt này quan trọng khi chẩn đoán: một chương trình có hàng triệu minor fault có thể vẫn nhanh, còn vài triệu major fault thì gần như chắc chắn đang chờ đĩa.

Luồng xử lý này không mới. Multics là ví dụ lịch sử đầy đủ của cùng cơ chế: missing page fault → page fault handler lấy block core trống từ core map, tra địa chỉ trang trên bộ nhớ phụ trong ASTE; nếu địa chỉ null thì zero-fill (lần đầu tham chiếu, segment tự lớn), ngược lại phát I/O và chờ qua traffic controller, rồi ghi địa chỉ core vào PTW, xóa missing bit và đưa core map entry sang used list [C-S20-004] (chưa xác minh: chỉ có nguồn T3 là tài liệu multicians.org). Các khái niệm core map, ASTE, PTW ngày nay tương ứng với frame allocator, page table entry và bảng trang, nhưng trình tự thì gần như y hệt.

Trường hợp phổ biến nhất của major fault là đọc file qua mmap lần đầu. Khi mmap file rồi đọc lần đầu, PTE chưa present nên xảy ra fault; nếu trang chưa có trong page cache, kernel đọc file từ đĩa vào page cache (major fault, có I/O), lập PTE rồi chạy lại lệnh; các lần đọc sau trên cùng trang trở thành minor fault hoặc hit hoàn toàn [C-S20-005] (chưa xác minh: ba nguồn T1). Ghi qua mapping file còn thêm tầng ghi lại: msync() đảm bảo các thay đổi của mapping file được ghi trở lại filesystem (MS_SYNC chờ hoàn tất, MS_ASYNC chỉ lên lịch); MAP_SHARED chia sẻ cập nhật giữa các tiến trình còn MAP_PRIVATE là copy-on-write không ghi ngược vào file [C-S20-006] (chưa xác minh: chỉ có một nguồn T1).

Demand paging tối ưu bộ nhớ nhưng mỗi lần thiếu trang là một fault cộng độ trễ I/O; prefetching nạp trước khi cần để che giấu độ trễ, nhưng chỉ nên làm khi xác suất dự đoán đúng hợp lý vì nạp thừa lãng phí băng thông và bộ nhớ [C-S20-007]. Đây là đánh đổi trung tâm của chương: nạp lười giảm bộ nhớ lãng phí nhưng tăng số lần chờ, nạp trước giảm chờ nhưng có thể tăng lãng phí. Ứng dụng có thể điều khiển đánh đổi này: readahead() nạp trước vào page cache; posix_fadvise SEQUENTIAL tăng gấp đôi cửa sổ readahead, RANDOM tắt hẳn, WILLNEED nạp không đồng bộ, DONTNEED giải phóng cache; MADV_WILLNEED tương tự cho vùng mapping [C-S20-008] (chưa xác minh: chỉ có một nguồn T1).

Các cờ của mmap cho thấy đánh đổi ở mức API: MAP_POPULATE nạp trước bảng trang cho mapping (với file mapping còn kích hoạt read-ahead), còn MAP_NONBLOCK đi kèm MAP_POPULATE chỉ dựng PTE cho trang đã có trong RAM [C-S20-015] (chưa xác minh: chỉ có một nguồn T1). Ở tầng kernel, fault-around và readahead giảm số fault bằng cách nạp trước nhiều trang quanh vị trí lỗi: có lợi khi truy cập tuần tự nhưng có hại khi truy cập ngẫu nhiên (lãng phí băng thông, đẩy dữ liệu hữu ích ra khỏi cache); kernel phải đoán access pattern, còn ứng dụng chỉ có thể gợi ý qua posix_fadvise/madvise [C-S20-014] (chưa xác minh: chỉ có một nguồn T1).

Khi nạp lười gặp bộ nhớ không đủ, hệ thống rơi vào thrashing. Thrashing xảy ra khi working set của các tiến trình vượt bộ nhớ vật lý khả dụng: hệ thống liên tục paging, đĩa bận, throughput sụp dù CPU không tiến triển; OSTEP mô tả admission control (không chạy hết mọi tiến trình) như cách xử lý cổ điển, còn một số phiên bản Linux dùng OOM killer khi quá tải bộ nhớ [C-S20-009] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Dấu hiệu đo được: ru_majflt của getrusage() và trường majflt trong /proc/pid/stat tăng nhanh (major fault storm); mincore() cho biết trang nào còn resident; madvise() với MADV_PAGEOUT hoặc MADV_COLD có thể chủ động giải phóng/hạ nhiệt trang thay vì để kernel thrash [C-S20-010] (chưa xác minh: bốn nguồn T1 nhưng chưa có đo đạc độc lập).

Lịch sử giải thích vì sao demand paging thắng. OSTEP ghi nhận trước demand paging, lập trình viên phải tự dùng memory overlays để chuyển code/data vào bộ nhớ khi cần; áp lực của multiprogramming và mong muốn chạy nhiều không gian địa chỉ lớn hơn RAM đã thúc đẩy swap space và demand paging [C-S20-011] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Bài báo Multics (1972) đặt bối cảnh rộng hơn: demand paging đã có trên Atlas, segmentation trên B5000, và cả hai kết hợp trên Honeywell 645 và IBM 360/67; Multics chia segment thành page 1.024 word và chuyển từng page vào core as demand dictates để giảm phân mảnh và cho phép segment lớn hơn bộ nhớ chính [C-S20-012] (chưa xác minh: một nguồn T3 và một nguồn T1).

## Ví dụ

Xét chương trình mmap một file 1 MB rồi cộng toàn bộ nội dung. Trước khi đọc, mỗi trang 4 KB có PTE chưa present. Lần chạm trang đầu tiên:

```
B1: load [base]        -> present = 0  -> trap page fault
B2: kernel: __handle_mm_fault đi bộ PGD..PTE, cấp PTE nếu thiếu
B3: do_fault (read): trang chưa có trong page cache
    -> đọc file từ đĩa vào page cache          (major fault)
B4: lập PTE present, re-execute lệnh load
B5: các phần tử còn lại cùng trang -> hit, không fault
B6: sang trang kế tiếp -> lặp lại; nếu trang đã trong cache
    -> chỉ lập PTE                              (minor fault)
```

Trace này cho thấy cùng một vòng lặp mà lần đầu mỗi trang là major fault, các lần sau trong cùng trang là hit, còn nếu file được đọc lại lần hai thì mọi fault trở thành minor [C-S20-005] (chưa xác minh: ba nguồn T1). Hai bộ đếm tương ứng: ru_majflt tăng ở B3, ru_minflt tăng ở B6 [C-S20-013] (chưa xác minh: ba nguồn T1). Đọc trace theo chiều ngược lại cũng hữu ích: nếu B3 không xảy ra, nghĩa là trang đã nằm trong page cache từ trước, và toàn bộ chuỗi chỉ còn là minor fault.

Một ví dụ chẩn đoán: nếu một dịch vụ đột nhiên chậm mà CPU thấp, so sánh ru_minflt với ru_majflt. Minor fault cao nhưng major thấp thường chỉ là copy-on-write hoặc page cache tốt; major fault tăng mạnh kèm đĩa bận là dấu hiệu working set vượt RAM và có nguy cơ thrashing [C-S20-010] (chưa xác minh: bốn nguồn T1). Khi đó tăng bộ nhớ hoặc giảm số tiến trình chạy đồng thời hữu ích hơn tối ưu vòng lặp [C-S20-009] (chưa xác minh: hai nguồn T1). Điều đáng chú ý là hai bộ đếm này có sẵn gần như miễn phí trong mọi tiến trình Linux, nên không có lý do gì để chẩn đoán paging bằng cảm giác thay vì bằng số.

## Sai lầm thường gặp

- Coi mọi page fault là bất thường: lazy allocation, copy-on-write và swap-in đều là fault hợp lệ [C-S20-002].
- Đo hiệu năng chỉ bằng CPU time mà bỏ qua major fault: phần lớn thời gian có thể nằm ở chờ I/O chứ không ở tính toán [C-S20-013] (chưa xác minh: ba nguồn T1).
- Bật nạp trước tràn lan cho truy cập ngẫu nhiên: nạp thừa lãng phí băng thông và đẩy dữ liệu hữu ích ra khỏi cache [C-S20-014] (chưa xác minh: chỉ có một nguồn T1).
- Tin rằng swap-in luôn là minor fault: nếu trang phải đọc lại từ swap thì đó là major fault [C-S20-013] (chưa xác minh: ba nguồn T1).
- Dùng MAP_POPULATE cho mapping rất lớn hiếm khi dùng: nạp trước toàn bộ làm tăng chi phí khởi tạo và bộ nhớ [C-S20-015] (chưa xác minh: chỉ có một nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Present bit trong PTE nói điều gì và điều gì xảy ra khi nó bằng 0? (Đáp án: trang chưa ở bộ nhớ vật lý; phần cứng phát page fault chuyển kernel xử lý.)
2. Vận dụng: Một chương trình đọc tuần tự file 100 MB qua mmap lần đầu chậm hơn nhiều so với lần thứ hai. Giải thích bằng loại fault. (Đáp án: lần đầu phần lớn là major fault vì phải đọc từ đĩa; lần hai trang còn trong page cache nên chỉ là minor fault hoặc hit.)
3. Nhớ lại: Kể thứ tự các bước chính trong đường xử lý fault của Linux. (Đáp án: trap phần cứng → handle_mm_fault → đi bộ PGD..PTE cấp bảng thiếu → handle_pte_fault/do_fault quyết định read/COW/shared → đọc đĩa nếu cần → lập PTE → chạy lại lệnh.)
4. Vận dụng: Hệ thống có ru_majflt tăng liên tục, CPU thấp, đĩa busy 100%. Chẩn đoán và hai hành động khả dĩ. (Đáp án: thrashing do working set vượt RAM; giảm số tiến trình chạy hoặc thêm bộ nhớ, có thể chủ động MADV_COLD/PAGEOUT cho trang ít dùng.)

## Đọc thêm

- OSTEP, Beyond Physical Memory (Mechanisms): https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf
- OSTEP, Beyond Physical Memory (Policies): https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf
- man-pages, getrusage(2): https://man7.org/linux/man-pages/man2/getrusage.2.html
- Linux kernel docs, Page Cache: https://docs.kernel.org/mm/page_cache.html
