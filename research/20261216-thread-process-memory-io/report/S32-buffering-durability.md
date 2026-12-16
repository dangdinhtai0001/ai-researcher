# S32 — Buffering: page cache, direct I/O, durability

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S25 đã chỉ ra rằng một lời gọi ghi thành công mới chỉ là hợp đồng với bộ nhớ, chưa phải với đĩa. Chương này đi tiếp: nếu **page cache** vừa là bộ tăng tốc vừa là tấm màn che thời điểm bền vững, khi nào đáng bỏ nó để đi thẳng xuống thiết bị, và mỗi mức đồng bộ mua được chính xác điều gì? [C-S32-001][C-S32-004]

## Câu hỏi của nhánh

Khi nào nên bỏ page cache để đọc ghi trực tiếp thiết bị, và đổi lại ta mất gì ở từng mức đảm bảo bền vững?

## Phân tích chi tiết

### Page cache tăng tốc loại truy cập nào, và khi nào nó thành gánh nặng?

**Page cache** là vùng nhớ kernel giữ các trang dữ liệu file đã đọc hoặc ghi, nhờ đó read/write thông thường được phục vụ từ RAM thay vì từ thiết bị; **O_DIRECT** là cờ cho phép bỏ qua đường đi này [C-S32-001]. Hệ quả trực tiếp: write có buffer thường chỉ sao dữ liệu vào page cache rồi trả về, và chỉ `fsync()`/`fdatasync()` hoặc chế độ `O_SYNC`/`O_DSYNC` mới ép dữ liệu thực sự xuống thiết bị [C-S32-002]. Vì thế thời điểm một trang bẩn được ghi lại là không tất định nếu ứng dụng không tự gọi sync: nó phụ thuộc tải và chính sách writeback của kernel [C-S32-010].

Phần tăng tốc đến từ hai cơ chế gộp: kernel có thể gộp nhiều write nhỏ trong page cache thành I/O lớn hơn và đoán trước truy cập để readahead, những thứ direct I/O bỏ qua hoàn toàn [C-S32-009]. Nhưng cache đầy lại sinh chi phí khác: khi page cache chiếm hết bộ nhớ, kernel phải reclaim trang, nên bỏ cache đáng cân nhắc với ứng dụng tự quản lý cache kiểu buffer pool của database, dữ liệu chỉ dùng một lần như backup hay copy file lớn, hoặc khi muốn tránh chính chi phí reclaim đó [C-S32-006].

Điểm giữa hai thái cực là `RWF_UNCACHED`: vẫn đi qua page cache để giữ coherency và gộp write nhưng xóa trang khỏi cache sau khi dùng xong thay vì chờ reclaim [C-S32-016] (chưa xác minh: mới dựa trên một nguồn T3). Con số benchmark đi kèm cũng cùng cảnh: với tải random read làm đầy bộ nhớ, uncached buffered nhanh hơn khoảng 65% và tốn một nửa CPU so với buffered thường vì kswapd không còn bận reclaim [C-S32-013] (chưa xác minh: một nguồn T3, đo trên một cấu hình cụ thể).

Điều này cho thấy page cache không miễn phí; câu hỏi tiếp theo là khi nào cái giá kiểm soát của việc bỏ nó lại rẻ hơn.

### Direct I/O phù hợp với ứng dụng nào?

**Direct I/O** chuyển dữ liệu trực tiếp giữa buffer user-space và thiết bị lưu trữ, nên nó tránh được cả page cache lẫn các cơ chế gộp và readahead của kernel [C-S32-003][C-S32-009]. Đổi lại, ứng dụng nhận lại toàn bộ trách nhiệm: buffer, offset và độ dài I/O phải căn theo block hoặc sector, với ràng buộc cụ thể khác nhau theo hệ điều hành, filesystem và thiết bị [C-S32-008].

Quan trọng hơn, `O_DIRECT` một mình không mang ngữ nghĩa durability của `O_SYNC`: thiết bị vẫn có write-back cache nên dữ liệu có thể chưa nằm trên stable storage, và muốn chắc chắn phải thêm `O_SYNC`/`O_DSYNC` hoặc gọi `fsync()` [C-S32-003][C-S32-007]. Cũng không nên trộn buffered và direct I/O trên cùng file hoặc vùng dữ liệu chồng lấn vì hai đường không chia sẻ cùng ngữ nghĩa [C-S32-007].

Đánh đổi cốt lõi vì thế rất rõ: buffered I/O tối ưu thông lượng nhờ gộp write, readahead và tái dùng cache nhưng làm mờ thời điểm bền vững, còn direct I/O cho kiểm soát và độ trễ dự đoán được hơn nhưng mất các lợi ích đó, phức tạp hơn và vướng ràng buộc alignment [C-S32-015]. Các hệ điều hành diễn đạt cùng ý tưởng bằng tên khác nhau: Windows dùng `FILE_FLAG_NO_BUFFERING` để tắt system caching kèm yêu cầu alignment theo sector và `FILE_FLAG_WRITE_THROUGH` để buộc ghi xuyên cache, còn `FlushFileBuffers` lo phần flush dữ liệu đã cache [C-S32-027]; FreeBSD cung cấp `O_DIRECT`, `O_SYNC`/`O_FSYNC` và `O_DSYNC` tương tự POSIX nhưng semantics của `O_DIRECT` phụ thuộc filesystem và có filesystem bỏ qua nó hoàn toàn [C-S32-028].

Lịch sử giải thích vì sao ràng buộc lại rối: `O_DIRECT` bắt nguồn từ SGI IRIX, FreeBSD 4.x thêm cờ tương tự mà không có ràng buộc alignment, Linux thêm nó từ 2.4.10, nới alignment về logical block size từ 2.6.0 và từ 6.1 có thể truy vấn bằng `statx(STATX_DIOALIGN)` [C-S32-025].

### Các mức bền vững write, fdatasync, fsync khác nhau ra sao?

**Durability** là mức đảm bảo dữ liệu sống sót qua crash hoặc mất điện, và nó phụ thuộc cả chuỗi tầng chứ không chỉ một syscall: buffer ứng dụng và thư viện, page cache, cache của thiết bị, rồi media [C-S32-004]. POSIX quy định `fsync()` chuyển dữ liệu tới thiết bị lưu trữ nhưng giao cách chuyển cho implementation, và khi `fsync()` lỗi thì các I/O đang chờ không được đảm bảo đã hoàn tất [C-S32-005].

`fsync()` và `fdatasync()` khác nhau ở metadata: `fdatasync()` chỉ flush phần metadata cần để đọc lại dữ liệu, còn `fsync()` flush cả metadata khác như mtime; khi file tăng kích thước, hai hàm gần như tương đương vì kích thước là metadata bắt buộc [C-S32-017]. Ở mức từng write, `O_DSYNC` đặt ngữ nghĩa fdatasync lên mỗi write còn `O_SYNC` đặt ngữ nghĩa fsync, nên chi phí đồng bộ gắn với từng write thay vì một lần fsync gộp [C-S32-018].

Ba lỗ hổng kiến thức hay gặp nằm sát các mức này. Chỉ fsync file mà quên fsync thư mục cha sau khi tạo hoặc rename có thể làm file mất tên dù nội dung đã bền vững [C-S32-020]. Không kiểm tra giá trị trả về của `fsync()`/`close()` cũng nguy hiểm vì với I/O có buffer, lỗi ghi thường chỉ xuất hiện tại các điểm đồng bộ này [C-S32-021]. Và gọi `fsync()` trên file stream mà chưa `fflush()` thì fsync không thấy được dữ liệu còn trong buffer libc [C-S32-023] (chưa xác minh: một nguồn T3). Cuối cùng, `O_DIRECT` không miễn trừ fsync: dữ liệu vẫn có thể nằm trong cache của thiết bị [C-S32-022].

Ứng dụng thật cho thấy các mức này phối hợp ra sao. SQLite commit bằng rollback journal: journal được fsync trước khi sửa database, database được fsync trước khi xóa journal, và sự tồn tại của journal quyết định rollback hay commit sau crash [C-S32-011]. Chính chi phí flush/fsync chiếm phần lớn thời gian commit, nên các tối ưu như giữ journal, tránh cache spill hay exclusive access chủ yếu là giảm số lần flush [C-S32-012].

### Vì sao lỗi fsync nguy hiểm hơn một lỗi ghi thường?

Vì với I/O có buffer, `fsync` chính là nơi lỗi tích tụ từ trước đó bùng phát, và cách xử lý sai có thể biến lỗi thành mất dữ liệu im lặng. Cụ thể, retry `fsync()` sau lỗi là sai lầm nguy hiểm: trên Linux và một số hệ điều hành, lần fsync lỗi đầu tiên có thể xóa trạng thái lỗi nên lần sau trả về thành công dù dữ liệu đã mất, và PostgreSQL từ 11.2 chọn PANIC thay vì retry [C-S32-019].

Hành vi sau lỗi writeback lại khác nhau giữa các hệ điều hành: Darwin, NetBSD và OpenBSD invalidate buffer nên fsync sau đó có thể báo thành công giả, FreeBSD giữ buffer dirty, còn Linux trước 4.13 có thể làm mất lỗi [C-S32-029] (chưa xác minh: chỉ có nguồn T3). Linux cải thiện báo lỗi writeback từ 4.13 với errseq_t, trước đó lỗi fsync có thể bị mất, và PostgreSQL 11.2+ chuyển sang PANIC khi fsync lỗi [C-S32-026]. SQLite cũng giả định OS có thể buffer và tái sắp xếp write nên đặt fsync ở các điểm then chốt, và tài liệu của nó thừa nhận fsync từng bị lỗi trên một số phiên bản Windows/Linux [C-S32-014].

Vì sao API không cứu được ứng dụng? POSIX không đảm bảo gì về trạng thái fsync sau khi nó báo lỗi, nên cần cơ chế báo lỗi bền vững và nhất quán giữa các OS; đây vẫn là chủ đề tranh luận và thiết kế API của kernel [C-S32-030]. Lịch sử cho thấy vấn đề không mới: `fsync()` có từ 4.2BSD năm 1983, `fdatasync()` được chuẩn hóa trong POSIX.1-1996, và trên Linux 2.2 trở về trước `fdatasync()` chính là `fsync()` nên không có lợi ích hiệu năng [C-S32-024].

### Ràng buộc nào vẫn chưa được chuẩn hóa giữa các hệ điều hành?

`O_DIRECT` không thuộc POSIX, và semantics của nó, gồm alignment, coherency với buffered I/O và mmap, chưa được chuẩn hóa đầy đủ, khiến ứng dụng đa nền tảng khó viết [C-S32-032]. Cùng lúc, việc khi nào nên đi qua page cache hay bỏ qua nó vẫn đang được thiết kế lại: các đề xuất như `RWF_UNCACHED` nhằm tránh reclaim mà giữ coherency, và vẫn còn tranh cãi về việc đặt cờ ở cấp file hay cấp I/O [C-S32-031].

## Cơ chế chi tiết

Page cache tăng tốc loại truy cập nào? Mọi read/write thông thường được phục vụ từ page cache trong RAM thay vì thiết bị, nên truy cập lặp lại và ghi nhỏ được gộp lại trước khi xuống đĩa [C-S32-001][C-S32-009]. Cái giá là thời điểm dữ liệu chạm đĩa không tất định, phụ thuộc writeback [C-S32-010].

Direct I/O phù hợp với ứng dụng nào? Với ứng dụng đã có cache riêng, dữ liệu dùng một lần, hoặc muốn tránh reclaim, bỏ page cache loại được một tầng sao chép và chi phí bộ nhớ [C-S32-006]. Nhưng direct I/O đòi alignment [C-S32-008], không tự bảo đảm durability [C-S32-003], và nên tránh trộn với buffered I/O trên cùng vùng dữ liệu [C-S32-007].

Các mức bền vững write, fdatasync, fsync khác nhau ra sao? Một write thường chỉ đưa dữ liệu vào page cache [C-S32-002]; `fdatasync()` flush dữ liệu cùng metadata tối thiểu cần để đọc lại, còn `fsync()` flush thêm metadata như mtime [C-S32-017]; `O_DSYNC` và `O_SYNC` áp ngữ nghĩa đó lên từng write [C-S32-018]. Toàn bộ chuỗi này chỉ có nghĩa khi kiểm tra lỗi trả về [C-S32-021].

## Bảng so sánh hoặc ma trận

Bảng: Ba nấc cam kết của một lần ghi dữ liệu và cái giá tương ứng.

| Tiêu chí | Buffered write() | O_SYNC / O_DSYNC | fsync() / fdatasync() | O_DIRECT | O_DIRECT + fsync() |
|---|---|---|---|---|---|
| Dữ liệu dừng ở đâu khi trả về | Page cache trong RAM [C-S32-002] | Thiết bị, đồng bộ mỗi write [C-S32-018] | Thiết bị đã xác nhận [C-S32-005] | Thiết bị, có thể còn cache thiết bị [C-S32-003] | Thiết bị cùng cache của nó [C-S32-007] |
| Bền vững qua mất điện | Không [C-S32-010] | Có, theo ngữ nghĩa từng write [C-S32-018] | Theo POSIX: dữ liệu tới thiết bị, phần còn lại do implementation [C-S32-005] | Không đảm bảo [C-S32-003] | Có, nếu fsync trả về không lỗi [C-S32-007] |
| Chi phí điển hình | Thấp | Cao trên mỗi write [C-S32-018] | Cao, một lần cho cả lô [C-S32-012] | Vừa, nhưng phức tạp [C-S32-015] | Cao nhất [C-S32-015] |
| Phù hợp với | Dữ liệu tái sinh được, đọc lặp lại [C-S32-001] | Log ghi tuần tự cần bền từng bản ghi [C-S32-018] | Ranh giới commit của database [C-S32-011] | Ứng dụng tự quản cache, backup [C-S32-006] | Workload cần cả kiểm soát lẫn bền vững [C-S32-015] |

Bảng cho thấy tiêu chí quyết định không phải tốc độ ghi mà là dữ liệu phải sống sót qua cái gì: nếu chỉ cần sống sót qua crash của process, page cache là đủ; nếu cần sống sót qua mất điện, mọi con đường đều phải đi qua `fsync()` hoặc chế độ đồng bộ tương đương [C-S32-004][C-S32-015].

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế của nhánh này không phải băng thông mà là sự không chắc chắn quanh ranh giới bền vững. Chi phí fsync có thể chi phối toàn bộ thời gian commit [C-S32-012], và vì lỗi fsync có thể bị xóa sau lần báo đầu tiên, retry mù biến một lỗi tạm thời thành mất dữ liệu vĩnh viễn [C-S32-019]. Rủi ro thứ hai là đa nền tảng: `O_DIRECT` không thuộc POSIX và semantics alignment hay coherency chưa chuẩn hóa [C-S32-032], còn sau lỗi writeback mỗi OS xử lý buffer một kiểu [C-S32-029] (chưa xác minh: nguồn T3). Rủi ro thứ ba là các thiết kế đang thay đổi: cách đặt `RWF_UNCACHED` và cách POSIX báo lỗi fsync vẫn là vấn đề mở [C-S32-030][C-S32-031], nên con số benchmark T3 như mức cải thiện 65% [C-S32-013] (chưa xác minh) chỉ nên xem là minh họa chứ không phải kết luận định lượng.

## Điều chỉnh nhận thức

Hiểu biết dễ mắc là đồng nhất ba thứ: đã ghi, đã xuống thiết bị, và đã bền vững. Bằng chứng cho thấy buffered write dừng ở page cache [C-S32-002], `O_DIRECT` chỉ bỏ qua page cache chứ không bỏ cache thiết bị [C-S32-003], và chỉ fsync cùng kiểm tra lỗi mới khép được chuỗi durability [C-S32-004][C-S32-019]. Điều còn mở là ngữ nghĩa lỗi fsync [C-S32-030] và chuẩn hóa `O_DIRECT` [C-S32-032].
