# S42 — Checklist thiết kế đồng thời an toàn

<!-- drp-meta: profile=report kind=deep_dive -->

Trước khi thêm một khóa, câu hỏi không phải là khóa nào tiện tay mà là dữ liệu nào đang được chia sẻ, bất biến nào có thể vỡ và ai là người ghi. Chương này gom các câu hỏi đó thành một checklist dùng được trước khi viết mã, rồi đối chiếu nó với những gì công cụ tĩnh và động có thể kiểm chứng [C-S42-001].

## Câu hỏi của nhánh

Nhánh này trả lời: trước khi thêm một khóa, cần trả lời những câu hỏi nào để thiết kế đồng thời an toàn thay vì chỉ che một lỗi đã quan sát được? Câu hỏi phụ là ai sở hữu từng lần ghi, khóa nào bảo vệ bất biến nào, và làm sao biết thiết kế đúng trước khi chạy test [C-S42-020].

## Phân tích chi tiết

### Bất biến nào cần bảo vệ và ai ghi dữ liệu?

Checklist bắt đầu từ bất biến chứ không từ khóa. Với mỗi đối tượng chia sẻ, cần viết ra điều kiện luôn đúng khi không ai đang ở giữa một cập nhật, ví dụ số dư không âm hoặc kích thước bằng tổng các phần tử. Lập luận an toàn luồng nên được viết ngay cạnh khai báo rep để người bảo trì thấy bất biến nào dựa vào khóa nào; đó cũng là cách 6.031 yêu cầu tài liệu hóa thiết kế thay vì để nó trong đầu tác giả [C-S42-005].

Từ bất biến suy ra tập biến chia sẻ khả biến. Mọi biến trong tập đó phải được ít nhất một khóa bảo vệ, và mọi truy cập, kể cả đọc, phải đi qua khóa; đọc không khóa có thể thấy một trạng thái đang sửa dở. Rust buộc điều này ở mức kiểu vì Mutex<T> chỉ cho chạm dữ liệu qua guard, nhưng nguyên lý áp dụng cho mọi ngôn ngữ [C-S42-002]. Nếu bất biến liên quan nhiều biến hoặc nhiều đối tượng, chúng phải cùng một khóa, và bất biến phải được tái lập trước khi release; giữ khóa riêng lẻ trên từng biến không đủ [C-S42-004].

Câu hỏi ai ghi cũng quan trọng như khóa nào. Một trường chỉ một luồng ghi thì có thể dùng confinement thay vì khóa; nhiều luồng đọc và một luồng ghi thì cần khóa đọc-ghi hoặc chuyển quyền sở hữu qua kênh. Khóa bảo vệ dữ liệu chứ không bảo vệ đoạn mã: hai đoạn mã chỉ loại trừ nhau nếu acquire cùng khóa, còn code không acquire khóa vẫn xen vào được [C-S42-003].

Vì vậy bước đầu tiên của checklist là ưu tiên loại bỏ chia sẻ trước khi thêm khóa: confinement, immutability và kiểu dữ liệu vốn an toàn luồng đứng trước synchronization. Go đẩy ý này xa hơn bằng cách khuyến khích chuyển quyền sở hữu qua kênh thay vì chia sẻ bộ nhớ [C-S42-025]. Nếu phải chia sẻ, câu hỏi tiếp theo là khóa nào bảo vệ bất biến và các khóa quan hệ với nhau ra sao.

### Khóa nào bảo vệ bất biến và thứ tự giữa các khóa ra sao?

Sau khi có bất biến và tập biến, mỗi bất biến cần một khóa chủ. Nếu hệ có nhiều khóa, phải đặt thứ tự toàn cục và mọi luồng acquire theo thứ tự đó; khi đó đồ thị chờ không thể có chu trình vì mọi cạnh đều đi từ khóa thấp đến khóa cao. Đây là lập luận cấu trúc chứ không phải thống kê: không cần chờ deadlock xảy ra mới biết nó có thể [C-S42-006].

Kernel hiện thực ý tưởng này bằng lockdep: công cụ ghi các cặp lock-class đã từng acquire lồng nhau, báo lỗi khi thấy cặp bị lấy ngược thứ tự hoặc xung đột ngữ cảnh IRQ, và chứng minh tính đúng cho mọi tổ hợp thời điểm một khi mỗi chuỗi đơn giản đã xuất hiện ít nhất một lần. Đổi lại nó chỉ thấy những chuỗi đã chạy trong lần kiểm thử đó [C-S42-007].

Thứ tự khóa chỉ là một nửa hợp đồng; nửa còn lại là điều được phép xảy ra trong vùng tới hạn. Không được gọi code không biết như callback hay virtual function khi đang giữ khóa, vì code đó có thể acquire khóa khác hoặc khóa lại chính khóa hiện tại [C-S42-008]. Cũng không nên giữ khóa qua I/O, await hay điểm treo: giữ khóa trong lúc block làm tăng nguy cơ deadlock và bóp nghẹt các luồng khác [C-S42-009]. Trong kernel, ràng buộc còn chặt hơn theo loại khóa: sleeping lock chỉ lấy trong ngữ cảnh task preemptible, spinning lock không được giữ qua thao tác ngủ, và vi phạm quy tắc lồng khóa sẽ bị lockdep bắt [C-S42-024].

Cuối cùng, khóa phải được release trên mọi đường thoát, kể cả ngoại lệ. RAII trong C++, khối with trong Python và try/finally của C# lock là các cách chuẩn để biến yêu cầu này thành cấu trúc thay vì kỷ luật thủ công [C-S42-021]. Khi không thể áp thứ tự toàn cục, try-lock có timeout hoặc acquire có timeout là lối thoát thực dụng: Monitor.TryEnter(300) trả false thay vì chờ mãi, còn khóa Python nhận timeout [C-S42-016]. Nhưng timeout chỉ biến deadlock thành lỗi quan sát được, không phòng ngừa nó; mã vẫn phải xử lý lỗi và trả tài nguyên, còn biện pháp gốc vẫn là quy ước thứ tự khóa [C-S42-017].

### Làm sao kiểm chứng thiết kế trước khi chạy test?

Kiểm chứng bắt đầu bằng việc làm checklist thành artifact: một bảng ghi dữ liệu chia sẻ, bất biến, khóa chủ, thứ tự khóa, ngữ cảnh gọi và các đường thoát. Bảng này buộc người thiết kế trả lời những câu hỏi mà test khó chạm tới: vùng tới hạn có block, await hay gọi callback không; ngoại lệ có release khóa không; bỏ khóa thì hỏng cái gì đo được [C-S42-020].

Bước kế là chuyển các khẳng định đó thành annotation hoặc kiểu để máy kiểm tra. Clang Thread Safety Analysis khai báo GUARDED_BY cho dữ liệu, REQUIRES/ACQUIRE/RELEASE cho hàm, rồi báo lỗi khi truy cập không khóa hoặc khóa sai; Rust đi xa hơn bằng cách gói dữ liệu trong Mutex<T> và dùng Send/Sync để chặn chia sẻ không an toàn ở compile time. C++ Core Guidelines đề xuất cùng nguyên lý: định nghĩa mutex đi cùng dữ liệu nó bảo vệ [C-S42-014] [C-S42-013].

Tuy nhiên, công cụ tĩnh chỉ kiểm những gì được khai báo và có thể báo nhầm hoặc bỏ sót: phân tích của Clang là intra-procedural, không có alias analysis, và không xử lý khóa giữ có điều kiện. Công cụ động như lockdep lại chỉ thấy các đường đã chạy. Vì vậy checklist và lập luận viết tay không bị thay thế; chúng bổ sung đúng những chỗ công cụ mù [C-S42-019].

Một cách kiểm chứng thực dụng khác là viết test căng thẳng có kiểm soát và đối chiếu với mô hình tuần tự. Nếu mọi truy cập chia sẻ đều được đồng bộ thì chương trình không còn data race và ngôn ngữ bảo đảm hành vi tuần tự nhất quán (DRF-SC); Go phát biểu bảo đảm này chính thức, còn 6.031 giải thích khóa cũng ngăn trình biên dịch và CPU tái sắp xếp truy cập [C-S42-026]. Nói cách khác, test không chứng minh được không có race, nhưng một thiết kế có lập luận và annotation thì thu hẹp được chỗ cần test.

### Vì sao hai đối tượng khóa chéo lại chết cứng?

Xét hai luồng cùng cập nhật hai đối tượng theo chiều ngược nhau. Luồng A giữ khóa đối tượng X rồi gọi sang Y; luồng B giữ khóa Y rồi gọi sang X. Mỗi luồng đã giữ một khóa và chờ khóa còn lại, nên không luồng nào nhả được khóa mình đang giữ. 6.031 minh họa bằng Wizard.friend, nơi bạn bè phải hai chiều và friend() trên Harry gọi friend() trên Snape; Java Tutorial minh họa cùng mẫu bằng bow/bowBack, nơi hai người bạn cúi chào nhau cùng lúc [C-S42-010].

Trace ngắn gọn: A acquire(X) thành công; B acquire(Y) thành công; A chờ Y; B chờ X. Không có bước nào tiếp tục được. Nếu đổi thiết kế sao cho mọi luồng acquire theo cùng thứ tự X trước Y, thì một trong hai luồng phải chờ ngay từ khóa đầu, và luồng kia hoàn thành rồi mới nhả, nên chu trình không thể hình thành [C-S42-006]. Đây là phản chứng cho câu thêm khóa là an toàn: thêm khóa đúng là thêm ràng buộc thứ tự, và ràng buộc đó phải được chứng minh chứ không chỉ được hy vọng.

Một ví dụ khác cho thấy khóa không thay thế tính nguyên tử của giao dịch. Hai luồng cùng chạy i++ trên một biến dùng chung có thể cùng đọc giá trị cũ, cùng tăng và cùng ghi lại, làm mất một cập nhật, dù mỗi lệnh đọc và ghi riêng lẻ là nguyên tử. Cách sửa là dùng Interlocked/atomic hoặc giữ khóa quanh cả chuỗi đọc-sửa-ghi [C-S42-022]. Điều này cho thấy checklist phải hỏi cả phạm vi của khóa, không chỉ sự tồn tại của khóa.

### Checklist đổi gì khi đã có công cụ tĩnh và động?

Lịch sử cho thấy công cụ và ngôn ngữ lần lượt đưa checklist vào cấu trúc. Monitor do Brinch Hansen đề xuất và Hoare hoàn thiện năm 1974; Java hiện thực hóa nó bằng synchronized, và ngữ nghĩa signal khác nhau giữa Hoare và Mesa buộc người viết phải kiểm lại điều kiện sau khi thức dậy [C-S42-012]. Kinh nghiệm Mesa là một bài học checklist: nếu thay while bằng if, consumer khác có thể tiêu thụ mất phần tử trước khi luồng chờ chạy lại; trace cho thấy fullEntries về 0 trong khi consumer vẫn tưởng còn hàng [C-S42-011].

Ngày nay các ngôn ngữ đẩy dần checklist vào kiểu và công cụ: Rust buộc mutex đi với dữ liệu và dùng Send/Sync để chặn chia sẻ sai; Clang kiểm tra annotation khóa; kernel dùng lockdep kiểm thứ tự khóa. Không có cơ chế nào phủ hết: công cụ tĩnh báo nhầm và không hiểu alias hay liên thủ tục, công cụ động chỉ thấy đường đã chạy, còn annotation phải được duy trì như một phần của interface [C-S42-019]. Vì vậy checklist vẫn là tầng lập luận con người, còn công cụ là tầng kiểm chứng lặp lại được.

## Bảng so sánh hoặc ma trận

Bảng: Bốn cách xử lý trạng thái chia sẻ theo cùng bộ tiêu chí thiết kế.

| Tiêu chí | Confinement / immutability | Truyền thông qua kênh | Khóa + monitor + annotation | Atomic |
|---|---|---|---|---|
| Khi nào chọn | Dữ liệu không cần chia sẻ hoặc không đổi [C-S42-025] | Quyền sở hữu chuyển được giữa tác nhân [C-S42-023] | Nhiều biến cùng một bất biến, cần giao dịch logic [C-S42-004] | Một biến, thao tác đọc-sửa-ghi đơn lẻ [C-S42-022] |
| Bất biến được bảo vệ bởi | Kiểu bất biến hoặc ranh giới luồng | Mỗi thời điểm một chủ sở hữu | Một khóa chủ cho cả bất biến | Một địa chỉ nguyên tử |
| Chi phí / rủi ro chính | Hạn chế kiến trúc, copy khi chia sẻ | Hàng đợi đầy có thể deadlock, khó debug [C-S42-010] | Deadlock, khóa quá hẹp, gọi code lạ [C-S42-008] | Không bảo vệ được nhiều biến |
| Kiểm chứng | Kiểu, compile time [C-S42-014] | Mô hình sở hữu, test kênh | Lockdep, TSA, thứ tự khóa [C-S42-007] | Test, mô hình bộ nhớ [C-S42-026] |

Tiêu chí quyết định là số biến cùng tham gia một bất biến và khả năng chứng minh thứ tự khóa. Khi bất biến chỉ nằm trên một biến, atomic rẻ nhất; khi nhiều biến phải đổi cùng nhau, khóa hoặc chuyển quyền sở hữu là lựa chọn đúng, còn confinement và immutability luôn là mặc định nên xét trước [C-S42-004] [C-S42-025].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất của checklist không phải là thiếu câu hỏi mà là thiếu bằng chứng thực thi: annotation khóa dễ lạc hậu khi code đổi, thứ tự khóa không modular vì phải biết mọi khóa trong hệ, và công cụ tĩnh lẫn động đều có điểm mù [C-S42-015] [C-S42-019]. Rủi ro thứ hai là giữ khóa qua await, I/O hoặc callback không kiểm soát: đây là đường ngắn nhất từ thiết kế trông đúng đến deadlock hoặc suy giảm độ trễ [C-S42-009] [C-S42-008]. Rủi ro thứ ba là tin rằng khóa quanh từng method đã đủ; nếu giao dịch logic gồm nhiều method, khóa phải thuộc về client hoặc phải có API nguyên tử [C-S42-018]. Những rủi ro này không loại bỏ được bằng một công cụ duy nhất mà bằng nhiều tầng: kiểu, annotation, lockdep, test căng thẳng và review checklist.

## Điều chỉnh nhận thức

Sau nhánh này, hiểu biết cần sửa là: thêm khóa không đồng nghĩa với an toàn, mà là thêm một ràng buộc loại trừ và thứ tự cần được chứng minh [C-S42-006]. Checklist không phải danh sách API mà là lập luận về dữ liệu, bất biến và chủ sở hữu ghi; nó phải được viết ra để review và để nuôi annotation, chứ không chỉ nằm trong đầu [C-S42-001]. Câu hỏi còn mở là làm sao giữ được lập luận đó khi vùng tới hạn chứa await hoặc khi hệ chạy nhiều event loop; công cụ hiện tại chưa kiểm chứng được các continuation chia sẻ trạng thái, nên đây vẫn là chỗ checklist phải dựa vào con người [C-S42-019].
