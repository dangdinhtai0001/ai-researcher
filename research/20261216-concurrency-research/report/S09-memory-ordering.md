# S09 — Memory ordering trong thực hành: relaxed, acquire, release, seq_cst

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã chỉ ra rằng hàng rào bộ nhớ là điểm chặn tái sắp xếp; chương này đi xuống đúng thứ lập trình viên gõ vào mã nguồn: tham số memory order gắn trên từng thao tác nguyên tử, quy định thao tác nào được quan sát trước thao tác nào giữa các luồng [C-S09-001]. Câu hỏi không phải chọn mức nào cho oai, mà mức nào mua đủ bảo đảm cho một lập luận cụ thể với cái giá nhỏ nhất.

## Câu hỏi của nhánh

Bốn mức memory order mua được những bảo đảm nào với giá nào, và khi nào acquire/release đủ thay cho seq_cst?

## Phân tích chi tiết

### Release và acquire ghép lại tạo ra cạnh happens-before nào?

Điểm xuất phát là quan hệ synchronizes-with: một thao tác release ghi lên atomic M, và một thao tác acquire đọc M nhận đúng giá trị do release đó ghi (hoặc một giá trị trong chuỗi release của nó), thì release đồng bộ với acquire [C-S09-004]. Quan hệ happens-before sau đó là bao đóng bắc cầu của hai thứ: sequenced-before trong cùng luồng và synchronizes-with giữa các luồng [C-S09-004]. Chính cạnh bắc cầu này là toàn bộ giá trị của acquire/release: mọi ghi trước release trở thành khả kiến với mọi đọc sau acquire, dù các biến payload là biến thường không nguyên tử.

Có một điều kiện thường bị bỏ qua: cạnh chỉ hình thành khi phía acquire thật sự đọc giá trị thuộc chuỗi release. Chuỗi này bắt đầu từ release và có thể được nối dài bởi các thao tác read-modify-write của luồng khác, nên một fetch_add hay compare_exchange với mức acq_rel vừa nhận vừa chuyển tiếp thông tin [C-S09-027] [C-S09-028]. Nếu acquire đọc một giá trị nằm ngoài chuỗi, hai thao tác vẫn tôn trọng thứ tự biến đổi của M nhưng không có cạnh happens-before nào, và payload có thể cũ [C-S09-027]. Đây là lý do vì sao đặt acquire lên đúng biến cờ quan trọng hơn việc rải acquire khắp nơi.

Nhìn xuống phần cứng, release chỉ cần chặn các truy cập phía trước vượt qua store, acquire chỉ cần chặn các truy cập phía sau vượt lên trước load; cả hai đều không cần hàng rào StoreLoad, loại đắt nhất [C-S09-005]. Mẫu cờ hiệu minh họa trực tiếp: luồng sản xuất ghi payload rồi store release cờ, luồng tiêu thụ load acquire cờ rồi đọc payload; nếu thấy cờ thì payload không thể còn giá trị cũ [C-S09-009]. Nếu đổi store cờ thành relaxed thì cạnh biến mất và phía đọc có thể thấy cờ mới cùng payload cũ, đúng loại lỗi được xếp là phổ biến nhất trong lập trình lock-free [C-S09-013].

### Relaxed mất gì so với seq_cst?

Relaxed không mất tính nguyên tử: thao tác vẫn không bị quan sát dở dang và mọi luồng vẫn đồng thuận về thứ tự biến đổi trên cùng một biến [C-S09-002] [C-S09-012]. Cái mất là thứ tự quan sát giữa các biến khác nhau: relaxed không tạo happens-before, không chặn compiler hay CPU dời thao tác, nên nó chỉ đủ cho đếm, thống kê hay cờ không mang dữ liệu kèm theo [C-S09-012] [C-S09-025].

Hệ quả hiện ra rõ trong litmus test. Với hai biến X, Y ban đầu bằng 0, luồng một ghi X=1 rồi đọc Y, luồng hai ghi Y=1 rồi đọc X; trên x86 cả hai lần đọc đều có thể trả 0 vì store bị giữ trong hàng đợi ghi [C-S09-007]. Thí nghiệm lặp lại giao dịch này quan sát được kết quả đó khoảng một lần mỗi 6600 vòng trên một Intel Xeon W3520, nghĩa là tái sắp xếp store-load không phải chuyện lý thuyết [C-S09-007]. Kiểu message passing còn yếu hơn trên ARM/POWER: luồng ghi x=1, y=1 có thể bị luồng đọc thấy y=1 nhưng x=0; compiler cũng tạo ra kết quả tương tự với biến thường trong ngôn ngữ hiện đại [C-S09-008].

seq_cst mua thêm một tổng thứ tự S trên mọi thao tác seq_cst, gồm cả fence, và S phải nhất quán với thứ tự biến đổi của từng biến [C-S09-003] [C-S09-006]. Nhờ S, lập luận kiểu thấy A trước B trở nên hợp lệ toàn cục, nhưng bảo đảm nhất quán tuần tự chỉ trọn vẹn khi chương trình không có data race và dùng hoàn toàn seq_cst; trộn acquire/release với seq_cst trên cùng biến làm mất bảo đảm trừ khi cực kỳ cẩn thận [C-S09-011]. Đó là lý do seq_cst là mặc định an toàn để suy nghĩ, còn acquire/release là mức để hạ xuống sau khi đã chứng minh hoặc đo được.

Cái giá đi kèm ràng buộc StoreLoad: trên x86, seq_cst thường cần mfence hoặc một lệnh có khóa, trong khi acquire/release gần như miễn phí vì x86 đã mạnh; trên ARM/POWER acquire/release không miễn phí nhưng vẫn nhẹ hơn seq_cst [C-S09-006] [C-S09-020] [C-S09-026]. Bức tranh này đang dịch chuyển: ARMv8 thêm ldar/stlr để cài seq_cst hiệu quả hơn, còn trên Power việc sửa cài đặt acquire/release từng bị lo ngại là phải bỏ hàng rào nhẹ lwsync [C-S09-024]. Lịch sử của mô hình cũng giải thích vì sao các mức lại rối: nhu cầu phát sinh từ cache và hàng đợi ghi, Lamport chuẩn hóa nhất quán tuần tự năm 1979, Java 5 đưa mô hình vào đặc tả năm 2004, còn x86-TSO phải đợi đến 2007-2008 mới được chốt [C-S09-017] [C-S09-018]. [chưa xác minh: chưa đủ nguồn độc lập]

### Mẫu double-checked locking đúng cần order nào?

Double-checked locking là ví dụ kinh điển cho việc thiếu order gây hỏng: luồng đầu thấy con trỏ null, vào khóa, khởi tạo đối tượng rồi gán con trỏ; luồng sau thấy con trỏ khác null nên bỏ qua khóa. Vấn đề là phép gán con trỏ có thể được quan sát trước khi constructor hoàn tất, nên luồng sau nhận một đối tượng dở dang [C-S09-014]. Không có memory barrier nào ở phía đọc thì việc gán trong khóa không cứu được, vì luồng sau đâu có acquire khóa đó.

Cách sửa tối thiểu là biến con trỏ thành atomic: load acquire ở lần kiểm tra nhanh, store release sau khi đối tượng đã khởi tạo xong [C-S09-014] [C-S09-015]. seq_cst cũng đúng và dễ lập luận hơn, nhưng phải trả giá StoreLoad trên đường đi nóng nếu lần đọc nào cũng seq_cst [C-S09-010] [C-S09-026]. Nếu lần kiểm tra nhanh dùng relaxed thì luồng sau có thể thấy con trỏ mới mà nội dung cũ, đúng thất bại mà mẫu này nổi tiếng [C-S09-013]. Một lựa chọn khác là bỏ hẳn kỹ thuật này: biến static cục bộ trong hàm có khởi tạo được đặc tả là thread-safe ở C++11, và compiler có thể tự chọn cài đặt tối ưu [C-S09-015]. [chưa xác minh: chưa đủ nguồn độc lập]

### Cờ hiệu: release đặt ở đâu và acquire đặt ở đâu?

Với một cờ hiệu mang dữ liệu, thứ tự đúng là: bên sản xuất ghi toàn bộ payload trước, rồi store release lên cờ; bên tiêu thụ load acquire cờ, kiểm tra giá trị, rồi mới đọc payload [C-S09-009]. Đặt acquire sau khi đọc cờ nhưng trước khi đọc payload là bắt buộc, vì acquire chỉ chặn các truy cập phía sau nó; đọc payload trước acquire thì không được bảo vệ [C-S09-004] [C-S09-005]. Nếu cờ và payload nằm trong cùng một cấu trúc được cấp phát động, acquire trên con trỏ cũng đủ để thấy ruột cấu trúc, đúng như mẫu publish-consume.

Mẫu này không mở rộng miễn phí sang nhiều biến. acquire/release không tạo thứ tự nhất quán toàn cục giữa các biến khác nhau: hai luồng có thể thấy hai biến đổi theo hai thứ tự ngược nhau, nên nếu thuật toán dựa vào việc mọi luồng đồng ý về thứ tự giữa nhiều cờ thì phải nâng lên seq_cst [C-S09-015] [C-S09-011]. Tương tự, release trên một cờ chỉ đồng bộ với acquire trên đúng cờ đó; cặp cờ khác nhau không tạo cạnh [C-S09-027].

Trong kernel, mẫu này xuất hiện dưới dạng smp_store_release và smp_load_acquire thay cho cặp smp_wmb/smp_rmb. Tài liệu kernel nhấn mạnh release/acquire thường dễ đọc và rẻ hơn hàng rào đầy đủ: trên x86, một release store có thể chỉ là load thường cộng store thường, trong khi smp_mb là lệnh đắt [C-S09-005] [C-S09-009]. Nhưng kể cả khi có barrier đúng, compiler vẫn có thể tái sắp xếp truy cập thường nếu không dùng atomic hay READ_ONCE/WRITE_ONCE [C-S09-016].

### Hàng đợi vòng: vì sao acquire/release đủ cho producer-consumer?

Hàng đợi vòng một producer một consumer là nơi acquire/release thể hiện đúng vai trò. Producer ghi phần tử vào slot tại tail, rồi tail.store(release); consumer tail.load(acquire), đọc slot, rồi head.store(release); producer head.load(acquire) trước khi ghi đè slot. Mỗi store release ghép với load acquire tương ứng tạo một cạnh happens-before: dữ liệu slot ghi trước release tail phải hiện trước khi consumer đọc slot sau acquire tail [C-S09-004] [C-S09-027]. Chiều ngược lại bảo vệ slot khỏi bị ghi đè khi consumer chưa đọc xong.

Nếu tail và head chỉ là relaxed, consumer có thể thấy tail đã tăng nhưng slot vẫn là dữ liệu cũ, hoặc producer có thể ghi đè slot đang được đọc; đây chính là biến thể của lỗi publish thiếu release/acquire [C-S09-013] [C-S09-012]. Với nhiều producer cùng tranh tail, một phép fetch_add với acq_rel vừa cấp vị trí duy nhất vừa nằm trong chuỗi release, nên thông tin vẫn chuyển tiếp được [C-S09-028]. Và nếu lập luận cần sự nhất quán giữa hai chỉ số (ví dụ kiểm tra đầy/rỗng từ cả hai phía theo cùng một thứ tự), seq_cst là mức nên chọn thay vì cố chứng minh acquire/release đủ [C-S09-011] [C-S09-015].

## Bảng so sánh hoặc ma trận

Bảng: Bốn mức memory order theo bảo đảm, hàng rào điển hình, ứng dụng phù hợp và rủi ro chính.

| Tiêu chí | relaxed | acquire | release | seq_cst |
|---|---|---|---|---|
| Ràng buộc thứ tự | Không đặt thứ tự, chỉ nguyên tử [C-S09-025] | Chặn dời load lên trước truy cập sau [C-S09-025] | Chặn dời truy cập trước xuống sau store [C-S09-025] | Acquire + release + tổng thứ tự S [C-S09-003] |
| Tạo happens-before | Không [C-S09-012] | Khi đọc giá trị trong chuỗi release [C-S09-027] | Khi được acquire đọc đúng giá trị [C-S09-027] | Có, cộng bảo đảm tổng thứ tự toàn cục [C-S09-010] |
| Hàng rào điển hình | Không cần [C-S09-026] (chưa xác minh) | Một chiều LoadLoad/LoadStore [C-S09-005] | Một chiều LoadStore/StoreStore [C-S09-005] | Đầy đủ, có StoreLoad [C-S09-006] |
| Ứng dụng phù hợp | Đếm, thống kê, cờ không kèm dữ liệu [C-S09-012] | Đọc cờ/khóa, mở vùng tới hạn | Ghi cờ/mở khóa, đóng vùng tới hạn | Lập luận cần mọi luồng đồng ý một thứ tự [C-S09-011] |
| Rủi ro chính | Tưởng đã publish dữ liệu [C-S09-013] | Cặp sai biến hoặc thiếu release tương ứng [C-S09-027] | Thiếu acquire phía đọc [C-S09-013] | Đắt hơn, trộn mức khác làm mất SC [C-S09-011] |

Tiêu chí quyết định không phải mức nào mạnh nhất mà là lập luận nào cần thiết. Nếu chỉ cần chuyển một payload qua một cờ, acquire/release là đủ và rẻ; nếu cần mọi luồng thấy cùng một thứ tự giữa nhiều biến, hoặc nếu chưa chắc, seq_cst là lựa chọn mặc định hợp lý vì dễ lập luận nhất [C-S09-010] [C-S09-011]. Bảng này cũng cho thấy relaxed không phải mức vô dụng: nó đúng cho dữ liệu không mang thông điệp, miễn là không ai suy ra điều gì từ thứ tự của nó [C-S09-012].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất không nằm ở việc chọn nhầm mức mà ở chỗ mô hình và cài đặt không khớp nhau. Lịch sử cho thấy các cài đặt acquire/release trên Power từng không đúng với đặc tả khi trộn với seq_cst, và chi phí sửa chữa phụ thuộc kiến trúc [C-S09-019] [C-S09-024]. Rủi ro thứ hai là compiler: dù barrier CPU đúng, truy cập thường vẫn có thể bị dời hoặc xóa nếu thiếu atomic hay READ_ONCE/WRITE_ONCE [C-S09-016]. Rủi ro thứ ba là lập luận quá tay: dùng acquire/release nhưng giả định một thứ tự toàn cục giữa nhiều biến, hoặc trộn mức mạnh yếu trên cùng biến rồi tin rằng seq_cst vẫn cứu được [C-S09-011] [C-S09-015]. Cuối cùng, dữ liệu định lượng về chi phí từng mức vẫn mỏng và phụ thuộc máy; báo cáo này ghi nhận đó là gap mở thay vì suy ra con số.

## Điều chỉnh nhận thức

Sau nhánh này, ba câu quen thuộc cần sửa. Thứ nhất, seq_cst không phải lúc nào cũng đắt gấp bội: trên x86 acquire/release gần như miễn phí còn seq_cst mới trả giá StoreLoad, và ARMv8 đã có lệnh riêng giúp seq_cst rẻ hơn trước [C-S09-006] [C-S09-020] [C-S09-024]. Thứ hai, acquire/release không phải liều thuốc vạn năng: chúng đủ cho publish-consume đơn giản nhưng không đủ khi lập luận cần nhất quán toàn cục giữa nhiều biến [C-S09-010] [C-S09-015]. Thứ ba, relaxed không phải mức hỏng: nó là mức đúng cho dữ liệu không mang thông điệp, và cái sai là dùng nó cho cờ phát hành [C-S09-012] [C-S09-013]. Câu hỏi còn mở lớn nhất vẫn là out-of-thin-air: đặc tả chưa cấm được các giá trị tự sinh vòng quanh nên kiểm chứng hình thức chương trình relaxed vẫn khó [C-S09-023].
