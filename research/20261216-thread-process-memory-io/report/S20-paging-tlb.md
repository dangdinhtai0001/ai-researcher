# S20 — Paging, page table nhiều cấp, TLB

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S19 đã chỉ ra rằng MMU dịch từng địa chỉ ảo sang địa chỉ vật lý theo bảng trang do hệ điều hành dựng, và TLB cache các phép dịch đã dùng. Chương này đi sâu vào cái giá của phép dịch đó. Paging chia không gian địa chỉ ảo thành các trang kích thước cố định và giữ nguyên offset, chỉ dịch số hiệu trang [C-S20-001]; phần việc còn lại dồn vào page table và **TLB**. Câu hỏi trung tâm là vì sao cơ chế này không làm chậm mọi truy cập bộ nhớ, và câu trả lời có hai nửa: TLB che phần lớn truy cập nhờ locality [C-S20-006], còn page table nhiều cấp giữ chi phí bộ nhớ của chính bảng trang ở mức chấp nhận được [C-S20-002].

## Câu hỏi của nhánh

Một truy cập bộ nhớ phải trả bao nhiêu lần đọc page table trước khi chạm dữ liệu, và phần lớn truy cập thoát khỏi khoản đó nhờ đâu?

## Phân tích chi tiết

### Một lần dịch địa chỉ cần đọc bao nhiêu mức page table?

Phép dịch không đụng tới toàn bộ địa chỉ. Địa chỉ ảo gồm số hiệu trang ảo (VPN) và offset trong trang; page table ánh xạ từng trang ảo sang khung vật lý, còn offset không bị dịch [C-S20-001]. Đây là lý do paging nói về trang thay vì từng byte: mọi byte trong cùng một trang chia sẻ một phép dịch.

Mỗi mức của page table là một bảng các PTE mang các bit present, read-write, user-supervisor, accessed, dirty, page-size và no-execute [C-S20-004]. Khi phần cứng đi qua cây, nó đọc PTE ở từng mức: trên x86-64 với 4 cấp paging, một TLB miss buộc đọc tuần tự bốn PTE phụ thuộc nhau, mỗi mức một lần đọc bộ nhớ, trước khi thu được địa chỉ vật lý [C-S20-005]. Từ phụ thuộc là mấu chốt: địa chỉ của PTE mức sau nằm trong PTE mức trước, nên bốn lần đọc không thể chạy song song.

May thay, phần trên của cây hiếm khi đổi. Page walk cache (paging-structure cache) giữ các PTE mức trên, nên khi TLB miss, walk thường chỉ cần một lần đọc bộ nhớ cho mức lá thay vì đi hết cả bốn mức [C-S20-007]. Nói cách khác, số mức mà kiến trúc định nghĩa là độ sâu tối đa, còn số lần đọc thực tế phụ thuộc cache. Câu hỏi vì thế chuyển sang TLB, nơi quyết định bao nhiêu truy cập phải đi vào con đường này.

### TLB hit khác TLB miss ở chi phí nào?

TLB là cache phần cứng nhỏ, liên kết, lưu các phép dịch trang gần đây từ VPN sang PFN kèm quyền truy cập; mỗi CPU có TLB riêng và phần cứng không tự giữ chúng nhất quán với page table khi phần mềm sửa PTE [C-S20-003]. Hai tính chất đó chi phối phần còn lại: coverage hữu hạn, còn nhất quán là trách nhiệm của phần mềm.

Khi hit, phép dịch nằm ngay trong đường tạo địa chỉ nên gần như không thêm chi phí so với truy cập dữ liệu; hit rate thường cao vì locality khiến phần lớn truy cập rơi vào một tập trang nhỏ tại mỗi thời điểm [C-S20-006]. Khi miss, CPU phải đi walk như mô tả ở trên, với bốn PTE phụ thuộc nhau trên x86-64 4 cấp, nên hit không chỉ nhanh hơn mà bỏ qua toàn bộ chuỗi đọc [C-S20-005]. Đây là nửa đầu câu trả lời cho câu hỏi trung tâm: dịch địa chỉ không miễn phí, nhưng chi phí được trả một lần cho mỗi phép dịch rồi tái sử dụng cho nhiều truy cập sau đó.

Chi phí của hai nhánh được đo trực tiếp: hit ở TLB cấp hai thêm khoảng 2,4–2,9 ns mỗi load, walk khi page table còn trong cache thêm khoảng 14 ns, còn khi working set 1–8 GiB đẩy page table ra khỏi cache thì thêm 50–300 ns [C-S20-008]. Các con số này chưa xác minh: chúng đến từ một nguồn T3 duy nhất đo trên một VM Emerald Rapids, nên chỉ nên so sánh tương đối giữa ba mức chứ không dùng làm hằng số. Xu hướng thì khớp cơ chế: càng xuống sâu trong chuỗi bộ nhớ, chi phí càng lớn.

Áp lực lên TLB đến từ chênh lệch kích thước. Một L1 data TLB 96 entry với trang 4 KiB phủ 384 KiB, còn một trang 2 MiB chỉ chiếm một entry thay cho 512 entry 4 KiB [C-S20-010]. Con số này chưa xác minh (một nguồn T3), nhưng cùng chủ đề, nghiên cứu superpage trên FreeBSD/Alpha công bố tại OSDI 2002 cho thấy TLB cỡ 128 entry chỉ phủ được khoảng vài MB, TLB miss có thể làm mất 30–60% hiệu năng trên ứng dụng thật, và superpage mang lại lợi ích thường trên 30% [C-S20-011]. Ví dụ đo trên PPC64 cũng cùng hướng: một DTLB miss tốn khoảng 563 cycle, chiếm khoảng 17,6% thời gian chạy STREAM, và chuyển workload sang huge page giảm thời gian chạy từ 13,69 s xuống 11,95 s, tức nhanh hơn khoảng 12% [C-S20-009]. Số PPC64 chưa xác minh (một nguồn T3 từ LWN, đo năm 2010), nhưng hai hướng bằng chứng độc lập cùng chỉ một điều: TLB coverage là tài nguyên khan hiếm, và trang lớn là cách mua coverage bằng đơn vị khác.

### Vì sao page table nhiều cấp tiết kiệm bộ nhớ hơn mảng phẳng?

Nếu page table chỉ có một cấp, toàn bộ dải địa chỉ ảo phải có PTE, kể cả những khoảng chưa bao giờ được ánh xạ, và mảng đó phải nằm trong một vùng liên tục. Page table nhiều cấp là một cây thưa: chỉ những nhánh chứa ánh xạ hợp lệ mới được cấp phát, nhờ đó các lỗ hổng lớn trong không gian địa chỉ không tiêu tốn bộ nhớ page table như một mảng phẳng [C-S20-002]. Đây là đánh đổi không gian lấy thời gian có chủ đích: thêm một cấp là thêm một lần đọc bộ nhớ phụ thuộc mỗi khi TLB miss, bù lại tiết kiệm bộ nhớ page table và cho phép cấp phát các bảng rời rạc thay vì cần một vùng liên tục lớn [C-S20-013].

Lịch sử cho thấy chiều tiến hoá này không ngẫu nhiên. Paged virtual memory xuất hiện năm 1962 trên Ferranti Atlas tại Manchester, rồi Intel 80386 đưa paging vào x86 năm 1985, là CPU mà Linux 1.0 phát triển trên đó [C-S20-022]. Thời kỳ đầu, Linux dùng một bảng trang đơn swapper_pg_dir 1024 entry phủ 4 MB, đúng bằng RAM của máy đầu tiên của Torvalds, rồi tiến hoá thành hierarchy 5 cấp PGD/P4D/PUD/PMD/PTE để đáp ứng dung lượng bộ nhớ ngày càng lớn [C-S20-023]. Số liệu x86-64 hiện đại bổ sung chiều ngang: 4 cấp (48-bit) là chuẩn, 5 cấp (57-bit, LA57) là tuỳ chọn thêm mức P4D, mỗi cấp 512 entry 8 byte đúng một trang 4 KiB [C-S20-024]. Chi tiết LA57 này chưa xác minh (một nguồn T3), nhưng khớp với tên các mức mà tài liệu Linux dùng [C-S20-025].

Cùng một page table phần cứng, ba hệ điều hành tổ chức phần mềm khác nhau. Linux giữ abstraction chung PGD/P4D/PUD/PMD/PTE trong mm_struct, các kiến trúc ánh xạ nó vào phần cứng và các cấp không dùng bị fold khi biên dịch [C-S20-025]. FreeBSD tách cấu trúc VM (vm_map, vm_entry, vm_object) khỏi pmap: page table phần cứng per-process được tổng hợp từ hierarchy đó và thường được coi là có thể tái tạo, còn một vm_page có thể nằm trong nhiều pmap [C-S20-026]. Windows quản lý virtual address space per-process bằng page table riêng do hệ thống duy trì; với Windows 32-bit, mặc định 2 GB cho process và 2 GB cho hệ thống, còn chế độ 4GT đảo thành 3 GB/1 GB [C-S20-027]. Điểm chung là cả ba đều dựa trên page table phần cứng của CPU để dịch địa chỉ; khác biệt nằm ở lớp phần mềm quản lý [C-S20-028].

### Trang lớn thay đổi bài toán TLB ra sao?

Trang lớn tấn công trực tiếp vào hai khoản chi phí trên. Theo tài liệu THP của Linux, huge page giúp giảm số page fault khi vùng được chạm lần đầu (một fault cho mỗi 2 MiB thay vì mỗi 4 KiB) và giảm số TLB miss vì một entry phủ được nhiều bộ nhớ hơn [C-S20-012]. Đây là cùng lập luận coverage ở trên, nhìn từ phía hệ điều hành: nếu TLB không đủ entry, hãy làm mỗi entry phủ nhiều hơn. Khái niệm huge page được mổ xẻ đầy đủ ở chương S27; ở đây chỉ cần phần liên quan tới TLB.

Cái giá đi kèm cũng thật. Huge page tăng internal fragmentation, chi phí I/O khi paging và phân mảnh bộ nhớ vật lý; dùng không thích hợp có thể làm phình footprint và tăng paging traffic [C-S20-014]. Vì thế chế độ madvise hạn chế rủi ro phí bộ nhớ so với always: một vùng mmap lớn nhưng chỉ chạm 1 byte vẫn có thể bị cấp nguyên trang 2 MiB, nên khuyến nghị là chỉ bật MADV_HUGEPAGE trên vùng thật sự cần và thận trọng trên hệ nhúng [C-S20-015]. Hệ điều hành hiện đại hỗ trợ nhiều kích thước trang cùng lúc (PMD 2 MiB, PUD 1 GiB và multi-size THP nhỏ hơn) và chọn theo mục đích: trang lớn cho working set lớn cần TLB coverage, trang nhỏ cho dữ liệu thưa để tránh lãng phí và giảm độ trễ cấp phát [C-S20-016].

Vận hành cũng có bẫy riêng. Lạm dụng THP gây phí bộ nhớ khi vùng chỉ được dùng thưa, stall do compaction để kiếm trang liền, và munmap/mprotect một phần huge page buộc kernel split PMD làm tăng số entry phải quản lý; vì thế nhiều hệ thống chỉ bật THP trong vùng madvise [C-S20-020]. Với MAP_HUGETLB, lập trình viên gặp EPERM nếu thiếu CAP_IPC_LOCK và không thuộc hugetlb_shm_group, ENOMEM nếu pool huge page chưa được dự trữ, và EINVAL nếu offset/length không phải bội số của huge page size [C-S20-021]. Trang lớn vì thế là tài nguyên phải xin đúng cách.

## Bảng so sánh hoặc ma trận

Bảng: Ba trạng thái của một lần dịch địa chỉ trên đường truy cập bộ nhớ.

| Trạng thái | Chuỗi đọc page table | Chi phí ghi nhận |
|---|---|---|
| TLB hit | Không đọc: bỏ qua toàn bộ chuỗi [C-S20-005] | Gần như không thêm so với truy cập dữ liệu [C-S20-006] |
| TLB miss, page walk cache giữ mức trên | Thường một lần đọc mức lá [C-S20-007] | Khoảng 14 ns — chưa xác minh, một nguồn T3 [C-S20-008] |
| TLB miss, page table ra RAM | Bốn PTE phụ thuộc nhau [C-S20-005] | 50–300 ns — chưa xác minh, một nguồn T3 [C-S20-008] |

Đọc bảng theo hàng: khác biệt giữa ba trạng thái không phải loại công việc mà là độ sâu bộ nhớ phải chạm. Hit không đọc gì thêm [C-S20-006]; miss có page walk cache vẫn phải đọc mức lá [C-S20-007]; miss ra RAM trả đủ bốn lần đọc phụ thuộc [C-S20-005]. Vì vậy tối ưu hiệu năng dịch địa chỉ là tối ưu tỉ lệ hit và độ sâu của nhánh fallback, đúng như nghiên cứu superpage đã chỉ ra rằng TLB coverage nhỏ làm mất nhiều hiệu năng [C-S20-011].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên không nằm ở đọc mà ở ghi: TLB không tự nhất quán với page table [C-S20-003], nên sửa PTE mà không invalidate khiến CPU tiếp tục dùng translation cũ; trên x86 phải dùng INVLPG cho từng trang hoặc nạp lại CR3, nhưng nạp CR3 lại xoá toàn bộ TLB (trừ entry global) nên gây miss hàng loạt ngay sau đó [C-S20-017]. Thứ hai là phối hợp đa CPU: khi nhiều CPU cùng chạy một address space, xoá ánh xạ phải gửi IPI TLB shootdown tới từng CPU có thể còn giữ entry và chờ đủ ack trước khi tái sử dụng khung trang; bỏ qua bước chờ có thể khiến thread trên CPU khác ghi vào khung đã cấp cho chủ sở hữu mới [C-S20-018]. Chi phí shootdown rất đắt và tăng theo số core: đo trên VM 4 vCPU, munmap một trang tốn 917 ns khi không có CPU khác nhưng 15.863 ns khi có thread quay vòng trên CPU khác (mprotect 750 ns so với 15.946 ns), và trên máy lớn từng ghi nhận tới khoảng 80 µs với 120 core [C-S20-019]; con số này chưa xác minh vì chỉ dựa trên một nguồn T3. Rủi ro thứ ba là lạm dụng THP: phí bộ nhớ, stall vì compaction và split PMD khi thao tác một phần vùng [C-S20-020]. Ở tầm thiết kế, TLB không theo kịp dung lượng RAM nên tối ưu TLB và page walk vẫn là hướng mở, cùng với mTHP và folio [C-S20-029]; chi phí shootdown tăng theo số core cũng là vấn đề mở, với các hướng hardware broadcast invalidation (TLBI trên ARMv8, INVLPGB của AMD), lazy invalidation và replica page table theo NUMA [C-S20-030] (chưa xác minh: một nguồn T3); và việc giảm footprint metadata bộ nhớ (struct page 64 byte sang memory descriptor 8 byte, folio cho mTHP và page cache) có thể mất nhiều năm mới hoàn tất [C-S20-031] (chưa xác minh: một nguồn T3).

## Điều chỉnh nhận thức

Thứ nhất, page walk không nhất thiết đọc đủ bốn mức: page walk cache giữ các PTE mức trên nên walk thường chỉ còn một lần đọc mức lá [C-S20-007], còn TLB hit bỏ qua toàn bộ [C-S20-005]. Thứ hai, page table nhiều cấp không phải phức tạp hoá vô ích: nó là đánh đổi không gian lấy thời gian có chủ đích [C-S20-013], và chính là cái làm bảng trang thưa khả thi [C-S20-002]. Thứ ba, TLB không phải cache của kernel: nó là phần cứng per-CPU mà phần mềm phải chủ động invalidation [C-S20-003] [C-S20-017]. Câu hỏi còn mở: khi số core tăng, chi phí shootdown sẽ được phần cứng broadcast hoá hay vẫn là bài toán phần mềm [C-S20-030]? (chưa xác minh: một nguồn T3)

## Cơ chế chi tiết

Bước một hỏi một lần dịch địa chỉ cần đọc bao nhiêu mức page table: địa chỉ ảo tách thành VPN và offset, offset không dịch [C-S20-001], và trên x86-64 4 cấp một TLB miss phải đọc bốn PTE phụ thuộc nhau trước khi có địa chỉ vật lý [C-S20-005], tuy page walk cache thường rút ngắn còn một lần đọc mức lá [C-S20-007].

Bước hai hỏi TLB hit khác TLB miss ở chi phí nào: hit nằm ngay trong đường tạo địa chỉ nên gần như miễn phí [C-S20-006], còn miss phải trả chuỗi đọc page table [C-S20-005]; đo trên VM cho thấy chi phí tăng từ vài ns ở hit cấp hai lên khoảng 14 ns khi walk còn trong cache và 50–300 ns khi page table ra RAM [C-S20-008] (chưa xác minh: một nguồn T3).

Bước ba hỏi vì sao page table nhiều cấp tiết kiệm bộ nhớ hơn mảng phẳng: cây chỉ cấp phát nhánh có ánh xạ hợp lệ nên lỗ hổng không tốn bộ nhớ [C-S20-002], đổi lại miss phải trả thêm một lần đọc phụ thuộc cho mỗi cấp [C-S20-013].
