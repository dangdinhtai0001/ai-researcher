# S28 — Page cache, buffering và writeback

## Mục tiêu học
- Giải thích được đường đi của một lần ghi từ write() qua page cache đến thiết bị lưu trữ.
- Phân biệt được ngữ nghĩa của fsync, fdatasync, sync, syncfs và msync theo mức bảo đảm bền dữ liệu.
- Đánh giá được đánh đổi giữa writeback trễ, độ trễ phản hồi và rủi ro mất dữ liệu khi tinh chỉnh tham số.

## Tiền đề
- S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu: Phân tích được ảnh hưởng của seek và lập lịch yêu cầu đến độ trễ đĩa HDD/SSD.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung page cache là quầy lễ tân của filesystem: ứng dụng gửi đơn ở quầy, quầy ghi sổ ngay và trả lời đã nhận, còn việc chuyển đơn xuống kho đĩa diễn ra sau đó theo lịch của người vận chuyển. write() thành công nghĩa là đơn đã vào sổ, không phải hàng đã nằm trong kho. fsync là yêu cầu khách đợi cho đến khi hàng thực sự nhập kho và có biên nhận. Writeback trễ là chuyến xe gom nhiều đơn nhỏ thành một chuyến lớn: hiệu quả hơn, nhưng nếu mất điện trước khi xe chạy thì sổ vẫn còn mà hàng thì mất. Còn dirty_ratio là sức chứa của kho tạm: đầy quá thì xe phải chạy gấp, và cú chạy gấp đó chính là độ trễ mà ứng dụng cảm nhận.

## Cơ chế chi tiết
**Page cache** là cách chính mà user và phần còn lại của kernel tương tác với filesystem; nó có thể bị bỏ qua (O_DIRECT) nhưng read/write/mmap thông thường đều đi qua nó, và đơn vị quản lý bộ nhớ trong đó là folio [C-S28-001]. Hiểu page cache là hiểu vì sao đọc lại một file vừa đọc nhanh hơn hẳn lần đầu: dữ liệu đã nằm trong RAM, chưa cần chạm đĩa.

Ngữ nghĩa của write rất dễ bị hiểu sai. write() thành công chỉ đưa dữ liệu vào page cache, không bảo đảm đã xuống đĩa; fsync/fdatasync đẩy dữ liệu, và metadata cần thiết, xuống thiết bị rồi chờ hoàn tất, còn sync() ghi mọi thứ đã cache của toàn hệ thống [C-S28-002]. Chính khoảng cách giữa hai mức bảo đảm này là nguồn gốc của nhiều lỗi mất dữ liệu trong ứng dụng thực tế.

Bên trong, address space quản lý các trang trong page cache của một file: trang được đánh dấu PG_Dirty khi bị ghi, writepages tìm các trang dirty và ghi ra storage, xóa Dirty và bật Writeback cho đến khi I/O hoàn tất [C-S28-004]. Vòng đời một trang dirty vì thế có ba trạng thái quan sát được: dirty, đang writeback, và sạch sau khi I/O xong.

Ai quyết định lúc ghi lại? Flusher nền thức dậy theo dirty_writeback_centisecs và ghi dữ liệu dirty quá hạn dirty_expire_centisecs; tiến trình ghi bị ép writeback khi dirty vượt dirty_ratio/dirty_bytes, còn flusher nền khởi động ở dirty_background_ratio/dirty_background_bytes [C-S28-005]. Nói cách khác, có hai ngưỡng: ngưỡng nền để bắt đầu dọn sớm, và ngưỡng cứng để buộc ứng dụng chờ.

Đánh đổi trung tâm là giữa hiệu năng và độ bền. Writeback trễ gom nhiều ghi nhỏ thành I/O lớn và giảm số lần xuống đĩa, đổi lại mất điện có thể mất dữ liệu trong cửa sổ dirty_expire/writeback; fsync là cách ép durability ngay [C-S28-010]. dirty_ratio/dirty_bytes giới hạn lượng trang dirty để tránh writeback storm và độ trễ tăng vọt; dirty_background_ratio quyết định lúc flusher nền bắt đầu, nên tinh chỉnh là đánh đổi giữa thông lượng ghi và độ trễ/độ bền [C-S28-011]. Đặt ngưỡng quá cao thì ứng dụng thấy nhanh nhưng mất nhiều khi sự cố; đặt quá thấp thì I/O nhỏ lẻ và độ trễ tăng.

Với mmap, msync đồng bộ thay đổi của vùng ánh xạ về filesystem: MS_ASYNC chỉ lên lịch còn MS_SYNC chờ hoàn tất; không có msync thì không bảo đảm thay đổi được ghi lại trước munmap [C-S28-003]. Ở tầng VFS, address_space là trung gian giữa storage và ứng dụng: dữ liệu được nạp vào theo trang, giao cho ứng dụng bằng copy hoặc mmap, và ghi lại thường theo cả trang nhưng có thể kiểm soát kích thước ghi mịn hơn [C-S28-006]. Hai nhận định này chưa xác minh vì dựa trên man page và tài liệu VFS, chưa có nguồn độc lập thứ hai.

Ngữ nghĩa bền dữ liệu có nhiều bẫy. Trước khi mất điện, fsync chờ thiết bị báo hoàn tất nên bảo đảm dữ liệu có thể đọc lại sau crash; nếu chưa fsync, write() đã trả về vẫn có thể mất dữ liệu và lỗi writeback có thể chỉ lộ ra ở fsync/write sau dưới dạng EIO [C-S28-007]. fsync trên file không bảo đảm directory entry của file đã xuống đĩa; để bền cả tên file phải fsync thêm file descriptor của thư mục chứa nó [C-S28-008]. sync() trên Linux chờ I/O hoàn tất nên cho bảo đảm tương đương fsync trên mọi file, khác với POSIX chỉ yêu cầu lên lịch ghi; syncfs giới hạn trong filesystem chứa fd và có thể báo lỗi writeback [C-S28-009]. sync_file_range thì không ghi metadata, không flush write cache thiết bị và không an toàn sau crash trừ khi chỉ ghi đè block đã cấp phát; man page cảnh báo nó nguy hiểm cho chương trình portable [C-S28-012]. Các nhận định về EIO, fsync thư mục, sync/syncfs và sync_file_range trong đoạn này chưa xác minh vì chủ yếu dựa trên man page đơn lẻ.

Các chế độ I/O khác nhau ở chỗ đặt dữ liệu. Buffered I/O đi qua page cache và trả về sau khi copy vào cache; O_DIRECT truyền thẳng giữa user buffer và storage, bỏ cache; mmap ánh xạ trang cache vào không gian địa chỉ và cần msync để kiểm soát ghi lại [C-S28-017]. O_DIRECT giảm ảnh hưởng cache nhưng tự nó chỉ cố gắng ghi đồng bộ, không bảo đảm metadata như O_SYNC; trộn O_DIRECT với buffered I/O hoặc mmap trên cùng file thường làm giảm thông lượng [C-S28-013]. O_DIRECT có thể yêu cầu căn chỉnh buffer, độ dài và offset theo block size tùy filesystem; từ Linux 6.1 có thể hỏi ràng buộc qua statx STATX_DIOALIGN [C-S28-018]. Với mmap, MAP_SHARED ghi thay đổi ra file nhưng thời điểm ghi được kiểm soát bằng msync; MAP_PRIVATE là copy-on-write và không mang thay đổi ra file [C-S28-014]. Bốn nhận định này chưa xác minh vì dựa trên man page của open, write và mmap.

Cuối cùng, bất đồng bộ làm bài toán khó hơn. io_uring không bảo đảm thứ tự hoàn thành: nếu đặt write rồi fsync vào submission queue, fsync có thể xong trước write vì hai thao tác chạy song song; muốn thứ tự phải dùng SQE liên kết, IOSQE_IO_DRAIN hoặc chờ CQE của request trước [C-S28-019]. io_uring hỗ trợ IORING_OP_FSYNC và IORING_OP_SYNC_FILE_RANGE nhưng vì completion không thứ tự, ứng dụng phải tự xây dựng giao thức chờ để có durability đúng nghĩa, đây là vấn đề thiết kế còn mở với async I/O [C-S28-020]. Hai nhận định này chưa xác minh vì dựa trên man page io_uring và fsync. Về lịch sử, page cache và buffer cache từng tách rời khiến cùng dữ liệu đĩa có thể bị cache hai lần; từ Linux 2.4 hai cache được hợp nhất, buffer_head trở thành metadata gắn trên folio của page cache [C-S28-015], nhận định này chưa xác minh vì có nguồn T3 là trang nội bộ về kernel.

## Ví dụ
Trace một lần ghi không fsync, theo từng bước có thể quan sát:
1. Ứng dụng gọi write(); kernel copy dữ liệu vào page cache, đánh dấu trang PG_Dirty và trả về thành công ngay [C-S28-002] [C-S28-004].
2. Flusher nền thức dậy theo dirty_writeback_centisecs và chọn các trang dirty quá hạn dirty_expire_centisecs để ghi ra storage [C-S28-005].
3. Khi lượng dirty vượt dirty_background_ratio hoặc dirty_background_bytes, flusher nền bắt đầu dọn; khi vượt dirty_ratio hoặc dirty_bytes, chính tiến trình ghi bị ép chờ writeback [C-S28-005].
4. Mất điện trước khi I/O hoàn tất: trang còn dirty hoặc đang Writeback mất dữ liệu dù write() đã trả về; đó chính là cửa sổ dirty_expire/writeback [C-S28-010].
5. Nếu ứng dụng gọi fsync trước khi mất điện, nó chờ thiết bị báo hoàn tất và dữ liệu đọc lại được sau crash; lỗi writeback có thể chỉ lộ ra ở fsync hoặc write sau dưới dạng EIO [C-S28-002] [C-S28-007].
Nếu file vừa được tạo, fsync trên file là chưa đủ: cần fsync cả thư mục chứa nó để directory entry bền [C-S28-008], chi tiết này chưa xác minh vì dựa trên man page fsync; bước 5 cũng chưa xác minh vì dựa trên man page write và fsync. Một mốc lịch sử: page cache và buffer cache từng tách rời khiến cùng dữ liệu đĩa có thể bị cache hai lần; từ Linux 2.4 hai cache được hợp nhất, buffer_head trở thành metadata gắn trên folio của page cache [C-S28-015], nhận định này chưa xác minh vì có nguồn T3.

Một trace khác là tinh chỉnh dirty_ratio. Giả sử một tiến trình ghi liên tục: khi lượng dirty vượt dirty_background_ratio, flusher nền bắt đầu dọn; khi vượt dirty_ratio, chính tiến trình bị ép chờ writeback [C-S28-005]. Vì vậy cùng một workload có thể thấy độ trễ tăng vọt ở ngưỡng cứng, và hạ ngưỡng là cách đổi thông lượng lấy độ trễ ổn định hơn [C-S28-011].

Trace thứ ba là ghi qua mmap. Ứng dụng mmap một file, sửa nội dung trong vùng ánh xạ; các trang tương ứng trong page cache trở nên dirty [C-S28-004]. Nếu chỉ munmap mà không msync, không có gì bảo đảm thay đổi được ghi lại trước khi ánh xạ biến mất; MS_SYNC mới là thứ chờ hoàn tất [C-S28-003]. Với MAP_PRIVATE, thay đổi thậm chí không bao giờ ra file vì đó là copy-on-write [C-S28-014]. Hai chi tiết về msync và MAP_PRIVATE chưa xác minh vì dựa trên man page mmap và msync.

## Sai lầm thường gặp
- Tin rằng write() trả về là dữ liệu đã bền. write() chỉ ghi vào page cache; fsync mới chờ thiết bị hoàn tất [C-S28-002].
- Quên fsync thư mục sau khi tạo hoặc đổi tên file [C-S28-008], chưa xác minh vì dựa trên man page fsync.
- Dùng sync_file_range như một fsync rẻ hơn. Nó không ghi metadata và không flush write cache thiết bị [C-S28-012], chưa xác minh.
- Nghĩ O_DIRECT thay thế được fsync metadata. O_DIRECT không bảo đảm metadata như O_SYNC [C-S28-013], chưa xác minh.
- Cho rằng munmap là đủ để đẩy thay đổi mmap xuống đĩa [C-S28-003], chưa xác minh.
- Coi sync() là rẻ. Trên Linux nó chờ I/O hoàn tất, tương đương fsync trên mọi file [C-S28-002] [C-S28-009], nhận định về syncfs còn chưa xác minh.
- Đặt write rồi fsync vào io_uring mà không ràng buộc thứ tự, rồi ngạc nhiên vì fsync hoàn tất trước [C-S28-019], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: write(), fsync() và sync() khác nhau ở mức bảo đảm nào?
2. Vận dụng: một dịch vụ ghi log bằng append rồi trả kết quả cho client. Nên gọi fsync ở đâu để không mất log khi mất điện, và đánh đổi là gì?
3. Nhớ lại: ba trạng thái của một trang trong page cache khi bị ghi là gì?
4. Vận dụng: vì sao đặt dirty_ratio quá cao có thể làm độ trễ tăng vọt thay vì giảm?

## Đọc thêm
- Linux kernel, Page cache: https://docs.kernel.org/mm/page_cache.html (T1)
- Linux kernel, VFS: https://docs.kernel.org/filesystems/vfs.html (T1)
- Linux kernel, VM sysctl: https://docs.kernel.org/admin-guide/sysctl/vm.html (T1)
- man7, fsync(2): https://man7.org/linux/man-pages/man2/fsync.2.html (T1)
- man7, write(2): https://man7.org/linux/man-pages/man2/write.2.html (T1)
