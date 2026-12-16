# S25 — mmap, page cache, dirty writeback, fsync

<!-- drp-meta: profile=report kind=deep_dive -->

`write()` trả về rất nhanh, nhưng nhanh không có nghĩa là bền vững: dữ liệu vừa ghi thường mới nằm trong bộ đệm RAM của kernel chứ chưa chạm đĩa [C-S25-006]. Nhánh này lần theo đường đi của một byte từ lời gọi ghi hoặc vùng `mmap` qua page cache, writeback nền tới lúc thiết bị xác nhận, để tách rõ ba mức: đã ghi vào bộ nhớ, đã ghi xuống thiết bị, và đã bền vững qua mất điện [C-S25-002][C-S25-004].

## Câu hỏi của nhánh

Khi `write()` hay thao tác trên vùng `mmap` trả về, dữ liệu đã thực sự nằm trên đĩa chưa, và `fsync` mua được gì mà writeback nền không đảm bảo?

## Phân tích chi tiết

### `write()` chỉ đi qua những lớp nào trước khi chạm đĩa?

**Page cache** là tầng trung tâm của mọi thao tác file: kernel giữ nội dung file trong RAM ở đó, và `read()`, `write()` cùng `mmap()` thông thường đều đi qua nó, trừ khi dùng `O_DIRECT` [C-S25-002]. Vì thế `write()` thành công chỉ chứng minh dữ liệu đã được chép vào page cache: lỗi ghi có thể xuất hiện muộn hơn ở lần `write()` kế tiếp, ở `fsync()` hoặc ở `close()` [C-S25-006].

`mmap()` đổi cách truy cập chứ không đổi tầng lưu trữ. Nó ánh xạ file vào không gian địa chỉ ảo để ứng dụng đọc ghi như bộ nhớ; `MAP_SHARED` ghi trở lại file và chia sẻ giữa các process, còn `MAP_PRIVATE` là copy-on-write nên không ghi trở lại file [C-S25-001]. Dù qua đường nào, page bị sửa vẫn trở thành dirty trong page cache, và kernel ghi chúng xuống thiết bị theo lịch writeback rồi đánh dấu clean [C-S25-003].

Điều rút ra: lời gọi ghi thành công là hợp đồng với bộ nhớ, không phải với đĩa. Câu hỏi tiếp theo vì thế là ai đẩy các dirty page đó xuống, và khi nào.

### Dirty page được ghi lại khi nào, và vì sao workload ghi mạnh vẫn chậm dù không gọi `fsync`?

Writeback chạy nền theo bốn nguồn kích hoạt: flusher định kỳ theo timer, vượt ngưỡng `dirty_background_ratio`, áp lực bộ nhớ khi kswapd reclaim, và lời gọi `sync`/`fsync` tường minh [C-S25-007]. Các mặc định Linux đáng nhớ là `dirty_writeback_centisecs = 500`, tức flusher thức mỗi 5 giây, và `dirty_expire_centisecs = 3000`, tức page dirty quá 30 giây thì đủ điều kiện ghi lại [C-S25-013].

Nhưng writeback nền không miễn phí: khi lượng dirty vượt `dirty_ratio`, chính process đang ghi bị kernel throttle, thường ngủ không ngắt ở D-state cho tới khi writeback hạ mức dirty xuống, gây latency spike cho workload ghi mạnh [C-S25-008]. Nói cách khác, chi phí ghi không biến mất mà bị hoãn và dồn vào hàng đợi, nên page cache vừa là bộ đệm tăng tốc vừa là van áp lực.

Các hệ điều hành khác cũng theo mô hình write-behind tương tự. Trên Windows, `WriteFile` mặc định trả về khi dữ liệu đã vào system file cache và lazy writer mới ghi ra đĩa sau đó, nên mất điện có thể mất dirty page chưa ghi trong khi crash ứng dụng thì không [C-S25-029] (chưa xác minh: chỉ có một nguồn T3). Con số lazy writer chạy mỗi giây và đẩy khoảng 1/8 số dirty page chưa flush gần đây [C-S25-014] cũng chưa xác minh vì chỉ dựa trên một nguồn T3. Dù số liệu cụ thể có thể lệch, điểm chung vẫn đúng: trả về từ lời gọi ghi không đồng nghĩa dữ liệu đã tới thiết bị.

### `fsync` đảm bảo điều gì mà `fdatasync` không đảm bảo?

**fsync** là ranh giới commit của filesystem: nó chuyển toàn bộ dữ liệu in-core đã sửa của file xuống thiết bị lưu trữ, bao gồm cả việc flush cache của đĩa nếu có, và chờ thiết bị xác nhận; `fdatasync` chỉ đảm bảo phần dữ liệu cần thiết để đọc lại, không đảm bảo metadata như mtime [C-S25-004]. Khác biệt vì thế không nằm ở dữ liệu mà ở metadata: `fsync` trả thêm giá cho trạng thái file xác định, còn `fdatasync` là tối ưu khi chỉ cần nội dung.

Ngay cả `fsync` trên file cũng chưa đủ cho tên file. Entry thư mục nằm ở một file khác, nên sau crash tên mới có thể mất dù nội dung đã xuống đĩa; muốn tên bền vững phải `fsync` thêm file descriptor của thư mục [C-S25-009]. Pattern an toàn là ghi file tạm, `fsync` file tạm, rename, rồi `fsync` thư mục; bỏ qua `fsync` trước rename hoặc truncate WAL có thể làm mất dữ liệu đã được coi là commit [C-S25-020].

Phần khó nhất là xử lý lỗi. POSIX không đảm bảo gì về hành vi khi `fsync` thất bại, nên các database phải chọn PANIC và replay WAL thay vì retry [C-S25-030]. Lý do rất cụ thể: trên Linux, lỗi writeback có thể được báo một lần qua `fsync` rồi bị xóa, nên lần `fsync` sau trả success dù dữ liệu chưa từng xuống đĩa, dẫn tới mất dữ liệu đã commit trong sự cố fsyncgate của PostgreSQL [C-S25-018]. Từ Linux 4.13, lỗi writeback được báo qua `write()` kế tiếp và chắc chắn qua `fsync()` kế tiếp cho mọi fd liên quan [C-S25-019]; điều này củng cố kết luận rằng gặp lỗi phải dừng đường ghi chứ không retry mù.

Cũng đừng kỳ vọng `O_DIRECT` thay thế được `fsync`: nó bỏ qua page cache nhưng không bỏ qua write-back cache của thiết bị, nên `fsync` vẫn cần cho durability [C-S25-010]. Trên FreeBSD và Linux, `fdatasync` cùng ngữ nghĩa không đảm bảo metadata đã commit, nên dùng `fsync` khi cần file ở trạng thái xác định [C-S25-028].

### `mmap` có thay thế được `fsync` không?

`msync` là API đồng bộ cho vùng ánh xạ: nó ghi thay đổi trở lại filesystem, với `MS_SYNC` chờ cập nhật hoàn tất còn `MS_ASYNC` chỉ lên lịch rồi trả về ngay [C-S25-005]. Nhưng nó không tương đương `fsync` về durability: từ Linux 2.6.19, `MS_ASYNC` là no-op vì kernel tự track dirty page, và benchmark cho thấy `msync` chỉ đánh dấu page dirty chứ không thực hiện `fsync` [C-S25-017].

Hệ quả là với `MAP_SHARED`, thay đổi qua mapping không được đảm bảo ghi xuống đĩa trước `munmap` nếu không gọi `msync` [C-S25-021], và ngay cả khi đã gọi `msync` thì vẫn nên `fsync` trên fd của file. Lỗi dùng mmap cũng khó thấy hơn lỗi syscall: truy cập page nằm ngoài kích thước file đã mmap, ví dụ sau khi file bị truncate, gây SIGBUS; ghi vào vùng `PROT_READ` gây SIGSEGV; và `MAP_FIXED` có thể âm thầm phá mapping có sẵn của chính process [C-S25-022].

Đối chiếu API cho thấy đây là hợp đồng hai bước ở cả hai hệ. Trên Windows phải gọi `FlushViewOfFile` rồi `FlushFileBuffers` vì `FlushViewOfFile` không flush metadata và không chờ hardware disk cache; trên Linux tương ứng là `msync` rồi `fsync` [C-S25-027]. mmap nhanh hơn vì bỏ một lần copy, nhưng bước đồng bộ cuối cùng vẫn phải trả đủ.

### Số đo và lịch sử nói gì thêm về khoảng cách giữa đã ghi và đã bền vững?

Nhóm số đo thứ nhất minh họa khoảng cách đó. Trong benchmark backend lưu trữ trên NVMe block 256KB, mmap đạt p50 khoảng 32µs cho random read đơn block so với khoảng 61µs của io_uring + O_DIRECT, nhưng `msync` chỉ đánh dấu dirty, p50 khoảng 1,5µs, chứ không phải `fsync`, và io_uring thắng khoảng 34 lần khi cần durability thật bằng `fsync` [C-S25-011] (chưa xác minh: một nguồn T3, đo trên một máy cụ thể). Điều này cho thấy lợi thế của page cache nằm ở đường đọc lặp lại, còn nếu đổi sang workload commit từng bản ghi thì lợi thế đảo chiều vì mỗi lần bền vững phải chờ thiết bị.

Nhóm thứ hai nối với lịch sử. Đọc file thường làm cột `cache` của vmstat tăng khoảng 500 MiB/s trong khi đọc raw block device làm cột `buff` tăng [C-S25-012] (chưa xác minh: một nguồn T3). Hai bộ đếm từng ứng với hai cache tách rời, tới Linux 2.4 thì hợp nhất và buffer head trỏ vào page trong page cache [C-S25-025] (chưa xác minh: một nguồn T3). Ngữ nghĩa API thì ổn định từ lâu: `fsync` có từ 4.2BSD và được chuẩn hóa ở POSIX.1-1996 cùng `fdatasync`, trên Linux 2.2 trở về trước hai hàm tương đương [C-S25-023]; `msync` vào Linux 1.3.21 còn trước 1.3.20 thì `sync()` không chờ I/O hoàn tất [C-S25-024]; trên FreeBSD `fsync` có từ 4.2BSD nhưng `fdatasync` tới 11.1 [C-S25-026].

## Cơ chế chi tiết

`write()` đi qua những lớp nào trước khi chạm đĩa? Kernel chép dữ liệu từ user buffer vào bộ đệm trong RAM [C-S25-002], nên lời gọi trả về khi bản sao chép xong chứ chưa chạm thiết bị; lỗi có thể hiện muộn ở lần `write()`, `fsync()` hay `close()` sau đó [C-S25-006].

Dirty page được ghi lại khi nào? Kernel đẩy chúng xuống đĩa theo bốn nguồn kích hoạt: timer, ngưỡng `dirty_background_ratio`, áp lực bộ nhớ và `sync`/`fsync` tường minh [C-S25-007]; vượt `dirty_ratio` thì process ghi bị throttle [C-S25-008].

`fsync` đảm bảo điều gì mà `fdatasync` không bảo đảm? `fsync` chuyển cả dữ liệu lẫn metadata xuống thiết bị, flush cache của đĩa và chờ xác nhận [C-S25-004]; `fdatasync` chỉ đảm bảo phần dữ liệu cần để đọc lại [C-S25-004].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các con đường ghi theo điểm dừng của dữ liệu khi lời gọi trả về và bảo đảm tương ứng.

| Tiêu chí | `write()` thường | `mmap` + `msync` | `fsync`/`fdatasync` | `O_DIRECT` |
|---|---|---|---|---|
| Dữ liệu dừng ở đâu khi trả về | Page cache trong RAM [C-S25-006] | Page cache, page dirty [C-S25-003] | Thiết bị đã xác nhận [C-S25-004] | Thiết bị, nhưng có thể còn cache của đĩa [C-S25-010] |
| Bảo đảm điều gì | Không gì ngoài việc đã vào bộ đệm | Chỉ ghi trở lại filesystem [C-S25-005] | Dữ liệu, và metadata nếu là `fsync` [C-S25-004] | Bỏ page cache, không bỏ cache thiết bị [C-S25-010] |
| Chi phí điển hình | Thấp | Thấp cho `msync`, cao nếu muốn bền vững [C-S25-017] | Cao: chờ thiết bị, có thể bùng nổ [C-S25-016] | Vừa, nhưng vẫn cần `fsync` [C-S25-010] |
| Khi nào dùng | Dữ liệu sinh lại được | Truy cập ngẫu nhiên lặp lại trên file đã cache | Ranh giới commit | Workload tự quản cache |

Đánh đổi cốt lõi mà bảng tóm lại: giữ dữ liệu trong page cache cho throughput cao nhưng không durable, hay gọi `fsync` để bền vững với cái giá chờ thiết bị hoàn tất, thường milli-giây mỗi lần [C-S25-015].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế không phải throughput mà là chi phí và độ khó dự đoán của bước đồng bộ. `fsync` có thể gây I/O storm vì trên filesystem không hỗ trợ partial synchronization nó đẩy cả dữ liệu writeback không liên quan ra đĩa [C-S25-016], và chính process ghi có thể bị throttle khi dirty vượt ngưỡng [C-S25-008]; đánh đổi cốt lõi vì thế là throughput của page cache đổi lấy durability chỉ có được khi trả giá chờ thiết bị [C-S25-015]. Rủi ro lớn hơn là ngữ nghĩa lỗi: POSIX không đảm bảo gì khi `fsync` thất bại [C-S25-030] và retry sau lỗi có thể che mất mất dữ liệu [C-S25-018]. Về phía bộ nhớ bền vững, DAX bỏ page cache khiến `fsync` phải flush từng cache line và thiếu struct page làm việc track dirty, khóa và địa chỉ vật lý phức tạp hơn [C-S25-031]; lập trình persistent memory vẫn khó vì pointer xuyên vùng không an toàn, bug trở thành vĩnh viễn và chưa có mô hình ngôn ngữ ổn định [C-S25-032]. Cuối cùng, các số đo T3 trong chương chỉ là minh họa, chưa đủ để kết luận định lượng.

## Điều chỉnh nhận thức

Nhận thức dễ mắc là `write()` hay `mmap` xong là dữ liệu an toàn, và `msync` đủ để thay `fsync`. Bằng chứng cho thấy cả ba đường truy cập đều dừng ở page cache [C-S25-002][C-S25-003], `msync` chỉ đánh dấu dirty [C-S25-017], và chỉ `fsync` tới được thiết bị với xác nhận [C-S25-004]; kể cả vậy tên file còn cần `fsync` thư mục [C-S25-009]. Điều còn mở là cách xử lý lỗi `fsync` đúng chuẩn [C-S25-030] và mô hình lập trình cho persistent memory [C-S25-032].
