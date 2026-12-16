# S39 — Observability: perf, eBPF, vmstat, flame graph

<!-- drp-meta: profile=report kind=deep_dive -->

Chương S38 dừng ở kết luận rằng khi utilization tiến sát công suất, độ trễ tăng phi tuyến vì thời gian chờ trong hàng đợi chiếm ưu thế. Nhưng hàng đợi dài chỉ nói rằng có thứ gì đó đang chờ, không nói thứ gì đang chờ ai: có thể CPU thiếu nhân, bộ nhớ đang swap, đĩa tắc, hoặc một khóa bị giữ quá lâu. Nhánh quan sát của báo cáo vì thế đi từ những chỉ số rẻ nhất, đọc trong vài giây, đến những profile đắt hơn chỉ dùng khi đã khoanh được vùng nghi vấn.

## Câu hỏi của nhánh

Khi độ trễ tăng, chuỗi chỉ số và profile nào giúp khoanh vùng nghẽn vào CPU, bộ nhớ, I/O hay khóa trước khi phải đọc mã nguồn?

## Phân tích chi tiết

### vmstat trả lời được gì trong những giây đầu tiên?

vmstat là công cụ của procps-ng báo cáo thông tin process, memory, paging, block I/O, traps, disk và CPU activity; ở VM mode các cột chính gồm `r`, `b`, `swpd`, `free`, `si`, `so`, `bi`, `bo`, `in`, `cs`, `us`, `sy`, `id`, `wa`, `st` [C-S39-001]. Vì mỗi cột ứng với một tài nguyên khác nhau, một dòng vmstat đủ để đặt giả thuyết đầu tiên mà chưa cần cài thêm gì.

Đọc dòng đó thế nào? `r` là số process runnable (đang chạy hoặc chờ CPU) còn `b` là số process bị block chờ I/O hoàn tất, nên `r` lớn hơn số CPU là chỉ báo CPU saturation [C-S39-006]. Tương tự, `si`/`so` khác 0 cho thấy hệ đang phải swap, tức memory saturation; `wa` là phần trăm thời gian CPU chờ I/O; `bi`/`bo` là khối lượng đọc ghi block device mỗi giây [C-S39-007]. Có một bẫy ngay ở bước này: report đầu tiên của vmstat là average từ lần reboot cuối chứ không phải số đo tức thời, chỉ các report sau mới là sampling trong khoảng delay, nên đọc dòng đầu như trạng thái hiện tại dễ kết luận sai; dùng `-y` để bỏ dòng đó [C-S39-012].

Khi các cột thô đã có nghi vấn, hai chỉ số chuyên biệt hơn giúp thu hẹp. `cs` là số context switch mỗi giây; nếu nghi tranh chấp khóa, perf lock cung cấp thống kê contention (acquired, contended, avg_wait, wait_total, wait_max) cho mutex/spinlock/rwsem, còn `/proc/lock_stat` cho kernel mutex với waittime-total và contentions [C-S39-008]. Cách đọc có hệ thống là USE method: với mỗi resource kiểm tra utilization, saturation và errors, ví dụ disk saturation qua `avgqu-sz > 1` hay `await` cao, CPU saturation qua run queue vượt số CPU [C-S39-011] (chưa xác minh: chỉ một nguồn T3, chưa có nguồn độc lập xác nhận).

### perf bổ sung ngữ cảnh nào mà counter thô không có?

Nếu vmstat trả lời tài nguyên nào đang căng, perf trả lời cái gì đang đốt tài nguyên đó. Nền tảng là perf_events, subsystem của Linux cung cấp giao diện đo hiệu năng qua syscall `perf_event_open()`; mỗi event tương ứng một file descriptor, có thể là counting (đọc bằng `read`) hoặc sampling (ghi mẫu vào ring buffer `mmap`) [C-S39-002]. `perf stat` là mặt tiền của chế độ counting: chạy một lệnh rồi in counter statistics như cycles, instructions, branches, branch-misses, task-clock, context-switches, page-faults kèm thời gian elapsed/user/sys [C-S39-003].

Con số cụ thể cho thấy độ phân giải của tầng này: một lần `perf stat` trên `make` cho task-clock 83,723.45 ms (khoảng 1.004 CPU utilized), 229.57 tỉ cycles, 313.16 tỉ instructions (IPC 1.36), 2.08 tỉ branches với 2.98% branch-misses, trong 83.4 giây elapsed [C-S39-022]. Từ đó, hardware events của perf (cycles, instructions, cache-references/misses, branch-instructions/misses) và `perf stat --topdown` chia cycles thành frontend bound, backend bound, bad speculation và retiring để khoanh vùng nghẽn trong pipeline CPU [C-S39-009]; nhóm software events (page-faults minor/major, context-switches, cpu-migrations) bổ sung góc nhìn hệ điều hành, trong đó major page fault cần disk I/O nên là chỉ báo memory pressure [C-S39-010].

Tầng này không miễn phí và không hoàn hảo. Sampled event có skid: vài instruction chạy giữa lúc event xảy ra và lúc kernel kịp dừng để ghi nhận, khiến attribution về instruction bị lệch; `precise_ip` điều khiển mức skid nhưng bị giới hạn bởi hardware [C-S39-014]. Sample còn có thể mất khi ring buffer đầy hoặc consumer chậm, và từ Linux 6.0 perf có `PERF_FORMAT_LOST` để báo số lost samples [C-S39-015]. Lịch sử giải thích vì sao giao diện trông như hiện nay: perf events do Ingo Molnár và Peter Zijlstra tạo, có từ Linux 2.6.31, với `perf_event_open` là syscall chính [C-S39-025].

### eBPF khác gì về cách thu thập dữ liệu?

**eBPF** là runtime cho phép nạp chương trình bytecode vào kernel tại các hook như syscall, tracepoint, kprobe/uprobe; chương trình phải qua verifier, được JIT compile và trao đổi dữ liệu với user space qua maps [C-S39-004]. Ý tưởng này có lịch sử dài: BPF có từ 1992 như classic BPF, tức ngôn ngữ filter của tcpdump; eBPF xuất hiện từ kernel 3.18 (12/2014); và kernel ngày nay chỉ chạy eBPF, tự translate bytecode cBPF nạp vào sang eBPF [C-S39-024].

Lợi thế thực tế nằm ở chỗ việc tổng hợp được làm ngay trong kernel. Ví dụ profile(8) tổng hợp stack sample trong kernel nên chỉ xuất summary ra user space, hiệu quả hơn perf(1) khi sampling dày; đổi lại nó cần quyền và chịu ràng buộc của verifier [C-S39-019]. Về chi phí, perf stat (counting) rẻ nhất, perf record (sampling) tốn overhead và dung lượng `perf.data` tỉ lệ với tần số event, còn BPF program trên event có thể lọc/tổng hợp ngay trong kernel để giảm dữ liệu xuất ra [C-S39-018] (chưa xác minh: một nguồn T3, chưa có phép đo độc lập).

Cái giá của sự linh hoạt là verifier: nó có thể từ chối nhầm chương trình hợp lệ do phân tích quá thận trọng hoặc complexity limit, điểm yếu đã biết khiến việc phát triển tracing program khó khăn [C-S39-017]. Đây không chỉ là hạn chế tạm thời: full-path symbolic execution gặp path explosion, xử lý loop chưa đủ, và chưa có formal verification toàn diện cho verifier [C-S39-029]. Quyền truy cập là ràng buộc thứ hai: eBPF cần privileged mode hoặc `CAP_BPF` trừ khi bật unprivileged eBPF, trong khi FreeBSD handbook nói chỉ root được dùng DTrace [C-S39-028]; với perf, kernel dùng `perf_event_paranoid` và khuyến nghị cấp `CAP_PERFMON` thay `CAP_SYS_ADMIN`, và `perf_event_open` trả `EACCES` khi thiếu quyền [C-S39-020]. Việc cấp quyền monitoring cho unprivileged user vẫn là đánh đổi đang tranh luận vì dữ liệu perf có thể rò rỉ thông tin process [C-S39-030].

### Flame graph biến các mẫu rời thành hot path thế nào?

**Flame graph** là visualization của tập stack trace đã sample: mỗi box là một frame, trục y là stack depth, trục x là population mẫu sắp xếp alphabet (không phải thời gian), độ rộng box tỉ lệ số lần frame xuất hiện trong mẫu [C-S39-005]. Nói cách khác, nó không vẽ thời gian mà vẽ phân bố: frame nào chiếm nhiều mẫu thì rộng, còn chiều sâu cho biết nó được gọi từ đâu.

Đọc sai là bẫy phổ biến. Trục x không mang ý nghĩa thời gian; nó sắp alphabet để tối đa merge frame, số lần gọi function không được hiển thị vì sampling chỉ cho ước lượng, và sample count có thể vượt elapsed time khi nhiều thread được sample đồng thời [C-S39-013]. Một nguyên nhân khác khiến attribution sai là skid như đã nói ở phần trên [C-S39-014]; và nếu stack trace thiếu frame pointer hoặc symbols, flame graph sẽ mất tower hoặc hiện địa chỉ hex, cần recompile với `-fno-omit-frame-pointer`, dùng dwarf unwinding hoặc cài debug symbols [C-S39-016].

Giá trị của nó nằm ở chỗ trả lời câu hỏi mà bảng số không trả lời được. Trong ví dụ DTrace/MySQL, 60 giây sample ở 997 Hz cho 27,053 stack trace duy nhất với tổng 348,427 sample; hai stack nóng nhất trong output text chỉ chiếm dưới 3%, trong khi flame graph cho thấy phần lớn CPU nằm trong `JOIN::exec`, giúp khoanh đúng vấn đề và sửa được nó [C-S39-021]. Cùng logic đó, khi `perf record` theo block I/O trace được khoảng 2,216 event `block_rq_issue`, 32% đến từ `dd` và phần lớn các event đó nằm dưới `close()` theo stack trace [C-S39-023] (chưa xác minh: một nguồn T3, số liệu từ một workload minh họa).

### Các nền tảng quan sát khác nhau ở đâu?

Không phải hệ điều hành nào cũng có cùng bộ công cụ. Linux có perf_events + eBPF + vmstat; Windows dùng ETW (controller/provider/consumer) với WPR/WPA/PerfView để thu và phân tích trace; FreeBSD dùng DTrace và hwpmc/pmcstat cho stack sampling [C-S39-027]. Mô hình quyền đi kèm cũng khác nhau [C-S39-028]: DTrace trên FreeBSD giới hạn root, còn eBPF hiện đại cần privileged mode hoặc capability tương ứng. Các mốc lịch sử giải thích thứ tự trưởng thành: DTrace do Sun phát triển cho Solaris rồi port sang FreeBSD, ETW có từ Windows 2000 trở đi, flame graphs công bố tháng 12/2011 và bài ACMQueue/CACM năm 2016 [C-S39-026].

## Cơ chế chi tiết

vmstat và pidstat cho thấy dấu hiệu gì đầu tiên? Dòng vmstat đặt giả thuyết theo từng cột: `r` vượt số CPU là CPU saturation, `b` là process chờ I/O, `si`/`so` khác 0 là swap, `wa` cao là chờ I/O, `bi`/`bo` cho tải block device [C-S39-006] [C-S39-007]; nhưng dòng đầu tiên là average từ boot nên chỉ các dòng tiếp theo đáng đọc [C-S39-012].

perf và eBPF bổ sung ngữ cảnh nào? perf_events biến sự kiện phần cứng và phần mềm thành counter hoặc sample có attribution theo instruction và stack [C-S39-002] [C-S39-009]; eBPF gắn chương trình vào hook và tổng hợp trong kernel nên trả lời được câu hỏi theo code path mà counter thuần không trả lời [C-S39-004] [C-S39-019].

Flame graph giúp phát hiện hot path ra sao? Nó xếp chồng các stack sample theo frame và cho độ rộng theo population [C-S39-005], nên frame rộng bất thường chính là hot path; nhưng vì trục x không phải thời gian và sampling chỉ là ước lượng, phải đọc nó như phân bố chứ không như time series [C-S39-013].

## Bảng so sánh hoặc ma trận

Bảng: Bốn tầng quan sát và loại câu hỏi mỗi tầng trả lời.

| Tầng | Dữ liệu thu được | Câu hỏi trả lời | Chi phí | Ràng buộc |
|---|---|---|---|---|
| vmstat | counter hệ thống theo giây [C-S39-001] | Tài nguyên nào đang căng? [C-S39-006] [C-S39-007] | Rất thấp | Dòng đầu là average từ boot [C-S39-012] |
| perf stat | counter hardware/software [C-S39-003] [C-S39-009] | CPU đang làm gì, IPC bao nhiêu? [C-S39-022] | Thấp đến vừa | Quyền theo perf_event_paranoid [C-S39-020] |
| perf record + flame graph | sample stack trace [C-S39-002] [C-S39-005] | Hot path nào chiếm nhiều mẫu nhất? [C-S39-021] | Vừa đến cao, tỉ lệ tần số sample | Skid [C-S39-014], mất sample [C-S39-015], thiếu symbol [C-S39-016] |
| eBPF profile | tổng hợp trong kernel [C-S39-004] [C-S39-019] | Câu hỏi theo hook hoặc code path, tần suất cao | Thấp ở user space, cần quyền | Verifier [C-S39-017] [C-S39-029] |

Tiêu chí quyết định không phải công cụ nào mạnh nhất mà là câu hỏi nào cần trả lời trước. Khi mới thấy độ trễ tăng, vmstat và USE method đủ để loại trừ tài nguyên [C-S39-006] [C-S39-007]; khi cần biết CPU đang làm gì ở mức instruction, perf stat là bước rẻ tiếp theo [C-S39-003] [C-S39-009]; khi cần code path, phải chuyển sang sampling và flame graph [C-S39-005]; còn khi tần suất event quá cao hoặc cần tổng hợp theo hook, eBPF profile trả lời được với ít dữ liệu xuất ra hơn [C-S39-019].

## Điểm nghẽn & rủi ro

Rủi ro lớn nhất của nhánh quan sát này là đọc dữ liệu đúng nhưng hiểu sai bản chất của nó. Dòng vmstat đầu tiên là average từ boot chứ không phải hiện tại [C-S39-012], flame graph không phải time series và độ rộng không phải số lần gọi hàm [C-S39-013], còn sample có thể lệch vì skid [C-S39-014] hoặc mất hẳn khi buffer đầy [C-S39-015]; thiếu frame pointer hay symbols thì stack còn bị cắt tower [C-S39-016]. Rủi ro thứ hai là quyền và giới hạn công cụ: thiếu quyền perf trả `EACCES` [C-S39-020], verifier có thể từ chối chương trình hợp lệ [C-S39-017], và chính verifier vẫn là vấn đề mở [C-S39-029]. Cuối cùng, ba claim định lượng trong chương này chưa xác minh [C-S39-011] [C-S39-018] [C-S39-023] nên chỉ nên đọc như minh họa, không phải kết luận định lượng.

## Điều chỉnh nhận thức

Hiểu biết dễ mắc là cho rằng công cụ quan sát trả về sự thật khách quan và đầy đủ, nhiều mẫu hơn thì luôn chính xác hơn. Bằng chứng cho thấy mỗi tầng đều có méo mó riêng: vmstat dòng đầu không đại diện hiện tại [C-S39-012], flame graph là ước lượng theo population chứ không theo thời gian [C-S39-013], sample có thể lệch hoặc mất [C-S39-014] [C-S39-015]. Câu hỏi còn mở là làm sao chuẩn hóa việc cấp quyền và kiểm chứng verifier [C-S39-029] [C-S39-030].
