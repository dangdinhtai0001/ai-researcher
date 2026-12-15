# S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm

## Mục tiêu học
- Xác định được nghẽn bộ nhớ qua PSI và bộ đếm reclaim thay vì chỉ nhìn cột free.
- Đọc đúng MemAvailable, VmRSS và VmSwap để không bỏ sót swap-in.
- Phân biệt được OOM do cgroup với OOM toàn hệ thống và chọn hành động tương ứng.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung một két nước có bồn phụ. Mực nước chính (free) trông thấp không có nghĩa là sắp cạn: bồn phụ chứa nước dự trữ có thể xả về khi cần, giống page cache có thể bị thu hồi. Thứ thực sự làm hỏng hệ không phải mực nước mà là áp lực: ống dẫn bị nghẹt đến mức mỗi lần mở vòi đều phải chờ bơm, và đó chính là điều PSI đo. Khi van xả khẩn cấp phải cắt bớt một đường ống, đó là OOM killer. Page fault storm là cảnh mỗi lần mở vòi lại phải chạy đi bơm nước từ hồ dự trữ.

## Cơ chế chi tiết

### Ba triệu chứng, một họ vấn đề

Nghẽn bộ nhớ là khi cấp phát hoặc chạm trang phải chờ reclaim/swap; OOM là trạng thái không còn bộ nhớ cấp được (kể cả swap) buộc kernel phải giết tiến trình; page fault storm là khi tần suất lỗi trang tăng vọt khiến CPU dồn thời gian xử lý fault thay vì làm việc hữu ích [C-S38-001]. Ba hiện tượng này tạo thành một thang: chậm (chờ reclaim), rất chậm (fault storm), và chết (OOM). Chẩn đoán tốt là xác định hệ đang ở nấc nào trước khi chọn hành động.

### PSI: đo áp lực thay vì đo mực nước

PSI đo áp lực qua /proc/pressure/{cpu,memory,io}: dòng `some` là tỷ lệ thời gian có ít nhất một task bị stall trên tài nguyên, dòng `full` là khi mọi task không idle đều stall. Các tỷ lệ avg10/avg60/avg300 và total (µs) cho biết mức độ và thời lượng stall, và có thể đặt trigger theo ngưỡng rồi poll [C-S38-002]. Vì `some` chỉ cần một task bị chặn, nó nhạy với sự cố cục bộ; `full` chặt hơn và gần với trạng thái cả hệ mất năng lực phục vụ. Với bộ nhớ, `full` đáng lo hơn nhiều so với `some` tăng nhẹ, vì reclaim đồng bộ chặn cả tiến trình đang cấp phát.

### Reclaim: kswapd và direct reclaim

Reclaim diễn ra bất đồng bộ khi kswapd được đánh thức lúc chạm low watermark, và đồng bộ (direct reclaim) khi cấp phát chạm min watermark khiến tác vụ gọi cấp phát bị chặn. /proc/meminfo, /proc/vmstat và free hiển thị các bộ đếm liên quan (bộ nhớ khả dụng, cache, swap, fault) để theo dõi áp lực này [C-S38-003] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Đọc thực dụng: nếu pgscan_direct tăng nhanh và pgsteal tăng theo, ứng dụng đang tự làm reclaim thay vì để kswapd làm nền; đó là lúc độ trễ cấp phát bắt đầu phụ thuộc vào tốc độ đĩa.

### free và MemAvailable

Page cache dùng bộ nhớ nhàn rỗi để cache dữ liệu tệp và có thể thu hồi khi cần, nên `free` thấp không hẳn là thiếu bộ nhớ; MemAvailable (cột available của free) ước lượng bộ nhớ còn dùng được cho ứng dụng mới mà không phải swap, nên cache lớn đánh đổi lấy đáp ứng I/O nhanh hơn so với việc chờ không dùng [C-S38-006]. Quy tắc thực hành: theo dõi available và PSI cho câu hỏi có áp lực không, dùng free chỉ để hiểu bức tranh cache; một con số free thấp trên máy khỏe mạnh là dấu hiệu cache đang làm việc tốt, không phải sự cố.

### Overcommit và ảo tưởng malloc thành công

Linux theo chiến lược cấp phát lạc quan (overcommit): malloc trả về non-NULL không bảo đảm bộ nhớ thật sự sẵn có, và nếu hệ hết bộ nhớ thì một hoặc nhiều tiến trình có thể bị OOM killer giết thay vì malloc thất bại sớm [C-S38-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Hệ quả thiết kế: không thể dựa vào kiểm tra NULL để phát hiện thiếu bộ nhớ; phải giới hạn bằng cgroup, theo dõi PSI, và giữ chỗ cho đường xử lý khẩn cấp.

### OOM killer chọn ai?

OOM killer chọn task dựa trên oom_score (0..1000; 0 nghĩa là không bao giờ kill, 1000 là luôn kill) cộng với oom_score_adj (-1000..+1000); ps hiển thị hai cột oom và oomadj để quan sát giá trị này [C-S38-004] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Vì điểm dựa trên mức dùng bộ nhớ, tiến trình giữ nhiều trang nhất thường là nạn nhân; muốn bảo vệ dịch vụ quan trọng, đặt oomadj âm cho nó, và đặt dương cho job có thể chạy lại.

### OOM trong cgroup và OOM toàn hệ

OOM do cgroup xảy ra khi tiến trình vượt memory.max của cgroup (memory.high chỉ throttle kèm áp lực reclaim chứ không kill), phạm vi kill giới hạn trong cgroup và memory.oom.group cho phép kill cả nhóm; OOM toàn hệ thống xảy ra khi cả máy cạn bộ nhớ và OOM killer chọn nạn nhân theo oom_score toàn cục [C-S38-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Phân biệt này quyết định cách điều tra: OOM cgroup là câu hỏi về giới hạn và mức dùng của một nhóm, còn OOM toàn hệ là câu hỏi về tổng cầu trên toàn máy và chính sách ưu tiên giữa các dịch vụ.

### RSS không kể phần đã swap

Đọc RSS/VmRSS không thấy phần đã bị swap ra: /proc/pid/status tách VmRSS (đang resident) và VmSwap (anonymous private đã swap out), còn RSS của ps bỏ qua page table, kernel stack và task_struct. Vì vậy một tiến trình có RSS nhỏ vẫn có thể đang gây swap-in và độ trễ lớn [C-S38-008] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Khi tổng VmSwap của các tiến trình tăng và PSI memory tăng theo, hệ đang thrashing chứ không phải chỉ thiếu một chút RAM.

### Gợi ý reclaim từ ứng dụng

Ứng dụng có thể chủ động gợi ý reclaim qua madvise: MADV_COLD đánh dấu trang nguội để dễ bị reclaim, MADV_PAGEOUT thu hồi trang (swap out anonymous hoặc writeback trang file), MADV_FREE trì hoãn giải phóng đến khi có áp lực bộ nhớ; đây là các cách đánh đổi giữa độ trễ trước mắt và dung lượng đệm [C-S38-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Dùng đúng, chúng biến áp lực bộ nhớ từ bất ngờ thành kế hoạch: báo trước cho kernel biết vùng nào ít giá trị, để reclaim đỡ phải quét mù.

### Lịch sử ngắn

Quản lý bộ nhớ tiến hóa từ swapping cả chương trình (thập niên 1960) sang paging theo trang với Ferranti Atlas (1962) và demand paging; trên Linux, OOM killer nhận biết cgroup từ 4.19, PSI được merge vào 4.20, cgroup v2 có từ 4.5 (2016) và được Fedora 31 dùng mặc định năm 2019 [C-S38-009] (chưa xác minh: nguồn hiện có chỉ là T3). Xu hướng chung là chuyển từ giới hạn toàn máy sang giới hạn theo nhóm và từ đo mực nước sang đo áp lực.

### Vấn đề còn mở

Quản lý bộ nhớ đa tenant vẫn là vấn đề mở: cgroup giới hạn theo cây nhưng việc chia sẻ giữa page cache và anonymous memory, chọn nạn nhân OOM và phản ứng với áp lực không đều giữa các tenant cần chính sách tinh chỉnh; tài liệu memory management của kernel thừa nhận còn phần chưa đầy đủ, và đặt memory.min quá cao có thể dẫn tới OOM liên tục [C-S38-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: một container đặt memory.max = 2 GiB, chạy 8 worker. Trình tự đọc số liệu nên như sau. Đầu tiên `cat /proc/pressure/memory`: giả sử thấy some avg60 = 25% và full avg60 = 10%; nghĩa là có thời điểm các task bị chặn vì bộ nhớ chứ không chỉ chậm nhẹ [C-S38-002]. Tiếp theo `free -m`: free chỉ còn 60 MiB nhưng available còn 300 MiB; chưa thể kết luận hết RAM vì page cache có thể thu hồi [C-S38-006]. Sau đó đọc /proc/vmstat: nếu pgscan_direct tăng nhanh, ứng dụng đang tự reclaim đồng bộ và độ trễ cấp phát phụ thuộc đĩa [C-S38-003] (chưa xác minh).

Tiếp tục khoanh vùng theo tiến trình: đọc /proc/<pid>/status cho thấy một worker có VmRSS chỉ 50 MiB nhưng VmSwap 400 MiB; nhìn RSS thì tưởng nhẹ nhưng thực tế đang swap-in liên tục [C-S38-008] (chưa xác minh). Nếu cuối cùng OOM xảy ra, xem dmesg để biết nạn nhân và điểm oom; giả sử một job batch có oomadj = +500 bị giết trong khi database có oomadj = -900 sống sót [C-S38-004] (chưa xác minh). Đó là hành vi đúng của chính sách, nên nếu job batch quan trọng thì cần sửa oomadj hoặc giới hạn cgroup, chứ không phải tăng RAM mù quáng.

Cuối cùng, ghi lại các ngưỡng đã đọc (PSI, available, pgscan_direct, VmSwap) để lần sau so sánh được: cùng một container, cùng workload, chỉ đổi một tham số như memory.high hoặc madvise. Nếu PSI memory giảm mà available không giảm, thay đổi đó có lợi. Đừng dùng free làm chỉ số chính, vì page cache có thể làm nó dao động mạnh mà không phản ánh áp lực thật [C-S38-006].

## Sai lầm thường gặp
- Kết luận thiếu RAM từ cột free thấp: page cache có thể thu hồi, phải đọc available và PSI [C-S38-006].
- Đọc RSS rồi bỏ qua VmSwap: tiến trình nhỏ vẫn có thể gây swap-in và độ trễ lớn [C-S38-008] (chưa xác minh).
- Tin rằng malloc thành công nghĩa là đã có bộ nhớ: overcommit có thể giết tiến trình sau đó [C-S38-005] (chưa xác minh).
- Đặt memory.min quá cao: giữ bộ nhớ không thể reclaim có thể dẫn tới OOM liên tục [C-S38-011] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: PSI dòng `some` và `full` khác nhau thế nào? Đáp án: some là tỷ lệ thời gian có ít nhất một task stall; full là khi mọi task không idle đều stall [C-S38-002].
2. Vận dụng: free thấp nhưng available cao, kết luận gì? Đáp án: phần lớn bộ nhớ đang là page cache có thể thu hồi, chưa chắc thiếu bộ nhớ [C-S38-006].
3. Vận dụng: VmRSS nhỏ nhưng VmSwap lớn, nghĩa là gì? Đáp án: tiến trình đã bị swap out nhiều, đọc RSS sẽ đánh giá thấp áp lực nó gây ra [C-S38-008] (chưa xác minh).
4. Nhớ lại: memory.high khác memory.max thế nào? Đáp án: high chỉ throttle kèm áp lực reclaim; max mới là ngưỡng dẫn tới OOM trong cgroup [C-S38-010] (chưa xác minh).

## Đọc thêm
- Memory management concepts — https://docs.kernel.org/admin-guide/mm/concepts.html
- Pressure Stall Information — https://docs.kernel.org/accounting/psi.html
- Control Group v2 — https://docs.kernel.org/admin-guide/cgroup-v2.html
- free(1) — https://man7.org/linux/man-pages/man1/free.1.html
