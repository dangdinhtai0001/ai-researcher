# S19 — Không gian địa chỉ ảo và MMU

<!-- drp-meta: profile=report kind=deep_dive -->

Ở chương S01, tiến trình được định nghĩa là đơn vị sở hữu không gian địa chỉ riêng; nhánh này mở chiếc hộp đó. **địa chỉ ảo** là tên chương trình dùng, còn khung trang vật lý là nơi dữ liệu thực sự nằm, và **MMU** là phần cứng đứng giữa hai thế giới ấy [C-S19-001] [C-S19-002]. Câu hỏi trung tâm: vì sao chương trình không cần biết mình nằm ở đâu trong RAM?

## Câu hỏi của nhánh

Nếu chương trình chỉ thấy địa chỉ ảo, thì MMU dịch địa chỉ ở thời điểm nào, cô lập giữa các process được tạo ra ở đâu, và vì sao hai process lại có thể cùng thấy một địa chỉ ảo giống nhau?

## Cơ chế chi tiết

MMU dịch địa chỉ ngay tại thời điểm mỗi lần truy cập bộ nhớ, không phải lúc nạp chương trình: CPU đưa địa chỉ ảo vào MMU, phần cứng này tra bảng trang do hệ điều hành dựng và trả về địa chỉ vật lý, còn TLB cache các phép dịch vừa dùng để giảm chi phí [C-S19-002] [C-S19-006].

Không gian địa chỉ ảo tạo cô lập vì mỗi process có bảng trang riêng: hệ điều hành cấp các khung trang vật lý rời rạc và ghi ánh xạ vào bảng trang của từng tiến trình, nên một tiến trình không chạm tới được khung trang không có trong bảng trang của nó, và chia sẻ chỉ xảy ra khi một ánh xạ chung được thiết lập [C-S19-001] [C-S19-005].

Vì sao mỗi process có thể cùng thấy một địa chỉ ảo giống nhau? Vì phép dịch là theo process chứ không theo địa chỉ: chương trình chỉ dùng địa chỉ ảo, và mỗi lần truy cập CPU dịch qua bảng trang của process đang chạy, nên cùng một địa chỉ ảo có thể trỏ tới khung trang vật lý khác nhau theo process hoặc thời điểm [C-S19-004].

## Phân tích chi tiết

### MMU dịch địa chỉ trên đường tới hạn của từng truy cập

Mỗi lần nạp hay ghi bộ nhớ đều đi qua phép dịch: CPU đưa địa chỉ ảo cho MMU, MMU tra **Page table** (bảng trang, xem chương S20) do hệ điều hành dựng sẵn, rồi lấy ra khung trang vật lý tương ứng [C-S19-002]. Phép dịch nằm trên đường tới hạn vì mọi truy cập đều cần địa chỉ vật lý; với bảng trang nhiều mức, một lần dịch có thể cần nhiều lần đọc bộ nhớ tuần tự, nên **TLB** (xem chương S20) cache kết quả dịch là yếu tố quyết định hiệu năng [C-S19-006].

Con số cụ thể giúp hình dung độ sâu đó. Trên x86-64 với bảng trang 4 mức và trang 4 KB, địa chỉ ảo 48 bit được tách thành bốn trường 9 bit cho PGD, PUD, PMD, PTE cộng 12 bit offset; mỗi bảng có 512 mục và phủ 128 TB [C-S19-009] (chưa xác minh: chỉ có một bài phân tích T3 năm 2017, chưa có nguồn thứ hai đối chiếu). Một lần miss TLB vì thế là bốn lần đọc bảng nối tiếp trước khi chạm dữ liệu thật [C-S19-006].

Tại sao không phải mọi phần của không gian địa chỉ đều tốn bộ nhớ cho bảng trang? Vì bảng trang là cấu trúc thưa: chỉ phần không gian địa chỉ thực sự dùng mới được cấp phát. Cùng với khung trang vật lý, TLB, các vùng ánh xạ có quyền r/w/x và shared/private, và **Page fault** (lỗi trang, xem chương S21) khi truy cập trang chưa hiện diện, đây là bộ khái niệm con của mọi cơ chế bộ nhớ ảo [C-S19-003]. Chính tính thưa đó giải thích vì sao một process sở hữu hàng trăm TB mà bảng trang chỉ tốn cho phần thật sự dùng.

### Không gian địa chỉ ảo là cơ chế cô lập chứ không chỉ là tiện ích định vị

Không gian địa chỉ ảo của một tiến trình là tập hợp các địa chỉ bộ nhớ ảo mà tiến trình có thể dùng; mỗi tiến trình có không gian riêng và chỉ chia sẻ được khi ánh xạ chung được thiết lập [C-S19-001]. Điều này quan trọng hơn vẻ ngoài của nó: nếu địa chỉ ảo chỉ là cách đổi tên địa chỉ vật lý thì tiến trình vẫn chạm tới bộ nhớ của nhau bằng cách đoán số; cô lập đến từ chỗ bảng trang là của riêng từng process và hệ điều hành chỉ đưa vào đó những gì nó muốn cho phép.

Trace thật cho thấy address space trông thế nào từ phía process. `/proc/pid/maps` liệt kê từng vùng dưới dạng address perms offset dev inode pathname, chẳng hạn `00400000-00452000 r-xp 00000000 08:02 173521 /usr/bin/dbus-daemon`; các segment của cùng một file ELF xuất hiện ở nhiều khoảng địa chỉ ảo với quyền khác nhau (r-xp, r--p, rw-p) [C-S19-007]. Không gian địa chỉ vì thế không phải khối bộ nhớ phẳng mà là danh sách ánh xạ có thuộc tính: quyền, file nguồn và vị trí gắn với từng khoảng chứ không với toàn process.

Các con số giới hạn cũng là thuộc tính của không gian ảo chứ không của RAM. Trên Windows 64-bit, tiến trình 64-bit có 128 TB không gian ảo user-mode và 128 TB kernel-mode; tiến trình 32-bit mặc định có 2 GB user VA, 3 GB với tùy chọn /3GB (4GT), hoặc 4 GB khi chạy trên hệ 64-bit với cờ LARGEADDRESSAWARE [C-S19-008]. Đối chiếu ba hệ: Windows 32-bit chia 2/2 GB còn x64 đạt 128 TB user/kernel; Linux x86-64 4 mức cho 128 TB và 5 mức nâng lên 128 PiB; FreeBSD mô hình hóa không gian liên tục, riêng tư [C-S19-020].

### Vì sao hai process cùng thấy một địa chỉ ảo giống nhau?

Địa chỉ ảo là tên cục bộ, không phải định danh toàn cầu của bộ nhớ. Chương trình chỉ dùng địa chỉ ảo, và mỗi lần truy cập CPU dịch qua bảng trang, nên cùng một địa chỉ ảo có thể trỏ tới khung trang vật lý khác nhau theo tiến trình hoặc thời điểm [C-S19-004]. Hai process cùng đọc địa chỉ 0x400000 không hề đọc cùng dữ liệu: bảng trang riêng quyết định 0x400000 nghĩa là gì trong từng process.

Điều này giải thích vì sao các con số giới hạn giống nhau giữa mọi process mà tài nguyên vật lý lại khác nhau: 128 TB hay 2 GB là kích thước không gian tên, không phải lượng bộ nhớ đã cam kết [C-S19-008]. Chính sách overcommit làm rõ ranh giới đó: chế độ 2 buộc tổng commit không vượt swap cộng một tỷ lệ RAM để tránh OOM-kill lúc truy cập, còn chế độ 1 phù hợp với mảng thưa nhưng có thể khiến tiến trình bị kill lúc chạm trang [C-S19-011]. Địa chỉ ảo là lời hứa có thể cấp phát; khung trang vật lý là thứ được trả khi thực sự cần.

Chia sẻ là ngoại lệ được cấu hình chứ không phải mặc định: hai process chỉ nhìn thấy cùng dữ liệu khi một ánh xạ chung được thiết lập [C-S19-001]. `/proc/pid/maps` cho thấy cùng một file ELF có thể xuất hiện ở nhiều khoảng địa chỉ với quyền khác nhau trong một process [C-S19-007]; địa chỉ không mang dữ liệu, nó chỉ mang ánh xạ tới dữ liệu.

### Cái giá của lớp gián tiếp: trang lớn, overcommit và chi phí dịch

Mỗi lựa chọn quanh không gian ảo đều là đánh đổi có số. Với trang lớn, một entry TLB phủ nhiều bộ nhớ hơn nên giảm TLB miss, nhưng vùng lớn phải liên tục vật lý, dễ phân mảnh và có thể lãng phí bộ nhớ khi chỉ dùng một phần trang [C-S19-010]. Ứng dụng mmap vùng lớn nhưng chỉ chạm 1 byte vẫn có thể bị cấp nguyên trang 2 MB khi bật huge page tràn lan; kernel khuyến nghị chỉ bật trong vùng MADV_HUGEPAGE khi bộ nhớ là tài nguyên quý [C-S19-015]. Cái được là giảm áp lực TLB, cái mất là bộ nhớ và phân mảnh.

Overcommit là đánh đổi cùng bản chất: tận dụng không gian ảo rộng lớn so với bảo đảm cấp phát. Chế độ 0 là heuristic, chế độ 1 luôn overcommit (hợp với mảng thưa), chế độ 2 không overcommit để tránh OOM-kill lúc truy cập nhưng có thể lỗi cấp phát sớm [C-S19-011]. Không chế độ nào đúng cho mọi workload: bên thích khởi động nhanh chọn 1, bên thích lỗi sớm chọn 2.

Thú vị là chính tính linh hoạt của ánh xạ ảo–vật lý tùy ý cũng đánh đổi được: nghiên cứu chỉ ra hạn chế associativity không gây phạt hiệu năng, và nếu bố trí dữ liệu khéo thì có thể dịch địa chỉ song song với lấy dữ liệu, đạt tăng tốc tới 3,81 lần [C-S19-012]. Phần đắt của MMU vì thế không phải khái niệm ánh xạ mà là cách phần cứng triển khai nó.

### Mỗi lần nới giới hạn địa chỉ lại để lại nợ tương thích

Lịch sử cho thấy không gian ảo không phải khái niệm tĩnh. 4.4BSD thay hệ thống VM gần 10 năm tuổi (gắn chặt phần cứng VAX) bằng VM dựa trên Mach 2.0, tách phần phụ thuộc máy (pmap) khỏi phần độc lập máy, hỗ trợ mmap, chia sẻ bộ nhớ và đa xử lý [C-S19-016]. Trên Linux x86-64, bảng trang 4 mức hợp nhất vào 2.6.10 (2005) cho 128 TB địa chỉ ảo, và bảng trang 5 mức hợp nhất vào 4.11 (2017) nâng lên 57 bit ảo/52 bit vật lý, tức 128 PiB không gian ảo và 4 PiB vật lý [C-S19-017] (chưa xác minh: mốc phiên bản lấy từ một bài LWN duy nhất).

So sánh cách quản lý ánh xạ ngược cho thấy hai triết lý. FreeBSD dùng pv_entry nối mỗi trang vật lý với các PTE đang ánh xạ nó, đổi bộ nhớ lấy tốc độ và giới hạn khi chia sẻ quá lớn; Linux dùng bảng trang vĩnh viễn và phải quét các bảng trang có thể chứa ánh xạ, đơn giản hơn nhưng có thể O(n²) khi chia sẻ nhiều [C-S19-019]. Bài viết nguồn của FreeBSD đã được ghi chú là lỗi thời một phần.

Nợ tương thích xuất hiện ở chỗ giới hạn phần cứng thay đổi chậm hơn giả định phần mềm. Cái bẫy phổ biến là giả định địa chỉ ảo chỉ có 48 bit: nhiều chương trình nhúng dữ liệu vào các bit cao của con trỏ, nên khi phần cứng mở rộng lên 57 bit chúng sẽ hỏng, vì thế bản vá x86 mặc định không cấp phát trong vùng địa chỉ mới [C-S19-014] (chưa xác minh: chỉ có một nguồn T3). Rộng hơn, không gian ảo phải mở rộng theo bộ nhớ vật lý (48 lên 57 bit chỉ sau khoảng 12 năm) trong khi phần mềm giả định 48 bit tồn tại, tạo nợ tương thích cho cả kernel lẫn ứng dụng [C-S19-023] (chưa xác minh: đánh giá từ một bài báo duy nhất).

Các vấn đề mở cho thấy lớp gián tiếp này vẫn đang được thiết kế lại. Khi working set vượt tầm TLB, đi bộ bảng trang trở nên đắt; nghiên cứu DIPTA đặt cấu trúc dịch gần bộ nhớ và cho thấy ánh xạ ảo–vật lý tùy ý là không cần thiết trên server hiện đại [C-S19-021]. Với bộ tăng tốc chuyên dụng, MMU cho NPU là hướng mới: các scheme kiểu GPU có hạn chế, và MMU thiết kế riêng cho NPU chỉ chịu thêm 0,06% chi phí so với thiết kế lý tưởng [C-S19-022]. Cuối cùng, TLB vẫn khan hiếm nên tối ưu dịch địa chỉ tiếp tục được nghiên cứu; THP giảm áp lực TLB nhưng sinh đánh đổi bộ nhớ/phân mảnh, và multi-size THP là hướng đang phát triển [C-S19-024].

## Bảng so sánh hoặc ma trận

Bảng: Không gian địa chỉ ảo phía user và mô hình quản lý ở ba hệ điều hành

| Nền tảng | Địa chỉ ảo phía user | Mô hình / điểm đáng chú ý |
|---|---|---|
| Linux x86-64, 4 mức | 128 TB [C-S19-020] | Bảng trang vĩnh viễn, phải quét khi cần [C-S19-019]; bảng trang thưa [C-S19-003] |
| Linux x86-64, 5 mức | 128 PiB [C-S19-020] | Giả định 48 bit của phần mềm thành nợ tương thích (xem mục lịch sử) |
| Windows 32-bit | 2 GB mặc định; 3 GB với 4GT; 4 GB với LARGEADDRESSAWARE trên hệ 64-bit [C-S19-008] | Từ mô hình 4 GB chia 2/2 (hoặc 3/1 với 4GT) [C-S19-018] |
| Windows x64 | 128 TB user + 128 TB kernel [C-S19-008] | 128 TB mỗi phía từ Windows 8.1/Server 2012 R2 [C-S19-018] |
| FreeBSD | Không gian liên tục, riêng tư cho mỗi tiến trình [C-S19-020] | pv_entry nối trang vật lý với PTE: đổi bộ nhớ lấy tốc độ [C-S19-019] |

Điều quyết định không phải con số tuyệt đối mà là mô hình: cùng số 128 TB xuất hiện ở Linux 4 mức và Windows x64, nhưng cách đạt tới và quản lý ánh xạ ngược khác nhau; FreeBSD mô hình hóa không gian liên tục riêng tư [C-S19-020]. Tiêu chí chọn không phải ai có nhiều địa chỉ hơn, mà là mô hình nào khớp với cách workload cấp phát và chia sẻ bộ nhớ.

## Điểm nghẽn & rủi ro

Điểm nghẽn kỹ thuật là đường dịch địa chỉ: chi phí đi bộ bảng trang và sức chứa TLB quyết định hiệu năng toàn hệ, và khi working set vượt tầm TLB thì đi bộ bảng trang trở nên đắt [C-S19-006] [C-S19-021].

Hai rủi ro cấu hình dễ gây sự cố hơn cả. Thứ nhất là mmap với MAP_FIXED cẩu thả: nó có thể âm thầm ghi đè ánh xạ có sẵn của chính tiến trình (kể cả ánh xạ do dlopen/malloc của thread khác tạo ra) và làm hỏng không gian địa chỉ, trong khi MAP_FIXED_NOREPLACE (từ Linux 4.17) an toàn hơn vì không ghi đè [C-S19-013]. Thứ hai là bật huge page tràn lan: ứng dụng chỉ chạm 1 byte vẫn có thể bị cấp nguyên trang 2 MB, tăng mức tiêu thụ bộ nhớ, và vùng lớn đòi hỏi liên tục vật lý nên dễ phân mảnh [C-S19-015] [C-S19-010].

Rủi ro về giả định chưa kiểm chứng cũng cần nói rõ: khi phần cứng mở rộng lên 57 bit, các chương trình nhúng dữ liệu vào bit cao của con trỏ sẽ hỏng [C-S19-014], nhưng đây là claim chưa xác minh vì mới có một nguồn T3. Chính sách overcommit là rủi ro vận hành: chế độ 1 có thể khiến OOM-kill xảy ra lúc truy cập thay vì lúc cấp phát, còn chế độ 2 có thể từ chối cấp phát sớm [C-S19-011].

## Điều chỉnh nhận thức

Sau nhánh này, ba hiểu biết cũ nên sửa. Thứ nhất, không gian địa chỉ ảo không phải bộ nhớ: nó là không gian tên của từng process, nơi cùng một địa chỉ có thể mang nghĩa khác nhau [C-S19-004], và dung lượng của nó không phải lượng RAM đã cam kết [C-S19-011]. Thứ hai, cô lập là mặc định còn chia sẻ là cấu hình: bảng trang riêng của từng process chặn truy cập chéo, và mọi chia sẻ phải là ánh xạ chung được thiết lập [C-S19-001] [C-S19-005]. Thứ ba, MMU là phần cứng chứ không phải kernel: kernel chỉ dựng bảng trang, còn phép dịch và cache kết quả do CPU làm [C-S19-002].
