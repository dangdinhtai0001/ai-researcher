# S21 — Page fault, demand paging, swap, thrashing

<!-- drp-meta: profile=report kind=deep_dive -->

S20 dừng ở chỗ TLB hit làm việc dịch địa chỉ gần như miễn phí, nhưng giả định trang đã nằm trong RAM. Khi trang ảo chưa resident, cùng truy cập đó thành trap: **Page fault** [C-S21-001]. Nhánh này đi theo trap qua ba câu hỏi: kernel xử lý nó ra sao, chính sách thay trang quyết định gì, và chỉ số nào cho thấy hệ rơi vào **Thrashing** [C-S21-004].

## Câu hỏi của nhánh

Khi tổng working set của các process vượt quá RAM, kernel xử lý từng page fault và chọn trang để thu hồi theo cơ chế nào, và những chỉ số nào phân biệt chậm do phân trang thông thường với thrashing thật sự?

## Phân tích chi tiết

### Page fault buộc kernel biến một trap thành trang hợp lệ rồi chạy lại đúng lệnh

Page fault là trap xảy ra khi chương trình truy cập một trang ảo không hiện diện trong bộ nhớ vật lý. Kernel xử lý theo một chuỗi cố định: tìm khung trang trống, đọc nội dung trang từ backing store hoặc zero-fill nếu là trang mới, cập nhật page table, rồi chạy lại lệnh đã gây lỗi [C-S21-001]. Chuỗi này cho thấy fault không phải lỗi lập trình: lệnh được retry chứ không bị hủy, nên chương trình không biết mình đã dừng. Chính sách đứng sau là demand paging: chỉ nạp trang khi trang được tham chiếu lần đầu, dùng trang làm đơn vị I/O thay vì nạp cả process, và kết hợp paging với swapping để chương trình chạy được với không gian địa chỉ lớn hơn RAM [C-S21-002].

Trang bị thu hồi thuộc hai loại rất khác nhau, và loại trang quyết định giá của fault. Trang anonymous (heap, stack, mapping private) không có file backing nên phải ghi ra vùng swap trước khi giải phóng, còn trang file-backed có thể bỏ đi và đọc lại từ file; swap có thể là partition hoặc swap file [C-S21-003]. Vì vậy cùng gọi là page fault nhưng chi phí chênh lệch: fault nhẹ không cần đọc đĩa, fault nặng phải nạp trang từ đĩa. Bộ đếm trong `/proc/<pid>/stat` tách đúng hai loại đó thành minflt và majflt, còn vmstat hiển thị si/so và `/proc/vmstat` có pswpin/pswpout cho số trang swap vào ra [C-S21-010].

Con số làm rõ vì sao tỉ lệ fault quan trọng hơn số fault tuyệt đối. Với truy cập bộ nhớ khoảng 100 ns và một page fault khoảng 25 ms, chỉ cần p = 1/2.500.000 là effective access time tăng từ 100 ns lên khoảng 110 ns, vì EAT = (1−p)·100 ns + p·25 ms [C-S21-009]. Chi phí trung bình vì thế tăng gần tuyến tính theo p, và nếu p tăng gấp mười thì phần tăng thêm của EAT cũng gần gấp mười [C-S21-009] [C-S21-013]. Câu hỏi vận hành không phải làm sao hết fault mà là giữ p đủ thấp.

### Khi working set vượt RAM, mỗi lần thay trang lại nuôi một fault khác

Thrashing là trạng thái hệ dành phần lớn thời gian cho page fault và chuyển trang thay vì làm việc hữu ích; nó xảy ra khi tổng working set của các process vượt quá bộ nhớ vật lý [C-S21-004]. Định nghĩa đó chứa sẵn cơ chế tự khuếch đại: khi working set lớn hơn RAM, mỗi page fault buộc đẩy một trang đang hoạt động ra đĩa, và trang bị đẩy đi ấy sớm được truy cập lại nên sinh thêm fault mới [C-S21-005]. Hệ rơi vào vòng lặp thay trang, CPU gần như không làm việc hữu ích và độ trễ tăng vọt [C-S21-005]. Đây là câu trả lời cho câu hỏi trung tâm: working set vượt RAM không chỉ làm chậm tuyến tính mà tạo vòng phản hồi dương.

Linux thu hồi bằng hai chế độ, và chế độ đang chạy giải thích hình dạng độ trễ. kswapd chạy nền khi số trang trống chạm low watermark; direct reclaim chạy đồng bộ trong ngữ cảnh cấp phát khi chạm min watermark, và ở đó tác vụ xin bộ nhớ bị chặn cho tới khi thu hồi đủ trang [C-S21-006]. Khi áp lực nhẹ, chi phí rơi vào daemon nền; khi nặng, nó rơi vào chính tác vụ đang cần bộ nhớ, nên độ trễ là phân trang cộng thời gian chờ thu hồi.

Vòng swap-out cụ thể gồm các bước: chọn trang lạnh trên LRU, unmap khỏi mọi page table, cấp swap slot, ghi ra thiết bị swap, cập nhật PTE thành swap entry rồi giải phóng khung trang; chiều ngược lại, do_swap_page đọc trang về và giải phóng slot khi hết người dùng [C-S21-007]. Mỗi vòng như vậy là ít nhất một lần ghi và một lần đọc đĩa cho cùng một trang, nên chi phí của thrashing không nhân theo số process mà theo số lần di chuyển trang. Khi thu hồi không đủ, kernel chuyển sang phương án cuối: **OOM killer** chọn một tác vụ để hủy nhằm cứu phần còn lại của hệ thống thay vì để toàn hệ treo [C-S21-008].

### Page replacement policy quyết định hit rate, và không chính sách nào là LRU chính xác

Chính sách thay trang là nơi lý thuyết và thực tế lệch nhau rõ nhất. Với thuật toán không có stack property như FIFO, thêm khung trang có thể làm tăng số page fault: Belady's anomaly, với chuỗi tham chiếu 1,2,3,4,1,2,5,1,2,3,4,5 cho 9 fault với 3 khung nhưng 10 fault với 4 khung [C-S21-020]. Điều này cho thấy thêm bộ nhớ không tự động cải thiện hit rate; kết quả phụ thuộc thuộc tính của chính sách.

Chi phí của một quyết định thay trang còn phụ thuộc trang bị chọn là sạch hay bẩn. Trang sạch rẻ hơn trang bẩn vì trang bẩn cần cả ghi ra lẫn đọc vào; swappiness điều chỉnh mức ưu tiên anonymous so với file cache, còn zswap/zram nén trang trong RAM để giảm I/O swap đổi lấy CPU và RAM [C-S21-014].

Trong kernel thật, không hệ nào cài LRU chính xác; cả Linux và FreeBSD đều xấp xỉ nó. Linux thu hồi theo chính sách toàn cục trên các danh sách LRU active/inactive với kswapd chạy nền và direct reclaim đồng bộ, còn FreeBSD dùng pageout daemon và các hàng đợi trang [C-S21-024]. Chi tiết ở hai hệ: Windows định nghĩa working set là tập trang đang resident và phân biệt hard fault (đọc từ pagefile hoặc mapped file) với soft fault (trang đã ở RAM, ví dụ ở working set process khác, transition hoặc readahead), còn FreeBSD quản lý trang vật lý theo hàng đợi wired/active/inactive/cache/free và dùng pageout daemon để cân bằng, làm sạch trang bẩn [C-S21-023].

Vì xấp xỉ LRU là điểm nghẽn lâu dài, Linux đã thử thay nó: MGLRU merge từ kernel 6.1 (cuối 2022) nhưng tới 2026 vẫn chưa thay thế LRU cổ điển, còn zswap (3.11, 2013) và zram (mainline 3.14, 2014) lo phần nén trong RAM [C-S21-022]. Đây là vòng lặp ý tưởng cũ: Denning (1968) đề xuất working set model và balance set như cơ chế chống thrashing dựa trên locality, sau khi overlays và swapping toàn process nhường chỗ cho demand paging [C-S21-021].

### Thrashing đọc qua chỉ số nào thay vì nhìn %CPU

Câu hỏi thứ ba là câu hỏi vận hành: thrashing biểu hiện qua những chỉ số nào. Ba lớp bằng chứng bổ sung nhau. Lớp đếm fault: minflt/majflt trong `/proc/<pid>/stat`, si/so của vmstat, pswpin/pswpout trong `/proc/vmstat` [C-S21-010]. Lớp tải I/O và kernel: thrashing biểu hiện qua swap I/O cao, thời gian kernel (sy) và chờ I/O (wa) cao [C-S21-011]. Lớp áp lực: PSI memory đo mức stall và dòng full thể hiện lúc mọi task không idle cùng chờ bộ nhớ, trạng thái mà kernel mô tả là thrashing khi kéo dài [C-S21-011]. Chỉ nên kết luận khi đối chiếu đủ các lớp, vì mỗi lớp một mình đều có cách giải thích khác.

Hai bẫy chẩn đoán hay gặp đều do đọc sai tín hiệu. Bẫy thứ nhất là vòng xoáy scheduler: CPU utilization thấp khiến long-term scheduler nạp thêm process, nhưng nếu lý do là các process đang chờ trang thì nạp thêm càng làm thrashing nặng hơn; cách chữa ngược lại là giảm mức đa chương trình, tạm swap out bớt process [C-S21-017]. Bẫy thứ hai là kết luận thiếu CPU khi chỉ nhìn CPU thấp, bỏ qua việc process bị chặn ở trạng thái D (chờ đĩa không ngắt được) do page wait; cần đối chiếu majflt, swap I/O và PSI trước khi kết luận [C-S21-018].

Bẫy thứ ba nằm ở cấu hình: swap readahead. Đọc trước nhiều trang khi swap-in giúp ích khi truy cập tuần tự nhưng với workload ngẫu nhiên lại tăng I/O và đẩy trang hữu ích ra ngoài; page-cluster điều chỉnh mức readahead [C-S21-019]. Cùng một tham số có thể tối ưu cho workload này và là thuốc độc cho workload khác, nên điều chỉnh phải dựa trên mẫu truy cập đo được, không dựa trên mặc định.

### Thêm RAM, nén, hay thu hồi chủ động: quyết định theo p chứ không theo cảm giác

Đánh đổi cốt lõi của demand paging là chấp nhận chi phí một lần fault để chạy được nhiều chương trình với working set lớn hơn RAM; nó chỉ đáng khi tỉ lệ fault đủ thấp vì chi phí trung bình tăng tuyến tính theo p nhân thời gian fault [C-S21-013]. Vì p phụ thuộc working set và lượng RAM, mua thêm RAM hay chấp nhận overcommit là quyết định về p kỳ vọng, không phải dung lượng danh nghĩa. Với máy cá nhân, chạy ở vùng overcommit nhẹ thường không đáng vì paging chậm hơn nhiều so với mua thêm RAM; khi cần thu hồi chủ động, ứng dụng có thể gợi ý kernel bằng MADV_COLD/MADV_PAGEOUT thay vì chờ áp lực bộ nhớ [C-S21-016].

Khi không thể thêm RAM, các lựa chọn còn lại đổi một tài nguyên lấy tài nguyên khác. mlock/mlockall khóa trang trong RAM để tránh paging, đổi lại giảm lượng bộ nhớ có thể thu hồi và bị giới hạn bởi RLIMIT_MEMLOCK; khóa không kế thừa qua fork và bị gỡ khi exec [C-S21-015]. zswap/zram đổi CPU và RAM lấy I/O swap ít hơn [C-S21-014]. Backing store cũng khác: Linux dùng swap partition/file (kèm zswap/zram), Windows dùng pagefile.sys với commit limit bằng RAM cộng các page file, FreeBSD dùng swap partition/file, khuyến nghị cũ khoảng 2 lần RAM, hỗ trợ swap qua NFS [C-S21-025]. Cùng gọi là swap nhưng hợp đồng cam kết khác nhau nên kích thước swap không mang cùng ý nghĩa ở cả ba hệ.

## Bảng so sánh hoặc ma trận

Bảng: Cách đối phó khi working set vượt RAM.

| Cách | Cơ chế | Đánh đổi | Khi nào hợp lý |
|---|---|---|---|
| Demand paging mặc định | Nạp trang khi cần, LRU xấp xỉ [C-S21-002] [C-S21-024] | Chi phí tỉ lệ p, thrashing khi p lớn [C-S21-013] | Working set vừa RAM, p thấp [C-S21-013] |
| Thêm RAM | Tăng số khung, giảm p [C-S21-013] | Chi phí tiền; không giúp nếu chính sách kém [C-S21-020] | Máy cá nhân thấy majflt và swap I/O cao [C-S21-016] |
| zswap/zram | Nén trang trong RAM trước khi ghi swap [C-S21-014] | Đổi CPU và RAM lấy I/O swap [C-S21-014] | Swap I/O nghẽn, CPU còn dư [C-S21-014] |
| mlock | Ghim trang trong RAM [C-S21-015] | Giảm bộ nhớ thu hồi được, giới hạn RLIMIT_MEMLOCK [C-S21-015] | Trang realtime/bảo mật không được paging [C-S21-015] |
| MADV_COLD/PAGEOUT | Chủ động gợi ý kernel thu hồi [C-S21-016] | Phải biết trang nào lạnh; thu hồi sai tăng fault [C-S21-016] | Ứng dụng tự biết vùng ít dùng [C-S21-016] |
| MGLRU min_ttl_ms | Giữ working set N ms trước khi evict [C-S21-012] | Jank so với nguy cơ OOM sớm [C-S21-027] | Chặn evict trang vừa dùng; mặc định tắt [C-S21-012] |

Tiêu chí quyết định là đang thiếu tài nguyên nào: nếu p cao vì ít RAM thì thêm RAM giảm p trực tiếp, nhưng nếu p cao vì chính sách tồi thì thêm RAM có thể không giúp [C-S21-020] [C-S21-013]; nếu I/O swap là điểm nghẽn thì nén trang rẻ hơn [C-S21-014]; và nếu cần vùng nhớ không bao giờ paging thì mlock phải tính vào ngân sách bộ nhớ [C-S21-015].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất là thrashing có thể xảy ra mà không process nào chiếm CPU: khi mọi tác vụ chờ trang, CPU idle và chỉ số duy nhất còn bình thường là %CPU thấp, tín hiệu dễ bị đọc ngược [C-S21-018]. Rủi ro thứ hai là phản ứng cấu hình sai: nạp thêm process khi CPU thấp làm vòng phản hồi dương mạnh hơn [C-S21-017], còn tinh chỉnh swap readahead theo cảm giác có thể tăng I/O ngẫu nhiên [C-S21-019]. Rủi ro thứ ba là tin swap là phần mở rộng của RAM: vòng swap-out/swap-in có ít nhất một ghi và một đọc cho cùng trang [C-S21-007], nên swap chỉ mua thời gian trước khi OOM killer can thiệp [C-S21-008]. Về bằng chứng, nhiều claim dựa trên bài giảng T2 (CS111, MIT, UCSD) và tài liệu T3 (kernel-internals.org); EAT 110 ns là minh họa tính toán, không phải đo trên hệ thật [C-S21-009], và trạng thái MGLRU chỉ là ảnh chụp as_of 2026-12 [C-S21-022]. Các mốc lịch sử BSD/Windows và hiệu quả `min_ttl_ms` cần đo trên workload thật.

## Điều chỉnh nhận thức

Nhận thức dễ mắc là thrashing chỉ là chậm do swap; nó là vòng phản hồi dương giữa fault và thay trang, nên giảm số process quan trọng hơn tăng tốc từng process [C-S21-004] [C-S21-005] [C-S21-017]. Nhận thức thứ hai là LRU chính xác chỉ có trong sách giáo khoa: Linux và FreeBSD đều xấp xỉ LRU, và FIFO có thể tệ đi khi thêm khung [C-S21-020] [C-S21-024]. Nhận thức thứ ba là MGLRU chưa phải lời giải đã ngã ngũ: nó vẫn là alternative LRU có kill switch, chưa chứng minh tốt hơn LRU cổ điển trên mọi workload, và thảo luận năm 2026 nêu vấn đề cân bằng reclaim giữa anonymous và file-backed, swappiness không còn tác dụng như mong đợi, metric khác biệt gây khó cho OOM daemon userspace, cùng đề xuất loại bỏ MGLRU [C-S21-026]. Câu hỏi vẫn mở: chống thrashing vẫn dựa trên heuristic (`min_ttl_ms` đánh đổi jank lấy nguy cơ OOM sớm), working set estimation và proactive reclaim vẫn thử nghiệm qua debugfs, còn PSI chỉ đo pressure và hành động thuộc userspace [C-S21-027].

## Cơ chế chi tiết

Bước một hỏi page fault được xử lý qua những bước nào. Chuỗi là trap, tìm khung, nạp từ backing store hoặc zero-fill, cập nhật page table rồi chạy lại lệnh [C-S21-001] [C-S21-002]; loại trang quyết định fault nhẹ hay nặng [C-S21-003] [C-S21-010].

Bước hai hỏi page replacement policy ảnh hưởng hit rate ra sao. Chính sách quyết định trang nào bị đẩy đi, nên quyết định fault nào quay lại; FIFO cho thấy thêm khung có thể tăng fault [C-S21-020], Linux và FreeBSD đều xấp xỉ LRU [C-S21-024], còn chi phí mỗi quyết định phụ thuộc trang sạch hay bẩn [C-S21-014].

Bước ba hỏi thrashing biểu hiện qua những chỉ số nào. Nó biểu hiện ở swap I/O cao, sy và wa cao, PSI memory full kéo dài [C-S21-011], cùng majflt và pswpin/pswpout [C-S21-010]; vì các chỉ số này cũng xuất hiện khi chỉ chờ I/O, cần đối chiếu trạng thái D trước khi kết luận [C-S21-018].
