# S38 — Queueing theory: Little's law, utilization, bottleneck

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đặt hàng đợi hữu hạn vào trung tâm của backpressure: khi hàng đợi đầy, hệ buộc phải chậm lại hoặc từ chối bớt. Nhưng hàng đợi hữu hạn chỉ là hình dạng của ống dẫn; câu hỏi định lượng còn lại là bao nhiêu việc đang chờ thì ống bắt đầu tắc, và vì sao độ trễ không tăng đều mà bùng nổ khi tải tiến gần công suất. Nhánh này trang bị bộ công cụ lý thuyết hàng đợi: Little's law nối số việc, thông lượng và độ trễ; utilization giải thích độ cong của đường trễ; bottleneck chỉ ra nơi nên can thiệp.

## Câu hỏi của nhánh

Vì sao độ trễ tăng phi tuyến khi hệ tiến gần công suất tối đa, và làm sao xác định điểm nghẽn thực sự thay vì đoán theo QPS?

## Phân tích chi tiết

### Hệ hàng đợi có ba thành phần, và Little's law nối chúng mà không cần giả định phân bố

Một hệ hàng đợi gồm item đến, buffer chờ và một hoặc nhiều server phục vụ; Kendall notation A/S/c ghi lại phân bố inter-arrival, phân bố service time và số server song song [C-S38-001]. Trên cấu trúc đó, **Little's law** phát biểu L = λW: số item trung bình trong hệ bằng tốc độ đến trung bình nhân thời gian trung bình một item ở trong hệ [C-S38-002]. Điều làm luật này mạnh không phải công thức mà là giả định tối thiểu của nó: chỉ cần hệ ổn định ở long-run, không cần biết arrival hay service theo phân bố nào, cũng không cần biết thứ tự phục vụ [C-S38-002].

Từ L = λW suy ra ngay cách đo công suất. Với c server giống nhau, **utilization** ρ = λ/(cμ) = λ·E[S]/c là phần thời gian trung bình server bận [C-S38-003]. Đây không phải chỉ số trang trí: khi ρ ≥ 1, tốc độ đến vượt công suất phục vụ nên số việc tăng không giới hạn [C-S38-003], và chính điều đó giải thích vì sao mọi công thức độ trễ chỉ có nghĩa khi ρ < 1 [C-S38-005].

Như vậy Little's law trả lời câu hỏi thứ nhất của nhánh, nhưng chưa cho biết W phụ thuộc ρ thế nào; để thấy độ cong của đường trễ phải đi vào mô hình phục vụ cụ thể.

### Đường cong độ trễ là hyperbola: càng gần ρ = 1, thời gian chờ càng phân kỳ

Câu trả lời ngắn gọn là vì thời gian chờ tỉ lệ với ρ/(1−ρ). Với M/M/1, mean response time là W = S/(1−ρ), nên so với service time S nó gấp 2 lần ở ρ = 0.5, 10 lần ở ρ = 0.9 và 100 lần ở ρ = 0.99; p99 xấp xỉ 4.6 lần mean vì phân bố response time là exponential [C-S38-007] (chưa xác minh: các giá trị này chỉ dựa trên nguồn T3).

Công thức M/M/1 là trường hợp đặc biệt của xấp xỉ Kingman cho G/G/1: E[Wq] ≈ (ρ/(1−ρ))·((Ca² + Cs²)/2)·E[S], trong đó ρ/(1−ρ) là hiệu ứng tắc nghẽn còn (Ca² + Cs²)/2 đại diện cho variability của arrival và service [C-S38-006] (chưa xác minh: chỉ nguồn T3). Hai thừa số đó giải thích vì sao cùng một utilization có thể cho độ trễ rất khác nhau: hệ càng biến động, cùng ρ càng đắt. Hệ quả là headroom 1−ρ quyết định mean latency: giảm một nửa headroom (80%→90%) làm response time gấp đôi, còn 90%→99% làm nó gấp mười với M/M/1, service time 10 ms [C-S38-009] (chưa xác minh: chỉ nguồn T3).

Đường cong còn dốc hơn khi nhìn tail thay vì mean. Với M/M/1, mean và mọi percentile cùng chia sẻ pole 1/(1−ρ), nên mean tốt không bảo đảm tail tốt [C-S38-025]. Ở hệ fan-out lớn, hiệu ứng được khuếch đại lên cấp dịch vụ: nếu mỗi server trong 100 server có p99 = 1 s thì 63% request người dùng vượt 1 s; khi 1/10.000 request chậm và có 2.000 server, gần 1/5 request vượt 1 s [C-S38-008]. Đó là lý do kỹ thuật tail-tolerant có giá trị: chúng cho phép đẩy utilization cao hơn mà không kéo dài tail [C-S38-030].

Vậy nếu đường trễ đã dốc như vậy, can thiệp vào đâu có ích nhất? Phải tìm stage có utilization cao nhất chứ không phải stage ồn ào nhất.

### Điểm nghẽn thực sự là stage có utilization cao nhất, và phải đo bằng tài nguyên thay vì QPS

Bottleneck là tài nguyên hoặc stage có utilization cao nhất: trong một chuỗi queue, stage chậm nhất hoặc bận nhất chi phối waiting time end-to-end, và với mạng thì bottleneck bandwidth là băng thông giới hạn trên đường đi [C-S38-004]. Định nghĩa nghe hiển nhiên nhưng có hệ quả thực hành: tối ưu một stage không phải bottleneck gần như không giảm độ trễ end-to-end, vì stage kia vẫn giữ nguyên thời gian chờ.

Vì sao QPS là thước đo capacity tệ? Vì chi phí mỗi request khác nhau, cùng một QPS có thể tiêu tốn CPU rất khác; nên provision theo tài nguyên thực (ví dụ CPU) và áp giới hạn theo khách hàng [C-S38-022]. Một ví dụ capacity rõ ràng: datacenter có 100 backend task, mỗi task xử lý tối đa 500 req/s thì load balancer giới hạn 50.000 query/s cho datacenter đó [C-S38-014]. Con số 50.000 chỉ có nghĩa khi gắn với tài nguyên của 100 task; tăng QPS mà không tăng tài nguyên chỉ đẩy ρ lên gần 1 [C-S38-003].

Trong mạng, bottleneck không chỉ là băng thông mà còn là điểm vận hành của hàng đợi. Theo power (throughput/delay), điểm tốt cho TCP là standing queue khoảng 5–10% RTT; CoDel dùng interval 100 ms và target 5 ms để giữ utilization cao mà delay thấp [C-S38-016]. Nhưng buffer không phải kẻ thù đơn giản: cần phân biệt good queue (hấp thụ burst, giữ link busy) với bad queue (standing queue chỉ thêm delay), nên giảm buffer đơn thuần không phải giải pháp [C-S38-017]. Bottleneck thực sự vì thế là nơi mà tăng tài nguyên hay giảm variability tạo ra khác biệt đo được, không phải nơi có con số QPS đẹp nhất.

### Average utilization che giấu burst, và áp công thức khi ρ ≥ 1 che giấu overload

Hai sai lầm phổ biến nhất đều là dùng mô hình ngoài miền đúng của nó. Thứ nhất, utilization trung bình che giấu burst ngắn: một server 60% bận trung bình vẫn có thể timeout mỗi giờ vì arrival bursty, do average utilization không mang thông tin về Ca², và smoothing load average cũng có thể nuốt spike ngắn [C-S38-020].

Thứ hai, áp công thức steady-state khi ρ ≥ 1 (hoặc clip utilization xuống dưới 1) che giấu overload: Kingman/M/M/1 chỉ đúng khi ρ < 1 và queue ổn định, còn ρ ≥ 1 nghĩa là backlog tăng vô hạn, biểu hiện thành timeout, OOM và thread exhaustion [C-S38-021]. Ở ρ = 1, hàng đợi chỉ ổn định khi cả inter-arrival lẫn service time đều deterministic; chỉ cần một trong hai không deterministic là không ổn định, và khi ρ > 1 latency phân kỳ thay vì tăng tuyến tính [C-S38-005].

Hệ quả là dashboard utilization phải kèm phân bố và tail, không chỉ trung bình. Đó cũng là lý do tối ưu theo mean latency nguy hiểm: p99/p99.9 mới là điều người dùng thấy [C-S38-025]. Với queueing theory, cách kiểm tra đúng là so mô hình với measurement, tracing và load test thay vì tin công thức [C-S38-038] (chưa xác minh: chỉ nguồn T3).

### Accept queue và retry là hai bottleneck phía hạ tầng hay bị bỏ qua

Hai bottleneck hạ tầng thường không nằm trong mô hình mà nằm ở chỗ nối giữa kernel và ứng dụng. Accept queue đầy khi ứng dụng accept quá chậm khiến client nhận ECONNREFUSED hoặc SYN bị bỏ qua; Linux mặc định tcp_abort_on_overflow = false để burst có thể hồi phục, còn bật true sẽ reset client và có thể gây hại [C-S38-024]. Trên Linux, accept queue (các socket đã established chờ accept) bị giới hạn bởi somaxconn (mặc định 4096 hiện nay) và giá trị backlog truyền vào listen(); SYN queue riêng do tcp_max_syn_backlog giới hạn, và syncookies có thể vô hiệu hóa giới hạn đó [C-S38-031]. Overflow accept queue mặc định chỉ làm mất SYN để client retransmit, còn tcp_abort_on_overflow sẽ reset kết nối; tài liệu kernel khuyến nghị tăng tcp_max_syn_backlog khi server quá tải [C-S38-034].

Lịch sử giải thích vì sao các tham số này khó nhớ. listen backlog ban đầu là số incomplete connection requests; từ Linux 2.2 nó là độ dài accept queue của các socket đã established, còn incomplete queue do tcp_max_syn_backlog quản lý, và somaxconn mặc định là 128 trước 5.4 rồi 4096 từ 5.4 [C-S38-026]. FreeBSD dùng kern.ipc.soacceptqueue (mặc định 128), từng bị đánh giá là quá thấp cho web server tải cao và khuyến nghị tăng lên 1024 hoặc hơn [C-S38-027][C-S38-032]. Windows che bớt chi tiết: HTTP Server API tạo request queue cho mỗi ứng dụng qua HttpCreateHttpHandle, ứng dụng đăng ký URL rồi lấy request bằng HttpReceiveHttpRequest [C-S38-033].

Bottleneck thứ hai là retry. Retry làm tăng arrival rate đúng lúc hệ quá tải, có thể biến quá tải cục bộ thành cascading failure; cách chặn là retry budget (ví dụ tối đa 3 lần/request và tỉ lệ retry dưới 10%) cùng việc trả lỗi overloaded rõ ràng thay vì retry mù [C-S38-023]. Khi overload, các lựa chọn có kiểm soát gồm degraded response, quota theo khách hàng, adaptive throttling phía client và từ chối nhanh theo criticality; backend nên tiếp tục nhận đúng phần nó xử lý được thay vì sập [C-S38-019].

### Đánh đổi cốt lõi: giữ utilization thấp để mua độ trễ hay giữ cao để mua chi phí?

Đánh đổi cốt lõi là utilization–lead time: utilization càng cao lead time càng dài; khi variability cao nên giảm utilization, còn khi utilization cao nên giảm variability [C-S38-015] (chưa xác minh: chỉ nguồn T3). Đây là lý do hệ production thường chạy với headroom đáng kể thay vì sát công suất: phần công suất bỏ không chính là bảo hiểm cho burst và variability.

Cách gộp hàng đợi cũng là một quyết định thiết kế. Với cùng tổng service rate và utilization, shared queue (M/M/c) có mean response thấp hơn separate queues (M/M/1 mỗi queue) khi service exponential; một server nhanh gấp c có mean thấp nhất, nhưng khi service variance cao thứ hạng có thể đảo theo p99 [C-S38-018] (chưa xác minh: chỉ nguồn T3). Nói cách khác, không có cách gộp nào tối ưu cho mọi phân bố service; phải chọn theo percentile cần bảo vệ.

Lịch sử AQM cho thấy đánh đổi này đã được vật lộn nhiều thập kỷ. Vấn đề buffer đầy thường trực được thảo luận từ đầu thập niên 1980 và IRTF kêu gọi triển khai AQM năm 1998; nhiều AQM thất bại vì cấu hình khó và ảnh hưởng xấu đến utilization, dẫn đến CoDel được thiết kế parameterless (công bố 2012, RFC 8289) [C-S38-028]. FQ-CoDel vào Linux từ 3.5 (7/2012), thêm ce_threshold từ 4.2, là qdisc mặc định ở một số distro và có cả implementation cho BSD [C-S38-029].

### Giới hạn của mô hình và những câu hỏi còn mở

Queueing theory là mô hình, không phải bản sao của hệ thật: trong thực hành nó bị giới hạn bởi non-stationarity, arrival tương quan (retry đồng bộ, fan-out), service heavy-tailed và buffer hữu hạn [C-S38-038] (chưa xác minh: chỉ nguồn T3).

Không thể loại bỏ mọi variability: hướng nghiên cứu là kỹ thuật tail-tolerant, và xu hướng phần cứng (power management, heterogeneity) có thể làm variability tăng [C-S38-035]. RFC 8290 §7 liệt kê các hướng còn mở: biến thể flow classification, tương tác với delay-based congestion control, scheduler thay DRR (QFQ/WFQ), độ nhạy tham số của CoDel [C-S38-036]; RFC 8289 cũng ghi nhận cần nghiên cứu thêm tần suất và tầm quan trọng của việc tái vào drop state [C-S38-037]. Với load balancing và overload thì không có magic bullet: cần hiểu hệ thống cùng semantics của request [C-S38-039].

## Cơ chế chi tiết

Little's law liên hệ số việc đang xử lý, thông lượng và độ trễ theo L = λW, và vì không cần giả định phân bố nên nó dùng được cho hầu hết hệ thống: đo λ và L sẽ suy ra W, hoặc đo W để dự đoán số việc đang chờ [C-S38-002]. Utilization đưa công suất phục vụ vào phương trình: ρ = λ/(cμ), và ρ ≥ 1 là ranh giới mất ổn định [C-S38-003].

Đường cong độ trễ theo utilization có dạng hyperbola: thời gian chờ tỉ lệ với ρ/(1−ρ), nên khi ρ tiến về 1 độ trễ phân kỳ thay vì tăng tuyến tính [C-S38-005]. Variability quyết định độ cao của đường cong, nên hai hệ cùng ρ vẫn có thể chờ rất khác nhau [C-S38-006] (chưa xác minh: chỉ nguồn T3).

Để xác định điểm nghẽn thực sự, phải đo utilization theo từng tài nguyên và tìm stage cao nhất: trong chuỗi queue, stage chậm nhất hoặc bận nhất chi phối waiting time end-to-end [C-S38-004]. Đo bằng tài nguyên thay vì QPS vì chi phí mỗi request khác nhau [C-S38-022], và nhớ rằng ρ đo trên trung bình có thể che burst ngắn [C-S38-020].

## Bảng so sánh hoặc ma trận

Bảng: So sánh mean response của ba mô hình giữa mô phỏng 2 triệu request và công thức; các dòng dưới đây là chưa xác minh vì chỉ dựa trên một nguồn T3 [C-S38-012].

| Mô hình | Mean mô phỏng | Mean công thức |
|---|---|---|
| M/M/1 | 10.01 | 10.00 |
| M/D/1 | 5.54 | 5.50 |
| M/G/1 bimodal | 24.80 | 24.68 |

Bảng này củng cố điểm đã nêu: công thức dự đoán mean khá sát kể cả khi service không exponential, nhưng nếu đổi thước đo sang p99 thì khoảng cách có thể lớn hơn nhiều vì mọi percentile cùng chia sẻ pole 1/(1−ρ), và mean không phải thứ người dùng thấy [C-S38-025].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất khi dùng queueing theory là tin vào utilization trung bình: một hệ 60% bận vẫn timeout vì burst [C-S38-020], và khi ρ ≥ 1 công thức steady-state không còn nghĩa nên mọi con số phải kèm điều kiện ρ < 1 [C-S38-005][C-S38-021]. Rủi ro thứ hai là đặt bottleneck nhầm: tối ưu stage không phải stage bận nhất không giảm waiting time end-to-end [C-S38-004], và dùng QPS thay tài nguyên càng dễ đặt sai [C-S38-022]. Rủi ro thứ ba là phản hồi tự khuếch đại: retry trong lúc quá tải tăng λ và có thể biến nghẽn cục bộ thành cascading failure [C-S38-023], còn accept queue đầy thì lỗi biểu hiện ở phía client như ECONNREFUSED chứ không ở dashboard server [C-S38-024]. Về giả định chưa kiểm chứng, các công thức đường cong và ví dụ số trong chương dựa trên nguồn T3, đánh dấu chưa xác minh [C-S38-006][C-S38-007], và phụ thuộc workload nên cần đo lại trên hệ thật [C-S38-038]. Cuối cùng, không có magic bullet cho load balancing và overload [C-S38-039].

## Điều chỉnh nhận thức

Trước nhánh này, độ trễ dễ được nghĩ là hàm tuyến tính của tải và utilization cao là mục tiêu hiệu quả. Bằng chứng cho thấy điều ngược lại: độ trễ là hyperbola theo ρ [C-S38-005], nên headroom chính là tài sản, và utilization trung bình không đại diện cho burst [C-S38-020]. Nhận thức thứ hai phải sửa là tail: với M/M/1, mean và percentile cùng chia sẻ pole 1/(1−ρ) [C-S38-025], nên tối ưu mean không kéo tail xuống; kỹ thuật tail-tolerant mới là hướng giữ tail thấp ở utilization cao [C-S38-030]. Các hướng còn mở được liệt kê trong tài liệu chuẩn [C-S38-036][C-S38-037].
