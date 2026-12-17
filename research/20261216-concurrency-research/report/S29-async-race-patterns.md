# S29 — Các race async điển hình: check-then-act, lost update, TOCTOU

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra rằng trong mô hình async một luồng, mỗi await là một điểm xen kẽ: hàm nhường quyền điều khiển, callback khác chạy, rồi hàm tiếp tục trong một thế giới có thể đã khác [C-S29-005]. Câu hỏi của chương này là những hình dạng lỗi nào lặp lại quanh những điểm xen kẽ đó. Ba cái tên hay gặp nhất là check-then-act, lost update và TOCTOU; nhìn kỹ thì chúng là ba cách nhìn của cùng một vấn đề: một quyết định được đưa ra dựa trên trạng thái, rồi hành động dựa trên quyết định đó, trong khi trạng thái có thể đã đổi [C-S29-004].

## Câu hỏi của nhánh

Những mẫu race nào xuất hiện thường xuyên nhất trong code async, và mỗi mẫu sai ở đúng khoảng thời gian nào?

Câu hỏi này hẹp hơn câu hỏi chung về race condition: nó không hỏi race là gì, mà hỏi ba mẫu cụ thể sai ở đâu trên trục thời gian. Các mẫu hay gặp gồm check-then-act, lost update hay read-modify-write, response đến sai thứ tự, double submit và cache stampede [C-S29-031]. Câu trả lời ngắn: check-then-act sai giữa lúc kiểm tra và lúc hành động; lost update sai giữa lúc đọc và lúc ghi; TOCTOU sai giữa lúc kiểm tra tài nguyên và lúc dùng tài nguyên, và cửa sổ đó có thể bị kẻ tấn công kéo dài [C-S29-033] [C-S29-003].

## Phân tích chi tiết

### Check-then-act sai ở khoảng thời gian nào?

Check-then-act là mẫu ba bước: đọc trạng thái chia sẻ, quyết định dựa trên giá trị vừa đọc, rồi hành động [C-S29-001]. Trong code đồng bộ, ba bước này thường dính nhau đến mức không ai tách chúng ra. Trong code async, chúng bị tách đúng tại mỗi await: đoạn mã giữa hai await chạy liên tục, nhưng một await chen vào giữa check và act là đủ để callback khác chạy và đổi trạng thái [C-S29-005]. Cửa sổ nguy hiểm vì thế không phải một khoảng nano giây mà là khoảng cách, tính bằng thao tác, giữa chỗ đọc trạng thái và chỗ dùng nó [C-S29-033].

Ví dụ rút tiền là dạng tối giản. Số dư ban đầu 100; hai lời gọi rút 30 và 50 cùng chạy; cả hai đọc 100 trước khi bên nào ghi, nên bên rút 30 ghi 70 rồi bên rút 50 ghi 50 dựa trên cùng giá trị cũ; kết quả in ra 50 thay vì 20, và khoản rút 30 biến mất [C-S29-011]. Không có luồng thứ hai nào ở đây: chỉ có hai continuation xen kẽ tại await. Cùng cơ chế đó làm hai người cùng đặt được một ghế: cả hai thấy ghế trống trước khi bên nào đánh dấu đã đặt [C-S29-006].

Ví dụ thư viện của MIT cho thấy mẫu này tinh vi hơn khi có nhiều tài nguyên. Frodo thấy Fellowship còn trong thư viện nhưng phải chờ Two Towers; trong lúc chờ, Gandalf mượn mất Fellowship; Frodo tỉnh dậy và hoàn tất mượn cả hai, khiến một cuốn sách vừa nằm trong thư viện vừa nằm trong sổ mượn của hai người [C-S29-012]. Độ dài cửa sổ đúng bằng thời gian Frodo chờ Two Towers [C-S29-034]. Điều này cho thấy kiểm tra lại cẩn thận hơn không giải quyết gốc rễ: vấn đề là giữa check và act có một khoảng trống mà trạng thái được phép đổi.

Cách sửa vì thế không phải kiểm tra kỹ hơn mà là làm cho check và act thành một thao tác không thể chia cắt [C-S29-001]. Trong một tiến trình, điều đó nghĩa là khóa phải được lấy trước khi kiểm tra và giữ đến sau khi hành động, chứ không phải khóa quanh riêng phần ghi [C-S29-019]. Một biến thể thực dụng là giữ chỗ trước: đánh dấu tài nguyên đã thuộc về mình bằng một bước đồng bộ, rồi mới thực hiện phần chậm và trả lại nếu thất bại [C-S29-032]. Con số từ một nguồn duy nhất T3 cho thấy quy mô của vấn đề: trong 252 cách xen kẽ, 210 cách thực hiện hành động hai lần, và khóa chỉ quanh phần ghi vẫn để 8/14 cách sai [C-S29-013] — số liệu này chưa xác minh vì chỉ có một nguồn, cần Critic kiểm chứng độc lập.

### Lost update xảy ra khi hai continuation cùng ghi?

Lost update là hiện tượng hai giao dịch cùng đọc một giá trị rồi cùng ghi, khiến ghi của bên này xóa mất hiệu ứng của bên kia dù cả hai đều thành công [C-S29-002]. Trong code async, nó là hệ quả trực tiếp của read-modify-write trải qua await: giá trị đọc trước await có thể đã lỗi thời khi ghi sau await [C-S29-007]. Biểu thức x += await y là ví dụ sắc nhất, vì JavaScript đọc x trước khi chờ y và chỉ ghi lại sau khi y xong; nếu x bị cập nhật trong lúc chờ, kết quả được ghi là tổng dựa trên giá trị cũ [C-S29-022].

Trong đa luồng, cùng lỗi đó có ở mức thấp hơn: c++ không phải một lệnh mà là đọc, tăng, ghi, và hai luồng xen kẽ ba bước làm một trong hai kết quả bị đè [C-S29-008]. Điều đáng chú ý là dù nguyên nhân khác nhau (await ở async, preemption ở thread), hình dạng trace lại giống nhau: hai bên đọc cùng giá trị cũ, mỗi bên tính kết quả riêng, bên ghi sau thắng [C-S29-008].

Trong cơ sở dữ liệu, lost update có tên chính thức là hiện tượng P4, được Berenson và cộng sự định nghĩa trong bài phê bình các mức isolation ANSI SQL năm 1995 và được PostgreSQL dẫn lại [C-S29-024]. Read Committed cho phép nó, còn Snapshot Isolation và Repeatable Read về lý thuyết loại bỏ nó [C-S29-018]. PostgreSQL hiện thực Repeatable Read theo hướng first-updater-win: giao dịch cập nhật sau bị hủy với lỗi serialization thay vì ghi đè, và ứng dụng phải chạy lại giao dịch [C-S29-017]; trace cụ thể là Tx_A commit trước, Tx_B ở Repeatable Read nhận lỗi khi cập nhật cùng hàng [C-S29-014]. Khi không biết thứ tự vi thao tác, có thể phát hiện lost update bằng quy tắc: hai giao dịch cùng đọc một giá trị, cùng ghi, và không bên nào thấy ghi của bên kia [C-S29-028].

Cách sửa đi theo ba mức. Trong bộ nhớ, dùng thao tác nguyên tử hoặc mutex promise để tuần tự hóa toàn bộ read-modify-write [C-S29-032] [C-S29-015]. Ở ranh giới hệ thống, dùng thao tác có điều kiện do chính hệ thống cung cấp thay vì đọc rồi ghi [C-S29-016]. Trong cơ sở dữ liệu, hoặc nâng mức isolation và chấp nhận retry [C-S29-017], hoặc dùng câu lệnh có điều kiện hay khóa hàng để biến check và act thành một bước.

### TOCTOU khác gì ở ranh giới tài nguyên ngoài?

TOCTOU là lớp lỗi trong đó chương trình kiểm tra trạng thái tài nguyên trước khi dùng, nhưng trạng thái có thể đổi giữa hai thời điểm làm kết quả kiểm tra hết hiệu lực [C-S29-003]. Nói cách khác, đây chính là check-then-act áp lên tài nguyên nằm ngoài bộ nhớ chương trình; tài liệu bảo mật gọi nó là TOCTOU vì kẻ tấn công có thể chủ động mở rộng cửa sổ [C-S29-004].

Ví dụ kinh điển là tệp. access() kiểm tra quyền, fopen() mở tệp; cả hai thao tác trên tên tệp chứ không trên handle, nên giữa hai lời gọi kẻ tấn công có thể thay tệp bằng symlink hoặc hard link trỏ đến đích khác [C-S29-009]. Với chương trình setuid, điều đó biến một kiểm tra quyền thành đường nâng quyền: chương trình tưởng mình đang ghi tệp người dùng được phép, nhưng thực ra ghi tệp khác với quyền root [C-S29-021]. Man page của access(2) vì thế khuyến nghị tránh dùng nó để kiểm tra trước khi mở [C-S29-021]. Mọi thao tác chen vào giữa check và use đều làm cửa sổ rộng hơn, nên một lời gọi in ấn hay một lần chuyển ngữ cảnh cũng đủ là đồng phạm [C-S29-010].

Cách sửa đúng bản chất là bỏ khoảng cách: dùng handle thay tên (mở trước, kiểm tra sau trên descriptor), hoặc dùng thao tác nguyên tử do hệ thống cung cấp như O_CREAT|O_EXCL để vừa kiểm tra vừa tạo trong một lời gọi [C-S29-016]. Điều này cũng đúng khi tài nguyên là hàng trong cơ sở dữ liệu hay key trong cache: khóa cục bộ không bao giờ phủ được trạng thái nằm ở tiến trình khác, nên cần thao tác có điều kiện do chính hệ thống sở hữu trạng thái thực thi [C-S29-026]. Message passing cũng không miễn nhiễm: giao thức LOOK rồi TAKE (hỏi còn bao nhiêu rồi mới lấy) là check-then-act qua hai message, và ba người lịch sự có thể cùng rút cạn tủ lạnh xuống mức âm [C-S29-027].

## Bảng so sánh hoặc ma trận

Bảng: Ba mẫu race async theo đối tượng kiểm tra, nơi trạng thái sống, hệ quả và cách sửa khả thi.

| Tiêu chí | Check-then-act | Lost update | TOCTOU |
|---|---|---|---|
| Điều được kiểm tra | điều kiện trạng thái (còn chỗ, đủ tiền, key chưa có) | giá trị dữ liệu đã đọc | thuộc tính tài nguyên (quyền, tồn tại, thời gian sửa) |
| Nơi trạng thái sống | biến, cấu trúc dữ liệu trong tiến trình | biến, hàng DB, tệp | filesystem, DB, dịch vụ ngoài |
| Cửa sổ | giữa check và act, thường quanh await | giữa read và write | giữa check và use, có thể bị kéo dài |
| Hệ quả điển hình | hành động chạy hai lần hoặc sai điều kiện | một cập nhật bị ghi đè | vượt quyền, ghi nhầm tài nguyên |
| Sửa trong tiến trình | khóa bao trọn check+act, claim đồng bộ | atomic RMW, mutex | không đủ |
| Sửa ở ranh giới ngoài | thao tác có điều kiện | isolation + retry, cập nhật có điều kiện | handle thay tên, O_EXCL, đổi quyền tạm thời |

Tiêu chí quyết định cách sửa là trạng thái nằm ở đâu, chứ không phải tên gọi của mẫu [C-S29-004]. Nếu mọi tác nhân chia sẻ cùng bộ nhớ, loại trừ tương hỗ là đủ và rẻ nhất [C-S29-015]. Nếu trạng thái nằm ở hệ thống khác, chỉ thao tác do hệ thống đó thực thi nguyên tử mới đóng được cửa sổ [C-S29-026] [C-S29-016]; còn nếu rủi ro là mất cập nhật trong giao dịch, mức isolation và retry là công cụ đúng [C-S29-017].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là giả định sai rằng một luồng thì an toàn. Await vẫn tạo điểm xen kẽ, nên mọi bất biến đọc-rồi-ghi qua await đều có thể bị phá mà không cần thread nào [C-S29-020]. Rủi ro thứ hai là khóa đặt sai chỗ: khóa quanh phần ghi không che cửa sổ giữa check và act, và một khóa chỉ có tác dụng nếu mọi tác nhân cùng lấy nó [C-S29-019]. Rủi ro thứ ba là bỏ qua mặc định của hệ thống: PostgreSQL mặc định Read Committed, vốn cho phép lost update trong một số tình huống, nên code đúng logic vẫn có thể sai dữ liệu nếu thiếu retry hoặc thiếu cập nhật có điều kiện [C-S29-018] [C-S29-017].

Một điểm nghẽn nữa là khả năng phát hiện. Race phụ thuộc lịch trình nên hiếm khi tái hiện trong test; ThreadSanitizer chỉ thấy data race theo happens-before, không thấy vi phạm bất biến kiểu check-then-act, và chiến lược thực dụng là thêm độ trễ có kiểm soát cùng rà soát mọi biến đọc trước await rồi ghi sau await [C-S29-029]. Với TOCTOU, CWE còn ghi nhận khoảng trống nghiên cứu: các trường hợp không liên quan symlink ít được báo cáo dù có khả năng tồn tại [C-S29-030]. Cuối cùng, các con số đếm xen kẽ trong chương này là bằng chứng minh họa chứ chưa phải dữ kiện đã kiểm chứng độc lập [C-S29-013] — chưa xác minh vì chỉ có một nguồn T3.

## Điều chỉnh nhận thức

Trước chương này, một cách hiểu phổ biến là race chỉ xảy ra khi có nhiều thread. Sau chương này, cách hiểu đó phải sửa: trong mô hình async một luồng, await là điểm nhường quyền, và chỉ cần một await nằm giữa check và act là đủ [C-S29-020]. Một cách hiểu khác cần sửa là thêm khóa là xong. Khóa đúng phải phủ trọn cửa sổ, và với trạng thái nằm ngoài tiến trình thì khóa cục bộ không có tác dụng [C-S29-019] [C-S29-026].

Điều còn mở là làm sao phát hiện các vi phạm bất biến mức cao một cách tự động. Công cụ hiện tại giỏi tìm data race nhưng yếu với các race đúng nghĩa logic như check-then-act [C-S29-029]; câu hỏi nghiên cứu là liệu có thể suy ra cửa sổ nguy hiểm từ chính mã nguồn async, và liệu các mô hình hình thức cho await như điểm giao dịch có thể chứng minh bất biến trước khi chạy test hay không.
