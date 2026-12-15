# S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ

## Mục tiêu học

- Mô tả được các vùng của không gian địa chỉ và loại dữ liệu nào sống ở vùng nào.
- Đọc được một dòng của /proc/pid/maps và giải thích ý nghĩa từng trường.
- Phân tích được cách exec dựng lại bố cục địa chỉ, và vì sao bố cục đó khác nhau giữa 32-bit và 64-bit.

## Tiền đề

- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác

Hãy hình dung không gian địa chỉ như một khu phố được quy hoạch: mỗi dãy nhà là một vùng với chức năng riêng. Dãy cửa hàng chỉ đọc là phần mã lệnh; kho hàng mở rộng dần là heap; ban công mọc ngược xuống là stack; các lô đất thuê thêm nằm rải rác là vùng ánh xạ của thư viện và file. Số nhà thì liên tục từ đầu đến cuối phố, nhưng các tòa nhà thật có thể nằm rời rạc trên bản đồ vật lý. Chính vì thế mới cần một lớp dịch địa chỉ để chương trình cứ dùng số nhà liền mạch mà không phải biết vị trí thật của từng tòa.

## Cơ chế chi tiết

Không gian địa chỉ là góc nhìn bộ nhớ của chương trình đang chạy, chứa code (text), stack (biến cục bộ, tham số, địa chỉ trả về) và heap (bộ nhớ cấp phát động), cùng các vùng khác như dữ liệu tĩnh; mọi địa chỉ chương trình người dùng nhìn thấy đều là địa chỉ ảo [C-S17-001]. Điều này đúng kể cả khi chương trình in ra một con trỏ: con số đó là chỉ số trong không gian địa chỉ ảo, không phải vị trí trong RAM vật lý.

Trên Linux, /proc/pid/maps liệt kê từng vùng bộ nhớ đã ánh xạ với địa chỉ bắt đầu-kết thúc, quyền đọc/ghi/thực thi/chia sẻ, offset, thiết bị, inode và tên đường dẫn; các pseudo-path gồm [stack] cho stack của main thread, [stack:tid] cho stack của luồng (đã bỏ từ Linux 4.5), [heap], [vdso] và [anon:name] [C-S17-002]. Đây là cửa sổ quan sát trực tiếp nhất vào không gian địa chỉ: mỗi dòng là một dải liên tục có cùng thuộc tính, và tập hợp các dòng chính là bản đồ khu phố nói trên.

Bố cục đó không phải sinh ra từ hư không mà do exec dựng lại. execve() thay chương trình đang chạy bằng chương trình mới và khởi tạo mới stack, heap và các đoạn data (khởi tạo và chưa khởi tạo), đồng thời không giữ lại các memory mapping cũ; với ELF động, interpreter trong PT_INTERP (thường là ld-linux) được dùng để nạp các shared object cần thiết [C-S17-003]. Nói cách khác, exec là thao tác phá và xây lại toàn bộ khu phố, chỉ giữ lại những gì kernel thiết lập cho chương trình mới.

Phần xây đó dựa trên mô tả của file thực thi. File ELF mô tả các đoạn nạp được bằng PT_LOAD với p_vaddr, p_memsz, p_flags (PF_R/PF_W/PF_X); kernel dùng các mô tả này để dựng các VMA, mỗi VMA là một dải địa chỉ ảo liên tục có cùng thuộc tính, được quản lý trong mm_struct chia sẻ giữa các luồng [C-S17-004]. Vì mm_struct dùng chung giữa các luồng trong cùng tiến trình, mọi luồng nhìn thấy cùng một bản đồ địa chỉ; thứ khác nhau giữa các luồng chỉ là stack riêng và trạng thái thực thi.

Heap không được cấp trọn khi exec: brk()/sbrk() dịch chuyển program break, điểm kết thúc đoạn dữ liệu, để mở rộng hoặc thu hẹp heap; các vùng mmap và vùng của thư viện được đặt riêng trong không gian 64-bit thay vì chen giữa stack và heap như mô hình 32-bit cổ điển [C-S17-005]. Đây là điểm hay bị hiểu nhầm: hình ảnh kinh điển với heap mọc lên và stack mọc xuống gặp nhau ở giữa chỉ còn đúng một phần; trên 64-bit, thư viện và mmap chiếm những khoảng riêng, còn khoảng trống giữa stack và heap chủ yếu để heap lớn dần.

Đánh đổi cốt lõi của mô hình này là địa chỉ ảo liên tục cho chương trình dùng con trỏ và mảng một cách tự nhiên, che giấu việc các trang thật có thể nằm rời rạc trong bộ nhớ vật lý; đổi lại OS và phần cứng phải dịch mỗi truy cập qua bảng trang/TLB, tốn chi phí không gian và thời gian [C-S17-007] (chưa xác minh: chỉ có một nguồn T1). Cùng đánh đổi đó hiện ra ở mức API với mmap(): ánh xạ file vào không gian địa chỉ tránh copy dữ liệu, nhưng bố cục vùng ánh xạ có thể thay đổi giữa các phiên bản Linux/libc, nên dùng MAP_FIXED là nguy hiểm và nên thay bằng MAP_FIXED_NOREPLACE [C-S17-008] (chưa xác minh: chỉ có một nguồn T1).

Hai cơ chế bảo vệ của vùng nhớ đáng nhớ vì chúng giải thích nhiều lỗi thực tế. Stack tăng tự động khi chạm trang guard dưới mapping với MAP_GROWSDOWN, nhưng khi mapping đã chạm mapping thấp hơn thì truy cập guard page gây SIGSEGV; giới hạn kích thước tham số/stack còn chịu ràng buộc RLIMIT_STACK [C-S17-009] (chưa xác minh: chỉ có một nguồn T1). Sau munmap(), mọi tham chiếu tới địa chỉ trong dải đã gỡ là tham chiếu bộ nhớ không hợp lệ (SIGSEGV); mprotect() đổi quyền truy cập của trang nên truy cập trái quyền cũng sinh SIGSEGV, đây là cơ chế nền của lỗi use-after-free/tràn vùng [C-S17-010] (chưa xác minh: hai nguồn T1 nhưng chưa kiểm chứng độc lập).

Bố cục hiện đại là kết quả của một chặng lịch sử thiết kế dài. Câu hỏi thiết kế ban đầu rất cụ thể: đặt code, stack và heap ở đâu để không lãng phí khoảng trống giữa hai đầu mọc ngược nhau? OSTEP kể lại đường đi: máy đầu tiên chạy chương trình ở địa chỉ vật lý; multiprogramming/time-sharing đặt nhiều tiến trình trong bộ nhớ; base/bounds rồi segmentation giải quyết việc đặt từng đoạn code/stack/heap ở nơi khác nhau; paging tiếp đó chia không gian thành khối cố định để tránh phân mảnh ngoài của segmentation [C-S17-011] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Dấu vết của thiết kế segmentation vẫn còn trên x86-64 ở cơ chế segment base cho FS/GS dùng cho TLS, được điều khiển bởi arch_prctl(ARCH_SET_FS/ARCH_SET_GS) [C-S17-012] (chưa xác minh: chỉ có một nguồn T1). Đọc /proc/pid/maps ngày nay chính là đọc kết quả của chuỗi quyết định đó: mỗi dòng là một VMA với quyền riêng, đúng như segmentation từng làm ở mức đoạn [C-S17-002] [C-S17-004].

Khác biệt 32-bit và 64-bit đáng nắm vì nó giải thích vì sao các bài học cũ không áp nguyên được. ELF32 định nghĩa kiến trúc 32-bit với không gian địa chỉ tối đa 4 GB, còn ELF64 dùng cho 64-bit; trên x86-64 với 4-level page tables, user space chiếm khoảng 128 TB đầu và kernel mappings nằm ở nửa địa chỉ cao (dạng bù âm), 5-level mở rộng user space lên khoảng 64 PB [C-S17-013] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Để chạy binary cũ trên kernel 64-bit, personality() có các cờ ADDR_LIMIT_32BIT (giới hạn không gian địa chỉ 32 bit) và ADDR_COMPAT_LAYOUT (bố cục địa chỉ kiểu legacy) [C-S17-014] (chưa xác minh: hai nguồn T1).

Hai chủ đề còn mở nối thẳng vào bảo mật. ASLR ngẫu nhiên hóa bố cục không gian địa chỉ và có thể tắt bằng cờ personality ADDR_NO_RANDOMIZE (thường dùng cho debug); vì bố cục không cố định giữa các lần chạy, code ghi cứng địa chỉ (MAP_FIXED) dễ vỡ hoặc bị khai thác ghi đè mapping của luồng khác [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1). Tagged address trên x86-64 qua LAM (Linear Address Masking) nới lỏng kiểm tra canonicality để cho phép tạo alias cho vùng user space; tài liệu nhân cũng ghi nhận LAM_SUP tương tự cho kernel space, đây là khu vực còn phải tiếp tục xử lý khi các layout không gian địa chỉ tiếp tục mở rộng [C-S17-016] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Đọc /proc/self/maps của một tiến trình đang chạy, một dòng điển hình có dạng:

```
00400000-00452000 r-xp 00000000 08:02 173521 /usr/bin/dbus-daemon
```

Cùng một file thường xuất hiện nhiều vùng với quyền khác nhau: r-xp cho text, r--p cho rodata, rw-p cho data; kèm các dòng riêng cho [heap], [stack], [stack:tid] và [vdso] [C-S17-006] (chưa xác minh: chỉ có một nguồn T1). Cách đọc một dòng: cột đầu là khoảng địa chỉ ảo; cột quyền gồm r/w/x và p (private) hoặc s (shared); offset là vị trí trong file được ánh xạ; thiết bị và inode chỉ ra nguồn; cuối dòng là đường dẫn hoặc pseudo-path [C-S17-002]. Với dòng trên, vùng 00400000-00452000 là text chỉ đọc và thực thi của dbus-daemon, offset 0 trong file, inode 173521 trên thiết bị 08:02. Các dòng tiếp theo của cùng file sẽ có offset tăng dần và quyền khác đi, phản ánh đúng cách kernel dựng VMA từ các PT_LOAD [C-S17-004].

Một thí nghiệm nhỏ: chạy cùng chương trình hai lần và in địa chỉ của một biến local cùng một biến toàn cục. Địa chỉ local thường đổi mỗi lần chạy vì ASLR dịch các vùng như stack, thư viện và mmap; điều đáng học là bố cục không cố định giữa các lần chạy, nên mọi suy luận dựa trên địa chỉ cứng đều mong manh [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1).

Ví dụ về luồng: một tiến trình tạo thêm luồng bằng pthread_create, rồi in /proc/self/maps từ bên trong luồng đó. Bản đồ sẽ có thêm các dải stack riêng cho từng luồng, trong khi text, heap và thư viện vẫn là một bộ duy nhất vì mm_struct chia sẻ [C-S17-004]. Trước Linux 4.5, các stack của luồng hiện ra với pseudo-path [stack:tid]; từ 4.5 trở đi chúng không còn được đánh dấu như vậy nữa, nên muốn phân biệt stack chính và stack luồng phải dựa vào vị trí và kích thước thay vì tên [C-S17-002].

## Sai lầm thường gặp

- Vẽ heap và stack mọc ngược gặp nhau ở giữa như mô hình 32-bit rồi suy luận vị trí thư viện: trên 64-bit, mmap và thư viện nằm ở vùng riêng [C-S17-005].
- Dùng MAP_FIXED để ép địa chỉ vì muốn tái tạo bố cục cũ: nó có thể ghi đè mapping hợp lệ của luồng khác; hãy dùng MAP_FIXED_NOREPLACE [C-S17-008] (chưa xác minh: chỉ có một nguồn T1).
- Giả định địa chỉ in ra ổn định giữa các lần chạy: ASLR chủ động thay đổi chúng [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1).
- Truy cập vùng đã munmap hoặc đã mprotect sang quyền khác rồi kết luận chương trình chậm chứ không phải sai: hậu quả là SIGSEGV [C-S17-010] (chưa xác minh: hai nguồn T1).
- Cho rằng stack tự lớn vô hạn: nó bị chặn bởi mapping kế cận và RLIMIT_STACK [C-S17-009] (chưa xác minh: chỉ có một nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Kể tên các vùng chính của không gian địa chỉ và một loại dữ liệu sống ở mỗi vùng. (Đáp án: text cho mã, stack cho biến cục bộ và địa chỉ trả về, heap cho cấp phát động, cộng dữ liệu tĩnh và các vùng mmap — mục Cơ chế chi tiết.)
2. Vận dụng: Một dòng maps có quyền r--p. Vùng đó có thể dùng để chạy mã hay ghi dữ liệu không? (Đáp án: không; thiếu x nên không thực thi được, thiếu w nên không ghi được.)
3. Nhớ lại: Vì sao mm_struct được chia sẻ giữa các luồng nhưng mỗi luồng vẫn có stack riêng? (Đáp án: mm_struct quản lý chung không gian địa chỉ và các mapping; stack là vùng riêng của từng luồng, thể hiện qua [stack:tid] trước Linux 4.5.)
4. Vận dụng: Bạn thấy địa chỉ của một biến local đổi sau mỗi lần chạy. Giải thích bằng cơ chế đã học. (Đáp án: ASLR ngẫu nhiên hóa bố cục không gian địa chỉ, nên không được giả định địa chỉ ổn định giữa các lần chạy.)

## Đọc thêm

- OSTEP, Address Spaces: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf
- man-pages, proc_pid_maps(5): https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html
- Linux kernel docs, Process Addresses: https://docs.kernel.org/mm/process_addrs.html
- man-pages, mmap(2): https://man7.org/linux/man-pages/man2/mmap.2.html
