# S12 — Lập lịch thời gian thực, priority inversion, starvation

<!-- drp-meta: profile=report kind=deep_dive -->

Hai nhánh trước mô tả cách Linux chia CPU theo weight và cách hệ nhiều nhân cân bằng tải; nhánh này chuyển sang chế độ mà chia đều không còn là mục tiêu: khi tác vụ có thời hạn hoặc độ ưu tiên tĩnh, thứ tự ưu tiên mới là hợp đồng. Nhưng hợp đồng đó có thể bị phá vỡ bởi chính tài nguyên mà các tác vụ chia sẻ, và đó là lý do một tác vụ ưu tiên cao có thể bị chặn bởi tác vụ ưu tiên thấp [C-S12-002].

## Câu hỏi của nhánh

Vì sao tác vụ ưu tiên cao có thể bị chặn bởi tác vụ ưu tiên thấp, và làm sao phân biệt chặn do đảo ngược ưu tiên với đói tài nguyên để chọn đúng cách chữa?

## Phân tích chi tiết

### Ưu tiên chỉ là lời hứa khi tập tác vụ đã qua kiểm tra khả lịch

Lập lịch thời gian thực là lớp chính sách hướng ràng buộc thời hạn: mỗi tác vụ được mô tả bằng WCET, thời hạn tương đối D và chu kỳ P, và hệ chỉ bảo đảm deadline khi admission control xác nhận tập tác vụ khả lịch dựa trên utilization, density hoặc điều kiện khả lịch của EDF [C-S12-001]. Điều này đặt ưu tiên vào đúng vị trí: đó là kết luận của một phép kiểm tra, không phải thuộc tính tự thân của tác vụ.

Linux hiện thực hóa ý tưởng đó thành nhiều tầng chính sách. SCHED_DEADLINE dùng EDF cộng CBS và đứng trên mọi policy khác; SCHED_FIFO và SCHED_RR dùng static priority 1-99 và luôn cao hơn SCHED_OTHER với nice -20..19; còn PI chỉ áp dụng khi mutex hoặc futex được yêu cầu protocol tương ứng [C-S12-020]. Vì vậy câu ưu tiên cao hơn không có nghĩa duy nhất: một tác vụ deadline có thể cao hơn tác vụ FIFO dù không có số ưu tiên tĩnh nào.

Ngay cả khi mọi ưu tiên đúng, tác vụ RT vẫn có thể chiếm CPU vô hạn và làm đói phần còn lại. Linux vì thế giới hạn băng thông RT mặc định còn 950000/1000000 µs mỗi chu kỳ một giây, giữ lại 5% CPU cho tác vụ không RT [C-S12-003]. Giới hạn này là một đánh đổi: nó bảo vệ hệ thống khỏi RT task chạy lỗi, nhưng RT task vượt hạn mức sẽ bị throttle và có thể trễ deadline; đặt runtime bằng -1 tắt giới hạn nhưng khôi phục rủi ro cũ [C-S12-012]. Khả năng thời gian thực của Linux cũng là kết quả tiến hóa dài: patchset realtime-preempt đi vào từ 2.6.18, PREEMPT_RT bật được không cần patch từ 6.12, và từ 6.13 nó là tùy chọn cấu hình thay vì một preemption model (as_of 2026-12) [C-S12-018]. Các tầng ưu tiên và hạn mức đó đã đủ chưa? Không, vì tài nguyên chia sẻ có thể vượt qua cả thứ tự ưu tiên lẫn hạn mức.

### Ba mức ưu tiên và một khóa: vì sao thời gian chờ không có cận

**Priority inversion** (đảo ngược ưu tiên) xảy ra khi tác vụ H ưu tiên cao bị chặn trên tài nguyên do tác vụ L ưu tiên thấp giữ, trong khi các tác vụ M ưu tiên trung bình chiếm CPU khiến L không thể chạy để nhả tài nguyên; H vì thế bị chặn gián tiếp bởi M chứ không phải bởi L [C-S12-002]. Cơ chế sâu hơn là mutex không thể bị preempt: H phải chờ chủ khóa nhả, nhưng nếu M liên tục chạy thì chủ khóa không được cấp CPU, nên thời gian chờ của H không có cận (unbounded priority inversion) [C-S12-005]. Đây là câu trả lời trực tiếp cho câu hỏi trung tâm: tác vụ ưu tiên thấp không chặn H lâu, chính tác vụ trung bình mới là bên kéo dài.

Mars Pathfinder năm 1997 là ca kiểm chứng thực tế. Tác vụ bc_dist ưu tiên cao bị chặn bởi tác vụ thời tiết ASI/MET ưu tiên thấp đang giữ mutex trong select(); các tác vụ ưu tiên trung bình chạy trước khiến watchdog reset tàu, và lỗi được sửa bằng cách bật priority inheritance cho mutex đó [C-S12-008]. Số liệu làm ca này cụ thể: bus chạy 8 Hz tức 0,125 s mỗi chu kỳ, bc_sched ưu tiên cao nhất kiểm tra bc_dist đã hoàn tất trong chu kỳ chưa và tuyên bố lỗi nếu chưa, và nhóm JPL mất dưới 18 giờ tái hiện lỗi trong lab trước khi xác định nguyên nhân [C-S12-009]. Nếu chỉ có hai mức ưu tiên, L sẽ chạy tới khi nhả khóa và thời gian chờ của H bị giới hạn bởi độ dài critical section; chính mức trung bình chen vào mới biến nó thành vô hạn [C-S12-005].

Hai chi tiết nữa mở rộng bức tranh. Nếu L đang chờ một khóa khác do tác vụ khác giữ, sự chặn kéo thành chuỗi: kernel phải duyệt chuỗi phụ thuộc, nâng ưu tiên mọi chủ khóa trên đường đi, và hạ ưu tiên khi waiter biến mất do timeout hoặc signal [C-S12-007]. Và vì waiter của rtmutex nằm trong cây RB-tree theo ưu tiên, chỉ waiter cao nhất được đưa vào cây pi_waiters của chủ khóa, nên có thể quan sát sự kiện rtmutex bằng tracepoint hoặc perf [C-S12-010]. Vậy giao thức nào khôi phục được thứ tự ưu tiên đó?

### Priority inheritance trả lại thứ tự ưu tiên, nhưng chỉ trong phạm vi ưu tiên tĩnh

Priority inheritance là câu trả lời trực tiếp: khi H chờ mutex do L giữ, L được nâng lên ưu tiên của H hoặc mức cao nhất trong các waiter cho tới khi nhả khóa, rồi trở về mức gốc [C-S12-006]. Kết hợp với lan truyền theo chuỗi và cơ chế deboost [C-S12-007], M không còn chen được vào giữa L và H, nên phần vô hạn của thời gian chờ bị cắt còn phần hữu hạn là độ dài critical section. Ý tưởng này có nền lý thuyết từ bài báo của Sha, Rajkumar và Lehoczky năm 1990 về các giao thức priority inheritance, và Mars Pathfinder 1997 là lần kiểm chứng thực tế của nó [C-S12-019].

Việc chọn giao thức phụ thuộc hai câu hỏi: khóa có được chia sẻ giữa các mức ưu tiên không, và ưu tiên có thay đổi động không. PTHREAD_PRIO_INHERIT phù hợp khi ưu tiên thay đổi động và khóa chia sẻ giữa các mức; PTHREAD_PRIO_PROTECT (ceiling) phù hợp khi biết trước trần ưu tiên của tài nguyên và muốn chặn inversion mà không phụ thuộc waiter; PTHREAD_PRIO_NONE khi khóa không bao giờ chia sẻ giữa các mức ưu tiên [C-S12-013]. Các hệ điều hành khác diễn đạt cùng ý tưởng theo cách riêng: Windows dùng AutoBoost theo dõi resource reservation và áp priority floor cho thread giữ critical section [C-S12-021], còn FreeBSD đặt realtime priority qua rtprio/rtprio_thread trong dải 0..31 với 0 cao nhất, thread realtime chỉ bị preempt bởi mức bằng hoặc cao hơn hay interrupt, dưới scheduler ULE từ 5.1 [C-S12-022].

Giới hạn của PI nằm ở chỗ nó gắn với ưu tiên tĩnh. SCHED_DEADLINE không dựa trên ưu tiên tĩnh nên không thể cho mượn ưu tiên, cần deadline inheritance; proxy execution, tức cho tác vụ bị chặn mượn toàn bộ scheduling context, là hướng thay thế đang phát triển [C-S12-011]. Đây cũng là vấn đề mở: deadline inheritance chưa trọn vẹn vì hạ tầng PI hiện gắn với dải ưu tiên tĩnh 0-99, với các hướng nghiên cứu gồm deadline inheritance và proxy execution [C-S12-023]. PI còn không giải quyết được câu hỏi thứ ba: đâu là dấu hiệu phân biệt khi hệ không tiến triển?

### Đói tài nguyên là bài toán lập lịch, không phải bài toán khóa

**Starvation** (đói tài nguyên) có định nghĩa khác hẳn: tiến trình sẵn sàng nhưng không bao giờ được chọn chạy. Cách chữa cổ điển là aging, tức tăng dần ưu tiên của tiến trình chờ lâu; đánh đổi là thời gian đáp ứng trung bình của tác vụ ưu tiên cao xấu đi, nên phải chọn tốc độ aging và trần ưu tiên hợp lý [C-S12-004]. Chính vì hai bệnh khác nhau mà chúng hay bị nhầm: starvation chữa bằng aging, còn inversion chữa bằng inheritance hoặc ceiling [C-S12-016]. Ví dụ lịch sử cho thấy mức độ cực đoan của starvation: máy IBM 7094 tắt năm 1973 vẫn còn một job ưu tiên thấp nộp từ 1967 trong hàng đợi, chờ sáu năm mà chưa từng được chạy [C-S12-017].

Trên hệ RT, starvation có dạng nguy hiểm hơn: một tác vụ RT chạy vòng lặp vô hạn có thể khóa toàn hệ trước khi kịp can thiệp. Hạn mức băng thông RT [C-S12-003] là lớp phòng vệ hệ thống, nhưng cần thêm RLIMIT_RTTIME, sched_rt_runtime_us hoặc cgroup RT cho từng tác vụ, và nên giữ một shell ưu tiên cao hơn để cứu hệ [C-S12-015].

Phát hiện trên hệ thật dựa vào cùng bộ công cụ với PI: tracepoint rtmutex hoặc perf cho thấy chuỗi chờ khóa [C-S12-010], còn đánh giá có nên bật PI mặc định trong RTOS hay không cần tracepoint rtmutex, perf hoặc wchan vì đó vẫn là tranh luận về chi phí hiệu năng [C-S12-024]. Dấu hiệu phân biệt rút ra từ định nghĩa [C-S12-016]: tác vụ bị chặn trên khóa do bên ưu tiên thấp giữ, trong khi tác vụ trung bình ngốn CPU, là inversion; tác vụ runnable mà không bao giờ được cấp CPU, không phụ thuộc khóa, là starvation.

## Cơ chế chi tiết

Ba tác vụ có ưu tiên khác nhau chia sẻ một khóa thì điều gì xảy ra? Tác vụ ưu tiên cao H chờ khóa do L giữ, nhưng mutex không thể bị preempt nên H phải chờ L nhả khóa; nếu M liên tục chạy thì L không được cấp CPU và H chờ vô hạn [C-S12-002][C-S12-005]. Mars Pathfinder là ca thật: bc_dist bị chặn bởi ASI/MET giữ mutex trong select(), các tác vụ trung bình chạy trước, watchdog reset tàu [C-S12-008].

Priority inheritance giải quyết phần nào của vấn đề? Khi H chờ khóa do L giữ, L được nâng lên mức ưu tiên của H hoặc cao nhất trong các waiter tới khi nhả khóa rồi trở về mức gốc [C-S12-006]; chuỗi nâng ưu tiên lan theo các khóa lồng nhau và được hạ khi waiter timeout hoặc signal [C-S12-007]. Nhờ đó M không chen được vào, nhưng PI không áp dụng cho SCHED_DEADLINE vì không có ưu tiên tĩnh để cho mượn [C-S12-011].

Làm sao phát hiện starvation trên hệ thống thật? Starvation là tác vụ sẵn sàng nhưng không bao giờ được chọn, khác với inversion là bị chặn trên tài nguyên [C-S12-016]; dấu hiệu gồm tác vụ runnable mãi không chạy, hoặc RT task chiếm CPU vô hạn, nên Linux giới hạn băng thông RT 950000/1000000 µs để giữ 5% CPU [C-S12-003] và khuyến nghị RLIMIT_RTTIME, sched_rt_runtime_us hay cgroup RT [C-S12-015]. Trên Linux có thể quan sát rtmutex bằng tracepoint hoặc perf [C-S12-010], và wchan/perf là công cụ để đánh giá PI trên hệ thật [C-S12-024].

## Bảng so sánh hoặc ma trận

Bảng: Ba giao thức khóa theo cơ chế chống đảo ngược ưu tiên và tình huống nên dùng.

| Tiêu chí | PTHREAD_PRIO_NONE | PTHREAD_PRIO_INHERIT | PTHREAD_PRIO_PROTECT |
|---|---|---|---|
| Cơ chế | Không đổi ưu tiên | Chủ khóa kế thừa ưu tiên waiter cao nhất [C-S12-006] | Chủ khóa chạy ở mức trần khai báo [C-S12-013] |
| Chống inversion | Không | Giới hạn thời gian chờ theo critical section [C-S12-005] | Chặn hẳn bằng trần ưu tiên cố định [C-S12-013] |
| Khi nào dùng | Khóa không chia sẻ giữa các mức ưu tiên [C-S12-013] | Ưu tiên thay đổi động [C-S12-013] | Biết trước trần ưu tiên của tài nguyên [C-S12-013] |
| Rủi ro chính | Inversion không cận [C-S12-005] | Chuỗi inheritance nhiều mắt xích [C-S12-007] | Trần quá cao lãng phí ưu tiên [C-S12-013] |

Tiêu chí quyết định là khóa có được chia sẻ giữa các mức ưu tiên hay không và ưu tiên có thay đổi động hay không: INHERIT khi cả hai đều đúng, PROTECT khi biết trần, NONE khi không chia sẻ [C-S12-013].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất là giả định sai về mặc định của hệ thống. PI không bật sẵn cho mọi mutex: phải yêu cầu PTHREAD_PRIO_INHERIT hoặc option của RTOS, và tắt PI vì hiệu năng cho khóa chia sẻ giữa RT và non-RT đúng là cấu hình gây sự cố Mars Pathfinder [C-S12-014]. Rủi ro thứ hai là để tác vụ RT chạy vòng lặp vô hạn mà không giới hạn, có thể khóa toàn hệ trước khi kịp can thiệp; cần RLIMIT_RTTIME, sched_rt_runtime_us hoặc cgroup RT và giữ một shell ưu tiên cao hơn [C-S12-015]. Rủi ro thứ ba là chẩn đoán nhầm: starvation và inversion có triệu chứng gần giống nhưng cách chữa khác hẳn, aging cho starvation còn inheritance hoặc ceiling cho inversion [C-S12-016]. Về chất lượng bằng chứng, nhiều claim dựa trên tài liệu T2/T3, số liệu Mars Pathfinder đến từ một nguồn T2 duy nhất [C-S12-009], còn trạng thái PREEMPT_RT chỉ là ảnh chụp as_of 2026-12 [C-S12-018]; các kết luận về hiệu năng PI vẫn cần đo trên hệ thật bằng tracepoint rtmutex, perf hoặc wchan [C-S12-024].

## Điều chỉnh nhận thức

Nhận thức dễ mắc trước nhánh này là priority inversion chỉ là chuyện tác vụ thấp giữ khóa. Bằng chứng cho thấy thời gian chờ không có cận vì tác vụ trung bình mới là bên chiếm CPU [C-S12-005], và PI chỉ giới hạn nó khi được yêu cầu tường minh [C-S12-014]. Nhận thức thứ hai cần sửa là deadline scheduling là thế giới khác của PI: SCHED_DEADLINE không có ưu tiên tĩnh để cho mượn [C-S12-011], và deadline inheritance vẫn chưa trọn vẹn [C-S12-023]. Cuối cùng, starvation không phải inversion [C-S12-016]. Câu hỏi vẫn mở: có nên bật PI mặc định trong RTOS không [C-S12-024], và proxy execution có thay được deadline inheritance không [C-S12-011] [C-S12-023].
