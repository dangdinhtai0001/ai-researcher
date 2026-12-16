# S10 — Lập lịch trên Linux: CFS và EEVDF

<!-- drp-meta: profile=report kind=deep_dive -->

Linux đã đi qua bốn thế hệ scheduler, mỗi lần thay đổi nhằm vá một điểm yếu cụ thể trong cách chia CPU [C-S10-015]. Nhánh này tập trung vào fair scheduler hiện hành: **CFS**, **EEVDF**, cách chúng biến nice thành trọng số và cách chúng đối xử với tác vụ tương tác.

## Câu hỏi của nhánh

Khi một tác vụ tương tác vừa thức dậy, vruntime, lag và virtual deadline quyết định thứ tự chạy của nó thế nào, và điều gì thay đổi so với thời CFS?

## Cơ chế chi tiết

vruntime được cập nhật theo weight của tác vụ: thời gian chạy thực được chuẩn hóa qua `calc_delta_fair`, nên tác vụ weight cao tích lũy vruntime chậm hơn và cây đỏ-đen luôn trả về phần tử trái nhất, tức tác vụ ít được phục vụ nhất [C-S10-005]. Trong EEVDF, scheduler chọn task kế tiếp không chỉ theo vruntime nhỏ nhất mà còn theo lag và deadline: lag là CPU đáng được hưởng trừ CPU đã nhận, task chỉ eligible khi lag không âm, và trong số eligible thì virtual deadline sớm nhất được chọn [C-S10-002]. Nice value biến thành trọng số CPU qua bảng weight: mỗi bậc nice trong khoảng -20..19 chênh khoảng 1,25 lần, nên nice không phải mức ưu tiên tuyệt đối mà là tỉ lệ chia CPU tương đối [C-S10-004].

## Phân tích chi tiết

### vruntime biến thời gian chạy thành thời gian ảo theo trọng số

CFS mô hình hóa một CPU đa nhiệm lý tưởng: thay vì chia CPU thành các lát cắt rời rạc, nó tưởng tượng mọi tác vụ chạy đồng thời với tốc độ 1/N, rồi dùng **vruntime** để đo mỗi tác vụ đã tiêu thụ bao nhiêu thời gian ảo đó. CFS do Ingo Molnar đưa vào Linux 2.6.23 (10/2007) để thay scheduler O(1), và nó luôn chọn tác vụ có vruntime nhỏ nhất trong cây đỏ-đen [C-S10-001]. Tác vụ nào bị phục vụ ít nhất so với phần đáng được hưởng sẽ đứng đầu cây và được chạy tiếp.

Điểm then chốt là vruntime không cộng dồn thời gian chạy thô mà cộng dồn thời gian đã chuẩn hóa theo trọng số (`calc_delta_fair`): tác vụ có weight cao tích lũy vruntime chậm hơn, nên nó được chọn chạy nhiều hơn trước khi vruntime của nó vượt các tác vụ khác [C-S10-005]. Nói cách khác, công bằng ở đây là công bằng theo tỉ lệ trọng số chứ không phải chia đều tuyệt đối; cây đỏ-đen chỉ là cấu trúc dữ liệu để luôn lấy được phần tử trái nhất trong thời gian logarit [C-S10-005].

Trọng số đến từ nice value: Linux giới hạn nice trong -20..19 và ánh xạ mỗi bậc thành khoảng 1,25 lần trọng số, trong khi các policy thời gian thực SCHED_FIFO/SCHED_RR dùng sched_priority 1..99, còn SCHED_OTHER/BATCH/IDLE dùng nice trong fair class [C-S10-004]. Vì thế nice không phải một mức ưu tiên tuyệt đối như sched_priority mà là một tỉ lệ tương đối giữa các tác vụ cùng fair class.

Nhưng nếu thứ tự chạy chỉ do vruntime quyết định, scheduler không có chỗ để diễn đạt rằng một tác vụ vừa thức dậy cần được phản hồi ngay: mọi tác vụ chen vào cùng một thứ tự thời gian ảo [C-S10-005]. Hệ quả được ghi nhận là CFS cho fairness chắc chắn nhưng độ trễ cho tác vụ vừa thức dậy kém [C-S10-010]. Vậy EEVDF thêm gì vào thứ tự đó?

### lag và virtual deadline tách công bằng khỏi độ khẩn cấp

**EEVDF** (Earliest Eligible Virtual Deadline First) là thuật toán chia sẻ tài nguyên theo tỉ lệ: mỗi tác vụ có virtual runtime, lag là chênh lệch giữa CPU đáng được hưởng và CPU đã nhận, tác vụ chỉ eligible khi lag không âm, và scheduler chọn tác vụ có virtual deadline sớm nhất trong số các tác vụ eligible [C-S10-002]. Điều này tách bài toán thành hai câu hỏi độc lập: ai xứng đáng được chạy (eligibility theo lag), và trong số đó ai nên chạy trước (deadline).

Cơ chế đáp ứng độ trễ nằm ở nửa sau: tác vụ có slice ngắn hơn có deadline sớm hơn nên được chọn trước, và nó có thể preempt tác vụ đang chạy nếu deadline ảo của nó sớm hơn [C-S10-006]. Nhờ vậy một tác vụ tương tác chỉ cần một lát cắt ngắn để phản hồi, thay vì phải chờ đến lượt theo vruntime. Từ Linux 6.6 (10/2023), fair scheduler chuyển sang EEVDF theo đề xuất của Peter Zijlstra dựa trên bài báo 1995 của Stoica và Abdel-Wahab, với bộ khái niệm vruntime, weight, slice, lag, deadline và eligibility thay cho các heuristic của CFS [C-S10-003].

Ứng dụng cũng có thể tham gia: slice yêu cầu được đặt qua `sched_setattr()` trong trường sched_runtime, khoảng 100 µs đến 100 ms [C-S10-007]. Cơ chế latency-nice trước đó nhắm cùng mục tiêu: không đổi lượng CPU mà đổi thời điểm tác vụ được cấp CPU [C-S10-007]. Nếu lag là thước đo công bằng còn deadline là thước đo khẩn cấp, con số cụ thể của lag trông thế nào trong một chuỗi chạy thật?

### Ví dụ lag của ba tác vụ cho thấy lag là đại lượng tổng bằng 0

Hãy lấy ba tác vụ A, B, C cùng hạng chạy trên một CPU, mỗi tác vụ có một slice 30 ms. Sau khi A chạy hết slice đầu tiên, trong 30 ms đó mỗi tác vụ đáng được 10 ms: A đã nhận 30 ms nên lag là -20 ms, còn B và C chưa chạy nên mỗi tác vụ là +10 ms [C-S10-008]. Nếu B chạy tiếp 30 ms, sau 60 ms mỗi tác vụ đáng được 20 ms: A còn -10 ms, B nhận 30 ms nên còn -10 ms, C vẫn 0 ms nên thành +20 ms [C-S10-008].

Điều này cho thấy lag là đại lượng tương đối và tổng lag của hệ luôn bằng 0: phần A hưởng vượt được bù chính xác bởi phần B và C còn thiếu [C-S10-008]. Đó cũng là lý do eligibility dùng điều kiện lag không âm: khi A còn mang lag âm, nó không eligible, nên scheduler không dồn CPU cho A chỉ vì A vừa chạy [C-S10-002]. Nếu đổi thứ tự và cho A chạy tiếp thay vì B, theo cùng quy ước cộng trừ thì sau 60 ms A sẽ có lag -40 ms còn B và C mỗi tác vụ +20 ms; A càng xa điều kiện eligible trong khi B và C càng được đền bù xứng đáng. Ví dụ số học nhỏ này giải thích vì sao EEVDF có thể vừa công bằng vừa ưu tiên deadline: cái chặn A không phải độ ưu tiên mà là món nợ lag.

### Số liệu thật đến từ /proc thay vì cảm nhận

Vì lag và deadline là trạng thái bên trong scheduler, cách kiểm chứng trung thực là đọc số liệu: /proc/schedstat cung cấp số liệu theo CPU và domain, còn /proc/<pid>/schedstat cho biết thời gian chạy, thời gian chờ trong runqueue và số timeslice của từng tác vụ [C-S10-009]. Điều này đặc biệt cần thiết vì nice chỉ điều chỉnh tỉ lệ CPU chứ không phải công cụ bảo đảm độ trễ [C-S10-012]: khi một tác vụ tương tác chậm, thời gian chờ trong runqueue giúp phân biệt nó bị xếp hàng với việc nó thực sự được chạy nhưng chậm vì lý do khác.

Hai chỉ số này cũng là cách đánh giá một lần tinh chỉnh slice: đặt sched_runtime quá nhỏ sẽ tăng preemption và context switch, còn quá lớn sẽ tăng độ trễ tương tác [C-S10-013]. Thay vì tin vào cảm giác, so sánh thời gian chờ và số timeslice trước và sau khi đổi tham số cho biết thay đổi đó có thật sự trả tiền cho độ trễ hay chỉ đổi chỗ chi phí [C-S10-009].

### Lịch sử ngắn: bốn thế hệ, mỗi thế hệ trả lời một triệu chứng

Dòng thời gian của scheduler Linux gọn trong một câu: O(n) goodness (1991-2001), O(1) bitmap (2.6.0, 2003), CFS (2.6.23, 2007, sau RSDL của Con Kolivas) và EEVDF (6.6, 2023) [C-S10-015]. CFS không phải bản vá mà là bản viết lại hoàn toàn: nó đưa scheduling class, thay runqueue dạng mảng bằng cây đỏ-đen sắp theo thời gian, bỏ heuristic tương tác; Ingo Molnar công bố patchset tháng 4/2007 và bản này được hợp nhất vào 2.6.23 (10/2007) [C-S10-016].

Trước CFS, scheduler từng đi qua round-robin hàng đợi vòng (1.2), scheduling class (2.2), scheduler O(N) theo epoch với goodness (2.4), rồi O(1) với mảng active/expired và heuristic tương tác (2.6) [C-S10-017]. Chi tiết này chưa xác minh: nó chỉ dựa trên hai nguồn T3 và độ tin cậy 0,6, nên nên đọc như mô tả tổng quan chứ không phải mốc phiên bản chính xác.

## Bảng so sánh hoặc ma trận

Bảng: Cách biểu diễn ưu tiên và chọn tác vụ của các bộ lập lịch Linux, Windows và FreeBSD

| Hệ thống / policy | Ưu tiên biểu diễn bằng | Cách chọn tác vụ | Hệ quả |
|---|---|---|---|
| Linux fair class (CFS) | nice -20..19 ánh xạ weight, mỗi bậc khoảng 1,25 lần [C-S10-004] | vruntime nhỏ nhất trong cây đỏ-đen [C-S10-005] | Công bằng theo tỉ lệ, thiếu khái niệm deadline cho độ trễ [C-S10-010] |
| Linux fair class (EEVDF từ 6.6) | weight cộng slice yêu cầu qua sched_setattr [C-S10-007] | Eligible theo lag, rồi virtual deadline sớm nhất [C-S10-002] | Kiểm soát độ trễ tốt hơn nhưng phức tạp hơn [C-S10-010] |
| Linux RT (SCHED_FIFO/RR) | sched_priority 1..99 [C-S10-004] | Ưu tiên tuyệt đối; FIFO giữ CPU đến khi chặn hoặc nhường | Có thể làm đói tiến trình khác và treo hệ thống [C-S10-012] |
| Windows | 32 mức ưu tiên 0-31 [C-S10-018] | Preemptive, round-robin trong cùng mức [C-S10-018] | Ưu tiên cao hơn luôn preempt ưu tiên thấp hơn [C-S10-018] |
| FreeBSD ULE | Heuristic tương tác, thread affinity (xem chương S11), topology [C-S10-019] | Runqueue riêng từng CPU, nhận diện tương tác [C-S10-019] | Khác hướng lag và deadline ảo của EEVDF [C-S10-019] |

Tiêu chí quyết định là loại bảo đảm bạn cần: fair class cho tỉ lệ chia CPU; RT cho độ ưu tiên tuyệt đối nhưng kèm rủi ro đói tác vụ khác; Windows và ULE cho thấy hai triết lý khác là mức ưu tiên cứng và heuristic tương tác. Không lựa chọn nào trội ở mọi tiêu chí [C-S10-010].

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là ảo tưởng kiểm soát: nice chỉ điều chỉnh tỉ lệ CPU chứ không bảo đảm độ trễ [C-S10-012], còn đặt SCHED_FIFO cho ứng dụng thường có thể làm đói tiến trình khác và treo hệ thống [C-S10-012]. Thứ hai là tinh chỉnh slice: slice quá nhỏ làm tăng preemption và context switch, giảm thông lượng; slice quá lớn làm tăng độ trễ tương tác; thêm nữa khi autogroup bật, nice chỉ có hiệu lực tương đối trong cùng session hoặc nhóm tác vụ [C-S10-013]. Thứ ba là kỳ vọng vào EEVDF: nó cải thiện độ trễ nhờ deadline và preemption nhưng là thay đổi lớn, phức tạp, cần nhiều vòng sửa và từng gây regression [C-S10-010]; tương tác với cgroup chưa được kiểm chứng đầy đủ và cách xử lý lag cho tác vụ ngủ vẫn đang được thiết kế lại [C-S10-014]. Cuối cùng, lựa chọn policy vẫn quan trọng hơn mẹo nice: workload chung nên giữ fair scheduler mặc định, workload đặc thù nên dùng SCHED_BATCH, SCHED_IDLE hoặc sched_ext thay vì sửa nhân [C-S10-011].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ cần sửa. Thứ nhất, nice không phải núm độ trễ: nó đổi tỉ lệ CPU, còn độ trễ đến từ slice, preemption và deadline [C-S10-012]. Thứ hai, không cần đẩy tác vụ tương tác lên mức ưu tiên tuyệt đối để nó phản hồi nhanh: EEVDF dùng eligibility cho công bằng và virtual deadline cho độ khẩn cấp [C-S10-002] [C-S10-006]. Thứ ba, EEVDF không phải điểm kết thúc: quản lý lag cho tác vụ ngủ còn tranh luận, tương tác với cgroup chưa được nghiên cứu, và sched_ext từ 6.12 mở hướng viết scheduler bằng BPF [C-S10-020].
