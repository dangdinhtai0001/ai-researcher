# S23 — mmap, bộ nhớ chia sẻ và copy-on-write

## Mục tiêu học
- Áp dụng được mmap để ánh xạ tệp hoặc vùng anonymous và chọn đúng MAP_SHARED hay MAP_PRIVATE.
- Giải thích được cách copy-on-write chia sẻ trang giữa các tiến trình sau fork.
- Phân biệt được các mô hình shared memory và nhận diện được các lỗi biên liên quan.

## Tiền đề
- S03 — Process API: tạo, thay thế và thu hồi tiến trình: Giải thích được ngữ nghĩa của fork, exec, wait; SIGCHLD và thu hồi zombie/orphan.
- S19 — Paging, bảng trang và TLB: Phân tích được lợi ích của bảng trang nhiều cấp và vai trò của TLB trong chuyển địa chỉ.

## Trực giác
Hãy hình dung bộ nhớ ảo như một bảng mục lục trong sổ tay, còn các trang vật lý như những tờ giấy thật. mmap là thao tác ghi vào mục lục: bạn trỏ một dải địa chỉ vào một tệp hoặc một vùng nhớ, và bảng mục lục sẽ kéo tờ giấy tương ứng vào khi cần. Bạn bè cùng đọc chung một cuốn sổ nếu chúng cùng trỏ tới một tờ giấy - đó là shared memory. Copy-on-write tinh tế hơn: nhiều người cùng trỏ tới một tờ giấy cho đến khi ai đó muốn viết lên đó; lúc ấy người đó được phát một tờ giấy mới, chép lại nội dung, rồi mới viết. Nhờ vậy, chia sẻ là mặc định và chi phí sao chép chỉ xuất hiện khi thực sự cần ghi.

## Cơ chế chi tiết

*Ba định nghĩa.* mmap ánh xạ tệp/thiết bị hoặc vùng anonymous vào không gian địa chỉ; shared memory là vùng nhiều tiến trình cùng ánh xạ thấy chung nội dung; copy-on-write chia sẻ trang vật lý cho đến khi một bên ghi thì mới sao chép [C-S23-001]. Ba khái niệm này thường đi cùng nhau nhưng không đồng nhất: mmap là cơ chế ánh xạ, shared memory là kết quả chia sẻ, còn COW là chính sách trì hoãn sao chép. Một ánh xạ có thể là MAP_SHARED (chia sẻ thật) hoặc MAP_PRIVATE (COW), nên cùng một API mà hành vi rất khác.

*COW sau fork.* Sau fork, trang được chia sẻ read-only giữa cha và con; khi một bên ghi, page fault xảy ra, kernel cấp trang mới, sao nội dung và mở quyền ghi - nhờ COW, chi phí ban đầu của fork chỉ là nhân bảng trang và tạo task_struct [C-S23-003]. Đây là lý do fork rẻ hơn nhiều so với việc sao chép toàn bộ không gian địa chỉ ngay lập tức, và cũng là lý do một tiến trình con chỉ tốn thêm bộ nhớ khi nó thực sự ghi. Với các chương trình kiểu fork rồi exec ngay sau đó, gần như toàn bộ phần sao chép này còn bị bỏ qua.

*MAP_SHARED và MAP_PRIVATE.* Với file mmap: MAP_SHARED khiến thay đổi thấy được bởi tiến trình khác và ghi xuống tệp (dùng msync để kiểm soát thời điểm, MS_SYNC chờ hoàn tất); MAP_PRIVATE tạo bản sao copy-on-write - thay đổi không lan sang tiến trình khác và không ghi vào tệp [C-S23-004]. Chọn sai cờ này là nguồn gốc của nhiều bug khó tìm: dữ liệu tưởng đã ghi vào tệp nhưng thực ra chỉ nằm trong bản sao riêng, hoặc ngược lại, thay đổi tình cờ lan sang tiến trình khác. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*mmap so với read/write.* mmap tránh copy kernel sang user và cho truy cập ngẫu nhiên theo trang lười, nhưng phải chịu page fault, SIGBUS khi tệp co lại và khó kiểm soát writeback; DAX loại bỏ cả bản sao page cache khi ánh xạ trực tiếp thiết bị lưu trữ. Với tệp lớn, mmap giảm copy nhưng tăng áp lực trang và độ phức tạp xử lý lỗi [C-S23-006]. Đánh đổi này không có câu trả lời chung: với truy cập ngẫu nhiên trên tệp lớn, mmap thường thắng nhờ tránh copy; với đọc tuần tự một lần, read/write lại đơn giản hơn vì không tạo thêm ánh xạ và không cần xử lý SIGBUS.

*SIGBUS khi tệp co lại.* Nếu tệp bị cắt ngắn khi đang mmap, truy cập trang nằm ngoài kích thước mới gây SIGBUS (không phải SIGSEGV); tương tự với shared memory bị peer thu nhỏ. Cần giữ kích thước ổn định hoặc cài handler SIGBUS [C-S23-007]. Chi tiết đáng nhớ là loại signal: SIGSEGV gợi ý lỗi lập trình, còn SIGBUS ở đây là lỗi kích thước tệp - hai nguyên nhân khác nhau cần hai cách xử lý khác nhau. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các mô hình shared memory.* mmap có gốc SVr4/4.4BSD và được POSIX chuẩn hóa (POSIX.1-2024); song song tồn tại hai mô hình shared memory: System V (shmget/shmat) và POSIX (shm_open + mmap trên tmpfs) [C-S23-008]. System V shm (shmget) và POSIX shm (shm_open trên tmpfs) đều cung cấp vùng nhớ chia sẻ cho các tiến trình không liên hệ; mmap MAP_SHARED trên fd (shm object, memfd, tệp tmpfs) là cơ chế mapping chung bên dưới, khác nhau chủ yếu ở API tên, quyền và vòng đời [C-S23-009]. Hiểu lớp dưới này giúp chuyển đổi giữa hai API mà không phải học lại mô hình bộ nhớ. Hai nhận định trên chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*KSM.* KSM quét các vùng MADV_MERGEABLE, hợp nhất trang giống nhau thành một trang write-protected chia sẻ và copy khi có ghi - một dạng COW ở mức trang; đây là cách tiết kiệm bộ nhớ cho nhiều tiến trình dùng chung dữ liệu giống nhau [C-S23-002]. Khác với COW sau fork - vốn chia sẻ vì quan hệ cha con - KSM chia sẻ vì nội dung giống nhau, bất kể tiến trình nào. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Quan sát.* mincore() trả snapshot trang nào của mapping đang resident trong RAM, giúp đo hiệu quả mmap trước khi đọc dữ liệu [C-S23-005]. Đây là công cụ đơn giản để phân biệt ánh xạ đang thực sự được nạp với ánh xạ mới chỉ được khai báo. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* DAX ánh xạ trực tiếp thiết bị lưu trữ nhưng còn hạn chế (get_user_pages, RDMA, sendfile không hoạt động khi không có struct page; không chạy trên kiến trúc cache virtually mapped), và xử lý page fault an toàn (SIGBUS do lỗi media, userfaultfd cần đặc quyền) vẫn phức tạp [C-S23-010]. Nói cách khác, mmap đẹp về mặt mô hình nhưng phần khó nằm ở các trường hợp biên: thiết bị lạ, tệp co lại, lỗi media. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Ví dụ

Ví dụ 1 - trace COW sau fork. Giả sử tiến trình cha có trang vật lý F chứa biến x:

| Bước | Hành động | Trạng thái trang của x |
|---|---|---|
| 1 | cha ghi x = 1 | F thuộc cha, quyền ghi |
| 2 | fork() | F được chia sẻ read-only cho cha và con [C-S23-003] |
| 3 | con đọc x | vẫn là F, không sao chép |
| 4 | con ghi x = 2 | page fault, kernel cấp F' mới, sao nội dung F, mở quyền ghi [C-S23-003] |
| 5 | cha đọc x | vẫn thấy 1 trong F; con thấy 2 trong F' |

Điểm cần nhớ: sau bước 4, hai tiến trình không còn chia sẻ trang đó nữa, nhưng các trang chưa ghi vẫn tiếp tục được chia sẻ. Đó là lý do COW vừa tiết kiệm bộ nhớ vừa trong suốt với lập trình viên.

Ví dụ 2 - cùng một tệp, hai cờ khác nhau:

| Cờ | Thay đổi thấy bởi tiến trình khác | Ghi xuống tệp |
|---|---|---|
| MAP_SHARED | có | có (msync để kiểm soát thời điểm) [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập) |
| MAP_PRIVATE | không | không - bản sao COW [C-S23-004] |

Bảng này là công cụ chọn nhanh: nếu dữ liệu phải chia sẻ giữa các tiến trình hoặc bền xuống tệp, dùng MAP_SHARED; nếu chỉ cần một bản làm việc riêng, dùng MAP_PRIVATE. Cả hai dòng đều dựa trên nhận định chưa xác minh về ngữ nghĩa cờ.

Ví dụ 3 - quan sát tiết kiệm bộ nhớ. Một chương trình chạy nhiều worker giống nhau có thể đánh dấu các vùng dữ liệu chỉ đọc bằng MADV_MERGEABLE để KSM hợp nhất các trang giống hệt nhau [C-S23-002], rồi dùng mincore() để kiểm tra trang nào đang resident trước và sau khi hợp nhất [C-S23-005]. Nếu số trang resident giảm sau khi bật KSM, tiết kiệm là thật; nếu không, các vùng có thể đã khác nội dung. Quy trình này dựa trên các cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Cho rằng fork sao chép ngay toàn bộ bộ nhớ: nhờ COW, chi phí ban đầu chỉ là nhân bảng trang và tạo task_struct [C-S23-003].
- Dùng MAP_PRIVATE rồi mong thay đổi được ghi xuống tệp hoặc thấy bởi tiến trình khác [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Bắt SIGSEGV khi tệp bị cắt ngắn trong lúc mmap: sự kiện đúng là SIGBUS, không phải SIGSEGV [C-S23-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Coi shmget và shm_open là hai thế giới tách biệt: bên dưới chúng cùng dựa trên ánh xạ vùng nhớ chia sẻ qua fd [C-S23-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Quên msync khi cần dữ liệu MAP_SHARED bền xuống tệp tại một thời điểm xác định [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Dùng mmap cho mọi tệp lớn mà bỏ qua áp lực trang và độ phức tạp xử lý lỗi: mmap giảm copy nhưng không miễn phí [C-S23-006].

## Tự kiểm tra
1. Nhớ lại: Sau fork, quyền của trang chung là gì và điều gì xảy ra khi một bên ghi? (xem mục COW sau fork)
2. Vận dụng: Bạn cần hai tiến trình cùng thấy cập nhật của nhau qua một tệp. Chọn MAP_SHARED hay MAP_PRIVATE, và dùng thêm lời gọi nào để kiểm soát thời điểm ghi? (xem mục MAP_SHARED và MAP_PRIVATE)
3. Nhớ lại / Vận dụng: Vì sao truy cập trang ngoài kích thước mới của tệp đang mmap gây SIGBUS chứ không phải SIGSEGV? (xem mục SIGBUS khi tệp co lại)
4. Vận dụng: Khi nào mmap không rõ ràng là lựa chọn tốt hơn read/write cho tệp lớn? (xem mục mmap so với read/write)

## Đọc thêm
- mmap(2) — https://man7.org/linux/man-pages/man2/mmap.2.html
- fork(2) — https://man7.org/linux/man-pages/man2/fork.2.html
- shm_open(3) — https://man7.org/linux/man-pages/man3/shm_open.3.html
