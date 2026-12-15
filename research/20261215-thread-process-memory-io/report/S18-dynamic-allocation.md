# S18 — Cấp phát động và phân mảnh bộ nhớ

## Mục tiêu học

- Giải thích được sự khác nhau giữa phân mảnh nội bộ và phân mảnh ngoài bằng ví dụ cụ thể.
- Mô tả được chu trình split/coalesce của allocator free-list và các biến thể binning trong glibc.
- Chẩn đoán được ba lỗi kinh điển của cấp phát động: double free, dùng sau free và tràn heap.

## Tiền đề

- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.

## Trực giác

Hãy hình dung bộ nhớ như một bãi đỗ xe dài. Cấp phát động là việc tài xế đến xin một chỗ trống bất kỳ lúc nào và trả lại khi đi: người quản bãi phải tìm chỗ vừa đủ, cắt bớt chỗ thừa, và khi ai đó trả chỗ thì gộp các chỗ trống cạnh nhau thành một khoảng lớn hơn. Phân mảnh nội bộ là chiếc xe nhỏ đỗ trong ô lớn hơn mức cần: chỗ thừa nằm ngay trong chỗ đã cấp. Phân mảnh ngoài là bãi còn tổng cộng nhiều chỗ trống nhưng rải rác, không chỗ nào đủ dài cho một xe tải. Cả hai đều làm giảm dung lượng hữu dụng mà không có byte nào biến mất. Điều đáng nhớ là hai loại phân mảnh cần hai thước đo khác nhau: một bên đo trên từng chunk đã cấp, một bên đo trên toàn bộ các mảnh trống.

## Cơ chế chi tiết

Cấp phát động là việc chương trình xin và trả bộ nhớ trong lúc chạy (malloc/free trên heap), khác với stack được cấp tự động theo lời gọi hàm; heap là đoạn dữ liệu mở rộng qua brk/sbrk hoặc các vùng mmap [C-S18-001]. Vì kích thước yêu cầu chỉ biết lúc chạy, allocator phải quản lý một kho bộ nhớ hỗn hợp: cấp, thu hồi và tái sử dụng các khối có kích thước khác nhau.

Hai loại phân mảnh giải thích vì sao kho đó hao hụt dần. Internal fragmentation là phần không gian dư nằm bên trong chunk đã cấp (do header, alignment hoặc chia khối lũy thừa hai), còn external fragmentation là free space bị chia thành nhiều mảnh rời rạc: tổng đủ lớn nhưng không mảnh nào đủ lớn liên tục cho yêu cầu [C-S18-002]. Phân mảnh nội bộ đo được ngay trên từng chunk; phân mảnh ngoài chỉ lộ ra khi một yêu cầu hợp lý bị từ chối dù tổng chỗ trống còn nhiều. malloc_usable_size() trả về kích thước khả dụng có thể lớn hơn kích thước yêu cầu do chi tiết cài đặt allocator, và giá trị này chỉ dùng cho chẩn đoán/thống kê: bằng chứng trực tiếp cho phân mảnh nội bộ phía người dùng [C-S18-003] (chưa xác minh: chỉ có một nguồn T1).

Cơ chế nền của allocator user-space là free list. Allocator giữ free list các chunk rảnh; khi cấp phát, nó tìm chunk đủ lớn và split phần dư, khi giải phóng thì đưa chunk trở lại danh sách và coalesce với các chunk kề để chống phân mảnh ngoài [C-S18-004]. Split trả lại phần thừa cho cộng đồng, coalesce hàn các mảnh kề nhau lại; thiếu coalesce, bộ nhớ sẽ vỡ vụn dù mọi thao tác free đều đúng.

glibc malloc thêm nhiều tầng tối ưu trên nền đó: fastbins cho các block cùng kích thước nhỏ (không merge ngay để cấp phát nhanh, cấu hình qua M_MXFAST), arena riêng cho từng nhóm luồng và ngưỡng mmap động (M_MMAP_THRESHOLD) để chuyển block lớn sang mmap thay vì mở rộng heap bằng sbrk [C-S18-005]. Các tầng này đánh đổi bộ nhớ lấy tốc độ: fastbins giữ mảnh nhỏ chưa gộp, arena giảm tranh chấp khóa giữa các luồng, còn ngưỡng mmap tránh việc một block lớn chiếm chỗ trong heap mãi mãi. Để nhìn thay vì đoán, malloc_info() xuất trạng thái allocator dưới dạng XML (các heap/arena, fast và rest totals, system current/max, aspace), cho phép quan sát phân mảnh thực tế của từng arena [C-S18-006] (chưa xác minh: chỉ có một nguồn T1).

Phía kernel có kiến trúc khác hẳn vì đối tượng cấp phát đa dạng và nhạy cảm hơn. Ở kernel, slab allocator quản lý các object cache cùng kích thước (segregated free list), lấy slab từ page/buddy allocator khi thiếu và trả lại khi slab rỗng; kmalloc phục vụ cấp phát nhỏ còn vmalloc cho vùng liên tục ảo không cần liên tục vật lý [C-S18-007] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Nói cách khác, user-space allocator đối mặt với yêu cầu kích thước tùy ý, còn kernel biết trước các loại object và tối ưu theo từng loại.

Các chính sách chọn chunk là nơi phân mảnh ngoài sinh ra hoặc bị kìm lại. Ví dụ OSTEP với free list [10, 30, 20] và yêu cầu 15: best fit chọn 20 và để lại mảnh 5 (mảnh nhỏ khó dùng), worst fit chọn 30 để lại 15, first fit cũng chọn 30 nhưng dừng tìm sớm hơn; chuỗi cấp phát xen kẽ nhỏ/lớn vì vậy sinh nhiều mảnh nhỏ rời rạc [C-S18-008] (chưa xác minh: chỉ có một nguồn T1). Best fit giảm lãng phí bằng cách chọn chunk nhỏ nhất đủ lớn nhưng phải duyệt toàn bộ free list; first fit nhanh hơn vì dừng ở chunk đầu phù hợp nhưng có thể làm ô nhiễm đầu danh sách bằng các mảnh nhỏ, nên thường kết hợp free list sắp theo địa chỉ để coalesce dễ hơn [C-S18-009] (chưa xác minh: chỉ có một nguồn T1).

Ở tầng thấp hơn, buddy allocator đạt tốc độ và coalescing đơn giản (chia đôi theo lũy thừa 2, buddy chỉ khác một bit địa chỉ) nhưng trả giá bằng phân mảnh nội bộ vì chỉ cấp khối lũy thừa hai; segregated/slab nhanh cho các object hot và giảm phân mảnh theo kích thước nhưng phải quyết định bao nhiêu bộ nhớ dành cho từng pool [C-S18-010] (chưa xác minh: hai nguồn T1). Ràng buộc alignment cũng là một nguồn phân mảnh nội bộ có chủ đích: posix_memalign() trả về địa chỉ là bội số của alignment (lũy thừa hai, bội số sizeof(void*)), nên block cấp thực tế có thể lớn hơn yêu cầu [C-S18-011] (chưa xác minh: chỉ có một nguồn T1).

Ba lỗi kinh điển của cấp phát động đều liên quan tới metadata. free() trên con trỏ không do malloc cấp hoặc đã được free trước đó là undefined behavior; dùng con trỏ sau khi free (dangling pointer) có thể crash hoặc ghi đè dữ liệu hợp lệ vì vùng nhớ đã được tái cấp cho đối tượng khác [C-S18-012]. Buffer overflow trên heap (cấp thiếu một byte rồi strcpy) ghi quá cuối chunk, có thể phá header/metadata của chunk kế và là nguồn nhiều lỗ hổng bảo mật; header thường chứa size và magic để allocator kiểm tra [C-S18-013]. Vì metadata nằm ngay cạnh dữ liệu, một lần ghi lố một byte có thể biến lần malloc tiếp theo thành con trỏ tùy ý.

glibc có các kiểm tra tùy chọn hỗ trợ dò các lỗi này: M_CHECK_ACTION quyết định in thông báo hoặc abort khi phát hiện lỗi như double free, mcheck() cài hook kiểm tra tính nhất quán của heap và báo các trạng thái MCHECK_HEAD/MCHECK_TAIL/MCHECK_FREE; các công cụ này không phát hiện mọi lỗi [C-S18-014] (chưa xác minh: chỉ có một nguồn T1).

Lịch sử allocator là lịch sử các đánh đổi tốc độ, không gian và khả năng mở rộng. OSTEP mô tả tiến hóa từ allocator free-list cơ bản (split/coalesce, first/best/worst fit) sang segregated lists kiểu slab của Bonwick, buddy allocator, rồi các cấu trúc cây cân bằng và allocator cho máy nhiều CPU (Hoard, Berger et al.) [C-S18-015] (chưa xác minh: chỉ có một nguồn T1). Trong glibc hiện đại, allocator tạo thêm arena khi phát hiện tranh chấp mutex, và chiến lược per-thread pool tương tự jemalloc/tcmalloc được ghi nhận là hướng tối ưu khi contention cao [C-S18-016] (chưa xác minh: chỉ có một nguồn T1). So sánh hai kiến trúc chính: buddy allocator quản lý bộ nhớ vật lý theo khối lũy thừa hai với coalesce đệ quy theo buddy, đơn giản và nhanh nhưng lãng phí do phân mảnh nội bộ; slab allocator xây trên các trang đó để phục vụ object nhỏ cùng kích thước, cấp phát O(1) theo cache và giữ object ở trạng thái đã khởi tạo, nhưng bị giới hạn theo từng loại cache [C-S18-017] (chưa xác minh: hai nguồn T1).

Hai hướng còn mở nhắm vào an toàn bộ nhớ. MTE trên arm64 gắn 4-bit tag cho mỗi 16-byte granule, so logical tag (bits 59-56 của địa chỉ) với allocation tag khi truy cập, và có các chế độ sync/async/asym báo SIGSEGV; giới hạn còn mở gồm không có match-all tag cho user, kernel không kiểm tra mọi truy cập phụ thuộc chế độ, và tag có thể bị xóa bởi MADV_DONTNEED/MADV_FREE [C-S18-018] (chưa xác minh: chỉ có một nguồn T1). Page Table Check là cơ chế hardening tùy chọn phát hiện double mapping (ví dụ anonymous trang read/write được map hai lần) và crash kernel ngay khi phát hiện, nhưng có chi phí hiệu năng/bộ nhớ nên mặc định tắt: đảm bảo an toàn bộ nhớ hiện vẫn là các lớp kiểm tra bổ sung có đánh đổi [C-S18-019] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Xét free list gồm ba chunk kích thước 10, 30, 20 (theo thứ tự trong danh sách) và một yêu cầu cấp 15. Ba chính sách cho ba kết quả:

```
free list: [10] -> [30] -> [20], request = 15

best fit : duyệt hết, chọn 20  -> còn mảnh 5   (khó tái sử dụng)
worst fit: duyệt hết, chọn 30  -> còn mảnh 15  (vừa cho yêu cầu sau)
first fit: dừng sớm, chọn 30  -> còn mảnh 15  (nhanh, nhưng đầu list dễ nhiễm mảnh nhỏ)
```

Sau nhiều vòng cấp phát xen kẽ nhỏ và lớn, danh sách sẽ đầy mảnh 5, 3, 7 rời rạc: tổng chỗ trống có thể đủ cho một yêu cầu 20 nhưng không mảnh nào đủ lớn liên tục, đúng định nghĩa phân mảnh ngoài [C-S18-002]. Nếu allocator coalesce các mảnh kề sau mỗi lần free, ba mảnh rời rạc có thể nhập lại thành một khoảng lớn [C-S18-004]. Điểm mấu chốt là chất lượng của danh sách phụ thuộc lịch sử: cùng một tập chunk rảnh, thứ tự và cách gộp quyết định yêu cầu tiếp theo thành công hay thất bại. Đó cũng là lý do các allocator thực tế giữ nhiều bin theo kích thước thay vì một danh sách duy nhất [C-S18-005].

Một bài tập đối chiếu: giả sử chương trình cấp 1000 block 24 byte rồi free xen kẽ các block chẵn. malloc_usable_size() trên mỗi block sẽ trả về nhiều hơn 24 do alignment và header, phần dư đó là phân mảnh nội bộ [C-S18-003] (chưa xác minh: chỉ có một nguồn T1). Nếu sau đó xin một block 64 byte và allocator không gộp được các block lẻ, yêu cầu có thể thất bại dù tổng số block đã free là hàng trăm: đó là phân mảnh ngoài [C-S18-002]. Bài tập này cho thấy hai loại phân mảnh có thể cùng tồn tại và phải đo bằng hai thước khác nhau. Một cách kiểm tra khác là theo dõi thời gian: nếu chương trình chậm dần và RSS tăng trong khi số đối tượng sống không đổi, nhiều khả năng allocator đang giữ các mảnh không gộp được thay vì rò rỉ thật.

## Sai lầm thường gặp

- free hai lần cùng một con trỏ hoặc free con trỏ không do malloc cấp: undefined behavior, thường biểu hiện muộn ở lần malloc kế tiếp [C-S18-012].
- Dùng con trỏ sau khi free: vùng nhớ có thể đã được tái cấp, nên ghi qua nó sẽ phá dữ liệu của đối tượng mới [C-S18-012].
- Cấp thiếu một byte rồi strcpy: tràn sang header chunk kế và làm hỏng metadata của allocator [C-S18-013].
- Kết luận rò rỉ bộ nhớ chỉ dựa vào RSS tăng: RSS tăng có thể là phân mảnh hoặc arena phình ra, cần đối chiếu malloc_info() trước khi kết luận [C-S18-006] (chưa xác minh: chỉ có một nguồn T1).
- Tin rằng allocator trả đúng kích thước đã xin: usable size thường lớn hơn, và phần dư đó là phân mảnh nội bộ [C-S18-003] (chưa xác minh: chỉ có một nguồn T1).
- Đo phân mảnh ngoài bằng tổng free space: con số tổng không cho biết mảnh liên tục lớn nhất, mà chính nó mới quyết định yêu cầu lớn có thành công hay không [C-S18-002].

## Tự kiểm tra

1. Nhớ lại: Phân biệt phân mảnh nội bộ và phân mảnh ngoài. (Đáp án: nội bộ là chỗ dư bên trong chunk đã cấp; ngoài là free space rời rạc, tổng đủ nhưng không mảnh liên tục nào đủ.)
2. Vận dụng: Với free list [8, 12, 20] và yêu cầu 10, best fit chọn chunk nào và để lại bao nhiêu? (Đáp án: chọn 12, còn mảnh 2.)
3. Nhớ lại: Split và coalesce làm gì trong allocator free-list? (Đáp án: split cắt phần thừa khi cấp; coalesce gộp chunk kề khi free để chống phân mảnh ngoài.)
4. Vận dụng: Một chương trình crash trong malloc lần sau dù không gọi hàm lạ. Kể hai nguyên nhân khả dĩ liên quan metadata. (Đáp án: double free hoặc tràn heap ghi đè header chunk kế.)

## Đọc thêm

- OSTEP, Free Space Management: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf
- OSTEP, Memory API: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf
- man-pages, malloc(3): https://man7.org/linux/man-pages/man3/malloc.3.html
- Linux kernel docs, Slab allocator: https://docs.kernel.org/mm/slab.html
