# S16 — Deadlock, livelock, starvation

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S15 đã khép lại câu hỏi chọn primitive đồng bộ nào cho bài toán nào; câu hỏi còn lại là điều gì xảy ra khi primitive đúng nhưng cách dùng sai thứ tự hoặc sai ngữ cảnh. Ba hiện tượng không tiến triển hay gặp nhất là **Deadlock**, livelock và **Starvation**, và chúng đáng được tách riêng vì cách quan sát, cách chứng minh và cách chữa khác nhau. Nhánh này phân tích dấu hiệu phân biệt chúng, các họ chiến lược xử lý, và cách Linux cùng các cơ sở dữ liệu thật đối xử với từng loại.

## Câu hỏi của nhánh

Khi một hệ không tiến triển, trạng thái tác nhân quan sát được và loại bằng chứng nào phân biệt deadlock với livelock và starvation, và mỗi loại nên được chẩn đoán bằng công cụ gì?

## Phân tích chi tiết

### Ba dạng không tiến triển khác nhau ở trạng thái tác nhân chứ không ở triệu chứng bề ngoài

Deadlock là trạng thái mà một chu trình tác nhân chờ nhau: mỗi bên đang giữ tài nguyên bên khác cần và không ai nhả trước khi được cấp, nên toàn hệ mất tiến triển [C-S16-001]. Livelock cũng mất tiến triển nhưng theo kiểu khác: các tác nhân vẫn chạy và liên tục đổi trạng thái để nhường nhau, ví dụ thử khoá, thất bại, nhả rồi thử lại, nhưng không tạo ra kết quả nào [C-S16-002]. Starvation là dạng thứ ba: một luồng không nhận được quyền truy cập đều đặn tài nguyên chia sẻ nên không tiến triển, thường vì luồng khác tham lam giữ tài nguyên quá lâu; đây là vấn đề công bằng của bộ lập lịch [C-S16-003].

Ba định nghĩa này cho thấy triệu chứng bề ngoài giống nhau, còn khác biệt nằm ở trạng thái tác nhân. Deadlock để lại các tác nhân bị chặn, hệ điều hành thấy chúng đang chờ tài nguyên; livelock để lại các tác nhân vẫn chạy và đổi trạng thái nên từ bên ngoài rất khó thấy, chúng trông như đang làm việc dù không tiến triển [C-S16-004]. Điều này cho thấy một hệ treo không có nghĩa là mọi tác nhân đều dừng, và việc đầu tiên khi chẩn đoán là hỏi tác nhân đang chờ hay đang chạy chứ không hỏi hệ có phản hồi hay không.

Tuy vậy, dấu hiệu đó chỉ là gợi ý. Kết luận mọi thread đều đang chờ tài nguyên không chứng minh deadlock, vì có thể có timeout, signal được hẹn giờ, hoặc tài nguyên sẽ được tiến trình khác nhả ra [C-S16-006]. Câu hỏi tiếp theo là: nếu trạng thái chờ không đủ kết luận, lý thuyết dựa vào gì để mô tả deadlock?

### Bốn điều kiện Coffman neo bài toán, và mỗi điều kiện bị phá mở ra một chiến lược

Năm 1971 Coffman, Elphick và Shoshani hệ thống hoá các điều kiện deadlock trong bối cảnh hệ multiprogramming, và tài liệu hiện đại vẫn dẫn lại [C-S16-022]. Vì các điều kiện đó là khung, chiến lược phòng ngừa được định nghĩa bằng việc phá một trong bốn điều kiện [C-S16-013]. Ví dụ kinh điển gắn với Dijkstra: đánh số tài nguyên theo thứ tự bộ phận (EWD310, 1971) để phá circular wait [C-S16-023], và bài toán dining philosophers cùng các lời giải arbitrator, thứ tự bộ phận hay bớt một ghế là cùng một họ ý tưởng [C-S16-012].

Điều này cho thấy mỗi điều kiện bị phá là một họ giải pháp chứ không phải một thuật toán, nên câu hỏi thực tế không phải phá điều kiện nào mà là phá ở đâu rẻ nhất. Nếu không phá được điều kiện nào, hệ buộc phải chọn giữa dự đoán trước và phát hiện sau.

### Avoidance phải dự đoán tương lai, còn detection chỉ cần đọc đồ thị hiện tại

Banker's algorithm là tiếp cận avoidance động kinh điển, nhưng nó đòi khai báo trước nhu cầu tối đa, giả định thread hoàn thành kịp thời và khó dùng khi số thread lẫn tài nguyên thay đổi; theo UVA, không có hệ thống hiện đại nào được biết là dùng nó, thực tế phổ biến là static ordering hoặc detect-kill-restart [C-S16-014]. Nói cách khác, avoidance chỉ hấp dẫn khi nhu cầu biết trước và ổn định, điều hiếm trong hệ đa nhiệm tổng quát.

Detection thì chỉ cần đọc trạng thái hiện tại: resource allocation graph với tài nguyên đơn instance có chu trình tương đương deadlock và duyệt DFS tốn O(V+E), còn với đa instance chu trình chỉ là điều kiện cần [C-S16-007]. Đó là lý do heuristic mọi thread đều chờ chỉ là gợi ý [C-S16-006]: nó bỏ qua việc tài nguyên có thể được nhả từ ngoài chu trình.

Bức tranh chiến lược vì thế có bốn họ: phòng ngừa, tránh, phát hiện rồi phục hồi, và bỏ qua (ostrich), mỗi họ đánh đổi giữa chi phí, độ phức tạp và mức đảm bảo [C-S16-013]. Điều này cho thấy lựa chọn không phải giữa đúng và sai mà giữa các mức đảm bảo khác nhau; và cả bốn họ đều giả định tác nhân bị chặn khi chờ, nên chúng không nói gì về livelock.

### Livelock và starvation không để lại trạng thái chờ nên phải được chứng minh bằng bất biến

Livelock khó phát hiện hơn deadlock vì không có trạng thái chờ rõ ràng cho hệ điều hành và không có bộ điều kiện đủ để kết luận; chứng minh vắng livelock phải dựa vào invariant hoặc bounded wait cho từng hệ cụ thể [C-S16-020]. Khoảng trống này còn rộng hơn với livelock so với deadlock: deadlock có resource allocation graph còn livelock không có điều kiện đủ nào [C-S16-030].

Dining philosophers minh họa đúng sự chuyển hoá đó: nếu mọi triết gia lấy nĩa trái rồi chờ nĩa phải thì deadlock toàn bộ; nếu dùng trylock, nhả khi thất bại và thử lại đồng bộ thì bài toán chuyển thành livelock [C-S16-012]. Điều này cho thấy cùng một bài toán, chỉ đổi cách nhường đã đổi cả loại lỗi lẫn công cụ cần để chứng minh; nếu đổi tiếp sang arbitrator hoặc thứ tự bộ phận thì circular wait bị phá [C-S16-012] [C-S16-023].

Starvation khác hai dạng trên ở chỗ không cần chu trình: một luồng đơn lẻ có thể không bao giờ được cấp tài nguyên vì các luồng khác liên tục giữ nó [C-S16-003]. Vì vậy câu hỏi chẩn đoán cho starvation là câu hỏi về chính sách cấp phát có công bằng không, chứ không phải câu hỏi về đồ thị chờ.

### Trên Linux, lockdep chứng minh trước khi deadlock xảy ra còn watchdog đo sau khi hệ đã treo

Trên Linux, công cụ debug-time mạnh nhất là lockdep: nó phát hiện deadlock tiềm ẩn từ đồ thị phụ thuộc thứ tự khoá, kể cả kịch bản chưa từng xảy ra thật [C-S16-005]. Cơ chế cốt lõi là lock-order inversion, A giữ L1 chờ L2 trong khi B giữ L2 chờ L1, và lockdep tìm vòng L1→L2 trong đồ thị phụ thuộc, kể cả vòng phức tạp chưa từng xảy ra [C-S16-018].

Khi hệ đã treo thì công cụ khác xuất hiện: SysRq w dump các task ở trạng thái uninterruptible, còn hung task detector cảnh báo khi task D-state không được lập lịch quá hung_task_timeout_secs [C-S16-005]. Hai dạng treo khác cần phân biệt là softlockup, kernel quay quá 20 giây không cho task khác chạy, và hardlockup, CPU không nhận interrupt trong vài giây; cả hai điều chỉnh bởi watchdog_thresh mặc định 10 giây [C-S16-008]. Điều này cho thấy hệ treo có nhiều tầng: deadlock của lock, lockup của CPU, và watchdog là lưới an toàn cuối cùng.

Nhưng lockdep là công cụ debug-time, nó không tự phục hồi; ở mức POSIX, mutex NORMAL có thể treo còn chỉ mutex ERRORCHECK mới trả EDEADLK [C-S16-025]. Cùng chuyện đó xảy ra với lỗi tái khoá: với PTHREAD_MUTEX_NORMAL, owner lock lại chính mutex đó thì treo, còn PTHREAD_MUTEX_ERRORCHECK trả EDEADLK, và kernel cũng coi đệ quy trên cùng lock-class là nguy cơ deadlock [C-S16-017]. Nói cách khác, công cụ phát hiện tốt nhất vẫn là công cụ chủ động kiểm tra, không phải chờ hệ treo.

Lịch sử cho thấy công cụ runtime ra đời muộn hơn lý thuyết: FreeBSD witness xuất hiện ở BSD/OS 5.0 rồi vào FreeBSD 5.0, còn Linux lockdep do Ingo Molnar khởi xướng với bổ sung của Arjan van de Ven [C-S16-024]. FreeBSD witness(4) cũng theo dõi thứ tự khoá, báo vi phạm chi tiết và có thể panic hoặc vào ddb với show locks/show witness, tức cùng triết lý validate lúc debug thay vì tự phá deadlock [C-S16-026].

### Hệ thật chọn phục hồi hay ghi nhận tùy cái giá của việc dừng lại

Với cơ sở dữ liệu, deadlock là lỗi giao dịch có thể phục hồi chứ không phải thảm hoạ: InnoDB mặc định bật detection và rollback một transaction victim, PostgreSQL cũng tự phát hiện và abort một transaction, và ứng dụng được kỳ vọng retry [C-S16-009]. Ví dụ cụ thể trong PostgreSQL: transaction 1 UPDATE tài khoản 11111 rồi 22222, transaction 2 UPDATE 22222 rồi 11111, mỗi bên giữ một row lock và chờ bên kia; PostgreSQL abort một bên nhưng không đảm bảo trước bên nào [C-S16-010]. So với kernel, database chọn chính sách khác: PostgreSQL abort khi phát hiện, InnoDB rollback victim nhưng có thể tắt detection để dựa vào innodb_lock_wait_timeout, và cả hai khuyến nghị thứ tự khoá nhất quán cùng retry [C-S16-028].

Hệ điều hành thì không thể abort tiến trình của người khác một cách tuỳ tiện, nên nó chọn ghi nhận thay vì phục hồi. Windows để mutex thành abandoned khi thread sở hữu kết thúc mà không release, thread chờ nhận WAIT_ABANDONED và không có đảm bảo FIFO [C-S16-027]. POSIX robust mutex trả EOWNERDEAD cho owner mới, buộc khôi phục rồi gọi pthread_mutex_consistent, nếu không sẽ thành ENOTRECOVERABLE [C-S16-015]; bỏ qua giá trị trả về đó là nguy hiểm vì dữ liệu được bảo vệ có thể không nhất quán [C-S16-019]. Ngay cả fcntl(2) cũng chỉ cung cấp advisory record locking: kernel cho cơ chế khoá nhưng hiệu lực phụ thuộc các bên tự nguyện tuân thủ, nên thứ tự khoá và tránh deadlock vẫn là trách nhiệm ứng dụng [C-S16-016].

Không phải mọi không-tiến-triển đều do chu trình tài nguyên. Mars Pathfinder năm 1997 là case kinh điển: task ưu tiên cao bc_dist bị chặn bởi task ưu tiên thấp ASI/MET đang giữ semaphore của select(), trong khi các task ưu tiên trung bình chiếm CPU, và watchdog reset tàu; sửa bằng bật priority inheritance sau khi tái hiện dưới 18 giờ ở lab [C-S16-011]. Đây chính là **Priority inversion**, cái bẫy mà thiếu priority inheritance có thể làm trễ deadline và bị watchdog reset [C-S16-021]. Điều này cho thấy chẩn đoán không tiến triển phải phân biệt ba nguồn: chu trình khoá, đảo ngược ưu tiên, và thiên lệch cấp phát.

### Vì sao chứng minh không có deadlock vẫn là bài toán mở?

Chứng minh vắng deadlock vẫn mở. Survey 2024 cho thấy công cụ tĩnh và động vẫn có false positives lẫn false negatives, scalability dao động, nên cải thiện accuracy, overhead và applicability vẫn là vấn đề mở; tài liệu đại học cũng ghi nhận chưa có toolchain production nào chứng minh absence tại compile time [C-S16-029]. Với livelock, lý thuyết còn yếu hơn vì không có điều kiện đủ và phải chứng minh bằng invariant hoặc bounded wait cho từng hệ [C-S16-030].

Ngay cả lockdep, công cụ được xem là chứng minh 100 phần trăm, cũng dựa trên giả định: validator đúng, chain hash 64-bit duy nhất, lock recursion không quá 20, NMI/SMM paths đúng, cùng giới hạn MAX_LOCKDEP_KEYS mặc định 8191 [C-S16-031]. Điều này cho thấy mọi kết luận không có deadlock chỉ đúng trong mô hình giả định của công cụ, và đó là lý do heuristic quan sát vẫn có chỗ đứng song song với chứng minh hình thức.

## Cơ chế chi tiết

Deadlock được định nghĩa bằng chu trình chờ tài nguyên [C-S16-001], và bốn điều kiện Coffman hệ thống hoá từ 1971 vẫn là khung tham chiếu [C-S16-022]. Chiến lược phòng ngừa hoạt động bằng cách phá một trong bốn điều kiện đó [C-S16-013], nên mỗi điều kiện tương ứng một họ giải pháp chứ không phải một giải pháp chung.

Deadlock detection khác avoidance ở chỗ avoidance phải dự đoán nhu cầu tương lai còn detection đọc trạng thái hiện tại. Banker's algorithm là ví dụ của avoidance nhưng đòi khai báo trước nhu cầu tối đa và khó dùng khi số thread thay đổi [C-S16-014]; detection dựa trên resource allocation graph [C-S16-007] rẻ hơn về giả định nhưng chỉ chính xác với tài nguyên đơn instance [C-S16-007].

Livelock và starvation khác deadlock ở dấu hiệu quan sát: deadlock để lại tác nhân bị chặn [C-S16-004] còn livelock để lại tác nhân vẫn chạy [C-S16-004]; starvation là vấn đề công bằng [C-S16-003]. Vì không có trạng thái chờ rõ ràng, livelock phải được chứng minh bằng bất biến hoặc bounded wait chứ không bằng đồ thị [C-S16-020] [C-S16-030].

## Bảng so sánh hoặc ma trận

Bảng: Ba dạng không tiến triển theo trạng thái quan sát được, công cụ chẩn đoán và phản ứng điển hình.

| Tiêu chí | Deadlock | Livelock | Starvation |
|---|---|---|---|
| Tác nhân đang làm gì | giữ tài nguyên và chờ tài nguyên của bên khác [C-S16-001] | vẫn chạy, nhường nhau, đổi trạng thái [C-S16-002] | sẵn sàng nhưng không được cấp đều tài nguyên [C-S16-003] |
| Mắt thường thấy | tác nhân bị chặn [C-S16-004] | trông như đang làm việc [C-S16-004] | một luồng mòn mỏi chờ [C-S16-003] |
| Công cụ chẩn đoán | resource allocation graph [C-S16-007], lockdep và SysRq w trên Linux [C-S16-005] | không có trạng thái chờ rõ, cần bất biến hoặc bounded wait [C-S16-020] | phân tích fairness của scheduler [C-S16-003] |
| Phản ứng điển hình | phá điều kiện Coffman hoặc detect rồi phục hồi [C-S16-013] | đổi chiến lược nhường: arbitrator, thứ tự bộ phận, bớt ghế [C-S16-012] | xem lại chính sách cấp phát công bằng [C-S16-003] |

Đọc bảng theo cột trạng thái: cột quyết định là cái mà tác nhân đang làm, vì nó quyết định công cụ nào có thể chẩn đoán được [C-S16-004].

## Điểm nghẽn & rủi ro

Trong triển khai thật, ba rủi ro dễ gặp nhất đều thuộc nhóm deadlock tự gây: lock lại mutex không recursive (NORMAL treo, ERRORCHECK trả EDEADLK) [C-S16-017], bỏ qua giá trị trả về của pthread_mutex_lock với robust mutex nên dữ liệu không nhất quán bị dùng tiếp [C-S16-019], và đảo ngược mức ưu tiên khiến task ưu tiên cao chờ task ưu tiên thấp trong lúc task ưu tiên trung bình chiếm CPU [C-S16-021] [C-S16-011]. Rủi ro thứ hai là độ tin của công cụ: lockdep chỉ chứng minh trong mô hình giả định với giới hạn MAX_LOCKDEP_KEYS [C-S16-031], còn livelock không có dấu hiệu chờ rõ để công cụ bám vào [C-S16-020]. Cuối cùng, heuristic mọi thread đang chờ vẫn có thể kết luận sai vì timeout hoặc signal có thể phá deadlock [C-S16-006].

## Điều chỉnh nhận thức

Hai điều cần sửa. Thứ nhất, một hệ treo không đồng nghĩa deadlock: livelock trông như đang chạy bình thường [C-S16-004] và starvation chỉ là thiên lệch cấp phát [C-S16-003]. Thứ hai, việc lockdep không báo lỗi không chứng minh không có deadlock, vì chứng minh của nó dựa trên giả định và giới hạn khoá [C-S16-031]; ngược lại, thấy mọi thread chờ cũng chưa đủ kết luận [C-S16-006]. Điều còn mở: chưa có công cụ production chứng minh vắng deadlock tại compile time [C-S16-029].
