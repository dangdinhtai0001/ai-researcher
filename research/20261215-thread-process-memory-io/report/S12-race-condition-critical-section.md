# S12 — Race condition và nhu cầu mutual exclusion

## Mục tiêu học
- Xác định được **critical section** và điều kiện hình thành **race condition** trong một đoạn mã cụ thể.
- Phân biệt được data race với race condition khi đọc một báo cáo lỗi.
- Lựa chọn được giữa khóa thô, khóa mịn và try-lock cho một cấu trúc dữ liệu chia sẻ.
- Giải thích được vì sao nguyên tử hóa chưa đủ nếu thiếu ngữ nghĩa thứ tự bộ nhớ.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: so sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí; chương này dựa trên giả định nhiều luồng thực sự chạy xen kẽ.

## Trực giác
Hãy hình dung hai người cùng rút tiền từ một tài khoản. Mỗi người đọc số dư, thấy đủ tiền, rồi mới trừ. Nếu cả hai cùng đọc trước khi ai kịp ghi lại, cả hai đều có thể rút thành công và tài khoản âm. Đoạn đọc số dư rồi trừ tiền là critical section; thứ tự chen nhau giữa hai người là race condition. Cách chữa không phải là viết nhanh hơn hay cẩn thận hơn, mà là buộc chuỗi đọc–kiểm tra–ghi thành một khối không bị xen kẽ, để người thứ hai phải chờ người thứ nhất hoàn tất.

## Cơ chế chi tiết

**Race condition** là tình huống nhiều luồng truy cập cùng dữ liệu chia sẻ, ít nhất một truy cập là ghi, mà không có đồng bộ hóa, nên kết quả phụ thuộc thứ tự xen kẽ; **critical section** là đoạn mã truy cập tài nguyên chia sẻ đó và cần loại trừ tương hỗ (mutual exclusion) [C-S12-001]. Có thể đọc ba điều kiện từ định nghĩa này: tài nguyên phải được chia sẻ, phải có ít nhất một thao tác ghi, và phải thiếu đồng bộ hóa. Bỏ bất kỳ điều nào thì kết quả không còn phụ thuộc thứ tự xen kẽ. Định nghĩa cũng cho biết vì sao chỉ đọc dữ liệu chung thì không đủ gây race: cần ít nhất một bên ghi thì thứ tự mới tạo ra các kết quả khác nhau.

Ở mức kernel, luồng chia sẻ cùng không gian địa chỉ (CLONE_VM) nên biến toàn cục và heap dùng chung giữa các luồng, còn tiến trình tách biệt mặc định không chia sẻ bộ nhớ như vậy [C-S12-002] (chưa xác minh: chưa đủ nguồn đối chiếu độc lập). Điều này giải thích vì sao race condition hay gặp ở biến toàn cục và heap: đó chính là những vùng mà nhiều luồng cùng nhìn thấy và cùng sửa được. Ngược lại, vì tiến trình tách biệt không chia sẻ mặc định, cùng một đoạn mã có thể an toàn giữa các tiến trình nhưng lại nguy hiểm giữa các luồng.

Một chuỗi read-modify-write không nguyên tử có thể bị xen kẽ giữa bước đọc và bước ghi, làm mất cập nhật của luồng kia; thao tác atomic compare-and-exchange và mutex khôi phục tính nguyên tử cho chuỗi đó [C-S12-004]. Điểm mấu chốt là tính nguyên tử: khóa không làm phép cộng nhanh hơn, nó chỉ bảo đảm không ai chen vào giữa bước đọc và bước ghi. Điều này cũng lý giải vì sao phép tăng trông đơn giản lại là nơi race hay xuất hiện: nó là một chuỗi nhiều bước bị che dưới cú pháp một dòng.

Ngoài tính nguyên tử, thứ tự bộ nhớ cũng quan trọng: compiler và CPU có thể đổi thứ tự truy cập, nên cần barrier hoặc kiểu khóa có ngữ nghĩa ordering phù hợp [C-S12-005] (chưa xác minh). Vì thế một chương trình khóa đúng vẫn có thể quan sát dữ liệu sai nếu thiếu ràng buộc thứ tự: khóa bảo vệ tính nguyên tử của từng thao tác, còn ordering bảo vệ thứ tự nhìn thấy giữa các thao tác. Khi đọc mã đồng bộ, vì vậy cần kiểm tra cả hai câu hỏi: thao tác có nguyên tử không, và thứ tự nhìn thấy giữa các thao tác có được bảo đảm không.

Check-then-act là kiểm tra điều kiện ở ngoài khóa rồi mới hành động, nên luồng khác có thể chen vào giữa hai bước; phải giữ khóa xuyên suốt cả kiểm tra lẫn cập nhật [C-S12-009]. Đây là biến thể nguy hiểm vì mã trông có vẻ đúng: điều kiện đã được kiểm tra, nhưng phép kiểm tra và thao tác không nằm trong cùng một khóa. Quy tắc giữ khóa xuyên suốt vì thế quan trọng hơn việc kiểm tra cẩn thận: kiểm tra càng kỹ mà không cùng khóa thì khe hở giữa hai bước càng lớn.

Khóa thô bảo vệ cả cấu trúc bằng một khóa nên dễ đúng nhưng tuần tự hóa mọi truy cập; khóa mịn cho phép song song nhiều hơn nhưng tăng chi phí và tăng nguy cơ deadlock do nhiều khóa [C-S12-007] (chưa xác minh). pthread_mutex_trylock trả EBUSY thay vì chặn, còn spinlock phù hợp cho critical section rất ngắn vì luồng quay chờ thay vì ngủ [C-S12-008] (chưa xác minh). Lựa chọn khóa vì thế là bài toán cân bằng: khóa thô dễ chứng minh đúng nhưng giảm song song, khóa mịn tăng song song nhưng kéo theo chi phí và rủi ro thứ tự khóa. Try-lock là lối thoát khi không thể chờ, còn spinlock chỉ hợp lý khi thời gian chờ ngắn hơn chi phí ngủ.

Khi critical section nằm trong bộ nhớ chia sẻ giữa các tiến trình, mutex phải được tạo với thuộc tính pshared; dùng mutex thường cho vùng nhớ chia sẻ là hành vi không xác định [C-S12-010] (chưa xác minh). Đây là lỗi cấu hình chứ không phải lỗi logic: mã nhìn đúng, nhưng thuộc tính của mutex không khớp với phạm vi bộ nhớ mà nó bảo vệ.

Bản thân **Mutex** có các loại normal, error-checking, recursive và adaptive, khác nhau ở hành vi khi một luồng khóa lại mutex đã bị chính nó giữ [C-S12-003] (chưa xác minh). Loại mutex quyết định điều gì xảy ra khi một luồng vi phạm quy tắc khóa, ví dụ khóa lại thứ mình đang giữ; chọn loại nào là một phần của thiết kế khóa chứ không chỉ là chi tiết cài đặt.

Cần phân biệt data race với race condition. Data race là truy cập đồng thời không đồng bộ vào cùng vị trí bộ nhớ với ít nhất một ghi (nguồn gốc undefined behavior trong mô hình bộ nhớ C/C++), còn race condition là khái niệm rộng hơn: kết quả sai phụ thuộc thứ tự, có thể xảy ra cả khi mọi truy cập đã đồng bộ [C-S12-012] (chưa xác minh: có nguồn T3). Nói cách khác, sửa hết data race chưa chắc đã sửa hết race condition, vì data race là vi phạm mô hình bộ nhớ còn race condition là lỗi logic.

Điều này cũng định hình cách dùng công cụ. ThreadSanitizer phát hiện data race bằng instrumentation lúc biên dịch dựa trên quan hệ happens-before, còn Helgrind của Valgrind phát hiện data race và thứ tự khóa không nhất quán khi chạy; cả hai đều chỉ thấy race xảy ra trên đường thực thi được quan sát, nên race hiếm vẫn có thể lọt [C-S12-013] (chưa xác minh: chỉ có nguồn T3). Kiểm thử race vì thế mang tính xác suất: cần nhiều đường thực thi hoặc công cụ có mô hình happens-before thay vì tin vào một lần chạy sạch.

Lịch sử của khái niệm giải thích vì sao API hiện đại trông như ngày nay. Dijkstra công bố thuật toán mutual exclusion năm 1965 cho bài toán điều khiển đồng thời; về sau POSIX chuẩn hóa pthread mutex/condvar, và Linux hiện thực khóa user-space trên **futex** (hỗ trợ từ Linux 2.5.7, nhóm Franke 2002) [C-S12-011] (chưa xác minh). Từ một thuật toán giấy bút đến một primitive kernel, bài toán vẫn giữ nguyên: ai được vào critical section, và ai phải chờ.

## Ví dụ
Xét biến đếm chung counter = 0 và hai luồng cùng thực hiện counter++. Mỗi lần counter++ gồm ba bước load, add, store. Một trace xen kẽ: T1 load được 0; T2 load được 0; T1 add thành 1 rồi store counter = 1; T2 add thành 1 rồi store counter = 1. Kết quả cuối là 1 trong khi hai lần tăng phải cho 2: cập nhật của một luồng đã bị mất [C-S12-006] (chưa xác minh). Nếu bọc counter++ trong mutex (hoặc dùng atomic), chuỗi đọc–sửa–ghi trở thành nguyên tử, hai lần tăng được giữ đủ và kết quả là 2 [C-S12-004].

Một trace khác cũng mất cập nhật: T1 load 0; T1 add 1; T2 load 0; T1 store 1; T2 add 1; T2 store 1. Ở đây T2 đọc trước khi T1 ghi, nên dù thứ tự các bước khác đi, kết quả vẫn là 1. Điều này cho thấy có nhiều đường xen kẽ dẫn tới cùng một lỗi, và chỉ cần một đường là đủ.

Một ví dụ khác cho check-then-act: giả mã `if (buffer.count < N) { buffer[count] = item; count++; }` chạy mà không giữ khóa. Hai luồng cùng thấy `count < N`, cùng quyết định chèn, rồi cùng tăng count: buffer có thể bị ghi đè hoặc vượt sức chứa. Giữ khóa xuyên suốt cả phép kiểm tra lẫn cập nhật loại bỏ khe hở giữa hai bước [C-S12-009].

## Sai lầm thường gặp
- Kiểm tra điều kiện ngoài khóa rồi hành động: luồng khác chen vào giữa hai bước; phải giữ khóa xuyên suốt cả kiểm tra lẫn cập nhật [C-S12-009].
- Dùng mutex thường cho vùng nhớ chia sẻ giữa các tiến trình thay vì mutex có thuộc tính pshared: đây là hành vi không xác định [C-S12-010] (chưa xác minh).
- Đồng nhất data race với race condition: race condition có thể tồn tại dù mọi truy cập đã được đồng bộ [C-S12-012] (chưa xác minh).
- Kết luận "hết race" vì ThreadSanitizer hoặc Helgrind không báo: cả hai chỉ thấy race trên đường thực thi được quan sát [C-S12-013] (chưa xác minh).
- Chia khóa quá mịn mà không đặt thứ tự: tăng nguy cơ deadlock do nhiều khóa [C-S12-007] (chưa xác minh).
- Nghĩ rằng khóa là đủ mà bỏ qua ordering: compiler và CPU có thể đổi thứ tự truy cập, nên cần barrier hoặc kiểu khóa có ngữ nghĩa ordering phù hợp [C-S12-005] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Nêu ba điều kiện của race condition theo định nghĩa và giải thích vì sao thiếu một điều kiện là đủ để kết quả không còn phụ thuộc thứ tự.
2. Nhớ lại: Critical section là gì và nó cần tính chất nào?
3. Vận dụng: Với trace counter++ ở phần Ví dụ, hãy viết một thứ tự xen kẽ khác cũng cho kết quả 1 và chỉ ra cập nhật nào bị mất.
4. Vận dụng: Một đoạn mã kiểm tra `if (fd == -1) fd = open(...)` chạy mà không có khóa. Đây là dạng lỗi gì và sửa bằng cách nào?
5. Phân biệt: Data race và race condition khác nhau ở đâu, và vì sao một công cụ phát hiện data race có thể bỏ sót race condition?
6. Vận dụng: Bạn có hai tiến trình cùng ghi vào một vùng mmap chung. Mutex cần thuộc tính gì, và điều gì xảy ra nếu thiếu?

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf — giới thiệu race condition và critical section.
- https://docs.kernel.org/locking/mutex-design.html — thiết kế mutex trong kernel Linux.
- https://man7.org/linux/man-pages/man3/pthread_mutex_lock.3.html — API khóa POSIX và các loại mutex.
- https://man7.org/linux/man-pages/man2/futex.2.html — nền tảng futex của khóa user-space.
- https://docs.kernel.org/core-api/wrappers/memory-barriers.html — memory barrier và ordering.
