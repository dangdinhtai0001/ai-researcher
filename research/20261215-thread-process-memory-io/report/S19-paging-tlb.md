# S19 — Paging, bảng trang và TLB

## Mục tiêu học

- Giải thích được cách địa chỉ ảo được tách thành các trường và dịch qua bảng trang nhiều cấp.
- Phân tích được vai trò của TLB trong chuyển địa chỉ và vì sao miss TLB đắt hơn miss cache thường.
- Đánh giá được đánh đổi giữa trang lớn và trang nhỏ theo áp lực bảng trang và TLB.

## Tiền đề

- S18 — Cấp phát động và phân mảnh bộ nhớ: Giải thích được cách allocator cấp phát và nguồn gốc phân mảnh trong và ngoài.

## Trực giác

Hãy hình dung **Virtual memory** như một hệ thống địa chỉ bưu chính hai tầng: bạn chỉ cần biết địa chỉ nhà (địa chỉ ảo), còn bưu tá tra bảng để tìm kho thật (khung vật lý). Mỗi trang là một ô đất có kích thước cố định; bảng trang là danh bạ ghi ô đất số mấy ứng với kho nào. Vì danh bạ đầy đủ quá lớn, người ta chia nó thành nhiều tập theo cấp: muốn tìm một mục, đi từ mục lục lớn xuống tập nhỏ dần. Còn TLB là cuốn sổ tay ghi vài chục địa chỉ vừa tra gần đây: nếu mục cần tìm có trong sổ tay thì khỏi mở danh bạ, nếu không thì phải đi bộ cả chuỗi cấp.

## Cơ chế chi tiết

Paging chia không gian địa chỉ ảo thành các page kích thước cố định và bộ nhớ vật lý thành các frame cùng kích thước; **Page table** là cấu trúc per-process lưu ánh xạ virtual page number (VPN) sang physical frame number (PFN), mỗi entry (PTE) chứa PFN cùng các bit như valid và protection, còn offset trong trang giữ nguyên khi dịch địa chỉ [C-S19-001]. Hai hệ quả quan trọng: offset không bao giờ đổi nên phần trong trang giữ nguyên vị trí, và mọi thông tin bảo vệ (đọc/ghi/thực thi) được kiểm tra ở mức trang thay vì mức địa chỉ.

Nhưng mỗi truy cập bộ nhớ lại cần một phép dịch, và đi bộ bảng trang cho mọi truy cập là quá đắt. **TLB** là cache phần cứng lưu các ánh xạ ảo-vật lý gần đây (address-translation cache); khi có TLB hit, MMU không cần đi bộ bảng trang, khi TLB miss thì phải tra page table (do hardware hoặc OS xử lý tùy kiến trúc) [C-S19-002]. TLB là lý do paging hiệu quả trong thực tế: tính cục bộ của truy cập bộ nhớ khiến phần lớn phép dịch được trả lời từ vài chục đến vài nghìn mục gần nhất.

Khi phải tra, bảng trang nhiều cấp giữ chi phí bộ nhớ trong tầm kiểm soát. Với bảng trang hai cấp, địa chỉ ảo tách thành [chỉ số page directory | chỉ số page table | offset]; PDE trỏ tới bảng trang cấp dưới, PTE trỏ tới frame vật lý, và mỗi bảng con chỉ được cấp khi có ánh xạ thật nên tiết kiệm bộ nhớ so với bảng trang tuyến tính cho không gian thưa [C-S19-004]. Linux định nghĩa page table là cây 5 cấp PGD → P4D → PUD → PMD → PTE; kiến trúc không dùng hết các cấp thì kernel fold cấp thừa, còn MMU khi TLB miss sẽ đi bộ cây này (có thể tận dụng TLB và page walk cache) [C-S19-005]. Cơ chế fold cho phép cùng một đoạn mã kernel chạy trên kiến trúc 2, 3, 4 hay 5 cấp mà không cần ifdef khắp nơi.

Vì sao phải nhiều cấp? Bảng trang một cấp (linear) tra cứu một lần, đơn giản nhưng tốn bộ nhớ tỷ lệ với toàn bộ không gian địa chỉ và phải liên tục vật lý; bảng trang nhiều cấp tra cứu sâu hơn nhưng chỉ cấp phần được dùng, hỗ trợ không gian thưa, đổi lại phức tạp hơn và TLB miss đắt hơn vì page walk dài hơn [C-S19-014] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Con số lịch sử làm rõ áp lực: trên 32-bit với 4 KB trang, VPN 20 bit tạo khoảng một triệu ánh xạ, tức khoảng 4 MB cho bảng trang tuyến tính mỗi tiến trình, con số này là động lực để chuyển sang bảng trang nhiều cấp chỉ cấp phần đang dùng [C-S19-013] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Tài liệu nhân mô tả thêm: Linux 1.0 dùng một bảng trang duy nhất swapper_pg_dir 1024 entry phủ 4 MB; khi không gian địa chỉ mở rộng, hệ thống chuyển sang hai cấp rồi thêm PUD cho bảng trang 4 cấp và P4D cho 5 cấp; kiến trúc hỗ trợ ít cấp hơn thì fold bớt để code vẫn viết như 5 cấp [C-S19-012] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập).

Kích thước trang là đánh đổi trung tâm của chương này. Trang lớn (huge page 2 MB/1 GB) làm giảm số PTE phải duyệt và giảm áp lực TLB cho cùng vùng dữ liệu, nhưng chịu phân mảnh nội bộ và lãng phí khi chương trình chỉ dùng một phần trang; trang nhỏ (4 KB) linh hoạt, ít lãng phí hơn nhưng bảng trang phình to và TLB miss nhiều hơn [C-S19-008]. Với cùng một vùng 2 MB, trang 4 KB cần 512 PTE còn một huge page 2 MB chỉ cần một mục: TLB tiết kiệm theo đúng tỉ lệ đó. Transparent Hugepage (THP) tự động collapse các trang thường thành huge page khi có thể và có thiết kế graceful fallback: nếu cấp hugepage thất bại vì phân mảnh thì cấp trang thường thay thế, có thể split ngược huge page khi cần; khugepaged quét và collapse trong nền [C-S19-009] (chưa xác minh: chỉ có một nguồn T1).

Mặt trái của huge page hiện ra ở hugetlb: huge page phải được dự trữ trước trong pool, không thể swap ra dưới áp lực bộ nhớ và việc cấp phát phụ thuộc bộ nhớ vật lý liên tục nên dễ thất bại khi phân mảnh; đây là các hạn chế còn mở so với THP có fallback tự động [C-S19-015] (chưa xác minh: chỉ có một nguồn T1).

Hiệu ứng TLB trong thực tế dễ thấy qua duyệt mảng. OSTEP minh họa: mỗi phần tử trên cùng một trang dùng lại ánh xạ đã có trong TLB, nên chỉ lần truy cập đầu tiên vào mỗi trang gây TLB miss; duyệt tuần tự vì vậy có hit rate cao nhờ spatial locality, còn truy cập ngẫu nhiên trên vùng lớn thì gần như mỗi lần là một miss [C-S19-006] (chưa xác minh: hai nguồn T1). Trên Linux, mincore() cho biết trang nào đang resident trong RAM; vì thông tin này là snapshot có thể cũ ngay sau khi trả về, nó chỉ dùng để phân biệt lỗi do chưa nạp trang với lỗi do TLB miss, không thay thế được đo đạc phần cứng [C-S19-007] (chưa xác minh: hai nguồn T1).

Đo hiệu năng mà bỏ qua TLB thrash sẽ quy sai chi phí: TLB rất nhỏ và nhanh nhưng miss buộc page walk nhiều cấp, nên benchmark cần đẩy working set vượt kích thước TLB, so sánh truy cập tuần tự với ngẫu nhiên và thử huge page để tách hiệu ứng [C-S19-010] (chưa xác minh: hai nguồn T1). Một cái bẫy cụ thể: mprotect() đổi quyền truy cập trang và có thể tách mapping thành nhiều vùng với thuộc tính khác nhau, gây flush/shootdown TLB; đặt nó trong vòng lặp đo sẽ làm nhiễu kết quả thay vì đo đường truy cập thật [C-S19-011] (chưa xác minh: hai nguồn T1).

Bảng trang cũng không đứng yên: mmap() tạo mapping trong không gian địa chỉ của tiến trình; kernel ghi nhận vùng này bằng VMA và dựng các PTE tương ứng khi trang được truy cập, nên page table phản ánh trực tiếp các mapping do mmap/brk/exec tạo ra [C-S19-003] (chưa xác minh: hai nguồn T1). Hai vấn đề còn mở: khi nhiều luồng cùng fault hoặc cùng sửa bảng trang, mm->page_table_lock toàn cục là điểm nghẽn, split page table lock chuyển sang khóa theo từng bảng PTE/PMD để tăng khả năng mở rộng nhưng vẫn để lại câu hỏi cân bằng giữa khóa mịn và bộ nhớ metadata [C-S19-016] (chưa xác minh: chỉ có một nguồn T1); và Page Table Check phát hiện các double mapping nguy hiểm (cùng một trang anonymous read/write được map ở hai nơi) rồi crash kernel ngay lập tức, nó là lớp kiểm tra bổ sung tùy chọn chứ không thay thế được thiết kế bảng trang an toàn [C-S19-017] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Xét vòng lặp cộng một mảng int 4 MB trên máy dùng trang 4 KB. Mỗi trang chứa khoảng 1024 phần tử, nên với truy cập tuần tự, TLB chỉ miss khi bước sang trang mới: khoảng 1024 lần cộng mới có một lần dịch địa chỉ thật sự [C-S19-006] (chưa xác minh: hai nguồn T1). Với truy cập ngẫu nhiên trên cùng mảng đó, mỗi lần chạm một phần tử gần như chạm một trang khác, nên tần suất miss tăng vọt về gần một miss mỗi lần truy cập, dù cùng khối lượng dữ liệu và cùng số phép cộng. Đây là lý do hai chương trình có cùng số lệnh có thể chênh nhau nhiều lần về thời gian chạy: khác biệt nằm ở số lần page walk chứ không ở số phép tính.

Nếu chạy lại thí nghiệm với mảng cấp bằng mmap và thỉnh thoảng gọi mincore() để xem trang nào resident, ta có thể tách hai nguồn chậm: nếu trang đã resident mà vẫn chậm khi truy cập ngẫu nhiên, thủ phạm là TLB miss; nếu mincore() báo nhiều trang chưa resident, thủ phạm là fault nạp trang [C-S19-007] (chưa xác minh: hai nguồn T1). Cùng thí nghiệm lặp lại với madvise(MADV_HUGEPAGE) cho phép tách thêm hiệu ứng kích thước trang [C-S19-010] (chưa xác minh: hai nguồn T1). Nguyên tắc chung khi đo: thay đổi một biến mỗi lần, giữ nguyên khối lượng dữ liệu và số phép tính, rồi quy mọi chênh lệch về đúng nguồn gây ra nó.

## Sai lầm thường gặp

- Benchmark bộ nhớ với working set nhỏ hơn TLB rồi kết luận paging không đáng kể: mọi truy cập đều hit, hiệu ứng thật bị che mất [C-S19-010] (chưa xác minh: hai nguồn T1).
- Gọi mprotect() hoặc thay đổi mapping trong vòng lặp đo: mỗi lần đổi quyền gây flush TLB, kết quả phản ánh chi phí shootdown chứ không phản ánh đường truy cập [C-S19-011] (chưa xác minh: hai nguồn T1).
- Giả định huge page lúc nào cũng tốt: trang lớn giảm PTE và áp lực TLB nhưng lãng phí khi chỉ dùng một phần trang [C-S19-008].
- Tin rằng hugetlb sẽ tự cấp khi cần như trang thường: pool phải dự trữ trước và không swap được [C-S19-015] (chưa xác minh: chỉ có một nguồn T1).
- Đo bằng mincore() rồi coi kết quả là trạng thái hiện tại: đó là snapshot có thể cũ ngay sau khi trả về [C-S19-007] (chưa xác minh: hai nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Địa chỉ ảo trong bảng trang hai cấp được tách thành những trường nào? (Đáp án: chỉ số page directory, chỉ số page table, offset trong trang.)
2. Vận dụng: Một chương trình duyệt mảng tuần tự chậm bất thường khi mảng tăng từ 1 MB lên 64 MB. Nêu giả thuyết liên quan TLB và cách kiểm tra. (Đáp án: working set vượt TLB nên miss tăng; kiểm tra bằng cách so truy cập tuần tự với ngẫu nhiên và thử huge page.)
3. Nhớ lại: TLB hit và TLB miss khác nhau ở chỗ nào về công việc MMU phải làm? (Đáp án: hit dùng ánh xạ có sẵn; miss phải page walk qua các cấp bảng trang.)
4. Vận dụng: Vì sao cùng một vùng 2 MB, dùng một huge page 2 MB lại giảm áp lực TLB so với 512 trang 4 KB? (Đáp án: 512 ánh xạ ứng viên thu về một mục TLB duy nhất cho cả vùng.)

## Đọc thêm

- OSTEP, Paging: Introduction: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf
- OSTEP, TLB: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf
- OSTEP, Smaller Tables: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-smalltables.pdf
- Linux kernel docs, Page Tables: https://docs.kernel.org/mm/page_tables.html
