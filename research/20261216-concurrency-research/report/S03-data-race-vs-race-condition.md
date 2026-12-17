# S03 — Data race khác race condition ở đâu

<!-- drp-meta: profile=report kind=deep_dive -->

Tranh chấp dữ liệu (data race) và điều kiện tranh đua (race condition) thường được dùng lẫn lộn trong trao đổi hằng ngày về lập trình đồng thời, nhưng chúng trả lời hai câu hỏi khác nhau và có hệ quả kỹ thuật khác nhau. Nhánh phân tích này tách hai khái niệm, giải thích cơ chế phía sau và chỉ ra vì sao chúng không kéo theo nhau [C-S03-001].

## Câu hỏi của nhánh

Chính xác thì data race khác race condition ở chỗ nào, và vì sao một chương trình không có data race vẫn có thể sai vì race condition, còn một chương trình có data race lại có thể cho kết quả chấp nhận được? Câu hỏi này buộc phải trả lời bằng định nghĩa và bằng mô hình bộ nhớ, không bằng cảm nhận *đoạn mã này trông không an toàn* [C-S03-003].

## Phân tích chi tiết

### Data race là gì theo mô hình bộ nhớ?

Tranh chấp dữ liệu là hai truy cập xung đột vào cùng một vị trí bộ nhớ, trong đó ít nhất một truy cập là ghi, và hai truy cập không được sắp thứ tự bởi quan hệ xảy ra trước (happens-before). Đặc tả Java gọi hai truy cập là xung đột khi ít nhất một bên là ghi, rồi tuyên bố chương trình có data race nếu tồn tại cặp truy cập xung đột không có cạnh happens-before; đặc tả C++ phát biểu tương tự với *hai hành động có khả năng đồng thời*, ít nhất một không nguyên tử và không có thứ tự happens-before [C-S03-001]. Go cũng định nghĩa tương tự cho ghi đồng thời với đọc hoặc ghi khác, trừ khi mọi truy cập đều là truy cập nguyên tử của gói `sync/atomic` [C-S03-003].

Quan hệ xảy ra trước là một thứ tự từng phần, không phải một mốc thời gian. Nó là bao đóng bắc cầu của thứ tự chương trình (sequenced-before) và quan hệ đồng bộ với (synchronizes-with); các cạnh đồng bộ điển hình gồm mở khóa→khóa trên cùng monitor, ghi volatile→đọc volatile, khởi động luồng→hành động của luồng mới, và hành động của một luồng→lần join thành công [C-S03-002]. Vì vậy một cặp truy cập chỉ là data race nếu trong một lần thực thi cụ thể chúng thực sự xảy ra, thực sự chạm cùng địa chỉ và thực sự thiếu cạnh nối [C-S03-003]. Nhận thức quan trọng ở đây là race là thuộc tính của thực thi, không phải của hình thức mã nguồn: cùng một đoạn mã có thể sạch race ở lần chạy này và có race ở lần chạy khác tùy lịch trình luồng.

### Vì sao thiếu cạnh happens-before lại nguy hiểm?

Khi hai truy cập xung đột thiếu cạnh xảy ra trước, không có gì bảo đảm phép ghi này hiển thị trước phép đọc kia. Phép đọc có thể quan sát giá trị cũ hoặc giá trị do luồng khác ghi, và kết quả phụ thuộc vào thứ tự bộ nhớ thực tế; đó chính là cơ chế khiến data race nguy hiểm chứ không chỉ *khó đọc* [C-S03-006]. Điểm dễ hiểu sai là ta hay nghĩ *hai sự kiện cách nhau vài mili giây thì đã có thứ tự*, nhưng xảy ra trước là quan hệ thông tin chứ không phải thời gian vật lý: A happens-before B bảo đảm hiệu ứng bộ nhớ của A khả kiến với B, không có nghĩa A chạy trước B theo đồng hồ, và hai sự kiện cách xa nhau về thời gian vẫn có thể không so sánh được [C-S03-012].

Bảo đảm trung tâm đổi lấy từ việc loại bỏ data race là DRF-SC: nếu chương trình không có data race thì mọi thực thi của nó đều tương đương một thứ tự tuần tự nhất quán (sequentially consistent) nào đó [C-S03-009]. Nói cách khác, lập trình viên không cần mô phỏng từng kiểu tái sắp xếp phần cứng khi đã chứng minh được chương trình không có data race; nhưng bảo đảm này chỉ nói về thứ tự quan sát của các truy cập, không nói gì về việc chuỗi thao tác có giữ đúng bất biến ứng dụng hay không [C-S03-009].

### Race condition không cần data race

Điều kiện tranh đua là lỗi ngữ nghĩa: tính đúng đắn của chương trình phụ thuộc vào thời điểm xen kẽ các sự kiện [C-S03-001]. Ví dụ kinh điển là đọc-sửa-ghi trên số dư tài khoản: hai luồng cùng đọc 200, cùng tính 201 và cùng ghi 201, nên một khoản nạp bị mất và số dư là 201 thay vì 202 [C-S03-007]. Trong trường hợp này có data race trên biến số dư, nhưng phần lớn các race condition tinh vi hơn lại sống rất tốt khi mọi truy cập đã được đồng bộ.

Hãy hình dung một phép chuyển tiền được cài đặt bằng ba thao tác nguyên tử riêng lẻ: đọc số dư nguồn, trừ ở nguồn, cộng ở đích. Mỗi thao tác giữ khóa riêng hoặc dùng lệnh nguyên tử, nên không có data race, nhưng giữa hai thao tác một luồng khác có thể quan sát trạng thái trung gian phá bất biến *tổng tiền không đổi*, và tiền có thể bị mất hoặc sinh ra [C-S03-004]. Cùng lý do đó, khóa từng truy cập riêng lẻ loại bỏ data race nhưng không loại bỏ xen kẽ xấu: chuỗi kiểm tra-rồi-hành động vẫn có thể sai dù mọi truy cập đều nằm trong vùng tới hạn (critical section) riêng của nó [C-S03-019]. Đây là lý do loại trừ tương hỗ (mutual exclusion) là điều kiện cần cho nhiều bất biến, nhưng không đủ nếu mỗi lần chỉ khóa một truy cập.

### Data race mà không có race condition: có thật không?

Có, ít nhất ở nghĩa *kết quả vẫn chấp nhận được*. Một ví dụ thường được dẫn là hai luồng cùng ghi cờ đánh dấu hoạt động của tài khoản để hậu kiểm: mọi giá trị đều chấp nhận được, nên race không làm sai kết quả mong muốn [C-S03-005]. Tuy nhiên cần phân biệt *lành trên thực tế* với *hợp pháp theo đặc tả*: C/C++ tuyên bố mọi data race là undefined behavior, nên tính lành chỉ dựa vào hành vi ngoài đặc tả và có thể biến mất khi đổi compiler hay mức tối ưu [C-S03-005].

Chiều ngược lại cũng có ví dụ rõ: Rust an toàn loại bỏ hoàn toàn data race, nhưng không ngăn được race condition tổng quát như deadlock hay kiểm tra rồi sử dụng, vì race condition có thể phát sinh mà không cần dữ liệu chia sẻ [C-S03-011]. Và một data race *trông vô hại* có thể phá hủy đối tượng theo cách khó thấy: trong double-checked locking, phép ghi tham chiếu tới helper có thể khả kiến trước khi constructor hoàn tất, nên luồng khác thấy helper khác null nhưng các trường vẫn là giá trị mặc định [C-S03-015]. Đây không phải race condition theo nghĩa bất biến nghiệp vụ; nó là hậu quả trực tiếp của data race.

### Lịch sử: từ "happened before" của Lamport đến mô hình bộ nhớ ngôn ngữ

Khái niệm xảy ra trước không sinh ra trong lập trình đa luồng chia sẻ bộ nhớ mà trong hệ phân tán. Lamport năm 1978 định nghĩa "happened before" là quan hệ nhỏ nhất bao gồm thứ tự trong một tiến trình, quan hệ gửi-nhận thông điệp và tính bắc cầu; hai sự kiện không so sánh được gọi là đồng thời (concurrent) [C-S03-013]. Định nghĩa này cố ý không dùng đồng hồ vật lý, và chính tính từng phần của nó là điều được mang sang mô hình bộ nhớ của ngôn ngữ.

Bước chuyển sang ngôn ngữ đến từ một vấn đề thực tế: nếu luồng chỉ là thư viện chèn lên ngôn ngữ không biết gì về luồng, compiler có thể tối ưu những đoạn mã đúng theo nghĩa đơn luồng nhưng sai khi có luồng khác. Boehm (2005) lập luận rằng luồng không thể được hỗ trợ chỉ bằng thư viện mà cần ngữ nghĩa ở mức ngôn ngữ; sau đó Java (JDK5) và chuẩn C++ hiện đại thể thức hóa mô hình bộ nhớ data-race-free dựa trên happens-before [C-S03-014]. Double-checked locking là giai thoại tiêu biểu của giai đoạn này: một mẫu tối ưu tưởng như đúng đã bị chứng minh hỏng, và cách sửa đúng chỉ đến khi ngôn ngữ có ngữ nghĩa volatile/acquire-release đủ mạnh [C-S03-015].

### So sánh ba đặc tả: Java, C++, Go

Ba đặc tả chia sẻ cùng định nghĩa data race theo xung đột và happens-before, nhưng xử lý hậu quả rất khác. C/C++ quy định data race là undefined behavior; Java cho phép mọi kết quả phù hợp với mô hình bộ nhớ, kể cả giá trị bất thường, nhưng cấm hiện tượng out-of-thin-air; Go hạn chế kết quả (mỗi phép đọc phải thấy một giá trị thực sự đã ghi) dù vẫn coi race là lỗi [C-S03-008]. Cả ba đều hướng tới DRF-SC cho chương trình không race: không data race thì mọi thực thi xuất hiện tuần tự nhất quán [C-S03-009].

Khác biệt về hậu quả phản ánh đánh đổi khác nhau. Coi race là undefined behavior cho phép compiler tối ưu mạnh vì nó được giả định chương trình không race; Go chọn hạn chế kết quả để chương trình có race dễ gỡ hơn, chấp nhận ít tự do tối ưu hơn [C-S03-018]. Java nằm giữa: chương trình sai vẫn có ngữ nghĩa được mô hình bộ nhớ mô tả, vì môi trường Java phải chạy cả mã không đáng tin [C-S03-008].

## Bảng so sánh hoặc ma trận

Bảng: Ba mô hình xử lý data race theo cùng bộ tiêu chí [C-S03-008] [C-S03-009]

| Tiêu chí | Java (JMM) | C++ | Go |
|---|---|---|---|
| Định nghĩa race | Cặp truy cập xung đột không có happens-before | Hai hành động potentially concurrent, ít nhất một không nguyên tử, không có happens-before | Ghi đồng thời với đọc/ghi cùng địa chỉ, trừ khi mọi truy cập là atomic |
| Hậu quả khi có race | Kết quả hợp lệ theo mô hình, cấm out-of-thin-air | Undefined behavior | Race là lỗi; kết quả bị hạn chế |
| Động cơ chính | An toàn cho mã không tin cậy | Hiệu năng, tối ưu | Dễ gỡ lỗi, dễ hiểu |
| Bảo đảm DRF-SC | Có | Có | Có |

Tiêu chí quyết định khi chọn cách xử lý không phải *cái nào đúng* mà là *chương trình có race được phép có bao nhiêu kết quả*. Nếu ưu tiên hiệu năng cực đại và sẵn sàng loại bỏ chương trình có race, C/C++ là lựa chọn mạnh; nếu cần chẩn đoán lỗi trong hệ thống lớn, hạn chế kết quả như Go đổi một phần tốc độ lấy khả năng gỡ; nếu cần chạy mã không tin cậy, mô hình đầy đủ của Java là cần thiết [C-S03-008] [C-S03-018].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là phát hiện. Data race có thể phát hiện tự động vì định nghĩa chỉ cần giám sát truy cập bộ nhớ, trong khi race condition đòi hỏi biết bất biến ứng dụng nên khó tự động hóa hơn nhiều [C-S03-017]. Nhưng công cụ động vẫn không đầy đủ và rất tốn kém: ThreadSanitizer chỉ thấy race trên đường thực thi đã chạy, đòi hỏi mọi mã được biên dịch với instrumentation (nếu không có thể bỏ sót hoặc báo nhầm), và làm chương trình chậm 5-15 lần, tốn 5-10 lần bộ nhớ [C-S03-021]. Một báo cáo của ThreadSanitizer cho hai phép ghi Global=42 và Global=43 không đồng bộ là đúng về định nghĩa, nhưng giá trị cuối cùng vẫn phụ thuộc thứ tự thực tế và công cụ không chứng minh được chương trình sai ở đâu [C-S03-016].

Rủi ro thứ hai là niềm tin vào race "lành". Trong C/C++, vòng quay chờ trên cờ không đồng bộ có thể không bao giờ kết thúc vì compiler được phép nâng biến lên thanh ghi và giả định vòng lặp không bị luồng khác thay đổi; Go cũng nêu ví dụ này và cảnh báo compiler có thể xóa hẳn phép ghi [C-S03-020]. Ngay cả khi race hôm nay cho kết quả chấp nhận được, nó vẫn có thể hỏng khi đổi compiler hoặc phần cứng [C-S03-005]. Rủi ro thứ ba là double-checked locking và các mẫu *tối ưu* tương tự: chúng sống sót trong mã nguồn nhiều năm vì lỗi hiếm, chỉ lộ khi constructor bị inline hoặc bộ xử lý tái sắp xếp [C-S03-015].

Cuối cùng, có một khoảng trống giữa công cụ và ngữ nghĩa: một chương trình có thể sạch data race theo công cụ, vẫn có race condition vì các bất biến vượt qua nhiều vùng tới hạn; ngược lại một chương trình có thể bị công cụ báo race nhưng kết quả vẫn chấp nhận được trong miền ứng dụng hẹp. Cả hai chiều đều đòi hỏi con người đọc hiểu bất biến, không chỉ đọc báo cáo công cụ [C-S03-010] [C-S03-019].

## Điều chỉnh nhận thức

Hiểu biết phải sửa sau nhánh này là: *race* không phải một khái niệm duy nhất, và "không có data race" là bảo đảm yếu hơn nhiều so với "chương trình đúng". Data race là vi phạm quan hệ happens-before giữa hai truy cập bộ nhớ, còn race condition là vi phạm bất biến phụ thuộc thời điểm; chúng không là điều kiện cần hay đủ của nhau [C-S03-010]. Hệ quả thực hành là phải kiểm tra cả hai lớp: công cụ cho lớp truy cập, còn lập luận về bất biến và vùng tới hạn cho lớp ngữ nghĩa [C-S03-019].

Điều vẫn mở là cách định nghĩa ngữ nghĩa cho chương trình có race. Boehm chỉ ra rằng "khi nào có race" đòi hỏi mô hình bộ nhớ đã được định nghĩa, và việc chọn undefined behavior hay tập kết quả bị hạn chế là lựa chọn thiết kế còn mở, không phải chân lý [C-S03-022]. Cùng với giới hạn của phát hiện động [C-S03-021], câu hỏi còn lại cho các chương sau là: nếu ta không thể vừa tối ưu vừa bảo vệ mọi chương trình, thì những mẫu đồng bộ nào đáng được đưa vào ngôn ngữ thay vì để lập trình viên tự ghép?
