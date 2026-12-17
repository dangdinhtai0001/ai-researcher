# S11 — Deadlock: định nghĩa bằng chu trình chờ

<!-- drp-meta: profile=report kind=deep_dive -->

Phần nền về mutex đã cho thấy khóa biến vùng tới hạn thành vùng loại trừ tương hỗ: một thread giữ, các thread khác chờ. Chính hành vi chờ đó mở ra một lớp lỗi mới: có những lúc các thread chờ lẫn nhau theo vòng tròn và không ai đi tiếp được. **Deadlock** (**khóa chết**) là trạng thái một nhóm tác nhân đồng thời bị chặn vì mỗi tác nhân chờ một hành động do tác nhân khác trong nhóm thực hiện, tạo thành chu trình phụ thuộc [C-S11-001]. Chương này định nghĩa deadlock bằng chu trình chờ, chỉ ra khi nào đồ thị cấp phát tài nguyên chứng minh được nó, và tách nó khỏi các dạng không tiến triển khác.

## Câu hỏi của nhánh

Khi nào một vòng chờ trong đồ thị cấp phát tài nguyên thực sự là deadlock, và khi nào đó chỉ là chậm, livelock hay starvation? Trả lời câu hỏi này đòi hỏi phân biệt ba thứ thường bị gộp: vòng chờ cấu trúc [C-S11-017], trạng thái thực thi của từng thread [C-S11-021], và khả năng tiến triển của cả hệ [C-S11-023].

## Phân tích chi tiết

### Chu trình chờ được vẽ từ đồ thị cấp phát tài nguyên như thế nào?

Đồ thị cấp phát tài nguyên là cách chuẩn để nhìn trạng thái chờ. Mỗi tiến trình là một nút, mỗi tài nguyên là một nút; cạnh yêu cầu đi từ tiến trình tới tài nguyên nó đang chờ, còn cạnh cấp phát đi từ một instance tài nguyên tới tiến trình đang giữ instance đó [C-S11-017]. Với tài nguyên chỉ có một instance, một chu trình trong đồ thị tương đương với deadlock; với nhiều instance, chu trình chỉ là điều kiện cần, vì một instance khác có thể được trả về và phá vỡ vòng chờ [C-S11-006]. Điều này cho thấy hình ảnh trực quan của vòng chờ chỉ có giá trị kết luận khi đi kèm giả thiết về số instance.

Khi chỉ cần biết ai chờ ai, người ta bỏ các nút tài nguyên và thu được **Wait-for graph** (**đồ thị chờ**): có cạnh từ Pi tới Pj nếu Pi đang chờ một tài nguyên do Pj giữ [C-S11-018]. Một hệ ở trạng thái deadlock nếu tồn tại chu trình tác nhân mà mỗi tác nhân giữ tài nguyên và chờ tác nhân kế tiếp giải phóng tài nguyên trước khi tự giải phóng [C-S11-002]. Đồ thị chờ nhỏ hơn đồ thị gốc, và với tài nguyên một instance thì deadlock tồn tại khi và chỉ khi nó có vòng [C-S11-018]. Vì thế trong hệ thật, câu hỏi thực dụng là ai duy trì được đồ thị chờ đủ tươi để tìm vòng.

Với nhiều instance, phát hiện chính xác không còn là tìm chu trình đơn thuần: phải tìm một đồ thị con trong đó mọi tài nguyên có bậc ra đúng bằng số instance và mọi tác nhân có ít nhất một cạnh ra [C-S11-019]. Kết luận này hiện dựa trên một nguồn T2 nên chưa xác minh. Khi không có thông tin đầy đủ về đồ thị, hệ thống chỉ còn heuristic: ví dụ khi mọi thread đều đang chờ tài nguyên, hệ vẫn có thể thoát nhờ timeout, signal hoặc tiến trình khác giải phóng tài nguyên [C-S11-020], nên đó là deadlock khả năng chứ chưa chắc chắn; điểm này cũng chưa xác minh vì mới có một nguồn T2.

Cơ sở dữ liệu là nơi đồ thị chờ được dùng hằng ngày. Hai transaction cập nhật cùng hai dòng theo thứ tự ngược nhau sẽ giữ khóa của nhau; PostgreSQL và InnoDB đều duy trì quan hệ chờ và rollback một transaction khi phát hiện vòng [C-S11-010]. InnoDB còn đặt giới hạn thực dụng: danh sách chờ quá 200 transaction hoặc vượt 1.000.000 khóa bị coi là deadlock để cắt chi phí duyệt [C-S11-012]. Điều này cho thấy phát hiện chu trình trong sản phẩm thật là bài toán chi phí, không chỉ là bài toán đúng sai.

### Vì sao bốn điều kiện Coffman là cần nhưng chưa đủ?

Một deadlock chỉ có thể xảy ra khi đồng thời hội đủ bốn điều kiện: loại trừ tương hỗ, giữ-và-chờ, không tước đoạt và chờ vòng tròn [C-S11-005]. Bộ điều kiện này thường được gọi là điều kiện Coffman, theo bài survey năm 1971 của Coffman, Elphick và Shoshani [C-S11-029]. Vì chúng là điều kiện cần, phá được bất kỳ điều kiện nào là đủ để loại bỏ khả năng deadlock.

Nhưng bốn điều kiện không đủ. Với tài nguyên nhiều instance, cả bốn có thể đúng mà hệ vẫn tiến triển, vì một instance tự do có thể được trả cho tác nhân đang chờ và phá vòng [C-S11-006]. Chỉ khi mỗi tài nguyên có đúng một instance thì chờ vòng tròn mới tương đương deadlock [C-S11-006]. Đây là lý do mọi kết luận kiểu thấy vòng là deadlock phải kèm giả thiết đơn instance.

Cơ chế hình thành thì rất cụ thể: A giữ khóa 1 rồi chờ khóa 2, B giữ khóa 2 rồi chờ khóa 1; hai cạnh chờ ngược chiều khép thành chu trình nên cả hai bị chặn vĩnh viễn [C-S11-007]. Vì deadlock là race condition phụ thuộc interleaving, cùng đoạn mã có thể chạy rất nhiều lần mà không gặp, nhưng một thời điểm xen kẽ thích hợp là đủ; đó là lý do nó khó tái hiện và khó debug [C-S11-004].

### Vì sao chờ đợi vô hạn không đủ để gọi là deadlock?

Chờ mãi chưa chắc là deadlock vì còn starvation. Starvation là tác nhân chờ dài hạn vì tài nguyên bị giành không công bằng, nhưng về nguyên tắc vẫn có khả năng được cấp sau này; deadlock thì không còn khả năng đó [C-S11-003]. Một dạng kẹt vĩnh viễn khác có nguyên nhân cấu trúc rõ ràng: với mutex fast, thread khóa lại mutex mình đang giữ sẽ tự treo vĩnh viễn, trong khi mutex error-checking trả EDEADLK và mutex recursive cho khóa lặp có đếm [C-S11-028]. Điều này cho thấy chờ vô hạn có thể đến từ chính API, và có thể biến thành lỗi tường minh nếu chọn đúng loại mutex.

Ba trạng thái phân biệt theo việc thread có thực thi hay không: **Livelock** (**khóa sống**) là thread vẫn đổi trạng thái và chạy nhưng không tiến triển hữu ích; deadlock là thread bị chặn và không thực thi; starvation là một số thread không nhận được tài nguyên trong khi phần còn lại của hệ vẫn tiến triển [C-S11-021]. Điểm mấu chốt là phải nhìn cả hệ: trong livelock, hệ có thể không tiến triển dù mọi thread đều đang chạy.

Chậm chỉ khác deadlock ở khả năng thoát: nếu chủ tài nguyên còn chạy và sẽ giải phóng thì việc chờ lâu chỉ là chậm; deadlock đòi một chu trình khép kín mà không thành viên nào có thể tiến [C-S11-023]. Livelock còn khó phát hiện hơn deadlock vì các thread trông như đang làm việc với hệ điều hành, và không có bộ điều kiện đủ kiểu Coffman cho livelock; chứng minh vắng livelock thường cần chứng minh bất biến về tiến triển [C-S11-022]. Kết luận cuối này dựa trên một nguồn T2 nên chưa xác minh.

### Vì sao phòng ngừa và phát hiện là hai cực của một đánh đổi?

Phòng ngừa và phát hiện không thay thế nhau hoàn toàn mà là hai cực của một đánh đổi. Phòng ngừa bằng cách phá một điều kiện loại bỏ khả năng deadlock nhưng hạn chế song song hoặc đòi thông tin trước; phát hiện rồi phục hồi cho phép dùng tài nguyên tự do hơn nhưng trả giá bằng chi phí kiểm tra và mất việc khi abort [C-S11-013]. Vì vậy tiêu chí chọn là tần suất deadlock, chi phí abort và mức song song chấp nhận được.

Cách phòng ngừa phổ biến là áp thứ tự tuyến tính lên tài nguyên: nếu mọi luồng xin theo cùng thứ tự và không xin tài nguyên bậc thấp khi đang giữ bậc cao thì chu trình không thể hình thành [C-S11-016]. Cái giá là không modular: code phải biết mọi khóa của hệ thống con, và đôi khi không thể biết trước sẽ cần khóa nào; khóa thô đơn giản hơn nhưng mất khả năng chạy song song [C-S11-015]. Nói cách khác, phá chờ vòng tròn dễ về lý thuyết nhưng đắt về thiết kế.

Phía phát hiện cũng có chi phí thật. ThreadMXBean.findDeadlockedThreads được thiết kế cho troubleshooting và có thể là thao tác đắt; InnoDB cho phép tắt deadlock detection trên hệ nhiều thread tranh chấp vì nó gây chậm [C-S11-014]. Lockdep chọn hướng khác: thay vì chờ deadlock xảy ra, nó ghi phụ thuộc thứ tự L1→L2 và báo lỗi khi phát hiện vòng phụ thuộc, nhờ chứng minh trên các chuỗi khóa đơn giản đã từng xuất hiện [C-S11-025]. Điều này cho thấy có thể phát hiện tiềm năng sớm hơn kịch bản thật, đổi chi phí runtime lấy khả năng tìm lỗi trước khi nó biểu hiện.

### Deadlock trong message passing khác deadlock khóa ở đâu?

Không cần khóa vẫn có deadlock. Trong message passing, client có thể làm đầy buffer của server rồi chờ gửi tiếp, trong khi server làm đầy buffer của client rồi chờ gửi kết quả; hai bên chờ nhau và không bên nào rút [C-S11-008]. Khác với khóa, tài nguyên ở đây là chỗ trống trong buffer chứ không phải quyền sở hữu một đối tượng, nên không có chủ thể nào để tước khóa. Kết luận này hiện dựa trên một nguồn T2 nên chưa xác minh.

Ở quy mô phân tán, wait-for graph bị chia cắt giữa các site. Phát hiện tập trung có thể báo phantom deadlock vì thứ tự thông điệp; thuật toán Chandy–Misra–Haas lan truyền probe dọc các cạnh chờ và kết luận có vòng khi probe quay về người khởi tạo [C-S11-027]. Kết luận này cũng chỉ có một nguồn T2 nên chưa xác minh. Dẫu vậy nó cho thấy khó khăn cốt lõi của phân tán: không ai thấy toàn bộ đồ thị cùng lúc.

Trong thực tế, deadlock thường ẩn sau nhiều lớp thư viện: thread bị chặn mà stack ứng dụng không chỉ rõ khóa nào đang giữ, nên thread dump kèm thông tin monitor và wait-for graph của cơ sở dữ liệu là công cụ chẩn đoán chính [C-S11-026]. Java cung cấp ThreadMXBean.findDeadlockedThreads() để tìm chu trình monitor hoặc ownable synchronizer [C-S11-009], còn InnoDB tự rollback transaction nhỏ hơn khi phát hiện deadlock [C-S11-011]. Điều này cho thấy từ định nghĩa lý thuyết đến vận hành, mọi hệ đều phải quyết định ai giữ đồ thị chờ và ai trả giá khi cắt vòng.

## Bảng so sánh hoặc ma trận

Bảng: Phân biệt deadlock, livelock, starvation và chậm theo trạng thái thực thi và khả năng tiến triển.

| Tiêu chí | Deadlock | Livelock | Starvation | Chậm |
|---|---|---|---|---|
| Trạng thái thread | Bị chặn, không thực thi [C-S11-021] | Vẫn chạy, đổi trạng thái [C-S11-021] | Một số thread chờ [C-S11-021] | Chờ, nhưng chủ tài nguyên còn chạy [C-S11-023] |
| Tiến triển hữu ích | Không [C-S11-021] | Không [C-S11-021] | Hệ vẫn tiến triển, thread bị đói thì không [C-S11-021] | Có, sau khi tài nguyên được trả [C-S11-023] |
| Dấu hiệu cấu trúc | Chu trình chờ [C-S11-001] | Phản ứng qua lại, không tiến triển [C-S11-021] | Khác deadlock: còn khả năng được cấp [C-S11-003] | Khác deadlock: không có chu trình khép kín [C-S11-023] |
| Khả năng thoát | Cần phá vòng, ví dụ abort hoặc thứ tự khóa [C-S11-016] | Có thể, nếu ngẫu nhiên gỡ được | Có thể, nếu lịch công bằng hơn [C-S11-003] | Có, khi chủ trả tài nguyên [C-S11-023] |

Tiêu chí quyết định là khả năng tiến triển: deadlock và livelock đều không tiến triển, nhưng deadlock bị chặn còn livelock đang chạy; starvation và chậm còn khả năng tiến triển, khác nhau ở chỗ starvation do bất công còn chậm do tài nguyên chưa được trả [C-S11-021] [C-S11-003] [C-S11-023].

## Điểm nghẽn & rủi ro

Rủi ro thứ nhất là chi phí phát hiện: findDeadlockedThreads có thể đắt và InnoDB phải cho tắt detection khi tải cao, nên một cơ chế phát hiện luôn chạy không phải là miễn phí [C-S11-014]. Rủi ro thứ hai là heuristic báo nhầm: khi mọi thread đều chờ tài nguyên, hệ vẫn có thể thoát nhờ timeout, signal hoặc tiến trình khác giải phóng tài nguyên [C-S11-020], và kết luận này chưa xác minh vì chỉ có một nguồn T2. Rủi ro thứ ba là giới hạn kỹ thuật: InnoDB coi danh sách chờ quá 200 transaction hoặc hơn 1.000.000 khóa là deadlock và rollback transaction đang kiểm tra [C-S11-012]. Cuối cùng, bằng chứng cho message passing và hệ phân tán trong chương này mỏng: mỗi kết luận chỉ dựa trên một nguồn T2 [C-S11-008] [C-S11-027], nên khả năng ngoại suy sang hệ cụ thể chưa được kiểm chứng.

## Điều chỉnh nhận thức

Hiểu biết ban đầu dễ tưởng chu trình chờ và deadlock là một. Nhánh này cho thấy chu trình chỉ tương đương deadlock khi tài nguyên một instance; với nhiều instance, nó chỉ là điều kiện cần [C-S11-006]. Cũng dễ tưởng chờ lâu là deadlock, trong khi chậm và starvation vẫn còn khả năng tiến triển [C-S11-023] [C-S11-003], và livelock thì đang chạy chứ không bị chặn [C-S11-021]. Câu hỏi còn mở: với hệ phân tán, làm sao phát hiện vòng mà không báo phantom khi wait-for graph bị chia cắt [C-S11-027] (chưa xác minh: mới có một nguồn T2); và liệu chứng minh vắng deadlock ở compile time có thoát khỏi phòng thí nghiệm không [C-S11-024].
