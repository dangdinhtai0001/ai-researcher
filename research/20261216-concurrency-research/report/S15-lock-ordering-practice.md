# S15 — Lock ordering trong thực tế: khóa lồng, try-lock và timeout

<!-- drp-meta: profile=report kind=deep_dive -->

S14 đã trả lời vì sao một thứ tự toàn cục của các khóa là đủ để phá chu trình chờ. Câu trả lời đó đẹp trên giấy, nhưng hệ thật hiếm khi biết trước mọi khóa mà một luồng sẽ cần, và càng hiếm khi mọi subsystem chịu chung một thứ tự. Chương này không nhắc lại định nghĩa khóa chết; nó hỏi phần khó hơn: khi thứ tự toàn cục bất khả thi, còn những lối thoát nào, mỗi lối phá vòng chờ ở đâu, và cái giá nào phải trả.

## Câu hỏi của nhánh

Khi không thể áp một thứ tự toàn cục cho mọi khóa, kỹ thuật nào còn giữ được hệ không rơi vào khóa chết, và mỗi kỹ thuật phá vòng chờ ở đúng chỗ nào?

## Phân tích chi tiết

Trước hết cần chốt phạm vi: đây là các khóa lồng nhau trong một tiến trình hoặc một kernel, không phải khóa phân tán giữa các node. "Lock ordering trong thực tế" vì vậy không đồng nghĩa với "một thứ tự toàn cục"; nó là cả một bộ kỷ luật gồm hierarchy, try-lock, timed lock và detection [C-S15-001]. Bộ kỷ luật này nhắm vào đúng một cấu trúc: chu trình trong đồ thị chờ [C-S15-005]. Hiểu mỗi kỹ thuật phá chu trình ở cạnh nào là cách duy nhất để biết khi nào nó thất bại, và đó là bản đồ của cả chương [C-S15-027].

### Try-lock phá chu trình chờ ở đâu?

Try-lock là acquire không chờ. `pthread_mutex_trylock` không treo thread nếu mutex (khóa loại trừ tương hỗ) đang bị giữ; nó trả `EBUSY` ngay [C-S15-003]. Java `Lock.tryLock` trả `false`, còn Go `Mutex.TryLock` trả `bool` [C-S15-003]. Điểm chung: caller nhận câu trả lời ngay lập tức và tự quyết định làm gì tiếp, thay vì bị đưa vào hàng chờ.

Cơ chế phá chu trình nằm ở điều kiện giữ-chờ. Một chu trình chỉ đóng khi mỗi thread đang giữ tài nguyên này trong lúc chờ tài nguyên kia, tức điều kiện giữ-chờ trong bốn điều kiện Coffman [C-S15-005]. Nếu lần acquire thứ hai dùng try-lock và thất bại, thread nhả khóa thứ nhất rồi thử lại; nó không còn giữ trong khi chờ, nên không cạnh nào của nó kéo dài vô hạn [C-S15-004]. Đây chính là cách "breaking hold-and-wait" mà giáo trình hệ điều hành mô tả: thay vì chờ trong tư thế giữ, thread lùi về trạng thái trống tay [C-S15-004].

Ví dụ có trace: trong Multithreaded Programming Guide, thread 1 giữ `m1` rồi khóa `m2` theo thứ tự; thread 2 cần `m2` trước, nên lặp: khóa `m2`, trylock `m1`; nếu thất bại thì unlock `m2` và lặp lại [C-S15-004]. Nếu thread 2 dùng lock thường thay vì trylock, hai thread có thể chờ nhau: T1 giữ `m1` chờ `m2`, T2 giữ `m2` chờ `m1` [C-S15-005]. Trong phiên bản try-lock, T2 không bao giờ giữ `m2` khi chờ `m1`, nên T1 luôn có đường tiến. Điều này cho thấy try-lock không dẹp bỏ tranh chấp; nó chỉ dẹp bỏ việc giữ tài nguyên trong lúc chờ. Cùng dạng đó xuất hiện ở cấp ứng dụng: hai Wizard gọi `friend()` lẫn nhau, mỗi thread giữ monitor của một đối tượng rồi xin monitor của đối tượng kia, tạo deadly embrace khó tái hiện vì phụ thuộc interleaving [C-S15-007].

Nhưng điều kiện thành công rất mạnh: mọi đường đi đều phải nhả khóa khi thất bại. Chỉ cần một nhánh quên nhả, chu trình trở lại [C-S15-028]. Và try-lock đổi deadlock lấy retry: hai thread có thể lặp mãi, nhất là khi backoff cố định; cần jitter hoặc exponential backoff, giới hạn retry và lưu ý fairness để tránh starvation [C-S15-029]. Bằng chứng thực nghiệm cho livelock trong try-lock chỉ có một nguồn T2 trong bộ sưu tập này, nên chi tiết "backoff ngẫu nhiên đủ để phá đồng pha" được đánh dấu chưa xác minh [C-S15-016].

Một biến thể nguy hiểm là try-lock trong vòng lặp bận while vẫn giữ khóa, ví dụ `while (!b.tryLock()) {}`. Về hình thức thread không block, nhưng nó vẫn giữ A và chờ B, nên chu trình giữ-chờ còn nguyên; try-lock ở đây chỉ đổi chờ khóa thành quay CPU [C-S15-028]. Giao thức đúng là nhả A trước khi thử B, hoặc giữ thứ tự acquire cố định cho mọi đường đi. Nếu mọi thread nhả đúng, hệ có thể chịu được thứ tự acquire tùy ý mà vẫn không deadlock, đổi lại phải xử lý thất bại [C-S15-029]. Chính vì thế tài liệu Go cảnh báo TryLock đúng đắn là hiếm và thường là dấu hiệu của vấn đề thiết kế sâu hơn [C-S15-032].

### Timeout có thể biến deadlock thành lỗi ở tầng nào?

Timed lock là biến thể có hạn giờ. `pthread_mutex_timedlock` chờ đến một thời điểm tuyệt đối trên `CLOCK_REALTIME` rồi trả `ETIMEDOUT` nếu không lấy được [C-S15-013]. `ReentrantLock.tryLock(timeout, unit)` chờ tối đa hạn đó, trả `false` khi hết hạn và ném `InterruptedException` nếu bị ngắt [C-S15-012]. Khác với try-lock tức thời, nó chấp nhận chờ, nhưng không chấp nhận chờ vô hạn.

Timeout tác động vào điều kiện không tước đoạt: thread tự dừng chờ. Vì vậy nó không chứng minh có chu trình; nó chỉ bảo đảm chờ có hạn [C-S15-013]. Đó là lý do timeout là "lỗi ở tầng ứng dụng": API trả `ETIMEDOUT` hoặc `false`, và caller phải quyết định retry, bỏ cuộc hay bù trừ [C-S15-012]. Trong database, cùng sự kiện đó được ánh xạ thành rollback: InnoDB dựa vào `innodb_lock_wait_timeout` khi detection bị tắt [C-S15-014], còn PostgreSQL abort một transaction khi phát hiện deadlock; nếu không, transaction xin khóa sẽ chờ vô hạn [C-S15-024].

Timeout có hai bẫy định lượng. Quá ngắn: một thread giữ khóa bình thường nhưng chậm bị coi là lỗi, làm tăng tải retry. Quá dài: hệ giữ tài nguyên và thread lâu hơn cần thiết. Không có giá trị đúng phổ quát; timeout nên xuất phát từ latency budget của caller. Bằng chứng từ PostgreSQL cho thấy giữ transaction mở trong khi chờ người dùng khiến khóa bị giữ lâu và các transaction khác phải chờ [C-S15-024].

Ở tầng detection, timeout còn là lưới an toàn cuối khi đồ thị chờ quá lớn: InnoDB coi wait-for list quá 200 transaction, hoặc hơn 1.000.000 khóa phải xét, là deadlock và rollback [C-S15-010], và có thể tắt hẳn detection để dựa vào timeout [C-S15-014]. Đánh đổi: detection tìm chu trình thật, còn timeout chỉ cắt theo thời gian nên không phân biệt deadlock với người giữ khóa chậm [C-S15-026].

Một trace cụ thể giúp thấy timeout khác detection ở đâu. Hai transaction cùng cập nhật hai tài khoản theo thứ tự ngược nhau: T1 khóa hàng 11111 rồi xin 22222, T2 khóa 22222 rồi xin 11111; mỗi bên giữ một hàng và chờ hàng kia [C-S15-005]. PostgreSQL phát hiện chu trình và abort một transaction, thường sau khi đồ thị đã đóng; nếu detector không chạy, cả hai chờ vô hạn vì PostgreSQL không tự hết hạn khóa [C-S15-024]. Nếu đổi sang timeout thuần, một bên chỉ được giải phóng sau khi hết ngưỡng, dù chu trình đã rõ từ lâu; nếu đổi sang thứ tự cố định, chu trình không bao giờ hình thành. Điều này cho thấy timeout là biện pháp theo thời gian, detection là theo cấu trúc, còn ordering là theo thiết kế.

### Lock hierarchy của kernel đảm bảo điều gì?

Lock hierarchy là kỹ thuật đặt mức. Nếu A từng được lấy trước B và B trước C, hierarchy là A-B-C; code không được lấy A sau B hoặc C [C-S15-002]. Solaris guide diễn đạt tương tự: gán số cho mutex và không được lấy mutex số `n` nhỏ khi đang giữ mutex số lớn hơn [C-S15-002]. Đây là một thứ tự từng phần do con người khai báo, không phải thuộc tính tự sinh của code.

Trong kernel, hierarchy không chỉ là quy ước mà còn là luật lồng theo loại khóa: sleeping lock không được lồng trong CPU-local hoặc spinning lock, nhưng spinning lock được lồng trong sleeping lock; trên PREEMPT_RT thứ tự là sleeping lock, rồi `spinlock_t`/`rwlock_t`/`local_lock`, rồi `raw_spinlock_t` [C-S15-030]. Lý do: loại khóa quyết định ngữ cảnh có thể ngủ hay không, và đảo ngữ cảnh tạo deadlock mà thứ tự giữa hai khóa cụ thể không cứu được.

Hierarchy đảm bảo gì? Nó làm đồ thị acquire có một thứ tự từng phần nhất quán, nên không thể có chu trình nếu mọi đường đi tuân thủ. Nhưng nó không chứng minh code tuân thủ: lock ordering không modular, code phải biết mọi khóa của hệ hoặc subsystem và có thể không biết trước sẽ cần khóa nào [C-S15-011]. Vì vậy kernel dùng validator: bộ kiểm thứ tự khóa (lockdep, xem chương S36) ghi cạnh `L1→L2` và báo khi cạnh mới đóng chu trình, không cần deadlock thật [C-S15-006]; witness của FreeBSD làm việc tương tự và có thể panic khi sai thứ tự [C-S15-020]. Vi phạm hierarchy vẫn là "deadlock chờ xảy ra" kể cả khi các nhánh không thể chạy đồng thời [C-S15-002].

Lịch sử cho thấy đây là vấn đề lâu dài: lockdep ra đời khoảng 2006–2007 [C-S15-019], witness đi từ BSD/OS 5.0 sang FreeBSD 5.0 [C-S15-020], Linux mutex thay binary semaphore năm 2006 [C-S15-022]. Bài học: hierarchy là cách bảo đảm cấu trúc, nhưng cần máy kiểm vì con người không giữ nổi quy ước trong code lớn [C-S15-025].

Cái máy kiểm đó hoạt động trên một mức trừu tượng khác với khóa thật. Lockdep lập luận trên lock-class, tức nhóm các khóa cùng quy tắc khóa, chứ không trên từng instance; nhờ vậy đồ thị phân tích nhỏ hơn nhiều so với số khóa thực tế [C-S15-033]. Hệ quả là một báo cáo của lockdep nói về "lớp khóa", không nói về hai biến mutex cụ thể trong stack trace; muốn tái hiện phải tìm đúng call site tạo ra cạnh. Đây là điểm mạnh khi số instance lớn và là điểm yếu khi một instance được dùng theo hai cách khác nhau: validator có thể báo dương tính giả, và annotation để dập báo cáo lại làm mất khả năng phát hiện lỗi thật trên cặp đó [C-S15-025].

## Bảng so sánh hoặc ma trận

Bảng: So sánh các kỹ thuật chống deadlock khi không thể áp thứ tự toàn cục

| Kỹ thuật | Phá ở đâu | Bảo đảm liveness | Rủi ro chính | Chi phí và ngữ cảnh |
|---|---|---|---|---|
| Lock ordering / hierarchy | Chờ vòng tròn, mang tính cấu trúc | Có nếu mọi đường tuân thủ thứ tự | Vi phạm âm thầm, giảm song song, không modular | Review cộng validator; kernel và database |
| Try-lock, nhả, backoff | Giữ-chờ | Không tuyệt đối; phụ thuộc giao thức | Livelock, starvation, code phức tạp | Thấp; ứng dụng và tầng dịch vụ |
| Timeout / timed lock | Không tước đoạt, chờ hữu hạn | Chờ có hạn, không chứng minh deadlock | Dương tính giả, retry storm, tăng latency | Trung bình; API dịch vụ |
| Detection và recovery | Phát hiện chu trình | Hệ tiến nếu nạn nhân được abort và retry | Chi phí cao, điểm mù instrument | Cao; kernel và database |

Sau bảng, tiêu chí quyết định là loại bảo đảm bạn cần. Nếu cần "không bao giờ deadlock" và biết trước mọi khóa, ordering thắng [C-S15-023]. Nếu cần giữ song song và chấp nhận retry, try-lock thắng nhưng phải trả giá bằng livelock và starvation [C-S15-029]. Nếu cần chặn trễ và có SLA, timeout là lưới an toàn [C-S15-012]. Nếu tải cao và muốn phục hồi tự động, detection thắng nhưng đắt [C-S15-014].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là giao thức không được áp toàn bộ. Try-lock chỉ phá chu trình khi mọi nhánh nhả khóa khi thất bại; một API công khai quên điều đó là đủ [C-S15-028]. Sai lầm cụ thể thường gặp là try-lock thất bại nhưng không nhả khóa đã giữ, hoặc quên `unlock` trong `finally`, biến try-lock thành chờ thường và giữ nguyên khả năng chu trình [C-S15-015]. Tương tự, hierarchy chỉ hữu ích nếu mọi subsystem tuân thủ, còn một driver vi phạm đủ tạo AB-BA [C-S15-002]. Đây là lý do các công cụ như lockdep, witness và Driver Verifier tồn tại: chúng kiểm thay con người [C-S15-006].

Rủi ro thứ hai là đổi deadlock lấy bệnh khác. Try-lock cộng retry có thể thành livelock; backoff cố định khiến các thread đồng pha, còn thiếu giới hạn retry dẫn tới starvation [C-S15-029]. Chi tiết định lượng về backoff ngẫu nhiên vẫn chưa xác minh trong bộ nguồn này [C-S15-016]. Timeout có thể biến chậm thành lỗi và kích hoạt retry storm [C-S15-012]; bản thân nó không chứng minh deadlock [C-S15-013].

Rủi ro thứ ba là chi phí và điểm mù của detection. Lockdep chậm đáng kể nên thường chỉ bật khi phát triển, không ở production [C-S15-031]; InnoDB có thể phải tắt detection ở tải cao [C-S15-014] với giới hạn 200 transaction hoặc 1.000.000 khóa [C-S15-010]. Validator chỉ thấy khóa đi qua primitive được instrument, và annotation để dập dương tính giả lại che lỗi thật trên cặp khóa đó [C-S15-025]. Đây là giới hạn cấu trúc, không phải bug có thể vá hết.

## Điều chỉnh nhận thức

Trước chương này, dễ nghĩ "lock ordering" là một thứ tự toàn cục và "try-lock" là bản sửa miễn phí. Sau chương, bức tranh đúng hơn là ba tầng: cấu trúc (hierarchy và ordering), giao thức động (try-lock cộng backoff, timeout) và quan sát (detection, validator) [C-S15-001]. Không tầng nào thay được tầng khác: hierarchy không chứng minh code tuân thủ [C-S15-025]; try-lock không đảm bảo tiến độ [C-S15-029]; timeout không phải detection [C-S15-013]. Câu hỏi còn mở: có thể chứng minh absence of deadlock cho code không instrument mà không cần mô hình thứ tự do con người khai báo? Với khóa tự chế và hệ đa node, câu trả lời vẫn chưa có [C-S15-025].
