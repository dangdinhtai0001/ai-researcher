# S13 — Phá deadlock: prevention, avoidance, detection, recovery

<!-- drp-meta: profile=report kind=deep_dive -->

S12 đã chỉ ra rằng deadlock (khóa chết) chỉ xuất hiện khi bốn điều kiện Coffman cùng đúng: mutual exclusion, hold-and-wait, no preemption và circular wait. Nhưng biết điều kiện cần không tự động cho biết phải làm gì. Một hệ có thể cấm một điều kiện ngay từ thiết kế, kiểm tra từng yêu cầu tài nguyên trước khi cấp, để deadlock xảy ra rồi dọn dẹp, hoặc đơn giản là chấp nhận rủi ro [C-S13-001]. Bốn hướng đó không thay thế nhau hoàn toàn: chúng khác nhau ở chi phí thường trực, ở công việc bị mất khi phải phục hồi và ở loại hệ thống mà chúng phù hợp [C-S13-014][C-S13-025]. Chương này so sánh chúng trên ba tiêu chí ấy, rồi đối chiếu với cách kernel, database và ứng dụng đang làm trong thực tế.

## Câu hỏi của nhánh

Nếu deadlock chỉ xảy ra khi đủ bốn điều kiện Coffman, nên phá nó từ đầu bằng prevention, né tránh động bằng avoidance, để nó xảy ra rồi detection/recovery, hay bỏ qua? Và mỗi hướng trả giá bằng gì trong thiết kế lẫn vận hành?

## Phân tích chi tiết

### Prevention phá điều kiện nào và hạn chế gì?

Prevention là một trong bốn họ cách xử lý deadlock [C-S13-001] và là hướng trực tiếp nhất: thay vì chờ deadlock, thiết kế hệ sao cho ít nhất một trong bốn điều kiện Coffman không bao giờ đúng [C-S13-031]. Với mutual exclusion, thiết bị có thể được spool để chỉ daemon in giữ tài nguyên, còn file chỉ đọc thì chia sẻ được. Với hold-and-wait, tiến trình phải xin toàn bộ tài nguyên trước khi chạy, hoặc nhả hết những gì đang giữ trước khi xin thêm. Với no preemption, tài nguyên có thể bị tước khỏi tiến trình đang giữ. Với circular wait, mọi tài nguyên được đánh số và mọi tiến trình phải xin theo thứ tự tăng dần [C-S13-031]. Hướng cuối chính là lock ordering (thứ tự khóa) mà S14 sẽ khai triển: nếu mọi luồng acquire khóa theo cùng một thứ tự từng phần thì đồ thị chờ không thể có chu trình.

Giới hạn của prevention nằm ở chỗ mỗi cách phá đều đánh đổi một thứ khác [C-S13-032]. Mutual exclusion thường không phá được vì nhiều tài nguyên buộc phải độc quyền; hold-and-wait làm giảm utilization vì tài nguyên bị giữ lâu hơn cần thiết và có thể gây starvation; preemption không áp dụng cho printer hay tape drive vì trạng thái không dễ lưu và khôi phục; còn tổng thứ tự tài nguyên thì khó xác định và khó duy trì khi hệ thay đổi [C-S13-032]. Cái giá lớn nhất thường là mất tính modular: quy tắc thứ tự khóa buộc mọi đoạn code, kể cả callback và error path, phải biết về nhau, và người viết code không phải lúc nào cũng biết trước danh sách khóa sẽ cần [C-S13-015][C-S13-020]. Nói cách khác, prevention đổi tự do thiết kế lấy bảo đảm cấu trúc.

Lịch sử giải thích vì sao prevention vẫn là nền tảng. Dijkstra đã đặt vấn đề deadly embrace và trình bày Banker's algorithm trong ghi chú bài giảng Cooperating sequential processes, còn bốn điều kiện cần được Coffman và Havender hệ thống hóa [C-S13-021]. Nghĩa là cộng đồng có cả ngôn ngữ chung để mô tả deadlock lẫn một thuật toán avoidance từ rất sớm; các hệ thống sau đó chọn hướng nào là do chi phí, không do thiếu khái niệm. Điều này cho thấy prevention không phải giải pháp ngây thơ mà là mặc định lịch sử, bị thay thế dần ở nơi khác vì những lý do sẽ rõ ở các mục sau.

### Avoidance cần thông tin gì mà hệ thực tế thường không có?

Avoidance không cấm điều kiện nào; nó quan sát trạng thái hiện tại và chỉ cấp tài nguyên nếu trạng thái kết quả là an toàn [C-S13-002]. Đây là ý tưởng của Banker's algorithm mà Dijkstra đã trình bày [C-S13-021]: trước khi cấp, hệ giả định đã cấp rồi chạy kiểm tra an toàn; nếu kết quả không an toàn thì tiến trình phải chờ.

Điều kiện tiên quyết khiến avoidance khó dùng là phải biết trước nhu cầu tối đa của từng tiến trình [C-S13-016]. Trong hệ điều hành đa dụng, tiến trình thường chỉ biết nhu cầu khi chạy tới đâu hay tới đó; một server nhận request động càng không thể khai báo trước mọi tài nguyên sẽ khóa. Trạng thái an toàn nghĩa là tồn tại một chuỗi an toàn: một thứ tự hoàn thành các tiến trình sao cho mỗi tiến trình khi tới lượt đều có thể thỏa nhu cầu tối đa bằng tài nguyên còn lại cộng tài nguyên các tiến trình trước đã nhả. Ví dụ số học của hướng này là bài toán 12 tape drive kinh điển: P0 khai tối đa 10 và đang giữ 5, P1 khai 4 giữ 2, P2 khai 9 giữ 2, còn 3 ổ trống; hệ ở trạng thái an toàn vì tồn tại chuỗi P1, P0, P2 [C-S13-009]. Lưu ý rằng cả hai nhận định về ví dụ này và về nhu cầu thông tin trước đều chưa xác minh trong nghiên cứu hiện tại: chúng chỉ dựa trên một nguồn T2 và ngân sách truy xuất của section đã cạn [C-S13-009][C-S13-016]. Chúng hữu ích để hiểu cơ chế nhưng không nên được trích như kết luận đã xác nhận.

Vì thế, trong đa số hệ, hướng được chọn là để deadlock xảy ra rồi phát hiện, chấp nhận rủi ro, hoặc ngăn bằng thứ tự khóa; phần tiếp theo so sánh các lựa chọn đó [C-S13-025][C-S13-029].

### Detection/recovery đáng giá trong ngữ cảnh nào?

Detection đảo ngược triết lý: cứ cấp tài nguyên khi có thể, định kỳ hoặc khi có dấu hiệu thì dựng đồ thị chờ và tìm chu trình [C-S13-004]. Với tài nguyên một bản thể, chu trình trong wait-for graph (đồ thị chờ) tương đương deadlock; với nhiều bản thể, chu trình chỉ là điều kiện cần và phải chạy thuật toán kiểu Banker để xác định tập tiến trình bị chặn [C-S13-005]. Trong database, SQL Server lần theo chủ tài nguyên một cách đệ quy cho tới khi khép vòng, còn InnoDB mặc định bật detection và có thể chuyển sang timeout nếu tắt [C-S13-004][C-S13-008]. Chi phí được điều tiết theo tải: SQL Server chạy monitor mỗi 5 giây, giảm còn 100 mili giây khi deadlock dày lên rồi tăng lại khi hết [C-S13-007].

Khi tìm thấy deadlock, recovery phải chọn giữa hủy tiến trình hoặc tước tài nguyên [C-S13-006]. Hủy toàn bộ chu trình thì chắc chắn phá được nhưng mất nhiều công việc; hủy từng cái một thì ít phí hơn nhưng phải chạy lại detection sau mỗi lần. Tước tài nguyên tinh tế hơn: phải chọn victim, rollback nó về trạng thái an toàn và chống starvation cho kẻ bị tước mãi [C-S13-006]. Chính sách victim thực tế phản ánh mục tiêu đó: InnoDB ưu tiên transaction nhỏ theo số dòng đã sửa để giảm công rollback, còn SQL Server dùng deadlock priority trước rồi mới tới chi phí rollback, với ưu tiên có thể tăng cho tiến trình từng bị tước [C-S13-018]. Sau khi victim bị hủy, application phải retry; đây là lý do tài liệu PostgreSQL, MySQL và SQL Server đều nhấn mạnh transaction cần chạy lại được [C-S13-010][C-S13-014].

Detection/recovery đáng giá khi ba điều kiện cùng thỏa: deadlock tương đối hiếm, đơn vị công việc có thể rollback, và retry rẻ [C-S13-014]. Database thỏa cả ba vì transaction vốn là đơn vị nguyên tử có rollback, còn deadlock là chuyện thường của workload đồng thời nên detection được tích hợp sẵn [C-S13-030]. Ngược lại, chi phí detection có thể lớn: lockdep có độ phức tạp O(N²) và phải giảm giá bằng cách chỉ kiểm mỗi chuỗi khóa một lần, còn InnoDB có thể phải tắt detection khi nhiều thread cùng chờ [C-S13-027]. Và không phải mọi deadlock đều nằm trong row lock: worker thread, memory grant, tài nguyên song song, mutex MARS hay buffer message passing cũng tạo chu trình [C-S13-028][C-S13-011], nên công cụ chỉ nhìn khóa dữ liệu sẽ bỏ sót.

Ostrich là điểm cuối của phổ: bỏ qua deadlock vì xác suất thấp và chi phí phòng ngừa cao. NYU notes giải thích bằng ví dụ máy tính cá nhân deadlock một lần mỗi mười năm thì reboot còn rẻ hơn các hạn chế để ngăn nó [C-S13-022]. Windows và UNIX thực tế chọn cách này ở tầng hệ điều hành [C-S13-022], trong khi kernel vẫn dùng lock ordering và lockdep cho các đường khóa nội bộ [C-S13-025]. Vì vậy câu trả lời cho câu hỏi trung tâm không phải chọn một hướng cho toàn hệ: một hệ lớn thường chồng nhiều lớp, mỗi lớp chọn hướng rẻ nhất cho loại lỗi của mình [C-S13-029].

## Bảng so sánh hoặc ma trận

Bảng: So sánh bốn hướng xử lý deadlock theo thông tin cần có, chi phí thường trực, chi phí khi xảy ra và mức độ phù hợp.

| Hướng | Triết lý | Thông tin cần | Chi phí thường trực | Chi phí khi xảy ra | Phù hợp với |
|---|---|---|---|---|---|
| Prevention | Cấm một điều kiện Coffman | Cấu trúc tài nguyên, thứ tự khóa | Hạn chế thiết kế, có thể giảm utilization | Không có deadlock để phục hồi | Kernel, hệ nhúng, lock ordering |
| Avoidance | Chỉ cấp khi trạng thái an toàn | Nhu cầu tối đa từ trước | Mỗi lần cấp phải kiểm tra an toàn | Chờ thay vì deadlock | Hệ tài nguyên tĩnh, ít tương tác |
| Detection & recovery | Để xảy ra rồi dọn | Đồ thị chờ, chính sách victim | Detection định kỳ hoặc theo tải | Rollback một transaction | Database, transaction processing |
| Ostrich | Chấp nhận rủi ro | Không | Gần như không | Reboot hoặc restart ứng dụng | OS đa dụng, ứng dụng desktop |

Tiêu chí quyết định trong bảng không phải độ mạnh của từng hướng mà là khả năng chịu mất công việc: nơi đơn vị công việc rollback được và retry rẻ thì detection/recovery thắng; kernel chọn prevention, còn OS đa dụng chọn ignore khi hậu quả thấp [C-S13-014][C-S13-029]. Bảng cũng cho thấy Ostrich không phải là lười biếng thuần túy: nó là quyết định kinh tế hợp lý khi cả xác suất lẫn hậu quả đều thấp [C-S13-022].

## Điểm nghẽn & rủi ro

Rủi ro đầu tiên là chi phí detection ở quy mô lớn. Lockdep chỉ đưa ra bằng chứng đúng đắn nhờ kiểm tra mọi chuỗi khóa đã quan sát, và độ phức tạp O(N²) buộc nó phải cache theo hash [C-S13-027]; InnoDB thì có thể chậm đi khi nhiều thread cùng chờ nên phải cho phép tắt detection [C-S13-027]. Khi tắt, deadlock không mất mà biến thành lock wait timeout, và timeout quá lớn thì transaction treo lâu, quá nhỏ thì rollback oan [C-S13-019]. Một wait-for list quá lớn cũng bị coi là deadlock, nghĩa là phát hiện có thể báo nhầm để bảo vệ chính nó [C-S13-019]. Ở tầng ứng dụng, một rủi ro vận hành khác là transaction giữ khóa trong lúc chờ người dùng nhập liệu, biến độ trễ của con người thành thời gian khóa [C-S13-017].

Rủi ro thứ hai là phục hồi gây hại dài hạn: chọn victim không công bằng có thể khiến một transaction không bao giờ hoàn thành, tức là biến deadlock thành starvation [C-S13-018]. Rủi ro thứ ba là prevention mục ruỗng dần theo thời gian: một quy tắc thứ tự khóa đúng hôm nay có thể bị error path hoặc callback mới phá vỡ, và không ai biết trước mọi khóa cần giữ khi viết code [C-S13-020]. Cuối cùng, Ostrich chỉ hợp lý khi hậu quả thấp; nếu deadlock xảy ra trong hệ không thể reboot, hay trong kernel đang giữ tài nguyên phần cứng, thì tiết kiệm chi phí phòng ngừa trở thành canh bạc đắt [C-S13-022][C-S13-029].

Hai điểm cần xác minh thêm: ví dụ Banker 12 tape drive và kết luận avoidance hiếm dùng đều chưa xác minh vì chỉ dựa trên một nguồn T2 và ngân sách truy xuất của section đã cạn [C-S13-009][C-S13-016]. Chúng không nằm trong các kết luận chính của chương, nhưng nếu dùng để dạy Banker's algorithm thì nên đối chiếu thêm một nguồn độc lập. Một rủi ro khác đáng nêu là deadlock trong các tài nguyên không phải khóa chỉ được mô tả rời rạc bởi từng tài liệu sản phẩm [C-S13-028]; chưa có mô hình chung để đo lường chúng.

## Điều chỉnh nhận thức

Điều dễ hiểu sai nhất là đồng nhất deadlock với khóa lồng nhau. Chương này cho thấy chu trình có thể hình thành từ message buffer đầy, worker thread bị giữ, memory grant, tài nguyên song song hay mutex MARS [C-S13-011][C-S13-028]. Vì vậy câu hỏi không phải là khóa nào bị lồng mà là tài nguyên hữu hạn nào đang bị giữ trong khi chờ tài nguyên khác, và ai là chủ của nó. Điều thứ hai là detection không phải giải pháp nhẹ nhàng: nó chỉ đẩy chi phí từ thiết kế sang vận hành, dưới dạng rollback, retry và chi phí tìm kiếm [C-S13-014][C-S13-027]. Điều thứ ba là Ostrich không đồng nghĩa không quan tâm: nó là quyết định có ý thức rằng xác suất nhân hậu quả nhỏ hơn chi phí phòng ngừa [C-S13-022].

Câu hỏi còn mở là làm sao phát hiện chính xác với chi phí gần tuyến tính ở hệ nhiều thread và nhiều loại tài nguyên, và làm sao chọn victim vừa công bằng vừa rẻ; các tài liệu hiện tại mới mô tả các xấp xỉ đang dùng chứ chưa có lời giải chung [C-S13-027][C-S13-018]. Với người thiết kế hệ thống, kết luận thực dụng là chọn lớp: prevention cho vùng kernel, detection/recovery cho vùng transaction, Ostrich cho phần còn lại có hậu quả thấp [C-S13-029][C-S13-025].
