# S13 — Race condition, critical section, atomicity

<!-- drp-meta: profile=report kind=deep_dive -->

Khi nhiều thread cùng sống trong một process, chúng chia sẻ không gian địa chỉ: một biến toàn cục hay một object trên heap là điểm hẹn chung của mọi thread. Chương này giải thích vì sao những lần gặp nhau đó có thể phá hỏng kết quả tính toán, và điều kiện nào một đoạn code truy cập trạng thái chia sẻ phải thỏa.

## Câu hỏi của nhánh

Vì sao một dòng lệnh C như `counter++` có thể không phải một thao tác nguyên tử, và khi đã dùng khóa thì critical section vẫn có thể sai vì những lý do nào?

## Phân tích chi tiết

### `counter++` là ba bước máy có thể bị xen kẽ

Compiler không dịch `counter++` thành một chỉ thị duy nhất mà thành một chuỗi: load giá trị từ memory vào register, add trong register, rồi store trở lại memory. Scheduler có thể chuyển sang thread khác, hoặc CPU khác chạy song song, xen vào giữa bất kỳ bước nào của chuỗi đó [C-S13-007]. Vì mỗi thread và mỗi CPU có register riêng, hai thread có thể cùng load một giá trị cũ trước khi thread nào kịp store: cả hai cùng tính +1 rồi lần lượt store, nên hai lần tăng chỉ có hiệu lực như một lần - hiện tượng lost update - và giá trị cuối nhỏ hơn kỳ vọng [C-S13-008].

Trace cổ điển trong giáo trình Silberschatz làm điều này cụ thể: counter = 5; producer load 5 rồi cộng thành 6; consumer load 5 rồi trừ thành 4; producer store 6; consumer store 4. Giá trị cuối là 4 thay vì 6, tức cập nhật của producer bị ghi đè hoàn toàn [C-S13-011]. Với hai thread mỗi thread tăng một lần, counter đi từ 0 thành 1 thay vì 2; với 4 thread mỗi thread tăng 1.000.000 lần, tổng chạy không bảo vệ không đạt 4.000.000 [C-S13-012]. Số liệu cuối này chưa xác minh: chỉ một nguồn T3, chưa có nguồn độc lập xác nhận.

Vậy `atomic` là khái niệm riêng: atomicity là tính không thể chia cắt của một thao tác - thread khác không quan sát được trạng thái trung gian, thao tác diễn ra như một khối toàn vẹn hoặc không diễn ra [C-S13-004]. Ngay cả khi từng load và từng store riêng lẻ là atomic, `a = a + 1` vẫn là hai thao tác atomic tách biệt nên vẫn mất update; chỉ các phép read-modify-write của phần cứng như `fetch_add`, `xchg`, `cmpxchg` mới gộp toàn bộ chuỗi thành một bước [C-S13-009]. Claim này chưa xác minh vì mới có hai nguồn T3 với confidence thấp.

Còn một tầng nữa: đúng đắn không chỉ cần atomicity mà còn cần ordering. Compiler và CPU được phép reorder memory operations, nên memory model hiện đại diễn đạt ràng buộc bằng quan hệ happens-before tạo bởi release/acquire, fence hay lock, và trên thực tế cần memory barrier tương ứng của từng kiến trúc [C-S13-010]. Vậy điều kiện chính xác nào một critical section phải thỏa?

### Ba điều kiện của critical section: mutual exclusion mới là safety

**Critical section** là đoạn code truy cập tài nguyên chia sẻ mà tại mỗi thời điểm chỉ một tiến trình hoặc thread được thực thi; thuật ngữ gắn với bài toán mutual exclusion do Dijkstra đặt ra, và lời giải đúng phải bảo đảm loại trừ tương hỗ giữa các critical section [C-S13-001]. Nhưng loại trừ tương hỗ chỉ là điều kiện an toàn (safety). Một lời giải đầy đủ còn phải thỏa progress - không ai ngoài critical section được chặn thread khác vào - và bounded waiting, tức không starvation; hai điều kiện sau là liveness [C-S13-005]. Đây là lý do không thể kiểm một lời giải chỉ bằng việc hai thread không bao giờ cùng vào vùng tới hạn.

Song song với khái niệm critical section, ngôn ngữ C/C++ định nghĩa data race: hai thread truy cập cùng một memory location, ít nhất một truy cập là ghi, và hai truy cập không được sắp thứ tự bởi quan hệ happens-before [C-S13-002]. Định nghĩa cố tình dùng happens-before thay vì chạy đồng thời theo thời gian thực để còn đúng với các atomic có ordering yếu [C-S13-002]. Quan hệ này là bao đóng bắc cầu của sequenced-before trong một thread và synchronizes-with giữa các thread - ví dụ release-store/acquire-load trên cùng biến, lock/unlock cùng mutex, thread kết thúc/join; hai thao tác trên hai core có thể đồng thời về thời gian mà vẫn có thứ tự trong quan hệ này, và ngược lại [C-S13-006].

Hậu quả của data race không dừng ở kết quả sai: trong C/C++, data race là undefined behavior. Compiler được phép giả định chương trình không có race và tối ưu theo giả định đó - giữ biến trong register, reorder, gộp các phép tăng của vòng lặp - nên chương trình trông đúng hôm nay có thể sai khi optimizer đổi [C-S13-003]. Claim này chưa xác minh vì các nguồn hiện có đều là T3; nó được trình bày như kết luận có nguồn nhưng chưa được tài liệu T1/T2 xác nhận.

Lịch sử giải thích vì sao chúng đi cùng nhau: Dijkstra đặt nền móng trong EWD123 "Cooperating Sequential Processes" (viết 1965, công bố 1968) với critical section, mutual exclusion, thuật toán Dekker và semaphore P/V [C-S13-024]. Mãi đến C11/C++11 (2011), memory model đa luồng mới được chuẩn hóa cho ngôn ngữ, định nghĩa happens-before, data race và atomics; N2480 (2007) giải thích mô hình đề xuất dựa trên thực tiễn pthread và mô hình Java [C-S13-026].

### Khóa đúng phạm vi mới đủ: từ cú pháp đến bất biến

Có khóa chưa chắc đã đúng. Lỗi phổ biến là phạm vi khóa không khớp với bất biến: nếu lock chỉ bảo vệ dữ liệu chứ không bảo vệ toàn bộ chuỗi phụ thuộc - ví dụ check dưới read lock, drop lock, rồi insert dưới write lock - thì race vẫn tồn tại. Nguyên tắc là "Lock data, not code", và giữ critical section ngắn để giảm chờ đợi [C-S13-019].

Một cách sửa sai khác là dùng `volatile`: volatile chỉ buộc load/store thật sự xảy ra, không làm `counter++` trở nên nguyên tử; ngay cả khi compiler gán cho volatile semantics acquire/release (như `MSVC /volatile:ms`), phép read-modify-write vẫn cần `Interlocked` hoặc lock [C-S13-018]. Tương tự, atomic operation rẻ và đủ cho một biến đếm duy nhất nhưng không thay thế lock khi cần bảo vệ nhiều giá trị liên quan - hai atomic operation không phải một atomic operation [C-S13-016]; claim này chưa xác minh vì chỉ có nguồn T3 với confidence 0,6.

Lock ordering ABBA: hai luồng giữ hai lock theo thứ tự ngược nhau sẽ quay vòng mãi chờ nhau; cách phòng chuẩn là gán thứ hạng và luôn acquire theo cùng thứ tự, đúng như witness của FreeBSD kiểm tra [C-S13-020]. Và `pthread_cond_wait` đặt trong `if` thay vì `while`: wakeup không chứng minh predicate đúng - spurious wakeup, hoặc thread khác đã lấy mất item giữa signal và lúc reacquire mutex - nên predicate phải được kiểm lại sau mỗi lần thức dậy [C-S13-021]; claim này chưa xác minh vì mới có một nguồn T3.

Chọn loại khóa cũng là đánh đổi: spinlock tránh được hai context switch nên tốt khi thời gian chờ ngắn hơn hai lần switch, nhưng quay vòng lãng phí CPU khi chờ dài; mutex cho thread ngủ để CPU làm việc khác nhưng trả chi phí chuyển ngữ cảnh [C-S13-014]. Khóa mịn hơn tăng song song nhưng tăng số lần acquire và làm lý luận về thứ tự khóa khó hơn, nên tài liệu kernel khuyên giữ đơn giản [C-S13-015].

### Cùng cơ chế, khác tầng trừu tượng: Linux, FreeBSD, Windows

Linux phân loại lock thành ba nhóm: sleeping locks (mutex, rt_mutex, semaphore, rw_semaphore...), CPU-local locks (`local_lock`) và spinning locks (`raw_spinlock_t`, bit spinlock); trên PREEMPT_RT, `spinlock_t` và `rwlock_t` được ánh xạ sang rt_mutex ngủ được nên semantics thay đổi theo cấu hình [C-S13-027]. Trong PREEMPT_RT, dựa vào ngữ cảnh non-preemptible để bảo vệ per-CPU data là sai: đồng bộ mọi đoạn bh-disabled bằng ngữ cảnh ngầm tạo ra một implicit per-CPU big kernel lock, nên cần `local_lock_t` với `local_lock_nested_bh()` [C-S13-028].

FreeBSD dùng mutex (`MTX_DEF` ngủ được, `MTX_SPIN` quay vòng), sx lock và lockmgr, với Giant là mutex lớn bảo vệ gần như mọi thứ; witness theo dõi thứ tự lock để phát hiện chu trình. Windows cung cấp Interlocked functions cho read-modify-write nguyên tử kèm memory barrier, cùng critical section và SRW lock có barrier ngầm định [C-S13-029]. Điểm chung của cả ba hệ: đều cần chỉ thị nguyên tử phần cứng (test-and-set/cmpxchg/interlocked) và memory barrier; khác biệt chủ yếu ở tầng trừu tượng và công cụ kiểm chứng - lockdep và PREEMPT_RT ở Linux, witness ở FreeBSD, interlocked API cùng critical section/SRW ở Windows [C-S13-030].

Quá trình này không tuyến tính: kernel khởi đầu hỗ trợ SMP với Big Kernel Lock toàn cục, acquire đệ quy được và tự nhả khi thread sleep, rồi dần thay bằng lock mịn hơn (block I/O sang `io_request_lock` ở 2.2, per-queue lock ở 2.6) nhưng tới 2.6.6 vẫn còn hơn 500 lời gọi `lock_kernel()` [C-S13-025]; claim này chưa xác minh vì chỉ có một nguồn T3, và có as-of 2004-05 nên số liệu đã cũ.

Khi đã có atomic, việc chọn memory order là đánh đổi giữa khả năng lý luận và chi phí: `seq_cst` dễ lý luận nhất nhưng đắt nhất, acquire/release vừa phải, relaxed rẻ nhất nhưng không tạo ordering và dễ sinh bug chỉ lộ trên một kiến trúc [C-S13-017].

### Công cụ phát hiện race nhìn thấy gì và không thấy gì

ThreadSanitizer phát hiện data race dựa trên quan hệ đồng bộ chứ không chỉ interleaving đã quan sát, nên báo được race không manifest ở lần chạy đó, đổi lại overhead 5-15 lần; trong kernel, KCSAN theo dõi truy cập đồng thời còn KTSAN dựng tường minh quan hệ happens-before [C-S13-013]; claim này chưa xác minh vì mới có hai nguồn T3.

Vì sao cần công cụ? Concurrency bug khó bắt bằng test thường vì chúng đúng gần như luôn luôn và chỉ sai hiếm khi dưới tải; race detector runtime cũng chỉ thấy race thực sự xảy ra khi chạy, nên cần kết hợp sanitizer (TSan/KCSAN) với fuzzing có coverage [C-S13-023]; claim này chưa xác minh vì mới có hai nguồn T3.

Một cạm bẫy riêng của kernel: đừng tắt báo cáo KCSAN bằng cách thêm `READ_ONCE`/`WRITE_ONCE` hay `data_race()` một cách máy móc - report thường là triệu chứng của bug logic và đôi khi phải sửa bằng lock thật [C-S13-022]; claim này chưa xác minh vì chỉ có một nguồn T3.

Việc phát hiện data race động vẫn là bài toán mở có đánh đổi: KCSAN chỉ thấy race giữa các truy cập thực sự chạy gần nhau trên các CPU khác nhau và vì không hiểu memory-ordering nên giả định barrier đã đúng; KTSAN dựa trên happens-before bắt được cả thiếu barrier nhưng tốn shadow memory (4 trang cho mỗi trang kernel memory) và dễ false positive nếu thiếu mô hình đồng bộ; LKMM chính xác nhưng chỉ áp dụng được cho vài chục dòng code, thiếu sáu bậc độ lớn so với kernel [C-S13-031]; claim này chưa xác minh vì chỉ có một nguồn T3.

Hình thức hóa memory model và execution model vẫn là hướng nghiên cứu tích cực: mô hình C++11 phức tạp với relaxed atomics, còn các bảo đảm forward progress trong môi trường dị hợp vẫn đang được hình thức hóa tiếp [C-S13-032].

## Cơ chế chi tiết

Count++ gồm những bước máy nào? Compiler sinh load, add, store, và cả scheduler lẫn CPU khác đều có thể xen vào giữa các bước [C-S13-007]; vì register là riêng của từng thread, hai thread cùng đọc một giá trị cũ sẽ cùng ghi đè lên nhau, tạo lost update [C-S13-008].

Ba điều kiện của critical section là gì? Bài toán mutual exclusion của Dijkstra yêu cầu mỗi thời điểm chỉ một thread trong critical section [C-S13-001], nhưng lời giải đầy đủ còn cần progress và bounded waiting - hai điều kiện liveness [C-S13-005]; mutual exclusion là safety, chưa đủ để mọi thread có cơ hội tiến bộ.

Vì sao chỉ khóa đôi khi vẫn chưa đủ? Vì khóa chỉ đúng khi phạm vi của nó khớp với bất biến mà nó bảo vệ [C-S13-019], và bản thân khóa không làm read-modify-write nguyên tử nếu code vẫn thao tác ngoài vùng tới hạn [C-S13-018]; thêm nữa, hai atomic riêng lẻ không thay thế được một khóa cho nhiều giá trị liên quan [C-S13-016] (chưa xác minh).

## Bảng so sánh hoặc ma trận

Bảng: So sánh các cách bảo vệ trạng thái chia sẻ theo mức nguyên tử của cập nhật, khả năng bảo vệ bất biến nhiều biến và chi phí chính.

| Cách bảo vệ | Cập nhật đọc-sửa-ghi | Bất biến nhiều biến | Chi phí / rủi ro chính |
|---|---|---|---|
| Load/store thường | Không nguyên tử: ba bước xen kẽ được [C-S13-007] | Không bảo vệ được [C-S13-008] | Rẻ nhất nhưng sai âm thầm |
| `volatile` | Không nguyên tử: chỉ buộc truy cập thật [C-S13-018] | Không bảo vệ được [C-S13-018] | Tạo cảm giác an toàn giả |
| Atomic RMW | Nguyên tử cho một biến [C-S13-009] (chưa xác minh) | Không: hai atomic không phải một [C-S13-016] (chưa xác minh) | Phải chọn memory order [C-S13-017] |
| Mutex | Nguyên tử trong vùng tới hạn | Có nếu phạm vi khóa khớp bất biến [C-S13-019] | Ngủ khi chờ dài [C-S13-014]; nguy cơ ABBA [C-S13-020] |
| Spinlock | Nguyên tử trong vùng tới hạn | Có nếu phạm vi khóa khớp bất biến [C-S13-019] | Quay vòng lãng phí CPU khi chờ dài [C-S13-014] |

Tiêu chí quyết định là loại bất biến cần bảo vệ: một biến đếm độc lập có thể dùng atomic, còn bất biến liên quan nhiều giá trị vẫn cần khóa, và lựa chọn mutex hay spinlock phụ thuộc thời gian chờ điển hình [C-S13-014] [C-S13-019].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất của chủ đề này là ảo giác đã khóa là an toàn. Trên thực tế, khóa sai phạm vi vẫn để lại race [C-S13-019], `volatile` không thay khóa [C-S13-018], và hai khóa lấy ngược thứ tự có thể treo hệ [C-S13-020]. Một race hiếm khi manifest lại càng nguy hơn vì test thường xanh [C-S13-023], trong khi hậu quả có thể là undefined behavior chứ không chỉ một con số lệch [C-S13-003]. Về công cụ, mỗi detector chỉ thấy một phần sự thật [C-S13-031], và overhead của sanitizer [C-S13-013] khiến không thể bật mọi thứ trên production. Các nhận định về detector, test và UB ở đây đều chưa xác minh ở mức nguồn T3.

## Điều chỉnh nhận thức

Sau chương này, ba niềm tin cần sửa: race không chỉ là kết quả thỉnh thoảng sai mà data race bị coi là undefined behavior [C-S13-026]; mutual exclusion không phải toàn bộ lời giải mà chỉ là safety, còn phải kiểm progress và bounded waiting [C-S13-005]; và atomicity không thay được ordering [C-S13-010]. Câu hỏi còn mở là làm sao hình thức hóa và kiểm chứng những bảo đảm này cho cả kernel - nơi memory model và execution model vẫn đang được tiếp tục hình thức hóa [C-S13-032].
