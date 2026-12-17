# S10 — Visibility và cache coherence: vì sao dữ liệu «cũ» vẫn đọc được

<!-- drp-meta: profile=report kind=deep_dive -->

Hai lõi chạy song song có thể đọc ra 0 từ một biến mà lõi kia đã ghi 1 từ lâu, dù cache của máy vẫn hoàn toàn nhất quán [C-S10-006]. Hiện tượng này không phải lỗi của giao thức cache; nó là hệ quả của việc hai câu hỏi khác nhau bị gộp làm một: các bản sao của *cùng một* địa chỉ có khớp nhau không, và các thao tác trên *những địa chỉ khác nhau* được phép hiện ra theo thứ tự nào. Chương này tách hai câu hỏi đó, rồi đi theo con đường từ dòng cache, qua bộ đệm ghi, tới hàng rào bộ nhớ và khái niệm happens-before của ngôn ngữ lập trình.

## Câu hỏi của nhánh

Nếu cache phần cứng vẫn nhất quán thì vì sao chương trình vẫn thấy dữ liệu cũ, và coherence thực sự bảo đảm điều gì cho một địa chỉ?

## Phân tích chi tiết

### Coherence bảo đảm gì cho một địa chỉ?

**Cache coherence** là bảo đảm phần cứng cho từng địa chỉ riêng lẻ: các lần ghi vào cùng một địa chỉ được tuần tự hóa thành một thứ tự duy nhất mà mọi lõi đều đồng ý, và một lần đọc trả về giá trị của lần ghi đứng ngay trước nó trong thứ tự ấy [C-S10-001]. Đó là một hợp đồng hẹp. Nó không nói gì về thứ tự giữa hai địa chỉ khác nhau; phần đó thuộc về memory consistency model [C-S10-002].

Cơ chế đứng sau hợp đồng này là quản lý quyền sở hữu theo dòng cache: đơn vị được bảo vệ là cả dòng, không phải từng biến, nên hai biến độc lập nằm chung dòng vẫn tranh chấp quyền sở hữu với nhau [C-S10-020]. Đây là **False sharing**: không có dữ liệu nào thực sự được chia sẻ, nhưng phần cứng vẫn hành xử như có.

Một litmus test cho thấy coherence mạnh tới mức nào: hai luồng cùng đọc một biến hai lần. Nếu luồng thứ nhất thấy thứ tự ghi 1 rồi 2, luồng thứ hai không thể thấy ngược lại 2 rồi 1, vì mọi luồng phải đồng ý về một thứ tự toàn cục cho các ghi vào cùng địa chỉ. Kết quả này bị cấm trên mọi mô hình, kể cả ARM/POWER [C-S10-019]. Coherence vì thế là nền chung mà ngay cả kiến trúc yếu nhất cũng phải giữ.

Điều cần mang sang phần sau là: coherence trả lời câu hỏi *giá trị nào* cho một địa chỉ, chứ chưa trả lời câu hỏi *khi nào* thay đổi ở địa chỉ này hiện ra so với thay đổi ở địa chỉ khác [C-S10-012]. Khoảng trống giữa hai câu hỏi chính là nơi dữ liệu cũ sinh ra.

### Vì sao thứ tự giữa hai địa chỉ lại khác?

Nút thắt đầu tiên nằm ở phía ghi. Một lõi không cần chờ dòng cache về tay mình mới coi lệnh ghi là xong: giá trị được đặt vào store buffer, lệnh retire, và lõi tiếp tục chạy. Lõi đó thấy giá trị của mình qua store forwarding, nhưng các lõi khác chỉ thấy khi mục trong bộ đệm được đẩy vào cache [C-S10-003]. Trong x86-TSO, bộ đệm này là FIFO và mọi lõi đồng ý về thứ tự tổng của các ghi khi chúng tới bộ nhớ chung [C-S10-005].

Hệ quả hiện ra ngay với mẫu cờ hiệu:

```
// luồng sản xuất          // luồng tiêu thụ
data = 42;                 while (flag == 0) { }
flag = 1;                  doc(data);
```

Vì `data` và `flag` là hai địa chỉ khác nhau, luồng tiêu thụ có thể thấy `flag` đã bằng 1 trong khi `data` vẫn là 0: lần ghi `flag` kịp ra khỏi bộ đệm, còn lần ghi `data` thì chưa. Assertion kiểu này thất bại dù không có lần ghi nào bị mất [C-S10-004]. Nếu đổi lại: đặt một hàng rào đầy đủ giữa hai lần ghi ở luồng sản xuất, thứ tự sẽ được bảo toàn và assertion qua.

Phía đọc có nút thắt đối xứng. Khi nhận yêu cầu invalidate, CPU có thể đưa nó vào invalidate queue và trả lời xác nhận ngay, rồi mới áp dụng vô hiệu hóa sau; trong khoảng đó một load vẫn đọc được bản cache cũ. Read barrier buộc các invalidate đang chờ phải được xử lý xong trước những load tiếp theo [C-S10-026]. Vì thế hàng rào phải xuất hiện ở *cả hai phía*: bên ghi để đẩy dữ liệu ra, bên đọc để kéo invalidate vào.

Ví dụ Dekker gói gọn toàn bộ câu chuyện: hai luồng cùng ghi cờ của mình rồi đọc cờ kia. Trên sequential consistency, ít nhất một luồng phải thấy 1; nhưng trên x86-TSO, cả hai đều có thể đọc 0 vì cả hai lần ghi còn nằm trong bộ đệm khi các lần đọc chạy [C-S10-006]. Không phải cache mất nhất quán; chỉ là thứ tự *giữa hai địa chỉ* không được bảo đảm.

Cuối cùng, nguồn dữ liệu cũ không chỉ là phần cứng. Trình biên dịch được phép đổi thứ tự các truy cập bộ nhớ không đồng bộ hoặc giữ giá trị trong thanh ghi, nên memory model phải ràng buộc cả compiler lẫn CPU [C-S10-008]. Một vòng lặp chờ trên biến không volatile thậm chí có thể không bao giờ dừng vì compiler đọc biến một lần rồi tái sử dụng giá trị trong thanh ghi [C-S10-009].

### Hàng rào phần cứng hiện thực hóa happens-before ra sao?

Mô hình lý tưởng là **Sequential consistency**: tồn tại một thứ tự toàn cục của mọi thao tác bộ nhớ, giữ thứ tự chương trình trong từng luồng, và mỗi lần đọc thấy lần ghi gần nhất đứng trước nó [C-S10-014]. Đây là mốc lý tưởng; phần cứng thương mại thường nới lỏng nó [C-S10-017].

Ba mức thường gặp khác nhau đúng ở tập đó: sequential consistency cấm mọi đổi thứ tự; TSO chỉ cho load vượt store trước nó nhờ store buffer FIFO; mô hình yếu cho phép gần như mọi cặp truy cập độc lập bị đổi thứ tự [C-S10-017]. Vì vậy kết quả message-passing với r1 = 1, r2 = 0 bị cấm trên x86 nhưng lại được phép trên ARM/POWER, nơi các lần ghi từ một lõi có thể lan truyền tới các lõi khác theo những thứ tự khác nhau [C-S10-018].

Ngay cả x86 cũng không miễn nhiễm: nó cho phép load vượt store trước nó, nên Dekker hay Peterson vẫn sai nếu thiếu hàng rào đầy đủ [C-S10-030]. Hàng rào đầy đủ buộc flush store buffer, tốn vài chục chu kỳ, và đó là cái giá cho thứ tự store-trước-load mà acquire/release không tự tạo ra [C-S10-007]. Đánh đổi cốt lõi là: store buffer giữ throughput bằng cách ẩn độ trễ invalidate, nhưng mở ra cửa sổ mà các lõi khác thấy dữ liệu cũ, và hàng rào đóng cửa sổ đó với chi phí mỗi lần [C-S10-031]. Nếu thay hàng rào đầy đủ bằng một cặp acquire/release yếu hơn, chương trình có thể vẫn đúng ở chỗ khác nhưng mất bảo đảm cho đúng cặp store-load này.

Acquire và release là hàng rào một chiều: release bảo đảm mọi truy cập trước nó hoàn tất trước thao tác sau nó; acquire bảo đảm mọi truy cập sau nó chờ các thao tác trước. Một cặp release-acquire trên cùng một biến tạo ra cạnh happens-before, và đó chính là cách phần cứng hiện thực hóa quan hệ mà lập trình viên nhìn thấy [C-S10-027].

Ở mức ngôn ngữ, hợp đồng chung là DRF-SC: nếu chương trình không có data race, mọi thực thi của nó có thể được giải thích bằng một xen kẽ tuần tự nhất quán [C-S10-034]. Java `volatile` và atomic của Go nằm ở mức tuần tự nhất quán, còn C++ và Rust cho phép chọn relaxed, acquire hay release để trả giá thấp hơn; lập trình viên phải tự chứng minh mức đã chọn là đủ [C-S10-033].

### Mô hình bộ nhớ đã tiến hóa từ đâu?

Định nghĩa sequential consistency có từ bài báo năm 1979 của Lamport, và tới nay vẫn là mô hình tham chiếu để lập luận đúng đắn cho chương trình đa xử lý [C-S10-013]. Trong thập niên 1990, mô hình bộ nhớ x86 gần như không được ghi rõ; chỉ tới whitepaper Intel 2007 mới có mô tả chính thức nhưng còn yếu hơn TSO, rồi x86-TSO được đề xuất và được các hãng chấp nhận trong tài liệu giai đoạn 2008-2010 [C-S10-015].

Song song đó, Java Memory Model được viết lại qua JSR-133 năm 2004 để sửa những lỗ hổng cho phép final field trông như đổi giá trị, và để double-checked locking hoạt động khi có volatile; JLS 17 hiện hành mô tả bằng happens-before thay vì chi tiết phần cứng [C-S10-016]. Điều này cho thấy hướng tiến hóa chung: từ mô tả vật lý của cache sang một quan hệ thứ tự trừu tượng mà cả compiler lẫn CPU cùng phải tôn trọng.

### Vì sao lỗi này vẫn lọt qua kiểm thử?

Các hành vi yếu có thể cực hiếm. Một litmus test amd3 chỉ được quan sát 4 lần trên 3,2 tỷ lần chạy trên một cấu hình cụ thể [C-S10-028]. Vì vậy chạy test nhiều lần trên một máy không chứng minh được gì; một chương trình sai vẫn có thể xanh trên hàng triệu lần chạy.

Lỗi còn dễ lọt vì các mẫu kinh điển trông rất đúng. Double-checked locking không có volatile có thể trả về đối tượng chưa khởi tạo xong do ghi tham chiếu và ghi field bên trong bị đổi thứ tự; từ Java 5, volatile trên trường tham chiếu tạo đủ happens-before để sửa [C-S10-010]. Nhưng volatile không biến phép đọc-sửa-ghi phức hợp thành nguyên tử, nên `i++` trên biến volatile vẫn mất cập nhật [C-S10-011]. Và dùng `synchronized (new Object())` làm hàng rào là vô nghĩa, vì không luồng nào khác đồng bộ trên cùng monitor; compiler thậm chí có thể xóa nó [C-S10-029].

Một rủi ro sâu hơn: mô hình phần cứng có thể cho phép nhiều hành vi hơn phần cứng thực tế thể hiện, nên chương trình vô tình dựa vào hành vi mạnh hơn; khi chip mới yếu hơn, chương trình vỡ dù hành vi đó vẫn hợp lệ theo mô hình [C-S10-024]. Đây không phải lỗi của người viết code đơn thuần, mà là khoảng cách giữa đặc tả và thực tế.

### Vấn đề gì còn mở?

Mô hình bộ nhớ vẫn là lĩnh vực nghiên cứu đang hoạt động. Mô hình C++11 được biết là phức tạp và có lỗi, còn việc chứng minh chương trình đúng trên phần cứng yếu vẫn cần các mô hình hình thức chính xác, vì đặc tả văn xuôi của nhà sản xuất từng mơ hồ và thậm chí không khớp phần cứng thật [C-S10-025]. Câu hỏi mở đáng theo dõi là: liệu công cụ kiểm chứng và kiểm thử tự động có theo kịp các kiến trúc ngày càng dị thể hay không.

## Bảng so sánh hoặc ma trận

Bảng: Ba tầng bảo đảm khác nhau khi trả lời câu hỏi vì sao dữ liệu cũ vẫn đọc được.

| Tiêu chí | Coherence (một địa chỉ) | Memory consistency (nhiều địa chỉ) | Happens-before (ngôn ngữ) |
|---|---|---|---|
| Câu hỏi nó trả lời | Các bản sao của cùng một địa chỉ có khớp nhau không? | Thao tác trên các địa chỉ khác nhau được quan sát theo thứ tự nào? | Hai thao tác có bảo đảm khả kiến cho nhau không? |
| Bảo đảm cốt lõi | Một thứ tự ghi duy nhất cho mọi lõi [C-S10-001] | Thứ tự giữa các địa chỉ do mô hình quy định [C-S10-002] | Thứ tự từng phần bắc cầu qua program order và synchronizes-with [C-S10-014] |
| Cơ chế điển hình | Giao thức invalidate theo dòng cache [C-S10-020] | Store buffer, invalidate queue, hàng rào [C-S10-003] | Cặp release-acquire [C-S10-027] |
| Ví dụ vi phạm | Hiếm: hai luồng thấy thứ tự ghi ngược nhau [C-S10-019] | Dekker: cả hai luồng đọc 0 [C-S10-006] | Cờ đã bật nhưng dữ liệu vẫn cũ [C-S10-004] |
| Chi phí | Duy trì giao thức cache | Hàng rào đầy đủ: vài chục chu kỳ [C-S10-007] | Tùy mức order đã chọn [C-S10-033] |

Điều quyết định cách đọc bảng này là loại câu hỏi bạn đang hỏi, không phải loại máy bạn đang chạy. Nếu câu hỏi là giá trị nào của một biến, coherence là đủ; nếu câu hỏi là thay đổi nào hiện ra trước thay đổi nào, phải nhìn sang consistency; và nếu câu hỏi là chương trình của tôi có được bảo đảm không, thì happens-before của ngôn ngữ mới là thứ có hiệu lực thi hành.

## Điểm nghẽn & rủi ro

Điểm nghẽn thực tế thường gặp nhất không phải là một lỗi đúng/sai mà là false sharing: hai biến độc lập nằm chung dòng cache khiến mỗi lần ghi phải kéo dòng từ lõi kia về, và chi phí có thể lớn gấp nhiều lần so với layout tách dòng [C-S10-020] [C-S10-021]. Trong một phép đo bốn luồng, tăng atomic trên dòng dùng chung mất khoảng 135,7 ns so với 6,3 ns khi tách dòng, tức khoảng 21,7 lần [C-S10-021]. Rủi ro thứ hai là khoảng cách giữa mô hình và phần cứng thật: chương trình viết đúng theo những gì phần cứng hiện tại thể hiện vẫn có thể vỡ trên chip mới vì mô hình cho phép nhiều hơn những gì đã quan sát [C-S10-024]. Rủi ro thứ ba là kiểm thử: các hành vi yếu có thể cực hiếm, như 4 lần trên 3,2 tỷ lần chạy [C-S10-028], nên test suite xanh không phải bằng chứng đúng đắn. Cuối cùng, mô hình C++11 được biết là phức tạp và có lỗi [C-S10-025], nên các kết luận dựa hoàn toàn vào một mô hình ngôn ngữ cũng nên được kiểm chứng trên phần cứng thật.

## Điều chỉnh nhận thức

Trực giác trước chương này thường là: cache đã nhất quán thì dữ liệu phải mới. Sau chương này, trực giác đúng hơn là: coherence chỉ là hợp đồng cho từng địa chỉ [C-S10-001] [C-S10-002]; dữ liệu cũ xuất hiện vì thứ tự giữa các địa chỉ do memory consistency model quy định, và store buffer cùng invalidate queue là nơi thứ tự đó bị nới lỏng [C-S10-003] [C-S10-026]. Công cụ để lập trình viên kiểm soát không phải là hiểu sâu giao thức cache, mà là thiết lập happens-before đúng: release-acquire, khóa, volatile hay atomic [C-S10-027] [C-S10-033]. Điều còn phải sửa là thói quen suy luận bằng một lần chạy thử: vì hành vi yếu có thể cực hiếm [C-S10-028], nên cần suy luận theo mô hình và kiểm thử trên nhiều kiến trúc, và câu hỏi vẫn mở là làm sao chứng minh điều đó một cách hình thức [C-S10-025].
