# S15 — Deadlock và các chiến lược xử lý

## Mục tiêu học
- Trình bày được bốn điều kiện Coffman và vì sao phá một điều kiện là đủ để tránh **deadlock**.
- Phân biệt được prevention, avoidance và detection kèm cơ chế tương ứng.
- Giải thích được priority inheritance trong RT-mutex và vai trò của try-lock trong giao thức khóa.
- Đọc được wait-for graph của một tình huống khóa thực tế.

## Tiền đề
- S13 — Khóa: spinlock, mutex và futex: giải thích được cách dựng spinlock/mutex từ atomic (test-and-set/CAS), vai trò futex và nhu cầu memory barrier; deadlock là mặt trái của giao thức khóa đó.

## Trực giác
Hãy hình dung bốn chiếc xe ở một ngã tư, mỗi xe đã chiếm một nhánh đường và chờ nhánh tiếp theo do xe kế tiếp giữ. Không xe nào tiến được, mỗi xe lại giữ đúng thứ người khác cần: đó là deadlock. Bốn điều kiện của nó giống bốn điều kiện của tắc đường: mỗi đoạn đường chỉ một chiếc (mutual exclusion), xe vừa giữ đường vừa chờ đường khác (hold-and-wait), không ai bị kéo ra khỏi xe (no preemption), và các xe chờ nhau thành vòng (circular wait). Phá một điều kiện là đủ: đường một chiều phá vòng, quy định chờ ngoài ngã tư phá hold-and-wait, xe cứu hộ phá no-preemption. Priority inheritance giống việc xe đang chặn đường xe cấp cứu được tạm thời hộ tống đi trước để giải phóng đường.

## Cơ chế chi tiết

**Deadlock** là trạng thái một tập tác vụ chờ nhau vĩnh viễn; bốn điều kiện Coffman phải cùng thỏa là mutual exclusion, hold-and-wait, no preemption và circular wait, nên phá bất kỳ điều kiện nào là đủ để tránh deadlock [C-S15-001]. Định nghĩa này quan trọng vì nó biến deadlock từ một hiện tượng mơ hồ thành một tập điều kiện có thể kiểm tra: muốn chứng minh hệ thống không deadlock, hãy chỉ ra ít nhất một điều kiện không bao giờ xảy ra. Bốn điều kiện cũng là checklist khi thiết kế: nếu không muốn cấm preemption hay bỏ mutual exclusion, cách thực tế nhất thường là phá circular wait bằng thứ tự tài nguyên.

Đồ thị chờ tài nguyên (wait-for graph) biểu diễn tác vụ đang chờ tác vụ hoặc tài nguyên; một chu trình trong đồ thị là dấu hiệu deadlock, và lockdep của kernel theo dõi quan hệ phụ thuộc giữa các lớp khóa để phát hiện chu trình như vậy [C-S15-003]. Nếu Coffman là điều kiện lý thuyết, wait-for graph là cách nhìn thực hành: chu trình chính là circular wait được vẽ ra thành đồ thị. Đồ thị càng nhỏ càng dễ phân tích, nên giới hạn số khóa lồng nhau là một biện pháp phòng ngừa gián tiếp.

Trong kernel, mutex gồm wait-queue các tác vụ chờ và spinlock bảo vệ danh sách đó; deadlock xảy ra khi chuỗi chờ tạo vòng [C-S15-004] (chưa xác minh). Chi tiết cài đặt này giải thích vì sao phát hiện vòng là phát hiện được deadlock: vòng trong đồ thị chờ chính là vòng trong danh sách chờ.

Ba chiến lược ứng xử: prevention phá một điều kiện (ví dụ quy định thứ tự khóa toàn cục), avoidance dùng thông tin toàn cục để không cấp phát vào trạng thái nguy hiểm (Banker), detection cho phép deadlock xảy ra rồi phát hiện (lockdep, EDEADLK) và phục hồi [C-S15-006]. Ba chiến lược đánh đổi khác nhau: prevention đơn giản nhưng hạn chế cách dùng tài nguyên, avoidance chặt chẽ nhưng cần biết trước yêu cầu, detection linh hoạt nhưng phải trả chi phí theo dõi và phục hồi. Chiến lược nào phù hợp phụ thuộc vào việc hệ thống có biết trước yêu cầu tài nguyên hay không.

Banker's algorithm là ví dụ của avoidance dựa trên trạng thái an toàn toàn cục; thiết kế ww-mutex cũng dựa trên thông tin toàn cục (thứ tự wound-wait) để bảo đảm không deadlock [C-S15-011] (chưa xác minh). Cụ thể, hai luồng cùng lấy L1 rồi L2 và L2 rồi L1 có thể deadlock vì mỗi luồng giữ một khóa và chờ khóa còn lại, tạo circular wait; ww-mutex là thiết kế avoidance dùng wound-wait để phá vòng [C-S15-005] (chưa xác minh). Vì wound-wait dựa trên một thứ tự toàn cục giữa các luồng, vòng chờ không thể khép kín.

Priority inheritance xử lý một dạng chờ khác. RT-mutex của Linux triển khai priority inheritance: khi luồng ưu tiên cao chờ khóa do luồng ưu tiên thấp giữ, luồng giữ được nâng ưu tiên tạm thời để tránh priority inversion; tài liệu rt-mutex mô tả API và ngữ nghĩa của subsystem này [C-S15-007] (chưa xác minh). Cơ chế này nhắm vào tình huống việc chờ khóa làm đảo ngược thứ tự ưu tiên dự kiến: người giữ khóa chạy nhanh hơn thì khóa được nhả sớm hơn. Điểm mấu chốt là ưu tiên được nâng tạm thời, không phải vĩnh viễn: khi khóa được nhả, mức ưu tiên cũ được phục hồi.

Ở mức giao thức, thứ tự khóa ngầm (khóa bên trong hàm được gọi khi đang giữ khóa khác) là nguồn deadlock khó thấy; try-lock cho phép thất bại thay vì chờ, nhờ đó có thể nhả khóa và thử lại theo thứ tự khác [C-S15-008] (chưa xác minh). pthread_spin_trylock cũng cho phép thử khóa quay chờ mà không chờ; kết hợp try-lock với nhả khóa đã giữ là chiến thuật tránh deadlock [C-S15-010] (chưa xác minh).

API khóa còn cung cấp tín hiệu chẩn đoán. Mutex error-checking trả EDEADLK khi luồng khóa lại mutex mình đang giữ, còn robust mutex trả EOWNERDEAD khi chủ sở hữu chết mà không mở khóa; thuộc tính này được đặt trên attr trước pthread_mutex_init [C-S15-002] (chưa xác minh). Đây là deadlock được phát hiện ở phạm vi một khóa, thay vì phải dựng đồ thị chờ toàn hệ thống. Tín hiệu này hữu ích trong gỡ lỗi vì nó biến một lần treo im lặng thành một mã lỗi có thể đọc được.

Deadlock không chỉ xảy ra với mutex: khóa file advisory (fcntl) và semaphore đều có thể deadlock nếu các tiến trình hoặc luồng lấy tài nguyên theo thứ tự khác nhau; cần quy ước thứ tự hoặc timeout/try-lock [C-S15-009] (chưa xác minh). Điều này cho thấy điều kiện Coffman áp dụng cho mọi tài nguyên có thể giữ và chờ, không riêng khóa bộ nhớ.

Cần phân biệt ba triệu chứng: deadlock là các tác vụ chặn vĩnh viễn, không ai chạy; livelock là các tác vụ vẫn chạy hoặc retry nhưng không tạo tiến triển; starvation là một tác vụ không được phục vụ vì chính sách ưu tiên không công bằng, không nhất thiết có vòng chờ [C-S15-012] (chưa xác minh). Ba triệu chứng cần ba cách chữa khác nhau: phá vòng, thay đổi chiến lược retry, hoặc chỉnh chính sách ưu tiên. Phân biệt đúng cũng quyết định nên đo cái gì: đồ thị chờ, số lần retry, hay thời gian chờ của từng tác vụ.

Vấn đề còn mở là phát hiện động trong dịch vụ lớn: khó vì chi phí theo dõi đồ thị chờ toàn hệ thống; trong kernel, lockdep làm việc này ở mức lớp khóa, còn ww-mutex chuyển sang avoidance để loại bỏ deadlock thay vì phát hiện [C-S15-013] (chưa xác minh). Hai hướng này đại diện cho hai triết lý: trả giá để phát hiện muộn, hay trả giá để ngăn sớm.

## Ví dụ
Trace thứ nhất: T1 khóa L1, T2 khóa L2, T1 chờ L2, T2 chờ L1. Đồ thị chờ có vòng L1 → T1 → L2 → T2 → L1, nên đây là deadlock [C-S15-005] (chưa xác minh). Cách sửa bằng prevention: quy ước toàn cục L1 luôn được lấy trước L2; cả hai luồng lấy L1 trước, nên vòng không thể hình thành [C-S15-006].

Trace thứ hai với ww-mutex: T1 xin L2 đang do T2 giữ. Thay vì để hai bên chờ nhau, wound-wait dùng thứ tự toàn cục giữa các luồng để quyết định ai nhường, nhờ đó vòng chờ bị phá [C-S15-005] (chưa xác minh).

Trace thứ ba là self-deadlock: T1 khóa M rồi khóa M lần nữa. Với mutex error-checking, lần khóa thứ hai trả EDEADLK thay vì treo vô hạn [C-S15-002] (chưa xác minh); đây là trường hợp deadlock dễ phát hiện nhất vì chỉ liên quan một khóa.

Trace thứ tư minh họa priority inheritance với ba mức ưu tiên: H (cao) chờ mutex do L (thấp) giữ, trong khi M (trung bình) sẵn sàng chạy. Nếu không có cơ chế gì, M có thể chen trước L, khiến L chậm nhả khóa và H phải chờ lâu. Với RT-mutex, L được nâng ưu tiên tạm thời lên mức của H để chạy và nhả khóa, sau đó H mới có thể tiến [C-S15-007] (chưa xác minh). Điều này cho thấy priority inheritance không tăng ưu tiên của H mà tăng ưu tiên của người đang giữ khóa, để khóa sớm được nhả.

## Sai lầm thường gặp
- Khóa nhiều khóa theo thứ tự ngược nhau giữa các luồng: tạo circular wait và deadlock [C-S15-005] (chưa xác minh).
- Bỏ qua thứ tự khóa ngầm trong các hàm được gọi khi đang giữ khóa: nguồn deadlock khó thấy [C-S15-008] (chưa xác minh).
- Chờ mù quáng thay vì dùng try-lock ở nơi có thể nhả khóa và thử lại: tự tạo deadlock không cần thiết [C-S15-008] (chưa xác minh).
- Coi lockdep hoặc EDEADLK là bảo đảm tuyệt đối: chúng phát hiện ở mức lớp khóa hoặc trong phạm vi một khóa [C-S15-013] (chưa xác minh).
- Nhầm livelock hoặc starvation với deadlock: cách chữa khác nhau [C-S15-012] (chưa xác minh).
- Quên priority inheritance cho mutex dùng chung với luồng RT: dễ rơi vào priority inversion [C-S15-007] (chưa xác minh).
- Nghĩ deadlock chỉ xảy ra với mutex: khóa file advisory và semaphore cũng có thể deadlock nếu thứ tự tài nguyên khác nhau [C-S15-009] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Bốn điều kiện Coffman là gì? Vì sao phá một điều kiện là đủ?
2. Nhớ lại: Wait-for graph biểu diễn gì và chu trình trong đó nghĩa là gì?
3. Vận dụng: Vẽ wait-for graph cho trace T1/L1/L2 ở Ví dụ và chỉ ra chu trình.
4. Vận dụng: Vì sao quy ước thứ tự khóa toàn cục là prevention chứ không phải detection?
5. Phân biệt: deadlock, livelock và starvation khác nhau thế nào?
6. Vận dụng: Một luồng ưu tiên cao chờ khóa của luồng ưu tiên thấp: cơ chế nào giảm priority inversion và nó làm gì?
7. Vận dụng: Khi nào nên dùng try-lock thay vì lock?
8. Nhớ ra: Robust mutex trả mã lỗi gì khi chủ sở hữu chết mà chưa mở khóa, và điều đó giúp gì cho việc phục hồi?

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf — deadlock và các lỗi đồng bộ.
- https://docs.kernel.org/locking/lockdep-design.html — lockdep và phát hiện chu trình lớp khóa.
- https://docs.kernel.org/locking/rt-mutex-design.html — RT-mutex và priority inheritance.
- https://docs.kernel.org/locking/ww-mutex-design.html — wound-wait mutex.
- https://docs.kernel.org/locking/mutex-design.html — thiết kế mutex trong nhân.
- https://man7.org/linux/man-pages/man3/pthread_mutex_trylock.3.html — trylock trong POSIX.
