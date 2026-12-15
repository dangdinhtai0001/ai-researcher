# S35 — Giới hạn tài nguyên, cgroup và backpressure

## Mục tiêu học
- Phân biệt được ulimit theo tiến trình và cgroup theo cây thứ bậc về phạm vi áp dụng.
- Cấu hình được memory.high, memory.max và pids.max để giữ hệ thống trong giới hạn.
- Thiết kế được backpressure phù hợp với giới hạn tài nguyên của tầng dưới.

## Tiền đề
- S30 — Tài nguyên hệ thống và chủ sở hữu: Phân tích được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung một tòa nhà văn phòng có ba tầng quy định. Tầng cá nhân: mỗi nhân viên có hạn mức giấy tờ riêng - đó là ulimit, áp lên từng tiến trình và được kế thừa khi nhân viên mới được thuê. Tầng phòng ban: mỗi phòng có hạn mức chung mà mọi người trong phòng cùng chia - đó là cgroup, áp lên cả nhóm và không thể vượt qua hạn mức của phòng cha. Tầng giao tiếp: khi phòng ban đã đầy, người gửi hồ sơ phải chậm lại thay vì chất thêm - đó là backpressure. Ba tầng độc lập nhưng cộng hưởng: hạn mức cá nhân không cứu được phòng ban khỏi quá tải, còn backpressure không có hạn mức thì chỉ là lời khuyên.

## Cơ chế chi tiết
ulimit là giới hạn tài nguyên per-process (soft và hard) do kernel thực thi, kế thừa qua fork và giữ qua exec: RLIMIT_NOFILE, RLIMIT_NPROC, RLIMIT_AS và các giới hạn khác. cgroup là nhóm tiến trình trong cây thứ bậc mà các controller giới hạn hoặc phân phối tài nguyên (memory, pids, cpu, io); giới hạn ở cgroup cha không thể bị con vượt. Backpressure là cơ chế phía nhận làm chậm nguồn khi không theo kịp - buffer đầy thì writable.write() trả false và consumer ngừng đọc để producer ngừng gửi. [C-S35-001]

Tính kế thừa làm ulimit vừa mạnh vừa hạn chế: mọi tiến trình con sinh ra từ một shell đều mang cùng giới hạn, nên một lần chỉnh trong shell ảnh hưởng cả cây tiến trình phía dưới - nhưng cũng không thể đặt hạn mức khác nhau cho từng nhánh con. Muốn giới hạn theo nhóm, phải chuyển sang cgroup. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Với cgroup, vị trí trong cây là một phần ngữ nghĩa: giới hạn áp xuống toàn sub-hierarchy và nhiều controller có thể cùng hoạt động trên một nhóm. Mỗi tiến trình thuộc đúng một cgroup, nên việc di chuyển tiến trình giữa các nhóm là cách thay đổi hạn mức của nó mà không cần restart. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Memory controller có hai ngưỡng với hai hành vi rất khác nhau. Khi vượt memory.max, kernel cố reclaim bộ nhớ trong cgroup; nếu reclaim thất bại, OOM killer chọn task nặng nhất theo oom_score - điểm dựa trên lượng bộ nhớ dùng và điều chỉnh bởi oom_score_adj - rồi kill. Đây là chốt cứng: vượt là chết, không thương lượng. [C-S35-002]

memory.high thì mềm hơn: vượt ngưỡng, tiến trình bị làm chậm mạnh và bộ nhớ bị thu mạnh, nhưng không bị kill. systemd khuyến nghị dùng MemoryHigh làm cơ chế chính và MemoryMax làm chốt cuối - nghĩa là throttling là hành vi mặc định mong muốn, còn OOM chỉ để chặn trường hợp xấu nhất. [C-S35-002]

pids controller minh họa giá trị của giới hạn theo nhóm: nó giới hạn số process/task được tạo trong một cgroup và các cgroup con, và systemd đặt TasksMax=N chính là điều khiển pids.max. Nhờ đó một tiến trình bị lỗi không thể sinh task vô hạn làm cạn bảng PID của cả máy - khi chạm giới hạn, việc tạo task trong cây đó thất bại thay vì phình toàn hệ thống. [C-S35-003] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Giới hạn fd cho một ví dụ khác: RLIMIT_NOFILE thấp làm open, pipe, dup, accept trả EMFILE khi chạm soft limit, và accept phân biệt EMFILE (giới hạn per-process) với ENFILE (giới hạn toàn hệ thống). Khi server không accept được kết nối mới hoặc không mở được file log, lỗi lan sang các chức năng khác; kiểm tra bằng /proc/<pid>/limits và nâng LimitNOFILE của unit. [C-S35-005] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Đánh đổi cốt lõi: giới hạn chặt bảo vệ hệ thống khỏi một workload chiếm hết tài nguyên nhưng giảm thông lượng. memory.high throttling là cơ chế chính được khuyến nghị còn memory.max (OOM) là chốt cuối; giới hạn I/O kiểu IOReadBandwidthMax không work-conserving - không được dùng vượt kể cả khi thiết bị rảnh; và memory limit của Go runtime cố ý là soft để tránh thrashing thay vì OOM cứng. [C-S35-004]

So sánh trực tiếp hai cơ chế: ulimit/RLIMIT là thuộc tính per-process chia sẻ cho mọi thread, kế thừa qua fork, giữ qua execve và đổi được bằng prlimit; cgroup là membership trong cây với giới hạn áp xuống sub-hierarchy cho nhiều controller cùng lúc. ulimit không khống chế được tổng tài nguyên của nhiều tiến trình cùng UID (trừ RLIMIT_NPROC), còn cgroup giới hạn tổng của cả nhóm. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Lịch sử giải thích vì sao có hai thế hệ: cgroups v1 (từ Linux 2.6.24) cho phép mỗi controller mount trên hierarchy riêng nên sinh nhiều không nhất quán và quản lý phức tạp; cgroups v2 khởi động từ Linux 3.10 dưới dạng thử nghiệm (mount option __DEVEL__sane_behavior) và chính thức từ Linux 4.5 với một hierarchy thống nhất, quy tắc no internal processes và cgroup.subtree_control. v1 vẫn tồn tại vì tương thích, và v2 mới có một tập con controller. [C-S35-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Backpressure ở tầng ứng dụng khép vòng: khi consumer chậm, buffer của stream đầy dần tới highWaterMark, write trả false, và producer biết phải dừng gửi thay vì để bộ nhớ phình tới memory.max. Cơ chế này chỉ hoạt động nếu producer thực sự tôn trọng tín hiệu - nếu vẫn ghi bất chấp, giới hạn cgroup sẽ là người xử lý cuối cùng, với hậu quả là throttling hoặc OOM. [C-S35-001]

Trong hệ phân tán, backpressure còn khó vì tín hiệu chậm lại chỉ có hiệu lực nếu mọi tầng tôn trọng nó: highWaterMark của Node streams là ngưỡng chứ không phải giới hạn cứng, còn cgroup chỉ giới hạn tài nguyên cục bộ trên một máy và không truyền áp lực qua mạng. Thêm nữa OOM killer chọn theo oom_score nên nếu không điều chỉnh oom_score_adj, workload quan trọng có thể là nạn nhân. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Một trace minh họa cho memory controller (giá trị là ký hiệu, không phải số đo thực):
1. Cgroup có memory.high = H và memory.max = M với H < M.
2. Workload vượt H: kernel bắt đầu reclaim và throttle; ứng dụng chậm lại nhưng vẫn sống.
3. Nếu ứng dụng tiếp tục xin bộ nhớ và reclaim không đủ, nó tiến tới M.
4. Vượt M: OOM killer chọn task theo oom_score và kill.
5. Nếu task quan trọng có oom_score_adj âm, nó có cơ hội thoát - nhưng không được đảm bảo.
[C-S35-002] [C-S35-008] (chưa xác minh: trace tổng hợp, chưa được đối chiếu chéo.)

Ví dụ pids.max chặn fork bomb:
1. Unit có TasksMax=N, tức pids.max = N.
2. Một tiến trình lỗi cố sinh task liên tục.
3. Khi cây đạt N, việc tạo task trong cây thất bại.
4. Phần còn lại của máy vẫn tạo được process mới - thiệt hại bị khoanh trong unit.
[C-S35-003] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Trace backpressure trong Node streams:
1. Producer ghi liên tục vào writable.
2. Buffer nội bộ tăng tới highWaterMark; write bắt đầu trả false.
3. Producer dừng ghi và chờ sự kiện drain.
4. Consumer đọc bớt, buffer giảm, drain phát ra.
5. Producer ghi tiếp - vòng lặp tự điều chỉnh theo tốc độ consumer.
Nếu bước 3 bị bỏ qua, buffer tiếp tục phình tới khi chạm giới hạn bộ nhớ của cgroup. [C-S35-001]

## Sai lầm thường gặp
- Chỉ đặt ulimit cho shell rồi tưởng cả hệ thống đã được bảo vệ: ulimit là per-process và không khống chế tổng của nhiều tiến trình cùng UID (trừ RLIMIT_NPROC). [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)
- Đặt memory.max mà bỏ memory.high: workload bị OOM thay vì được throttle như khuyến nghị. [C-S35-002]
- Coi highWaterMark là giới hạn cứng: nó là ngưỡng, producer vẫn có thể ghi vượt nếu không tôn trọng tín hiệu. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Nâng LimitNOFILE mà không kiểm tra /proc/<pid>/limits: soft limit và hard limit có thể khác nhau, và unit có thể ghi đè giá trị bạn vừa đặt. [C-S35-005] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Không điều chỉnh oom_score_adj cho workload quan trọng: OOM killer có thể chọn nhầm nạn nhân. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Để producer bỏ qua write trả false: backpressure mất tác dụng và tầng cgroup phải xử lý hậu quả. [C-S35-001]
- Dùng RLIMIT_NPROC để bảo vệ container: nó là giới hạn per-process nên không khống chế tổng theo cây như cgroup. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: hai ngưỡng bộ nhớ của cgroup v2 khác nhau thế nào về hành vi khi bị vượt?
2. Nhớ lại: accept phân biệt EMFILE và ENFILE ra sao?
3. Vận dụng: một service trong Kubernetes bị OOMKilled dù RSS trông thấp - bạn kiểm tra gì trong cgroup?
4. Vận dụng: thiết kế backpressure cho pipeline đọc log và ghi xuống đĩa - tín hiệu nào truyền ngược từ đâu?
5. Vận dụng: vì sao pids.max bảo vệ tốt hơn RLIMIT_NPROC cho một container nhiều dịch vụ?
6. Nhớ lại: vì sao memory.high được khuyến nghị làm cơ chế chính thay vì memory.max?
7. Vận dụng: TasksMax trong systemd điều khiển controller nào, và nó chặn sự cố gì?

## Đọc thêm
- getrlimit(2): https://man7.org/linux/man-pages/man2/getrlimit.2.html
- ulimit(1p): https://man7.org/linux/man-pages/man1/ulimit.1p.html
- accept(2): https://man7.org/linux/man-pages/man2/accept.2.html
- cgroups(7): https://man7.org/linux/man-pages/man7/cgroups.7.html
- Control Group v2: https://docs.kernel.org/admin-guide/cgroup-v2.html
- systemd.resource-control: https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html
