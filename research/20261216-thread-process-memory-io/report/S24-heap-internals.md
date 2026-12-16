# S24 — Heap internals: metadata, tcache, jemalloc

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước kết thúc ở câu hỏi vì sao `free()` không trả bộ nhớ về hệ điều hành ngay; câu trả lời ngắn là allocator giữ khối lại trong danh sách trống của riêng nó. Chương này mở nắp chiếc hộp đó: mỗi khối `malloc` trả về là vùng dữ liệu kèm metadata do allocator ghi vào, và cách metadata được tổ chức quyết định cả dung lượng thực lẫn bề mặt tấn công của heap. Ta lần lượt đọc header chunk của glibc, tcache và mô hình extent–slab–size class của jemalloc.

## Câu hỏi của nhánh

Vì sao cùng một request cấp phát lại tốn nhiều bộ nhớ hơn kích thước yêu cầu, và metadata của heap mở ra những đường khai thác nào?

## Cơ chế chi tiết

### Mỗi khối cấp phát mang metadata gì?

Đơn vị cấp phát của glibc malloc là chunk (khối). Trên x86-64, chunk đang dùng mang header gồm `mchunk_prev_size` và `mchunk_size`, tổng 16 byte; các trường `fd`, `bk`, `fd_nextsize`, `bk_nextsize` chỉ có nghĩa khi chunk đã free, lúc đó chúng được ghép vào vùng dữ liệu để nối danh sách [C-S24-001] (chưa xác minh: mô tả này chỉ dựa trên nguồn T3). Vì kích thước chunk luôn căn theo `MALLOC_ALIGNMENT` (16 byte trên x86-64), ba bit thấp của `mchunk_size` không bao giờ cần cho số đo và được tái dụng thành cờ `PREV_INUSE`, `IS_MMAPPED`, `NON_MAIN_ARENA` [C-S24-002] (chưa xác minh: chỉ có nguồn T3). Metadata vì thế núp ngay cạnh dữ liệu, nên mọi thao tác ghi quá biên đều có thể chạm vào nó.

Hệ quả không dừng ở 16 byte header. Với chunk thường, glibc cho người dùng mượn 8 byte `prev_size` của chunk kế, nên usable size là chunksize trừ 8 chứ không phải trừ 16; khi bật memory tagging với granule lớn hơn 8 byte thì không mượn được [C-S24-006] (chưa xác minh: chỉ có nguồn T3). Nói cách khác, dung lượng thực mà một request nhận được phụ thuộc cấu hình build và tính năng phần cứng, chứ không chỉ phụ thuộc tham số truyền vào `malloc`.

Bên trên từng chunk là arena, đơn vị tổ chức lớn hơn. glibc chia heap thành các arena: main arena dùng vùng heap truyền thống, thread arena là các vùng `mmap` nối với nhau bằng `heap_info`, mỗi arena có mutex riêng và arena mới được tạo khi phát hiện tranh chấp khóa [C-S24-003]. Cơ chế này trả lời trước câu hỏi của phần tcache: nếu khóa arena là điểm nghẽn, thì cache riêng từng luồng là bước tiến tự nhiên.

Các con số cụ thể trên x86-64: `MIN_CHUNK_SIZE` 32 byte, fastbin phục vụ chunk 32–160 byte với `M_MXFAST` mặc định 128 byte (theo request), 62 small bin cho dải 32 đến dưới 1024 byte [C-S24-013]. Những ngưỡng này giải thích vì sao phần lớn request nhỏ được đáp từ bin gần nhất thay vì phải hợp nhất khối.

### Tcache làm gì cho fast path?

Nếu mỗi lần `free` đều phải chen vào bin có khóa của arena, chương trình đa luồng sẽ nghẽn ở mutex. **tcache** né khóa đó bằng cache theo từng luồng: một mảng bin riêng (64 bin nhỏ mặc định, mỗi bin tối đa 7 chunk) dạng danh sách liên kết đơn LIFO, và cấp phát từ tcache được ưu tiên trước fastbin, unsorted bin, small bin lẫn large bin [C-S24-004] (chưa xác minh: chỉ có nguồn T3).

Cái giá của tốc độ là bộ nhớ bị giữ lại. Cache theo luồng không trả object đã free ra khỏi luồng, và tài liệu jemalloc nói rõ tcache làm tăng memory use cùng fragmentation vì object còn nằm trong cache [C-S24-007]. Bin được ưu tiên trước mọi bin khác nghĩa là khối đã free khó được hợp nhất hay trả về arena hơn [C-S24-019]. Do đó tcache là tối ưu cho độ trễ, không phải cho footprint.

Quy mô cache cũng tăng theo thời gian. tcache được thêm vào glibc 2.26 và nằm trên fast path từ đó [C-S24-034] (chưa xác minh: chỉ có nguồn T3); trong glibc 2.42, tcache gồm 64 bin nhỏ (tới khoảng 1 KiB) cộng 12 bin lớn theo thang logarit (tới chunk 4 MiB), mỗi bin mặc định 7 chunk [C-S24-014] [C-S24-039] (cả hai chưa xác minh: chỉ dựa trên nguồn T3). Nếu tcache đã phình tới 4 MiB thì nó không còn là chi tiết vi mô; nó là một phần đáng kể của memory use, đặc biệt với chương trình nhiều luồng.

### Jemalloc phân vùng theo arena và size class ra sao?

**jemalloc** giải bài toán tranh chấp theo cách khác: nó chia bộ nhớ thành các extent căn trang; object nhỏ được quản lý theo slab (bitmap các region) nằm trong một extent, object lớn có extent riêng, và mỗi arena có bin theo size class [C-S24-005]. Vì slab là đơn vị cố định cho từng cỡ object, việc tái dùng không cần hợp nhất khối như glibc, nhưng lại sinh ra phân mảnh nội bộ.

Size class của jemalloc được chọn theo thang gấp đôi có bốn mức: bốn class cho mỗi lần gấp đôi, nên internal fragmentation bị giới hạn khoảng 20% (trừ các class nhỏ nhất); small class nhỏ hơn 4 trang còn large class bắt đầu từ 4 trang [C-S24-011]. Trên hệ 64-bit, page 4 KiB, quantum 16 byte, dãy bắt đầu 8, 16, 32, 48, 64, 80, 96, 112, 128 rồi 160, 192, 224, 256, 320… [C-S24-015]. Dãy này giải thích vì sao request 100 byte rơi vào class 112: allocator chọn class nhỏ nhất đủ chứa, và phần dư là cái giá của slab cố định.

Arena không miễn phí: nhiều arena giảm tranh chấp mutex nhưng tăng phân mảnh tổng thể, và đặt `M_ARENA_MAX` cao hơn cũng làm tăng memory usage [C-S24-020]. Cân bằng giữa số arena, tcache và phân mảnh vẫn là đánh đổi được thảo luận, điều chỉnh bằng `M_ARENA_MAX`, `M_TOP_PAD`, `M_TRIM_THRESHOLD` [C-S24-047]. jemalloc hướng tới máy nhiều CPU, là allocator mặc định của FreeBSD libc, và được Jason Evans mô tả tại BSDCan 2006 [C-S24-036].

## Phân tích chi tiết

Mô hình phía trên cho thấy ba nguồn ảnh hưởng: kích thước metadata và ngưỡng cấu hình, cơ chế cache giữ khối, và bề mặt bảo mật của metadata inline. Ba khía cạnh dưới đây đi vào từng nguồn.

### Vì sao request nhỏ vẫn kéo theo RSS lớn?

Khối lớn không nằm trong heap chính. glibc cấp phát block lớn (mặc định từ 128 KiB) bằng `mmap` để có thể trả độc lập về kernel, nhưng phải căn trang và tốn chi phí zeroing; ngưỡng mmap có thể tăng động tới giới hạn cấu hình [C-S24-010]. Ngưỡng 128 KiB thay vì mmap mọi allocation là đánh đổi có chủ đích: mmap cho giải phóng độc lập nhưng lãng phí vì căn trang và zeroing [C-S24-023].

Với khối nhỏ, các tham số quyết định lượng bộ nhớ bị giữ ở đỉnh heap. `M_TOP_PAD` và `M_TRIM_THRESHOLD` đánh đổi giữa số syscall `sbrk` và lượng bộ nhớ không dùng giữ ở đỉnh heap; cả hai mặc định 128 KiB [C-S24-021]. Fastbin thì tăng tốc tái dùng khối cùng cỡ nhưng có thể tăng phân mảnh và footprint; đặt `M_MXFAST` bằng 0 tắt fastbin [C-S24-022]. Điều này cho thấy request nhỏ không đồng nghĩa chi phí nhỏ: mỗi request còn kéo theo header, căn lề, cache và ngưỡng giữ heap.

Một hệ quả thực hành là phân biệt kích thước request với kích thước usable: `malloc_usable_size` chỉ dùng để introspection, không phải realloc tại chỗ, và kích thước usable có thể lớn hơn request tùy implementation [C-S24-032]. Đo footprint đúng vẫn là RSS/PSS của chương trình (xem chương S22), không phải usable size của từng allocation.

### Vì sao metadata inline biến heap thành mục tiêu?

Metadata của allocator nằm xen trong hoặc ngay trước vùng người dùng của chunk, nên một lỗi ghi quá biên có thể sửa con trỏ và trường kích thước; đây là lý do heap là mục tiêu khai thác chính [C-S24-008] (chưa xác minh: chỉ có nguồn T3). Từ glibc 2.32, safe-linking mã hóa con trỏ next của fastbin/tcache bằng XOR với (địa chỉ ô lưu trữ dịch phải 12 bit) và kiểm tra căn lề khi lấy chunk, dựa vào ASLR; lộ địa chỉ heap là đủ để giải mã [C-S24-009]. Safe-linking được commit tháng 3/2020 bởi Eyal Itkin (Checkpoint) và có trong glibc 2.32, thêm kiểm tra căn lề khi lấy chunk khỏi tcache và fastbin [C-S24-035].

Hiệu quả của nó mang tính xác suất: khi safe-linking bật và không có heap leak, tấn công trên máy 64-bit thất bại 15/16 lần vì phải đoán đúng bit căn lề, trên máy 32-bit là 7/8 lần [C-S24-016]. Tuy nhiên safe-linking không xóa kỹ thuật gốc. Tcache poisoning ghi đè con trỏ next/fd của chunk đã free trong tcache để `malloc` trả về con trỏ tùy ý; kỹ thuật rất mạnh trên glibc 2.26 đến 2.31, từ 2.32 cần heap leak để vượt safe-linking [C-S24-026] (chưa xác minh: chỉ có nguồn T3). Double free trong tcache được phát hiện qua trường `key` từ glibc 2.29; trước đó tcache dup (2.26–2.28) khai thác trực tiếp danh sách free [C-S24-027] (chưa xác minh: chỉ có nguồn T3). Nền tảng của mọi kỹ thuật này là một lỗi chương trình: double free và use-after-free là undefined behavior theo chuẩn C và là rủi ro bảo mật, allocator có thể abort khi phát hiện [C-S24-025].

Các hệ khác phản ứng theo hai hướng. OpenBSD đặt canary ở cuối allocation (kiểm tra khi free), guard page (xem chương S28), freecheck phát hiện double free và write-after-free, junking và nhiều mức randomization [C-S24-018]; các option này có chi phí nhưng bật được toàn bộ khi audit bảo mật [C-S24-024]. Triết lý rõ ràng: OpenBSD ưu tiên phòng thủ trong khi glibc giữ metadata inline và bù bằng kiểm tra toàn vẹn tăng dần như `key` chống double free và safe-linking [C-S24-042]. Hướng phần cứng là memory tagging: MTE của Arm gắn tag cho allocation và pointer, CPU so khớp ở mỗi load/store nên phát hiện use-after-free và buffer overflow, nhưng granule 16 byte khiến nó không thấy tràn nhỏ trong cùng granule [C-S24-012]. MTE vẫn là bảo vệ xác suất: tuning BUFFER_OVERFLOW giảm khả năng phát hiện use-after-free, còn tuning UAF đạt khoảng 93% [C-S24-044], và chi phí hiệu năng giữa SYNC với ASYNC/ASYMM vẫn là vấn đề triển khai mở [C-S24-045].

### Vì sao lỗi heap thường lộ ra ở chỗ khác?

Crash trong allocator gần như luôn liên quan tới heap corruption (ghi tràn chunk hoặc free cùng con trỏ hai lần) nên cần công cụ debug thay vì chỉ nhìn vào allocator [C-S24-031]. Điều này giải thích vì sao stack trace tại `free()` thường là nạn nhân chứ không phải thủ phạm: metadata bị sửa từ trước, allocator chỉ là nơi phát hiện.

API cũng tạo bẫy riêng. Nên dùng `calloc` hoặc `reallocarray` thay vì nhân kích thước trong `malloc` vì tràn số nguyên có thể trả về vùng nhỏ hơn yêu cầu và gây ghi tràn heap [C-S24-028]. `realloc(p, 0)` trong glibc không nhất quán với tổ hợp `free` + `malloc`; workaround là `realloc(p, size?size:1)` [C-S24-029]. Ngay cả công cụ gỡ lỗi cũng có lỗi: `M_PERTURB` khởi tạo từ `p+sizeof(size_t)` thay vì đúng `p` khi free [C-S24-030]. Vì vậy khi debug nên đối chiếu nhiều công cụ.

### Vì sao mỗi hệ chọn một mô hình heap khác nhau?

Bốn mô hình có thể đặt cạnh nhau: glibc/Linux dùng arena tạo thêm khi tranh chấp, jemalloc/FreeBSD dùng nhiều arena cùng size class và slab, Windows dùng LFH theo bucket cỡ định trước, còn OpenBSD dùng allocator bảo mật với canary, guard page và randomization [C-S24-040]. Ở Windows, LFH là policy áp lên heap hiện có chứ không phải heap riêng; nó bật bằng `HeapSetInformation`, không tắt được sau khi bật và không dùng được cho heap `HEAP_NO_SERIALIZE` hoặc heap kích thước cố định [C-S24-041].

Lịch sử giải thích sự khác biệt. dlmalloc của Doug Lea (từ 1987) dùng boundary tag để coalesce và binning logarit với 128 bin, best-fit có coalescing, từng là malloc mặc định trong một số bản Linux [C-S24-033]. OpenBSD chuyển malloc sang mmap từ 3.8 (Thierry Deval), rồi Otto Moerbeek viết lại với nhiều randomization hơn ở 4.4 [C-S24-037]. FreeBSD dùng jemalloc trong libc với nhiều arena để giảm contention, còn OpenBSD dùng allocator riêng thiên về bảo mật [C-S24-043]. Mỗi hệ tối ưu cho mục tiêu khác nhau (đa nhân, tương thích, phòng thủ), và mục tiêu đó quyết định metadata được đặt ở đâu.

## Bảng so sánh hoặc ma trận

Bảng: Bốn mô hình heap theo đơn vị tổ chức, metadata, tái dùng và bảo vệ.

| Tiêu chí | glibc (Linux) | jemalloc (FreeBSD) | Windows LFH | OpenBSD malloc |
|---|---|---|---|---|
| Đơn vị tổ chức | chunk trong arena | extent, slab, size class | bucket cỡ định trước | allocation có canary và guard page |
| Metadata | header inline cạnh dữ liệu | metadata của extent/slab | metadata của bucket | canary cuối allocation |
| Tăng tốc tái dùng | tcache theo luồng | nhiều arena, size class | LFH bucket | ít cache, ưu tiên kiểm tra |
| Bảo vệ tiêu biểu | safe-linking, trường key | arena giảm contention | policy của heap | freecheck, junking, randomization |
| Nguồn | [C-S24-040] | [C-S24-040] | [C-S24-038] | [C-S24-037] |

Bảng cho thấy tiêu chí quyết định không phải tốc độ mà là mục tiêu thiết kế: glibc ưu tiên tương thích và đa luồng, jemalloc ưu tiên khả năng mở rộng, Windows ưu tiên policy trong heap sẵn có, còn OpenBSD ưu tiên phát hiện lỗi [C-S24-040] [C-S24-042] [C-S24-043]. Vì vậy đọc allocator phải đọc cả mục tiêu của nó, không chỉ cấu trúc dữ liệu.

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất khi vận hành là phình bộ nhớ âm thầm: tcache giữ object đã free và làm tăng memory use cùng fragmentation [C-S24-007] [C-S24-019], nhiều arena giảm contention nhưng tăng phân mảnh tổng thể [C-S24-020], và các tham số điều chỉnh tradeoff đó vẫn đang được thảo luận [C-S24-047]. Về bảo mật, khai thác heap vẫn là mặt trận mở: how2heap duy trì kỹ thuật cho nhiều phiên bản glibc (tới 2.43) và bài tổng quan năm 2022 còn liệt kê kỹ thuật chưa bị vá ở 2.34 [C-S24-046] (chưa xác minh: chỉ dựa trên nguồn T3). Safe-linking phụ thuộc ASLR và một heap leak là đủ để vượt [C-S24-009] [C-S24-016], trong khi MTE chỉ là bảo vệ xác suất với chi phí hiệu năng chưa chốt [C-S24-044] [C-S24-045]. Cuối cùng, một phần mô tả đến từ nguồn T3 (blog kỹ thuật): đúng với nguồn nhưng chưa đối chiếu độc lập, nên cần đo lại trước khi tối ưu theo.

## Điều chỉnh nhận thức

Hai hiểu nhầm phải sửa. Thứ nhất, `free()` không có nghĩa là bộ nhớ trở về hệ điều hành hay thậm chí về arena: nó thường chỉ quay lại tcache của luồng [C-S24-007], nên niềm tin giải phóng xong thì RSS giảm là sai trừ khi khối đủ lớn để đi qua mmap [C-S24-010]. Thứ hai, allocator không phải chi tiết hiệu năng đơn thuần: glibc giữ metadata inline và bù bằng kiểm tra toàn vẹn [C-S24-042], còn toàn bộ lịch sử safe-linking, `key`, canary của OpenBSD là lịch sử của một ranh giới bảo mật [C-S24-009] [C-S24-018]. Câu hỏi còn mở: memory tagging phần cứng [C-S24-044] có đủ phổ quát để thay dần kiểm tra phần mềm?
