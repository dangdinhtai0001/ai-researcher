# S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên

## Mục tiêu học
- Chọn được công cụ phù hợp với lớp lỗi cần tìm: bộ nhớ, race, rò rỉ hay tài nguyên hệ thống.
- Giải thích được cơ chế shadow memory 8:1 của AddressSanitizer và giới hạn của nó.
- Đọc được kết quả leak summary của Memcheck và LeakSanitizer để khoanh vùng nguồn cấp phát.

## Tiền đề
- S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết: Xác định được các dấu hiệu rò rỉ của descriptor, heap và luồng theo thời gian chạy.

## Trực giác
Hãy hình dung một tòa nhà có hai kiểu giám sát. Valgrind giống một camera quan sát được mọi hành lang nhưng phải tua lại toàn bộ băng để phát hiện sự cố - nhìn thấy tất cả, kể cả hành vi trong khu vực bạn không kiểm soát, nhưng rất chậm. Sanitizer giống cảm biến gắn vào từng khung cửa ngay khi xây dựng: mỗi lần ai đó mở cửa sai cách, cảm biến hét ngay tại chỗ, nhanh và rẻ, nhưng chỉ hoạt động với những cửa đã được lắp cảm biến - tức là mã đã được biên dịch lại đúng cách. Còn lsof và /proc là danh sách khách đang có mặt: không bắt được hành vi sai, nhưng cho biết ai đang chiếm phòng và còn bao nhiêu phòng trống.

## Cơ chế chi tiết
Bốn nhóm công cụ đo bốn thứ khác nhau. Valgrind chạy chương trình trên CPU tổng hợp không cần biên dịch lại, theo dõi từng bit dữ liệu (V/A bits) để bắt đọc ghi bất hợp lệ, giá trị chưa khởi tạo, free sai và leak; AddressSanitizer là detector lỗi bộ nhớ dùng compiler instrumentation cộng runtime library, bắt tràn heap, stack, global, use-after-free, double-free và leak thử nghiệm; lsof liệt kê file đang mở của tiến trình; /proc/<pid>/fd, fdinfo và limits phơi bày bảng fd, metadata từng fd và giới hạn tài nguyên. [C-S33-001]

Điều đáng chú ý ở Valgrind là nó không cần biên dịch lại: chương trình chạy trên CPU tổng hợp, và công cụ dịch từng khối lệnh sang dạng đã chèn phép kiểm tra. Cách này cho phép nó theo dõi cả thư viện hệ thống - nơi không thể biên dịch lại - đổi lại chi phí mô phỏng từng lệnh chính là lý do Memcheck chậm 10 đến 50 lần. [C-S33-001] [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

ASan hoạt động bằng shadow memory: nó ánh xạ 8 byte bộ nhớ ứng dụng thành 1 byte shadow theo công thức (Mem >> 3) + offset. Nhờ ánh xạ 8:1, chi phí bộ nhớ thêm là một phần tám vùng ứng dụng thay vì sao chép toàn bộ - đây là lý do ASan đủ nhẹ để chạy trong kiểm thử thường xuyên. [C-S33-002]

Giá trị shadow mã hóa trạng thái truy cập: shadow 0 nghĩa cả 8 byte truy cập được; giá trị k trong khoảng 1 đến 7 nghĩa k byte đầu hợp lệ và phần còn lại bị poison; giá trị âm nghĩa cả word bị poison. Mỗi truy cập bộ nhớ được compiler chèn đoạn kiểm tra shadow trước khi thực hiện, nên lỗi được phát hiện ngay tại lệnh truy cập thay vì suy đoán từ hậu quả. [C-S33-002]

Cơ chế cấp phát cũng bị thay: malloc và free được thay bằng phiên bản của ASan để poison redzone quanh vùng cấp phát và đưa vùng đã free vào quarantine. Redzone bắt tràn biên ngay lập tức; quarantine giữ vùng đã free khỏi việc tái cấp phát một thời gian, nhờ đó use-after-free vẫn trỏ tới vùng poison thay vì tình cờ trỏ tới vùng hợp lệ mới. [C-S33-002]

Chi phí tăng theo mức chi tiết công cụ theo dõi: Memcheck chậm 10 đến 50 lần vì mô phỏng từng lệnh (ngay cả tool tối thiểu Nulgrind cũng khoảng 4 lần); ThreadSanitizer chậm 5 đến 15 lần và tốn 5 đến 10 lần bộ nhớ; MemorySanitizer chậm khoảng 3 lần, thêm 1.5 đến 2 lần nếu bật origin tracking; AddressSanitizer chậm khoảng 2 lần. [C-S33-004]

Vì mỗi công cụ bắt một lớp lỗi khác nhau, phải chọn theo lỗi cần tìm thay vì chỉ dùng một công cụ: ASan cho lỗi bộ nhớ và leak, TSan cho race, MSan cho giá trị chưa khởi tạo, Valgrind khi cần nhìn sâu vào từng lệnh hoặc không thể biên dịch lại. Bảng chi phí ở trên là công cụ ra quyết định: với cùng một ngân sách thời gian chạy test, công cụ đắt hơn phải được dùng cho phạm vi hẹp hơn. [C-S33-004]

Ba sanitizer chia nhau ba lớp lỗi: ASan cho truy cập bộ nhớ sai (tràn, use-after-free, double-free), TSan cho race giữa luồng, MSan cho giá trị chưa khởi tạo. Chi phí khác nhau đáng kể - ASan khoảng 2 lần, MSan khoảng 3 lần (thêm 1.5 đến 2 lần nếu bật origin tracking), TSan 5 đến 15 lần và tốn 5 đến 10 lần bộ nhớ - nên thứ tự ưu tiên khi chạy test suite thường là ASan trước, TSan cho các test đa luồng, MSan cho các đường dữ liệu nhạy cảm. [C-S33-004]

Một điểm dễ bỏ sót: Memcheck kiểm tra truy cập bộ nhớ và leak chứ không phát hiện data race giữa các luồng. ThreadSanitizer chuyên bắt data race, deadlock và thread leak nhưng yêu cầu gần như toàn bộ code được biên dịch với -fsanitize=thread; nếu thiếu, nó có thể bỏ sót race hoặc báo sai. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

So sánh trực tiếp Valgrind và ASan: Valgrind không cần biên dịch lại, mô phỏng toàn bộ lệnh và cả thư viện hệ thống (chậm 10 đến 50 lần) nên có thể báo lỗi trong code ngoài tầm kiểm soát; ASan chèn lúc biên dịch nên nhanh hơn (chậm khoảng 2 lần) nhưng đòi hỏi recompile và không hỗ trợ static linking, đồng thời có thể bỏ sót truy cập không căn lề chỉ tràn một phần do ánh xạ shadow 8:1. [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

Về lịch sử, hướng đi chung là chuyển từ dynamic binary instrumentation sang compiler instrumentation cộng runtime library. Valgrind không cần biên dịch lại nhưng chậm; các sanitizer (ASan, TSan, MSan, LSan) nhanh hơn nhờ chèn mã lúc biên dịch, và dần được tích hợp với nhau - ASan tích hợp LSan và bật mặc định trên Linux. [C-S33-006] (chưa xác minh: chi tiết lịch sử công cụ, chưa được đối chiếu chéo.)

Trong production, khoảng trống vẫn bỏ ngỏ: các sanitizer đều tuyên bố runtime không dành cho executable production, overhead lớn, và MemorySanitizer còn đòi instrument mọi thứ kể cả libc. Thực tế production phải dựa vào công cụ nhẹ như lsof và /proc, chấp nhận khoảng cách giữa lỗi tiềm ẩn và lỗi quan sát được. [C-S33-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Chạy `valgrind --leak-check=full ./prog`: khi chương trình kết thúc, Memcheck in LEAK SUMMARY phân loại definitely, indirectly, possibly lost và still reachable, kèm loss record có stack trace nơi cấp phát. Stack trace là phần giá trị nhất - nó chỉ thẳng dòng malloc gây rò rỉ, còn con số chỉ cho biết quy mô. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

Với LeakSanitizer: chương trình malloc(7) rồi gán mất con trỏ, biên dịch bằng clang với -fsanitize=address và chạy với ASAN_OPTIONS=detect_leaks=1 sẽ in ra Direct leak of 7 byte(s). Con số 7 khớp chính xác kích thước cấp phát - LSan theo dõi từng khối nên báo đúng số byte bị mất, khác với việc chỉ suy đoán từ RSS. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

Một ví dụ đọc shadow: giả sử vùng cấp phát 10 byte, nên word đầu tiên (8 byte) có shadow 0 - cả 8 byte hợp lệ - còn word thứ hai chỉ có 2 byte hợp lệ nên shadow bằng 2. Nếu chương trình ghi vào byte thứ ba của word thứ hai, đoạn kiểm tra đọc shadow 2, thấy chỉ số byte truy cập lớn hơn hoặc bằng 2, và báo lỗi ngay. Nếu vùng đã free, toàn bộ shadow của nó chuyển sang giá trị âm và mọi truy cập đều bị bắt - trừ khi vùng đã ra khỏi quarantine và được cấp lại. [C-S33-002]

Với tài nguyên hệ thống, quy trình nhẹ hơn nhiều: lsof -p <pid> liệt kê file đang mở kèm tên và descriptor; /proc/<pid>/fd cho danh sách số hiệu; /proc/<pid>/fdinfo/<n> cho metadata từng fd; /proc/<pid>/limits cho giới hạn. Kết hợp ba nguồn này đủ để nói fd thứ n là socket tới peer nào, thuộc loại gì, và còn bao nhiêu dư địa trước giới hạn - toàn bộ không cần dừng tiến trình. [C-S33-001]

## Sai lầm thường gặp
- Chỉ chạy Memcheck rồi kết luận là sạch: Memcheck không phát hiện data race. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Chạy TSan trên binary mà chỉ một phần code được instrument: kết quả có thể bỏ sót race hoặc báo sai. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Triển khai binary có sanitizer lên production: runtime của ASan, LSan, TSan và MSan không dành cho executable production. [C-S33-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Kỳ vọng ASan bắt mọi tràn: truy cập không căn lề chỉ tràn một phần có thể lọt qua ánh xạ shadow 8:1. [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Đo hiệu năng với sanitizer đang bật rồi dùng làm số liệu production: chi phí 2 đến 50 lần là của công cụ, không phải của chương trình. [C-S33-004]
- Đọc leak summary mà bỏ qua stack trace: phân loại lost chỉ là mức tin cậy, còn stack trace mới chỉ ra nơi cần sửa. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: công thức ánh xạ shadow của ASan là gì, và shadow bằng 0 có nghĩa gì?
2. Nhớ lại: Memcheck chậm khoảng bao nhiêu lần, và vì sao Nulgrind vẫn khoảng 4 lần?
3. Vận dụng: một test báo use-after-free nhưng chỉ đôi khi - quarantine của ASan giúp gì?
4. Vận dụng: bạn cần tìm data race trong một dịch vụ đa luồng - chọn công cụ nào và điều kiện biên dịch là gì?
5. Vận dụng: vì sao Valgrind có thể báo lỗi trong thư viện hệ thống còn ASan thì không?
6. Vận dụng: một khối 12 byte được cấp phát - shadow của hai word 8 byte tương ứng bằng bao nhiêu?

## Đọc thêm
- Valgrind core manual: https://valgrind.org/docs/manual/manual-core.html
- AddressSanitizer: https://clang.llvm.org/docs/AddressSanitizer.html
- LeakSanitizer: https://clang.llvm.org/docs/LeakSanitizer.html
- lsof(8): https://man7.org/linux/man-pages/man8/lsof.8.html
