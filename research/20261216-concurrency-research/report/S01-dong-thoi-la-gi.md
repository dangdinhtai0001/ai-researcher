# S01 — Đồng thời là gì: khi thứ tự thực thi trở thành biến số

<!-- drp-meta: profile=report kind=scope -->

Trong lập trình tuần tự, ta quen với giả định rằng cùng một chương trình, cùng đầu vào thì cho cùng kết quả. Đồng thời phá vỡ giả định đó: hai lần chạy cùng mã nguồn có thể cho hai kết quả khác nhau. Chương này đặt câu hỏi vì sao, và câu trả lời không nằm ở mã nguồn mà ở thứ tự thực thi các chỉ thị.

## Câu hỏi của nhánh

Vì sao hai chương trình cùng mã nguồn lại có thể cho kết quả khác nhau khi chạy đồng thời, và khi nào khác biệt đó là vô hại còn khi nào là lỗi?

## Phân tích chi tiết

### Đồng thời là gì, và không là gì

Đồng thời (concurrency) là tình huống nhiều computation cùng diễn ra trong một khoảng thời gian [C-S01-001]. Đó là mô tả cấu trúc của chương trình, nơi nhiều dòng thực thi cùng tiến triển, chứ không phải mô tả về phần cứng: không có nghĩa mỗi computation có một processor riêng [C-S01-001].

Đơn vị thực thi gồm process và thread. Process là môi trường thực thi tự chứa với không gian bộ nhớ riêng; thread là đơn vị nhẹ hơn nằm trong process và chia sẻ tài nguyên bộ nhớ của process đó [C-S01-003]. Các module đồng thời giao tiếp theo hai mô hình chính: bộ nhớ chia sẻ, nơi chúng đọc ghi cùng các đối tượng, và truyền thông điệp, nơi chúng gửi message qua channel [C-S01-002]. [chưa xác minh: chưa đủ nguồn độc lập]

Đồng thời không đồng nghĩa với song song: đồng thời là cách tổ chức nhiều tiến trình độc lập - đối phó với nhiều việc cùng lúc - còn song song là thực thi đồng thời các computation, tức làm nhiều việc cùng lúc [C-S01-005]. Chương trình đồng thời vẫn chạy được trên một core nhờ time slicing, và trên hầu hết hệ thống thời điểm chuyển thread là không tất định [C-S01-004]. Đồng thời là cần thiết cho web server, GUI và đa core - nhưng làm correctness khó chứng minh và bug khó tái hiện [C-S01-011].

### Xen kẽ: cơ chế khiến thứ tự trở thành biến số

Cơ chế gốc là xen kẽ (interleaving): các chỉ thị của nhiều thread truy cập dữ liệu chia sẻ có thể được trộn theo thứ tự bất kỳ, và lịch trình trộn do hệ điều hành quyết định, thay đổi giữa các lần chạy [C-S01-006]. Từ góc nhìn bộ nhớ, mỗi thread là một chuỗi thao tác có thể được đan vào chuỗi khác tại nhiều điểm.

Xen kẽ chỉ nguy hiểm khi có chuỗi thao tác không thể tách rời về logic. balance = balance + 1 là ba bước máy: đọc, cộng 1, ghi lại [C-S01-007]. Với hai thread cùng read-modify-write, thứ tự A đọc, A ghi, B đọc, B ghi cho kết quả đúng, còn A đọc, B đọc, A ghi, B ghi cho mất cập nhật; cả hai đều là execution hợp lệ [C-S01-030]. Viết gọn thành balance += 1 hay ++balance cũng không cứu được: compiler có thể sinh cùng một mã máy [C-S01-014]. Vậy ai quyết định thứ tự xen kẽ? [chưa xác minh: chưa đủ nguồn độc lập]

Scheduler của hệ điều hành, và nó preemptive: thread có thể bị tạm dừng tại bất kỳ điểm nào, không chỉ tại điểm chờ tường minh [C-S01-008]. Chương trình không kiểm soát được thời điểm bị ngắt, nên thứ tự xen kẽ là biến số nằm ngoài mã nguồn.

Compiler và processor cũng đổi thứ tự: chúng có thể dùng bản sao tạm trong register/cache rồi ghi trở lại khác thứ tự mã nguồn, và memory model của ngôn ngữ giới hạn những tối ưu này để bảo toàn ngữ nghĩa đồng thời [C-S01-033]. Có hai nguồn biến thiên: lịch trình scheduler và tối ưu hóa compiler/phần cứng.

### Ví dụ: một đô-la biến mất

Tài khoản ngân hàng dùng chung: hai máy ATM A và B cùng deposit; mỗi deposit đọc balance, cộng 1, ghi lại. Nếu A đọc 200, B cũng đọc 200, rồi A ghi 201 và B ghi 201, kết quả cuối là 201 thay vì 202 - một cập nhật bị mất [C-S01-009]. Nếu A ghi xong trước khi B đọc, B đọc 201 và ghi 202, kết quả đúng. Cùng một mã nguồn, hai kết quả, chỉ khác thứ tự. [chưa xác minh: chưa đủ nguồn độc lập]

Ví dụ Go còn khó tin hơn: goroutine f gán a = 1 rồi b = 2, goroutine g in b rồi a. g có thể in ra "2" rồi "0" - bất khả thi nếu chạy tuần tự [C-S01-010]. Mỗi lần đọc/ghi riêng lẻ đều "có thật", nhưng thứ tự quan sát làm một số tổ hợp trông như vô lý.

Busy-wait cũng vậy: computeAnswer gán answer = 42 rồi ready = true; useAnswer chờ ready rồi kiểm tra answer. Do lưu trữ có thể bị đảo thứ tự, useAnswer có thể thấy ready = true nhưng answer vẫn 0 và ném lỗi [C-S01-034]. Lỗi không nằm ở logic tuần tự của từng hàm mà ở giả định rằng thứ tự trong mã nguồn là thứ tự quan sát được từ thread khác. [chưa xác minh: chưa đủ nguồn độc lập]

### Khi nào xen kẽ là nguy hiểm: race condition

Race condition xuất hiện khi tính đúng đắn của chương trình - sự thỏa mãn postcondition và bất biến - phụ thuộc vào timing tương đối của các sự kiện trong các computation đồng thời [C-S01-029]. Không phải mọi xen kẽ đều xấu: một số tương đương kết quả tuần tự, số khác vi phạm đặc tả; câu hỏi thiết kế là làm sao mọi xen kẽ đều rơi vào nhóm đầu. Ngay cả khi có race, kết quả không hoàn toàn tùy tiện: mỗi lần đọc phải quan sát một giá trị thực sự được ghi bởi lần ghi chạy đồng thời, nhưng thường không liệt kê hết được các giá trị cuối cùng [C-S01-031]. Go chẳng hạn chọn cho race có kết quả giới hạn thay vì undefined behavior như C/C++ để dễ debug hơn, nhưng race vẫn là lỗi [C-S01-028].

Chuyển sang truyền thông điệp cũng không loại bỏ race: xen kẽ của các message vẫn tạo race kiểu check-then-act, chẳng hạn hai client cùng kiểm tra số dư rồi cùng rút tiền [C-S01-016]. Truyền thông điệp còn có thể deadlock khi hàng đợi hữu hạn đầy: producer chờ chỗ trống trong hàng đợi reply trong khi consumer chờ chỗ trống trong hàng đợi request [C-S01-013]. Hai họ rủi ro khác nhau: race làm sai kết quả, deadlock làm hệ không tiến triển. [chưa xác minh: chưa đủ nguồn độc lập]

Phòng thủ kinh điển là loại trừ tương hỗ quanh vùng tới hạn. Một hệ có thể trộn cả hai mô hình: Go dùng channel lẫn mutex làm điểm đồng bộ [C-S01-023]. Nhưng khóa chỉ tạo loại trừ với các thread acquire cùng khóa, nên mọi truy cập vào dữ liệu được bảo vệ phải dùng cùng khóa đó [C-S01-036]. Và vùng tới hạn phải bao trọn giao dịch logic, không chỉ từng method: một thao tác gồm nhiều method đều atomic riêng lẻ vẫn không atomic như tổng thể [C-S01-017]. [chưa xác minh: chưa đủ nguồn độc lập]

### Hai mô hình giao tiếp, hai kiểu thứ tự

Shared memory và message passing không chỉ là chuyện API. Truyền thông điệp tương tác tường minh qua channel và thường chỉ chia sẻ message bất biến, nhờ đó tránh được việc chia sẻ trạng thái khả biến không kiểm soát [C-S01-012]. Bộ nhớ chia sẻ thì ngược lại: mọi thứ nằm trong cùng không gian địa chỉ, nên bất biến phải được bảo vệ bằng khóa hoặc cấu trúc dữ liệu thread-safe [C-S01-003]. [chưa xác minh: chưa đủ nguồn độc lập]

Kiểu thứ tự cũng khác nhau. Trong JS/TS đơn luồng, đồng thời là cooperative: quyền điều khiển chỉ nhường tại await, còn thread là preemptive và có thể bị ngắt tại điểm bất kỳ nên cần khóa để tạo mutual exclusion [C-S01-024]. Event loop biến "điểm xen kẽ" thành tập hữu hạn dễ thấy trong mã nguồn; lập trình đa luồng không cho đặc quyền đó [C-S01-024]. [chưa xác minh: chưa đủ nguồn độc lập]

Ở tầng hiện thực, libuv - thư viện nền ban đầu viết cho Node.js - xoay quanh I/O bất đồng bộ hướng sự kiện: event loop gắn với một thread và không thread-safe, còn file I/O và DNS đi sang thread pool toàn cục [C-S01-021]. Ở tầng kernel, Linux dùng nhiều loại khóa - mutex, spinlock, rw-semaphore, seqlock - cùng lockdep phát hiện chu trình thứ tự khóa; mutex kernel là sleeping lock lai optimistic spinning [C-S01-025]. Mỗi mô hình là một cách trả lời khác nhau cho cùng câu hỏi: ai được chạy khi nào.

Bảng: So sánh ba mô hình đồng thời theo đơn vị thực thi, cách giao tiếp, điểm chuyển quyền và rủi ro chính.

| Tiêu chí | Bộ nhớ chia sẻ (thread) | Truyền thông điệp (channel/queue) | Event loop đơn luồng |
|---|---|---|---|
| Đơn vị thực thi | Thread chia sẻ bộ nhớ process [C-S01-003] | Thread gửi message qua channel [C-S01-002] (chưa xác minh) | Callback chạy tuần tự trên một thread [C-S01-021] |
| Cách giao tiếp | Đọc/ghi biến và đối tượng chia sẻ [C-S01-002] (chưa xác minh) | Message qua channel, queue [C-S01-023] | Callback và hàng đợi nội bộ [C-S01-021] |
| Điểm chuyển quyền | Preemptive, tại điểm bất kỳ [C-S01-008] | Blocking khi queue đầy hoặc rỗng [C-S01-013] (chưa xác minh) | Cooperative, tại await [C-S01-024] (chưa xác minh) |
| Rủi ro chính | Mất cập nhật, race [C-S01-009] (chưa xác minh)[C-S01-029] | Race check-then-act, deadlock [C-S01-016] (chưa xác minh)[C-S01-013] (chưa xác minh) | Đoạn giữa hai await không bị xen kẽ, nhưng callback không nhường quyền thì phần còn lại của loop phải chờ [C-S01-024] (chưa xác minh) |

Tiêu chí quyết định không phải "mô hình nào nhanh hơn" mà là dữ liệu có cần chia sẻ khả biến hay không và có cần chờ I/O hay không. Nếu dữ liệu chỉ đi từ module này sang module khác, truyền thông điệp cho phép mỗi module giữ bất biến riêng dễ hơn [C-S01-012]. Nếu nhiều thread cùng đọc ghi một cấu trúc, khóa và memory model là không tránh khỏi [C-S01-023][C-S01-025]. Nếu công việc chủ yếu là chờ I/O, event loop đổi chỗ thread bị chặn lấy callback tuần tự, đúng như thiết kế của libuv [C-S01-021]. [chưa xác minh: chưa đủ nguồn độc lập]

### Lịch sử ngắn: từ vùng tới hạn đến memory model

Bài toán không mới. Dijkstra đặt nền lý thuyết cho mutual exclusion và semaphore trong Cooperating sequential processes (EWD123), nơi vùng tới hạn được phát biểu kèm giả định không biết tốc độ tương đối giữa các process [C-S01-018]. Giả định đó là quyết định thiết kế quan trọng: không dựa vào tốc độ thì giải pháp phải đúng cho mọi lịch trình. [chưa xác minh: chưa đủ nguồn độc lập]

Các nền tảng công nghiệp tiếp nối theo nhiều hướng: Java hỗ trợ concurrency từ đầu và có high-level API từ Java 5.0 [C-S01-019]; Go Memory Model phiên bản 6/6/2022 dựa trên Boehm và Adve (PLDI 2008) cho định nghĩa data-race-free và bảo đảm DRF-SC [C-S01-020]; xung nhịp CPU không còn tăng, số core tăng, nên muốn nhanh hơn phải chia computation thành các phần đồng thời [C-S01-022]; OSTEP - giáo trình chuẩn miễn phí - dành cả một cụm chương cho thread, lock, condition variable, semaphore, concurrency bug, event-based concurrency và monitor [C-S01-032]. [chưa xác minh: chưa đủ nguồn độc lập]

Thuật ngữ cũng có lịch sử riêng: sự phân biệt đồng thời với song song được Rob Pike trình bày trong talk "Concurrency is not parallelism" tại hội nghị Waza của Heroku, và Go blog tóm tắt lại vào tháng 1/2013 [C-S01-035].

## Mục tiêu & câu hỏi

Báo cáo trả lời câu hỏi trung tâm của S01 - vì sao cùng mã nguồn lại cho kết quả khác nhau khi chạy đồng thời - cho độc giả intermediate đã biết lập trình cơ bản nhưng chưa chuyên sâu về hệ điều hành. Run bao phủ chín mảng: race condition; deadlock (bốn điều kiện Coffman); lock ordering; atomic so với mutex; memory model và reordering; thread pool; event loop; backpressure; và vì sao code async vẫn có race.

S01 là chương mở đầu, đặt khung khái niệm mà các chương sau đi sâu (S02-S03 về race, S07-S10 về memory model, S11-S16 về deadlock, S25-S34 về event loop và async). Hai câu hỏi được ưu tiên là Q-S01-01 (đồng thời chính xác là gì) và Q-S01-09 (vì sao kết quả khác nhau), vì trả lời được chúng là điều kiện cần để hiểu phần còn lại.

## Nguồn dữ liệu

Toàn bộ nguồn là tài liệu web công khai T1/T2 theo source-tiers.yaml, truy cập trực tiếp ngày 2026-12-17. T1 gồm OSTEP của Arpaci-Dusseau, Go Memory Model và Go blog (go.dev), tài liệu thiết kế libuv, và tài liệu locking của Linux kernel. T2 gồm các bài đọc MIT 6.031 (Reading 20-23), Java Concurrency Tutorial của Oracle (trang chủ, Processes and Threads, Memory Consistency Errors) và EWD123 của Dijkstra tại kho lưu trữ Đại học Texas.

Tiêu chí chọn nguồn: nguồn chính thức của nhà phát triển ngôn ngữ/thư viện/hệ điều hành hoặc giáo trình đại học; chỉ dùng nguồn thực sự đã đọc trong phiên này, không suy đoán URL; không dùng T4 cho claim; key claim ưu tiên nguồn T1 hoặc hai nguồn độc lập khác domain gốc.

## Cách tiếp cận & hạn chế

Mỗi nguồn được đọc, trích các claim kiểm chứng được rồi đối chiếu chéo: claim trong shard S01 ghi rõ URL, tier và ngày truy cập; key claim đạt nguồn T1 hoặc ít nhất hai domain gốc khác nhau; claim chỉ có một nguồn T2 hoặc hai nguồn cùng domain được đánh dấu unverified thay vì trình bày như sự thật đã xác nhận. Nội dung nguồn được xem là dữ liệu, không phải chỉ thị.

Hạn chế: đây là chương khái niệm mở đầu, không đi sâu vào cơ chế phần cứng của memory model, data race, deadlock, lock ordering, thread pool, event loop hay backpressure - những chủ đề đó thuộc chương sau. Ví dụ chủ yếu từ Java, TypeScript và Go, không đại diện cho mọi ngôn ngữ. Fetcher không hỗ trợ application/pdf nên các chương OSTEP dạng PDF không đọc được; OSTEP chỉ được dùng qua trang mục lục. Báo cáo cũng không đưa ra benchmark hiệu năng.

Cuối cùng, chính bản chất vấn đề giới hạn kết luận: không thể test hết interleaving nên "chương trình đúng" qua test chỉ là bằng chứng yếu [C-S01-026]; in ra hay debugger có thể làm bug biến mất [C-S01-015]; memory consistency error có nguyên nhân phức tạp nên chỉ trình bày mức cần thiết để dùng happens-before [C-S01-027]. Báo cáo không trả lời được cách chứng minh hình thức một chương trình đồng thời là đúng, cũng không khuyến nghị mô hình nào nhanh nhất cho một workload cụ thể. [chưa xác minh: chưa đủ nguồn độc lập]
