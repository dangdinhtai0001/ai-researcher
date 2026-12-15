# S11 — Lập lịch thời gian thực, ưu tiên và starvation

## Mục tiêu học
- Đánh giá được khi nào một tác vụ bị starvation dưới lớp lập lịch thời gian thực và các mức ưu tiên tĩnh.
- Lựa chọn được giữa aging và lớp lập lịch thời gian thực cho một tình huống cụ thể.
- Giải thích được ảnh hưởng của bandwidth RT, nice và quyền hạn lên độ trễ quan sát được.
- Đối chiếu được ba chính sách RT (FIFO, RR, DEADLINE) theo cách chúng chia CPU giữa các luồng.

## Tiền đề
- S08 — Các chính sách lập lịch cổ điển: so sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng; các khái niệm timeslice và độ ưu tiên ở đó là nền để đọc chương này.

## Trực giác
Hãy hình dung một khoa cấp cứu. Bệnh nhân nặng luôn được đưa vào trước; nếu các ca nặng đến liên tục, bệnh nhân nhẹ có thể chờ mãi. Đó chính là starvation dưới lớp ưu tiên cao. Có hai cách phản ứng. Cách thứ nhất là theo dõi thời gian chờ và định kỳ nâng hạng người chờ lâu, tức aging hay priority boost. Cách thứ hai là dành hẳn một khu cấp cứu cho ca thời gian thực, nhưng giới hạn số giờ hoạt động của khu đó để phần bệnh viện còn lại vẫn có thời gian phục vụ. Hệ điều hành cũng chọn giữa hai hướng này: lớp RT luôn thắng, còn aging là cơ chế công bằng cho hàng chờ thường.

## Cơ chế chi tiết

Linux không có một hàng đợi duy nhất mà có nhiều lớp lập lịch xếp chồng. Ở lớp thời gian thực, SCHED_FIFO và SCHED_RR dùng static priority trong khoảng 1-99, và tác vụ chạy dưới chính sách RT luôn được ưu tiên hơn tác vụ SCHED_OTHER. Vì ưu tiên là tĩnh và lớp RT đứng trên, một tác vụ ưu tiên thấp hơn có thể không bao giờ được cấp CPU khi lớp ưu tiên cao liên tục chiếm giữ; trạng thái đó gọi là starvation [C-S11-001]. Vì ưu tiên RT là tĩnh, thứ hạng của một luồng chỉ đổi khi cấu hình thay đổi; chạy lâu không làm nó mất ưu tiên, và đó chính là cơ chế khiến starvation có thể kéo dài vô hạn định. Starvation không phải lỗi cú pháp hay deadlock: tác vụ vẫn runnable, chỉ là không bao giờ tới lượt.

Thứ bậc này giải thích vì sao chỉ cần một tác vụ RT runnable là đủ để preempt tác vụ CFS: lớp RT nằm trên CFS trong thứ bậc scheduling class. SCHED_DEADLINE dùng lập lịch EDF/GEDF theo hạn chót và cũng thuộc nhóm ưu tiên cao hơn SCHED_OTHER [C-S11-002] (chưa xác minh: chưa đủ nguồn đối chiếu độc lập). Nói cách khác, mức ưu tiên không chỉ là con số mà là vị trí trong một cây lớp; con số chỉ có nghĩa bên trong lớp của nó. Khi một tác vụ RT xuất hiện, nó không cần so sánh nice với CFS mà thắng theo vị trí lớp.

Ba chính sách RT chia nhau theo cách khác. SCHED_FIFO chạy đến khi block hoặc bị preempt bởi ưu tiên cao hơn, không có timeslice. SCHED_RR thêm timeslice quay vòng trong cùng mức ưu tiên. SCHED_DEADLINE lập lịch theo bộ ba runtime/deadline/period với EDF [C-S11-013]. Hệ quả của FIFO là hai luồng cùng mức ưu tiên không công bằng với nhau: luồng đang chạy không bị preempt bởi luồng cùng mức, nên luồng thứ hai đói CPU cho đến khi luồng đầu block hoặc gọi sched_yield() [C-S11-005] (chưa xác minh). SCHED_RR vá đúng điểm này: khi hết timeslice, luồng bị xếp vào cuối hàng đợi cùng mức ưu tiên, nhờ đó các luồng cùng mức chia nhau CPU [C-S11-006] (chưa xác minh). Ba chính sách vì thế trả lời ba câu hỏi khác nhau: FIFO hỏi ai đang giữ CPU, RR hỏi chia lượt trong cùng mức thế nào, DEADLINE hỏi hạn chót nào gần nhất. Cùng một mức ưu tiên 50 có thể hành xử rất khác nhau tùy policy đi kèm.

Aging là chiến lược phía công bằng. Với MLFQ, priority boost định kỳ đẩy tác vụ chờ lâu lên hàng ưu tiên cao để tránh starvation; với CFS, việc chọn tác vụ có vruntime nhỏ nhất đóng vai trò aging mềm cho các tác vụ SCHED_OTHER [C-S11-003] (chưa xác minh). Điểm chung: thay vì cố định thứ hạng, hệ điều chỉnh thứ hạng theo thời gian chờ, nên một tác vụ không thể bị bỏ quên vĩnh viễn. Đây là hai triết lý bù trừ khác nhau: lớp RT đặt ưu tiên tuyệt đối rồi giới hạn bằng bandwidth, còn MLFQ và CFS đặt công bằng tương đối rồi điều chỉnh thứ hạng theo thời gian chờ.

Ngay cả lớp RT cũng có van an toàn. RT throttling mặc định cho phép các tác vụ RT dùng 950000 us trong mỗi period 1000000 us, tức 95% CPU, chừa 5% cho tác vụ không RT để tránh hệ thống bị RT chiếm hoàn toàn [C-S11-004] (chưa xác minh). Con số này biến starvation từ tuyệt đối thành tương đối: tác vụ thường vẫn chạy được, nhưng chỉ trong phần thời gian còn lại. Vì 950000 cộng 50000 bằng đúng 1000000 us, phần chừa lại là tham số tính được chứ không phải hệ quả ngẫu nhiên của tải; đổi period sẽ đổi cả tỷ lệ lẫn độ dài chu kỳ.

Ưu tiên RT đánh đổi fairness lấy bảo đảm độ trễ: RT group bandwidth giới hạn tổng thời gian RT chạy, còn SCHED_DEADLINE dùng admission control theo utilization để giữ khả năng đáp ứng [C-S11-007] (chưa xác minh). Cần phân biệt hai thang điều khiển: nice từ -20 đến 19 qua setpriority chỉ tác động lên SCHED_OTHER và không thay đổi static priority của RT; muốn đổi policy/priority RT phải dùng sched_setscheduler hoặc chrt [C-S11-008] (chưa xác minh). Ở mức luồng, pthread_setschedparam đặt policy và priority cho từng luồng, với phạm vi lập lịch explicit theo tham số hoặc inherit theo luồng tạo [C-S11-009] (chưa xác minh). Ba thang điều khiển này độc lập với nhau: nice chỉ có nghĩa ở lớp CFS, policy RT nằm ở lớp trên, còn pthread_setschedparam là API per-thread để đặt cả hai thuộc tính đó.

Quyền hạn là rào chắn cuối: đặt mức ưu tiên RT cao đòi hỏi CAP_SYS_NICE hoặc giới hạn RLIMIT_RTPRIO; nếu thiếu, sched_setscheduler trả về EPERM [C-S11-010] (chưa xác minh). Đây là lý do nhiều lần thử nghiệm RT thất bại ngay ở bước cấu hình thay vì ở thuật toán. Nói cách khác, cấu hình RT là thao tác đặc quyền: mã ứng dụng có thể yêu cầu nhưng quyền hạn quyết định yêu cầu đó có hiệu lực hay không.

Lớp RT của Linux không hình thành một lần. Các mốc: RLIMIT_RTPRIO từ Linux 2.6.12, CFS làm mặc định từ 2.6.23, SCHED_DEADLINE từ Linux 3.14, và API sched_setattr cho deadline; gần đây nhân hỗ trợ thêm chế độ preemption RT [C-S11-012] (chưa xác minh). Mỗi mốc thêm một cách kiểm soát mới thay vì thay thế cách cũ, nên một hệ thống hiện đại phải hiểu nhiều cơ chế cùng lúc. Vì các mốc nối tiếp nhau, một hệ thống hiện đại có thể đồng thời có bandwidth RT, CFS mặc định và DEADLINE; người cấu hình phải biết mình đang tác động lên lớp nào.

Vấn đề còn mở nằm ở cấu hình. SCHED_DEADLINE áp dụng admission control dựa trên utilization; vì bandwidth RT là tài nguyên chia sẻ toàn cục giữa các RT group, chọn tham số sched_rt_runtime_us/period để không làm trượt deadline vẫn là bài toán cấu hình khó [C-S11-014] (chưa xác minh). Không có một công thức duy nhất: cùng một bộ tham số có thể đúng cho tải này và sai cho tải khác. Bài toán càng khó vì tham số đúng phụ thuộc tải thực tế, trong khi bandwidth lại chia sẻ giữa các nhóm chứ không riêng từng nhóm.

## Ví dụ
Một máy chạy đồng thời tác vụ CFS và một luồng SCHED_FIFO mức ưu tiên 50 busy-loop. Vì RT đứng trên CFS, luồng CFS gần như không được chạy cho tới khi luồng RT nhả CPU [C-S11-002] (chưa xác minh). RT throttling chặn trên: luồng RT được dùng tối đa 950000 us mỗi period 1000000 us, nên luồng CFS còn khoảng 50000 us mỗi giây, tức 5% CPU [C-S11-004] (chưa xác minh); tác vụ CFS vẫn runnable nhưng chỉ tiến được trong phần thời gian đó. Nếu thêm luồng FIFO thứ hai cùng mức 50, luồng này không được preempt luồng đầu và phải chờ tới khi luồng đầu block hoặc gọi sched_yield() [C-S11-005] (chưa xác minh). Đổi cả hai sang SCHED_RR, chúng chia nhau từng timeslice trong cùng mức ưu tiên [C-S11-006] (chưa xác minh). Nếu muốn hạ ưu tiên luồng RT bằng nice, thao tác đó không có tác dụng vì nice chỉ tác động SCHED_OTHER [C-S11-008] (chưa xác minh); phải dùng sched_setscheduler hoặc chrt.

Một biến thể khác cho thấy aging hoạt động ở đâu: khi luồng CFS bị RT chiếm gần hết CPU, CFS không tự nâng mình lên trên RT; thay vào đó, trong nội bộ lớp CFS, tác vụ có vruntime nhỏ nhất được chọn trước, đóng vai trò aging mềm cho các tác vụ SCHED_OTHER [C-S11-003] (chưa xác minh). Nói cách khác, aging không vượt qua ranh giới lớp; nó chỉ công bằng trong lớp của nó, còn bandwidth RT mới là thứ bảo vệ lớp dưới.

## Sai lầm thường gặp
- Dùng nice để thay đổi ưu tiên của luồng RT: nice chỉ tác động lên SCHED_OTHER, không thay đổi static priority của RT; phải dùng sched_setscheduler hoặc chrt [C-S11-008] (chưa xác minh).
- Coi SCHED_FIFO là công bằng giữa các luồng cùng mức: luồng đang chạy không bị preempt bởi luồng cùng mức, nên luồng thứ hai có thể đói CPU vô hạn định [C-S11-005] (chưa xác minh).
- Đặt mức ưu tiên RT mà không kiểm tra quyền: thiếu CAP_SYS_NICE hoặc RLIMIT_RTPRIO thì sched_setscheduler trả EPERM [C-S11-010] (chưa xác minh).
- Để luồng RT busy-loop không giới hạn: nó có thể chiếm gần toàn bộ 95% bandwidth mỗi giây, gây spike độ trễ cho tác vụ khác, và chrt khiến cấu hình này rất dễ tạo khi thiếu kiểm soát [C-S11-011] (chưa xác minh).
- Nghĩ rằng SCHED_DEADLINE miễn nhiễm với cấu hình sai: nó vẫn dựa trên admission control theo utilization, và bandwidth RT chia sẻ giữa các nhóm nên tham số period/runtime vẫn phải chọn cẩn thận [C-S11-014] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Starvation là gì trong ngữ cảnh lớp lập lịch thời gian thực? (Cơ chế, đoạn đầu)
2. Vận dụng: Hai luồng SCHED_FIFO cùng mức 50, một luồng busy-loop. Luồng còn lại nhận CPU khi nào? Nếu đổi sang SCHED_RR thì khác gì? (Ví dụ)
3. Nhớ lại: Phân biệt SCHED_FIFO, SCHED_RR và SCHED_DEADLINE theo timeslice và cách chọn tác vụ kế tiếp.
4. Vận dụng: Cần chừa 5% CPU cho tác vụ CFS khi có RT busy-loop; tham số nào quyết định điều đó và đánh đổi là gì? (Cơ chế + Ví dụ)
5. Vận dụng: Một đồng nghiệp chạy `nice -n -20` cho luồng RT và mong nó chạy nhanh hơn. Giải thích vì sao thao tác này không đổi ưu tiên RT và nêu đúng công cụ cần dùng. (Sai lầm thường gặp)

## Đọc thêm
- https://man7.org/linux/man-pages/man7/sched.7.html — tổng quan các policy, mức ưu tiên và quyền hạn.
- https://docs.kernel.org/scheduler/sched-rt-group.html — bandwidth RT và throttling.
- https://docs.kernel.org/scheduler/sched-deadline.html — SCHED_DEADLINE và admission control.
- https://docs.kernel.org/scheduler/sched-design-CFS.html — CFS, vruntime và lớp SCHED_OTHER.
- https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf — MLFQ, priority boost và aging.
