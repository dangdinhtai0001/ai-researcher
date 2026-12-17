# S05 — Mutex: loại trừ tương hỗ và vòng đời khóa

<!-- drp-meta: profile=report kind=deep_dive -->

Tiếp nối chủ đề atomicity của S04, chương này đi vào primitive cụ thể nhất dùng để mua atomicity cho một vùng tới hạn: mutex. Trọng tâm không phải cú pháp khóa cho đúng, mà là hai câu hỏi khó hơn: khóa đang bảo vệ cái gì, và vòng đời acquire–release của nó ràng buộc những luồng nào với nhau.

## Câu hỏi của nhánh

Mutex thực sự bảo vệ điều gì: biến, đoạn mã hay bất biến? Và cặp acquire–release của nó tạo ra quan hệ gì giữa các luồng, đủ để lập luận về cả tính đúng đắn lẫn tiến triển?

## Phân tích chi tiết

### Mutex là gì: một đối tượng hai trạng thái có chủ sở hữu

Mutex là cơ chế loại trừ tương hỗ: tại mỗi thời điểm chỉ một luồng được sở hữu khóa, còn mọi luồng khác gọi lock sẽ bị tạm dừng cho tới khi chủ sở hữu unlock [C-S05-001]. Nó là một đối tượng bộ nhớ chứ không phải một từ khóa ngôn ngữ; `lock()` là thao tác chặn, `unlock()` là thao tác giải phóng và đánh thức người chờ. Chính vì là đối tượng bộ nhớ nên nó có trạng thái, có chủ sở hữu và có vòng đời.

Vòng đời đó tường minh: khởi tạo trước khi dùng, khóa rồi mở khóa, và hủy khi không còn dùng nữa [C-S05-002]. Hai biên của vòng đời đều nguy hiểm theo cách riêng: thao tác trên mutex chưa khởi tạo là hành vi không xác định, còn destroy một mutex còn bị giữ sẽ trả lỗi thay vì âm thầm thành công [C-S05-002]. Những chi tiết này không vụn vặt, vì chúng tạo ra đúng loại lỗi phụ thuộc thời điểm mà S02 và S03 đã phân loại.

Ở mức triển khai, mutex là đối tượng hai trạng thái, đã giữ hoặc tự do, gắn với chủ sở hữu [C-S05-003]. Nhưng "chủ sở hữu" là thuộc tính của API chứ không phải của phần cứng: POSIX quy định mutex thuộc về luồng đã khóa nó, trong khi `sync.Mutex` của Go không gắn với goroutine nào, nên một goroutine có thể khóa và goroutine khác mở khóa [C-S05-003]. Điều này cho thấy cùng một cơ chế loại trừ có thể được đặc tả với mức ràng buộc ownership rất khác nhau.

### Vì sao acquire–release tạo ra happens-before

`unlock` là thao tác release và `lock` là thao tác acquire; lần unlock của luồng A đồng bộ với lần lock của luồng B trên cùng mutex, nên mọi ghi của A trước unlock đều hiển thị cho B sau lock [C-S05-027]. Các thao tác trên một mutex còn có một thứ tự toàn phần, nghĩa là mỗi lần acquire "đọc thấy" lần release gần nhất [C-S05-027]. Đây là lý do mutex cho hai bảo đảm khác nhau cùng lúc: loại trừ (không ai khác ở trong vùng tới hạn) và khả kiến (dữ liệu ghi trong vùng tới hạn được nhìn thấy sau khi acquire).

Một hệ quả tinh tế là TryLock thất bại không tạo quan hệ đồng bộ nào; chỉ TryLock thành công mới tương đương Lock [C-S05-028]. Nếu dùng kết quả thất bại để suy ra điều gì về dữ liệu, ta đang đọc ngoài vùng được bảo vệ, dù chưa hề ghi gì.

Ví dụ với bộ đếm: nếu `x = x + 1` nằm trọn trong khóa thì không chỉ phép cộng được tuần tự hóa, mà mọi luồng sau khi lock còn thấy giá trị mới nhất [C-S05-027]. Ngược lại, nếu giữ nguyên loại trừ nhưng thay unlock bằng một thao tác không có ngữ nghĩa release, thì hai luồng vẫn không thể ở trong vùng tới hạn cùng lúc, nhưng luồng sau có thể đọc giá trị cũ: loại trừ không còn kéo theo khả kiến.

### Mutex bảo vệ bất biến, không bảo vệ biến

Mutex không bảo vệ biến hay đoạn mã mà bảo vệ bất biến: mọi truy cập tới các biến tham gia cùng một bất biến phải dùng cùng một khóa, và bất biến phải được tái lập trước khi unlock [C-S05-024]. Kỷ luật khóa này gồm hai điều kiện: mỗi biến chia sẻ khả biến có khóa của nó, kể cả các lần đọc; và nếu một bất biến liên quan nhiều biến, tất cả phải nằm dưới cùng một khóa [C-S05-024]. Đọc không được miễn trừ vì một lần đọc có thể nhìn thấy trạng thái đang sửa dở.

Ở phần lớn ngôn ngữ, liên kết giữa mutex và dữ liệu nó bảo vệ chỉ là quy ước: client bỏ qua khóa vẫn ghi được, nên hệ thống không vì thế mà trở nên thread-safe [C-S05-025]. Rust ràng buộc điều này ở kiểu `Mutex<T>`: mutex sở hữu dữ liệu và dữ liệu chỉ truy cập được qua guard [C-S05-025]. Điều này cho thấy bất biến là một hợp đồng giữa các đoạn mã với nhau, còn kiểu dữ liệu chỉ quyết định hợp đồng đó được kiểm tra ở biên dịch hay ở kỷ luật của người viết.

Ca `findReplace` minh họa vì sao khóa phải bao trọn giao dịch logic: từng phương thức `toString`, `delete`, `insert` đều atomic nhờ khóa riêng, nhưng cả chuỗi thì không, nên luồng khác có thể xen vào giữa và làm phép thay thế xóa nhầm vùng hoặc chèn sai chỗ [C-S05-026]. Cách sửa là mở rộng vùng đồng bộ ra toàn bộ giao dịch. Nếu chỉ cần bảo vệ một biến độc lập trong một thao tác đọc-sửa-ghi duy nhất thì atomic là đủ; mutex cần thiết khi tính đúng đắn phụ thuộc nhiều bước hoặc nhiều biến phải nhất quán cùng nhau.

### Từ atomic tới futex: cơ chế bên trong khóa

Đường nhanh của mutex chỉ là một thao tác nguyên tử so sánh-và-đổi trên biến trạng thái; khi tranh chấp, đường chậm đưa luồng vào hàng đợi ngủ trên futex và lần unlock đánh thức một người chờ, nên trường hợp không tranh chấp gần như không có lời gọi hệ thống [C-S05-005]. Trong nhân Linux, mutex dùng con trỏ chủ sở hữu cộng hàng đợi chờ và đi qua ba đường: fastpath cmpxchg, midpath quay vòng lạc quan khi chủ khóa đang chạy, slowpath ngủ [C-S05-006].

Cấu trúc ba đường này giải thích đánh đổi ngủ–quay. Mutex là khóa ngủ được: luồng chờ bị treo và nhường CPU, phù hợp vùng tới hạn dài hoặc có thể bị preempt; spinlock chỉ nên dùng khi thời gian chờ rất ngắn hoặc trong ngữ cảnh ngắt không được ngủ [C-S05-008]. Nếu vùng tới hạn ngắn mà lại ngủ, chi phí hai lần chuyển ngữ cảnh lớn hơn thời gian chờ; nếu vùng dài mà quay vòng, CPU bị đốt vô ích trong khi chủ khóa có thể đang không chạy.

Cơ chế ngủ này mang theo một vấn đề tiến triển: priority inversion không giới hạn xảy ra khi luồng ưu tiên cao chờ khóa của luồng ưu tiên thấp bị luồng ưu tiên trung bình preempt [C-S05-020]. Priority inheritance tạm nâng ưu tiên chủ khóa theo người chờ, nhưng tài liệu nhân cũng tự nhận nó không phải giải pháp hoàn hảo [C-S05-020]. Nếu không có kế thừa ưu tiên, thời gian chờ của luồng cao ưu tiên không bị chặn trên bởi bất cứ điều gì ngoài thời gian chạy của luồng trung bình. [chưa xác minh: chưa đủ nguồn độc lập]

### Vòng đời đầy đủ: init, relock, mất khóa và robust mutex

Loại mutex quyết định hành vi khi khóa lại: với mutex không đệ quy (fast), luồng đã giữ khóa mà khóa lại sẽ tự khóa chết; với error-check là lỗi `EDEADLK`; với mutex đệ quy thì khóa lồng được nhưng phải unlock đủ số lần [C-S05-011]. Destroy khi mutex còn bị giữ trả `EBUSY` [C-S05-002].

Sai lầm phổ biến nhất trong vòng đời là quên unlock trên một nhánh lỗi, khiến khóa bị giữ vĩnh viễn [C-S05-012]. Khóa nội tại của Java tự nhả khi ra khỏi khối `synchronized`, kể cả khi có ngoại lệ; `Lock` tường minh thì không, nên phải dùng mẫu lock rồi try/finally unlock [C-S05-012]. Nếu quên, mọi luồng khác chờ mãi, và triệu chứng thường là treo im lặng chứ không phải một lỗi nhìn thấy được.

Vòng đời có cả trường hợp chủ sở hữu chết khi đang giữ khóa. Robust mutex xử lý tình huống này: lần lock sau trả `EOWNERDEAD`, trạng thái được đánh dấu không nhất quán và chủ mới phải khôi phục rồi gọi `pthread_mutex_consistent` [C-S05-004]. Rust đẩy ý tưởng này sang mức kiểu: nếu luồng panic khi giữ guard, mutex bị poisoned và lock sau trả lỗi, nhưng poisoning chỉ là advisory, có thể bỏ qua, và cơ chế phát hiện không hoàn hảo [C-S05-021]. Điều này cho thấy "báo hiệu bất biến có thể đã hỏng" chỉ là heuristic; nó không chứng minh dữ liệu còn nhất quán.

### Khóa hẹp vẫn sai, khóa rộng vẫn chậm: độ hạt, deadlock và monitor

Độ hạt của khóa là một đánh đổi: khóa quá thô tuần tự hóa mọi truy cập và mất song song, khóa quá mịn làm tăng chi phí và dễ bỏ sót truy cập; cách thực dụng là bắt đầu thô, đo nút cổ chai rồi tách khóa [C-S05-009]. Monitor pattern, với một khóa cho cả đối tượng, là ví dụ của cực thô: dễ chứng minh đúng nhưng gần như tuần tự hóa toàn bộ đối tượng.

Hướng ngược lại cũng có bẫy riêng. Khi hai luồng cần hai khóa theo thứ tự ngược nhau, mỗi luồng giữ một khóa và chờ khóa kia, tạo chu trình chờ [C-S05-007]. Trong ví dụ chuyển tiền giữa hai tài khoản, giao dịch A→B giữ khóa tài khoản A rồi xin khóa B, còn giao dịch B→A giữ B rồi xin A; cả hai đứng im dù mỗi bên chỉ cần thêm một khóa [C-S05-007]. Try-lock có thể kèm timeout phá chu trình vì luồng không giữ khóa thứ hai khi không giành được [C-S05-007]. Đây cũng là động cơ của lock ordering (xem chương S14): nếu không thể áp một thứ tự toàn cục, try-lock là lối thoát nhưng đánh đổi bằng khả năng thất bại và thử lại.

Monitor là mức trừu tượng đặt khóa và điều kiện chung một chỗ. Ở monitor kiểu Hoare, signal chuyển ngay quyền cho luồng chờ; ở kiểu Mesa, luồng signal tiếp tục nên luồng được đánh thức phải kiểm tra lại điều kiện [C-S05-019]. Vì thế với condition variable kiểu Mesa, Wait phải nằm trong vòng lặp; `sync.Cond` của Go cũng yêu cầu kiểm tra lại điều kiện thay vì giả định nó đúng khi Wait trả về [C-S05-023].

Sự khác biệt giữa các primitive không chỉ là cú pháp. Mutex khác binary semaphore ở chủ sở hữu: mutex có ngữ nghĩa owner-release nên có thể hỗ trợ priority inheritance, còn semaphore là bộ đếm permit không có chủ sở hữu [C-S05-016]. Trong Java, `synchronized` dùng khóa nội tại tự nhả khi block kết thúc, còn `Lock` tường minh thêm tryLock có timeout, `lockInterruptibly` và nhiều `Condition`, nhưng người dùng phải tự unlock [C-S05-017]. Go thì hướng dẫn dùng channel cho đồng bộ mức cao và giữ `sync.Mutex` cho khóa mức thấp [C-S05-018]. Về mặt lịch sử, Dijkstra đặt bài toán loại trừ tương hỗ với critical section và đề xuất semaphore P/V nhị phân [C-S05-013]; monitor của Hoare và Brinch Hansen là mức cao hơn semaphore [C-S05-014]; còn mutex của nhân Linux xuất hiện năm 2006 như phương án thay binary semaphore với giao diện đơn giản hơn [C-S05-015].

## Bảng so sánh hoặc ma trận

Bảng: Ba primitive đồng bộ theo các tiêu chí quyết định lựa chọn.

| Tiêu chí | Mutex | Binary semaphore | Monitor / khóa nội tại |
|---|---|---|---|
| Chủ sở hữu | Có, owner-release [C-S05-016] | Không có chủ sở hữu [C-S05-016] | Gắn với đối tượng [C-S05-014] |
| Khi phải chờ | Ngủ, nhường CPU [C-S05-008] | Chờ trên bộ đếm [C-S05-013] | Ngủ trên hàng đợi monitor [C-S05-019] |
| Khóa lồng | Không, trừ biến thể đệ quy [C-S05-011] | Không | Có thể tái nhập [C-S05-014] |
| Priority inheritance | Có thể [C-S05-020] (chưa xác minh) | Không, vì không có owner [C-S05-016] | Tùy triển khai |
| Ai mở khóa | Chủ sở hữu [C-S05-016] | Bất kỳ luồng nào | Chủ sở hữu hoặc block tự động [C-S05-012] |

Đoạn đọc bảng: tiêu chí quyết định thường là ngữ cảnh chờ chứ không phải chi phí đường nhanh. Ở user space, mutex mặc định thắng vì chủ khóa có thể bị preempt; trong ngắt thì phải dùng spinlock vì mutex không được ngủ ở đó [C-S05-008]. Khi cần kế thừa ưu tiên, ownership của mutex là điều kiện cần [C-S05-020]. [chưa xác minh: chưa đủ nguồn độc lập]

## Điểm nghẽn & rủi ro

Ba rủi ro thực tế đáng canh nhất. Thứ nhất là tranh chấp và hiệu ứng đoàn tàu: khi nhiều luồng cùng chờ một khóa, ngay cả vùng tới hạn rất ngắn cũng trở thành điểm tuần tự hóa, và thêm khóa mịn có thể làm tăng chi phí thay vì tăng song song nếu không đo [C-S05-009]. Thứ hai là tiến triển: priority inversion không giới hạn có thể làm luồng ưu tiên cao chờ không xác định, và kế thừa ưu tiên chỉ giảm chứ không xóa vấn đề [C-S05-020]; POSIX cũng không bảo đảm công bằng sau unlock, nên starvation vẫn có thể xảy ra dù khóa hoạt động đúng [C-S05-022]. Thứ ba là tính đúng đắn bị che giấu: mutex đệ quy đòi hỏi unlock đủ số lần, nên chỉ một lần thiếu unlock là khóa bị giữ vĩnh viễn [C-S05-011], còn poisoning của Rust chỉ cảnh báo chứ không chứng minh dữ liệu còn nhất quán [C-S05-021]. Một rủi ro thứ tư thuộc về code async: mutex đồng bộ không giữ được qua await, nên chương S30 sẽ phải quay lại vấn đề này với async mutex. [chưa xác minh: chưa đủ nguồn độc lập]

## Điều chỉnh nhận thức

Cách hiểu trước đây thường coi mutex là "khóa bảo vệ một biến" và unlock là chi tiết dọn dẹp. Sau nhánh này, cả hai phải sửa. Mutex bảo vệ một bất biến có thể trải trên nhiều biến và nhiều phương thức, nên câu hỏi đầu tiên khi thấy khóa phải là "bất biến nào đang được giữ?" chứ không phải "biến nào đang bị khóa?" [C-S05-024]. Và unlock là nửa còn lại của giao thức bộ nhớ: nó là release, tạo cạnh happens-before cho người acquire kế tiếp; bỏ qua nó không chỉ gây treo mà còn phá khả kiến [C-S05-027].

Điều chỉnh thứ hai: "khóa càng mịn càng nhanh" không đúng như một luật. Độ hạt là đánh đổi phải đo, và khóa quá mịn còn có thể sai nếu một truy cập bị bỏ ngoài [C-S05-009]. Câu hỏi còn mở là liệu các API mặc định nên công bằng hơn hay ưu tiên thông lượng [C-S05-022], và cơ chế phát hiện vi phạm bất biến sau panic có thể đáng tin tới mức nào [C-S05-021].
