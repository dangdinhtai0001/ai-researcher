# S35 — Chẩn đoán race condition: công cụ và chiến lược

<!-- drp-meta: profile=report kind=deep_dive -->

Một race hiếm không hỏng theo xác suất mơ hồ: nó chỉ hỏng khi hai truy cập cụ thể chạm cùng địa chỉ theo một thứ tự cụ thể, và phần lớn thời gian thứ tự đó không xảy ra. Vì vậy câu hỏi chẩn đoán không phải «chạy bao nhiêu lần» mà «làm sao biết xen kẽ nào đã xảy ra, và làm sao lặp lại đúng xen kẽ đó». Nhánh này trả lời bằng ba tầng: vì sao test thường không thấy race, detector động dựa trên happens-before hoạt động ra sao, và stress với ghi-phát lại bù nhau thế nào [C-S35-001] [C-S35-029].

## Câu hỏi của nhánh

Với cùng một chương trình đồng thời, vì sao test thông thường gần như không phát hiện được race, và bộ công cụ nào — detector động, stress có kiểm soát hay ghi-phát lại — bù được khoảng trống đó theo từng môi trường? Trả lời câu này đòi tách hai việc: quan sát truy cập, mà detector làm tốt; và tạo ra xen kẽ, mà stress cùng scheduler làm tốt. Việc thứ ba, giữ bằng chứng để hiểu nguyên nhân, do ghi-phát lại đảm nhận [C-S35-002].

## Phân tích chi tiết

### Race hiếm vì sao khó tái hiện?

Một race là thuộc tính của một lần thực thi cụ thể chứ không phải của mã nguồn: phải thực sự có hai truy cập xung đột từ hai luồng khác nhau, ít nhất một là ghi, và không có cạnh happens-before nối chúng. Xác suất quan sát được vì thế là tích của hai xác suất nhỏ: đường mã chứa cả hai truy cập phải được chạy, và lịch trình phải đặt chúng vào đúng cửa sổ thời gian [C-S35-001].

Time slicing của hệ điều hành có thể ngắt một luồng bất kỳ lúc nào, nên mỗi lần chạy là một mẫu khác nhau; cùng một chương trình có thể cho kết quả đúng, sai hoặc treo tùy tải máy và tốc độ CPU [C-S35-032]. Tệ hơn, quan sát làm thay đổi đối tượng bị quan sát: in log hay dừng ở debugger làm chương trình chậm 100-1000 lần, đủ đổi hoàn toàn xen kẽ, nên bug có thể biến mất đúng lúc ta muốn xem nó. Đây là heisenbug điển hình, khác bohrbug luôn tái hiện [C-S35-033].

Hai worker cùng đọc số dư 200, cùng cộng 1 và cùng ghi 201: kết quả là 201 thay vì 202, mất một khoản nạp [C-S35-012]. Chỉ cần một trong hai lần đọc lệch đi một nhịp, kết quả lại đúng, nên test kiểu «chạy giao dịch vài nghìn lần» thường xanh dù lỗi tồn tại [C-S35-029].

Hệ quả là chạy lặp lại nhiều lần chỉ tăng cơ hội chứ không chứng minh điều gì: vẫn có thể còn race hiếm chưa lộ, và một lần fail cũng không cho biết đã thấy đủ loại race [C-S35-031]. Chiến lược phải chuyển từ «chạy nhiều» sang «kiểm soát và ghi lại lịch trình».

### ThreadSanitizer phát hiện dựa trên happens-before nào?

ThreadSanitizer (TSan) là detector động gồm hai phần: instrument mỗi truy cập bộ nhớ ở khâu biên dịch, và thư viện runtime kiểm tra truy cập đó [C-S35-005]. Với mỗi truy cập, runtime ghi vào shadow memory một bộ mô tả nén 64-bit gồm thread id, đồng hồ logic, cờ ghi, kích thước và offset trong word 8 byte; mỗi word ứng dụng có N mục shadow như vậy (N = 2, 4 hoặc 8) [C-S35-006]. Khi một luồng truy cập, đồng hồ của nó tăng, mục mới được so với từng mục cũ: nếu vùng giao nhau, khác luồng, có ít nhất một ghi và không có quan hệ happens-before thì báo race. Mục mới thay chỗ mục rỗng hoặc mục đã xảy ra trước nó; nếu không còn chỗ, một mục bị đuổi ngẫu nhiên [C-S35-005].

Happens-before (xảy ra trước) ở đây là thứ tự từng phần dựng từ thứ tự chương trình và các cạnh đồng bộ: unlock mutex trước lock kế tiếp, signal condition variable trước wait được đánh thức, post semaphore trước wait, barrier giữa các luồng, tạo thread trước khi luồng mới chạy, và kết thúc thread trước join [C-S35-007]. Vì là thứ tự từng phần, «không có cạnh nối» khác «xảy ra trước về thời gian»: hai truy cập có thể cách nhau vài giây mà vẫn không so sánh được. Vì thế TSan báo được race mà mắt người khó thấy, và im lặng khi đã có cạnh đồng bộ.

Trong ví dụ tối thiểu của Clang, Thread1 ghi `Global=42`, main ghi `Global=43` rồi join; TSan in ra data race với hai stack — ghi bởi T1 và previous write bởi main — kèm stack tạo thread [C-S35-010]. Báo cáo Go thực tế cũng in hai stack của truy cập xung đột (ví dụ đọc bởi goroutine 185 cạnh ghi trước đó của goroutine 184 trên poll server) và stack nơi từng goroutine được tạo, đủ để lần ngược nguồn chia sẻ [C-S35-011]. Điểm chung: báo cáo không nói «biến này sai» mà nói «hai truy cập này không được sắp thứ tự», để người đọc tự tìm bất biến bị phá.

Độ chính xác đó có giá. TSan chậm khoảng 5-15 lần và tốn 5-10 lần bộ nhớ; DRD của Valgrind chậm 20-50 lần và tốn 1,1-3,6 lần bộ nhớ; KCSAN khoảng 5 lần chậm với vài MiB [C-S35-013]. Nó cũng đòi instrument toàn bộ mã liên quan, vì detector happens-before không thể suy luận về đoạn mã nó không thấy [C-S35-027]. Để tăng cơ hội chạm đúng cửa sổ, TSan có adaptive delay: chèn trễ ngẫu nhiên tại các điểm đồng bộ, rẻ ở atomic relaxed và đắt hơn ở mutex; tính năng này tắt mặc định [C-S35-030].

### Stress và record-replay bổ sung gì cho nhau?

Stress testing chạy đi chạy lại chương trình và hy vọng lịch trình ngẫu nhiên chạm được xen kẽ xấu. Systematic scheduler thay hy vọng bằng kiểm soát: nó nắm từng quyết định lịch trình, duyệt các xen kẽ (có cắt tỉa hoặc giới hạn ngữ cảnh) và phát lại đúng chuỗi đã làm hỏng; PCT là biến thể ngẫu nhiên có bảo đảm xác suất theo độ sâu lỗi thay vì chỉ tăng số lần chạy [C-S35-025]. Với stress, lỗi có thể biến mất ở lần chạy sau; với systematic, mỗi failure mang theo lịch trình của nó, nên tái lập được.

Ghi-phát lại đứng ở phía bằng chứng. rr ghi mọi đầu vào từ kernel và các hiệu ứng CPU không tất định, rồi phát lại giữ nguyên bộ nhớ, thanh ghi, địa chỉ đối tượng và dữ liệu syscall; nó hỗ trợ reverse execution, watchpoint dưới gdb và chaos mode để làm lỗi gián đoạn dễ tái hiện hơn [C-S35-035]. Chi phí của nó khác hẳn: trên workload gần đơn luồng có thể không quá 1,2 lần chậm, nhưng vì mô phỏng máy một nhân, chương trình song song chịu chậm do chạy một nhân [C-S35-015].

Ba lớp bù nhau theo đúng vòng đời một bug: stress hoặc scheduler *tìm* xen kẽ hỏng, rr *giữ* đúng xen kẽ đó để debug lặp lại, còn detector *giải thích* truy cập nào xung đột và thiếu cạnh đồng bộ nào. Quy trình bền vững vì thế là chạy dưới detector với workload thực, tăng nhiễu lịch trình, ghi lại lần hỏng, phát lại xác định để hiểu, rồi thêm test hồi quy dưới `-race`; systematic exploration dùng khi cần bảo đảm phủ theo độ sâu [C-S35-034].

### Lockset, sampling và happens-before khác nhau ở đâu?

Eraser (Savage và cộng sự, 1997) hỏi mọi truy cập vào một biến có được bảo vệ bởi cùng một khóa không, thay vì hỏi hai truy cập có được sắp thứ tự không; nó duy trì tập khóa ứng viên và suy ra quan hệ khóa-biến ngay trong lúc chạy [C-S35-021]. Cách đó không phụ thuộc lịch trình cụ thể, nhưng đổi lại có false alarm: tái sử dụng bộ nhớ, khóa riêng, race lành tính [C-S35-036]. Các detector happens-before sau đó được ưa hơn vì chính xác hơn: chúng chỉ báo khi thật sự thiếu cạnh đồng bộ [C-S35-024].

Tại sao happens-before trở thành nền tảng? Khái niệm được Adve và cộng sự đưa ra năm 1991 cho hệ bộ nhớ yếu, rồi được Helgrind và DRD hiện thực hóa thành đồ thị phụ thuộc [C-S35-020]. ThreadSanitizer đưa nó vào thực tiễn công nghiệp: Go tích hợp từ 2012 và tới 2013 đã tìm 42 race trong thư viện chuẩn, sau đó đưa vào build liên tục [C-S35-022]. Với kernel Linux, KTSAN dùng happens-before phải hiểu toàn bộ LKMM, tốn 4 trang shadow mỗi trang bộ nhớ (hàng chục GiB) và báo nhầm khi thiếu quy tắc; KCSAN vì thế chọn sampling [C-S35-023].

Sampling đổi câu hỏi lần nữa: KCSAN đặt soft watchpoint lên một plain access ngẫu nhiên, trì hoãn vài micro giây rồi xem luồng khác có truy cập đúng địa chỉ đó không [C-S35-008]. Vì watchpoint chỉ phủ một mẫu nhỏ, nó không đầy đủ nhưng hướng tới không báo nhầm; `skip_watch` và độ trễ là núm vặn giữa xác suất phát hiện và chi phí [C-S35-009]. Bốn họ công cụ vì thế không thay thế nhau: lockset bắt vi phạm kỷ luật khóa nhưng báo nhầm; happens-before shadow chính xác nhưng chậm và phụ thuộc lịch trình; sampling rẻ nhưng không đầy đủ; record-replay không phát hiện mà làm lỗi đã thấy tái lập được [C-S35-024].

Còn một trục so sánh quan trọng: Helgrind còn phát hiện khả năng deadlock qua đồ thị thứ tự acquire khóa (LAOG) và báo chu trình. Đó là chẩn đoán khác với data race, dù cả hai cùng hưởng lợi từ một lần chạy có ghi nhận [C-S35-026].

### Chiến lược nào dùng cho CI, kernel và production?

Trong CI, detector là lựa chọn mặc định nhưng phải đi kèm bài test chạm phần đồng thời. Bẫy phổ biến nhất là coi không báo là không có race: detector chỉ thấy race xảy ra trên đường đã chạy, nên cần workload thực tế, test tải và tích hợp, hoặc một instance bật `-race` trong pool production [C-S35-016].

Trong mã C/C++ chạy trên Linux, Helgrind/DRD cho thêm góc nhìn khác nhưng nên dùng đúng primitive chuẩn: primitive đồng bộ tự chế (futex, atomic tự viết, khóa riêng) làm công cụ hiểu sai mô hình và báo nhầm hàng loạt; cách xử lý là dùng POSIX primitives hoặc annotation `ANNOTATE_HAPPENS_BEFORE/AFTER` [C-S35-017]. Ngay cả condition variable cũng là bẫy: Helgrind chỉ thấy phụ thuộc nếu waiter đến trước signaller, còn nếu signaller đến trước thì phụ thuộc vô hình và bị báo nhầm; semaphore được xử lý chính xác hơn [C-S35-018]. Memory recycling và thread-local storage cũng gây báo nhầm nếu không khai báo, và hai truy cập đọc-đọc không bao giờ bị coi là race [C-S35-019].

Trong kernel, sampling như KCSAN là lựa chọn thực dụng vì chi phí thấp và ít báo nhầm, đổi lại có thể bỏ sót [C-S35-027] [C-S35-009]. Và với mọi môi trường, cần nhớ điểm mù bộ nhớ yếu: rr mô phỏng một nhân nên không thấy reordering của CPU, còn KCSAN chỉ mô hình hóa một phần bộ nhớ yếu của kernel nên vẫn bỏ sót race do thiếu barrier [C-S35-028].

## Bảng so sánh hoặc ma trận

Bảng: Năm cách tiếp cận chẩn đoán race theo cùng bộ tiêu chí [C-S35-024] [C-S35-013]

| Tiêu chí | TSan (happens-before shadow) | Helgrind/DRD (happens-before) | KCSAN (sampling) | rr (record-replay) | Stress/systematic |
|---|---|---|---|---|---|
| Cơ chế | Instrument truy cập + shadow memory + đồng hồ logic | Đồ thị happens-before + đồ thị thứ tự khóa | Watchpoint ngẫu nhiên + trì hoãn ngắn | Ghi syscall và sự kiện lịch trình, phát lại | Điều khiển hoặc lấy mẫu lịch trình |
| Báo nhầm | Thấp, tăng nếu thiếu instrument | Có thể cao với primitive tự chế hoặc condition variable | Hướng tới không | Không (không phải detector) | Không (không phải detector) |
| Bỏ sót | Có: xác suất nhỏ và chỉ đường đã chạy | Có: chỉ đường đã chạy | Có, theo mẫu | Không tìm race | Có, theo mẫu hoặc theo bound |
| Chi phí điển hình | 5-15 lần CPU, 5-10 lần RAM | DRD 20-50 lần | Khoảng 5 lần, vài MiB | Không quá 1,2 lần với mã gần đơn luồng, nhưng một nhân | Tùy scheduler |
| Tái lập lỗi | Không | Không | Không | Có, xác định | Có với systematic |
| Dùng khi | CI, test tải | User-space Linux, gỡ lỗi khóa | Kernel, chạy dài | Bug hiếm đã thấy | Tìm xen kẽ hiếm, test chuyên sâu |

Tiêu chí quyết định không phải công cụ nào mạnh nhất mà câu hỏi đang đặt ra: «có race không?» cần detector; «race này ở đâu?» cần ghi-phát lại; «còn xen kẽ nào chưa thử?» cần systematic; «kernel có race không?» cần sampling. Không công cụ nào vừa đầy đủ vừa rẻ, nên tổ hợp là câu trả lời chứ không phải một lựa chọn duy nhất [C-S35-027].

## Điểm nghẽn & rủi ro

Điểm nghẽn đầu tiên là chi phí. TSan chậm 5-15 lần, DRD 20-50 lần, nên không thể bật thường trực; cách thực tế là chạy test dưới detector và chỉ deploy một instance bật `-race` trong pool production [C-S35-013] [C-S35-016].

Điểm nghẽn thứ hai là độ tin của báo cáo. False positive không phải hiếm: primitive tự chế, condition variable, memory recycling, thread-local storage đều có thể làm Helgrind/DRD báo nhầm [C-S35-017] [C-S35-018] [C-S35-019]. Ở chiều ngược lại, không detector nào đầy đủ: sampling bỏ sót theo mẫu, shadow state có thể đuổi mất bản ghi, và cả hai chỉ thấy đường đã chạy [C-S35-009] [C-S35-005].

Điểm nghẽn thứ ba là giới hạn của từng chiến lược. Ghi-phát lại không tìm race và đơn nhân hóa chương trình [C-S35-015]; weak memory nằm ngoài tầm quan sát của nó, còn KCSAN chỉ mô hình hóa một phần [C-S35-028]. Systematic exploration đối mặt bùng nổ trạng thái khi không gian xen kẽ lớn [C-S35-027].

## Điều chỉnh nhận thức

Trước nhánh này, dễ nghĩ race là «bug hiếm, chạy nhiều lần là ra». Sau nhánh này, hiểu đúng là race là thuộc tính của một lần thực thi, nên phải kiểm soát và ghi lại lịch trình, không chỉ tăng số lần chạy [C-S35-001] [C-S35-032].

Điều thứ hai phải sửa: một lần chạy sạch không chứng minh gì. Detector chứng minh có race khi báo, nhưng không chứng minh hết race khi im lặng; kết luận đúng chỉ là đường đã chạy không có race [C-S35-016] [C-S35-031].

Điều thứ ba: không có công cụ vạn năng. Câu hỏi chẩn đoán quyết định công cụ, và tổ hợp detector, scheduler và ghi-phát lại là cách duy nhất phủ được cả ba nhu cầu tìm, hiểu và tái lập [C-S35-024] [C-S35-027]. Vẫn mở: reordering bộ nhớ yếu chưa được record-replay quan sát được, sampling chưa đầy đủ, và systematic chưa mở rộng nổi tới không gian xen kẽ lớn [C-S35-028] [C-S35-027].
