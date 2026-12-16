# S11 — Lập lịch đa nhân: load balancing, affinity, NUMA

<!-- drp-meta: profile=report kind=deep_dive -->

S10 khép lại ở câu hỏi tác vụ nào chạy trước trên một runqueue; khi máy có nhiều nhân, câu hỏi kế tiếp là tác vụ chạy ở đâu và dữ liệu của nó có nằm gần đó không. **CPU affinity** là thuộc tính per-thread: mặt nạ CPU xác định tập CPU mà thread được phép chạy, có thể đặt riêng cho từng thread trong thread group, kế thừa qua fork và giữ nguyên qua execve [C-S11-001]. **NUMA** chia bộ nhớ thành nhiều memory node với thời gian truy cập phụ thuộc vị trí CPU truy cập so với node bị truy cập [C-S11-002]. Nhánh này xem scheduler dùng hai ràng buộc đó để vừa giữ nhân bận đều vừa bảo toàn locality thế nào.

## Câu hỏi của nhánh

Khi một CPU quá tải còn CPU khác nhàn rỗi, scheduler quyết định migrate task hay giữ locality dựa trên những ràng buộc và số đo nào?

## Cơ chế chi tiết

Vì sao migrate task làm mất cache? Vì cache và TLB đã nóng trên CPU cũ không đi theo task sang CPU mới, scheduler phải tối đa hóa lợi ích bộ nhớ cache bằng cách hạn chế migrate, còn affinity mask thu hẹp đúng tập CPU mà balancer được phép di chuyển task [C-S11-006]. Đánh đổi gốc nằm ở đây: cân bằng tải tối đa cần di chuyển task, nhưng di chuyển làm mất cache/TLB; affinity bảo toàn locality nhưng hạn chế khả năng san tải và có thể giảm lợi ích song song [C-S11-014].

Work stealing giảm mất cân bằng ra sao? Ở mức runtime, worker hết việc chủ động lấy task từ hàng đợi của worker còn bận thay vì chờ điều phối trung tâm, nhờ đó các processor vẫn bận; Java Fork/Join dùng đúng cơ chế này [C-S11-007].

NUMA khiến việc đặt bộ nhớ quan trọng thế nào? Vì chi phí truy cập phụ thuộc khoảng cách giữa CPU truy cập và node chứa trang [C-S11-002], memory policy quyết định node cấp phát cho task/VMA [C-S11-016], còn automatic NUMA balancing dùng hinting fault trên PTE để phát hiện trang bị truy cập lệch node rồi migrate trang hoặc task [C-S11-009].

## Phân tích chi tiết

### Affinity là ràng buộc của bài toán, không phải núm tăng tốc

Mặt nạ CPU rất hay được đặt với hy vọng thread chạy nhanh hơn, nhưng nó không thêm năng lực nào: nó chỉ xác định tập CPU mà thread được phép chạy, và balancer bị giới hạn trong đúng tập đó [C-S11-001]. Hệ quả là khi mọi thread đã bị ghim, task không thể được chuyển sang CPU trống; nếu CPU được ghim đang bận, task xếp hàng trên một CPU trong khi CPU khác nhàn rỗi [C-S11-018].

Vì vậy Microsoft khuyến cáo tránh đặt thread affinity tràn lan vì nó cản scheduler phân bổ thread hiệu quả giữa các processor và có thể giảm lợi ích song song; man page Linux cũng lưu ý isolcpus là cách ưu tiên để cô lập CPU thay vì tự ghim mọi process [C-S11-017]. Điều này cho thấy affinity là công cụ cô lập có chủ đích, không phải mặc định an toàn cho mọi workload.

Đánh đổi có thể phát biểu gọn: nếu workload cần độ trễ ổn định hoặc cache nóng, ghim bảo toàn locality; nếu workload thay đổi và cần throughput tổng, để balancer tự do san tải [C-S11-014]. Không có lựa chọn nào trội ở cả hai mục tiêu, nên câu hỏi thực tế là workload nghiêng về bên nào.

Số đo trong man page sched_setaffinity (x86, 1 socket, 2 core, 2 thread/core) cho thấy cái giá của việc giữ hai process quá gần nhau: cùng vòng lặp, chạy trên cùng CPU mất 14.75 s; khác CPU nhưng cùng core mất 11.52 s; khác core chỉ mất 7.89 s [C-S11-010]. Điều này cho thấy chia sẻ tài nguyên phần cứng đắt hơn migrate: trường hợp ghim chặt nhất cũng là trường hợp chậm nhất. Nếu đổi giả thiết và ghim cả hai process vào cùng một CPU để tránh mọi lần migrate, ta rơi đúng vào mức 14.75 s thay vì 7.89 s [C-S11-010]; ngược lại, khi hai process thật sự chia sẻ dữ liệu thì cache chung có thể bù lại, nên kết luận phải đến từ đo chứ không từ quy tắc.

### Balancer tìm việc theo cây topology và trả giá theo số CPU

Cân bằng tải không quét toàn máy một cách phẳng: scheduler dựng cây miền lập lịch phản chiếu topology, với miền cơ sở cho SMT (group là virtual CPU), miền cha cho SMP trong một node (group là CPU vật lý) và miền cha nữa cho NUMA spanning toàn máy (group là cpumask của node); cân bằng diễn ra giữa các group trong từng miền [C-S11-004]. Ở mức miền, span chính là nghĩa cân bằng tải tiến trình giữa các CPU thuộc miền [C-S11-003].

Cơ chế chạy định kỳ từ tick: sched_tick kích hoạt softirq SCHED_SOFTIRQ, sched_balance_domains duyệt miền từ cơ sở lên cha, chọn group mất cân bằng nhất rồi runqueue bận nhất và chuyển task [C-S11-005]. Chi phí cân bằng tăng hơn tuyến tính theo số CPU, nên cpuset cho phép giới hạn phạm vi cân bằng [C-S11-005]. Điều này giải thích vì sao trên máy lớn, chia cpuset không chỉ là quản trị tài nguyên mà còn là cách chặn chi phí quét của balancer.

Hai hoàn cảnh làm bức tranh phức tạp hơn. Trên hệ capacity không đồng nhất, task misfit có utilization vượt capacity CPU hiện tại được active load balance chuyển sang CPU capacity lớn hơn, và sched domain đánh dấu bất đối xứng capacity để bảo vệ các nhánh xử lý liên quan [C-S11-008]. Còn khi quản trị viên tắt sched_load_balance, kernel tránh cân bằng trong cpuset đó trừ khi cpuset chồng lấn khác bật lại, nên dễ tạo CPU quá tải hoặc nhàn rỗi kéo dài [C-S11-020].

### Work stealing đặt việc cân bằng vào tay worker

Work stealing là chiến lược cân bằng ở mức runtime/thread pool: worker hết việc ăn trộm task từ hàng đợi của worker còn bận, nhờ đó giữ các processor bận mà không cần điều phối trung tâm; Java Fork/Join dùng cơ chế này [C-S11-007]. Nó bổ sung cho balancer của kernel chứ không thay thế: kernel san task giữa các runqueue theo tick [C-S11-005], còn runtime san task giữa các hàng đợi ứng dụng ngay khi một worker rảnh.

Điều này cho thấy hai mức cân bằng trả lời hai câu hỏi khác nhau: kernel quyết định process/thread nào nằm trên CPU nào, còn runtime quyết định task con nào thuộc worker nào. Nếu bỏ work stealing và để mọi worker chờ một dispatcher trung tâm, mọi quyết định chia việc dồn qua một điểm, đúng thứ mà work stealing được thiết kế để tránh [C-S11-007]. Ngược lại, work stealing thuộc mức runtime [C-S11-007] còn affinity là thuộc tính per-thread do kernel quản lý [C-S11-001], nên hai cơ chế tác động ở hai tầng khác nhau.

### NUMA: cân bằng tải không cứu được truy cập xa

NUMA là kiến trúc đa xử lý chia bộ nhớ thành nhiều memory node, mỗi CPU thường có node cục bộ truy cập nhanh hơn node của CPU khác, khác SMP nơi mọi CPU truy cập bộ nhớ như nhau [C-S11-002]. Vì vậy một hệ có thể bận đều mọi nhân mà vẫn chậm: task chạy xa bộ nhớ của nó sẽ chậm dù tải cân [C-S11-015]. Đây là lý do câu hỏi của nhánh không thể dừng ở load balancing.

Memory policy là núm đặt bộ nhớ: mặc định cấp phát local, interleave phân tán trang đều các node, bind/preferred ép về node chỉ định; chọn mode theo việc workload cần locality hay băng thông bộ nhớ [C-S11-016]. Cần nhớ rằng cpuset ràng buộc đồng thời CPU và memory node, nên giới hạn CPU mà bỏ qua đặt bộ nhớ là lỗi phổ biến: process chạy trên node này nhưng trang lại nằm ở node xa [C-S11-019].

Khi không muốn quản lý thủ công, automatic NUMA balancing dùng hinting fault trên PTE để thu thập thống kê truy cập, phát hiện trang bị truy cập lệch node rồi migrate trang về node đang chạy task hoặc migrate task về node chứa trang, dung hòa giữa đặt task và đặt bộ nhớ [C-S11-009].

Số liệu sơ bộ cho thấy mức lợi ích phụ thuộc workload: trên kernel 3.7 với NUMA01, elapsed giảm từ baseline 1512.97 s xuống 724.38 s với autonuma v27 (giảm 52%), 572.77 s với balancenuma (giảm 62%), 1407.59 s với schednuma (giảm 7%) [C-S11-011]; còn SPECJBB peak BOPS từ baseline 550747 tăng 18.36% với autonuma, 2.31% với schednuma và 1.14% với balancenuma [C-S11-012]. Cả hai kết quả này chưa xác minh: chúng đo trên kernel 3.7 từ 2012, chỉ dựa trên một nguồn T3 với confidence 0.5, nên chỉ nên đọc như bằng chứng sơ bộ về hướng đi. Điều này cho thấy cùng một cơ chế đặt trang có thể cải thiện rất nhiều trên benchmark độ trễ bộ nhớ nhưng rất ít trên benchmark thông lượng tổng hợp.

Ghim thread cũng là một memory policy ngầm: ghim mọi thread của process vào CPU cùng một node tăng hiệu quả cho ứng dụng chia sẻ bộ nhớ, nhưng đổi lại giảm tính linh hoạt khi node đó quá tải [C-S11-015]. Nếu đổi chiều và để mọi thread tự do, tải có thể cân hơn nhưng task có nguy cơ chạy xa bộ nhớ của nó [C-S11-015]; còn nếu ghim vào node đã bận, ta đổi locality lấy xếp hàng. Chính vì cả hai phía đều có giá, automatic NUMA balancing chọn cách dịch chuyển trang thay vì ép task [C-S11-009].

### Ba hệ điều hành, một bài toán với ba bộ API

Linux dùng affinity per-thread qua sched_setaffinity, cpuset cgroup ràng buộc CPU và memory node, memory policy per task/VMA và load balancing tự động theo sched domain dựng từ topology [C-S11-025]. Windows dùng affinity mask theo process/thread cộng ideal processor hint; hệ trên 64 logical processor dùng processor group (node phải nằm trọn trong group trước build 20348, sau đó cho phép nhiều group trên một node) và NUMA API đặt bộ nhớ như VirtualAllocExNuma [C-S11-026]. FreeBSD dùng cpuset để gán processor set, mask riêng cho thread và policy memory domain (first-touch, round-robin, prefer, interleave), trong khi scheduler ULE giữ per-CPU run queue, nhận biết topology và affinity [C-S11-027].

Lịch sử cho thấy cả ba đều tiến hóa từ chỗ chỉ có một runqueue: Linux đi từ O(1) scheduler sang CFS từ 2.6.23 (2007), EEVDF như một lựa chọn ở 6.6 (2023) và sched_ext ở 6.12 (2024) [C-S11-021]; memory policy của Linux có từ dòng 2.6 khoảng 5/2004 còn automatic NUMA balancing được thảo luận công khai từ 2012 với các hướng autonuma, schednuma, balancenuma [C-S11-022]; FreeBSD có ULE từ 5.1 với per-CPU run queue, affinity và topology awareness, công cụ cpuset từ 7.1 [C-S11-023]; riêng API affinity của Linux có từ 2.5.8/glibc 2.3 [C-S11-024].

## Bảng so sánh hoặc ma trận

Bảng: Cùng một bài toán CPU–bộ nhớ, ba hệ điều hành diễn đạt bằng ba bộ API

| Tiêu chí | Linux | Windows | FreeBSD |
|---|---|---|---|
| Ghim CPU | sched_setaffinity per-thread [C-S11-001] | affinity mask + ideal processor [C-S11-026] | mask riêng cho thread qua cpuset [C-S11-027] |
| Nhóm CPU | cpuset cgroup ràng buộc CPU + node [C-S11-019] | processor group khi >64 logical [C-S11-026] | processor set qua cpuset [C-S11-027] |
| Đặt bộ nhớ | memory policy per task/VMA [C-S11-016] | VirtualAllocExNuma [C-S11-026] | memory policy qua cpuset [C-S11-027] |
| Cân bằng tải | sched domain từ topology [C-S11-004] | scheduler tự phân bổ thread [C-S11-017] | ULE per-CPU run queue [C-S11-023] |

Ba hệ đều tách làm ba lớp: mặt nạ CPU cho từng thread, nhóm CPU/memory node ở mức hệ thống, và chính sách đặt trang ở mức task hoặc vùng nhớ [C-S11-025] [C-S11-026] [C-S11-027]. Khác biệt nằm ở tên API, ở đơn vị bị ràng buộc (thread hay process) và ở chỗ chính sách memory được đặt cùng cpuset hay tách thành API riêng.

## Điểm nghẽn & rủi ro

Rủi ro dễ gặp nhất là đặt affinity tràn lan: nó cản scheduler phân bổ thread hiệu quả và có thể giảm lợi ích song song [C-S11-017], rồi khi CPU bị ghim quá tải, các CPU khác vẫn nhàn rỗi vì balancer không được phép vượt ràng buộc [C-S11-018]. Rủi ro thứ hai là đặt CPU mà quên bộ nhớ: process chạy trên node này nhưng trang nằm ở node xa, và chi phí truy cập phụ thuộc khoảng cách CPU–node [C-S11-019]. Thứ ba là tắt sched_load_balance mà không có cơ chế thay thế, tạo mất cân bằng kéo dài [C-S11-020]. Cuối cùng là rủi ro tin số liệu cũ: benchmark NUMA của kernel 3.7 chỉ có một nguồn T3 và độ tin cậy 0.5, chưa xác minh [C-S11-011], trong khi chi phí cân bằng tải tăng hơn tuyến tính theo số CPU [C-S11-005] nên mọi cấu hình ghim cần được đo lại trên máy thật.

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ cần sửa. Thứ nhất, affinity không phải núm tăng tốc mặc định mà là ràng buộc thu hẹp lựa chọn của balancer, có thể phản tác dụng [C-S11-017] [C-S11-018]. Thứ hai, cân bằng tải chỉ giải quyết phần CPU: trên NUMA, task chậm vì truy cập xa dù tải đều, nên đặt bộ nhớ là một nửa của bài toán [C-S11-015] [C-S11-019]. Thứ ba, các cơ chế tự động chưa phải lời giải đóng: heuristic cố định của CFS/EEVDF không còn tối ưu cho hệ nhiều core, heterogeneous, latency-sensitive, còn sched_ext cho phép thử nghiệm và ML load balancing có kết quả sớm nhưng chưa có chính sách tổng quát được chứng minh [C-S11-028] — ví dụ scheduler ML trên sched_ext cải thiện 10% thời gian biên dịch kernel và giảm 77% số lần migrate task so với EEVDF nhờ 15 tham số cho mỗi quyết định migrate [C-S11-013]; EEVDF vẫn đang hoàn thiện phần xử lý lag khi task ngủ, time slice tự đặt qua sched_setattr và tương tác với control group chưa được nghiên cứu đầy đủ [C-S11-029]; automatic NUMA balancing vẫn đánh đổi lợi ích đặt trang với overhead system CPU cao và chính sách đặt trang tối ưu vẫn còn được thảo luận [C-S11-030]. Các nhận định về kết quả ML và ba hướng mở nói trên chưa xác minh: nguồn hiện có chỉ là các bài T3 đơn lẻ với confidence 0.5.
