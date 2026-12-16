# S07 — Các chỉ số lập lịch: turnaround, response, fairness

<!-- drp-meta: profile=report kind=deep_dive -->

Một bộ lập lịch có thể trông rất tốt trên chỉ số này và rất tệ trên chỉ số khác, và đó không phải lỗi đo: mỗi chỉ số trả lời một câu hỏi khác nhau về cùng một chuỗi sự kiện. Chương này bóc tách bộ ba turnaround, response và fairness, chỉ ra chỗ chúng kéo nhau, rồi hỏi khi nào workload nên chọn bên nào.

## Câu hỏi của nhánh

Vì sao không thể tối ưu đồng thời mọi chỉ số lập lịch, và mỗi chỉ số trong bộ ba turnaround, response, fairness thực sự đo điều gì?

## Cơ chế chi tiết

**Turnaround time** của một job là thời điểm hoàn tất trừ thời điểm đến, nên nó cộng cả thời gian chờ trong ready queue lẫn thời gian chạy thật trên CPU [C-S07-001]. **Response time** khác ở chỗ chỉ đo từ lúc tương tác được phát ra tới khi bắt đầu có phản hồi, không chờ job chạy xong [C-S07-002]; Linux dùng đúng nghĩa này ở mức man page khi nói về độ trễ lập lịch lại của luồng ưu tiên cao đang chờ I/O [C-S07-003]. Vì thế một job dài có thể có response rất tốt mà turnaround vẫn tệ, và câu hỏi tiếp theo là phần CPU được chia thế nào.

Fairness trả lời câu hỏi ai được bao nhiêu CPU, và nó xung đột với throughput vì chia sẻ theo tỉ lệ luôn phải cân bằng cùng hiệu năng, độ trễ và năng lượng [C-S07-004]. Trong mô hình proportional share, công bằng không có nghĩa chia đều tuyệt đối mà là mỗi bên nhận đúng phần theo trọng số hay currency của nó, như lottery scheduling hiện thực bằng cơ chế ngẫu nhiên có điều khiển [C-S07-005]. Hệ quả là chạy tác vụ lâu trên một CPU để tận dụng cache tốt cho throughput lại hại tính tương tác, còn cân bằng tải, giữ CPU bận và tiết kiệm điện đòi hỏi các quyết định ngược nhau [C-S07-006].

Vậy workload quyết định chỉ số nào được ưu tiên: batch cần turnaround và throughput, tương tác cần response time, và đôi khi giảm phương sai quan trọng hơn giảm giá trị trung bình [C-S07-015]. Không có một con số duy nhất đại diện cho chất lượng scheduler; phần phân tích dưới đây đi vào từng chỉ số, cách chính sách cụ thể làm nó tốt lên, và cái phải trả giá.

## Phân tích chi tiết

### Turnaround cộng cả hàng đợi, response chỉ tính chặng đầu

Hai chỉ số này cùng bắt đầu từ thời điểm job đến nhưng kết thúc ở hai mốc khác nhau. Turnaround time đo tới lúc hoàn tất, nên nó gồm thời gian chờ trong ready queue lẫn thời gian thực sự chạy [C-S07-001]; response time dừng ở phản hồi đầu tiên và vì vậy không chờ job xong [C-S07-002]. Với tác vụ tương tác, người dùng cảm nhận response chứ không phải turnaround: gõ phím thấy chữ hiện ra là đủ, dù tiến trình xử lý vẫn chạy tiếp.

Linux chính thức hóa khái niệm này ở mức man page: với luồng ưu tiên cao bị chặn chờ I/O, response time là độ trễ trước khi nó được lập lịch lại, và driver có thể giảm độ trễ bằng cơ chế slow-interrupt [C-S07-003]. Điều đó cho thấy response không chỉ là chuyện của scheduler mà còn phụ thuộc đường đi ngắt và driver. Ngược lại, một batch job không có người chờ nên turnaround và thông lượng mới là thước đo hợp lý, và việc chọn chỉ số phụ thuộc workload chứ không phải sở thích [C-S07-015].

### Fairness theo tỉ lệ: không chia đều mà chia theo trọng số

Fairness không phải một đại lượng đơn lẻ cần tối đa hóa mà là mục tiêu chia sẻ CPU theo tỉ lệ, luôn được cân bằng cùng hiệu năng, độ trễ và năng lượng [C-S07-004]. Cách hiểu chia đều tuyệt đối là sai: trong mô hình proportional share, mỗi bên nhận phần theo trọng số hay currency, và lottery scheduling hiện thực điều này bằng cơ chế ngẫu nhiên có điều khiển [C-S07-005]. Trọng số khác nhau cho phần khác nhau, nên công bằng ở đây là công bằng theo tỉ lệ đã thỏa thuận chứ không phải mỗi người một phần bằng nhau.

Cái giá của fairness hiện ngay khi đặt cạnh throughput: chạy lâu trên một CPU tận dụng cache tốt cho throughput nhưng hại tính tương tác, trong khi cân bằng tải, giữ CPU bận và tiết kiệm điện lại đòi hỏi quyết định ngược lại [C-S07-006]. Nói cách khác, công bằng hơn cho mọi tác vụ thường làm chậm nhóm tác vụ có thể chạy liền mạch, và ngược lại. Đây là lý do các hệ điều hành không tối ưu một chỉ số duy nhất mà chọn một điểm cân bằng có trọng số.

### Quantum nhỏ không tự động tốt hơn

Round robin (xem chương S08) minh họa đánh đổi quantum: quantum nhỏ chia CPU đều và giảm response time nhưng tăng số context switch, quantum lớn giảm overhead nhưng dần thoái hóa thành FCFS, và quy tắc thực dụng là khoảng 80% CPU burst nhỏ hơn quantum [C-S07-007]. Quantum quá nhỏ là bẫy hiệu năng vì overhead chuyển ngữ cảnh lấn át công việc hữu ích, còn quá lớn thì mất tính tương tác [C-S07-021].

Số liệu cụ thể cho thấy quantum nhỏ không tự động tốt hơn: với ba tiến trình burst 10 ms, turnaround trung bình là 29 ms khi quantum 1 ms nhưng chỉ còn 20 ms khi quantum 10 ms [C-S07-014]. Với workload 5 tiến trình, thời gian chờ trung bình của FCFS là 28 ms, SJF là 13 ms và RR là 23 ms [C-S07-013]: SJF thắng ở thời gian chờ nhưng cần biết trước burst, còn RR đổi thời gian chờ lấy response đều hơn. Đó là lý do SJF lý tưởng trên giấy nhưng thực tế phải dự đoán burst bằng trung bình mũ, và biến thể tiệm quyền SRTF cải thiện thêm [C-S07-008].

Ví dụ convoy effect cho thấy cùng một bộ job, thứ tự phục vụ đổi mạnh kết quả: ba tiến trình burst 24, 3, 3 ms chạy FCFS có thời gian chờ trung bình 17 ms, nhưng nếu hai job ngắn chạy trước thì chỉ còn 3 ms [C-S07-012]. Điều này cho thấy chỉ số trung bình phụ thuộc thứ tự chứ không chỉ công suất CPU. Với scheduler hiện đại dùng lag, ba tác vụ A, B, C cùng khởi động, A chạy hết slice 30 ms trong khi mỗi tác vụ đáng lẽ được 10 ms, nên lag của A là -20 ms còn B và C là +10 ms, và tổng lag của hệ luôn bằng 0 [C-S07-011] (chưa xác minh: chỉ có một nguồn T3 với confidence 0.5).

### Mỗi hệ điều hành đặt trọng tâm ở một chỉ số khác nhau

Ba hệ thống lớn trả lời bài toán đa chỉ số theo ba cách. Linux phân tầng theo scheduling class: SCHED_DEADLINE cao nhất, rồi SCHED_FIFO và SCHED_RR, rồi các policy fair dùng nice, và trong fair class EEVDF dùng lag cùng virtual deadline thay cho vruntime thuần của CFS [C-S07-029]. Windows dùng 32 mức priority, luôn chạy thread ở mức cao nhất, round-robin trong cùng mức và preempt ngay khi có thread ưu tiên cao hơn, với dynamic boost chỉ áp dụng cho mức 0-15 [C-S07-030]. FreeBSD ULE thì nghiêng về heuristic tương tác, per-CPU run queue, nhận biết topology và SMT cùng affinity [C-S07-031]. Đặt cạnh nhau, Linux nặng về fair-share theo trọng số, Windows nặng về priority nhiều mức với boost động, còn FreeBSD nặng về heuristic tương tác và topology [C-S07-032].

Lịch sử cho thấy trọng tâm dịch dần từ batch sang tương tác rồi sang chia sẻ theo tỉ lệ: Linux đi từ O(1) sang CFS (2.6.23), thêm SCHED_DEADLINE (3.14) rồi EEVDF (6.6) [C-S07-025]; dòng proportional share có lottery scheduling năm 1994, EEVDF năm 1995 và CFS năm 2007 [C-S07-026]. Windows trước 3.x không tiệm quyền, chuyển sang preemptive từ Windows 95 với 32 mức ưu tiên và boost động cho tác vụ tương tác [C-S07-027], còn FreeBSD có ULE từ 5.1 [C-S07-028]. Cùng một câu hỏi về fairness vì thế có thể nhận ba câu trả lời khác nhau tùy hệ, và so sánh số đo giữa chúng phải kèm cả phiên bản lẫn cấu hình.

### Chọn chỉ số theo workload và theo cái giá phải trả

Việc chọn chỉ số phụ thuộc workload: batch ưu tiên turnaround và throughput, tương tác ưu tiên response time, và đôi khi giảm phương sai quan trọng hơn giảm trung bình [C-S07-015]. Nhưng tối ưu một chỉ số thường có giá: bảo đảm real-time cho độ trễ tốt nhưng preempt mạnh, nên Linux giới hạn bằng RLIMIT_RTTIME và mặc định dành 5% CPU cho tác vụ không real-time để phần còn lại vẫn có CPU [C-S07-016]. Tương tự, quota CFS bandwidth bảo vệ nhóm nhưng throttle cả khi máy nhàn rỗi, còn burst vay thêm thời gian nhưng đánh đổi bằng nguy cơ trễ deadline [C-S07-017].

Đánh đổi cũng xuất hiện ở tầng đặt tác vụ: cân bằng tải di chuyển thread sang CPU khác để đều hơn nhưng làm mất cache ấm, còn ghim chặt giữ locality nhưng có thể để CPU nhàn rỗi, nên thực tế dùng ngưỡng để chỉ migrate khi mất cân bằng đủ lớn [C-S07-018]. Ngay trong EEVDF, tác vụ có slice ngắn hơn nhận virtual deadline sớm hơn nên chạy trước, cải thiện responsiveness nhưng preempt nhiều hơn; slice quá ngắn làm tác vụ chậm tổng thể [C-S07-019]. Giao diện điều khiển slice cũng đang đổi: sched_attr có sched_runtime cùng util_min và util_max, và loạt patch hoàn thiện EEVDF đề xuất cho mọi tác vụ xin slice trong khoảng 100 µs đến 100 ms [C-S07-010].

Ưu tiên hóa là nơi cái giá trở nên nguy hiểm: SJF và priority luôn chọn job ngắn hoặc ưu tiên cao nên job dài có thể không bao giờ chạy, hệ điều hành xử lý bằng aging, và Windows cảnh báo priority cao kéo dài sẽ chặn thread khác [C-S07-020]. Vì vậy một chỉ số đẹp trên trung bình có thể che một tác vụ bị đói hoàn toàn, và cần đọc cả phân vị lẫn thời gian chờ dài nhất.

## Bảng so sánh hoặc ma trận

Bảng: Bốn chỉ số lập lịch theo câu hỏi chúng trả lời, chính sách làm chúng tốt lên và cái phải trả giá.

| Chỉ số | Trả lời câu hỏi | Chính sách làm tốt | Cái bị hy sinh |
|---|---|---|---|
| Turnaround | Job mất bao lâu từ lúc đến đến lúc xong? | SJF ưu tiên job ngắn [C-S07-008] | Job dài bị đói nếu thiếu aging [C-S07-020] |
| Response | Bao lâu tới phản hồi đầu tiên? | Quantum nhỏ, preempt sớm [C-S07-007] | Overhead chuyển ngữ cảnh [C-S07-021] |
| Fairness | Ai được bao nhiêu CPU? | Chia sẻ theo trọng số [C-S07-005] | Throughput và cache locality [C-S07-006] |
| Throughput | Mỗi đơn vị thời gian xong bao nhiêu job? | Chạy dài, ít chuyển ngữ cảnh [C-S07-006] | Độ trễ tương tác [C-S07-004] |

Bảng này cho thấy không hàng nào có cột cuối trống: mọi chỉ số đạt được đều lấy từ một chỉ số khác, và quyết định thực sự là chọn ai chịu thiệt. Với workload tương tác, response và fairness thường thắng; với batch, turnaround và throughput; với hệ hỗn hợp, quota và priority chỉ là cách chia phần thiệt chứ không xóa nó đi [C-S07-004] [C-S07-006] [C-S07-017].

## Điểm nghẽn & rủi ro

Đo đạc chính các chỉ số này cũng là điểm nghẽn. Nice không có hiệu lực tuyệt đối khi bật autogroup vì nó chỉ so sánh process trong cùng nhóm hay phiên, nên tăng nice ở terminal này có thể không ảnh hưởng terminal khác [C-S07-022]. Trên Windows, boost ưu tiên khi process vào foreground, có input hoặc khi I/O hoàn tất rồi giảm dần về base sau mỗi time slice khiến benchmark dễ quy sai công cho scheduler [C-S07-023]. Và đọc quota mà quên slice cục bộ chưa hết hạn có thể kết luận sai: nhóm có thể vượt quota tạm thời khoảng 1 ms mỗi CPU [C-S07-024].

Rủi ro thứ hai là tin vào một mô hình chưa hoàn chỉnh. Quản lý lag cho tác vụ ngủ vẫn là vấn đề mở vì lag suy giảm theo virtual runtime nhưng cách xử lý còn đang thảo luận [C-S07-033], và tương tác giữa EEVDF với control groups chưa được điều tra đầy đủ khi các patch hoàn thiện được đưa ra năm 2024 [C-S07-034] (chưa xác minh: chỉ có một nguồn T3 với confidence 0.5). Hệ quả thực hành: một benchmark trên một máy không đủ ngoại suy sang máy khác hay workload khác, nên mọi kết luận về scheduler phải kèm điều kiện đo.

## Điều chỉnh nhận thức

Cách hiểu ban đầu hay gặp là fairness chỉ là một con số chia đều và có thể tối ưu cùng lúc với throughput, nhưng bằng chứng ở trên cho thấy fairness là chia theo tỉ lệ và luôn đi kèm đánh đổi [C-S07-004] [C-S07-005]. Điều cần sửa thứ hai là giả định có một chỉ số đơn nhất đại diện cho chất lượng scheduler: dung hòa độ trễ, thông lượng, tiết kiệm điện và CPU không đồng nhất vẫn là bài toán mở, vì tối ưu công bằng có thể phải nhường cho lợi ích cache, giữ CPU bận hoặc pin [C-S07-035] (chưa xác minh: chỉ có một nguồn T3 với confidence 0.5). Cuối cùng, ngữ nghĩa công bằng vẫn phức tạp trong thực tế vì autogroup làm nice chỉ tương đối và vì di chuyển tác vụ giữa các CPU vừa để cân bằng tải vừa để giữ cache là đánh đổi chưa có lời giải trọn vẹn [C-S07-036].
