# S23 — Allocator: malloc/free, arena, slab, fragmentation

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước cho thấy RSS cao có thể chỉ phản ánh bộ nhớ mà allocator đã giữ lại thay vì dữ liệu còn sống [C-S23-018]. Chương này mở lớp trung gian đó ra: cách malloc/free quản lý các khối trống, vì sao bộ nhớ còn trống mà cấp phát vẫn thất bại vì **fragmentation**, và vì sao arena cùng slab được thêm vào để giảm tranh chấp giữa các thread. Mục tiêu không phải nhớ tên từng bin của glibc mà là hiểu **allocator** như một hệ đánh đổi đo được: giữ bộ nhớ để tái dùng nhanh, đổi size class để giảm phân mảnh ngoại vi, và đổi bộ nhớ để tăng khả năng mở rộng.

## Câu hỏi của nhánh

Allocator đổi lấy điều gì khi giữ lại vùng nhớ đã free, và cái giá đó biểu hiện thành fragmentation và tranh chấp như thế nào?

## Phân tích chi tiết

### Free list quản lý khối trống thế nào, và vì sao free() thường chỉ trả chunk về danh sách?

Hợp đồng của allocator rất hẹp: malloc(size) cấp một vùng size byte chưa khởi tạo và trả con trỏ canh lề phù hợp, còn free(p) chỉ hợp lệ khi p do chính allocator trả về; double free hay con trỏ lạ là hành vi không xác định [C-S23-001]. Từ góc nhìn này, mỗi khối đã cấp là một hợp đồng sở hữu, và allocator phải theo dõi mọi khối để biết vùng nào còn sống.

Khi free() được gọi, allocator thường không trả vùng nhớ cho hệ điều hành ngay mà đưa chunk vào free list rồi gộp với chunk kề nếu có thể; glibc chỉ trim heap khi vùng trống liền ở đỉnh heap vượt M_TRIM_THRESHOLD, mặc định 128 KiB, và đặt ngưỡng -1 sẽ tắt hoàn toàn việc trim [C-S23-006]. Lý do là kinh tế: giữ lại vùng đã cấp cho chính process thì lần malloc sau chỉ là thao tác trong user space, trong khi trả rồi xin lại phải trả giá bằng syscall và page fault.

Điều này cho thấy free() là một quyết định chính sách chứ không phải mệnh lệnh trả bộ nhớ. Ngoại lệ quen thuộc là khối lớn: với khối từ MMAP_THRESHOLD trở lên, glibc cấp riêng bằng mmap ẩn danh nên free() trả ngay cho hệ thống, đổi lại phải chịu canh trang, zeroing và không tái dùng được free list [C-S23-007]. Các ngưỡng mặc định của glibc là 128 KiB cho mmap, trim và top-pad, với ngưỡng mmap điều chỉnh động tới 512 KiB trên 32-bit hoặc 4 MiB nhân sizeof(long) trên 64-bit, và ngưỡng trim động bằng hai lần ngưỡng mmap [C-S23-010].

Các allocator khác theo cùng logic nhưng bằng cơ chế khác: jemalloc giữ trang dirty/muzzy và purge theo decay, mặc định 10 giây, hoặc purge thủ công qua arena.<i>.decay, arena.<i>.purge hay background thread [C-S23-008]; khi phù hợp free() có thể munmap, còn không thì vùng nhớ nằm lại trong free list của allocator để tái sử dụng [C-S23-009]. Vì vậy câu trả lời ngắn cho câu hỏi trung tâm là: free() không trả bộ nhớ vì trả ngay đắt hơn giữ lại, và các núm M_TOP_PAD cùng M_TRIM_THRESHOLD chính là nơi điều chỉnh sự đánh đổi giữa RSS cao và chi phí syscall [C-S23-018].

### Fragmentation ngoại vi khác nội bộ ra sao, và vì sao tổng bộ nhớ trống còn đủ mà cấp phát vẫn thất bại?

Fragmentation là trạng thái bộ nhớ trống bị chia thành nhiều khối nhỏ, không liền nhau, khiến cấp phát thất bại dù tổng bộ nhớ trống còn đủ, vì không khối đơn lẻ nào đủ lớn [C-S23-004]. Định nghĩa này đã bao hàm điều quan trọng nhất: kẻ thù là kích thước khối lớn nhất còn liền, không phải tổng dung lượng.

Hai dạng cần phân biệt. Internal fragmentation là phần dư bên trong mỗi khối đã cấp do làm tròn lên size class, còn external fragmentation là khoảng trống nằm giữa các khối còn sống [C-S23-005]. Phân loại theo size class giảm external fragmentation và tăng tốc tra cứu, nhưng chính vì mọi yêu cầu bị làm tròn lên khối nhỏ nhất đủ chứa mà internal fragmentation sinh ra; jemalloc chấp nhận khoảng 20% nhờ bốn lớp mỗi lần gấp đôi [C-S23-017].

Sự đánh đổi này hiện rõ ở các triển khai thương mại. LFH của Windows không phục vụ các cấp phát lớn hơn khoảng 16 KB, dù LFH có được bật hay không [C-S23-013]. Fastbins của glibc giữ các khối đã free cùng kích thước mà không gộp khối kề, nên tái cấp phát rất nhanh nhưng có thể làm tăng fragmentation và footprint [C-S23-026]. Dùng mmap cho khối lớn tránh được việc chunk lớn bị kẹt giữa các chunk nhỏ, nhưng lại lãng phí do canh trang, tốn zeroing và vùng đã giải phóng không vào free list [C-S23-019]. Nói cách khác, không lựa chọn nào xóa fragmentation; mỗi lựa chọn chỉ chuyển nó sang dạng khác.

Đây vẫn là bài toán mở chứ không phải chi tiết triển khai. Mesh dùng thuật toán ngẫu nhiên hóa kết hợp thao tác virtual memory để chứng minh giảm fragmentation và phá Robson bound với xác suất cao, giảm 16% bộ nhớ Firefox và 39% Redis [C-S23-037]. Ở quy mô đa nhân, blowup bộ nhớ và false sharing vẫn là vấn đề thiết kế: Hoard nhắm giải quyết đồng thời tranh chấp heap, false sharing và blowup, trong khi jemalloc chấp nhận tăng fragmentation để giảm tranh chấp qua nhiều arena [C-S23-038].

### Arena và slab giảm tranh chấp đa nhân thế nào, và cái giá bộ nhớ là gì?

Arena là vùng cấp phát lớn mà nhiều thread dùng chung, gồm một hay nhiều heap và các danh sách chunk trống, mỗi arena có mutex riêng; glibc tạo thêm arena khi phát hiện tranh chấp mutex [C-S23-002]. Ý tưởng rất trực tiếp: thay vì mọi thread xếp hàng trên một khóa, mỗi thread hoặc nhóm thread làm việc trên arena riêng. Số arena của glibc bị chặn ở 8 lần số CPU trên 64-bit, nên máy 4 core có thể có tới 32 arena, và MALLOC_ARENA_MAX cho phép hạ giới hạn này [C-S23-011].

Cái giá đi kèm cũng trực tiếp không kém: nhiều arena hơn giảm tranh chấp khóa giữa các thread nhưng tăng tổng bộ nhớ, và mỗi arena có overhead cố định cùng làm tăng fragmentation tổng thể [C-S23-015]. jemalloc mặc định dùng 4 lần số CPU arena, tcache tối đa 32 KiB mỗi thread, và oversize_threshold 8 MiB để tách khối lớn khỏi arena nhỏ [C-S23-012]. Năm 2017, DJ Delorie thêm tcache vào glibc để tránh khóa arena cho cấp phát nhỏ (chưa xác minh: chỉ một nguồn T3, mô tả lịch sử chưa được nguồn thứ hai xác nhận) [C-S23-033].

Với kernel, đơn vị quản lý là slab: các object cùng kích thước được cấp từ một kmem_cache đã tạo bằng kmem_cache_create, và slab allocator cũng là hạ tầng bên dưới kmalloc [C-S23-003]. Object cache giữ lại object đã khởi tạo giữa các lần dùng nên rất nhanh và tiết kiệm chi phí dựng lại, nhưng cache chiếm bộ nhớ và gây lãng phí nội bộ vì object được quản lý theo từng cache kích thước cố định [C-S23-016]. Thiết kế này do Jeff Bonwick mô tả cho kernel SunOS 5.4 năm 1994, kèm coloring để cải thiện dùng cache và cân bằng bus, cùng khả năng thống kê và debug [C-S23-029].

Các hệ điều hành chọn điểm cân bằng khác nhau. Linux/glibc dùng main arena gắn với heap sbrk, arena phụ cấp bằng mmap, khối lớn đi mmap, ngưỡng điều chỉnh động và tối đa 8 lần số CPU arena [C-S23-034]. Windows có default heap cùng private heap qua HeapCreate, các khối không di chuyển và heap không compact nên dễ fragment, còn LFH là policy giảm fragment chứ không phải heap riêng [C-S23-035]. FreeBSD tích hợp jemalloc trong libc với nhiều arena, tcache theo thread và purge theo decay, trong khi OpenBSD dùng allocator tập trung vào bảo mật với mmap, canary, guard, junk, free-unmap và leak report [C-S23-036]. Nhìn vào lịch sử, OpenBSD 3.8 chuyển malloc sang mmap để ngẫu nhiên hóa địa chỉ trang và 4.4 viết lại để tăng randomization và bảo vệ heap [C-S23-028]; glibc malloc có nguồn gốc ptmalloc, dẫn xuất từ dlmalloc của Doug Lea, và duy trì nhiều arena để các thread cấp phát song song [C-S23-030].

### Bẫy nào biến một lỗi cấp phát nhỏ thành hỏng heap khó lần?

Vì allocator quản lý metadata ngay cạnh dữ liệu người dùng, một lỗi nhỏ có thể phá cấu trúc mà mọi lần malloc sau đó đều đi qua. Double free, free con trỏ không do allocator trả về, hoặc dùng sau free đều là hành vi không xác định; glibc mặc định M_CHECK_ACTION là 3, tức in lỗi, stack trace, memory map rồi abort, còn OpenBSD coi double free là rủi ro bảo mật [C-S23-020]. Hầu hết crash trong allocator là do heap corruption, điển hình là ghi tràn khỏi chunk đã cấp hoặc free hai lần; OpenBSD bổ sung canary, guard page, junking và free-unmap để phát hiện sớm các lỗi này [C-S23-021].

Một số bẫy khác không gây crash ngay mà gây rò rỉ hoặc chết âm thầm. Khi realloc thất bại, khối cũ vẫn còn nguyên, nên gán thẳng p = realloc(p, n) sẽ mất con trỏ cũ và gây leak [C-S23-022]. Trên Linux, malloc trả non-NULL không bảo đảm bộ nhớ thật sự sẵn có: overcommit lạc quan có thể khiến OOM killer giết process khi hết bộ nhớ [C-S23-025]. Trong môi trường đa thread, thread chỉ nên gọi hàm heap trên heap mặc định của process hoặc private heap do chính nó tạo và quản lý [C-S23-023], và vì allocator đóng gói các cấp phát sát nhau, hai thread trên hai CPU có thể nhận object cùng một cache line, gây false sharing và chậm hàng trăm lần [C-S23-024].

## Bảng so sánh hoặc ma trận

Bảng: Bốn họ allocator theo đơn vị quản lý, cách chống tranh chấp, chính sách trả bộ nhớ và điểm yếu chính.

| Tiêu chí | glibc malloc (ptmalloc) | jemalloc | Windows heap + LFH | Kernel slab |
|---|---|---|---|---|
| Đơn vị quản lý | arena và chunk [C-S23-002] | arena và size class [C-S23-012] | heap và LFH bucket [C-S23-035] | kmem_cache và slab [C-S23-003] |
| Chống tranh chấp | nhiều arena, tối đa 8×CPU [C-S23-011] | 4×CPU arena, tcache 32 KiB/thread [C-S23-012] | private heap, LFH cho khối tới khoảng 16 KB [C-S23-013] | object cache theo kích thước [C-S23-016] |
| Trả bộ nhớ | trim khi đỉnh heap vượt 128 KiB [C-S23-006] | purge theo decay 10 giây [C-S23-008] | heap không compact [C-S23-035] | giữ object để tái dùng [C-S23-016] |
| Điểm yếu chính | fragmentation tổng khi nhiều arena [C-S23-015] | internal fragmentation khoảng 20% [C-S23-005] | khối không di chuyển nên dễ fragment [C-S23-035] | lãng phí nội bộ theo cache [C-S23-016] |

Tiêu chí quyết định khi chọn allocator thường là mức tranh chấp đa thread và mức RSS chấp nhận được chứ không phải tốc độ đơn thread; bảng cho thấy mỗi họ đều đổi bộ nhớ lấy khả năng mở rộng theo một cách riêng, đúng như kết luận rằng mỗi giải pháp hiện đại đều đánh đổi bộ nhớ lấy scalability [C-S23-040].

## Điểm nghẽn & rủi ro

Tranh chấp heap đa thread vẫn là nút cổ chai: các giải pháp hiện đại dùng arena, tcache per-thread và heap riêng, nhưng mỗi cái đều đổi bộ nhớ lấy khả năng mở rộng [C-S23-040]. Việc trả bộ nhớ về OS là đánh đổi mở trong thực tế: decay/purge, madvise/MADV_FREE và malloc_trim theo trang có chi phí cùng độ trễ khác nhau [C-S23-039]. Rủi ro lớn nhất khi đọc số đo là nhầm fragmentation hay cache của allocator với rò rỉ thật, hoặc ngược lại, bỏ qua blowup bộ nhớ và false sharing khi số CPU tăng [C-S23-038]. Một trace threadtest trên Solaris công bố mặc định 4,60 s, libmtmalloc 6,23 s, libumem 5,47 s và Hoard 3.2 là 1,99 s (chưa xác minh: chỉ một nguồn T3, máy và workload không tái lập được) [C-S23-014]. Các con số chưa kiểm chứng như vậy chỉ nên dùng để minh họa hướng, không để chọn allocator.

## Điều chỉnh nhận thức

Hiểu biết ban đầu thường là free() trả bộ nhớ cho OS; bằng chứng ở trên cho thấy mặc định của glibc là giữ lại và chỉ trim trên ngưỡng, còn jemalloc purge theo decay [C-S23-006] [C-S23-008]. Điều thứ hai phải sửa là cách nhìn fragmentation như một hiện tượng mơ hồ: nó đo được bằng chênh lệch giữa tổng trống và khối liền lớn nhất, và mỗi lựa chọn size class hay arena chỉ dịch chuyển nó [C-S23-004] [C-S23-015]. Câu hỏi còn mở: liệu một allocator có thể vừa trả bộ nhớ sớm vừa giữ độ trễ thấp cho workload nhiều thread, hay đó vẫn là đánh đổi không thể tránh [C-S23-039]?

## Cơ chế chi tiết

### Free list quản lý khối trống thế nào?
Mỗi lần free, chunk được chèn vào free list và gộp với chunk kề; heap chỉ được trim khi vùng trống ở đỉnh vượt M_TRIM_THRESHOLD 128 KiB, còn khối lớn đi mmap thì trả ngay khi free [C-S23-006] [C-S23-007]. Đây là lý do free() không đồng nghĩa với trả bộ nhớ: allocator ưu tiên tái dùng nhanh trong user space [C-S23-018].

### Fragmentation ngoại vi khác nội bộ ra sao?
External fragmentation là khoảng trống giữa các khối còn sống, còn internal fragmentation là phần dư bên trong khối đã cấp do làm tròn size class [C-S23-005]. Cả hai đều khiến cấp phát thất bại dù tổng trống đủ, vì cái quyết định là khối liền lớn nhất [C-S23-004].

### Arena và slab giảm tranh chấp đa nhân thế nào?
Arena tách khóa theo nhóm thread, còn slab tái dùng object cùng kích thước qua kmem_cache [C-S23-002] [C-S23-003]. Cái giá là bộ nhớ: thêm arena giảm tranh chấp nhưng tăng tổng bộ nhớ và fragmentation, nên phải chọn theo mức tải thật [C-S23-015].
