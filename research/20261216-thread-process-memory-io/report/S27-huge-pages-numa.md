# S27 — Huge pages, THP và chính sách NUMA

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S20 đã chỉ ra chi phí dịch địa chỉ chỉ chịu đựng được nhờ **TLB**, và chương S22 cho thấy bộ nhớ thực sự của một process phải đo bằng PSS chứ không phải RSS. Nhánh này nối hai ý đó: nếu TLB là tài nguyên khan hiếm thì **huge page** là cách tăng sức chứa của nó, còn nếu mỗi trang lớn là một cam kết bộ nhớ vật lý thì chính sách cấp phát và **NUMA** quyết định cam kết ấy nằm ở node nào [C-S27-001] [C-S27-003]. Câu hỏi xuyên suốt: khi nào trang lớn tăng tốc và khi nào nó phản tác dụng?

## Câu hỏi của nhánh

Vì sao cùng một cơ chế trang lớn vừa là tối ưu lớn nhất cho workload truy cập dày đặc vừa là nguồn tail latency cho workload thưa, và chính sách NUMA thay đổi phương trình đó ở điểm nào?

## Cơ chế chi tiết

Huge page giảm áp lực TLB bao nhiêu? Một huge page 2 MiB chỉ chiếm một TLB entry thay vì 512 entry của trang 4 KiB, nên cùng số entry phủ được vùng ảo lớn gấp 512 lần, giảm số lần đi bộ page table khi miss và giảm page fault vì một fault cấp 2 MiB thay cho 512 fault [C-S27-001] [C-S27-004]. Điều này cho thấy lợi ích lớn nhất đến khi working set vượt coverage TLB và truy cập dày đặc, cục bộ [C-S27-004].

Khi nào THP gây khựng do compaction? Khi không còn vùng vật lý liên tục đủ lớn, kernel phải reclaim và compaction để gom 2 MiB, gây stall cho thread đang fault và có thể thất bại rồi fallback về trang nhỏ [C-S27-005]. Phân mảnh làm điều đó thường xuyên hơn: sau 1-2 giờ chạy, tỉ lệ cấp mTHP thất bại vượt 90%, còn khi dành riêng 15% bộ nhớ vật lý thì tỉ lệ thành công giữ trên 50% [C-S27-010].

NUMA policy ảnh hưởng độ trễ truy cập bộ nhớ ra sao? Mỗi policy là bộ (mode, flags, nodemask) quyết định node nào cấp phát, với ba scope chồng nhau trên nền system default: task/process, VMA và shared object [C-S27-003]. MPOL_BIND ép locality chặt nên dễ thiếu bộ nhớ trên node chỉ định, MPOL_INTERLEAVE tối ưu bandwidth thay vì latency, MPOL_PREFERRED cân bằng nhờ fallback gần [C-S27-014].

## Phân tích chi tiết

### Một TLB entry phủ 512 lần bộ nhớ, nhưng lợi ích chỉ thật khi working set vượt tầm TLB

Định nghĩa gọn: huge page là trang bộ nhớ lớn hơn trang cơ sở 4 KiB trên x86, kernel hỗ trợ nhiều kích thước như 2 MiB và 1 GiB, quản lý pool qua hugetlbfs hoặc `nr_hugepages`, và mỗi huge page chỉ chiếm một TLB entry thay vì 512 entry cho cùng 2 MiB [C-S27-001]. Điểm mấu chốt là toàn bộ 2 MiB đi qua phép dịch như một đơn vị, nên số entry cần giữ trong TLB giảm từ hàng chục nghìn xuống vài trăm.

Ví dụ TLB làm điều đó cụ thể. Một bài LWN dẫn máy desktop với 32 entry DTLB: 32 trang 4 KiB chỉ phủ 128 KiB, còn 32 trang 2 MiB phủ 64 MiB, tức cùng một working set thì huge page có thể biến hàng trăm TLB entry thành một [C-S27-008]. Điều này cho thấy con số 512 lần của một entry còn nhân lên theo toàn bộ TLB; nếu máy có 64 entry thì coverage trang cơ sở vẫn chỉ 256 KiB, nhỏ hơn nhiều một working set thực tế, nên lợi ích huge page chủ yếu đến khi working set vượt tầm TLB và truy cập dày đặc, có tính cục bộ [C-S27-004].

### Trang lớn phản tác dụng khi cấp phát phải trả bằng compaction, phân mảnh và khó thu hồi

Mặt trái của trang lớn là cấp phát cần vùng vật lý liên tục. Khi không có vùng đó, kernel phải reclaim và compaction, gây stall; nó có thể thất bại rồi fallback về trang nhỏ, và trang lớn khó thu hồi vì phải split khi swap hoặc khi `munmap`/`mprotect` một phần, đồng thời lãng phí bộ nhớ trong nếu chỉ dùng một phần trang [C-S27-005]. Chi phí trả ngay trên thread đang fault, còn lợi ích chỉ hiện ra nếu vùng nhớ được truy cập đủ dày.

Phân mảnh làm trực giác đó thành số đo. Sau khoảng 1-2 giờ chạy, tỉ lệ cấp mTHP thất bại vượt 90%; khi dành riêng 15% bộ nhớ vật lý cho mTHP trong thử nghiệm TAO với order-4 64KB, tỉ lệ thành công giữ trên 50% [C-S27-010]. Cấp phát muộn vì thế là cược vào tài nguyên đã bị chia nhỏ. Chi phí compaction đo được qua counter `compact_stall`/`compact_fail`, và phân tích ATC'20 chỉ ra latency spike cùng memory bloat là root cause khác biệt giữa các policy superpage [C-S27-029].

Cách giảm chi phí phụ thuộc thời điểm cấp phát. Cấp lúc boot bằng `hugepages=N` hoặc `hugepagesz=` là phương pháp đáng tin nhất, và huge page đã cấp không bị swap out dưới áp lực bộ nhớ [C-S27-018]. Với THP, khugepaged quét nền nên chi phí CPU có trần nhưng lợi ích đến chậm, còn MADV_COLLAPSE từ 6.1 cho ứng dụng collapse đồng bộ ngay và tính chi phí cho chính process gọi [C-S27-007].

### THP tự động hóa việc cấp trang lớn, còn mTHP san sẻ cái giá latency

Transparent Huge Page là cơ chế tự động dùng huge page cho anonymous memory và tmpfs/shmem mà không cần sửa ứng dụng; bộ khái niệm con gồm khugepaged, defrag/compaction, huge zero page, mTHP, các điều khiển `enabled`/`defrag` trong sysfs, `madvise(MADV_HUGEPAGE|MADV_COLLAPSE)` và `prctl(PR_SET_THP_DISABLE)` [C-S27-002]. Tự động hóa là điểm mạnh nhưng cũng khiến THP khó đoán vì quyết định nằm trong kernel.

mTHP là nỗ lực chia nhỏ cái giá đó. mTHP cấp các khối lớn hơn trang cơ sở nhưng nhỏ hơn PMD-size, ví dụ 16K, 32K, 64K, vẫn map bằng PTE; so với THP 2 MiB, số page fault giảm ít hơn nhưng latency spike nhỏ hơn vì mỗi fault phải zero ít bộ nhớ hơn, và TLB compression của một số kiến trúc có thể bù lại phần coverage [C-S27-006]. Đo trên server Ampere Altra 80 nhân với kernel 6.9-rc: Memcached tăng khoảng 20% thao tác/giây và giảm 10-30% latency, kernel build tăng 5% ở cấu hình mTHP 64KB trên base 4KB nhờ giảm page fault [C-S27-009]. Điều này cho thấy mTHP thắng ở workload hưởng lợi từ fault ít mà không chịu nổi cú sốc 2 MiB; nếu đổi sang workload có working set nhỏ, phần coverage TLB mất đi có thể làm mTHP chậm hơn hẳn PMD-size.

### `always`, `madvise` hay `never`: lựa chọn phụ thuộc mức hiểu workload

Ba chế độ THP là ba mức độ tin tưởng khác nhau. `always` tiện nhưng dễ phình RSS: man page `madvise` nêu ví dụ mapping 2 MiB chỉ touch 1 byte vẫn chiếm 2 MiB bộ nhớ wired; `madvise` giới hạn ở vùng ứng dụng chủ động bật; `never` kết hợp MADV_COLLAPSE cho app tự quyết định thời điểm collapse [C-S27-013]. Lựa chọn vì thế phụ thuộc mức hiểu biết workload của ứng dụng.

Bẫy phổ biến là bật `always` toàn hệ thống cho workload thưa hoặc ngẫu nhiên: RSS phình và tail latency tăng do compaction/reclaim; tài liệu kernel khuyến nghị hệ nhúng chỉ bật trong vùng MADV_HUGEPAGE, và các nhà phát triển MM ghi nhận THP thường bị tắt lại vì lý do này [C-S27-015]. Đây cũng là vấn đề mở: mặc định THP vẫn gây tranh luận, kernel đang thử cơ chế thích nghi như defrag defer, shrink trang underused và underutilized shrinker thay vì always/never cứng [C-S27-027]. Với mTHP, câu hỏi còn sâu hơn: nên trong suốt hoàn toàn hay cần hint kích thước? Yang Shi đề xuất luôn thử size lớn nhất rồi fallback ngay về base page mà không cần knob, còn Gunthorpe và Hildenbrand phản đối vì app-aware qua hugetlbfs mới giữ được hiệu năng và tránh lãng phí; hiện mặc định chỉ PMD-size là inherit, các size khác never [C-S27-028].

Hai giới hạn thực tế khép lại phần này. Về quan sát: AnonHugePages trong `/proc/meminfo` và smaps chỉ đếm THP PMD-size vì lý do lịch sử, không phản ánh mTHP, mà đọc smaps thường xuyên lại tốn kém, nên cần đối chiếu counter trong `/proc/vmstat` và stats theo size trong sysfs [C-S27-019]. Về phạm vi: THP hiện chỉ cho anonymous memory và tmpfs/shmem, file-backed THP cần `CONFIG_READ_ONLY_THP_FOR_FS` và chỉ cho mapping read-only/executable [C-S27-030]. Giao diện điều khiển cũng đã mở rộng sang per-size sysfs cho mTHP, `huge=` cho tmpfs/shmem, `prctl(PR_SET_THP_DISABLE)` và các mode defrag always/defer/defer+madvise/madvise/never [C-S27-023].

### Chính sách NUMA quyết định trang nằm ở node nào, và policy không hồi tố

Lịch sử giải thích vì sao bộ điều khiển NUMA phức tạp. Linux hỗ trợ nền tảng NUMA từ 2.4, memory policy hiện đại thêm vào 2.6 khoảng 5/2004, syscall mempolicy từ 2.6.7, policy cho huge page từ 2.6.16, rồi MPOL_LOCAL từ 3.8, MPOL_PREFERRED_MANY từ 5.15 và MPOL_WEIGHTED_INTERLEAVE từ 6.9 [C-S27-020]. Mỗi mode ra đời để vá một khoảng trống của mode trước.

Đánh đổi giữa các mode rõ hơn khi đặt cạnh nhau. MPOL_BIND cho locality chặt nhất nhưng dễ thiếu bộ nhớ trên node chỉ định; MPOL_INTERLEAVE tối ưu bandwidth thay vì latency, cần vùng từ 1 MB trở lên và truy cập đồng đều; MPOL_PREFERRED/PREFERRED_MANY cân bằng nhờ fallback gần [C-S27-014]. Đo hiệu quả không cần suy đoán: `/sys/devices/system/node/node*/numastat` có numa_hit, numa_miss, numa_foreign, local_node/other_node, interleave_hit theo đơn vị trang, và hugepage có counter riêng [C-S27-011]. Nếu numa_foreign tăng cao trên một node thì policy đang xin chỗ này nhưng bộ nhớ thực lấy từ node khác, tức policy không đạt mục tiêu locality.

Hai bẫy hay gặp nhất đều nằm ở tính không hồi tố. Thứ nhất, tưởng `mbind()` sẽ di chuyển trang đã cấp phát: mặc định nó chỉ ảnh hưởng cấp phát mới; phải dùng MPOL_MF_MOVE (hoặc MPOL_MF_MOVE_ALL với CAP_SYS_NICE), và MPOL_MF_STRICT để phát hiện trang cũ không theo policy, khi đó lời gọi trả EIO [C-S27-016]. Thứ hai, NUMA policy không được ghi nhớ khi trang bị swap out: khi nạp lại, trang dùng policy hiện hành của thread hoặc memory range tại thời điểm cấp phát [C-S27-017]. Policy vì thế là quy tắc cho tương lai, và cân bằng tự động vẫn đang tiến hóa: MPOL_F_NUMA_BALANCING cho phép bật balancing với MPOL_BIND, nhưng man page `mbind` ghi từ 5.15 còn `set_mempolicy` ghi từ 5.12, cho thấy tài liệu chưa nhất quán [C-S27-031].

### Linux, Windows và FreeBSD: ba triết lý cấp trang lớn

Trước THP, huge page chỉ dùng được qua hugetlbfs: admin reserve lúc boot và ứng dụng map tường minh qua hugetlbfs hoặc MAP_HUGETLB; THP ra đời để tự động hóa việc đó [C-S27-022]. Mốc ngoặt là Linux 2.6.38 đầu 2011, khi Andrea Arcangeli merge huge page 2 MiB tự động cho anonymous memory kèm khugepaged; MADV_HUGEPAGE/MADV_NOHUGEPAGE có từ đó, về sau mở rộng cho shmem/file-backed từ 5.4 theo man page, rồi MADV_COLLAPSE từ 6.1 và mTHP ở kernel hiện đại [C-S27-021].

Ba hệ điều hành đặt cược khác nhau. Linux có THP tự động cộng hugetlb tường minh, điều khiển qua sysfs per-size, madvise và prctl, nhưng cấp phát huge page có thể thất bại và fallback trong suốt [C-S27-024]. Windows coi large page là đặc quyền: cần `SeLockMemoryPrivilege`, reserve và commit một lần bằng `VirtualAlloc` với MEM_LARGE_PAGES, kích thước là bội số của `GetLargePageMinimum`; bộ nhớ luôn resident, không pageable, không thuộc working set và không chịu job limit, nên vì cần vùng vật lý liên tục Microsoft khuyến nghị cấp một lần lúc khởi động [C-S27-025]. FreeBSD dùng reservation-based allocator trong PMAP: VM reserve vùng vật lý liên tục 2 MiB và promote khi đủ trang thành phần; arm64 thêm medium superpage 64 KiB nhờ Contiguous bit, 16 PTE liên tiếp vật lý cùng quyền chỉ cần một TLB entry, và hướng nghiên cứu hiện tại là mở rộng reservation cho nhiều kích thước tùy ý [C-S27-026]. Điều này cho thấy Linux đổi tính minh bạch lấy khả năng thất bại âm thầm, Windows đổi tiện lợi lấy đặc quyền và yêu cầu liên tục vật lý, còn FreeBSD đổi linh hoạt lấy reservation trước.

## Bảng so sánh hoặc ma trận

Bảng: So sánh cơ chế trang lớn ở Linux, Windows và FreeBSD theo ai quyết định, kích thước và rủi ro chính

| Tiêu chí | Linux THP (PMD) | Linux mTHP | Linux hugetlbfs | Windows large page | FreeBSD superpage |
|---|---|---|---|---|---|
| Ai quyết định cấp phát | Kernel tự động [C-S27-002] | Kernel, cấu hình theo size [C-S27-006] | Admin reserve, app map tường minh [C-S27-022] | App xin, cần đặc quyền [C-S27-025] | PMAP promote khi đủ trang [C-S27-026] |
| Kích thước | 2 MiB | 16K, 32K, 64K… [C-S27-006] | 2 MiB, 1 GiB [C-S27-001] | Bội số `GetLargePageMinimum` [C-S27-025] | 2 MiB; 64 KiB trên arm64 [C-S27-026] |
| Thất bại thì sao | Fallback trang nhỏ trong suốt [C-S27-024] | Fallback về size nhỏ hơn | Map thất bại tường minh | Cấp phát thất bại | Không promote, giữ trang nhỏ |
| Rủi ro chính | Phình RSS, compaction stall [C-S27-005] [C-S27-015] | Phân mảnh làm thất bại >90% [C-S27-010] | Không swap, cần reserve sớm [C-S27-018] | Luôn resident, cần vùng liên tục [C-S27-025] | Phụ thuộc reservation [C-S27-026] |

Đọc bảng theo chiều ngang cho thấy tiêu chí quyết định không phải kích thước trang mà là ai chịu trách nhiệm khi cấp phát thất bại: Linux THP fallback âm thầm nên dễ che giấu mất hiệu năng, hugetlbfs và Windows thất bại tường minh nên dễ phát hiện hơn, còn FreeBSD dựa vào reservation để giảm xác suất thất bại từ đầu [C-S27-024] [C-S27-025] [C-S27-026].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế nhất là cấp phát vùng vật lý liên tục: phân mảnh sau vài giờ chạy đẩy tỉ lệ thất bại mTHP vượt 90%, và mỗi lần cố gắng là một lần compaction có thể gây stall trên thread đang fault [C-S27-005] [C-S27-010]. Rủi ro thứ hai là ảo giác giám sát: AnonHugePages chỉ đếm PMD-size THP nên mTHP có thể chạy tốt mà số đo không phản ánh, và đọc smaps thường xuyên lại quá đắt; phải đối chiếu `/proc/vmstat` và sysfs per-size [C-S27-019]. Rủi ro thứ ba là policy NUMA không hồi tố: đặt `mbind` sau khi đã cấp phát mà không kèm MPOL_MF_MOVE thì trang cũ vẫn ở node cũ, và sau swap policy cũng không được ghi nhớ lại [C-S27-016] [C-S27-017]. Cuối cùng, benchmark mTHP đến từ một cấu hình máy cụ thể nên áp sang máy khác là giả thuyết cần đo lại [C-S27-009].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ nên sửa. Thứ nhất, trang lớn không phải bộ nhớ miễn phí: nó đổi TLB miss và page fault lấy chi phí cấp phát, lãng phí do trang lớn và khó thu hồi, nên chỉ chọn khi working set lớn, truy cập dày đặc và không nhạy cảm tail latency [C-S27-012]. Thứ hai, bật THP `always` không phải mặc định an toàn: mapping 2 MiB chỉ touch 1 byte vẫn chiếm 2 MiB wired, và các nhà phát triển MM ghi nhận THP thường bị tắt lại trên server vì internal fragmentation [C-S27-013] [C-S27-027]. Thứ ba, đặt NUMA policy không phải lệnh di chuyển bộ nhớ: mặc định nó chỉ ảnh hưởng cấp phát mới, muốn hồi tố phải là MPOL_MF_MOVE có chủ đích [C-S27-016]. Câu hỏi còn mở: mTHP nên trong suốt hoàn toàn hay cần hint từ ứng dụng vẫn chưa có đồng thuận [C-S27-028].
