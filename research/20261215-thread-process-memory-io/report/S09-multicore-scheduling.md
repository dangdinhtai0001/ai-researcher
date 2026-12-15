# S09 — Lập lịch trên hệ nhiều nhân

## Mục tiêu học
- Giải thích được quan hệ giữa affinity và load balancing trong một hệ nhiều CPU.
- Mô tả được cây sched_domain và đường đi của một lần cân bằng tải.
- Phân tích được đánh đổi giữa di chuyển tác vụ để cân bằng và giữ cache nóng.

## Tiền đề
- S08 — Các chính sách lập lịch cổ điển: So sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng.

## Trực giác
Hãy hình dung một tòa nhà nhiều tầng với các nhóm làm việc. Affinity là chiếc thẻ ra vào của từng nhân viên: nó nói người đó được phép vào những tầng nào. Load balancing là người quản lý điều phối, chuyển nhân viên từ tầng quá tải sang tầng nhàn rỗi, nhưng chỉ được chuyển trong phạm vi thẻ cho phép. Cache nóng là chồng hồ sơ đang mở sẵn trên bàn của tầng cũ: chuyển người đi thì hồ sơ vẫn nằm lại, và người mới phải mất công mở lại từ đầu. Với hệ NUMA, kho hồ sơ còn nằm ở một tầng khác hẳn: nhân viên chạy ở tầng này nhưng mỗi lần mở hồ sơ lại phải đi thang máy sang tầng kia. Ba khái niệm này chồng lên nhau, và hầu hết lỗi hiệu năng trên máy nhiều nhân đến từ việc quên mất một trong ba.

## Cơ chế chi tiết

### Affinity và load balancing
Affinity là mặt nạ tập CPU mà một thread được phép chạy; load balancing là việc kernel di chuyển task giữa các run queue per-CPU để cân bằng tải. Affinity giới hạn nơi task có thể chạy, còn balancing chỉ dịch chuyển trong giới hạn đó [C-S09-001]. Hai cơ chế này phải hiểu cùng nhau: đặt affinity hẹp mà không hiểu balancing có thể khiến một CPU quá tải trong khi các CPU còn lại nhàn rỗi, vì kernel không được phép vượt ra ngoài mặt nạ. Ví dụ, mask chỉ cho phép hai CPU trên tám CPU sẽ biến hai CPU đó thành điểm nghẽn bất kể load balancer cố gắng thế nào; ngược lại, mask quá rộng trên hệ NUMA có thể khiến task bị dời xa vùng bộ nhớ của nó.

### Natural affinity
Linux scheduler có natural affinity: nó cố giữ process trên cùng CPU khi thực tế cho phép, nên đặt affinity cứng chỉ hữu ích trong một số ứng dụng nhất định [C-S09-002] (chưa xác minh: mới có một nguồn T1). Hệ quả thực hành là đừng mặc định pin thủ công: kernel đã có xu hướng giữ task tại chỗ để tận dụng cache, và can thiệp chỉ nên làm khi có lý do đo được.

### Cây sched_domain và một lần cân bằng
Mỗi CPU có sched_domain cơ sở, mở rộng lên qua parent thành cây domain (SMT → SMP → NUMA); sched_tick kích hoạt softirq, sched_balance_domains duyệt domain, tìm group và runqueue bận nhất rồi khóa cả hai runqueue để chuyển số task bằng mức imbalance tính trước [C-S09-003]. Cấu trúc cây này phản ánh chi phí thực tế: chuyển task giữa hai siêu luồng cùng core rẻ hơn nhiều so với chuyển qua hai socket NUMA khác nhau, nên kernel ưu tiên cân bằng ở mức gần trước.

### Đo cân bằng tải
/proc/schedstat đếm theo domain: số lần gọi sched_balance_rq() khi CPU busy/idle/newly-idle, số lần detach task kể cả khi task còn cache-hot, và tổng imbalance về load/util/task/misfit [C-S09-004] (chưa xác minh: mới có một nguồn T1). Bộ đếm detach cache-hot đặc biệt hữu ích: nó cho biết load balancer đang phá cache bao nhiêu lần, chứ không chỉ nó đã chạy bao nhiêu lần.

### Chi phí của một lần cân bằng
Cơ chế cân bằng không miễn phí. Mỗi lần duyệt domain, kernel phải khóa cả runqueue nguồn lẫn đích, nên tần suất cân bằng là một đánh đổi giữa độ chính xác của tải và chi phí khóa. Cây domain giúp giảm chi phí bằng cách ưu tiên các mức gần: cân bằng trong cùng core rẻ hơn giữa các socket, và chỉ khi mức gần không giải quyết được mới leo lên mức cao hơn. Với hệ thật, điều này có nghĩa là một tác vụ bị lệch tải giữa hai socket có thể mất vài chu kỳ tick mới được dời, trong khi lệch tải giữa hai siêu luồng cùng core được xử lý nhanh hơn nhiều.

### NUMA: trang không tự đi theo CPU
Khi process bị migrate sang CPU khác node, trang của nó vẫn nằm ở node cũ; migrate_pages chuyển toàn bộ trang của process sang node khác, nhưng migration không bị ràng buộc bởi memory policy (có thể vi phạm mbind/set_mempolicy) và trang chia sẻ chỉ chuyển được khi có CAP_SYS_NICE [C-S09-005] (chưa xác minh: mới có một nguồn T1). Đây là lý do một tác vụ vừa chuyển CPU có thể chạy chậm hơn dù CPU mới nhanh hơn: mỗi truy cập bộ nhớ phải đi xa hơn.

Công cụ numactl giúp kiểm soát cả hai phía: --cpunodebind chỉ chạy trên CPU của node; --membind giới hạn cấp phát bộ nhớ ở các node; --balancing bật kernel NUMA balancing để tự đặt lại trang gần CPU đang chạy [C-S09-006] (chưa xác minh: mới có một nguồn T1).

### Cache nóng và đánh đổi
Di chuyển task để cân bằng có thể phá cache nóng: sched_setaffinity ghi nhận ghim một CPU tránh chi phí invalidate cache khi thread đổi CPU, còn load balancer đếm riêng các lần detach task cache-hot; EAS còn tắt balancing khi mọi CPU dưới 80% tải để giữ placement tiết kiệm năng lượng [C-S09-007] (chưa xác minh: mới có một nguồn T1). Con số 80% cho thấy triết lý của bộ lập lịch hiện đại: khi chưa quá tải, giữ nguyên vị trí thường tốt hơn là tối ưu tải lý thuyết.

### Cạm bẫy khi pin affinity
Chỉ số CPU trong mask là CPU logic; mask là per-thread và có thể bị cpuset lọc tiếp, nên pin vào CPU không thuộc cpuset sẽ bị EINVAL; fork giữ nguyên mask, và việc đổi cpuset có thể vô hiệu hóa sched_setaffinity trước đó [C-S09-008] (chưa xác minh: mới có một nguồn độc lập). Điều này giải thích vì sao cùng một đoạn mã pin có thể chạy tốt trên máy dev nhưng thất bại trong container.

### Gang scheduling và work stealing
Work stealing để CPU nhàn rỗi kéo task từ hàng đợi CPU bận, giữ tải cân bằng và tận dụng cache cục bộ; gang scheduling chạy đồng thời toàn bộ thread của một process trên nhiều core để chúng giao tiếp hiệu quả, đổi lại tốn CPU khi các thread có độ dài khác nhau hoặc khi process không đủ thread lấp hết core [C-S09-010] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Linux scheduler nghiêng về mô hình work stealing; gang scheduling phù hợp hơn với hệ chạy ứng dụng song song đồng bộ chặt.

### Lịch sử
Linux đi từ O(1) scheduler sang CFS từ 2.6.23 (rbtree theo vruntime, kèm thiết kế lại SMP load balancing) rồi EEVDF từ 6.6 (lag và virtual deadline); sched_domain và load balancing hiện đại là sản phẩm của các bước chuyển này [C-S09-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Mỗi thế hệ scheduler kéo theo một mô hình cân bằng tải mới, nên tài liệu về sched_domain cần đọc theo phiên bản kernel.

### Vấn đề mở
Lập lịch nhận biết NUMA vẫn mở: NUMA balancing phải migrate trang theo CPU đang chạy, EAS không hỗ trợ SMT và chỉ hỗ trợ topology bất đối xứng, còn capacity-aware dựa trên ước lượng PELT nên chỉ xấp xỉ utilization thực [C-S09-011] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Ba hạn chế này cho thấy bộ lập lịch hiện đại giỏi phản ứng nhưng vẫn dựa trên ước lượng, không đo chính xác được chi phí truy cập bộ nhớ của từng task.

## Ví dụ
Một tình huống điển hình trên máy hai socket NUMA. Server chạy `taskset -c 0-15 ./app`, tức là pin vào các CPU logic 0–15 thuộc node 0. Một ngày, quản trị viên chuyển service vào cgroup với cpuset chỉ cho phép CPU 16–31 (node 1): lời gọi sched_setaffinity với mask cũ không còn giao với cpuset nên thất bại với EINVAL, đúng như cạm bẫy đã mô tả [C-S09-008] (chưa xác minh: mới có một nguồn độc lập). Nếu bỏ mask đi, app chạy trên node 1 nhưng bộ nhớ vẫn được cấp phát từ node 0 vì trang cũ không tự chuyển theo CPU [C-S09-005] (chưa xác minh: mới có một nguồn T1): kết quả là độ trễ truy cập bộ nhớ tăng dù CPU không đổi tải.

Cách xử lý theo đúng công cụ: dùng `numactl --cpunodebind=1 --membind=1 ./app` để cả CPU lẫn bộ nhớ cùng ở node 1, hoặc bật `--balancing` để kernel tự dời trang về gần CPU đang chạy [C-S09-006] (chưa xác minh: mới có một nguồn T1). Trên máy có EAS, nếu tải mỗi CPU dưới 80% thì bộ lập lịch sẽ cố tình không cân bằng nữa [C-S09-007] (chưa xác minh: mới có một nguồn T1), nên pin đúng node thường quan trọng hơn việc cố san tải bằng tay.

Một biến thể khác: thread producer và consumer chia sẻ một buffer. Nếu producer bị pin sang node 0 còn consumer chạy tự do, consumer có thể bị dời sang node 1 và mỗi lần đọc buffer lại phải đi qua liên kết NUMA. Đặt cả hai vào cùng node bằng một mask chung thường rẻ hơn là tối ưu riêng từng thread, vì chi phí truy cập chéo node áp lên mọi lần trao đổi dữ liệu chứ không chỉ lúc khởi động.

## Sai lầm thường gặp
- Pin affinity vào CPU không thuộc cpuset hiện tại, nhận EINVAL rồi tưởng là lỗi quyền.
- Di chuyển process sang node khác mà không di chuyển bộ nhớ, khiến truy cập bộ nhớ đi xa.
- Ép cân bằng tải bằng tay khi EAS đang chủ động giữ placement tiết kiệm năng lượng.
- Bật NUMA balancing nhưng lại dùng mbind chặt, rồi ngạc nhiên vì trang không được dời.
- Đánh giá scheduler đa nhân chỉ bằng utilization trung bình mà bỏ qua các lần detach cache-hot.
- Giả định đổi cpuset xong là affinity cũ vẫn còn hiệu lực.

## Tự kiểm tra
1. Nhớ lại: affinity và load balancing khác nhau ở đâu?
   Đáp án: affinity giới hạn tập CPU được phép chạy, balancing dịch chuyển task trong giới hạn đó [C-S09-001].
2. Vận dụng: một process bị migrate sang node khác, điều gì xảy ra với trang của nó?
   Đáp án: trang vẫn ở node cũ cho tới khi migrate_pages hoặc NUMA balancing dời đi [C-S09-005] (chưa xác minh: mới có một nguồn T1).
3. Nhớ lại: cây sched_domain được tổ chức theo thứ tự nào?
   Đáp án: SMT → SMP → NUMA, mỗi CPU có domain cơ sở mở rộng lên qua parent [C-S09-003].
4. Vận dụng: vì sao pin vào CPU 0-15 có thể thất bại dù CPU đó tồn tại?
   Đáp án: cpuset của cgroup có thể lọc bớt, khi đó lời gọi trả EINVAL [C-S09-008] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- sched-domains: https://docs.kernel.org/scheduler/sched-domains.html
- sched_setaffinity(2): https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html
- numactl(8): https://man7.org/linux/man-pages/man8/numactl.8.html
- Energy-aware scheduling: https://docs.kernel.org/scheduler/sched-energy.html
- Scheduler statistics: https://docs.kernel.org/scheduler/sched-stats.html
