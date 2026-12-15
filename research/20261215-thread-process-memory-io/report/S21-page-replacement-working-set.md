# S21 — Chính sách thay thế trang và working set

## Mục tiêu học
- So sánh được LRU và clock theo tỉ lệ trượt trang và chi phí cài đặt.
- Giải thích được working set như chính sách giữ tập trang thường trú.
- Nhận diện được thrashing và biết cách quan sát, điều chỉnh reclaim trên Linux.

## Tiền đề
- S20 — Demand paging và page fault: Mô tả được luồng xử lý page fault từ phần cứng đến kernel và khi nào cần đọc đĩa.

## Trực giác
Hãy hình dung RAM như mặt bàn làm việc và đĩa như kho hồ sơ. Mỗi lần cần một tài liệu mới, tức là một page fault, bạn phải đưa một tài liệu đang nằm trên bàn trở lại kho. Chính sách thay thế trang chỉ là quy tắc chọn tài liệu nào bị đưa đi. Working set là chồng tài liệu bạn thật sự đang dùng trong một khoảng thời gian: nếu cả chồng vừa mặt bàn, công việc trôi chảy; nếu không, bạn cứ đưa vào rồi đưa ra đúng một tài liệu và thời gian làm việc thật gần như biến mất. Chương này trả lời hai câu hỏi nối nhau: chọn trang ra đi bằng xấp xỉ nào cho rẻ, và làm sao biết working set đang vượt sức chứa của RAM. Điểm mấu chốt cần giữ trong đầu là mọi chính sách thực tế đều chỉ nhìn thấy quá khứ gần - chúng không biết trang nào sắp được dùng - nên chất lượng của chúng phụ thuộc vào việc quá khứ gần dự báo tương lai tốt đến đâu.

## Cơ chế chi tiết

*Định nghĩa và mục tiêu.* Chính sách thay thế trang là quy tắc chọn trang bị thu hồi khi kernel cần thêm bộ nhớ vật lý; working set là tập trang mà các tiến trình vừa truy cập, và mục tiêu của thay thế trang là giữ working set đó trong RAM [C-S21-001]. Điểm quan trọng là mục tiêu không nằm ở từng trang riêng lẻ mà ở cả tập trang đang có ý nghĩa với quá trình thực thi. Một chính sách chỉ xếp hạng từng trang theo tuổi truy cập có thể vẫn để working set bị cắt vụn nếu nó không nhận ra ranh giới của tập.

*Xấp xỉ LRU trong Linux.* Linux xấp xỉ LRU bằng hai danh sách active/inactive: trang mới vào inactive, được tham chiếu lần hai thì promote lên active, reclaim quét từ inactive; cờ referenced/accessed trên PTE là tín hiệu promote, và /proc/meminfo phơi bày Active/Inactive để quan sát [C-S21-002]. Cách bố trí này biến quyết định giữ hay bỏ thành một bộ lọc hai tầng: tầng inactive là vùng đệm cho trang mới và trang một lần dùng, tầng active là nơi giữ các trang đã chứng minh mình còn được dùng. Người vận hành có thể theo dõi tỉ lệ Active/Inactive như một chỉ báo thô về việc reclaim đang phải làm việc nhiều hay ít.

*Đánh đổi giữa chính xác và rẻ.* LRU chính xác đắt vì phải cập nhật thứ tự mỗi lần truy cập; clock và active/inactive chỉ dùng bit referenced nên rẻ hơn nhiều nhưng chọn trang kém chính xác hơn, đúng nghĩa xấp xỉ của xấp xỉ [C-S21-004]. Điều này giải thích vì sao cờ referenced/accessed trên PTE lại quan trọng: nó là tín hiệu mà kernel dùng để promote trang [C-S21-002]. Câu hỏi thực dụng vì thế không phải là cài LRU hoàn hảo, mà là tiêu thụ tín hiệu rẻ đó thông minh đến mức nào. Đánh giá chi tiết trong mục này chưa xác minh vì nguồn hiện có chủ yếu là T3 hoặc chưa đủ nguồn độc lập.

*Ba hướng tiếp cận.* LRU thay trang lâu chưa dùng nhất; clock quay vòng và cho trang cơ hội thứ hai khi use bit bật; tiếp cận working set ước lượng nhu cầu bộ nhớ theo tập trang được truy cập gần đây thay vì chỉ xếp hạng từng trang [C-S21-007]. Khác biệt triết lý nằm ở đơn vị ra quyết định: LRU và clock ra quyết định cho từng trang, còn working set ra quyết định cho cả một tập. Cách nhìn thứ hai hữu ích khi nhiều tiến trình cùng chạy và cùng phình tập trang đang dùng. Các so sánh này chưa xác minh vì nguồn hiện có chủ yếu là T3 hoặc chưa đủ nguồn độc lập.

*Lịch sử hình thành.* Thuật toán thay thế hình thành từ OPT/MIN lý thuyết (cần biết tương lai, không cài đặt được) qua LRU dựa trên quá khứ, rồi clock/second-chance dùng bit referenced và second-chance list kiểu VAX/VMS; Linux dùng active/inactive hai danh sách và gần đây là MGLRU nhiều thế hệ [C-S21-006]. Dòng chảy này lặp lại một mô-típ: mỗi khi thuật toán lý thuyết quá đắt, người ta tìm một tín hiệu rẻ hơn để xấp xỉ nó, rồi tối ưu tiếp trên xấp xỉ đó. MGLRU là bước tiếp theo của mô-típ ấy với nhiều thế hệ thay vì hai danh sách. Nhận định lịch sử này chưa xác minh vì các nguồn hiện có chủ yếu là T3.

*Khi working set vượt RAM.* Khi tổng working set vượt RAM, reclaim đẩy trang ra rồi chúng lại fault nạp vào, gây thrashing; MGLRU chống thrashing bằng min_ttl_ms - bảo vệ working set trong N ms và kích hoạt OOM killer nếu không giữ nổi [C-S21-005]. Đây là điểm nối quan trọng với chương sau: chính sách thay thế không tự tạo ra thrashing, nó chỉ làm lộ ra việc cầu vượt cung. min_ttl_ms hoạt động như một hàng rào thời gian - trang vừa nạp không bị đuổi ngay lập tức, nên vòng lặp nạp-đuổi-nạp bị cắt ngắn; khi hàng rào đó vẫn không cứu được, OOM killer là van xả cuối.

*Ứng dụng chủ động tác động reclaim.* Ứng dụng có thể chủ động tác động reclaim: madvise MADV_COLD/MADV_PAGEOUT đánh dấu lạnh hoặc thu hồi ngay, MADV_FREE trì hoãn giải phóng, còn POSIX_FADV_DONTNEED giải phóng page cache đã dùng khỏi vùng chỉ định [C-S21-009]. Điều này biến reclaim từ quá trình chỉ do kernel lái thành quá trình có gợi ý từ phía ứng dụng: nếu ứng dụng biết vùng nào sắp không dùng, nó có thể giảm áp lực trước khi kernel phải ra tay. Các cơ chế này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Quan sát working set.* Công cụ quan sát: mincore() trả snapshot trang nào của mapping đang resident (đo working set thực tế), còn mlock() ghim trang trong RAM nên chúng không bị reclaim [C-S21-010]. mincore hữu ích như một phép đo trước và sau khi thay đổi tham số, còn mlock là cách cưỡng chế giữ một vùng quan trọng. Cặp công cụ này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Tham số kernel.* Mức độ reclaim chỉnh được qua sysctl: watermark_scale_factor điều chỉnh độ hung hăng của kswapd, vfs_cache_pressure ưu tiên thu hồi dentry/inode, và zone_reclaim_mode quyết định reclaim cục bộ theo NUMA [C-S21-011]. Ba tham số đại diện cho ba câu hỏi khác nhau: reclaim sớm hay muộn, ưu tiên loại trang nào, và reclaim trong phạm vi nào. Chúng chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Thay thế trang vẫn là vấn đề mở: MGLRU (hợp nhất từ 6.1) gặp phê bình về cân bằng anon/file, tương tác swappiness và metrics khác biệt; hai implementation LRU cùng tồn tại và chưa có kế hoạch gỡ rõ ràng [C-S21-008]. Sự cùng tồn tại này có nghĩa người vận hành phải biết hệ thống đang dùng cơ chế nào trước khi tin vào các chỉ số Active/Inactive. Nhận định này chưa xác minh vì dựa một phần vào nguồn T3.

## Ví dụ

Ví dụ kinh điển về nghịch lý của thay thế trang là Belady anomaly với FIFO:

| Số khung trang | Số page fault (FIFO) |
|---|---|
| 3 | 9 |
| 4 | 10 |

Cùng một chuỗi truy cập, tăng từ 3 lên 4 khung trang lại làm tăng số page fault từ 9 lên 10. LRU và các thuật toán có tính chất stack không gặp hiện tượng này vì thêm khung không thể làm tăng số fault [C-S21-003]. Con số này đáng nhớ vì nó phá vỡ trực giác nhiều RAM hơn thì luôn tốt hơn - trực giác đó chỉ đúng khi thuật toán có tính chất stack. Kết quả này chưa xác minh vì nguồn hiện có chủ yếu là T3.

Ví dụ thứ hai là một quy trình quan sát working set thay vì tin vào cảm giác: đọc Active/Inactive từ /proc/meminfo khi một tiến trình đang đọc dữ liệu lớn [C-S21-002], rồi dùng mincore() trên mapping để xem trang nào thực sự resident [C-S21-010]. Nếu Inactive phình nhanh trong khi Active đứng yên, dữ liệu vừa đọc có vẻ chỉ được dùng một lần; nếu Active tăng tương ứng, working set đang được giữ lại. Quy trình này dựa trên các cơ chế quan sát chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ thứ ba là một ứng dụng xử lý tệp lớn theo từng lượt. Sau khi đọc xong một vùng, nó có thể gọi POSIX_FADV_DONTNEED để giải phóng page cache của vùng đó, và đánh dấu MADV_COLD cho các buffer chưa dùng tới; nếu sau đó /proc/meminfo cho thấy Inactive tăng thay vì Active, dữ liệu đã được nhả đúng chỗ. Ngược lại, nếu ứng dụng ghim vùng quan trọng bằng mlock() thì vùng đó không bị reclaim [C-S21-010], và phần working set thực sự được bảo vệ nhờ madvise [C-S21-009]. Chuỗi thao tác này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Cho rằng thêm khung trang luôn làm giảm page fault: FIFO là phản ví dụ với 9 fault ở 3 khung và 10 fault ở 4 khung [C-S21-003] (chưa xác minh: nguồn chủ yếu T3). Hệ quả thực hành là không thể suy ra chất lượng chính sách chỉ từ dung lượng RAM.
- Đồng nhất LRU lý thuyết với cái Linux cài: kernel chỉ xấp xỉ bằng active/inactive dựa trên bit referenced [C-S21-002]. Các phép đo hit/miss trên máy vì thế mô tả xấp xỉ, không mô tả LRU lý thuyết.
- Đánh giá sức khỏe bộ nhớ chỉ bằng dung lượng trống: cần đối chiếu Active/Inactive và hiện tượng thrashing thay vì một con số đơn lẻ [C-S21-005]. Một máy còn nhiều RAM trống vẫn có thể đang thrashing cục bộ ở một cgroup.
- Kỳ vọng madvise hay sysctl thay thế việc thiết kế working set: chúng điều chỉnh áp lực reclaim chứ không làm nhu cầu bộ nhớ nhỏ lại [C-S21-009] [C-S21-011] (chưa xác minh: nguồn chưa đối chiếu độc lập). Thiết kế đúng vẫn là giữ working set vừa RAM hoặc giảm nó trước.

## Tự kiểm tra
1. Nhớ lại: Hai danh sách nào xấp xỉ LRU trong Linux, và tín hiệu nào quyết định một trang được promote? (xem mục Xấp xỉ LRU)
2. Vận dụng: Một workload có tổng working set lớn hơn RAM - hiện tượng gì xảy ra và MGLRU có hai cơ chế nào để đối phó? (xem mục Khi working set vượt RAM)
3. Nhớ lại / Vận dụng: Vì sao FIFO có thể tăng page fault khi tăng khung trang, còn LRU thì không? (xem mục Ví dụ)
4. Vận dụng: Bạn có một máy chủ nhiều tiến trình, mỗi tiến trình có working set lớn. Những chỉ số nào trong /proc/meminfo và hành vi nào của MGLRU giúp xác nhận đã rơi vào thrashing? (xem mục Khi working set vượt RAM và Ví dụ)

## Đọc thêm
- Linux MM concepts — https://docs.kernel.org/admin-guide/mm/concepts.html
- Multi-Gen LRU — https://docs.kernel.org/admin-guide/mm/multigen_lru.html
- proc_meminfo(5) — https://man7.org/linux/man-pages/man5/proc_meminfo.5.html
