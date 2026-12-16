# S40 — Case study tổng hợp: rò rỉ và nghẽn khi tải tăng

<!-- drp-meta: profile=report kind=synthesis -->

Chương này khép lại phần chẩn đoán của báo cáo. Sau khi đã đi qua vòng đời tiến trình và luồng, lập lịch, đồng bộ, bộ nhớ ảo, I/O và các lớp quan sát, câu hỏi còn lại là ghép các mảnh bằng chứng rời rạc thành một chuỗi nhân quả đủ chắc để sửa đúng chỗ. Ca nghiên cứu ở đây là một dịch vụ vừa rò rỉ tài nguyên vừa nghẽn khi tải tăng; chương đi theo ba bước: nhận diện dấu hiệu, lần theo chuỗi cạn pool đến tăng độ trễ, rồi kiểm tra bằng chứng trước khi kết luận nguyên nhân gốc [C-S40-001] [C-S40-002].

## Tóm tắt điều hành

Sự cố tải tăng hiếm khi là một nguyên nhân đơn: nó thường là chuỗi rò rỉ tài nguyên làm cạn pool, cạn pool làm tăng thời gian chờ, và thời gian chờ làm tăng retry khiến tải đến vượt năng lực phục vụ [C-S40-005] [C-S40-013]. Vì thế phép đo trung bình dễ đánh lừa: utilization 5 phút có thể che một đỉnh 100% kéo dài vài giây, và PSI ra đời để lượng hóa phần thời gian task bị chặn thay vì phần thời gian tài nguyên bận [C-S40-023] [C-S40-006].

Luận điểm: khi độ trễ tăng dần theo thời gian chạy, hãy nghi rò rỉ trước và nghẽn sau, nhưng chỉ kết luận nguyên nhân gốc khi có bằng chứng cho từng mắt xích: số tài nguyên tăng đơn điệu, pool bị chiếm bởi đối tượng chờ, và thời gian chặn tăng tương ứng. Nếu chỉ thấy triệu chứng ở tầng ngoài, mọi biện pháp chỉ đẩy giới hạn ra xa thêm một chút [C-S40-001] [C-S40-002].

## Cơ chế chi tiết

### Dấu hiệu nào phân biệt rò rỉ tiến triển với nghẽn tức thời?

Rò rỉ và nghẽn khác nhau ở dạng thời gian chứ không ở độ lớn. Rò rỉ tài nguyên là số tài nguyên một process đang giữ tăng liên tục theo thời gian chạy thay vì dao động quanh mức nền, nên đồ thị có xu hướng đơn điệu đi lên [C-S40-001]. Nghẽn là saturation: mức tài nguyên có việc dư phải chờ mà nó không phục vụ kịp, thường đo bằng độ dài hàng đợi hoặc thời gian chờ [C-S40-002]. Câu hỏi đầu tiên khi đọc đồ thị vì thế là: tài nguyên đang giữ tăng đơn điệu, hay chỉ thời gian chờ tăng trong khi mức sử dụng dao động?

Phân biệt này quan trọng vì PSI đo phần thời gian task bị chặn chứ không đo phần tài nguyên bận. Dòng `some` là phần thời gian có ít nhất một task bị chặn trên tài nguyên; dòng `full` là khi mọi task không idle đều bị chặn đồng thời, trạng thái được coi là thrashing; cả CPU, memory và I/O đều được theo dõi [C-S40-003]. Hệ quả là một rò rỉ nhỏ chưa gây chặn sẽ không hiện trên PSI, còn một nghẽn tức thời do burst sẽ hiện trên `full` dù tài nguyên không tăng.

Vì vậy nên kiểm tra đủ ba mặt cho từng tài nguyên: utilization, saturation và errors, kể cả tài nguyên phần mềm như thread pool, process/thread capacity và file descriptor capacity [C-S40-004] (chưa xác minh: mô hình USE chỉ được mô tả qua một nguồn T3). Khung này đặt rò rỉ và nghẽn cạnh nhau: rò rỉ làm tăng mức giữ tài nguyên, nghẽn làm tăng hàng đợi, còn lỗi như `EMFILE` là mắt xích thứ ba [C-S40-011].

Cạm bẫy đầu tiên là tin vào trung bình. Utilization báo theo trung bình 5 phút có thể che các đỉnh 100% kéo dài vài giây gây saturation, nên PSI phải dùng tổng stall time để bắt các đỉnh không hiện trong trung bình [C-S40-023]; một burst ngắn vẫn có thể gây saturation dù utilization trung bình trên khoảng dài rất thấp [C-S40-007] (chưa xác minh: chỉ một nguồn T3 mô tả nhận định này). Cùng lý do đó, PSI theo dõi cửa sổ 10, 60, 300 giây lẫn tổng thời gian chặn tuyệt đối [C-S40-006]. Điều rút ra: trung bình dùng để phát hiện xu hướng, còn tổng stall và đuôi phân phối dùng để xác nhận nghẽn.

### Cạn pool và tăng độ trễ liên hệ nhân quả thế nào?

Chuỗi nhân quả bắt đầu từ bộ nhớ. Khi rò rỉ đẩy mức dùng tới watermark, kernel chuyển từ thu hồi bất đồng bộ do kswapd làm sang direct reclaim; cấp phát bị dừng cho tới khi thu hồi đủ trang, nên độ trễ tăng theo mức cạn bộ nhớ chứ không theo tải tức thời [C-S40-005]. Đó là lý do một service trông bình thường về QPS vẫn chậm dần đều: chi phí nằm trên đường cấp phát chứ không trên đường xử lý.

Với thread pool, cơ chế tương tự nhưng đơn vị là thread. Ví dụ SRE: 10 server × 100 thread = 1000 thread; 1000 QPS với 100 ms mỗi request chỉ dùng 100 thread; nhưng khi 5% request kẹt tới deadline 100 giây, chúng chiếm 5000 thread nên frontend chỉ xử lý được 19,6% request với 80,4% lỗi [C-S40-012]. Điều này cho thấy cạn pool không cần tải tăng: chỉ cần một tỉ lệ nhỏ request giữ thread quá lâu.

Retry biến cạn pool thành vòng xoáy. Backend giới hạn 10.000 QPS nhưng frontend gửi 10.100 QPS thì 100 QPS bị từ chối và retry, mỗi giây lượng retry tăng 100 → 200 → 300 QPS [C-S40-013]. Retry không jitter có thể đồng bộ thành sóng tự khuếch đại, và retry ở nhiều tầng nhân lên theo tích số lần thử: 3 tầng × 4 lần thử là 64 lần tới database [C-S40-026]. Như vậy cùng một lượng người dùng, retry có thể nhân tải lên nhiều lần đúng lúc hệ yếu nhất.

Hàng đợi là nơi độ trễ tăng phi tuyến. Hàng đợi 10 lần số thread với 100 ms xử lý mỗi request khiến request gặp hàng đợi đầy mất khoảng 1,1 giây [C-S40-014]. Con số đó hòa lẫn với các request nhanh khi đọc mean latency, nên deadline quá dài so với mean cho phép một tỉ lệ nhỏ request không trả được chiếm hết thread pool mà nhìn mean không thấy vấn đề bimodal [C-S40-027].

Thread cũng rò rỉ như bộ nhớ: thread kết thúc mà không được join hay detach trở thành zombie thread còn giữ tài nguyên, đủ nhiều thì không tạo được thread hoặc process mới [C-S40-010]. Với fd, khi vượt giới hạn per-process, `accept()` trả `EMFILE`; khi bảng file toàn hệ thống đầy, trả `ENFILE` [C-S40-011]. Cạm bẫy: `RLIMIT_NPROC` làm `fork()` trả `EAGAIN`, rất dễ bị đọc thành hết bộ nhớ, còn vượt `RLIMIT_NOFILE` mới là `EMFILE` [C-S40-028].

### Bằng chứng nào đủ để xác nhận nguyên nhân gốc?

Bằng chứng đầu tiên phải là tăng trưởng riêng của process, không phải tổng RSS. `/proc/pid/smaps_rollup` gộp mọi mapping thành một entry tổng hợp từ Linux 4.14, hiển thị Rss, Pss và Private_Dirty, nhờ đó tách tăng trưởng của process khỏi thư viện chia sẻ [C-S40-008]. Khi cộng qua nhiều process, RSS đếm trùng trang chia sẻ, còn PSS chia trang theo tỉ lệ nên tổng không đếm trùng [C-S40-024].

Với fd, bằng chứng là phân loại chứ không phải số đếm. Mỗi entry `/proc/pid/fd` là symlink tới file thật: socket/pipe hiện `socket:[inode]`, còn fd không có inode như epoll, eventfd, inotify hiện `anon_inode:file-type`, nên biết được rò rỉ thuộc loại nào [C-S40-009]. Với thread, `/proc/pid/task/tid` chứa thông tin tương ứng cho từng thread, nên có thể đếm và soi từng thread thay vì cả process [C-S40-040].

Bằng chứng nhân quả mạnh hơn là tái tạo có kiểm soát. PSI cho đặt trigger: ghi `some 150000 1000000` vào `/proc/pressure/memory` tạo trigger 150 ms stall trong cửa sổ 1 giây [C-S40-016]. Với bộ nhớ, Memcheck định lượng rò rỉ theo loại (definitely lost, possibly lost, still reachable) thay vì một con số tổng [C-S40-017]; nhưng không phải mọi khối chưa free đều là rò rỉ, vì still reachable vẫn còn con trỏ trỏ tới và thường không phải vấn đề [C-S40-025].

Trần tài nguyên quyết định bằng chứng nào là quyết định. Ba hệ đặt trần ở vị trí khác nhau: Linux có `RLIMIT_NOFILE` per-process (`EMFILE`) bên cạnh trần hệ thống (`ENFILE`); FreeBSD có `kern.maxfiles` toàn hệ thống và `kern.maxfilesperproc`; Windows quản lý handle per-process với trần cứng 16.777.216 đo năm 2009, handle table lấy từ paged pool [C-S40-034]. Công cụ quan sát theo đó cũng khác: Linux qua `/proc/pid` và `/proc/pressure`; Windows qua Process Explorer và handle tracing bằng Application Verifier hoặc WinDbg `!htrace` [C-S40-035]. Ví dụ cực đoan của trần Windows: Testlimit đạt 16.711.680 handle trên hệ 64-bit vì mỗi page 4 KiB chứa 256 entry × 16 byte và page đầu dành cho metadata [C-S40-015].

Lịch sử giải thích vì sao bộ công cụ có hình dạng này. Giới hạn tài nguyên có từ 4.3BSD/SVr4, `RLIMIT_NOFILE` xưa tên `RLIMIT_OFILE`, và `accept()` xuất hiện từ 4.2BSD [C-S40-029]. PSI được thiết kế năm 2018 để lượng hóa thiệt hại do tranh chấp tài nguyên, rồi export qua `/proc/pressure` và các file `*_pressure` trong cgroup2 [C-S40-030]; OOM killer là chốt chặn cuối khi không thu hồi đủ bộ nhớ [C-S40-031]. Windows chuyển sang mô hình handle/object với handle là index trong handle table per-process [C-S40-032], còn FreeBSD quản trị bằng sysctl với `kern.maxfiles` và `kern.ipc.soacceptqueue` mặc định 128 [C-S40-033].

Cuối cùng, nguyên nhân gốc không phải mắt xích đứng đầu chuỗi nhìn thấy được. Khi nhiều tài nguyên cùng cạn, các kịch bản exhaustion nuôi lẫn nhau và tạo triệu chứng phụ trông như nguyên nhân gốc, nên chẩn đoán đầy đủ ngay trong lúc sự cố vẫn là vấn đề khó [C-S40-036]. Vì thế bằng chứng đủ là bằng chứng loại trừ được giả thuyết đối thủ: nếu gỡ một mắt xích mà chuỗi tái diễn ở chỗ khác, mắt xích đó là triệu chứng chứ không phải gốc.

## Trade-off

Mỗi lựa chọn trong ca này đều đánh đổi giữa nhìn thấy nhiều hơn và trả giá nhiều hơn. Công cụ càng chi tiết càng đắt: Memcheck với `--track-origins` giảm một nửa tốc độ và tăng ít nhất 100 MB bộ nhớ, đổi lấy khả năng truy nguồn giá trị chưa khởi tạo [C-S40-018]. Kích thước hàng đợi là đánh đổi giữa từ chối sớm và chịu tải bursty: hàng đợi nhỏ (≤ 50% số thread) giúp từ chối sớm khi không theo kịp, còn hàng đợi lớn tốn bộ nhớ và tăng độ trễ [C-S40-020].

Ở tầng chính sách bộ nhớ, overcommit buộc phải chọn: 0 là heuristic từ chối overcommit rõ ràng, 1 luôn cho phép tới khi hết bộ nhớ thật, 2 không bao giờ overcommit [C-S40-019]; swappiness 0–200 (mặc định 60) điều chỉnh chi phí tương đối giữa swap IO và paging filesystem, tức đánh đổi giữa bộ nhớ ẩn danh và page cache [C-S40-022]. Với fd, nâng soft limit tới hard limit là việc dễ, còn nâng hard limit cần `CAP_SYS_RESOURCE` và không được vượt `/proc/sys/fs/nr_open` [C-S40-021]. Quyết định thực dụng: khi chưa biết nguyên nhân, ưu tiên giữ headroom để không sập, nhưng ghi lại mọi lần nới trần vì đó là khoản nợ kỹ thuật.

## Khuyến nghị hành động

### Ngay lập tức

Đặt cảnh báo theo PSI thay vì utilization trung bình: theo dõi `some`/`full` cho CPU, memory và I/O trên cửa sổ ngắn, và đọc tổng stall thay vì trung bình 5 phút [C-S40-003] [C-S40-006] [C-S40-023]. Với process nghi rò rỉ, ghi lại fd theo loại qua `/proc/pid/fd`, RSS/PSS/Private_Dirty qua `/proc/pid/smaps_rollup`, và đếm thread qua `/proc/pid/task` trước khi khởi động lại [C-S40-008] [C-S40-009] [C-S40-040]. Đặt deadline request ngắn hơn nhiều so với mean latency chấp nhận được để thread bị giữ bởi request kẹt không chiếm hết pool [C-S40-027].

### Ngắn hạn

Giới hạn hàng đợi có chủ đích thay vì để không giới hạn, và chọn kích thước theo mục tiêu từ chối sớm hay chịu burst [C-S40-020]. Thêm jitter và retry budget, đồng thời tránh retry nhiều tầng chồng nhau [C-S40-026]. Kiểm tra `RLIMIT_NPROC` và `RLIMIT_NOFILE` trước khi kết luận hết bộ nhớ, vì `EAGAIN` từ `fork()` và `EMFILE` từ `accept()` chỉ ra hai loại cạn khác nhau [C-S40-028] [C-S40-011]. Nếu phải nới trần fd, nâng tới hard limit và ghi lại `/proc/pid/limits` [C-S40-021].

### Dài hạn

Sửa rò rỉ ở nguồn: fd phải đóng ở mọi nhánh lỗi, thread phải join hoặc detach [C-S40-010]. Chọn chính sách overcommit và swappiness có chủ đích thay vì để mặc định [C-S40-019] [C-S40-022]. Xây dựng kịch bản tái tạo kết hợp cả rò rỉ lẫn nghẽn để kiểm chứng bằng trigger PSI và leak summary có kiểm soát [C-S40-016] [C-S40-017].

## Câu hỏi mở / bước tiếp theo

Quy kết nguyên nhân gốc khi các tài nguyên nuôi lẫn nhau vẫn mở: exhaustion tạo triệu chứng phụ trông như nguyên nhân, nên chẩn đoán đầy đủ trong lúc sự cố còn khó [C-S40-036]. Cách phân loại rò rỉ cũng chưa tối ưu: tài liệu Memcheck tự nhận ánh xạ chín trường hợp con trỏ sang bốn loại leak, nhất là interior pointer, có thể còn cải thiện [C-S40-037]. USE tự nhận chỉ tìm bottleneck và lỗi, không giải quyết mọi vấn đề hiệu năng, nên cần phối hợp phương pháp dựa trên độ trễ [C-S40-038] (chưa xác minh: chỉ một nguồn T3). Chính sách overcommit vẫn phải chọn giữa từ chối sớm và rủi ro OOM vì không biết trước lượng bộ nhớ dùng thật [C-S40-039].

Bước tiếp theo cụ thể: dựng một ca tái tạo vừa rò rỉ vừa nghẽn và đo đồng thời PSI, fd theo loại, PSS và số thread trên cùng trục thời gian; đây là khoảng trống còn lại của chương vì hiện chưa có trace thật của một sự cố tổng hợp như vậy từ nguồn T1/T2. Khi có trace, tiêu chí xác nhận là chuỗi bằng chứng khớp thứ tự: tài nguyên tăng trước, stall tăng sau, và gỡ đúng mắt xích làm cả hai giảm.
