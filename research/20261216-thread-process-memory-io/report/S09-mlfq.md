# S09 — MLFQ: đa mức phản hồi

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S08 đã đặt FCFS, SJF, round robin và priority lên cùng một bộ thước đo, và câu hỏi còn lại của nó là: nếu hệ không biết trước độ dài job thì lấy gì để xấp xỉ SJF? **MLFQ** trả lời bằng cách quan sát hành vi thay vì hỏi khai báo: mỗi job được đặt vào một hàng đợi ưu tiên, và mức ưu tiên đó được cập nhật theo những gì job đã làm với CPU. Nhánh này phân tích cơ chế học đó, hai cách nó bị lừa hoặc bỏ đói, và cách các hệ điều hành thật đã tiến hóa từ ý tưởng năm 1962.

## Câu hỏi của nhánh

MLFQ suy ra mức ưu tiên từ allotment và số lần nhường CPU; điều gì ngăn một job giữ mức ưu tiên cao bằng cách giả vờ I/O, và điều gì ngăn job ở mức thấp bị bỏ đói vĩnh viễn?

## Phân tích chi tiết

Ba cơ chế của MLFQ nằm ở ba luật: luật 3 đặt job mới lên hàng đợi cao nhất, luật 4 hạ mức khi hết allotment, luật 5 nâng mọi job định kỳ [C-S09-004] [C-S09-005]. Cách đọc hữu ích là coi mỗi luật như một giả thuyết về hành vi job, rồi hỏi giả thuyết đó sai ở đâu và cơ chế nào bảo vệ nó.

### Nhiều hàng đợi ưu tiên biến hành vi quan sát được thành mức ưu tiên

MLFQ là bộ lập lịch ưu tiên nhiều mức: mỗi hàng đợi ứng với một mức ưu tiên, một job sẵn sàng nằm ở đúng một hàng, và job ở mức cao hơn luôn chạy trước [C-S09-001]. Trong cùng một mức, các job chia CPU theo round robin với quantum của hàng đợi đó [C-S09-002]. Allotment là lượng thời gian tối đa một job được chạy tại một mức trước khi bị hạ; trong mlfq.py nó tính bằng số time slice, mặc định 1 time slice với quantum 10 ms [C-S09-003].

Điểm mấu chốt là scheduler không cần biết trước job dài hay ngắn. Nó đặt job mới vào hàng đợi cao nhất theo luật 3 và hạ một mức khi job dùng hết allotment theo luật 4 [C-S09-004]. Vì luật 4 tính tổng thời gian job đã dùng ở mức đó, job I/O-bound thường nhường CPU trước khi hết allotment nên được giữ ở mức cao, còn job CPU-bound dùng hết nên bị hạ [C-S09-004].

Điều này cho thấy mức ưu tiên không phải thuộc tính khai báo mà là giả thuyết về độ dài còn lại của job, được cập nhật sau mỗi lần chạy. Giả thuyết có thể sai: một job dài nhưng hay chờ I/O được đối xử như job ngắn, và đó thường là điều mong muốn cho tương tác. Câu hỏi tiếp theo là điều gì xảy ra nếu job chủ động tạo ra hành vi đánh lừa đó.

### Job có thể giữ mức ưu tiên bằng cách nhường CPU ngay trước khi hết allotment

MLFQ có thể bị gaming: job chủ động nhường CPU ngay trước khi hết allotment để giữ nguyên mức ưu tiên [C-S09-014]. Cơ chế chống là tính sổ chặt hơn, trừ allotment theo tổng thời gian CPU đã dùng ở mức đó bất kể job nhường bao nhiêu lần [C-S09-014]. mlfq.py có cờ -S mô phỏng luật 4a/4b cũ, trong đó job I/O trước khi hết time slice được trả về đúng hàng đợi cũ với allotment đầy đủ, qua đó tái hiện đúng lỗ hổng này [C-S09-015] (chưa xác minh vì chỉ dựa trên một nguồn T3 là README của mlfq.py).

Nếu đổi cách tính sang tổng thời gian, lợi ích của việc nhường sớm biến mất [C-S09-014]; ngược lại, nếu chỉ trừ theo time slice hiện tại, job gian lận giữ được mức cao gần như vô hạn và các job thật sự ngắn bị xếp sau nó [C-S09-014]. Điều này cho thấy cùng một luật 4 có hai cách hiện thực dẫn tới hai hành vi rất khác nhau, và khác biệt chỉ lộ ra dưới workload có I/O.

### Nâng ưu tiên định kỳ là điều kiện để job ở mức thấp không bị bỏ đói

Không có priority boost định kỳ, job ở hàng đợi thấp có thể bị **starvation**: job CPU-bound dài bị hạ xuống thấp, trong khi job tương tác liên tục được đẩy lên cao, nên job thấp có thể không bao giờ được chạy [C-S09-013]. Luật 5 định kỳ sau khoảng thời gian S đưa mọi job về hàng đợi cao nhất để tránh đúng tình huống đó [C-S09-005].

Hệ quả là tham số S quyết định cả hai phía của đánh đổi: S nhỏ thì job thấp được phục vụ sớm nhưng thông tin lịch sử tích lũy bị xóa thường xuyên, S lớn thì việc học chính xác hơn nhưng cửa sổ bỏ đói dài hơn [C-S09-005] [C-S09-013]. Điều này cho thấy MLFQ không thể đồng thời tối ưu độ công bằng và độ chính xác của phân loại; nó chỉ chọn một điểm cân bằng.

### Trace của mlfq.py cho thấy cách đọc hành vi qua từng mili giây

mlfq.py mô phỏng MLFQ của chương OSTEP với mặc định 3 hàng đợi, quantum 10 ms và allotment 1 time slice; công cụ in trace từng mili giây cùng thống kê response/turnaround cho từng job [C-S09-006]. Với workload 3 job dài 84, 42 và 51 ms cùng I/O frequency 7, 3 và 4 ms, trace cho thấy job 0 chạy 7 ms ở mức cao nhất rồi I/O, job 1 chạy 2 ms rồi I/O; thống kê cuối là response trung bình 5,33 ms và turnaround trung bình 178 ms [C-S09-007]. Figure 8.3 của OSTEP tái tạo được bằng lệnh --jlist 0,180,0:100,20,0 -q 10, trong đó job 0 chạy 180 ms không I/O từ t=0 còn job 1 vào ở t=100 ms và chỉ cần 20 ms CPU [C-S09-008]. Cả ba số liệu này đều chưa xác minh vì chỉ có một nguồn T3 là README của công cụ mô phỏng.

Điều này cho thấy trace hữu ích để quan sát cơ chế nhưng chưa đủ làm bằng chứng độc lập: cùng một workload, response trung bình thấp (5,33 ms) đi kèm turnaround trung bình rất cao (178 ms), đúng dấu hiệu của scheduler ưu tiên tương tác. Nếu đổi quantum hoặc allotment, các con số này sẽ đổi và phải chạy lại mô phỏng; vì vậy chúng chỉ dùng để minh họa cơ chế, không dùng để kết luận về hiệu năng thật.

### CTSS 1962 đã đặt đúng bài toán: phân loại tự động theo hành vi

MLFQ không phải ý tưởng mới: Corbato và cộng sự mô tả nó năm 1962 cho CTSS trên IBM 7090, với chương trình vào mức l0 theo kích thước, chạy tối đa 2^l quantum rồi xuống mức l+1, nên quantum tăng gấp đôi theo mức [C-S09-016]. Mục tiêu của CTSS là giảm response time một cách êm ái khi quá tải thay vì sụp đổ do swapping, và việc phân loại hoàn toàn tự động dựa trên hiệu năng cùng kích thước chương trình chứ không dựa vào khai báo của người dùng [C-S09-017].

Điều này cho thấy triết lý cốt lõi đã có từ đầu: scheduler quan sát và phân loại thay vì yêu cầu người dùng tự khai báo. Ngay từ 1962, CTSS đã lưu ý rằng ước lượng capacity và response time rất nhạy với phân bố thời gian phản hồi, kích thước chương trình và nhu cầu tính toán của người dùng, nên phải thận trọng khi đánh giá [C-S09-024]. Bài toán đánh giá đó vẫn còn nguyên, và tôi quay lại nó ở cuối nhánh.

### Các hệ điều hành hiện đại giữ mô hình đa mức nhưng thay cơ chế học

Mô hình ưu tiên động nhiều mức vẫn tồn tại trong các hệ hiện đại, dù mỗi hệ hiện thực một biến thể. FreeBSD dùng ULE với per-CPU run queue và heuristic tương tác, còn Solaris dùng bảng dispatch ts_dptbl cấu hình được cho lớp TS [C-S09-018]. Chi tiết của ULE gồm per-CPU run queue, CPU affinity, nhận biết topology kể cả hyper-threading, heuristic ưu tiên ứng dụng tương tác khi tải cao và quantum chỉnh qua sysctl [C-S09-021]. Trên Solaris, lớp TS thay đổi ưu tiên động theo mức dùng CPU và hành vi ngủ, tham số nằm trong ts_dptbl, còn người dùng đặt user priority trong khoảng -20..+20 theo cấu hình mặc định [C-S09-022]; time slice điển hình là vài trăm mili giây [C-S09-009].

Windows đi theo hướng thang ưu tiên cố định: 32 mức (0-31), round robin ở mỗi mức, dynamic priority được boost khi I/O hoàn tất hoặc cửa sổ nhận input (chỉ với base priority 0-15) rồi giảm dần một mức sau mỗi time slice [C-S09-020]. Linux thì đi ngược hướng: từ 2.6.23 scheduler mặc định là CFS, mô hình đa nhiệm lý tưởng dùng vruntime thay cho nhiều hàng đợi phản hồi; nice điều chỉnh trọng số và CFS đang nhường chỗ cho EEVDF [C-S09-019]. Mỗi đơn vị nice trên Linux làm CFS ưu đãi tiến trình cao hơn khoảng 1,25 lần, với -20 là ưu đãi nhất và +19 là kém nhất [C-S09-012].

Điều này cho thấy MLFQ không biến mất mà bị phân rã: phần học hành vi được thay bằng mô hình công bằng dựa trên vruntime ở Linux, còn phần nhiều mức vẫn tồn tại ở Windows và Solaris dưới dạng bảng tham số. Một điểm chung vẫn còn: tham số hóa là điểm yếu, vì Solaris đặt ưu tiên và time slice trong bảng ts_dptbl với 60 mức ưu tiên toàn cục, tức chính sách được chỉnh bằng cấu hình thay vì một bộ giá trị cố định trong mã nguồn [C-S09-025]. Trên Solaris, time slice lớn hơn dành cho ưu tiên thấp (thường CPU-bound), nhưng tiến trình ưu tiên cao hơn sẽ preempt ngay khi sẵn sàng [C-S09-011]; lớp TS nhắm đồng thời response time tốt cho tương tác và throughput tốt cho CPU-bound bằng cách nâng ưu tiên cho tiến trình ngủ sau khi dùng ít CPU và hạ ưu tiên cho tiến trình chạy CPU lâu [C-S09-010].

### Việc chọn chính sách vẫn là vấn đề mở

Việc chọn chính sách lập lịch vẫn mở: Linux đã chuyển khỏi CFS sang EEVDF, còn sched_ext cho phép nạp chính sách tùy ý viết bằng BPF với API không đảm bảo ổn định giữa các phiên bản kernel [C-S09-023]. Điều này cho thấy ngay cả khi cơ chế MLFQ đã rõ, việc quyết định học gì từ hành vi và dùng thông tin đó thế nào vẫn là lựa chọn thiết kế chứ không phải kết quả suy ra được từ dữ liệu.

## Cơ chế chi tiết

Job ngắn được ưu tiên nhờ allotment: job vào mức cao nhất và chỉ bị hạ khi dùng hết allotment ở mức đó, nên job chạy ngắn hoặc nhường CPU sớm vẫn ở mức cao [C-S09-004].

Gaming priority diễn ra khi job nhường CPU ngay trước khi hết allotment; cách chống là tính sổ theo tổng thời gian CPU đã dùng ở mức đó bất kể số lần nhường [C-S09-014].

Cần nâng ưu tiên định kỳ cho toàn bộ job để tránh starvation, vì job ở hàng đợi thấp có thể không bao giờ được chạy [C-S09-013] [C-S09-005].

## Bảng so sánh hoặc ma trận

Bảng: Ba luật của MLFQ, giả thuyết hành vi mà mỗi luật dựa vào, cách nó bị phá và cơ chế bảo vệ.

| Luật | Giả thuyết | Cách bị phá | Cơ chế bảo vệ |
|---|---|---|---|
| Luật 3: job mới lên mức cao nhất [C-S09-004] | job mới chưa có lịch sử nên tạm tin là ngắn | job dài vào lại mức cao sau mỗi lần boost [C-S09-005] | boost định kỳ giới hạn thời gian chờ [C-S09-005] |
| Luật 4: hạ mức khi hết allotment [C-S09-004] | dùng nhiều CPU ở mức đó nghĩa là CPU-bound | nhường CPU sớm để không bị trừ allotment [C-S09-014] | tính sổ theo tổng thời gian CPU [C-S09-014] |
| Luật 5: định kỳ nâng mọi job [C-S09-005] | ưu tiên cao có thể giữ mãi | boost quá thường xuyên xóa lịch sử học [C-S09-013] | chọn S theo đánh đổi fairness/chính xác [C-S09-005] |

Đọc bảng theo cột bảo vệ: mỗi cơ chế bảo vệ lại tạo ra một điểm yếu mới, nên MLFQ là hệ quả của một chuỗi đánh đổi chứ không phải một thuật toán đóng.

## Điểm nghẽn & rủi ro

Trong triển khai thật, điểm nghẽn của MLFQ không nằm ở việc chọn hàng đợi mà ở ba tham số: quantum, allotment và chu kỳ boost S [C-S09-003] [C-S09-005]. Quantum quá nhỏ làm chi phí chuyển mức và context switch lấn át, còn allotment quá lớn làm job CPU-bound ở lại mức cao lâu, phá tính phân loại [C-S09-004]. Rủi ro thứ hai là gaming: nếu luật 4 chỉ trừ theo time slice hiện tại, job I/O giả giữ được mức cao mãi [C-S09-014]. Rủi ro thứ ba là độ tin của bằng chứng: các trace số liệu của mlfq.py chưa xác minh vì chỉ có một nguồn T3 [C-S09-007]. Cuối cùng, tham số hóa vẫn là điểm yếu của chính sách hiện đại [C-S09-025], và việc chọn chính sách vẫn mở [C-S09-023].

## Điều chỉnh nhận thức

Hai điều cần sửa trong trực giác phổ biến. Thứ nhất, MLFQ không phải SJF: nó chỉ xấp xỉ SJF bằng phản hồi lịch sử [C-S09-004], nên khi phân bố hành vi job thay đổi nhanh, xấp xỉ này sai theo. Thứ hai, nhiều hàng đợi không tự động là công bằng: nếu thiếu boost định kỳ, job ở mức thấp bị bỏ đói [C-S09-013], và nếu boost quá dày, scheduler mất khả năng học. Điều vẫn mở sau nhánh này: chọn tham số nào cho một workload cụ thể vẫn là bài toán đo đạc chứ chưa có lời giải đóng [C-S09-024] [C-S09-023].
