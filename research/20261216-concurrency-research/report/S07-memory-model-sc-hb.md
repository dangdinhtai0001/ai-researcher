# S07 — Memory model: sequential consistency và happens-before

<!-- drp-meta: profile=report kind=deep_dive -->

Khi hai luồng cùng đọc và ghi một biến, câu hỏi không chỉ là có khóa hay không, mà là thứ tự nào được phép. Chương này thay trực giác «đọc thấy giá trị mới nhất» bằng một hợp đồng chính xác hơn: mô hình bộ nhớ, với happens-before là quan hệ trung tâm [C-S07-001]. Mục tiêu là hiểu vì sao hợp đồng đó cần thiết, nó bảo đảm gì, và nó đánh đổi điều gì.

## Câu hỏi của nhánh

Vì sao cần một mô hình bộ nhớ thay vì chỉ nói «đọc thấy giá trị mới nhất», và happens-before xác định chính xác lần đọc nào được thấy lần ghi nào như thế nào?

## Phân tích chi tiết

### Vì sao «giá trị mới nhất» không định nghĩa được nếu thiếu một thứ tự toàn cục

Một **mô hình bộ nhớ** là hợp đồng giữa chương trình và trình biên dịch/phần cứng: phần cứng chỉ được tái sắp xếp trong giới hạn mô hình cho phép, còn chương trình phải giả định mọi thứ tự được phép đều có thể xảy ra [C-S07-001]. Về hình thức, mô hình nhận một chương trình cùng một vết thực thi rồi quyết định vết đó có hợp lệ không bằng cách kiểm tra lần ghi mà mỗi lần đọc quan sát được [C-S07-002]. Định nghĩa nghe trừu tượng, nhưng chỉ cần hai luồng là đủ thấy vì sao quy tắc «mới nhất» thất bại.

Xét chương trình kinh điển: luồng 1 ghi x = 1 rồi đọc r1 = y; luồng 2 ghi y = 1 rồi đọc r2 = x, với x và y ban đầu bằng 0. Dưới **nhất quán tuần tự**, kết quả r1 = 0 và r2 = 0 là bất khả thi: một trong hai lần ghi phải xảy ra trước, và lần đọc ở luồng kia buộc phải thấy nó. Nhưng khi phần cứng có store buffer, cả hai lần ghi có thể còn nằm trong bộ đệm cục bộ khi hai lần đọc chạy, nên cả hai đều thấy 0; đây chính là kết quả được phép trên x86-TSO và ARM/POWER [C-S07-010]. Điều này cho thấy không có một thời điểm chung để phán «giá trị nào mới nhất»: mỗi luồng có thể thấy một lịch sử cập nhật khác nhau [C-S07-027].

Hệ quả là thay vì hỏi «giá trị mới nhất là gì», ta hỏi «lần đọc này được phép thấy những lần ghi nào». Một lần đọc không nhất thiết thấy lần ghi gần nhất; nó có thể thấy giá trị khởi tạo hoặc một lần ghi đang tranh chấp, và chính mô hình xác định tập giá trị được phép [C-S07-028]. Nếu đổi sang giả định «lần đọc luôn thấy lần ghi mới nhất», toàn bộ các kết quả hợp lệ trên phần cứng yếu sẽ bị coi là lỗi, trong khi thực ra chúng là hành vi mà hệ thống được phép biểu hiện [C-S07-012]. Đó cũng là lý do cần một mô hình thay cho quy tắc mơ hồ: nếu không có mô hình, trình biên dịch và phần cứng có thể tùy ý biến đổi chương trình đa luồng, còn mô hình giới hạn các tối ưu được phép để chương trình vẫn giữ hành vi mà lập trình viên được hứa [C-S07-029].

### Sequential consistency: mô hình đẹp nhưng đắt

**Nhất quán tuần tự** nói rằng tồn tại một tổng thứ tự trên mọi thao tác bộ nhớ, tương thích với thứ tự chương trình của từng luồng, và mỗi lần đọc thấy lần ghi gần nhất đứng trước nó trong tổng thứ tự đó [C-S07-030]. Đây là mô hình mà Lamport hình thức hóa năm 1979 cho máy đa xử lý, và nó vẫn là chuẩn mực để lập luận tính đúng đắn của thuật toán đồng thời [C-S07-018]. Có thể hình dung nó như một công tắc: mỗi bước chọn đúng một luồng và chạy trọn vẹn thao tác kế tiếp của luồng đó.

Chính vì thế nó quá đắt. Mỗi thao tác bộ nhớ phải hoàn tất và trở nên **khả kiến** với mọi luồng trước khi thao tác kế tiếp chạy; điều đó vô hiệu hóa store buffer, việc chồng lấn đọc ghi, và nhiều tối ưu của cả phần cứng lẫn trình biên dịch [C-S07-031]. Trên CPU hiện đại, một truy cập tới L3 đã tốn hàng chục tới hàng trăm chu kỳ, nên chờ mọi lần ghi lan ra toàn hệ thống sẽ biến máy đa nhân thành gần như đơn nhân.

So sánh sẽ rõ hơn: TSO (x86) chỉ nới thứ tự ghi-rồi-đọc nhờ store buffer, còn ARM/POWER nới nhiều hơn nữa vì không có tổng thứ tự ghi [C-S07-021]. Hàng rào bộ nhớ có thể tái lập tính nhất quán tuần tự tại một điểm, nhưng tốn hàng trăm chu kỳ và rất khó dùng đúng [C-S07-032]; với atomics, mức seq_cst buộc chỉ thị hàng rào đầy đủ trên phần cứng đa nhân, trong khi acquire/release thường miễn phí trên x86 nhưng cần lệnh đặc biệt trên ARM/Power [C-S07-033].

### Happens-before: từ thứ tự chương trình đến thứ tự giữa các luồng

Câu trả lời của các ngôn ngữ là thay tổng thứ tự bằng một quan hệ thứ tự từng phần. **Happens-before** là bao đóng bắc cầu của thứ tự chương trình trong từng luồng và quan hệ đồng bộ-với; một cạnh đồng bộ-với nối thao tác release với thao tác acquire đọc được giá trị do release đó ghi [C-S07-006]. Bộ khái niệm đi kèm gồm thứ tự đồng bộ, release/acquire, data race định nghĩa qua happens-before, và nhất quán tuần tự như trường hợp lý tưởng [C-S07-005].

Trong Java, các cạnh happens-before đến từ những điểm được chỉ định rõ: unlock monitor trước lock kế tiếp, ghi volatile trước đọc volatile kế tiếp, start thread trước thao tác đầu của thread mới, và mọi thao tác của thread trước khi join trả về [C-S07-007]. C++ diễn đạt cùng ý bằng sequenced-before trong một thread và inter-thread happens-before giữa các thread, với acquire/release tạo cạnh đồng bộ khi acquire đọc giá trị do release ghi [C-S07-023].

Khi đã có happens-before, quy tắc cho lần đọc trở nên chính xác: một lần đọc được phép quan sát một lần ghi nếu nó không xảy-ra-trước lần ghi đó và không có lần ghi trung gian nào vừa sau lần ghi vừa trước lần đọc [C-S07-008]. Hai truy cập xung đột vào cùng biến mà không được sắp thứ tự bởi happens-before là **tranh chấp dữ liệu** [C-S07-009].

Điểm dễ hiểu nhầm là happens-before không phải dòng thời gian thực thi: nó chỉ ràng buộc giá trị mà một lần đọc được phép trả về, còn JIT và CPU vẫn được tái sắp xếp miễn kết quả là một thực thi hợp lệ [C-S07-015]. Ví dụ trong JLS cho thấy hai luồng trao đổi đọc ghi có thể cho kết quả mà trực giác coi là bất khả thi, vì trình biên dịch được phép đổi thứ tự trong từng luồng khi ngữ nghĩa đơn luồng không đổi [C-S07-011].

### DRF-SC: món hời cho chương trình không có data race

Nếu mỗi chương trình đều phải lập luận về mọi mức tái sắp xếp thì lập trình đa luồng gần như bất khả. Thỏa hiệp được mọi ngôn ngữ hiện đại chấp nhận là DRF-SC: nếu chương trình không có data race, mọi thực thi của nó đều xuất hiện như thể nhất quán tuần tự [C-S07-014]. Nói cách khác, phần cứng và trình biên dịch được tự do tối ưu, miễn chương trình đúng theo nghĩa không tranh chấp.

Cái giá của món hời này là kỷ luật: bằng chứng không tranh chấp phải dựa trên mô hình tuần tự dễ hiểu, chứ không dựa trên việc thử trên máy thật. Và khi kỷ luật bị phá, hậu quả rất khó thấy: mẫu double-checked locking hay vòng lặp busy-wait có thể không bao giờ quan sát thấy dữ liệu mới, hoặc không bao giờ kết thúc, vì không có cạnh happens-before nào bảo đảm [C-S07-016]. Điều này cho thấy DRF-SC không chỉ là mô tả mà là một hợp đồng hai chiều.

So với việc đòi hỏi SC tuyệt đối, DRF-SC cho phép phần cứng yếu và trình biên dịch mạnh tay hơn nhiều, đổi lại lập trình viên phải tự bảo đảm không có race [C-S07-013]. Nếu đổi điều kiện: giả sử mọi chương trình đều có race, thì bảo đảm DRF-SC trở nên vô dụng và ta quay lại phải lập luận trong mô hình yếu đầy đủ.

### Các mô hình khác nhau ở đâu: coherence khác consistency

Một nhầm lẫn phổ biến là đồng nhất mô hình bộ nhớ với nhất quán cache. Coherence chỉ bảo đảm mọi luồng thấy cùng một thứ tự ghi cho từng địa chỉ; mô hình bộ nhớ còn quy định thứ tự quan sát được giữa các địa chỉ khác nhau [C-S07-004]. Một hệ thống có cache hoàn toàn coherent vẫn có thể cho kết quả đáng ngạc nhiên vì việc tái sắp xếp xảy ra trước cả khi truy cập tới cache.

Trên phổ đó, nhất quán tuần tự là mạnh nhất, TSO chỉ nới ghi-rồi-đọc, còn ARM/POWER cho phép các luồng khác nhau thấy thứ tự ghi khác nhau [C-S07-021]. Mô hình ngôn ngữ lập trình còn yếu hơn nữa ở điểm trình biên dịch được phép tái sắp xếp ngay cả các lần đọc cùng một địa chỉ [C-S07-022]. Hiểu đúng phân cấp này giúp chọn công cụ: barrier cho mức phần cứng, acquire/release hay seq_cst cho mức ngôn ngữ.

### Lịch sử: từ SC phần cứng đến mô hình ngôn ngữ

Nhất quán tuần tự ra đời cho phần cứng đa xử lý: Lamport đưa ra điều kiện đủ để một máy đa xử lý thực thi đúng các chương trình đa xử lý [C-S07-018]. Nhưng mô hình bộ nhớ Java đầu tiên (1996) vừa quá yếu vừa quá mạnh: volatile không đồng bộ hóa, còn coherence bắt buộc lại cản trở tối ưu biên dịch; JSR-133 sửa lại và được áp dụng từ Java 5.0 năm 2004 theo cách tiếp cận DRF-SC [C-S07-019].

C++11 (2011) đưa mô hình bộ nhớ vào chuẩn với các mức atomics seq_cst, acquire/release và relaxed; Go công bố phiên bản 2022 theo cách tiếp cận Boehm–Adve [C-S07-020]. Việc chuẩn hóa không kết thúc tranh luận: các định nghĩa vẫn tiếp tục được chỉnh sửa khi người ta tìm ra ví dụ mà mô hình cho phép nhưng phần cứng không làm, hoặc ngược lại.

### Vấn đề còn mở: out-of-thin-air và ngữ nghĩa cho relaxed atomics

Happens-before nhất quán là điều kiện cần nhưng chưa đủ. Xét hai luồng r1 = x; y = r1 và r2 = y; x = r2: nếu một lần đọc thấy 42, nó biện minh cho lần ghi 42 ở luồng kia, và lần ghi đó lại biện minh cho lần đọc ban đầu. Vòng lập luận khép kín này khiến giá trị out-of-thin-air có thể tự xác nhận; vì thế mô hình Java cần thêm các yêu cầu causality khi commit từng action [C-S07-017].

Các nỗ lực loại bỏ hiện tượng này chưa thành công: sau Java và C++11, C++14 bỏ các quy tắc hình thức và chỉ giữ lời khuyên, còn chuẩn hiện hành vẫn chỉ nói implementation should không tạo ra giá trị đó [C-S07-024]. Một tài liệu của ủy ban chuẩn C++ (P0668) còn ghi nhận các vấn đề khác: cách hiện thực trên Power/ARM không khớp mô hình, ngữ nghĩa seq_cst fence quá yếu, và memory_order_consume không dùng được [C-S07-025]. memory_order_consume cuối cùng bị khuyến cáo hạn chế rồi deprecate vì hầu hết implementation nâng nó thành acquire [C-S07-026].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các mức bảo đảm bộ nhớ theo mô hình, hệ quả cho lập trình và chi phí.

| Mô hình | Thứ tự được bảo đảm | Hệ quả cho lập trình | Chi phí thực tế |
|---|---|---|---|
| Nhất quán tuần tự (SC) | Tổng thứ tự tương thích thứ tự chương trình; mỗi lần đọc thấy lần ghi gần nhất [C-S07-030] | Lập luận bằng xen kẽ tuần tự; kết quả như r1 = 0, r2 = 0 bị cấm [C-S07-010] | Chờ mọi thao tác bộ nhớ hoàn tất; cấm store buffer [C-S07-031] |
| TSO (x86) | Nới thứ tự ghi-rồi-đọc, giữ tổng thứ tự ghi [C-S07-021] | Store buffering có thể cho cả hai lần đọc bằng 0 [C-S07-010] | Store buffer che độ trễ ghi [C-S07-010] |
| ARM/POWER | Chỉ coherence cho từng địa chỉ là bắt buộc [C-S07-021] | Nhiều kết quả bất khả thi dưới SC trở nên khả thi [C-S07-012] | Cần barrier tường minh rất tốn kém [C-S07-032] |
| Acquire/release | Coherence từng địa chỉ; cạnh happens-before khi acquire đọc giá trị release [C-S07-023] | Truyền dữ liệu qua một cặp release/acquire; không có tổng thứ tự giữa các địa chỉ [C-S07-023] | Thường miễn phí trên x86, cần lệnh trên ARM/Power [C-S07-033] |
| Seq_cst atomics | Thêm tổng thứ tự duy nhất cho mọi thao tác seq_cst [C-S07-023] | Các thao tác seq_cst được mọi luồng thấy cùng một thứ tự [C-S07-023] | Hàng rào đầy đủ trên mọi hệ đa nhân [C-S07-033] |
| DRF-SC (ngôn ngữ) | Chương trình không có data race chạy như SC [C-S07-014] | Code không race giữ được lập luận tuần tự; code có race mất bảo đảm [C-S07-014] | Cần chứng minh không có race [C-S07-016] |

Tiêu chí quyết định chọn mức nào là: bạn có cần lập luận đơn giản như SC trên toàn chương trình không, hay chỉ cần một cặp release/acquire đủ để truyền dữ liệu; và bạn có sẵn sàng trả giá cho seq_cst không. Với hầu hết code ứng dụng, DRF-SC ở mức ngôn ngữ là lựa chọn đúng; acquire/release dành cho khi đã hiểu rõ cặp đồng bộ; relaxed chỉ nên dùng khi không cần thứ tự, ví dụ đếm thống kê [C-S07-023].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là kiểm thử trên máy x86 mạnh che mất lỗi chỉ xuất hiện trên ARM/POWER yếu [C-S07-021]. Một rủi ro khác là dùng relaxed atomics mà không có mô hình chính xác để kiểm chứng giá trị out-of-thin-air [C-S07-024], hoặc dùng memory_order_consume tưởng là tối ưu nhưng thực tế nhận ngữ nghĩa acquire [C-S07-026]. Cuối cùng, các hàng rào seq_cst có thể là điểm nghẽn hiệu năng thật sự trên workload nhiều lõi [C-S07-033], còn thói quen suy nghĩ «happens-before nghĩa là đã xảy ra theo thứ tự» tiếp tục sinh ra bug khó tái hiện [C-S07-015].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết trước đây phải sửa. Thứ nhất, mô hình bộ nhớ không phải nhất quán cache: coherence là bảo đảm cho một địa chỉ, còn mô hình bộ nhớ mới là hợp đồng về thứ tự giữa các địa chỉ [C-S07-004]. Thứ hai, happens-before là quan hệ trừu tượng trên các thao tác, không phải dòng thời gian thực thi; một cạnh happens-before không buộc CPU chạy đúng thứ tự đó [C-S07-015]. Thứ ba, nhất quán tuần tự là mô hình lý tưởng để lập luận, không phải điều phần cứng phổ thông cung cấp [C-S07-021]. Câu hỏi vẫn mở: liệu có thể có một định nghĩa hình thức, dễ kiểm chứng cho relaxed atomics mà vừa đúng với phần cứng vừa đủ chặt để loại bỏ out-of-thin-air?
