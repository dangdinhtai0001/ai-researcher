# S22 — Working set, RSS/PSS/USS, memory pressure, OOM

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra điều gì xảy ra khi working set của tất cả process vượt bộ nhớ vật lý: hệ chuyển sang thrashing. Nhưng kết luận đó chỉ dùng được khi đo đúng. Một process báo 400 MB RSS hiếm khi đang chiếm đúng 400 MB RAM: con số phụ thuộc nó chia sẻ bao nhiêu trang với process khác, page cache có bị tính nhầm không, và kernel đã cập nhật bộ đếm hay chưa. Nhánh này đi qua ba lớp của câu hỏi: các chỉ số bộ nhớ process khác nhau ở đâu, chúng bỏ sót gì ở cấp hệ thống, và làm sao nhận ra memory pressure đang đẩy hệ về phía OOM trước khi OOM xảy ra.

## Câu hỏi của nhánh

Khi một process báo vài trăm MB RSS, con số đó nói lên điều gì về lượng RAM thực sự nó đang dùng, và chỉ số nào mới cho biết hệ đang chịu memory pressure thay vì chỉ đơn giản là đã dùng nhiều bộ nhớ?

## Cơ chế chi tiết

### RSS, PSS và USS khác nhau ở cách chia trang chia sẻ thế nào?

**RSS** (resident set size) là số trang của process hiện nằm trong RAM vật lý, bằng RssAnon + RssFile + RssShmem, không tính trang chưa nạp và trang đã swap; vì kernel cập nhật nó bất đồng bộ để giữ khả năng mở rộng, giá trị trong `/proc` có thể không chính xác [C-S22-002]. Điểm cốt lõi: RSS không phân biệt trang riêng với trang chia sẻ. Khi một trang vật lý được ánh xạ vào nhiều process - thư viện chia sẻ, trang copy-on-write sau fork, shmem - mỗi process đều đếm trọn trang đó [C-S22-006].

**PSS** (proportional set size) sửa đúng điểm đó bằng cách chia mỗi trang cho số process đang ánh xạ nó: 1000 trang riêng cộng 1000 trang chia sẻ với một process khác cho PSS = 1500, còn USS (unique set size) chỉ là phần trang riêng mà chỉ process đó ánh xạ [C-S22-003]. Hệ quả: cộng PSS trên toàn hệ phản ánh đúng hơn lượng bộ nhớ vật lý thực sự được dùng, trong khi cộng RSS không có tính chất đó [C-S22-007]. Khái niệm working set mà Windows dùng là tập trang trong không gian địa chỉ ảo được tham chiếu gần đây, gồm cả chia sẻ lẫn riêng tư, với min/max do hệ thống quản lý cho từng process [C-S22-001]; tức Windows nhìn theo tập tham chiếu, còn Linux phơi từng ánh xạ với Rss/Pss/Shared/Private trong smaps để quy chi phí chia sẻ chính xác hơn [C-S22-026].

### Page cache được tính vào ai?

RSS bao gồm RssFile, tức các trang file-backed đang thường trú của process, và đó thường chính là page cache được ánh xạ vào không gian địa chỉ. Nhưng phần lớn page cache của file là có thể thu hồi, nên MemAvailable mới là ước lượng bộ nhớ còn dùng được cho ứng dụng mới mà không cần swap, khác MemFree [C-S22-009]. Nói cách khác: page cache nằm trong các bộ đếm của hệ thống và có thể nằm trong RSS của process đã mmap file, nhưng nó là bộ nhớ reclaimable chứ không phải bộ nhớ bị chiếm hữu vĩnh viễn.

RSS cũng bỏ sót những gì không thuộc không gian địa chỉ người dùng: page table, kernel stack, thread_info và task_struct (thường ít nhất khoảng 20 KiB mỗi process), trong khi cgroup memory.stat theo dõi riêng slab, pagetables, kernel stack và page cache [C-S22-008]. Vì vậy câu hỏi "bộ nhớ còn lại của ai" được trả lời tốt hơn ở cấp cgroup: `memory.current` cho tổng mức dùng của cgroup và cây con, `memory.events` đếm max/oom/oom_kill/oom_group_kill, còn `memory.pressure` cho PSI của riêng cgroup đó [C-S22-011].

### OOM killer chọn nạn nhân theo tiêu chí gì?

OOM là trạng thái kernel không thu hồi được đủ bộ nhớ để tiếp tục; **OOM killer** chọn một task để hy sinh nhằm giữ phần còn lại của hệ hoạt động, và trong cgroup v2 tình huống này xảy ra khi mức dùng chạm `memory.max` mà không giảm được [C-S22-005]. Nạn nhân không được chọn ngẫu nhiên: `oom_score` (0..1000) và `oom_score_adj` điều chỉnh thứ tự bị chọn, `memory.oom.group` quyết định giết cả nhóm như một tác vụ không thể chia cắt, và adj = -1000 được miễn [C-S22-021].

Trước khi tới OOM, áp lực hiện ra qua memory pressure và các ngưỡng cgroup. PSI xuất tại `/proc/pressure/memory` dòng `some` (ít nhất một task bị chặn) và `full` (mọi task non-idle cùng bị chặn; lúc đó chu kỳ CPU bị lãng phí và hệ được coi là thrashing) kèm avg10/avg60/avg300 và total (µs) [C-S22-004]. `memory.high` chỉ throttle và ép reclaim chứ không gọi OOM killer, còn `memory.max` là giới hạn cứng [C-S22-016]; và cách xử lý overcommit quyết định OOM có xảy ra hay không: mặc định `overcommit_memory=0` tận dụng RAM tốt hơn nhưng có thể dẫn tới OOM kill, còn chế độ 2 ngăn điều đó nhưng có thể từ chối bộ nhớ mà chương trình sẽ không thực sự dùng [C-S22-015].

## Phân tích chi tiết

### Tổng RSS vượt RAM thực là chuyện bình thường, không phải dấu hiệu hết bộ nhớ

Một ví dụ suy ra trực tiếp từ định nghĩa PSS: thư viện 100 MB được 10 process ánh xạ đóng góp 10 MB PSS cho mỗi process nhưng 100 MB RSS cho mỗi process, tức tổng RSS 1 GB so với 100 MB bộ nhớ vật lý thực [C-S22-010]. Điều này cho thấy phép cộng RSS không phải phép đo bộ nhớ mà là phép đo số trang được ánh xạ, đếm lặp theo từng ánh xạ [C-S22-006].

Phản chứng làm rõ ranh giới: nếu 10 process đó không chia sẻ thư viện mà mỗi process nạp bản sao riêng thì tổng RSS 1 GB mới tương ứng 1 GB vật lý; ngược lại nếu 100 process cùng ánh xạ một thư viện 100 MB thì tổng RSS là 10 GB trong khi vật lý vẫn chỉ 100 MB [C-S22-010]. Vì vậy quy tắc thực hành: dùng tổng PSS hoặc `memory.current` để trả lời câu hỏi cần bao nhiêu RAM, và chỉ dùng RSS để trả lời process đang chạm bao nhiêu trang [C-S22-007].

### Đọc RSS rẻ nhưng có thể sai, đọc PSS đắt nhưng nhất quán

RSS đọc rất rẻ nhưng có thể sai lệch và đếm trùng; PSS/USS phải quét smaps (chậm hơn nhiều), smaps_rollup gộp sẵn nên nhanh hơn smaps nhưng vẫn phải đi qua toàn bộ ánh xạ [C-S22-014]. Và vì RSS/statm được cập nhật bất đồng bộ để tăng khả năng mở rộng, coi chúng là số đo chính xác tuyệt đối là sai lầm; muốn chính xác phải quét smaps hoặc smaps_rollup [C-S22-018]. Khả năng đọc chi tiết này cũng không có từ đầu: smaps có từ Linux 2.6.14, RssAnon/RssFile/RssShmem từ 4.5, smaps_rollup từ 4.14 [C-S22-022].

Điều này cho thấy chọn chỉ số là chọn giữa tần suất và độ tin cậy: monitoring mỗi giây trên hàng nghìn process chỉ có thể đọc RSS, còn quyết định dung lượng hay điều tra một process cụ thể nên trả giá bằng smaps_rollup [C-S22-014]. Nếu đổi chiều - quét smaps mỗi giây - thì chi phí đo có thể lớn hơn thứ đang đo với process có nhiều ánh xạ. Cũng trong nhóm sai lầm này là dùng VmSize/VIRT như mức tiêu thụ bộ nhớ: đó là kích thước không gian địa chỉ ảo của code, data và stack, không phải phần thường trú, còn RSS mới là bộ nhớ thực đang giữ [C-S22-019].

### Bộ nhớ hệ thống không nằm hết trong tổng RSS của các process

RSS của các process không bao gồm page table, kernel stack và task_struct [C-S22-008], cũng không nói gì về slab hay page cache; trong khi cgroup memory.stat theo dõi riêng chính các thành phần đó, và `memory.current` tổng hợp mức dùng của cả cây cgroup [C-S22-008] [C-S22-011]. MemAvailable lại cộng phần page cache có thể thu hồi vào phần còn dùng được, nên một máy có MemFree thấp vẫn có thể khỏe [C-S22-009].

Điều này giải thích vì sao output `free` thấp không đồng nghĩa thiếu bộ nhớ: nếu page cache chiếm phần lớn và reclaimable thì MemAvailable vẫn cao, ngược lại MemAvailable thấp mới là dấu hiệu thật [C-S22-009]. Đó cũng là lý do bộ ba `memory.current`, `memory.events`, `memory.pressure` đáng đọc cùng nhau hơn là một con số duy nhất [C-S22-011].

### PSI trả lời câu hỏi mà utilization bỏ sót

PSI được Johannes Weiner đưa ra năm 2018 (tài liệu kernel ghi tháng 4/2018) để đo trực tiếp thời gian stall do tranh chấp tài nguyên thay vì chỉ nhìn utilization; LWN so sánh với load average: load average đếm số process đang chờ, còn PSI đo thời gian chờ thực tế [C-S22-023]. Hai dòng của nó khác nhau ở mức độ: `some` chỉ cần ít nhất một task bị chặn, còn `full` đòi mọi task non-idle cùng bị chặn - và chính `full` là trạng thái thrashing [C-S22-004].

Điều này cho thấy hai máy cùng dùng 90% RAM có thể khác nhau hoàn toàn: máy có `full` cao đang thrash, máy có `some` thấp đang dùng bộ nhớ hiệu quả. Nếu đổi cách nhìn từ utilization sang stall time, câu hỏi nên thêm RAM hay giảm tải trở nên rõ hơn: utilization cao mà không stall thì chưa cần thêm bộ nhớ, còn stall cao ở utilization thấp chỉ ra tranh chấp hoặc reclaim chứ không hẳn là thiếu dung lượng [C-S22-023] [C-S22-004].

### OOM là điểm cuối của một chuỗi quyết định, không phải tai nạn ngẫu nhiên

Chuỗi đó bắt đầu từ chính sách overcommit: chế độ 0 cho phép cấp phát quá RAM thật nên OOM có thể xảy ra muộn, còn chế độ 2 từ chối trước [C-S22-015]. Ở cấp cgroup, `memory.high` chỉ throttle và ép reclaim, `memory.max` mới là giới hạn cứng dẫn tới OOM khi không giảm được mức dùng [C-S22-016]; và khi OOM xảy ra, kernel chọn task theo `oom_score`, `oom_score_adj` cùng `memory.oom.group` [C-S22-021].

Hệ quả là ai chết phần lớn nằm trong tầm cấu hình: đặt `oom_score_adj` phù hợp cho process quan trọng là biện pháp chủ động, còn để mặc định là để heuristic quyết định thay mình [C-S22-021]. Nhưng cấu hình không xóa hết bất định: chọn nạn nhân vẫn dựa trên heuristic (oom_score/badness) và hành vi dưới overcommit khó dự đoán, nên các hướng như thông báo userspace, kiểm soát theo cgroup hay `panic_on_oom` vẫn đang được tranh luận [C-S22-028]. Nếu đổi ngưỡng - ví dụ chỉ dùng `memory.high` thay vì `memory.max` - cgroup sẽ bị bóp chậm dần thay vì chết, tức đổi một sự kiện rõ ràng lấy một suy giảm âm thầm [C-S22-016].

### Cùng một câu hỏi bộ nhớ, ba hệ điều hành trả lời khác nhau

Windows gom trang chia sẻ lẫn riêng tư vào working set với min/max do hệ thống quản lý [C-S22-001] [C-S22-026]: mỗi lần CreateProcess hệ thống đặt trước working set tối thiểu, ứng dụng đọc hiện tại và đỉnh qua GetProcessMemoryInfo và có thể yêu cầu min/max qua SetProcessWorkingSetSize [C-S22-012]. Linux thay vì một working set duy nhất lại phơi từng ánh xạ với Rss/Pss/Shared/Private trong smaps [C-S22-026]. FreeBSD quản lý trang vật lý theo hàng đợi trạng thái wired/active/inactive/cache/free với pageout daemon tái cân bằng LRU [C-S22-027]; một trang truy cập lại khi còn trong hàng đợi tạo reactivation fault rẻ hơn nhiều so với nạp lại từ đĩa [C-S22-013].

Điều này cho thấy ba hệ thống cùng trả lời câu hỏi process đang dùng bao nhiêu bộ nhớ nhưng ở ba lớp khác nhau: Windows quản lý tập tham chiếu như một đại lượng có thể điều chỉnh, Linux đo chi tiết từng ánh xạ và nhóm theo cgroup, FreeBSD quản lý trang vật lý theo hàng đợi LRU. Nếu đổi hệ điều hành, cùng một con số RSS sẽ không còn nghĩa giống nhau - vì định nghĩa working set và đơn vị đo khác nhau [C-S22-026] [C-S22-027].

## Bảng so sánh hoặc ma trận

Bảng: Ba chỉ số bộ nhớ process theo cách xử lý trang riêng và trang chia sẻ.

| Tiêu chí | RSS | PSS | USS |
|---|---|---|---|
| Trang riêng của process | đếm đủ [C-S22-002] | đếm đủ [C-S22-003] | đếm đủ [C-S22-003] |
| Trang chia sẻ với k process khác | đếm đủ trong từng process [C-S22-006] | chia cho số process ánh xạ [C-S22-003] | không đếm [C-S22-003] |
| Cộng dồn trên toàn hệ | lớn hơn RAM thực [C-S22-006] | xấp xỉ RAM thực [C-S22-007] | chỉ phần riêng [C-S22-003] |
| Chi phí đọc | rẻ [C-S22-014] | đắt, quét smaps [C-S22-014] | đắt, quét smaps [C-S22-014] |
| Dùng cho | phát hiện xu hướng, cảnh báo | quyết định dung lượng | điều tra một process |

Tiêu chí quyết định là câu hỏi cần trả lời: nếu hỏi process nào chiếm nhiều thật thì đọc PSS; nếu hỏi deployment cần bao nhiêu RAM thì cộng PSS hoặc đọc `memory.current`; nếu chỉ cần cảnh báo tăng bất thường thì RSS đủ và rẻ nhất [C-S22-014] [C-S22-017].

## Điểm nghẽn & rủi ro

Rủi ro thực tế lớn nhất là ra quyết định dung lượng từ tổng RSS: vì trang chia sẻ bị đếm nhiều lần, cách này thổi phồng nhu cầu RAM và dẫn tới mua thừa hoặc đặt giới hạn cgroup sai [C-S22-017]. Rủi ro thứ hai là tin vào statm/RSS như số đo chính xác trong khi kernel cập nhật bất đồng bộ [C-S22-018], hoặc kết luận rò rỉ chỉ vì RSS tăng - RSS tăng có thể do page cache thu hồi được, allocator giữ lại hay THP [C-S22-020]. Rủi ro thứ ba nằm ở phía OOM: để OOM killer giết nhầm process quan trọng khi `oom_score_adj` không được đặt [C-S22-021], trong khi hành vi dưới overcommit vốn khó dự đoán [C-S22-015] và việc chọn nạn nhân vẫn là heuristic còn tranh luận [C-S22-028]. Cuối cùng bản thân số đo có sai số: PSI dựa trên refault và active list để tránh nhầm paging khởi động với thrashing, còn RSS vốn không chính xác do tối ưu khả mở rộng [C-S22-030].

## Điều chỉnh nhận thức

Điều phải sửa sau nhánh này là ấn tượng rằng RSS là bộ nhớ process dùng: RSS là số trang thường trú được ánh xạ bởi process, đếm trùng phần chia sẻ và bỏ sót phần kernel quy cho nó, nên nó trả lời câu hỏi process chạm bao nhiêu trang chứ không phải cần bao nhiêu RAM [C-S22-002] [C-S22-006] [C-S22-008]. Ấn tượng thứ hai phải sửa là OOM như một tai nạn: nó là điểm cuối của chuỗi overcommit, ngưỡng cgroup và điểm oom_score, tức phần lớn nằm trong tầm cấu hình [C-S22-005] [C-S22-015] [C-S22-021]. Câu hỏi còn mở là số đo nào đáng tin đến đâu: cơ chế thu hồi trang vẫn đang tiến hóa - MGLRU chia bộ nhớ thành các thế hệ theo tuổi trang, quét page table kèm bloom filter và dùng bộ điều khiển PID để tự sửa quyết định thu hồi [C-S22-025] [C-S22-029] (chưa xác minh: cả hai chỉ dựa trên một bài LWN T3) - và độ chính xác của PSI so với RSS vẫn là vấn đề được theo dõi [C-S22-030].
