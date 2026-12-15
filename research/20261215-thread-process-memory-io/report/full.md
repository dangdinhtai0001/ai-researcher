# Thread, process, RAM/disk, CPU scheduling, context switch, virtual memory, I/O blocking vs non-blocking, quản lý bộ nhớ và vòng đời tài nguyên (rò rỉ, nghẽn khi tải tăng)

- **Run:** `20261215-thread-process-memory-io`
- **Phiên bản:** 1.0.0
- **Ngày:** 2026-12-15
- **Mục tiêu:** understand
- **Người học:** intermediate
- **Trong phạm vi:** (Cartographer đề xuất)
- **Ngoài phạm vi:** —

## Cách đọc tài liệu
Đọc theo thứ tự ở bảng lộ trình học. Mỗi chương gồm mục tiêu, tiền đề, trực giác, cơ chế, ví dụ, sai lầm thường gặp, tự kiểm tra và đọc thêm. Citation dạng `[C-Sxx-nnn]` trỏ tới claim trong hệ thống bằng chứng của run.

## Báo cáo hạn chế
# Báo cáo hạn chế — run `20261215-thread-process-memory-io`

Bản tài liệu 40 chương này đã qua S0–S6 nhưng còn các hạn chế dưới đây. Người đọc cần biết
trước khi dùng cho mục đích học tập hoặc ra quyết định.

## 1. QG-05 — Key claim chưa xác minh vượt ngưỡng (fail)

Ngưỡng: ≤ 5% key claim gắn nhãn. Thực đo: **10/142 = 7,0%** key claim có nhãn
**"chưa xác minh"** vì các nguồn hiện có chỉ đạt tier T3 (confidence 0.5–0.7, chưa đạt 0.8):

| Claim | Section | Confidence |
|---|---|---|
| C-S20-004 | S20 | 0.5 |
| C-S29-002 | S29 | 0.6 |
| C-S29-009 | S29 | 0.6 |
| C-S29-012 | S29 | 0.6 |
| C-S36-001 | S36 | 0.7 |
| C-S36-002 | S36 | 0.7 |
| C-S36-003 | S36 | 0.6 |
| C-S40-001 | S40 | 0.7 |
| C-S40-002 | S40 | 0.6 |
| C-S40-006 | S40 | 0.6 |

Các claim này được trình bày kèm nhãn "chưa xác minh" và lý do trong chương tương ứng.
Một vòng gap-fill (còn 2 vòng verification ngân sách) có thể nâng các nguồn T3 thành T1/T2
khi chạy tiếp.

## 2. Gap mở từ nghiên cứu

- `G-S40-001` (insufficient_sources): "phương pháp gated" chưa tìm được nguồn đáng tin
  trong ngân sách của section S40.
- 10 gap `low_confidence` tương ứng bảng trên (xem `gaps.yaml`).

Gap-fill đã được **hoãn** (ghi log `gap_fill_deferred`), không chạy vòng lặp S3–S4 bổ sung.

## 3. Quality gate chưa đo đầy đủ (delegated/partial)

- **QG-03** (phủ citation ngữ nghĩa): phần cấu trúc đạt qua `check_chapter.py` (100% key claim
  được trích, mọi citation tồn tại); phần mẫu ngữ nghĩa LLM chưa thực hiện.
- **QG-04** (liên kết URL): chưa kiểm HTTP thực tế cho 332 URL nguồn (cần network adapter).
- **QG-11** (chất lượng tự kiểm): mới kiểm hiện diện theo QG-09, chưa chấm chất lượng câu hỏi.
- **QG-14** (fidelity nguồn–claim): script mới kiểm subset truy vết; mẫu ≥ 20% key claim
  đối chiếu snapshot tại locator chưa thực hiện đầy đủ.

## 4. Chấm QG-12

Trung bình **4,49/5**, thấp nhất **4,0** (không chương nào < 3) → đạt ngưỡng, nhưng là đánh giá
một lần của Reviewer agent, chưa có nhiều lần chấm độc lập. Các điểm yếu nhất quán là thuật ngữ
chuyên ngành dùng tại chỗ chưa gloss (S09, S10, S11, S32, S36).

## 5. Khác

- 3 chương S17, S28, S30 đã được sửa vòng 1 vì QG-13; các chương khác giữ nguyên.
- Tài liệu không thay thế tư vấn chuyên môn cho quyết định vận hành production.

## Lộ trình học

| # | Chương | Tiền đề | Thời gian đọc |
|---|---|---|---|
| 1 | S01 — Chương trình, tiến trình và luồng: các mô hình thực thi | — | ~10 phút |
| 2 | S02 — Trạng thái và vòng đời tiến trình | S01 | ~9 phút |
| 3 | S03 — Process API: tạo, thay thế và thu hồi tiến trình | S02 | ~9 phút |
| 4 | S04 — Luồng và các mô hình ánh xạ luồng–nhân | S01 | ~9 phút |
| 5 | S05 — Dữ liệu kernel theo tiến trình và luồng | S04 | ~9 phút |
| 6 | S06 — Tạo, hủy và chờ luồng | S04 | ~9 phút |
| 7 | S07 — Khái niệm lập lịch CPU: workload và độ đo | S02 | ~9 phút |
| 8 | S08 — Các chính sách lập lịch cổ điển | S07 | ~9 phút |
| 9 | S09 — Lập lịch trên hệ nhiều nhân | S08 | ~9 phút |
| 10 | S10 — Chuyển ngữ cảnh: cơ chế và chi phí | S05, S08 | ~9 phút |
| 11 | S11 — Lập lịch thời gian thực, ưu tiên và starvation | S08 | ~10 phút |
| 12 | S12 — Race condition và nhu cầu mutual exclusion | S04 | ~10 phút |
| 13 | S13 — Khóa: spinlock, mutex và futex | S12 | ~10 phút |
| 14 | S14 — Biến điều kiện, semaphore và monitor | S13 | ~9 phút |
| 15 | S15 — Deadlock và các chiến lược xử lý | S13 | ~9 phút |
| 16 | S16 — Lỗi đồng thời thường gặp | S14, S15 | ~10 phút |
| 17 | S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ | S02 | ~10 phút |
| 18 | S18 — Cấp phát động và phân mảnh bộ nhớ | S17 | ~11 phút |
| 19 | S19 — Paging, bảng trang và TLB | S18 | ~10 phút |
| 20 | S20 — Demand paging và page fault | S19 | ~10 phút |
| 21 | S21 — Chính sách thay thế trang và working set | S20 | ~10 phút |
| 22 | S22 — Swapping, thrashing và quan hệ RAM–đĩa | S21 | ~10 phút |
| 23 | S23 — mmap, bộ nhớ chia sẻ và copy-on-write | S03, S19 | ~9 phút |
| 24 | S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous | S02 | ~9 phút |
| 25 | S25 — Chờ nhiều nguồn I/O: select, poll và epoll | S24 | ~10 phút |
| 26 | S26 — Interrupt, DMA và trình điều khiển thiết bị | S24 | ~9 phút |
| 27 | S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu | S26 | ~9 phút |
| 28 | S28 — Page cache, buffering và writeback | S27, S22 | ~10 phút |
| 29 | S29 — Chọn mô hình I/O theo tải: event loop và thread pool | S25, S10, S06, S14 | ~9 phút |
| 30 | S30 — Tài nguyên hệ thống và chủ sở hữu | S03, S06, S13, S17 | ~10 phút |
| 31 | S31 — Quy ước sở hữu và thứ tự giải phóng | S30, S06 | ~10 phút |
| 32 | S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết | S31 | ~10 phút |
| 33 | S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên | S32 | ~9 phút |
| 34 | S34 — Tắt máy chương trình an toàn và hủy tác vụ | S31, S29 | ~9 phút |
| 35 | S35 — Giới hạn tài nguyên, cgroup và backpressure | S30, S17, S22 | ~9 phút |
| 36 | S36 — Định luật Little, hàng đợi và đuôi độ trễ | S07 | ~10 phút |
| 37 | S37 — Nghẽn CPU và bão chuyển ngữ cảnh | S36, S10, S09 | ~10 phút |
| 38 | S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm | S36, S22 | ~9 phút |
| 39 | S39 — Nghẽn I/O và thundering herd | S36, S29, S13 | ~9 phút |
| 40 | S40 — Quy trình chẩn đoán tổng hợp và thiết kế | S37, S38, S39, S33, S35 | ~9 phút |

# S01 — Chương trình, tiến trình và luồng: các mô hình thực thi

## Mục tiêu học
- Phân biệt được chương trình, tiến trình và luồng theo đơn vị tài nguyên mà mỗi khái niệm sở hữu.
- Phân tích được vì sao trên Linux luồng và tiến trình cùng dựa trên một cơ chế tạo task nhưng khác nhau ở mức chia sẻ tài nguyên.
- Đánh giá được đánh đổi giữa mô hình nhiều tiến trình và nhiều luồng trong cùng một ứng dụng.

## Tiền đề
- Không có.

## Trực giác
Hãy hình dung một nhà máy. Bản vẽ kỹ thuật là chương trình: nó mô tả cách lắp ráp nhưng chưa tiêu tốn mét vuông đất nào. Khi nhà máy được xây và vận hành, ta có tiến trình: một thực thể chiếm mặt bằng riêng, có địa chỉ riêng và hàng rào riêng. Bên trong nhà máy là nhiều dây chuyền sản xuất: đó là các luồng. Các dây chuyền dùng chung nhà xưởng, kho nguyên liệu và hệ thống điện, tức heap, biến toàn cục và bảng file descriptor, nhưng mỗi dây chuyền có băng tải và người vận hành riêng, tức stack và thanh ghi. Một dây chuyền kẹt không nhất thiết làm cả nhà máy dừng, nhưng nếu nó kẹt trong khi đang giữ chìa khóa kho chung thì cả nhà máy có thể đứng. Hình ảnh này dẫn tới câu hỏi trung tâm của chương: tài nguyên nào thuộc về ai, và ai là đơn vị mà bộ lập lịch thực sự nhìn thấy. Khi trả lời được hai câu đó, mọi so sánh giữa tiến trình và luồng trở nên có hệ thống thay vì dựa vào trực giác mơ hồ.

## Cơ chế chi tiết

Ở mức định nghĩa, chương trình là hình ảnh thực thi tĩnh nằm trên đĩa; tiến trình là chương trình đang chạy với không gian địa chỉ riêng; luồng là đơn vị thực thi bên trong tiến trình. Các luồng chia sẻ bộ nhớ toàn cục và heap, nhưng mỗi luồng có stack và ngữ cảnh thanh ghi riêng [C-S01-001]. Đây không phải ba mức kế thừa mà là ba cách nhìn: một chương trình có thể sinh nhiều tiến trình, một tiến trình có thể chứa một hoặc nhiều luồng, và chính luồng mới là thứ thực thi lệnh. Hệ quả thực tiễn là khi nói về tài nguyên, câu hỏi đúng là tài nguyên đó gắn với tiến trình hay với luồng; khi nói về lập lịch, câu hỏi đúng là đơn vị nào được xếp hàng chờ CPU.

Trên Linux, ranh giới giữa tiến trình và luồng mỏng hơn nhiều giáo trình mô tả. Mỗi luồng là một task được tạo bằng `clone(2)`, và bộ lập lịch CFS lập lịch từng task như một scheduling entity chứ không lập lịch cả nhóm luồng như một đơn vị [C-S01-002]. Đơn vị lập lịch vì thế không phải tiến trình mà là task; hai luồng của cùng một tiến trình có thể chạy trên hai CPU khác nhau mà kernel không cần biết chúng thuộc cùng một chương trình.

Vì mỗi luồng là một task, Linux dùng một `task_struct` cho mỗi luồng. Các luồng trong cùng nhóm chia sẻ TGID, chính là giá trị `getpid()` trả về, trong khi mỗi luồng có TID riêng do `gettid()` trả về; giao diện `/proc/<pid>/task/<tid>` cho phép quan sát từng luồng [C-S01-003]. Hai khái niệm định danh cùng tồn tại: TGID trả lời câu hỏi thuộc tiến trình nào, TID trả lời câu hỏi là luồng nào. Đó là lý do một tiến trình đa luồng hiện ra như một cây thư mục trong `/proc`, và cũng là lý do các công cụ như `ps -L` phải in thêm cột LWP: nếu chỉ in PID, người đọc sẽ thấy một dòng duy nhất và bỏ lỡ các luồng bên trong.

Ở mức chuẩn POSIX, sự chia sẻ được quy định theo từng thuộc tính chứ không theo nhãn tiến trình hay luồng. Các thuộc tính process-wide mà mọi luồng chia sẻ gồm PID, parent PID, process group và session, terminal điều khiển, UID/GID, bảng file descriptor, signal dispositions, umask, thư mục làm việc và resource limits. Các thuộc tính per-thread gồm `pthread_t`, signal mask, errno, alternate signal stack, chính sách và độ ưu tiên lập lịch; trên Linux, capabilities và affinity cũng là per-thread [C-S01-004] (chưa xác minh: chỉ có một nguồn độc lập). Bảng phân loại này là công cụ thực dụng nhất khi gỡ lỗi: khi một thay đổi ở luồng này bất ngờ ảnh hưởng luồng khác, hãy tra xem thuộc tính đó nằm ở cột chia sẻ hay cột riêng.

Cơ chế chia sẻ đó được hiện thực bằng các cờ `clone`. `CLONE_VM` chia sẻ không gian địa chỉ, `CLONE_FILES` chia sẻ bảng file descriptor, `CLONE_SIGHAND` chia sẻ bảng signal handler, `CLONE_THREAD` đặt task vào cùng thread group, và các cờ `CLONE_NEW*` tạo namespace mới như PID, mount, network hay user cho tiến trình con [C-S01-005] (chưa xác minh: chỉ có một nguồn độc lập). Nhìn theo cách này, tiến trình và luồng không phải hai loại thực thể khác nhau mà là hai điểm trên cùng một phổ: một lần `clone` với đầy đủ cờ chia sẻ cho ta luồng, một lần `clone` không chia sẻ gì cho ta tiến trình độc lập kiểu truyền thống, và các tổ hợp ở giữa cho những mức chia sẻ tùy biến.

Một trục phân loại khác là ai nhìn thấy luồng. Luồng user-space do thư viện tự chuyển ngữ cảnh nên nhanh, nhưng kernel không thấy từng luồng: một luồng bị block trong system call chặn cả nhóm, và các luồng không chạy song song trên nhiều nhân. Với luồng kernel-space như NPTL 1:1 trên Linux, mỗi luồng là thực thể kernel lập lịch được nên chạy song song được, đổi lại chuyển ngữ cảnh tốn chi phí vào kernel [C-S01-011] (chưa xác minh: chỉ có một nguồn độc lập). Đánh đổi này là gốc rễ của nhiều quyết định thiết kế về sau, từ chọn thư viện luồng đến chọn runtime ngôn ngữ: thư viện muốn giữ chuyển ngữ cảnh ở user space, còn kernel muốn thấy đủ thông tin để lập lịch công bằng giữa các luồng.

Lịch sử Linux minh họa rõ quá trình tiến hóa đó. Trước 2.4, luồng chỉ là trường hợp đặc biệt của tiến trình và một luồng không thể `wait` cho con của luồng khác; LinuxThreads không chia sẻ PID đúng chuẩn POSIX; NPTL, từ glibc 2.3.2 và cần Linux 2.6, là mô hình 1:1 khớp POSIX hơn và dùng futex để đồng bộ [C-S01-010] (chưa xác minh: chỉ có một nguồn độc lập). Điểm đáng học không phải niên đại mà là áp lực thiết kế: chuẩn POSIX buộc mọi thứ trong một tiến trình phải chia sẻ một số định danh và thuộc tính, trong khi hiệu năng lại đòi hỏi đơn vị lập lịch mịn hơn.

Sự khác biệt về đơn vị tài nguyên dẫn trực tiếp đến đánh đổi khi thiết kế ứng dụng. Nhiều tiến trình có không gian địa chỉ riêng nên lỗi bộ nhớ được cô lập, nhưng trao đổi dữ liệu phải qua IPC như pipe; nhiều luồng chia sẻ heap và biến toàn cục nên trao đổi nhanh nhưng phải tự đồng bộ, và bộ nhớ của tiến trình con sau `fork` là bản sao tách biệt nên ghi ở con không thấy ở cha [C-S01-007] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, mô hình nhiều tiến trình mua sự cô lập bằng chi phí liên lạc, còn mô hình nhiều luồng mua tốc độ liên lạc bằng chi phí đồng bộ. Không có lựa chọn nào miễn phí: cái giá của cô lập là dữ liệu phải đi qua biên giới địa chỉ, còn cái giá của chia sẻ là mọi truy cập đồng thời phải được phối hợp.

Các vấn đề còn mở của mô hình thực thi vẫn xoay quanh chính các trục trên: chi phí bộ nhớ vì mỗi luồng cần stack riêng, chi phí chuyển ngữ cảnh khi số luồng tăng, sự phối hợp kernel-thư viện trong mô hình M:N với scheduler activations hoặc một kernel thread cho mỗi user thread, và tính tiện lợi của luồng so với lập trình hướng sự kiện hoặc máy trạng thái [C-S01-012] (chưa xác minh: chỉ có một nguồn độc lập). Đó là lý do các ngôn ngữ hiện đại vẫn thử nghiệm nhiều mô hình song song: không có một đáp án tối ưu cho mọi tải.

## Ví dụ

Ví dụ 1: đọc cấu trúc luồng từ /proc. Giả sử một tiến trình có TGID 1000 và ba luồng. Lệnh `ls /proc/1000/task` trả về ba thư mục con 1000, 1001, 1002, mỗi thư mục là TID của một luồng; `ps -L -p 1000` hiển thị ba dòng với cột LWP trùng các TID đó và NLWP bằng 3, còn ký tự `l` trong cột STAT đánh dấu tiến trình đa luồng dùng `CLONE_THREAD` [C-S01-006] (chưa xác minh: chỉ có một nguồn độc lập). Các con số ở đây chỉ là minh họa cách đọc; điều quan trọng là cùng một thực thể vừa có một danh tính nhóm (TGID) vừa có nhiều danh tính thành viên (TID). Cột LWP lặp lại TID vì mỗi dòng ps -L tương ứng đúng một luồng, còn NLWP là tổng số luồng của tiến trình; nhờ vậy chỉ một lệnh là đủ để biết tiến trình đang có bao nhiêu luồng và mỗi luồng mang định danh nào.

Ví dụ 2: fork trong chương trình đa luồng. Một chương trình bốn luồng, luồng thứ hai gọi `fork`. Trong tiến trình con chỉ còn luồng đã gọi `fork`, và luồng đó chỉ được gọi các hàm async-signal-safe cho tới khi gọi `execve`; `execve` thay toàn bộ hình ảnh bộ nhớ và hủy mọi luồng khác, nên mẫu fork rồi exec ngay là cách dùng an toàn [C-S01-008] (chưa xác minh: chỉ có một nguồn độc lập). Quy tắc này không phải hình thức: nó mô tả chính xác trạng thái hợp lệ duy nhất của con sau `fork` trong chương trình đa luồng. Nếu con cần làm nhiều việc trước khi exec, hãy làm chúng ở cha trước khi fork hoặc sau exec ở chương trình mới, thay vì chen vào cửa sổ hẹp giữa hai lời gọi.

## Sai lầm thường gặp
- Coi errno là biến chung giữa các luồng. Thực tế errno là per-thread nên không chia sẻ giữa các luồng, trong khi biến toàn cục và heap là chia sẻ; các thuộc tính như bảng file descriptor, signal dispositions và credentials lại dùng chung nên thay đổi ở một luồng ảnh hưởng cả tiến trình [C-S01-009] (chưa xác minh: chỉ có một nguồn độc lập).
- Kỳ vọng luồng user-space chạy song song trên nhiều nhân. Kernel không thấy từng luồng trong mô hình N:1, nên một system call blocking của một luồng chặn cả nhóm [C-S01-011] (chưa xác minh: chỉ có một nguồn độc lập).
- Gọi hàm không async-signal-safe giữa fork và exec. Sau `fork`, con chỉ còn một luồng và phải ở lại vùng hàm an toàn cho tới `execve` [C-S01-008] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: TGID và TID khác nhau ở điểm nào, và mỗi giá trị do hàm nào trả về?
2. Vận dụng: một dịch vụ cần cô lập lỗi bộ nhớ giữa các tác vụ nhưng vẫn muốn trao đổi dữ liệu lớn thường xuyên. Bạn chọn nhiều tiến trình hay nhiều luồng, và cái giá phải trả là gì?
3. Nhớ lại: nêu ba thuộc tính process-wide và ba thuộc tính per-thread theo POSIX.

## Đọc thêm
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
- clone(2) — https://man7.org/linux/man-pages/man2/clone.2.html
- MIT 6.1810 lecture notes về luồng — https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt
- proc_pid_task(5) — https://man7.org/linux/man-pages/man5/proc_pid_task.5.html


# S02 — Trạng thái và vòng đời tiến trình

## Mục tiêu học
- Mô tả được các trạng thái của tiến trình trên Linux và ý nghĩa của từng mã trong cột State.
- Phân tích được các chuyển đổi hợp lệ giữa runnable, running, sleeping, stopped và zombie.
- Áp dụng được mô hình trạng thái để chẩn đoán vì sao một tiến trình không chạy dù CPU còn trống.

## Tiền đề
- S01 — Chương trình, tiến trình và luồng: các mô hình thực thi: phân biệt tiến trình và luồng theo đơn vị tài nguyên và đơn vị lập lịch.

## Trực giác
Một tiến trình giống như nhân viên trong một tòa nhà công sở. Có người đang thực sự làm việc (running), có người đã sẵn sàng nhưng đang chờ được giao việc (runnable), có người tạm nghỉ vì đang chờ đồng nghiệp gửi tài liệu (sleeping), có người bị yêu cầu đứng yên để điều tra (stopped), và có người đã xong việc nhưng hồ sơ chưa được bàn giao nên vẫn còn treo tên trong danh sách (zombie). Điều quan trọng là các trạng thái này không phải nhãn trang trí: chúng quyết định ai được xếp vào hàng đợi lấy CPU và ai đang chờ một sự kiện. Khi hệ thống chậm, câu hỏi đầu tiên thường là: có bao nhiêu người thực sự sẵn sàng làm việc, và có bao nhiêu người đang treo ở trạng thái chờ.

## Cơ chế chi tiết

Trên Linux, trạng thái chuẩn của tiến trình gồm R (đang chạy hoặc sẵn sàng chạy), S (ngủ có thể đánh thức), D (ngủ không thể ngắt, thường chờ I/O), T/t (dừng bởi job control hoặc debugger), Z (zombie, đã kết thúc nhưng chưa được thu hồi) và X (dead); `/proc/<pid>/status` ghi trạng thái hiện tại ở trường State [C-S02-001]. Hai điều đáng chú ý trong bảng này. Thứ nhất, R gộp cả running lẫn runnable, nên từ một dòng State bằng R không thể biết tiến trình đang thực sự chiếm CPU hay chỉ đang chờ trong runqueue. Thứ hai, D khác S ở chỗ tín hiệu không thể ngắt nó, và Z không còn thực thi gì nhưng vẫn giữ một chỗ trong bảng process. Bảng mã này là ngôn ngữ chung giữa kernel, `ps` và người vận hành; đọc sai một mã là chẩn đoán sai hướng.

Vòng đời có thể hiểu qua hai hàng đợi. Khi một task trở nên runnable, nó được enqueue vào runqueue, nơi CFS dùng cây đỏ-đen sắp theo vruntime; khi không còn runnable thì dequeue. Các chuyển đổi chính gồm đánh thức khi sự kiện xảy ra, chiếm quyền ưu tiên khi có task thích hợp hơn, và block khi chờ I/O hoặc `wait()` [C-S02-003]. Cây đỏ-đen ở đây không phải chi tiết cài đặt vụn vặt: nó cho phép chọn task có vruntime nhỏ nhất trong thời gian logarit, đó chính là cách CFS xấp xỉ sự công bằng. Vì khóa sắp xếp là vruntime, thời điểm enqueue và dequeue quyết định thứ tự task được chọn; một chuyển trạng thái sai có thể làm sai cả thứ tự lập lịch chứ không chỉ sai một dòng thống kê.

xv6 minh họa cùng ý tưởng bằng mô hình tối giản hơn: các trạng thái RUNNING, RUNNABLE, SLEEPING, thêm ZOMBIE khi thoát, để scheduler biết xử lý ra sao và tránh chạy cùng một process trên hai CPU [C-S02-002] (chưa xác minh: chỉ có một nguồn độc lập). Trong xv6, `sleep()` đặt `p->state = SLEEPING` và nhường CPU, `wakeup(chan)` quét bảng process và đổi SLEEPING thành RUNNABLE, còn `yield()` đổi RUNNING thành RUNNABLE để scheduler chọn process khác [C-S02-004] (chưa xác minh: chỉ có một nguồn độc lập). Việc `wakeup` quét toàn bảng là lựa chọn đơn giản đổi lấy chi phí tuyến tính; kernel thật dùng cấu trúc dữ liệu tinh vi hơn nhưng ngữ nghĩa chuyển trạng thái vẫn tương tự.

Một ví dụ chuyển đổi cụ thể: gọi `read()` trên pipe rỗng. Luồng vào kernel, kiểm tra điều kiện dữ liệu, ngủ trên wait channel của pipe và nhường CPU; khi `pipewrite` ghi dữ liệu và gọi `wakeup`, luồng chuyển SLEEPING sang RUNNABLE và được xếp vào runqueue để trở lại user space với dữ liệu, còn vòng lặp quanh `sleep` phải kiểm tra lại điều kiện sau khi thức [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập). Chi tiết cuối cùng là bài học lớn: thức dậy không có nghĩa là điều kiện đã đúng, vì giữa lúc được đánh thức và lúc được chạy, một luồng khác có thể đã tiêu thụ dữ liệu.

Đánh đổi giữa runnable và sleeping là trọng tâm của thiết kế lập lịch. Giữ nhiều tác vụ runnable giúp CPU không nhàn rỗi nhưng tăng độ trễ mỗi tác vụ và chi phí chuyển ngữ cảnh; cho tác vụ ngủ giải phóng CPU cho việc khác nhưng nếu ngủ sai hoặc đánh thức trễ sẽ tăng latency. `schedstat` đo thời gian chạy, thời gian chờ runqueue và số timeslice để đánh giá đánh đổi này [C-S02-006] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, trạng thái không chỉ là thông tin mô tả mà còn là đầu vào của quyết định lập lịch: một tác vụ ở S không tranh CPU, một tác vụ ở R thì có. Vì vậy tối ưu hóa sai trạng thái ngủ có thể biến một hệ thống trông có vẻ nhàn rỗi thành hệ thống có độ trễ cao.

Hai trạng thái kết thúc cần phân biệt rõ. Bỏ qua zombie gây rò rỉ slot trong bảng process: tiến trình đã kết thúc nhưng cha chưa `wait` vẫn giữ PID, exit status và thông tin tài nguyên, có thể làm cạn bảng process; orphan, tức cha chết trước, được init hoặc subreaper gần nhất nhận nuôi và tự wait [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập). Zombie không tiêu CPU và không chiếm không gian địa chỉ, nhưng nó chiếm đúng thứ khan hiếm nhất trong một số hệ thống: một slot định danh.

Lịch sử giải thích vì sao bảng trạng thái Linux có nhiều mã đến vậy. Mô hình UNIX cổ điển xoay quanh running, runnable, sleeping, stopped và zombie; theo thời gian Linux bổ sung các mã chi tiết hơn như D cho uninterruptible sleep, I cho idle kernel thread, t cho tracing stop, cùng mô hình thread group, trong khi xv6 vẫn minh họa mô hình tối giản với `wakeup()` quét bảng process [C-S02-008] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi mã mới thường xuất phát từ một nhu cầu quan sát hoặc gỡ lỗi cụ thể chứ không phải từ một thiết kế tổng thể.

Vì luồng cũng là task, trạng thái có thể đọc ở hai mức. `/proc/<pid>/status` có trường State cho task đang được đọc, còn `/proc/<pid>/task/<tid>/status` báo trạng thái của từng luồng; `ps` phân biệt tiến trình và luồng bằng LWP/NLWP, và một tiến trình đa luồng có thể hiện Z nếu luồng chính đã thoát trong khi các luồng khác còn chạy [C-S02-009] (chưa xác minh: chỉ có một nguồn độc lập). Đây là cái bẫy quan sát điển hình: nhìn PID thấy Z và kết luận cả tiến trình đã chết, trong khi thực tế chỉ luồng chính đã thoát.

Các vấn đề còn mở cho thấy mô hình trạng thái chưa hoàn hảo. Dừng và tiếp tục luồng không có cơ chế chuẩn di động (các mã T/t chỉ quan sát được qua signal); các hệ điều hành khác nhau gán ý nghĩa khác cho cùng một mã (W không còn hợp lệ từ Linux 2.6); và trạng thái D không thể ngắt khiến `kill` không có hiệu lực ngay, vì kill chỉ đặt cờ để target tự thoát khi tới điểm an toàn, nên nó có thể tiếp tục chạy một lúc [C-S02-010] (chưa xác minh: chỉ có một nguồn độc lập).

## Ví dụ

Giả sử một tiến trình đơn luồng đọc từ một pipe chưa có dữ liệu. Trace quan sát được có dạng như sau. Ở thời điểm t0, tiến trình ở R vì đang chạy trong user space và gọi `read`. Ở t1, sau khi vào kernel và thấy pipe rỗng, nó ngủ trên wait channel của pipe: trạng thái chuyển sang S và CPU được nhường cho task khác. Ở t2, một tiến trình khác ghi vào pipe và gọi wakeup: trạng thái chuyển từ S sang R và task được đưa lại vào runqueue. Ở t3, scheduler chọn nó, kernel trả dữ liệu về user space. Toàn bộ chuỗi này khớp với mô tả trong [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập): ngủ khi điều kiện chưa thỏa, được đánh thức khi dữ liệu xuất hiện, và kiểm tra lại điều kiện sau khi thức.

Một trace thứ hai cho trạng thái kết thúc: giả sử tiến trình cha tạo con rồi không gọi `wait`. Khi con gọi `exit`, nó không biến mất ngay mà chuyển sang Z. `ps` vẫn hiển thị nó với mã Z và một PID cụ thể; slot trong bảng process vẫn bị giữ cho tới khi cha gọi `wait` hoặc chính cha kết thúc và orphan được init/subreaper nhận nuôi [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập). Nếu cứ lặp lại việc tạo con mà không wait, số zombie tăng dần và cuối cùng có thể làm cạn bảng process.

Ví dụ thứ ba minh họa khác biệt giữa quan sát theo tiến trình và theo luồng. Giả sử một tiến trình đa luồng có luồng chính gọi `pthread_exit` trong khi các luồng worker vẫn chạy. Đọc `/proc/<pid>/status` có thể thấy State bằng Z cho luồng chính, nhưng `/proc/<pid>/task/<tid>/status` của từng worker vẫn báo R hoặc S tùy hoạt động [C-S02-009] (chưa xác minh: chỉ có một nguồn độc lập). Kết luận rút ra: khi chẩn đoán, luôn xác định mình đang đọc trạng thái của task nào, và dùng `ps -L` để không bỏ lỡ các luồng còn sống.

## Sai lầm thường gặp
- Bỏ qua zombie vì cho rằng tiến trình đã kết thúc thì không còn ảnh hưởng. Thực tế zombie vẫn giữ slot bảng process, PID và exit status cho tới khi được wait [C-S02-007] (chưa xác minh: chỉ có một nguồn độc lập).
- Kiểm tra điều kiện trước khi ngủ nhưng không kiểm tra lại sau khi thức. Vòng lặp quanh sleep phải đánh giá lại điều kiện vì luồng khác có thể đã thay đổi trạng thái dữ liệu [C-S02-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Kỳ vọng `kill` dừng tiến trình ngay lập tức. Kill chỉ đặt cờ; target chỉ thoát khi tới điểm an toàn, và trạng thái D có thể trì hoãn việc đó [C-S02-010] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: kể tên các mã trạng thái Linux R, S, D, T/t, Z, X và ý nghĩa của từng mã.
2. Vận dụng: một tiến trình hiện S nhưng CPU gần như rảnh. Nó đang chờ gì, và bạn cần thêm thông tin nào để phân biệt chờ I/O với chờ một sự kiện nội bộ?
3. Nhớ lại: trong xv6, `sleep`, `wakeup` và `yield` thay đổi trường state như thế nào?

## Đọc thêm
- proc_pid_status(5) — https://man7.org/linux/man-pages/man5/proc_pid_status.5.html
- ps(1) — https://man7.org/linux/man-pages/man1/ps.1.html
- CFS scheduler design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- xv6 riscv book, chương scheduling — https://mit-pdos.github.io/xv6-riscv-book/sched.html
- MIT 6.1810 lecture notes về coordination — https://pdos.csail.mit.edu/6.1810/2026/lec/l-coordination.txt


# S03 — Process API: tạo, thay thế và thu hồi tiến trình

## Mục tiêu học
- Giải thích được ngữ nghĩa của `fork`, `execve` và `wait` trong vòng đời tiến trình.
- Phân tích được cơ chế copy-on-write khiến `fork` rẻ hơn so với việc chép toàn bộ bộ nhớ.
- Áp dụng được mẫu fork–exec–wait để tránh zombie và thu hồi tài nguyên đúng cách.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: mô tả các trạng thái và chuyển đổi hợp lệ, bao gồm trạng thái zombie.

## Trực giác
Hãy hình dung một văn phòng đang làm việc. `fork` giống như photocopy toàn bộ văn phòng trong nháy mắt: bản sao có đủ giấy tờ và đồ đạc, nhưng từ đó hai văn phòng độc lập, sửa bên này không thấy bên kia. `execve` giống như thuê lại đúng mặt bằng đó nhưng thay toàn bộ nhân sự và nội thất bằng một công ty mới: địa chỉ nhà vẫn thế, nhưng mọi thứ bên trong là chương trình khác. `wait` là thủ tục bàn giao khi công ty con đóng cửa: nếu không ai nhận biên lai, hồ sơ của nó vẫn treo ở quầy lễ tân. Ba thao tác này ghép thành một mô hình đơn giản nhưng đầy bẫy: tạo bản sao, thay nội dung, rồi thu hồi. Hiểu đúng từng bước là điều kiện để tránh cả rò rỉ tiến trình lẫn lỗi khó tái hiện trong chương trình đa luồng. Điểm tinh tế nhất là chi phí: bản photocopy chỉ thực sự tốn giấy khi có người bắt đầu viết lên đó, đúng như copy-on-write chỉ chép trang khi có ghi.

## Cơ chế chi tiết

Ba lời gọi chia nhau vòng đời của tiến trình. `fork` tạo tiến trình con là bản sao của cha; `execve` thay hình ảnh chương trình của tiến trình hiện tại bằng chương trình mới nhưng giữ nguyên PID; `wait`, `waitpid` và `waitid` chờ con đổi trạng thái và thu hồi tài nguyên của con đã kết thúc [C-S03-001]. Sự tách bạch này là một quyết định thiết kế UNIX: giữa `fork` và `execve`, tiến trình con có thể sửa bảng file descriptor, đổi thư mục làm việc, thiết lập pipe và redirection trước khi nạp chương trình mới. Nếu chỉ có một lời gọi gộp cả hai, những bước chuẩn bị đó sẽ phải đưa vào tham số, và API sẽ phình to.

`fork` không chép toàn bộ bộ nhớ của cha. Linux cài đặt nó bằng copy-on-write (xem chương S23): cha và con chia sẻ các trang vật lý được đánh dấu chỉ đọc; khi một bên ghi, page fault chép trang riêng cho bên đó. Chi phí ban đầu vì thế chỉ là sao bảng trang và tạo `task_struct` cho con, không phải chép dữ liệu [C-S03-002]. Đây là lý do `fork` vẫn dùng được trong các chương trình có không gian địa chỉ lớn: chi phí tỉ lệ với số trang được ghi sau đó, chứ không tỉ lệ với kích thước bộ nhớ được ánh xạ. Nhưng cũng chính vì chia sẻ trang mà ghi ở con không thấy ở cha, như đã nói ở chương S01. Mẫu fork–exec khai thác điểm này: nếu con gọi `execve` ngay, nó chưa ghi gì đáng kể, nên hầu như không có trang nào bị chép đôi.

Thu hồi tiến trình có ba biến thể với mức kiểm soát tăng dần. `wait` chờ bất kỳ con nào và tương đương `waitpid(-1, ...)`; `waitpid` chọn con theo PID hoặc process group và hỗ trợ `WNOHANG`, `WUNTRACED`, `WCONTINUED`; `waitid` dùng idtype như `P_PID`, `P_PGID`, `P_PIDFD`, `P_ALL`, trả thông tin chi tiết trong `siginfo_t` và có `WNOWAIT` để giữ con ở trạng thái waitable cho lần gọi sau [C-S03-007] (chưa xác minh: chỉ có một nguồn độc lập). Lựa chọn giữa chúng thường do nhu cầu quan sát quyết định: `waitpid` đủ cho shell và server thông thường, còn `waitid` hữu ích khi cần biết chính xác con đã dừng, tiếp tục hay thoát mà không tiêu thụ trạng thái đó.

Có hai cách viết mẫu tạo tiến trình. `fork` cộng `exec` linh hoạt vì mọi bước chuẩn bị giữa hai lời gọi đều làm được, nhưng phải chép bảng trang và trong chương trình đa luồng chỉ được gọi hàm async-signal-safe trước `exec`. `posix_spawn` gộp `fork` và `exec` với file action và attribute khai báo trước; từ glibc 2.24 nó dùng `clone(CLONE_VM|CLONE_VFORK)` nên nhẹ hơn cho trường hợp đơn giản, đổi lại chỉ hỗ trợ tập con chức năng và vẫn có thể thất bại sau khi đã trả về PID, khi con thoát với mã 127 [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập). Điểm cuối này quan trọng khi viết mã kiểm lỗi: PID trả về không đảm bảo chương trình con đã nạp thành công.

Thu hồi là nơi dễ mắc lỗi nhất. Quên `wait` sau khi con kết thúc để lại zombie giữ slot trong bảng process, PID và exit status; đặt `SIGCHLD` thành `SIG_IGN` hoặc dùng `SA_NOCLDWAIT` có thể tránh zombie, còn `system()` đã tự gọi `waitpid` nên không để lại zombie cho lệnh nó chạy [C-S03-005]. Điều này giải thích vì sao zombie thường xuất hiện ở các chương trình tự tay gọi `fork` mà quên xử lý tín hiệu hoặc quên `wait`: bản thân kernel không thể tự thu hồi exit status vì cha có thể cần đọc nó. Có ba chiến lược hợp lệ: wait đồng bộ ngay sau khi tạo con, xử lý `SIGCHLD` rồi wait trong handler hoặc vòng lặp, hoặc chủ động bỏ exit status bằng `SIG_IGN`/`SA_NOCLDWAIT` khi không cần. Mỗi chiến lược đổi một thứ lấy một thứ: wait đồng bộ đơn giản nhưng chặn cha, xử lý tín hiệu linh hoạt nhưng phức tạp, còn bỏ exit status nhẹ nhất nhưng mất thông tin chẩn đoán.

Việc xác định ai nhận nuôi orphan là một câu hỏi khó hơn tưởng tượng. Các vấn đề còn mở của việc thu hồi tiến trình gồm việc xác định ai nhận nuôi orphan, có thể là init, subreaper gần nhất, hay init của PID namespace cha, và việc PID namespace làm phức tạp quan sát và thu hồi vì một tiến trình có nhiều PID và không thể quay lại namespace cha. Subreaper, có từ Linux 3.4, giúp framework quản lý phiên nhưng không được con thừa kế qua `fork` [C-S03-008] (chưa xác minh: chỉ có một nguồn độc lập). Hệ quả thực tế: một container runtime muốn làm subreaper phải tự đăng ký ở đúng tiến trình, không thể dựa vào việc con cái sẽ tự thừa hưởng vai trò đó. Tương tự, khi gỡ lỗi một tiến trình bên trong container, PID nhìn thấy từ trong namespace khác với PID nhìn thấy từ ngoài, nên mọi so sánh PID giữa hai ngữ cảnh đều phải quy đổi trước.

Lịch sử của API này cho thấy nó tiến hóa từng phần. API tiến trình UNIX hình thành từ V6/V7, với `execve` chuẩn hóa cách kết thúc danh sách tham số và `fork`/`wait` được POSIX.1-1988 chuẩn hóa; `waitid` xuất hiện trên Linux từ 2.6.9; còn `vfork` từ 3.0BSD/4.3BSD dần bị POSIX.1-2008 loại bỏ để nhường chỗ cho `posix_spawn`, ra đời từ nhu cầu của hệ thống nhúng không MMU [C-S03-006] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi bổ sung phản ánh một môi trường mới: máy không MMU cần cách tạo tiến trình không đụng bảng trang, còn hệ thống hiện đại cần API quan sát chi tiết hơn.

## Ví dụ

Shell là ví dụ đầy đủ nhất của mẫu fork–exec–wait. Giả sử người dùng gõ một lệnh. Shell gọi `fork`; tiến trình con thiết lập redirection hoặc pipe rồi gọi `execve` chương trình lệnh; tiến trình cha dùng `waitpid` để lấy exit status [C-S03-003] (chưa xác minh: chỉ có một nguồn độc lập). xv6 minh họa cùng chuỗi này khi `init`/`sh` gọi `fork` và `exec` cho từng lệnh, còn `system(3)` đóng gói đúng mẫu `fork` cộng `execl("/bin/sh", "-c")` cộng `waitpid`. Trace khái niệm gồm bốn mốc: cha ở R gọi fork, con được tạo ở R, con gọi execve và nạp chương trình mới, cha gọi waitpid và có thể chuyển sang S cho tới khi con thoát. Nếu cha không wait, con sau khi thoát chuyển sang Z và giữ slot cho tới khi được thu hồi [C-S03-005].

Một ví dụ về bẫy `posix_spawn`: gọi `posix_spawn` với đường dẫn không tồn tại. Hàm có thể trả về 0 và một PID hợp lệ, nhưng chương trình con thất bại khi `exec` và thoát với mã 127 [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập). Người viết mã chỉ kiểm tra giá trị trả về sẽ tưởng lệnh đã chạy thành công. Cách đúng là vẫn phải `waitpid` và kiểm tra exit status, đúng như với `fork` cộng `exec`.

Một ví dụ về `waitid` với `WNOWAIT`: giả sử một supervisor muốn ghi log trạng thái con trước khi thu hồi nó. Với `waitid(P_PID, pid, &info, WEXITED | WNOWAIT)`, nó đọc được thông tin trong `siginfo_t` mà con vẫn ở trạng thái waitable; lần gọi sau không có `WNOWAIT` mới thực sự thu hồi [C-S03-007] (chưa xác minh: chỉ có một nguồn độc lập). Đây là khác biệt ngữ nghĩa quan trọng so với `waitpid`: đọc trạng thái và tiêu thụ trạng thái có thể tách rời.

## Sai lầm thường gặp
- Quên `wait` sau khi con kết thúc. Zombie giữ slot bảng process, PID và exit status; đặt `SIGCHLD` thành `SIG_IGN` hoặc dùng `SA_NOCLDWAIT` nếu không cần exit status [C-S03-005].
- Gọi hàm không async-signal-safe giữa `fork` và `exec` trong chương trình đa luồng. Chỉ các hàm async-signal-safe là hợp lệ trước khi `exec` [C-S03-004] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng subreaper được con thừa kế. Nó không thừa kế qua `fork`, nên vai trò nhận nuôi orphan phải được thiết lập ở đúng tiến trình [C-S03-008] (chưa xác minh: chỉ có một nguồn độc lập).
- Bám vào `vfork` vì nghĩ nó nhanh hơn. `vfork` đã bị POSIX.1-2008 loại bỏ để nhường chỗ cho `posix_spawn`; mã mới nên dùng API được chuẩn hóa thay vì phụ thuộc hành vi cũ [C-S03-006] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: `fork`, `execve` và `waitpid` mỗi lời gọi thay đổi điều gì trong vòng đời tiến trình?
2. Vận dụng: một server tạo tiến trình con cho mỗi kết nối nhưng không wait. Sau vài giờ nó báo lỗi không tạo được tiến trình mới. Nguyên nhân nhiều khả năng nhất là gì, và hai cách khắc phục?
3. Vận dụng: bạn cần chạy một lệnh trong chương trình đa luồng mà không muốn lo các vấn đề sau `fork`. Bạn chọn API nào, và vẫn phải kiểm tra điều gì sau khi nó trả về?

## Đọc thêm
- fork(2) — https://man7.org/linux/man-pages/man2/fork.2.html
- execve(2) — https://man7.org/linux/man-pages/man2/execve.2.html
- wait(2) — https://man7.org/linux/man-pages/man2/wait.2.html
- posix_spawn(3) — https://man7.org/linux/man-pages/man3/posix_spawn.3.html
- pid_namespaces(7) — https://man7.org/linux/man-pages/man7/pid_namespaces.7.html


# S04 — Luồng và các mô hình ánh xạ luồng–nhân

## Mục tiêu học
- Phân biệt được ba mô hình ánh xạ 1:1, N:1 và M:N theo số luồng người dùng trên mỗi luồng kernel.
- Giải thích được cách runtime user-space phối hợp với kernel khi một tác vụ bị block.
- Đánh giá được đánh đổi về khả năng song song, chi phí bộ nhớ và độ phức tạp giữa các mô hình.

## Tiền đề
- S01 — Chương trình, tiến trình và luồng: các mô hình thực thi: phân biệt luồng user-space và kernel-space cùng đơn vị lập lịch.

## Trực giác
Hãy hình dung một quán cà phê. Mô hình 1:1 là mỗi khách có một nhân viên phục vụ riêng: phục vụ nhanh, không ai phải chờ ai, nhưng thuê đủ nhân viên cho hàng nghìn khách thì tốn kém. Mô hình N:1 là chỉ một nhân viên phục vụ tất cả khách: chi phí thấp và chuyển khách rất nhanh, nhưng nếu một khách chờ pha cà phê thì cả quán đứng. Mô hình M:N là một đội nhân viên phục vụ nhiều khách, có điều phối viên chia việc: vừa tiết kiệm nhân viên, vừa phục vụ được nhiều khách cùng lúc, nhưng điều phối viên phải giỏi và việc chuyển giao phải đúng. Ba mô hình không khác nhau ở chỗ luồng có tồn tại hay không, mà ở chỗ ai quyết định luồng nào được chạy tiếp: kernel, thư viện, hay cả hai phối hợp.

## Cơ chế chi tiết

Ba mô hình ánh xạ được định nghĩa theo số luồng kernel tương ứng. Mô hình 1:1 ánh xạ mỗi luồng người dùng lên một luồng kernel, như NPTL của Linux; N:1 ánh xạ nhiều luồng người dùng lên một luồng kernel, như green thread hay luồng user-space thuần; M:N ánh xạ M luồng người dùng lên N luồng kernel do runtime user-space lập lịch, như Java virtual thread dùng carrier thread hay Go goroutine multiplex trên OS thread [C-S04-001]. Điểm mấu chốt nằm ở chữ do ai lập lịch: trong 1:1 và N:1 chỉ có một bộ lập lịch quyết định, còn M:N có hai tầng lập lịch chồng lên nhau, một ở runtime và một ở kernel.

Tầng thứ hai tồn tại để giải quyết bài toán block. Khi một goroutine hoặc luồng ảo bị block, runtime user-space gỡ nó khỏi luồng OS và đưa tác vụ khác vào chạy trên luồng OS đó: Go chuyển các coroutine khác sang thread runnable, Java chuyển carrier thread sang virtual thread khác. Nhờ vậy ít carrier thread vẫn phục vụ nhiều tác vụ. Nhưng một system call chặn thật vẫn chiếm một thread OS cho tới khi hoàn tất, và asyncio khuyến nghị đẩy việc blocking sang thread riêng [C-S04-002]. Đây là giới hạn cơ bản của M:N: runtime có thể che giấu blocking ở mức ngôn ngữ, nhưng không thể che giấu một lời gọi hệ thống đang chặn thật.

Ba hệ sinh thái minh họa ba điểm trên phổ. Linux/NPTL dùng 1:1, mỗi luồng là thực thể kernel lập lịch với TID riêng; Go dùng goroutine theo mô hình M:N với stack khởi đầu vài KB có thể tăng giảm động; Java 21 có platform thread 1:1 và virtual thread do JVM lập lịch trên ít carrier thread, mặc định song song bằng số CPU và pool tối đa 256 [C-S04-003] (chưa xác minh: chỉ có một nguồn độc lập). Con số 256 đáng chú ý: nó cho thấy virtual thread không nhằm thay thế hoàn toàn platform thread mà nhằm giảm chi phí cho các tác vụ chờ I/O, trong khi carrier vẫn là nguồn song song thật.

Đánh đổi giữa các mô hình là đánh đổi giữa tiện lợi và kiểm soát. M:N cho phép hàng trăm nghìn tác vụ nhẹ và che giấu blocking I/O, nhưng runtime phải tự quản lý stack, lập lịch, phối hợp syscall và tranh chấp khi nhiều tác vụ cùng chạy; 1:1 đơn giản và tận dụng bộ lập lịch kernel, vốn lập lịch theo từng thread với chính sách và nice riêng, nhưng mỗi thread tốn stack lớn và tài nguyên kernel [C-S04-004] (chưa xác minh: chỉ có một nguồn độc lập). Nói cách khác, M:N chuyển độ phức tạp từ kernel sang runtime ngôn ngữ, còn 1:1 chuyển độ phức tạp từ runtime sang người viết ứng dụng và kernel. Không có mô hình nào miễn nhiễm với tranh chấp: M:N có tranh chấp ở tầng runtime, 1:1 có tranh chấp ở tầng kernel, và cả hai đều phải đối mặt với dữ liệu chia sẻ ở tầng ứng dụng.

Một trục so sánh khác là coroutine so với kernel thread. Coroutine là tác vụ user-space do runtime lập lịch hợp tác, chỉ chuyển khi yield hoặc await, stack nhỏ và chuyển nhanh; kernel thread là thực thể do OS lập lịch, có thể bị preempt, stack lớn hơn và chuyển ngữ cảnh đắt hơn nhưng tận dụng nhiều CPU và xử lý syscall blocking tự động. Go gọi goroutine là lightweight thread do runtime quản lý với stack tăng theo nhu cầu, còn asyncio Task minh họa coroutine hợp tác trên một event loop chạy từng Task một [C-S04-007] (chưa xác minh: chỉ có một nguồn độc lập). Sự khác biệt cốt lõi là preemption: kernel thread có thể bị lấy CPU bất cứ lúc nào, coroutine chỉ nhường khi nó chủ động.

Lịch sử của các mô hình là một vòng lặp. Green thread và luồng user-space thuần theo mô hình N:1 nhường chỗ cho luồng kernel 1:1 qua LinuxThreads rồi NPTL; sau đó các runtime ngôn ngữ quay lại M:N ở mức ngôn ngữ với Go goroutine và Java virtual thread, nhằm giảm chi phí mỗi tác vụ trong khi vẫn dùng được nhiều nhân [C-S04-006] (chưa xác minh: chỉ có một nguồn độc lập). Điều đã thay đổi không phải ý tưởng M:N mà là ngữ cảnh: runtime ngôn ngữ hiện đại có đủ thông tin về tác vụ và đủ khả năng phối hợp với kernel để làm M:N an toàn hơn thời green thread. Vòng lặp này cũng nhắc rằng không có mô hình nào thắng vĩnh viễn; mỗi thế hệ chọn điểm cân bằng theo chi phí phần cứng và nhu cầu tải.

Hủy tác vụ là nơi mô hình N:1 phơi bày điểm yếu. Trong mô hình N:1, một luồng người dùng gọi thao tác chặn mà không có cancellation point, hoặc giữ lock khi bị hủy, có thể treo cả nhóm: hủy kiểu deferred chỉ xảy ra ở cancellation point, `pthread_cancel` không tự giải phóng mutex đang giữ, NPTL dùng tín hiệu thời gian thực cho hủy, và Java đã bỏ `Thread.stop`/`suspend` vì không an toàn. xv6 cho thấy `kill()` chỉ đặt cờ để target tự thoát ở điểm an toàn chứ không hủy tức thì [C-S04-005] (chưa xác minh: chỉ có một nguồn độc lập). Bài học chung: hủy không phải là xóa, mà là yêu cầu hợp tác; mọi mô hình đều phải định nghĩa điểm hợp tác đó.

Các vấn đề còn mở tập trung ở hai chỗ. Stack nhỏ để có nhiều tác vụ nhưng dễ tràn: Go phải tăng giảm stack động, còn virtual thread của Java không phù hợp tác vụ CPU-bound dài. Và syscall blocking có thể giữ carrier thread. Structured concurrency với TaskGroup và timeout đang được chuẩn hóa để hủy và chờ tác vụ con an toàn hơn [C-S04-008] (chưa xác minh: chỉ có một nguồn độc lập). Đây là hướng đi đáng theo dõi: thay vì để lập trình viên tự quản lý vòng đời tác vụ, thư viện và ngôn ngữ dần đảm bảo rằng tác vụ con luôn được chờ hoặc hủy trước khi tác vụ cha kết thúc.

## Ví dụ

Giả sử một dịch vụ mạng phục vụ 10.000 kết nối đồng thời, mỗi kết nối chủ yếu chờ I/O. Với mô hình 1:1 kiểu NPTL, cần 10.000 luồng kernel, mỗi luồng có stack lớn và một mục trong bảng task; chi phí bộ nhớ và lập lịch tăng theo số kết nối. Với Go goroutine hoặc Java virtual thread, runtime ánh xạ 10.000 tác vụ lên một số nhỏ carrier thread, mặc định xấp xỉ số CPU; khi một tác vụ chờ I/O, runtime gỡ nó và đưa tác vụ khác vào carrier [C-S04-002]. Con số 10.000 ở đây chỉ là kịch bản minh họa; điều được claim hỗ trợ là quan hệ nhiều tác vụ trên ít carrier thread, không phải một ngưỡng cụ thể nào.

Trace khái niệm cho một tác vụ bị block: ở t0, virtual thread V1 chạy trên carrier C1 và gọi một thao tác I/O. Ở t1, runtime gỡ V1 khỏi C1 và đưa V2 vào C1. Ở t2, I/O hoàn tất và V1 trở lại hàng đợi runnable của runtime. Ở t3, V1 được gán lại cho một carrier trống. Nếu thay I/O không chặn bằng một system call chặn thật, bước t1 không xảy ra: C1 bị giữ cho tới khi syscall trả về, đúng như [C-S04-002] mô tả. Đó là lý do các runtime phải phân biệt I/O có thể nhường với syscall chặn. Cũng từ trace này thấy vì sao số carrier thread mặc định thường gắn với số CPU: carrier là nơi thực thi thật, còn virtual thread chỉ là công việc được xếp lên đó.

## Sai lầm thường gặp
- Mặc định M:N luôn song song hơn 1:1. Số carrier thread mặc định thường bằng số CPU, nên M:N không tạo thêm nhân; nó chủ yếu giảm chi phí cho tác vụ chờ [C-S04-003] (chưa xác minh: chỉ có một nguồn độc lập).
- Dùng virtual thread cho tác vụ CPU-bound dài. Chúng không phù hợp với loại tải đó, vì lợi ích nằm ở chỗ che giấu thời gian chờ [C-S04-008] (chưa xác minh: chỉ có một nguồn độc lập).
- Hủy luồng đang giữ lock mà không có cơ chế giải phóng. `pthread_cancel` không tự giải phóng mutex, và hủy deferred chỉ xảy ra ở cancellation point [C-S04-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng một system call blocking không chiếm OS thread. Nó vẫn chiếm cho tới khi hoàn tất, bất kể runtime có bao nhiêu tác vụ khác [C-S04-002].

## Tự kiểm tra
1. Nhớ lại: định nghĩa 1:1, N:1 và M:N theo số luồng người dùng trên mỗi luồng kernel, kèm một ví dụ cho mỗi mô hình.
2. Vận dụng: một dịch vụ có 5.000 tác vụ chờ mạng và 8 CPU. Bạn chọn M:N hay 1:1, và yếu tố nào trong tính chất công việc quyết định lựa chọn?
3. Vận dụng: một virtual thread gọi API không có cancellation point và giữ lock. Điều gì có thể xảy ra khi bạn cố hủy nó, và bạn nên thiết kế lại chỗ nào?

## Đọc thêm
- pthreads(7) — https://man7.org/linux/man-pages/man7/pthreads.7.html
- Go FAQ về goroutine — https://go.dev/doc/faq
- Java 21 Thread API (virtual thread) — https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Thread.html
- asyncio Task — https://docs.python.org/3/library/asyncio-task.html
- nptl(7) — https://man7.org/linux/man-pages/man7/nptl.7.html
- sched(7) — https://man7.org/linux/man-pages/man7/sched.7.html


# S05 — Dữ liệu kernel theo tiến trình và luồng

## Mục tiêu học
- Mô tả được vai trò và nội dung của PCB, TCB cùng bảng ánh xạ tài nguyên dùng chung.
- Phân tích được cách Linux gộp PCB và TCB vào `task_struct` với các con trỏ tới tài nguyên chia sẻ.
- Đánh giá được đánh đổi giữa tách TCB khỏi PCB và gộp chúng, cùng các bẫy khi đọc trạng thái luồng.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: so sánh 1:1, N:1 và M:N theo khả năng song song và chi phí.

## Trực giác
Hãy hình dung một công ty có nhiều nhân viên. Khối điều khiển tiến trình, viết tắt là **PCB**, giống như hồ sơ pháp lý của công ty: mã số thuế, địa chỉ, tài khoản ngân hàng, danh sách tài sản. Khối điều khiển luồng, viết tắt là **TCB**, giống như hồ sơ cá nhân của từng nhân viên: lịch làm việc, kỹ năng, ngăn kéo riêng. Trong một mô hình lý tưởng, công ty có một hồ sơ pháp lý và mỗi nhân viên có một hồ sơ cá nhân trỏ về hồ sơ công ty. Nhưng Linux chọn cách khác: mỗi nhân viên có một hồ sơ riêng đầy đủ, trong đó các trường về công ty được chia sẻ qua con trỏ tới cùng một đối tượng. Hình ảnh này giải thích vì sao cùng một thao tác có thể ảnh hưởng một người hoặc cả công ty: tất cả phụ thuộc hồ sơ đó ghi trực tiếp dữ liệu hay chỉ trỏ tới một hồ sơ chung.

## Cơ chế chi tiết

Ở mức khái niệm, PCB chứa thông tin mức tiến trình như định danh, trạng thái, thông tin lập lịch, ngữ cảnh CPU, ngữ cảnh bộ nhớ, tài nguyên I/O, thống kê và thông tin bảo mật; TCB chứa ngữ cảnh thực thi riêng của luồng như thanh ghi, stack, signal mask, errno. Trong Linux, cả hai vai trò nằm trong `task_struct`, với các trường như `se.vruntime` cho lập lịch, `mm`, `files`, `signal`, và các trường Tgid/Pid/State; còn `struct proc` của xv6 gộp chúng với trapframe, context, kstack, state, lock và page table [C-S05-001]. Việc gộp không có nghĩa là mọi trường đều riêng cho từng luồng: nhiều trường trong `task_struct` chỉ là con trỏ tới cấu trúc dùng chung. Cách phân loại hữu ích là chia trường thành ba nhóm: dữ liệu thực thi riêng như thanh ghi và stack, dữ liệu nhóm chia sẻ như không gian địa chỉ và bảng file descriptor, và dữ liệu kernel quản lý như trạng thái lập lịch và thống kê.

Đó là điểm cốt lõi của mô hình dữ liệu Linux. Linux không có bảng liên kết kiểu PCB trỏ tới danh sách TCB: mỗi luồng là một `task_struct`, các `task_struct` trong cùng thread group liên kết qua TGID/TID, chia sẻ tài nguyên bằng con trỏ như `mm_struct`, `files_struct`, `signal_struct`, `nsproxy`, và mỗi task có mặt trong bảng task cùng các namespace mà nó tham gia [C-S05-002]. Nói cách khác, quan hệ tiến trình–luồng không phải quan hệ cha–con chứa đựng mà là quan hệ các sibling cùng trỏ tới những tài nguyên chung, với TGID làm khóa nhóm. Hệ quả là tạo luồng và tạo tiến trình dùng chung một cơ chế `clone`, chỉ khác bộ cờ; đó là lý do mô hình dữ liệu kernel không cần hai loại thực thể riêng.

Từ user space, mô hình đó quan sát được qua `/proc`. Có thể liệt kê luồng của một tiến trình bằng `ls /proc/<pid>/task`, mỗi thư mục con là một TID; đọc `/proc/<pid>/task/<tid>/status` cho từng luồng với các trường Tgid, Pid, State, Threads; và dùng `ps -L` để thấy cột LWP/NLWP. Thư mục task không còn nội dung nếu luồng chính đã kết thúc [C-S05-003] (chưa xác minh: chỉ có một nguồn độc lập). Giao diện này phản ánh trung thực cấu trúc bên dưới: mỗi thư mục con là một task, và các trường trong status cho biết task đó thuộc nhóm nào.

Việc tách TCB khỏi PCB hay gộp lại là một đánh đổi thật. Tách cho phép lập lịch độc lập từng luồng, tận dụng nhiều CPU và phục vụ mô hình M:N, nhưng phải giữ nhất quán dữ liệu chia sẻ như credentials, signal, file descriptor và tốn chi phí đồng bộ; gộp như xv6 đơn giản và ít tranh chấp nhưng mỗi process chỉ có một luồng user cộng một luồng kernel và không chạy song song nhiều luồng user trong cùng process [C-S05-004] (chưa xác minh: chỉ có một nguồn độc lập). Linux chọn điểm giữa: một cấu trúc duy nhất cho mỗi task, nhưng tách phần chia sẻ ra thành các đối tượng riêng được tham chiếu bằng con trỏ. Điểm giữa này không miễn phí: mỗi lần đọc một trường chia sẻ, kernel phải đi qua con trỏ, và mỗi lần thay đổi phải nghĩ tới các task khác đang nhìn cùng đối tượng.

Sự chia sẻ đó tạo ra những cái bẫy tinh vi khi đọc trạng thái. Lỗi phổ biến là tưởng errno chia sẻ giữa các luồng, trong khi errno là thread-local, hoặc đọc errno sau khi đã gọi hàm khác làm nó thay đổi. Một lỗi khác là tưởng credential và nice là thuộc tính per-process, trong khi kernel Linux giữ chúng per-thread: NPTL phải đồng bộ `setuid` cho mọi luồng bằng tín hiệu, và nice cũng theo từng thread dù POSIX nói per-process. Cuối cùng, bảng file descriptor, signal dispositions, umask và thư mục làm việc là chia sẻ, nên thao tác ở một luồng ảnh hưởng tất cả [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập). Ba nhóm này thường bị nhầm lẫn với nhau vì cùng nằm trong một `task_struct` nhưng có mức chia sẻ khác nhau.

Lịch sử của `task_struct` giải thích vì sao cấu trúc hiện tại phức tạp. Nó tiến hóa từ mô hình bảng process cố định kiểu UNIX/xv6 sang cấu trúc liên kết động, thêm con trỏ tới tài nguyên chia sẻ của thread group như `mm`, `files`, `signal`, namespace, thêm scheduling entity cho CFS/EEVDF, và các namespace; xv6 với mảng `proc[NPROC]` và các trường cốt lõi vẫn là phiên bản thu nhỏ minh họa cùng ý tưởng [C-S05-006] (chưa xác minh: chỉ có một nguồn độc lập). Mỗi lần kernel cần một khái niệm mới, nó thường thêm một con trỏ hoặc một namespace thay vì tạo cấu trúc song song, và đó là nguồn gốc của độ phức tạp hiện nay. Hệ quả cho người đọc kernel là phải phân biệt trường nào là dữ liệu thật, trường nào là con trỏ tới đối tượng chia sẻ, và trường nào chỉ là cache thống kê.

So sánh trực tiếp Linux và xv6 làm rõ hai triết lý. Linux dùng `task_struct` cho mọi luồng với thread group chia sẻ tài nguyên qua con trỏ, cho phép đa luồng trong một tiến trình; xv6 dùng `struct proc` tĩnh trong mảng `proc[NPROC]`, mỗi process có một user thread và một kernel thread, chuyển ngữ cảnh qua scheduler thread và không hỗ trợ nhiều user-space thread trong một process [C-S05-007] (chưa xác minh: chỉ có một nguồn độc lập). xv6 không phải bản Linux thu nhỏ: nó là một lựa chọn thiết kế khác, tối ưu cho khả năng đọc hiểu thay vì cho khả năng mở rộng.

Các vấn đề còn mở nằm ở chỗ các tổ hợp cờ `clone` tạo ra không gian trạng thái chia sẻ rất lớn. Mỗi cờ tạo một tổ hợp khác nhau: `CLONE_NEWUSER` không kết hợp được với `CLONE_THREAD` hay `CLONE_FS`, `CLONE_NEWPID` không kết hợp được với `CLONE_THREAD`, nên dễ sinh lỗi bảo mật khi container hoặc checkpoint/restore tái tạo task. `clone3` ra đời để mở rộng có kiểm soát với tham số size, set_tid, cgroup, nhưng làm bề mặt API phức tạp hơn [C-S05-008] (chưa xác minh: chỉ có một nguồn độc lập).

## Ví dụ

Giả sử một tiến trình đa luồng có TGID 2000 và ba luồng. `ls /proc/2000/task` cho ba thư mục 2000, 2001, 2002. Với mỗi thư mục, `/proc/2000/task/<tid>/status` có các trường Tgid bằng 2000 cho cả ba, Pid lần lượt bằng 2000, 2001, 2002, State riêng cho từng luồng và Threads bằng 3 [C-S05-003] (chưa xác minh: chỉ có một nguồn độc lập). Cùng lúc, `ps -L -p 2000` hiển thị ba dòng với LWP trùng ba TID. Ví dụ này cho thấy Tgid là khóa nhóm còn Pid trong ngữ cảnh task chính là TID; đọc đúng cặp trường này là kỹ năng cơ bản khi điều tra tiến trình đa luồng.

Một ví dụ về cái bẫy chia sẻ: giả sử một luồng gọi `setuid` để hạ quyền. Vì kernel giữ credential per-thread, NPTL phải gửi tín hiệu để đồng bộ thay đổi sang mọi luồng; nếu chương trình tự tạo luồng bằng `clone` thô và bỏ qua bước đồng bộ, các luồng khác có thể vẫn giữ quyền cũ [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập). Ngược lại, nếu một luồng gọi `close` trên file descriptor, mọi luồng đều thấy descriptor đó đóng vì bảng fd là chia sẻ. Cùng một thao tác, hai mức ảnh hưởng khác nhau, tùy thuộc tài nguyên nằm ở đâu trong mô hình dữ liệu. Bài học rút ra: trước khi sửa bất kỳ trạng thái nào, hãy xác định nó thuộc nhóm per-thread, per-process hay shared, rồi mới quyết định có cần đồng bộ hay không.

Một ví dụ về so sánh Linux và xv6: trong xv6, `struct proc` nằm cố định trong mảng `proc[NPROC]`, nên số process tối đa được quyết định lúc biên dịch và mỗi process chỉ có một luồng; trong Linux, `task_struct` được cấp phát động và một tiến trình có thể chứa nhiều task [C-S05-007] (chưa xác minh: chỉ có một nguồn độc lập). Khi đọc mã xv6 để hiểu ý tưởng, cần nhớ rằng sự đơn giản ở đó đến từ việc bỏ qua đa luồng, chứ không phải vì mô hình dữ liệu Linux là thừa.

## Sai lầm thường gặp
- Coi errno là biến chung. Errno là thread-local; giá trị đọc được ở luồng này không phản ánh lỗi của luồng khác [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập).
- Cho rằng Linux có bảng PCB trỏ tới danh sách TCB. Thực tế mỗi luồng là một `task_struct` và các task liên kết qua TGID/TID với tài nguyên chia sẻ bằng con trỏ [C-S05-002].
- Mặc định credential và nice là per-process như POSIX mô tả. Kernel Linux giữ chúng per-thread, nên cần đồng bộ khi thay đổi [C-S05-005] (chưa xác minh: chỉ có một nguồn độc lập).

## Tự kiểm tra
1. Nhớ lại: PCB và TCB khác nhau ở loại thông tin nào, và trong Linux chúng nằm ở đâu?
2. Vận dụng: một luồng gọi `setuid` rồi một luồng khác kiểm tra quyền. Kết quả có thể khác nhau ở đâu, và vì sao?
3. Nhớ lại: kể tên các trường của `task_struct` dùng để chia sẻ tài nguyên giữa các luồng trong cùng thread group.

## Đọc thêm
- clone(2) — https://man7.org/linux/man-pages/man2/clone.2.html
- gettid(2) — https://man7.org/linux/man-pages/man2/gettid.2.html
- proc_pid_task(5) — https://man7.org/linux/man-pages/man5/proc_pid_task.5.html
- xv6 riscv book, chương scheduling — https://mit-pdos.github.io/xv6-riscv-book/sched.html
- CFS scheduler design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- credentials(7) — https://man7.org/linux/man-pages/man7/credentials.7.html


# S06 — Tạo, hủy và chờ luồng

## Mục tiêu học
- Áp dụng được join, detach và thứ tự hủy đúng để không bỏ lại tài nguyên của luồng.
- Phân tích được đường đi của một yêu cầu hủy từ lúc gửi đến lúc cleanup handler chạy.
- Thiết kế được quy trình shutdown thread pool an toàn với cờ dừng, đánh thức và join.

## Tiền đề
- S04 — Luồng và các mô hình ánh xạ luồng–nhân: So sánh được các mô hình 1:1, N:1 và M:N theo khả năng song song và chi phí.

## Trực giác
Hãy hình dung mỗi luồng như một ca trực trong nhà máy và có ba cách kết thúc ca. Cách thứ nhất là join: người quản lý đứng đợi ở cổng, nhận báo cáo cuối ca rồi ký biên bản đóng hợp đồng. Cách thứ hai là detach: người quản lý tuyên bố ca trực tự đóng, người lao động tự trả đồ bảo hộ rồi đi về, nhưng không ai nhận được báo cáo. Cách thứ ba là cancel: người quản lý bấm chuông yêu cầu dừng, nhưng người lao động chỉ được rời đi tại các trạm kiểm soát an toàn, và nếu đang cầm chìa khóa kho thì phải có người nhận lại chìa trước khi rời. Ba cơ chế trả lời ba câu hỏi khác nhau: ai chịu trách nhiệm dọn tài nguyên, ai nhận kết quả, và ai kiểm soát thời điểm dừng. Nhầm lẫn giữa chúng là nguồn gốc của phần lớn lỗi vòng đời luồng.

## Cơ chế chi tiết

### Ba thao tác, ba trách nhiệm
Trong POSIX threads, join, detach và cancel không thay thế nhau mà trả lời ba câu hỏi khác nhau. pthread_join chờ một luồng joinable kết thúc, thu exit status và giải phóng phần tài nguyên cuối cùng của luồng; pthread_detach đánh dấu luồng để hệ thống tự giải phóng tài nguyên khi nó kết thúc mà không cần ai join; còn pthread_cancel chỉ gửi yêu cầu hủy, và việc hủy có xảy ra hay không phụ thuộc cancelability state cùng type của luồng đích [C-S06-001]. Nói cách khác, join và detach quyết định ai dọn phần cuối của vòng đời, còn cancel chỉ là một đề nghị hợp tác gửi tới luồng đích.

Điểm cần khắc sâu là join không chỉ là một lời chờ suông. Exit status là phần thông tin cuối cùng mà luồng để lại, và chính lời gọi join là nơi nó được đọc rồi phần tài nguyên cuối cùng của luồng được trả lại [C-S06-001]. Đồng thời join tạo quan hệ happens-before: luồng gọi join biết chắc mọi ghi của luồng kia đã hoàn tất trước khi nó tiếp tục, nhờ vậy join còn là điểm đồng bộ rẻ hơn nhiều so với các cơ chế đồng bộ phụ trợ.

### Hủy hợp tác tại cancellation point
Ở chế độ deferred cancellation (mặc định), yêu cầu hủy chỉ được xử lý khi luồng đích gọi một cancellation point như read(), sleep(), pthread_join() hay pthread_cond_wait(); sau đó cleanup handler được gọi theo thứ tự ngược rồi luồng mới kết thúc [C-S06-002]. Hệ quả là một vòng lặp chỉ tính toán mà không gọi hàm blocking có thể chạy mãi dù đã có yêu cầu hủy đang chờ. pthread_testcancel tạo một cancellation point thủ công để lấp đúng khoảng trống đó, nhờ vậy vòng lặp thuần tính toán vẫn đáp ứng được yêu cầu hủy [C-S06-003] (chưa xác minh: mới có một nguồn T1). Cleanup handler chạy theo thứ tự LIFO cũng là lý do thứ tự đăng ký push rất quan trọng: handler đăng ký sau cùng sẽ chạy trước, giống như bóc hành lý từ trên cùng của chồng túi.

Danh sách cancellation point còn cho thấy hủy có thể xảy ra ở những nơi rất bất ngờ: một lời gọi pthread_join hay pthread_cond_wait bình thường cũng là điểm hẹn. Vì vậy khi thiết kế thư viện, lập trình viên thường tạm tắt cancelability quanh các đoạn cập nhật cấu trúc dữ liệu dùng chung, rồi bật lại ở biên ngoài cùng. Đây là cùng một tư tưởng với miền găng (xem chương S12): giữ vùng nhạy cảm ngắn và có điểm vào ra rõ ràng.

### Khóa bị bỏ quên
Nguy hiểm lớn nhất của hủy nằm ở tài nguyên mà luồng đang giữ lúc bị hủy. Nếu luồng bị hủy tại cancellation point trong khi đang giữ mutex hoặc khóa khác, khóa đó sẽ không được nhả trừ khi cleanup handler đăng ký bằng pthread_cleanup_push thực hiện unlock; vì vậy miền găng dài cần cặp push/pop [C-S06-007]. Điều này giải thích vì sao asynchronous cancellation hiếm khi an toàn: luồng có thể bị hủy ngay giữa lúc đang giữ mutex hoặc giữa malloc, để lại trạng thái tài nguyên và heap không nhất quán [C-S06-008] (chưa xác minh: mới có một nguồn T1). Deferred cancellation không loại bỏ hoàn toàn rủi ro, nhưng nó biến việc hủy thành các điểm hẹn biết trước, nơi lập trình viên có thể đặt handler dọn dẹp đúng thứ tự.

### Detach hay join
Hai lựa chọn vòng đời có đánh đổi rõ ràng. Luồng detached tự giải phóng tài nguyên khi kết thúc nhưng không thể join lại hay lấy exit status; luồng joinable giữ tài nguyên đến khi được join, và nếu bỏ quên thì phần tài nguyên đó tồn tại như một zombie thread, đổi lại việc join cho phép đồng bộ và thu kết quả [C-S06-006] (chưa xác minh: mới có một nguồn T1). Quy tắc thực dụng là chỉ detach khi thật sự không ai cần biết kết quả; còn nếu cần kết quả hoặc cần biết luồng đã dọn xong tài nguyên, hãy giữ joinable và join ở một điểm xác định. Với thread pool, mọi worker nên joinable để shutdown có thể chờ chúng dọn dẹp xong; với luồng bắn một chiều như ghi log, detach tránh cho người tạo phải giữ sổ theo dõi.

### Hai mô hình C++
Các thư viện C++ phản ánh cùng các lựa chọn đó theo cách khác. std::thread không có hủy: destructor yêu cầu luồng đã join hoặc detach, nếu còn joinable khi hủy đối tượng thì std::terminate; pthread tương ứng mặc định joinable và không có destructor tự động [C-S06-010] (chưa xác minh: có nguồn T3). std::jthread hiện đại hóa mẫu này: destructor của nó tự gọi request_stop rồi join nếu luồng còn joinable [C-S06-005] (chưa xác minh: chỉ có nguồn T3). Nói cách khác, C++ chuyển trách nhiệm dọn dẹp từ người gọi sang destructor, nhưng vẫn không có cơ chế hủy cưỡng bức an toàn.

### Lịch sử và vấn đề mở
Các API này có lịch sử dài. pthread_join, pthread_detach, pthread_cancel và cleanup handler được chuẩn hóa từ POSIX.1-2001, với man page ghi lại mốc glibc 2.0/POSIX.1-2001; NPTL từ glibc 2.3.2 thay LinuxThreads (bị bỏ từ glibc 2.4) và là cài đặt 1:1 dựa trên clone() [C-S06-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Việc NPTL là mô hình 1:1 nghĩa là mỗi luồng ứng dụng tương ứng một tác vụ lập lịch trong kernel, đúng với mô hình ánh xạ đã bàn ở S04; đó cũng là lý do các thao tác join, detach và cancel ở user space có thể dựa vào trạng thái luồng do kernel quản lý. Cơ chế hủy vẫn là vấn đề mở: POSIX dùng deferred cancellation tại các điểm hẹn, C++20 dùng stop_token hợp tác, và chưa có cách hủy phổ quát vừa an toàn vừa đồng bộ cho mọi đoạn mã [C-S06-011] (chưa xác minh: có nguồn T3). Đây chính là khoảng trống mà structured concurrency cố lấp: hủy phải lan truyền theo cây tác vụ thay vì gửi tín hiệu tùy tiện giữa các luồng.

## Ví dụ
Mẫu shutdown thread pool là đặt cờ dừng, đánh thức worker rồi join từng luồng worker; chương trình mẫu của pthread_create(3) minh họa đúng vòng join từng luồng sau khi tạo để thu kết quả và free bộ nhớ [C-S06-004] (chưa xác minh: mới có một nguồn T1).

```c
stop = 1;
pthread_mutex_lock(&m);
pthread_cond_broadcast(&cv);
pthread_mutex_unlock(&m);
for (int i = 0; i < N; i++)
    pthread_join(worker[i], NULL);
```

Một trace cụ thể cho thấy vì sao thứ tự dọn dẹp quan trọng. Giả sử worker W giữ mutex M rồi gọi read() trên socket. Tại t1, main gọi pthread_cancel(W); vì read() là cancellation point, tại t2 W nhận yêu cầu, chạy cleanup handler theo LIFO rồi kết thúc. Nếu W không đăng ký handler unlock M, M vẫn bị giữ sau khi W biến mất: các worker khác chờ M vĩnh viễn, còn pthread_join(W) của main vẫn trả về bình thường vì W đã kết thúc. Nếu W có cặp pthread_cleanup_push(unlock, &M) và pthread_cleanup_pop, M được nhả tại t2 trước khi W kết thúc, và pool tiếp tục chạy. Trace này cho thấy join trả về không có nghĩa là mọi tài nguyên liên quan đã nhất quán.

Một biến thể khác của cùng vấn đề xuất hiện khi shutdown bằng cancel thay vì cờ dừng. Nếu main cancel toàn bộ worker trong lúc chúng đang chờ điều kiện trên condvar, mỗi worker chỉ thoát tại pthread_cond_wait, tức là sau khi đã nhả mutex đi kèm; nhưng nếu worker đang ở giữa đoạn cập nhật hàng đợi công việc, việc hủy có thể để hàng đợi ở trạng thái nửa vời. Vì vậy mẫu an toàn là đặt cờ dừng, đánh thức tất cả worker rồi join, để mỗi worker tự thoát ở điểm kiểm soát của nó thay vì bị cắt ngang [C-S06-004] (chưa xác minh: mới có một nguồn T1).

## Sai lầm thường gặp
- Tạo luồng ở trạng thái joinable rồi bỏ quên: tài nguyên cuối của luồng không được thu hồi, tích tụ thành zombie thread qua nhiều chu kỳ tạo mới.
- Hủy luồng đang giữ mutex mà không có cleanup handler: khóa bị treo dù luồng đã kết thúc, và các luồng còn lại chờ vô hạn.
- Dùng asynchronous cancellation cho mã có cấp phát bộ nhớ hoặc giữ khóa, vì luồng có thể dừng ở bất kỳ lệnh nào.
- Detach luồng rồi vẫn đọc dữ liệu trên stack của nó sau khi luồng kết thúc.
- Coi join là thao tác chỉ để chờ: join còn là nơi thu exit status và giải phóng tài nguyên cuối, nên bỏ qua nó là rò rỉ chứ không chỉ là thiếu đồng bộ.

## Tự kiểm tra
1. Nhớ lại: join, detach và cancel khác nhau ở điểm nào?
   Đáp án: join chờ và thu kết quả, detach để hệ thống tự dọn, cancel chỉ gửi yêu cầu phụ thuộc trạng thái đích [C-S06-001].
2. Vận dụng: một worker bị cancel trong khi đang giữ mutex. Cần thêm gì để khóa được nhả?
   Đáp án: cleanup handler đăng ký bằng push/pop thực hiện unlock [C-S06-007].
3. Nhớ lại: deferred cancellation xảy ra ở đâu và handler chạy theo thứ tự nào?
   Đáp án: tại cancellation point, handler chạy LIFO [C-S06-002].
4. Vận dụng: khi nào nên detach thay vì giữ joinable?
   Đáp án: khi không ai cần exit status và không cần chờ luồng dọn xong tài nguyên [C-S06-006] (chưa xác minh: mới có một nguồn T1).

## Đọc thêm
- pthread_join(3): https://man7.org/linux/man-pages/man3/pthread_join.3.html
- pthread_cancel(3): https://man7.org/linux/man-pages/man3/pthread_cancel.3.html
- pthreads(7): https://man7.org/linux/man-pages/man7/pthreads.7.html
- pthread_cleanup_push(3): https://man7.org/linux/man-pages/man3/pthread_cleanup_push.3.html


# S07 — Khái niệm lập lịch CPU: workload và độ đo

## Mục tiêu học
- Tính được thời gian chờ, thời gian hoàn tất và thời gian đáp ứng trung bình trên một workload mẫu.
- Phân biệt được CPU time, runqueue wait time và elapsed time khi đọc công cụ Linux.
- Đánh giá được vì sao giá trị trung bình che giấu đuôi phân phối và khi nào cần phân vị.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác
Hãy nghĩ về một quán ăn đông khách. Mỗi thực khách đến, xếp hàng, được phục vụ rồi rời đi. Thời gian chờ là lúc đứng trong hàng; thời gian đáp ứng là từ lúc bước vào đến khi được phục vụ món đầu tiên; thời gian hoàn tất là từ lúc bước vào đến lúc rời quán; còn thông lượng là số khách phục vụ được mỗi giờ. Một hàng dài nhưng đều đặn có thể có thời gian chờ trung bình đẹp, trong khi một khách phải đợi gấp mười lần vẫn gần như không làm thay đổi con số trung bình. Vì vậy đo lập lịch cũng giống đo trải nghiệm nhà hàng: phải nhìn cả trung bình lẫn cái đuôi xấu nhất, và phải biết mình đang đo thời gian trong hàng, thời gian nấu, hay toàn bộ thời gian có mặt.

## Cơ chế chi tiết

### Định nghĩa chính xác các độ đo
Bốn độ đo cơ bản cần phân biệt rõ. Thời gian hoàn tất (turnaround) = lúc kết thúc − lúc đến; thời gian chờ là tổng thời gian tác vụ nằm trong runqueue chờ CPU, không gồm lúc đang chạy; thời gian đáp ứng là từ lúc đến tới lần đầu được CPU; và thông lượng là số tác vụ hoàn tất trên một đơn vị thời gian [C-S07-001]. Chú ý thời gian chờ và thời gian đáp ứng nghe giống nhau nhưng trả lời hai câu hỏi khác nhau: một tác vụ dài có thể có thời gian đáp ứng rất tốt (được chạy ngay) nhưng thời gian chờ cộng dồn vẫn lớn nếu nó bị preempt nhiều lần. Chính vì vậy khi so sánh chính sách, người ta thường báo cáo cả bộ ba: chờ, hoàn tất và đáp ứng trung bình, kèm thông lượng.

### Đo trong kernel: schedstat
Linux phơi các bộ đếm lập lịch qua /proc/schedstat (cần CONFIG_SCHEDSTATS, hiện ở schedstat version 17). File này đếm theo CPU: tổng thời gian task chạy, tổng thời gian chờ trên runqueue, số timeslice, cùng thống kê per-domain phục vụ load balancing; các trường là bộ đếm cộng dồn nên muốn có tốc độ hay khoảng thời gian phải lấy hiệu giữa hai lần đọc [C-S07-002] (chưa xác minh: mới có một nguồn T1). Đây là độ đo tự nhiên cho **run queue** vì nó đếm đúng thời gian tác vụ nằm chờ chứ không phải thời gian nó chạy.

### Đo theo từng tác vụ: schedstat và perf
Ở mức từng tiến trình, /proc/<pid>/schedstat có ba trường: thời gian trên CPU (ns), thời gian chờ runqueue (ns) và số timeslice đã chạy; còn perf_event_open mở đường đo các sự kiện phần mềm như context switches, task clock và CPU migrations theo từng task hoặc CPU [C-S07-003] (chưa xác minh: mới có một nguồn T1). Với công cụ perf, đó là cách duy nhất để lấy phân phối chứ không chỉ tổng cộng dồn. Còn getrusage trả ru_utime/ru_stime (CPU time user/kernel) và ru_nvcsw/ru_nivcsw (số context switch tự nguyện và không tự nguyện) cho tiến trình, con hoặc luồng [C-S07-004] (chưa xác minh: mới có một nguồn T1). Hai trường nvcsw/nivcsw rất hữu ích để phân biệt chờ khóa (tự nguyện) với bị preempt (không tự nguyện).

### Đánh đổi giữa thông lượng và đáp ứng
Các độ đo không độc lập nhau. Tối ưu thông lượng thích timeslice dài và ít chuyển ngữ cảnh; tối ưu đáp ứng thích timeslice ngắn và preempt sớm. CFS cân bằng bằng granularity: nó chỉ preempt khi khoảng cách vruntime vượt một ngưỡng nhỏ, tránh over-schedule và làm hỏng cache [C-S07-006] (chưa xác minh: mới có một nguồn T1). Nói cách khác, **scheduler** không tối ưu một chỉ số duy nhất mà chọn điểm cân bằng, và mỗi lần đổi điểm cân bằng sẽ đổi luôn hình dạng của các con số đo được.

Cần nhớ rằng thời gian chờ cộng dồn không gồm lúc tác vụ đang chạy, nên hai tác vụ có cùng thời gian hoàn tất có thể có thời gian chờ rất khác nhau nếu một tác vụ bị preempt nhiều lần. Đây là lý do các công cụ báo cáo riêng runqueue wait và CPU time: một tác vụ bị preempt liên tục vẫn tiêu tốn ít CPU nhưng trải nghiệm rất tệ, còn một tác vụ chạy liền mạch có thể tốn nhiều CPU mà hoàn tất sớm. Khi đọc báo cáo hiệu năng, hãy kiểm tra xem con số đang xem là tổng thời gian nằm trong hàng hay thời gian thực sự được phục vụ.

### Cạm bẫy khi đo: bỏ qua thời gian chờ I/O
Một lỗi đo kinh điển là gộp thời gian chờ I/O vào thời gian chạy. Bỏ qua thời gian chờ I/O làm sai độ đo: vmstat tách cột b (tiến trình blocked chờ I/O) khỏi r (runnable) và CPU có cột wa cho thời gian chờ I/O; gộp chúng vào thời gian chạy sẽ đánh giá quá cao mức dùng CPU và bỏ sót độ trễ thực [C-S07-007] (chưa xác minh: mới có một nguồn T1). Tương tự, elapsed time (real) từ time(1) khác tổng user+sys; chênh lệch chính là thời gian chờ (I/O, sleep, bị preempt), nên đánh giá độ trễ đáp ứng phải dùng real time chứ không chỉ CPU time [C-S07-008] (chưa xác minh: mới có một nguồn T1). Một tác vụ tốn 5 ms CPU nhưng 500 ms elapsed rõ ràng bị chặn ở đâu đó, và chỉ nhìn CPU time sẽ không thấy điều đó.

### Trung bình và đuôi
Ngay cả khi đo đúng, trung bình vẫn che giấu đuôi: schedstat chỉ cộng dồn tổng thời gian chờ nên chỉ cho giá trị trung bình, còn phân vị đuôi (p95/p99) cần lấy mẫu từng sự kiện qua perf hoặc tracing; tài liệu cpu-load cũng cho thấy lấy mẫu tại tick có thể lệch hẳn so với thực tế giữa hai tick [C-S07-010] (chưa xác minh: mới có một nguồn T1). Với dịch vụ tương tác, một tác vụ chờ 200 ms ở p99 đáng lo hơn nhiều so với trung bình 5 ms.

Cách chọn độ đo phụ thuộc câu hỏi đang hỏi. Nếu câu hỏi là máy có xử lý hết việc không, hãy nhìn thông lượng và mức dùng CPU. Nếu câu hỏi là người dùng có thấy chậm không, hãy nhìn thời gian đáp ứng ở đuôi. Nếu câu hỏi là tác vụ bị chặn ở đâu, hãy nhìn thời gian chờ runqueue tách khỏi thời gian chạy và thời gian chờ I/O. Một bộ báo cáo tốt trình bày đủ cả ba lớp: chờ, chạy, và đáp ứng, kèm phân vị chứ không chỉ trung bình.

### Lịch sử các độ đo
Bộ lập lịch Linux tiến hóa O(1) (2003) → CFS từ 2.6.23 (2007) → EEVDF từ 6.6 (2024), kèm theo đó là các độ đo: schedstat được tài liệu hóa theo version (v10 trở đi, domain stats có từ 2.6.13–2.6.20), và sched-nice-design ghi lại việc tách timeslice khỏi HZ [C-S07-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Mỗi lần đổi thuật toán lại kéo theo đổi bộ đếm, nên khi so sánh số liệu giữa các máy phải kiểm tra cả kernel version lẫn schedstat version.

### Công bằng vẫn là vấn đề mở
Đo công bằng vẫn mở: EEVDF dùng lag (dương là còn thiếu CPU, âm là đã vượt phần) nhưng vẫn đang thảo luận cách xử lý lag cho sleeping tasks bằng cơ chế decay theo virtual run time, cho thấy chưa có định nghĩa công bằng ổn định cho mọi workload [C-S07-011] (chưa xác minh: mới có một nguồn T1). Hệ quả thực hành là hai scheduler có thể cùng đạt một mức thông lượng nhưng chia thời gian CPU rất khác nhau giữa các tác vụ, và một chỉ số công bằng duy nhất không đủ để mô tả cả hai.

## Ví dụ
Xét ba tác vụ cùng đến t=0 với thời gian chạy 10, 4, 2 ms. Với FCFS theo thứ tự 10 → 4 → 2, thời gian chờ lần lượt là 0, 10, 14 ms, trung bình 8 ms; thời gian hoàn tất là 10, 14, 16 ms, trung bình 13,33 ms. Với SJF chạy ngắn trước (2 → 4 → 10), thời gian chờ là 0, 2, 6 ms, trung bình 2,67 ms; thời gian hoàn tất là 2, 6, 16 ms, trung bình 8 ms [C-S07-005].

| Tác vụ (ms) | FCFS chờ | FCFS hoàn tất | SJF chờ | SJF hoàn tất |
|---|---|---|---|---|
| 10 | 0 | 10 | 6 | 16 |
| 4 | 10 | 14 | 2 | 6 |
| 2 | 14 | 16 | 0 | 2 |
| Trung bình | 8 | 13,33 | 2,67 | 8 |

Bảng này cho thấy SJF không làm tổng thời gian chạy giảm (vẫn 16 ms) mà chỉ đổi thứ tự phục vụ để tác vụ ngắn không phải chờ tác vụ dài. Đổi lại, thời gian đáp ứng của tác vụ 10 ms tệ đi: ở FCFS nó được chạy ngay, ở SJF nó phải chờ 6 ms. Đây chính là minh họa sống động cho đánh đổi giữa thời gian chờ trung bình và thời gian đáp ứng mà phần cơ chế đã nêu.

## Sai lầm thường gặp
- Đánh đồng elapsed time với CPU time: chênh lệch giữa chúng chính là thời gian chờ, nên dùng CPU time để đánh giá độ trễ là bỏ sót phần lớn câu chuyện.
- Gộp tiến trình blocked chờ I/O vào nhóm runnable khi đọc vmstat, dẫn tới kết luận sai là hệ thống đang quá tải CPU.
- Chỉ báo cáo trung bình mà không xem p95/p99: đuôi mới là nơi người dùng cảm nhận được độ trễ.
- So sánh hai chính sách trên hai workload khác nhau rồi kết luận chính sách nào tốt hơn.
- Đọc /proc/schedstat một lần và dùng giá trị tuyệt đối thay vì lấy hiệu giữa hai lần đọc.

## Tự kiểm tra
1. Nhớ lại: thời gian hoàn tất và thời gian đáp ứng khác nhau thế nào?
   Đáp án: hoàn tất tính từ lúc đến tới lúc kết thúc; đáp ứng tính từ lúc đến tới lần đầu được CPU [C-S07-001].
2. Vận dụng: ba tác vụ 10/4/2 ms cùng đến t=0. FCFS cho thời gian chờ trung bình bao nhiêu?
   Đáp án: 8 ms, còn SJF cho 2,67 ms [C-S07-005].
3. Nhớ lại: vì sao phải lấy hiệu giữa hai lần đọc /proc/schedstat?
   Đáp án: các trường là bộ đếm cộng dồn [C-S07-002] (chưa xác minh: mới có một nguồn T1).
4. Vận dụng: một tác vụ có user+sys = 5 ms nhưng real = 500 ms. Kết luận gì?
   Đáp án: phần lớn thời gian là chờ I/O, sleep hoặc bị preempt, nên phải đo real time khi đánh giá độ trễ [C-S07-008] (chưa xác minh: mới có một nguồn T1).

## Đọc thêm
- Scheduler statistics: https://docs.kernel.org/scheduler/sched-stats.html
- sched(7): https://man7.org/linux/man-pages/man7/sched.7.html
- time(1): https://man7.org/linux/man-pages/man1/time.1.html
- perf_event_open(2): https://man7.org/linux/man-pages/man2/perf_event_open.2.html
- CFS design: https://docs.kernel.org/scheduler/sched-design-CFS.html


# S08 — Các chính sách lập lịch cổ điển

## Mục tiêu học
- So sánh được FIFO, SJF, RR và MLFQ theo thời gian chờ, thời gian đáp ứng và chi phí chuyển ngữ cảnh.
- Tính được thời gian chờ trung bình của RR với các quantum khác nhau trên cùng một workload.
- Nhận diện được ba lỗi kinh điển: game MLFQ, starvation của SJF và lạm dụng sched_yield.

## Tiền đề
- S07 — Khái niệm lập lịch CPU: workload và độ đo: Tính được thời gian chờ, thời gian đáp ứng và thông lượng trên một workload mẫu.

## Trực giác
Hãy hình dung một ngân hàng với bốn cách tổ chức hàng. FIFO là một hàng duy nhất, ai đến trước phục vụ trước, không ai được chen ngang. SJF là quầy ưu tiên việc ngắn: giao dịch rút tiền nhanh được làm trước, còn người mở tài khoản phức tạp phải chờ, đôi khi chờ mãi nếu người rút tiền liên tục đến. RR là mỗi khách được phục vụ tối đa một phút rồi quay lại cuối hàng, nhờ vậy không ai bị bỏ đói quá lâu nhưng ai cũng phải chờ nhiều lượt. MLFQ là nhiều hàng có mức ưu tiên: khách mới vào hàng cao, ai dùng hết lượt bị xuống hàng thấp hơn, và định kỳ mọi người được nâng lên để chống đói. Mỗi cách tổ chức tối ưu cho một mục tiêu khác nhau: công bằng, trung bình nhanh, đáp ứng tốt, hay thích nghi với hành vi.

## Cơ chế chi tiết

### Bốn chính sách nền tảng
FIFO chạy lần lượt theo thứ tự đến và không preempt; SJF chọn job còn ít việc nhất (SRTF là bản preempt khi job ngắn hơn đến); RR là FIFO nhưng mỗi task chỉ chạy một **time slice** cố định rồi xuống cuối hàng; MLFQ dùng nhiều hàng ưu tiên RR, job mới vào hàng cao nhất, bị hạ cấp khi dùng hết timeslice và được nâng hạng định kỳ [C-S08-001]. Chú ý SJF cần biết trước thời gian chạy còn lại, điều gần như không thể biết chính xác trong hệ thật; MLFQ ra đời chính vì không cần biết điều đó mà vẫn học được từ hành vi quan sát được.

### MLFQ học từ hành vi
MLFQ học từ hành vi thay vì cần thông tin tiên nghiệm: Rule 4a - job dùng hết time slice thì bị hạ một mức ưu tiên; Rule 4b - job nhả CPU trước khi hết slice (thường do I/O) thì giữ nguyên mức; Rule 5 - định kỳ nâng mọi job lên hàng cao nhất để chống starvation và thích nghi khi hành vi đổi; Rule 4 bản sửa tính tổng thời gian đã dùng ở mỗi mức để chống game I/O [C-S08-002]. Ba quy tắc này ghép lại thành một vòng phản hồi: job tương tác nhả CPU sớm nên ở lại hàng cao, job CPU-bound dùng hết slice nên bị đẩy xuống, và cơ chế nâng hạng định kỳ đảm bảo không ai bị bỏ đói vĩnh viễn.

Cần hiểu MLFQ là một họ chính sách chứ không phải một thuật toán cố định: số hàng, độ dài slice ở mỗi hàng và chu kỳ nâng hạng đều là tham số. Cùng một bộ quy tắc có thể cấu hình thành scheduler thiên về đáp ứng (nhiều hàng, slice ngắn) hoặc thiên về thông lượng (ít hàng, slice dài). Chính vì vậy khi đọc mô tả MLFQ, điều quan trọng là đọc kèm cấu hình cụ thể chứ không chỉ tên quy tắc.

### Quantum và đánh đổi trung tâm
Quantum lớn giảm số chuyển ngữ cảnh và tăng thông lượng nhưng làm đáp ứng tệ vì job tương tác phải chờ; quantum nhỏ tăng đáp ứng nhưng chi phí chuyển ngữ cảnh và làm nguội cache tăng. SCHED_RR mặc định quantum 100 ms (/proc/sys/kernel/sched_rr_timeslice_ms) [C-S08-004]. Con số 100 ms đáng để ý: nó lớn hơn nhiều ngưỡng tương tác cảm nhận được, phản ánh việc kernel chấp nhận đáp ứng kém hơn để giữ thông lượng trên các tác vụ thường.

### SJF hay RR: đáp ứng đổi lấy trung bình
SJF tối ưu thời gian chờ và thời gian hoàn tất trung bình nhưng thời gian đáp ứng tệ cho job dài; RR đảm bảo mỗi job được chạy trong tối đa (n−1) quantum khi chờ nên đáp ứng tốt hơn, đổi lại thời gian chờ trung bình thường cao hơn SJF [C-S08-007] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Đây là lý do các hệ tương tác không dùng SJF thuần dù nó tối ưu trung bình: người dùng cảm nhận đáp ứng, không cảm nhận trung bình.

### Các lớp chính sách của Linux
Linux chia chính sách theo lớp: SCHED_OTHER/BATCH/IDLE cho tác vụ thường, SCHED_FIFO và SCHED_RR cho real-time (priority 1–99), SCHED_DEADLINE đặt riêng qua sched_setattr; chrt đặt được các chính sách này từ dòng lệnh [C-S08-010] (chưa xác minh: mới có một nguồn độc lập). SCHED_DEADLINE dùng EDF cộng Constant Bandwidth Server với ba tham số runtime/deadline/period, có admission control (đặt sai bị EBUSY) và chrt -d đặt được reservation từ dòng lệnh [C-S08-011] (chưa xác minh: mới có một nguồn độc lập). Điểm cần nhớ là các lớp này xếp chồng: tác vụ real-time luôn thắng tác vụ thường, nên một vòng lặp SCHED_FIFO không nhường CPU có thể treo cả máy.

### sched_yield
sched_yield chuyển thread xuống cuối hàng của mức ưu tiên hiện tại; với SCHED_DEADLINE nó bỏ runtime còn lại và bị throttle tới period sau; lạm dụng gây chuyển ngữ cảnh thừa và giảm hiệu năng [C-S08-009] (chưa xác minh: mới có một nguồn độc lập). Trong đa số trường hợp, yield là dấu hiệu thiết kế đồng bộ chưa đúng: nếu phải tự nguyện nhường CPU để luồng khác chạy, có thể nên dùng khóa hoặc điều kiện thay vì vòng chờ.

### Lỗi kinh điển: game MLFQ và đói SJF
MLFQ bị game nếu job phát I/O ngay trước khi hết slice để giữ mức ưu tiên; tính tổng thời gian dùng ở mỗi mức (Rule 4 sửa) khắc phục. SJF làm job dài đói vô hạn nếu job ngắn liên tục đến, nên cần aging hoặc priority boost [C-S08-005] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Hai lỗi này đối xứng nhau: một bên là người dùng khai thác quy tắc của scheduler, một bên là scheduler quên mất một lớp job. Trên thực tế, cả hai đều là bài học chung: bất kỳ scheduler nào dựa trên hành vi quan sát được cũng có thể bị đánh lừa bởi hành vi được tạo ra có chủ đích, và bất kỳ scheduler nào ưu tiên một lớp job cũng cần cơ chế bù cho lớp còn lại.

### Lịch sử
Trên Linux: O(1) scheduler (2003) → CFS từ 2.6.23 thay bằng rbtree vruntime → EEVDF từ 6.6 dùng lag và virtual deadline; MLFQ là họ chính sách chia sẻ thời gian nhiều mức ưu tiên mà các hệ điều hành dùng từ lâu trước đó [C-S08-006] (chưa xác minh: có nguồn T3). Điều thú vị là các chính sách cổ điển vẫn sống trong kernel hiện đại dưới dạng lớp real-time hoặc deadline, trong khi tác vụ thường đã tiến hóa qua nhiều thế hệ thuật toán khác.

### Vấn đề mở của EEVDF
EEVDF thay CFS từ 6.6 bằng cách chọn task eligible có virtual deadline sớm nhất, nhưng vẫn mở các câu hỏi: decay lag cho sleeping task, preemption theo virtual deadline, và cách cấp time slice ngắn qua sched_setattr (100 µs–100 ms) chưa hoàn chỉnh, kể cả tương tác với cgroup [C-S08-008] (chưa xác minh: có nguồn T3). Nói cách khác, ngay cả khi đã có thuật toán tốt hơn, các tham số cụ thể vẫn là vùng đang được tinh chỉnh.

## Ví dụ
Ba job 10/4/2 ms cùng đến t=0 cho thấy ảnh hưởng của quantum. RR quantum 1 cho thời gian chờ trung bình 5,33 ms; quantum 4 cho 6 ms; quantum 10 (xấp xỉ FCFS) cho 8 ms - quantum nhỏ giúp job ngắn xong sớm nhưng tăng số lần chuyển ngữ cảnh [C-S08-003].

| Quantum | Thời gian chờ trung bình | Ghi chú |
|---|---|---|
| 1 ms | 5,33 ms | nhiều lượt chạy nhất |
| 4 ms | 6 ms | cân bằng |
| 10 ms | 8 ms | xấp xỉ FCFS |

Có thể kiểm chứng dòng quantum 4 bằng tay: 0–4 ms job 10 chạy (còn 6), 4–8 ms job 4 chạy xong (chờ 4), 8–10 ms job 2 chạy xong (chờ 8), 10–14 ms job 10 chạy (còn 2), 14–16 ms job 10 xong. Thời gian chờ lần lượt là 6, 4, 8 ms, trung bình 6 ms, khớp với bảng. Với quantum 1, job ngắn được phục vụ gần như ngay lập tức nên trung bình giảm còn 5,33 ms; nhưng tổng burst là 16 ms nên xấp xỉ 16 lượt chạy và 16 lần chuyển ngữ cảnh, gấp nhiều lần so với quantum 10. Đây chính là nội dung định lượng của đánh đổi đã nêu: mỗi lần giảm quantum, thời gian chờ trung bình giảm trong khi số lần chuyển ngữ cảnh tăng.

Dòng quantum 1 cũng kiểm được: các job chạy xen kẽ từng mili giây theo vòng 10, 4, 2. Job 2 xong tại t=6 nên chờ 4 ms; job 4 xong tại t=10 nên chờ 6 ms; job 10 xong tại t=16 nên chờ 6 ms. Trung bình (4 + 6 + 6)/3 = 5,33 ms, đúng bằng con số trong bảng. Điều đáng chú ý là job ngắn nhất hưởng lợi nhiều nhất, còn job dài nhất chờ ít hơn ở quantum 1 so với quantum 10 dù phải chịu nhiều lần chuyển ngữ cảnh hơn.

## Sai lầm thường gặp
- Chọn quantum quá nhỏ cho workload CPU-bound: phần lớn thời gian rơi vào chuyển ngữ cảnh thay vì tính toán.
- Để MLFQ không có cơ chế nâng hạng định kỳ: job CPU-bound bị đẩy xuống hàng thấp và có thể đói rất lâu.
- Dùng SJF cho hệ tương tác vì nó tối ưu thời gian chờ trung bình, rồi bỏ qua việc job dài có thể bị đói.
- Gọi sched_yield như một cách đồng bộ: nó chỉ đổi thứ tự hàng đợi, không đảm bảo luồng khác đã chạy xong việc cần chờ.
- So sánh MLFQ với RR mà không cố định quantum và workload.

## Tự kiểm tra
1. Nhớ lại: Rule 5 của MLFQ giải quyết vấn đề gì?
   Đáp án: nâng mọi job lên hàng cao nhất định kỳ để chống starvation và thích nghi khi hành vi đổi [C-S08-002].
2. Vận dụng: ba job 10/4/2 ms cùng đến t=0. RR quantum 4 cho thời gian chờ trung bình bao nhiêu?
   Đáp án: 6 ms, so với 5,33 ms ở quantum 1 và 8 ms ở quantum 10 [C-S08-003].
3. Nhớ lại: vì sao quantum lớn tăng thông lượng nhưng giảm đáp ứng?
   Đáp án: ít chuyển ngữ cảnh hơn nhưng job tương tác phải chờ lâu hơn [C-S08-004].
4. Vận dụng: vì sao SCHED_FIFO không nhường CPU có thể treo máy?
   Đáp án: tác vụ real-time luôn thắng tác vụ thường nên giữ CPU mãi nếu không tự nhả [C-S08-010] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- Scheduling notes (CSE 451, T2): https://courses.cs.washington.edu/courses/cse451/22au/lectures/notes/scheduling.html
- MLFQ notes (IITM, T2): https://www.cse.iitm.ac.in/~prashla/cs3500/6mlfs.html
- sched(7): https://man7.org/linux/man-pages/man7/sched.7.html
- sched_rr_get_interval(2): https://man7.org/linux/man-pages/man2/sched_rr_get_interval.2.html
- SCHED_DEADLINE: https://docs.kernel.org/scheduler/sched-deadline.html


# S09 — Lập lịch trên hệ nhiều nhân

## Mục tiêu học
- Giải thích được quan hệ giữa affinity và load balancing trong một hệ nhiều CPU.
- Mô tả được cây sched_domain và đường đi của một lần cân bằng tải.
- Phân tích được đánh đổi giữa di chuyển tác vụ để cân bằng và giữ cache nóng.

## Tiền đề
- S08 — Các chính sách lập lịch cổ điển: So sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng.

## Trực giác
Hãy hình dung một tòa nhà nhiều tầng với các nhóm làm việc. Affinity là chiếc thẻ ra vào của từng nhân viên: nó nói người đó được phép vào những tầng nào. Load balancing là người quản lý điều phối, chuyển nhân viên từ tầng quá tải sang tầng nhàn rỗi, nhưng chỉ được chuyển trong phạm vi thẻ cho phép. Cache nóng là chồng hồ sơ đang mở sẵn trên bàn của tầng cũ: chuyển người đi thì hồ sơ vẫn nằm lại, và người mới phải mất công mở lại từ đầu. Với hệ NUMA, kho hồ sơ còn nằm ở một tầng khác hẳn: nhân viên chạy ở tầng này nhưng mỗi lần mở hồ sơ lại phải đi thang máy sang tầng kia. Ba khái niệm này chồng lên nhau, và hầu hết lỗi hiệu năng trên máy nhiều nhân đến từ việc quên mất một trong ba.

## Cơ chế chi tiết

### Affinity và load balancing
Affinity là mặt nạ tập CPU mà một thread được phép chạy; load balancing là việc kernel di chuyển task giữa các run queue per-CPU để cân bằng tải. Affinity giới hạn nơi task có thể chạy, còn balancing chỉ dịch chuyển trong giới hạn đó [C-S09-001]. Hai cơ chế này phải hiểu cùng nhau: đặt affinity hẹp mà không hiểu balancing có thể khiến một CPU quá tải trong khi các CPU còn lại nhàn rỗi, vì kernel không được phép vượt ra ngoài mặt nạ. Ví dụ, mask chỉ cho phép hai CPU trên tám CPU sẽ biến hai CPU đó thành điểm nghẽn bất kể load balancer cố gắng thế nào; ngược lại, mask quá rộng trên hệ NUMA có thể khiến task bị dời xa vùng bộ nhớ của nó.

### Natural affinity
Linux scheduler có natural affinity: nó cố giữ process trên cùng CPU khi thực tế cho phép, nên đặt affinity cứng chỉ hữu ích trong một số ứng dụng nhất định [C-S09-002] (chưa xác minh: mới có một nguồn T1). Hệ quả thực hành là đừng mặc định pin thủ công: kernel đã có xu hướng giữ task tại chỗ để tận dụng cache, và can thiệp chỉ nên làm khi có lý do đo được.

### Cây sched_domain và một lần cân bằng
Mỗi CPU có sched_domain cơ sở, mở rộng lên qua parent thành cây domain (SMT → SMP → NUMA); sched_tick kích hoạt softirq, sched_balance_domains duyệt domain, tìm group và runqueue bận nhất rồi khóa cả hai runqueue để chuyển số task bằng mức imbalance tính trước [C-S09-003]. Cấu trúc cây này phản ánh chi phí thực tế: chuyển task giữa hai siêu luồng cùng core rẻ hơn nhiều so với chuyển qua hai socket NUMA khác nhau, nên kernel ưu tiên cân bằng ở mức gần trước.

### Đo cân bằng tải
/proc/schedstat đếm theo domain: số lần gọi sched_balance_rq() khi CPU busy/idle/newly-idle, số lần detach task kể cả khi task còn cache-hot, và tổng imbalance về load/util/task/misfit [C-S09-004] (chưa xác minh: mới có một nguồn T1). Bộ đếm detach cache-hot đặc biệt hữu ích: nó cho biết load balancer đang phá cache bao nhiêu lần, chứ không chỉ nó đã chạy bao nhiêu lần.

### Chi phí của một lần cân bằng
Cơ chế cân bằng không miễn phí. Mỗi lần duyệt domain, kernel phải khóa cả runqueue nguồn lẫn đích, nên tần suất cân bằng là một đánh đổi giữa độ chính xác của tải và chi phí khóa. Cây domain giúp giảm chi phí bằng cách ưu tiên các mức gần: cân bằng trong cùng core rẻ hơn giữa các socket, và chỉ khi mức gần không giải quyết được mới leo lên mức cao hơn. Với hệ thật, điều này có nghĩa là một tác vụ bị lệch tải giữa hai socket có thể mất vài chu kỳ tick mới được dời, trong khi lệch tải giữa hai siêu luồng cùng core được xử lý nhanh hơn nhiều.

### NUMA: trang không tự đi theo CPU
Khi process bị migrate sang CPU khác node, trang của nó vẫn nằm ở node cũ; migrate_pages chuyển toàn bộ trang của process sang node khác, nhưng migration không bị ràng buộc bởi memory policy (có thể vi phạm mbind/set_mempolicy) và trang chia sẻ chỉ chuyển được khi có CAP_SYS_NICE [C-S09-005] (chưa xác minh: mới có một nguồn T1). Đây là lý do một tác vụ vừa chuyển CPU có thể chạy chậm hơn dù CPU mới nhanh hơn: mỗi truy cập bộ nhớ phải đi xa hơn.

Công cụ numactl giúp kiểm soát cả hai phía: --cpunodebind chỉ chạy trên CPU của node; --membind giới hạn cấp phát bộ nhớ ở các node; --balancing bật kernel NUMA balancing để tự đặt lại trang gần CPU đang chạy [C-S09-006] (chưa xác minh: mới có một nguồn T1).

### Cache nóng và đánh đổi
Di chuyển task để cân bằng có thể phá cache nóng: sched_setaffinity ghi nhận ghim một CPU tránh chi phí invalidate cache khi thread đổi CPU, còn load balancer đếm riêng các lần detach task cache-hot; EAS còn tắt balancing khi mọi CPU dưới 80% tải để giữ placement tiết kiệm năng lượng [C-S09-007] (chưa xác minh: mới có một nguồn T1). Con số 80% cho thấy triết lý của bộ lập lịch hiện đại: khi chưa quá tải, giữ nguyên vị trí thường tốt hơn là tối ưu tải lý thuyết.

### Cạm bẫy khi pin affinity
Chỉ số CPU trong mask là CPU logic; mask là per-thread và có thể bị cpuset lọc tiếp, nên pin vào CPU không thuộc cpuset sẽ bị EINVAL; fork giữ nguyên mask, và việc đổi cpuset có thể vô hiệu hóa sched_setaffinity trước đó [C-S09-008] (chưa xác minh: mới có một nguồn độc lập). Điều này giải thích vì sao cùng một đoạn mã pin có thể chạy tốt trên máy dev nhưng thất bại trong container.

### Gang scheduling và work stealing
Work stealing để CPU nhàn rỗi kéo task từ hàng đợi CPU bận, giữ tải cân bằng và tận dụng cache cục bộ; gang scheduling chạy đồng thời toàn bộ thread của một process trên nhiều core để chúng giao tiếp hiệu quả, đổi lại tốn CPU khi các thread có độ dài khác nhau hoặc khi process không đủ thread lấp hết core [C-S09-010] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Linux scheduler nghiêng về mô hình work stealing; gang scheduling phù hợp hơn với hệ chạy ứng dụng song song đồng bộ chặt.

### Lịch sử
Linux đi từ O(1) scheduler sang CFS từ 2.6.23 (rbtree theo vruntime, kèm thiết kế lại SMP load balancing) rồi EEVDF từ 6.6 (lag và virtual deadline); sched_domain và load balancing hiện đại là sản phẩm của các bước chuyển này [C-S09-009] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Mỗi thế hệ scheduler kéo theo một mô hình cân bằng tải mới, nên tài liệu về sched_domain cần đọc theo phiên bản kernel.

### Vấn đề mở
Lập lịch nhận biết NUMA vẫn mở: NUMA balancing phải migrate trang theo CPU đang chạy, EAS không hỗ trợ SMT và chỉ hỗ trợ topology bất đối xứng, còn capacity-aware dựa trên ước lượng PELT nên chỉ xấp xỉ utilization thực [C-S09-011] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Ba hạn chế này cho thấy bộ lập lịch hiện đại giỏi phản ứng nhưng vẫn dựa trên ước lượng, không đo chính xác được chi phí truy cập bộ nhớ của từng task.

## Ví dụ
Một tình huống điển hình trên máy hai socket NUMA. Server chạy `taskset -c 0-15 ./app`, tức là pin vào các CPU logic 0–15 thuộc node 0. Một ngày, quản trị viên chuyển service vào cgroup với cpuset chỉ cho phép CPU 16–31 (node 1): lời gọi sched_setaffinity với mask cũ không còn giao với cpuset nên thất bại với EINVAL, đúng như cạm bẫy đã mô tả [C-S09-008] (chưa xác minh: mới có một nguồn độc lập). Nếu bỏ mask đi, app chạy trên node 1 nhưng bộ nhớ vẫn được cấp phát từ node 0 vì trang cũ không tự chuyển theo CPU [C-S09-005] (chưa xác minh: mới có một nguồn T1): kết quả là độ trễ truy cập bộ nhớ tăng dù CPU không đổi tải.

Cách xử lý theo đúng công cụ: dùng `numactl --cpunodebind=1 --membind=1 ./app` để cả CPU lẫn bộ nhớ cùng ở node 1, hoặc bật `--balancing` để kernel tự dời trang về gần CPU đang chạy [C-S09-006] (chưa xác minh: mới có một nguồn T1). Trên máy có EAS, nếu tải mỗi CPU dưới 80% thì bộ lập lịch sẽ cố tình không cân bằng nữa [C-S09-007] (chưa xác minh: mới có một nguồn T1), nên pin đúng node thường quan trọng hơn việc cố san tải bằng tay.

Một biến thể khác: thread producer và consumer chia sẻ một buffer. Nếu producer bị pin sang node 0 còn consumer chạy tự do, consumer có thể bị dời sang node 1 và mỗi lần đọc buffer lại phải đi qua liên kết NUMA. Đặt cả hai vào cùng node bằng một mask chung thường rẻ hơn là tối ưu riêng từng thread, vì chi phí truy cập chéo node áp lên mọi lần trao đổi dữ liệu chứ không chỉ lúc khởi động.

## Sai lầm thường gặp
- Pin affinity vào CPU không thuộc cpuset hiện tại, nhận EINVAL rồi tưởng là lỗi quyền.
- Di chuyển process sang node khác mà không di chuyển bộ nhớ, khiến truy cập bộ nhớ đi xa.
- Ép cân bằng tải bằng tay khi EAS đang chủ động giữ placement tiết kiệm năng lượng.
- Bật NUMA balancing nhưng lại dùng mbind chặt, rồi ngạc nhiên vì trang không được dời.
- Đánh giá scheduler đa nhân chỉ bằng utilization trung bình mà bỏ qua các lần detach cache-hot.
- Giả định đổi cpuset xong là affinity cũ vẫn còn hiệu lực.

## Tự kiểm tra
1. Nhớ lại: affinity và load balancing khác nhau ở đâu?
   Đáp án: affinity giới hạn tập CPU được phép chạy, balancing dịch chuyển task trong giới hạn đó [C-S09-001].
2. Vận dụng: một process bị migrate sang node khác, điều gì xảy ra với trang của nó?
   Đáp án: trang vẫn ở node cũ cho tới khi migrate_pages hoặc NUMA balancing dời đi [C-S09-005] (chưa xác minh: mới có một nguồn T1).
3. Nhớ lại: cây sched_domain được tổ chức theo thứ tự nào?
   Đáp án: SMT → SMP → NUMA, mỗi CPU có domain cơ sở mở rộng lên qua parent [C-S09-003].
4. Vận dụng: vì sao pin vào CPU 0-15 có thể thất bại dù CPU đó tồn tại?
   Đáp án: cpuset của cgroup có thể lọc bớt, khi đó lời gọi trả EINVAL [C-S09-008] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- sched-domains: https://docs.kernel.org/scheduler/sched-domains.html
- sched_setaffinity(2): https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html
- numactl(8): https://man7.org/linux/man-pages/man8/numactl.8.html
- Energy-aware scheduling: https://docs.kernel.org/scheduler/sched-energy.html
- Scheduler statistics: https://docs.kernel.org/scheduler/sched-stats.html


# S10 — Chuyển ngữ cảnh: cơ chế và chi phí

## Mục tiêu học
- Mô tả được chuỗi bước lưu và khôi phục trạng thái của một lần chuyển ngữ cảnh.
- Phân biệt được chuyển ngữ cảnh giữa hai luồng cùng tiến trình và giữa hai tiến trình khác nhau theo góc nhìn address space và TLB.
- Đánh giá được chi phí trực tiếp lẫn gián tiếp và chọn phép đo phù hợp.

## Tiền đề
- S05 — Dữ liệu kernel theo tiến trình và luồng: Mô tả được vai trò của PCB, TCB và bảng ánh xạ tài nguyên dùng chung.
- S08 — Các chính sách lập lịch cổ điển: So sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng.

## Trực giác
Hãy hình dung mỗi tác vụ là một cuốn sách đang đọc dở. **Context switch** là động tác đánh dấu trang của cuốn hiện tại, đặt nó xuống, nhấc cuốn khác lên và mở đúng trang đã đánh dấu. Nếu hai cuốn nằm chung một kệ, mọi thứ rất nhanh: chỉ đổi cuốn sách. Nhưng nếu cuốn mới đến từ kệ khác, người đọc phải đổi cả hệ thống phân loại (address space), và mọi ghi chú đã chuẩn bị cho cuốn cũ có thể không còn dùng được (TLB, cache). Chi phí của một lần chuyển vì thế không nằm ở động tác đánh dấu trang, mà ở việc môi trường xung quanh có còn khớp hay không. Đây là lý do cùng một lệnh switch có thể rẻ với luồng cùng tiến trình nhưng đắt với tiến trình khác.

## Cơ chế chi tiết

### Chuỗi bước của một lần chuyển
Context switch là chuyển từ task đang chạy sang task khác, gồm: lưu user registers vào kernel stack của task cũ, lưu kernel stack pointer vào task_struct, (nếu cần) đổi address space qua CR3, nạp kernel stack pointer của task mới, khôi phục registers rồi iret về user mode; switch_to() do kiến trúc cung cấp và mặc định được gọi khi runqueue đang khóa [C-S10-001]. Chuỗi này cho thấy hai phần khác bản chất: phần bắt buộc với mọi lần chuyển (lưu và khôi phục ngữ cảnh thanh ghi, stack) và phần chỉ xảy ra khi đổi address space (CR3). Chính phần thứ hai tạo ra khác biệt lớn về chi phí.

Một điểm dễ bỏ sót: switch_to() mặc định được gọi khi runqueue đang khóa. Điều đó có nghĩa là trong suốt quá trình chuyển, các CPU khác muốn thao tác trên runqueue phải chờ, nên một lần chuyển quá dài không chỉ tốn thời gian của hai task liên quan mà còn chặn cả scheduler trên CPU đó. Đây là lý do các đoạn mã switch được tối ưu rất kỹ và tại sao chi phí chuyển ngữ cảnh là một phần của chi phí lập lịch chứ không chỉ là chi phí của riêng task.

### Đổi kernel stack trên x86_64
x86_64 có kernel stack riêng cho mỗi thread (THREAD_SIZE = 4 trang); switch_to() lưu RSP của task cũ vào thread_struct rồi nạp RSP của task mới, sau khi đổi stack thì các lệnh return/iret đọc khung trên stack mới; ngoài ra còn các stack chuyên dụng per-CPU (interrupt stack, IST cho NMI/double fault/MCE) [C-S10-002]. Điểm tinh tế là sau khi đổi RSP, mọi lệnh tiếp theo đọc dữ liệu từ stack mới, nên đoạn mã switch_to phải được viết rất cẩn thận: nó không được đọc biến cục bộ trên stack cũ sau thời điểm đổi.

### Cùng tiến trình hay khác tiến trình
Hai luồng cùng process chia sẻ address space (cùng mm) nên context switch giữa chúng không cần đổi CR3/page tables, chỉ đổi kernel stack và registers; hai process khác nhau phải đổi page tables (CR3), và khi PTI bật phải chuyển giữa bản user/kernel page table, tốn thêm CR3 write; PCID giúp giảm flush TLB khi đổi CR3 [C-S10-007]. Ba mức chi phí vì thế là: luồng cùng process (rẻ nhất), process khác nhưng PCID bật (đắt vừa), process khác khi không có PCID hoặc PTI bật (đắt nhất). Đây là nền tảng để hiểu vì sao các server ưu tiên thread pool thay vì tạo process cho mỗi kết nối.

Cần nhấn mạnh rằng khác biệt giữa ba mức này không chỉ là vài chục cycle: đổi CR3 còn kéo theo TLB mất hiệu lực một phần, nên chi phí thật sự nằm ở các truy cập bộ nhớ đầu tiên sau khi chuyển. Một process vừa được nạp page table mới sẽ có hàng loạt TLB miss trong những microsecond đầu, và đó là lý do các workload nhạy cảm thường cố gắng giữ các luồng phối hợp trong cùng một process.

### Chi phí trực tiếp và gián tiếp
Chuyển ngữ cảnh thường xuyên giảm độ trễ đáp ứng nhưng tốn chi phí: PTI ghi nhận mỗi lần vào/ra kernel phải ghi CR3 tốn khoảng hàng trăm cycle, và mitigation Spectre có thể kèm flush BTB/RSB hay IBPB khi chuyển process; quantum SCHED_RR mặc định 100 ms cho thấy kernel chấp nhận ít chuyển hơn để giữ thông lượng [C-S10-004] (chưa xác minh: mới có một nguồn độc lập). Con số hàng trăm cycle chỉ là phần nổi: cả cache dữ liệu lẫn TLB đều bị ảnh hưởng, và phần chìm này thường lớn hơn phần đo được trực tiếp.

### Đo chuyển ngữ cảnh
Có nhiều mức quan sát: vmstat báo cs (context switch/giây) và in (interrupt/giây); /proc/<pid>/status có voluntary_ctxt_switches và nonvoluntary_ctxt_switches; getrusage có ru_nvcsw/ru_nivcsw; perf_event_open đếm PERF_COUNT_SW_CONTEXT_SWITCHES hoặc ghi PERF_RECORD_SWITCH khi đặt bit context_switch [C-S10-003] (chưa xác minh: mới có một nguồn T1). Phân biệt voluntary và nonvoluntary rất quan trọng: chuyển tự nguyện thường là chờ I/O hoặc khóa, còn chuyển không tự nguyện là bị scheduler lấy CPU.

Chọn mức đo nào phụ thuộc câu hỏi. Nếu cần biết toàn hệ thống đang chuyển ngữ cảnh bao nhiêu lần mỗi giây, vmstat là đủ. Nếu cần biết một process cụ thể bị preempt hay tự nguyện nhường CPU, đọc /proc/<pid>/status và getrusage. Nếu cần biết một lần chuyển cụ thể xảy ra khi nào và giữa hai task nào, phải dùng perf với PERF_RECORD_SWITCH vì chỉ nó ghi lại từng sự kiện thay vì tổng hợp.

### Cạm bẫy: chỉ đếm số lần chuyển
Chỉ đếm số lần chuyển (cs, nvcsw) là bỏ qua chi phí gián tiếp: PTI làm mất global pages nên TLB miss nhiều hơn sau chuyển, và tài liệu TLB nói phải cân bằng giữa invlpg và refill TLB; do đó đo thời gian thuần trong switch_to sẽ đánh giá thấp chi phí thực [C-S10-005] (chưa xác minh: mới có một nguồn độc lập). Muốn đánh giá đúng, cần đo cả thời gian chạy lẫn các bộ đếm TLB/cache miss trước và sau khi tăng tần suất chuyển.

### Lịch sử: từ hardware switch tới software switch
Linux 0.x–1.x dùng hardware context switch qua ljmp tới TSS; từ 2.2 (1999) chuyển sang software switch (đổi ESP/EIP rồi gọi __switch_to bằng C); x86_64 (2.6) dùng chung mô hình software, và PTI/PCID từ thời Meltdown thêm thao tác CR3 vào đường vào/ra kernel [C-S10-006] (chưa xác minh: có nguồn T3). Mô hình software chuyển nhiều logic vào C thay vì để phần cứng làm, đổi lại dễ bảo trì và tối ưu theo từng kiến trúc.

Lịch sử này giải thích vì sao các tài liệu cũ mô tả context switch rất khác tài liệu hiện đại: hardware switch để CPU tự lưu trạng thái qua TSS, còn software switch để kernel chủ động quyết định lưu gì và khi nào. Sự chuyển đổi năm 1999 là bước ngoặt vì từ đó kernel có thể tối ưu theo từng kiến trúc, nhưng cũng có nghĩa là chi phí chuyển ngữ cảnh trở thành thứ phải đo thay vì suy ra từ tài liệu phần cứng.

### Vấn đề mở: PTI, PCID và Spectre
Vấn đề mở: tài liệu PTI còn ghi future work như tránh ghi CR3 nếu giá trị không đổi và cho bật/tắt PTI lúc chạy; với PCID, kernel phải flush cả user lẫn kernel TLB entries, và chi phí IBPB/STIBP cho Spectre v2 vẫn là đánh đổi bảo mật-hiệu năng [C-S10-008] (chưa xác minh: cần đối chiếu thêm nguồn độc lập). Nói cách khác, chi phí chuyển ngữ cảnh ngày nay phụ thuộc cả cấu hình bảo mật, không chỉ kiến trúc phần cứng.

## Ví dụ
Xét hai kịch bản trên cùng một máy. Kịch bản 1: thread A và thread B của cùng một process thay phiên nhau. Lần chuyển chỉ gồm lưu registers vào kernel stack của A, lưu RSP vào thread_struct của A, nạp RSP của B, khôi phục registers của B rồi iret [C-S10-001] [C-S10-002]; address space không đổi nên không có CR3 write [C-S10-007]. Kịch bản 2: process A chuyển sang process B. Thêm bước đổi page tables qua CR3; nếu PTI bật, còn phải chuyển giữa bản page table user và kernel, tốn thêm một lần ghi CR3 khoảng hàng trăm cycle [C-S10-004] [C-S10-007] (chưa xác minh: mới có một nguồn độc lập), chưa kể flush BTB/RSB hoặc IBPB khi Spectre mitigation được bật [C-S10-004].

Đo hai kịch bản này: chạy `vmstat 1` để xem cs toàn hệ thống, đọc `voluntary_ctxt_switches`/`nonvoluntary_ctxt_switches` trong /proc/<pid>/status cho từng process, và dùng perf để đếm PERF_COUNT_SW_CONTEXT_SWITCHES [C-S10-003] (chưa xác minh: mới có một nguồn T1). Kết quả kỳ vọng là cùng một con số cs nhưng thời gian CPU tăng khác nhau: kịch bản 2 thường tốn nhiều hơn vì TLB và page table phải làm lại. Nếu chỉ nhìn cs, hai kịch bản trông giống hệt nhau, đúng như cạm bẫy đã nêu [C-S10-005] (chưa xác minh: mới có một nguồn độc lập).

## Sai lầm thường gặp
- Đếm số lần chuyển ngữ cảnh rồi kết luận về chi phí, bỏ qua TLB và cache miss.
- Đo thời gian thuần trong switch_to và coi đó là toàn bộ chi phí.
- Cho rằng mọi lần chuyển đều đắt như nhau, trong khi chuyển giữa hai luồng cùng process không đổi CR3.
- Bật PTI hoặc Spectre mitigation rồi so sánh hiệu năng với số liệu cũ mà không ghi lại cấu hình.
- Đánh giá độ trễ đáp ứng bằng CPU time thay vì thời gian thực.

## Tự kiểm tra
1. Nhớ lại: một context switch gồm những bước chính nào?
   Đáp án: lưu registers và kernel stack pointer của task cũ, (nếu cần) đổi CR3, nạp stack pointer task mới, khôi phục registers, iret [C-S10-001].
2. Vận dụng: vì sao chuyển giữa hai luồng cùng process rẻ hơn giữa hai process?
   Đáp án: cùng address space nên không cần đổi CR3/page tables, chỉ đổi stack và registers [C-S10-007].
3. Nhớ lại: PTI thêm chi phí gì vào mỗi lần vào/ra kernel?
   Đáp án: ghi CR3 để chuyển giữa page table user và kernel, khoảng hàng trăm cycle [C-S10-004] (chưa xác minh: mới có một nguồn độc lập).
4. Vận dụng: muốn đánh giá đúng chi phí chuyển ngữ cảnh cần đo thêm gì ngoài cs?
   Đáp án: TLB miss, cache miss và thời gian thực, vì chi phí gián tiếp lớn hơn phần trực tiếp [C-S10-005] (chưa xác minh: mới có một nguồn độc lập).

## Đọc thêm
- Kernel stacks: https://docs.kernel.org/arch/x86/kernel-stacks.html
- Page Table Isolation: https://docs.kernel.org/arch/x86/pti.html
- TLB: https://docs.kernel.org/arch/x86/tlb.html
- Spectre: https://docs.kernel.org/admin-guide/hw-vuln/spectre.html
- sched-arch: https://docs.kernel.org/scheduler/sched-arch.html


# S11 — Lập lịch thời gian thực, ưu tiên và starvation

## Mục tiêu học
- Đánh giá được khi nào một tác vụ bị starvation dưới lớp lập lịch thời gian thực và các mức ưu tiên tĩnh.
- Lựa chọn được giữa aging và lớp lập lịch thời gian thực cho một tình huống cụ thể.
- Giải thích được ảnh hưởng của bandwidth RT, nice và quyền hạn lên độ trễ quan sát được.
- Đối chiếu được ba chính sách RT (FIFO, RR, DEADLINE) theo cách chúng chia CPU giữa các luồng.

## Tiền đề
- S08 — Các chính sách lập lịch cổ điển: so sánh được FIFO, SJF, round robin và MLFQ theo trade-off giữa đáp ứng và công bằng; các khái niệm timeslice và độ ưu tiên ở đó là nền để đọc chương này.

## Trực giác
Hãy hình dung một khoa cấp cứu. Bệnh nhân nặng luôn được đưa vào trước; nếu các ca nặng đến liên tục, bệnh nhân nhẹ có thể chờ mãi. Đó chính là starvation dưới lớp ưu tiên cao. Có hai cách phản ứng. Cách thứ nhất là theo dõi thời gian chờ và định kỳ nâng hạng người chờ lâu, tức aging hay priority boost. Cách thứ hai là dành hẳn một khu cấp cứu cho ca thời gian thực, nhưng giới hạn số giờ hoạt động của khu đó để phần bệnh viện còn lại vẫn có thời gian phục vụ. Hệ điều hành cũng chọn giữa hai hướng này: lớp RT luôn thắng, còn aging là cơ chế công bằng cho hàng chờ thường.

## Cơ chế chi tiết

Linux không có một hàng đợi duy nhất mà có nhiều lớp lập lịch xếp chồng. Ở lớp thời gian thực, SCHED_FIFO và SCHED_RR dùng static priority trong khoảng 1-99, và tác vụ chạy dưới chính sách RT luôn được ưu tiên hơn tác vụ SCHED_OTHER. Vì ưu tiên là tĩnh và lớp RT đứng trên, một tác vụ ưu tiên thấp hơn có thể không bao giờ được cấp CPU khi lớp ưu tiên cao liên tục chiếm giữ; trạng thái đó gọi là starvation [C-S11-001]. Vì ưu tiên RT là tĩnh, thứ hạng của một luồng chỉ đổi khi cấu hình thay đổi; chạy lâu không làm nó mất ưu tiên, và đó chính là cơ chế khiến starvation có thể kéo dài vô hạn định. Starvation không phải lỗi cú pháp hay deadlock: tác vụ vẫn runnable, chỉ là không bao giờ tới lượt.

Thứ bậc này giải thích vì sao chỉ cần một tác vụ RT runnable là đủ để preempt tác vụ CFS: lớp RT nằm trên CFS trong thứ bậc scheduling class. SCHED_DEADLINE dùng lập lịch EDF/GEDF theo hạn chót và cũng thuộc nhóm ưu tiên cao hơn SCHED_OTHER [C-S11-002] (chưa xác minh: chưa đủ nguồn đối chiếu độc lập). Nói cách khác, mức ưu tiên không chỉ là con số mà là vị trí trong một cây lớp; con số chỉ có nghĩa bên trong lớp của nó. Khi một tác vụ RT xuất hiện, nó không cần so sánh nice với CFS mà thắng theo vị trí lớp.

Ba chính sách RT chia nhau theo cách khác. SCHED_FIFO chạy đến khi block hoặc bị preempt bởi ưu tiên cao hơn, không có timeslice. SCHED_RR thêm timeslice quay vòng trong cùng mức ưu tiên. SCHED_DEADLINE lập lịch theo bộ ba runtime/deadline/period với EDF [C-S11-013]. Hệ quả của FIFO là hai luồng cùng mức ưu tiên không công bằng với nhau: luồng đang chạy không bị preempt bởi luồng cùng mức, nên luồng thứ hai đói CPU cho đến khi luồng đầu block hoặc gọi sched_yield() [C-S11-005] (chưa xác minh). SCHED_RR vá đúng điểm này: khi hết timeslice, luồng bị xếp vào cuối hàng đợi cùng mức ưu tiên, nhờ đó các luồng cùng mức chia nhau CPU [C-S11-006] (chưa xác minh). Ba chính sách vì thế trả lời ba câu hỏi khác nhau: FIFO hỏi ai đang giữ CPU, RR hỏi chia lượt trong cùng mức thế nào, DEADLINE hỏi hạn chót nào gần nhất. Cùng một mức ưu tiên 50 có thể hành xử rất khác nhau tùy policy đi kèm.

Aging là chiến lược phía công bằng. Với MLFQ, priority boost định kỳ đẩy tác vụ chờ lâu lên hàng ưu tiên cao để tránh starvation; với CFS, việc chọn tác vụ có vruntime nhỏ nhất đóng vai trò aging mềm cho các tác vụ SCHED_OTHER [C-S11-003] (chưa xác minh). Điểm chung: thay vì cố định thứ hạng, hệ điều chỉnh thứ hạng theo thời gian chờ, nên một tác vụ không thể bị bỏ quên vĩnh viễn. Đây là hai triết lý bù trừ khác nhau: lớp RT đặt ưu tiên tuyệt đối rồi giới hạn bằng bandwidth, còn MLFQ và CFS đặt công bằng tương đối rồi điều chỉnh thứ hạng theo thời gian chờ.

Ngay cả lớp RT cũng có van an toàn. RT throttling mặc định cho phép các tác vụ RT dùng 950000 us trong mỗi period 1000000 us, tức 95% CPU, chừa 5% cho tác vụ không RT để tránh hệ thống bị RT chiếm hoàn toàn [C-S11-004] (chưa xác minh). Con số này biến starvation từ tuyệt đối thành tương đối: tác vụ thường vẫn chạy được, nhưng chỉ trong phần thời gian còn lại. Vì 950000 cộng 50000 bằng đúng 1000000 us, phần chừa lại là tham số tính được chứ không phải hệ quả ngẫu nhiên của tải; đổi period sẽ đổi cả tỷ lệ lẫn độ dài chu kỳ.

Ưu tiên RT đánh đổi fairness lấy bảo đảm độ trễ: RT group bandwidth giới hạn tổng thời gian RT chạy, còn SCHED_DEADLINE dùng admission control theo utilization để giữ khả năng đáp ứng [C-S11-007] (chưa xác minh). Cần phân biệt hai thang điều khiển: nice từ -20 đến 19 qua setpriority chỉ tác động lên SCHED_OTHER và không thay đổi static priority của RT; muốn đổi policy/priority RT phải dùng sched_setscheduler hoặc chrt [C-S11-008] (chưa xác minh). Ở mức luồng, pthread_setschedparam đặt policy và priority cho từng luồng, với phạm vi lập lịch explicit theo tham số hoặc inherit theo luồng tạo [C-S11-009] (chưa xác minh). Ba thang điều khiển này độc lập với nhau: nice chỉ có nghĩa ở lớp CFS, policy RT nằm ở lớp trên, còn pthread_setschedparam là API per-thread để đặt cả hai thuộc tính đó.

Quyền hạn là rào chắn cuối: đặt mức ưu tiên RT cao đòi hỏi CAP_SYS_NICE hoặc giới hạn RLIMIT_RTPRIO; nếu thiếu, sched_setscheduler trả về EPERM [C-S11-010] (chưa xác minh). Đây là lý do nhiều lần thử nghiệm RT thất bại ngay ở bước cấu hình thay vì ở thuật toán. Nói cách khác, cấu hình RT là thao tác đặc quyền: mã ứng dụng có thể yêu cầu nhưng quyền hạn quyết định yêu cầu đó có hiệu lực hay không.

Lớp RT của Linux không hình thành một lần. Các mốc: RLIMIT_RTPRIO từ Linux 2.6.12, CFS làm mặc định từ 2.6.23, SCHED_DEADLINE từ Linux 3.14, và API sched_setattr cho deadline; gần đây nhân hỗ trợ thêm chế độ preemption RT [C-S11-012] (chưa xác minh). Mỗi mốc thêm một cách kiểm soát mới thay vì thay thế cách cũ, nên một hệ thống hiện đại phải hiểu nhiều cơ chế cùng lúc. Vì các mốc nối tiếp nhau, một hệ thống hiện đại có thể đồng thời có bandwidth RT, CFS mặc định và DEADLINE; người cấu hình phải biết mình đang tác động lên lớp nào.

Vấn đề còn mở nằm ở cấu hình. SCHED_DEADLINE áp dụng admission control dựa trên utilization; vì bandwidth RT là tài nguyên chia sẻ toàn cục giữa các RT group, chọn tham số sched_rt_runtime_us/period để không làm trượt deadline vẫn là bài toán cấu hình khó [C-S11-014] (chưa xác minh). Không có một công thức duy nhất: cùng một bộ tham số có thể đúng cho tải này và sai cho tải khác. Bài toán càng khó vì tham số đúng phụ thuộc tải thực tế, trong khi bandwidth lại chia sẻ giữa các nhóm chứ không riêng từng nhóm.

## Ví dụ
Một máy chạy đồng thời tác vụ CFS và một luồng SCHED_FIFO mức ưu tiên 50 busy-loop. Vì RT đứng trên CFS, luồng CFS gần như không được chạy cho tới khi luồng RT nhả CPU [C-S11-002] (chưa xác minh). RT throttling chặn trên: luồng RT được dùng tối đa 950000 us mỗi period 1000000 us, nên luồng CFS còn khoảng 50000 us mỗi giây, tức 5% CPU [C-S11-004] (chưa xác minh); tác vụ CFS vẫn runnable nhưng chỉ tiến được trong phần thời gian đó. Nếu thêm luồng FIFO thứ hai cùng mức 50, luồng này không được preempt luồng đầu và phải chờ tới khi luồng đầu block hoặc gọi sched_yield() [C-S11-005] (chưa xác minh). Đổi cả hai sang SCHED_RR, chúng chia nhau từng timeslice trong cùng mức ưu tiên [C-S11-006] (chưa xác minh). Nếu muốn hạ ưu tiên luồng RT bằng nice, thao tác đó không có tác dụng vì nice chỉ tác động SCHED_OTHER [C-S11-008] (chưa xác minh); phải dùng sched_setscheduler hoặc chrt.

Một biến thể khác cho thấy aging hoạt động ở đâu: khi luồng CFS bị RT chiếm gần hết CPU, CFS không tự nâng mình lên trên RT; thay vào đó, trong nội bộ lớp CFS, tác vụ có vruntime nhỏ nhất được chọn trước, đóng vai trò aging mềm cho các tác vụ SCHED_OTHER [C-S11-003] (chưa xác minh). Nói cách khác, aging không vượt qua ranh giới lớp; nó chỉ công bằng trong lớp của nó, còn bandwidth RT mới là thứ bảo vệ lớp dưới.

## Sai lầm thường gặp
- Dùng nice để thay đổi ưu tiên của luồng RT: nice chỉ tác động lên SCHED_OTHER, không thay đổi static priority của RT; phải dùng sched_setscheduler hoặc chrt [C-S11-008] (chưa xác minh).
- Coi SCHED_FIFO là công bằng giữa các luồng cùng mức: luồng đang chạy không bị preempt bởi luồng cùng mức, nên luồng thứ hai có thể đói CPU vô hạn định [C-S11-005] (chưa xác minh).
- Đặt mức ưu tiên RT mà không kiểm tra quyền: thiếu CAP_SYS_NICE hoặc RLIMIT_RTPRIO thì sched_setscheduler trả EPERM [C-S11-010] (chưa xác minh).
- Để luồng RT busy-loop không giới hạn: nó có thể chiếm gần toàn bộ 95% bandwidth mỗi giây, gây spike độ trễ cho tác vụ khác, và chrt khiến cấu hình này rất dễ tạo khi thiếu kiểm soát [C-S11-011] (chưa xác minh).
- Nghĩ rằng SCHED_DEADLINE miễn nhiễm với cấu hình sai: nó vẫn dựa trên admission control theo utilization, và bandwidth RT chia sẻ giữa các nhóm nên tham số period/runtime vẫn phải chọn cẩn thận [C-S11-014] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Starvation là gì trong ngữ cảnh lớp lập lịch thời gian thực? (Cơ chế, đoạn đầu)
2. Vận dụng: Hai luồng SCHED_FIFO cùng mức 50, một luồng busy-loop. Luồng còn lại nhận CPU khi nào? Nếu đổi sang SCHED_RR thì khác gì? (Ví dụ)
3. Nhớ lại: Phân biệt SCHED_FIFO, SCHED_RR và SCHED_DEADLINE theo timeslice và cách chọn tác vụ kế tiếp.
4. Vận dụng: Cần chừa 5% CPU cho tác vụ CFS khi có RT busy-loop; tham số nào quyết định điều đó và đánh đổi là gì? (Cơ chế + Ví dụ)
5. Vận dụng: Một đồng nghiệp chạy `nice -n -20` cho luồng RT và mong nó chạy nhanh hơn. Giải thích vì sao thao tác này không đổi ưu tiên RT và nêu đúng công cụ cần dùng. (Sai lầm thường gặp)

## Đọc thêm
- https://man7.org/linux/man-pages/man7/sched.7.html — tổng quan các policy, mức ưu tiên và quyền hạn.
- https://docs.kernel.org/scheduler/sched-rt-group.html — bandwidth RT và throttling.
- https://docs.kernel.org/scheduler/sched-deadline.html — SCHED_DEADLINE và admission control.
- https://docs.kernel.org/scheduler/sched-design-CFS.html — CFS, vruntime và lớp SCHED_OTHER.
- https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf — MLFQ, priority boost và aging.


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


# S13 — Khóa: spinlock, mutex và futex

## Mục tiêu học
- Phân biệt được spinlock, mutex và futex theo cách chúng chờ và nơi chúng chờ.
- Giải thích được cách test-and-set/CAS dựng nên spinlock và nhu cầu memory barrier đi kèm.
- Chọn được loại khóa phù hợp theo độ dài critical section và phạm vi chia sẻ.
- Đọc được trace futex wait/wake ở mức word user-space.

## Tiền đề
- S12 — Race condition và nhu cầu mutual exclusion: xác định được critical section và điều kiện hình thành race condition; chương này xây cơ chế khóa để bảo vệ critical section đó.

## Trực giác
Ba cách chờ khác nhau có thể hình dung như ba kiểu xếp hàng ở cửa. Spinlock là đứng ngay trước cửa và liên tục thử nắm tay nắm: nhanh nếu cửa mở ngay, nhưng phí sức nếu phải chờ lâu. Mutex là lấy số, ngồi xuống ghế chờ, được gọi mới đứng dậy: tốt khi chờ dài nhưng có chi phí gọi và đánh thức. Futex là chiếc chuông cửa thông minh: bình thường không ai gọi ai, chỉ khi có tranh chấp mới bấm chuông đánh thức người ngủ. Ba cơ chế không thay thế nhau; chúng trả lời cùng một câu hỏi với chi phí khác nhau ở các độ dài chờ khác nhau.

## Cơ chế chi tiết

Spinlock là khóa quay chờ (busy-wait) tại chỗ nên chỉ dùng cho critical section rất ngắn và không được ngủ khi đang giữ; mutex là sleeping lock đưa luồng vào wait-queue; futex là cơ chế kernel wait/wake trên một word user-space để xây mutex hiệu quả [C-S13-001]. Ba cơ chế này nằm ở ba tầng khác nhau: spinlock và mutex là chính sách khóa, còn futex là primitive kernel mà thư viện dùng để cài đặt mutex. Khác biệt cốt lõi nằm ở trạng thái chờ: quay tại chỗ tiêu CPU, còn ngủ trong wait-queue không tiêu CPU nhưng phải trả độ trễ đánh thức.

Test-and-set/atomic exchange đủ để dựng spinlock; compare-and-swap mạnh hơn, cho phép kiểm tra giá trị và đổi nguyên tử, từ đó xây ticket lock và các cấu trúc không khóa [C-S13-003]. Điều này giải thích vì sao spinlock chỉ cần một lệnh atomic tối thiểu, còn các cấu trúc phức tạp hơn cần CAS: CAS trả lời được câu hỏi giá trị có còn đúng như tôi thấy không trong cùng một thao tác. Nói cách khác, spinlock là khóa rẻ nhất về số lệnh nhưng đắt nhất về CPU khi phải chờ, còn CAS mở đường cho các cấu trúc retry an toàn thay vì giữ khóa.

Trong nhân, spinlock (đặc biệt raw_spinlock_t) vô hiệu hóa preemption và tùy biến thể IRQ vì giữ khóa trong atomic context không được ngủ [C-S13-004] (chưa xác minh). Hệ quả là critical section dưới spinlock phải cực ngắn: trong lúc giữ khóa không ai được ngủ, và các biến thể IRQ còn phải chặn cả ngắt vì lý do đó.

Trên kiến trúc weak memory, barrier như smp_mb/smp_wmb đảm bảo thứ tự quan sát được; atomic RMW vừa nguyên tử vừa mang ngữ nghĩa ordering tùy mức được chọn [C-S13-005] (chưa xác minh). Khóa không chỉ là cờ nguyên tử mà còn là hàng rào: thao tác lấy và nhả khóa phải ngăn compiler và CPU dời truy cập ra ngoài critical section. Nếu thiếu ràng buộc đó, một luồng có thể thấy khóa đã nhả trong khi dữ liệu bên trong vẫn còn cũ.

Futex cung cấp FUTEX_WAIT (ngủ nếu word còn giá trị mong đợi) và FUTEX_WAKE (đánh thức waiter); thư viện như glibc dùng fast path CAS ở user space và chỉ gọi futex khi tranh chấp, nên mutex không vào kernel ở đường không tranh chấp [C-S13-006] (chưa xác minh). Fast path đó là lý do futex quan trọng: chi phí syscall chỉ trả khi thật sự phải ngủ. Việc FUTEX_WAIT kiểm tra giá trị mong đợi trước khi ngủ cũng chính là cơ chế tránh ngủ nhầm khi word đã đổi giữa lúc quyết định và lúc vào kernel.

Spinlock thắng khi chờ ngắn (tránh chi phí ngủ/thức), mutex thắng khi chờ dài; mutex của Linux còn optimistic spinning trước khi ngủ để kết hợp ưu điểm hai bên [C-S13-007] (chưa xác minh). Đây là cùng một trade-off được tối ưu bằng cách quay chờ một lúc rồi mới ngủ: không quá phí như spinlock thuần, cũng không ngủ quá sớm như mutex thuần.

Mutex có các loại normal/error-checking/recursive/adaptive; trylock trả EBUSY thay vì chặn, hữu ích để tránh deadlock khi không thể chờ [C-S13-002] (chưa xác minh). Mutex dùng chung giữa tiến trình cần thuộc tính pshared; spinlock process-shared cũng cần PTHREAD_PROCESS_SHARED nhưng đây chỉ là tùy chọn POSIX nên không phải nền tảng nào cũng hỗ trợ [C-S13-008] (chưa xác minh). Trylock đặc biệt hữu ích trong giao thức khóa lồng nhau: nếu không lấy được khóa thứ hai, luồng có thể nhả khóa thứ nhất thay vì chờ vô hạn.

Các loại khóa trả lời các nhu cầu khác nhau: mutex là một người giữ và ngủ được; spinlock quay chờ và không ngủ; rwlock cho nhiều reader hoặc một writer với tùy chọn ưu tiên reader/writer; seqlock cho writer không bị chặn còn reader đọc lockless và retry khi sequence lẻ hoặc đổi [C-S13-011] (chưa xác minh). Từ mutex đến seqlock là một phổ: càng cho phép nhiều song song thì càng đòi hỏi người đọc hiểu rõ ngữ nghĩa mà mình đang dựa vào. Với seqlock, cái giá dồn về phía reader vì họ phải retry, trong khi writer không bao giờ bị chặn.

Hai lỗi kinh điển: khóa theo thứ tự ngược nhau giữa các luồng gây deadlock, và thiếu memory barrier khiến ghi dữ liệu bị nhìn thấy sau khi công bố cờ/khóa [C-S13-009]. Cả hai đều không phải lỗi cú pháp; chúng là lỗi của giao thức khóa, nên chỉ đọc từng hàm khóa riêng lẻ sẽ không thấy. Điểm chung là thứ tự: thứ tự lấy khóa giữa các luồng, và thứ tự nhìn thấy bộ nhớ trong một luồng.

Futex được merge từ Linux 2.5.7 (năm 2002, Franke và cộng sự) để thay cho việc mỗi thao tác khóa đều phải gọi syscall nặng; nó tách fast path user-space khỏi slow path kernel [C-S13-010] (chưa xác minh). Đây là mốc biến khóa user-space từ chỗ mỗi lần khóa là một lần vào nhân thành chỗ chỉ vào nhân khi tranh chấp.

Các primitive lock-free/wait-free tránh deadlock nhưng mở ra vấn đề ABA, fairness/progress guarantee và chi phí memory ordering; GCC cung cấp __atomic builtins với 6 mức memory order để lập trình viên tự chọn [C-S13-012] (chưa xác minh). Vấn đề còn mở nằm ở chỗ: bỏ khóa không có nghĩa là bỏ đi sự cần thiết phải suy nghĩ về thứ tự và tiến triển; cái giá chuyển từ chờ khóa sang suy luận.

Đọc một khóa trong mã thực tế vì thế nên đi theo ba câu hỏi. Câu hỏi thứ nhất là tầng: đây là khóa user-space hay khóa nhân [C-S13-001]. Câu hỏi thứ hai là cơ chế chờ: quay tại chỗ hay ngủ trong wait-queue, và critical section dài bao lâu để quyết định [C-S13-007] (chưa xác minh). Câu hỏi thứ ba là ngữ nghĩa bộ nhớ: khóa có kèm barrier đủ mạnh để công bố dữ liệu an toàn không [C-S13-005] (chưa xác minh). Trả lời được ba câu hỏi đó thường quan trọng hơn việc nhớ cú pháp API cụ thể.

## Ví dụ
Xét một futex-based mutex với word = 0 nghĩa là chưa khóa. T1 chạy CAS(0 → 1) thành công và vào critical section mà không gọi syscall nào. T2 chạy CAS(0 → 1) thất bại, thấy word = 1, bèn gọi FUTEX_WAIT với giá trị mong đợi 1 và ngủ trong kernel. Khi T1 rời critical section, nó ghi word = 0 rồi gọi FUTEX_WAKE để đánh thức T2. T2 thức dậy, thử CAS(0 → 1) lại; nếu thành công thì vào critical section, nếu thất bại thì lặp lại vòng chờ. Toàn bộ trace này chỉ đi vào kernel ở đúng hai chỗ: lúc T2 ngủ và lúc T1 đánh thức [C-S13-006] (chưa xác minh), đúng như mô tả futex là cơ chế wait/wake trên một word user-space [C-S13-001].

Một biến thể cho thấy giá trị mong đợi quan trọng thế nào: nếu T1 nhả khóa và đưa word về 0 trước khi T2 kịp gọi FUTEX_WAIT, lời gọi của T2 thấy word không còn bằng 1 nên trả về ngay thay vì ngủ. T2 thử CAS lại và thành công, nên không có wakeup nào bị mất [C-S13-006] (chưa xác minh).

Với spinlock, trace ngắn hơn: CPU1 giữ khóa, CPU2 lặp atomic exchange cho tới khi thấy khóa nhả. Không có syscall, không có wait-queue, chỉ có vòng lặp và lệnh atomic [C-S13-003]. Trong nhân, biến thể spinlock còn tắt preemption trong lúc giữ, nên người giữ khóa không bị chính CPU đó preempt [C-S13-004] (chưa xác minh).

So sánh hai trace: futex mutex trả giá bằng hai syscall khi có tranh chấp, còn spinlock trả giá bằng vòng lặp CPU. Với critical section vài chục lệnh, vòng lặp rẻ hơn; với critical section dài, hai syscall rẻ hơn nhiều so với hàng triệu vòng lặp [C-S13-007] (chưa xác minh).

## Sai lầm thường gặp
- Ngủ (ví dụ chờ I/O) khi đang giữ spinlock: đây chính là điều mà atomic context của kernel cấm [C-S13-004] (chưa xác minh).
- Giữ spinlock cho critical section dài: lãng phí CPU quay chờ, trong khi mutex sẽ thắng khi chờ dài [C-S13-007] (chưa xác minh).
- Khóa nhiều khóa theo thứ tự ngược nhau giữa các luồng: gây deadlock [C-S13-009].
- Thiếu memory barrier khi công bố dữ liệu: người đọc có thể thấy cờ trước khi thấy dữ liệu mà cờ bảo vệ [C-S13-009].
- Dùng mutex thường cho vùng nhớ chia sẻ giữa tiến trình thay vì mutex pshared: hành vi không xác định [C-S13-008] (chưa xác minh).
- Tin rằng lock-free là không cần ordering: các primitive lock-free vẫn phải chọn mức memory order và đối mặt ABA, fairness [C-S13-012] (chưa xác minh).
- Coi trylock như khóa thường: nó trả EBUSY thay vì chặn, nên mã phải xử lý nhánh thất bại [C-S13-002] (chưa xác minh).
- Dùng futex trực tiếp thay vì qua thư viện: FUTEX_WAIT chỉ ngủ nếu word còn giá trị mong đợi, nên tự cài đặt phải xử lý đúng trường hợp word đổi giữa chừng [C-S13-006] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Phân biệt spinlock, mutex và futex theo nơi chờ và cách chờ.
2. Nhớ lại: Test-and-set đủ dựng spinlock; CAS thêm được gì?
3. Vận dụng: Với futex word = 0, mô tả trace khi hai luồng tranh nhau và chỉ ra syscall nào xảy ra ở đâu.
4. Vận dụng: Critical section dài 2 ms giữ spinlock trên hệ 4 CPU: vì sao đây là lựa chọn tồi? (Cơ chế + Ví dụ)
5. Phân biệt: rwlock và seqlock khác nhau ở điểm nào về writer/reader?
6. Vận dụng: Một mutex nằm trong vùng mmap chia sẻ giữa hai tiến trình; cần thuộc tính gì?
7. Nhớ lại: Vì sao spinlock trong nhân phải tắt preemption?
8. Vận dụng: Hai luồng lấy L1 rồi L2 theo thứ tự ngược nhau. Mô tả deadlock và cách sửa bằng quy ước thứ tự khóa toàn cục.
9. Nhớ lại: Vì sao futex không vào kernel ở đường không tranh chấp?

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf — xây khóa từ atomic primitive.
- https://docs.kernel.org/locking/spinlocks.html — spinlock trong nhân Linux.
- https://docs.kernel.org/locking/mutex-design.html — thiết kế mutex và optimistic spinning.
- https://man7.org/linux/man-pages/man2/futex.2.html — FUTEX_WAIT/FUTEX_WAKE và fast path.
- https://docs.kernel.org/locking/seqlock.html — seqlock và reader retry.
- https://docs.kernel.org/core-api/wrappers/memory-barriers.html — memory barrier trong nhân.


# S14 — Biến điều kiện, semaphore và monitor

## Mục tiêu học
- Áp dụng được **condition variable** hoặc **semaphore** để giải quyết bài toán producer–consumer.
- Giải thích được khác biệt giữa Hoare và Mesa semantics và hệ quả khi viết vòng chờ.
- Chọn được primitive phù hợp giữa semaphore, condition variable và monitor.
- Nhận diện được lỗi dùng if thay vì while quanh cond_wait.

## Tiền đề
- S13 — Khóa: spinlock, mutex và futex: giải thích được cách dựng spinlock/mutex từ atomic và vai trò futex; chương này dùng mutex làm nền cho condvar và monitor, và quy tắc pshared ở đó cũng áp dụng cho semaphore.

## Trực giác
Hãy hình dung một phòng chờ có bảng trắng chung. Condition variable giống một chiếc chuông cửa không có bộ nhớ: ai bấm chuông thì người đang chờ được đánh thức, nhưng nếu chuông reo trước khi ai đó kịp ngồi chờ thì sự kiện đó mất, không được lưu lại. Semaphore giống quầy phát vé: còn vé thì vào ngay, hết vé thì phải chờ, và mỗi người vào lấy một vé, ra trả lại một vé. Monitor giống căn phòng chỉ có một chìa khóa kèm nhiều chuông: muốn xem bảng trắng phải có chìa, và khi chờ một điều kiện thì trả chìa rồi ngồi chờ tiếng chuông tương ứng. Hiểu ai giữ gì và sự kiện có được ghi nhớ hay không là chìa để chọn đúng primitive.

## Cơ chế chi tiết

**Condition variable** là đối tượng chờ/báo không lưu trạng thái, luôn gắn với một mutex; **semaphore** là bộ đếm hỗ trợ hai thao tác P (giảm, chờ) và V (tăng); monitor gói trạng thái chia sẻ cùng mutex và các condition variable trong một đơn vị đồng bộ [C-S14-001]. Ba primitive này giải cùng một bài toán với mức trừu tượng khác nhau: condvar là tín hiệu thuần, semaphore là bộ đếm, monitor là gói trọn trạng thái và đồng bộ. Vì thế ba primitive không cạnh tranh nhau: chúng là ba mức của cùng một ý tưởng, từ tín hiệu đến bộ đếm đến gói trạng thái.

Semaphore đếm tài nguyên. Giá trị của nó không bao giờ âm: sem_wait giảm khi giá trị lớn hơn 0 và chặn khi bằng 0, còn sem_post tăng và đánh thức waiter [C-S14-002] (chưa xác minh). Điều này nghĩa là bộ đếm tự nó đã là trạng thái: không cần biến phụ để nhớ còn bao nhiêu đơn vị tài nguyên, và phép P/V chính là giao thức duy nhất mà hai bên phải theo.

Condition variable bắt buộc phải đi kèm mutex: pthread_cond_wait mở khóa mutex và ngủ nguyên tử, rồi khóa lại trước khi trả về, nên predicate luôn được bảo vệ [C-S14-009] (chưa xác minh). Việc mở khóa và ngủ là một thao tác nguyên tử chính là lý do không thể tự viết chuỗi unlock rồi sleep bằng tay: sẽ có khe hở giữa hai bước để luồng khác chen vào. Đây cũng là lý do condvar không thể dùng một mình: nó không có chỗ để lưu predicate.

Khi đã ngủ, luồng được đánh thức theo một trong hai ngữ nghĩa. Với Hoare semantics, luồng được signal nhận khóa và chạy ngay; với Mesa semantics (hầu hết hệ thống hiện đại), luồng signal chỉ chuyển waiter sang ready queue, waiter phải giành lại khóa và kiểm tra lại điều kiện, nên phải dùng vòng lặp while [C-S14-004]. Đây là khác biệt về ai chạy sau signal: Hoare chuyển quyền chủ động cho waiter, Mesa trả waiter về hàng chờ để cạnh tranh khóa lại. Khác biệt này ảnh hưởng trực tiếp đến cách viết vòng chờ: với Mesa, mỗi lần thức dậy là một lần phải kiểm tra lại.

Hệ quả trực tiếp là dùng if thay vì while quanh pthread_cond_wait là lỗi, vì Mesa semantics cho phép thức dậy giả (spurious wakeup) và waiter có thể bị luồng khác giành mất điều kiện; while kiểm tra lại predicate mỗi lần thức [C-S14-010]. Quy tắc thực hành: điều kiện luôn được kiểm tra trong vòng lặp, và vòng lặp đó nằm dưới mutex.

Tín hiệu có hai mức: pthread_cond_signal đánh thức ít nhất một waiter, còn pthread_cond_broadcast đánh thức tất cả waiter trên cùng condition variable [C-S14-005] (chưa xác minh). Chọn sai mức có thể gây mất wakeup hoặc đánh thức thừa; broadcast là lựa chọn an toàn khi nhiều waiter chờ các predicate khác nhau, còn signal đủ khi mọi waiter chờ cùng một điều kiện. Mức tín hiệu vì thế là một phần của giao thức, không chỉ là tối ưu hiệu năng.

Bài toán mẫu là bounded buffer. Với semaphore, dùng empty/full đếm số slot và một mutex bảo vệ buffer; với condition variable, dùng not_empty/not_full cùng mutex và kiểm tra điều kiện trong while trước mỗi lần chờ [C-S14-006] (chưa xác minh). Hai cách cài cùng một bài toán cho thấy semaphore phù hợp với đếm, còn condvar phù hợp với điều kiện phức tạp.

Phạm vi chia sẻ quyết định cách khởi tạo: semaphore dùng chung giữa tiến trình cần sem_init với pshared, còn condition variable được khởi tạo qua pthread_cond_init (có thể kèm attribute) và dùng trong cùng tiến trình theo phạm vi pthread [C-S14-007] (chưa xác minh). Đây là cùng một quy tắc như với mutex ở S12: đối tượng đồng bộ phải khớp với phạm vi bộ nhớ mà nó bảo vệ.

Về đánh đổi, semaphore phù hợp cho đếm tài nguyên và tín hiệu đơn giản (một giá trị, không cần khóa đi kèm), còn condvar cộng mutex linh hoạt hơn cho điều kiện phức tạp vì cho phép kiểm tra predicate tùy ý trong critical section [C-S14-008] (chưa xác minh). Nói cách khác, semaphore mã hóa còn bao nhiêu, còn condvar mã hóa điều kiện nào đang đúng.

Vấn đề kinh điển là lost wakeup: xảy ra khi signal đến trước khi waiter kịp ngủ; API hiện đại giảm rủi ro bằng cách yêu cầu giữ mutex khi kiểm tra predicate và signal, hỗ trợ timedwait, và broadcast khi nhiều waiter cùng chờ một điều kiện [C-S14-013] (chưa xác minh). Đây là lý do condvar không lưu trạng thái lại cần mutex: mutex chính là bộ nhớ tạm bảo vệ predicate, còn condvar chỉ là kênh báo. Nói cách khác, lost wakeup là lỗi của thứ tự giữa kiểm tra và ngủ, không phải lỗi của bản thân condvar.

Lịch sử: Dijkstra đưa ra semaphore như primitive hợp nhất cho đồng bộ; Hoare và Hansen phát triển monitor với condition variable, sau đó Mesa (Lampson/Redell) định nghĩa lại semantics thức dậy mà hầu hết hệ thống ngày nay dùng [C-S14-011] (chưa xác minh). Ba cái tên tương ứng ba câu hỏi: làm sao đếm tài nguyên, làm sao gói trạng thái, và khi đánh thức thì ai chạy.

Monitor và message passing là hai hướng khác nhau: monitor đồng bộ hóa trạng thái chia sẻ bằng mutex và condition variable trong một đối tượng; message passing thay chia sẻ bộ nhớ bằng kênh thông điệp, ví dụ POSIX message queue cho phép tiến trình gửi/nhận thông điệp có ưu tiên mà không cần khóa chung [C-S14-012] (chưa xác minh). Lựa chọn này quyết định ai sở hữu trạng thái: monitor giữ trạng thái chung, message passing chuyển trạng thái qua thông điệp.

Trong nhân Linux, completion là primitive kiểu barrier chờ hoàn thành sự kiện một lần (tương tự condition variable cho sự kiện), được liệt kê cùng mutex và seqlock trong tài liệu locking của kernel [C-S14-003] (chưa xác minh). Nó cho thấy mô hình condvar không chỉ là chuyện user-space mà còn là khuôn mẫu chung cho đồng bộ trong nhân.

## Ví dụ
Xét bounded buffer sức chứa 4 với semaphore empty = 4, full = 0 và mutex = 1. Producer gọi sem_wait(empty), empty giảm còn 3, rồi khóa mutex, đặt item vào buffer, mở khóa và sem_post(full) làm full tăng lên 1. Consumer gọi sem_wait(full), full giảm còn 0, khóa mutex, lấy item, mở khóa và sem_post(empty) làm empty về 4. Nếu producer chạy trước khi có ai tiêu thụ, empty giảm dần 4 → 3 → 2 → 1 → 0; lần sem_wait(empty) tiếp theo chặn cho tới khi consumer trả slot [C-S14-002] (chưa xác minh) [C-S14-006] (chưa xác minh).

Cùng bài toán với condvar: mutex, not_empty, not_full và biến count. Producer giữ mutex, kiểm tra while (count == 4) cond_wait(not_full, mutex), đặt item, tăng count, signal(not_empty), mở khóa. Consumer giữ mutex, kiểm tra while (count == 0) cond_wait(not_empty, mutex), lấy item, giảm count, signal(not_full), mở khóa. Nếu producer dùng if thay vì while, sau khi thức dậy nó có thể thấy buffer đã đầy trở lại do luồng khác chen vào, và ghi tràn: đây đúng là lỗi mà while ngăn chặn [C-S14-010]. Với Mesa semantics, việc thức dậy không bảo đảm điều kiện còn đúng, nên lần kiểm tra lại là bắt buộc [C-S14-004].

Một trace khác với semaphore: empty = 1 và hai producer cùng chạy. P1 gọi sem_wait(empty), empty về 0 và vào buffer; P2 gọi sem_wait(empty) và bị chặn. Consumer lấy một item, gọi sem_post(empty), empty về 1 và đánh thức P2 [C-S14-002] (chưa xác minh). Nếu có hai consumer cùng chờ full, một signal chỉ đánh thức một người; broadcast mới đánh thức cả hai [C-S14-005] (chưa xác minh).

## Sai lầm thường gặp
- Dùng if thay vì while quanh pthread_cond_wait: thức dậy giả hoặc bị luồng khác giành mất điều kiện dẫn tới đọc/ghi sai [C-S14-010].
- Gọi signal khi không giữ mutex: predicate có thể đổi giữa lúc kiểm tra và lúc signal, gây lost wakeup [C-S14-013] (chưa xác minh).
- Dùng semaphore cho predicate phức tạp: semaphore chỉ đếm, không cho kiểm tra điều kiện tùy ý trong critical section [C-S14-008] (chưa xác minh).
- Khởi tạo semaphore hoặc condvar sai phạm vi: thiếu pshared khi dùng chung giữa tiến trình [C-S14-007] (chưa xác minh).
- Chỉ signal một waiter khi nhiều waiter chờ cùng một điều kiện: dùng broadcast [C-S14-005] (chưa xác minh).
- Dùng signal khi nhiều waiter chờ các predicate khác nhau: có thể đánh thức nhầm người và để người đúng ngủ mãi; broadcast an toàn hơn [C-S14-005] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Condition variable khác semaphore ở điểm nào về trạng thái được lưu?
2. Nhớ lại: Hoare và Mesa semantics khác nhau thế nào, và vì sao phải dùng while?
3. Vận dụng: Viết trace bounded buffer với empty = 1, full = 0 khi producer và consumer chạy đồng thời; chỉ ra chỗ bị chặn.
4. Vận dụng: Trong bounded buffer dùng condvar, điều gì xảy ra nếu producer dùng if thay vì while và bị đánh thức giả?
5. Phân biệt: monitor và message passing khác nhau ở cách xử lý trạng thái chia sẻ?
6. Vận dụng: Semaphore dùng chung giữa hai tiến trình cần khởi tạo thế nào?
7. Nhớ lại: Vì sao condition variable không thể hoạt động nếu không có mutex?
8. Vận dụng: Với empty = 1 và hai producer, mô tả ai bị chặn và ai đánh thức ai khi consumer trả slot.

## Đọc thêm
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf — semaphore và producer–consumer.
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf — condition variable, Mesa semantics.
- https://man7.org/linux/man-pages/man7/sem_overview.7.html — tổng quan semaphore POSIX.
- https://man7.org/linux/man-pages/man3/pthread_cond_wait.3.html — API chờ condvar.
- https://man7.org/linux/man-pages/man7/mq_overview.7.html — message queue POSIX.
- https://docs.kernel.org/scheduler/completion.html — completion trong nhân.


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


# S16 — Lỗi đồng thời thường gặp

## Mục tiêu học

- Xác định được lost wakeup, TOCTOU và tranh chấp khóa trong một đoạn mã đồng thời cụ thể.
- Phân tích được vì sao mẫu access() cộng open() tạo khe hở bảo mật và openat2() thu hẹp khe hở đó.
- Đánh giá được đánh đổi giữa khóa thô và khóa mịn theo mức tranh chấp thực tế.

## Tiền đề

- S14 — Biến điều kiện, semaphore và monitor: Áp dụng được condition variable hoặc semaphore để giải quyết bài toán producer–consumer.
- S15 — Deadlock và các chiến lược xử lý: Trình bày được bốn điều kiện Coffman, cách phòng tránh hoặc phát hiện deadlock và cơ chế priority inheritance/priority ceiling.

## Trực giác

Hãy hình dung lỗi đồng thời như ba kiểu tai nạn quanh cùng một cánh cửa. Kiểu thứ nhất: người bảo vệ hét lên mở cửa trong khi người cần vào còn đang đi trên hành lang; tín hiệu đã phát mà không ai nhận, người đó đến nơi thì cửa im lìm. Kiểu thứ hai: nhân viên kiểm tra vé cho bạn rồi mới mở cổng, nhưng giữa hai bước có kẻ đổi tấm vé; bạn được mở cổng bằng thứ chưa từng được kiểm. Kiểu thứ ba: cả tòa nhà chỉ có một cửa quay, ai cũng muốn qua, người thua phải chờ hoặc quay tại chỗ. Ba kiểu này không phải lỗi hiếm gặp mà là ba họ lỗi lặp lại khắp mã nhiều luồng, mỗi họ đòi một cách phòng thủ khác nhau.

## Cơ chế chi tiết

Lost wakeup. Khi một luồng chờ trên condition variable, thứ tự giữa thao tác ngủ và thao tác phát tín hiệu quyết định sống còn của nó. Lost wakeup là lỗi khi tín hiệu signal/broadcast được gửi trước khi luồng chờ thực sự ngủ trên condition variable, nên tín hiệu bị mất và luồng chờ ngủ vô hạn; OSTEP khuyến nghị giữ mutex khi signal và kiểm tra điều kiện bằng vòng while [C-S16-001]. Nguyên nhân gốc là signal chỉ đánh thức ai đang ngủ tại đúng thời điểm phát, nó không ghi nhớ sự kiện cho người đến sau.

Ví dụ kinh điển trong OSTEP làm cơ chế hiện rõ: luồng cha chờ biến done khác 0; nếu luồng con đặt done = 1 và signal trước khi cha kịp gọi wait thì signal không có ai nhận, cha ngủ mãi; cách sửa là dùng biến trạng thái, kiểm tra bằng while và signal khi đang giữ khóa [C-S16-006]. Biến trạng thái đóng vai trò bộ nhớ của sự kiện, vòng while buộc luồng thức dậy kiểm tra lại sự thật thay vì tin vào tín hiệu, còn giữ khóa khi signal bịt khe giữa lúc kiểm tra và lúc ngủ.

TOCTOU. Lỗi check-then-act xuất hiện khi quyết định được chốt ở một thời điểm nhưng tài nguyên được dùng ở thời điểm khác. TOCTOU (time-of-check to time-of-use) là lớp lỗi như vậy: quyết định dựa trên trạng thái tại thời điểm kiểm tra nhưng tài nguyên có thể bị thay đổi trước khi dùng, tương ứng với khái niệm *atomicity violation* mà Lu và cộng sự định nghĩa là vùng mã được định nguyên tử nhưng không được thực thi nguyên tử [C-S16-002].

Biểu hiện kinh điển nằm ở lớp file: access() kiểm tra quyền bằng real UID/GID (và capability của tiến trình gọi), trong khi open() kiểm tra bằng effective ID; khoảng thời gian giữa hai lời gọi cho phép kẻ tấn công thay đường dẫn hoặc symlink để open() mở đối tượng khác với đối tượng đã kiểm tra, nên man page cảnh báo đây là lỗ hổng bảo mật và khuyến nghị tránh mẫu code này [C-S16-004]. Điểm tinh tế là hai lời gọi còn không kiểm tra cùng một đại lượng: real ID so với effective ID, nên ngay cả khi không có kẻ tấn công, kết luận của access() cũng không bảo chứng cho quyết định của open().

API hiện đại thu hẹp khe hở bằng cách dời quyết định vào bên trong thao tác: openat2() giảm TOCTOU bằng cách phân giải đường dẫn nguyên tử với các ràng buộc RESOLVE_BENEATH, RESOLVE_IN_ROOT, RESOLVE_NO_SYMLINKS, RESOLVE_NO_MAGICLINKS hoặc RESOLVE_NO_XDEV, thay vì kiểm tra tách rời rồi mới mở [C-S16-005]. Nguyên tắc chung là thay câu hỏi rồi hành động bằng hành động kèm ràng buộc khiến câu trả lời không thể đổi giữa chừng.

Tranh chấp khóa. Lock contention là tình trạng nhiều luồng cùng tranh một khóa, khiến luồng thua phải spin-wait hoặc ngủ; OSTEP đánh giá khóa theo ba trục: loại trừ tương hỗ, công bằng và hiệu năng (không tranh chấp, tranh chấp, trên nhiều CPU) [C-S16-003]. Ba trục này giải thích vì sao một khóa đúng đắn vẫn có thể là khóa tồi: nó giữ được loại trừ nhưng mất công bằng, hoặc mất hiệu năng khi tranh chấp.

Khóa thô (coarse-grained) dễ lập luận và ít nguy cơ sai thứ tự khóa hơn, nhưng làm giảm mức đồng thời vì nhiều luồng phải xếp hàng trên cùng một khóa; khóa mịn tăng song song nhưng đòi hỏi quy ước thứ tự khóa chặt chẽ để tránh deadlock [C-S16-007] (chưa xác minh: chỉ tổng hợp từ tài liệu T1, chưa có đo đạc độc lập). Ở tầng kernel, mutex tối ưu trường hợp không tranh chấp bằng fastpath cmpxchg, thử optimistic spinning ở midpath khi chủ khóa đang chạy, và chỉ ngủ ở slowpath; thiết kế này đánh đổi độ phức tạp lấy hiệu năng khi tranh chấp [C-S16-008] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Các loại khóa kernel được chia theo khả năng ngủ, cục bộ CPU và quay; sleeping lock không được lồng trong spinning lock, nên lựa chọn khóa thô hay mịn còn bị ràng buộc bởi ngữ cảnh thực thi [C-S16-009] (chưa xác minh: chỉ có một nguồn T1).

Phân loại triệu chứng. Ba khái niệm hay bị gộp chung nhưng nhìn vào ba thứ khác nhau. Deadlock là các luồng chờ nhau theo chu trình nên không luồng nào tiến được; livelock là các luồng vẫn chạy và thử lại (ví dụ trylock lặp) nhưng không ai tiến, khác deadlock ở chỗ không bị treo hẳn [C-S16-012] (chưa xác minh: chỉ có một nguồn T1). Data race được định nghĩa ở mức ngôn ngữ: hai truy cập bộ nhớ xung đột (cùng địa chỉ, ít nhất một là ghi), xảy ra đồng thời ở các luồng khác nhau và ít nhất một là plain access; triệu chứng là kết quả không xác định chứ không nhất thiết treo như deadlock [C-S16-013] (chưa xác minh: hai nguồn T1 nhưng chưa kiểm chứng độc lập). Nói ngắn: deadlock nhìn đồ thị chờ, livelock nhìn tiến triển, data race nhìn truy cập bộ nhớ.

Mẫu double-checked locking. Mẫu này (kiểm tra nhanh không khóa rồi kiểm tra lại dưới khóa) sai khi lần kiểm tra đầu đọc biến chia sẻ trong lúc luồng khác có thể đang khởi tạo ghi giá trị: đó là atomicity violation hoặc order violation, vì giả định nguyên tử giữa check và use không được thực thi; cách sửa bền vững là dùng condition variable hoặc khóa cho toàn bộ chuỗi kiểm tra-khởi tạo [C-S16-010] (chưa xác minh: hai nguồn T1 là tài liệu hướng dẫn, chưa có thực nghiệm độc lập).

Bức tranh thực nghiệm. Lu và cộng sự (ASPLOS 2008) phân tích các bug đồng thời đã được tìm và sửa trong MySQL, Apache, Mozilla và OpenOffice: tổng cộng 105 bug, trong đó 74 non-deadlock và 31 deadlock; khoảng 97% bug non-deadlock là atomicity violation hoặc order violation [C-S16-011] (chưa xác minh: chỉ có nguồn T1 tóm tắt trong OSTEP). Con số này đáng nhớ vì nó nói rằng phần lớn lỗi không phải deadlock mà là những lỗi khó thấy hơn: mã trông đúng thứ tự nhưng không được thực thi nguyên tử, hoặc sai thứ tự nhìn thấy giữa các luồng.

Công cụ phát hiện. KCSAN dùng sampling và soft watchpoint nên phân tích không toàn diện (có thể bỏ sót, tức false negative), chậm khoảng 5 lần khi khởi động trên hệ 8 CPU, và chỉ mô hình hóa được một phần quy tắc memory ordering của LKMM; phương án happens-before như KTSAN cần shadow memory lớn (khoảng 4 trang metadata cho mỗi trang bộ nhớ) và dễ false positive nếu thiếu hiểu biết về primitive đồng bộ [C-S16-014] (chưa xác minh: chỉ có một nguồn T1). OSTEP nhận định khi công cụ kiểm tra tự động phát triển, chúng nên tập trung vào atomicity violation và order violation vì đây là phần lớn bug non-deadlock gặp trong triển khai thực tế [C-S16-015] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Ví dụ 1 — lost wakeup. Đoạn mã sai dưới đây dùng if thay vì while và phát tín hiệu khi chưa chắc cha đang ngủ:

```
parent:                          child:
  lock(m)                          lock(m)
  if (done == 0)                   done = 1
      wait(c, m)   // ngủ         signal(c)   // không ai nhận
  unlock(m)                        unlock(m)
```

Trace thời gian: cha kiểm tra done bằng 0, chưa kịp ngủ thì con chạy, đặt done bằng 1, phát signal vào hư không, rồi cha mới ngủ; cha ngủ mãi vì không còn ai đánh thức [C-S16-006]. Bản sửa đổi cả ba chi tiết:

```
parent:                          child:
  lock(m)                          lock(m)
  while (done == 0)                done = 1
      wait(c, m)                   signal(c)
  unlock(m)                        unlock(m)
```

So sánh hai phiên bản: ở bản sai, điều kiện được đọc đúng một lần trước khi ngủ, nên nếu nó đổi trong khe giữa đọc và ngủ thì quyết định đã lỗi thời; ở bản đúng, điều kiện được đọc lại sau mỗi lần thức dậy, còn tín hiệu được phát trong vùng khóa nên không thể chen vào giữa lúc kiểm tra và lúc ngủ [C-S16-006]. Đây là lý do OSTEP khuyến nghị giữ mutex khi signal và dùng while: hai thói quen nhỏ này loại bỏ toàn bộ lớp lost wakeup mà không cần thêm cơ chế nào [C-S16-001].

Ví dụ 2 — TOCTOU trên đường dẫn. Một chương trình kiểm tra rồi mở file:

```
T0: access(path, W_OK)      -> OK, dựa trên real UID
T1: kẻ tấn công thay path bằng symlink trỏ nơi khác
T2: open(path, O_WRONLY)    -> mở đối tượng khác, dựa trên effective ID
```

Khoảng giữa T0 và T2 chính là khe hở: quyết định ở T0 không còn mô tả đối tượng được mở ở T2 [C-S16-004]. openat2() với RESOLVE_NO_SYMLINKS hoặc RESOLVE_BENEATH buộc phân giải đường dẫn tuân ràng buộc ngay trong lời gọi mở, nên không còn khoảng để thay đổi [C-S16-005]. Điểm đáng chú ý là cách sửa không phải khóa chặt hơn hay kiểm tra kỹ hơn, mà là gộp kiểm tra và sử dụng thành một thao tác nguyên tử do kernel thực hiện.

## Sai lầm thường gặp

- Dùng if thay vì while quanh cond_wait, hoặc phát signal khi không giữ khóa: đây chính là hai điều kiện nuôi lost wakeup [C-S16-001].
- Kiểm tra rồi mới hành động trên đường dẫn hoặc tài nguyên chia sẻ mà không có thao tác nguyên tử, ví dụ access() rồi open() [C-S16-004].
- Tin rằng khóa mịn luôn nhanh hơn khóa thô: khi tranh chấp cao, chi phí quản lý nhiều khóa có thể lớn hơn lợi ích song song thu được [C-S16-003].
- Kết luận race đã hết vì chạy lại vài lần thấy sạch: lỗi đồng thời không tất định, một lần chạy sạch không chứng minh điều gì (xem thêm chương S15 về deadlock).
- Coi deadlock là dạng duy nhất của lỗi đồng thời: phần lớn bug non-deadlock là atomicity hoặc order violation [C-S16-011] (chưa xác minh: chỉ có nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Ba trục OSTEP dùng để đánh giá một khóa là gì? (Đáp án: loại trừ tương hỗ, công bằng, hiệu năng ở ba tình huống không tranh chấp, tranh chấp và nhiều CPU — mục Cơ chế chi tiết.)
2. Vận dụng: Một chương trình gọi access() rồi open() trên đường dẫn do người dùng cung cấp. Kẻ tấn công làm được gì trong khoảng giữa hai lời gọi? (Đáp án: thay đường dẫn hoặc symlink để open() mở đối tượng khác đối tượng đã kiểm tra.)
3. Nhớ lại: Phân biệt deadlock và livelock. (Đáp án: deadlock chờ nhau theo chu trình, treo hẳn; livelock vẫn chạy và thử lại nhưng không tiến.)
4. Vận dụng: Vì sao phải dùng while chứ không phải if quanh cond_wait? (Đáp án: luồng thức dậy phải kiểm tra lại điều kiện thật, vì tín hiệu có thể bị mất hoặc điều kiện có thể đã đổi bởi luồng khác.)

## Đọc thêm

- OSTEP, Condition Variables: https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf
- OSTEP, Common Concurrency Problems: https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf
- man-pages, access(2): https://man7.org/linux/man-pages/man2/access.2.html
- man-pages, openat2(2): https://man7.org/linux/man-pages/man2/openat2.2.html


# S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ

## Mục tiêu học

- Mô tả được các vùng của không gian địa chỉ và loại dữ liệu nào sống ở vùng nào.
- Đọc được một dòng của /proc/pid/maps và giải thích ý nghĩa từng trường.
- Phân tích được cách exec dựng lại bố cục địa chỉ, và vì sao bố cục đó khác nhau giữa 32-bit và 64-bit.

## Tiền đề

- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác

Hãy hình dung không gian địa chỉ như một khu phố được quy hoạch: mỗi dãy nhà là một vùng với chức năng riêng. Dãy cửa hàng chỉ đọc là phần mã lệnh; kho hàng mở rộng dần là heap; ban công mọc ngược xuống là stack; các lô đất thuê thêm nằm rải rác là vùng ánh xạ của thư viện và file. Số nhà thì liên tục từ đầu đến cuối phố, nhưng các tòa nhà thật có thể nằm rời rạc trên bản đồ vật lý. Chính vì thế mới cần một lớp dịch địa chỉ để chương trình cứ dùng số nhà liền mạch mà không phải biết vị trí thật của từng tòa.

## Cơ chế chi tiết

Không gian địa chỉ là góc nhìn bộ nhớ của chương trình đang chạy, chứa code (text), stack (biến cục bộ, tham số, địa chỉ trả về) và heap (bộ nhớ cấp phát động), cùng các vùng khác như dữ liệu tĩnh; mọi địa chỉ chương trình người dùng nhìn thấy đều là địa chỉ ảo [C-S17-001]. Điều này đúng kể cả khi chương trình in ra một con trỏ: con số đó là chỉ số trong không gian địa chỉ ảo, không phải vị trí trong RAM vật lý.

Trên Linux, /proc/pid/maps liệt kê từng vùng bộ nhớ đã ánh xạ với địa chỉ bắt đầu-kết thúc, quyền đọc/ghi/thực thi/chia sẻ, offset, thiết bị, inode và tên đường dẫn; các pseudo-path gồm [stack] cho stack của main thread, [stack:tid] cho stack của luồng (đã bỏ từ Linux 4.5), [heap], [vdso] và [anon:name] [C-S17-002]. Đây là cửa sổ quan sát trực tiếp nhất vào không gian địa chỉ: mỗi dòng là một dải liên tục có cùng thuộc tính, và tập hợp các dòng chính là bản đồ khu phố nói trên.

Bố cục đó không phải sinh ra từ hư không mà do exec dựng lại. execve() thay chương trình đang chạy bằng chương trình mới và khởi tạo mới stack, heap và các đoạn data (khởi tạo và chưa khởi tạo), đồng thời không giữ lại các memory mapping cũ; với ELF động, interpreter trong PT_INTERP (thường là ld-linux) được dùng để nạp các shared object cần thiết [C-S17-003]. Nói cách khác, exec là thao tác phá và xây lại toàn bộ khu phố, chỉ giữ lại những gì kernel thiết lập cho chương trình mới.

Phần xây đó dựa trên mô tả của file thực thi. File ELF mô tả các đoạn nạp được bằng PT_LOAD với p_vaddr, p_memsz, p_flags (PF_R/PF_W/PF_X); kernel dùng các mô tả này để dựng các VMA, mỗi VMA là một dải địa chỉ ảo liên tục có cùng thuộc tính, được quản lý trong mm_struct chia sẻ giữa các luồng [C-S17-004]. Vì mm_struct dùng chung giữa các luồng trong cùng tiến trình, mọi luồng nhìn thấy cùng một bản đồ địa chỉ; thứ khác nhau giữa các luồng chỉ là stack riêng và trạng thái thực thi.

Heap không được cấp trọn khi exec: brk()/sbrk() dịch chuyển program break, điểm kết thúc đoạn dữ liệu, để mở rộng hoặc thu hẹp heap; các vùng mmap và vùng của thư viện được đặt riêng trong không gian 64-bit thay vì chen giữa stack và heap như mô hình 32-bit cổ điển [C-S17-005]. Đây là điểm hay bị hiểu nhầm: hình ảnh kinh điển với heap mọc lên và stack mọc xuống gặp nhau ở giữa chỉ còn đúng một phần; trên 64-bit, thư viện và mmap chiếm những khoảng riêng, còn khoảng trống giữa stack và heap chủ yếu để heap lớn dần.

Đánh đổi cốt lõi của mô hình này là địa chỉ ảo liên tục cho chương trình dùng con trỏ và mảng một cách tự nhiên, che giấu việc các trang thật có thể nằm rời rạc trong bộ nhớ vật lý; đổi lại OS và phần cứng phải dịch mỗi truy cập qua bảng trang/TLB, tốn chi phí không gian và thời gian [C-S17-007] (chưa xác minh: chỉ có một nguồn T1). Cùng đánh đổi đó hiện ra ở mức API với mmap(): ánh xạ file vào không gian địa chỉ tránh copy dữ liệu, nhưng bố cục vùng ánh xạ có thể thay đổi giữa các phiên bản Linux/libc, nên dùng MAP_FIXED là nguy hiểm và nên thay bằng MAP_FIXED_NOREPLACE [C-S17-008] (chưa xác minh: chỉ có một nguồn T1).

Hai cơ chế bảo vệ của vùng nhớ đáng nhớ vì chúng giải thích nhiều lỗi thực tế. Stack tăng tự động khi chạm trang guard dưới mapping với MAP_GROWSDOWN, nhưng khi mapping đã chạm mapping thấp hơn thì truy cập guard page gây SIGSEGV; giới hạn kích thước tham số/stack còn chịu ràng buộc RLIMIT_STACK [C-S17-009] (chưa xác minh: chỉ có một nguồn T1). Sau munmap(), mọi tham chiếu tới địa chỉ trong dải đã gỡ là tham chiếu bộ nhớ không hợp lệ (SIGSEGV); mprotect() đổi quyền truy cập của trang nên truy cập trái quyền cũng sinh SIGSEGV, đây là cơ chế nền của lỗi use-after-free/tràn vùng [C-S17-010] (chưa xác minh: hai nguồn T1 nhưng chưa kiểm chứng độc lập).

Bố cục hiện đại là kết quả của một chặng lịch sử thiết kế dài. Câu hỏi thiết kế ban đầu rất cụ thể: đặt code, stack và heap ở đâu để không lãng phí khoảng trống giữa hai đầu mọc ngược nhau? OSTEP kể lại đường đi: máy đầu tiên chạy chương trình ở địa chỉ vật lý; multiprogramming/time-sharing đặt nhiều tiến trình trong bộ nhớ; base/bounds rồi segmentation giải quyết việc đặt từng đoạn code/stack/heap ở nơi khác nhau; paging tiếp đó chia không gian thành khối cố định để tránh phân mảnh ngoài của segmentation [C-S17-011] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Dấu vết của thiết kế segmentation vẫn còn trên x86-64 ở cơ chế segment base cho FS/GS dùng cho TLS, được điều khiển bởi arch_prctl(ARCH_SET_FS/ARCH_SET_GS) [C-S17-012] (chưa xác minh: chỉ có một nguồn T1). Đọc /proc/pid/maps ngày nay chính là đọc kết quả của chuỗi quyết định đó: mỗi dòng là một VMA với quyền riêng, đúng như segmentation từng làm ở mức đoạn [C-S17-002] [C-S17-004].

Khác biệt 32-bit và 64-bit đáng nắm vì nó giải thích vì sao các bài học cũ không áp nguyên được. ELF32 định nghĩa kiến trúc 32-bit với không gian địa chỉ tối đa 4 GB, còn ELF64 dùng cho 64-bit; trên x86-64 với 4-level page tables, user space chiếm khoảng 128 TB đầu và kernel mappings nằm ở nửa địa chỉ cao (dạng bù âm), 5-level mở rộng user space lên khoảng 64 PB [C-S17-013] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Để chạy binary cũ trên kernel 64-bit, personality() có các cờ ADDR_LIMIT_32BIT (giới hạn không gian địa chỉ 32 bit) và ADDR_COMPAT_LAYOUT (bố cục địa chỉ kiểu legacy) [C-S17-014] (chưa xác minh: hai nguồn T1).

Hai chủ đề còn mở nối thẳng vào bảo mật. ASLR ngẫu nhiên hóa bố cục không gian địa chỉ và có thể tắt bằng cờ personality ADDR_NO_RANDOMIZE (thường dùng cho debug); vì bố cục không cố định giữa các lần chạy, code ghi cứng địa chỉ (MAP_FIXED) dễ vỡ hoặc bị khai thác ghi đè mapping của luồng khác [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1). Tagged address trên x86-64 qua LAM (Linear Address Masking) nới lỏng kiểm tra canonicality để cho phép tạo alias cho vùng user space; tài liệu nhân cũng ghi nhận LAM_SUP tương tự cho kernel space, đây là khu vực còn phải tiếp tục xử lý khi các layout không gian địa chỉ tiếp tục mở rộng [C-S17-016] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Đọc /proc/self/maps của một tiến trình đang chạy, một dòng điển hình có dạng:

```
00400000-00452000 r-xp 00000000 08:02 173521 /usr/bin/dbus-daemon
```

Cùng một file thường xuất hiện nhiều vùng với quyền khác nhau: r-xp cho text, r--p cho rodata, rw-p cho data; kèm các dòng riêng cho [heap], [stack], [stack:tid] và [vdso] [C-S17-006] (chưa xác minh: chỉ có một nguồn T1). Cách đọc một dòng: cột đầu là khoảng địa chỉ ảo; cột quyền gồm r/w/x và p (private) hoặc s (shared); offset là vị trí trong file được ánh xạ; thiết bị và inode chỉ ra nguồn; cuối dòng là đường dẫn hoặc pseudo-path [C-S17-002]. Với dòng trên, vùng 00400000-00452000 là text chỉ đọc và thực thi của dbus-daemon, offset 0 trong file, inode 173521 trên thiết bị 08:02. Các dòng tiếp theo của cùng file sẽ có offset tăng dần và quyền khác đi, phản ánh đúng cách kernel dựng VMA từ các PT_LOAD [C-S17-004].

Một thí nghiệm nhỏ: chạy cùng chương trình hai lần và in địa chỉ của một biến local cùng một biến toàn cục. Địa chỉ local thường đổi mỗi lần chạy vì ASLR dịch các vùng như stack, thư viện và mmap; điều đáng học là bố cục không cố định giữa các lần chạy, nên mọi suy luận dựa trên địa chỉ cứng đều mong manh [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1).

Ví dụ về luồng: một tiến trình tạo thêm luồng bằng pthread_create, rồi in /proc/self/maps từ bên trong luồng đó. Bản đồ sẽ có thêm các dải stack riêng cho từng luồng, trong khi text, heap và thư viện vẫn là một bộ duy nhất vì mm_struct chia sẻ [C-S17-004]. Trước Linux 4.5, các stack của luồng hiện ra với pseudo-path [stack:tid]; từ 4.5 trở đi chúng không còn được đánh dấu như vậy nữa, nên muốn phân biệt stack chính và stack luồng phải dựa vào vị trí và kích thước thay vì tên [C-S17-002].

## Sai lầm thường gặp

- Vẽ heap và stack mọc ngược gặp nhau ở giữa như mô hình 32-bit rồi suy luận vị trí thư viện: trên 64-bit, mmap và thư viện nằm ở vùng riêng [C-S17-005].
- Dùng MAP_FIXED để ép địa chỉ vì muốn tái tạo bố cục cũ: nó có thể ghi đè mapping hợp lệ của luồng khác; hãy dùng MAP_FIXED_NOREPLACE [C-S17-008] (chưa xác minh: chỉ có một nguồn T1).
- Giả định địa chỉ in ra ổn định giữa các lần chạy: ASLR chủ động thay đổi chúng [C-S17-015] (chưa xác minh: chỉ tổng hợp từ hai nguồn T1).
- Truy cập vùng đã munmap hoặc đã mprotect sang quyền khác rồi kết luận chương trình chậm chứ không phải sai: hậu quả là SIGSEGV [C-S17-010] (chưa xác minh: hai nguồn T1).
- Cho rằng stack tự lớn vô hạn: nó bị chặn bởi mapping kế cận và RLIMIT_STACK [C-S17-009] (chưa xác minh: chỉ có một nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Kể tên các vùng chính của không gian địa chỉ và một loại dữ liệu sống ở mỗi vùng. (Đáp án: text cho mã, stack cho biến cục bộ và địa chỉ trả về, heap cho cấp phát động, cộng dữ liệu tĩnh và các vùng mmap — mục Cơ chế chi tiết.)
2. Vận dụng: Một dòng maps có quyền r--p. Vùng đó có thể dùng để chạy mã hay ghi dữ liệu không? (Đáp án: không; thiếu x nên không thực thi được, thiếu w nên không ghi được.)
3. Nhớ lại: Vì sao mm_struct được chia sẻ giữa các luồng nhưng mỗi luồng vẫn có stack riêng? (Đáp án: mm_struct quản lý chung không gian địa chỉ và các mapping; stack là vùng riêng của từng luồng, thể hiện qua [stack:tid] trước Linux 4.5.)
4. Vận dụng: Bạn thấy địa chỉ của một biến local đổi sau mỗi lần chạy. Giải thích bằng cơ chế đã học. (Đáp án: ASLR ngẫu nhiên hóa bố cục không gian địa chỉ, nên không được giả định địa chỉ ổn định giữa các lần chạy.)

## Đọc thêm

- OSTEP, Address Spaces: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf
- man-pages, proc_pid_maps(5): https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html
- Linux kernel docs, Process Addresses: https://docs.kernel.org/mm/process_addrs.html
- man-pages, mmap(2): https://man7.org/linux/man-pages/man2/mmap.2.html


# S18 — Cấp phát động và phân mảnh bộ nhớ

## Mục tiêu học

- Giải thích được sự khác nhau giữa phân mảnh nội bộ và phân mảnh ngoài bằng ví dụ cụ thể.
- Mô tả được chu trình split/coalesce của allocator free-list và các biến thể binning trong glibc.
- Chẩn đoán được ba lỗi kinh điển của cấp phát động: double free, dùng sau free và tràn heap.

## Tiền đề

- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.

## Trực giác

Hãy hình dung bộ nhớ như một bãi đỗ xe dài. Cấp phát động là việc tài xế đến xin một chỗ trống bất kỳ lúc nào và trả lại khi đi: người quản bãi phải tìm chỗ vừa đủ, cắt bớt chỗ thừa, và khi ai đó trả chỗ thì gộp các chỗ trống cạnh nhau thành một khoảng lớn hơn. Phân mảnh nội bộ là chiếc xe nhỏ đỗ trong ô lớn hơn mức cần: chỗ thừa nằm ngay trong chỗ đã cấp. Phân mảnh ngoài là bãi còn tổng cộng nhiều chỗ trống nhưng rải rác, không chỗ nào đủ dài cho một xe tải. Cả hai đều làm giảm dung lượng hữu dụng mà không có byte nào biến mất. Điều đáng nhớ là hai loại phân mảnh cần hai thước đo khác nhau: một bên đo trên từng chunk đã cấp, một bên đo trên toàn bộ các mảnh trống.

## Cơ chế chi tiết

Cấp phát động là việc chương trình xin và trả bộ nhớ trong lúc chạy (malloc/free trên heap), khác với stack được cấp tự động theo lời gọi hàm; heap là đoạn dữ liệu mở rộng qua brk/sbrk hoặc các vùng mmap [C-S18-001]. Vì kích thước yêu cầu chỉ biết lúc chạy, allocator phải quản lý một kho bộ nhớ hỗn hợp: cấp, thu hồi và tái sử dụng các khối có kích thước khác nhau.

Hai loại phân mảnh giải thích vì sao kho đó hao hụt dần. Internal fragmentation là phần không gian dư nằm bên trong chunk đã cấp (do header, alignment hoặc chia khối lũy thừa hai), còn external fragmentation là free space bị chia thành nhiều mảnh rời rạc: tổng đủ lớn nhưng không mảnh nào đủ lớn liên tục cho yêu cầu [C-S18-002]. Phân mảnh nội bộ đo được ngay trên từng chunk; phân mảnh ngoài chỉ lộ ra khi một yêu cầu hợp lý bị từ chối dù tổng chỗ trống còn nhiều. malloc_usable_size() trả về kích thước khả dụng có thể lớn hơn kích thước yêu cầu do chi tiết cài đặt allocator, và giá trị này chỉ dùng cho chẩn đoán/thống kê: bằng chứng trực tiếp cho phân mảnh nội bộ phía người dùng [C-S18-003] (chưa xác minh: chỉ có một nguồn T1).

Cơ chế nền của allocator user-space là free list. Allocator giữ free list các chunk rảnh; khi cấp phát, nó tìm chunk đủ lớn và split phần dư, khi giải phóng thì đưa chunk trở lại danh sách và coalesce với các chunk kề để chống phân mảnh ngoài [C-S18-004]. Split trả lại phần thừa cho cộng đồng, coalesce hàn các mảnh kề nhau lại; thiếu coalesce, bộ nhớ sẽ vỡ vụn dù mọi thao tác free đều đúng.

glibc malloc thêm nhiều tầng tối ưu trên nền đó: fastbins cho các block cùng kích thước nhỏ (không merge ngay để cấp phát nhanh, cấu hình qua M_MXFAST), arena riêng cho từng nhóm luồng và ngưỡng mmap động (M_MMAP_THRESHOLD) để chuyển block lớn sang mmap thay vì mở rộng heap bằng sbrk [C-S18-005]. Các tầng này đánh đổi bộ nhớ lấy tốc độ: fastbins giữ mảnh nhỏ chưa gộp, arena giảm tranh chấp khóa giữa các luồng, còn ngưỡng mmap tránh việc một block lớn chiếm chỗ trong heap mãi mãi. Để nhìn thay vì đoán, malloc_info() xuất trạng thái allocator dưới dạng XML (các heap/arena, fast và rest totals, system current/max, aspace), cho phép quan sát phân mảnh thực tế của từng arena [C-S18-006] (chưa xác minh: chỉ có một nguồn T1).

Phía kernel có kiến trúc khác hẳn vì đối tượng cấp phát đa dạng và nhạy cảm hơn. Ở kernel, slab allocator quản lý các object cache cùng kích thước (segregated free list), lấy slab từ page/buddy allocator khi thiếu và trả lại khi slab rỗng; kmalloc phục vụ cấp phát nhỏ còn vmalloc cho vùng liên tục ảo không cần liên tục vật lý [C-S18-007] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Nói cách khác, user-space allocator đối mặt với yêu cầu kích thước tùy ý, còn kernel biết trước các loại object và tối ưu theo từng loại.

Các chính sách chọn chunk là nơi phân mảnh ngoài sinh ra hoặc bị kìm lại. Ví dụ OSTEP với free list [10, 30, 20] và yêu cầu 15: best fit chọn 20 và để lại mảnh 5 (mảnh nhỏ khó dùng), worst fit chọn 30 để lại 15, first fit cũng chọn 30 nhưng dừng tìm sớm hơn; chuỗi cấp phát xen kẽ nhỏ/lớn vì vậy sinh nhiều mảnh nhỏ rời rạc [C-S18-008] (chưa xác minh: chỉ có một nguồn T1). Best fit giảm lãng phí bằng cách chọn chunk nhỏ nhất đủ lớn nhưng phải duyệt toàn bộ free list; first fit nhanh hơn vì dừng ở chunk đầu phù hợp nhưng có thể làm ô nhiễm đầu danh sách bằng các mảnh nhỏ, nên thường kết hợp free list sắp theo địa chỉ để coalesce dễ hơn [C-S18-009] (chưa xác minh: chỉ có một nguồn T1).

Ở tầng thấp hơn, buddy allocator đạt tốc độ và coalescing đơn giản (chia đôi theo lũy thừa 2, buddy chỉ khác một bit địa chỉ) nhưng trả giá bằng phân mảnh nội bộ vì chỉ cấp khối lũy thừa hai; segregated/slab nhanh cho các object hot và giảm phân mảnh theo kích thước nhưng phải quyết định bao nhiêu bộ nhớ dành cho từng pool [C-S18-010] (chưa xác minh: hai nguồn T1). Ràng buộc alignment cũng là một nguồn phân mảnh nội bộ có chủ đích: posix_memalign() trả về địa chỉ là bội số của alignment (lũy thừa hai, bội số sizeof(void*)), nên block cấp thực tế có thể lớn hơn yêu cầu [C-S18-011] (chưa xác minh: chỉ có một nguồn T1).

Ba lỗi kinh điển của cấp phát động đều liên quan tới metadata. free() trên con trỏ không do malloc cấp hoặc đã được free trước đó là undefined behavior; dùng con trỏ sau khi free (dangling pointer) có thể crash hoặc ghi đè dữ liệu hợp lệ vì vùng nhớ đã được tái cấp cho đối tượng khác [C-S18-012]. Buffer overflow trên heap (cấp thiếu một byte rồi strcpy) ghi quá cuối chunk, có thể phá header/metadata của chunk kế và là nguồn nhiều lỗ hổng bảo mật; header thường chứa size và magic để allocator kiểm tra [C-S18-013]. Vì metadata nằm ngay cạnh dữ liệu, một lần ghi lố một byte có thể biến lần malloc tiếp theo thành con trỏ tùy ý.

glibc có các kiểm tra tùy chọn hỗ trợ dò các lỗi này: M_CHECK_ACTION quyết định in thông báo hoặc abort khi phát hiện lỗi như double free, mcheck() cài hook kiểm tra tính nhất quán của heap và báo các trạng thái MCHECK_HEAD/MCHECK_TAIL/MCHECK_FREE; các công cụ này không phát hiện mọi lỗi [C-S18-014] (chưa xác minh: chỉ có một nguồn T1).

Lịch sử allocator là lịch sử các đánh đổi tốc độ, không gian và khả năng mở rộng. OSTEP mô tả tiến hóa từ allocator free-list cơ bản (split/coalesce, first/best/worst fit) sang segregated lists kiểu slab của Bonwick, buddy allocator, rồi các cấu trúc cây cân bằng và allocator cho máy nhiều CPU (Hoard, Berger et al.) [C-S18-015] (chưa xác minh: chỉ có một nguồn T1). Trong glibc hiện đại, allocator tạo thêm arena khi phát hiện tranh chấp mutex, và chiến lược per-thread pool tương tự jemalloc/tcmalloc được ghi nhận là hướng tối ưu khi contention cao [C-S18-016] (chưa xác minh: chỉ có một nguồn T1). So sánh hai kiến trúc chính: buddy allocator quản lý bộ nhớ vật lý theo khối lũy thừa hai với coalesce đệ quy theo buddy, đơn giản và nhanh nhưng lãng phí do phân mảnh nội bộ; slab allocator xây trên các trang đó để phục vụ object nhỏ cùng kích thước, cấp phát O(1) theo cache và giữ object ở trạng thái đã khởi tạo, nhưng bị giới hạn theo từng loại cache [C-S18-017] (chưa xác minh: hai nguồn T1).

Hai hướng còn mở nhắm vào an toàn bộ nhớ. MTE trên arm64 gắn 4-bit tag cho mỗi 16-byte granule, so logical tag (bits 59-56 của địa chỉ) với allocation tag khi truy cập, và có các chế độ sync/async/asym báo SIGSEGV; giới hạn còn mở gồm không có match-all tag cho user, kernel không kiểm tra mọi truy cập phụ thuộc chế độ, và tag có thể bị xóa bởi MADV_DONTNEED/MADV_FREE [C-S18-018] (chưa xác minh: chỉ có một nguồn T1). Page Table Check là cơ chế hardening tùy chọn phát hiện double mapping (ví dụ anonymous trang read/write được map hai lần) và crash kernel ngay khi phát hiện, nhưng có chi phí hiệu năng/bộ nhớ nên mặc định tắt: đảm bảo an toàn bộ nhớ hiện vẫn là các lớp kiểm tra bổ sung có đánh đổi [C-S18-019] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Xét free list gồm ba chunk kích thước 10, 30, 20 (theo thứ tự trong danh sách) và một yêu cầu cấp 15. Ba chính sách cho ba kết quả:

```
free list: [10] -> [30] -> [20], request = 15

best fit : duyệt hết, chọn 20  -> còn mảnh 5   (khó tái sử dụng)
worst fit: duyệt hết, chọn 30  -> còn mảnh 15  (vừa cho yêu cầu sau)
first fit: dừng sớm, chọn 30  -> còn mảnh 15  (nhanh, nhưng đầu list dễ nhiễm mảnh nhỏ)
```

Sau nhiều vòng cấp phát xen kẽ nhỏ và lớn, danh sách sẽ đầy mảnh 5, 3, 7 rời rạc: tổng chỗ trống có thể đủ cho một yêu cầu 20 nhưng không mảnh nào đủ lớn liên tục, đúng định nghĩa phân mảnh ngoài [C-S18-002]. Nếu allocator coalesce các mảnh kề sau mỗi lần free, ba mảnh rời rạc có thể nhập lại thành một khoảng lớn [C-S18-004]. Điểm mấu chốt là chất lượng của danh sách phụ thuộc lịch sử: cùng một tập chunk rảnh, thứ tự và cách gộp quyết định yêu cầu tiếp theo thành công hay thất bại. Đó cũng là lý do các allocator thực tế giữ nhiều bin theo kích thước thay vì một danh sách duy nhất [C-S18-005].

Một bài tập đối chiếu: giả sử chương trình cấp 1000 block 24 byte rồi free xen kẽ các block chẵn. malloc_usable_size() trên mỗi block sẽ trả về nhiều hơn 24 do alignment và header, phần dư đó là phân mảnh nội bộ [C-S18-003] (chưa xác minh: chỉ có một nguồn T1). Nếu sau đó xin một block 64 byte và allocator không gộp được các block lẻ, yêu cầu có thể thất bại dù tổng số block đã free là hàng trăm: đó là phân mảnh ngoài [C-S18-002]. Bài tập này cho thấy hai loại phân mảnh có thể cùng tồn tại và phải đo bằng hai thước khác nhau. Một cách kiểm tra khác là theo dõi thời gian: nếu chương trình chậm dần và RSS tăng trong khi số đối tượng sống không đổi, nhiều khả năng allocator đang giữ các mảnh không gộp được thay vì rò rỉ thật.

## Sai lầm thường gặp

- free hai lần cùng một con trỏ hoặc free con trỏ không do malloc cấp: undefined behavior, thường biểu hiện muộn ở lần malloc kế tiếp [C-S18-012].
- Dùng con trỏ sau khi free: vùng nhớ có thể đã được tái cấp, nên ghi qua nó sẽ phá dữ liệu của đối tượng mới [C-S18-012].
- Cấp thiếu một byte rồi strcpy: tràn sang header chunk kế và làm hỏng metadata của allocator [C-S18-013].
- Kết luận rò rỉ bộ nhớ chỉ dựa vào RSS tăng: RSS tăng có thể là phân mảnh hoặc arena phình ra, cần đối chiếu malloc_info() trước khi kết luận [C-S18-006] (chưa xác minh: chỉ có một nguồn T1).
- Tin rằng allocator trả đúng kích thước đã xin: usable size thường lớn hơn, và phần dư đó là phân mảnh nội bộ [C-S18-003] (chưa xác minh: chỉ có một nguồn T1).
- Đo phân mảnh ngoài bằng tổng free space: con số tổng không cho biết mảnh liên tục lớn nhất, mà chính nó mới quyết định yêu cầu lớn có thành công hay không [C-S18-002].

## Tự kiểm tra

1. Nhớ lại: Phân biệt phân mảnh nội bộ và phân mảnh ngoài. (Đáp án: nội bộ là chỗ dư bên trong chunk đã cấp; ngoài là free space rời rạc, tổng đủ nhưng không mảnh liên tục nào đủ.)
2. Vận dụng: Với free list [8, 12, 20] và yêu cầu 10, best fit chọn chunk nào và để lại bao nhiêu? (Đáp án: chọn 12, còn mảnh 2.)
3. Nhớ lại: Split và coalesce làm gì trong allocator free-list? (Đáp án: split cắt phần thừa khi cấp; coalesce gộp chunk kề khi free để chống phân mảnh ngoài.)
4. Vận dụng: Một chương trình crash trong malloc lần sau dù không gọi hàm lạ. Kể hai nguyên nhân khả dĩ liên quan metadata. (Đáp án: double free hoặc tràn heap ghi đè header chunk kế.)

## Đọc thêm

- OSTEP, Free Space Management: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf
- OSTEP, Memory API: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf
- man-pages, malloc(3): https://man7.org/linux/man-pages/man3/malloc.3.html
- Linux kernel docs, Slab allocator: https://docs.kernel.org/mm/slab.html


# S19 — Paging, bảng trang và TLB

## Mục tiêu học

- Giải thích được cách địa chỉ ảo được tách thành các trường và dịch qua bảng trang nhiều cấp.
- Phân tích được vai trò của TLB trong chuyển địa chỉ và vì sao miss TLB đắt hơn miss cache thường.
- Đánh giá được đánh đổi giữa trang lớn và trang nhỏ theo áp lực bảng trang và TLB.

## Tiền đề

- S18 — Cấp phát động và phân mảnh bộ nhớ: Giải thích được cách allocator cấp phát và nguồn gốc phân mảnh trong và ngoài.

## Trực giác

Hãy hình dung **Virtual memory** như một hệ thống địa chỉ bưu chính hai tầng: bạn chỉ cần biết địa chỉ nhà (địa chỉ ảo), còn bưu tá tra bảng để tìm kho thật (khung vật lý). Mỗi trang là một ô đất có kích thước cố định; bảng trang là danh bạ ghi ô đất số mấy ứng với kho nào. Vì danh bạ đầy đủ quá lớn, người ta chia nó thành nhiều tập theo cấp: muốn tìm một mục, đi từ mục lục lớn xuống tập nhỏ dần. Còn TLB là cuốn sổ tay ghi vài chục địa chỉ vừa tra gần đây: nếu mục cần tìm có trong sổ tay thì khỏi mở danh bạ, nếu không thì phải đi bộ cả chuỗi cấp.

## Cơ chế chi tiết

Paging chia không gian địa chỉ ảo thành các page kích thước cố định và bộ nhớ vật lý thành các frame cùng kích thước; **Page table** là cấu trúc per-process lưu ánh xạ virtual page number (VPN) sang physical frame number (PFN), mỗi entry (PTE) chứa PFN cùng các bit như valid và protection, còn offset trong trang giữ nguyên khi dịch địa chỉ [C-S19-001]. Hai hệ quả quan trọng: offset không bao giờ đổi nên phần trong trang giữ nguyên vị trí, và mọi thông tin bảo vệ (đọc/ghi/thực thi) được kiểm tra ở mức trang thay vì mức địa chỉ.

Nhưng mỗi truy cập bộ nhớ lại cần một phép dịch, và đi bộ bảng trang cho mọi truy cập là quá đắt. **TLB** là cache phần cứng lưu các ánh xạ ảo-vật lý gần đây (address-translation cache); khi có TLB hit, MMU không cần đi bộ bảng trang, khi TLB miss thì phải tra page table (do hardware hoặc OS xử lý tùy kiến trúc) [C-S19-002]. TLB là lý do paging hiệu quả trong thực tế: tính cục bộ của truy cập bộ nhớ khiến phần lớn phép dịch được trả lời từ vài chục đến vài nghìn mục gần nhất.

Khi phải tra, bảng trang nhiều cấp giữ chi phí bộ nhớ trong tầm kiểm soát. Với bảng trang hai cấp, địa chỉ ảo tách thành [chỉ số page directory | chỉ số page table | offset]; PDE trỏ tới bảng trang cấp dưới, PTE trỏ tới frame vật lý, và mỗi bảng con chỉ được cấp khi có ánh xạ thật nên tiết kiệm bộ nhớ so với bảng trang tuyến tính cho không gian thưa [C-S19-004]. Linux định nghĩa page table là cây 5 cấp PGD → P4D → PUD → PMD → PTE; kiến trúc không dùng hết các cấp thì kernel fold cấp thừa, còn MMU khi TLB miss sẽ đi bộ cây này (có thể tận dụng TLB và page walk cache) [C-S19-005]. Cơ chế fold cho phép cùng một đoạn mã kernel chạy trên kiến trúc 2, 3, 4 hay 5 cấp mà không cần ifdef khắp nơi.

Vì sao phải nhiều cấp? Bảng trang một cấp (linear) tra cứu một lần, đơn giản nhưng tốn bộ nhớ tỷ lệ với toàn bộ không gian địa chỉ và phải liên tục vật lý; bảng trang nhiều cấp tra cứu sâu hơn nhưng chỉ cấp phần được dùng, hỗ trợ không gian thưa, đổi lại phức tạp hơn và TLB miss đắt hơn vì page walk dài hơn [C-S19-014] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Con số lịch sử làm rõ áp lực: trên 32-bit với 4 KB trang, VPN 20 bit tạo khoảng một triệu ánh xạ, tức khoảng 4 MB cho bảng trang tuyến tính mỗi tiến trình, con số này là động lực để chuyển sang bảng trang nhiều cấp chỉ cấp phần đang dùng [C-S19-013] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Tài liệu nhân mô tả thêm: Linux 1.0 dùng một bảng trang duy nhất swapper_pg_dir 1024 entry phủ 4 MB; khi không gian địa chỉ mở rộng, hệ thống chuyển sang hai cấp rồi thêm PUD cho bảng trang 4 cấp và P4D cho 5 cấp; kiến trúc hỗ trợ ít cấp hơn thì fold bớt để code vẫn viết như 5 cấp [C-S19-012] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập).

Kích thước trang là đánh đổi trung tâm của chương này. Trang lớn (huge page 2 MB/1 GB) làm giảm số PTE phải duyệt và giảm áp lực TLB cho cùng vùng dữ liệu, nhưng chịu phân mảnh nội bộ và lãng phí khi chương trình chỉ dùng một phần trang; trang nhỏ (4 KB) linh hoạt, ít lãng phí hơn nhưng bảng trang phình to và TLB miss nhiều hơn [C-S19-008]. Với cùng một vùng 2 MB, trang 4 KB cần 512 PTE còn một huge page 2 MB chỉ cần một mục: TLB tiết kiệm theo đúng tỉ lệ đó. Transparent Hugepage (THP) tự động collapse các trang thường thành huge page khi có thể và có thiết kế graceful fallback: nếu cấp hugepage thất bại vì phân mảnh thì cấp trang thường thay thế, có thể split ngược huge page khi cần; khugepaged quét và collapse trong nền [C-S19-009] (chưa xác minh: chỉ có một nguồn T1).

Mặt trái của huge page hiện ra ở hugetlb: huge page phải được dự trữ trước trong pool, không thể swap ra dưới áp lực bộ nhớ và việc cấp phát phụ thuộc bộ nhớ vật lý liên tục nên dễ thất bại khi phân mảnh; đây là các hạn chế còn mở so với THP có fallback tự động [C-S19-015] (chưa xác minh: chỉ có một nguồn T1).

Hiệu ứng TLB trong thực tế dễ thấy qua duyệt mảng. OSTEP minh họa: mỗi phần tử trên cùng một trang dùng lại ánh xạ đã có trong TLB, nên chỉ lần truy cập đầu tiên vào mỗi trang gây TLB miss; duyệt tuần tự vì vậy có hit rate cao nhờ spatial locality, còn truy cập ngẫu nhiên trên vùng lớn thì gần như mỗi lần là một miss [C-S19-006] (chưa xác minh: hai nguồn T1). Trên Linux, mincore() cho biết trang nào đang resident trong RAM; vì thông tin này là snapshot có thể cũ ngay sau khi trả về, nó chỉ dùng để phân biệt lỗi do chưa nạp trang với lỗi do TLB miss, không thay thế được đo đạc phần cứng [C-S19-007] (chưa xác minh: hai nguồn T1).

Đo hiệu năng mà bỏ qua TLB thrash sẽ quy sai chi phí: TLB rất nhỏ và nhanh nhưng miss buộc page walk nhiều cấp, nên benchmark cần đẩy working set vượt kích thước TLB, so sánh truy cập tuần tự với ngẫu nhiên và thử huge page để tách hiệu ứng [C-S19-010] (chưa xác minh: hai nguồn T1). Một cái bẫy cụ thể: mprotect() đổi quyền truy cập trang và có thể tách mapping thành nhiều vùng với thuộc tính khác nhau, gây flush/shootdown TLB; đặt nó trong vòng lặp đo sẽ làm nhiễu kết quả thay vì đo đường truy cập thật [C-S19-011] (chưa xác minh: hai nguồn T1).

Bảng trang cũng không đứng yên: mmap() tạo mapping trong không gian địa chỉ của tiến trình; kernel ghi nhận vùng này bằng VMA và dựng các PTE tương ứng khi trang được truy cập, nên page table phản ánh trực tiếp các mapping do mmap/brk/exec tạo ra [C-S19-003] (chưa xác minh: hai nguồn T1). Hai vấn đề còn mở: khi nhiều luồng cùng fault hoặc cùng sửa bảng trang, mm->page_table_lock toàn cục là điểm nghẽn, split page table lock chuyển sang khóa theo từng bảng PTE/PMD để tăng khả năng mở rộng nhưng vẫn để lại câu hỏi cân bằng giữa khóa mịn và bộ nhớ metadata [C-S19-016] (chưa xác minh: chỉ có một nguồn T1); và Page Table Check phát hiện các double mapping nguy hiểm (cùng một trang anonymous read/write được map ở hai nơi) rồi crash kernel ngay lập tức, nó là lớp kiểm tra bổ sung tùy chọn chứ không thay thế được thiết kế bảng trang an toàn [C-S19-017] (chưa xác minh: chỉ có một nguồn T1).

## Ví dụ

Xét vòng lặp cộng một mảng int 4 MB trên máy dùng trang 4 KB. Mỗi trang chứa khoảng 1024 phần tử, nên với truy cập tuần tự, TLB chỉ miss khi bước sang trang mới: khoảng 1024 lần cộng mới có một lần dịch địa chỉ thật sự [C-S19-006] (chưa xác minh: hai nguồn T1). Với truy cập ngẫu nhiên trên cùng mảng đó, mỗi lần chạm một phần tử gần như chạm một trang khác, nên tần suất miss tăng vọt về gần một miss mỗi lần truy cập, dù cùng khối lượng dữ liệu và cùng số phép cộng. Đây là lý do hai chương trình có cùng số lệnh có thể chênh nhau nhiều lần về thời gian chạy: khác biệt nằm ở số lần page walk chứ không ở số phép tính.

Nếu chạy lại thí nghiệm với mảng cấp bằng mmap và thỉnh thoảng gọi mincore() để xem trang nào resident, ta có thể tách hai nguồn chậm: nếu trang đã resident mà vẫn chậm khi truy cập ngẫu nhiên, thủ phạm là TLB miss; nếu mincore() báo nhiều trang chưa resident, thủ phạm là fault nạp trang [C-S19-007] (chưa xác minh: hai nguồn T1). Cùng thí nghiệm lặp lại với madvise(MADV_HUGEPAGE) cho phép tách thêm hiệu ứng kích thước trang [C-S19-010] (chưa xác minh: hai nguồn T1). Nguyên tắc chung khi đo: thay đổi một biến mỗi lần, giữ nguyên khối lượng dữ liệu và số phép tính, rồi quy mọi chênh lệch về đúng nguồn gây ra nó.

## Sai lầm thường gặp

- Benchmark bộ nhớ với working set nhỏ hơn TLB rồi kết luận paging không đáng kể: mọi truy cập đều hit, hiệu ứng thật bị che mất [C-S19-010] (chưa xác minh: hai nguồn T1).
- Gọi mprotect() hoặc thay đổi mapping trong vòng lặp đo: mỗi lần đổi quyền gây flush TLB, kết quả phản ánh chi phí shootdown chứ không phản ánh đường truy cập [C-S19-011] (chưa xác minh: hai nguồn T1).
- Giả định huge page lúc nào cũng tốt: trang lớn giảm PTE và áp lực TLB nhưng lãng phí khi chỉ dùng một phần trang [C-S19-008].
- Tin rằng hugetlb sẽ tự cấp khi cần như trang thường: pool phải dự trữ trước và không swap được [C-S19-015] (chưa xác minh: chỉ có một nguồn T1).
- Đo bằng mincore() rồi coi kết quả là trạng thái hiện tại: đó là snapshot có thể cũ ngay sau khi trả về [C-S19-007] (chưa xác minh: hai nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Địa chỉ ảo trong bảng trang hai cấp được tách thành những trường nào? (Đáp án: chỉ số page directory, chỉ số page table, offset trong trang.)
2. Vận dụng: Một chương trình duyệt mảng tuần tự chậm bất thường khi mảng tăng từ 1 MB lên 64 MB. Nêu giả thuyết liên quan TLB và cách kiểm tra. (Đáp án: working set vượt TLB nên miss tăng; kiểm tra bằng cách so truy cập tuần tự với ngẫu nhiên và thử huge page.)
3. Nhớ lại: TLB hit và TLB miss khác nhau ở chỗ nào về công việc MMU phải làm? (Đáp án: hit dùng ánh xạ có sẵn; miss phải page walk qua các cấp bảng trang.)
4. Vận dụng: Vì sao cùng một vùng 2 MB, dùng một huge page 2 MB lại giảm áp lực TLB so với 512 trang 4 KB? (Đáp án: 512 ánh xạ ứng viên thu về một mục TLB duy nhất cho cả vùng.)

## Đọc thêm

- OSTEP, Paging: Introduction: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf
- OSTEP, TLB: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf
- OSTEP, Smaller Tables: https://pages.cs.wisc.edu/~remzi/OSTEP/vm-smalltables.pdf
- Linux kernel docs, Page Tables: https://docs.kernel.org/mm/page_tables.html


# S20 — Demand paging và page fault

## Mục tiêu học

- Mô tả được luồng xử lý một **Page fault** từ trap phần cứng đến khi kernel đọc dữ liệu từ đĩa.
- Phân biệt được minor fault và major fault theo công việc I/O phải làm và theo bộ đếm đo được.
- Đánh giá được đánh đổi giữa demand paging và các cơ chế nạp trước.

## Tiền đề

- S19 — Paging, bảng trang và TLB: Phân tích được lợi ích của bảng trang nhiều cấp và vai trò của TLB trong chuyển địa chỉ.

## Trực giác

Hãy hình dung bộ nhớ như một tủ lạnh nhỏ và đĩa như siêu thị lớn. Demand paging là thói quen chỉ đi chợ khi cần nguyên liệu: mỗi lần mở tủ không thấy món mình muốn, bạn phải chạy ra siêu thị, đó chính là fault. Có hai loại lần thiếu: món đã nằm sẵn ở bàn bếp phụ (page cache) thì chỉ cần bê vào tủ, nhanh; món chưa có thì phải đi chợ thật, chậm gấp nhiều lần. Nếu khách đến quá đông mà tủ vẫn nhỏ, bạn sẽ dành cả ngày chạy đi chợ thay vì nấu ăn: đó là thrashing. Nạp trước là mua sẵn nguyên liệu dự đoán sẽ dùng, lợi khi đoán đúng và lãng phí khi đoán sai.

## Cơ chế chi tiết

Demand paging là chính sách nạp trang: OS chỉ đưa trang vào bộ nhớ khi trang được truy cập; PTE có present bit cho biết trang đã ở bộ nhớ vật lý chưa, nếu chưa thì phần cứng phát sinh page fault và chuyển điều khiển cho kernel xử lý [C-S20-001]. Điểm mấu chốt là present bit biến việc nạp thành lười: kernel không cần chuẩn bị sẵn mọi trang, nó chỉ cần một bảng trang mô tả trang nào đáng lẽ thuộc về đâu và một handler cho trường hợp trang chưa có mặt.

Page fault không đồng nghĩa với lỗi: lazy allocation, copy-on-write và swap-in đều là các fault hợp lệ và thường gặp; fault do truy cập địa chỉ không được phép hoặc địa chỉ độc hại thì kernel gửi SIGSEGV [C-S20-002]. Vì vậy handler phải phân biệt ba câu hỏi: địa chỉ có thuộc không gian địa chỉ hợp lệ không, quyền truy cập có đúng không, và trang có thể lấy từ đâu. Chỉ khi câu trả lời đầu hoặc hai là không thì SIGSEGV mới đúng.

Trên Linux, đường đi của một fault được chia thành các tầng rõ ràng: fault đi từ trap của phần cứng (do_page_fault/handle_page_fault) tới handle_mm_fault, rồi __handle_mm_fault đi bộ PGD → P4D → PUD → PMD → PTE và cấp các bảng trang còn thiếu; cuối cùng handle_pte_fault/do_fault quyết định xử lý read, copy-on-write hay shared fault, có thể phải đọc dữ liệu từ đĩa và block tiến trình trong lúc I/O trước khi chạy lại lệnh [C-S20-003]. Chú ý thứ tự: đi bộ cây bảng trang trước để biết trang thuộc mapping nào, rồi mới quyết định nạp từ đâu. Việc chạy lại lệnh sau khi lập PTE là bắt buộc vì lệnh gây fault chưa hoàn thành.

Hai loại fault khác nhau ở công việc I/O. Minor (soft) fault không cần I/O: trang đã có trong RAM (page cache hoặc frame vừa được reclaim) và kernel chỉ cần lập PTE, được đếm vào ru_minflt; major (hard) fault cần I/O đọc trang từ đĩa/swap, được đếm vào ru_majflt, chậm hơn nhiều bậc độ lớn và block tiến trình trong lúc chờ [C-S20-013] (chưa xác minh: ba nguồn T1 nhưng chưa có thực nghiệm độc lập). Sự khác biệt này quan trọng khi chẩn đoán: một chương trình có hàng triệu minor fault có thể vẫn nhanh, còn vài triệu major fault thì gần như chắc chắn đang chờ đĩa.

Luồng xử lý này không mới. Multics là ví dụ lịch sử đầy đủ của cùng cơ chế: missing page fault → page fault handler lấy block core trống từ core map, tra địa chỉ trang trên bộ nhớ phụ trong ASTE; nếu địa chỉ null thì zero-fill (lần đầu tham chiếu, segment tự lớn), ngược lại phát I/O và chờ qua traffic controller, rồi ghi địa chỉ core vào PTW, xóa missing bit và đưa core map entry sang used list [C-S20-004] (chưa xác minh: chỉ có nguồn T3 là tài liệu multicians.org). Các khái niệm core map, ASTE, PTW ngày nay tương ứng với frame allocator, page table entry và bảng trang, nhưng trình tự thì gần như y hệt.

Trường hợp phổ biến nhất của major fault là đọc file qua mmap lần đầu. Khi mmap file rồi đọc lần đầu, PTE chưa present nên xảy ra fault; nếu trang chưa có trong page cache, kernel đọc file từ đĩa vào page cache (major fault, có I/O), lập PTE rồi chạy lại lệnh; các lần đọc sau trên cùng trang trở thành minor fault hoặc hit hoàn toàn [C-S20-005] (chưa xác minh: ba nguồn T1). Ghi qua mapping file còn thêm tầng ghi lại: msync() đảm bảo các thay đổi của mapping file được ghi trở lại filesystem (MS_SYNC chờ hoàn tất, MS_ASYNC chỉ lên lịch); MAP_SHARED chia sẻ cập nhật giữa các tiến trình còn MAP_PRIVATE là copy-on-write không ghi ngược vào file [C-S20-006] (chưa xác minh: chỉ có một nguồn T1).

Demand paging tối ưu bộ nhớ nhưng mỗi lần thiếu trang là một fault cộng độ trễ I/O; prefetching nạp trước khi cần để che giấu độ trễ, nhưng chỉ nên làm khi xác suất dự đoán đúng hợp lý vì nạp thừa lãng phí băng thông và bộ nhớ [C-S20-007]. Đây là đánh đổi trung tâm của chương: nạp lười giảm bộ nhớ lãng phí nhưng tăng số lần chờ, nạp trước giảm chờ nhưng có thể tăng lãng phí. Ứng dụng có thể điều khiển đánh đổi này: readahead() nạp trước vào page cache; posix_fadvise SEQUENTIAL tăng gấp đôi cửa sổ readahead, RANDOM tắt hẳn, WILLNEED nạp không đồng bộ, DONTNEED giải phóng cache; MADV_WILLNEED tương tự cho vùng mapping [C-S20-008] (chưa xác minh: chỉ có một nguồn T1).

Các cờ của mmap cho thấy đánh đổi ở mức API: MAP_POPULATE nạp trước bảng trang cho mapping (với file mapping còn kích hoạt read-ahead), còn MAP_NONBLOCK đi kèm MAP_POPULATE chỉ dựng PTE cho trang đã có trong RAM [C-S20-015] (chưa xác minh: chỉ có một nguồn T1). Ở tầng kernel, fault-around và readahead giảm số fault bằng cách nạp trước nhiều trang quanh vị trí lỗi: có lợi khi truy cập tuần tự nhưng có hại khi truy cập ngẫu nhiên (lãng phí băng thông, đẩy dữ liệu hữu ích ra khỏi cache); kernel phải đoán access pattern, còn ứng dụng chỉ có thể gợi ý qua posix_fadvise/madvise [C-S20-014] (chưa xác minh: chỉ có một nguồn T1).

Khi nạp lười gặp bộ nhớ không đủ, hệ thống rơi vào thrashing. Thrashing xảy ra khi working set của các tiến trình vượt bộ nhớ vật lý khả dụng: hệ thống liên tục paging, đĩa bận, throughput sụp dù CPU không tiến triển; OSTEP mô tả admission control (không chạy hết mọi tiến trình) như cách xử lý cổ điển, còn một số phiên bản Linux dùng OOM killer khi quá tải bộ nhớ [C-S20-009] (chưa xác minh: hai nguồn T1 nhưng chưa đối chiếu độc lập). Dấu hiệu đo được: ru_majflt của getrusage() và trường majflt trong /proc/pid/stat tăng nhanh (major fault storm); mincore() cho biết trang nào còn resident; madvise() với MADV_PAGEOUT hoặc MADV_COLD có thể chủ động giải phóng/hạ nhiệt trang thay vì để kernel thrash [C-S20-010] (chưa xác minh: bốn nguồn T1 nhưng chưa có đo đạc độc lập).

Lịch sử giải thích vì sao demand paging thắng. OSTEP ghi nhận trước demand paging, lập trình viên phải tự dùng memory overlays để chuyển code/data vào bộ nhớ khi cần; áp lực của multiprogramming và mong muốn chạy nhiều không gian địa chỉ lớn hơn RAM đã thúc đẩy swap space và demand paging [C-S20-011] (chưa xác minh: hai nguồn T1 cùng bộ OSTEP). Bài báo Multics (1972) đặt bối cảnh rộng hơn: demand paging đã có trên Atlas, segmentation trên B5000, và cả hai kết hợp trên Honeywell 645 và IBM 360/67; Multics chia segment thành page 1.024 word và chuyển từng page vào core as demand dictates để giảm phân mảnh và cho phép segment lớn hơn bộ nhớ chính [C-S20-012] (chưa xác minh: một nguồn T3 và một nguồn T1).

## Ví dụ

Xét chương trình mmap một file 1 MB rồi cộng toàn bộ nội dung. Trước khi đọc, mỗi trang 4 KB có PTE chưa present. Lần chạm trang đầu tiên:

```
B1: load [base]        -> present = 0  -> trap page fault
B2: kernel: __handle_mm_fault đi bộ PGD..PTE, cấp PTE nếu thiếu
B3: do_fault (read): trang chưa có trong page cache
    -> đọc file từ đĩa vào page cache          (major fault)
B4: lập PTE present, re-execute lệnh load
B5: các phần tử còn lại cùng trang -> hit, không fault
B6: sang trang kế tiếp -> lặp lại; nếu trang đã trong cache
    -> chỉ lập PTE                              (minor fault)
```

Trace này cho thấy cùng một vòng lặp mà lần đầu mỗi trang là major fault, các lần sau trong cùng trang là hit, còn nếu file được đọc lại lần hai thì mọi fault trở thành minor [C-S20-005] (chưa xác minh: ba nguồn T1). Hai bộ đếm tương ứng: ru_majflt tăng ở B3, ru_minflt tăng ở B6 [C-S20-013] (chưa xác minh: ba nguồn T1). Đọc trace theo chiều ngược lại cũng hữu ích: nếu B3 không xảy ra, nghĩa là trang đã nằm trong page cache từ trước, và toàn bộ chuỗi chỉ còn là minor fault.

Một ví dụ chẩn đoán: nếu một dịch vụ đột nhiên chậm mà CPU thấp, so sánh ru_minflt với ru_majflt. Minor fault cao nhưng major thấp thường chỉ là copy-on-write hoặc page cache tốt; major fault tăng mạnh kèm đĩa bận là dấu hiệu working set vượt RAM và có nguy cơ thrashing [C-S20-010] (chưa xác minh: bốn nguồn T1). Khi đó tăng bộ nhớ hoặc giảm số tiến trình chạy đồng thời hữu ích hơn tối ưu vòng lặp [C-S20-009] (chưa xác minh: hai nguồn T1). Điều đáng chú ý là hai bộ đếm này có sẵn gần như miễn phí trong mọi tiến trình Linux, nên không có lý do gì để chẩn đoán paging bằng cảm giác thay vì bằng số.

## Sai lầm thường gặp

- Coi mọi page fault là bất thường: lazy allocation, copy-on-write và swap-in đều là fault hợp lệ [C-S20-002].
- Đo hiệu năng chỉ bằng CPU time mà bỏ qua major fault: phần lớn thời gian có thể nằm ở chờ I/O chứ không ở tính toán [C-S20-013] (chưa xác minh: ba nguồn T1).
- Bật nạp trước tràn lan cho truy cập ngẫu nhiên: nạp thừa lãng phí băng thông và đẩy dữ liệu hữu ích ra khỏi cache [C-S20-014] (chưa xác minh: chỉ có một nguồn T1).
- Tin rằng swap-in luôn là minor fault: nếu trang phải đọc lại từ swap thì đó là major fault [C-S20-013] (chưa xác minh: ba nguồn T1).
- Dùng MAP_POPULATE cho mapping rất lớn hiếm khi dùng: nạp trước toàn bộ làm tăng chi phí khởi tạo và bộ nhớ [C-S20-015] (chưa xác minh: chỉ có một nguồn T1).

## Tự kiểm tra

1. Nhớ lại: Present bit trong PTE nói điều gì và điều gì xảy ra khi nó bằng 0? (Đáp án: trang chưa ở bộ nhớ vật lý; phần cứng phát page fault chuyển kernel xử lý.)
2. Vận dụng: Một chương trình đọc tuần tự file 100 MB qua mmap lần đầu chậm hơn nhiều so với lần thứ hai. Giải thích bằng loại fault. (Đáp án: lần đầu phần lớn là major fault vì phải đọc từ đĩa; lần hai trang còn trong page cache nên chỉ là minor fault hoặc hit.)
3. Nhớ lại: Kể thứ tự các bước chính trong đường xử lý fault của Linux. (Đáp án: trap phần cứng → handle_mm_fault → đi bộ PGD..PTE cấp bảng thiếu → handle_pte_fault/do_fault quyết định read/COW/shared → đọc đĩa nếu cần → lập PTE → chạy lại lệnh.)
4. Vận dụng: Hệ thống có ru_majflt tăng liên tục, CPU thấp, đĩa busy 100%. Chẩn đoán và hai hành động khả dĩ. (Đáp án: thrashing do working set vượt RAM; giảm số tiến trình chạy hoặc thêm bộ nhớ, có thể chủ động MADV_COLD/PAGEOUT cho trang ít dùng.)

## Đọc thêm

- OSTEP, Beyond Physical Memory (Mechanisms): https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf
- OSTEP, Beyond Physical Memory (Policies): https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf
- man-pages, getrusage(2): https://man7.org/linux/man-pages/man2/getrusage.2.html
- Linux kernel docs, Page Cache: https://docs.kernel.org/mm/page_cache.html


# S21 — Chính sách thay thế trang và working set

## Mục tiêu học
- So sánh được LRU và clock theo tỉ lệ trượt trang và chi phí cài đặt.
- Giải thích được working set như chính sách giữ tập trang thường trú.
- Nhận diện được thrashing và biết cách quan sát, điều chỉnh reclaim trên Linux.

## Tiền đề
- S20 — Demand paging và page fault: Mô tả được luồng xử lý page fault từ phần cứng đến kernel và khi nào cần đọc đĩa.

## Trực giác
Hãy hình dung RAM như mặt bàn làm việc và đĩa như kho hồ sơ. Mỗi lần cần một tài liệu mới, tức là một page fault, bạn phải đưa một tài liệu đang nằm trên bàn trở lại kho. Chính sách thay thế trang chỉ là quy tắc chọn tài liệu nào bị đưa đi. Working set là chồng tài liệu bạn thật sự đang dùng trong một khoảng thời gian: nếu cả chồng vừa mặt bàn, công việc trôi chảy; nếu không, bạn cứ đưa vào rồi đưa ra đúng một tài liệu và thời gian làm việc thật gần như biến mất. Chương này trả lời hai câu hỏi nối nhau: chọn trang ra đi bằng xấp xỉ nào cho rẻ, và làm sao biết working set đang vượt sức chứa của RAM. Điểm mấu chốt cần giữ trong đầu là mọi chính sách thực tế đều chỉ nhìn thấy quá khứ gần - chúng không biết trang nào sắp được dùng - nên chất lượng của chúng phụ thuộc vào việc quá khứ gần dự báo tương lai tốt đến đâu.

## Cơ chế chi tiết

*Định nghĩa và mục tiêu.* Chính sách thay thế trang là quy tắc chọn trang bị thu hồi khi kernel cần thêm bộ nhớ vật lý; working set là tập trang mà các tiến trình vừa truy cập, và mục tiêu của thay thế trang là giữ working set đó trong RAM [C-S21-001]. Điểm quan trọng là mục tiêu không nằm ở từng trang riêng lẻ mà ở cả tập trang đang có ý nghĩa với quá trình thực thi. Một chính sách chỉ xếp hạng từng trang theo tuổi truy cập có thể vẫn để working set bị cắt vụn nếu nó không nhận ra ranh giới của tập.

*Xấp xỉ LRU trong Linux.* Linux xấp xỉ LRU bằng hai danh sách active/inactive: trang mới vào inactive, được tham chiếu lần hai thì promote lên active, reclaim quét từ inactive; cờ referenced/accessed trên PTE là tín hiệu promote, và /proc/meminfo phơi bày Active/Inactive để quan sát [C-S21-002]. Cách bố trí này biến quyết định giữ hay bỏ thành một bộ lọc hai tầng: tầng inactive là vùng đệm cho trang mới và trang một lần dùng, tầng active là nơi giữ các trang đã chứng minh mình còn được dùng. Người vận hành có thể theo dõi tỉ lệ Active/Inactive như một chỉ báo thô về việc reclaim đang phải làm việc nhiều hay ít.

*Đánh đổi giữa chính xác và rẻ.* LRU chính xác đắt vì phải cập nhật thứ tự mỗi lần truy cập; clock và active/inactive chỉ dùng bit referenced nên rẻ hơn nhiều nhưng chọn trang kém chính xác hơn, đúng nghĩa xấp xỉ của xấp xỉ [C-S21-004]. Điều này giải thích vì sao cờ referenced/accessed trên PTE lại quan trọng: nó là tín hiệu mà kernel dùng để promote trang [C-S21-002]. Câu hỏi thực dụng vì thế không phải là cài LRU hoàn hảo, mà là tiêu thụ tín hiệu rẻ đó thông minh đến mức nào. Đánh giá chi tiết trong mục này chưa xác minh vì nguồn hiện có chủ yếu là T3 hoặc chưa đủ nguồn độc lập.

*Ba hướng tiếp cận.* LRU thay trang lâu chưa dùng nhất; clock quay vòng và cho trang cơ hội thứ hai khi use bit bật; tiếp cận working set ước lượng nhu cầu bộ nhớ theo tập trang được truy cập gần đây thay vì chỉ xếp hạng từng trang [C-S21-007]. Khác biệt triết lý nằm ở đơn vị ra quyết định: LRU và clock ra quyết định cho từng trang, còn working set ra quyết định cho cả một tập. Cách nhìn thứ hai hữu ích khi nhiều tiến trình cùng chạy và cùng phình tập trang đang dùng. Các so sánh này chưa xác minh vì nguồn hiện có chủ yếu là T3 hoặc chưa đủ nguồn độc lập.

*Lịch sử hình thành.* Thuật toán thay thế hình thành từ OPT/MIN lý thuyết (cần biết tương lai, không cài đặt được) qua LRU dựa trên quá khứ, rồi clock/second-chance dùng bit referenced và second-chance list kiểu VAX/VMS; Linux dùng active/inactive hai danh sách và gần đây là MGLRU nhiều thế hệ [C-S21-006]. Dòng chảy này lặp lại một mô-típ: mỗi khi thuật toán lý thuyết quá đắt, người ta tìm một tín hiệu rẻ hơn để xấp xỉ nó, rồi tối ưu tiếp trên xấp xỉ đó. MGLRU là bước tiếp theo của mô-típ ấy với nhiều thế hệ thay vì hai danh sách. Nhận định lịch sử này chưa xác minh vì các nguồn hiện có chủ yếu là T3.

*Khi working set vượt RAM.* Khi tổng working set vượt RAM, reclaim đẩy trang ra rồi chúng lại fault nạp vào, gây thrashing; MGLRU chống thrashing bằng min_ttl_ms - bảo vệ working set trong N ms và kích hoạt OOM killer nếu không giữ nổi [C-S21-005]. Đây là điểm nối quan trọng với chương sau: chính sách thay thế không tự tạo ra thrashing, nó chỉ làm lộ ra việc cầu vượt cung. min_ttl_ms hoạt động như một hàng rào thời gian - trang vừa nạp không bị đuổi ngay lập tức, nên vòng lặp nạp-đuổi-nạp bị cắt ngắn; khi hàng rào đó vẫn không cứu được, OOM killer là van xả cuối.

*Ứng dụng chủ động tác động reclaim.* Ứng dụng có thể chủ động tác động reclaim: madvise MADV_COLD/MADV_PAGEOUT đánh dấu lạnh hoặc thu hồi ngay, MADV_FREE trì hoãn giải phóng, còn POSIX_FADV_DONTNEED giải phóng page cache đã dùng khỏi vùng chỉ định [C-S21-009]. Điều này biến reclaim từ quá trình chỉ do kernel lái thành quá trình có gợi ý từ phía ứng dụng: nếu ứng dụng biết vùng nào sắp không dùng, nó có thể giảm áp lực trước khi kernel phải ra tay. Các cơ chế này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Quan sát working set.* Công cụ quan sát: mincore() trả snapshot trang nào của mapping đang resident (đo working set thực tế), còn mlock() ghim trang trong RAM nên chúng không bị reclaim [C-S21-010]. mincore hữu ích như một phép đo trước và sau khi thay đổi tham số, còn mlock là cách cưỡng chế giữ một vùng quan trọng. Cặp công cụ này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Tham số kernel.* Mức độ reclaim chỉnh được qua sysctl: watermark_scale_factor điều chỉnh độ hung hăng của kswapd, vfs_cache_pressure ưu tiên thu hồi dentry/inode, và zone_reclaim_mode quyết định reclaim cục bộ theo NUMA [C-S21-011]. Ba tham số đại diện cho ba câu hỏi khác nhau: reclaim sớm hay muộn, ưu tiên loại trang nào, và reclaim trong phạm vi nào. Chúng chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Thay thế trang vẫn là vấn đề mở: MGLRU (hợp nhất từ 6.1) gặp phê bình về cân bằng anon/file, tương tác swappiness và metrics khác biệt; hai implementation LRU cùng tồn tại và chưa có kế hoạch gỡ rõ ràng [C-S21-008]. Sự cùng tồn tại này có nghĩa người vận hành phải biết hệ thống đang dùng cơ chế nào trước khi tin vào các chỉ số Active/Inactive. Nhận định này chưa xác minh vì dựa một phần vào nguồn T3.

## Ví dụ

Ví dụ kinh điển về nghịch lý của thay thế trang là Belady anomaly với FIFO:

| Số khung trang | Số page fault (FIFO) |
|---|---|
| 3 | 9 |
| 4 | 10 |

Cùng một chuỗi truy cập, tăng từ 3 lên 4 khung trang lại làm tăng số page fault từ 9 lên 10. LRU và các thuật toán có tính chất stack không gặp hiện tượng này vì thêm khung không thể làm tăng số fault [C-S21-003]. Con số này đáng nhớ vì nó phá vỡ trực giác nhiều RAM hơn thì luôn tốt hơn - trực giác đó chỉ đúng khi thuật toán có tính chất stack. Kết quả này chưa xác minh vì nguồn hiện có chủ yếu là T3.

Ví dụ thứ hai là một quy trình quan sát working set thay vì tin vào cảm giác: đọc Active/Inactive từ /proc/meminfo khi một tiến trình đang đọc dữ liệu lớn [C-S21-002], rồi dùng mincore() trên mapping để xem trang nào thực sự resident [C-S21-010]. Nếu Inactive phình nhanh trong khi Active đứng yên, dữ liệu vừa đọc có vẻ chỉ được dùng một lần; nếu Active tăng tương ứng, working set đang được giữ lại. Quy trình này dựa trên các cơ chế quan sát chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ thứ ba là một ứng dụng xử lý tệp lớn theo từng lượt. Sau khi đọc xong một vùng, nó có thể gọi POSIX_FADV_DONTNEED để giải phóng page cache của vùng đó, và đánh dấu MADV_COLD cho các buffer chưa dùng tới; nếu sau đó /proc/meminfo cho thấy Inactive tăng thay vì Active, dữ liệu đã được nhả đúng chỗ. Ngược lại, nếu ứng dụng ghim vùng quan trọng bằng mlock() thì vùng đó không bị reclaim [C-S21-010], và phần working set thực sự được bảo vệ nhờ madvise [C-S21-009]. Chuỗi thao tác này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Cho rằng thêm khung trang luôn làm giảm page fault: FIFO là phản ví dụ với 9 fault ở 3 khung và 10 fault ở 4 khung [C-S21-003] (chưa xác minh: nguồn chủ yếu T3). Hệ quả thực hành là không thể suy ra chất lượng chính sách chỉ từ dung lượng RAM.
- Đồng nhất LRU lý thuyết với cái Linux cài: kernel chỉ xấp xỉ bằng active/inactive dựa trên bit referenced [C-S21-002]. Các phép đo hit/miss trên máy vì thế mô tả xấp xỉ, không mô tả LRU lý thuyết.
- Đánh giá sức khỏe bộ nhớ chỉ bằng dung lượng trống: cần đối chiếu Active/Inactive và hiện tượng thrashing thay vì một con số đơn lẻ [C-S21-005]. Một máy còn nhiều RAM trống vẫn có thể đang thrashing cục bộ ở một cgroup.
- Kỳ vọng madvise hay sysctl thay thế việc thiết kế working set: chúng điều chỉnh áp lực reclaim chứ không làm nhu cầu bộ nhớ nhỏ lại [C-S21-009] [C-S21-011] (chưa xác minh: nguồn chưa đối chiếu độc lập). Thiết kế đúng vẫn là giữ working set vừa RAM hoặc giảm nó trước.

## Tự kiểm tra
1. Nhớ lại: Hai danh sách nào xấp xỉ LRU trong Linux, và tín hiệu nào quyết định một trang được promote? (xem mục Xấp xỉ LRU)
2. Vận dụng: Một workload có tổng working set lớn hơn RAM - hiện tượng gì xảy ra và MGLRU có hai cơ chế nào để đối phó? (xem mục Khi working set vượt RAM)
3. Nhớ lại / Vận dụng: Vì sao FIFO có thể tăng page fault khi tăng khung trang, còn LRU thì không? (xem mục Ví dụ)
4. Vận dụng: Bạn có một máy chủ nhiều tiến trình, mỗi tiến trình có working set lớn. Những chỉ số nào trong /proc/meminfo và hành vi nào của MGLRU giúp xác nhận đã rơi vào thrashing? (xem mục Khi working set vượt RAM và Ví dụ)

## Đọc thêm
- Linux MM concepts — https://docs.kernel.org/admin-guide/mm/concepts.html
- Multi-Gen LRU — https://docs.kernel.org/admin-guide/mm/multigen_lru.html
- proc_meminfo(5) — https://man7.org/linux/man-pages/man5/proc_meminfo.5.html


# S22 — Swapping, thrashing và quan hệ RAM–đĩa

## Mục tiêu học
- Giải thích được swap làm gì và khi nào nó trở thành thrashing.
- Đọc được các chỉ số PSI, vmstat và /proc/meminfo để chẩn đoán áp lực bộ nhớ.
- Điều chỉnh được swappiness và cấu hình swap/zswap/zram theo tính chất workload.

## Tiền đề
- S21 — Chính sách thay thế trang và working set: So sánh được LRU và clock theo tỉ lệ trượt trang và chi phí cài đặt; giải thích working set như chính sách giữ tập trang thường trú.

## Trực giác
Hãy hình dung RAM là mặt bàn làm việc và swap là ngăn kéo phụ. Khi bàn chật, bạn nhét bớt giấy tờ xuống ngăn kéo; khi cần lại, bạn lục chúng lên. Nếu giấy tờ đang dùng vừa đủ mặt bàn, ngăn kéo là cứu cánh. Nếu bạn cần nhiều hơn cả bàn lẫn ngăn kéo, bạn sẽ dành cả ngày lục ngăn kéo - đó chính là thrashing. Điểm cần giữ trong đầu: swap không làm máy nhanh hơn, nó chỉ đổi không gian lấy thời gian, và thời gian đó phải trả mỗi lần trang quay lại RAM. Vì vậy câu hỏi đúng không phải là có nên bật swap hay không, mà là swap đang mua không gian cho ai và trả giá bằng độ trễ nào.

## Cơ chế chi tiết

*Hai định nghĩa đi kèm nhau.* Swap là việc đưa trang ra thiết bị hoặc tệp swap để giải phóng RAM (swapon kích hoạt, swapoff tắt), còn thrashing là trạng thái mọi tác vụ non-idle cùng bị chặn bởi bộ nhớ, được PSI mô tả bằng mức full kéo dài [C-S22-001]. Định nghĩa thứ hai đáng chú ý vì nó không nói về số trang đã swap, mà về việc toàn bộ tác vụ đang chờ bộ nhớ - tức là hệ thống mất khả năng tiến triển hữu ích, không chỉ chậm.

*Reclaim theo watermark.* Kernel điều chỉnh reclaim theo watermark của zone: khi trang trống giảm, kswapd được đánh thức thu hồi bất đồng bộ, chạm ngưỡng min thì tiến trình xin bộ nhớ rơi vào direct reclaim; watermark_scale_factor tăng khoảng cách watermark để kswapd chạy sớm hơn [C-S22-003]. Cơ chế hai tầng này giải thích vì sao áp lực có thể âm ỉ một lúc rồi đột ngột chuyển sang direct reclaim: kswapd chạy nền để giữ vùng đệm, nhưng khi vùng đệm cạn, chính tiến trình đang xin trang phải tự đi thu hồi. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Phát hiện thrashing.* Thrashing được phát hiện qua chỉ số áp lực: PSI memory xuất some/full với avg10/60/300, và full cao kéo dài là dấu hiệu thrashing; vmstat hiển thị si/so (swap in/out) và wa (I/O wait) để xác nhận [C-S22-002]. Ba cửa sổ avg10/60/300 cho biết mức áp lực trong 10 giây, 60 giây và 300 giây gần nhất, nên có thể phân biệt một đợt chậm thoáng qua với tình trạng kéo dài. Việc đối chiếu chéo với si/so và wa quan trọng vì PSI đo thời gian bị chặn, còn vmstat cho thấy hoạt động swap và chờ I/O cụ thể.

*Chẩn đoán bằng meminfo.* Chẩn đoán dựa trên /proc/meminfo (SwapTotal, SwapFree, SwapCached, Dirty, Writeback, Active/Inactive) và free(1) - công cụ đọc chính các trường đó để hiển thị bộ nhớ vật lý và swap [C-S22-004]. Trong đó SwapCached cho biết trang đã được nạp lại về RAM nhưng vẫn còn bản trên swap, còn Dirty và Writeback phản ánh lượng dữ liệu đang chờ ghi xuống đĩa. Nhóm chỉ số này bổ sung cho PSI: PSI nói mức đau, meminfo nói nguồn gốc. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Swappiness.* Swappiness là chi phí I/O tương đối giữa swap và paging filesystem, thang 0-200 (mặc định 60): giá trị thấp khiến kernel ưu tiên reclaim page cache, giá trị cao đẩy trang anon ra swap sớm hơn; với zram/zswap (I/O swap rẻ) nên cân nhắc giá trị trên 100 [C-S22-006]. Vì thang là tương đối, con số 60 không có nghĩa là 30% hay bất kỳ tỉ lệ tuyệt đối nào; nó chỉ là trọng số so sánh giữa hai loại chi phí. Khi swap nằm trên thiết bị nén trong RAM, chi phí I/O thực tế giảm mạnh, nên để swap tham gia nhiều hơn là hợp lý.

*OOM killer thay vì swap.* Nếu swap quá nhỏ hoặc swappiness quá thấp, kernel có thể chọn OOM killer thay vì swap hợp lý: OOM chỉ chạy khi không reclaim đủ, còn swappiness=0 trì hoãn swap đến khi free+file-backed pages dưới high watermark - đúng lúc áp lực đã nặng [C-S22-007]. Đây là nghịch lý của việc cố tránh swap bằng mọi giá: bớt swap I/O có thể đổi lấy việc một tiến trình bị giết. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Ví dụ thrashing.* Nhiều tiến trình cùng có working set lớn làm tổng working set vượt RAM, chu kỳ fault-reclaim lặp lại và CPU bị đói; MGLRU ghi nhận điều này và có thể kích hoạt OOM killer khi không thể giữ working set trong min_ttl_ms [C-S22-005]. Đây là cùng cơ chế đã gặp ở chương S21, nhưng nhìn từ phía quan hệ RAM-đĩa: khi không đủ RAM cho working set, cả swap lẫn page cache đều trở thành nguồn I/O. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* Swapping có lịch sử từ UNIX/BSD (lệnh swapon xuất hiện từ 4.0BSD) với vùng swap trên đĩa; Linux thêm swap file (mkswap/swapon), rồi các tầng nén trong RAM - zram (block device nén) và zswap (compressed cache trước swap device) - nhằm giảm I/O swap [C-S22-008]. Hướng tiến hóa này nhất quán với một mục tiêu: giảm lượng I/O thật sự phải ra thiết bị lưu trữ. Nhận định lịch sử này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các dạng swap.* Swap file khác swap partition ở ràng buộc filesystem (cần preallocate, tránh file có hole, btrfs cần nocow, mkswap --file từ util-linux 2.41); zswap không phải vùng swap mà là cache nén trong RAM trước swap device, còn zram là block device nén trong RAM [C-S22-009]. Ba lựa chọn này khác nhau ở vị trí trên đường đi của trang: swap file/partition là đích cuối trên đĩa, zswap là lớp đệm nén trước đích đó, còn zram là đích nén hoàn toàn trong RAM. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Quản lý bộ nhớ dưới áp lực vẫn mở: PSI định lượng stall (và có interface cgroup2), zswap/zram đánh đổi CPU lấy I/O, MGLRU còn tranh cãi, còn swappiness là knob thô cần thực nghiệm theo workload [C-S22-010]. Cùng một bộ tham số có thể đúng cho máy chủ chạy batch nhưng sai cho máy trạm tương tác, nên đo trước khi chỉnh là bắt buộc. Nhận định này chưa xác minh vì một phần nguồn là T3.

## Ví dụ

Một quy trình chẩn đoán áp lực bộ nhớ có thể đi theo bốn bước, mỗi bước dùng một nguồn số liệu khác nhau:

| Bước | Lệnh / tệp | Đọc gì | Ý nghĩa |
|---|---|---|---|
| 1 | /proc/pressure/memory | some/full với avg10/60/300 | full cao kéo dài là dấu hiệu thrashing [C-S22-002] |
| 2 | vmstat 1 | si, so, wa | swap in/out và I/O wait xác nhận hoạt động swap [C-S22-002] |
| 3 | /proc/meminfo, free | SwapTotal, SwapFree, SwapCached, Dirty, Writeback, Active/Inactive | nguồn gốc và trạng thái trang [C-S22-004] (chưa xác minh: nguồn chưa đối chiếu độc lập) |
| 4 | sysctl vm.swappiness | giá trị 0-200, mặc định 60 | mức ưu tiên swap so với page cache [C-S22-006] |

Cách đọc bảng này: nếu bước 1 cho thấy full cao kéo dài, bước 2 có si/so lớn và wa cao, bước 3 cho thấy SwapFree giảm mạnh kèm Dirty/Writeback tăng, thì hệ thống đang vừa thiếu RAM vừa đẩy I/O xuống đĩa - đúng mô tả thrashing. Nếu full thấp nhưng wa cao, vấn đề nằm ở I/O chứ không phải bộ nhớ. Nếu SwapFree còn nhiều mà OOM killer vẫn chạy, hãy xem lại swappiness và kích thước swap theo cảnh báo ở mục OOM [C-S22-007] (chưa xác minh: nguồn chưa đối chiếu độc lập). Cuối cùng, đừng quên rằng các cửa sổ avg10/60/300 trả lời ba câu hỏi khác nhau: một đợt nén ghi ngắn sẽ làm avg10 nhảy nhưng avg300 phẳng, còn thrashing thật sự kéo cả ba lên.

Ví dụ thứ hai là lựa chọn cấu hình swap: trên máy có zram hoặc zswap, I/O swap rẻ hơn nhiều so với đĩa, nên mức swappiness trên 100 là đáng cân nhắc [C-S22-006]. Ngược lại, nếu swap là phân vùng trên đĩa quay chậm, đẩy nhiều trang anon ra swap sớm chỉ làm tăng wa. Cùng một tham số, hai kết luận khác nhau - vì chi phí I/O phía sau khác nhau. Phần so sánh này dựa trên các nhận định chưa xác minh về loại swap [C-S22-009].

Ví dụ thứ ba là chuẩn bị swap file đúng cách trên filesystem thông thường: tạo file đã preallocate thay vì file thưa có hole, tránh đặt trên btrfs mà không bật nocow, rồi dùng mkswap --file (từ util-linux 2.41) trước khi swapon [C-S22-009]. Làm sai thứ tự hoặc sai loại file có thể khiến swap không kích hoạt được hoặc hoạt động kém, dù các bước nhìn qua có vẻ đúng. Quy trình này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Coi swap là RAM miễn phí: swap chỉ giải phóng RAM bằng cách đẩy trang ra thiết bị, và mỗi lần quay lại là một lần chờ I/O [C-S22-001].
- Đặt swappiness=0 để không bao giờ swap: điều này trì hoãn swap đến khi áp lực đã nặng và dễ dẫn tới OOM killer thay vì swap hợp lý [C-S22-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Đo thrashing bằng dung lượng RAM trống: thrashing được mô tả bởi mức full kéo dài của PSI, không phải bởi một con số free [C-S22-001] [C-S22-002].
- Bỏ qua các tầng nén: zswap và zram làm thay đổi hoàn toàn chi phí I/O của swap, nên kinh nghiệm cấu hình trên đĩa không chuyển thẳng sang được [C-S22-006] [C-S22-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Coi swap file và swap partition là thay thế nhau tùy tiện: swap file có ràng buộc riêng về preallocate, hole và nocow trên btrfs, và công cụ mkswap tương ứng chỉ có từ một phiên bản util-linux nhất định [C-S22-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Đặt swap trên đĩa chậm rồi tăng swappiness: chi phí I/O tương đối sẽ đẩy nhiều trang anon ra thiết bị chậm, làm wa tăng thay vì giảm [C-S22-006] [C-S22-002].

## Tự kiểm tra
1. Nhớ lại: Swap và thrashing được định nghĩa khác nhau thế nào? (xem mục Hai định nghĩa đi kèm nhau)
2. Vận dụng: PSI hiển thị full cao kéo dài, vmstat có si/so lớn. Bạn kiểm tra gì tiếp theo trong /proc/meminfo để xác nhận? (xem mục Chẩn đoán bằng meminfo)
3. Nhớ lại / Vận dụng: Vì sao swappiness=0 có thể dẫn tới OOM killer thay vì swap? (xem mục OOM killer thay vì swap)
4. Vận dụng: Máy dùng zram - bạn sẽ cân nhắc swappiness như thế nào và vì sao? (xem mục Swappiness)

## Đọc thêm
- Pressure Stall Information — https://docs.kernel.org/accounting/psi.html
- sysctl vm (swappiness, watermark_scale_factor) — https://docs.kernel.org/admin-guide/sysctl/vm.html
- zswap — https://docs.kernel.org/admin-guide/mm/zswap.html


# S23 — mmap, bộ nhớ chia sẻ và copy-on-write

## Mục tiêu học
- Áp dụng được mmap để ánh xạ tệp hoặc vùng anonymous và chọn đúng MAP_SHARED hay MAP_PRIVATE.
- Giải thích được cách copy-on-write chia sẻ trang giữa các tiến trình sau fork.
- Phân biệt được các mô hình shared memory và nhận diện được các lỗi biên liên quan.

## Tiền đề
- S03 — Process API: tạo, thay thế và thu hồi tiến trình: Giải thích được ngữ nghĩa của fork, exec, wait; SIGCHLD và thu hồi zombie/orphan.
- S19 — Paging, bảng trang và TLB: Phân tích được lợi ích của bảng trang nhiều cấp và vai trò của TLB trong chuyển địa chỉ.

## Trực giác
Hãy hình dung bộ nhớ ảo như một bảng mục lục trong sổ tay, còn các trang vật lý như những tờ giấy thật. mmap là thao tác ghi vào mục lục: bạn trỏ một dải địa chỉ vào một tệp hoặc một vùng nhớ, và bảng mục lục sẽ kéo tờ giấy tương ứng vào khi cần. Bạn bè cùng đọc chung một cuốn sổ nếu chúng cùng trỏ tới một tờ giấy - đó là shared memory. Copy-on-write tinh tế hơn: nhiều người cùng trỏ tới một tờ giấy cho đến khi ai đó muốn viết lên đó; lúc ấy người đó được phát một tờ giấy mới, chép lại nội dung, rồi mới viết. Nhờ vậy, chia sẻ là mặc định và chi phí sao chép chỉ xuất hiện khi thực sự cần ghi.

## Cơ chế chi tiết

*Ba định nghĩa.* mmap ánh xạ tệp/thiết bị hoặc vùng anonymous vào không gian địa chỉ; shared memory là vùng nhiều tiến trình cùng ánh xạ thấy chung nội dung; copy-on-write chia sẻ trang vật lý cho đến khi một bên ghi thì mới sao chép [C-S23-001]. Ba khái niệm này thường đi cùng nhau nhưng không đồng nhất: mmap là cơ chế ánh xạ, shared memory là kết quả chia sẻ, còn COW là chính sách trì hoãn sao chép. Một ánh xạ có thể là MAP_SHARED (chia sẻ thật) hoặc MAP_PRIVATE (COW), nên cùng một API mà hành vi rất khác.

*COW sau fork.* Sau fork, trang được chia sẻ read-only giữa cha và con; khi một bên ghi, page fault xảy ra, kernel cấp trang mới, sao nội dung và mở quyền ghi - nhờ COW, chi phí ban đầu của fork chỉ là nhân bảng trang và tạo task_struct [C-S23-003]. Đây là lý do fork rẻ hơn nhiều so với việc sao chép toàn bộ không gian địa chỉ ngay lập tức, và cũng là lý do một tiến trình con chỉ tốn thêm bộ nhớ khi nó thực sự ghi. Với các chương trình kiểu fork rồi exec ngay sau đó, gần như toàn bộ phần sao chép này còn bị bỏ qua.

*MAP_SHARED và MAP_PRIVATE.* Với file mmap: MAP_SHARED khiến thay đổi thấy được bởi tiến trình khác và ghi xuống tệp (dùng msync để kiểm soát thời điểm, MS_SYNC chờ hoàn tất); MAP_PRIVATE tạo bản sao copy-on-write - thay đổi không lan sang tiến trình khác và không ghi vào tệp [C-S23-004]. Chọn sai cờ này là nguồn gốc của nhiều bug khó tìm: dữ liệu tưởng đã ghi vào tệp nhưng thực ra chỉ nằm trong bản sao riêng, hoặc ngược lại, thay đổi tình cờ lan sang tiến trình khác. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*mmap so với read/write.* mmap tránh copy kernel sang user và cho truy cập ngẫu nhiên theo trang lười, nhưng phải chịu page fault, SIGBUS khi tệp co lại và khó kiểm soát writeback; DAX loại bỏ cả bản sao page cache khi ánh xạ trực tiếp thiết bị lưu trữ. Với tệp lớn, mmap giảm copy nhưng tăng áp lực trang và độ phức tạp xử lý lỗi [C-S23-006]. Đánh đổi này không có câu trả lời chung: với truy cập ngẫu nhiên trên tệp lớn, mmap thường thắng nhờ tránh copy; với đọc tuần tự một lần, read/write lại đơn giản hơn vì không tạo thêm ánh xạ và không cần xử lý SIGBUS.

*SIGBUS khi tệp co lại.* Nếu tệp bị cắt ngắn khi đang mmap, truy cập trang nằm ngoài kích thước mới gây SIGBUS (không phải SIGSEGV); tương tự với shared memory bị peer thu nhỏ. Cần giữ kích thước ổn định hoặc cài handler SIGBUS [C-S23-007]. Chi tiết đáng nhớ là loại signal: SIGSEGV gợi ý lỗi lập trình, còn SIGBUS ở đây là lỗi kích thước tệp - hai nguyên nhân khác nhau cần hai cách xử lý khác nhau. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các mô hình shared memory.* mmap có gốc SVr4/4.4BSD và được POSIX chuẩn hóa (POSIX.1-2024); song song tồn tại hai mô hình shared memory: System V (shmget/shmat) và POSIX (shm_open + mmap trên tmpfs) [C-S23-008]. System V shm (shmget) và POSIX shm (shm_open trên tmpfs) đều cung cấp vùng nhớ chia sẻ cho các tiến trình không liên hệ; mmap MAP_SHARED trên fd (shm object, memfd, tệp tmpfs) là cơ chế mapping chung bên dưới, khác nhau chủ yếu ở API tên, quyền và vòng đời [C-S23-009]. Hiểu lớp dưới này giúp chuyển đổi giữa hai API mà không phải học lại mô hình bộ nhớ. Hai nhận định trên chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*KSM.* KSM quét các vùng MADV_MERGEABLE, hợp nhất trang giống nhau thành một trang write-protected chia sẻ và copy khi có ghi - một dạng COW ở mức trang; đây là cách tiết kiệm bộ nhớ cho nhiều tiến trình dùng chung dữ liệu giống nhau [C-S23-002]. Khác với COW sau fork - vốn chia sẻ vì quan hệ cha con - KSM chia sẻ vì nội dung giống nhau, bất kể tiến trình nào. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Quan sát.* mincore() trả snapshot trang nào của mapping đang resident trong RAM, giúp đo hiệu quả mmap trước khi đọc dữ liệu [C-S23-005]. Đây là công cụ đơn giản để phân biệt ánh xạ đang thực sự được nạp với ánh xạ mới chỉ được khai báo. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* DAX ánh xạ trực tiếp thiết bị lưu trữ nhưng còn hạn chế (get_user_pages, RDMA, sendfile không hoạt động khi không có struct page; không chạy trên kiến trúc cache virtually mapped), và xử lý page fault an toàn (SIGBUS do lỗi media, userfaultfd cần đặc quyền) vẫn phức tạp [C-S23-010]. Nói cách khác, mmap đẹp về mặt mô hình nhưng phần khó nằm ở các trường hợp biên: thiết bị lạ, tệp co lại, lỗi media. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Ví dụ

Ví dụ 1 - trace COW sau fork. Giả sử tiến trình cha có trang vật lý F chứa biến x:

| Bước | Hành động | Trạng thái trang của x |
|---|---|---|
| 1 | cha ghi x = 1 | F thuộc cha, quyền ghi |
| 2 | fork() | F được chia sẻ read-only cho cha và con [C-S23-003] |
| 3 | con đọc x | vẫn là F, không sao chép |
| 4 | con ghi x = 2 | page fault, kernel cấp F' mới, sao nội dung F, mở quyền ghi [C-S23-003] |
| 5 | cha đọc x | vẫn thấy 1 trong F; con thấy 2 trong F' |

Điểm cần nhớ: sau bước 4, hai tiến trình không còn chia sẻ trang đó nữa, nhưng các trang chưa ghi vẫn tiếp tục được chia sẻ. Đó là lý do COW vừa tiết kiệm bộ nhớ vừa trong suốt với lập trình viên.

Ví dụ 2 - cùng một tệp, hai cờ khác nhau:

| Cờ | Thay đổi thấy bởi tiến trình khác | Ghi xuống tệp |
|---|---|---|
| MAP_SHARED | có | có (msync để kiểm soát thời điểm) [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập) |
| MAP_PRIVATE | không | không - bản sao COW [C-S23-004] |

Bảng này là công cụ chọn nhanh: nếu dữ liệu phải chia sẻ giữa các tiến trình hoặc bền xuống tệp, dùng MAP_SHARED; nếu chỉ cần một bản làm việc riêng, dùng MAP_PRIVATE. Cả hai dòng đều dựa trên nhận định chưa xác minh về ngữ nghĩa cờ.

Ví dụ 3 - quan sát tiết kiệm bộ nhớ. Một chương trình chạy nhiều worker giống nhau có thể đánh dấu các vùng dữ liệu chỉ đọc bằng MADV_MERGEABLE để KSM hợp nhất các trang giống hệt nhau [C-S23-002], rồi dùng mincore() để kiểm tra trang nào đang resident trước và sau khi hợp nhất [C-S23-005]. Nếu số trang resident giảm sau khi bật KSM, tiết kiệm là thật; nếu không, các vùng có thể đã khác nội dung. Quy trình này dựa trên các cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Cho rằng fork sao chép ngay toàn bộ bộ nhớ: nhờ COW, chi phí ban đầu chỉ là nhân bảng trang và tạo task_struct [C-S23-003].
- Dùng MAP_PRIVATE rồi mong thay đổi được ghi xuống tệp hoặc thấy bởi tiến trình khác [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Bắt SIGSEGV khi tệp bị cắt ngắn trong lúc mmap: sự kiện đúng là SIGBUS, không phải SIGSEGV [C-S23-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Coi shmget và shm_open là hai thế giới tách biệt: bên dưới chúng cùng dựa trên ánh xạ vùng nhớ chia sẻ qua fd [C-S23-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Quên msync khi cần dữ liệu MAP_SHARED bền xuống tệp tại một thời điểm xác định [C-S23-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Dùng mmap cho mọi tệp lớn mà bỏ qua áp lực trang và độ phức tạp xử lý lỗi: mmap giảm copy nhưng không miễn phí [C-S23-006].

## Tự kiểm tra
1. Nhớ lại: Sau fork, quyền của trang chung là gì và điều gì xảy ra khi một bên ghi? (xem mục COW sau fork)
2. Vận dụng: Bạn cần hai tiến trình cùng thấy cập nhật của nhau qua một tệp. Chọn MAP_SHARED hay MAP_PRIVATE, và dùng thêm lời gọi nào để kiểm soát thời điểm ghi? (xem mục MAP_SHARED và MAP_PRIVATE)
3. Nhớ lại / Vận dụng: Vì sao truy cập trang ngoài kích thước mới của tệp đang mmap gây SIGBUS chứ không phải SIGSEGV? (xem mục SIGBUS khi tệp co lại)
4. Vận dụng: Khi nào mmap không rõ ràng là lựa chọn tốt hơn read/write cho tệp lớn? (xem mục mmap so với read/write)

## Đọc thêm
- mmap(2) — https://man7.org/linux/man-pages/man2/mmap.2.html
- fork(2) — https://man7.org/linux/man-pages/man2/fork.2.html
- shm_open(3) — https://man7.org/linux/man-pages/man3/shm_open.3.html


# S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous

## Mục tiêu học
- So sánh được bốn mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm.
- Đối chiếu được readiness (select/poll/epoll) với completion (POSIX AIO, io_uring).
- Nhận diện được busy-wait và chọn được mô hình phù hợp với tải thực tế.

## Tiền đề
- S02 — Trạng thái và vòng đời tiến trình: Mô tả được các trạng thái của tiến trình và các chuyển đổi hợp lệ giữa chúng.

## Trực giác
Hãy hình dung bạn đặt món ở ba kiểu quán. Quán kiểu blocking: bạn đứng ở quầy đến khi món xong, không làm gì khác được. Quán kiểu non-blocking: nhân viên trả lời ngay là chưa có, bạn phải tự hỏi lại liên tục - nếu hỏi liên tục mà không chờ tín hiệu, bạn đốt thời gian. Quán kiểu signal-driven: nhân viên gọi bạn khi món sẵn sàng. Quán kiểu asynchronous: bạn đặt món rồi đi làm việc khác, khi xong họ mang đến tận bàn kèm kết quả. Điểm khác biệt then chốt giữa hai kiểu sau không phải là ai chờ, mà là ai giữ đồ: với tín hiệu sẵn sàng, bạn vẫn phải tự ra quầy lấy; với completion, món đã được xử lý xong và bàn giao kết quả.

## Cơ chế chi tiết

*Bốn mô hình.* Blocking I/O giữ tiến trình ngủ đến khi xong; non-blocking trả EAGAIN nếu chưa thể nên ứng dụng phải dùng readiness (select/poll/epoll); signal-driven báo SIGIO khi sẵn sàng (O_ASYNC + F_SETOWN/F_SETSIG qua fcntl); asynchronous khởi tạo thao tác và nhận completion sau (POSIX AIO, io_uring) [C-S24-001]. Bốn mô hình này khác nhau ở hai trục: ai chờ thao tác hoàn tất, và thông báo đến dưới dạng sẵn sàng hay hoàn tất. Blocking gộp cả hai vào một lời gọi; non-blocking và signal-driven tách phần chờ ra thành readiness; asynchronous chuyển hẳn phần thực thi cho kernel.

*Readiness so với completion.* Readiness chỉ báo thao tác sẽ không block và ứng dụng vẫn tự gọi read/write; completion báo thao tác đã xong kèm kết quả - io_uring dùng SQE mô tả thao tác, kernel thực thi, đặt CQE (res = kết quả) và io_uring_enter submit/reap [C-S24-002]. Khác biệt này quyết định cả mô hình lập trình lẫn mô hình sở hữu bộ đệm: với readiness, buffer thuộc ứng dụng và chỉ được kernel chạm tới trong lúc syscall chạy; với completion, kernel có thể đọc/ghi buffer sau khi ứng dụng đã submit, nên ứng dụng phải giữ buffer sống đến khi reap CQE.

*Đánh đổi.* Readiness rẻ, dễ hiểu, cho ứng dụng tự quyết định đọc bao nhiêu, nhưng tốn hai syscall mỗi I/O và dễ busy-loop; completion (io_uring) gộp submit và hoàn tất, hỗ trợ batch và zero-copy, nhưng đòi hỏi quản lý vòng đời buffer, SQPOLL và chỉ có trên Linux [C-S24-006]. Cái giá của completion không nằm ở syscall mà ở trách nhiệm: ứng dụng phải theo dõi buffer nào đang bay, khi nào được tái sử dụng, và xử lý kết quả bất đồng bộ ở đâu. Với workload đơn giản, cái giá đó thường lớn hơn phần tiết kiệm.

*Ai sở hữu bộ đệm.* Có thể tóm gọn bốn mô hình bằng câu hỏi bộ đệm: với blocking, non-blocking và signal-driven, kernel chỉ chạm buffer trong lúc syscall đang chạy, nên khi lời gọi trả về ứng dụng biết chắc buffer an toàn để đọc kết quả [C-S24-002]. Với asynchronous, kernel có thể còn đang dùng buffer sau khi submit, nên quyền sở hữu phải được chuyển giao tạm thời và chỉ lấy lại khi completion xuất hiện [C-S24-006]. Đây là lý do các API io_uring tiên tiến đi kèm registered buffer và những quy ước vòng đời rõ ràng [C-S24-010] (chưa xác minh: nguồn chưa đối chiếu độc lập). Nếu bỏ qua khác biệt này, code chạy đúng trên máy nhàn rỗi nhưng hỏng dưới tải - nơi completion đến trễ và buffer bị ghi đè trước khi kernel đọc xong.

*eventfd và signalfd.* eventfd cung cấp fd đếm sự kiện (có thể dùng báo hoàn tất I/O của kernel AIO), và signalfd chuyển signal thành dữ liệu đọc được qua fd - cả hai đều monitor được bằng select/poll/epoll [C-S24-003]. Hai cơ chế này cho phép nhét các sự kiện không phải file vào cùng một event loop: thay vì cài signal handler bất đồng bộ, ứng dụng đọc một fd. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Các thế hệ async.* POSIX AIO trong glibc được cài đặt ở user space bằng thread pool nên đắt và scale kém; io_uring là cơ chế kernel bất đồng bộ thật sự với SQ/CQ chia sẻ; kernel AIO hẹp hơn và chưa thay thế được POSIX AIO [C-S24-009]. Hệ quả thực hành là tên API không nói lên chi phí thật: một lời gọi trông như async có thể ẩn bên trong một thread pool. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* I/O tiến hóa từ blocking read/write, qua readiness multiplexing select rồi poll rồi epoll, song song là signal-driven (SIGIO), POSIX AIO, kernel AIO (io_submit) và io_uring với ring buffer chia sẻ [C-S24-008]. Dòng tiến hóa này cho thấy một xu hướng rõ: chuyển dần trách nhiệm thực thi từ ứng dụng sang kernel, và giảm số syscall trên mỗi thao tác. Nhận định lịch sử này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Busy-wait.* Lỗi phổ biến là quay vòng read/write trên fd non-blocking khi chưa chờ readiness, đốt CPU; đúng ra phải chờ POLLIN/POLLOUT hoặc dùng completion. Với epoll edge-triggered, phải đọc cho đến EAGAIN nếu không sẽ mất sự kiện [C-S24-007]. Hai lỗi này ngược nhau nhưng cùng gốc: không tôn trọng hợp đồng của cơ chế đang dùng - một bên là chờ đúng tín hiệu, một bên là đọc đúng đến hết. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Readiness trên fd không phải socket.* PSI cho phép đăng ký trigger trên /proc/pressure/* rồi chờ bằng select/poll/epoll - ví dụ thực tế của readiness notification trên fd không phải socket [C-S24-005]. Điều này nhắc rằng mô hình readiness không gắn với mạng: bất kỳ fd nào biểu diễn được trạng thái sẵn sàng đều tham gia event loop được. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* io_uring vẫn mở về bảo mật - có thể bị vô hiệu/giới hạn qua /proc/sys/kernel/io_uring_disabled - và portability vì là Linux-specific; việc quản lý bộ nhớ pinned (registered buffers) cũng là chủ đề đang phát triển [C-S24-010]. Cả ba điểm đều ảnh hưởng đến quyết định dùng io_uring trong sản phẩm: bề mặt tấn công của kernel, khóa nhà cung cấp hệ điều hành, và chi phí quản lý bộ nhớ. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Ví dụ

Cùng một tác vụ đọc socket, hai luồng thực thi khác nhau:

*Cách A - readiness.*
1. Đặt fd ở chế độ O_NONBLOCK [C-S24-001].
2. poll(POLLIN) và ngủ cho đến khi có sự kiện.
3. read(); nếu trả EAGAIN, quay lại bước 2 thay vì quay vòng [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
4. Xử lý dữ liệu trong buffer của ứng dụng.

*Cách B - completion với io_uring.*
1. Chuẩn bị SQE IORING_OP_READ trỏ tới buffer.
2. io_uring_enter để submit [C-S24-002].
3. Nếu dữ liệu chưa sẵn sàng, kernel có thể arm poll nội bộ (IORING_FEAT_FAST_POLL) thay vì trả EAGAIN cho ứng dụng [C-S24-004] (chưa xác minh: nguồn chưa đối chiếu độc lập).
4. Chờ CQE; đọc res để biết số byte thực sự đọc được [C-S24-002].
5. Chỉ khi reap xong mới được tái sử dụng buffer.

Khác biệt cốt lõi nằm ở bước 3-4: cách A trả quyền quyết định cho ứng dụng sau mỗi sự kiện, cách B để kernel hoàn tất thao tác và chỉ báo kết quả cuối. Bảng dưới tóm tắt bốn mô hình theo các trục liên quan:

| Mô hình | Ai chờ thao tác | Thông báo | Bộ đệm thuộc về |
|---|---|---|---|
| Blocking | kernel, trong lúc gọi | không cần | ứng dụng, không bị chạm sau khi trả về [C-S24-001] |
| Non-blocking + readiness | ứng dụng, qua select/poll/epoll | sẵn sàng | ứng dụng, kernel chỉ chạm trong syscall [C-S24-002] |
| Signal-driven | ứng dụng, qua SIGIO | sẵn sàng | ứng dụng [C-S24-001] |
| Asynchronous | kernel | hoàn tất | ứng dụng phải giữ sống đến khi nhận completion [C-S24-006] |

Ví dụ này dựa một phần vào các nhận định chưa xác minh về fast poll và lịch sử mô hình [C-S24-004] - nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 3 - gộp sự kiện không phải file vào cùng event loop: thay vì cài signal handler bất đồng bộ, tiến trình đọc signalfd như một fd thông thường, và một producer đánh thức consumer qua eventfd; cả hai fd đều đăng ký được vào epoll cùng với socket [C-S24-003]. Kết quả là vòng lặp chính chỉ còn một điểm chờ duy nhất, nên thứ tự xử lý sự kiện trở nên rõ ràng và dễ tái hiện hơn. Ví dụ này dựa trên các cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

## Sai lầm thường gặp
- Quay vòng read/write trên fd non-blocking thay vì chờ POLLIN/POLLOUT: đốt CPU mà không tăng thông lượng [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Với epoll edge-triggered, đọc một lần rồi bỏ: phải đọc đến EAGAIN nếu không sự kiện tiếp theo sẽ mất [C-S24-007] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Tái sử dụng buffer ngay sau khi submit io_uring: buffer phải sống đến khi reap CQE [C-S24-002] [C-S24-006].
- Coi POSIX AIO là bất đồng bộ thật: trong glibc nó dựa trên thread pool ở user space [C-S24-009] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Chọn completion cho mọi thứ: với workload nhỏ, quản lý vòng đời buffer và SQPOLL có thể đắt hơn hai syscall của readiness [C-S24-006].
- Trộn signal handler bất đồng bộ với event loop thay vì dùng signalfd: signalfd biến signal thành dữ liệu đọc được nên tránh được code handler khó kiểm soát [C-S24-003] (chưa xác minh: nguồn chưa đối chiếu độc lập).

## Tự kiểm tra
1. Nhớ lại: Bốn mô hình I/O khác nhau ở điểm nào theo thông báo sẵn sàng hay hoàn tất? (xem mục Bốn mô hình)
2. Vận dụng: Bạn đọc một socket bằng O_NONBLOCK - bước nào phải có trước read để tránh busy-wait? (xem mục Busy-wait)
3. Nhớ lại / Vận dụng: Vì sao buffer trong io_uring phải sống lâu hơn buffer trong mô hình readiness? (xem mục Readiness so với completion)
4. Vận dụng: Khi nào bạn vẫn chọn readiness dù io_uring hỗ trợ batch và zero-copy? (xem mục Đánh đổi)
5. Nhớ lại: Hai fd nào giúp đưa event và signal vào chung một event loop? (xem mục eventfd và signalfd)

## Đọc thêm
- io_uring(7) — https://man7.org/linux/man-pages/man7/io_uring.7.html
- aio(7) — https://man7.org/linux/man-pages/man7/aio.7.html
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html


# S25 — Chờ nhiều nguồn I/O: select, poll và epoll

## Mục tiêu học
- Giải thích được khác biệt giữa select, poll và epoll theo độ phức tạp khi số kết nối tăng.
- Áp dụng được epoll đúng cách ở chế độ level-triggered và edge-triggered.
- Nhận diện được các giới hạn và lỗi thường gặp khi multiplexing nhiều fd.

## Tiền đề
- S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous: So sánh được các mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm; đối chiếu readiness (select/epoll) với completion (POSIX AIO, io_uring).

## Trực giác
Hãy hình dung bạn là lễ tân trông coi nhiều chuông cửa khác nhau. select là một bảng điểm danh cố định: mỗi lần muốn biết chuông nào reo, bạn phải điền lại danh sách và bảng chỉ chứa được tối đa một số ô nhất định. poll là bảng danh sách dài hơn, không giới hạn cứng, nhưng vẫn là một tờ giấy bạn đưa ra rồi nhận lại. epoll khác hẳn: bạn đăng ký một lần những chuông cần nghe với người gác cửa, và khi có chuông reo, người đó chỉ đưa cho bạn danh sách những chuông vừa reo. Càng nhiều chuông, cách thứ ba càng rõ lợi thế - bạn không phải quét toàn bộ danh sách mỗi lần.

## Cơ chế chi tiết

*Ba API cùng mục đích.* select/poll/epoll đều đợi nhiều fd: select dùng ba fd_set giới hạn FD_SETSIZE (1024 trong glibc); poll dùng mảng pollfd không giới hạn cứng; epoll dùng instance trong kernel với interest list và ready list nên scale tốt với số lớn fd [C-S25-001]. Khác biệt nằm ở nơi lưu trạng thái quan tâm: với select và poll, danh sách fd nằm ở user space và được truyền vào mỗi lời gọi; với epoll, danh sách nằm trong kernel và sống qua nhiều lời gọi.

*Interest list và ready list.* epoll tách đăng ký khỏi chờ: epoll_ctl thêm/sửa/xóa fd trong interest list (khóa là fd + open file description + event), kernel đẩy fd sẵn sàng vào ready list, epoll_wait chỉ trả các mục trong ready list - chi phí không tăng theo số fd theo dõi [C-S25-002]. Cặp khóa fd + open file description giải thích một hành vi tinh tế: cùng một fd số có thể trỏ tới các open file description khác nhau sau khi dup hoặc đóng rồi mở lại, nên đăng ký epoll gắn với đối tượng mở chứ không chỉ với con số. Đây là chi tiết quan trọng khi gỡ bug kiểu sự kiện vẫn báo sau khi fd đã được tái sử dụng.

*Instance epoll.* Epoll instance là một file descriptor tạo bởi epoll_create/epoll_create1; tham số size đã bị bỏ qua từ Linux 2.6.8 vì kernel tự cấp phát động [C-S25-003]. Về phía kernel, eventpoll (fs/eventpoll.c) là subsystem cung cấp interface epoll, được mô tả trong kernel-doc của filesystems API summary [C-S25-004]. Hiểu rằng instance là một fd giúp giải thích vì sao nó có thể được truyền giữa các luồng hoặc đóng như mọi tài nguyên khác. Hai nhận định trên chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Level-triggered và edge-triggered.* Level-triggered báo sự kiện chừng nào điều kiện còn đúng (như poll), dễ lập trình nhưng có thể lặp vô ích; edge-triggered chỉ báo khi trạng thái đổi, giảm wakeup nhưng bắt buộc fd nonblocking và phải đọc hết đến EAGAIN, nếu không sẽ mất sự kiện và treo [C-S25-007]. Có thể nhớ bằng phép so sánh: level-triggered trả lời câu hỏi còn dữ liệu không, edge-triggered trả lời câu hỏi vừa có gì mới. Chế độ thứ hai hiệu quả hơn nhưng chuyển trách nhiệm đọc sạch dữ liệu về phía ứng dụng.

*Server edge-triggered.* Server edge-triggered: thêm listening socket với EPOLLIN|EPOLLET; khi accept kết nối thì set nonblocking và thêm EPOLLIN|EPOLLET; mỗi sự kiện phải read/write đến EAGAIN. epoll_wait trả các epoll_event (events + data) từ ready list [C-S25-005]. Luồng này chuẩn vì listening socket cũng có thể sinh nhiều kết nối trong một lần báo, nên vòng accept cũng phải chạy đến EAGAIN. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Mất sự kiện với edge-triggered.* Với edge-triggered, quên đọc hết socket đến EAGAIN khiến sự kiện tiếp theo không được báo và kết nối treo; epoll(7) mô tả đúng tình huống epoll_wait treo dù buffer còn dữ liệu, còn kqueue dùng EV_CLEAR cho ngữ nghĩa tương tự [C-S25-008]. Đây là lỗi kinh điển vì nó không biểu hiện dưới tải nhẹ - dữ liệu thường đến ít một nên một lần đọc là đủ. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Không chỉ socket.* epoll giám sát được không chỉ socket mà cả eventfd và signalfd - cơ chế biến đếm sự kiện hoặc signal thành fd cho event loop [C-S25-006]. Điều này khiến epoll trở thành trung tâm của một event loop thống nhất: mạng, tín hiệu và sự kiện nội bộ đều là fd. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Lịch sử.* Multiplexing tiến hóa: select (4.2BSD) rồi poll (Linux 2.1.23) rồi các giải pháp cho C10K: kqueue (FreeBSD 4.1), /dev/poll (Solaris), epoll (Linux 2.5.44); tài liệu C10K tổng hợp đánh đổi readiness level/edge và completion [C-S25-009]. Bài toán C10K - mười nghìn kết nối đồng thời - chính là động lực khiến các API quét toàn bộ danh sách bị thay bằng cơ chế ready list. Nhận định lịch sử này chưa xác minh vì có nguồn T3.

*epoll và kqueue.* epoll và kqueue cùng mô hình đăng ký một lần rồi chờ ready list, nhưng kqueue tổng quát hơn: kevent là cặp (ident, filter) hỗ trợ fd, signal, process, timer, vnode; epoll tách syscall (create/ctl/wait) và chỉ fd, kqueue gộp changelist + eventlist trong một kevent [C-S25-010]. Sự khác biệt này giải thích vì sao kqueue thường được coi là API thanh lịch hơn, còn epoll đơn giản hơn về mô hình. Nhận định này chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

*Vấn đề còn mở.* Multiplexing hàng triệu kết nối vẫn mở: thundering herd khi nhiều waiter, bộ nhớ mỗi fd (epoll khoảng 160 byte/fd trên 64-bit, giới hạn max_user_watches), starvation với edge-triggered, và thiếu portability giữa các cơ chế [C-S25-011]. Con số 160 byte/fd là chi phí cấu trúc, chưa kể buffer ứng dụng và các cấu trúc liên quan - nên khi tính dung lượng cho một triệu kết nối, cần cộng thêm phần của ứng dụng. Nhận định này chưa xác minh vì có nguồn T3.

## Ví dụ

Ví dụ 1 - so sánh ba API theo giới hạn và mô hình dữ liệu:

| Tiêu chí | select | poll | epoll |
|---|---|---|---|
| Cấu trúc dữ liệu | ba fd_set | mảng pollfd | interest list + ready list trong kernel [C-S25-001] |
| Giới hạn cứng | FD_SETSIZE, 1024 trong glibc | không giới hạn cứng | không theo số fd, nhưng có max_user_watches [C-S25-011] (chưa xác minh: có nguồn T3) |
| Nơi lưu danh sách quan tâm | user space, truyền mỗi lần gọi | user space, truyền mỗi lần gọi | kernel, đăng ký một lần [C-S25-002] |
| Chi phí khi số fd tăng | bị chặn bởi fd_set | mảng dài hơn | không tăng theo số fd theo dõi [C-S25-002] |

Bảng này dựa trên các nhận định chưa xác minh về giới hạn bộ nhớ, ngoài các dòng đã dẫn nguồn: nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 2 - vòng đời một kết nối edge-triggered:
1. Tạo epoll instance bằng epoll_create1; tham số size không còn ý nghĩa từ Linux 2.6.8 [C-S25-003] (chưa xác minh: nguồn chưa đối chiếu độc lập).
2. epoll_ctl thêm listening socket với EPOLLIN|EPOLLET vào interest list [C-S25-002].
3. epoll_wait trả sự kiện; accept trong vòng lặp đến khi hết kết nối chờ.
4. Với mỗi kết nối mới: set nonblocking, epoll_ctl thêm EPOLLIN|EPOLLET.
5. Khi đọc: read đến EAGAIN rồi mới quay lại epoll_wait; nếu không, sự kiện tiếp theo có thể không bao giờ đến [C-S25-007].
6. Khi đóng kết nối: epoll_ctl EPOLL_CTL_DEL và close fd.

Bước 5 là bước dễ sai nhất và cũng là nơi khác biệt giữa level-triggered và edge-triggered lộ rõ nhất. Với level-triggered, nếu đọc chưa hết, lần epoll_wait sau vẫn báo lại sự kiện - chậm nhưng không mất dữ liệu. Với edge-triggered, sự kiện chỉ đến một lần cho mỗi thay đổi trạng thái, nên phần dữ liệu còn lại sẽ nằm im trong buffer và kết nối trông như treo [C-S25-008] (chưa xác minh: nguồn chưa đối chiếu độc lập). Đây là lý do các thư viện event loop thường ẩn chi tiết này sau một vòng đọc chuẩn hóa.

Ví dụ 3 - đăng ký eventfd vào epoll: tạo eventfd, thêm vào epoll với EPOLLIN, rồi mỗi khi một luồng khác muốn đánh thức event loop, nó ghi một giá trị vào eventfd; epoll_wait trả sự kiện và loop đọc giá trị đó để reset bộ đếm [C-S25-006]. Mẫu này thay thế cho việc dùng pipe tự tạo - cùng mục đích nhưng ít fd hơn. Ví dụ này dựa trên cơ chế chưa xác minh vì nguồn hiện có chưa được đối chiếu độc lập.

Ví dụ 4 - ước lượng bộ nhớ: với khoảng 160 byte mỗi fd cho cấu trúc epoll [C-S25-011], một triệu fd tương đương khoảng 160 MB chỉ riêng cho cấu trúc này (160 byte × 1.000.000), chưa kể buffer ứng dụng. Con số này hữu ích để thấy rằng multiplexing hàng triệu kết nối là bài toán bộ nhớ, không chỉ bài toán độ phức tạp thuật toán. Ước lượng này dựa trên nhận định chưa xác minh về dung lượng mỗi fd.

## Sai lầm thường gặp
- Dùng select với fd có số hiệu lớn hơn FD_SETSIZE: giới hạn 1024 trong glibc khiến fd vượt ngưỡng không được theo dõi đúng [C-S25-001].
- Với edge-triggered, đọc một lần rồi quay lại epoll_wait: phải đọc đến EAGAIN, nếu không kết nối treo dù buffer còn dữ liệu [C-S25-008] (chưa xác minh: nguồn chưa đối chiếu độc lập).
- Giữ fd nonblocking ở level-triggered nhưng đọc quá ít: sự kiện sẽ báo lặp lại, đốt CPU vô ích [C-S25-007].
- Quên rằng khóa đăng ký epoll gồm cả open file description: sau khi fd được tái sử dụng, sự kiện có thể thuộc về đối tượng khác [C-S25-002].
- Cho rằng epoll miễn nhiễm mọi giới hạn: max_user_watches và bộ nhớ mỗi fd vẫn là ràng buộc thật khi số kết nối lên hàng triệu [C-S25-011] (chưa xác minh: có nguồn T3).

## Tự kiểm tra
1. Nhớ lại: select bị giới hạn bởi hằng số nào và ở đâu, còn poll dùng cấu trúc gì? (xem mục Ba API cùng mục đích)
2. Vận dụng: Bạn có 5.000 kết nối và cần giám sát tất cả - vì sao epoll phù hợp hơn select? (xem mục Interest list và ready list)
3. Nhớ lại / Vận dụng: Vì sao với edge-triggered bắt buộc phải đọc đến EAGAIN? (xem mục Level-triggered và edge-triggered)
4. Vận dụng: Ước tính bộ nhớ cấu trúc epoll cho 500.000 fd là bao nhiêu, và còn giới hạn nào khác ngoài bộ nhớ? (xem mục Ví dụ và Vấn đề còn mở)
5. Nhớ lại: Khóa của một đăng ký epoll gồm những thành phần nào? (xem mục Interest list và ready list)

## Đọc thêm
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html
- select(2) — https://man7.org/linux/man-pages/man2/select.2.html
- poll(2) — https://man7.org/linux/man-pages/man2/poll.2.html


# S26 — Interrupt, DMA và trình điều khiển thiết bị

## Mục tiêu học
- Mô tả được đường đi của một interrupt từ thiết bị qua interrupt controller đến trap handler và mã driver.
- Phân biệt được top half với bottom half, và interrupt với polling, theo ngữ cảnh chạy lẫn chi phí xử lý.
- Đánh giá được vai trò của DMA, NAPI và hướng đẩy driver ra user space trên một tải cụ thể.

## Tiền đề
- S24 — Các mô hình I/O: blocking, non-blocking, signal-driven và asynchronous: So sánh được các mô hình I/O theo luồng thực thi và quyền sở hữu bộ đệm; đối chiếu readiness (select/epoll) với completion (POSIX AIO, io_uring).

## Trực giác
Hãy hình dung CPU là người thợ đang tập trung làm một việc, còn thiết bị là đồng nghiệp ở phòng bên cạnh. Interrupt giống tiếng gõ cửa: người thợ tạm gác việc, mở cửa nhận đúng mẩu thông tin cần thiết rồi quay lại. DMA giống việc đồng nghiệp tự đẩy cả xe hàng vào kho thay vì người thợ phải ra tận nơi bê từng món. Driver là người phiên dịch giữa ngôn ngữ của thiết bị, tức các thanh ghi, và ngôn ngữ của kernel, tức hàng đợi cùng sleep/wakeup. Top half với bottom half là cách chia việc: mở cửa nhận hàng thật nhanh, rồi xử lý hàng lúc đã rảnh tay.

## Cơ chế chi tiết
Driver là phần mềm trong kernel điều khiển một loại thiết bị cụ thể như đĩa, mạng hay màn hình, và phần lớn mã của kernel sản xuất là mã driver thiết bị [C-S26-001]. Nói cách khác, khi đọc mã nguồn kernel, phần lớn những gì ta gặp là driver; hiểu driver là hiểu phần lớn hệ điều hành. Hai khái niệm đi kèm là interrupt và DMA: interrupt là tín hiệu phần cứng buộc CPU tạm gác công việc hiện tại để phản hồi sự kiện thiết bị, còn DMA là cơ chế thiết bị tự sao chép lô dữ liệu vào RAM để CPU khỏi đọc từng byte [C-S26-002]. Hiểu hai cơ chế này là hiểu vì sao CPU không phải quay vòng chờ đĩa hay card mạng, và vì sao driver là nơi hội tụ của cả phần cứng lẫn phần mềm.

Đường đi của một ngắt khá cố định. Thiết bị phát tín hiệu tới interrupt controller, trên RISC-V là PLIC; CPU nhận trap tại stvec; kernel trap handler chạy; rồi devintr() phân loại nguyên nhân và gọi handler của driver tương ứng [C-S26-004]. Vì mọi ngắt đều đi qua cùng một cửa vào, kernel có thể xử lý chung phần lưu trạng thái rồi mới phân nhánh theo nguyên nhân. Điểm đáng chú ý là trap handler không biết chi tiết thiết bị, nó chỉ định tuyến; mọi hiểu biết về thanh ghi và trạng thái thiết bị đều nằm trong driver. Nhờ vậy, thêm một loại thiết bị mới thường chỉ cần thêm một handler chứ không phải sửa con đường trung tâm.

Kernel chia việc xử lý ngắt thành hai tầng. Top half chính là interrupt handler: nó đọc hoặc ghi thiết bị rồi đánh thức bottom half. Bottom half chạy trong ngữ cảnh syscall của tiến trình và chờ dữ liệu bằng sleep/wakeup [C-S26-006]. Nhờ cách chia này, phần việc nặng không phải chạy trong ngữ cảnh ngắt, nơi mọi thứ phải nhanh và không được ngủ. Nếu top half ngủ, toàn bộ CPU có thể bị treo trong ngữ cảnh ngắt; tách bottom half ra ngữ cảnh tiến trình cho phép nó chờ dữ liệu một cách hợp lệ [C-S26-006]. Nói cách khác, top half mua sự an toàn bằng thời gian cực ngắn, còn bottom half mua sự thoải mái bằng ngữ cảnh tiến trình đầy đủ.

Đánh đổi cốt lõi giữa interrupt và polling phụ thuộc tần suất sự kiện. Khi sự kiện thưa, interrupt tiết kiệm CPU vì không phải chờ quay; nhưng mỗi ngắt tốn overhead, cỡ một microsecond trong ví dụ của MIT, nên ở tần suất cao interrupt có thể chiếm hết CPU và polling hiệu quả hơn [C-S26-010]. Con số một microsecond nghe nhỏ, nhưng nhân với hàng trăm nghìn sự kiện mỗi giây thì overhead vượt xa thời gian xử lý hữu ích. Đây là lý do các hệ thống thực tế thường lai hai cơ chế thay vì chọn một: ngắt đánh thức công việc khi im ắng, còn polling gánh tải khi sự kiện dồn dập.

Ở tầng Linux hiện đại, lớp generic IRQ tách flow handler (level, edge, simple, fasteoi, percpu) khỏi irq_chip mô tả phần cứng; công việc nhẹ trì hoãn từ ngắt có thể chạy trong softirq/BH context hoặc worker thread của workqueue [C-S26-005]. Việc tách đôi này cho phép cùng một logic xử lý dùng lại cho nhiều loại phần cứng khác nhau, trong khi phần mô tả phần cứng chỉ cần cung cấp các thao tác mask, ack hay eoi. Lịch sử của lớp này cũng đáng chú ý: __do_IRQ ban đầu là super-handler chung cho mọi loại ngắt, về sau Linux tách thành các flow handler chuyên biệt cho level/edge/simple/fasteoi/percpu và cuối cùng đã loại bỏ __do_IRQ [C-S26-015]. Cơ chế chống mất ngắt tồn tại ở cả hai phía: interrupt controller hoặc CPU ghi nhớ pending khi CPU tắt ngắt, và delayed disable mask trong flow handler dùng IRQ_PENDING để không mất edge interrupt khi gọi disable_irq [C-S26-013]. Ba nhận định vừa nêu về lớp generic IRQ, lịch sử __do_IRQ và cơ chế pending hiện chưa xác minh vì mới dựa trên tài liệu kernel, chưa có nguồn độc lập thứ hai đối chiếu.

Với mạng, NAPI là cơ chế xử lý sự kiện của network stack: ngắt thiết bị lập lịch một NAPI instance, driver poll theo budget; busy polling đánh đổi chu kỳ CPU lấy độ trễ thấp hơn [C-S26-011]. Budget chính là cách giới hạn công việc mỗi lần poll để một thiết bị không chiếm trọn CPU [C-S26-011]. NAPI thống nhất interrupt và polling trong cùng một instance: nó có thể được lập lịch bởi ngắt, được poll theo budget, busy-poll, hoặc chạy trong kernel thread riêng (threaded NAPI), và xử lý thường diễn ra trong softirq context [C-S26-016]. So với polling thuần trong thiết kế của paper, nơi net thread tự kiểm tra NIC và chỉ bật lại ngắt khi không còn gói, NAPI giữ ngắt như tín hiệu khởi động rồi chuyển sang poll khi có tải, tránh livelock [C-S26-017]. Khi tốc độ input vượt khả năng xử lý, interrupt có thể chiếm toàn bộ CPU, hiện tượng receive livelock: hàng đợi input đầy, gói mới vẫn bị đọc rồi vứt, nên công sức xử lý dở dang bị lãng phí [C-S26-012]. Các mô tả NAPI và livelock ở đoạn này chưa xác minh vì phần lớn dựa trên tài liệu kernel và ghi chú bài giảng, chưa được kiểm chứng độc lập.

Phần lịch sử và hướng đi cũng hé lộ đánh đổi dài hạn. Overhead ngắt tăng từ vài chu kỳ lên hàng nghìn chu kỳ, nên xu hướng là phần cứng thông minh hơn làm nhiều việc mỗi ngắt và chuyển driver ra user space; UIO hiện thực hướng này với module kernel nhỏ [C-S26-014]. Nhưng UIO không dùng cho thiết bị đã có subsystem chuẩn như mạng, serial, USB, còn microkernel đi xa hơn bằng cách đưa cả driver ra user-level service [C-S26-018]. Với DMA, mapping an toàn dựa vào IOMMU hoặc SWIOTLB khi thiết bị không truy cập được vùng nhớ; driver phải kiểm tra lỗi mapping, và cơ chế DMA API debug có thể phát hiện unmap sai kích thước hay sai hàm [C-S26-019]. Ba nhận định về UIO, microkernel và DMA mapping chưa xác minh vì nguồn chủ yếu là tài liệu hướng dẫn của kernel. Cuối cùng, 6.1810 2026 đưa driver thiết bị vào cả bài giảng LEC 11 Device drivers lẫn bài lab network driver, cho thấy đây là nội dung trọng tâm của khóa OS [C-S26-003]; nhận định này chưa xác minh vì chỉ dựa trên lịch học và trang lab của khóa.

## Ví dụ
Trace một byte đến qua UART 16550 theo từng bước. Thứ nhất, thiết bị lộ các thanh ghi memory-mapped gồm RHR/THR, IER, LSR và các thanh ghi khác. Thứ hai, khi RX FIFO chuyển từ rỗng sang có dữ liệu, thiết bị phát ngắt. Thứ ba, driver xác nhận bit Data Ready trong LSR rồi mới đọc byte từ RHR [C-S26-007]. Nối với đường đi ở trên: PLIC chuyển ngắt tới CPU, trap handler gọi devintr(), devintr() gọi handler UART, handler chạy ở top half rồi chuyển phần xử lý tiếp theo cho software interrupt; serial core cung cấp uart_write_wakeup để handler lên lịch phần xử lý đó khi TX buffer đã vơi [C-S26-009]. Hai mô tả chi tiết này chưa xác minh vì chỉ dựa trên ghi chú bài giảng và tài liệu driver API.

Một ví dụ khác là driver mạng Tulip trong lab networking: driver dùng vòng DMA descriptor cho TX/RX và nhận ngắt trên IRQ 33; handler quét receive ring tìm các gói NIC đã DMA vào RAM rồi chuyển chúng cho network stack [C-S26-008]. Ở đây có thể thấy đủ ba thành phần của chương: ngắt báo có hàng, DMA đã đặt hàng vào RAM, và driver là nơi đọc ring để chuyển hàng lên stack. So với UART, nơi mỗi ngắt thường tương ứng một vài byte, NIC xử lý theo lô gói, nên áp lực lên top half lớn hơn và NAPI trở nên đáng giá. Chi tiết về Tulip chưa xác minh vì chỉ có nguồn từ lab notes của khóa học.

## Sai lầm thường gặp
- Tưởng bottom half cũng chạy trong ngữ cảnh ngắt. Thực ra bottom half chạy trong ngữ cảnh syscall của tiến trình và có thể ngủ chờ dữ liệu [C-S26-006].
- Bỏ qua chi phí mỗi ngắt khi thiết kế driver. Ở tần suất cao, interrupt có thể chiếm hết CPU, nên polling có thể tốt hơn [C-S26-010].
- Cho rằng disable_irq không thể mất sự kiện. Edge interrupt có thể mất nếu flow handler không dùng IRQ_PENDING [C-S26-013], nhận định này chưa xác minh vì dựa trên tài liệu kernel.
- Cho rằng DMA mapping không thể sai. Driver vẫn phải kiểm tra lỗi mapping và debug trường hợp unmap sai kích thước [C-S26-019], chưa xác minh vì nguồn là tài liệu kernel.
- Coi interrupt storm là chuyện hiếm. Khi input vượt khả năng xử lý, receive livelock có thể đốt toàn bộ CPU vào việc đọc rồi vứt gói [C-S26-012], chưa xác minh vì dựa trên ghi chú bài giảng và tài liệu kernel.

## Tự kiểm tra
1. Nhớ lại: kể tên các chặng trên đường đi của một ngắt từ thiết bị đến handler của driver.
2. Vận dụng: một NIC nhận hàng trăm nghìn gói mỗi giây nên chọn interrupt thuần, polling thuần hay NAPI? Giải thích bằng đánh đổi chi phí ngắt.
3. Nhớ lại: top half và bottom half khác nhau ở ngữ cảnh chạy và khả năng ngủ như thế nào?
4. Vận dụng: vì sao DMA giúp giảm tải CPU ngay cả khi vẫn cần interrupt?

## Đọc thêm
- MIT 6.1810, bài giảng Interrupt: https://pdos.csail.mit.edu/6.1810/2026/lec/l-interrupt.txt (T2)
- Linux kernel, Generic IRQ: https://docs.kernel.org/core-api/genericirq.html (T1)
- Linux kernel, DMA API: https://docs.kernel.org/core-api/dma-api.html (T1)
- Linux kernel, NAPI: https://docs.kernel.org/networking/napi.html (T1)


# S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu

## Mục tiêu học
- Phân tích được ảnh hưởng của seek và sector hóa đến độ trễ đọc/ghi trên HDD so với SSD.
- So sánh được mq-deadline, kyber và BFQ theo mục tiêu độ trễ, thông lượng và công bằng.
- Đọc được số liệu block layer để phân biệt độ sâu hàng đợi với độ trễ thực tế.

## Tiền đề
- S26 — Interrupt, DMA và trình điều khiển thiết bị: Mô tả được đường đi của một interrupt từ thiết bị đến driver và chi phí xử lý.

## Trực giác
Hãy hình dung HDD như một giá hàng tròn quay đều, còn đầu từ là cánh tay phải chạy ngang để với đúng kệ rồi chờ đúng món đi ngang qua. Mỗi lần đổi kệ là một lần seek đắt đỏ; vì thế thứ tự các yêu cầu quan trọng hơn số lượng yêu cầu. SSD thì giống một tủ hồ sơ không có cánh tay: lấy nhiều ngăn cùng lúc được, nhưng ghi đè một hồ sơ lại kéo theo việc dọn cả ngăn. Lập lịch I/O vì thế không chỉ là xếp hàng, mà là chọn giữa việc chờ cho đầu từ đi một vòng dài hay phục vụ sớm vài yêu cầu nhỏ.

## Cơ chế chi tiết
HDD lưu dữ liệu trên các platter quay đều và đọc/ghi sector bằng cách seek đầu từ đến track rồi chờ sector quay tới, nên truy cập ngẫu nhiên chậm, cỡ 5-10 ms, còn truy cập tuần tự nhanh nhờ mật độ bit cao; SSD flash không có bộ phận cơ học và không chịu phạt random access như vậy [C-S27-001]. Cả hai loại đều lộ ra cùng một interface mảng sector, thường 512 byte, nhưng HDD cần reorder request theo vị trí đầu từ còn SSD được hưởng lợi từ nhiều queue song song; filesystem dùng block lớn 4 KB để giảm bookkeeping và seek [C-S27-002]. Sự khác biệt về bản chất phần cứng này quyết định mọi lựa chọn lập lịch phía sau.

Trên nền blk-mq, mq-deadline gán deadline, tức thời điểm hiện tại cộng read_expire hoặc write_expire, cho từng request, ưu tiên đọc, và xếp batch theo hướng đọc/ghi trong thứ tự sector tăng dần; fifo_batch quyết định cân bằng giữa độ trễ từng request và thông lượng tổng [C-S27-003]. Cách làm này phù hợp với HDD: đi theo hướng sector tăng dần là giảm seek, còn deadline bảo đảm không request nào bị đói quá lâu.

Kyber đi theo hướng ngược lại về tham số hóa: nó chỉ có hai tham số mục tiêu là độ trễ đọc và độ trễ ghi đồng bộ; nó throttle request để đạt các mục tiêu đó và là một trong các scheduler chọn được qua sysfs [C-S27-004]. Thay vì cố đoán thứ tự đĩa, kyber giới hạn số request đang xử lý để giữ độ trễ trong mục tiêu, phù hợp với thiết bị nhanh nơi hàng đợi sâu không còn là miễn phí.

BFQ là proportional-share scheduler chia băng thông theo trọng số, không chỉ thời gian; mặc định nó ưu tiên độ trễ hơn thông lượng, dùng B-WF2Q+ trên cây đỏ-đen với độ phức tạp O(log N), và hoạt động cả với thiết bị multi-queue [C-S27-005]. Đây là lựa chọn khi cần công bằng giữa nhiều tiến trình hoặc nhiều nhóm hơn là tối đa IOPS.

Hai tham số nhỏ lại quyết định lớn. fifo_batch nhỏ giảm độ trễ từng request còn giá trị lớn hơn tăng thông lượng; deadline chỉ kiểm tra expiry giữa các batch để tránh seek thêm, nên tham số này là điểm cân bằng trực tiếp giữa độ trễ và thông lượng [C-S27-009]. BFQ mặc định ưu tiên độ trễ: nó có thể idle thiết bị để đảm bảo service guarantee, đánh đổi thông lượng; với flash có queue nội bộ, slice_idle=0 thường cho thông lượng tốt hơn [C-S27-010]. Như vậy cùng một scheduler có thể là lựa chọn đúng trên HDD và sai trên NVMe, đơn giản vì thiết bị đã tự xếp hàng lệnh.

Danh sách scheduler hiện hành gồm mq-deadline, none, bfq và kyber; có thể đổi trên từng thiết bị bằng cách ghi tên vào /sys/block/<dev>/queue/scheduler [C-S27-006]. blk-mq được đưa vào vì thiết kế một hàng đợi một khóa không mở rộng tốt trên SMP và không khai thác được song song của SSD/NVM; thiết kế mới tạo software staging queue riêng theo CPU/node và các hardware dispatch queue ánh xạ submission queue/DMA ring của driver [C-S27-014]. Các scheduler Linux hiện đại là pluggable và chọn được lúc chạy qua sysfs, khác với mô hình elevator một hàng đợi thời HDD [C-S27-015]. I/O priority chỉ tác dụng khi scheduler hỗ trợ; ioprio_set là syscall cũ của Linux và thời kỳ đầu chỉ CFQ hỗ trợ, còn BFQ hiện nay vẫn phục vụ ioprio class theo thứ tự ưu tiên nghiêm ngặt [C-S27-016]. Nhóm nhận định về danh sách scheduler, lịch sử blk-mq và ioprio này chưa xác minh vì chủ yếu dựa trên tài liệu kernel đơn lẻ, chưa có nguồn độc lập thứ hai.

Hai hệ quả tinh vi hơn là thứ tự hoàn thành và giới hạn của idling. blk-mq không bảo đảm thứ tự hoàn thành request; tầng cao hơn như filesystem phải xử lý, và điều này quan trọng vì crash consistency phụ thuộc thứ tự ghi log trước khi install [C-S27-021]. Với thiết bị flash có xếp hàng lệnh nội bộ (NCQ), idling của BFQ luôn bất lợi cho thông lượng và hiện chưa có giải pháp cung cấp đồng thời bảo đảm dịch vụ mạnh lẫn thông lượng tối ưu [C-S27-020]. Hai nhận định này chưa xác minh vì dựa trên tài liệu blk-mq và BFQ của kernel.

Phần quan sát cũng đáng bàn. /sys/block/<dev>/stat chứa 17 giá trị gồm read/write I/O, merges, sectors, ticks, in_flight, io_ticks và time_in_queue; read/write ticks là tổng thời gian chờ tính bằng ms nên có thể tăng nhanh hơn 1000 mỗi giây khi nhiều request cùng chờ [C-S27-007]. Vì time_in_queue cộng dồn thời gian chờ của từng request đang xếp hàng, cùng một khoảng thời gian thực với queue depth lớn sẽ cho giá trị lớn hơn nhiều lần; so sánh in_flight và time_in_queue là cách đọc độ sâu hàng đợi và độ trễ thay vì chỉ nhìn thông lượng [C-S27-008]. Về độ bền, thiết bị có volatile write-back cache báo hoàn tất I/O trước khi dữ liệu thực sự nằm trên bộ nhớ bền; vì vậy fsync, sync hay unmount phải buộc flush cache (REQ_PREFLUSH) hoặc dùng FUA để đảm bảo dữ liệu không mất khi mất điện [C-S27-011]. Trên HDD, bố cục file rải rác gây seek liên tục giữa inode và nội dung nên grep trong thư mục nhiều file chậm hẳn so với bố cục gần nhau [C-S27-012]. SSD không sửa flash tại chỗ: nó ghi dữ liệu vào vị trí mới và cập nhật mapping table, xóa cả erase block khi mọi sector trong đó đã chuyển đi; ghi nhỏ, ngẫu nhiên vì thế gây write amplification và mài mòn [C-S27-013]. HDD cần reorder request theo vị trí đầu từ vì seek đắt, còn SSD/NVMe xử lý song song nhiều queue nên trọng tâm chuyển sang giảm khóa và khai thác parallelism; scheduler vẫn hữu ích cho fairness và độ trễ [C-S27-018]. Các nhận định trong đoạn này chưa xác minh vì nguồn hiện có là tài liệu kernel và ghi chú bài giảng, chưa được kiểm chứng độc lập.

## Ví dụ
Một phép tính nhỏ cho thấy vì sao seek quan trọng. Với HDD có truy cập ngẫu nhiên cỡ 5-10 ms, 100 lần đọc ngẫu nhiên tốn khoảng 0,5-1 giây chỉ để chờ cơ học, chưa tính thời gian truyền dữ liệu; cùng 100 lần đọc tuần tự thì nhanh hơn nhiều vì đầu từ gần như không phải đổi track [C-S27-001]. Đây chính là lý do mq-deadline xếp batch theo sector tăng dần thay vì phục vụ theo thứ tự đến [C-S27-003].

Ví dụ thứ hai là đọc /sys/block/<dev>/stat khi nghi ngờ đĩa chậm. Bạn thấy in_flight tăng trong khi thông lượng đo được gần như không đổi; time_in_queue tăng nhanh hơn nhiều so với số I/O hoàn tất, nghĩa là các request đang xếp chồng chứ không phải thiết bị bỗng chậm đi [C-S27-008]. Cùng một khoảng thời gian thực, queue depth càng lớn thì time_in_queue càng lớn hơn nhiều lần, nên so sánh hai chỉ số này là cách phân biệt hàng đợi sâu với độ trễ thực [C-S27-007]. Hai ví dụ chi tiết về số liệu này chưa xác minh vì dựa trên tài liệu thống kê block của kernel.

Ví dụ thứ ba là chọn scheduler theo workload. Một job biên dịch ghi nhiều file nhỏ trên HDD sẽ thấy lợi ích từ việc gộp ghi và xếp theo sector của mq-deadline, vì mỗi lần nhảy giữa inode và nội dung là một lần seek [C-S27-012] [C-S27-003]. Trên cùng workload nhưng chạy trên NVMe nhiều queue, việc giữ độ trễ mục tiêu bằng kyber hoặc tắt idling của BFQ bằng slice_idle=0 thường hợp lý hơn là cố reorder theo địa chỉ [C-S27-004] [C-S27-010]. Hai gợi ý cấu hình này chưa xác minh vì dựa trên tài liệu kernel mô tả scheduler.

## Sai lầm thường gặp
- Chỉ nhìn thông lượng để đánh giá đĩa. in_flight và time_in_queue mới cho biết độ sâu hàng đợi và độ trễ [C-S27-008], chưa xác minh vì dựa trên tài liệu kernel.
- Tin rằng write() hoàn tất là dữ liệu đã bền. Với write-back cache, fsync hoặc FUA mới là thứ buộc dữ liệu xuống bộ nhớ bền [C-S27-011], chưa xác minh vì dựa trên tài liệu kernel và ghi chú bài giảng.
- Đặt nội dung file rải rác trên HDD rồi ngạc nhiên vì grep chậm [C-S27-012], chưa xác minh vì nguồn là ghi chú bài giảng.
- Nghĩ SSD không cần scheduler vì không có seek. Scheduler vẫn hữu ích cho fairness và độ trễ [C-S27-018], chưa xác minh.
- Giả định request hoàn thành đúng thứ tự gửi. blk-mq không bảo đảm điều đó, nên crash consistency phải do tầng trên lo [C-S27-021], chưa xác minh.
- Dùng một scheduler cho mọi thiết bị. Cùng một lựa chọn có thể đúng trên HDD nhưng sai trên flash có queue nội bộ, nơi idling làm mất thông lượng [C-S27-010].

## Tự kiểm tra
1. Nhớ lại: vì sao HDD cần reorder request theo vị trí đầu từ còn SSD thì không?
2. Vận dụng: một máy chủ cơ sở dữ liệu chạy trên NVMe có nhiều tiến trình cùng ghi log và đọc bảng. Nên chọn mq-deadline, kyber hay BFQ? Nêu trade-off.
3. Nhớ lại: fifo_batch lớn ảnh hưởng gì đến độ trễ và thông lượng?
4. Vận dụng: bạn đọc được time_in_queue tăng nhanh trong khi IOPS không đổi. Kết luận hợp lý là gì?

## Đọc thêm
- Linux kernel, Block layer: https://docs.kernel.org/block/blk-mq.html (T1)
- Linux kernel, mq-deadline tunables: https://docs.kernel.org/block/deadline-iosched.html (T1)
- Linux kernel, BFQ: https://docs.kernel.org/block/bfq-iosched.html (T1)
- Linux kernel, Kyber: https://docs.kernel.org/block/kyber-iosched.html (T1)
- Linux kernel, Block statistics: https://docs.kernel.org/block/stat.html (T1)
- OSTEP, phần Persistence: https://pages.cs.wisc.edu/~remzi/OSTEP/ (T1)


# S28 — Page cache, buffering và writeback

## Mục tiêu học
- Giải thích được đường đi của một lần ghi từ write() qua page cache đến thiết bị lưu trữ.
- Phân biệt được ngữ nghĩa của fsync, fdatasync, sync, syncfs và msync theo mức bảo đảm bền dữ liệu.
- Đánh giá được đánh đổi giữa writeback trễ, độ trễ phản hồi và rủi ro mất dữ liệu khi tinh chỉnh tham số.

## Tiền đề
- S27 — I/O đĩa: HDD, SSD và lập lịch yêu cầu: Phân tích được ảnh hưởng của seek và lập lịch yêu cầu đến độ trễ đĩa HDD/SSD.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung page cache là quầy lễ tân của filesystem: ứng dụng gửi đơn ở quầy, quầy ghi sổ ngay và trả lời đã nhận, còn việc chuyển đơn xuống kho đĩa diễn ra sau đó theo lịch của người vận chuyển. write() thành công nghĩa là đơn đã vào sổ, không phải hàng đã nằm trong kho. fsync là yêu cầu khách đợi cho đến khi hàng thực sự nhập kho và có biên nhận. Writeback trễ là chuyến xe gom nhiều đơn nhỏ thành một chuyến lớn: hiệu quả hơn, nhưng nếu mất điện trước khi xe chạy thì sổ vẫn còn mà hàng thì mất. Còn dirty_ratio là sức chứa của kho tạm: đầy quá thì xe phải chạy gấp, và cú chạy gấp đó chính là độ trễ mà ứng dụng cảm nhận.

## Cơ chế chi tiết
**Page cache** là cách chính mà user và phần còn lại của kernel tương tác với filesystem; nó có thể bị bỏ qua (O_DIRECT) nhưng read/write/mmap thông thường đều đi qua nó, và đơn vị quản lý bộ nhớ trong đó là folio [C-S28-001]. Hiểu page cache là hiểu vì sao đọc lại một file vừa đọc nhanh hơn hẳn lần đầu: dữ liệu đã nằm trong RAM, chưa cần chạm đĩa.

Ngữ nghĩa của write rất dễ bị hiểu sai. write() thành công chỉ đưa dữ liệu vào page cache, không bảo đảm đã xuống đĩa; fsync/fdatasync đẩy dữ liệu, và metadata cần thiết, xuống thiết bị rồi chờ hoàn tất, còn sync() ghi mọi thứ đã cache của toàn hệ thống [C-S28-002]. Chính khoảng cách giữa hai mức bảo đảm này là nguồn gốc của nhiều lỗi mất dữ liệu trong ứng dụng thực tế.

Bên trong, address space quản lý các trang trong page cache của một file: trang được đánh dấu PG_Dirty khi bị ghi, writepages tìm các trang dirty và ghi ra storage, xóa Dirty và bật Writeback cho đến khi I/O hoàn tất [C-S28-004]. Vòng đời một trang dirty vì thế có ba trạng thái quan sát được: dirty, đang writeback, và sạch sau khi I/O xong.

Ai quyết định lúc ghi lại? Flusher nền thức dậy theo dirty_writeback_centisecs và ghi dữ liệu dirty quá hạn dirty_expire_centisecs; tiến trình ghi bị ép writeback khi dirty vượt dirty_ratio/dirty_bytes, còn flusher nền khởi động ở dirty_background_ratio/dirty_background_bytes [C-S28-005]. Nói cách khác, có hai ngưỡng: ngưỡng nền để bắt đầu dọn sớm, và ngưỡng cứng để buộc ứng dụng chờ.

Đánh đổi trung tâm là giữa hiệu năng và độ bền. Writeback trễ gom nhiều ghi nhỏ thành I/O lớn và giảm số lần xuống đĩa, đổi lại mất điện có thể mất dữ liệu trong cửa sổ dirty_expire/writeback; fsync là cách ép durability ngay [C-S28-010]. dirty_ratio/dirty_bytes giới hạn lượng trang dirty để tránh writeback storm và độ trễ tăng vọt; dirty_background_ratio quyết định lúc flusher nền bắt đầu, nên tinh chỉnh là đánh đổi giữa thông lượng ghi và độ trễ/độ bền [C-S28-011]. Đặt ngưỡng quá cao thì ứng dụng thấy nhanh nhưng mất nhiều khi sự cố; đặt quá thấp thì I/O nhỏ lẻ và độ trễ tăng.

Với mmap, msync đồng bộ thay đổi của vùng ánh xạ về filesystem: MS_ASYNC chỉ lên lịch còn MS_SYNC chờ hoàn tất; không có msync thì không bảo đảm thay đổi được ghi lại trước munmap [C-S28-003]. Ở tầng VFS, address_space là trung gian giữa storage và ứng dụng: dữ liệu được nạp vào theo trang, giao cho ứng dụng bằng copy hoặc mmap, và ghi lại thường theo cả trang nhưng có thể kiểm soát kích thước ghi mịn hơn [C-S28-006]. Hai nhận định này chưa xác minh vì dựa trên man page và tài liệu VFS, chưa có nguồn độc lập thứ hai.

Ngữ nghĩa bền dữ liệu có nhiều bẫy. Trước khi mất điện, fsync chờ thiết bị báo hoàn tất nên bảo đảm dữ liệu có thể đọc lại sau crash; nếu chưa fsync, write() đã trả về vẫn có thể mất dữ liệu và lỗi writeback có thể chỉ lộ ra ở fsync/write sau dưới dạng EIO [C-S28-007]. fsync trên file không bảo đảm directory entry của file đã xuống đĩa; để bền cả tên file phải fsync thêm file descriptor của thư mục chứa nó [C-S28-008]. sync() trên Linux chờ I/O hoàn tất nên cho bảo đảm tương đương fsync trên mọi file, khác với POSIX chỉ yêu cầu lên lịch ghi; syncfs giới hạn trong filesystem chứa fd và có thể báo lỗi writeback [C-S28-009]. sync_file_range thì không ghi metadata, không flush write cache thiết bị và không an toàn sau crash trừ khi chỉ ghi đè block đã cấp phát; man page cảnh báo nó nguy hiểm cho chương trình portable [C-S28-012]. Các nhận định về EIO, fsync thư mục, sync/syncfs và sync_file_range trong đoạn này chưa xác minh vì chủ yếu dựa trên man page đơn lẻ.

Các chế độ I/O khác nhau ở chỗ đặt dữ liệu. Buffered I/O đi qua page cache và trả về sau khi copy vào cache; O_DIRECT truyền thẳng giữa user buffer và storage, bỏ cache; mmap ánh xạ trang cache vào không gian địa chỉ và cần msync để kiểm soát ghi lại [C-S28-017]. O_DIRECT giảm ảnh hưởng cache nhưng tự nó chỉ cố gắng ghi đồng bộ, không bảo đảm metadata như O_SYNC; trộn O_DIRECT với buffered I/O hoặc mmap trên cùng file thường làm giảm thông lượng [C-S28-013]. O_DIRECT có thể yêu cầu căn chỉnh buffer, độ dài và offset theo block size tùy filesystem; từ Linux 6.1 có thể hỏi ràng buộc qua statx STATX_DIOALIGN [C-S28-018]. Với mmap, MAP_SHARED ghi thay đổi ra file nhưng thời điểm ghi được kiểm soát bằng msync; MAP_PRIVATE là copy-on-write và không mang thay đổi ra file [C-S28-014]. Bốn nhận định này chưa xác minh vì dựa trên man page của open, write và mmap.

Cuối cùng, bất đồng bộ làm bài toán khó hơn. io_uring không bảo đảm thứ tự hoàn thành: nếu đặt write rồi fsync vào submission queue, fsync có thể xong trước write vì hai thao tác chạy song song; muốn thứ tự phải dùng SQE liên kết, IOSQE_IO_DRAIN hoặc chờ CQE của request trước [C-S28-019]. io_uring hỗ trợ IORING_OP_FSYNC và IORING_OP_SYNC_FILE_RANGE nhưng vì completion không thứ tự, ứng dụng phải tự xây dựng giao thức chờ để có durability đúng nghĩa, đây là vấn đề thiết kế còn mở với async I/O [C-S28-020]. Hai nhận định này chưa xác minh vì dựa trên man page io_uring và fsync. Về lịch sử, page cache và buffer cache từng tách rời khiến cùng dữ liệu đĩa có thể bị cache hai lần; từ Linux 2.4 hai cache được hợp nhất, buffer_head trở thành metadata gắn trên folio của page cache [C-S28-015], nhận định này chưa xác minh vì có nguồn T3 là trang nội bộ về kernel.

## Ví dụ
Trace một lần ghi không fsync, theo từng bước có thể quan sát:
1. Ứng dụng gọi write(); kernel copy dữ liệu vào page cache, đánh dấu trang PG_Dirty và trả về thành công ngay [C-S28-002] [C-S28-004].
2. Flusher nền thức dậy theo dirty_writeback_centisecs và chọn các trang dirty quá hạn dirty_expire_centisecs để ghi ra storage [C-S28-005].
3. Khi lượng dirty vượt dirty_background_ratio hoặc dirty_background_bytes, flusher nền bắt đầu dọn; khi vượt dirty_ratio hoặc dirty_bytes, chính tiến trình ghi bị ép chờ writeback [C-S28-005].
4. Mất điện trước khi I/O hoàn tất: trang còn dirty hoặc đang Writeback mất dữ liệu dù write() đã trả về; đó chính là cửa sổ dirty_expire/writeback [C-S28-010].
5. Nếu ứng dụng gọi fsync trước khi mất điện, nó chờ thiết bị báo hoàn tất và dữ liệu đọc lại được sau crash; lỗi writeback có thể chỉ lộ ra ở fsync hoặc write sau dưới dạng EIO [C-S28-002] [C-S28-007].
Nếu file vừa được tạo, fsync trên file là chưa đủ: cần fsync cả thư mục chứa nó để directory entry bền [C-S28-008], chi tiết này chưa xác minh vì dựa trên man page fsync; bước 5 cũng chưa xác minh vì dựa trên man page write và fsync. Một mốc lịch sử: page cache và buffer cache từng tách rời khiến cùng dữ liệu đĩa có thể bị cache hai lần; từ Linux 2.4 hai cache được hợp nhất, buffer_head trở thành metadata gắn trên folio của page cache [C-S28-015], nhận định này chưa xác minh vì có nguồn T3.

Một trace khác là tinh chỉnh dirty_ratio. Giả sử một tiến trình ghi liên tục: khi lượng dirty vượt dirty_background_ratio, flusher nền bắt đầu dọn; khi vượt dirty_ratio, chính tiến trình bị ép chờ writeback [C-S28-005]. Vì vậy cùng một workload có thể thấy độ trễ tăng vọt ở ngưỡng cứng, và hạ ngưỡng là cách đổi thông lượng lấy độ trễ ổn định hơn [C-S28-011].

Trace thứ ba là ghi qua mmap. Ứng dụng mmap một file, sửa nội dung trong vùng ánh xạ; các trang tương ứng trong page cache trở nên dirty [C-S28-004]. Nếu chỉ munmap mà không msync, không có gì bảo đảm thay đổi được ghi lại trước khi ánh xạ biến mất; MS_SYNC mới là thứ chờ hoàn tất [C-S28-003]. Với MAP_PRIVATE, thay đổi thậm chí không bao giờ ra file vì đó là copy-on-write [C-S28-014]. Hai chi tiết về msync và MAP_PRIVATE chưa xác minh vì dựa trên man page mmap và msync.

## Sai lầm thường gặp
- Tin rằng write() trả về là dữ liệu đã bền. write() chỉ ghi vào page cache; fsync mới chờ thiết bị hoàn tất [C-S28-002].
- Quên fsync thư mục sau khi tạo hoặc đổi tên file [C-S28-008], chưa xác minh vì dựa trên man page fsync.
- Dùng sync_file_range như một fsync rẻ hơn. Nó không ghi metadata và không flush write cache thiết bị [C-S28-012], chưa xác minh.
- Nghĩ O_DIRECT thay thế được fsync metadata. O_DIRECT không bảo đảm metadata như O_SYNC [C-S28-013], chưa xác minh.
- Cho rằng munmap là đủ để đẩy thay đổi mmap xuống đĩa [C-S28-003], chưa xác minh.
- Coi sync() là rẻ. Trên Linux nó chờ I/O hoàn tất, tương đương fsync trên mọi file [C-S28-002] [C-S28-009], nhận định về syncfs còn chưa xác minh.
- Đặt write rồi fsync vào io_uring mà không ràng buộc thứ tự, rồi ngạc nhiên vì fsync hoàn tất trước [C-S28-019], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: write(), fsync() và sync() khác nhau ở mức bảo đảm nào?
2. Vận dụng: một dịch vụ ghi log bằng append rồi trả kết quả cho client. Nên gọi fsync ở đâu để không mất log khi mất điện, và đánh đổi là gì?
3. Nhớ lại: ba trạng thái của một trang trong page cache khi bị ghi là gì?
4. Vận dụng: vì sao đặt dirty_ratio quá cao có thể làm độ trễ tăng vọt thay vì giảm?

## Đọc thêm
- Linux kernel, Page cache: https://docs.kernel.org/mm/page_cache.html (T1)
- Linux kernel, VFS: https://docs.kernel.org/filesystems/vfs.html (T1)
- Linux kernel, VM sysctl: https://docs.kernel.org/admin-guide/sysctl/vm.html (T1)
- man7, fsync(2): https://man7.org/linux/man-pages/man2/fsync.2.html (T1)
- man7, write(2): https://man7.org/linux/man-pages/man2/write.2.html (T1)


# S29 — Chọn mô hình I/O theo tải: event loop và thread pool

## Mục tiêu học
- Phân biệt được event loop và thread pool theo đơn vị song song, chi phí bộ nhớ và cách xử lý công việc blocking.
- Đánh giá được khi nào một tải I/O-bound nên dùng event loop, khi nào nên dùng thread pool.
- Nhận diện được các lỗi làm sập mô hình đã chọn, từ callback blocking đến edge-triggered epoll đọc thiếu.

## Tiền đề
- S25 — Chờ nhiều nguồn I/O: select, poll và epoll: Giải thích được khác biệt giữa select, poll và epoll theo độ phức tạp khi số kết nối tăng.
- S10 — Chuyển ngữ cảnh: cơ chế và chi phí: Phân tích được chi phí context switch gồm lưu trạng thái và ô nhiễm cache.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- S14 — Biến điều kiện, semaphore và monitor: Áp dụng được condition variable hoặc semaphore để giải quyết bài toán producer–consumer.

## Trực giác
Event loop giống một người phục vụ duy nhất đi vòng quanh quầy: ai giơ tay thì xử lý, nhưng nếu một khách giữ anh ta quá lâu thì cả quầy chờ. Thread pool giống nhiều người phục vụ, mỗi người nhận một việc từ hàng đợi chung; khách nặng có thể chiếm một người nhưng những người khác vẫn chạy. Event loop thắng khi mỗi việc đều ngắn và số khách đông; thread pool thắng khi một số việc dài hoặc blocking. Câu hỏi thiết kế vì thế không phải chọn cái nào tốt hơn, mà là công việc của bạn thuộc loại nào và bạn định trả giá ở đâu: bộ nhớ stack cho mỗi luồng, hay một callback dài chặn tất cả.

## Cơ chế chi tiết
Event loop là vòng lặp single-thread nhận sự kiện I/O từ kernel và gọi callback tương ứng; libuv dùng epoll trên Linux, kqueue trên BSD/macOS, IOCP trên Windows, và mỗi loop gắn với một thread [C-S29-001]. Điểm mấu chốt là kernel chịu trách nhiệm chờ, còn loop chỉ chạy những gì đã sẵn sàng.

Thread pool là tập worker thread nhận task từ hàng đợi; ThreadPoolExecutor của Java tách corePoolSize, maximumPoolSize và workQueue, đồng thời tái dùng thread để giảm overhead khởi tạo mỗi task [C-S29-002]. Nhờ tái dùng, chi phí tạo thread chỉ trả một lần thay vì mỗi task, nhưng số thread vẫn là thứ quyết định chi phí bộ nhớ. Nhận định này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu Java và bài viết c10k.

Cơ chế reactor của event loop dựa trên danh sách sẵn sàng: epoll_wait trả danh sách fd sẵn sàng từ ready list, ứng dụng dispatch callback cho từng fd; epoll instance giữ interest list và ready list nên không phải quét toàn bộ fd mỗi lần [C-S29-003]. Đó là lý do epoll mở rộng tốt hơn select hay poll khi số fd tăng. Mô tả này chưa xác minh vì mới dựa trên man page epoll và bài viết c10k.

Trong thực tế, event loop thường phải mượn thread pool. Công việc blocking như file I/O, DNS, hoặc code do người dùng đẩy được libuv đưa vào thread pool toàn cục để event loop không bị chặn; network I/O thì luôn chạy trên thread của loop [C-S29-004]. Vì thế hai mô hình không loại trừ nhau mà thường xếp lớp. Chi tiết này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu thiết kế libuv.

Một event loop cụ thể còn có thứ tự pha. Trong Node.js, mỗi pha của event loop có FIFO callback queue; poll phase lấy I/O mới và block khi thích hợp, check phase chạy setImmediate, timers phase chạy setTimeout; process.nextTick chạy sau mỗi thao tác chứ không thuộc pha nào [C-S29-005]. Hiểu thứ tự này quan trọng vì nó quyết định callback nào chạy trước khi loop quay lại chờ. Thứ tự pha này chưa xác minh vì chỉ dựa trên nguồn T3 là tài liệu Node.js và libuv.

Đánh đổi chính nằm ở loại công việc. Event loop hiệu quả cho I/O-bound nhiều kết nối vì một thread quản nhiều fd, không cần stack cho mỗi kết nối; nhưng callback CPU-bound dài sẽ chặn toàn bộ loop [C-S29-009]. Thread pool phù hợp việc blocking/CPU-bound vì mỗi task có thread riêng có thể bị preempt bởi scheduler; cái giá là stack mỗi thread và context switch, nên số thread lớn rất tốn kém [C-S29-010]. Hai nhận định này chưa xác minh vì dựa trên tài liệu libuv, Node.js và ghi chú bài giảng, chưa có nguồn độc lập thứ hai; riêng nhận định về thread pool có nguồn T2 của khóa học.

Ở tải cao, chỉ số đáng nhìn là đuôi phân phối. Khi tải cao, độ trễ đuôi p99 và p99.9 quan trọng hơn trung bình; cấu trúc ứng dụng single-queue so với multi-queue quyết định liệu core rảnh có hấp thụ burst hay không, thread-per-connection một hàng đợi chung tốt hơn cho tail ở một số tải, còn partition theo connection làm n core giống n bản sao 1 core [C-S29-011]. Nhận định này chưa xác minh vì dựa trên ghi chú bài giảng về tail latency và man page epoll.

Hai lỗi làm hỏng mô hình. Nếu callback trong event loop gọi syscall blocking như đọc đĩa, DNS đồng bộ, sleep hay tính toán dài, toàn bộ kết nối khác bị đói vì chỉ có một thread xử lý; libuv tránh điều này bằng cách đưa file I/O và DNS vào thread pool [C-S29-012]. Với edge-triggered epoll, quên đọc hết dữ liệu đến EAGAIN sẽ làm event loop treo vĩnh viễn vì không còn event mới; epoll khuyến cáo dùng nonblocking fd và chỉ chờ event sau khi read/write trả EAGAIN [C-S29-013]. Nhận định đầu chưa xác minh vì dựa trên tài liệu libuv và Node.js.

Bên trong thread pool cũng có cơ chế riêng. ThreadPoolExecutor: nếu ít hơn corePoolSize thread đang chạy thì tạo thread mới kể cả khi thread khác rảnh; nếu đã đủ core thì xếp hàng; nếu hàng đầy mới tạo đến maximumPoolSize, quá thì reject [C-S29-007]. Hàng đợi bounded giúp tránh cạn tài nguyên khi dùng với maximumPoolSize hữu hạn nhưng khó tune; hàng đợi lớn cộng pool nhỏ giảm context switch nhưng có thể làm throughput thấp giả tạo, đặc biệt với task I/O-bound cần nhiều thread hơn số CPU [C-S29-008]. Hai nhận định này chưa xác minh vì dựa trên tài liệu Java và ghi chú bài giảng.

Lịch sử giải thích vì sao có nhiều mô hình. Bài toán C10K, giai đoạn 1999-2001, đặt mục tiêu 10.000 client đồng thời; các chiến lược tiến hóa từ select/poll sang readiness change như epoll/kqueue, async I/O completion, thread-per-client và thread pool [C-S29-014]. select bị giới hạn FD_SETSIZE, 1024 trong glibc, và phải reinit fd_set mỗi vòng; poll bỏ giới hạn nhưng vẫn quét toàn bộ mảng nên chậm dần khi số fd tăng, đó là động lực cho epoll [C-S29-015]. Hai nhận định này chưa xác minh vì dựa trên man page và bài viết c10k.

Cuối cùng là sắc thái readiness và completion. Reactor thông báo sẵn sàng rồi ứng dụng tự read/write; proactor thông báo hoàn tất và engine đã thực hiện I/O; POSIX AIO và io_uring nghiêng về completion, còn epoll là readiness [C-S29-016]. POSIX AIO trong Linux được glibc cài đặt ở user space với nhiều thread, tốn kém và scale kém; io_uring dùng submission/completion queue chia sẻ giữa user và kernel để tránh copy dữ liệu khi khởi tạo và hoàn tất I/O [C-S29-017]. Hỗ trợ hủy cũng chưa trọn vẹn: POSIX AIO cho phép cancel request nhưng buffer và aiocb phải còn hiệu lực đến khi hoàn tất, và cancel đồng thời các thao tác trên cùng aiocb là undefined [C-S29-018]. io_uring_setup trả về file descriptor; đóng fd giải phóng context nhưng có thể bất đồng bộ, nên không thể giả định tài nguyên được giải phóng ngay khi close [C-S29-019]. ThreadPoolExecutor shutdownNow chỉ interrupt best-effort; task không phản hồi interrupt có thể không bao giờ kết thúc [C-S29-020]. Năm nhận định này chưa xác minh vì dựa trên man page và tài liệu Java.

## Ví dụ
Xét một máy chủ chat giữ 10.000 kết nối TCP nhàn rỗi. Với select, FD_SETSIZE 1024 buộc phải chia thành nhiều process hoặc thread, và mỗi vòng lặp phải reinit fd_set [C-S29-015]. Với epoll, interest list và ready list nằm trong kernel, nên event loop chỉ nhận những fd thực sự có sự kiện [C-S29-003]. Một thread là đủ để quản 10.000 fd vì không cần stack cho mỗi kết nối [C-S29-009]; đây chính là điểm mà bài toán C10K muốn chứng minh [C-S29-014]. Ba nhận định này chưa xác minh vì dựa trên tài liệu và bài viết cộng đồng.

Nhưng nếu mỗi tin nhắn chat phải ghi xuống đĩa trước khi broadcast, file I/O blocking sẽ chặn loop. Lúc đó libuv đẩy ghi file sang thread pool toàn cục để loop tiếp tục chạy [C-S29-004], và thread pool phải đủ lớn cho số tác vụ blocking đồng thời. Nếu thay vào đó mỗi kết nối có một thread riêng, 10.000 thread tiêu tốn stack và context switch [C-S29-010]; đổi lại, một thread bị block không kéo theo các thread khác. Đây là minh họa trực tiếp cho trade-off: event loop tối ưu bộ nhớ, thread pool tối ưu khả năng chịu blocking. Chi tiết về việc libuv đẩy I/O sang thread pool trong ví dụ này chưa xác minh vì dựa trên tài liệu thiết kế libuv.

## Sai lầm thường gặp
- Chặn event loop bằng syscall đồng bộ trong callback [C-S29-012], chưa xác minh vì dựa trên tài liệu libuv.
- Với edge-triggered epoll, đọc chưa đến EAGAIN đã chờ event tiếp theo, khiến loop treo [C-S29-013].
- Cho rằng càng nhiều thread càng nhanh. Stack và context switch làm chi phí tăng phi tuyến [C-S29-010].
- Nghĩ thread pool chỉ là hàng đợi. Thứ tự tạo thread theo core, rồi xếp hàng, rồi mở rộng tới maximum mới là ngữ nghĩa thật [C-S29-007], chưa xác minh.
- Đo độ trễ trung bình rồi kết luận mô hình tốt, trong khi tail mới là thứ người dùng cảm nhận [C-S29-011], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: event loop trên Linux dùng cơ chế kernel nào để chờ I/O, và ai chạy callback?
2. Vận dụng: một dịch vụ vừa nhận webhook vừa nén ảnh. Nên đặt phần nén ở đâu và vì sao?
3. Nhớ lại: ThreadPoolExecutor xử lý task mới theo thứ tự nào khi core đã đầy?
4. Vận dụng: vì sao cùng 10.000 kết nối, select lại cần nhiều thread hơn epoll?

## Đọc thêm
- man7, epoll(7): https://man7.org/linux/man-pages/man7/epoll.7.html (T1)
- man7, aio(7): https://man7.org/linux/man-pages/man7/aio.7.html (T1)
- man7, io_uring_setup(2): https://man7.org/linux/man-pages/man2/io_uring_setup.2.html (T1)
- MIT 6.1810, Threads: https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt (T2)
- MIT 6.1810, Tail latency: https://pdos.csail.mit.edu/6.1810/2026/lec/l-tail.txt (T2)


# S30 — Tài nguyên hệ thống và chủ sở hữu

## Mục tiêu học
- Phân loại được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- Giải thích được vì sao nhiều fd có thể trỏ cùng một open file description và hệ quả của việc chia sẻ đó.
- Áp dụng được quy ước đóng tài nguyên đúng chỗ để tránh rò rỉ, race và cạn giới hạn.

## Tiền đề
- S03 — Process API: tạo, thay thế và thu hồi tiến trình: Giải thích được ngữ nghĩa của fork, exec, wait; SIGCHLD và thu hồi zombie/orphan.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.
- S13 — Khóa: spinlock, mutex và futex: Giải thích được cách dựng spinlock/mutex từ atomic, vai trò futex và nhu cầu memory barrier.
- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.

## Trực giác
Hãy hình dung mỗi tiến trình là một văn phòng có tủ hồ sơ riêng. **File descriptor** không phải là hồ sơ, mà là số ngăn trong tủ; mở một file là cấp một ngăn trỏ tới một hồ sơ thật nằm ở kho chung. Hai ngăn có thể trỏ cùng một hồ sơ, và lúc đó cả hai cùng thấy con trỏ đọc dịch khi một bên đọc. Đóng một ngăn không có nghĩa là hủy hồ sơ: hồ sơ chỉ bị hủy khi ngăn cuối cùng đóng lại. Chủ sở hữu tài nguyên, vì thế, không phải là con số fd, mà là tập hợp những ngăn cùng trỏ tới một đối tượng ở kho. Và tủ có sức chứa hữu hạn: hết ngăn thì mọi yêu cầu mở mới đều bị từ chối, dù kho phía sau còn rộng.

## Cơ chế chi tiết
Tài nguyên hệ thống là các đối tượng hữu hạn được cấp cho tiến trình, gồm file descriptor cho tệp, socket, pipe, epoll, cùng bộ nhớ, khóa và luồng; chủ sở hữu là đơn vị chịu trách nhiệm giải phóng, thường là tiến trình hoặc kernel object [C-S30-001]. Cách nghĩ theo chủ sở hữu giúp trả lời câu hỏi khó nhất của chương: ai đóng tài nguyên này và đóng khi nào.

Đối tượng trung tâm là fd. fd là chỉ số vào bảng file descriptor của tiến trình và trỏ tới một open file description; qua dup hoặc fork, nhiều fd có thể trỏ cùng open file description và chia sẻ file offset lẫn status flags [C-S30-002]. Nói cách khác, offset không nằm trong fd mà nằm trong đối tượng được chia sẻ, nên hai fd cùng trỏ một đối tượng sẽ đọc tiếp nhau thay vì đọc lại từ đầu.

dup tạo fd mới trỏ cùng open file description, chia sẻ file offset và status flags nhưng không chia sẻ fd flags như close-on-exec; dup2 và dup3 chuyển fd đích atomically, đóng fd đích cũ trước khi tái dùng [C-S30-005]. fork sao chép bảng fd của cha sang con; mỗi fd con trỏ cùng open file description với fd cha tương ứng nên cha và con chia sẻ offset, status flags và thuộc tính signal-driven I/O [C-S30-006]. Vì thế, chương trình fork+exec phải đóng các fd không cần ở child, nếu không reference sẽ bị giữ lâu hơn dự kiến.

close chỉ giải phóng open file description khi fd cuối cùng trỏ tới nó bị đóng; nếu file đã unlink thì việc đóng fd cuối cùng mới xóa file [C-S30-007]. Mỗi tiến trình có giới hạn tài nguyên: RLIMIT_NOFILE giới hạn fd tối đa, vượt sẽ nhận EMFILE, và RLIMIT_NPROC giới hạn số thread/process theo user; các giới hạn này được fork thừa kế và giữ qua exec [C-S30-003]. Hai nhận định này chưa xác minh vì dựa trên man page kernel.

Rò rỉ fd xảy ra khi nhánh lỗi bỏ qua close hoặc cleanup: mỗi fd chiếm một slot trong RLIMIT_NOFILE, chạm trần thì mọi open, socket, accept hay dup trả EMFILE, đó là lý do chương trình dùng cleanup tập trung kiểu goto out hoặc RAII [C-S30-013]. Khi cần dọn hàng loạt, close_range đóng toàn bộ fd trong khoảng bằng một syscall thay vì liệt kê /proc/self/fd và close từng cái; CLOSE_RANGE_UNSHARE tránh race với thread khác chia sẻ bảng fd, hữu ích trước exec hoặc khi dọn dẹp [C-S30-014]. Không được retry close() sau lỗi vì fd đã được giải phóng sớm và có thể bị thread khác tái sử dụng; muốn biết lỗi I/O hãy fsync trước close [C-S30-015]. Trong tiến trình đa luồng, close fd khi thread khác đang dùng có thể gây race vì số fd được tái sử dụng; trên Linux, syscall I/O đang block giữ reference tới open file description nên nó có thể hoàn tất sau close, nhưng không thể đoán fd nào sẽ được cấp lại [C-S30-011]. socket() và accept() trả fd mới, thấp nhất còn trống; dùng SOCK_CLOEXEC và SOCK_NONBLOCK ngay khi tạo tránh race fcntl với fork+exec, còn accept4 cho phép đặt các flag này cho socket kết nối [C-S30-012]. Bốn nhận định về close_range, retry close, race đa luồng và SOCK_CLOEXEC chưa xác minh vì dựa trên man page của kernel.

Việc quan sát tài nguyên cũng đi qua /proc. Có thể liệt kê tài nguyên của tiến trình qua /proc/<pid>/fd: mỗi entry là symlink tới file thật, với pipe hoặc socket là type:[inode] và fd ẩn danh là anon_inode:file-type; lsof hiển thị cùng thông tin này [C-S30-008]. /proc/<pid>/fdinfo/<fd> cho biết thêm pos, flags, mnt_id, ino và thông tin đặc thù loại fd như epoll hiển thị các tfd/events, eventfd hiển thị counter, timerfd hiển thị clockid/ticks; đây là công cụ hữu ích khi debug rò rỉ [C-S30-009]. Hai nhận định này chưa xác minh vì dựa trên man page proc_pid_fd và proc_pid_fdinfo.

Bối cảnh lịch sử thiết kế của mô hình fd bắt đầu từ bảng mô tả mở dùng chung của UNIX, được chuẩn hóa qua POSIX; dup2 có từ 4.3BSD/SVr4, còn dup3 và close_range là bổ sung muộn hơn, close_range lấy ý tưởng từ FreeBSD [C-S30-016]. Cơ chế anon_inode cho thấy mô hình này tiếp tục mở rộng: nhiều loại tài nguyên kernel như epoll, eventfd, timerfd được biểu diễn qua cùng một con số fd, đến mức /proc/pid/fd liệt kê chúng như file [C-S30-017]. Câu hỏi thiết kế xuyên suốt là làm sao user space cầm một con số nhỏ mà không thấy địa chỉ kernel: fd là chỉ số vào bảng per-process trỏ tới open file description, còn handle Windows là chỉ số vào bảng handle per-process trỏ tới object kernel, và object đó có thể được nhiều handle chia sẻ, nên cả hai đều là indirection qua bảng [C-S30-018]. Khác biệt chính là fd mang ngữ nghĩa file, offset và flags trong open file description theo quy ước POSIX, còn handle Windows tổng quát hơn, áp cho mọi loại object như thread, event hay registry key, với quyền truy cập gắn lúc mở [C-S30-019]. Bốn nhận định này chưa xác minh vì dựa trên man page và tài liệu Microsoft.

Với async I/O, vòng đời tài nguyên tách khỏi vòng đời request. Với io_uring, đóng fd của application không tự hủy request đang chờ vì io_uring giữ reference riêng cho mỗi request; muốn dừng phải cancel tường minh, và không phải operation nào cũng cancel được, disk I/O đã submit thường không [C-S30-020]. Cancellation là inherently racy: giữa lúc submit cancel và lúc kernel xử lý, request đích có thể đã hoàn tất, lỗi, hoặc không còn cancelable; ứng dụng phải xử lý mọi kết quả như 0, -ENOENT, -EALREADY hay -ECANCELED thay vì giả định hủy thành công [C-S30-021]. io_uring giữ reference tới file cho request đang chờ, nên vòng đời fd và request tách rời nhau; điều này buộc ứng dụng async phải định nghĩa giao thức sở hữu rõ ràng, khi nào đóng fd và khi nào chờ CQE, và đây vẫn là vấn đề quản lý tài nguyên còn mở [C-S30-022]. Ba nhận định này chưa xác minh vì dựa trên man page io_uring.

Chia sẻ fd có hai mặt. Chia sẻ fd giúp cha con phối hợp I/O qua pipe hay socket và giảm số fd mở, nhưng vì chia sẻ offset nên lseek hay read của bên này ảnh hưởng bên kia; đóng sớm tránh rò rỉ và chạm giới hạn nhưng có thể cắt I/O đang chờ [C-S30-010]. Ngay cả câu hỏi nền tảng cũng đáng nhớ: bài đọc xv6 đặt câu hỏi fd số nguyên thực sự trỏ tới gì khi open() trả về, nhấn mạnh fd là chỉ mục vào bảng do kernel quản lý chứ không phải bản thân file [C-S30-004]. Hai nhận định này chưa xác minh vì dựa trên man page và tài liệu khóa học.

## Ví dụ
Trace một rò rỉ fd trong daemon. Vòng lặp accept một kết nối, xử lý, nhưng nhánh lỗi return mà không close. Mỗi vòng lặp rò một slot; khi chạm RLIMIT_NOFILE, accept trả EMFILE và daemon ngừng nhận kết nối mới dù CPU còn rảnh [C-S30-013] [C-S30-003]. Bạn xác nhận bằng cách đếm entry trong /proc/<pid>/fd, thấy số fd tăng đều theo thời gian, và fdinfo cho thấy các socket còn treo ở trạng thái mở [C-S30-008] [C-S30-009]. Cách sửa điển hình là cleanup tập trung ở một nhãn out hoặc RAII, và nếu cần dọn trước exec thì dùng close_range với CLOSE_RANGE_UNSHARE [C-S30-014]. Các chi tiết về /proc và close_range trong ví dụ này chưa xác minh vì dựa trên man page.

Một trace khác là chia sẻ offset sau fork. Cha mở file, đọc 100 byte đầu rồi fork; child đọc tiếp từ fd của nó và nhận byte thứ 101 chứ không phải từ đầu, vì fd cha và con trỏ cùng open file description [C-S30-006]. Nếu muốn child đọc độc lập, child phải tự open lại file thay vì thừa hưởng fd. Điều tương tự xảy ra với dup trong cùng tiến trình: hai fd chia sẻ offset nên đọc xen kẽ sẽ nối tiếp nhau, còn close-on-exec là thuộc tính riêng của từng fd chứ không đi theo đối tượng chung [C-S30-005]. Chuỗi ví dụ này cho thấy chủ sở hữu thật là open file description chứ không phải con số fd [C-S30-002].

## Sai lầm thường gặp
- Retry close() sau khi nó trả lỗi. fd đã được giải phóng và có thể bị thread khác tái sử dụng [C-S30-015], chưa xác minh vì dựa trên man page.
- Quên close ở nhánh lỗi, rồi chỉ thấy triệu chứng EMFILE ở nơi khác [C-S30-013].
- Nghĩ close xóa file. File đã unlink chỉ bị xóa khi fd cuối cùng đóng [C-S30-007], chưa xác minh.
- Đóng fd io_uring rồi tưởng request đang chờ bị hủy theo [C-S30-020], chưa xác minh.
- Close fd trong thread này khi thread khác đang đọc/ghi, gây race vì số fd được tái sử dụng [C-S30-011], chưa xác minh.

## Tự kiểm tra
1. Nhớ lại: fd, open file description và file on-disk khác nhau ở điểm nào?
2. Vận dụng: một tiến trình fork rồi exec, và child vô tình giữ socket của cha. Hậu quả là gì và sửa thế nào?
3. Nhớ lại: vì sao không được retry close() sau lỗi?
4. Vận dụng: dịch vụ dùng io_uring bị rò tài nguyên dù đã close fd. Bạn kiểm tra gì tiếp theo?
5. Nhớ lại: vì sao hai fd tạo bằng dup lại chia sẻ file offset?

## Đọc thêm
- man7, close(2): https://man7.org/linux/man-pages/man2/close.2.html (T1)
- man7, dup(2): https://man7.org/linux/man-pages/man2/dup.2.html (T1)
- man7, fork(2): https://man7.org/linux/man-pages/man2/fork.2.html (T1)
- man7, getrlimit(2): https://man7.org/linux/man-pages/man2/getrlimit.2.html (T1)
- man7, proc_pid_fd(5): https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html (T1)
- man7, io_uring_cancelation(7): https://man7.org/linux/man-pages/man7/io_uring_cancelation.7.html (T1)


# S31 — Quy ước sở hữu và thứ tự giải phóng

## Mục tiêu học
- Áp dụng được quy ước một chủ sở hữu duy nhất cho mỗi tài nguyên để xác định ai chịu trách nhiệm giải phóng.
- Sắp xếp được thứ tự giải phóng ngược với thứ tự giành tài nguyên trong mã có nhiều tài nguyên lồng nhau.
- Nhận diện được các tình huống giải phóng sai thứ tự hoặc giải phóng khi tài nguyên còn đang được dùng, dẫn tới use-after-free hoặc treo.

## Tiền đề
- S30 — Tài nguyên hệ thống và chủ sở hữu: Phân tích được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- S06 — Tạo, hủy và chờ luồng: Áp dụng được join, detach và thứ tự hủy đúng để tránh tài nguyên treo.

## Trực giác
Hãy hình dung mỗi tài nguyên như một cuốn sách mượn từ thư viện: thẻ mượn ghi rõ ai đang chịu trách nhiệm trả, và người đó phải trả đúng cuốn sách mình đã mượn chứ không phải cuốn khác nằm cùng kệ. Khi một người mượn nhiều cuốn, họ thường trả theo thứ tự ngược với lúc mượn, vì cuốn mượn sau có thể cần cuốn mượn trước để đọc. Nếu hai người cùng nghĩ mình sở hữu một cuốn, một người có thể trả nó trong khi người kia vẫn đang đọc; nếu ai đó trả nhầm cuốn vừa được xếp lại kệ, người mượn kế tiếp có thể mất sách. Quy ước sở hữu và thứ tự giải phóng chính là tấm thẻ mượn và hàng đợi trả sách được viết thành luật của mã nguồn.

## Cơ chế chi tiết
Quy ước sở hữu gán mỗi tài nguyên - bộ nhớ heap, khóa, file descriptor, socket - cho một chủ sở hữu duy nhất chịu trách nhiệm giải phóng. Trong C++ chủ sở hữu thường là một object RAII; trong Rust mỗi giá trị có đúng một owner và khi owner ra khỏi scope thì giá trị bị drop. Nhờ vậy câu hỏi ai gọi close, free hay unlock luôn có một câu trả lời duy nhất thay vì phụ thuộc quy ước ngầm giữa các thành phần. [C-S31-001]

RAII biến quy ước đó thành cơ chế của ngôn ngữ: constructor giành tài nguyên, destructor giải phóng, và destructor chạy khi object ra khỏi scope - kể cả khi thoát qua exception nhờ stack unwinding. Vì destructor của các object cục bộ chạy ngược với thứ tự khởi tạo, tài nguyên cũng được trả ngược với thứ tự giành. [C-S31-002]

Thứ tự ngược không phải nghi thức mà là ràng buộc phụ thuộc: tài nguyên giành sau có thể dùng tài nguyên giành trước, nên nó phải được trả trước. Một khóa bảo vệ buffer phải được giải phóng sau khi buffer không còn ai dùng, và một file descriptor đang đọc dữ liệu vào vùng nhớ cấp phát động phải được đóng trước khi vùng nhớ đó bị free. RAII mã hóa ràng buộc này bằng thứ tự khai báo biến cục bộ. [C-S31-002]

Go thay destructor bằng defer: lời gọi bị hoãn chạy sau khi hàm bao quanh return, theo thứ tự LIFO, với tham số được đánh giá ngay tại câu lệnh defer. Vì tham số chốt tại chỗ, defer src.Close() giữ đúng đối tượng đã mở tại thời điểm defer chứ không phải giá trị biến đổi sau đó. Python tương đương hóa mẫu try/finally bằng câu lệnh with qua giao thức context manager. [C-S31-002]

Ba ngôn ngữ đặt trọng tâm khác nhau: C++ dựa vào quy ước RAII với destructor tất định và move để chuyển ownership; Rust kiểm tra ownership tĩnh lúc biên dịch với một owner duy nhất cùng quy tắc mượn (nhiều tham chiếu đọc hoặc một tham chiếu mutable), drop tất định; Go dựa vào GC cho bộ nhớ và defer LIFO cho dọn dẹp thủ công, không có kiểu ownership được kiểm tra trong hệ thống kiểu. [C-S31-007] (chưa xác minh: so sánh tổng hợp từ nhiều tài liệu, chưa được đối chiếu chéo.)

Đánh đổi với garbage collection: GC thu hồi bộ nhớ còn reachable theo chu kỳ nên giảm công quản lý thủ công, nhưng thời điểm giải phóng không tất định và nó không đảm bảo cho tài nguyên phi bộ nhớ như file descriptor. RAII giải phóng tất định tại điểm biết trước và xử lý được cả tài nguyên phi bộ nhớ, đổi lại vòng đời tài nguyên bị ràng buộc vào scope của object và lập trình viên phải thiết kế kiểu sở hữu cẩn thận. [C-S31-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)

Về lịch sử, RAII là kỹ thuật lâu đời của C++, sau này còn được gọi là Scope-Bound Resource Management. C++11 bổ sung move semantics để chuyển giao ownership giữa object, container và thread một cách an toàn; tư tưởng này được các ngôn ngữ khác tiếp nhận qua trait Drop của Rust và câu lệnh with (PEP 343) của Python. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Giải phóng sai thứ tự hoặc khi tài nguyên còn đang được dùng gây use-after-free và treo. pthread_mutex_destroy trên mutex đang bị giữ hoặc đang được luồng khác dùng là hành vi không xác định; close() một file descriptor khi luồng khác đang I/O có thể gây race vì số descriptor được tái sử dụng; và không được thử close() lại sau lỗi vì có thể đóng nhầm descriptor đã được tái sử dụng. [C-S31-005]

Cơ chế tái sử dụng descriptor làm lỗi khó thấy: sau khi close, số nguyên đó trở về pool và lần open kế tiếp có thể nhận đúng số cũ. Một luồng còn giữ bản sao số descriptor sẽ thao tác trên tài nguyên hoàn toàn khác - file khác, socket khác - nên lỗi biểu hiện ở nơi xa nguyên nhân. Vì vậy quy ước sở hữu phải bao gồm cả việc cấm dùng lại bản sao sau khi đã chuyển giao quyền sở hữu. [C-S31-005]

Với mutex, thứ tự còn nghiêm ngặt hơn: destroy một mutex đang bị giữ là hành vi không xác định, còn để luồng khác dùng mutex đã destroy là dùng bộ nhớ đã giải phóng. Quy ước hợp lý là mutex thuộc sở hữu của cấu trúc chứa nó, và chỉ được destroy sau khi mọi luồng có thể chạm tới nó đã được join. [C-S31-005]

Quy ước sở hữu còn phải trả lời câu hỏi về nhánh lỗi: nếu hàm nhận tài nguyên rồi thất bại giữa chừng, ai giải phóng phần đã giành? Mẫu RAII và defer giải quyết bằng cách đặt điểm giải phóng ở cuối scope thay vì cuối đường đi thành công, nên mọi lệnh return sớm đều đi qua cùng một cơ chế thay vì qua các nhánh close thủ công rải rác. [C-S31-002]

Move semantics bổ sung khả năng chuyển ownership mà không sao chép: sau khi move, object nguồn không còn sở hữu tài nguyên nên destructor của nó không giải phóng lần hai, còn object đích trở thành chủ sở hữu mới. Đây là cơ chế giúp container và thread nhận tài nguyên một cách an toàn thay vì chia sẻ ngầm. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Trong mã async, vòng đời tài nguyên còn khó vì tác vụ có thể bị hủy giữa chừng. Structured concurrency ràng buộc coroutine con vào scope cha - cha chờ con xong và hủy lan truyền xuống con - như Kotlin làm với CoroutineScope; ở Rust, future tự tham chiếu buộc phải có Pin và cơ chế pin_drop vẫn còn là API thử nghiệm. [C-S31-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
std::unique_ptr sở hữu đối tượng và giải phóng khi ra khỏi scope; nó có thể gắn custom deleter như fclose để quản FILE* mở bằng fopen. Tương tự, ví dụ CopyFile của Go dùng defer src.Close() ngay sau khi mở file nguồn, nên file vẫn được đóng dù os.Create thất bại ở nhánh lỗi. Cả hai minh họa cùng một ý: điểm giải phóng nằm trên mọi đường đi, kể cả nhánh lỗi. [C-S31-003] (chưa xác minh: ví dụ minh họa từ tài liệu, chưa được đối chiếu chéo.)

Trace minh họa lỗi thứ tự với descriptor (giá trị fd là ký hiệu N, không phải số đo thực):
1. Luồng A mở file, nhận fd N.
2. Luồng B được truyền fd N để đọc.
3. Luồng A close(N) vì công việc của A xong.
4. Luồng C mở socket, kernel cấp lại đúng fd N.
5. Luồng B tiếp tục đọc trên fd N - nhưng giờ là socket của C.
Kết quả: dữ liệu đi nhầm đích, hoặc lỗi chỉ xuất hiện ở C. Quy ước đúng phải quy định B hoặc A - không thể cả hai - là chủ sở hữu fd N, và chỉ chủ sở hữu được close. [C-S31-005]

Trace tương tự cho mutex:
1. Luồng A giữ mutex M và đang cập nhật cấu trúc.
2. Luồng B gọi pthread_mutex_destroy(M).
3. Luồng A tiếp tục ghi rồi unlock - trên mutex đã bị destroy.
Đây là hành vi không xác định, không chỉ là lỗi logic. [C-S31-005]

Với Python, cùng một mẫu xuất hiện ở dạng with: context manager giành tài nguyên trong __enter__ và trả trong __exit__, nên thân with có thể raise mà không bỏ rơi tài nguyên. Khi lồng nhiều with, thứ tự trả vẫn là LIFO - khối trong cùng được trả trước - đúng như destructor của biến cục bộ. [C-S31-002]

## Sai lầm thường gặp
- Tin rằng garbage collector dọn được file descriptor: GC chỉ quản lý bộ nhớ còn reachable, không đảm bảo đóng tài nguyên phi bộ nhớ như fd. [C-S31-004] (chưa xác minh: đánh đổi GC/RAII, chưa được đối chiếu chéo.)
- Gọi close() lần nữa sau khi nhận lỗi: fd có thể đã được tái sử dụng, lần close thứ hai đóng nhầm tài nguyên của người khác. [C-S31-005]
- Destroy mutex khi còn luồng giữ hoặc dùng: hành vi không xác định, thường biểu hiện thành treo hoặc crash xa nơi gây lỗi. [C-S31-005]
- Đặt defer trong vòng lặp rồi tưởng nó chạy cuối mỗi vòng: defer chạy khi hàm bao quanh return, nên tài nguyên của cả vòng lặp chỉ được trả một lần ở cuối. [C-S31-002]
- Để hai thành phần cùng nghĩ mình sở hữu một tài nguyên mà không thống nhất ai close: mỗi bên có thể giải phóng khi bên kia còn dùng, dẫn tới double close hoặc close sớm. [C-S31-001]
- Tưởng rằng move là giải phóng ngay: move chỉ chuyển quyền sở hữu, tài nguyên vẫn sống tới khi owner mới ra khỏi scope. [C-S31-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: RAII được định nghĩa bởi cặp hành vi nào trong constructor và destructor?
2. Vận dụng: một hàm mở hai file rồi khóa mutex theo thứ tự file, file, mutex - thứ tự giải phóng đúng là gì và vì sao?
3. Nhớ lại: vì sao close() trên fd đang được luồng khác dùng lại nguy hiểm hơn một vùng nhớ bị free?
4. Vận dụng: thiết kế quy ước sở hữu cho một hàm nhận fd từ caller - ai chịu trách nhiệm close, và điều đó thay đổi thế nào ở nhánh lỗi?
5. Vận dụng: với một hàng đợi dùng mutex bảo vệ và một fd ghi log, thứ tự destroy/close nào đúng khi dừng dịch vụ, và vì sao?

## Đọc thêm
- Rust Book, What Is Ownership: https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html
- Go blog, Defer, Panic, and Recover: https://go.dev/blog/defer-panic-and-recover
- Python reference, Compound statements (with): https://docs.python.org/3/reference/compound_stmts.html


# S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết

## Mục tiêu học
- Phân loại được ba dạng rò rỉ tài nguyên: heap, file descriptor và luồng.
- Đọc được các dấu hiệu tăng đơn điệu qua /proc và các mã lỗi EMFILE/EAGAIN tương ứng.
- Phân biệt được cache giữ tài nguyên có chủ đích với rò rỉ thật.

## Tiền đề
- S31 — Quy ước sở hữu và thứ tự giải phóng: Áp dụng được quy ước sở hữu và thứ tự giải phóng tài nguyên để tránh treo hoặc use-after-free.

## Trực giác
Hãy hình dung một bồn chứa nước có vòi nhỏ giọt: mỗi giọt không đáng kể, nhưng mực nước chỉ dâng chứ không tự giảm, và khi chạm miệng bồn thì nước tràn ra ngoài. Rò rỉ tài nguyên hoạt động đúng như vậy - mỗi vòng lặp giữ thêm một chút, tải cao hay thấp không làm mực nước hạ xuống, và khi chạm giới hạn thì các chức năng khác bắt đầu hỏng. Cache thì khác: nó là bồn có van xả, giữ nước có chủ đích nhưng xả khi cần. Câu hỏi chẩn đoán vì thế không phải là bồn có nước không, mà là mực nước có xu hướng tăng đơn điệu hay dao động quanh một mức, và có van xả hay không.

## Cơ chế chi tiết
Rò rỉ tài nguyên là tài nguyên được cấp phát nhưng không bao giờ được trả lại. Ba dạng phổ biến trong một tiến trình là khối heap còn cấp mà mất tham chiếu - Valgrind báo là block chưa free khi chương trình kết thúc - file descriptor còn mở trong bảng fd của tiến trình, và luồng joinable chưa được join hay detach, thứ mà man page pthread_join gọi là zombie thread tiêu tốn tài nguyên hệ thống. [C-S32-001]

Điểm chung là tính đơn điệu: mỗi lần chạy qua đoạn mã rò rỉ lại giữ thêm tài nguyên nên số đo tăng dần thay vì dao động theo tải. Heap làm RSS tăng; fd làm số entry trong /proc/<pid>/fd tăng tới giới hạn mềm ghi trong /proc/<pid>/limits rồi open và socket trả EMFILE; luồng tăng tới RLIMIT_NPROC hoặc threads-max và pthread_create trả EAGAIN khi hết tài nguyên. [C-S32-002]

Vì sao tính đơn điệu quan trọng khi chẩn đoán? Một chỉ số dao động - tăng khi tải cao, giảm khi rảnh - thường là cache hoặc pool có giới hạn; chỉ số chỉ tăng mới là dấu hiệu rò rỉ. Các mã lỗi EMFILE và EAGAIN là điểm cuối của đường cong: khi chúng xuất hiện, tài nguyên đã cạn, và mọi chức năng dựa trên tài nguyên đó hỏng theo chứ không riêng thao tác gây lỗi. [C-S32-002]

Điều kiện để kết luận rò rỉ là có baseline và xu hướng, không phải một điểm đo. Cùng một mức RSS cao có thể là workload lớn, cache nóng hoặc rò rỉ; chỉ khi đường cong tiếp tục đi lên qua các chu kỳ tải giống nhau mới loại được hai khả năng đầu. Vì giới hạn là hữu hạn, thời gian tới khi chạm EMFILE hay EAGAIN có thể ước lượng từ tốc độ tăng - đủ để quyết định sửa ngay hay theo dõi tiếp. [C-S32-002]

Trên server, cách quan sát rẻ nhất là đếm entry của /proc/<pid>/fd theo thời gian và so với soft limit Max open files trong /proc/<pid>/limits. Đếm định kỳ cho thấy xu hướng; so với limit cho biết còn bao nhiêu dư địa trước khi chạm EMFILE; lọc theo tiến trình bằng lsof thu hẹp về đúng tiến trình nghi vấn. [C-S32-003] (chưa xác minh: quy trình quan sát tổng hợp, chưa được đối chiếu chéo.)

Đọc /proc/<pid>/fdinfo/<n> cho biết mỗi fd trỏ tới file thường, socket, pipe, eventfd hay epoll. Phân loại này chỉ ra loại tài nguyên bị rò rỉ: nếu socket chiếm đa số và tăng đều thì nghi vấn nằm ở đường accept hoặc kết nối không đóng; nếu file thường tăng thì nghi vấn ở file log hay file dữ liệu mở mà không close. [C-S32-003] (chưa xác minh: quy trình quan sát tổng hợp, chưa được đối chiếu chéo.)

Cache cố tình giữ tài nguyên để tái sử dụng nên cần chính sách giới hạn và loại bỏ; thiếu hai thứ đó cache biến thành rò rỉ. WeakHashMap giữ key bằng tham chiếu yếu để entry tự mất khi key không còn dùng, nhưng value vẫn được giữ mạnh nên value trỏ ngược key sẽ chặn thu hồi. Hướng dẫn GC của Go cũng khuyến nghị cleanup/finalizer chỉ là fallback chứ không là cơ chế duy nhất cho tài nguyên ngoài bộ nhớ. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Chính sách cache tối thiểu gồm giới hạn kích thước và quy tắc loại bỏ; thiếu giới hạn, cache tăng theo số key duy nhất đã thấy - tức theo lịch sử chứ không theo tải hiện tại. Đây là lý do các cache production thường có TTL hoặc kích thước tối đa, và cũng là lý do rò rỉ qua cache khó phân biệt với rò rỉ thật khi chỉ quan sát từ ngoài. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Rò rỉ ẩn thường nằm ở thread-local. Giá trị gắn với key TSD chỉ được dọn nếu pthread_key_create đăng ký destructor; pthread_key_delete không gọi destructor cho các giá trị còn gắn ở các luồng khác, nên tài nguyên gắn vào key có thể sống lâu hơn key. Đây là dạng rò rỉ khó thấy vì bảng key là toàn cục còn giá trị lại nằm rải trong từng luồng. [C-S32-005]

Closure là dạng rò rỉ thứ hai: closure giữ biến môi trường đã capture theo tham chiếu hoặc move, nên closure sống lâu sẽ giữ tài nguyên lâu hơn dự kiến. Một callback đăng ký vào event loop mà không bao giờ được gỡ sẽ kéo theo mọi thứ nó capture - fd, buffer, thậm chí cả object lớn. [C-S32-005]

So sánh ba dạng: rò rỉ heap giữ vùng địa chỉ và RSS cho tới khi tiến trình thoát; rò rỉ fd giữ đối tượng kernel và số fd, bị chặn bởi RLIMIT_NOFILE; rò rỉ luồng giữ stack và task kernel, với luồng joinable đã kết thúc chỉ được giải phóng khi join hoặc detach. Cả ba đều được hệ điều hành thu hồi khi tiến trình kết thúc, nên hậu quả nặng nhất thuộc về tiến trình sống lâu - server, daemon, worker pool. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Tiến trình càng sống lâu, chi phí của rò rỉ càng lớn: một worker chạy vài giây có thể không kịp chạm giới hạn, trong khi daemon chạy nhiều tuần tích lũy đủ để chết vì EMFILE hay EAGAIN. Đây là lý do các dịch vụ dài hạn thường đặt restart định kỳ như biện pháp tạm thời - nhưng restart chỉ che dấu hiệu, không sửa quy ước sở hữu đã sai. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Về công cụ, Memcheck của Valgrind dùng dynamic binary instrumentation với các bit V/A, chạy kiểm tra leak khi chương trình kết thúc và phân loại definitely, indirectly, possibly lost cùng still reachable. Sau đó ASan và LeakSanitizer chuyển sang compiler instrumentation cộng runtime library: LSan gần như không thêm chi phí cho đến pha kiểm tra leak ở cuối tiến trình, và ASan tích hợp sẵn LSan bật mặc định trên Linux. [C-S32-006] (chưa xác minh: chi tiết lịch sử công cụ, chưa được đối chiếu chéo.)

Trong production, phát hiện rò rỉ vẫn khó vì các leak detector đầy đủ chủ yếu chạy offline - tài liệu ASan và LSan nói rõ runtime của chúng không dành để liên kết vào executable production. Vì vậy production phải quan sát gián tiếp qua /proc (fd, limits, RSS), trong khi việc phân loại rò rỉ vẫn chưa hoàn thiện (Valgrind thừa nhận cách chia still reachable/possibly lost có thể cải thiện) và cleanup/finalizer của Go không được đảm bảo chạy khi chương trình thoát. [C-S32-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Trace minh họa quy trình khoanh vùng rò rỉ fd trên một server (số fd là ký hiệu K, không phải số đo thực):
1. Ghi nhận /proc/<pid>/fd có K entry lúc khởi động.
2. Sau mỗi chu kỳ tải, K tăng đều và không giảm khi tải về 0.
3. So với Max open files trong /proc/<pid>/limits: dư địa giảm dần.
4. Khi chạm soft limit, accept trả EMFILE trong khi CPU rảnh.
5. Đọc fdinfo của các fd cao: đa số là socket - nghi vấn kết nối không được close.
6. lsof -p <pid> xác nhận danh sách socket tương ứng với các peer.
[C-S32-003] (chưa xác minh: quy trình minh họa, chưa được đối chiếu chéo.)

Với heap, phân loại của Memcheck cho một trace tương ứng:
- definitely lost: khối không còn tham chiếu nào - rò rỉ chắc chắn.
- indirectly lost: khối chỉ được giữ bởi một khối đã definitely lost.
- possibly lost: còn tham chiếu nội bộ nhưng không phải con trỏ tới đầu khối.
- still reachable: còn con trỏ hợp lệ khi thoát - thường là global hoặc cache cố ý.
Việc phân loại giúp tách rò rỉ thật khỏi tài nguyên cố ý giữ tới khi tiến trình thoát. [C-S32-006] (chưa xác minh: chi tiết công cụ, chưa được đối chiếu chéo.)

Trace cho rò rỉ luồng:
1. Mỗi request tạo một luồng joinable nhưng không join hay detach.
2. Số luồng tăng đều; stack của các luồng đã kết thúc vẫn được giữ.
3. Tới RLIMIT_NPROC hoặc threads-max, pthread_create trả EAGAIN.
4. Dịch vụ không tạo được worker mới dù CPU còn trống.
Khác với fd, luồng đã kết thúc vẫn tiêu tốn tài nguyên kernel cho tới khi được join hoặc detach - nên đếm luồng phải đếm cả phần còn sống lẫn phần đã kết thúc nhưng chưa thu hồi. [C-S32-001] [C-S32-002]

## Sai lầm thường gặp
- Coi mọi tăng trưởng bộ nhớ là rò rỉ: cache và pool tăng rồi ổn định, còn rò rỉ tăng đơn điệu. [C-S32-002]
- Không đặt giới hạn và chính sách loại bỏ cho cache: cache dần biến thành rò rỉ. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Quên destructor cho thread-local key: giá trị gắn vào key không bao giờ được dọn. [C-S32-005]
- Cho rằng luồng đã kết thúc là tài nguyên đã trả: luồng joinable còn giữ tài nguyên tới khi join hoặc detach. [C-S32-001]
- Tin WeakHashMap là đủ: value mạnh trỏ ngược key vẫn chặn thu hồi. [C-S32-004] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Chỉ đo RSS mà bỏ fd và luồng: ba loại rò rỉ có dấu hiệu và giới hạn khác nhau. [C-S32-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)
- Bỏ qua rò rỉ nằm trong thư viện hoặc runtime bên dưới: thread-local và closure là nơi mã ứng dụng khó thấy nhất. [C-S32-005]
- Dựa vào restart định kỳ để che rò rỉ thay vì sửa nguồn: tài nguyên vẫn bị giữ giữa các lần restart và giới hạn vẫn có thể chạm trong một chu kỳ cao điểm. [C-S32-002]

## Tự kiểm tra
1. Nhớ lại: hai mã lỗi tương ứng với cạn fd và cạn luồng là gì?
2. Nhớ lại: bốn nhóm phân loại leak của Memcheck là gì?
3. Vận dụng: một server tăng RSS đều đặn nhưng số fd ổn định - bạn kiểm tra gì tiếp theo và vì sao?
4. Vận dụng: cache tăng đều tới một mức rồi dừng - làm sao phân biệt với rò rỉ và nên xử lý thế nào?
5. Vận dụng: vì sao pthread_key_delete không đủ để dọn thread-local?
6. Nhớ lại: vì sao luồng joinable đã kết thúc vẫn được coi là rò rỉ?

## Đọc thêm
- Valgrind Memcheck manual: https://valgrind.org/docs/manual/mc-manual.html
- proc_pid_fdinfo(5): https://man7.org/linux/man-pages/man5/proc_pid_fdinfo.5.html
- proc_pid_limits(5): https://man7.org/linux/man-pages/man5/proc_pid_limits.5.html


# S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên

## Mục tiêu học
- Chọn được công cụ phù hợp với lớp lỗi cần tìm: bộ nhớ, race, rò rỉ hay tài nguyên hệ thống.
- Giải thích được cơ chế shadow memory 8:1 của AddressSanitizer và giới hạn của nó.
- Đọc được kết quả leak summary của Memcheck và LeakSanitizer để khoanh vùng nguồn cấp phát.

## Tiền đề
- S32 — Rò rỉ tài nguyên và dấu hiệu nhận biết: Xác định được các dấu hiệu rò rỉ của descriptor, heap và luồng theo thời gian chạy.

## Trực giác
Hãy hình dung một tòa nhà có hai kiểu giám sát. Valgrind giống một camera quan sát được mọi hành lang nhưng phải tua lại toàn bộ băng để phát hiện sự cố - nhìn thấy tất cả, kể cả hành vi trong khu vực bạn không kiểm soát, nhưng rất chậm. Sanitizer giống cảm biến gắn vào từng khung cửa ngay khi xây dựng: mỗi lần ai đó mở cửa sai cách, cảm biến hét ngay tại chỗ, nhanh và rẻ, nhưng chỉ hoạt động với những cửa đã được lắp cảm biến - tức là mã đã được biên dịch lại đúng cách. Còn lsof và /proc là danh sách khách đang có mặt: không bắt được hành vi sai, nhưng cho biết ai đang chiếm phòng và còn bao nhiêu phòng trống.

## Cơ chế chi tiết
Bốn nhóm công cụ đo bốn thứ khác nhau. Valgrind chạy chương trình trên CPU tổng hợp không cần biên dịch lại, theo dõi từng bit dữ liệu (V/A bits) để bắt đọc ghi bất hợp lệ, giá trị chưa khởi tạo, free sai và leak; AddressSanitizer là detector lỗi bộ nhớ dùng compiler instrumentation cộng runtime library, bắt tràn heap, stack, global, use-after-free, double-free và leak thử nghiệm; lsof liệt kê file đang mở của tiến trình; /proc/<pid>/fd, fdinfo và limits phơi bày bảng fd, metadata từng fd và giới hạn tài nguyên. [C-S33-001]

Điều đáng chú ý ở Valgrind là nó không cần biên dịch lại: chương trình chạy trên CPU tổng hợp, và công cụ dịch từng khối lệnh sang dạng đã chèn phép kiểm tra. Cách này cho phép nó theo dõi cả thư viện hệ thống - nơi không thể biên dịch lại - đổi lại chi phí mô phỏng từng lệnh chính là lý do Memcheck chậm 10 đến 50 lần. [C-S33-001] [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

ASan hoạt động bằng shadow memory: nó ánh xạ 8 byte bộ nhớ ứng dụng thành 1 byte shadow theo công thức (Mem >> 3) + offset. Nhờ ánh xạ 8:1, chi phí bộ nhớ thêm là một phần tám vùng ứng dụng thay vì sao chép toàn bộ - đây là lý do ASan đủ nhẹ để chạy trong kiểm thử thường xuyên. [C-S33-002]

Giá trị shadow mã hóa trạng thái truy cập: shadow 0 nghĩa cả 8 byte truy cập được; giá trị k trong khoảng 1 đến 7 nghĩa k byte đầu hợp lệ và phần còn lại bị poison; giá trị âm nghĩa cả word bị poison. Mỗi truy cập bộ nhớ được compiler chèn đoạn kiểm tra shadow trước khi thực hiện, nên lỗi được phát hiện ngay tại lệnh truy cập thay vì suy đoán từ hậu quả. [C-S33-002]

Cơ chế cấp phát cũng bị thay: malloc và free được thay bằng phiên bản của ASan để poison redzone quanh vùng cấp phát và đưa vùng đã free vào quarantine. Redzone bắt tràn biên ngay lập tức; quarantine giữ vùng đã free khỏi việc tái cấp phát một thời gian, nhờ đó use-after-free vẫn trỏ tới vùng poison thay vì tình cờ trỏ tới vùng hợp lệ mới. [C-S33-002]

Chi phí tăng theo mức chi tiết công cụ theo dõi: Memcheck chậm 10 đến 50 lần vì mô phỏng từng lệnh (ngay cả tool tối thiểu Nulgrind cũng khoảng 4 lần); ThreadSanitizer chậm 5 đến 15 lần và tốn 5 đến 10 lần bộ nhớ; MemorySanitizer chậm khoảng 3 lần, thêm 1.5 đến 2 lần nếu bật origin tracking; AddressSanitizer chậm khoảng 2 lần. [C-S33-004]

Vì mỗi công cụ bắt một lớp lỗi khác nhau, phải chọn theo lỗi cần tìm thay vì chỉ dùng một công cụ: ASan cho lỗi bộ nhớ và leak, TSan cho race, MSan cho giá trị chưa khởi tạo, Valgrind khi cần nhìn sâu vào từng lệnh hoặc không thể biên dịch lại. Bảng chi phí ở trên là công cụ ra quyết định: với cùng một ngân sách thời gian chạy test, công cụ đắt hơn phải được dùng cho phạm vi hẹp hơn. [C-S33-004]

Ba sanitizer chia nhau ba lớp lỗi: ASan cho truy cập bộ nhớ sai (tràn, use-after-free, double-free), TSan cho race giữa luồng, MSan cho giá trị chưa khởi tạo. Chi phí khác nhau đáng kể - ASan khoảng 2 lần, MSan khoảng 3 lần (thêm 1.5 đến 2 lần nếu bật origin tracking), TSan 5 đến 15 lần và tốn 5 đến 10 lần bộ nhớ - nên thứ tự ưu tiên khi chạy test suite thường là ASan trước, TSan cho các test đa luồng, MSan cho các đường dữ liệu nhạy cảm. [C-S33-004]

Một điểm dễ bỏ sót: Memcheck kiểm tra truy cập bộ nhớ và leak chứ không phát hiện data race giữa các luồng. ThreadSanitizer chuyên bắt data race, deadlock và thread leak nhưng yêu cầu gần như toàn bộ code được biên dịch với -fsanitize=thread; nếu thiếu, nó có thể bỏ sót race hoặc báo sai. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

So sánh trực tiếp Valgrind và ASan: Valgrind không cần biên dịch lại, mô phỏng toàn bộ lệnh và cả thư viện hệ thống (chậm 10 đến 50 lần) nên có thể báo lỗi trong code ngoài tầm kiểm soát; ASan chèn lúc biên dịch nên nhanh hơn (chậm khoảng 2 lần) nhưng đòi hỏi recompile và không hỗ trợ static linking, đồng thời có thể bỏ sót truy cập không căn lề chỉ tràn một phần do ánh xạ shadow 8:1. [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)

Về lịch sử, hướng đi chung là chuyển từ dynamic binary instrumentation sang compiler instrumentation cộng runtime library. Valgrind không cần biên dịch lại nhưng chậm; các sanitizer (ASan, TSan, MSan, LSan) nhanh hơn nhờ chèn mã lúc biên dịch, và dần được tích hợp với nhau - ASan tích hợp LSan và bật mặc định trên Linux. [C-S33-006] (chưa xác minh: chi tiết lịch sử công cụ, chưa được đối chiếu chéo.)

Trong production, khoảng trống vẫn bỏ ngỏ: các sanitizer đều tuyên bố runtime không dành cho executable production, overhead lớn, và MemorySanitizer còn đòi instrument mọi thứ kể cả libc. Thực tế production phải dựa vào công cụ nhẹ như lsof và /proc, chấp nhận khoảng cách giữa lỗi tiềm ẩn và lỗi quan sát được. [C-S33-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Chạy `valgrind --leak-check=full ./prog`: khi chương trình kết thúc, Memcheck in LEAK SUMMARY phân loại definitely, indirectly, possibly lost và still reachable, kèm loss record có stack trace nơi cấp phát. Stack trace là phần giá trị nhất - nó chỉ thẳng dòng malloc gây rò rỉ, còn con số chỉ cho biết quy mô. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

Với LeakSanitizer: chương trình malloc(7) rồi gán mất con trỏ, biên dịch bằng clang với -fsanitize=address và chạy với ASAN_OPTIONS=detect_leaks=1 sẽ in ra Direct leak of 7 byte(s). Con số 7 khớp chính xác kích thước cấp phát - LSan theo dõi từng khối nên báo đúng số byte bị mất, khác với việc chỉ suy đoán từ RSS. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

Một ví dụ đọc shadow: giả sử vùng cấp phát 10 byte, nên word đầu tiên (8 byte) có shadow 0 - cả 8 byte hợp lệ - còn word thứ hai chỉ có 2 byte hợp lệ nên shadow bằng 2. Nếu chương trình ghi vào byte thứ ba của word thứ hai, đoạn kiểm tra đọc shadow 2, thấy chỉ số byte truy cập lớn hơn hoặc bằng 2, và báo lỗi ngay. Nếu vùng đã free, toàn bộ shadow của nó chuyển sang giá trị âm và mọi truy cập đều bị bắt - trừ khi vùng đã ra khỏi quarantine và được cấp lại. [C-S33-002]

Với tài nguyên hệ thống, quy trình nhẹ hơn nhiều: lsof -p <pid> liệt kê file đang mở kèm tên và descriptor; /proc/<pid>/fd cho danh sách số hiệu; /proc/<pid>/fdinfo/<n> cho metadata từng fd; /proc/<pid>/limits cho giới hạn. Kết hợp ba nguồn này đủ để nói fd thứ n là socket tới peer nào, thuộc loại gì, và còn bao nhiêu dư địa trước giới hạn - toàn bộ không cần dừng tiến trình. [C-S33-001]

## Sai lầm thường gặp
- Chỉ chạy Memcheck rồi kết luận là sạch: Memcheck không phát hiện data race. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Chạy TSan trên binary mà chỉ một phần code được instrument: kết quả có thể bỏ sót race hoặc báo sai. [C-S33-005] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Triển khai binary có sanitizer lên production: runtime của ASan, LSan, TSan và MSan không dành cho executable production. [C-S33-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Kỳ vọng ASan bắt mọi tràn: truy cập không căn lề chỉ tràn một phần có thể lọt qua ánh xạ shadow 8:1. [C-S33-007] (chưa xác minh: so sánh công cụ, chưa được đối chiếu chéo.)
- Đo hiệu năng với sanitizer đang bật rồi dùng làm số liệu production: chi phí 2 đến 50 lần là của công cụ, không phải của chương trình. [C-S33-004]
- Đọc leak summary mà bỏ qua stack trace: phân loại lost chỉ là mức tin cậy, còn stack trace mới chỉ ra nơi cần sửa. [C-S33-003] (chưa xác minh: ví dụ công cụ, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: công thức ánh xạ shadow của ASan là gì, và shadow bằng 0 có nghĩa gì?
2. Nhớ lại: Memcheck chậm khoảng bao nhiêu lần, và vì sao Nulgrind vẫn khoảng 4 lần?
3. Vận dụng: một test báo use-after-free nhưng chỉ đôi khi - quarantine của ASan giúp gì?
4. Vận dụng: bạn cần tìm data race trong một dịch vụ đa luồng - chọn công cụ nào và điều kiện biên dịch là gì?
5. Vận dụng: vì sao Valgrind có thể báo lỗi trong thư viện hệ thống còn ASan thì không?
6. Vận dụng: một khối 12 byte được cấp phát - shadow của hai word 8 byte tương ứng bằng bao nhiêu?

## Đọc thêm
- Valgrind core manual: https://valgrind.org/docs/manual/manual-core.html
- AddressSanitizer: https://clang.llvm.org/docs/AddressSanitizer.html
- LeakSanitizer: https://clang.llvm.org/docs/LeakSanitizer.html
- lsof(8): https://man7.org/linux/man-pages/man8/lsof.8.html


# S34 — Tắt máy chương trình an toàn và hủy tác vụ

## Mục tiêu học
- Thiết kế được quy trình shutdown ba bước: ngừng nhận việc mới, drain việc đang chạy, giải phóng tài nguyên.
- Viết được signal handler chỉ gọi hàm async-signal-safe và cơ chế đánh thức vòng lặp chính.
- Phân biệt được SIGTERM, SIGINT và SIGKILL, và chọn giới hạn drain phù hợp với service manager.

## Tiền đề
- S31 — Quy ước sở hữu và thứ tự giải phóng: Áp dụng được quy ước sở hữu và thứ tự giải phóng tài nguyên để tránh treo hoặc use-after-free.
- S29 — Chọn mô hình I/O theo tải: event loop và thread pool: Đánh giá được khi nào dùng event loop và khi nào dùng thread pool theo tính chất công việc.

## Trực giác
Hãy hình dung việc đóng một cửa hàng ăn uống: bước một là ngừng mời khách mới vào, bước hai là phục vụ cho xong những khách đang ngồi, bước ba là dọn bếp và khóa cửa. Nếu ai đó cắt điện ngay giữa bữa, nồi trên bếp cháy, khách dở món, và sổ sách không kịp ghi - đó chính là SIGKILL. Nếu người quản lý đứng trước cửa nhắc nhẹ bằng SIGTERM, cửa hàng có thể chọn cách đóng an toàn: nhân viên hoàn tất đơn đang làm, ghi sổ, rồi mới ra về. Câu hỏi thiết kế là ai giữ chìa khóa, ai được ngừng nhận việc, và ai quyết định bao lâu thì cắt điện.

## Cơ chế chi tiết
Shutdown an toàn là quy trình chủ động ba bước: ngừng nhận việc mới, chờ việc đang chạy hoàn tất (drain), rồi giải phóng tài nguyên trước khi tiến trình thoát. Go mô tả Server.Shutdown đóng listener, đóng kết nối idle rồi chờ các kết nối đang hoạt động trở về idle; Tokio tách ba phần: quyết định khi nào tắt, báo mọi thành phần cùng tắt, và chờ chúng tắt xong. [C-S34-001]

Điểm chung của hai mô hình là thứ tự: đóng cổng vào trước, rồi mới chờ phần đang chạy. Nếu đảo thứ tự - chờ trước khi ngừng nhận - thì tải mới vẫn tiếp tục đổ vào trong lúc drain, và quá trình không bao giờ kết thúc khi tải duy trì đủ cao. Đây là lý do bước ngừng nhận việc phải là bước đầu tiên và phải hoàn tất trước khi bắt đầu đếm thời gian drain. [C-S34-001]

Ở tầng hệ điều hành, tiến trình cài handler cho SIGTERM bằng sigaction. Vì handler chỉ được gọi hàm async-signal-safe, nó thường chỉ đặt cờ hoặc ghi vào fd đánh thức (self-pipe hoặc signalfd) rồi để vòng lặp chính thực hiện drain - làm việc nặng trong handler là vi phạm ràng buộc này. [C-S34-002]

Cơ chế self-pipe đáng để đi sâu: handler ghi một byte vào một pipe, còn vòng lặp chính đang chờ trong select hoặc poll trên đầu đọc của pipe đó. Khi byte xuất hiện, vòng lặp thức dậy, đọc cờ, và chạy quy trình shutdown trong ngữ cảnh bình thường - nơi malloc, mutex và logging đều an toàn. signalfd làm điều tương tự nhưng để kernel giữ signal thay vì dùng handler. [C-S34-002]

Các runtime bọc cơ chế này: Node phát signal event, Python chạy handler ở main thread giữa các bytecode, Go chuyển signal vào channel. Nhờ vậy lập trình viên làm việc với callback hoặc channel thay vì tự quản lý handler, nhưng ràng buộc async-signal-safe vẫn hiện diện ngầm - mọi thứ chạy trong handler vẫn phải tuân thủ nó. [C-S34-002]

Sau khi signal được chuyển thành sự kiện, worker được báo hủy (ví dụ CancellationToken) và chờ hoàn tất (TaskTracker, Shutdown context). Hai cơ chế này tách biệt có chủ đích: token chỉ nói đã đến lúc dừng, còn tracker trả lời khi nào mọi worker thực sự dừng - thiếu cái sau, tiến trình có thể thoát trong khi worker còn đang ghi. [C-S34-002]

Ba tín hiệu có ngữ nghĩa khác nhau. SIGTERM và SIGINT mặc định đều kết thúc tiến trình nhưng bắt được bằng handler: SIGTERM là tín hiệu chấm dứt chuẩn do kill hoặc systemd gửi, SIGINT đến từ bàn phím (Ctrl+C) và Python mặc định biến nó thành KeyboardInterrupt. SIGKILL thì không thể bắt, chặn hay ignore - kernel kết thúc tiến trình ngay. [C-S34-007] (chưa xác minh: so sánh tín hiệu, chưa được đối chiếu chéo.)

Hệ quả của SIGKILL rất cụ thể: không handler, không flush buffer, không đóng fd. Ngay cả close() bình thường cũng không bảo đảm dữ liệu đã xuống đĩa - phải fsync nếu cần độ bền. Với luồng, main thread return sẽ kết thúc cả tiến trình và bỏ rơi các luồng khác; luồng joinable đã kết thúc chỉ được giải phóng tài nguyên khi join hoặc detach. [C-S34-005]

Chi tiết về fsync đáng nhấn mạnh: close() chỉ trả fd về kernel và ghi qua page cache, còn fsync mới ép dữ liệu xuống thiết bị. Một shutdown gọi close mà không fsync có thể mất dữ liệu đã ghi nếu máy mất điện ngay sau đó - shutdown an toàn phải bao gồm cả bước bền hóa dữ liệu, không chỉ bước đóng tài nguyên. [C-S34-005]

Với luồng, quy tắc là không để main thread return trước khi các luồng khác xong: return từ main kết thúc cả tiến trình, bỏ rơi luồng, và tài nguyên của luồng joinable đã kết thúc vẫn bị giữ tới khi join hoặc detach. Trình tự đúng là main thread chờ join (hoặc detach có chủ đích) rồi mới thoát. [C-S34-005]

Đánh đổi của drain: drain lâu giúp request đang chạy hoàn tất nhưng kéo dài thời gian tắt. Service manager vẫn có giới hạn - systemd gửi SIGKILL sau khi hết TimeoutStopSec - nên drain quá lâu cuối cùng vẫn bị cắt. Go để Shutdown chờ đến khi context hết hạn và trả lỗi, buộc caller chọn giữa chờ thêm hay đóng cưỡng bức; đánh đổi cốt lõi là downtime khi deploy so với mất request giữa chừng. [C-S34-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)

Về lịch sử, mô hình shutdown tiến hóa từ daemon UNIX tự bắt SIGTERM rồi dọn dẹp, sang service manager quản lý có cấu hình: systemd với KillMode (control-group, mixed, process, none), KillSignal mặc định SIGTERM, TimeoutStopSec rồi SIGKILL, cùng WatchdogSignal. Ở tầng ứng dụng, thư viện chuẩn bổ sung API shutdown có kiểm soát (Go Server.Shutdown) và runtime async có mô hình cancellation token cộng task tracker (Tokio). [C-S34-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Trong async runtime, shutdown vẫn khó vì tác vụ có thể bị hủy tại điểm await bất kỳ và future bị drop giữa chừng, nên dọn dẹp phải được thiết kế đúng. Tokio khuyến nghị dùng CancellationToken để task tự chạy quy trình shutdown thay vì bị hủy ngay, và TaskTracker để chờ tất cả; Go Shutdown có thể chờ vô hạn nếu context không có deadline, nên trách nhiệm đặt giới hạn thuộc về caller. [C-S34-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

Việc service manager quản lý shutdown thay đổi thiết kế ứng dụng: ứng dụng không còn tự quyết định mọi thứ mà chỉ cần phản ứng đúng với SIGTERM và hoàn tất trong cửa sổ thời gian manager cho phép. KillMode và KillSignal xác định ai nhận tín hiệu gì, TimeoutStopSec xác định cửa sổ, còn WatchdogSignal là kênh manager dùng để giám sát tiến trình. Ứng dụng không kiểm soát các giá trị này nhưng phải thiết kế drain cho phù hợp với chúng. [C-S34-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

## Ví dụ
Ví dụ Go: bắt SIGTERM bằng signal.NotifyContext, gọi srv.Shutdown(ctx) với deadline. Shutdown đóng listener, đóng idle connections và chờ active connections trở về idle; nếu ctx hết hạn thì trả lỗi để caller có thể srv.Close() cưỡng bức. Cấu trúc này đặt toàn bộ quyết định thời gian vào một chỗ: deadline của context. [C-S34-003] (chưa xác minh: ví dụ minh họa, chưa được đối chiếu chéo.)

Ví dụ Python trong tài liệu signal: cài handler SIGINT ghi một byte vào socketpair để vòng select của server thoát khỏi serve_forever rồi mới in Shutdown. Đây chính là mẫu self-pipe - handler chỉ làm một việc tối thiểu, còn logic dọn dẹp chạy ở luồng chính. [C-S34-003] (chưa xác minh: ví dụ minh họa, chưa được đối chiếu chéo.)

Trace đầy đủ của một lần deploy:
1. systemd gửi SIGTERM theo KillSignal mặc định.
2. Handler đặt cờ hoặc ghi self-pipe; vòng lặp chính thức dậy.
3. Đóng listener - kết nối mới bị từ chối, kết nối idle bị đóng.
4. Báo CancellationToken cho worker.
5. Chờ TaskTracker hoặc Shutdown context tới khi worker xong.
6. Flush và fsync dữ liệu, đóng fd theo thứ tự ngược, join luồng.
7. Tiến trình thoát; nếu quá TimeoutStopSec thì systemd gửi SIGKILL và bước 6 bị cắt.
[C-S34-001] [C-S34-002] [C-S34-004] (chưa xác minh: trace tổng hợp, chưa được đối chiếu chéo.)

Điều đáng chú ý trong trace là bước 6 - bước duy nhất không thể hoàn tác. Nếu deadline hết trước bước này, các bước trước vẫn có giá trị (không nhận thêm việc, worker đã dừng), nhưng dữ liệu và tài nguyên có thể bị bỏ dở. Vì vậy khi thiết kế cửa sổ drain cần chừa thời gian cho flush, fsync và close sau khi worker dừng, chứ không chỉ chừa cho worker. [C-S34-001] [C-S34-005]

## Sai lầm thường gặp
- Dùng SIGKILL hoặc kill -9 để dừng nhanh: không flush, không fsync, không đóng fd, không dọn tài nguyên. [C-S34-005]
- Làm việc nặng trong signal handler: handler chỉ được gọi hàm async-signal-safe. [C-S34-002]
- Không đặt deadline cho Shutdown: Go Shutdown có thể chờ vô hạn nếu context không có deadline. [C-S34-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Để main thread return khi còn luồng chạy: cả tiến trình kết thúc và các luồng bị bỏ rơi. [C-S34-005]
- Drain dài hơn TimeoutStopSec của service manager: phần cuối vẫn bị SIGKILL cắt. [C-S34-004] (chưa xác minh: đánh đổi tổng hợp, chưa được đối chiếu chéo.)
- Đóng fd mà không fsync rồi coi dữ liệu đã an toàn: close không bảo đảm dữ liệu xuống đĩa. [C-S34-005]
- Chờ worker trước khi đóng listener: tải mới vẫn đổ vào và drain không bao giờ kết thúc khi tải duy trì đủ cao. [C-S34-001]
- Quên join hoặc detach luồng đã kết thúc: tài nguyên của luồng joinable chỉ được giải phóng khi một trong hai xảy ra. [C-S34-005]

## Tự kiểm tra
1. Nhớ lại: ba bước của shutdown an toàn là gì, theo đúng thứ tự?
2. Nhớ lại: vì sao signal handler không được malloc hay khóa mutex?
3. Vận dụng: một server Go bị SIGTERM nhưng Shutdown treo mãi - nguyên nhân khả dĩ và cách sửa?
4. Vận dụng: vì sao self-pipe hoạt động trong khi gọi thẳng logic shutdown từ handler thì không?
5. Vận dụng: dữ liệu đã ghi vào file log trước khi bị SIGKILL - cái gì có thể mất và cần thêm bước gì để tránh?
6. Nhớ lại: KillMode, KillSignal và TimeoutStopSec của systemd ảnh hưởng thế nào tới cửa sổ drain của ứng dụng?

## Đọc thêm
- sigaction(2): https://man7.org/linux/man-pages/man2/sigaction.2.html
- signal(7): https://man7.org/linux/man-pages/man7/signal.7.html
- Tokio graceful shutdown: https://tokio.rs/tokio/topics/shutdown
- systemd.kill: https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html


# S35 — Giới hạn tài nguyên, cgroup và backpressure

## Mục tiêu học
- Phân biệt được ulimit theo tiến trình và cgroup theo cây thứ bậc về phạm vi áp dụng.
- Cấu hình được memory.high, memory.max và pids.max để giữ hệ thống trong giới hạn.
- Thiết kế được backpressure phù hợp với giới hạn tài nguyên của tầng dưới.

## Tiền đề
- S30 — Tài nguyên hệ thống và chủ sở hữu: Phân tích được tài nguyên theo chủ sở hữu và vòng đời: file descriptor, socket, heap, khóa và luồng.
- S17 — Không gian địa chỉ: stack, heap và vùng ánh xạ: Mô tả được bố cục không gian địa chỉ và vùng nhớ tương ứng với dữ liệu nào.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung một tòa nhà văn phòng có ba tầng quy định. Tầng cá nhân: mỗi nhân viên có hạn mức giấy tờ riêng - đó là ulimit, áp lên từng tiến trình và được kế thừa khi nhân viên mới được thuê. Tầng phòng ban: mỗi phòng có hạn mức chung mà mọi người trong phòng cùng chia - đó là cgroup, áp lên cả nhóm và không thể vượt qua hạn mức của phòng cha. Tầng giao tiếp: khi phòng ban đã đầy, người gửi hồ sơ phải chậm lại thay vì chất thêm - đó là backpressure. Ba tầng độc lập nhưng cộng hưởng: hạn mức cá nhân không cứu được phòng ban khỏi quá tải, còn backpressure không có hạn mức thì chỉ là lời khuyên.

## Cơ chế chi tiết
ulimit là giới hạn tài nguyên per-process (soft và hard) do kernel thực thi, kế thừa qua fork và giữ qua exec: RLIMIT_NOFILE, RLIMIT_NPROC, RLIMIT_AS và các giới hạn khác. cgroup là nhóm tiến trình trong cây thứ bậc mà các controller giới hạn hoặc phân phối tài nguyên (memory, pids, cpu, io); giới hạn ở cgroup cha không thể bị con vượt. Backpressure là cơ chế phía nhận làm chậm nguồn khi không theo kịp - buffer đầy thì writable.write() trả false và consumer ngừng đọc để producer ngừng gửi. [C-S35-001]

Tính kế thừa làm ulimit vừa mạnh vừa hạn chế: mọi tiến trình con sinh ra từ một shell đều mang cùng giới hạn, nên một lần chỉnh trong shell ảnh hưởng cả cây tiến trình phía dưới - nhưng cũng không thể đặt hạn mức khác nhau cho từng nhánh con. Muốn giới hạn theo nhóm, phải chuyển sang cgroup. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Với cgroup, vị trí trong cây là một phần ngữ nghĩa: giới hạn áp xuống toàn sub-hierarchy và nhiều controller có thể cùng hoạt động trên một nhóm. Mỗi tiến trình thuộc đúng một cgroup, nên việc di chuyển tiến trình giữa các nhóm là cách thay đổi hạn mức của nó mà không cần restart. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Memory controller có hai ngưỡng với hai hành vi rất khác nhau. Khi vượt memory.max, kernel cố reclaim bộ nhớ trong cgroup; nếu reclaim thất bại, OOM killer chọn task nặng nhất theo oom_score - điểm dựa trên lượng bộ nhớ dùng và điều chỉnh bởi oom_score_adj - rồi kill. Đây là chốt cứng: vượt là chết, không thương lượng. [C-S35-002]

memory.high thì mềm hơn: vượt ngưỡng, tiến trình bị làm chậm mạnh và bộ nhớ bị thu mạnh, nhưng không bị kill. systemd khuyến nghị dùng MemoryHigh làm cơ chế chính và MemoryMax làm chốt cuối - nghĩa là throttling là hành vi mặc định mong muốn, còn OOM chỉ để chặn trường hợp xấu nhất. [C-S35-002]

pids controller minh họa giá trị của giới hạn theo nhóm: nó giới hạn số process/task được tạo trong một cgroup và các cgroup con, và systemd đặt TasksMax=N chính là điều khiển pids.max. Nhờ đó một tiến trình bị lỗi không thể sinh task vô hạn làm cạn bảng PID của cả máy - khi chạm giới hạn, việc tạo task trong cây đó thất bại thay vì phình toàn hệ thống. [C-S35-003] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Giới hạn fd cho một ví dụ khác: RLIMIT_NOFILE thấp làm open, pipe, dup, accept trả EMFILE khi chạm soft limit, và accept phân biệt EMFILE (giới hạn per-process) với ENFILE (giới hạn toàn hệ thống). Khi server không accept được kết nối mới hoặc không mở được file log, lỗi lan sang các chức năng khác; kiểm tra bằng /proc/<pid>/limits và nâng LimitNOFILE của unit. [C-S35-005] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Đánh đổi cốt lõi: giới hạn chặt bảo vệ hệ thống khỏi một workload chiếm hết tài nguyên nhưng giảm thông lượng. memory.high throttling là cơ chế chính được khuyến nghị còn memory.max (OOM) là chốt cuối; giới hạn I/O kiểu IOReadBandwidthMax không work-conserving - không được dùng vượt kể cả khi thiết bị rảnh; và memory limit của Go runtime cố ý là soft để tránh thrashing thay vì OOM cứng. [C-S35-004]

So sánh trực tiếp hai cơ chế: ulimit/RLIMIT là thuộc tính per-process chia sẻ cho mọi thread, kế thừa qua fork, giữ qua execve và đổi được bằng prlimit; cgroup là membership trong cây với giới hạn áp xuống sub-hierarchy cho nhiều controller cùng lúc. ulimit không khống chế được tổng tài nguyên của nhiều tiến trình cùng UID (trừ RLIMIT_NPROC), còn cgroup giới hạn tổng của cả nhóm. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

Lịch sử giải thích vì sao có hai thế hệ: cgroups v1 (từ Linux 2.6.24) cho phép mỗi controller mount trên hierarchy riêng nên sinh nhiều không nhất quán và quản lý phức tạp; cgroups v2 khởi động từ Linux 3.10 dưới dạng thử nghiệm (mount option __DEVEL__sane_behavior) và chính thức từ Linux 4.5 với một hierarchy thống nhất, quy tắc no internal processes và cgroup.subtree_control. v1 vẫn tồn tại vì tương thích, và v2 mới có một tập con controller. [C-S35-006] (chưa xác minh: chi tiết lịch sử, chưa được đối chiếu chéo.)

Backpressure ở tầng ứng dụng khép vòng: khi consumer chậm, buffer của stream đầy dần tới highWaterMark, write trả false, và producer biết phải dừng gửi thay vì để bộ nhớ phình tới memory.max. Cơ chế này chỉ hoạt động nếu producer thực sự tôn trọng tín hiệu - nếu vẫn ghi bất chấp, giới hạn cgroup sẽ là người xử lý cuối cùng, với hậu quả là throttling hoặc OOM. [C-S35-001]

Trong hệ phân tán, backpressure còn khó vì tín hiệu chậm lại chỉ có hiệu lực nếu mọi tầng tôn trọng nó: highWaterMark của Node streams là ngưỡng chứ không phải giới hạn cứng, còn cgroup chỉ giới hạn tài nguyên cục bộ trên một máy và không truyền áp lực qua mạng. Thêm nữa OOM killer chọn theo oom_score nên nếu không điều chỉnh oom_score_adj, workload quan trọng có thể là nạn nhân. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)

## Ví dụ
Một trace minh họa cho memory controller (giá trị là ký hiệu, không phải số đo thực):
1. Cgroup có memory.high = H và memory.max = M với H < M.
2. Workload vượt H: kernel bắt đầu reclaim và throttle; ứng dụng chậm lại nhưng vẫn sống.
3. Nếu ứng dụng tiếp tục xin bộ nhớ và reclaim không đủ, nó tiến tới M.
4. Vượt M: OOM killer chọn task theo oom_score và kill.
5. Nếu task quan trọng có oom_score_adj âm, nó có cơ hội thoát - nhưng không được đảm bảo.
[C-S35-002] [C-S35-008] (chưa xác minh: trace tổng hợp, chưa được đối chiếu chéo.)

Ví dụ pids.max chặn fork bomb:
1. Unit có TasksMax=N, tức pids.max = N.
2. Một tiến trình lỗi cố sinh task liên tục.
3. Khi cây đạt N, việc tạo task trong cây thất bại.
4. Phần còn lại của máy vẫn tạo được process mới - thiệt hại bị khoanh trong unit.
[C-S35-003] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)

Trace backpressure trong Node streams:
1. Producer ghi liên tục vào writable.
2. Buffer nội bộ tăng tới highWaterMark; write bắt đầu trả false.
3. Producer dừng ghi và chờ sự kiện drain.
4. Consumer đọc bớt, buffer giảm, drain phát ra.
5. Producer ghi tiếp - vòng lặp tự điều chỉnh theo tốc độ consumer.
Nếu bước 3 bị bỏ qua, buffer tiếp tục phình tới khi chạm giới hạn bộ nhớ của cgroup. [C-S35-001]

## Sai lầm thường gặp
- Chỉ đặt ulimit cho shell rồi tưởng cả hệ thống đã được bảo vệ: ulimit là per-process và không khống chế tổng của nhiều tiến trình cùng UID (trừ RLIMIT_NPROC). [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)
- Đặt memory.max mà bỏ memory.high: workload bị OOM thay vì được throttle như khuyến nghị. [C-S35-002]
- Coi highWaterMark là giới hạn cứng: nó là ngưỡng, producer vẫn có thể ghi vượt nếu không tôn trọng tín hiệu. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Nâng LimitNOFILE mà không kiểm tra /proc/<pid>/limits: soft limit và hard limit có thể khác nhau, và unit có thể ghi đè giá trị bạn vừa đặt. [C-S35-005] (chưa xác minh: tổng hợp từ tài liệu, chưa được đối chiếu chéo.)
- Không điều chỉnh oom_score_adj cho workload quan trọng: OOM killer có thể chọn nhầm nạn nhân. [C-S35-008] (chưa xác minh: nhận định về vấn đề mở, chưa được đối chiếu chéo.)
- Để producer bỏ qua write trả false: backpressure mất tác dụng và tầng cgroup phải xử lý hậu quả. [C-S35-001]
- Dùng RLIMIT_NPROC để bảo vệ container: nó là giới hạn per-process nên không khống chế tổng theo cây như cgroup. [C-S35-007] (chưa xác minh: so sánh tổng hợp, chưa được đối chiếu chéo.)

## Tự kiểm tra
1. Nhớ lại: hai ngưỡng bộ nhớ của cgroup v2 khác nhau thế nào về hành vi khi bị vượt?
2. Nhớ lại: accept phân biệt EMFILE và ENFILE ra sao?
3. Vận dụng: một service trong Kubernetes bị OOMKilled dù RSS trông thấp - bạn kiểm tra gì trong cgroup?
4. Vận dụng: thiết kế backpressure cho pipeline đọc log và ghi xuống đĩa - tín hiệu nào truyền ngược từ đâu?
5. Vận dụng: vì sao pids.max bảo vệ tốt hơn RLIMIT_NPROC cho một container nhiều dịch vụ?
6. Nhớ lại: vì sao memory.high được khuyến nghị làm cơ chế chính thay vì memory.max?
7. Vận dụng: TasksMax trong systemd điều khiển controller nào, và nó chặn sự cố gì?

## Đọc thêm
- getrlimit(2): https://man7.org/linux/man-pages/man2/getrlimit.2.html
- ulimit(1p): https://man7.org/linux/man-pages/man1/ulimit.1p.html
- accept(2): https://man7.org/linux/man-pages/man2/accept.2.html
- cgroups(7): https://man7.org/linux/man-pages/man7/cgroups.7.html
- Control Group v2: https://docs.kernel.org/admin-guide/cgroup-v2.html
- systemd.resource-control: https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html


# S36 — Định luật Little, hàng đợi và đuôi độ trễ

## Mục tiêu học
- Tính được số mục đồng thời trong hệ từ λ và W bằng định luật Little, rồi suy ra kích thước pool cần thiết.
- Giải thích được vì sao độ trễ tăng phi tuyến khi utilization tiến gần 1 trong mô hình hàng đợi M/M/1.
- Phân biệt được độ trễ trung bình với đuôi p95/p99 để chọn chỉ số đánh giá đúng cho SLO.

## Tiền đề
- S07 — Khái niệm lập lịch CPU: workload và độ đo: Tính được thời gian chờ, thời gian đáp ứng và thông lượng trên một workload mẫu.

## Trực giác
Hãy hình dung một quán cà phê chỉ có một quầy pha chế. Lúc vắng, khách đến là được phục vụ ngay, gần như không có hàng. Khi quán gần kín công suất, mỗi khách mới đến đúng lúc barista đang bận phải xếp hàng, và hàng dài ra nhanh hơn trực giác: công suất từ chỗ còn dư một nửa sang chỗ chỉ còn dư một phần mười không làm hàng dài gấp đôi mà gấp nhiều lần. Đó là điểm gãy của hàng đợi. Định luật Little cho một cách đếm rất gọn: nếu biết mỗi phút có bao nhiêu khách vào và mỗi khách ở lại bao lâu, ta suy ra trung bình lúc nào cũng có bao nhiêu người trong quán. Phần cơ chế sẽ trả lời hai câu hỏi: cách đếm đó đúng trong điều kiện nào, và vì sao hàng đợi lại nổ gần công suất tối đa.

## Cơ chế chi tiết

### Định luật Little: đếm mục trong hệ mà không cần giả định phân phối

Định luật Little phát biểu L = λW: số mục trung bình trong hệ bằng tốc độ đến trung bình nhân với thời gian trung bình mỗi mục ở trong hệ. Điều kiện áp dụng nhẹ hơn nhiều người tưởng: hệ chỉ cần ổn định và các đại lượng có trung bình dài hạn; không cần giả định đến Poisson hay thời gian phục vụ phân phối mũ [C-S36-001] (chưa xác minh: các nguồn hiện có cho claim này chỉ là T3).

Vì sao điều kiện lại nhẹ như vậy? Hãy đếm theo một cửa sổ thời gian dài: số mục đi vào hệ xấp xỉ λ nhân độ dài cửa sổ; mỗi mục ở trong hệ trung bình W giây, nên tổng thời gian mục ở trong hệ là λT·W; chia tổng thời gian đó cho T được số mục trung bình L. Phép đếm không dùng gì ngoài các trung bình, nên nó không quan tâm mục đến rải đều hay thành từng đợt. Cùng một đẳng thức áp cho phần đang chờ: nếu Wq là thời gian chờ trung bình trước khi được phục vụ thì Lq = λWq là số mục trung bình trong hàng. Đây là lý do định luật Little hữu ích như một ràng buộc kiểm tra chéo: đo hai trong ba đại lượng là suy ra được đại lượng còn lại, và ba số đo độc lập mà không khớp nhau thì ít nhất một phép đo có vấn đề về ranh giới đo.

### M/M/1 và điểm gãy

Mô hình M/M/1 mô tả hàng đợi một server với đến Poisson và thời gian phục vụ phân phối mũ. Với tốc độ đến λ, tốc độ phục vụ μ và thời gian phục vụ trung bình S = 1/μ, thời gian đáp ứng trung bình là W = 1/(μ−λ) = S/(1−ρ), trong đó ρ = λ/μ là utilization. Khi ρ tiến tới 1, mẫu số 1−ρ tiến tới 0 nên độ trễ tăng phi tuyến; khi ρ ≥ 1, hàng đợi không ổn định và các công thức trạng thái dừng không còn hiệu lực [C-S36-002] (chưa xác minh: nguồn hiện có chỉ là T3).

Công thức cho một bảng rất đáng nhớ, suy ra trực tiếp chứ không phải số đo:

| ρ | W |
|---|---|
| 0,5 | 2S |
| 0,8 | 5S |
| 0,9 | 10S |
| 0,95 | 20S |
| 0,99 | 100S |

Điểm gãy không nằm ở ρ = 1 mà ở chỗ độ dốc tăng vọt trước đó: từ 0,8 lên 0,9 thời gian đáp ứng tăng gấp đôi, từ 0,9 lên 0,99 tăng gấp mười. Vì thế câu còn 10% công suất không hề có nghĩa là còn nhiều dư địa; ở ρ = 0,9, một request trung bình đã chờ gấp chín lần thời gian phục vụ của chính nó.

### Nhiều tầng, nhiều hàng đợi

Trong một hệ nhiều tầng, mỗi ranh giới là một hàng đợi riêng: load balancer, thread pool, connection pool, và cả cơ sở dữ liệu phía sau. Tầng có utilization cao nhất thường chi phối độ trễ đầu-cuối, vì độ trễ các tầng cộng dồn và tầng gần gãy nhất tăng nhanh nhất [C-S36-008] (chưa xác minh: nguồn hiện có chỉ là T3). Một chi tiết thiết kế quan trọng là một hàng đợi chung trước nhiều server (M/M/c) đẩy điểm gãy sang phải so với nhiều hàng đợi nhỏ tách biệt [C-S36-008]. Trực giác: với hàng riêng, có thể server này rảnh trong khi mục đang chờ ở hàng của server khác; hàng chung cho phép mục chờ được server rảnh bất kỳ phục vụ, nên ít thời gian chờ lãng phí hơn với cùng tổng dung lượng.

### Tầng lập lịch của hệ điều hành

Trên Linux, đơn vị được lập lịch là thread với policy và priority riêng, và danh sách thread runnable được tổ chức theo từng mức priority. Vì vậy thời gian chờ của một worker gồm cả độ trễ lập lịch trên CPU bên cạnh thời gian chờ trong hàng đợi ứng dụng [C-S36-005] (chưa xác minh: claim chưa được kiểm chứng chéo trong run này). Hệ quả khi đo đạc: nếu W được đo ở tầng ứng dụng, một phần của W không nằm trong hàng đợi do bạn thiết kế mà nằm ở run queue của kernel; muốn quy trách nhiệm cho đúng tầng, cần đo thêm độ trễ lập lịch thay vì chỉ đo thời gian xử lý trong handler.

### Trung bình và đuôi

Tối ưu theo độ trễ trung bình có thể che mất đuôi: không có cách chuyển từ mean sang p99 mà không có giả định phân phối. Dưới M/M/1, thời gian đáp ứng FCFS có phân phối mũ với mean W, nên p99 = ln(100)·W ≈ 4,6·W; khi ρ cao, p99 tăng nhanh hơn mean [C-S36-006] (chưa xác minh: nguồn hiện có chỉ là T3).

Con số 4,6 đến từ đâu? Với phân phối mũ, P(W > x) = e^(−x/W); đặt xác suất này bằng 1% và giải ra được x = W·ln(100) ≈ 4,6W. Nghĩa là p99 luôn là một bội số của mean, nhưng bội số đó phụ thuộc phân phối; với đuôi nặng hơn mũ, khoảng cách còn lớn hơn. Vì vậy một bảng chỉ báo mean thấp không chứng minh được SLO đuôi đạt, còn ngược lại p99 đạt thường kéo mean xuống.

### Worker, queue depth và đánh đổi

Tăng số worker làm tăng dung lượng phục vụ nên giảm utilization với cùng λ, và có thể cắt độ trễ rất mạnh khi hệ gần điểm gãy; tăng queue depth thì chỉ hấp thụ burst chứ không tăng thông lượng, và pool quá lớn có thể dồn tranh chấp sang tài nguyên phía sau như cơ sở dữ liệu hay khóa thay vì giảm tải [C-S36-004] (chưa xác minh: nguồn hiện có chỉ là T3). Nói cách khác, queue depth là bộ đệm chống sốc, còn worker là dung lượng thật; nếu thêm worker chỉ làm request đến sớm hơn tầng sau thì độ trễ đầu-cuối không giảm mà còn có thể tăng vì tầng sau bị đẩy sâu hơn vào vùng gãy của nó.

### Lịch sử ngắn

Lý thuyết hàng đợi khởi nguồn từ công trình năm 1909 của Agner Krarup Erlang về các cuộc gọi điện thoại tại sở điện thoại Copenhagen. Kendall đưa ra ký hiệu A/S/c năm 1953, Little chứng minh L = λW năm 1961, và các giáo trình hệ điều hành như OSTEP về sau đưa lập lịch CPU vào giảng dạy [C-S36-007] (chưa xác minh: nguồn hiện có chỉ là T3). Điều thú vị là bài toán gốc của Erlang là tổng đài điện thoại, nhưng cùng bộ công cụ đó sau này được dùng cho CPU, đĩa, connection pool và cả hệ phân tán.

### Vấn đề còn mở

Dự đoán đuôi độ trễ vẫn là vấn đề mở: các công thức hàng đợi cổ điển giả định hệ dừng và đến độc lập, trong khi thực tế có traffic không dừng, retry tương quan, thời gian phục vụ đuôi nặng và buffer hữu hạn. Do đó cần mô phỏng và đo thay vì chỉ dựa vào mô hình [C-S36-009] (chưa xác minh: nguồn hiện có chỉ là T3). Một lý do rất thực dụng: mô hình đẹp thường bỏ qua chính những hiệu ứng làm đuôi nặng nhất, như retry bùng nổ khi một phần hệ thống chậm đi.

## Ví dụ

Dịch vụ nhận λ = 1000 request/s và mỗi request ở trong hệ trung bình W = 50 ms. Định luật Little cho L = λW = 1000 × 0,05 = 50 request đồng thời; nếu mỗi request giữ một kết nối cơ sở dữ liệu trong suốt thời gian đó thì cần khoảng 50 kết nối [C-S36-003] (chưa xác minh: nguồn hiện có chỉ là T3).

Từ con số đó có thể làm phân tích độ nhạy. Nếu W tăng gấp đôi lên 100 ms do tầng sau chậm đi, L thành 100 kết nối; nếu W giảm còn 25 ms thì L còn 25. Vì L = λW tuyến tính theo W, sai số khi đo W nhân thẳng vào kích thước pool cần thiết [C-S36-001] (chưa xác minh: nguồn hiện có chỉ là T3).

Tiếp tục với giả định một server phục vụ và λ = 1000/s. Muốn có W = 50 ms thì μ − λ = 1/W = 20/s, tức μ = 1020/s, S = 1/μ ≈ 0,98 ms và ρ = λ/μ ≈ 0,98 [C-S36-002] (chưa xác minh: nguồn T3). Hệ ở rất sát điểm gãy: mean là 50 ms nhưng p99 theo M/M/1 FCFS xấp xỉ 4,6 × 50 = 230 ms [C-S36-006] (chưa xác minh: nguồn T3). Một SLO đặt ở p99 = 200 ms sẽ vỡ dù dashboard mean trông rất đẹp; nếu đọc nhầm mean là đủ thì sẽ tưởng còn dư địa trong khi thực tế chỉ cần tăng nhẹ tải là p99 vượt xa.

## Sai lầm thường gặp
- Đánh giá bằng độ trễ trung bình: mean không suy ra được p99 nếu không có giả định phân phối, và dưới M/M/1 FCFS thì p99 xấp xỉ 4,6 lần mean [C-S36-006] (chưa xác minh).
- Tăng queue depth để tăng thông lượng: queue chỉ hấp thụ burst, thông lượng do dung lượng phục vụ quyết định [C-S36-004] (chưa xác minh).
- Tưởng định luật Little cần giả định Poisson hay phân phối mũ: nó chỉ cần trung bình dài hạn, nên dùng nó để kiểm tra chéo λ, W, L là hợp lệ [C-S36-001] (chưa xác minh).
- Đọc utilization 0,9 như còn dư 10%: theo công thức, W đã gấp mười lần S [C-S36-002] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Phát biểu định luật Little và điều kiện tối thiểu để áp dụng. Đáp án: L = λW; hệ ổn định và có trung bình dài hạn là đủ, không cần Poisson hay phân phối mũ [C-S36-001] (chưa xác minh).
2. Vận dụng: Dịch vụ nhận 1000 request/s, mỗi request ở trong hệ trung bình 50 ms. Có bao nhiêu request đồng thời và cần bao nhiêu kết nối cơ sở dữ liệu nếu mỗi request giữ một kết nối? Đáp án: L = 1000 × 0,05 = 50 request, khoảng 50 kết nối [C-S36-003] (chưa xác minh).
3. Vận dụng: Với một server, λ = 1000/s và W = 50 ms, utilization xấp xỉ bao nhiêu? Đáp án: μ = λ + 1/W = 1020/s nên ρ = λ/μ ≈ 0,98 [C-S36-002] (chưa xác minh).
4. Nhớ lại: Vì sao p99 xấp xỉ 4,6 lần mean dưới M/M/1 FCFS? Đáp án: thời gian đáp ứng có phân phối mũ với mean W nên p99 = ln(100)·W [C-S36-006] (chưa xác minh).
5. Vận dụng: Vì sao một hàng đợi chung trước nhiều server lại đẩy điểm gãy sang phải so với nhiều hàng nhỏ? Đáp án: mục chờ có thể được server rảnh bất kỳ phục vụ, giảm thời gian chờ lãng phí [C-S36-008] (chưa xác minh).

## Đọc thêm
- OSTEP, Operating Systems: Three Easy Pieces — https://pages.cs.wisc.edu/~remzi/OSTEP/
- Tài liệu scheduler của Linux kernel — https://docs.kernel.org/scheduler/index.html
- sched(7), Linux manual page — https://man7.org/linux/man-pages/man7/sched.7.html


# S37 — Nghẽn CPU và bão chuyển ngữ cảnh

## Mục tiêu học
- Xác định được nghẽn CPU qua độ dài run queue và độ trễ lập lịch thay vì chỉ nhìn %CPU.
- Đọc được schedstat và perf sched để quy thời gian chờ CPU cho từng task.
- Phân biệt được nghẽn CPU-bound với nghẽn do khóa dựa trên bằng chứng off-CPU.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S10 — Chuyển ngữ cảnh: cơ chế và chi phí: Phân tích được chi phí context switch gồm lưu trạng thái và ô nhiễm cache (chi phí TLB nối tiếp ở S19).
- S09 — Lập lịch trên hệ nhiều nhân: Giải thích được cân bằng tải, affinity và cache nóng giữa các CPU.

## Trực giác
Hãy hình dung một trạm thu phí trên cao tốc. Cột %CPU giống tốc độ trung bình hiển thị trên bảng điện tử: nó cho biết làn đường đang chạy nhanh hay chậm, nhưng không cho biết có bao nhiêu xe đang xếp hàng trước trạm. Run queue là số xe đang chờ; độ trễ lập lịch là thời gian một xe đã sẵn sàng đi nhưng còn phải chờ làn trống. Bão context switch giống việc trạm liên tục đóng mở làn: mỗi lần đổi làn, xe phải dừng lại, và nếu đổi quá thường xuyên thì thời gian hữu ích bị ăn mòn dù bảng tốc độ vẫn đẹp. Một chiếc xe quay vòng chờ khóa có thể hiện tốc độ cao trên đồng hồ trong khi thực chất chẳng đi được bao xa.

## Cơ chế chi tiết

### Hai hiện tượng, một gốc quan sát

Nghẽn CPU là khi tác vụ sẵn sàng chạy phải chờ CPU: run queue dài và độ trễ lập lịch lớn thay vì được chạy ngay. Bão context switch là tình trạng chuyển ngữ cảnh dày đặc làm giảm thời gian hữu ích, vì mỗi lần chuyển phải lưu và khôi phục trạng thái, làm lạnh cache, và có thể phải flush TLB [C-S37-001]. Hai hiện tượng thường đi cùng nhau nhưng không đồng nhất: một hệ có thể có run queue dài mà ít chuyển ngữ cảnh (các task chạy dài), hoặc chuyển ngữ cảnh dày mà run queue ngắn (nhiều task chờ I/O luân phiên). Điểm chung là cả hai đều là vấn đề saturation chứ không phải utilization: CPU có thể chỉ 70% bận nhưng task vẫn chờ lâu.

### Đo bằng schedstat

Độ dài run queue và độ trễ lập lịch được đo bằng schedstat: /proc/schedstat và /proc/<pid>/schedstat có các trường thời gian chạy trên CPU, thời gian chờ trên runqueue và số timeslice, còn perf sched latency/timehist đo trực tiếp delay của từng task [C-S37-002]. Với số liệu từng task, có thể tính độ trễ trung bình mỗi lượt chạy bằng thời gian chờ chia số timeslice; nếu tỉ lệ này tăng theo thời gian trong khi runtime không tăng, hệ đang dồn việc vào hàng chứ không làm được nhiều hơn. Bộ đếm toàn cục trong /proc/schedstat hữu ích để xem xu hướng tổng, còn bộ đếm theo pid cần thiết để quy trách nhiệm.

### Tách voluntary và involuntary

getrusage trả ru_nvcsw và ru_nivcsw, tức số lần chuyển ngữ cảnh tự nguyện và không tự nguyện, cho phép tách thời gian chờ tài nguyên khỏi thời gian bị preempt; pidstat -w hiển thị hai đại lượng này theo từng task [C-S37-003] (chưa xác minh: claim chưa được kiểm chứng chéo trong run này). Cách đọc: chuyển tự nguyện cao thường là task tự ngủ vì chờ I/O, khóa hay điều kiện; chuyển không tự nguyện cao là dấu hiệu CPU bị tranh chấp và task bị đẩy ra khỏi CPU giữa chừng. Hai con số này khác bản chất, nên cộng gộp chúng thành một con số context switch duy nhất sẽ làm mất đúng phần thông tin cần để khoanh vùng.

### perf sched

Chạy `perf sched record -- sleep 1` rồi `perf sched latency` sẽ báo cho từng task Runtime, Count và Avg/Max delay, trong đó delay là thời gian task đã sẵn sàng nhưng còn phải chờ CPU; `perf sched timehist` bổ sung wait time và sch delay cho từng sự kiện lập lịch [C-S37-004]. Max delay quan trọng hơn average delay khi chẩn đoán đuôi: một task có average 1 ms nhưng max 200 ms là ứng viên gây timeout thỉnh thoảng. timehist cho phép nhìn từng dòng thời gian, nhờ đó nối được một độ trễ cụ thể với sự kiện wakeup và CPU đích.

### %CPU không phải nghẽn

Lỗi thường gặp là đồng nhất %CPU cao với nghẽn CPU: một tiến trình quay chờ khóa vẫn hiện %CPU cao trong khi công việc hữu ích thấp; ngược lại CPU có thể thấp mà độ trễ cao do chờ I/O hoặc chờ lập lịch. Vì vậy cần đọc cả utilization lẫn saturation (run queue, run delay, context switch) thay vì chỉ một cột %CPU [C-S37-006]. Cột %CPU đo thời gian CPU được dùng, không đo thời gian công việc tiến triển; một vòng quay spin trên khóa đốt CPU rất nhiệt tình mà không hoàn thành được việc gì.

### CPU-bound hay lock?

Nghẽn CPU-bound làm tăng run queue và %CPU của nhiều task, kèm độ trễ lập lịch tăng theo tải; nghẽn do lock có thể không làm %CPU cao nhưng làm tăng thời gian chờ ngoài CPU và tranh chấp khóa. Vì vậy phải phân biệt bằng off-CPU stack, lock profiling như perf lock và các bộ đếm wait/contention thay vì chỉ nhìn CPU [C-S37-009] (chưa xác minh: nguồn hiện có chỉ là T3). Một dấu hiệu thực dụng: nếu thêm CPU mà thông lượng không tăng, điểm nghẽn nhiều khả năng là khóa hoặc phụ thuộc tuần tự chứ không phải số nhân.

### Thêm CPU hay bớt thread?

Thêm CPU làm tăng dung lượng chạy song song nhưng không loại bỏ tranh chấp khóa hay phụ thuộc tuần tự; giảm số luồng làm giảm chi phí chuyển ngữ cảnh và tranh chấp nhưng giảm khả năng che lấp I/O. Vì vậy quyết định nên dựa trên utilization và saturation thật của từng tài nguyên [C-S37-005] (chưa xác minh: nguồn hiện có chỉ là T3). Nói cách khác, số thread tối ưu không phải hằng số của ứng dụng mà là hàm của tỉ lệ công việc chờ I/O so với công việc CPU, và hàm đó đổi theo tải.

### Scheduler: từ CFS tới EEVDF

Linux dùng CFS từ 2.6.23 và chuyển dần sang EEVDF từ 6.6. EEVDF chọn task có lag không âm với virtual deadline sớm nhất, nhờ đó task có timeslice ngắn được ưu tiên và độ nhạy độ trễ tốt hơn [C-S37-008] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Lag là chênh lệch giữa thời gian CPU task đã nhận và thời gian nó lẽ ra được nhận theo trọng số; quy tắc không chọn task có lag âm tránh việc task đã được ưu ái lại tiếp tục được ưu ái.

### Quan sát và tinh chỉnh qua debugfs

Hạ tầng quan sát/điều chỉnh scheduler nằm một phần ở debugfs: các tham số NUMA balancing như scan_period_min_ms, scan_delay_ms, scan_period_max_ms và scan_size_mb điều chỉnh tần suất quét, đánh đổi giữa overhead page fault/migration và tốc độ đưa dữ liệu về node cục bộ [C-S37-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Quét dày giúp phát hiện dữ liệu nằm sai node nhanh hơn nhưng tốn CPU; quét thưa tiết kiệm hơn nhưng để ứng dụng chịu truy cập xa lâu hơn.

### Lịch sử chẩn đoán

Chẩn đoán CPU tiến hóa từ top/ps đơn giản sang perf_events (2009) với bộ đếm phần cứng, sampling và tracepoint scheduler, rồi đến eBPF/bpftrace (2014 trở đi) cho phép tổng hợp độ trễ ngay trong kernel với chi phí thấp; USE method hệ thống hóa cách kiểm tra utilization, saturation và errors [C-S37-007] (chưa xác minh: nguồn hiện có chỉ là T3). Mỗi bước tiến không thay thế bước trước: top vẫn đủ để nghi ngờ, còn perf/eBPF để chứng minh.

### Vấn đề còn mở

Quan sát scheduler không xâm lấn vẫn là vấn đề mở: tracepoint và sampling đều có overhead, có thể mất sự kiện khi tải cao, còn các bộ đếm schedstat chỉ cho tổng hợp chứ không cho biết nguyên nhân theo từng task; bản thân EEVDF vẫn đang thảo luận cách quản lý lag cho task đang ngủ [C-S37-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

## Ví dụ

Giả sử đọc /proc/1234/schedstat thấy ba số: 123456789012 9876543210 4560. Ba trường theo thứ tự là thời gian chạy trên CPU (ns), thời gian chờ trên runqueue (ns) và số timeslice [C-S37-002]. Quy đổi: task chạy khoảng 123,5 s, chờ khoảng 9,88 s, qua 4560 lượt, nên độ trễ trung bình mỗi lượt là 9876543210 / 4560 ≈ 2,17 ms. Tỉ lệ chờ trên thời gian thực thi khoảng 8%, chưa nghiêm trọng; nhưng nếu lấy lại mẫu sau vài phút và thấy thời gian chờ tăng gấp ba trong khi thời gian chạy gần như đứng yên, đó là bằng chứng định lượng cho nghẽn CPU chứ không phải task chậm đi.

Với cùng số liệu, có thể kiểm tra chéo bằng pidstat -w: nếu ru_nivcsw tăng mạnh đúng trong giai đoạn chờ tăng, task đang bị preempt chứ không tự ngủ; còn nếu ru_nvcsw tăng, task đang chờ tài nguyên [C-S37-003] (chưa xác minh). Khi đã nghi ngờ, chạy `perf sched record -- sleep 1` và `perf sched latency` để thấy Max delay theo từng task [C-S37-004]; task nào có Max delay cao nhất chính là nơi bắt đầu đọc timehist.

Điểm cần so sánh là cùng một workload trước và sau khi đổi cấu hình: nếu Max delay giảm trong khi Runtime không đổi, thay đổi đó có tác dụng; nếu Run queue vẫn dài và delay vẫn cao, cần quay lại bước khoanh vùng. Cũng nên nhớ rằng schedstat là số tổng hợp theo task còn timehist là từng sự kiện; kết luận nên dựa trên cả hai để tránh quy kết một độ trễ đơn lẻ cho cả task [C-S37-010] (chưa xác minh).

## Sai lầm thường gặp
- Đồng nhất %CPU cao với nghẽn CPU: vòng quay chờ khóa cũng đốt CPU, còn CPU thấp vẫn có thể có độ trễ cao vì chờ I/O hay chờ lập lịch [C-S37-006].
- Thêm CPU để chữa tranh chấp khóa: thêm nhân không phá được phụ thuộc tuần tự hay khóa, chỉ làm tranh chấp nóng hơn [C-S37-005] (chưa xác minh).
- Đọc cswch/s như một con số duy nhất: không tách voluntary và involuntary thì không biết task chờ tài nguyên hay bị preempt [C-S37-003] (chưa xác minh).
- Dùng bộ đếm schedstat tổng hợp để quy nguyên nhân cho từng task: tổng hợp không có ngữ cảnh từng task [C-S37-010] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Nghẽn CPU được định nghĩa bằng gì thay vì %CPU? Đáp án: task sẵn sàng chạy phải chờ CPU, thể hiện qua run queue dài và độ trễ lập lịch lớn [C-S37-001].
2. Vận dụng: /proc/<pid>/schedstat cho thời gian chờ 9,88 s và 4560 timeslice. Độ trễ trung bình mỗi lượt là bao nhiêu? Đáp án: 9876543210 ns / 4560 ≈ 2,17 ms [C-S37-002].
3. Vận dụng: Task có ru_nivcsw tăng mạnh trong khi %CPU thấp, nghi ngờ gì? Đáp án: CPU bị tranh chấp hoặc cấu hình sai scheduler; cần xem run queue và saturation [C-S37-003] (chưa xác minh).
4. Nhớ lại: EEVDF khác CFS ở điểm nào? Đáp án: EEVDF chọn task có lag không âm với virtual deadline sớm nhất, ưu tiên timeslice ngắn [C-S37-008] (chưa xác minh).

## Đọc thêm
- perf-sched(1) — https://man7.org/linux/man-pages/man1/perf-sched.1.html
- Scheduler statistics — https://docs.kernel.org/scheduler/sched-stats.html
- CFS design — https://docs.kernel.org/scheduler/sched-design-CFS.html
- EEVDF scheduler — https://docs.kernel.org/scheduler/sched-eevdf.html


# S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm

## Mục tiêu học
- Xác định được nghẽn bộ nhớ qua PSI và bộ đếm reclaim thay vì chỉ nhìn cột free.
- Đọc đúng MemAvailable, VmRSS và VmSwap để không bỏ sót swap-in.
- Phân biệt được OOM do cgroup với OOM toàn hệ thống và chọn hành động tương ứng.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S22 — Swapping, thrashing và quan hệ RAM–đĩa: Giải thích được khi nào hệ thống thrashing và cách điều chỉnh bằng swappiness, giới hạn working set hoặc phát hiện thrashing theo độ trễ đĩa.

## Trực giác
Hãy hình dung một két nước có bồn phụ. Mực nước chính (free) trông thấp không có nghĩa là sắp cạn: bồn phụ chứa nước dự trữ có thể xả về khi cần, giống page cache có thể bị thu hồi. Thứ thực sự làm hỏng hệ không phải mực nước mà là áp lực: ống dẫn bị nghẹt đến mức mỗi lần mở vòi đều phải chờ bơm, và đó chính là điều PSI đo. Khi van xả khẩn cấp phải cắt bớt một đường ống, đó là OOM killer. Page fault storm là cảnh mỗi lần mở vòi lại phải chạy đi bơm nước từ hồ dự trữ.

## Cơ chế chi tiết

### Ba triệu chứng, một họ vấn đề

Nghẽn bộ nhớ là khi cấp phát hoặc chạm trang phải chờ reclaim/swap; OOM là trạng thái không còn bộ nhớ cấp được (kể cả swap) buộc kernel phải giết tiến trình; page fault storm là khi tần suất lỗi trang tăng vọt khiến CPU dồn thời gian xử lý fault thay vì làm việc hữu ích [C-S38-001]. Ba hiện tượng này tạo thành một thang: chậm (chờ reclaim), rất chậm (fault storm), và chết (OOM). Chẩn đoán tốt là xác định hệ đang ở nấc nào trước khi chọn hành động.

### PSI: đo áp lực thay vì đo mực nước

PSI đo áp lực qua /proc/pressure/{cpu,memory,io}: dòng `some` là tỷ lệ thời gian có ít nhất một task bị stall trên tài nguyên, dòng `full` là khi mọi task không idle đều stall. Các tỷ lệ avg10/avg60/avg300 và total (µs) cho biết mức độ và thời lượng stall, và có thể đặt trigger theo ngưỡng rồi poll [C-S38-002]. Vì `some` chỉ cần một task bị chặn, nó nhạy với sự cố cục bộ; `full` chặt hơn và gần với trạng thái cả hệ mất năng lực phục vụ. Với bộ nhớ, `full` đáng lo hơn nhiều so với `some` tăng nhẹ, vì reclaim đồng bộ chặn cả tiến trình đang cấp phát.

### Reclaim: kswapd và direct reclaim

Reclaim diễn ra bất đồng bộ khi kswapd được đánh thức lúc chạm low watermark, và đồng bộ (direct reclaim) khi cấp phát chạm min watermark khiến tác vụ gọi cấp phát bị chặn. /proc/meminfo, /proc/vmstat và free hiển thị các bộ đếm liên quan (bộ nhớ khả dụng, cache, swap, fault) để theo dõi áp lực này [C-S38-003] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Đọc thực dụng: nếu pgscan_direct tăng nhanh và pgsteal tăng theo, ứng dụng đang tự làm reclaim thay vì để kswapd làm nền; đó là lúc độ trễ cấp phát bắt đầu phụ thuộc vào tốc độ đĩa.

### free và MemAvailable

Page cache dùng bộ nhớ nhàn rỗi để cache dữ liệu tệp và có thể thu hồi khi cần, nên `free` thấp không hẳn là thiếu bộ nhớ; MemAvailable (cột available của free) ước lượng bộ nhớ còn dùng được cho ứng dụng mới mà không phải swap, nên cache lớn đánh đổi lấy đáp ứng I/O nhanh hơn so với việc chờ không dùng [C-S38-006]. Quy tắc thực hành: theo dõi available và PSI cho câu hỏi có áp lực không, dùng free chỉ để hiểu bức tranh cache; một con số free thấp trên máy khỏe mạnh là dấu hiệu cache đang làm việc tốt, không phải sự cố.

### Overcommit và ảo tưởng malloc thành công

Linux theo chiến lược cấp phát lạc quan (overcommit): malloc trả về non-NULL không bảo đảm bộ nhớ thật sự sẵn có, và nếu hệ hết bộ nhớ thì một hoặc nhiều tiến trình có thể bị OOM killer giết thay vì malloc thất bại sớm [C-S38-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Hệ quả thiết kế: không thể dựa vào kiểm tra NULL để phát hiện thiếu bộ nhớ; phải giới hạn bằng cgroup, theo dõi PSI, và giữ chỗ cho đường xử lý khẩn cấp.

### OOM killer chọn ai?

OOM killer chọn task dựa trên oom_score (0..1000; 0 nghĩa là không bao giờ kill, 1000 là luôn kill) cộng với oom_score_adj (-1000..+1000); ps hiển thị hai cột oom và oomadj để quan sát giá trị này [C-S38-004] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Vì điểm dựa trên mức dùng bộ nhớ, tiến trình giữ nhiều trang nhất thường là nạn nhân; muốn bảo vệ dịch vụ quan trọng, đặt oomadj âm cho nó, và đặt dương cho job có thể chạy lại.

### OOM trong cgroup và OOM toàn hệ

OOM do cgroup xảy ra khi tiến trình vượt memory.max của cgroup (memory.high chỉ throttle kèm áp lực reclaim chứ không kill), phạm vi kill giới hạn trong cgroup và memory.oom.group cho phép kill cả nhóm; OOM toàn hệ thống xảy ra khi cả máy cạn bộ nhớ và OOM killer chọn nạn nhân theo oom_score toàn cục [C-S38-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Phân biệt này quyết định cách điều tra: OOM cgroup là câu hỏi về giới hạn và mức dùng của một nhóm, còn OOM toàn hệ là câu hỏi về tổng cầu trên toàn máy và chính sách ưu tiên giữa các dịch vụ.

### RSS không kể phần đã swap

Đọc RSS/VmRSS không thấy phần đã bị swap ra: /proc/pid/status tách VmRSS (đang resident) và VmSwap (anonymous private đã swap out), còn RSS của ps bỏ qua page table, kernel stack và task_struct. Vì vậy một tiến trình có RSS nhỏ vẫn có thể đang gây swap-in và độ trễ lớn [C-S38-008] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Khi tổng VmSwap của các tiến trình tăng và PSI memory tăng theo, hệ đang thrashing chứ không phải chỉ thiếu một chút RAM.

### Gợi ý reclaim từ ứng dụng

Ứng dụng có thể chủ động gợi ý reclaim qua madvise: MADV_COLD đánh dấu trang nguội để dễ bị reclaim, MADV_PAGEOUT thu hồi trang (swap out anonymous hoặc writeback trang file), MADV_FREE trì hoãn giải phóng đến khi có áp lực bộ nhớ; đây là các cách đánh đổi giữa độ trễ trước mắt và dung lượng đệm [C-S38-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Dùng đúng, chúng biến áp lực bộ nhớ từ bất ngờ thành kế hoạch: báo trước cho kernel biết vùng nào ít giá trị, để reclaim đỡ phải quét mù.

### Lịch sử ngắn

Quản lý bộ nhớ tiến hóa từ swapping cả chương trình (thập niên 1960) sang paging theo trang với Ferranti Atlas (1962) và demand paging; trên Linux, OOM killer nhận biết cgroup từ 4.19, PSI được merge vào 4.20, cgroup v2 có từ 4.5 (2016) và được Fedora 31 dùng mặc định năm 2019 [C-S38-009] (chưa xác minh: nguồn hiện có chỉ là T3). Xu hướng chung là chuyển từ giới hạn toàn máy sang giới hạn theo nhóm và từ đo mực nước sang đo áp lực.

### Vấn đề còn mở

Quản lý bộ nhớ đa tenant vẫn là vấn đề mở: cgroup giới hạn theo cây nhưng việc chia sẻ giữa page cache và anonymous memory, chọn nạn nhân OOM và phản ứng với áp lực không đều giữa các tenant cần chính sách tinh chỉnh; tài liệu memory management của kernel thừa nhận còn phần chưa đầy đủ, và đặt memory.min quá cao có thể dẫn tới OOM liên tục [C-S38-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: một container đặt memory.max = 2 GiB, chạy 8 worker. Trình tự đọc số liệu nên như sau. Đầu tiên `cat /proc/pressure/memory`: giả sử thấy some avg60 = 25% và full avg60 = 10%; nghĩa là có thời điểm các task bị chặn vì bộ nhớ chứ không chỉ chậm nhẹ [C-S38-002]. Tiếp theo `free -m`: free chỉ còn 60 MiB nhưng available còn 300 MiB; chưa thể kết luận hết RAM vì page cache có thể thu hồi [C-S38-006]. Sau đó đọc /proc/vmstat: nếu pgscan_direct tăng nhanh, ứng dụng đang tự reclaim đồng bộ và độ trễ cấp phát phụ thuộc đĩa [C-S38-003] (chưa xác minh).

Tiếp tục khoanh vùng theo tiến trình: đọc /proc/<pid>/status cho thấy một worker có VmRSS chỉ 50 MiB nhưng VmSwap 400 MiB; nhìn RSS thì tưởng nhẹ nhưng thực tế đang swap-in liên tục [C-S38-008] (chưa xác minh). Nếu cuối cùng OOM xảy ra, xem dmesg để biết nạn nhân và điểm oom; giả sử một job batch có oomadj = +500 bị giết trong khi database có oomadj = -900 sống sót [C-S38-004] (chưa xác minh). Đó là hành vi đúng của chính sách, nên nếu job batch quan trọng thì cần sửa oomadj hoặc giới hạn cgroup, chứ không phải tăng RAM mù quáng.

Cuối cùng, ghi lại các ngưỡng đã đọc (PSI, available, pgscan_direct, VmSwap) để lần sau so sánh được: cùng một container, cùng workload, chỉ đổi một tham số như memory.high hoặc madvise. Nếu PSI memory giảm mà available không giảm, thay đổi đó có lợi. Đừng dùng free làm chỉ số chính, vì page cache có thể làm nó dao động mạnh mà không phản ánh áp lực thật [C-S38-006].

## Sai lầm thường gặp
- Kết luận thiếu RAM từ cột free thấp: page cache có thể thu hồi, phải đọc available và PSI [C-S38-006].
- Đọc RSS rồi bỏ qua VmSwap: tiến trình nhỏ vẫn có thể gây swap-in và độ trễ lớn [C-S38-008] (chưa xác minh).
- Tin rằng malloc thành công nghĩa là đã có bộ nhớ: overcommit có thể giết tiến trình sau đó [C-S38-005] (chưa xác minh).
- Đặt memory.min quá cao: giữ bộ nhớ không thể reclaim có thể dẫn tới OOM liên tục [C-S38-011] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: PSI dòng `some` và `full` khác nhau thế nào? Đáp án: some là tỷ lệ thời gian có ít nhất một task stall; full là khi mọi task không idle đều stall [C-S38-002].
2. Vận dụng: free thấp nhưng available cao, kết luận gì? Đáp án: phần lớn bộ nhớ đang là page cache có thể thu hồi, chưa chắc thiếu bộ nhớ [C-S38-006].
3. Vận dụng: VmRSS nhỏ nhưng VmSwap lớn, nghĩa là gì? Đáp án: tiến trình đã bị swap out nhiều, đọc RSS sẽ đánh giá thấp áp lực nó gây ra [C-S38-008] (chưa xác minh).
4. Nhớ lại: memory.high khác memory.max thế nào? Đáp án: high chỉ throttle kèm áp lực reclaim; max mới là ngưỡng dẫn tới OOM trong cgroup [C-S38-010] (chưa xác minh).

## Đọc thêm
- Memory management concepts — https://docs.kernel.org/admin-guide/mm/concepts.html
- Pressure Stall Information — https://docs.kernel.org/accounting/psi.html
- Control Group v2 — https://docs.kernel.org/admin-guide/cgroup-v2.html
- free(1) — https://man7.org/linux/man-pages/man1/free.1.html


# S39 — Nghẽn I/O và thundering herd

## Mục tiêu học
- Xác định được bão I/O qua độ sâu hàng đợi và độ trễ thiết bị, và thundering herd qua số wakeup thừa.
- Phân biệt được thundering herd với tranh chấp khóa bằng nguồn wakeup và stack.
- Chọn được giữa wakeup rộng và hẹp (EPOLLEXCLUSIVE, EPOLLONESHOT, edge-triggered) theo tải.

## Tiền đề
- S36 — Định luật Little, hàng đợi và đuôi độ trễ: Tính được độ trễ trung bình từ định luật Little và giải thích vì sao utilization cao sinh đuôi p95/p99.
- S29 — Chọn mô hình I/O theo tải: event loop và thread pool: Đánh giá được khi nào dùng event loop và khi nào dùng thread pool theo tính chất công việc.
- S13 — Khóa: spinlock, mutex và futex: Giải thích được cách dựng spinlock/mutex từ atomic (test-and-set/CAS), vai trò futex và nhu cầu memory barrier.

## Trực giác
Hãy hình dung chuông báo cháy trong một tòa nhà lớn. Một chuông reo đánh thức toàn bộ cư dân; tất cả cùng chạy ra cửa, nhưng cửa chỉ mở cho một người tại một thời điểm, nên phần lớn quay lại phòng và ngủ tiếp. Mỗi lần chuông reo là một đợt thức giấc vô ích cho tất cả trừ một người. EPOLLEXCLUSIVE giống việc chuông chỉ đánh thức đúng một phòng: người được đánh thức xử lý, còn lại ngủ yên. Nhưng hẹp quá cũng có cái giá: nếu người được đánh thức không kịp xử lý hết sự kiện, phần việc còn lại phải có ai đó rearm hoặc đánh thức tiếp.

## Cơ chế chi tiết

### Định nghĩa: bão I/O và thundering herd

Bão I/O là tình trạng nhiều tác vụ cùng chờ hoặc cùng được đánh thức cho một tài nguyên I/O, làm hàng đợi thiết bị và độ trễ tăng; **Thundering herd** là khi một sự kiện đánh thức rất nhiều waiter nhưng chỉ một xử lý được, phần còn lại ngủ lại, tiêu tốn CPU vô ích [C-S39-001]. Hai khái niệm gần nhau nhưng khác phạm vi: bão I/O nói về tải dồn lên thiết bị, còn thundering herd nói về chi phí đánh thức ở phía phần mềm.

### Chuyện gì xảy ra khi nhiều waiter cùng chờ?

Khi nhiều thread cùng chờ trên một file descriptor, sự kiện đến có thể đánh thức cả nhóm; với epoll ở chế độ edge-triggered chỉ một thread chờ trên cùng epoll fd được đánh thức, còn accept trên cùng listening socket là hàng đợi chung có backlog hữu hạn (giới hạn bởi somaxconn), nên waiter thừa sẽ tranh nhau và thường nhận EAGAIN [C-S39-002]. Điểm cần nhớ: EAGAIN không phải lỗi, nó là tín hiệu waiter đã thức dậy mà không có việc; chi phí nằm ở chính vòng thức dậy đó.

### EPOLLEXCLUSIVE

EPOLLEXCLUSIVE (thêm từ Linux 4.5) cho phép nhiều epoll set cùng chờ một tài nguyên mà chỉ một set được đánh thức, nên giảm số wakeup thừa cho workload có nhiều thread/process cùng chờ; nó chỉ giải quyết phần đánh thức chứ không giải quyết tranh chấp dữ liệu sau đó [C-S39-003] (chưa xác minh: nguồn hiện có chỉ là T3). Cần phân biệt hai tầng: exclusive giảm số thread bị gọi dậy, nhưng thread được gọi dậy vẫn có thể phải tranh khóa với các thread khác trong cùng epoll set.

### eventfd: dồn sự kiện về một điểm

eventfd cung cấp bộ đếm 64-bit trong kernel làm cơ chế wait/notify: ghi để cộng bộ đếm, đọc để lấy giá trị và reset (hoặc giảm 1 với EFD_SEMAPHORE); nó được poll/select/epoll theo dõi như fd thường nên nhiều producer có thể dồn sự kiện về một fd thay vì đánh thức từng waiter [C-S39-004] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Đây là mô hình coalescing: 1000 sự kiện có thể biến thành một lần thức dậy và một phép đọc trả về 1000.

### Level-triggered và edge-triggered

Level-triggered (mặc định) trả sự kiện chừng nào điều kiện còn đúng nên nhiều waiter có thể cùng được đánh thức và không bỏ sót nếu đọc dở; edge-triggered chỉ trả khi có thay đổi, và với epoll nhiều thread chờ cùng fd thì chỉ một thread được đánh thức, nên fd phải nonblocking và phải đọc/ghi đến EAGAIN [C-S39-008] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Đọc dở trên fd level-triggered chỉ tốn thêm một vòng lặp; đọc dở trên edge-triggered có thể treo vĩnh viễn vì không có sự kiện mới để đánh thức lại.

### Đánh đổi wakeup rộng và hẹp

Wakeup rộng (level-triggered, nhiều waiter) giảm nguy cơ bỏ sót sự kiện và giữ độ trễ thấp khi tải nhẹ nhưng gây bão wakeup khi tải cao; wakeup hẹp (EPOLLEXCLUSIVE, EPOLLONESHOT, edge-triggered) giảm CPU thức giấc nhưng cần rearm cẩn thận để không bỏ sự kiện hoặc dồn việc cho một worker [C-S39-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Quyết định nên theo tải: đường tới hạn ở tải thấp ưu tiên không bỏ sót; ở tải cao ưu tiên giảm wakeup.

### Nhầm với tranh chấp khóa

Dễ nhầm thundering herd với lock contention: thundering herd là nhiều waiter bị đánh thức bởi cùng một sự kiện rồi phần lớn ngủ lại, còn lock contention là nhiều thread thực sự tranh chấp một khóa và quay hoặc chờ; hai hiện tượng có thể cùng xuất hiện, đều làm tăng context switch, nên cần xem wakeup source và stack thay vì chỉ nhìn cswch/s [C-S39-006]. Cách phân biệt thực hành: bắt stack của các thread đang chạy; nếu phần lớn nằm trong epoll_wait/accept rồi quay lại ngay, nghi ngờ herd; nếu nằm trong futex hoặc spin, nghi ngờ khóa.

### Lịch sử ngắn

Kỹ thuật chống thundering herd tiến hóa từ cơ chế kernel/IO completion port chỉ đánh thức một waiter, tới EPOLLONESHOT (Linux 2.6.2), EPOLLEXCLUSIVE cho epoll (4.5, 2016), SO_REUSEPORT (3.9) cho nhiều listener độc lập, và jitter/exponential backoff ở tầng client để phá đồng bộ retry [C-S39-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo). Hai hướng khác nhau: giảm số người được đánh thức ở server, và làm lệch thời điểm retry ở client.

### Từ readiness tới completion: io_uring

io_uring là cơ chế completion-based: ứng dụng đặt SQE vào submission queue chung, kernel trả CQE trong completion queue; một io_uring_enter có thể submit nhiều request và chờ nhiều completion cùng lúc, nên giảm số syscall so với mô hình readiness của epoll [C-S39-009] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo). Với thundering herd, khác biệt cốt lõi là ai quyết định ghép việc: ở readiness, nhiều waiter cùng hỏi một fd; ở completion, mỗi request có một CQE riêng nên không có cảnh nhiều thread cùng thức cho một sự kiện.

### Vấn đề còn mở

I/O dưới tải cao vẫn là vấn đề mở: io_uring có bề mặt tấn công lớn (60% exploit gửi cho bug bounty của Google năm 2022 liên quan io_uring, bị tắt trên Android và ChromeOS), còn epoll bị chỉ trích về thiết kế so với kqueue/IO completion port; shared ring giảm syscall nhưng tăng độ phức tạp memory ordering và vòng đời buffer [C-S39-010] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Tầng lưu trữ cũng có hàng đợi

Ở tầng lưu trữ, Linux có nhiều I/O scheduler (BFQ, mq-deadline, Kyber) và thống kê thiết bị trong /sys/block/<dev>/stat; io_uring gửi request bất đồng bộ xuống tầng này nên bão I/O biểu hiện ở độ sâu hàng đợi và độ trễ thiết bị chứ không chỉ ở socket [C-S39-011] (chưa xác minh: nguồn hiện có là T1 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: một server có 200 thread cùng gọi accept trên một listening socket, backlog giới hạn bởi somaxconn. Khi một kết nối đến, cả nhóm có thể được đánh thức; một thread accept thành công, 199 thread còn lại nhận EAGAIN rồi ngủ lại, tức 199 lần chuyển ngữ cảnh thừa cho một kết nối [C-S39-002]. Nếu tần suất kết nối là 1000/s thì số wakeup thừa lên tới gần 200 nghìn mỗi giây; con số này là số học từ giả định, không phải số đo, nhưng đủ thấy bậc độ lớn.

Giảm herd bằng hai cách. Cách thứ nhất: chia thành 8 epoll set và dùng EPOLLEXCLUSIVE cho listening socket; mỗi sự kiện chỉ đánh thức một set, giảm wakeup từ 200 xuống một [C-S39-003] (chưa xác minh). Cách thứ hai: dồn sự kiện qua eventfd; 1000 producer ghi vào eventfd tạo bộ đếm 1000, một reader đọc một lần lấy 1000 và reset, thay vì 1000 lần đánh thức [C-S39-004] (chưa xác minh). Cả hai đều không xóa tranh chấp ở tầng sau: sau khi thức dậy, thread vẫn phải giành khóa với các thread khác [C-S39-003].

Điều đáng đo không chỉ là số wakeup mà là tỉ lệ wakeup hữu ích: đếm số lần accept thành công chia cho số lần thức dậy. Nếu tỉ lệ thấp và stack mẫu cho thấy các thread quay vòng trong epoll_wait/accept, đó là herd; nếu stack nằm trong futex hoặc spin, đó là tranh chấp khóa, dù cả hai đều làm cswch/s tăng [C-S39-006].

Một lưu ý về eventfd: vì bộ đếm cộng dồn, người đọc phải xử lý hết giá trị trả về; nếu đọc một lần rồi bỏ, các sự kiện đã gộp vẫn còn trong bộ đếm và lần đọc sau sẽ thấy số cũ. Đây là mặt trái của coalescing: ít wakeup hơn nhưng mỗi wakeup phải làm nhiều việc hơn [C-S39-004] (chưa xác minh).

Với bão I/O ở tầng lưu trữ, cách đọc tương tự: độ sâu hàng đợi và độ trễ thiết bị trong /sys/block/<dev>/stat tăng cùng lúc là dấu hiệu thiết bị quá tải, còn nếu độ sâu thấp mà độ trễ cao thì nghi vấn nằm ở thiết bị hoặc driver hơn là ở tầng ứng dụng [C-S39-011] (chưa xác minh).

## Sai lầm thường gặp
- Nhầm thundering herd với tranh chấp khóa: cả hai đều tăng context switch, phải xem wakeup source và stack [C-S39-006].
- Dùng edge-triggered mà không đọc/ghi đến EAGAIN: có thể treo vì không còn sự kiện đánh thức lại [C-S39-008] (chưa xác minh).
- Tưởng EPOLLEXCLUSIVE giải quyết luôn tranh chấp dữ liệu: nó chỉ giảm wakeup, phần sau vẫn phải tự bảo vệ [C-S39-003] (chưa xác minh).
- Dùng EPOLLONESHOT mà quên rearm: sự kiện tiếp theo không được đánh thức [C-S39-005] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Thundering herd là gì? Đáp án: một sự kiện đánh thức nhiều waiter nhưng chỉ một xử lý được, phần còn lại ngủ lại, tốn CPU [C-S39-001].
2. Vận dụng: 200 thread accept trên cùng socket, một kết nối đến. Bao nhiêu thread nhận EAGAIN? Đáp án: 199, vì chỉ một accept thành công [C-S39-002].
3. Vận dụng: Khi nào chọn edge-triggered? Đáp án: khi fd nonblocking và code đọc/ghi đến EAGAIN, cần wakeup hẹp [C-S39-008] (chưa xác minh).
4. Nhớ lại: EPOLLEXCLUSIVE làm gì? Đáp án: nhiều epoll set cùng chờ nhưng chỉ một set được đánh thức [C-S39-003] (chưa xác minh).

## Đọc thêm
- epoll(7) — https://man7.org/linux/man-pages/man7/epoll.7.html
- eventfd(2) — https://man7.org/linux/man-pages/man2/eventfd.2.html
- accept(2) — https://man7.org/linux/man-pages/man2/accept.2.html
- io_uring(7) — https://man7.org/linux/man-pages/man7/io_uring.7.html


# S40 — Quy trình chẩn đoán tổng hợp và thiết kế

## Mục tiêu học
- Thiết kế được vòng đo → khoanh vùng → khắc phục → xác minh cho một sự cố dịch vụ.
- Chọn được khung USE hoặc RED phù hợp với câu hỏi chẩn đoán đang đặt ra.
- Điều tra được một rò rỉ file descriptor bằng /proc, lsof và strace.

## Tiền đề
- S37 — Nghẽn CPU và bão chuyển ngữ cảnh: Xác định được nghẽn CPU qua run queue, thời gian chờ lập lịch và tần suất context switch.
- S38 — Nghẽn bộ nhớ: OOM, phân mảnh và page fault storm: Xác định được nghẽn bộ nhớ qua chỉ số page fault, swap và áp lực cấp phát.
- S39 — Nghẽn I/O và thundering herd: Xác định được bão I/O qua độ trễ hàng đợi và thundering herd qua wakeup thừa (EPOLLEXCLUSIVE), phân biệt với tranh chấp khóa.
- S33 — Công cụ phát hiện rò rỉ và hồ sơ tài nguyên: Áp dụng được Valgrind, AddressSanitizer, lsof và /proc để khoanh vùng rò rỉ.
- S35 — Giới hạn tài nguyên, cgroup và backpressure: Áp dụng được ulimit, cgroup và backpressure để giữ hệ thống trong giới hạn tài nguyên.

## Trực giác
Hãy hình dung một bác sĩ tiếp nhận bệnh nhân đau ngực. Triệu chứng là đau; nguyên nhân có thể là tim, phổi, cơ, hay lo lắng. Bác sĩ không chỉ giảm đau mà hỏi, khám, làm xét nghiệm, khoanh vùng, điều trị thử, rồi tái khám để xác nhận. Chẩn đoán sự cố dịch vụ cũng vậy: triệu chứng là p99 tăng hay lỗi 503; nguyên nhân có thể là rò rỉ tài nguyên, nghẽn bộ nhớ, bão I/O hay khóa. Một quy trình tốt luôn gồm đo, khoanh vùng, sửa, và đo lại; bỏ bước cuối là tự lừa mình rằng đã khỏi. Bác sĩ giỏi không kết luận chỉ vì một xét nghiệm duy nhất, và cũng không hẹn tái khám bằng cảm giác.

## Cơ chế chi tiết

### Quy trình sáu bước

Quy trình chẩn đoán tổng hợp gồm: xác định triệu chứng và phạm vi ảnh hưởng; thu thập bằng chứng (metrics, log, trace, profile); khoanh vùng tài nguyên hoặc tầng gây nghẽn; khắc phục; đo lại để xác minh; và ghi lại postmortem. Khung USE kiểm tra từng tài nguyên theo utilization/saturation/errors, còn SRE tách rõ triệu chứng (cái gì hỏng) khỏi nguyên nhân (vì sao) [C-S40-001] (chưa xác minh: nguồn hiện có chỉ là T3).

### Vòng lặp đo, khoanh vùng, khắc phục, xác minh

Chu trình đo → khoanh vùng → khắc phục → xác minh là một vòng lặp: đo baseline, dùng checklist tài nguyên để tìm điểm nghẽn, đặt giả thuyết, chỉ thay đổi một biến, rồi đo lại với cùng workload để so sánh. SRE nhấn mạnh thu thập cả white-box (metrics nội bộ) và black-box (hành vi người dùng thấy) để phân biệt đang hỏng gì với vì sao [C-S40-002] (chưa xác minh: nguồn hiện có chỉ là T3). Chỉ thay đổi một biến là kỷ luật quan trọng: sửa hai thứ cùng lúc thì không biết cái nào có tác dụng, và lần sau sự cố tái diễn sẽ không học được gì.

### USE, RED và golden signals

USE duyệt từng tài nguyên theo utilization, saturation, errors nên phù hợp để tìm tài nguyên nào đã cạn; RED theo dõi từng service theo rate, errors, duration nên phù hợp để biết dịch vụ đang lỗi hoặc chậm từ khi nào; golden signals của SRE (latency, traffic, errors, saturation) là biến thể hướng người dùng, thêm cảnh báo dựa trên saturation dự báo. RED và USE bổ sung nhau: RED phát hiện, USE khoanh vùng [C-S40-008] (chưa xác minh: nguồn hiện có chỉ là T3). Trình tự thực dụng: RED trả lời dịch vụ có vấn đề không và từ lúc nào; USE trả lời vấn đề nằm ở tài nguyên nào. Cách dùng thực tế: bắt đầu bằng RED trên dashboard dịch vụ để xác định cửa sổ thời gian có vấn đề; sau đó đi qua từng tài nguyên theo USE trong đúng cửa sổ đó, ghi utilization, saturation và errors cho CPU, bộ nhớ, đĩa, mạng và các pool. Tài nguyên nào có saturation tăng trước khi độ trễ tăng là nghi phạm đầu tiên; tài nguyên nào chỉ tăng sau khi độ trễ tăng thường là nạn nhân chứ không phải nguyên nhân [C-S40-008] (chưa xác minh).

### Dừng dịch vụ hay quan sát thụ động?

Dừng dịch vụ để điều tra cho phép tái lập có kiểm soát và dùng debugger/trace chính xác nhưng gây mất dịch vụ; quan sát thụ động (lsof, /proc, perf, ftrace, eBPF off-CPU) giữ dịch vụ chạy nhưng có overhead và thiên lệch, có thể mất sự kiện khi ring buffer đầy. Vì vậy nên chọn mức xâm lấn tối thiểu đủ trả lời câu hỏi, và SRE chấp nhận hy sinh ngắn hạn có kiểm soát để cải thiện dài hạn [C-S40-005] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Sửa triệu chứng hay sửa nguyên nhân?

Sửa triệu chứng mà không xác định nguyên nhân gốc có thể chỉ che lỗi: tăng ulimit thay vì sửa rò rỉ fd chỉ trì hoãn EMFILE, tăng pool thay vì rút ngắn thời gian giữ kết nối chỉ dồn hàng đợi xuống cơ sở dữ liệu. SRE định nghĩa root cause là khuyết điểm trong hệ phần mềm hoặc con người mà nếu sửa thì sự kiện sẽ không tái diễn theo cách đó [C-S40-006] (chưa xác minh: nguồn hiện có chỉ là T3). Tiêu chí thực hành: nếu biện pháp chỉ làm triệu chứng xuất hiện muộn hơn hoặc chuyển chỗ, đó là chưa phải nguyên nhân gốc.

### Postmortem và phòng ngừa tái diễn

Postmortem không phải biên bản kể chuyện mà là đầu vào cho lần sau: ghi triệu chứng, bằng chứng, giả thuyết đã loại, thay đổi đã làm và số đo trước/sau. Với rò rỉ fd, mục cần ghi là nhánh mã nào mở fd mà không đóng ở đường lỗi, và test nào sẽ bắt được nếu nó tái diễn [C-S40-001] (chưa xác minh: nguồn hiện có chỉ là T3). Một postmortem tốt trả lời được câu hỏi nguyên nhân gốc theo định nghĩa SRE: nếu sửa khuyết điểm đó thì sự kiện không tái diễn theo cách cũ [C-S40-006] (chưa xác minh: nguồn hiện có chỉ là T3). Nếu câu trả lời vẫn là tăng giới hạn, nghĩa là chưa tìm ra nguyên nhân.

### Lịch sử phương pháp

Debugging hiệu năng tiến hóa từ print/printf và debugger tương tác, qua profiling sampling (perf) và tracing tĩnh/động (ftrace, kprobes, uprobes), tới eBPF cho phép tổng hợp ngay trong kernel; song song đó USE method (công bố 2012–2013) và các nguyên lý SRE (2016) hệ thống hóa cách tiếp cận thay vì dựa vào công cụ rời rạc [C-S40-007] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

### Vấn đề còn mở

Chẩn đoán tự động trong production vẫn mở vì tracing có overhead khi sự kiện dày đặc (off-CPU có thể hàng triệu sự kiện/giây), stack trace phụ thuộc frame pointer và symbol, dữ liệu có thể bị mất khi ring buffer đầy, và việc tự động chọn nguyên nhân từ nhiều tín hiệu vẫn khó; eBPF giúp tổng hợp trong kernel nhưng con người vẫn phải diễn giải, còn fault localization tự động mới là hướng nghiên cứu [C-S40-009] (chưa xác minh: nguồn hiện có gồm T1 và T3 nhưng chưa kiểm chứng chéo).

## Ví dụ

Kịch bản giả định: dịch vụ web có số fd tăng dần. Trình tự điều tra theo quy trình. (1) Triệu chứng: log có EMFILE khi mở kết nối mới, p99 tăng [C-S40-003] (chưa xác minh). (2) Bằng chứng: `ls /proc/<pid>/fd | wc -l` cho thấy 900 rồi 1000 fd; `/proc/<pid>/limits` xác nhận giới hạn; `lsof -p <pid>` cho thấy phần lớn là socket. (3) Khoanh vùng: `/proc/<pid>/fdinfo/<fd>` với vài fd nghi ngờ cho biết chúng là socket, epoll hay eventfd, nhờ đó phân loại được nguồn rò rỉ thay vì chỉ đếm tổng [C-S40-004] (chưa xác minh). (4) Khắc phục: đóng fd ở mọi nhánh lỗi, kể cả nhánh ném ngoại lệ. (5) Xác minh: chạy lại cùng workload và theo dõi số fd trong 30 phút; nếu phẳng thì đã sửa đúng. (6) Postmortem: ghi lại nhánh nào rò rỉ.

Con số trên là giả định minh họa, nhưng cấu trúc điều tra là thật: từ triệu chứng EMFILE, qua đếm tổng, qua phân loại, tới sửa và đo lại. Nếu chỉ tăng ulimit, dịch vụ sẽ chạm giới hạn mới muộn hơn một chút và sự cố tái diễn [C-S40-006] (chưa xác minh).

Sau khi sửa, kế hoạch xác minh nên có ba mức: (a) kiểm tra tĩnh số fd sau khi chạy lại test tái hiện; (b) chạy tải thật trong 30 phút và theo dõi fd, RSS, PSI; (c) đối chiếu log EMFILE không còn xuất hiện. Nếu (a) đạt mà (b) chưa, sửa chưa đủ mọi nhánh. Đây là lý do vòng lặp phải khép kín bằng đo lại chứ không dừng ở phân tích [C-S40-002] (chưa xác minh).

Một cách kiểm tra chéo: chạy strace với bộ lọc các syscall mở fd như openat, socket, accept trong khoảng 60 giây trên tiến trình đang bị nghi, rồi đếm số lần mở và đóng theo từng loại. Nếu số mở lớn hơn số đóng một cách hệ thống, rò rỉ được xác nhận ở tầng syscall chứ không chỉ ở tầng đếm fd [C-S40-003] (chưa xác minh).

## Sai lầm thường gặp
- Tăng ulimit thay vì sửa rò rỉ: chỉ trì hoãn EMFILE [C-S40-006] (chưa xác minh).
- Chỉ đếm tổng fd mà không phân loại: không biết rò rỉ socket, epoll hay file [C-S40-004] (chưa xác minh).
- Dừng dịch vụ để điều tra khi quan sát thụ động là đủ: mất dịch vụ không cần thiết [C-S40-005] (chưa xác minh).
- Sửa xong không đo lại: không có bằng chứng sự cố đã hết [C-S40-002] (chưa xác minh).

## Tự kiểm tra
1. Nhớ lại: Sáu bước của quy trình chẩn đoán tổng hợp là gì? Đáp án: triệu chứng/phạm vi, thu thập bằng chứng, khoanh vùng, khắc phục, đo lại, postmortem [C-S40-001] (chưa xác minh).
2. Vận dụng: RED phát hiện sự cố, bước tiếp theo nên dùng khung nào và vì sao? Đáp án: USE để duyệt từng tài nguyên theo utilization/saturation/errors và khoanh vùng [C-S40-008] (chưa xác minh).
3. Vận dụng: fd tăng tới giới hạn, open trả EMFILE. Hai lệnh đầu tiên nên chạy là gì? Đáp án: đếm fd qua /proc/<pid>/fd và xem giới hạn qua /proc/<pid>/limits; sau đó lsof -p để phân loại [C-S40-003] (chưa xác minh).
4. Nhớ lại: Khi nào nên dừng dịch vụ thay vì quan sát thụ động? Đáp án: khi cần tái lập có kiểm soát và trace chính xác, chấp nhận mất dịch vụ [C-S40-005] (chưa xác minh).
5. Vận dụng: Sau khi sửa rò rỉ, cần đo gì để xác nhận? Đáp án: chạy lại cùng workload và theo dõi fd, RSS, PSI trong khoảng thời gian đủ dài; nếu fd phẳng và EMFILE không tái diễn thì mới coi là đã sửa [C-S40-002] (chưa xác minh).

## Đọc thêm
- lsof(8) — https://man7.org/linux/man-pages/man8/lsof.8.html
- proc_pid_fd(5) — https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html
- ftrace documentation — https://docs.kernel.org/trace/ftrace.html
- perf(1) — https://man7.org/linux/man-pages/man1/perf.1.html


## Glossary

| Thuật ngữ | VI | Định nghĩa | Chương |
|---|---|---|---|
| Backpressure | Điều tiết ngược | Cơ chế làm chậm nguồn sinh việc khi hệ phía sau không theo kịp. | S35 |
| Condition variable | Biến điều kiện | Cơ chế chờ sự kiện đi kèm mutex, cho phép luồng ngủ đến khi điều kiện đổi. | S14 |
| Context switch | Chuyển ngữ cảnh | Thao tác lưu trạng thái tác vụ đang chạy và khôi phục trạng thái tác vụ kế tiếp. | S10 |
| Copy-on-write | Sao chép khi ghi | Kỹ thuật chia sẻ trang vật lý cho đến khi một bên ghi thì mới sao chép. | S23 |
| Critical section | Miền găng | Đoạn mã truy cập tài nguyên chia sẻ cần được loại trừ tương hỗ. | S12 |
| Deadlock | Bế tắc | Tập tác vụ chờ nhau vĩnh viễn vì mỗi tác vụ giữ tài nguyên tác vụ khác cần. | S15 |
| File descriptor | Bộ mô tả tệp | Số nguyên đại diện cho tài nguyên I/O mở trong bảng mô tả của tiến trình. | S30 |
| Futex | Futex | Cơ chế kernel hỗ trợ chờ/thức cho mutex cài đặt chủ yếu ở user space. | S13 |
| Mutex | Khóa loại trừ tương hỗ | Khóa đảm bảo tại một thời điểm chỉ một luồng vào miền găng. | S13 |
| Page cache | Bộ đệm trang | Vùng RAM kernel giữ dữ liệu tệp đĩa để tăng tốc đọc và gom ghi. | S28 |
| Page fault | Lỗi trang | Sự kiện khi truy cập trang chưa có ánh xạ hoặc chưa hiện diện trong RAM. | S20 |
| Page table | Bảng trang | Cấu trúc dữ liệu ánh xạ trang địa chỉ ảo sang khung vật lý. | S19 |
| Process | Tiến trình | Chương trình đang thực thi với không gian địa chỉ và tài nguyên riêng. | S01 |
| Process Control Block | Khối điều khiển tiến trình | Cấu trúc dữ liệu kernel lưu trạng thái và tài nguyên của tiến trình. | S05 |
| Race condition | Điều kiện tranh chấp | Kết quả phụ thuộc vào thứ tự xen kẽ không xác định của các thao tác đồng thời. | S12 |
| Resource leak | Rò rỉ tài nguyên | Tài nguyên được cấp phát nhưng không bao giờ giải phóng, tích lũy theo thời gian. | S32 |
| Run queue | Hàng đợi sẵn sàng | Hàng đợi các tác vụ ở trạng thái runnable chờ CPU. | S07 |
| Scheduler | Bộ lập lịch | Thành phần kernel chọn tác vụ nào chạy trên CPU tiếp theo. | S07 |
| Semaphore | Đèn hiệu | Bộ đếm đồng bộ điều khiển số đơn vị tài nguyên được truy cập đồng thời. | S14 |
| Thrashing | Trượt trang quá mức | Hệ thống dành phần lớn thời gian nạp/thải trang thay vì thực thi hữu ích. | S22 |
| Thread | Luồng | Đơn vị thực thi trong tiến trình, chia sẻ không gian địa chỉ với các luồng khác. | S01 |
| Thread Control Block | Khối điều khiển luồng | Cấu trúc dữ liệu kernel lưu trạng thái thực thi của một luồng. | S05 |
| Thundering herd | Bầy thức giấc | Hiện tượng nhiều tác vụ cùng thức dậy cho một sự kiện, tranh nhau xử lý. | S39 |
| Time slice | Lượng tử thời gian | Khoảng thời gian tối đa một tác vụ chạy trước khi bị xem xét chiếm CPU lại. | S08 |
| TLB | TLB | Cache phần cứng lưu các ánh xạ trang gần nhất để tăng tốc chuyển địa chỉ. | S19 |
| Virtual memory | Bộ nhớ ảo | Lớp trừu tượng ánh xạ địa chỉ ảo của tiến trình sang bộ nhớ vật lý hoặc đĩa. | S19 |

## Nguồn

### T1
- https://clang.llvm.org/docs/AddressSanitizer.html — truy cập 2026-12-15
- https://clang.llvm.org/docs/LeakSanitizer.html — truy cập 2026-12-15
- https://clang.llvm.org/docs/MemorySanitizer.html — truy cập 2026-12-15
- https://clang.llvm.org/docs/ThreadSanitizer.html — truy cập 2026-12-15
- https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html — truy cập 2026-12-15
- https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html — truy cập 2026-12-15
- https://doc.rust-lang.org/book/ch13-01-closures.html — truy cập 2026-12-15
- https://doc.rust-lang.org/std/ops/trait.Drop.html — truy cập 2026-12-15
- https://docs.kernel.org/accounting/psi.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/blockdev/zram.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/cgroup-v1/cpusets.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/cgroup-v1/memory.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/cgroup-v2.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/cpu-load.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/hw-vuln/spectre.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/mm/concepts.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/mm/hugetlbpage.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/mm/ksm.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/mm/multigen_lru.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/mm/zswap.html — truy cập 2026-12-15
- https://docs.kernel.org/admin-guide/sysctl/vm.html — truy cập 2026-12-15
- https://docs.kernel.org/arch/arm64/memory-tagging-extension.html — truy cập 2026-12-15
- https://docs.kernel.org/arch/x86/kernel-stacks.html — truy cập 2026-12-15
- https://docs.kernel.org/arch/x86/pti.html — truy cập 2026-12-15
- https://docs.kernel.org/arch/x86/tlb.html — truy cập 2026-12-15
- https://docs.kernel.org/arch/x86/x86_64/mm.html — truy cập 2026-12-15
- https://docs.kernel.org/block/bfq-iosched.html — truy cập 2026-12-15
- https://docs.kernel.org/block/blk-mq.html — truy cập 2026-12-15
- https://docs.kernel.org/block/deadline-iosched.html — truy cập 2026-12-15
- https://docs.kernel.org/block/index.html — truy cập 2026-12-15
- https://docs.kernel.org/block/kyber-iosched.html — truy cập 2026-12-15
- https://docs.kernel.org/block/stat.html — truy cập 2026-12-15
- https://docs.kernel.org/block/switching-sched.html — truy cập 2026-12-15
- https://docs.kernel.org/block/writeback_cache_control.html — truy cập 2026-12-15
- https://docs.kernel.org/core-api/dma-api.html — truy cập 2026-12-15
- https://docs.kernel.org/core-api/genericirq.html — truy cập 2026-12-15
- https://docs.kernel.org/core-api/memory-allocation.html — truy cập 2026-12-15
- https://docs.kernel.org/core-api/workqueue.html — truy cập 2026-12-15
- https://docs.kernel.org/core-api/wrappers/memory-barriers.html — truy cập 2026-12-15
- https://docs.kernel.org/dev-tools/kcsan.html — truy cập 2026-12-15
- https://docs.kernel.org/driver-api/serial/driver.html — truy cập 2026-12-15
- https://docs.kernel.org/driver-api/uio-howto.html — truy cập 2026-12-15
- https://docs.kernel.org/filesystems/api-summary.html — truy cập 2026-12-15
- https://docs.kernel.org/filesystems/dax.html — truy cập 2026-12-15
- https://docs.kernel.org/filesystems/index.html — truy cập 2026-12-15
- https://docs.kernel.org/filesystems/proc.html — truy cập 2026-12-15
- https://docs.kernel.org/filesystems/vfs.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/index.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/lockdep-design.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/locktypes.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/mutex-design.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/rt-mutex-design.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/rt-mutex.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/seqlock.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/spinlocks.html — truy cập 2026-12-15
- https://docs.kernel.org/locking/ww-mutex-design.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/index.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/multigen_lru.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/page_cache.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/page_table_check.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/page_tables.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/process_addrs.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/slab.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/split_page_table_lock.html — truy cập 2026-12-15
- https://docs.kernel.org/mm/transhuge.html — truy cập 2026-12-15
- https://docs.kernel.org/networking/napi.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/completion.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/index.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-arch.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-capacity.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-deadline.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-debug.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-design-CFS.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-domains.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-eevdf.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-energy.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-nice-design.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-rt-group.html — truy cập 2026-12-15
- https://docs.kernel.org/scheduler/sched-stats.html — truy cập 2026-12-15
- https://docs.kernel.org/trace/ftrace.html — truy cập 2026-12-15
- https://docs.kernel.org/trace/kprobes.html — truy cập 2026-12-15
- https://docs.kernel.org/trace/uprobetracer.html — truy cập 2026-12-15
- https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Thread.html — truy cập 2026-12-15
- https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/WeakHashMap.html — truy cập 2026-12-15
- https://docs.python.org/3/library/asyncio-task.html — truy cập 2026-12-15
- https://docs.python.org/3/library/signal.html — truy cập 2026-12-15
- https://docs.python.org/3/reference/compound_stmts.html — truy cập 2026-12-15
- https://go.dev/blog/defer-panic-and-recover — truy cập 2026-12-15
- https://go.dev/doc/effective_go — truy cập 2026-12-15
- https://go.dev/doc/faq — truy cập 2026-12-15
- https://go.dev/doc/gc-guide — truy cập 2026-12-15
- https://go.dev/ref/spec#Defer_statements — truy cập 2026-12-15
- https://kotlinlang.org/docs/coroutines-basics.html — truy cập 2026-12-15
- https://man.freebsd.org/cgi/man.cgi?query=kqueue&sektion=2 — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/chrt.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/free.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/perf-sched.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/perf-stat.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/perf.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/pidstat.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/ps.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/strace.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/taskset.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/time.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/top.1.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man1/ulimit.1p.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/PR_SET_CHILD_SUBREAPER.2const.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/accept.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/access.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/arch_prctl.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/brk.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/clone.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/close.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/close_range.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/dup.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/epoll_create.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/epoll_ctl.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/epoll_wait.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/eventfd.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/execve.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/fcntl.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/fork.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/fsync.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/futex.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/getpagesize.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/getrlimit.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/getrusage.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/gettid.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/io_uring_enter.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/io_uring_setup.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/ioprio_set.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/kill.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/listen.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/madvise.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/mbind.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/memfd_create.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/migrate_pages.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/mincore.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/mlock.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/mmap.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/mprotect.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/msync.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/open.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/openat2.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/perf_event_open.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/personality.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/poll.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/posix_fadvise.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/read.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/readahead.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_get_priority_max.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_rr_get_interval.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_setattr.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_setscheduler.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sched_yield.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/select.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/setpriority.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/shmget.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sigaction.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/signalfd.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/socket.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sync.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/sync_file_range.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/times.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/userfaultfd.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/vfork.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/wait.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man2/write.2.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/aio_read.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/epoll_event.3type.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/errno.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/malloc.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/malloc_info.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/malloc_usable_size.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/mallopt.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/mcheck.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/posix_memalign.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/posix_spawn.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_atfork.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_attr_setdetachstate.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cancel.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cleanup_push.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cond_broadcast.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cond_init.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cond_signal.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cond_timedwait.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_cond_wait.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_create.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_detach.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_join.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_key_create.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutex_destroy.3p.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutex_init.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutex_lock.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutex_trylock.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutexattr_setpshared.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutexattr_setrobust.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_mutexattr_settype.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_rwlockattr_setkind_np.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_setcancelstate.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_setschedparam.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_spin_init.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_spin_lock.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/pthread_testcancel.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/sem_init.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/sem_post.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/sem_wait.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/shm_open.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man3/system.3.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/elf.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_meminfo.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_fdinfo.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_limits.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_oom_score.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_status.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man5/proc_pid_task.5.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/aio.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/capabilities.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/cgroups.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/credentials.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/epoll.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/io_uring.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/io_uring_cancelation.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/mq_overview.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/namespaces.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/nptl.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/pid_namespaces.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/pthreads.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/sched.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/sem_overview.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/signal-safety.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/signal.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man7/socket.7.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man8/lsof.8.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man8/mkswap.8.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man8/numactl.8.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man8/swapon.8.html — truy cập 2026-12-15
- https://man7.org/linux/man-pages/man8/vmstat.8.html — truy cập 2026-12-15
- https://mit-pdos.github.io/xv6-riscv-book/ — truy cập 2026-12-15
- https://mit-pdos.github.io/xv6-riscv-book/sched.html — truy cập 2026-12-15
- https://nodejs.org/api/process.html — truy cập 2026-12-15
- https://nodejs.org/api/stream.html — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/ — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/cpu-sched-mlfq.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-bugs.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-cv.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-intro.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-locks.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/threads-sema.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-api.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys-policy.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-beyondphys.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-freespace.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-intro.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-paging.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-segmentation.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-smalltables.pdf — truy cập 2026-12-15
- https://pages.cs.wisc.edu/~remzi/OSTEP/vm-tlbs.pdf — truy cập 2026-12-15
- https://pkg.go.dev/net/http#Server.Shutdown — truy cập 2026-12-15
- https://pubs.opengroup.org/onlinepubs/9699919799/functions/pthread_cancel.html — truy cập 2026-12-15
- https://tokio.rs/tokio/topics/shutdown — truy cập 2026-12-15
- https://valgrind.org/docs/manual/manual-core.html — truy cập 2026-12-15
- https://valgrind.org/docs/manual/mc-manual.html — truy cập 2026-12-15
- https://www.freedesktop.org/software/systemd/man/latest/systemd.kill.html — truy cập 2026-12-15
- https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html — truy cập 2026-12-15

### T2
- https://courses.cs.washington.edu/courses/cse451/22au/lectures/notes/scheduling.html — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/homework/xv6-interrupt.html — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/homework/xv6-intro.html — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/labs/net.html — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/labs/thread.html — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-coordination.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-crash.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-fs.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-interrupt.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-net.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-organization.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-os.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-tail.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/lec/l-threads.txt — truy cập 2026-12-15
- https://pdos.csail.mit.edu/6.1810/2026/schedule.html — truy cập 2026-12-15
- https://web.stanford.edu/~ouster/cs111-spring21/lectures/scheduling — truy cập 2026-12-15
- https://www.cse.iitm.ac.in/~prashla/cs3500/6mlfs.html — truy cập 2026-12-15

### T3
- http://www.kegel.com/c10k.html — truy cập 2026-12-15
- https://docs.libuv.org/en/v1.x/design.html — truy cập 2026-12-15
- https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html — truy cập 2026-12-15
- https://en.cppreference.com/w/cpp/language/raii — truy cập 2026-12-15
- https://en.cppreference.com/w/cpp/memory/unique_ptr — truy cập 2026-12-15
- https://en.cppreference.com/w/cpp/thread/jthread — truy cập 2026-12-15
- https://en.cppreference.com/w/cpp/thread/thread — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/B%C3%A9l%C3%A1dy%27s_anomaly — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Cgroups — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Context_switch — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Debugging — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/EBPF — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Epoll — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Io_uring — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Little%27s_law — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/M/M/1_queue — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Memory_paging — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Out_of_memory — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Page_fault — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Queueing_theory — truy cập 2026-12-15
- https://en.wikipedia.org/wiki/Thundering_herd_problem — truy cập 2026-12-15
- https://gcc.gnu.org/onlinedocs/gcc/_005f_005fatomic-Builtins.html — truy cập 2026-12-15
- https://github.com/google/sanitizers/wiki/AddressSanitizerAlgorithm — truy cập 2026-12-15
- https://hongyu.nl/queuing/ — truy cập 2026-12-15
- https://insper.github.io/platform/2027.1/classes/estimation/queueing — truy cập 2026-12-15
- https://kernel-internals.org/mm/page-cache — truy cập 2026-12-15
- https://kernel-internals.org/mm/reclaim/ — truy cập 2026-12-15
- https://kernel.org/doc/gorman/html/understand/understand013.html — truy cập 2026-12-15
- https://kindatechnical.com/performance-engineering/finding-saturation-with-queueing-theory.html — truy cập 2026-12-15
- https://kindatechnical.com/probability-statistics/queueing-theory-littles-law-and-mm1.html — truy cập 2026-12-15
- https://learn.microsoft.com/en-us/windows/win32/sysinfo/handles-and-objects — truy cập 2026-12-15
- https://lwn.net/Articles/1060967 — truy cập 2026-12-15
- https://lwn.net/Articles/969062/ — truy cập 2026-12-15
- https://multicians.org/multics-vm.html — truy cập 2026-12-15
- https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick — truy cập 2026-12-15
- https://prachub.com/resources/queuing-theory-interview-questions-utilization-little-s-law-and-tail-latency — truy cập 2026-12-15
- https://projectproduction.org/journal/reprint-littles-law-as-viewed-on-its-50th-anniversary/ — truy cập 2026-12-15
- https://sre.google/sre-book/monitoring-distributed-systems/ — truy cập 2026-12-15
- https://valgrind.org/docs/manual/hg-manual.html — truy cập 2026-12-15
- https://www.brendangregg.com/USEmethod/use-linux.html — truy cập 2026-12-15
- https://www.brendangregg.com/offcpuanalysis.html — truy cập 2026-12-15
- https://www.brendangregg.com/perf.html — truy cập 2026-12-15
- https://www.brendangregg.com/usemethod.html — truy cập 2026-12-15
- https://www.kegel.com/c10k.html — truy cập 2026-12-15
- https://www.maizure.org/projects/evolution_x86_context_switch_linux — truy cập 2026-12-15

