# S31 — Quy ước sở hữu và thứ tự giải phóng

## Mục tiêu học
- Áp dụng được quy ước một chủ sở hữu duy nhất cho mỗi tài nguyên để xác định ai chịu trách nhiệm giải phóng.
- Sắp xếp được thứ tự giải phóng ngược với thứ tự giành tài nguyên trong mã có nhiều tài nguyên lồng nhau.
- Nhận diện được các tình huống giải phóng sai thứ tự hoặc giải phóng khi tài nguyên còn đang được dùng, dẫn tới use-after-free hoặc treo.

## Tiền đề
- S30 — Tài nguyên hệ thống và chủ sở hữu: Phân tích được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.

## Trực giác
Hãy hình dung mỗi tài nguyên như một cuốn sách mượn từ thư viện: thẻ mượn ghi rõ ai đang chịu trách nhiệm trả, và người đó phải trả đúng cuốn sách mình đã mượn chứ không phải cuốn khác nằm cùng kệ. Khi một người mượn nhiều cuốn, họ thường trả theo thứ tự ngược với lúc mượn, vì cuốn mượn sau có thể cần cuốn mượn trước để đọc. Nếu hai người cùng nghĩ mình sở hữu một cuốn, một người có thể trả nó trong khi người kia vẫn đang đọc; nếu ai đó trả nhầm cuốn vừa được xếp lại kệ, người mượn kế tiếp có thể mất sách. Quy ước sở hữu và thứ tự giải phóng chính là tấm thẻ mượn và hàng đợi trả sách được viết thành luật của mã nguồn.

## Cơ chế chi tiết
Quy ước sở hữu gán mỗi tài nguyên - bộ nhớ heap, khóa, file descriptor, socket - cho một chủ sở hữu duy nhất chịu trách nhiệm giải phóng. Trong C++ chủ sở hữu thường là một object RAII; trong Rust mỗi giá trị có đúng một owner và khi owner ra khỏi scope thì giá trị bị drop. Nhờ vậy câu hỏi ai gọi close, free hay unlock luôn có một câu trả lời duy nhất thay vì phụ thuộc quy ước ngầm giữa các thành phần. [C-S31-001]

RAII biến quy ước đó thành cơ chế của ngôn ngữ: constructor giành tài nguyên, destructor giải phóng, và destructor chạy khi object ra khỏi scope - kể cả khi thoát qua exception nhờ stack unwinding. Vì destructor của các object cục bộ chạy ngược với thứ tự khởi tạo, tài nguyên cũng được trả ngược với thứ tự giành. [C-S31-002]

Thứ tự ngược không phải nghi thức mà là ràng buộc phụ thuộc: tài nguyên giành sau có thể dùng tài nguyên giành trước, nên nó phải được trả trước. Một khóa bảo vệ buffer phải được giải phóng sau khi buffer không còn ai dùng, và một file descriptor đang đọc dữ liệu vào vùng nhớ cấp phát động phải được đóng trước khi vùng nhớ đó bị free. RAII mã hóa ràng buộc này bằng thứ tự khai báo biến cục bộ. [C-S31-002]

Go thay destructor bằng defer: lời gọi bị hoãn chạy sau khi hàm bao quanh return, theo thứ tự LIFO, với tham số được đánh giá ngay tại câu lệnh defer. Vì tham số chốt tại chỗ, defer src.Close() giữ đúng đối tượng đã mở tại thời điểm defer chứ không phải giá trị biến đổi sau đó. Python tương đương hóa mẫu try/finally bằng câu lệnh with qua giao thức context manager. [C-S31-002]

Ba ngôn ngữ đặt trọng tâm khác nhau: C++ dựa vào quy ước RAII với destructor tất định và move để chuyển ownership; Rust kiểm tra ownership tĩnh lúc biên dịch với một owner duy nhất cùng quy tắc mượn (nhiều tham chiếu đọc hoặc một tham chiếu mutable), drop tất định; Go dựa vào GC cho bộ nhớ và defer LIFO cho dọn dẹp thủ công, không có kiểu ownership được kiểm tra trong hệ thống kiểu. [C-S31-007] (chưa xác minh: so sánh tổng hợp từ nhiều tài liệu, chưa được đối chiếu chéo.)

Đánh đổi với garbage collection: GC thu hồi bộ nhớ còn reachable theo chu kỳ nên giảm công quản lý thủ công, nhưng thời điểm giải phóng không tất định và nó không đảm bảo cho tài nguyên phi bộ nhớ như file descriptor. RAII giải phóng tất định tại điểm biết trước và xử lý được cả tài nguyên phi bộ nhớ, đổi lại vòng đời tài nguyên bị ràng buộc vào scope của object và lập trình viên phải thiết kế kiểu sở hữu cẩn thận. [C-S31-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)

Về lịch sử, RAII là kỹ thuật lâu đời của C++, sau này còn được gọi là Scope-Bound Resource Management. C++11 bổ sung move semantics để chuyển giao ownership giữa object, container và thread một cách an toàn; tư tưởng này được các ngôn ngữ khác tiếp nhận qua trait Drop của Rust và câu lệnh with (PEP 343) của Python. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Giải phóng sai thứ tự hoặc khi tài nguyên còn đang được dùng gây use-after-free và treo. pthread_mutex_destroy trên mutex đang bị giữ hoặc đang được luồng khác dùng là hành vi không xác định; close() một file descriptor khi luồng khác đang I/O có thể gây race vì số descriptor được tái sử dụng; và không được thử close() lại sau lỗi vì có thể đóng nhầm descriptor đã được tái sử dụng. [C-S31-005]

Cơ chế tái sử dụng descriptor làm lỗi khó thấy: sau khi close, số nguyên đó trở về pool và lần open kế tiếp có thể nhận đúng số cũ. Một luồng còn giữ bản sao số descriptor sẽ thao tác trên tài nguyên hoàn toàn khác - file khác, socket khác - nên lỗi biểu hiện ở nơi xa nguyên nhân. Vì vậy quy ước sở hữu phải bao gồm cả việc cấm dùng lại bản sao sau khi đã chuyển giao quyền sở hữu. [C-S31-005]

Với mutex, thứ tự còn nghiêm ngặt hơn: destroy một mutex đang bị giữ là hành vi không xác định, còn để luồng khác dùng mutex đã destroy là dùng bộ nhớ đã giải phóng. Quy ước hợp lý là mutex thuộc sở hữu của cấu trúc chứa nó, và chỉ được destroy sau khi mọi luồng có thể chạm tới nó đã được join. [C-S31-005]

Quy ước sở hữu còn phải trả lời câu hỏi về nhánh lỗi: nếu hàm nhận tài nguyên rồi thất bại giữa chừng, ai giải phóng phần đã giành? Mẫu RAII và defer giải quyết bằng cách đặt điểm giải phóng ở cuối scope thay vì cuối đường đi thành công, nên mọi lệnh return sớm đều đi qua cùng một cơ chế thay vì qua các nhánh close thủ công rải rác. [C-S31-002]

Move semantics bổ sung khả năng chuyển ownership mà không sao chép: sau khi move, object nguồn không còn sở hữu tài nguyên nên destructor của nó không giải phóng lần hai, còn object đích trở thành chủ sở hữu mới. Đây là cơ chế giúp container và thread nhận tài nguyên một cách an toàn thay vì chia sẻ ngầm. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Trong mã async, vòng đời tài nguyên còn khó vì tác vụ có thể bị hủy giữa chừng. Structured concurrency ràng buộc coroutine con vào scope cha - cha chờ con xong và hủy lan truyền xuống con - như Kotlin làm với CoroutineScope; ở Rust, future tự tham chiếu buộc phải có Pin và cơ chế pin_drop vẫn còn là API thử nghiệm. [C-S31-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
std::unique_ptr sở hữu đối tượng và giải phóng khi ra khỏi scope; nó có thể gắn custom deleter như fclose để quản FILE* mở bằng fopen. Tương tự, ví dụ CopyFile của Go dùng defer src.Close() ngay sau khi mở file nguồn, nên file vẫn được đóng dù os.Create thất bại ở nhánh lỗi. Cả hai minh họa cùng một ý: điểm giải phóng nằm trên mọi đường đi, kể cả nhánh lỗi. [C-S31-003] (chưa xác minh: ví dụ minh họa từ tài liệu, chưa được đối chiếu chéo.)

Trace minh họa lỗi thứ tự với descriptor (giá trị fd là ký hiệu N, không phải số đo thực):
1. Luồng A mở file, nhận fd N.
2. Luồng B được truyền fd N để đọc.
3. Luồng A close(N) vì công việc của A xong.
4. Luồng C mở socket, kernel cấp lại đúng fd N.
5. Luồng B tiếp tục đọc trên fd N - nhưng giờ là socket của C.
Kết quả: dữ liệu đi nhầm đích, hoặc lỗi chỉ xuất hiện ở C. Quy ước đúng phải quy định B hoặc A - không thể cả hai - là chủ sở hữu fd N, và chỉ chủ sở hữu được close. [C-S31-005]

Trace tương tự cho mutex:
1. Luồng A giữ mutex M và đang cập nhật cấu trúc.
2. Luồng B gọi pthread_mutex_destroy(M).
3. Luồng A tiếp tục ghi rồi unlock - trên mutex đã bị destroy.
Đây là hành vi không xác định, không chỉ là lỗi logic. [C-S31-005]

Với Python, cùng một mẫu xuất hiện ở dạng with: context manager giành tài nguyên trong __enter__ và trả trong __exit__, nên thân with có thể raise mà không bỏ rơi tài nguyên. Khi lồng nhiều with, thứ tự trả vẫn là LIFO - khối trong cùng được trả trước - đúng như destructor của biến cục bộ. [C-S31-002]

## Sai lầm thường gặp
- Tin rằng garbage collector dọn được file descriptor: GC chỉ quản lý bộ nhớ còn reachable, không đảm bảo đóng tài nguyên phi bộ nhớ như fd. [C-S31-004] (chưa xác minh: đánh đổi GC/RAII, chưa được đối chiếu chéo.)
- Gọi close() lần nữa sau khi nhận lỗi: fd có thể đã được tái sử dụng, lần close thứ hai đóng nhầm tài nguyên của người khác. [C-S31-005]
- Destroy mutex khi còn luồng giữ hoặc dùng: hành vi không xác định, thường biểu hiện thành treo hoặc crash xa nơi gây lỗi. [C-S31-005]
- Đặt defer trong vòng lặp rồi tưởng nó chạy cuối mỗi vòng: defer chạy khi hàm bao quanh return, nên tài nguyên của cả vòng lặp chỉ được trả một lần ở cuối. [C-S31-002]
- Để hai thành phần cùng nghĩ mình sở hữu một tài nguyên mà không thống nhất ai close: mỗi bên có thể giải phóng khi bên kia còn dùng, dẫn tới double close hoặc close sớm. [C-S31-001]
- Tưởng rằng move là giải phóng ngay: move chỉ chuyển quyền sở hữu, tài nguyên vẫn sống tới khi owner mới ra khỏi scope. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: RAII được định nghĩa bởi cặp hành vi nào trong constructor và destructor?
2. Vận dụng: một hàm mở hai file rồi khóa mutex theo thứ tự file, file, mutex - thứ tự giải phóng đúng là gì và vì sao?
3. Nhớ lại: vì sao close() trên fd đang được luồng khác dùng lại nguy hiểm hơn một vùng nhớ bị free?
4. Vận dụng: thiết kế quy ước sở hữu cho một hàm nhận fd từ caller - ai chịu trách nhiệm close, và điều đó thay đổi thế nào ở nhánh lỗi?
5. Vận dụng: với một hàng đợi dùng mutex bảo vệ và một fd ghi log, thứ tự destroy/close nào đúng khi dừng dịch vụ, và vì sao?

## Đọc thêm
- Rust Book, What Is Ownership: https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html
- Go blog, Defer, Panic, and Recover: https://go.dev/blog/defer-panic-and-recover
- Python reference, Compound statements (with): https://docs.python.org/3/reference/compound_stmts.html
