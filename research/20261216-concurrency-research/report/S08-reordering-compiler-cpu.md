# S08 — Reordering: trình biên dịch và CPU được phép đổi thứ tự gì

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đặt ra thước đo nhất quán tuần tự (sequential consistency): mọi thao tác bộ nhớ như được xen kẽ trên một bộ nhớ duy nhất, giữ nguyên thứ tự chương trình trong từng luồng [C-S08-016]. Thước đo đó rất dễ nghĩ, nhưng cả compiler lẫn CPU hiện đại đều không tuân thủ nó khi có thể đổi thứ tự mà chương trình đơn luồng không nhận ra [C-S08-002]. Chương này mô tả đúng những gì được phép đổi, tầng nào đổi, và chỗ nào trực giác về một thứ tự chung cho mọi thứ sụp đổ.

## Câu hỏi của nhánh

Nhánh này trả lời một câu hẹp hơn câu hỏi chung của báo cáo: khi bỏ thước đo nhất quán tuần tự, những phép đổi thứ tự nào là hợp lệ, phép nào do compiler sinh ra và phép nào do phần cứng sinh ra, và mỗi phép phá vỡ trực giác nào của người viết code đồng thời? Một phép đổi thứ tự ở đây được hiểu là thay đổi thứ tự các truy cập bộ nhớ quan sát được so với thứ tự trong chương trình, miễn chương trình đơn luồng vẫn giữ nguyên kết quả [C-S08-001].

Phạm vi của nhánh là reordering trong một luồng và giữa các luồng trên cùng một máy, cho biến thường lẫn atomic; so sánh x86-TSO với ARM/POWER; và compiler của các ngôn ngữ C, C++, Go, Rust ở mức mô hình bộ nhớ của ngôn ngữ. Nhánh không trả lời cách chọn memory order cho một cấu trúc dữ liệu cụ thể (để chương S09), không đi vào cơ chế cache coherence của phần cứng (chương S10), và không trình bày định nghĩa toán học đầy đủ của các mô hình hình thức.

## Phân tích chi tiết

### Compiler được phép đổi thứ tự gì khi nó chỉ nhìn thấy một luồng?

Quy tắc nền của mọi compiler là as-if: chương trình sinh ra phải hành xử như chương trình nguồn, nhưng chỉ xét những gì một chương trình đơn luồng quan sát được. Vì thế compiler được đổi thứ tự load/store thường gần như tùy ý. Preshing đưa ví dụ tối thiểu: với `A = B + 1; B = 0;`, GCC -O2 sinh mã ghi `B` trước khi ghi `A`, một phép đảo hoàn toàn hợp lệ trong thế giới đơn luồng nhưng làm đổi thứ tự quan sát được khi `A`, `B` là biến chia sẻ [C-S08-004]. Điều này cho thấy compiler tôn trọng thứ tự tôi viết chỉ đúng khi không có luồng khác; câu hỏi tiếp theo là compiler có nghĩa vụ gì khi biết có luồng khác.

Biên giới của cái được phép không nằm ở có chia sẻ hay không mà ở mô hình bộ nhớ của ngôn ngữ. C++ coi data race là undefined behavior, nên compiler được phép giả định không có race khi tối ưu; Go cấm cụ thể hơn: không được tạo write mới ra biến chia sẻ, không kéo write ra khỏi nhánh, không giả định vòng lặp hay hàm được gọi sẽ kết thúc, không reload biến cục bộ từ bộ nhớ chia sẻ [C-S08-026]. Bornholt minh họa cùng ý bằng loop-invariant code motion đưa `X = 1` ra khỏi vòng lặp: chương trình một luồng in y hệt, nhưng khi luồng khác ghi `X`, chuỗi kết quả khác hẳn [C-S08-004]. Cùng một phép tối ưu vừa đúng vừa sai tùy ngữ cảnh đồng thời, và chính điều đó giải thích vì sao mô hình bộ nhớ ngôn ngữ phải tồn tại.

Hai dạng biến đổi của compiler đáng nhớ vì chúng phá những thứ trông như tự nhiên. Kernel docs cảnh báo compiler có thể phá control dependency, chẳng hạn kéo store ra khỏi `if` khi hai nhánh ghi cùng một giá trị, nên code kernel phải dùng READ_ONCE/WRITE_ONCE hoặc barrier tường minh thay vì tin vào thứ tự tự nhiên [C-S08-014]. Vòng busy-wait còn tệ hơn: compiler có thể giả định vòng lặp kết thúc và nâng load ra ngoài, khiến vòng chờ không bao giờ thoát [C-S08-015]. Khi chia sẻ dữ liệu, không có barrier không có nghĩa là không có phép biến đổi; câu hỏi kế tiếp là phần cứng tự nó đổi thứ tự gì.

### CPU đổi thứ tự gì trước khi một store kịp tới bộ nhớ chia sẻ?

Khi CPU ghi, giá trị thường vào store buffer của lõi trước khi ra bộ nhớ chia sẻ; một load sau đó có thể hoàn tất trước khi store rời buffer, đây chính là nguồn của StoreLoad reordering [C-S08-005]. Load của chính luồng đó được forward từ buffer của mình nên thấy store của mình sớm hơn người khác, nhưng nó không thấy được store buffer của lõi khác [C-S08-006]. Đó là toàn bộ cơ chế đằng sau kết quả hai lần đọc cùng thấy 0 trong litmus test store buffering.

Mô hình hóa lại, x86-TSO dùng write queue FIFO cộng bộ nhớ chung: các store tới bộ nhớ theo một thứ tự toàn cục mà mọi CPU đồng ý. ARM/POWER không có thứ tự đó: mỗi CPU được mô hình như có bản sao bộ nhớ riêng, write lan truyền độc lập, nên hai CPU có thể thấy hai biến theo hai thứ tự khác nhau [C-S08-007]. Vì vậy cùng một chương trình có thể cho đáp án khác nhau chỉ vì khác kiến trúc, và câu hỏi có cạnh happens-before hay không trở thành câu hỏi trung tâm thay cho đã đợi đủ lâu chưa.

Bốn loại đổi thứ tự cần phân biệt là LoadLoad, LoadStore, StoreStore và StoreLoad. Trên x86-TSO chỉ StoreLoad là quan sát được; ARM/POWER cho phép cả LoadLoad, LoadStore lẫn StoreLoad; còn StoreStore trên TSO bị FIFO write queue chặn [C-S08-023]. Bảng ở dưới tóm tắt các khác biệt này. Câu hỏi kế tiếp là vì sao những khác biệt đó lại làm sụp đổ trực giác về một thứ tự duy nhất.

### Vì sao trực giác về một thứ tự toàn cục là sai?

Litmus test IRIW cho hai luồng cùng ghi hai biến rồi hai luồng khác đọc chúng: trên ARM/POWER, người đọc thứ nhất có thể thấy `x` đổi trước `y` trong khi người đọc thứ hai thấy `y` đổi trước `x` [C-S08-024]. Không có thứ tự toàn cục nào giải thích được điều đó, dù coherence theo từng địa chỉ vẫn được giữ: mỗi biến có một thứ tự riêng mà mọi luồng đồng ý. Trực giác về một bộ nhớ duy nhất đúng ở mức từng địa chỉ nhưng sai ở mức nhiều địa chỉ.

Message passing cho bức tranh tầng lớp rõ hơn: kết quả `r1 = 1, r2 = 0` không bao giờ xảy ra trên SC hay x86, có thể xảy ra trên ARM/POWER, và với compiler dùng biến thường thì luôn có thể xảy ra [C-S08-025]. Nghĩa là tầng ngôn ngữ yếu hơn cả kiến trúc yếu nhất, vì compiler được tự do đổi thứ tự hơn cả phần cứng.

Thậm chí coherence cũng không được giữ ở tầng ngôn ngữ: chương trình biên dịch có thể vi phạm coherence, điều mà ARM/POWER vẫn bảo đảm, vì compiler được đổi thứ tự hai lần đọc cùng một biến [C-S08-019]. Thứ tự toàn cục vì thế không phải thuộc tính của phần cứng nói chung mà là thuộc tính từng mô hình bảo đảm, và mỗi mức mô hình mua được bằng một mức chi phí khác nhau.

### Lịch sử nào giải thích vì sao các mô hình hiện nay lại như vậy?

Lamport năm 1979 đặt sequential consistency làm mô hình chuẩn cho lập trình đa xử lý; hầu hết kiến trúc hiện đại chủ động hy sinh nó để tăng tốc, nên câu hỏi đúng không còn là có tuân thủ SC không mà là hy sinh phần nào của SC [C-S08-016]. Đây là lý do các mô hình bộ nhớ được viết bằng quan hệ happens-before và những litmus test cụ thể, chứ không bằng một mệnh đề mạnh hay yếu.

Lịch sử x86 minh họa vì sao mô tả hình thức lại khó. Plan 9 chạy trên Pentium Pro năm 1997 gặp đúng store-buffer litmus trong khi manual Intel còn mơ hồ về thứ tự; white paper Intel 2007 mô tả mô hình TLO+CC yếu hơn TSO và bị phần cứng thật vi phạm; sau các tranh luận, mô hình x86-TSO được đề xuất và được các hãng chấp nhận trong manual năm 2008 [C-S08-017]. Bài học là mô hình hình thức phải khớp cả manual lẫn silicon, và khoảng cách giữa được phép với quan sát được là nguồn bug tương lai.

### Ví dụ nào cho thấy lần đọc thấy giá trị không thể có?

Ví dụ kinh điển là store buffering: hai luồng lần lượt `x = 1; r1 = y` và `y = 1; r2 = x`. Nhất quán tuần tự cấm `r1 = r2 = 0`, nhưng x86-TSO cho phép và thí nghiệm trên phần cứng x86 thật đã quan sát được kết quả đó [C-S08-009]. Preshing đo trên Intel Xeon W3520 chạy Cygwin thấy reorder khoảng một lần mỗi 6600 vòng lặp, hiếm hơn nhiều trên Core 2 Duo E6300 [C-S08-008] — kết quả này chưa xác minh vì chỉ có một bài đo duy nhất, chưa được lặp lại độc lập. Thêm `mfence` hoặc một lệnh có khóa thì hiện tượng biến mất [C-S08-011].

Điều này cho thấy reorder không chỉ tồn tại trên giấy: nó xảy ra thật, hiếm đến mức bug khó tái hiện và dễ bị cho là lỗi logic. Phản chứng cũng rõ: nếu thay `mfence` bằng compiler barrier thuần, compiler thôi đổi thứ tự nhưng CPU vẫn đổi, và hiện tượng quay lại [C-S08-012]. Hiệu năng mà reordering mang lại là có thật [C-S08-010], nhưng cái giá là phải hiểu đúng tầng nào đang đổi thứ tự.

## Bảng so sánh hoặc ma trận

Bảng: Kết quả các litmus test quen thuộc theo tầng thực thi (nguồn cho các ô: [C-S08-018], [C-S08-019], [C-S08-024], [C-S08-025]).

| Litmus test | SC | x86-TSO | ARM/POWER |
|---|---|---|---|
| Message passing (`r1=1, r2=0`) | không | không | có |
| Store buffering (`r1=0, r2=0`) | không | có | có |
| Load buffering (`r1=1, r2=1`) | không | không | có |
| IRIW | không | không | có |
| Coherence | không | không | không |

Đọc bảng, tiêu chí quyết định là loại reorder mà từng kiến trúc cho phép: nơi StoreStore/LoadLoad/LoadStore bị chặn thì kết quả tương ứng bị cấm, nơi chỉ StoreLoad được phép thì chỉ store buffering lọt. Thêm cột compiler vào bức tranh: message passing và cả coherence đều trở thành có với biến thường [C-S08-019] [C-S08-025], nên cột compiler là cột yếu nhất chứ không phải ARM/POWER. Barrier cần đặt cũng suy ra từ bảng: trên x86 chỉ cần StoreLoad, trên ARM/POWER cần thêm các barrier khác [C-S08-023].

## Điểm nghẽn & rủi ro

Chi phí là điểm nghẽn đầu tiên. StoreLoad thường đắt nhất vì buộc loại bỏ cơ chế bypass store buffer; barrier có thể tốn hàng trăm chu kỳ, và trên x86 StoreLoad là loại barrier duy nhất thực sự cần thiết [C-S08-011]. `seq_cst` dễ lập luận nhất nhưng cần full fence trên mọi hệ đa nhân và có thể trở thành nút cổ chai; `acquire`/`release` thường đủ và rẻ hơn [C-S08-029]. Với atomic, `acquire` cấm dời read/write lên trước load, `release` cấm dời xuống sau store, `relaxed` chỉ giữ atomicity cùng modification order, còn `seq_cst` thêm total order [C-S08-027]; coherence vẫn ràng buộc compiler kể cả với relaxed load [C-S08-028].

Rủi ro thực tế lớn nhất là mẫu publish sai: ghi dữ liệu rồi ghi cờ mà thiếu release/acquire thì luồng đọc có thể thấy cờ trước và đọc dữ liệu cũ, double-checked locking kiểu đó có thể in chuỗi rỗng thay vì `hello, world` [C-S08-013]. Hai niềm tin nguy hiểm tiếp theo là tắt optimization là hết lo và CPU in-order thì không cần quan tâm: phần cứng vẫn reorder và compiler vẫn biến đổi mã khi không tối ưu [C-S08-012]. Cộng thêm control dependency bị phá [C-S08-014] và busy-wait bị nâng load [C-S08-015], ta có đủ lý do để mọi vòng đồng bộ nằm trong thư viện chuẩn thay vì tự viết.

Rủi ro dài hạn mang tính hình thức: vấn đề out-of-thin-air vẫn mở, chưa có định nghĩa hình thức hoàn chỉnh cho relaxed atomics [C-S08-003] [C-S08-020]; consume ordering gần như không được compiler hiện thực đúng và thường bị nâng lên acquire [C-S08-022]; ngay mô hình phần cứng yếu cũng từng phải sửa sau khi phát hiện hành vi mới [C-S08-021]. Kết luận thực dụng: một chương trình đúng theo mô hình vẫn nên giữ mã đồng bộ trong thư viện chuẩn hoặc dùng API đã được kiểm chứng.

## Điều chỉnh nhận thức

Sau nhánh này, bốn hiểu biết trước đây phải sửa. Một là CPU thực thi từng lệnh tuần tự: thực tế có bốn loại reorder với mức cho phép tùy kiến trúc [C-S08-023]. Hai là compiler chỉ đổi thứ tự khi vô hại: nó chỉ vô hại với chương trình đơn luồng, còn với chương trình đồng thời thì chính phép tối ưu hợp lệ lại tạo ra hành vi mới [C-S08-004]. Ba là x86 không reorder: x86 vẫn cho StoreLoad, nên store buffering vẫn xảy ra [C-S08-009]. Bốn là tắt tối ưu là xong: phần cứng vẫn đổi thứ tự độc lập với compiler [C-S08-012].

Câu hỏi còn mở đúng như tài liệu nguồn còn mở: định nghĩa hình thức nào cho relaxed atomics sẽ loại trừ được out-of-thin-air mà không cấm các tối ưu cần thiết, và consume ordering có bao giờ được hiện thực đúng không [C-S08-020] [C-S08-022]. Chi tiết chính thức của mô hình ARM còn cần đối chiếu thêm với tài liệu kiến trúc gốc. Bước tiếp theo của mạch chương là đi từ được đổi thứ tự gì sang chọn mức order nào: chương S09 sẽ ghép acquire/release thành các cạnh happens-before cụ thể và so sánh cái giá của bốn mức.
