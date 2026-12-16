# S06 — Đo chi phí context switch

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước mô tả context switch phải lưu và khôi phục những gì; câu hỏi của chương này là làm sao đo được chi phí đó mà không đo lẫn thứ khác. Một con số như 1,2 µs hay 438 µs chỉ có nghĩa khi biết nó gồm những gì: thời gian kernel thật sự đổi tác vụ, phần cache và TLB bị dội lại sau đó, hay cả hai cộng với overhead của công cụ đo. Nhánh này lần theo cách các benchmark tách những phần đó, dùng phép trừ nào, và những điều kiện nào khiến con số thu được không còn đại diện cho chi phí chuyển ngữ cảnh.

## Câu hỏi của nhánh

Phép đo ping-pong nào thật sự tách được chi phí chuyển ngữ cảnh thuần túy khỏi phần lây nhiễm cache, và từ điểm nào thì con số thu được không còn đo context switch nữa?

## Cơ chế chi tiết

### Đo context switch bằng cách nào mà không lẫn syscall overhead?

Muốn đo chi phí chuyển ngữ cảnh, trước hết phải ép kernel chuyển ngữ cảnh thật: dựng microbenchmark ping-pong giữa hai hoặc nhiều tác vụ nối bằng pipe, futex hay condition variable, để mỗi vòng lặp buộc tác vụ đang chạy phải ngủ và tác vụ kia được đánh thức, rồi chia tổng thời gian cho số lần chuyển; lmbench `lat_ctx` làm đúng như vậy với một vòng process nối bằng pipe [C-S06-002]. Vấn đề là tổng thời gian vừa đo còn chứa thời gian của chính các syscall read/write dùng để ping-pong, nên phần overhead phải được đo riêng và trừ đi: baseline syscall được lấy bằng một process tự gửi rồi nhận dữ liệu qua pipe, và `lat_ctx` còn trừ thêm overhead đo trên cache nóng, trong khi Li–Ding–Shen trừ thời gian của một process mô phỏng để loại chi phí read/write [C-S06-004] [C-S06-013]. Như vậy cùng một vòng lặp, nhưng có ba phép đo: tổng, baseline syscall, và phần dư được quy cho switch.

### Working set lớn làm số đo thay đổi ra sao?

Khi tác vụ chạm vào ngày càng nhiều dữ liệu, mỗi lần chuyển phải khôi phục không chỉ thanh ghi mà cả trạng thái cache, và số đo tăng vọt khi working set vượt dung lượng cache: `lat_ctx` định nghĩa switch bao gồm cả thời gian khôi phục cache state và cảnh báo số đo có chứa cache misses của process lớn, Tsuna thấy chi phí tăng mạnh khi working set vượt L1d/L2, còn Li–Ding–Shen ghi nhận chi phí đi từ vài µs lên hàng trăm µs khi dữ liệu không còn vừa L2 [C-S06-005]. Điều này cho thấy working set là một núm điều chỉnh chứ không phải chi tiết phụ: cùng một máy, cùng một kernel, con số có thể chênh hàng chục đến hàng trăm lần chỉ vì kích thước mảng dữ liệu. Nhưng tăng mãi cũng không tốt hơn: đến một mức, phép đo chuyển sang đo băng thông và độ trễ bộ nhớ thay vì đo chi phí switch, vì thời gian chủ yếu dành cho việc nạp dữ liệu chứ không phải cho việc đổi tác vụ [C-S06-009].

### Khi nào tăng thread lại làm giảm thông lượng?

Với mỗi thread runnable thêm vào, số lần chuyển tăng và mỗi lần chuyển lại xả cache của thread vừa chạy; vì chi phí gián tiếp được quy cho phần cache, TLB và branch predictor bị ô nhiễm bởi tác vụ trước [C-S06-001], tổng working set hiệu dụng của tất cả thread cộng lại lớn dần và chạm ngưỡng cache sớm hơn nhiều so với một thread đơn độc [C-S06-005]. Khi vượt ngưỡng đó, thời gian không còn dành cho công việc hữu ích mà cho việc nạp lại dữ liệu, đúng như trường hợp phép đo biến thành đo bộ nhớ [C-S06-009]. Thêm nữa, thread càng nhiều thì switch không tự nguyện do hết timeslice càng nhiều, và loại switch này khác về bản chất với switch do chờ tài nguyên [C-S06-015].

## Phân tích chi tiết

### Chi phí context switch có hai nửa, và một con số không đo được cả hai

Định nghĩa có ích nhất tách chi phí context switch thành hai phần: trực tiếp (lưu/khôi phục thanh ghi và trạng thái CPU, chạy code scheduler, nạp lại TLB, xả pipeline) và gián tiếp (cache, TLB, branch predictor bị ô nhiễm bởi tác vụ vừa chạy trước đó) [C-S06-001]. Hai phần này hành xử khác nhau: phần trực tiếp gần như không đổi giữa các lần chuyển, còn phần gián tiếp phụ thuộc vào việc tác vụ kế tiếp chạm vào bao nhiêu dữ liệu và dữ liệu đó còn nằm trong cache hay không. Vì vậy một benchmark chỉ với vài biến đếm sẽ đo rất tốt phần trực tiếp nhưng gần như bỏ qua phần gián tiếp [C-S06-009]. Câu hỏi đặt ra cho phần tiếp theo là: nếu muốn cả hai, phải thay đổi phép đo thế nào để không trộn lẫn chúng?

### Phép trừ baseline biến tổng thời gian thành chi phí thuần túy

Cách tách phổ biến nhất là phép trừ baseline: đo thời gian round-trip khi tác vụ không truy cập dữ liệu (C1), đo lại với mảng dữ liệu có kích thước và stride khác nhau (C2), rồi ước lượng chi phí gián tiếp bằng C2 trừ C1; baseline syscall được đo bằng một process tự gửi/nhận qua pipe và trừ khỏi tổng [C-S06-004]. `lat_ctx` trừ phần overhead đo trên cache nóng, còn Li–Ding–Shen trừ thời gian của một process mô phỏng để loại chi phí read/write syscall [C-S06-013]. Điều này cho thấy con số cuối cùng không phải là một phép đo trực tiếp mà là hợp của nhiều phép đo, nên sai số của từng phép trừ đều cộng dồn vào kết quả; nếu baseline được đo trong điều kiện khác với phép đo chính, phần trừ đi sẽ không khớp. Đó là lý do các tác giả phải nêu rõ họ trừ cái gì, và là lý do các con số giữa các bài không so sánh được nếu không biết cách trừ.

### Working set quyết định phép đo đang đo switch hay đang đo bộ nhớ

Số đo phụ thuộc mạnh vào thế hệ phần cứng và kích thước working set. Trên SPARCstation 2, `lat_ctx` cho 71 µs với 2 process (size 0) và 438 µs với 20 process; Li–Ding–Shen 2007 đo trung bình 3,8 µs trên Xeon; Eli Bendersky 2018 đo 1,2–1,5 µs khi ghim CPU và khoảng 2,2 µs khi không ghim [C-S06-007]. Khoảng cách giữa 71 µs và 1,2 µs phần lớn đến từ phần cứng vài thập kỷ khác nhau, nhưng khoảng cách 438 µs so với 71 µs trên cùng máy lại đến từ số process và working set đi kèm mỗi process [C-S06-007]. Khi working set vượt cache, phép đo không còn đo chi phí chuyển ngữ cảnh mà đo độ trễ nạp dữ liệu từ bộ nhớ [C-S06-009]. Hệ quả thực hành: mọi con số context switch phải đi kèm kích thước working set và cấu hình máy, nếu không nó chỉ là một con số vô nghĩa về mặt so sánh.

### Ghim CPU và cố định tần số để loại migration khỏi phương trình

Một nguồn sai khác nữa là tác vụ bị migrate giữa các core hay physical CPU: cache của core mới lạnh, kết quả dao động mạnh, và phép đo lẫn chi phí migration với chi phí switch. Cách xử lý là ghim tác vụ vào một CPU, chạy trên hệ yên tĩnh, và đối chiếu các bộ đếm `context-switches`, `cpu-migrations`, `cache-misses` của perf; `/proc/schedstat` bổ sung thời gian chạy, thời gian chờ runqueue và số timeslice để tách độ trễ lập lịch khỏi thời gian chạy thực [C-S06-006]. Kết quả của việc ghim rất lớn: Tsuna thấy switch nhanh hơn 45–70% khi ghim, còn Eli thấy khoảng 2,2 µs giảm còn 1,2–1,5 µs trên Haswell i7-4771 [C-S06-012]. Các số chi tiết hơn của Tsuna (1,3–1,6 µs cho process và 1,1–1,4 µs cho thread trên các Xeon đời 2006–2012) là chưa xác minh, vì chúng chỉ dựa trên blog T3 của chính tác giả đo và chưa được đối chiếu độc lập [C-S06-008].

### Số lần chuyển không phải là chi phí: voluntary, involuntary và overhead công cụ

Một cái bẫy hay gặp là dùng một syscall rẻ như gettid hay getpid để suy ra chi phí context switch: kernel thường chỉ chuyển mode rồi quay lại, không deschedule, nên vmstat không thấy switch tăng và số đo chỉ cỡ 50–105 ns mỗi syscall; muốn đo switch phải ép tác vụ ngủ hoặc chờ, và OS đếm switch như một sự kiện riêng qua `ru_nvcsw`/`ru_nivcsw` [C-S06-011]. Cũng cần phân biệt voluntary và involuntary: `ru_nvcsw` là tự nhường CPU vì chờ tài nguyên, `ru_nivcsw` là bị preempt hay hết timeslice, `/proc/<pid>/status` phơi cả hai, và benchmark futex/pipe chủ yếu tạo voluntary switch nên không đại diện cho preemption [C-S06-015]. Cuối cùng, công cụ đo cũng phải trả giá: đọc timer qua vDSO không vào kernel nhưng vẫn cần nhiều lần đo lấy trung bình vì `lat_ctx` dao động 10–15% giữa các lần chạy [C-S06-014], còn trace/`perf sched` cho latency từng switch nhưng tốn overhead ghi trace và có thể mất sự kiện, trong khi bộ đếm OS ít xâm lấn hơn nhưng chỉ cho số lần chứ không cho latency [C-S06-010]. Mỗi lựa chọn công cụ vì thế là một đánh đổi giữa độ chi tiết và độ nhiễu do chính công cụ gây ra.

### Điều gì còn thiếu để các con số so sánh được với nhau

Vấn đề mở lớn nhất là chưa có định nghĩa chuẩn thống nhất cho context switch cost, gồm những gì và đo ở mức nào, nên các con số giữa các nghiên cứu khó so sánh; việc tách chi phí gián tiếp vẫn khó vì cache, TLB và branch predictor dùng chung giữa các tác vụ và chịu nhiễu nền [C-S06-022] (chưa xác minh: đây là tổng hợp từ các blog T3 chứ không phải một nghiên cứu thống nhất). Bức tranh còn phức tạp vì chi phí phụ thuộc phần cứng, biện pháp bảo mật như KPTI/PCID hay SMT, và môi trường ảo hóa, nên kết quả microbenchmark khó ngoại suy; tài liệu kernel x86 PTI còn liệt kê các hạng mục dự kiến làm tiếp như tránh ghi CR3 khi giá trị không đổi và cho phép bật/tắt PTI lúc runtime [C-S06-023]. Điều này không mới: từ đầu 2018, KPTI tách page table của user và kernel nên CR3 phải đổi ở mỗi lần vào/ra kernel và global TLB entries mất sau context switch; LWN ước tính chi phí khoảng 5% runtime, còn tài liệu x86 PTI ghi mức mất hiệu năng riêng do TLB không vượt quá 1% và PCID giúp bớt flush toàn bộ TLB [C-S06-017]. Nhìn dài hạn, phép đo đã tiến hóa từ ring-pipe của lmbench thập niên 1990, sang mô hình tách trực tiếp/gián tiếp bằng C1/C2 năm 2007, sang công cụ đếm và trace trong kernel, rồi các phép đo x86 hiện đại cho khoảng 1–2 µs khi ghim CPU [C-S06-016]; song song đó, các bộ đếm switch theo tác vụ đã có từ BSD đầu thập niên 1980 với `ru_nvcsw`/`ru_nivcsw`, trước cả các benchmark latency hiện đại [C-S06-018].

## Bảng so sánh hoặc ma trận

Bảng: Ba họ phương pháp đo context switch theo độ chi tiết, độ xâm lấn và điều kiện dùng.

| Phương pháp | Đo được | Không đo được | Dùng khi |
|---|---|---|---|
| Ping-pong microbenchmark (`lat_ctx`, pipe/futex) | Chi phí trực tiếp mỗi lần chuyển, tách được bằng baseline [C-S06-002] [C-S06-004] | Chi phí gián tiếp đầy đủ nếu working set nhỏ [C-S06-009] | Cần latency sạch trong phòng thí nghiệm |
| Bộ đếm OS (`getrusage`, `/proc`, `schedstat`) | Số lần voluntary/involuntary, migration, thời gian runqueue [C-S06-003] [C-S06-019] | Latency của từng lần chuyển [C-S06-010] | Chạy trên production, ít xâm lấn |
| Trace và `perf sched` | Latency từng sự kiện, thứ tự nhân quả [C-S06-010] | Độ phủ đầy đủ khi buffer tràn, vì có thể mất sự kiện [C-S06-010] | Điều tra một bất thường cụ thể |

Tiêu chí quyết định là câu hỏi đang hỏi: nếu cần một con số latency có thể so sánh, ping-pong với baseline là lựa chọn; nếu cần biết hệ đang làm gì trên production, bộ đếm OS rẻ và an toàn hơn; nếu cần hiểu một sự cố cụ thể, trace cho nhiều chi tiết nhất nhưng phải chấp nhận overhead và nguy cơ mất sự kiện [C-S06-010].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất khi đo context switch là tin vào một con số duy nhất: nó có thể chỉ phản ánh phần trực tiếp, hoặc chỉ phản ánh phần bộ nhớ, hoặc bị thổi phồng bởi overhead công cụ, mà không có cảnh báo nào trong output. Ghim CPU và cố định tần số là điều kiện cần nhưng chưa đủ, vì working set, số thread, loại switch và thế hệ phần cứng đều thay đổi kết quả từ vài lần đến hàng trăm lần [C-S06-005] [C-S06-007]. Trên production, trace có thể mất sự kiện đúng lúc cần nhất [C-S06-010], còn bộ đếm OS chỉ đếm chứ không cho latency [C-S06-003]. Cuối cùng, mọi kết quả microbenchmark đều khó ngoại suy sang máy khác vì phụ thuộc KPTI, SMT, ảo hóa [C-S06-023]; và vì chưa có định nghĩa chuẩn, con số đẹp có thể chỉ là kết quả của một định nghĩa khác với định nghĩa người đọc tưởng [C-S06-022] (chưa xác minh).

## Điều chỉnh nhận thức

Điều phải sửa sau nhánh này là ấn tượng rằng context switch có một chi phí cố định cỡ vài µs: chi phí đó tồn tại nhưng là phần trực tiếp, đo được khi working set nhỏ và CPU được ghim; phần lớn hơn trong thực tế là gián tiếp, phụ thuộc cache và working set, và chính nó biến phép đo thành phép đo bộ nhớ khi working set quá lớn [C-S06-001] [C-S06-009]. Câu hỏi vẫn mở là làm sao xây một phép đo chuẩn chia được cả hai phần trên nhiều thế hệ phần cứng mà vẫn tái lập được; các tổng hợp hiện có về vấn đề này vẫn chưa xác minh [C-S06-022], còn tài liệu kernel thì ghi nhận những hạng mục còn phải làm [C-S06-023].
