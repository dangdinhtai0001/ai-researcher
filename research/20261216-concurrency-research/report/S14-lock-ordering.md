# S14 — Lock ordering: thứ tự toàn cục phá chu trình chờ

<!-- drp-meta: profile=report kind=deep_dive -->

Nhánh này đi vào một trong bốn cách phá deadlock cổ điển [C-S14-002]: áp một thứ tự lên các khóa để đường chờ không bao giờ khép thành vòng. Câu hỏi không phải là thứ tự nào tiện cho lập trình viên, mà là thứ tự đó phải mạnh đến mức nào, vì sao nó đủ về mặt chứng minh, và làm sao biết một đoạn mã cụ thể có thật sự tuân thủ nó giữa callbacks, khóa động và các tầng module.

## Câu hỏi của nhánh

Vì sao một thứ tự toàn cục trên các khóa là đủ để loại bỏ deadlock, và một thứ tự từng phần cần thỏa điều kiện gì để mọi cặp khóa có thể bị giữ đồng thời đều so sánh được?

## Phân tích chi tiết

### Thứ tự từng phần cần điều kiện gì để mọi cặp khóa so sánh được?

Không cần một thứ tự toàn phần trên mọi khóa. Điều kiện đủ là: nếu hai khóa có thể cùng bị một luồng giữ tại một thời điểm thì chúng phải so sánh được, tức phải có a trước b hoặc b trước a; còn hai khóa không bao giờ được giữ đồng thời thì không cần xếp thứ tự [C-S14-023]. Khi điều kiện đó thỏa, thứ tự từng phần luôn mở rộng được thành một dãy tuyến tính bằng sắp xếp tô-pô, nên khi chứng minh ta hoàn toàn được phép giả định chỉ có một thứ tự khóa duy nhất và bỏ qua những khóa không dùng đến [C-S14-024].

Vì sao cặp không so sánh được lại nguy hiểm? Một thứ tự từng phần chỉ nói rằng vài cặp khóa có quan hệ với nhau, còn cặp không có quan hệ thì luật không cấm cả hai chiều. Nếu hai luồng lấy đúng hai khóa đó theo hai chiều ngược nhau, mỗi luồng giữ một khóa và chờ khóa kia; đó chính là cách đồ thị chờ hình thành chu trình [C-S14-004]. Ví dụ chuyển tiền cho thấy hậu quả cụ thể: hai giao dịch ngược chiều cùng khóa tài khoản nguồn trước sẽ deadlock, còn khi sắp theo id tài khoản thì cả hai khóa tài khoản nhỏ trước và deadlock biến mất [C-S14-007]. Nói cách khác, điều kiện so sánh được không phải là chi tiết hình thức: nó chính là điều kiện để bước chứng minh ở phần sau áp dụng được cho mọi cạnh có thể xuất hiện.

Thực tế, các hệ thống hay dùng một thứ tự mạnh hơn mức cần thiết: gán số cho mọi khóa và cấm acquire khóa có số thấp hơn khi đang giữ khóa có số cao hơn [C-S14-003]. Cách này biến mọi cặp khóa thành so sánh được, kể cả cặp không bao giờ gặp nhau; cái giá là mất tự do và đôi khi phải xếp thứ tự cho những khóa chẳng liên quan. Đó là đánh đổi có chủ đích: dễ kiểm tra hơn là tối thiểu hóa quan hệ.

### Đồ thị chờ mất chu trình vì đâu?

Mô hình hóa rất gọn: mỗi khóa là một đỉnh, mỗi lần một luồng acquire khóa B khi đang giữ khóa A sinh ra cạnh A → B. Nếu mọi luồng tôn trọng một thứ tự toàn cục thì mọi cạnh đều đi từ khóa nhỏ hơn sang khóa lớn hơn [C-S14-004]. Một deadlock, theo đúng nghĩa, là một tập luồng chờ nhau vòng tròn: T1 giữ a chờ b, T2 giữ b chờ c, ..., Tn giữ khóa cuối chờ a [C-S14-006].

Chứng minh bằng phản chứng ngắn hơn mọi hình vẽ. Giả sử có deadlock và mỗi luồng đã acquire khóa mình đang giữ trước khi chờ khóa kế tiếp. Khi đó mỗi cạnh cho bất đẳng thức nghiêm ngặt giữa khóa giữ và khóa chờ. Ghép các bất đẳng thức dọc chu trình ta được a nhỏ hơn a, mâu thuẫn với tính phản xứng của quan hệ thứ tự [C-S14-006]. Vậy chỉ cần mọi đường acquire tuân thủ thứ tự, chu trình không thể tồn tại, và deadlock bị loại bỏ về mặt cấu trúc chứ không nhờ may mắn về lịch trình.

Mô hình đồ thị này còn cho phép kiểm tra tự động. Bộ kiểm tra thứ tự khóa của kernel không cần chứng kiến deadlock thật: nó ghi các cạnh phụ thuộc quan sát được, và khi thêm một cạnh tạo chu trình, nó báo ngay cả khi hai luồng chưa từng chạy đồng thời [C-S14-009]. Về lý thuyết, một chu trình mạnh trong đồ thị phụ thuộc là điều kiện vừa đủ vừa cần cho khả năng deadlock [C-S14-005]. Đây là điểm đẹp của cách tiếp cận: thay vì chứng minh bằng lời cho từng đường mã, ta quy bài toán về kiểm tra tính acyclic của một đồ thị hữu hạn.

Lịch sử của lập luận này cũng đáng chú ý. Dijkstra đã mô tả hệ điều hành như các tầng tuần tự và chỉ ra rằng thứ bậc trong những vùng tới hạn lồng nhau tránh được deadly embrace hệt như cách các semaphore loại trừ tương hỗ phải được xếp thứ tự [C-S14-016]. Ông gọi đó là khía cạnh thẩm mỹ của quan hệ director-secretary: một secretary có thể là director của secretary khác, tạo thành cây mà thứ tự đi từ trên xuống. Điều này giải thích vì sao thứ tự khóa thường trùng với thứ bậc module của hệ thống.

### Làm sao chứng minh code hiện tại tuân thủ thứ tự đó?

Có ba mức bằng chứng, yếu dần hoặc mạnh dần tùy cách nhìn. Mức thứ nhất là quy ước được ghi thành tài liệu và thứ bậc số: mỗi khóa có mức, và luật là không acquire khóa mức thấp khi đang giữ mức cao [C-S14-003]. Trong xv6, thứ tự khóa không chỉ là quy ước chung mà trở thành một phần đặc tả của từng hàm: người gọi phải gọi theo cách khiến các khóa được lấy đúng thứ tự, và tài liệu liệt kê cả chuỗi khóa năm phần tử trong đường tạo file [C-S14-008]. Tài liệu hóa như vậy là điều kiện cần nhưng không đủ, vì nó chỉ đúng khi mọi người đọc và không ai viết đường mới sai.

Mức thứ hai là kiểm tra tĩnh. Nếu số khóa biết trước và cố định, có thể mã hóa các tùy chọn khóa vào hệ thống kiểu để trình biên dịch từ chối lời gọi lấy khóa sai thứ tự [C-S14-022]. Cách này đưa ra bảo đảm mạnh nhất trước khi chạy, nhưng đúng như giới hạn của nó: không hợp với khóa được tạo động hoặc fine-grained, nơi danh tính khóa chỉ biết lúc chạy, và cũng không xử lý tốt tái nhập [C-S14-022].

Mức thứ ba là kiểm tra động. Kernel Linux dựng đồ thị phụ thuộc từ các chuỗi acquire thực tế, gộp các khóa cùng lớp với nhau, và cảnh báo khi có chu trình [C-S14-009] [C-S14-017]. Cách này xử lý được khóa động và đường mã phức tạp, nhưng có hai giới hạn cố hữu: nó chỉ thấy những chuỗi đã từng xảy ra, và cùng một lớp khóa có thể có nhiều thứ tự hợp lệ khác nhau khiến nó báo nhầm; kernel phải dùng nested annotation để phân biệt các lớp con [C-S14-020]. Vì vậy đây là bằng chứng theo nghĩa kiểm chứng dần, không phải chứng minh tuyệt đối cho mọi đường chưa chạy.

Cuối cùng, nhiều hệ thống coi thứ tự khóa là phòng ngừa tốt nhất nhưng vẫn giữ lưới an toàn phát hiện và phục hồi. PostgreSQL phát hiện chu trình và hủy một transaction, rồi ứng dụng retry; tài liệu của nó vẫn nói thẳng rằng cách phòng ngừa tốt nhất là mọi ứng dụng acquire khóa trên nhiều đối tượng theo cùng thứ tự [C-S14-012]. Sự kết hợp ba mức này là thực tế phổ biến: tài liệu để thiết kế, kiểm tra động để tìm lỗi, phát hiện để không treo hệ thống khi lỗi lọt.

## Bảng so sánh hoặc ma trận

Bảng: So sánh năm chiến lược xử lý deadlock theo cùng bộ tiêu chí.

| Tiêu chí | Lock ordering | Coarse-grained locking | Try-lock / backoff | Detection + abort | Kiểm tra kiểu |
|---|---|---|---|---|---|
| Bảo đảm | Không chu trình nếu mọi đường tuân thủ [C-S14-001] | Một khóa lớn nên không chu trình [C-S14-011] | Phá giữ-chờ, có thể livelock [C-S14-015] | Phục hồi sau khi phát hiện [C-S14-012] | Từ chối lúc biên dịch nếu sai thứ tự [C-S14-022] |
| Tính modular | Thấp: cần biết thứ tự toàn hệ thống [C-S14-010] | Cao: một khóa cho một vùng | Trung bình: try rồi nhả [C-S14-019] | Cao: DB tự xử lý [C-S14-012] | Thấp: phải khai báo mọi tùy chọn khóa [C-S14-022] |
| Song song | Cao nếu thứ tự hợp lý [C-S14-018] | Thấp [C-S14-011] | Trung bình [C-S14-019] | Cao [C-S14-012] | Cao [C-S14-022] |
| Khóa động | Khó: danh tính chỉ biết lúc chạy [C-S14-021] | Dễ | Dễ | Dễ | Kém: chỉ tập cố định [C-S14-022] |
| Chi phí | Kỷ luật và tài liệu toàn hệ thống [C-S14-010] | Mất hiệu năng [C-S14-011] | Retry, đói tài nguyên [C-S14-015] | Abort và retry [C-S14-012] | Công cụ biên dịch, hạn chế biểu đạt [C-S14-022] |

Tiêu chí quyết định thường là tập khóa có biết trước hay không. Nếu tập khóa cố định và đường mã nằm trong tầm kiểm soát, lock ordering hoặc kiểm tra kiểu cho bảo đảm mạnh nhất với ít chi phí runtime [C-S14-022]. Nếu khóa sinh động theo dữ liệu, như khóa dòng trong cơ sở dữ liệu, phát hiện rồi abort thực tế hơn là cố chứng minh một thứ tự toàn cục [C-S14-012]. Nếu cần giữ song song và không muốn biết toàn bộ thứ tự, try-lock/backoff là lựa chọn trung dung, nhưng phải chấp nhận livelock [C-S14-015].

## Điểm nghẽn & rủi ro

Điểm nghẽn lớn nhất không phải thuật toán mà là tính không modular. Thứ tự khóa là một hợp đồng toàn hệ thống: nó xuyên qua ranh giới module và buộc module cấp dưới phải biết về khóa của module cấp trên [C-S14-010]. Khi một hàm được gọi trong lúc đang giữ khóa lại acquire khóa khác, thứ tự thực tế phụ thuộc vào ngữ cảnh gọi, không phải vào thân hàm; đây chính là bẫy của friend() gọi that.friend() [C-S14-013]. Tệ hơn, khóa tái nhập cùng một khóa có thể tự treo luồng: mutex thường deadlock, ERRORCHECK trả lỗi, còn hành vi của Rust được để không xác định [C-S14-014].

Rủi ro thứ hai là khoảng cách giữa mô hình và thực tế. Danh tính khóa có thể chỉ được biết sau khi đã giữ khóa khác, nên không thể viết một thứ tự tĩnh hoàn chỉnh [C-S14-021]. Detector động bổ khuyết nhưng chỉ thấy các đường đã chạy, và có thể báo nhầm khi một lớp khóa có nhiều thứ tự hợp lệ [C-S14-020]. Try-lock có thể đổi deadlock thành livelock nếu retry không lùi ngẫu nhiên hoặc không nhả hết khóa [C-S14-015].

Rủi ro thứ ba là độ tin của kết luận. Trong phiên này tôi chỉ có bằng chứng tài liệu và lập luận, không có phép đo thời gian hay benchmark: ví dụ chuyển tiền là trace logic, còn chuỗi khóa xv6 là danh sách khóa chứ không phải số đo tranh chấp. Vì vậy các khẳng định về hiệu năng của lock ordering so với coarse-grained locking ở đây dựa vào lập luận của tài liệu [C-S14-011], không phải số liệu đo được trên máy cụ thể.

## Điều chỉnh nhận thức

Hiểu biết ban đầu có thể là: lock ordering chỉ là sắp các khóa theo một danh sách. Sau nhánh này, phải sửa thành: đó là một giao thức trên mọi đường thực thi, kể cả callbacks và các hàm thư viện mà caller không thấy; một đường sai làm hỏng toàn bộ chứng minh [C-S14-013]. Cũng nên sửa hiểu nhầm rằng cần thứ tự toàn phần trên mọi khóa: thứ tự từng phần là đủ, miễn mọi cặp có thể bị giữ đồng thời đều so sánh được [C-S14-023]. Cuối cùng, sự tồn tại của một thứ tự đúng không đồng nghĩa với việc nó được tuân thủ: cần cả tài liệu, kiểm tra động và lưới an toàn phục hồi [C-S14-012] [C-S14-020].

Câu hỏi trung tâm quay lại ở đây: thứ tự toàn cục đủ vì một deadlock sẽ tạo ra chuỗi bất đẳng thức nghiêm ngặt khép kín, mà chuỗi đó không thể tồn tại trong một quan hệ thứ tự [C-S14-006]. Những gì còn mở là làm sao chứng minh điều đó cho các chương trình có khóa sinh động và đường gọi ẩn mà không phải trả giá bằng detection rồi abort [C-S14-021].
