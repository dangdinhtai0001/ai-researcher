# S35 — Vòng đời tài nguyên: acquire/release, RAII, refcount

<!-- drp-meta: profile=report kind=deep_dive -->

Sau các nhánh về bộ nhớ ảo, I/O và mạng, nhánh này quay lại câu hỏi nền mà mọi tài nguyên đều phải trả lời: ai chịu trách nhiệm trả nó về, và khi nào. Mỗi tài nguyên chương trình lấy từ kernel hay từ allocator đều đi theo một hợp đồng: acquire đúng một lần thì release đúng một lần, và với mutex POSIX cặp hàm tương ứng là `pthread_mutex_init` với `pthread_mutex_destroy`, trong khi hủy một mutex đang khóa hoặc đang được thread khác dùng là hành vi không xác định [C-S35-001]. Câu hỏi trung tâm của nhánh là làm sao giữ hợp đồng đó trên cả đường lỗi lẫn đường thành công; hai câu trả lời lớn nhất là gắn vòng đời tài nguyên vào phạm vi của một object (**RAII**) và gắn vào một bộ đếm tham chiếu (**Reference counting**). Ba bước phân tích tiếp theo: chỗ hợp đồng bị phá, nơi RAII buộc nó, và các kiểu hỏng của refcount.

## Câu hỏi của nhánh

Khi một hàm có nhiều đường thoát - return thường, return sớm ở nhánh lỗi, và ném exception - làm sao bảo đảm tài nguyên đã acquire được trả đúng một lần trên mọi đường, kể cả những đường không ai viết ra tường minh?

## Phân tích chi tiết

### Đường thoát nào dễ bỏ sót release nhất?

Đường lỗi là đường dễ bỏ sót nhất, vì mỗi return sớm thêm một chỗ phải nhớ release và mỗi exception thêm một chỗ không nhìn thấy được. Quản lý release thủ công vì thế rất dễ sai: quên release khi return sớm hoặc khi exception làm mutex còn khóa gây rò rỉ hoặc treo, còn free hai lần cùng một địa chỉ làm hỏng metadata của heap, có thể dẫn tới write-what-where và chạy mã tùy ý; dùng bộ nhớ sau khi free (use-after-free) cũng nguy hiểm tương tự [C-S35-017]. Điều này cho thấy vấn đề không nằm ở kỹ năng viết từng dòng mà ở số đường thoát phải quản lý.

Nguyên nhân của double free thường cụ thể hơn ta tưởng: nhánh xử lý lỗi hoặc ngoại lệ, hay nhầm lẫn bên nào chịu trách nhiệm giải phóng. CWE khuyến nghị gán con trỏ NULL ngay sau free, dùng static analysis, hoặc chọn ngôn ngữ quản lý bộ nhớ tự động [C-S35-018]. Như vậy quy ước ai giải phóng mơ hồ là gốc của cả rò rỉ lẫn double free, chứ không chỉ là một lời gọi bị quên.

Go minh họa cách ngôn ngữ buộc release vào đường thoát. `defer` đẩy một lời gọi vào danh sách chạy LIFO sau khi hàm return, kể cả khi panic, nên file luôn được đóng dù có nhiều return; ví dụ `CopyFile` cho thấy thiếu `defer src.Close` thì file nguồn rò rỉ khi `os.Create` lỗi [C-S35-006]. Nhưng defer không miễn phí: tham số của lời gọi được tính ngay tại chỗ defer được thực thi, các deferred call chạy LIFO, và chúng có thể đọc/ghi named return values nên có thể đổi kết quả trả về [C-S35-015]. Điều này cho thấy release tự động vẫn có ngữ nghĩa thời điểm cần hiểu: nếu một deferred call ghi đè named return value thì kết quả trả về đổi, nên release đúng chỗ chưa đủ mà còn phải đúng thời điểm.

### RAII buộc release vào chỗ nào?

RAII trả lời câu hỏi đường thoát bằng cách dời release khỏi các return và đặt vào destructor. RAII (hay SBRM) buộc vòng đời tài nguyên vào vòng đời object: constructor acquire và thiết lập invariant (ném exception nếu không được), destructor release và không bao giờ ném; nhờ vậy mọi đường ra khỏi scope, kể cả stack unwinding khi exception, đều trả tài nguyên theo thứ tự ngược với lúc lấy [C-S35-002]. Đây chính là điểm khác so với cặp `lock()`/`unlock()` thủ công: `std::lock_guard` giải phóng mutex cả khi `f()` ném exception lẫn khi return sớm, còn cặp thủ công thì giữ khóa ở cả hai trường hợp [C-S35-004].

Trong C thuần, không có destructor, kernel thay bằng nhãn `goto cleanup` hoặc cleanup helper gắn release vào scope của biến như `__free(...)` hay `guard()`; release chạy theo thứ tự LIFO của khai báo biến, và tài liệu kernel khuyến cáo không trộn goto với cleanup helper trong cùng một hàm [C-S35-005]. Điều này cho thấy RAII không phải đặc quyền của C++: điều kiện cốt lõi chỉ là ngôn ngữ phải biết chính xác scope kết thúc ở đâu và chạy release ở đó, dù đó là destructor hay một thuộc tính của biến.

Giới hạn của RAII nằm ngay trong định nghĩa của nó: RAII cho release tất định và bỏ được nhiều kiểm tra runtime nhờ invariant của class, nhưng không áp dụng được cho tài nguyên không acquire trước như thời gian CPU, băng thông mạng hay stack, vì constructor không thể bảo đảm tài nguyên còn suốt vòng đời object [C-S35-012]. Với tài nguyên acquire được, lựa chọn owner lại là một trục khác: COM khuyến nghị smart pointer thay `AddRef`/`Release` thủ công vì đếm tay dễ lỗi; `shared_ptr` tự động hóa việc đếm cho tài nguyên dùng chung, còn RAII một owner (`unique_ptr`) hợp khi không cần chia sẻ quyền sở hữu [C-S35-014]. Khi quyền sở hữu thực sự được chia sẻ, câu hỏi ai trả tài nguyên chuyển sang bộ đếm.

### Refcount sai gây rò rỉ hay use-after-free theo những cách nào?

Refcount gắn một bộ đếm vào object: chủ sở hữu mới làm bộ đếm tăng, mỗi lần trả làm giảm, và về 0 thì tài nguyên được giải phóng; Python biểu lộ qua `Py_INCREF`/`Py_DECREF`, Rust `Rc` dùng `Drop`, còn kref của Linux gọi release routine khi tham chiếu cuối bị trả [C-S35-003]. Bộ đếm này quan sát được trực tiếp: trace cho thấy `Rc::strong_count` đi 1 → 2 → 3 → 2 còn `shared_ptr::use_count` đi 1 → 2 → 1 [C-S35-008].

`shared_ptr` giữ một control block dùng chung chứa strong count, weak count, deleter và allocator; tài nguyên được giải phóng khi strong count về 0, còn control block chỉ được giải phóng khi weak count cũng về 0 [C-S35-009]. kref làm điều tương tự trong kernel: `kref_init` đặt bộ đếm bằng 1, `kref_get` phải gọi trước khi bàn giao con trỏ cho thread khác, `kref_put` gọi release routine khi về 0 và trả 1 nếu chính lời gọi đó giải phóng object [C-S35-010].

Vì mỗi acquire thêm một chủ sở hữu, lỗi refcount phổ biến nhất là lệch cặp get/put: mỗi acquire phải có đúng một put, nên ví dụ đi kèm có `kref_put` ở cả nhánh thành công lẫn nhánh lỗi vì bộ đếm đã tăng hai lần từ `kref_init` và `kref_get` [C-S35-007]. Thiếu put thì rò rỉ; thừa put thì use-after-free - hai triệu chứng đối xứng của cùng một lỗi đếm. Một lỗi khác là chu trình: `Rc<RefCell<...>>` trỏ vòng nhau làm `strong_count` không bao giờ về 0, và Rust coi memory leak là memory-safe nên không bảo đảm chống leak; muốn thu hồi phải phá vòng bằng `Weak` hoặc thiết kế lại ownership [C-S35-016]. Refcount còn có thể sai vì race hoặc tràn: `refcount_dec` có RELEASE ordering còn `atomic_dec` thì không, `refcount_inc_not_zero` chỉ bảo đảm control dependency khi thành công, và FreeBSD `refcount_release` chạy release fence trước khi trả true để destructor thấy mọi cập nhật trong vòng đời object [C-S35-019]. Như vậy cùng một bộ đếm có thể hỏng theo ba kiểu khác nhau - lệch đếm, chu trình, và memory ordering - và mỗi kiểu cần một cơ chế phòng vệ riêng.

### Vì sao refcount đơn thuần không đủ và các hệ bù bằng gì?

Ba kiểu hỏng trên cho thấy refcount không thể là cơ chế duy nhất. Python dùng refcount làm chính nhưng vẫn cần `gc` bổ sung, có thể tắt nếu chương trình không tạo chu trình, và collector phân thế hệ xử lý các object không thể giải phóng chỉ bằng đếm [C-S35-011]. Khác biệt với C++ và Rust nằm ở đó: Python có cycle collector chạy định kỳ theo thế hệ, còn `Rc`/`Arc` và `shared_ptr` không có cycle collector tích hợp nên chu trình phải phá bằng `Weak`/`weak_ptr` hoặc thiết kế ownership [C-S35-025].

Thu gom chu trình vẫn là chủ đề nghiên cứu mở: cycle collection được Bacon–Rajan công bố năm 2001, Python vẫn phải dùng `gc` bổ sung, còn Rust không tự động thu chu trình [C-S35-026]. Với dữ liệu read-mostly, RCU thay refcount bằng grace period: reader gần như không tốn thao tác đồng bộ, updater chờ mọi reader cũ xong rồi mới reclaim; refcount vẫn dùng kết hợp RCU cho tham chiếu dài hạn, và `kref_get_unless_zero` cho phép lookup dưới RCU [C-S35-027].

Đánh đổi tổng quát của refcount là nó cho phép nhiều owner và vòng đời động, đổi lại mỗi lần copy hay hủy handle phải cập nhật bộ đếm; `Rc` chỉ dùng cho kịch bản đơn luồng, còn `shared_ptr` được thiết kế để nhiều thread đọc/ghi các object `shared_ptr` khác nhau đồng thời [C-S35-013]. Trong môi trường free-threading, giới hạn này lộ rõ hơn: `Py_REFCNT` có thể không phản ánh số tham chiếu thật do immortal objects, và trên free-threaded build count bằng 1 không đủ kết luận object không bị thread khác truy cập, nên Python khuyến nghị `PyUnstable_Object_IsUniquelyReferenced` [C-S35-028]. Refcount vì thế là một thành phần trong hệ gồm cycle collector, RCU và API cho môi trường không có GIL.

### Ba hệ đặt vòng đời tài nguyên ở đâu trong kiến trúc của chúng?

So sánh ba hệ cho thấy vòng đời tài nguyên có thể nằm ở ba tầng khác nhau. Linux kernel dùng `kref`/`refcount_t` và không có destructor của ngôn ngữ, nên phải put thủ công hoặc dùng cleanup helper; Windows COM đếm theo từng interface pointer với luật `AddRef`/`Release` riêng và không giả định object dùng chung một counter cho mọi interface; FreeBSD `refcount(9)` là API thô, không tự đồng bộ hóa hay quản lý vòng đời object [C-S35-023]. Mức tự động hóa vì thế khác nhau: kernel tự viết, COM đặt luật ở tầng interface, BSD chỉ cung cấp primitive.

C++ `shared_ptr` đứng ở vị trí lai: nó tự động hóa cặp `AddRef`/`Release` kiểu COM cho một resource, nhưng khác COM ở chỗ mọi bản copy tới cùng resource chia sẻ một control block, còn COM đếm tham chiếu cho từng interface riêng [C-S35-024]. Điều này cho thấy mô hình đếm nào đúng phụ thuộc vào đơn vị sở hữu được chọn: một object hay một interface.

Trong hệ điều hành, quản lý tài nguyên khởi đầu bằng các cặp hàm tường minh như init/destroy hay open/close; Linux bổ sung kref (tài liệu dựa trên bài OLS 2004 của Kroah-Hartman) rồi cleanup helper theo scope, còn FreeBSD cung cấp `refcount(9)` từ 6.0 [C-S35-021]. Ở tầng ngôn ngữ, C++ đặt nền RAII với ý tưởng destructor thay cho finally, rồi các ngôn ngữ hiện đại rẽ nhánh: Go dùng defer, Python dùng refcount cộng gc, Rust dùng ownership với `Drop` và `Rc`/`Arc` khi cần chia sẻ [C-S35-022]. Nguồn gốc sâu hơn của refcount thường được kể từ 1960 với bài của Collins trên CACM, rồi deferred reference counting của Deutsch–Bobrow năm 1976 và cycle collection của Bacon–Rajan năm 2001 [C-S35-020] - chưa xác minh, vì chỉ có một nguồn T3 (CISS).

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách giữ hợp đồng acquire/release theo chủ thể chịu trách nhiệm, đường lỗi và rủi ro chính.

| Tiêu chí | Acquire/release thủ công | Goto cleanup / cleanup helper | RAII (destructor) | Refcount |
|---|---|---|---|---|
| Ai chịu trách nhiệm release | Lập trình viên ở từng đường thoát [C-S35-017] | Lập trình viên đặt nhãn, release chạy LIFO [C-S35-005] | Destructor khi scope kết thúc [C-S35-002] | Chủ sở hữu cuối cùng qua put [C-S35-003] |
| Đường lỗi và exception | Dễ bỏ sót [C-S35-017] | Gom về một nhãn [C-S35-005] | Tự động, kể cả stack unwinding [C-S35-002] | Đúng nếu mỗi acquire có đúng một put [C-S35-007] |
| Nhiều owner | Không hỗ trợ | Không hỗ trợ | Một owner mỗi object [C-S35-012] | Có, vòng đời động [C-S35-013] |
| Rủi ro chính | Quên release, double free, use-after-free [C-S35-017] | Trộn goto với cleanup trong cùng hàm [C-S35-005] | Không dùng được cho tài nguyên không acquire trước [C-S35-012] | Chu trình [C-S35-016] và memory ordering [C-S35-019] |

Tiêu chí quyết định là tài nguyên có bao nhiêu owner: một owner thì RAII là đủ và rẻ nhất; nhiều owner thì refcount mua được vòng đời động nhưng phải trả thuế chu trình và memory ordering [C-S35-013][C-S35-016].

## Cơ chế chi tiết

Những đường thoát nào dễ bỏ sót release? Return sớm ở nhánh lỗi và exception là hai đường dễ bỏ sót nhất: quên release làm mutex còn khóa gây treo, free hai lần hỏng heap [C-S35-017], còn lỗi thường bắt nguồn từ nhánh lỗi hoặc nhầm trách nhiệm giải phóng [C-S35-018].

RAII buộc release ở đâu? Vào destructor chạy khi scope kết thúc, nên mọi đường thoát kể cả stack unwinding đều được trả [C-S35-002]; `lock_guard` nhả mutex còn cặp lock/unlock thủ công thì không [C-S35-004], và kernel không có destructor thì dùng goto cleanup hoặc cleanup helper chạy LIFO [C-S35-005].

Refcount sai gây rò rỉ hoặc use-after-free thế nào? Mỗi acquire phải có đúng một put [C-S35-003]: thiếu put thì không bao giờ về 0 nên rò rỉ, thừa put thì giải phóng sớm nên use-after-free [C-S35-007]; chu trình [C-S35-016] và thiếu memory ordering [C-S35-019] là hai kiểu hỏng còn lại.

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất của cả ba cơ chế là ngữ nghĩa ẩn: release thủ công dễ sai ở nhánh lỗi [C-S35-017], refcount có thể hỏng vì lệch đếm [C-S35-007], chu trình [C-S35-016] hoặc memory ordering [C-S35-019], và defer của Go có thể đổi named return value [C-S35-015]. Về bằng chứng, nhiều claim trong section chỉ dựa một nguồn: mốc lịch sử refcount [C-S35-020] chưa xác minh vì chỉ có nguồn T3 duy nhất, mô tả kref/cleanup của kernel [C-S35-005] và kết hợp RCU với refcount [C-S35-027] cũng chỉ có một nguồn độc lập, nên các chi tiết đó nên được kiểm chứng trước khi dùng làm quyết định thiết kế. Rủi ro thực tế nhất khi triển khai là chọn refcount cho cấu trúc có chu trình - Python phải bù bằng gc [C-S35-011], còn Rust không thu được chu trình [C-S35-016]. Cuối cùng, trên môi trường free-threading, đọc bộ đếm không còn đủ tin cậy [C-S35-028], nên mọi giả định dựa trên count bằng 1 cần được xem lại.

## Điều chỉnh nhận thức

Trước nhánh này, dễ nghĩ release là việc xảy ra ở cuối hàm và refcount là quản lý bộ nhớ tự động. Bằng chứng cho thấy release phải gắn với mọi đường thoát [C-S35-002][C-S35-004], rằng RAII không phải đặc quyền của C++ mà kernel cũng mô phỏng bằng cleanup helper [C-S35-005], và rằng refcount chỉ giải phóng đúng một lần: nó không thu được chu trình [C-S35-016], không tự bảo đảm memory ordering [C-S35-019], và trong free-threaded build còn không phản ánh số tham chiếu thật [C-S35-028]. Câu hỏi còn mở: thu gom chu trình trong hệ refcount vẫn là chủ đề nghiên cứu [C-S35-026], và cách chia trách nhiệm giữa refcount, RCU và collector cho từng workload vẫn chưa được chốt.
