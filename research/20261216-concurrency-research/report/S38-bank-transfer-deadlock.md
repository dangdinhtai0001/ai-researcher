# S38 — Case study: deadlock chuyển tiền giữa hai tài khoản

<!-- drp-meta: profile=report kind=deep_dive -->

Chuyển tiền giữa hai tài khoản là bài toán đồng thời nhỏ nhất mà vẫn chứa gần đủ mọi mảng miếng: trạng thái chia sẻ khả biến, vùng tới hạn, nhiều khóa lồng nhau, và một bất biến nghiệp vụ dễ phát biểu là tổng số dư không đổi. Chính vì nhỏ mà nó trở thành case study kinh điển: mọi sai lầm thường gặp đều hiện ra trong vài chục dòng mã, và bản sửa đúng cũng chỉ vài dòng nhưng phải kèm một lập luận [C-S38-002]. Chương này đi từ câu hỏi trung tâm của nhánh — vì sao hai giao dịch ngược chiều lại khóa chết nhau — qua cách sửa bằng thứ tự khóa, rồi tới câu hỏi khó hơn: làm sao biết bản sửa thực sự đúng. Thứ tự khóa (lock ordering) đã được bàn ở chương S14; ở đây ta đặt nó vào đúng tình huống đã sinh ra nó.

## Câu hỏi của nhánh

Vì sao hai giao dịch chuyển tiền ngược chiều giữa cùng một cặp tài khoản có thể rơi vào khóa chết (deadlock), và làm sao chứng minh rằng bản sửa bằng thứ tự khóa là đúng chứ không chỉ che lỗi trong một lần chạy?

## Phân tích chi tiết

### Hai giao dịch ngược chiều giữ-chờ tài nguyên nào?

Điểm xuất phát là một bất biến: tổng số dư của hai tài khoản không đổi qua một lần chuyển. Để giữ bất biến đó, thao tác chuyển phải là một vùng tới hạn trên cả hai tài khoản: không luồng nào được quan sát hay chen vào giữa lúc tiền đã rời tài khoản nguồn mà chưa vào tài khoản đích. Nếu chỉ dựa vào việc từng phương thức rút và gửi tự khóa riêng, chương trình vẫn đúng tuần tự nhưng sai đồng thời, vì giữa hai lời gọi là một khoảng hở [C-S38-001]. Định nghĩa đầy đủ của case study vì thế gồm ba tầng: bất biến nghiệp vụ, vùng tới hạn trên cặp tài khoản, và giao thức khóa mà mọi luồng phải tuân theo.

Khi đã khóa cả hai tài khoản, tình huống sau xuất hiện. Luồng 1 chuyển từ A sang B nên giữ khóa A và xin khóa B. Luồng 2 chuyển từ B sang A nên giữ khóa B và xin khóa A. Mỗi bên đã giữ một tài nguyên và đang chờ tài nguyên còn lại do bên kia giữ [C-S38-005]. Mô tả bằng đồ thị chờ (wait-for graph), có cạnh từ luồng tới tài nguyên nó chờ và từ tài nguyên tới luồng đang giữ; đồ thị xuất hiện chu trình hai nút [C-S38-006]. Khóa chết (deadlock) chính là trạng thái không ai tiến tiếp được vì chu trình phụ thuộc như vậy, và chu trình không nhất thiết chỉ có hai nút: ba lần chuyển A→B, B→C, C→A cũng khép vòng [C-S38-003].

Nhìn theo bốn điều kiện Coffman (Coffman conditions), case này thỏa tất cả: tài khoản bị khóa loại trừ tương hỗ; luồng giữ tài khoản nguồn trong khi chờ tài khoản đích; không ai tước khóa của ai; và tồn tại chuỗi chờ vòng tròn. Tài liệu PostgreSQL mô tả đúng mẫu giữ-và-chờ này khi hai giao dịch khóa chéo hai bảng hoặc hai dòng [C-S38-004]. Hệ quả là muốn phòng ngừa, chỉ cần phá ít nhất một điều kiện; các mục sau cho thấy mỗi lựa chọn phá điều kiện nào và trả giá ra sao.

Điều làm case này kinh điển là quy ước khóa tự nhiên lại phụ thuộc chiều chuyển. Một lập trình viên rất dễ viết khóa tài khoản nguồn trước, khóa tài khoản đích sau, vì đó là thứ tự xuất hiện trong câu lệnh chuyển tiền [C-S38-007]. Hai chiều ngược nhau biến thứ tự đó thành hai thứ tự đảo ngược trên cùng cặp khóa. Đây là điểm khác với tranh chấp thông thường (contention): không phải ai giữ khóa lâu hơn sẽ chậm, mà cấu trúc thứ tự khóa tự nó tạo ra chu trình.

### Sắp thứ tự theo id phá chu trình ở đâu?

Cách sửa chuẩn là định nghĩa một thứ tự toàn cục trên các khóa và buộc mọi đoạn code lấy chúng theo thứ tự đó, bất kể chiều nghiệp vụ. Với tài khoản, thứ tự tự nhiên là id tài khoản: luôn khóa tài khoản có id nhỏ hơn trước [C-S38-011]. CERT minh họa bằng id tuần tự phát từ AtomicLong, và MIT cảnh báo rằng dùng tên người làm khóa chỉ hợp với ví dụ nhỏ chứ không mở rộng được sang mạng xã hội thực [C-S38-013]. Quy ước này phải là quy ước toàn hệ thống: một hàm lấy khóa theo id, hàm khác lấy theo thứ tự chuyển tiền là đủ để mở lại chu trình.

Vì sao nó phá được chu trình? Hãy hình dung đồ thị mà đỉnh là tài khoản, cạnh đi từ khóa đang giữ sang khóa đang chờ. Nếu mọi luồng chỉ lấy khóa theo id tăng dần, mọi cạnh chờ đều đi từ id nhỏ sang id lớn; không có cạnh quay lui, nên không thể khép thành vòng [C-S38-012]. Khi hai luồng cùng cần hai tài khoản, cả hai đều tranh khóa nhỏ trước: người thắng lấy được khóa lớn rồi hoàn tất, người thua chỉ chờ ở khóa nhỏ và sẽ không bao giờ giữ khóa lớn trong khi chờ khóa nhỏ. Nếu đổi quy ước cho một bên khóa lớn trước, phản chứng lập tức: cạnh quay lui xuất hiện và chu trình quay lại [C-S38-007].

Cái giá của thứ tự khóa không nằm ở hiệu năng mà ở tính module hóa. Để biết khóa nào lấy trước, code phải biết toàn bộ tập khóa sẽ cần trước khi lấy khóa đầu tiên; điều này khó khi một thao tác rút tiền có thể phải khóa thêm tài khoản khác, hoặc khi thư viện thấp tầng gọi ngược lên callback [C-S38-021]. Đó là lý do các hệ thống thực tế thường kết hợp nhiều lớp: thứ tự khóa ở tầng lõi, khóa thô ở tầng ứng dụng, hoặc để DBMS tự phát hiện.

Các phương án thay thế đánh đổi theo các trục khác nhau. Một khóa thô duy nhất loại bỏ khóa chết triệt để nhưng tuần tự hóa mọi chuyển tiền, kể cả giữa các cặp tài khoản không liên quan, nên throughput giảm khi số tài khoản tăng [C-S38-014]. tryLock có thời hạn biến khóa chết thành thất bại có thể xử lý: lấy được khóa thứ nhất, thử khóa thứ hai, nếu thất bại thì nhả và thử lại; nhưng thử lại đồng bộ có thể rơi vào khóa sống (livelock), nên cần backoff ngẫu nhiên [C-S38-015]. Ở tầng cơ sở dữ liệu, InnoDB và PostgreSQL không cố phòng ngừa tuyệt đối mà phát hiện chu trình rồi hủy một giao dịch nạn nhân, buộc ứng dụng retry [C-S38-016].

Lịch sử của ý tưởng bắt đầu từ Dijkstra: EWD310 đặt bài toán năm triết gia ăn tối, đặt tên hiện tượng là deadly embrace, và đề xuất cấu trúc phân cấp tài nguyên; OER ghi thuật toán Banker của ông là chiến lược tránh cổ điển [C-S38-020]. Kernel Linux hiện đại dùng lockdep để tự động hóa việc kiểm chứng thứ tự khóa [C-S38-018]; DBMS thương mại dùng phát hiện và rollback [C-S38-016]; còn các ngôn ngữ tiếp tục khám phá STM như một mô hình thay thế [C-S38-021].

### Làm sao test tái hiện và xác nhận đã sửa?

Khóa chết là lỗi của thời điểm xen kẽ, nên một test chạy may mắn không chứng minh được gì: nó chỉ xảy ra khi cả hai luồng đã giữ khóa đầu trước khi bất kỳ luồng nào lấy được khóa thứ hai [C-S38-008]. Ví dụ có số liệu cho thấy độ khó đó: CERT dùng hai tài khoản 5000 và 6000 với hai lần chuyển 1000 ngược chiều; Baeldung chèn sleep 50 ms sau lần khóa đầu để log in ra cảnh T1 chờ lock2 và T2 chờ lock1 rồi chương trình không kết thúc [C-S38-010]. Cấu trúc gây lỗi trong ví dụ Java là synchronized(this) lồng synchronized(ba) với hai luồng gọi chuyển ngược chiều [C-S38-009]. Test tái hiện phải chủ động ép xen kẽ (ví dụ barrier hay latch cho cả hai luồng cùng vào sau khóa đầu), chạy lặp nhiều vòng, và đặt deadline để biến “treo” thành thất bại quan sát được thay vì treo cả CI.

Để xác nhận đã sửa, cần nhiều lớp bằng chứng chứ không chỉ test xanh. Lớp thứ nhất là kiểm tra cấu trúc: mọi đường lấy khóa đi qua một hàm duy nhất luôn acquire theo id tăng dần, kèm assert hoặc log. Lớp thứ hai là stress test có deadline và kiểm tra bất biến tổng số dư sau mỗi lần chạy. Lớp thứ ba là công cụ: lockdep phát hiện phụ thuộc ngược dù deadlock chưa xảy ra [C-S38-018], còn phân tích tĩnh có các checker như LOCK_INVERSION/LOCK_ORDERING của Coverity hay CCE_DL_DEADLOCK của ThreadSafe [C-S38-026]. Với DBMS, bằng chứng thực nghiệm là deadlock log: InnoDB cho xem deadlock gần nhất bằng SHOW ENGINE INNODB STATUS và có thể bật innodb_print_all_deadlocks, còn PostgreSQL hủy transaction và trả lỗi để ứng dụng retry [C-S38-027].

Điều còn thiếu trong kiểm chứng là mô hình: test chứng minh một lịch chạy cụ thể không deadlock, không chứng minh mọi lịch chạy. Vì vậy bằng chứng mạnh nhất là lập luận thứ tự khóa (mọi cạnh tăng dần nên không có chu trình) cộng với công cụ tự động kiểm tra phụ thuộc [C-S38-018]; stress test chỉ là lưới an toàn. Nếu chỉ sửa bằng tryLock, test phải kiểm cả livelock bằng cách đo tiến độ chứ không chỉ đo “không treo” [C-S38-015].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các chiến lược xử lý khóa chết trong chuyển tiền

| Chiến lược | Khóa chết còn xảy ra? | Đồng thời | Chi phí và độ phức tạp | Dùng khi |
|---|---|---|---|---|
| Thứ tự khóa toàn cục | Không, nếu mọi đường code tuân thủ | Cao giữa các cặp tài khoản khác nhau | Quy ước toàn hệ thống, khó module hóa | Hệ thống tự quản lý khóa và biết trước tập tài nguyên |
| Một khóa thô | Không | Thấp: tuần tự hóa | Đơn giản nhất | Prototype hoặc lượng giao dịch nhỏ |
| tryLock + timeout + backoff | Không chờ vô hạn, nhưng có thể livelock | Trung bình | Backoff, retry, xử lý thất bại | Không thể dự đoán tập khóa trước |
| DBMS phát hiện + rollback + retry | Có thể xảy ra, được phát hiện | Cao, phụ thuộc isolation | Logic retry, transaction ngắn | Khi khóa do DB quản lý |
| lockdep (kiểm chứng) | Không xử lý trực tiếp; phát hiện khả năng | Không áp dụng | Overhead O(N²), cần debug kernel | Giai đoạn phát triển và test kernel |

Tiêu chí quyết định là ai sở hữu khóa và có biết trước tập tài nguyên hay không: nếu code tự sở hữu mọi khóa và tập khóa hữu hạn, thứ tự khóa là lựa chọn đầu tiên; nếu khóa nằm trong DB, retry là bắt buộc; nếu không thể biết trước, tryLock là lưới an toàn [C-S38-011][C-S38-016][C-S38-015]. SQL Server bổ sung một góc nhìn khác: update lock (U) ngăn dạng deadlock chuyển đổi khóa khi hai transaction cùng giữ khóa đọc rồi cùng muốn nâng lên khóa ghi, nên mẫu đọc-rồi-cập nhật nên dùng UPDLOCK [C-S38-025].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất là giả định “mọi đường code tuân thủ thứ tự”. Nó dễ vỡ khi có lớp mới, callback, hoặc khóa lồng trong thư viện; khi đó deadlock quay lại một cách âm thầm và khó tái hiện [C-S38-008][C-S38-021]. Một rủi ro nữa là thứ tự khóa không mở rộng được khi tập khóa phụ thuộc dữ liệu: quyết định khóa tài khoản nào tiếp theo chỉ biết sau khi đọc số dư, đúng lúc đã quá muộn để lấy khóa theo thứ tự đúng [C-S38-021].

Với tryLock, rủi ro là khóa sống: hai luồng nhả và thử lại đồng bộ mãi mãi; hệ thống không treo nhưng cũng không tiến [C-S38-015]. Với DBMS, rủi ro là retry storm và chọn nạn nhân khó đoán: PostgreSQL khuyến cáo ứng dụng không dựa vào việc transaction nào bị hủy, và nên giữ transaction ngắn để giảm thời gian giữ khóa [C-S38-017]. Với kiểm chứng động, rủi ro là overhead và kết luận sai: lockdep kiểm tra O(N²), có giới hạn số lock-class, và cần khai báo lồng khóa thủ công [C-S38-023][C-S38-019].

Cuối cùng, mẫu monitor có một bẫy tinh vi: giữ khóa của đối tượng này rồi gọi phương thức synchronized của đối tượng khác. Ví dụ Wizard.friend của MIT lấy khóa harry rồi khóa snape, trong khi luồng kia làm ngược lại; deadlock xảy ra rất nhanh vì cả hai đều đã giữ một khóa và cần khóa còn lại [C-S38-024]. Đây đúng là cùng một cấu trúc với chuyển tiền ngược chiều, chỉ khác vỏ nghiệp vụ.

## Điều chỉnh nhận thức

Trước nhánh này, ta dễ nghĩ “cứ khóa cả hai tài khoản là an toàn”. Sau nhánh này, phải sửa thành: khóa đúng là điều kiện để giữ bất biến, nhưng thứ tự khóa mới là điều quyết định sống chết; một chương trình không lost update vẫn có thể treo. Ta cũng phải từ bỏ ảo tưởng “test xanh là xong” và chấp nhận rằng bằng chứng mạnh hơn là lập luận cấu trúc cùng công cụ phát hiện phụ thuộc [C-S38-018].

Điều vẫn mở: không có giải pháp được chấp nhận chung cho deadlock; OS thường phó mặc, DBMS phải phát hiện và hủy giao dịch, còn chi phí kiểm tra động vẫn là câu hỏi thiết kế [C-S38-022]. Với chuyển tiền phân tán qua nhiều dịch vụ, không chỉ hai khóa trong một tiến trình, câu hỏi càng khó: không có thứ tự khóa toàn cục dễ dựng, và retry có thể tạo hiệu ứng domino. Đó là lý do các hướng STM, transaction phân tán và phát hiện deadlock tự động vẫn tiếp tục được nghiên cứu [C-S38-021].
