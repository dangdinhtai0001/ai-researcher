# S12 — Bốn điều kiện Coffman

<!-- drp-meta: profile=report kind=deep_dive -->

Chương trước đã định nghĩa khóa chết (deadlock) bằng một chu trình chờ. Chương này hỏi ngược lại phía sau định nghĩa đó: điều gì trong cấu trúc của một hệ làm cho chu trình ấy có thể hình thành, và vì sao bốn điều kiện Coffman được xem là khung chuẩn để trả lời? Giá trị thực dụng của khung này nằm ở chỗ mỗi điều kiện không phải một nhãn mô tả mà là một khe hở có thể can thiệp riêng [C-S12-001].

## Câu hỏi của nhánh

Vì sao chỉ khi cả bốn điều kiện Coffman cùng đúng thì deadlock mới có thể xảy ra, và trong một ví dụ hai khóa cụ thể thì từng điều kiện được thỏa ra sao?

Nhánh này không hỏi cách phát hiện deadlock hay cách chọn victim, mà hỏi cấu trúc logic của điều kiện: mỗi điều kiện ứng với khía cạnh nào của một vòng chờ, và phá một điều kiện thực sự cắt đứt điều gì.

## Phân tích chi tiết

### Từng điều kiện được thỏa trong một ví dụ hai khóa như thế nào?

Lấy hai tài khoản ngân hàng A và B, mỗi tài khoản có một khóa, và hai giao dịch chuyển tiền ngược chiều: luồng 1 khóa A rồi muốn khóa B, luồng 2 khóa B rồi muốn khóa A [C-S12-029]. Đây không phải ví dụ tự chế: nó là mẫu chuẩn trong giáo trình MIT 6.031 và trong các chương deadlock của sách hệ điều hành khi giải thích vì sao chuyển khoản hai chiều lại khóa chết [C-S12-008].

Đi qua bốn điều kiện. Loại trừ tương hỗ: mỗi mutex chỉ cho một luồng sở hữu tại một thời điểm, nên A và B là tài nguyên không chia sẻ được. Giữ-và-chờ: luồng 1 đang giữ khóa A trong khi chờ khóa B; nếu nó buộc phải nhả A trước khi xin B thì tình hình đã khác. Không tước đoạt: không cơ chế nào lấy khóa A khỏi luồng 1, vì khóa chỉ được nhả tự nguyện. Chờ vòng tròn: luồng 1 chờ B do luồng 2 giữ, luồng 2 chờ A do luồng 1 giữ. Đủ bốn điều kiện, hệ đứng [C-S12-029].

Một trace tối thiểu cho thấy vai trò của xen kẽ: luồng 1 acquire A thành công; bộ lập lịch chuyển sang luồng 2; luồng 2 acquire B thành công; luồng 1 xin B và bị chặn; luồng 2 xin A và bị chặn. Nếu luồng 1 chạy trọn vẹn trước khi luồng 2 bắt đầu, không có deadlock nào xảy ra. Điều này cho thấy deadlock là thuộc tính của một lịch trình cụ thể chứ không chỉ của mã nguồn, và cũng là lý do nó khó tái hiện. Ngược lại, nếu hai luồng cùng khóa A trước rồi mới khóa B, chờ vòng tròn biến mất vì mọi chờ đều hướng theo một thứ tự; đó chính là trực giác đằng sau lock ordering [C-S12-030].

Minh họa bằng đồ thị cấp phát tài nguyên làm rõ cùng cấu trúc ở dạng hình học: cạnh yêu cầu đi từ tiến trình tới tài nguyên, cạnh cấp phát đi từ tài nguyên tới tiến trình; ghép hai cạnh cho một đường P1→R2→P2→R1→P1, và chu trình ấy chính là chờ vòng tròn [C-S12-006]. Với bài toán triết gia ăn tối, mẫu đó có n nút thay vì hai: mỗi triết gia giữ đũa trái và chờ đũa phải; giáo trình Illinois nhấn mạnh xác suất xảy ra giảm khi n tăng nhưng không bao giờ về 0 [C-S12-009].

Có một tinh tế thường bị bỏ qua: chờ vòng tròn ngầm bao hàm giữ-và-chờ, nên bốn điều kiện không hoàn toàn độc lập (chưa xác minh: mới có một giáo trình UIC khẳng định trực tiếp điều này) [C-S12-004]. Vì thế nên coi chúng là bốn góc nhìn phục vụ bốn chiến lược phòng ngừa khác nhau, chứ không phải bốn nguyên nhân tách biệt. Và nếu đổi một chi tiết thì kết luận đổi: dùng trylock thay lock, luồng thất bại nhả khóa và giữ-và-chờ bị phá ngay tại chỗ [C-S12-030].

### Điều kiện nào dễ phá nhất trong thực tế?

Không có câu trả lời chung, vì «dễ» phụ thuộc tài nguyên là gì. Loại trừ tương hỗ thường không thể bỏ với tài nguyên thật sự không chia sẻ được như máy in hay khóa ghi; chỉ tài nguyên đọc, cấu trúc lock-free hoặc phân vùng dữ liệu mới bỏ được, nên đây hiếm khi là lựa chọn thực dụng [C-S12-011].

Giữ-và-chờ bỏ được bằng hai cách đều có giá. Cách thứ nhất là xin tất cả tài nguyên trước khi chạy: an toàn nhưng lãng phí và giảm song song vì tài nguyên bị giữ suốt thời gian dài. Cách thứ hai là xin từng cái theo kiểu trylock rồi nhả khi thất bại. Cách sau dễ dẫn tới livelock: các triết gia đồng loạt nhặt đũa trái, thất bại đũa phải, nhả ra, lặp mãi mà không ai ăn (chưa xác minh: mới có một nguồn giáo trình Illinois cho kịch bản này) [C-S12-012]. Còn không tước đoạt chỉ bỏ được khi tài nguyên có trạng thái lưu và phục hồi được; tước đoạt khóa đòi rollback trạng thái mà khóa bảo vệ, còn I/O đã thực hiện thì không rollback được [C-S12-011].

Vì thế trong thực tế người ta hay phá chờ vòng tròn bằng thứ tự khóa toàn cục: định nghĩa một thứ tự trên khóa và buộc mọi luồng acquire theo thứ tự tăng dần [C-S12-030]. Tài liệu MIT giải thích vì sao nó hiệu quả: thứ tự khóa áp lên các luồng nên không thể tạo chu trình trong đồ thị chờ; đổi lại nó không modular và đôi khi không biết trước khóa nào sẽ cần [C-S12-016]. Trong kernel, thứ tự này thường được biến thành một phân cấp khóa có tài liệu và được kiểm tra tự động [C-S12-022].

Với hệ biết trước nhu cầu tài nguyên, avoidance dùng Banker's algorithm giữ hệ ở trạng thái an toàn bằng cách chỉ cấp phát khi còn tồn tại một thứ tự hoàn thành; nhưng một bài giảng đại học Virginia ghi rằng gần như không có sử dụng thực tế nào của Banker's algorithm trong phần mềm hiện đại, và detect-kill-restart phổ biến hơn [C-S12-013]. Cơ sở dữ liệu minh họa đúng lựa chọn đó: PostgreSQL phát hiện deadlock và abort một transaction, InnoDB rollback transaction nhỏ nhất, và cả hai yêu cầu ứng dụng retry [C-S12-014]. Ngay cả khi phát hiện, chi phí vẫn là một biến thiết kế: PostgreSQL chỉ kiểm tra sau deadlock_timeout mặc định một giây vì phép kiểm tra tương đối đắt [C-S12-031].

### Vì sao phá được một điều kiện là đủ?

Lý do nằm ở cấu trúc logic của định nghĩa: nếu deadlock xảy ra thì cả bốn điều kiện cùng đúng. Lấy phản đảo, nếu một điều kiện sai thì deadlock không thể xảy ra [C-S12-001] [C-S12-027]. Với từng điều kiện, lập luận cụ thể như sau: nếu tài nguyên chia sẻ được thì người chờ được cấp ngay; nếu không cho giữ-và-chờ thì tác nhân phải nhả trước khi xin; nếu tước đoạt được thì hệ thu hồi từ người giữ; và nếu không có chờ vòng tròn thì không tồn tại tập tác nhân đóng kín dưới quan hệ chờ [C-S12-027].

Tuy nhiên «phá» phải là phá thật. Trylock chỉ phá giữ-và-chờ nếu nhánh thất bại thực sự nhả khóa đã giữ; timeout chỉ phá không tước đoạt nếu khi hết hạn khóa được thu hồi và trạng thái được rollback; thứ tự khóa chỉ phá chờ vòng tròn nếu mọi đường acquire đều tuân thủ. Thiếu một trong các điều kiện đó, điều kiện Coffman trên danh nghĩa bị phá nhưng trên thực tế vẫn còn [C-S12-016].

Điều quan trọng thứ hai: «đủ» ở đây chỉ đúng theo nghĩa phá điều kiện là đủ để ngăn deadlock, không có nghĩa bốn điều kiện cùng đúng là đủ để khẳng định deadlock. Với tài nguyên nhiều instance, cả bốn điều kiện có thể đúng mà hệ vẫn tiến triển, vì một tiến trình ngoài vòng nhả instance dư cho người đang chờ [C-S12-002] [C-S12-028]. Chính vì vậy chu trình trong đồ thị cấp phát chỉ là kết luận chắc chắn khi mỗi tài nguyên một instance; với nhiều instance phải chạy thuật toán phát hiện thay vì nhìn chu trình [C-S12-021].

Nhìn từ phía tập đóng kín thì bốn điều kiện là bốn mảnh của cùng một bức tranh: deadlock cần một tập tác nhân trong đó mỗi tác nhân chờ tài nguyên do tác nhân khác trong tập giữ [C-S12-005]. Bỏ một mảnh thì tập không khép được, nên phá một điều kiện là đủ. Điều này cũng giải thích vì sao bốn điều kiện là công cụ chẩn đoán chứ không phải thuật toán phát hiện: chúng nói phải chứng minh gì, không nói tìm chu trình ở đâu.

## Bảng so sánh hoặc ma trận

Bảng: Bốn điều kiện Coffman theo cách phá, chi phí, nơi gặp và bằng chứng.

| Điều kiện | Cách phá | Chi phí / rủi ro | Nơi gặp trong thực tế |
|---|---|---|---|
| Mutual exclusion | Chia sẻ tài nguyên, lock-free, chỉ đọc | Thường bất khả thi; có thể phải đổi thiết kế dữ liệu | Khóa ghi, máy in [C-S12-011] |
| Hold-and-wait | Xin tất cả trước; trylock rồi nhả | Lãng phí, giảm song song; nguy cơ livelock [C-S12-011] | Chuyển khoản giữ A chờ B [C-S12-029] |
| No preemption | Timeout, tước đoạt, rollback | Cần trạng thái rollback được; I/O không rollback được [C-S12-011] | Transaction bị abort [C-S12-014] |
| Circular wait | Thứ tự khóa toàn cục hoặc phân cấp | Không modular; có thể không biết trước khóa cần [C-S12-016] | Lock ordering trong kernel [C-S12-022] |

Đọc bảng theo cột chi phí: phá chờ vòng tròn thắng trong code hệ thống vì thứ tự khóa là quy ước tĩnh có thể kiểm chứng bằng công cụ như lockdep [C-S12-022]; phá giữ-và-chờ hoặc không tước đoạt thắng trong giao dịch vì transaction đã có sẵn rollback [C-S12-014]; còn loại trừ tương hỗ hầu như bất khả xâm phạm nên hiếm khi là lựa chọn [C-S12-011].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là ngộ nhận logic: bốn điều kiện là cần chứ không đủ, nên thấy đủ bốn mà kết luận deadlock sẽ báo động giả, còn thấy không đủ bốn mà bỏ qua chu trình thật là bỏ sót [C-S12-015]. Rủi ro thứ hai là phá điều kiện kiểu hình thức: quên nhả khóa trong nhánh trylock thất bại không những không phá được giữ-và-chờ mà còn tạo livelock hoặc starvation [C-S12-016].

Trong hệ thật, deadlock còn trốn ở nơi không có mutex: blocking message passing với buffer đầy tạo chu trình client-server, và block trên async trong SynchronizationContext đơn luồng ở .NET giữ thread trong khi continuation cần đúng thread đó [C-S12-017]; sync-over-async vẫn là nguyên nhân phổ biến của deadlock .NET hiện đại [C-S12-026]. Các công cụ phát hiện cũng chỉ đáng tin một chiều: Go báo deadlock chỉ khi toàn chương trình dừng, còn deadlock cục bộ thì im lặng [C-S12-010]; PostgreSQL không bảo đảm transaction nào sẽ bị abort, nên ứng dụng không được phụ thuộc vào victim [C-S12-025]. Cuối cùng, phát hiện có chi phí riêng: kiểm tra quá thường xuyên làm chậm hệ [C-S12-031], và InnoDB phải giới hạn tìm kiếm trong wait-for list để giữ chi phí hữu hạn [C-S12-023].

## Điều chỉnh nhận thức

Cách hiểu phổ biến «đủ bốn điều kiện là deadlock» phải sửa thành «thiếu một điều kiện là chắc chắn không deadlock, đủ bốn chỉ là có thể» [C-S12-015] [C-S12-002]. Cách hiểu «deadlock là chuyện của mutex» cũng phải sửa: message passing và async cũng tạo vòng chờ [C-S12-017] [C-S12-026].

Về lịch sử, khung 1971 vẫn sống vì nó không phải thuật toán mà là danh sách nghĩa vụ chứng minh: prevention, detection cùng recovery, và avoidance [C-S12-018]. Các giải pháp partial ordering của Dijkstra là tiền thân của lock ordering [C-S12-019], và tầng công cụ hiện đại như lockdep hiện thực hóa ý tưởng chứng minh trước khi deadlock xảy ra thay vì chờ chu trình xuất hiện [C-S12-020].

Câu hỏi còn mở: khi tài nguyên không có chủ sở hữu rõ ràng như goroutine chờ channel, mô hình Coffman cần mở rộng ra sao? Go runtime lảng tránh bằng cách chỉ kết luận cho toàn chương trình [C-S12-024], và giới hạn đó vẫn chưa được giải quyết [C-S12-025].
