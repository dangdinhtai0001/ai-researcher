---
run_id: 20261216-concurrency-research
version: 1
generated_at: 2026-12-16T16:20:00Z
---

<!-- Outline S1 cho output_profile=report. Mỗi section là một đơn vị học thuộc một mảng in_scope.
     Structural sources: OSTEP, MIT 6.031, Go memory model, libuv design, Linux kernel locking, Oracle Java concurrency. -->

## S01 — Đồng thời là gì: khi thứ tự thực thi trở thành biến số
- objective: Giải thích được vì sao tính đúng đắn của chương trình đồng thời phụ thuộc vào thứ tự thực thi.
- prerequisites: []
- maps_to: "race condition"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: concept
- central_question: Vì sao hai chương trình cùng mã nguồn lại có thể cho kết quả khác nhau khi chạy đồng thời?
- thesis: Vì các thao tác của nhiều luồng có thể xen kẽ theo vô số cách, nên kết quả trở thành một hàm của lịch trình chứ không chỉ của mã nguồn.
- argument_steps: Thứ tự xen kẽ nào là có thể khi hai luồng cùng đọc và ghi một biến? -> Xen kẽ nào làm mất cập nhật? -> Vì sao lịch trình là biến số không kiểm soát được?

## S02 — Race condition: định nghĩa, critical section và điều kiện cần
- objective: Phân tích được một race condition theo định nghĩa phụ thuộc thời điểm và khoanh được critical section.
- prerequisites: [S01]
- maps_to: "race condition"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: mechanism
- central_question: Một race condition cần những điều kiện nào để xuất hiện?
- thesis: Race condition cần ít nhất hai tác nhân truy cập xen kẽ dữ liệu chia sẻ mà không có loại trừ tương hỗ, và ít nhất một tác nhân ghi.
- argument_steps: Khi nào hai thao tác được gọi là xen kẽ nguy hiểm? -> Critical section cần bảo vệ là gì? -> Điều kiện nào là cần và điều kiện nào là đủ?

## S03 — Data race khác race condition ở đâu
- objective: So sánh được data race (định nghĩa theo memory model) và race condition (định nghĩa theo tính đúng đắn).
- prerequisites: [S02]
- maps_to: "race condition"
- structural_sources: [https://go.dev/ref/mem, https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/]
- kind: diagnosis
- central_question: Vì sao một chương trình không có data race vẫn có thể sai vì race condition, và ngược lại?
- thesis: Data race là khái niệm vi mô về truy cập bộ nhớ không đồng bộ, còn race condition là khái niệm vĩ mô về phụ thuộc thời điểm của tính đúng đắn.
- argument_steps: Data race được định nghĩa chính xác bằng happens-before như thế nào? -> Vì sao khóa loại bỏ data race nhưng không loại bỏ mọi race condition? -> Ngược lại, data race nào không gây sai kết quả?

## S04 — Atomicity: từ chỉ thị phần cứng đến giao dịch logic
- objective: Mô tả được atomicity ở ba mức: chỉ thị CPU, thao tác thư viện và giao dịch logic.
- prerequisites: [S02]
- maps_to: "atomic vs mutex"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: mechanism
- central_question: "Atomic" ở mức nào thì đảm bảo điều gì?
- thesis: Atomicity không phải một thuộc tính duy nhất: nó phụ thuộc phạm vi mà ta định nghĩa, từ một lệnh máy đến cả một giao dịch nhiều bước.
- argument_steps: Một lệnh máy atomic đảm bảo điều gì với các luồng khác? -> Vì sao i++ không atomic dù đọc và ghi từng phần là atomic? -> Khi nào cần atomicity ở mức giao dịch logic?

## S05 — Mutex: loại trừ tương hỗ và vòng đời khóa
- objective: Giải thích được mutex bảo vệ bất biến như thế nào và các trạng thái của nó.
- prerequisites: [S04]
- maps_to: "atomic vs mutex"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://web.mit.edu/6.031/www/sp21/classes/22-locks/]
- kind: mechanism
- central_question: Mutex thực sự bảo vệ điều gì: biến, đoạn mã hay bất biến?
- thesis: Mutex bảo vệ bất biến của dữ liệu bằng cách loại trừ tương hỗ các đoạn mã cùng thao tác trên dữ liệu đó, nên phạm vi khóa phải bao trọn giao dịch logic.
- argument_steps: Acquire và release tạo ra quan hệ gì giữa các luồng? -> Vì sao khóa quá hẹp vẫn làm hỏng bất biến? -> Khóa quá rộng mất gì về hiệu năng?

## S06 — Atomic vs mutex: chi phí, bảo đảm và lựa chọn
- objective: So sánh được atomic operation và mutex theo ba tiêu chí bảo đảm, chi phí và khả năng mở rộng.
- prerequisites: [S04, S05]
- maps_to: "atomic vs mutex"
- structural_sources: [https://docs.kernel.org/locking/index.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: tradeoff
- central_question: Khi nào atomic thắng mutex và khi nào mutex là lựa chọn đúng?
- thesis: Atomic thắng khi thao tác là một biến và không cần chờ; mutex thắng khi cần bảo vệ nhiều biến hoặc cho phép ngủ khi tranh chấp.
- argument_steps: Atomic đảm bảo được gì mà mutex không cần? -> Chi phí ẩn của spin khi tranh chấp là gì? -> Tiêu chí nào quyết định lựa chọn trong thực tế?

## S07 — Memory model: sequential consistency và happens-before
- objective: Giải thích được mô hình bộ nhớ bằng hai quan hệ sequenced-before và happens-before.
- prerequisites: [S05]
- maps_to: "memory model và reordering"
- structural_sources: [https://go.dev/ref/mem, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: concept
- central_question: Vì sao cần một mô hình bộ nhớ thay vì chỉ nói "đọc thấy giá trị mới nhất"?
- thesis: Mô hình bộ nhớ là hợp đồng giữa chương trình và trình biên dịch/CPU, trong đó happens-before xác định chính xác lần đọc nào được đảm bảo thấy lần ghi nào.
- argument_steps: Sequential consistency nói gì và vì sao nó quá đắt? -> Happens-before được định nghĩa từ những quan hệ nào? -> DRF-SC bảo đảm gì cho chương trình không có data race?

## S08 — Reordering: trình biên dịch và CPU được phép đổi thứ tự gì
- objective: Mô tả được các nguồn reordering và vì sao chúng phá vỡ trực giác tuần tự.
- prerequisites: [S07]
- maps_to: "memory model và reordering"
- structural_sources: [https://go.dev/ref/mem, https://docs.kernel.org/locking/index.html]
- kind: mechanism
- central_question: Những phép đổi thứ tự nào là hợp lệ và chúng phá trực giác ở đâu?
- thesis: Compiler, CPU và bộ nhớ đệm đều có thể đổi thứ tự quan sát được, nên chỉ các cạnh happens-before tường minh mới chặn được chúng.
- argument_steps: Compiler được phép dịch chuyển những truy cập nào? -> CPU có thể thấy lần ghi của mình trước lần ghi khác theo thứ tự nào? -> Ví dụ nào cho thấy lần đọc thấy giá trị "không thể có"?

## S09 — Memory ordering trong thực hành: relaxed, acquire, release, seq_cst
- objective: Áp dụng được bốn mức memory order cho một ví dụ cờ hiệu và một ví dụ hàng đợi.
- prerequisites: [S08]
- maps_to: "memory model và reordering"
- structural_sources: [https://go.dev/ref/mem, https://docs.kernel.org/locking/index.html]
- kind: api
- central_question: Bốn mức memory order mua được những bảo đảm nào với giá nào?
- thesis: Acquire/release đủ cho mẫu publish-consume phổ biến, seq_cst là mức dễ lập luận nhất nhưng đắt nhất, còn relaxed chỉ đảm bảo tính nguyên tử của chính thao tác.
- argument_steps: Release và acquire ghép lại tạo ra cạnh happens-before nào? -> Relaxed mất gì so với seq_cst? -> Mẫu double-checked locking đúng cần order nào?

## S10 — Visibility và cache coherence: vì sao dữ liệu "cũ" vẫn đọc được
- objective: Giải thích được quan hệ giữa cache coherence, visibility và memory model.
- prerequisites: [S07, S08]
- maps_to: "memory model và reordering"
- structural_sources: [https://go.dev/ref/mem, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: mechanism
- central_question: Nếu cache phần cứng vẫn nhất quán thì vì sao chương trình vẫn thấy dữ liệu cũ?
- thesis: Coherence chỉ bảo đảm mọi bộ xử lý thấy cùng một thứ tự cho một địa chỉ, còn visibility giữa các địa chỉ khác nhau phụ thuộc vào memory model và hàng rào.
- argument_steps: Coherence bảo đảm gì cho một địa chỉ? -> Vì sao thứ tự giữa hai địa chỉ lại khác? -> Hàng rào phần cứng hiện thực hóa happens-before ra sao?

## S11 — Deadlock: định nghĩa bằng chu trình chờ
- objective: Xác định được deadlock qua đồ thị cấp phát tài nguyên và chu trình chờ.
- prerequisites: [S05]
- maps_to: "deadlock (4 điều kiện Coffman)"
- structural_sources: [https://web.mit.edu/6.031/www/sp21/classes/22-locks/, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: concept
- central_question: Làm sao phân biệt deadlock với chậm hoặc livelock?
- thesis: Deadlock là trạng thái mà tập tác nhân bị chặn vĩnh viễn tạo thành chu trình chờ, khác với chậm (còn tiến triển) và livelock (tiến triển nhưng vô ích).
- argument_steps: Chu trình chờ được vẽ từ đồ thị cấp phát tài nguyên như thế nào? -> Vì sao chờ đợi vô hạn không đủ để gọi là deadlock? -> Deadlock trong message passing khác deadlock khóa ở đâu?

## S12 — Bốn điều kiện Coffman
- objective: Trình bày được bốn điều kiện Coffman và vai trò đồng thời của chúng.
- prerequisites: [S11]
- maps_to: "deadlock (4 điều kiện Coffman)"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://web.mit.edu/6.031/www/sp21/classes/22-locks/]
- kind: mechanism
- central_question: Vì sao chỉ khi cả bốn điều kiện cùng đúng thì deadlock mới có thể xảy ra?
- thesis: Mutual exclusion, hold-and-wait, no preemption và circular wait là bốn trụ; phá một trụ đủ để ngăn deadlock nhưng mỗi cách phá có chi phí riêng.
- argument_steps: Từng điều kiện được thỏa trong một ví dụ hai khóa như thế nào? -> Điều kiện nào dễ phá nhất trong thực tế? -> Vì sao phá được một điều kiện là đủ?

## S13 — Phá deadlock: prevention, avoidance, detection, recovery
- objective: So sánh được bốn hướng xử lý deadlock theo chi phí và độ phù hợp.
- prerequisites: [S12]
- maps_to: "deadlock (4 điều kiện Coffman)"
- structural_sources: [https://docs.kernel.org/locking/index.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: tradeoff
- central_question: Nên ngăn deadlock từ đầu hay phát hiện và phục hồi?
- thesis: Prevention trả giá bằng hạn chế cấu trúc, avoidance cần biết trước nhu cầu tài nguyên, còn detection/recovery chỉ đáng dùng khi deadlock hiếm và có thể hủy giao dịch.
- argument_steps: Prevention phá điều kiện nào và hạn chế gì? -> Avoidance cần thông tin gì mà hệ thực tế thường không có? -> Detection/recovery đáng giá trong ngữ cảnh nào?

## S14 — Lock ordering: thứ tự toàn cục phá chu trình chờ
- objective: Áp dụng được quy tắc lock ordering để chứng minh một thiết kế khóa không deadlock.
- prerequisites: [S12]
- maps_to: "lock ordering"
- structural_sources: [https://web.mit.edu/6.031/www/sp21/classes/22-locks/, https://docs.kernel.org/locking/index.html]
- kind: mechanism
- central_question: Vì sao một thứ tự toàn cục của các khóa là đủ để loại bỏ deadlock?
- thesis: Nếu mọi luồng acquire khóa theo cùng một thứ tự từng phần, đồ thị chờ không thể có chu trình, nên deadlock bị loại bỏ về mặt cấu trúc.
- argument_steps: Thứ tự từng phần cần điều kiện gì để mọi cặp khóa so sánh được? -> Đồ thị chờ mất chu trình vì đâu? -> Làm sao chứng minh code hiện tại tuân thủ thứ tự đó?

## S15 — Lock ordering trong thực tế: khóa lồng, try-lock và timeout
- objective: Đánh giá được các kỹ thuật lock ordering thực dụng khi thứ tự toàn cục không thể áp đặt.
- prerequisites: [S14]
- maps_to: "lock ordering"
- structural_sources: [https://docs.kernel.org/locking/index.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: api
- central_question: Khi không thể áp một thứ tự toàn cục, còn những kỹ thuật nào chống deadlock?
- thesis: Try-lock với backoff, timeout và khóa phân cấp là các lối thoát thực dụng, nhưng mỗi lối đánh đổi liveness lấy phức tạp và khả năng starvation.
- argument_steps: Try-lock phá chu trình chờ ở đâu? -> Timeout có thể biến deadlock thành lỗi ở tầng nào? -> Lock hierarchy của kernel đảm bảo điều gì?

## S16 — Deadlock không do mutex: thread pool, message passing, database
- objective: Phân tích được deadlock ẩn trong tài nguyên khác khóa: thread, bộ đệm và giao dịch.
- prerequisites: [S12]
- maps_to: "deadlock (4 điều kiện Coffman)"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/]
- kind: diagnosis
- central_question: Vì sao deadlock vẫn xuất hiện khi không có khóa nào được acquire lồng nhau?
- thesis: Bất kỳ tài nguyên hữu hạn nào bị giữ trong khi chờ tài nguyên khác đều tạo được chu trình, kể cả thread trong pool, slot trong queue hay row lock trong database.
- argument_steps: Thread pool có thể tạo chu trình chờ giữa các task như thế nào? -> Bounded queue gây deadlock hai chiều ra sao? -> Database row lock tạo deadlock khi thứ tự cập nhật khác nhau thế nào?

## S17 — Thread pool: kiến trúc và vòng đời
- objective: Mô tả được kiến trúc thread pool và vòng đời của một task.
- prerequisites: [S05]
- maps_to: "thread pool"
- structural_sources: [https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://docs.libuv.org/en/v1.x/design.html]
- kind: concept
- central_question: Thread pool thực chất tối ưu điều gì so với tạo thread theo yêu cầu?
- thesis: Thread pool tách chi phí tạo/hủy thread khỏi chi phí xử lý task, nhưng biến hàng đợi và kích thước pool thành tham số quyết định độ trễ và khả năng chịu tải.
- argument_steps: Tạo thread mới đắt ở đâu? -> Hàng đợi task trung gian giải quyết gì? -> Vòng đời task đi qua những trạng thái nào?

## S18 — Kích thước thread pool: CPU-bound, I/O-bound và Little's law
- objective: Tính được kích thước pool cho workload CPU-bound và I/O-bound từ các tham số đo được.
- prerequisites: [S17]
- maps_to: "thread pool"
- structural_sources: [https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://docs.libuv.org/en/v1.x/design.html]
- kind: measurement
- central_question: Có công thức nào cho kích thước pool đúng không?
- thesis: Kích thước tối ưu xấp xỉ số nhân nhân hệ số chờ trên workload CPU-bound, và suy ra từ thời gian phục vụ chia thời gian bận theo Little's law cho workload I/O-bound.
- argument_steps: Với workload CPU-bound, pool lớn hơn số nhân có lợi gì? -> Với workload I/O-bound, độ trễ phục vụ và độ trễ chờ quan hệ ra sao? -> Vì sao công thức chỉ là điểm khởi đầu cần đo lại?

## S19 — Work stealing và fork-join
- objective: Giải thích được vì sao work stealing hiệu quả hơn hàng đợi chung trong nhiều trường hợp.
- prerequisites: [S17]
- maps_to: "thread pool"
- structural_sources: [https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://docs.oracle.com/javase/tutorial/essential/concurrency/forkjoin.html]
- kind: mechanism
- central_question: Vì sao mỗi thread một deque riêng lại giảm tranh chấp so với một queue chung?
- thesis: Work stealing khai thác tính cục bộ của tác vụ: worker lấy từ đầu deque của mình, kẻ trộm lấy từ đuôi, nên tranh chấp chỉ xảy ra khi mất cân bằng.
- argument_steps: Hàng đợi chung tranh chấp ở đâu khi số worker tăng? -> Deque hai đầu giảm tranh chấp thế nào? -> Fork-join bảo đảm điều gì về thứ tự hoàn thành?

## S20 — Hàng đợi task: bounded, unbounded, blocking và non-blocking
- objective: So sánh được bốn loại hàng đợi task theo ba tiêu chí: áp lực ngược, độ trễ và an toàn bộ nhớ.
- prerequisites: [S17]
- maps_to: "thread pool"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: tradeoff
- central_question: Hàng đợi vô hạn trông an toàn nhưng thực chất che giấu điều gì?
- thesis: Hàng đợi vô hạn đổi OOM lấy độ trễ tăng vô hạn và mất tín hiệu quá tải, còn hàng đợi hữu hạn buộc hệ phải chọn giữa chặn, bỏ task hay giảm tải.
- argument_steps: Khi producer nhanh hơn consumer, điều gì xảy ra với hàng đợi vô hạn? -> Hàng đợi hữu hạn chặn producer hay báo lỗi? -> Lựa chọn nào phù hợp với từng loại workload?

## S21 — Backpressure: định nghĩa và Little's law
- objective: Tính được số việc đang chờ dưới áp lực ngược bằng định luật Little và thời gian phục vụ.
- prerequisites: [S20]
- maps_to: "backpressure"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: concept
- central_question: Backpressure giải quyết vấn đề gì mà tăng buffer không giải quyết?
- thesis: Backpressure là cơ chế lan ngược tín hiệu chậm từ consumer về producer để giữ số việc đang chờ hữu hạn, theo hệ quả trực tiếp của Little's law.
- argument_steps: Little's law nói số việc trong hệ bằng tích tốc độ đến và thời gian nằm lại như thế nào? -> Vì sao tăng buffer không giảm thời gian nằm lại? -> Backpressure cần tín hiệu gì từ consumer?

## S22 — Cơ chế backpressure: bounded queue, credit, rate limit, load shedding
- objective: Áp dụng được bốn cơ chế backpressure cho tình huống cụ thể.
- prerequisites: [S21]
- maps_to: "backpressure"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: api
- central_question: Mỗi cơ chế backpressure phù hợp với loại luồng dữ liệu nào?
- thesis: Bounded queue phù hợp pipeline đồng bộ, credit phù hợp luồng bất đồng bộ, rate limit bảo vệ tài nguyên bên ngoài, còn load shedding bảo vệ chính hệ khi không thể giữ thêm việc.
- argument_steps: Bounded queue báo áp lực bằng cách nào? -> Credit khác semaphore ở điểm nào? -> Khi nào bỏ việc (shed) tốt hơn giữ việc?

## S23 — Cạn thread pool và deadlock tài nguyên ẩn
- objective: Đánh giá được tình huống cạn pool do task chờ task con.
- prerequisites: [S16, S18]
- maps_to: "thread pool"
- structural_sources: [https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://docs.libuv.org/en/v1.x/design.html]
- kind: diagnosis
- central_question: Vì sao pool đầy thread không đồng nghĩa với CPU đầy tải?
- thesis: Khi task cha giữ thread và chờ task con trong cùng pool, pool trở thành tài nguyên hữu hạn tạo chu trình chờ dù CPU rảnh.
- argument_steps: Task cha chờ task con chiếm tài nguyên gì? -> Vì sao pool lớn chỉ làm lỗi hiếm hơn chứ không mất? -> Những thiết kế nào tránh được (separate pool, async, continuation)?

## S24 — Backpressure thất bại: hàng đợi vô hạn, OOM và độ trễ bùng nổ
- objective: Phân tích được chuỗi nhân quả từ mất backpressure đến OOM và độ trễ tăng vọt.
- prerequisites: [S21]
- maps_to: "backpressure"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: diagnosis
- central_question: Hệ mất backpressure sẽ suy sụp theo trình tự nào?
- thesis: Không có backpressure, thời gian chờ tăng làm tốc độ phục vụ giảm, làm hàng đợi dài thêm, tạo vòng xoáy dương tính dẫn tới OOM hoặc timeout hàng loạt.
- argument_steps: Độ trễ tăng làm tốc độ phục vụ giảm ra sao? -> Vì sao timeout hàng loạt làm hệ suy sụp nhanh hơn? -> Dấu hiệu sớm nào cần giám sát?

## S25 — Event loop: kiến trúc reactor và vòng lặp sự kiện
- objective: Mô tả được một vòng lặp sự kiện điển hình và các thành phần của mô hình reactor.
- prerequisites: [S20]
- maps_to: "event loop"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: concept
- central_question: Vì sao một thread duy nhất lại phục vụ được nhiều kết nối I/O?
- thesis: Event loop thay chờ bằng đăng ký: thread ngủ trên bộ poll, kernel đánh thức khi có sự kiện, callback chạy tuần tự trên cùng thread.
- argument_steps: Blocking I/O lãng phí thread ở đâu? -> Poller (select/epoll/kqueue) cho biết điều gì? -> Vì sao callback tuần tự lại là điểm mạnh lẫn điểm yếu?

## S26 — Event loop của Node.js: phase, microtask, macrotask
- objective: Mô tả được các phase của event loop và thứ tự chạy giữa microtask với macrotask.
- prerequisites: [S25]
- maps_to: "event loop"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick]
- kind: mechanism
- central_question: Vì sao thứ tự thực thi của promise, setTimeout và I/O callback khó đoán đến vậy?
- thesis: Event loop chạy theo phase, và microtask được xử lý hết giữa mỗi phase, nên một promise có thể vượt mặt timer dù được lên lịch sau.
- argument_steps: Các phase timers, poll, check chạy theo thứ tự nào? -> Microtask chen vào đâu? -> process.nextTick khác promise ở chỗ nào?

## S27 — Từ callback đến async/await: continuation như state machine
- objective: Giải thích được async/await biến đổi thành chuỗi continuation như thế nào.
- prerequisites: [S25]
- maps_to: "event loop"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/]
- kind: mechanism
- central_question: Async/await có làm cho code chạy song song theo nghĩa vật lý không?
- thesis: Async/await chỉ là cú pháp cho continuation: hàm bị tạm dừng tại await và phần còn lại được đăng ký chạy lại khi promise hoàn thành, trên cùng event loop.
- argument_steps: Tại await, điều gì được lưu vào continuation? -> Vì sao hai async function vẫn xen kẽ dù chỉ một thread? -> Async khác thread ở điểm nào về bộ nhớ chia sẻ?

## S28 — Vì sao async vẫn có race: await là điểm interleaving
- objective: Chứng minh được rằng await tạo ra điểm xen kẽ tương đương context switch trong code async.
- prerequisites: [S27, S02]
- maps_to: "vì sao code async vẫn có race"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/, https://go.dev/ref/mem]
- kind: mechanism
- central_question: Nếu event loop chạy một thread thì race đến từ đâu?
- thesis: Race đến từ việc mất loại trừ tương hỗ quanh một bất biến: await cho phép callback khác chạy chen vào giữa hai nửa của một giao dịch logic.
- argument_steps: Đoạn mã giữa hai await có gì đặc biệt? -> Vì sao đọc rồi chờ rồi ghi là nguy hiểm? -> Ví dụ library checkout minh họa mất bất biến ra sao?

## S29 — Các race async điển hình: check-then-act, lost update, TOCTOU
- objective: Xác định được ba mẫu race async phổ biến trong code thực tế.
- prerequisites: [S28]
- maps_to: "vì sao code async vẫn có race"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/, https://web.mit.edu/6.031/www/sp21/classes/23-queues/]
- kind: diagnosis
- central_question: Những mẫu race nào xuất hiện thường xuyên nhất trong code async?
- thesis: Check-then-act, lost update và TOCTOU là cùng một lỗi cấu trúc: một quyết định dựa trên trạng thái đã có thể bị thay đổi trước khi hành động.
- argument_steps: Check-then-act sai ở khoảng thời gian nào? -> Lost update xảy ra khi hai continuation cùng ghi? -> TOCTOU khác gì ở ranh giới tài nguyên ngoài?

## S30 — Critical section quanh await: async mutex và hàng đợi
- objective: Thiết kế được critical section đúng cho code async dùng async mutex hoặc tuần tự hóa bằng queue.
- prerequisites: [S28]
- maps_to: "vì sao code async vẫn có race"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: api
- central_question: Làm sao giữ loại trừ tương hỗ khi bên trong critical section buộc phải await?
- thesis: Mutex đồng bộ không giữ được qua await, nên cần async mutex hoặc queue tuần tự hóa để bảo vệ bất biến xuyên suốt giao dịch logic.
- argument_steps: Vì sao mutex thường chết khi await bên trong? -> Async mutex hiện thực bằng promise queue ra sao? -> Khi nào nên gộp mutation vào một bước không await?

## S31 — Event loop bị chặn: CPU-bound và I/O đồng bộ
- objective: Phân tích được event loop bị block qua độ trễ và biểu hiện của nó.
- prerequisites: [S25]
- maps_to: "event loop"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: diagnosis
- central_question: Vì sao một đoạn tính toán nặng làm cả server đứng?
- thesis: Mọi tác vụ chiếm thread của loop đều chặn toàn bộ callback khác, nên CPU-bound hay sync I/O phải được đẩy sang worker pool hoặc thread khác.
- argument_steps: Event loop xử lý callback tuần tự nghĩa là gì khi một callback chậm? -> libuv đẩy việc gì sang thread pool? -> Dấu hiệu đo được nào chỉ ra loop bị block?

## S32 — Backpressure trong event loop
- objective: Áp dụng được backpressure cho luồng dữ liệu trong event loop mà không chặn loop.
- prerequisites: [S21, S25]
- maps_to: "backpressure"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick]
- kind: mechanism
- central_question: Làm sao báo "chậm lại" mà không block event loop?
- thesis: Trong event loop, backpressure phải là bất đồng bộ: pause/resume stream, promise chưa resolve hoặc bounded buffer có await, không bao giờ là sleep hay chặn đồng bộ.
- argument_steps: Stream pause/resume hoạt động dựa trên cơ chế nào? -> Await trên consumer chậm tạo áp lực ra sao? -> Vì sao buffer không giới hạn trong loop đặc biệt nguy hiểm?

## S33 — Cancellation, timeout và race khi hủy

- objective: Phân tích được các race phát sinh khi hủy hoặc timeout một tác vụ async.
- prerequisites: [S28]
- maps_to: "vì sao code async vẫn có race"
- structural_sources: [https://go.dev/ref/mem, https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/]
- kind: diagnosis
- central_question: Điều gì xảy ra nếu tác vụ hoàn thành cùng lúc bị hủy?
- thesis: Cancellation là một sự kiện đồng thời với completion, nên cleanup và ghi kết quả phải idempotent và được bảo vệ bởi cùng một bất biến.
- argument_steps: Cancel và complete đến cùng lúc thì trạng thái nào thắng? -> Cleanup chạy hai lần gây hậu quả gì? -> Context cancellation của Go bảo đảm điều gì?

## S34 — Khi event loop có nhiều thread: async đa luồng
- objective: Đánh giá được mô hình nhiều event loop song song và race giữa chúng.
- prerequisites: [S25, S28]
- maps_to: "event loop"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://go.dev/ref/mem]
- kind: tradeoff
- central_question: Nhiều event loop song song thay đổi bản chất race như thế nào?
- thesis: Khi có nhiều loop trên nhiều thread, code async quay lại đúng các vấn đề bộ nhớ chia sẻ của đa luồng, cộng thêm race về việc callback chạy trên loop nào.
- argument_steps: Dữ liệu chia sẻ giữa hai loop cần đồng bộ gì? -> Vì sao giả định single-threaded của thư viện trở thành bẫy? -> Mô hình nào giảm rủi ro (thread-per-core, actor)?

## S35 — Chẩn đoán race condition: công cụ và chiến lược
- objective: Đánh giá được công cụ và chiến lược phát hiện race phù hợp với ngôn ngữ và môi trường.
- prerequisites: [S03]
- maps_to: "race condition"
- structural_sources: [https://go.dev/ref/mem, https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/]
- kind: measurement
- central_question: Vì sao test thông thường gần như không phát hiện được race?
- thesis: Race phụ thuộc lịch trình hiếm, nên cần công cụ động phát hiện truy cập không đồng bộ (TSan, helgrind), stress test có kiểm soát và ghi lại lịch trình (rr), chứ không chỉ tăng số lần chạy.
- argument_steps: Race hiếm vì sao khó tái hiện? -> ThreadSanitizer phát hiện dựa trên happens-before nào? -> Stress và record-replay bổ sung gì cho nhau?

## S36 — Chẩn đoán deadlock: lockdep, thread dump, timeout
- objective: Phân tích được bằng chứng deadlock từ lockdep, thread dump và timeout có kiểm soát.
- prerequisites: [S12]
- maps_to: "deadlock (4 điều kiện Coffman)"
- structural_sources: [https://docs.kernel.org/locking/index.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: measurement
- central_question: Làm sao chứng minh một tiến trình đang deadlock chứ không chỉ chậm?
- thesis: Lockdep chứng minh bất biến thứ tự khóa từ trước khi xảy ra, còn thread dump và timeout phân biệt chu trình chờ thật với chậm bằng cách nhìn trạng thái giữ-chờ của từng tác nhân.
- argument_steps: Lockdep phát hiện thứ tự khóa nguy hiểm ở đâu? -> Thread dump cho thấy gì trong chu trình chờ? -> Vì sao timeout là bằng chứng yếu hơn?

## S37 — Case study: race trong bộ đếm của web server
- objective: Phân tích được một race thật trong bộ đếm request dùng chung và cách sửa.
- prerequisites: [S02, S35]
- maps_to: "race condition"
- structural_sources: [https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: diagnosis
- central_question: Vì sao bộ đếm request bị mất số dù chỉ i++?
- thesis: i++ là đọc-sửa-ghi ba bước, nên hai worker xen kẽ làm mất một cập nhật; sửa bằng atomic fetch-and-add hoặc khóa hẹp quanh toàn bộ phép cộng.
- argument_steps: Hai worker xen kẽ i++ theo thứ tự nào làm mất một đơn vị? -> Atomic RMW loại bỏ xen kẽ ở đâu? -> Khi nào khóa lại tốt hơn atomic cho bộ đếm?

## S38 — Case study: deadlock chuyển tiền giữa hai tài khoản
- objective: Áp dụng được lock ordering để sửa deadlock chuyển tiền và chứng minh không tái diễn.
- prerequisites: [S14]
- maps_to: "lock ordering"
- structural_sources: [https://web.mit.edu/6.031/www/sp21/classes/22-locks/, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: diagnosis
- central_question: Vì sao chuyển tiền ngược chiều tạo deadlock kinh điển?
- thesis: Chuyển A→B khóa A rồi B trong khi B→A khóa B rồi A tạo chu trình hai nút; sửa bằng thứ tự khóa theo id tài khoản bất kể chiều chuyển.
- argument_steps: Hai giao dịch ngược chiều giữ-chờ tài nguyên nào? -> Sắp thứ tự theo id phá chu trình ở đâu? -> Làm sao test tái hiện và xác nhận đã sửa?

## S39 — Case study: cạn thread pool trong production
- objective: Phân tích được sự cố cạn pool từ log, thread dump và metric độ trễ.
- prerequisites: [S23]
- maps_to: "thread pool"
- structural_sources: [https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://docs.libuv.org/en/v1.x/design.html]
- kind: diagnosis
- central_question: Vì sao độ trễ tăng dần rồi đứng hẳn khi pool đầy?
- thesis: Khi mọi thread giữ và chờ task khác trong cùng pool, hàng đợi dài vô hạn nhưng không task nào tiến triển, nên metric hiển thị pool busy 100% trong khi CPU thấp.
- argument_steps: Dấu hiệu nào phân biệt cạn pool với quá tải CPU? -> Thread dump cho thấy thread đang chờ gì? -> Cách sửa nào xử lý gốc thay vì tăng pool?

## S40 — Case study: backpressure trong pipeline streaming
- objective: Thiết kế được backpressure đầu-cuối cho pipeline streaming nhiều tầng.
- prerequisites: [S22, S32]
- maps_to: "backpressure"
- structural_sources: [https://docs.libuv.org/en/v1.x/design.html, https://docs.oracle.com/javase/tutorial/essential/concurrency/]
- kind: tradeoff
- central_question: Làm sao áp backpressure xuyên nhiều tầng mà không chặn tầng nào?
- thesis: Backpressure phải truyền từ consumer chậm nhất ngược qua từng tầng bằng tín hiệu bất đồng bộ, và mỗi tầng phải có buffer hữu hạn cùng chính sách khi đầy.
- argument_steps: Tầng nào là nguồn áp lực thực sự? -> Tín hiệu chậm truyền ngược qua các tầng ra sao? -> Tầng nào nên shed thay vì giữ?

## S41 — So sánh mô hình đồng thời: Java, Go, Rust, JavaScript/Python
- objective: So sánh được bốn mô hình đồng thời theo cách quản lý bộ nhớ chia sẻ và tác vụ.
- prerequisites: [S06, S09]
- maps_to: "atomic vs mutex"
- structural_sources: [https://go.dev/ref/mem, https://docs.oracle.com/javase/tutorial/essential/concurrency/, https://doc.rust-lang.org/nomicon/]
- kind: tradeoff
- central_question: Mỗi ngôn ngữ ép lập trình viên suy nghĩ khác nhau về đồng thời ở đâu?
- thesis: Java dựa trên monitor và volatile, Go ưu tiên channel và goroutine nhẹ, Rust mã hóa an toàn truy cập bằng ownership, còn JS/Python che giấu đồng thời sau event loop và GIL.
- argument_steps: Java bảo vệ bất biến bằng cấu trúc nào? -> Go dùng channel thay khóa ở đâu và không thay được ở đâu? -> Rust ngăn data race ở compile time nhờ đâu?

## S42 — Checklist thiết kế đồng thời an toàn
- objective: Áp dụng được checklist thiết kế để phát hiện bất biến, điểm chia sẻ và chiến lược khóa trước khi viết code.
- prerequisites: [S06, S14, S30]
- maps_to: "race condition"
- structural_sources: [https://web.mit.edu/6.031/www/sp21/classes/22-locks/, https://docs.kernel.org/locking/index.html]
- kind: api
- central_question: Cần trả lời những câu hỏi nào trước khi thêm một khóa?
- thesis: Thiết kế đồng thời an toàn bắt đầu từ liệt kê bất biến và chủ sở hữu dữ liệu, rồi mới chọn cơ chế; thứ tự khóa, phạm vi và quy ước ghi phải được ghi thành tài liệu.
- argument_steps: Bất biến nào cần bảo vệ và ai ghi dữ liệu? -> Khóa nào bảo vệ bất biến đó và thứ tự giữa chúng ra sao? -> Làm sao kiểm chứng thiết kế trước khi chạy test?

## S43 — Hiệu năng: contention, false sharing và độ hạt của khóa
- objective: Xác định được ba yếu tố hiệu năng: contention, false sharing và độ hạt khóa.
- prerequisites: [S06, S10]
- maps_to: "atomic vs mutex"
- structural_sources: [https://docs.kernel.org/locking/index.html, https://pages.cs.wisc.edu/~remzi/OSTEP/]
- kind: measurement
- central_question: Vì sao thêm khóa hoặc atomic có thể làm chương trình chậm đi hàng chục lần?
- thesis: Tranh chấp khóa làm thread serialize và context switch, false sharing làm mất cache line giữa các biến độc lập, nên độ hạt và bố cục bộ nhớ quan trọng ngang thuật toán.
- argument_steps: Contention biểu hiện bằng metric nào? -> False sharing xảy ra khi hai biến chung cache line ra sao? -> Khi nào tách khóa theo dải tốt hơn một khóa lớn?

## S44 — Vấn đề mở: cancellation, structured concurrency và memory model cho async
- objective: Đánh giá được ba vấn đề còn mở của lập trình async hiện nay.
- prerequisites: [S33, S34]
- maps_to: "vì sao code async vẫn có race"
- structural_sources: [https://go.dev/ref/mem, https://web.mit.edu/6.031/www/sp22/classes/23-mutual-exclusion/]
- kind: concept
- central_question: Những vấn đề nào của async chưa có lời giải được chấp nhận rộng rãi?
- thesis: Cancellation đúng vẫn là hợp đồng mong manh, structured concurrency đang được chuẩn hóa, và memory model cho dữ liệu async chia sẻ vẫn chưa được đặc tả đầy đủ ngoài các ngôn ngữ lớn.
- argument_steps: Vì sao cleanup khi cancel vẫn khó đúng? -> Structured concurrency giải quyết điều gì? -> Memory model hiện tại thiếu gì cho continuation?

## S45 — Tổng hợp: mô hình tư duy đồng thời và lộ trình học tiếp
- objective: Trình bày được mô hình tư duy xuyên suốt: bất biến, loại trừ tương hỗ, thứ tự, áp lực ngược.
- prerequisites: [S42, S43, S44]
- maps_to: "race condition"
- structural_sources: [https://pages.cs.wisc.edu/~remzi/OSTEP/, https://web.mit.edu/6.031/www/sp22/classes/21-concurrency/]
- kind: concept
- central_question: Có một mô hình tư duy chung nào nối race, deadlock, async và backpressure không?
- thesis: Cả bốn hiện tượng là hệ quả của cùng một bộ khái niệm: trạng thái chia sẻ, bất biến, thứ tự quan sát được và tài nguyên hữu hạn; nắm bốn khái niệm này thì mọi mô hình đồng thời đều đọc được.
- argument_steps: Bất biến và chủ sở hữu ghi giải thích race ra sao? -> Thứ tự từng phần giải thích deadlock ra sao? -> Tài nguyên hữu hạn và áp lực ngược giải thích thread pool, event loop và backpressure thế nào?
