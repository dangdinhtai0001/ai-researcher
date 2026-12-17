# S43 — Hiệu năng: contention, false sharing và độ hạt của khóa

<!-- drp-meta: profile=report kind=deep_dive -->

Hai chương trước đã dựng nên bức tranh khái niệm: khóa loại trừ tương hỗ và atomic là những hợp đồng về thứ tự quan sát được, còn nhất quán cache là cơ chế phần cứng bảo đảm mọi lõi thấy cùng một thứ tự cho mỗi địa chỉ [C-S43-004] [C-S43-005]. Chương này chuyển từ tính đúng đắn sang chi phí: cùng một khóa có thể làm chương trình nhanh hoặc chậm gấp nhiều lần tùy mức chia sẻ và bố cục bộ nhớ [C-S43-002] [C-S43-010].

Câu hỏi trung tâm là vì sao thêm một khóa hoặc một phép atomic, vốn chỉ là vài chỉ thị, lại có thể biến một vòng lặp nhanh thành điểm nghẽn hàng chục lần. Câu trả lời ngắn: chi phí không nằm ở chỉ thị mà ở lưu lượng nhất quán giữa các lõi, ở việc tuần tự hóa vùng tới hạn, và ở những lần chuyển ngữ cảnh khi luồng phải chờ [C-S43-004] [C-S43-019]. Ba khái niệm dưới đây — tranh chấp, chia sẻ giả, độ hạt khóa — là ba cách khác nhau để nhìn cùng một hóa đơn đó.

## Câu hỏi của nhánh

Vì sao thêm khóa hoặc atomic có thể làm chương trình chậm đi hàng chục lần, và làm sao biết được phần chậm đến từ tranh chấp khóa, từ chia sẻ giả, hay từ việc chia khóa quá thô hoặc quá mịn?

Nhánh này đi ba bước: xác định tranh chấp biểu hiện ra sao trong số đo, giải thích cơ chế chia sẻ giả ở mức dòng cache, rồi so sánh khóa thô với khóa chia dải.

## Phân tích chi tiết

### Contention biểu hiện bằng metric nào?

Tranh chấp khóa là tình huống nhiều luồng cùng muốn vào một vùng tới hạn chỉ cho một người vào tại một thời điểm; luồng giữ khóa tiến, các luồng còn lại quay vòng hoặc ngủ chờ [C-S43-001]. Hệ quả là throughput không tăng theo số luồng mà bị chặn trên bởi nghịch đảo thời gian vùng tới hạn: nếu vùng tới hạn dài 100 ns thì trần là mười triệu thao tác mỗi giây, và luồng thứ mười bảy không thêm được gì [C-S43-001] [C-S43-022]. Đây là định luật Amdahl áp cho mutex: thêm nhân không dịch chuyển được trần đó [C-S43-001] [C-S43-010].

Ở mức công cụ, tranh chấp hiện ra thành một bộ số đo cụ thể chứ không phải một con số duy nhất [C-S43-022]. perf lock contention báo số lần lấy khóa bị chặn, tổng thời gian chờ, thời gian chờ trung bình, lớn nhất và nhỏ nhất theo từng khóa, có thể lọc theo loại khóa hoặc theo luồng [C-S43-022]. perf stat bổ sung các bộ đếm gián tiếp: số lần chuyển ngữ cảnh, số lần di trú CPU, thời gian tác vụ và mức sử dụng CPU, cùng các bộ đếm cache L1 và LLC khi bật chế độ chi tiết [C-S43-022] [C-S43-024]. Ở tầng ứng dụng, thước đo tổng quát là tỉ lệ thời gian chờ khóa trên tổng thời gian chạy [C-S43-022].

Một ví dụ định lượng cho thấy các con số này khớp nhau: với x264 chạy tám luồng, thời gian thực là 17,4 giây nhưng tổng thời gian CPU là 88 giây và tổng thời gian chờ là 90,6 giây, tức hiệu suất CPU hiệu dụng chỉ khoảng 63%; khoảng 85% số lần chuyển ngữ cảnh đến từ chờ condition variable [C-S43-023]. Con số này chưa xác minh vì chỉ có một nguồn T3 công bố, nhưng cách đọc thì nhất quán: thời gian chờ lớn hơn thời gian hữu ích là dấu hiệu điển hình của tranh chấp chứ không phải thiếu CPU.

Trên phần cứng, thước đo gốc là số giao dịch bus cần thiết cho mỗi lần lấy khóa. Với test-and-set, n luồng lấy khóa lần lượt tạo ra n + (n-1) + … giao dịch, tức O(n²); đó là lý do một khóa đơn giản có thể tệ đi nhanh hơn số luồng [C-S43-016]. Vì vậy số lần acquire không nói lên tranh chấp: một khóa được acquire triệu lần nhưng không ai phải chờ thì không đáng tối ưu, còn một khóa ít acquire nhưng mỗi lần chờ vài mili giây mới là điểm nghẽn [C-S43-022].

### False sharing xảy ra khi hai biến chung cache line ra sao?

Chia sẻ giả là suy giảm hiệu năng khi các luồng ghi vào những biến độc lập về mặt logic nhưng nằm chung một dòng cache [C-S43-002]. Cơ chế nằm ở giao thức nhất quán: với MESI, mỗi dòng ở một trong bốn trạng thái Modified, Exclusive, Shared, Invalid, và một lần ghi chỉ được phép khi lõi đã có dòng ở trạng thái độc quyền [C-S43-004]. Nếu hai lõi đang giữ bản sao Shared của cùng dòng mà một lõi muốn ghi, nó phát yêu cầu quyền sở hữu, các bản sao ở lõi kia bị vô hiệu hóa, và lõi ghi phải kéo cả dòng về [C-S43-004]. Điều then chốt là đơn vị nhất quán là dòng, thường 64 byte trên x86-64, chứ không phải biến [C-S43-005]: một biến 8 byte bị ghi sẽ kéo theo 56 byte hàng xóm bị vô hiệu hóa.

Hai điều kiện khiến chia sẻ giả có hại là dữ liệu được nhiều CPU cùng truy cập và trong các truy cập đồng thời có ít nhất một thao tác ghi, tức cặp ghi-ghi hoặc ghi-đọc [C-S43-006]. Nếu mọi truy cập chỉ đọc, dòng nằm Shared ở mọi lõi và không có lưu lượng nhất quán; nếu mỗi biến chỉ một luồng dùng, cùng dòng cũng không sao. Mẫu hay gặp nhất là đặt khóa chung dòng với dữ liệu nó bảo vệ: chủ khóa ghi dữ liệu trong khi các luồng khác quay vòng đọc khóa, nên dòng bị giành qua lại dù khóa và dữ liệu chẳng liên quan đến nhau về mặt truy cập [C-S43-012]. Các mẫu khác là gộp nhiều biến toàn cục nhỏ vào một dòng và quên padding giữa các ô đếm hay các khóa của cấu trúc chia dải [C-S43-012].

Bằng chứng đo được khá thống nhất về độ lớn. Trên bốn CPU P4, khi hai, ba và bốn luồng cùng tăng biến trên một dòng thay vì mỗi luồng một dòng, thời gian tăng thêm lần lượt 390%, 734% và 1.147% [C-S43-007]. Ví dụ C của Arm với struct chứa khóa và các trường chỉ đọc chung dòng cho 6,962 giây, còn bản chèn padding cho 5,537 giây, đổi lại struct chiếm nhiều dòng hơn và lãng phí khoảng một phần tư không gian cache [C-S43-008]. Ở Java, một LongAdder sao chép mã nguồn nhưng thiếu padding đạt 112,9 triệu ops/s so với 524,0 triệu ops/s của bản JDK, với 1,036 tỷ so với 120 triệu lần trượt cache L1; bật cờ cho phép @Contended thì hai bản gần bằng nhau [C-S43-009]. Ba con số này đều chưa xác minh vì mỗi nguồn chỉ công bố trên một nền tảng, nhưng cùng chỉ một hướng: khác biệt là bậc độ lớn chứ không phải vài phần trăm.

Cách giảm cũng có giá của nó. Tách biến nóng ra dòng riêng loại bỏ chia sẻ giả nhưng tiêu tốn bộ nhớ, dòng cache và mục TLB, nên kernel khuyến nghị cân nhắc giữa lợi ích hiệu năng với độ phức tạp và dung lượng [C-S43-011]. Nguy hiểm hơn là sửa một điểm có thể chỉ làm hotspot chuyển sang chỗ khác, hoặc tái bố cục dữ liệu lại tạo chia sẻ giả mới, nên mỗi thay đổi phải được đo lại [C-S43-013]. Về phát hiện, bộ đếm trượt L1 và LLC chỉ là dấu hiệu; perf c2c kết hợp pahole mới quy được trách nhiệm cho một dòng và một thành viên struct cụ thể [C-S43-024]. Việc phát hiện vẫn là vấn đề mở vì kích thước dòng cache khác nhau giữa các kiến trúc, hiệu ứng NUMA làm chi phí phụ thuộc vị trí, và cơ chế ngẫu nhiên hóa bố cục dữ liệu của kernel khiến kết quả khó ngoại suy [C-S43-018].

### Khi nào tách khóa theo dải tốt hơn một khóa lớn?

Khóa thô đơn giản nhưng chặn throughput ở mức một vùng tới hạn tại một thời điểm; chia khóa theo dải nâng trần lên khoảng n lần nhưng thêm bộ nhớ, nguy cơ deadlock khi thao tác cần nhiều dải, và có thể tạo chia sẻ giả giữa các khóa nằm sát nhau [C-S43-010]. Độ hạt khóa chính là lượng dữ liệu một khóa bảo vệ, và lựa chọn độ hạt là lựa chọn giữa trần thông lượng với chi phí quản lý [C-S43-003]. Tách khóa theo dải thắng khi các thao tác thường chỉ chạm một dải, khi khóa gốc thực sự bị tranh chấp, và khi số dải không vượt quá nhu cầu song song thực tế; nó không thắng khi khóa gốc hầu như không bị chờ, vì khi đó thêm khóa chỉ thêm bộ nhớ và rủi ro [C-S43-010].

Một biến thể của chia dải là bỏ hẳn việc chia sẻ thay vì chia nhỏ nó: LongAdder giữ một mảng ô có padding, mỗi luồng cập nhật ô theo hash riêng, nên throughput dưới tranh chấp cao hơn AtomicLong đáng kể, đổi lại tốn bộ nhớ và sum() không phải snapshot nguyên tử [C-S43-021]. 

Song song với độ hạt, bản thân thuật toán khóa quyết định chi phí mỗi lần acquire. Test-and-set gây O(n²) giao dịch bus; ticket lock công bằng nhưng mọi người chờ đọc chung một biến now_serving nên mỗi lần release vẫn vô hiệu hóa dòng ở mọi CPU chờ; MCS đạt O(1) tham chiếu từ xa mỗi lần acquire nhờ mỗi người chờ quay vòng trên qnode cục bộ của mình; khóa mảng cũng O(n) nhưng tốn O(pn) bộ nhớ [C-S43-016] [C-S43-015]. Đây là lý do lịch sử khóa quay vòng đi từ test-and-set gây bão bus đến khóa hàng đợi Anderson (1990) và MCS (1991), rồi Linux dùng MCS cho optimistic spinning và qspinlock từ nhân 3.15 [C-S43-014].

Trong thực tế, mutex của Linux là khóa lai chứ không phải một thuật toán thuần: đường nhanh dùng cmpxchg, đường giữa quay vòng lạc quan có hàng đợi MCS khi chủ khóa đang chạy, đường chậm mới ngủ trong wait queue; quay vòng có lợi khi vùng tới hạn ngắn và số luồng xấp xỉ số CPU, còn khi vùng tới hạn dài thì ngủ rẻ hơn đốt CPU [C-S43-017]. Điều này giải thích vì sao cùng một mutex có thể nhanh ở tải thấp và chậm ở tải cao: nó chuyển giữa ba chế độ theo mức tranh chấp.

Câu hỏi trung tâm — vì sao thêm khóa hoặc atomic chậm đi hàng chục lần — có câu trả lời cộng gộp từ ba nguồn trên. Mỗi cập nhật trên cùng dòng cache buộc chuyển quyền sở hữu dòng giữa các lõi; vòng CAS thất bại phải lặp lại toàn bộ đọc-sửa-ghi; và luồng chờ bị chặn hoặc đánh thức tốn chuyển ngữ cảnh, nên chi phí tăng theo mức tranh chấp chứ không theo công việc hữu ích [C-S43-019]. Trên x86, atomic add giữ load và store trong một thao tác nên tốn tối đa một yêu cầu quyền sở hữu mỗi vòng, còn CAS tách hai thao tác bộ nhớ và có thể thất bại lặp lại: với bốn luồng, một triệu increment mất 0,21-0,23 giây bằng add nhưng 0,73 giây bằng CAS [C-S43-020]. Con số so sánh add và CAS này chưa xác minh vì chỉ một nguồn T2 công bố, nhưng cơ chế thì được xác nhận độc lập bởi mô tả MESI và hành vi RFO [C-S43-004] [C-S43-019].

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách xử lý cùng một dữ liệu chia sẻ, so theo tranh chấp, bộ nhớ và điều kiện nên chọn.

| Tiêu chí | Một khóa thô | Chia dải nhiều khóa | Atomic một điểm (CAS) | Bộ đếm chia dải (LongAdder) |
|---|---|---|---|---|
| Tranh chấp | Cao: một vùng tới hạn tại một thời điểm [C-S43-001] | Giảm theo số dải nếu khóa phân bố đều [C-S43-010] | Cao: mọi luồng tranh một dòng [C-S43-019] | Thấp: mỗi luồng một ô [C-S43-021] |
| Bộ nhớ | Thấp nhất | Tăng theo số khóa, cần padding [C-S43-010] | Thấp | Cao nhất: mảng ô có đệm [C-S43-021] |
| Điểm mạnh | Đơn giản, dễ đúng | Trần thông lượng cao hơn n lần [C-S43-010] | Không chặn, hợp cập nhật nhỏ | Throughput cao khi ghi nhiều [C-S43-021] |
| Điểm yếu | Tuần tự hóa toàn bộ | Deadlock đa dải, dải nóng, chia sẻ giả giữa khóa [C-S43-010] | Vòng lặp thất bại, dòng bị dội [C-S43-019] | sum() không nguyên tử, tốn bộ nhớ [C-S43-021] |
| Dấu hiệu đo | wait_total cao, CPU thấp [C-S43-022] | Mỗi khóa ít chờ nhưng tổng vẫn cao [C-S43-022] | cache miss L1/LLC cao [C-S43-024] | Ít cache miss, ops/s cao [C-S43-021] |

Tiêu chí quyết định là mức tranh chấp thật đo được, không phải số khóa: nếu luồng hiếm khi phải chờ, khóa thô là lựa chọn đúng; nếu tranh chấp đến từ một khóa nóng duy nhất, chia dải không giúp vì mọi thao tác trên khóa đó vẫn rơi vào một dải [C-S43-010] [C-S43-022].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất khi tối ưu theo chương này là đo sai rồi kết luận sai: bộ đếm trượt cache và số lần chuyển ngữ cảnh chịu ảnh hưởng của workload khác và có thể nhiễu, microbenchmark lại thường phóng đại mức tranh chấp so với ứng dụng thật [C-S43-022] [C-S43-024]. Rủi ro thứ hai là tối ưu cục bộ: thêm padding hoặc chia khóa có thể làm hotspot chuyển sang chỗ khác hoặc tạo chia sẻ giả mới, nên mỗi thay đổi cần được đo lại trên máy đích [C-S43-013]. Rủi ro thứ ba là ngoại suy: kích thước dòng cache, kiến trúc NUMA và số nhân khác nhau khiến kết quả từ một máy không chuyển thẳng sang máy khác, và việc phát hiện chia sẻ giả vẫn phụ thuộc công cụ [C-S43-018]. Cuối cùng, chia khóa quá mịn không chỉ tốn bộ nhớ mà còn đưa vào deadlock đa dải và chia sẻ giả giữa các khóa liền kề [C-S43-010].

## Điều chỉnh nhận thức

Điều phải sửa sau nhánh này là trực giác cho rằng thêm khóa chỉ là thêm an toàn với một chút chi phí. Chi phí thật không tỉ lệ với số khóa mà với mức chia sẻ của dòng cache và mức tuần tự hóa vùng tới hạn: một khóa thô không bị tranh chấp có thể rẻ hơn nhiều khóa mịn nằm sát nhau và cùng bị dội dòng [C-S43-002] [C-S43-010]. Tương tự, một biến atomic hay một bộ đếm nhìn có vẻ độc lập vẫn có thể chia sẻ dòng cache với hàng xóm, nên độc lập về logic không bảo đảm độc lập về phần cứng [C-S43-002] [C-S43-012]. Câu hỏi còn mở là làm sao dựng được công cụ phát hiện và mô hình chi phí đủ tốt để dự đoán trước khi đo, thay vì phải thử-sai trên từng máy [C-S43-018].
